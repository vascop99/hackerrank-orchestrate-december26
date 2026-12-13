"""Deterministic metric calculations over cutoff-filtered evidence.

One record per eligible (ad, scope) pair that has a visible delivery. For each
delivery the latest visible snapshot of the request's success event and secondary
metric is used. Pairs with several deliveries are pooled by summing spend,
outcomes, numerators and denominators. A pending part makes the pooled value pending.
"""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal

from .models import CaseEvidence, CaseFacts, CaseSpec, Record

_CENT = Decimal("0.01")
_OPS = {
    "<=": lambda v, lim: v <= lim,
    "<": lambda v, lim: v < lim,
    ">=": lambda v, lim: v >= lim,
    ">": lambda v, lim: v > lim,
}
PRIMARY_UNITS = {"cost_per_outcome": "USD", "net_value": "USD", "max_confirmed_outcomes": "count"}


def money(value: Decimal) -> Decimal:
    return value.quantize(_CENT, rounding=ROUND_HALF_EVEN)


def latest_snapshot(rows: list[Record], key: str, wanted: str, delivery_id: str) -> Record | None:
    """Most recent visible row for one delivery and event/metric name."""
    candidates = [r for r in rows if r["delivery_id"] == delivery_id and r[key] == wanted]
    if not candidates:
        return None
    return max(candidates, key=lambda r: (r["reported_on"], r.get("report_id", "")))


def snapshot_status(row: Record | None, value_field: str, as_of: str) -> str:
    if row is None:
        return "unavailable"
    if row[value_field] is None:
        return "pending"
    if row.get("settles_on") and row["settles_on"] > as_of:
        return "partial_window"
    return "confirmed"


def _combine(statuses: list[str]) -> str:
    for status in ("unavailable", "pending", "partial_window"):
        if status in statuses:
            return status
    return "confirmed"


def primary_value(facts: CaseFacts, spend: Decimal, outcomes: int | None) -> Decimal | int | None:
    if outcomes is None:
        return None
    if facts.objective == "cost_per_outcome":
        return money(spend / outcomes) if outcomes > 0 else None
    if facts.objective == "net_value":
        if facts.outcome_value_usd is None:
            return None
        incentive = facts.incentive_cost_usd or Decimal(0)
        return money(outcomes * (facts.outcome_value_usd - incentive) - spend)
    if facts.objective == "max_confirmed_outcomes":
        return outcomes
    raise ValueError(f"Unknown objective {facts.objective!r}")


def pair_metrics(facts: CaseFacts, evidence: CaseEvidence) -> list[Record]:
    eligible = {s["scope_id"] for s in evidence.scopes if s["eligible"]}
    pairs: dict[tuple[str, str], list[Record]] = {}
    for d in evidence.deliveries:
        if d["scope_id"] in eligible:
            pairs.setdefault((d["ad_id"], d["scope_id"]), []).append(d)

    records = []
    for (ad_id, scope_id), deliveries in sorted(pairs.items(), key=lambda kv: kv[1][0]["delivery_id"]):
        records.append({"ad_variant_id": ad_id, "scope": {"scope_id": scope_id}, **pool_deliveries(facts, evidence, deliveries)})
    return records


def pool_deliveries(facts: CaseFacts, evidence: CaseEvidence, deliveries: list[Record]) -> Record:
    """Pooled primary/secondary metrics over a set of deliveries (a pair or an A/B arm)."""
    as_of = facts.as_of.isoformat()
    limit = facts.secondary_limit
    spend = sum((Decimal(str(d["spend_usd"])) for d in deliveries), Decimal(0))
    out_rows, sec_rows, out_status, sec_status = [], [], [], []
    outcomes: int | None = 0
    num: int | None = 0
    den: int | None = 0
    for d in deliveries:
        o = latest_snapshot(evidence.outcomes, "event", facts.success_event, d["delivery_id"])
        out_status.append(snapshot_status(o, "count", as_of))
        out_rows.append(o["report_id"] if o else None)
        outcomes = None if (o is None or o["count"] is None or outcomes is None) else outcomes + o["count"]
        s = latest_snapshot(evidence.secondary, "metric", limit.metric, d["delivery_id"])
        sec_status.append(snapshot_status(s, "numerator", as_of))
        sec_rows.append(s["report_id"] if s else None)
        if s is None or s["numerator"] is None or num is None:
            num = None
        else:
            num += s["numerator"]
        den = None if (s is None or s["denominator"] is None or den is None) else den + s["denominator"]

    p_status = _combine(out_status)
    p_value = primary_value(facts, spend, outcomes)
    if p_value is None and p_status == "confirmed":
        p_status = "unavailable"

    s_status = _combine(sec_status)
    s_value = None
    if num is not None and den:
        s_value = money(Decimal(num) * 100 / Decimal(den))
    elif s_status == "confirmed":
        s_status = "unavailable"  # zero or missing denominator
    meets = None
    if s_value is not None and s_status == "confirmed":
        meets = _OPS[limit.operator](100 * Decimal(num), Decimal(den) * limit.value_pct)

    return {
        "delivery_ids": [d["delivery_id"] for d in deliveries],
        "spend_usd": money(spend),
        "qualifying_outcomes": outcomes,
        "outcomes_status": _combine(out_status),
        "primary": {"name": facts.objective, "unit": PRIMARY_UNITS[facts.objective],
                    "value": p_value, "status": p_status},
        "secondary": {"name": limit.metric, "unit": "percent", "value": s_value, "status": s_status,
                      "numerator": num, "denominator": den,
                      "limit": limit.value_pct, "operator": limit.operator, "meets_limit": meets},
        "source_ids": {"outcome_reports": out_rows, "secondary_reports": sec_rows},
    }


def calculate_metrics(spec: CaseSpec, evidence: CaseEvidence) -> list[Record]:
    return pair_metrics(spec.facts, evidence)
