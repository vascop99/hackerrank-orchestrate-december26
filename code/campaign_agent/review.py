"""Review a draft and return structured feedback for a bounded revision."""

from .models import CaseEvidence, CaseSpec, Plan, Record
from .trace import CaseTrace


def review_plan(
    spec: CaseSpec, evidence: CaseEvidence, plan: Plan, trace: CaseTrace
) -> list[Record]:
    """Return issues with a code, severity, target, evidence, and required change.

    Check whether the plan answers the request and its claims follow from the
    visible records. The workflow handles the separate CSV and budget checks.
    """
    raise NotImplementedError("review: implement checks for constraint and evidence grounding")
