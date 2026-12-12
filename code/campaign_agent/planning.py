"""Compose a plan from computed allocations and source-linked evidence."""

from .models import Allocation, CaseEvidence, CaseSpec, Plan, Record
from .trace import CaseTrace


def propose_plan(
    spec: CaseSpec,
    evidence: CaseEvidence,
    allocations: list[Allocation],
    metrics: list[Record],
    completed: list[Record],
    creative: list[Record],
    feedback: list[Record],
    trace: CaseTrace,
) -> Plan:
    """Explain the allocation and propose any requested creative edit or test.

    Keep generated prose tied to source IDs. For a test, specify the arms,
    controlled factors, and decision rule using both case metrics.
    """
    raise NotImplementedError("planning: implement evidence-linked plan and test generation")
