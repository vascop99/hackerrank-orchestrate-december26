"""Deterministic allocation over eligible and supported ad–scope pairs."""

from .models import Allocation, CaseEvidence, CaseSpec, Record


def choose_allocations(
    spec: CaseSpec,
    evidence: CaseEvidence,
    metrics: list[Record],
    completed: list[Record],
    creative: list[Record],
) -> list[Allocation]:
    """Use the case objective, dated caps, eligibility, and booking rules.

    Keep the total budget, shared scope caps, ad caps, and indivisible booking
    constraints in the same solve so one placement cannot overspend another.
    """
    raise NotImplementedError("allocation: implement candidate filtering and optimization")
