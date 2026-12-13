"""Extract explicit test terms from the request and its visible signed records."""

import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from .models import CaseFacts, Record


_MONTHS = {month.lower(): number for number, month in enumerate(calendar.month_name) if month}
_DATE = r"(?:\d{4}-\d{2}-\d{2}|(?:" + "|".join(_MONTHS) + r")\s+\d{1,2}(?:,\s*\d{4})?)"
_DEADLINE = re.compile(rf"\b(?:by|review is on|result deadline is)\s+(?P<date>{_DATE})\b", re.I)
_RESULT_WORDS = re.compile(r"\b(?:arms? can (?:settle|report)|result|readout|review is on)\b", re.I)
_START = re.compile(rf"\b(?:test slot is|begins|start)\s+(?P<date>{_DATE})\b", re.I)
_PRICE = re.compile(r"\$(\d+(?:\.\d+)?)(?:-per-arm|\s+(?:of media\s+)?(?:per|for each) arm)\b", re.I)
_FEE = re.compile(r"(?:\$(\d+(?:\.\d+)?)\s+(?:setup fee|once)\b|\bsetup (?:is|costs) \$(\d+(?:\.\d+)?))", re.I)
_COUNTS = {name: index for index, name in enumerate(("zero", "one", "two", "three", "four", "five", "six", "seven"))}
_LAG = re.compile(r"\ballow (\d+|" + "|".join(_COUNTS) + r") (?:more )?days? after delivery\b", re.I)
_UNSIGNED = re.compile(r"\b(?:provisional|unsigned|not yet approved|pending approval)\b", re.I)


def _date(value: str, as_of: date) -> date:
    if value[0].isdigit():
        return date.fromisoformat(value)
    month, day, *year = value.lower().replace(",", " ").split()
    candidate = date(int(year[0]) if year else as_of.year, _MONTHS[month], int(day))
    if not year and candidate < as_of - timedelta(days=180):
        candidate = candidate.replace(year=candidate.year + 1)
    return candidate


def _integer(pattern: str, text: str) -> int | None:
    match = re.search(pattern, text, re.I)
    return int(match[1]) if match else None


def _cost(text: str) -> Decimal | None:
    price = _PRICE.search(text)
    if not price:
        return None
    fee = _FEE.search(text)
    return 2 * Decimal(price[1]) + (Decimal(fee[1] or fee[2]) if fee else Decimal(0))


@dataclass(frozen=True)
class TestQuote:
    source_id: str
    slot: str | None
    cost: Decimal
    start: date
    per_arm: int
    available_per_arm: int
    per_arm_per_day: int
    reporting_days: int

    @property
    def result_date(self) -> date | None:
        if self.available_per_arm < self.per_arm or self.per_arm_per_day <= 0:
            return None
        delivery_days = (self.per_arm + self.per_arm_per_day - 1) // self.per_arm_per_day
        return self.start + timedelta(days=delivery_days + self.reporting_days)


@dataclass(frozen=True)
class TestTerms:
    deadline: date | None
    requested_cost: Decimal | None
    quotes: tuple[TestQuote, ...]


def _quotes(row: Record, as_of: date) -> list[TestQuote]:
    text = row["reason"]
    start, lag = _START.search(text), _LAG.search(text)
    if not start or not lag:
        return []
    start_on = _date(start["date"], as_of)
    days = lag[1].lower()
    reporting_days = int(days) if days.isdigit() else _COUNTS[days]
    source = row["limit_id"]
    cost = _cost(text)
    if cost is not None:
        needed = _integer(r"\b(?:each arm must book|the slot takes) (\d+)\b", text)
        available = _integer(r"\b(\d+) available per arm", text)
        daily = _integer(r"\b(\d+) (?:assigned )?per arm (?:per day|each day)", text)
        if None not in (needed, available, daily):
            return [TestQuote(source, None, cost, start_on, needed, available, daily, reporting_days)]

    quotes = []
    for slot in re.finditer(r"\b(Standard|Accelerated) costs \$(\d+(?:\.\d+)?) total, ([^.]+)\.", text, re.I):
        terms = slot[3]
        needed = _integer(r"\bneeds (\d+)", terms)
        available = _integer(r"\bhas (\d+)", terms)
        daily = _integer(r"\b(?:can deliver|delivers) (\d+) per arm per day", terms)
        if None not in (needed, available, daily):
            quotes.append(TestQuote(source, slot[1].lower(), Decimal(slot[2]), start_on,
                                    needed, available, daily, reporting_days))
    return quotes


def derive_test_terms(facts: CaseFacts, limits: list[Record]) -> TestTerms:
    deadline = None
    for sentence in re.split(r"(?<=[.!?])\s+", facts.question):
        if not _RESULT_WORDS.search(sentence):
            continue
        match = _DEADLINE.search(sentence)
        if not match:
            match = re.search(rf"(?P<date>{_DATE})\s+(?:result deadline|readout)\b", sentence, re.I)
        if match:
            deadline = _date(match["date"], facts.as_of)
            break

    cutoff = facts.as_of.isoformat()
    active = {}
    for row in limits:
        effective = row.get("effective_on") or row["reported_on"]
        if row["reported_on"] > cutoff or effective > cutoff or _UNSIGNED.search(row["reason"]):
            continue
        pair = row["ad_id"], row["scope_id"]
        key = effective, row["reported_on"], row["limit_id"]
        if pair not in active or key > active[pair][0]:
            active[pair] = key, row
    quotes = tuple(quote for _, row in active.values() for quote in _quotes(row, facts.as_of))
    return TestTerms(deadline, _cost(facts.question), quotes)
