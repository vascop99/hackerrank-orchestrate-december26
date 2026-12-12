"""Completed A/B evidence and feasibility checks for proposed tests."""

from .models import CaseEvidence, CaseSpec, Plan, Record
from .trace import CaseTrace


def analyze_completed(
    spec: CaseSpec, evidence: CaseEvidence, trace: CaseTrace
) -> list[Record]:
    """Reconstruct all arms and limit findings to what the design supports."""
    raise NotImplementedError("comparisons: implement reconstruction and interpretation of completed tests")


def assess_proposed_tests(spec: CaseSpec, plan: Plan) -> Plan:
    """Populate applicable test cost and deadline fields using the post-rollout balance."""
    raise NotImplementedError("comparisons: implement proposed test price and deadline checks")
