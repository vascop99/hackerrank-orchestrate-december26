"""Check that each thing the client asked for is answered somewhere in the published row.

Two sources of asks:
- the agent's own list (`asks` in the trace's last review event), re-checked against the final row
  rather than trusted;
- the question text itself, for creative asks. In the worked answers every question with one of these
  phrases has creative recommendations (2 of 2). That sample is small, so a miss is a warning only.
It also fails a placeholder or fragment rationale and a delivery tagged with the wrong ad or scope
(campaign_agent/text_checks.py). Test and completed-comparison asks are checked by test_requirements and reasoning.audit_completed.
"""

from __future__ import annotations

import re

from campaign_agent.models import Record
from campaign_agent.text_checks import delivery_tag_issues, rationale_issues

from .reasoning import Audit

_FIELDS = {"allocations": "allocations_json", "comparisons": "comparisons_json", "evidence_refs": "evidence_refs_json",
           "creative_recommendations": "creative_recommendations_json", "rationale": "rationale"}
_CREATIVE_ASK = re.compile(
    r"\b(?:timestamp|keep visible|what exactly should we keep|first (?:shot|frame|seconds)|image detail|line of copy|"
    r"which (?:frame|shot|moment)|creative (?:change|edit|recommendation)|cite the)\b", re.I)


def audit_answers(question: str, row: dict[str, str], cells: Record, asks: list | None,
                  deliveries: dict[str, Record] | None = None) -> Audit:
    audit = Audit()
    audit.failures.extend(rationale_issues(row["rationale"]))
    free_text = " ".join([row["rationale"], *[str(e.get("detail") or "") for e in cells["evidence_refs_json"]],
                          *[str(c.get("finding") or "") for c in cells["comparisons_json"]]])
    audit.failures.extend(f"wrong delivery label: {issue}" for issue in delivery_tag_issues(free_text, deliveries or {}))
    for ask in asks or []:
        if not isinstance(ask, dict):
            continue
        column = _FIELDS.get(ask.get("answered_in"))
        if column is None:
            continue
        value = row["rationale"].strip() if column == "rationale" else cells[column]
        if column != "allocations_json" and not value:
            audit.failures.append(f"the plan says '{ask.get('ask')}' is answered in {ask['answered_in']}, "
                                  "but that field is empty in the output")
    match = _CREATIVE_ASK.search(question)
    if match and not cells["creative_recommendations_json"]:
        audit.review.append(f"the question asks for a creative detail ('{match[0]}') but no creative "
                            "recommendation was given")
    return audit
