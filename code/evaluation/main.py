"""Independent checks of the published CSV contract.

Evidence, reasoning, and decision verdicts require the completed evaluator.
This module validates coverage, structure, and arithmetic without a model.
"""

import csv
from pathlib import Path

from campaign_agent.models import CaseFacts, Record
from campaign_agent.output import OUTPUT_COLUMNS, validate_row


def validate_submission(path: Path, cases: list[CaseFacts]) -> list[str]:
    expected = {case.case_id: case for case in cases}
    seen = set()
    issues = []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != list(OUTPUT_COLUMNS):
            return ["Output columns are missing or out of order"]
        for row in reader:
            case_id = row["case_id"]
            if case_id in seen:
                issues.append(f"{case_id}: duplicate case")
                continue
            seen.add(case_id)
            if case_id not in expected:
                issues.append(f"Unexpected case: {case_id!r}")
                continue
            try:
                validate_row(row, expected[case_id])
            except ValueError as error:
                issues.append(f"{case_id}: {error}")
    missing = expected.keys() - seen
    if missing:
        issues.append(f"Missing {len(missing)} case(s): {', '.join(sorted(missing))}")
    return issues


def evaluate_case(case: CaseFacts, row: dict[str, str], trace: Record, dataset: Path) -> Record:
    """Audit the full run against raw evidence and return one scored-case verdict."""
    raise NotImplementedError("evaluation: implement evidence, reasoning, and decision audits")
