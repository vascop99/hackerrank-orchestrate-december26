"""Reconcile reported decision metrics and verify the allocation's objective score."""

from decimal import Decimal, InvalidOperation

from campaign_agent.agent import CaseContext, ToolError
from campaign_agent.allocation import Pair, check_allocation_objective
from campaign_agent.models import CaseSpec, Record

from .reasoning import Audit


_METRIC_FIELDS = {
    "primary": ("name", "unit", "status", "value"),
    "secondary": ("name", "unit", "status", "value", "operator", "limit", "meets_limit"),
}
_COUNTS = ("numerator", "denominator")


def _equal_metric_field(field, claimed, known) -> bool:
    if field in {"value", "limit", *_COUNTS} and known is not None:
        return type(claimed) in (int, float, Decimal) and Decimal(str(claimed)) == Decimal(str(known))
    return type(claimed) is type(known) and claimed == known


def audit_decision_metrics(records: list[Record], metrics: list[Record], funded: dict[Pair, Decimal]) -> Audit:
    audit = Audit()
    expected = {(m["ad_variant_id"], m["scope"]["scope_id"]): m for m in metrics}
    seen: set[Pair] = set()
    for record in records:
        scope = record.get("scope")
        pair = record.get("ad_variant_id"), scope.get("scope_id") if isinstance(scope, dict) else None
        if not all(isinstance(part, str) for part in pair) or pair not in expected:
            audit.failures.append(f"decision metrics cite an unknown or ineligible ad and scope: {pair}")
            continue
        if pair in seen:
            audit.failures.append(f"duplicate decision metrics for {pair}")
            continue
        seen.add(pair)
        label = f"{pair[0]}/{pair[1]}"
        for kind, fields in _METRIC_FIELDS.items():
            reported = record.get(kind)
            if not isinstance(reported, dict):
                audit.failures.append(f"{label}: missing {kind} decision metric")
                continue
            required = (*fields, *(key for key in _COUNTS if key in reported and kind == "secondary"))
            for field in required:
                known = expected[pair][kind][field]
                if field not in reported:
                    audit.failures.append(f"{label}: missing {kind}.{field}")
                elif not _equal_metric_field(field, reported[field], known):
                    audit.failures.append(f"{label}: reported {kind}.{field} {reported[field]!r}; evidence gives {known}")
    for pair in sorted(funded.keys() - seen):
        audit.failures.append(f"funded pair {pair} is missing its decision metrics")
    return audit


def audit_allocation_decision(ctx: CaseContext, records: list[Record], funded: dict[Pair, Decimal],
                              instructions: Record | None) -> tuple[Audit, Audit]:
    """Replay recorded constraints and score the submitted amounts against the optimum."""
    audit = Audit()
    spec, metrics, blocked = CaseSpec(ctx.facts, {}), ctx.metrics, []
    try:
        if instructions is not None:
            spec, metrics, blocked, _ = ctx.allocation_inputs(instructions)
        issue = check_allocation_objective(spec, ctx.evidence, metrics, blocked, funded)
    except (ToolError, ValueError, KeyError, TypeError, InvalidOperation) as error:
        audit.failures.append(f"Could not verify the allocation under the recorded constraints: {error}")
    else:
        if issue and instructions is not None:
            audit.failures.append(issue)
        elif issue:
            audit.review.append(f"{issue}; verify any free-text constraints omitted from the run trace")
    return audit_decision_metrics(records, metrics, funded), audit
