"""Creative inspection and placement checks before allocation."""

from .evidence import EvidenceStore
from .models import CaseEvidence, CaseSpec, Record
from .trace import CaseTrace


def inspect_creative(
    spec: CaseSpec, evidence: CaseEvidence, store: EvidenceStore, trace: CaseTrace
) -> list[Record]:
    """Inspect relevant copy or media and return source-linked observations.

    Observations that affect eligibility should identify the exact ad, scope,
    approved requirement, and creative detail supporting the finding.
    """
    raise NotImplementedError("creative: implement evidence-based media and copy inspection")
