"""Deterministic metric calculations over cutoff-filtered evidence."""

from .models import CaseEvidence, CaseSpec, Record


def calculate_metrics(spec: CaseSpec, evidence: CaseEvidence) -> list[Record]:
    """Resolve snapshots and compute primary and secondary values by ad and scope.

    Preserve counts and provenance. Distinguish pending results from measured
    zeros and pool compatible cohorts using their counts and denominators.
    """
    raise NotImplementedError("metrics: implement snapshot selection and cohort calculations")
