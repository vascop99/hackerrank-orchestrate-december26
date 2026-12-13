"""Deterministic allocation over eligible and supported ad–scope pairs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from itertools import combinations
from operator import eq, ge, gt, le, lt

from .models import Allocation, CaseEvidence, CaseSpec, Record
from .optimizer import Score, SpendLimit, solve_amounts


Pair = tuple[str, str]
_OPERATORS = {"<": lt, "<=": le, "=": eq, "==": eq, ">=": ge, ">": gt}
_OBJECTIVES = {"cost_per_outcome", "max_confirmed_outcomes", "net_value"}


@dataclass(frozen=True)
class Candidate:
    pair: Pair
    rate: Fraction  # qualifying outcomes per cent of spend
    value_per_outcome: Fraction  # cents, after applicable incentive, used for net value only
    cap: int
    capacity: int | None


@dataclass(frozen=True)
class AllocationProblem:
    objective: str
    spend_first: bool
    candidates: list[Candidate]
    limits: list[SpendLimit]
    booking: Record | None
    ad_limits: dict


def _number(value) -> Fraction:
    try:
        return Fraction(Decimal(str(value)))
    except (InvalidOperation, ValueError, OverflowError) as error:
        raise ValueError(f"Expected a finite numeric value, got {value!r}") from error


def _cents(value) -> int:
    cents = _number(value) * 100
    if cents < 0 or cents.denominator != 1:
        raise ValueError(f"Expected a nonnegative USD amount in whole cents, got {value!r}")
    return int(cents)


def _pair(row: Record) -> Pair:
    return row["ad_variant_id"], row["scope"]["scope_id"]


def _dated_limits(rows, key, as_of: date, rollout_on: date) -> dict:
    latest = {}
    for row in rows:
        reported = date.fromisoformat(row["reported_on"]) if row.get("reported_on") else date.min
        effective = date.fromisoformat(row["effective_on"]) if row.get("effective_on") else reported
        if reported > as_of or effective > rollout_on:
            continue
        group = key(row)
        version = effective, reported
        if group not in latest or version > latest[group][0]:
            latest[group] = version, [row]
        elif version == latest[group][0]:
            latest[group][1].append(row)
    return {group: versions for group, (_, versions) in latest.items()}


def _secondary_passes(metric: Record, spec: CaseSpec) -> bool:
    secondary = metric["secondary"]
    rule = spec.facts.secondary_limit
    if secondary["status"] != "confirmed" or secondary["name"] != rule.metric:
        return False
    numerator, denominator = secondary.get("numerator"), secondary.get("denominator")
    if denominator is not None and _number(denominator) <= 0:
        return False
    if numerator is not None and denominator is not None:
        rate = 100 * _number(numerator) / _number(denominator)
    elif secondary.get("value") is not None and secondary.get("meets_limit") is not False:
        rate = _number(secondary["value"])
    else:
        return False
    return _OPERATORS[rule.operator](rate, Fraction(rule.value_pct))


def _outcome_rate(metric: Record) -> Fraction:
    count, spend = metric.get("qualifying_outcomes"), metric.get("spend_usd")
    if count is not None and spend is not None:
        spend_cents = _number(spend) * 100
        return _number(count) / spend_cents if spend_cents > 0 else Fraction(0)
    primary = metric["primary"]
    if primary["name"] == "cost_per_outcome" and primary.get("value") is not None:
        cost = _number(primary["value"])
        return 1 / (cost * 100) if cost > 0 else Fraction(0)
    return Fraction(0)


def _candidates(
    spec: CaseSpec, evidence: CaseEvidence, metrics: list[Record], blocked: set[Pair],
    scopes: dict[str, Record], ad_limits: dict, budget: int,
) -> list[Candidate]:
    facts = spec.facts
    rollout = spec.instructions.get("rollout", {})
    minimum = rollout.get("min_confirmed_outcomes", 0)
    allowed_ads = rollout.get("ad_ids")
    # A peer or a report from another campaign cannot be funded, even if it has metrics.
    observed = {
        (row["ad_id"], row["scope_id"]) for row in evidence.deliveries
        if row["ad_source"] == "campaign" and row["campaign_id"] == facts.campaign_id
        and date.fromisoformat(row["delivery_date"]) <= facts.as_of
    }
    seen = set()
    result = []
    for metric in metrics:
        pair = _pair(metric)
        if pair not in observed or pair in blocked or pair[1] not in scopes:
            continue
        if allowed_ads is not None and pair[0] not in allowed_ads:
            continue
        if pair in seen:
            raise ValueError(f"Expected one metric record per candidate: {pair}")
        seen.add(pair)
        if metric["primary"]["status"] != "confirmed" or not _secondary_passes(metric, spec):
            continue
        count = metric.get("qualifying_outcomes")
        if minimum and (count is None or _number(count) < minimum):
            continue
        rate = _outcome_rate(metric)
        if rate <= 0:
            continue

        per_outcome = Fraction(0)
        if facts.objective == "net_value":
            value = metric.get("outcome_value_usd", facts.outcome_value_usd)
            incentive = metric.get("incentive_cost_usd", facts.incentive_cost_usd)
            if value is None:
                continue
            per_outcome = (_number(value) - _number(0 if incentive is None else incentive)) * 100
            if rate * per_outcome <= 1:
                continue

        terms = ad_limits.get(pair, [])
        spend_caps = [_cents(row["max_spend_usd"]) for row in terms if row.get("max_spend_usd") is not None]
        capacity = min(
            (int(row["remaining_capacity"]) for row in terms if row.get("remaining_capacity") is not None),
            default=None,
        )
        cap = min([budget, *spend_caps])
        if cap > 0 and capacity != 0:
            result.append(Candidate(pair, rate, per_outcome, cap, capacity))
    return sorted(result, key=lambda candidate: candidate.pair)


def _spend_limits(
    candidates: list[Candidate], scopes: dict[str, Record], shared_caps: dict, budget: int
) -> list[SpendLimit]:
    limits: list[SpendLimit] = [(tuple(range(len(candidates))), budget)]
    for scope_id, scope in sorted(scopes.items()):
        cap = scope.get("max_spend_usd")
        columns = tuple(index for index, item in enumerate(candidates) if item.pair[1] == scope_id)
        if cap is not None and columns:
            limits.append((columns, _cents(cap)))
    for (ad_ids, scope_ids), versions in sorted(shared_caps.items()):
        columns = tuple(
            index for index, item in enumerate(candidates)
            if (not ad_ids or item.pair[0] in ad_ids) and (not scope_ids or item.pair[1] in scope_ids)
        )
        if columns:
            limits.append((columns, min(_cents(row["max_spend_usd"]) for row in versions)))
    return limits


def _weight(objective: str, candidate: Candidate, spend_first: bool) -> Score:
    value = candidate.rate * candidate.value_per_outcome - 1 if objective == "net_value" else candidate.rate
    return (Fraction(1), value) if spend_first else (value, Fraction(-1))


def _quote_prices(booking: Record, ad_limits: dict) -> dict[Pair, int]:
    prices = {}
    for quote in booking["quotes"]:
        pair = _pair(quote)
        if pair in prices:
            raise ValueError(f"Duplicate block quote for {pair}")
        if quote.get("amount_usd") is not None:
            prices[pair] = _cents(quote["amount_usd"])
        else:
            match = next((row for row in ad_limits.get(pair, []) if row["limit_id"] == quote["limit_id"]), None)
            if match is not None and match.get("max_spend_usd") is not None:
                prices[pair] = _cents(match["max_spend_usd"])
    return prices


def _choose_blocks(
    objective: str, candidates: list[Candidate], limits: list[SpendLimit], booking: Record,
    ad_limits: dict, spend_first: bool,
) -> list[int]:
    prices = _quote_prices(booking, ad_limits)
    choices = []
    for index, candidate in enumerate(candidates):
        price = prices.get(candidate.pair, 0)
        if not 0 < price <= candidate.cap:
            continue
        outcomes = int(candidate.rate * price)
        if outcomes <= 0 or (candidate.capacity is not None and outcomes > candidate.capacity):
            continue
        score = Fraction(outcomes)
        if objective == "net_value":
            score = score * candidate.value_per_outcome - price
        if score > 0:
            choices.append((index, price, score))

    best = [0] * len(candidates)
    best_score = (Fraction(0), 0)
    for count in range(1, min(len(choices), booking["max_blocks"]) + 1):
        for selected in combinations(choices, count):
            amounts = [0] * len(candidates)
            for index, price, _ in selected:
                amounts[index] = price
            if any(sum(amounts[index] for index in columns) > cap for columns, cap in limits):
                continue
            total = sum(amounts)
            value = sum(item[2] for item in selected)
            score = (Fraction(total), value) if spend_first else (value, -total)
            if score > best_score:
                best, best_score = amounts, score
    return best


def _allocation_problem(
    spec: CaseSpec,
    evidence: CaseEvidence,
    metrics: list[Record],
    blocked: set[Pair],
) -> AllocationProblem:
    facts = spec.facts
    if facts.objective not in _OBJECTIVES:
        raise ValueError(f"Unsupported allocation objective: {facts.objective}")
    if facts.secondary_limit.operator not in _OPERATORS:
        raise ValueError(f"Unsupported secondary operator: {facts.secondary_limit.operator}")
    rollout = spec.instructions.get("rollout", {})
    policy = rollout.get("spending_policy")
    if policy not in (None, "fill_supported_rollout_up_to_signed_cap"):
        raise ValueError(f"Unsupported rollout spending policy: {policy}")
    # Cost efficiency among supported spend avoids the trivial tiny-spend solution.
    spend_first = policy is not None or facts.objective == "cost_per_outcome"
    test = spec.instructions.get("test") or {}
    if test.get("budget_policy") == "reserve" and test.get("reserve_usd") is None:
        raise ValueError("An explicit test reservation requires test.reserve_usd")
    reservation = _cents(test["reserve_usd"]) if test.get("budget_policy") == "reserve" else 0
    budget = max(0, _cents(facts.budget_usd) - reservation)
    rollout_on = date.fromisoformat(rollout["effective_on"]) if rollout.get("effective_on") else facts.as_of
    region = rollout.get("scope_filter", {}).get("region_label")
    allowed_scopes = rollout.get("scope_filter", {}).get("scope_ids")
    case_scopes = [row for row in evidence.scopes if row["case_id"] == facts.case_id]
    if allowed_scopes is not None:
        region = None  # exact scope IDs decide; the label is only descriptive
    elif region is not None and not any((row.get("region") or "").casefold() == region.casefold() for row in case_scopes):
        known = sorted({row.get("region") or "" for row in case_scopes} - {""})
        raise ValueError(f"region_label {region!r} matches no scope of this case; use one of {known} or list scope_ids")
    scopes = {
        row["scope_id"]: row for row in evidence.scopes
        if row["case_id"] == facts.case_id and row["eligible"] == 1
        and (region is None or (row.get("region") or "").casefold() == region.casefold())
        and (allowed_scopes is None or row["scope_id"] in allowed_scopes)
    }
    ad_limits = _dated_limits(evidence.limits, lambda row: (row["ad_id"], row["scope_id"]), facts.as_of, rollout_on)
    shared_caps = _dated_limits(
        rollout.get("shared_caps", []),
        lambda row: (tuple(sorted(set(row.get("ad_ids", [])))), tuple(sorted(set(row.get("scope_ids", []))))),
        facts.as_of, rollout_on,
    )
    candidates = _candidates(spec, evidence, metrics, blocked, scopes, ad_limits, budget)
    limits = _spend_limits(candidates, scopes, shared_caps, budget)
    booking = rollout.get("booking")
    if candidates and booking is not None and booking["allow_partial_blocks"] is not False:
        raise ValueError("Booking rules require explicit whole blocks")
    return AllocationProblem(facts.objective, spend_first, candidates, limits, booking, ad_limits)


def _continuous_cap(candidate: Candidate) -> int:
    if candidate.capacity is None:
        return candidate.cap
    return min(candidate.cap, int(candidate.capacity / candidate.rate))


def _solve(problem: AllocationProblem) -> list[int]:
    if not problem.candidates:
        return []
    if problem.booking is not None:
        return _choose_blocks(problem.objective, problem.candidates, problem.limits, problem.booking,
                              problem.ad_limits, problem.spend_first)
    weights = [_weight(problem.objective, item, problem.spend_first) for item in problem.candidates]
    return solve_amounts(weights, problem.limits, [_continuous_cap(item) for item in problem.candidates])


def _blocked_pairs(findings: list[Record]) -> set[Pair]:
    return {_pair(row) for row in findings if row.get("eligible_for_rollout") is False}


def choose_allocations(
    spec: CaseSpec, evidence: CaseEvidence, metrics: list[Record], completed: list[Record], creative: list[Record],
) -> list[Allocation]:
    """Fund supported pairs within the case's normalized rollout constraints."""
    problem = _allocation_problem(spec, evidence, metrics, _blocked_pairs([*creative, *completed]))
    return [
        Allocation(*item.pair, Decimal(cents) / 100)
        for item, cents in zip(problem.candidates, _solve(problem)) if cents > 0
    ]


def check_allocation_objective(
    spec: CaseSpec, evidence: CaseEvidence, metrics: list[Record], blocked: list[Record], funded: dict[Pair, Decimal],
) -> str | None:
    """Check feasibility and compare a submitted allocation's score with the optimum, allowing ties."""
    problem = _allocation_problem(spec, evidence, metrics, _blocked_pairs(blocked))
    unsupported = funded.keys() - {candidate.pair for candidate in problem.candidates}
    if unsupported:
        return f"allocation funds a pair outside the eligible candidates under the recorded constraints: {sorted(unsupported)}"
    amounts = [_cents(funded.get(candidate.pair, 0)) for candidate in problem.candidates]
    if any(sum(amounts[index] for index in columns) > cap for columns, cap in problem.limits):
        return "allocation exceeds a case, scope, reservation, or shared spending limit under the recorded constraints"
    if problem.booking is not None:
        prices = _quote_prices(problem.booking, problem.ad_limits)
        if sum(amount > 0 for amount in amounts) > problem.booking["max_blocks"]:
            return "allocation books more blocks than the recorded constraints allow"
        for candidate, amount in zip(problem.candidates, amounts):
            if not amount:
                continue
            outcomes = int(candidate.rate * amount)
            if (prices.get(candidate.pair) != amount or amount > candidate.cap or outcomes <= 0
                    or (candidate.capacity is not None and outcomes > candidate.capacity)):
                return f"allocation for {candidate.pair} violates the whole-block quote or remaining capacity"
    elif any(amount > _continuous_cap(candidate) for candidate, amount in zip(problem.candidates, amounts)):
        return "allocation exceeds an ad limit or remaining outcome capacity under the recorded constraints"

    def score(budget: list[int]) -> Score:
        total, result = sum(budget), Fraction(0)
        for candidate, amount in zip(problem.candidates, budget):
            outcomes = candidate.rate * amount
            if problem.booking is not None:
                outcomes = int(outcomes)
            result += outcomes * candidate.value_per_outcome - amount if problem.objective == "net_value" else outcomes
        return (Fraction(total), result) if problem.spend_first else (result, Fraction(-total))

    optimum = _solve(problem)
    if score(amounts) < score(optimum):
        return f"allocation is suboptimal for {spec.facts.objective} under the recorded constraints"
    return None
