"""Shared contracts for request facts, evidence, and plans."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any


Record = dict[str, Any]


@dataclass(frozen=True)
class SecondaryLimit:
    metric: str
    operator: str
    value_pct: Decimal


@dataclass(frozen=True)
class CaseFacts:
    case_id: str
    campaign_id: str
    question: str
    as_of: date
    decision_deadline: date | None
    budget_usd: Decimal
    objective: str
    success_event: str
    secondary_limit: SecondaryLimit
    outcome_value_usd: Decimal | None = None
    incentive_cost_usd: Decimal | None = None


@dataclass(frozen=True)
class CaseSpec:
    facts: CaseFacts
    instructions: Record


@dataclass(frozen=True)
class CaseEvidence:
    brief: str
    scopes: list[Record]
    deliveries: list[Record]
    outcomes: list[Record]
    secondary: list[Record]
    limits: list[Record]
    comparisons: list[Record]
    video_segments: list[Record]


@dataclass(frozen=True)
class Allocation:
    ad_id: str
    scope_id: str
    amount_usd: Decimal


@dataclass(frozen=True)
class Plan:
    case_id: str
    allocations: list[Allocation]
    unallocated_budget_usd: Decimal
    decision_metrics: list[Record] = field(default_factory=list)
    creative_recommendations: list[Record] = field(default_factory=list)
    comparisons: list[Record] = field(default_factory=list)
    evidence_refs: list[Record] = field(default_factory=list)
    rationale: str = ""


def read_requests(path: Path) -> list[CaseFacts]:
    """Read official request facts without deriving rules from the prose."""
    def optional_money(value: str) -> Decimal | None:
        return Decimal(value) if value else None

    cases = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            case_id = row["case_id"]
            if not case_id or case_id in seen:
                raise ValueError(f"Missing or duplicate case ID: {case_id!r}")
            seen.add(case_id)
            cases.append(CaseFacts(
                case_id=case_id,
                campaign_id=row["campaign_id"],
                question=row["question"],
                as_of=date.fromisoformat(row["as_of"]),
                decision_deadline=date.fromisoformat(row["decision_deadline"]) if row["decision_deadline"] else None,
                budget_usd=Decimal(row["budget_usd"]),
                objective=row["objective"],
                success_event=row["success_event"],
                secondary_limit=SecondaryLimit(
                    row["secondary_metric"], row["secondary_operator"], Decimal(row["secondary_limit_pct"])
                ),
                outcome_value_usd=optional_money(row["outcome_value_usd"]),
                incentive_cost_usd=optional_money(row["incentive_cost_usd"]),
            ))
    return cases
