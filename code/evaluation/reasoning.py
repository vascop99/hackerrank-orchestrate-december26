"""Verify claims against visible records and flag conclusions needing review."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING

from campaign_agent.knowledge import KnowledgeCache
from campaign_agent.models import Record

if TYPE_CHECKING:
    from campaign_agent.agent import CaseContext


@dataclass
class Audit:
    failures: list[str] = field(default_factory=list)
    review: list[str] = field(default_factory=list)


def audit_reasoning(ctx: CaseContext, creative: list[Record], refs: list[Record], comparisons: list[Record],
                    balance: Decimal, cache: KnowledgeCache) -> dict[str, Audit]:
    return {
        "creative_grounding": audit_creative(ctx, creative, refs, cache),
        "completed_comparison_claims": audit_completed(ctx, comparisons),
        "test_feasibility": audit_test_feasibility(ctx, comparisons, balance),
        "test_design": audit_test_design(ctx, comparisons),
    }


_STAMP = re.compile(r"(?<![\d:])(\d{1,3}):([0-5]\d(?:\.\d+)?)(?![\d:])")
_QUOTE = re.compile(r'“([^”]+)”|"([^"]+)"')
_SERVED = re.compile(r"\b(?:served (?:cut|playback|window)|playback window|footage that (?:actually )?played)", re.I)
_TOLERANCE = Decimal("0.10")


def _timestamps(text: str) -> list[Decimal]:
    return [60 * Decimal(m[1]) + Decimal(m[2]) for m in _STAMP.finditer(text)]


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def _normalized(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def _contains(phrase: str, source: str) -> bool:
    needle = _normalized(phrase)
    return bool(needle) and f" {needle} " in f" {_normalized(source)} "


def _number(value) -> Decimal | None:
    try:
        value = Decimal(str(value))
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def _media_evidence(ad: Record, cache: KnowledgeCache) -> Record:
    path = ad.get("media_path")
    record = cache.media_record(path) if path else None
    return record["data"] if record and record.get("method") == "viewed_all_frames" else {}


def _playback_windows(segments: list[Record]) -> list[tuple[Decimal, Decimal]]:
    spans = sorted((Decimal(s["segment_start_ms"]) / 1000, Decimal(s["segment_end_ms"]) / 1000)
                   for s in segments)
    windows: list[tuple[Decimal, Decimal]] = []
    for start, end in spans:
        if windows and start <= windows[-1][1] + _TOLERANCE:
            low, high = windows[-1]
            windows[-1] = (low, max(high, end))
        else:
            windows.append((start, end))
    return windows


def audit_creative(ctx: CaseContext, items: list[Record], refs: list[Record], cache: KnowledgeCache) -> Audit:
    audit = Audit()
    by_id = {row["delivery_id"]: row for row in ctx.evidence.deliveries}
    segment_by_id = {row["segment_report_id"]: row for row in ctx.evidence.video_segments}
    served = bool(_SERVED.search(ctx.facts.question)) or any(
        (row.get("effective_on") or row["reported_on"]) <= ctx.as_of and _SERVED.search(row["reason"])
        for row in ctx.evidence.limits)
    for item in items:
        reference = _text(item.get("reference"))
        ad_id, source_id = item.get("ad_variant_id"), item.get("source_id")
        if source_id is not None and (not isinstance(source_id, str) or source_id not in ctx.valid_ids):
            audit.failures.append(f"creative reference uses unknown or unavailable source {source_id}")
            continue
        if ad_id is not None and not isinstance(ad_id, str):
            audit.failures.append("Creative ad ID must be a string or null")
            continue
        source_segment = segment_by_id.get(source_id)
        if source_segment:
            shown_ad = by_id[source_segment["delivery_id"]]["ad_id"]
            if ad_id is not None and ad_id != shown_ad:
                audit.failures.append(f"{source_id} shows {shown_ad}, not the creative claimed for {ad_id}")
                continue
            ad_id = shown_ad
        if source_id in ctx.ads:
            if ad_id is not None and ad_id != source_id:
                audit.failures.append(f"{source_id} is cited as the creative source for {ad_id}")
                continue
            ad_id = source_id
        ad = ctx.ads.get(ad_id)
        if ad_id is not None and ad is None:
            audit.failures.append(f"creative recommendation names unknown ad {ad_id}")
            continue
        label = ad_id or "new creative"
        if not reference:
            audit.review.append(f"{label}: creative recommendation needs a specific reference for review")
            continue
        if ad is None:
            audit.review.append(f"{label}: verify the reference against the cited source")
            continue

        media = _media_evidence(ad, cache)
        stamps = _timestamps(reference)
        if stamps and not _check_timestamps(audit, label, stamps, media, source_segment, served,
                                            [s for s in segment_by_id.values() if by_id[s["delivery_id"]]["ad_id"] == ad_id]):
            continue
        _check_creative_text(audit, label, ad, media, reference, stamps, refs, source_id)
    return audit


def _check_timestamps(audit, label, stamps, media, source_segment, served, ad_segments) -> bool:
    start, end = min(stamps), max(stamps)
    asset_end = _number(media.get("duration_s"))
    reported_window = _playback_windows([source_segment])[0] if source_segment else None
    if served and not reported_window:
        # A served-cut check can use a delivery's logged playback segments. A
        # regular segment engagement report does not define the entire asset.
        logged_windows = [window for delivery in {s["delivery_id"] for s in ad_segments}
                          for window in _playback_windows([s for s in ad_segments if s["delivery_id"] == delivery])]
        if logged_windows and not any(low - _TOLERANCE <= start and end <= high + _TOLERANCE
                                      for low, high in logged_windows):
            audit.failures.append(f"{label}: declared timestamp is outside the logged playback windows")
            return False
    if len(stamps) == 2 and stamps[1] < stamps[0]:
        audit.failures.append(f"{label}: creative timestamp range is reversed")
        return False
    if asset_end is not None and end > asset_end + _TOLERANCE:
        audit.failures.append(f"{label}: timestamp exceeds the {asset_end}s creative")
        return False
    if reported_window and not (reported_window[0] - _TOLERANCE <= start <= end <= reported_window[1] + _TOLERANCE):
        audit.failures.append(f"{label}: timestamp falls outside the cited video segment")
        return False
    if asset_end is None and not reported_window and not ad_segments:
        audit.review.append(f"{label}: no checked media duration or video segment for the claimed timestamp")
    return True


def _check_creative_text(audit, label, ad, media, reference, stamps, refs, source_id):
    copy = " ".join(_text(ad.get(field)) for field in ("ad_copy", "cta"))
    timeline = media.get("timeline", [])
    visible = [_text(entry) for entry in media.get("visible_text", [])] + [_text(media.get("cta_shown"))]
    for frame in timeline:
        start, end = _timestamps(_text(frame.get("t_start"))), _timestamps(_text(frame.get("t_end")))
        if not stamps or (start and end and start[0] <= max(stamps) and end[0] > min(stamps)):
            visible.append(_text(frame.get("on_screen_text")))
    for card in media.get("cards", []):
        card_text = card.get("visible_text")
        visible.extend(card_text if isinstance(card_text, list) else [_text(card_text)])
    if not stamps and _contains(reference, copy):
        return

    # Quotes in the reference or in the cited observation are claims about
    # existing creative. Quotes in proposed_change can be genuinely new copy.
    details = [_text(ref.get("detail")) for ref in refs if source_id and ref.get("source_id") == source_id]
    quotes = [m[1] or m[2] for snippet in [reference, *details] for m in _QUOTE.finditer(snippet)]
    if not quotes and not stamps and any(_contains(reference, snippet) for snippet in visible):
        return
    if quotes:
        # The copy runs with the whole ad, so a quote from it is valid with or without a timestamp. A quote
        # found elsewhere in the checked note (another moment, or the note's description) is a review item;
        # only a quote that appears nowhere is a contradiction.
        observations = [copy, *visible]
        anywhere = json.dumps(media, ensure_ascii=False) if media else ""
        for quote in quotes:
            if any(_contains(quote, snippet) for snippet in observations):
                continue
            if anywhere and _contains(quote, anywhere):
                audit.review.append(f"{label}: quoted text {quote!r} is in the media notes but not at the cited moment")
                continue
            message = f"{label}: quoted text {quote!r} is absent from the cited copy or frame notes"
            if media or not ad.get("media_path"):
                audit.failures.append(message)
            else:
                audit.review.append(message)
        return
    audit.review.append(f"{label}: independently review whether the cited creative detail supports the recommendation")


_COMPLETED_REQUEST = re.compile(
    r"\b(?:completed|finished|historical|existing|assigned-arm)\b.{0,30}\b(?:comparison|a/b|test|trial|readout)\b"
    r"|\b(?:report both completed arms|review the a/b report|reconstruct the assigned-arm readout)\b", re.I
)
_PERCENT = re.compile(r"(?<![\d.])(?:\d+(?:\.\d+)?)\s*%")
_CPA = re.compile(r"\$(\d+(?:\.\d+)?)\s+(?:per (?:[\w-]+\s+){0,4}(?:order|outcome|pickup|download|workflow)s?|each)\b", re.I)
_LIMIT_PASSED = re.compile(r"\b(?:pass(?:es|ed)?|clear(?:s|ed)?|meets?|met|meeting|within|at or below|inside)\b", re.I)
_LIMIT_MISSED = re.compile(r"\b(?:missed|failed|exceeded|above|over)\b", re.I)
_LIMIT_VALUE = re.compile(r"\b(?:limit|threshold|cap)\b", re.I)
_DIFFERENCE = re.compile(r"\b(?:difference|points?|lift|improvement|reduction)\b", re.I)
_UNCONFIRMED = re.compile(r"\b(?:pending|projected|partial|unavailable|unsettled|not (?:yet )?(?:confirmed|settled))\b", re.I)
_CAUSAL = re.compile(r"\b(?:caused|drove|responsible for|alone explains|alone produced|proved that|isolated only)\b", re.I)
_CAUSAL_QUALIFIER = re.compile(r"\b(?:cannot|could not|does not|did not|can't|didn't|doesn't|may have|not)\b", re.I)


def audit_completed(ctx: CaseContext, comparisons: list[Record]) -> Audit:
    audit = Audit()
    analyzed = [comp for comp in comparisons if comp.get("status") == "analyzed"]
    if ctx.tests and _COMPLETED_REQUEST.search(ctx.facts.question) and not analyzed:
        audit.failures.append("The request asks for a completed comparison but none was analyzed")
    computed = ctx.file["computed"]["arm_metrics"]
    if any(comp.get("status") not in ("analyzed", "proposed") for comp in comparisons):
        audit.failures.append("Comparison status must be analyzed or proposed")
    for comp in analyzed:
        comparison_id = comp.get("comparison_id")
        design = ctx.tests.get(comparison_id) if isinstance(comparison_id, str) else None
        if design is None:
            audit.failures.append(f"completed comparison {comparison_id!r} is unavailable at the cutoff")
            continue
        arms = [arm for arm in computed if arm["comparison_id"] == comparison_id]
        expected = {arm["arm_id"] for arm in arms}
        actual = comp.get("arms")
        if not isinstance(actual, list) or not all(isinstance(value, str) for value in actual) or set(actual) != expected or len(actual) != len(expected):
            audit.failures.append(f"{comparison_id}: report every recorded arm exactly once ({', '.join(sorted(expected))})")
        finding = _text(comp.get("finding"))
        if not finding.strip():
            audit.failures.append(f"{comparison_id}: completed comparison needs a finding")
            continue
        for field in ("varied", "held_fixed"):
            claims = comp.get(field)
            if not isinstance(claims, list) or not all(isinstance(value, str) and value.strip() for value in claims):
                audit.failures.append(f"{comparison_id}: {field} must list the recorded design details")
        _check_finding(audit, comparison_id, finding, ctx, arms)
        _check_controls(audit, comparison_id, comp, ctx, arms, design)
    return audit


def _near(value: Decimal, expected: Decimal) -> bool:
    rounding = Decimal("0.5").scaleb(value.as_tuple().exponent)
    return abs(value - expected) <= rounding


def _named_arms(ctx, arms, clause):
    mentions = [arm for arm in arms if any(_contains(name, clause) for name in [arm["arm_id"], *arm["ad_ids"]])]
    if mentions:
        return mentions
    labels = {"video": [arm for arm in arms if arm["ad_ids"] and all(
        _text(ctx.ads.get(ad, {}).get("media_path")).lower().endswith((".mp4", ".mov", ".webm"))
        for ad in arm["ad_ids"])],
              "text": [arm for arm in arms if arm["ad_ids"] and all(
                  not ctx.ads.get(ad, {}).get("media_path") for ad in arm["ad_ids"])]}
    return [found[0] for label, found in labels.items() if len(found) == 1 and _contains(label, clause)]


def _check_finding(audit, comparison_id, finding, ctx, arms):
    keywords = [word for word in ctx.facts.secondary_limit.metric.split("_") if len(word) >= 5 and word not in
                {"eligible", "failure", "reviewed", "first", "confirmed"}]
    validated = {"primary": set(), "secondary": set()}
    # The metric's own name ("failed guide delivery rate") must not be read as a verdict on the limit.
    name_words = [re.escape(word) for word in ctx.facts.secondary_limit.metric.split("_") if len(word) >= 3]
    name_pattern = re.compile(rf"\b(?:{'|'.join(name_words)})\b", re.I) if name_words else None
    for clause in re.split(r"(?<=[.!?;])(?<!i\.e\.)(?<!e\.g\.)(?<!vs\.)\s+", finding):
        # A figure for one delivery inside an arm ("delivery_618 alone ... $8.81 each") is not an arm total.
        single_delivery = bool(re.search(r"\bdelivery_\d+\b", clause))
        lowered = clause.casefold()
        named = _named_arms(ctx, arms, clause)
        candidates = named or arms
        is_secondary = (any(word in lowered for word in keywords) or _LIMIT_VALUE.search(clause)
                        or named and _PERCENT.search(clause) and (_LIMIT_PASSED.search(clause) or _LIMIT_MISSED.search(clause)))
        if is_secondary:
            for match in _PERCENT.finditer(clause):
                value = Decimal(match[0].strip("% "))
                ending = clause[match.end():]
                if re.match(r"\s*(?:\w+\s+)?(?:limit|threshold|cap)\b", ending, re.I):
                    if not _near(value, ctx.facts.secondary_limit.value_pct):
                        audit.failures.append(f"{comparison_id}: stated limit {value}% does not match the case limit")
                    continue
                if _DIFFERENCE.search(clause):
                    continue
                _match_metric(audit, comparison_id, "secondary", value, f"{value}%", candidates, validated,
                              single_delivery)
            if len(named) == 1 and _LIMIT_VALUE.search(clause) and not _CAUSAL_QUALIFIER.search(clause):
                verdict = name_pattern.sub(" ", clause) if name_pattern else clause
                _check_limit_claim(audit, comparison_id, verdict, named[0])
        for match in _CPA.finditer(clause):
            if ctx.facts.objective == "cost_per_outcome":
                _match_metric(audit, comparison_id, "primary", Decimal(match[1]), f"${match[1]} per outcome",
                              candidates, validated, single_delivery)
        if len(named) == 1 and re.search(r"\b(?:both (?:metrics|results) (?:are )?settled|fully settled)\b", clause, re.I):
            if any(named[0][field]["status"] != "confirmed" for field in ("primary", "secondary")):
                audit.failures.append(f"{comparison_id}: {named[0]['arm_id']} has a result that is not confirmed")
    expected = {arm["arm_id"] for arm in arms}
    if any(ids != expected for ids in validated.values()):
        audit.review.append(f"{comparison_id}: verify the remaining arm metrics and statuses in the finding")
    unsettled = [arm["arm_id"] for arm in arms if any(
        arm[metric]["status"] != "confirmed" for metric in ("primary", "secondary"))]
    if unsettled and not _UNCONFIRMED.search(finding):
        audit.review.append(f"{comparison_id}: explicitly state which results are still unconfirmed for {', '.join(unsettled)}")


def _match_metric(audit, comparison_id, field, value, label, arms, validated, single_delivery=False):
    matches = {arm["arm_id"] for arm in arms if (expected := _number(arm[field]["value"])) is not None and _near(value, expected)}
    if not matches:
        target = arms[0]["arm_id"] if len(arms) == 1 else "the visible arms"
        message = f"{comparison_id}: claimed {label} does not match {target}"
        (audit.review if single_delivery else audit.failures).append(
            message + (" (it is given for a single delivery; verify it)" if single_delivery else ""))
    elif len(matches) == 1:
        validated[field].update(matches)


def _check_limit_claim(audit, comparison_id, clause, arm):
    passed, missed = _LIMIT_PASSED.search(clause), _LIMIT_MISSED.search(clause)
    if bool(passed) != bool(missed) and bool(passed) != arm["secondary"]["meets_limit"]:
        audit.failures.append(f"{comparison_id}: the stated limit result disagrees with {arm['arm_id']}'s visible data")


def _check_controls(audit, comparison_id, comp, ctx, arms, design):
    scopes = {s["scope_id"]: s for s in ctx.evidence.scopes}
    group_values = {
        "copy": [{ctx.ads[ad].get("ad_copy") for ad in arm["ad_ids"]} for arm in arms],
        "cta": [{ctx.ads[ad].get("cta") for ad in arm["ad_ids"]} for arm in arms],
        "media": [{ctx.ads[ad].get("media_path") for ad in arm["ad_ids"]} for arm in arms],
        "audience": [{scopes[s].get("audience") for s in arm["scope_ids"]} for arm in arms],
        "placement": [{(scopes[s].get("platform"), scopes[s].get("channel")) for s in arm["scope_ids"]} for arm in arms],
        "market": [{(scopes[s].get("country"), scopes[s].get("region")) for s in arm["scope_ids"]} for arm in arms],
        "spend": [{arm["spend_usd"]} for arm in arms],
    }
    changed = {key for key, values in group_values.items() if values and all(values) and any(value != values[0] for value in values)}
    aliases = {"caption": "copy", "ad copy": "copy", "cta label": "cta", "media asset": "media", "region": "market"}
    held_fixed = comp.get("held_fixed")
    for value in held_fixed if isinstance(held_fixed, list) else []:
        key = _normalized(_text(value))
        if aliases.get(key, key) in changed:
            audit.failures.append(f"{comparison_id}: the plan says {value} stayed fixed, but it changed between arms")
    for clause in re.split(r"(?<=[.!?;])\s+", _text(comp.get("finding"))):
        if not _CAUSAL.search(clause) or _CAUSAL_QUALIFIER.search(clause):
            continue
        if len(changed) > 1 and re.search(r"\b(?:opening|headline|caption|framing|cup count|crop|cta)\b", clause, re.I):
            audit.failures.append(f"{comparison_id}: the finding credits a single element although {', '.join(sorted(changed))} changed")
        else:
            methods = ", ".join(sorted({_text(arm.get("assignment_method")) for arm in design["arms"]}))
            audit.review.append(f"{comparison_id}: check whether the recorded assignment ({methods or 'unavailable'}) supports the causal claim")
        break


def audit_test_feasibility(ctx: CaseContext, comparisons: list[Record], available: Decimal) -> Audit:
    audit = Audit()
    terms = ctx.test_terms
    for comp in comparisons:
        if comp.get("status") != "proposed":
            continue
        raw_cost, raw_balance = comp.get("estimated_cost_usd"), comp.get("available_for_test_usd")
        cost, balance = _number(raw_cost), _number(raw_balance)
        if raw_balance is not None and balance != available:
            audit.failures.append(f"Test balance {balance} conflicts with the {available} left after rollout")
        if raw_cost is not None and (cost is None or cost < 0):
            audit.failures.append("Test estimated_cost_usd must be a nonnegative amount")
        if cost is not None and (not isinstance(comp.get("fits_budget"), bool) or comp["fits_budget"] != (cost <= available)):
            audit.failures.append("Test fits_budget contradicts the cost and actual post-rollout balance")
        if (terms.requested_cost is not None or terms.quotes) and raw_balance is None:
            audit.failures.append("A priced test needs the remaining post-rollout balance")
        if terms.requested_cost is not None and cost != terms.requested_cost:
            audit.failures.append(f"Test price must equal ${terms.requested_cost} for both arms and fees")

        quotes = [q for q in terms.quotes if q.cost == cost]
        if terms.quotes and not quotes:
            audit.failures.append("Test price does not match a visible signed quote")
        if terms.deadline is None:
            if "fits_deadline" in comp:
                audit.review.append("Verify that the request states a result deadline before reporting fits_deadline")
            continue
        if not isinstance(comp.get("fits_deadline"), bool):
            audit.failures.append(f"Test is missing fits_deadline for the requested {terms.deadline} result")
            continue
        if not quotes:
            audit.review.append(f"Verify the test delivery and settlement dates against the {terms.deadline} deadline")
            continue
        claimed = comp.get("fits_deadline")
        deadline_matches = {q.result_date is not None and q.result_date <= terms.deadline for q in quotes}
        if claimed not in deadline_matches:
            dates = ", ".join(f"{q.source_id}: {q.result_date or 'insufficient roster'}" for q in quotes)
            audit.failures.append(f"Test fits_deadline is inconsistent with {dates} and the {terms.deadline} deadline")
        if comp.get("result_date") and not any(str(q.result_date) == comp["result_date"] for q in quotes):
            audit.failures.append("Test result_date does not match the delivery and reporting days in the signed quote")
        if re.search(r"\b(?:choose the larger|largest feasible)\b", ctx.facts.question, re.I):
            feasible = [q for q in terms.quotes if q.cost <= available and q.result_date and q.result_date <= terms.deadline]
            if feasible and min(q.per_arm for q in quotes) < max(q.per_arm for q in feasible):
                audit.failures.append("Test slot is smaller than the largest feasible signed option requested")
    return audit


_COMPARATIVE = re.compile(r"\b(?:lowers?|less|cheaper|fewer|reduce[sd]?|decrease[sd]?|drops?|falls?|higher|more|"
                          r"increase[sd]?|improv(?:e[sd]?|ing)|gains?|beats?|exceeds?)\b|[<>]", re.I)
_DECREASE = re.compile(r"\b(?:lowers?|less|cheaper|fewer|reduce[sd]?|decrease[sd]?|drops?|falls?|below|under|"
                       r"at most|improv\w*|beats?|savings?)\b|<|≤", re.I)
_INCREASE = re.compile(r"\b(?:raises?|higher|more|increase[sd]?|ris(?:e[sd]?|ing)|gains?|exceeds?|above|over|"
                       r"at least|improv\w*|beats?)\b|>|≥", re.I)
_COST = re.compile(r"\b(?:cost|costs|cpa|cheaper|costlier|efficiency)\b", re.I)
_VALUE = re.compile(r"\b(?:contribution|margin|net value|profit)\b", re.I)
_LOWER = re.compile(r"<=|≤|\b(?:at or below|no (?:more|higher|greater) than|up to|at most|does not exceed|"
                    r"must not exceed|never exceeds?|within|under|below|less than)\b|<", re.I)
_UPPER = re.compile(r">=|≥|\b(?:at or above|no (?:less|lower) than|at least|above|over|greater than)\b|>", re.I)
_SINGLE_CHANGE = re.compile(
    r"\b(?:single|one)\s+(?:(?:creative|opening|headline|shot|copy|cta|caption|overlay|image|framing)[-\s]+){0,3}"
    r"(?:change|edit|element|shot)\b"
    r"|\b(?:single|one)\s+(?:opening|headline|copy|cta|caption|overlay|image|framing)(?:-shot)?\s+test\b"
    r"|\b(?:test|vary|change)\s+(?:only|just)\b", re.I)
_ISOLATE = re.compile(r"\bisolate\s+(?:the\s+)?(?:framing|opening|copy|headline|caption|cta|crop|overlay)\b", re.I)
_CREATIVE_FACTORS = {
    "opening": re.compile(r"\b(?:opening|first (?:shot|scene|frame)|hook)\b", re.I),
    "framing": re.compile(r"\b(?:framing|cup count|(?:number of |one|two)[\w -]{0,20}cups?|composition)\b", re.I),
    "CTA": re.compile(r"\b(?:cta|call to action|button label)\b", re.I),
    "headline": re.compile(r"\b(?:headline|heading|title)\b", re.I),
    "crop": re.compile(r"\b(?:crop|cropping|visible area)\b", re.I),
    "overlay": re.compile(r"\b(?:overlay|on.screen text|end.card|super)\b", re.I),
}
_KEEP_CONTROL = re.compile(r"\b(?:keep|stay with|stick with|revert to|fall back to|retain)\s+(?:arm\s+)?"
                           r"(?:a|the (?:current|control|existing|incumbent)\b|ad_\d+|control)\b|\b(?:do not|don't) switch\b"
                           r"|\bno switch\b|\breject (?:b|the challenger|the test arm)\b", re.I)
_METRIC_FILLER = {"rate", "confirmed", "unique", "first", "after", "eligible", "attributed", "reviewed",
                  "seven", "three", "days", "paid", "from", "within", "new", "user", "users", "cohort"}


def _metric_words(name: str) -> set[str]:
    return {word for word in _normalized(name).replace("_", " ").split() if len(word) >= 4 and word not in _METRIC_FILLER}


def _mentions(words: set[str], text: str) -> bool:
    text = text.replace("_", " ")  # a metric written by its name (seven_day_uninstall_rate) counts as named
    return any(re.search(rf"\b{re.escape(word.rstrip('s'))}\w*\b", text, re.I) for word in words)


def audit_test_design(ctx: CaseContext, comparisons: list[Record]) -> Audit:
    audit = Audit()
    facts = ctx.facts
    ask = ctx.test_requirement.source_text or facts.question
    isolate = _SINGLE_CHANGE.search(ask) or _ISOLATE.search(ask)
    target_factors = {name for name, pattern in _CREATIVE_FACTORS.items() if isolate and pattern.search(ask)}
    aim, guardrail = facts.objective, facts.secondary_limit
    secondary_words = _metric_words(guardrail.metric)
    outcome_words = _metric_words(facts.success_event)
    for label, proposal in enumerate(comparisons, 1):
        if proposal.get("status") != "proposed":
            continue
        prefix = f"Proposed test {label}"
        varied, fixed = proposal.get("varied"), proposal.get("held_fixed")
        if isinstance(varied, list) and isinstance(fixed, list):
            overlap = {_normalized(_text(item)) for item in varied} & {_normalized(_text(item)) for item in fixed}
            if overlap - {""}:
                audit.failures.append(f"{prefix}: a factor cannot vary and stay fixed ({', '.join(sorted(overlap - {''}))})")
            if isolate and len(varied) > 1:
                audit.failures.append(f"{prefix}: the request calls for an isolated change. List one factor and hold the others fixed")
            elif len(varied) > 1:
                audit.review.append(f"{prefix}: verify that changing {len(varied)} factors answers the client's question")
            named_factors = {name for name, pattern in _CREATIVE_FACTORS.items()
                             if any(pattern.search(_text(value)) for value in varied)}
            if len(target_factors) == 1 and named_factors and target_factors.isdisjoint(named_factors):
                audit.failures.append(f"{prefix}: the test varies {', '.join(sorted(named_factors))}, but the request isolates "
                                      f"{next(iter(target_factors))}")

        rule = _text(proposal.get("decision_rule"))
        # Sentences, not "and"-clauses: a metric's own description often contains "and". The guardrail part
        # ("failure rate stays at or below 16%") is cut out before judging the objective's direction.
        distinctive = (secondary_words - outcome_words) or secondary_words
        sentences = [_without_guardrail(part.replace("_", " "), distinctive)
                     for part in re.split(r";|\.(?=\s|$)", rule) if part.strip()]
        kind = {"cost_per_outcome": _COST, "net_value": _VALUE}.get(aim)
        direction = _DECREASE if aim == "cost_per_outcome" else _INCREASE
        opposite = _INCREASE if aim == "cost_per_outcome" else _DECREASE
        primary_sentences = [part for part in sentences if (direction.search(part) or opposite.search(part))
                             and (kind.search(part) if kind else _mentions(outcome_words, part))]
        if not primary_sentences:
            audit.failures.append(f"{prefix}: state a measurable improvement on {aim} in the decision rule")
        elif all(opposite.search(part) and not direction.search(part) for part in primary_sentences):
            audit.failures.append(f"{prefix}: the decision rule reverses the {aim} objective")
        _check_guardrail(audit, prefix, rule, guardrail, secondary_words)
    return audit


_RELATIVE_AFTER = re.compile(r"\s*(?:points?\s+)?(?:lower|higher|cheaper|less than|more than|better|worse|"
                             r"improvement|reduction|lift|drop|gain|relative|of A|below A|above A|under A|"
                             r"over A|below the|above the|below its|above its)\b", re.I)


def _without_guardrail(sentence: str, words: set[str]) -> str:
    """Remove "<guardrail metric> ... <percent>" spans, so the guardrail's own 'at or below' is not read as
    the objective's direction."""
    if not words:
        return sentence
    metric = "|".join(re.escape(word.rstrip("s")) for word in words)
    # The span may not cross a conjunction, so "cost per pickup falls and pickup cancellations <= 8%" keeps "falls".
    return re.sub(rf"\b(?:{metric})\w*\b(?:(?!\b(?:and|but|while|or if)\b)[^%]){{0,80}}?\d+(?:\.\d+)?\s*%"
                  rf"(?:\s*or (?:less|lower|more|higher))?",
                  " ", sentence, flags=re.I)
_NEGATED_UPPER = re.compile(r"\bnot (?:exceed\w*|above|over|more than|greater than)\b|\bdoes(?:n't| not) exceed\b", re.I)
_NEGATED_LOWER = re.compile(r"\bnot (?:below|under|less than|fall(?:ing)? below)\b", re.I)


def _check_guardrail(audit: Audit, prefix: str, rule: str, guardrail, words: set[str]) -> None:
    """Read each percentage in context: an improvement target ("15% lower") is skipped, an observed value
    ("3/42 = 7.14%") has no comparison before it, and a threshold names the metric and compares to it."""
    upper_limit = guardrail.operator.startswith("<")
    thresholds, bare = [], []
    previous_end = 0
    for match in _PERCENT.finditer(rule):
        start, end = match.start(), match.end()
        sentence_start = max(rule.rfind(".", 0, start), rule.rfind(";", 0, start)) + 1
        before = rule[max(sentence_start, start - 120):start]
        window = rule[max(previous_end, sentence_start, start - 40):start]
        previous_end = end
        if _RELATIVE_AFTER.match(rule, end) or not _mentions(words, before):
            continue
        value = Decimal(match[0].strip("% "))
        if _NEGATED_UPPER.search(window):
            says_upper_limit = True
        elif _NEGATED_LOWER.search(window):
            says_upper_limit = False
        elif _LOWER.search(window):
            says_upper_limit = True
        elif _UPPER.search(window):
            says_upper_limit = False
        else:
            bare.append(value)
            continue
        sentence_end = min([i for i in (rule.find(".", end), rule.find(";", end)) if i != -1] or [len(rule)])
        thresholds.append((value, says_upper_limit, bool(_KEEP_CONTROL.search(rule[end:sentence_end]))))
    if not thresholds:
        if guardrail.value_pct in bare:
            audit.review.append(f"{prefix}: make the {guardrail.metric} comparison operator explicit")
        elif not (_mentions(words, rule) and re.search(r"\b(?:limit|threshold|cap|ceiling|guardrail)\b", rule, re.I)):
            audit.failures.append(f"{prefix}: state the {guardrail.metric} guardrail ({guardrail.operator}"
                                  f"{guardrail.value_pct}%) in the decision rule")
        return
    if any(value != guardrail.value_pct for value, _, _ in thresholds):
        audit.failures.append(f"{prefix}: the rule uses the wrong {guardrail.metric} threshold. Use {guardrail.value_pct}%")
    # "if B is above 10%, keep A" states the same limit from the other side.
    if any(says != upper_limit and not keeps for _, says, keeps in thresholds):
        audit.failures.append(f"{prefix}: the decision rule reverses the {guardrail.metric} limit")
