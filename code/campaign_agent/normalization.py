"""Translate the free-text question into instructions for the solver."""

from pathlib import Path

from .models import CaseFacts, CaseSpec, Record
from .trace import CaseTrace


SKILLS_PATH = Path(__file__).resolve().parents[1] / "skills.md"


def normalize_request(
    facts: CaseFacts, brief: str, trace: CaseTrace, feedback: list[Record]
) -> CaseSpec:
    """Use skills.md, preserve CSV facts, and validate extracted instructions.

    The implementation should record the proposed specification and source quotes
    in the trace and flag any unresolved interpretation that affects allocation.
    """
    raise NotImplementedError("normalization: implement free-text CaseSpec extraction")
