"""Plain checks on the plan's free text, shared by submit_plan (sent back to the model) and the evaluator.

- The rationale must be a real explanation: not a placeholder, and not a fragment. The shortest worked
  rationale is 127 characters; 60 is the floor here.
- A delivery tagged with its ad and scope, as in "delivery_101 (ad_28, scope_48)", must name that delivery's
  real ad and scope. A wrong tag attributes one pair's results to another.
- plan_text_issues (submit_plan only; the evaluator recomputes these independently in evaluation/timing.py):
  a result settling after the decision deadline must be cited with its date, a "require at least N confirmed
  outcomes" rule must hold for every funded pair, and IDs written in the text must exist and be visible.
"""

from __future__ import annotations

import re

from .models import Record

MIN_RATIONALE = 60
_PLACEHOLDER = re.compile(r"\b(?:placeholder|lorem ipsum|todo|tbd|to be (?:written|filled|completed)|fill (?:me )?in)\b", re.I)
_MIN_CONFIRMED = re.compile(r"\bat least (\d+) confirmed outcomes\b", re.I)
_ID = re.compile(r"(?<![\w-])(?:ad-limit|ad|scope|delivery|outcome-report|secondary-report|ab-test|video-segment)_\d+\b")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_TAG = re.compile(r"\b(delivery_\d+)\s*[(:]\s*(ad_\d+)\s*[,/]\s*(scope_\d+)")


def rationale_issues(rationale: str) -> list[str]:
    text = " ".join(rationale.split())
    if _PLACEHOLDER.search(text):
        return ["rationale contains placeholder text; write the actual reasoning"]
    if len(text) < MIN_RATIONALE:
        return [f"rationale is only {len(text)} characters; explain the decision in two to four sentences"]
    return []


def delivery_tag_issues(text: str, deliveries: dict[str, Record]) -> list[str]:
    issues = []
    for delivery_id, ad_id, scope_id in _TAG.findall(text):
        row = deliveries.get(delivery_id)
        if row and (row["ad_id"], row["scope_id"]) != (ad_id, scope_id):
            issues.append(f"{delivery_id} is {row['ad_id']} in {row['scope_id']}, not {ad_id} in {scope_id}")
    return sorted(set(issues))


def date_written(iso: str, text: str) -> bool:
    """True when the text gives this date, as 2026-06-08, Jun 8 or June 8."""
    month, day = int(iso[5:7]), int(iso[8:10])
    return iso in text or bool(re.search(rf"\b{_MONTHS[month - 1]}[a-z]*\.? {day}(?!\d)", text))


def plan_text_issues(question: str, deadline: str, text: str, cited: set[str], metrics: list[Record],
                     funded: set[tuple[str, str]], reports: dict[str, Record],
                     valid_ids: set[str], hidden_ids: set[str]) -> list[str]:
    """Problems the model can fix by rewriting or by adding a rule. `metrics` are the plan's decision metrics
    (with source_ids), `reports` maps outcome and secondary report IDs to their visible rows."""
    issues = []
    late = {}
    for m in metrics:
        for report_id in [*m["source_ids"]["outcome_reports"], *m["source_ids"]["secondary_reports"]]:
            row = reports.get(report_id) if report_id else None
            if row and row.get("settles_on") and str(row["settles_on"]) > deadline:
                late[report_id] = str(row["settles_on"])
    for report_id, settles in sorted(late.items()):
        if report_id not in cited or not date_written(settles, text):
            issues.append(f"{report_id} settles {settles}, after the {deadline} decision: cite it and say in the "
                          f"rationale that it arrives too late for this decision, giving the date")
    match = _MIN_CONFIRMED.search(question)
    if match:
        needed = int(match[1])
        for m in metrics:
            pair = (m["ad_variant_id"], m["scope"]["scope_id"])
            have = m["qualifying_outcomes"] if m.get("outcomes_status") == "confirmed" else 0
            if pair in funded and (have or 0) < needed:
                issues.append(f"{pair[0]}/{pair[1]} is funded with {have or 0} confirmed outcomes but the client "
                              f"requires at least {needed}: set rollout.min_confirmed_outcomes = {needed}")
    mentioned = set(_ID.findall(text))
    for value in sorted(mentioned & hidden_ids):
        issues.append(f"the text mentions {value}, which was published after the cutoff; remove it")
    for value in sorted(mentioned - valid_ids - hidden_ids):
        issues.append(f"the text mentions {value}, which does not exist in this case")
    return issues
