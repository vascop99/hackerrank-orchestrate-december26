"""Exact cent allocation with linear scores and nonnegative spending limits."""

from fractions import Fraction


Score = tuple[Fraction, Fraction]
SpendLimit = tuple[tuple[int, ...], int]
_ZERO: Score = (Fraction(0), Fraction(0))


def _score(amounts: list[Fraction], weights: list[Score]) -> Score:
    return (
        sum((amount * weight[0] for amount, weight in zip(amounts, weights)), Fraction(0)),
        sum((amount * weight[1] for amount, weight in zip(amounts, weights)), Fraction(0)),
    )


def _relax(
    weights: list[Score], limits: list[SpendLimit], lower: list[int], upper: list[int]
) -> list[Fraction] | None:
    """Solve the continuous relaxation by primal simplex with a slack basis."""
    width = len(weights)
    if any(lo > hi for lo, hi in zip(lower, upper)):
        return None
    constraints = limits + [((column,), bound) for column, bound in enumerate(upper)]
    row_count = len(constraints)
    basis = list(range(width, width + row_count))
    tableau = []
    for row_index, (columns, bound) in enumerate(constraints):
        remainder = bound - sum(lower[column] for column in columns)
        if remainder < 0:
            return None
        row = [Fraction(0)] * (width + row_count + 1)
        for column in columns:
            row[column] = Fraction(1)
        row[basis[row_index]] = Fraction(1)
        row[-1] = Fraction(remainder)
        tableau.append(row)

    reduced = [(-first, -second) for first, second in weights] + [_ZERO] * row_count
    while True:
        # Lowest-index entering and leaving variables keep degenerate pivots deterministic.
        entering = next((index for index, value in enumerate(reduced) if value < _ZERO), None)
        if entering is None:
            break
        leaving = min(
            (index for index, row in enumerate(tableau) if row[entering] > 0),
            key=lambda index: (tableau[index][-1] / tableau[index][entering], basis[index]),
        )
        pivot = tableau[leaving]
        divisor = pivot[entering]
        pivot = [value / divisor for value in pivot]
        tableau[leaving] = pivot
        basis[leaving] = entering
        for index, row in enumerate(tableau):
            if index != leaving and row[entering]:
                factor = row[entering]
                tableau[index] = [value - factor * step for value, step in zip(row, pivot)]
        first, second = reduced[entering]
        reduced = [
            (a - first * step, b - second * step)
            for (a, b), step in zip(reduced, pivot[:-1])
        ]

    amounts = [Fraction(bound) for bound in lower]
    for column, row in zip(basis, tableau):
        if column < width:
            amounts[column] += row[-1]
    return amounts


def solve_amounts(weights: list[Score], limits: list[SpendLimit], caps: list[int]) -> list[int]:
    """Maximize a lexicographic score over whole cents, including overlapping caps."""
    best = [0] * len(weights)
    best_score = _ZERO
    pending = [(best, caps)]
    while pending:
        lower, upper = pending.pop()
        amounts = _relax(weights, limits, lower, upper)
        if amounts is None:
            continue
        score = _score(amounts, weights)
        if score <= best_score:
            continue
        fractional = next((index for index, value in enumerate(amounts) if value.denominator != 1), None)
        if fractional is None:
            best = [int(value) for value in amounts]
            best_score = score
            continue
        floor = int(amounts[fractional])
        high_lower = lower.copy()
        high_lower[fractional] = floor + 1
        low_upper = upper.copy()
        low_upper[fractional] = floor
        pending.append((high_lower, upper))
        pending.append((lower, low_upper))
    return best
