"""Derive test obligations from the request and verify proposed comparisons."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .metrics import latest_snapshot, snapshot_status
from .models import CaseEvidence, CaseFacts, Record


_SENTENCES = re.compile(r"(?<=[.!?])\s+")
_SETTLED_ZERO = re.compile(
    r"\b(?:test|experiment|comparison)\s+for\s+(ad_\d+)\s+only if\s+"
    r"(?:the\s+)?current cohort has a settled count of (?:zero|0)\b",
    re.IGNORECASE,
)
_OPTIONAL = re.compile(
    r"\bif\s+(?:needed|useful|warranted|appropriate|it addresses the question|we test)\b", re.IGNORECASE
)
_DESIGN = r"(?:test(?![- ](?:drives?|mode|results?)\b)|experiment|comparison|follow-up|a/b design)"
_REQUEST = re.compile(
    rf"\b(?:propose|recommend|design|draft|sketch|specify|give|suggest|outline|plan)\s+"
    rf"(?:a|an|one|the)\s+(?:(?!(?:completed|past|historical|existing)\b)[\w/-]+\s+){{0,6}}{_DESIGN}\b"
    rf"|\b(?:how would you test|what to test next|what a/b test would)\b"
    rf"|\b(?:price the|balance can buy the|run a meaningful)\s+(?:[\w/-]+\s+){{1,5}}{_DESIGN}\b"
    rf"|\bneeds\b[^.!?]*\band an a/b design\b"
    rf"|\bwrite a testable sentence\b[^.!?]*\bjustify switching\b",
    re.IGNORECASE,
)
_PRICING = re.compile(
    rf"\$\d+(?:\.\d+)?(?:-per-arm|\s+(?:of media\s+)?(?:per|for each) arm)\b"
    rf"|\b(?:price the|balance can buy the)\s+(?:[\w/-]+\s+){{0,5}}{_DESIGN}\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class TestRequirement:
    mode: Literal["required", "conditional", "optional", "not_requested"]
    source_text: str | None = None
    condition_ad_id: str | None = None
    condition_met: bool | None = None
    budget_check_required: bool = False


def _current_cohort_settled_at_zero(facts: CaseFacts, evidence: CaseEvidence, ad_id: str) -> bool | None:
    cutoff = facts.as_of.isoformat()
    deliveries = [
        row for row in evidence.deliveries if row["ad_id"] == ad_id and row["delivery_date"] <= cutoff
    ]
    if not deliveries:
        return None
    current_date = max(row["delivery_date"] for row in deliveries)
    visible = [row for row in evidence.outcomes if row["reported_on"] <= cutoff]
    snapshots = [
        latest_snapshot(visible, "event", facts.success_event, row["delivery_id"])
        for row in deliveries if row["delivery_date"] == current_date
    ]
    if any(snapshot_status(row, "count", cutoff) != "confirmed" for row in snapshots):
        return None
    return all(row is not None and row["count"] == 0 for row in snapshots)


def derive_test_requirement(facts: CaseFacts, evidence: CaseEvidence) -> TestRequirement:
    """Recognize explicit request phrasing and the dataset's settled-zero condition.

    Open-ended or ambiguous wording stays advisory. The model still reads the
    full question and can propose a test when useful.
    """
    sentences = _SENTENCES.split(facts.question.strip())
    priced = bool(_PRICING.search(facts.question))
    for sentence in sentences:
        settled_zero = _SETTLED_ZERO.search(sentence)
        if settled_zero:
            ad_id = settled_zero[1].lower()
            condition_met = _current_cohort_settled_at_zero(facts, evidence, ad_id)
            return TestRequirement("conditional", sentence, ad_id, condition_met, priced)

    optional = None
    for sentence in sentences:
        if not _REQUEST.search(sentence):
            continue
        if not _OPTIONAL.search(sentence) and not re.search(r"\bonly if\b", sentence, re.IGNORECASE):
            return TestRequirement("required", sentence, budget_check_required=priced)
        optional = optional or sentence
    if optional:
        return TestRequirement("optional", optional, budget_check_required=priced)
    return TestRequirement("not_requested")


def check_test_proposals(requirement: TestRequirement, comparisons: list[Record]) -> list[str]:
    """Check request coverage and basic design while allowing infeasible tests."""
    proposals = [item for item in comparisons if item.get("status") == "proposed"]
    required = requirement.mode == "required" or requirement.condition_met is True
    if required and not proposals:
        return [f'The client requested a test but the plan omits it. Add a proposed comparison for: "{requirement.source_text}"']
    if proposals and requirement.mode == "conditional" and requirement.condition_met is not True:
        return [f'The request allows this test only after a confirmed zero, which is not established: "{requirement.source_text}"']

    errors = []
    for proposal in proposals:
        if proposal.get("comparison_id") is not None:
            errors.append("A proposed comparison must have a null comparison_id")
        arms = proposal.get("arms")
        if (not _nonempty_strings(arms) or len(arms) != 2
                or arms[0].strip().casefold() == arms[1].strip().casefold()):
            errors.append("A proposed comparison needs two distinct, nonempty arms")
        for field in ("varied", "held_fixed"):
            if not _nonempty_strings(proposal.get(field)):
                errors.append(f"A proposed comparison needs nonempty {field}")
        decision_rule = proposal.get("decision_rule")
        if not isinstance(decision_rule, str) or not decision_rule.strip():
            errors.append("A proposed comparison needs a decision rule")
        if requirement.budget_check_required and (
            proposal.get("estimated_cost_usd") is None or proposal.get("available_for_test_usd") is None
            or not isinstance(proposal.get("fits_budget"), bool)
        ):
            errors.append("The client requested test pricing. Include the estimated cost, post-rollout balance, and fits_budget")
    return errors


def _nonempty_strings(value) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(item, str) and item.strip() for item in value)
