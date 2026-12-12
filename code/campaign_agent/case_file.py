"""Build the per-case JSON "case file": everything the agent may know at as_of.

The file is the only evidence a case worker sees. It contains:
  request       : the CSV facts (question included)
  brief         : the campaign brief (raw Markdown)
  scopes, ads, deliveries, outcome_reports, secondary_reports,
  ab_tests (grouped by comparison), video_segments, ad_limits (with status)
  other_campaign_ads : catalogue ads of the campaign that never ran in this case
  peer_benchmarks : competitor deliveries for the campaign, visible at as_of
  after_cutoff  : IDs and dates of records published after as_of (no values)
  computed      : deterministic metrics per eligible (ad, scope) and the
                  baseline allocation, with the reason for each pair
"""

from __future__ import annotations

import json
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from .allocation import choose_allocations
from .evidence import EvidenceStore
from .metrics import pair_metrics, pool_deliveries
from .models import CaseFacts, CaseSpec, Record

_DBS = ("case_scopes", "delivery_report", "ads", "ad_limits", "outcome_reports",
        "secondary_reports", "ab_tests", "video_segment_metrics")


def _json_default(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    return str(value)


def _limit_status(limit: Record, in_force_ids: set[str], as_of: str) -> str:
    if limit["limit_id"] in in_force_ids:
        return "in_force"
    if limit["effective_on"] > as_of:
        return "announced_not_yet_effective"
    return "superseded"


def limit_in_force(limits: list[Record], scope_id: str, ad_id: str, as_of: str) -> Record | None:
    """Latest version published and effective by as_of (same rule as the allocator)."""
    visible = [l for l in limits if l["scope_id"] == scope_id and l["ad_id"] == ad_id
               and l["reported_on"] <= as_of and (l.get("effective_on") or l["reported_on"]) <= as_of]
    return max(visible, key=lambda l: (l.get("effective_on") or l["reported_on"], l["reported_on"], l["limit_id"]), default=None)


def pair_decisions(facts: CaseFacts, evidence, metrics: list[Record], allocations) -> list[Record]:
    """Explain, per (ad, scope), why the baseline funds it or not (no instructions applied)."""
    as_of = facts.as_of.isoformat()
    funded = {(a.ad_id, a.scope_id): a.amount_usd for a in allocations}
    scopes = {s["scope_id"]: s for s in evidence.scopes}
    used: dict[str, Decimal] = {}
    for (ad, scope), amount in funded.items():
        used[scope] = used.get(scope, Decimal(0)) + amount
    out = []
    for m in metrics:
        pair = (m["ad_variant_id"], m["scope"]["scope_id"])
        scope = scopes.get(pair[1], {})
        lim = limit_in_force(evidence.limits, pair[1], pair[0], as_of)
        reasons = []
        if m["primary"]["status"] != "confirmed":
            reasons.append(f"primary metric is {m['primary']['status']}")
        if m["secondary"]["status"] != "confirmed":
            reasons.append(f"secondary metric is {m['secondary']['status']}")
        elif m["secondary"].get("meets_limit") is False:
            reasons.append("secondary metric fails the limit")
        if not m.get("qualifying_outcomes"):
            reasons.append("no confirmed qualifying outcomes")
        if lim is not None and lim.get("max_spend_usd") is not None and Decimal(str(lim["max_spend_usd"])) <= 0:
            reasons.append(f"ad limit {lim['limit_id']} in force is $0")
        record = {"ad_variant_id": pair[0], "scope_id": pair[1], "funded_usd": funded.get(pair, Decimal(0)),
                  "ad_limit_in_force": lim and {k: lim.get(k) for k in ("limit_id", "max_spend_usd", "effective_on", "reported_on")},
                  "scope_cap_usd": scope.get("max_spend_usd"), "scope_spend_planned_usd": used.get(pair[1], Decimal(0))}
        if pair in funded:
            record["decision"] = "funded"
        else:
            record["decision"] = "not_funded"
            record["reasons"] = reasons or ["outranked or capped by the optimizer (budget, scope or ad caps)"]
        out.append(record)
    return out


def build_case_file(store: EvidenceStore, facts: CaseFacts) -> Record:
    as_of = facts.as_of.isoformat()
    evidence = store.for_case(facts)
    metrics = pair_metrics(facts, evidence)
    allocations = choose_allocations(CaseSpec(facts, {}), evidence, metrics, [], [])
    decisions = pair_decisions(facts, evidence, metrics, allocations)

    with store._connect(_DBS) as con:  # read-only connection
        def rows(sql: str, *params) -> list[Record]:
            return [dict(r) for r in con.execute(sql, params)]

        case_deliveries = ("SELECT d.delivery_id FROM delivery_report.delivery_report d JOIN case_scopes.case_scopes s "
                           "ON s.scope_id = d.scope_id WHERE s.case_id = ?")
        after_cutoff = []
        for table, id_col in (("outcome_reports", "report_id"), ("secondary_reports", "report_id"),
                              ("ab_tests", "comparison_id"), ("video_segment_metrics", "segment_report_id")):
            for r in rows(f"SELECT {id_col} AS id, delivery_id, reported_on FROM {table}.{table} "
                          f"WHERE reported_on > ? AND delivery_id IN ({case_deliveries})", as_of, facts.case_id):
                after_cutoff.append({"table": table, **r})
        for r in rows("SELECT l.limit_id AS id, l.scope_id, l.ad_id, l.reported_on, l.effective_on FROM ad_limits.ad_limits l "
                      "JOIN case_scopes.case_scopes s ON s.scope_id = l.scope_id WHERE s.case_id = ? AND l.reported_on > ?",
                      facts.case_id, as_of):
            after_cutoff.append({"table": "ad_limits", **r})

        delivered = sorted({d["ad_id"] for d in evidence.deliveries})
        other_ads = [a for a in rows("SELECT * FROM ads.ads WHERE campaign_id = ? AND ad_source = 'campaign' ORDER BY ad_id",
                                     facts.campaign_id) if a["ad_id"] not in delivered]
        peer_ads = rows("SELECT ad_id, brand, ad_copy, cta, media_path FROM ads.ads "
                        "WHERE campaign_id = ? AND ad_source = 'peer' ORDER BY ad_id", facts.campaign_id)
        peers = []
        for ad in peer_ads:
            for d in rows("SELECT d.*, s.country, s.region, s.audience, s.platform, s.channel, s.device, s.os, s.language, "
                          "s.age_band FROM delivery_report.delivery_report d JOIN case_scopes.case_scopes s "
                          "ON s.scope_id = d.scope_id WHERE d.ad_id = ? AND s.case_id IS NULL AND d.delivery_date <= ?",
                          ad["ad_id"], as_of):
                d["outcome_reports"] = rows("SELECT * FROM outcome_reports.outcome_reports WHERE delivery_id = ? "
                                            "AND reported_on <= ? ORDER BY reported_on, report_id", d["delivery_id"], as_of)
                d["secondary_reports"] = rows("SELECT * FROM secondary_reports.secondary_reports WHERE delivery_id = ? "
                                              "AND reported_on <= ? ORDER BY reported_on, report_id", d["delivery_id"], as_of)
                peers.append(d)

    ad_ids = sorted({d["ad_id"] for d in evidence.deliveries})
    ads = [store.lookup_ad(a) for a in ad_ids]
    deliveries = [{k: d[k] for k in ("delivery_id", "scope_id", "ad_id", "delivery_date", "impressions", "clicks",
                                     "interactions", "video_starts", "spend_usd")} for d in evidence.deliveries]

    tests: dict[str, Record] = {}
    for r in evidence.comparisons:
        t = tests.setdefault(r["comparison_id"], {"comparison_id": r["comparison_id"], "reported_on": r["reported_on"], "arms": {}})
        arm = t["arms"].setdefault(r["arm_id"], {"arm_id": r["arm_id"], "delivery_ids": [],
                                                 "assignment_method": r["assignment_method"],
                                                 "changed_element": r["changed_element"], "held_fixed": r["held_fixed"]})
        arm["delivery_ids"].append(r["delivery_id"])
    ab_tests = [dict(t, arms=list(t["arms"].values())) for t in tests.values()]
    by_id = {d["delivery_id"]: d for d in evidence.deliveries}
    arm_metrics = []
    for t in ab_tests:
        for arm in t["arms"]:
            rows = [by_id[d] for d in arm["delivery_ids"] if d in by_id]
            arm_metrics.append({"comparison_id": t["comparison_id"], "arm_id": arm["arm_id"],
                                "ad_ids": sorted({r["ad_id"] for r in rows}),
                                "scope_ids": sorted({r["scope_id"] for r in rows}),
                                **pool_deliveries(facts, evidence, rows)})

    in_force: set[str] = set()
    for m in metrics:
        lim = limit_in_force(evidence.limits, m["scope"]["scope_id"], m["ad_variant_id"], as_of)
        if lim:
            in_force.add(lim["limit_id"])
    limits = [dict(l, status=_limit_status(l, in_force, as_of)) for l in evidence.limits]

    return {
        "case_id": facts.case_id,
        "request": asdict(facts),
        "brief": evidence.brief,
        "scopes": evidence.scopes,
        "ads": ads,
        "deliveries": deliveries,
        "outcome_reports": evidence.outcomes,
        "secondary_reports": evidence.secondary,
        "ab_tests": ab_tests,
        "video_segments": evidence.video_segments,
        "ad_limits": limits,
        "other_campaign_ads": {"note": "Campaign catalogue ads with no delivery in this case: no performance, cannot be funded; "
                                       "usable only as creative reference.", "ads": other_ads},
        "peer_benchmarks": {"ads": peer_ads, "deliveries": peers},
        "after_cutoff": sorted(after_cutoff, key=lambda r: (r["reported_on"], r["id"])),
        "computed": {
            "pair_metrics": metrics,
            "baseline_allocation": [asdict(a) for a in allocations],
            "baseline_unallocated_usd": facts.budget_usd - sum((a.amount_usd for a in allocations), Decimal(0)),
            "pair_decisions": decisions,
            "arm_metrics": arm_metrics,
        },
    }


def write_case_file(case_file: Record, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{case_file['case_id']}.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(case_file, default=_json_default, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)  # atomic
    return path
