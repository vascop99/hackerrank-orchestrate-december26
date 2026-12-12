"""Run independent cases and bound the draft review loop."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from typing import Callable, TypeVar

from .allocation import choose_allocations
from .comparisons import analyze_completed, assess_proposed_tests
from .creative import inspect_creative
from .evidence import EvidenceStore
from .metrics import calculate_metrics
from .models import CaseEvidence, CaseFacts, Plan, Record
from .normalization import normalize_request
from .output import to_csv_row, validate_row
from .planning import propose_plan
from .review import review_plan
from .trace import CaseTrace

Result = TypeVar("Result")


def run_cases(action: Callable[[CaseFacts], Result], cases: list[CaseFacts], workers: int) -> list[Result]:
    if workers < 1:
        raise ValueError("Workers must be positive")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(action, cases))


def evidence_summary(evidence: CaseEvidence) -> Record:
    return {
        "scopes": len(evidence.scopes),
        "deliveries": len(evidence.deliveries),
        "outcome_snapshots": len(evidence.outcomes),
        "secondary_snapshots": len(evidence.secondary),
        "ad_limits": len(evidence.limits),
        "comparison_memberships": len(evidence.comparisons),
        "video_segment_reports": len(evidence.video_segments),
    }


def record_evidence(trace: CaseTrace, evidence: CaseEvidence, attempt: int) -> None:
    trace.record(
        "evidence",
        attempt=attempt,
        **evidence_summary(evidence),
        source_ids={
            "scope": [row["scope_id"] for row in evidence.scopes],
            "delivery": [row["delivery_id"] for row in evidence.deliveries],
            "outcome_report": [row["report_id"] for row in evidence.outcomes],
            "secondary_report": [row["report_id"] for row in evidence.secondary],
            "ad_limit": [row["limit_id"] for row in evidence.limits],
            "comparison": sorted({row["comparison_id"] for row in evidence.comparisons}),
            "video_segment": [row["segment_report_id"] for row in evidence.video_segments],
        },
    )


def run_case(store: EvidenceStore, case: CaseFacts) -> tuple[Plan, CaseTrace]:
    trace = CaseTrace(case.case_id)
    trace.record("request", facts=asdict(case))
    brief = store.get_brief(case.campaign_id)
    feedback: list[Record] = []

    for attempt in range(2):
        spec = normalize_request(case, brief, trace, feedback)
        if spec.facts != case:
            raise ValueError(f"{case.case_id}: normalization altered the request facts")
        trace.record("case_spec", attempt=attempt, instructions=spec.instructions)
        evidence = store.for_case(case)
        record_evidence(trace, evidence, attempt)
        metrics = calculate_metrics(spec, evidence)
        completed = analyze_completed(spec, evidence, trace)
        creative = inspect_creative(spec, evidence, store, trace)
        allocations = choose_allocations(spec, evidence, metrics, completed, creative)
        draft = propose_plan(spec, evidence, allocations, metrics, completed, creative, feedback, trace)
        if any(item.get("status") == "proposed" for item in draft.comparisons):
            draft = assess_proposed_tests(spec, draft)
        trace.record("draft", attempt=attempt, plan=asdict(draft))

        try:
            if draft.allocations != allocations:
                raise ValueError("Draft changed the deterministic allocation")
            validate_row(to_csv_row(draft), case)
        except ValueError as error:
            feedback = [{"code": "INVALID_PLAN", "severity": "blocking", "required_change": str(error)}]
        else:
            feedback = review_plan(spec, evidence, draft, trace)

        trace.record("review", attempt=attempt, issues=feedback)
        if not any(issue.get("severity") == "blocking" for issue in feedback):
            return draft, trace

    raise ValueError(f"{case.case_id}: blocking issues after one revision: {feedback}")
