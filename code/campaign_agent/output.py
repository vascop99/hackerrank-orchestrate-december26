"""Published CSV contract and deterministic plan validation."""

import csv
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .models import CaseFacts, Plan


OUTPUT_COLUMNS = (
    "case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
    "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale",
)
JSON_COLUMNS = tuple(name for name in OUTPUT_COLUMNS if name.endswith("_json"))


def _json_number(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Unsupported JSON value: {type(value).__name__}")


def _array_json(values: list[dict]) -> str:
    return json.dumps(values, separators=(",", ":"), ensure_ascii=False, default=_json_number, allow_nan=False)


def to_csv_row(plan: Plan) -> dict[str, str]:
    return {
        "case_id": plan.case_id,
        "allocations_json": _array_json([
            {"ad_variant_id": item.ad_id, "scope": {"scope_id": item.scope_id}, "allocation_usd": item.amount_usd}
            for item in plan.allocations
        ]),
        "unallocated_budget_usd": format(plan.unallocated_budget_usd, "f"),
        "decision_metrics_json": _array_json(plan.decision_metrics),
        "creative_recommendations_json": _array_json(plan.creative_recommendations),
        "comparisons_json": _array_json(plan.comparisons),
        "evidence_refs_json": _array_json(plan.evidence_refs),
        "rationale": plan.rationale,
    }


def _reject_json_constant(value: str):
    raise ValueError(f"Invalid JSON constant: {value}")


def validate_row(row: dict[str, str], case: CaseFacts) -> None:
    if set(row) != set(OUTPUT_COLUMNS) or any(row[key] is None for key in OUTPUT_COLUMNS):
        raise ValueError("Row does not match the output columns")
    if row["case_id"] != case.case_id:
        raise ValueError(f"Expected case {case.case_id}")
    if not row["rationale"].strip():
        raise ValueError("Missing rationale")

    cells = {}
    for column in JSON_COLUMNS:
        cell = row[column]
        if "\n" in cell or "\r" in cell:
            raise ValueError(f"{column} must be single-line JSON")
        values = json.loads(cell, parse_float=Decimal, parse_constant=_reject_json_constant)
        if not isinstance(values, list) or not all(isinstance(value, dict) for value in values):
            raise ValueError(f"{column} must contain an array of objects")
        cells[column] = values

    allocated = Decimal(0)
    seen = set()
    for item in cells["allocations_json"]:
        scope = item.get("scope")
        scope_id = scope.get("scope_id") if isinstance(scope, dict) else None
        ad_id = item.get("ad_variant_id")
        if not isinstance(ad_id, str) or not ad_id or not isinstance(scope_id, str) or not scope_id:
            raise ValueError("Allocations require an ad variant ID and a scope ID")
        key = (ad_id, scope_id)
        if key in seen:
            raise ValueError(f"Duplicate allocation for {key}")
        seen.add(key)
        amount = item.get("allocation_usd")
        if isinstance(amount, bool) or not isinstance(amount, (int, Decimal)) or amount <= 0:
            raise ValueError("Allocation must be a positive numeric USD amount")
        allocated += amount

    try:
        remaining = Decimal(row["unallocated_budget_usd"])
    except InvalidOperation as error:
        raise ValueError("Invalid unallocated budget") from error
    if not remaining.is_finite() or remaining < 0 or allocated + remaining != case.budget_usd:
        raise ValueError("Rollout plus the unallocated amount must equal the case budget")


def write_plans(path: Path, cases: list[CaseFacts], plans: list[Plan]) -> None:
    if len(cases) != len(plans):
        raise ValueError("Expected one plan for every input case")
    rows = [to_csv_row(plan) for plan in plans]
    for case, row in zip(cases, rows):
        validate_row(row, case)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
