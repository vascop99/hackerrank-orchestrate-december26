"""Timing checks: what was known at `as_of`, and what arrives too late for `decision_deadline`.

Statuses are recomputed here with plain SQL on the raw dataset, independently of the agent's metric
code (campaign_agent/metrics.py), so a bug there cannot pass both the agent and the evaluator.

Rules (they reproduce every status in the 37 worked answers):
- A report is visible when its delivery is dated on or before `as_of` and the report itself was
  published (`reported_on`) on or before `as_of`. Per delivery the latest visible report counts.
- Its status is `unavailable` with no visible report, `pending` when the visible report has no value
  yet, `partial_window` when it settles after `as_of`, and `confirmed` otherwise. A pair pooled over
  several deliveries takes the weakest status (unavailable > pending > partial_window > confirmed).
- A result is late for the decision when its visible report settles after `decision_deadline`.
  The worked answers cite such a report and give its date ("arrives Jun 8, a day late for this decision").
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from campaign_agent.models import CaseFacts, Record

from .reasoning import Audit

_ORDER = ("unavailable", "pending", "partial_window", "confirmed")
_MIN_CONFIRMED = re.compile(r"\bat least (\d+) confirmed outcomes\b", re.I)
_ID = re.compile(r"(?<![\w-])(?:ad-limit|ad|scope|delivery|outcome-report|secondary-report|ab-test|video-segment)_\d+\b")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _date_written(iso: str, text: str) -> bool:
    """True when the text gives this date, as 2026-06-08, Jun 8 or June 8."""
    month, day = int(iso[5:7]), int(iso[8:10])
    return iso in text or bool(re.search(rf"\b{_MONTHS[month - 1]}[a-z]*\.? {day}(?!\d)", text))


class RawData:
    """Read-only SQL access to the raw tables, opened once per evaluation run."""

    def __init__(self, dataset: Path):
        self.con = sqlite3.connect(":memory:")
        for name in ("delivery_report", "outcome_reports", "secondary_reports"):
            self.con.execute(f"ATTACH DATABASE ? AS {name}", ((dataset.resolve() / f"{name}.sqlite").as_uri() + "?mode=ro",))

    def close(self) -> None:
        self.con.close()

    def deliveries(self, ad: str, scope: str, as_of: str) -> list[str]:
        rows = self.con.execute("SELECT delivery_id FROM delivery_report.delivery_report "
                                "WHERE ad_id = ? AND scope_id = ? AND delivery_date <= ?", (ad, scope, as_of))
        return [r[0] for r in rows]

    def latest(self, table: str, key: str, wanted: str, delivery: str, as_of: str) -> Record | None:
        value = "count" if table == "outcome_reports" else "numerator"
        row = self.con.execute(
            f"SELECT report_id, reported_on, settles_on, {value} FROM {table}.{table} "
            f"WHERE delivery_id = ? AND {key} = ? AND reported_on <= ? "
            "ORDER BY reported_on DESC, report_id DESC LIMIT 1", (delivery, wanted, as_of)).fetchone()
        if row is None:
            return None
        return {"report_id": row[0], "reported_on": row[1], "settles_on": row[2], "value": row[3]}


def report_status(report: Record | None, as_of: str) -> str:
    if report is None:
        return "unavailable"
    if report["value"] is None:
        return "pending"
    if report["settles_on"] and report["settles_on"] > as_of:
        return "partial_window"
    return "confirmed"


def pair_reports(raw: RawData, facts: CaseFacts, ad: str, scope: str) -> dict[str, list[Record | None]]:
    as_of = facts.as_of.isoformat()
    out: dict[str, list[Record | None]] = {"primary": [], "secondary": []}
    for delivery in raw.deliveries(ad, scope, as_of):
        out["primary"].append(raw.latest("outcome_reports", "event", facts.success_event, delivery, as_of))
        out["secondary"].append(raw.latest("secondary_reports", "metric", facts.secondary_limit.metric, delivery, as_of))
    return out


def pooled_status(reports: list[Record | None], as_of: str) -> str:
    if not reports:
        return "unavailable"
    return min((report_status(r, as_of) for r in reports), key=_ORDER.index)


def audit_timing(facts: CaseFacts, cells: Record, funded: dict, raw: RawData,
                 valid_ids: set[str], hidden_ids: set[str]) -> dict[str, Audit]:
    as_of, deadline = facts.as_of.isoformat(), facts.decision_deadline.isoformat()
    statuses, late = Audit(), Audit()
    reports_by_pair = {}
    for record in cells["decision_metrics_json"]:
        pair = record.get("ad_variant_id"), (record.get("scope") or {}).get("scope_id")
        if not all(isinstance(p, str) for p in pair):
            continue  # malformed pairs are reported by the decision-metric audit
        reports = reports_by_pair[pair] = pair_reports(raw, facts, *pair)
        for kind in ("primary", "secondary"):
            claimed = (record.get(kind) or {}).get("status")
            expected = pooled_status(reports[kind], as_of)
            # A confirmed count can still give no usable value (e.g. zero outcomes for cost per outcome).
            if claimed != expected and not (expected == "confirmed" and claimed == "unavailable"):
                statuses.failures.append(f"{pair[0]}/{pair[1]}: {kind} status {claimed!r}, but the reports visible at "
                                         f"{as_of} give {expected!r}")

    # Late results: a visible report that settles after the decision deadline must be cited and called late.
    text = " ".join(str(part) for part in [
        cells.get("rationale", ""),
        *[c.get(k, "") for c in cells["comparisons_json"] for k in ("finding", "decision_rule")],
        *[e.get("detail", "") for e in cells["evidence_refs_json"]],
        *[c.get("reason", "") for c in cells["creative_recommendations_json"]]])
    cited = {e.get("source_id") for e in cells["evidence_refs_json"]}
    late_reports = sorted({r["report_id"]: r for reports in reports_by_pair.values() for kind in reports.values()
                           for r in kind if r and r["settles_on"] and r["settles_on"] > deadline}.values(),
                          key=lambda r: r["report_id"])
    if late_reports:
        uncited = [r["report_id"] for r in late_reports if r["report_id"] not in cited]
        if uncited:
            late.review.append(f"results settling after the {deadline} decision are not cited: {', '.join(uncited)}")
        unsaid = sorted({r["settles_on"] for r in late_reports if not _date_written(r["settles_on"], text)})
        if unsaid:
            late.review.append(f"the plan does not say that results settling on {', '.join(unsaid)} arrive after the "
                               f"{deadline} decision")

    # "Require at least N confirmed outcomes before funding an unproven option."
    minimum = Audit()
    match = _MIN_CONFIRMED.search(facts.question)
    if match:
        needed = int(match[1])
        for (ad, scope) in funded:
            reports = (reports_by_pair.get((ad, scope)) or pair_reports(raw, facts, ad, scope))["primary"]
            status = pooled_status(reports, as_of)
            count = sum(r["value"] for r in reports if r and r["value"] is not None) if status == "confirmed" else 0
            if count < needed:
                minimum.failures.append(f"funds {ad}/{scope} with {count} confirmed outcomes; the client requires "
                                        f"at least {needed} ({status})")

    # IDs written in free text must exist and be visible at as_of (no knowledge from after the cutoff).
    leaks = Audit()
    mentioned = set(_ID.findall(text))
    hidden = sorted(mentioned & hidden_ids)
    unknown = sorted(mentioned - valid_ids - hidden_ids)
    if hidden:
        leaks.failures.append(f"the text mentions records published after {as_of}: {', '.join(hidden)}")
    if unknown:
        leaks.failures.append(f"the text mentions unknown IDs: {', '.join(unknown)}")

    return {"status_from_raw_reports": statuses, "late_results_flagged": late,
            "minimum_confirmed_outcomes": minimum, "text_ids_visible": leaks}
