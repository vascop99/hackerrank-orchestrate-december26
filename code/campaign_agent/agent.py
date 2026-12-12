"""One tool-using agent per case: it reads the case file and the skills, then submits a plan.

The model never types dollar amounts. Allocations come from the deterministic optimizer, run on the
constraints the model normalizes from the question. Decision metrics and test-budget arithmetic are
computed by code, and every submitted ID is validated against the case file. If the model is
unavailable or never produces a valid plan, a deterministic fallback plan is written and flagged.
"""

from __future__ import annotations

import ast
import copy
import json
import math
import operator
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
from subprocess import SubprocessError

from .allocation import choose_allocations
from .case_file import _json_default, build_case_file
from .evidence import EvidenceStore
from .knowledge import KnowledgeCache, image_block, image_bytes, timestamp, video_frames
from .llm import LLMClient, LLMUnavailable, response_text
from .metrics import latest_snapshot, money, pair_metrics, snapshot_status
from .models import Allocation, CaseEvidence, CaseFacts, CaseSpec, Plan, Record
from .output import to_csv_row, validate_row
from .skills import SKILLS, read_skill, system_prompt
from .test_requirements import check_test_proposals, derive_test_requirement
from .trace import CaseTrace

MAX_TURNS = 14
MAX_SUBMISSIONS = 3
MAX_FRAMES_PER_CALL = 6
_RESULT_PREVIEW = 1500

# ---------------------------------------------------------------- tool definitions

TOOLS = [
    {"name": "read_skill",
     "description": "Read one skill file (a playbook). Names: " + ", ".join(SKILLS) + ".",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string", "enum": list(SKILLS)}},
                      "required": ["name"]}},
    {"name": "get_media_notes",
     "description": "Cached description of an ad's image or video (video: one-second timeline with on-screen text). "
                    "Works for case ads, other campaign ads and peer ads.",
     "input_schema": {"type": "object", "properties": {"ad_id": {"type": "string"}}, "required": ["ad_id"]}},
    {"name": "view_media",
     "description": "See the actual creative: the image, or video frames at the given whole seconds "
                    f"(max {MAX_FRAMES_PER_CALL}). Use it to confirm a detail before citing it.",
     "input_schema": {"type": "object", "properties": {
         "ad_id": {"type": "string"},
         "seconds": {"type": "array", "items": {"type": "integer", "minimum": 0}}},
         "required": ["ad_id"]}},
    {"name": "run_allocation",
     "description": "Run the deterministic optimizer with normalized constraints (see the allocation_constraints "
                    "skill). Returns allocations, the unallocated amount and the difference from the baseline. "
                    "Does not submit anything.",
     "input_schema": {"type": "object", "properties": {"instructions": {"type": "object"}},
                      "required": ["instructions"]}},
    {"name": "calculate",
     "description": "Exact decimal arithmetic. Supports + - * / // % **, parentheses, min, max, abs, round, floor, ceil.",
     "input_schema": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}},
    {"name": "submit_plan",
     "description": "Submit the final plan (see the write_plan skill). Code computes allocations from `instructions`, "
                    "decision metrics and test-budget fields, then validates every ID. Errors come back for you to fix.",
     "input_schema": {"type": "object", "properties": {
         "instructions": {"type": "object"},
         "decision_metric_pairs": {"type": "array", "items": {"type": "object", "properties": {
             "ad_variant_id": {"type": "string"}, "scope_id": {"type": "string"}}}},
         "creative_recommendations": {"type": "array", "items": {"type": "object"}},
         "comparisons": {"type": "array", "items": {"type": "object"}},
         "evidence_refs": {"type": "array", "items": {"type": "object", "properties": {
             "source_id": {"type": "string"}, "detail": {"type": "string"}}}},
         "rationale": {"type": "string"},
         "test_spec": {"type": "object"},
         "asks": {"type": "array", "items": {"type": "object"}},
         "understanding": {"type": "object"}},
         "required": ["instructions", "creative_recommendations", "comparisons", "evidence_refs", "rationale"]}},
]

_ALLOWED_INSTRUCTION_KEYS = {"rollout", "test", "pair_terms", "blocked_pairs", "source_text"}
_ANSWER_FIELDS = {"allocations", "rationale", "comparisons", "creative_recommendations", "evidence_refs"}


class ToolError(Exception):
    """Returned to the model as an is_error tool result."""


# ---------------------------------------------------------------- case context

class CaseContext:
    def __init__(self, store: EvidenceStore, facts: CaseFacts):
        self.facts = facts
        self.evidence: CaseEvidence = store.for_case(facts)
        self.test_requirement = derive_test_requirement(facts, self.evidence)
        self.file = json.loads(json.dumps(build_case_file(store, facts), default=_json_default))
        self.metrics: list[Record] = pair_metrics(facts, self.evidence)  # Decimal-valued, for the optimizer
        self.as_of = facts.as_of.isoformat()
        f = self.file
        self.ads = {a["ad_id"]: a for a in f["ads"]}
        self.ads.update({a["ad_id"]: a for a in f["other_campaign_ads"]["ads"]})
        self.ads.update({a["ad_id"]: a for a in f["peer_benchmarks"]["ads"]})
        self.tests = {t["comparison_id"]: t for t in f["ab_tests"]}
        ids = {facts.case_id, facts.campaign_id}
        ids |= {s["scope_id"] for s in f["scopes"]} | set(self.ads)
        ids |= {d["delivery_id"] for d in f["deliveries"]}
        ids |= {r["report_id"] for r in f["outcome_reports"]} | {r["report_id"] for r in f["secondary_reports"]}
        ids |= {r["segment_report_id"] for r in f["video_segments"]} | {l["limit_id"] for l in f["ad_limits"]}
        ids |= set(self.tests) | {a["arm_id"] for t in f["ab_tests"] for a in t["arms"]}
        for d in f["peer_benchmarks"]["deliveries"]:
            ids.add(d["delivery_id"]); ids.add(d["scope_id"])
            ids |= {r["report_id"] for r in d["outcome_reports"]} | {r["report_id"] for r in d["secondary_reports"]}
        self.valid_ids = ids
        self.hidden_ids = {a["id"] for a in f["after_cutoff"]}
        self.baseline = {(a["ad_id"], a["scope_id"]): Decimal(str(a["amount_usd"]))
                         for a in f["computed"]["baseline_allocation"]}

    # -- optimizer with the model's normalized constraints
    def allocate(self, instructions: Record) -> tuple[list[Allocation], list[Record], list[str]]:
        if not isinstance(instructions, dict):
            raise ToolError("instructions must be an object")
        unknown = set(instructions) - _ALLOWED_INSTRUCTION_KEYS
        if unknown:
            raise ToolError(f"Unknown instruction keys {sorted(unknown)}; allowed: {sorted(_ALLOWED_INSTRUCTION_KEYS)}")
        notes: list[str] = []
        metrics = copy.deepcopy(self.metrics)
        by_pair = {(m["ad_variant_id"], m["scope"]["scope_id"]): m for m in metrics}
        rollout_on = (instructions.get("rollout") or {}).get("effective_on") or self.as_of
        chosen: dict[tuple, Record] = {}
        for term in instructions.get("pair_terms") or []:
            pair = (term.get("ad_variant_id"), term.get("scope_id"))
            if pair not in by_pair:
                raise ToolError(f"pair_terms names {pair}, which has no metrics in this case")
            reported = term.get("reported_on") or self.as_of
            effective = term.get("effective_on") or reported
            if reported > self.as_of or effective > rollout_on:
                notes.append(f"pair_terms for {pair} ignored: published {reported}, effective {effective}, after the cutoff")
                continue
            if pair not in chosen or (effective, reported) >= (chosen[pair].get("effective_on") or "",
                                                               chosen[pair].get("reported_on") or ""):
                chosen[pair] = term
        for pair, term in chosen.items():
            m = by_pair[pair]
            try:
                if term.get("outcome_value_usd") is not None:
                    m["outcome_value_usd"] = Decimal(str(term["outcome_value_usd"]))
                if term.get("incentive_cost_usd") is not None:
                    m["incentive_cost_usd"] = Decimal(str(term["incentive_cost_usd"]))
            except InvalidOperation as error:
                raise ToolError(f"pair_terms for {pair}: amounts must be numbers") from error
            if self.facts.objective == "net_value" and m.get("outcome_value_usd") is not None \
                    and m["qualifying_outcomes"] is not None and m["outcomes_status"] == "confirmed":
                m["primary"]["status"] = "confirmed"
                incentive = m.get("incentive_cost_usd", self.facts.incentive_cost_usd) or Decimal(0)
                m["primary"]["value"] = money(m["qualifying_outcomes"] * (m["outcome_value_usd"] - incentive)
                                              - Decimal(str(m["spend_usd"])))
                notes.append(f"{pair} valued with signed terms from {term.get('source_id', 'the request')}")
        blocked = []
        for b in instructions.get("blocked_pairs") or []:
            pair = (b.get("ad_variant_id"), b.get("scope_id"))
            if not b.get("reason"):
                raise ToolError(f"blocked pair {pair} needs a reason")
            blocked.append({"ad_variant_id": pair[0], "scope": {"scope_id": pair[1]}, "eligible_for_rollout": False})
        spec = CaseSpec(self.facts, {k: v for k, v in instructions.items() if k in ("rollout", "test")})
        try:
            allocations = choose_allocations(spec, self.evidence, metrics, [], blocked)
        except (ValueError, KeyError, TypeError, InvalidOperation) as error:
            raise ToolError(f"Optimizer rejected the instructions: {type(error).__name__}: {error}") from error
        return allocations, metrics, notes

    def latest(self, ad_id: str, scope_id: str) -> list[Record]:
        out = []
        for d in self.evidence.deliveries:
            if d["ad_id"] == ad_id and d["scope_id"] == scope_id:
                row = latest_snapshot(self.evidence.outcomes, "event", self.facts.success_event, d["delivery_id"])
                out.append({"delivery_id": d["delivery_id"], "report_id": row and row["report_id"],
                            "count": row and row["count"], "status": snapshot_status(row, "count", self.as_of)})
        return out


# ---------------------------------------------------------------- safe arithmetic

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_FUN = {"min": min, "max": max, "abs": abs, "round": lambda x, n=0: round(x, int(n)),
        "floor": lambda x: Decimal(math.floor(x)), "ceil": lambda x: Decimal(math.ceil(x))}


def calculate(expression: str) -> str:
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return Decimal(str(node.value))
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
            return _BIN[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return -ev(node.operand) if isinstance(node.op, ast.USub) else ev(node.operand)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUN and not node.keywords:
            return _FUN[node.func.id](*[ev(a) for a in node.args])
        raise ToolError(f"Unsupported expression element: {ast.dump(node)[:80]}")
    if len(expression) > 500:
        raise ToolError("Expression too long")
    try:
        value = ev(ast.parse(expression.replace("$", "").replace(",", ""), mode="eval"))
    except (SyntaxError, ZeroDivisionError, InvalidOperation) as error:
        raise ToolError(f"Cannot evaluate: {error}") from error
    return format(value.normalize(), "f") if isinstance(value, Decimal) else str(value)


# ---------------------------------------------------------------- plan assembly and code review

def _metric_out(m: Record) -> Record:
    sec = m["secondary"]
    return {"ad_variant_id": m["ad_variant_id"], "scope": {"scope_id": m["scope"]["scope_id"]},
            "spend_usd": m["spend_usd"], "qualifying_outcomes": m["qualifying_outcomes"],
            "primary": dict(m["primary"]),
            "secondary": {k: sec[k] for k in ("name", "unit", "value", "numerator", "denominator", "status",
                                              "operator", "limit", "meets_limit")}}


def _num(value) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return None


def assemble_plan(ctx: CaseContext, payload: Record) -> tuple[Plan, list[str], list[str], Record]:
    """Build the plan from a submission. Returns (plan, errors, warnings, extras for the trace)."""
    errors: list[str] = []
    warnings: list[str] = []
    allocations, metrics, notes = ctx.allocate(payload.get("instructions") or {})
    warnings += notes
    allocated = sum((a.amount_usd for a in allocations), Decimal(0))
    unallocated = ctx.facts.budget_usd - allocated
    by_pair = {(m["ad_variant_id"], m["scope"]["scope_id"]): m for m in metrics}

    # decision metrics: requested pairs (validated) plus every funded pair
    wanted = payload.get("decision_metric_pairs")
    pairs = list(by_pair) if not wanted else []
    for item in wanted or []:
        pair = (item.get("ad_variant_id"), item.get("scope_id"))
        if pair not in by_pair:
            errors.append(f"decision_metric_pairs: {pair} has no metrics in this case")
        elif pair not in pairs:
            pairs.append(pair)
    for a in allocations:
        if (a.ad_id, a.scope_id) not in pairs:
            pairs.append((a.ad_id, a.scope_id))
    decision_metrics = [_metric_out(by_pair[p]) for p in pairs]

    def check_id(where: str, value) -> None:
        if value in ctx.hidden_ids:
            errors.append(f"{where}: {value} was published after as_of and must not be used")
        elif value not in ctx.valid_ids:
            errors.append(f"{where}: unknown ID {value!r}")

    refs, seen = [], set()
    for ref in payload.get("evidence_refs") or []:
        sid, detail = ref.get("source_id"), (ref.get("detail") or "").strip()
        check_id("evidence_refs", sid)
        if not detail:
            errors.append(f"evidence_refs: {sid} needs a detail")
        if sid not in seen:
            seen.add(sid)
            refs.append({"source_id": sid, "detail": detail})
    if not refs:
        errors.append("evidence_refs is empty: cite the records behind the decision")

    creative = []
    for rec in payload.get("creative_recommendations") or []:
        ad = rec.get("ad_variant_id")
        if ad is not None and ad not in ctx.ads:
            errors.append(f"creative_recommendations: unknown ad {ad!r}")
        if not (rec.get("element") or "").strip() or not (rec.get("proposed_change") or "").strip():
            errors.append("creative_recommendations: element and proposed_change are required")
        if rec.get("source_id") is not None:
            check_id("creative_recommendations.source_id", rec["source_id"])
        creative.append({k: v for k, v in rec.items() if v is not None or k == "ad_variant_id"})

    spec = payload.get("test_spec") or {}
    condition_met = None
    check = spec.get("condition_check") or {}
    if ctx.test_requirement.mode != "conditional" and check.get("ad_variant_id"):
        snaps = ctx.latest(check["ad_variant_id"], check.get("scope_id") or "")
        if not snaps:
            errors.append(f"test_spec.condition_check: no delivery for {check['ad_variant_id']} in {check.get('scope_id')}")
        else:
            want_status = check.get("required_status", "confirmed")
            want_count = check.get("required_count")
            condition_met = all(s["status"] == want_status and (want_count is None or s["count"] == want_count)
                                for s in snaps)
            warnings.append(f"test condition {'met' if condition_met else 'NOT met'}: {snaps}")

    comparisons = []
    for comp in payload.get("comparisons") or []:
        status = comp.get("status")
        for key in ("arms", "varied", "held_fixed"):
            if not isinstance(comp.get(key), list) or not all(isinstance(x, str) for x in comp.get(key)):
                errors.append(f"comparisons: {key} must be a list of strings")
        if status == "analyzed":
            test = ctx.tests.get(comp.get("comparison_id"))
            if test is None:
                errors.append(f"comparisons: analyzed test {comp.get('comparison_id')!r} is not in the case file")
            else:
                arm_ids = {a["arm_id"] for a in test["arms"]}
                bad = [a for a in comp.get("arms") or [] if a not in arm_ids]
                if bad:
                    errors.append(f"comparisons: arms {bad} are not arms of {test['comparison_id']} ({sorted(arm_ids)})")
            if not (comp.get("finding") or "").strip():
                errors.append("comparisons: an analyzed test needs a finding")
        elif status == "proposed":
            if condition_met is False:
                errors.append("comparisons: the test condition in test_spec is not met, so do not propose the test")
            comp = dict(comp)
            estimate = _num(comp.get("estimated_cost_usd"))
            arms, per_arm = _num(spec.get("arm_count")), _num(spec.get("media_per_arm_usd"))
            if estimate is None and arms is not None and per_arm is not None:
                estimate = arms * per_arm + (_num(spec.get("one_time_fees_usd")) or Decimal(0))
                comp["estimated_cost_usd"] = estimate
            if estimate is not None:
                available = unallocated
                if (spec.get("budget_policy") == "reserve" and _num(spec.get("reserve_usd")) is not None):
                    available = _num(spec["reserve_usd"])
                if _num(comp.get("available_for_test_usd")) not in (None, available):
                    warnings.append(f"available_for_test_usd corrected to {available}")
                comp["estimated_cost_usd"] = estimate
                comp["available_for_test_usd"] = available
                comp["fits_budget"] = estimate <= available
            if "fits_deadline" in comp and not spec.get("result_needed_by"):
                warnings.append("fits_deadline removed: the request states no date for the test result")
                comp.pop("fits_deadline")
        else:
            errors.append(f"comparisons: status must be 'analyzed' or 'proposed', got {status!r}")
        comparisons.append(comp)
    errors.extend(check_test_proposals(ctx.test_requirement, comparisons))

    rationale = " ".join((payload.get("rationale") or "").split())
    if not rationale:
        errors.append("rationale is empty")
    elif len(rationale) > 1500:
        warnings.append("rationale is long; keep it to three or four sentences")

    produced = {"allocations": allocations, "rationale": rationale, "comparisons": comparisons,
                "creative_recommendations": creative, "evidence_refs": refs}
    for ask in payload.get("asks") or []:
        field = ask.get("answered_in")
        if field not in _ANSWER_FIELDS:
            errors.append(f"asks: answered_in must be one of {sorted(_ANSWER_FIELDS)}, got {field!r}")
        elif field != "allocations" and not produced[field]:
            errors.append(f"asks: '{ask.get('ask')}' is answered in {field}, but {field} is empty")

    plan = Plan(ctx.facts.case_id, allocations, unallocated, decision_metrics, creative, comparisons, refs, rationale)
    try:
        validate_row(to_csv_row(plan), ctx.facts)
    except ValueError as error:
        errors.append(f"output contract: {error}")
    extras = {"allocations": [asdict(a) for a in allocations], "unallocated_usd": unallocated,
              "differs_from_baseline": {(a.ad_id, a.scope_id): a.amount_usd for a in allocations} != ctx.baseline,
              "condition_met": condition_met}
    return plan, errors, warnings, extras


# ---------------------------------------------------------------- deterministic fallback

def fallback_plan(ctx: CaseContext, reason: str) -> Plan:
    """No model: baseline allocation, all metrics, completed tests summarized from arm metrics."""
    allocations, metrics, _ = ctx.allocate({})
    allocated = sum((a.amount_usd for a in allocations), Decimal(0))
    funded = {(a.ad_id, a.scope_id): a.amount_usd for a in allocations}
    refs = [{"source_id": ctx.facts.case_id, "detail": f"${ctx.facts.budget_usd} budget; "
             f"{ctx.facts.secondary_limit.metric} {ctx.facts.secondary_limit.operator} {ctx.facts.secondary_limit.value_pct}%"}]
    parts, rejected = [], []
    for m in metrics:
        pair = (m["ad_variant_id"], m["scope"]["scope_id"])
        for rid in m["source_ids"]["outcome_reports"] + m["source_ids"]["secondary_reports"]:
            if rid:
                refs.append({"source_id": rid, "detail": f"{pair[0]} in {pair[1]}: report used for the pooled metrics"})
        p, s = m["primary"], m["secondary"]
        if pair in funded:
            parts.append(f"fund {pair[0]} in {pair[1]} with ${funded[pair]} ({p['name']} {p['value']}, "
                         f"{s['name']} {s['value']}%)")
        elif p["status"] != "confirmed" or s["status"] != "confirmed":
            rejected.append(f"{pair[0]} in {pair[1]} is not settled (primary {p['status']}, secondary {s['status']})")
        elif s["meets_limit"] is False:
            rejected.append(f"{pair[0]} in {pair[1]} misses the {s['operator']}{s['limit']}% limit at {s['value']}%")
    for d in ctx.file["computed"]["pair_decisions"]:
        lim = d.get("ad_limit_in_force")
        if d["decision"] == "funded" and lim:
            refs.append({"source_id": lim["limit_id"], "detail": f"Ad limit in force ${lim['max_spend_usd']}"})
    comparisons = []
    for t in ctx.file["ab_tests"]:
        arms = [a for a in ctx.file["computed"]["arm_metrics"] if a["comparison_id"] == t["comparison_id"]]
        finding = "; ".join(f"{a['arm_id']} ({'/'.join(a['ad_ids'])}): {a['primary']['name']} {a['primary']['value']} "
                            f"[{a['primary']['status']}], {a['secondary']['name']} {a['secondary']['value']}% "
                            f"[{a['secondary']['status']}]" for a in arms)
        first = t["arms"][0]
        comparisons.append({"status": "analyzed", "comparison_id": t["comparison_id"],
                            "arms": [a["arm_id"] for a in t["arms"]], "varied": [first["changed_element"] or "not recorded"],
                            "held_fixed": [first["held_fixed"] or "not recorded"], "finding": finding})
        refs.append({"source_id": t["comparison_id"], "detail": "Completed comparison"})
    seen, unique = set(), []
    for r in refs:
        if r["source_id"] not in seen:
            seen.add(r["source_id"]); unique.append(r)
    rationale = (("Plan: " + "; ".join(parts) + ". ") if parts else "No pair has settled evidence that meets both metrics, so nothing is funded. ")
    if rejected:
        rationale += "Not funded: " + "; ".join(rejected[:4]) + ". "
    rationale += f"${ctx.facts.budget_usd - allocated} stays unallocated. (Deterministic fallback: {reason}.)"
    return Plan(ctx.facts.case_id, allocations, ctx.facts.budget_usd - allocated,
                [_metric_out(m) for m in metrics], [], comparisons, unique, rationale)


# ---------------------------------------------------------------- the agent loop

class CaseAgent:
    def __init__(self, store: EvidenceStore, cache: KnowledgeCache, llm: LLMClient | None):
        self.store, self.cache, self.llm = store, cache, llm
        self.system = system_prompt()

    def first_message(self, ctx: CaseContext) -> str:
        f = ctx.file
        brief_knowledge = self.cache.brief(ctx.facts.campaign_id)
        media = {}
        for ad_id, ad in ctx.ads.items():
            if ad.get("media_path"):
                notes = self.cache.media(ad["media_path"])
                media[ad_id] = {"media_path": ad["media_path"], "notes_cached": notes is not None,
                                **({"kind": notes.get("kind"), "summary": notes.get("summary"),
                                    "duration_s": notes.get("duration_s")} if notes else {})}
        payload = dict(f, brief_knowledge=brief_knowledge, media_index=media,
                       test_requirement=asdict(ctx.test_requirement))
        return ("Here is the case file for one client request. Answer the request in `request.question` and finish by "
                "calling submit_plan.\n\n<case_file>\n" + json.dumps(payload, ensure_ascii=False, separators=(",", ":"),
                                                                   default=_json_default) + "\n</case_file>")

    def run(self, facts: CaseFacts) -> tuple[Plan, CaseTrace]:
        trace = CaseTrace(facts.case_id)
        trace.record("request", facts=asdict(facts))
        ctx = CaseContext(self.store, facts)
        trace.record("test_requirement", **asdict(ctx.test_requirement))
        trace.record("evidence", case_file_chars=len(json.dumps(ctx.file, default=_json_default)),
                     baseline=[{"ad_id": a, "scope_id": s, "amount_usd": v} for (a, s), v in ctx.baseline.items()],
                     after_cutoff=sorted(ctx.hidden_ids))
        if self.llm is None:
            plan = fallback_plan(ctx, "offline mode")
            trace.record("final", source="fallback", reason="offline mode")
            return plan, trace
        try:
            plan = self._loop(ctx, trace)
        except LLMUnavailable as error:
            trace.record("error", error=str(error))
            plan = None
        if plan is None:
            plan = fallback_plan(ctx, "agent did not produce a valid plan")
            trace.record("final", source="fallback")
        else:
            trace.record("final", source="agent")
        return plan, trace

    def _loop(self, ctx: CaseContext, trace: CaseTrace) -> Plan | None:
        messages: list = [{"role": "user", "content": self.first_message(ctx)}]
        submissions = nudges = 0
        for turn in range(MAX_TURNS):
            response = self.llm.create(system=self.system, messages=messages, tools=TOOLS,
                                       usage_sink=trace.usage, purpose=f"case:{ctx.facts.case_id}:turn{turn}")
            messages.append({"role": "assistant", "content": response.content})
            uses = [b for b in response.content if getattr(b, "type", "") == "tool_use"]
            trace.record("model_turn", turn=turn, stop_reason=response.stop_reason, text=response_text(response)[:3000],
                         tool_calls=[{"name": b.name, "input": b.input} for b in uses])
            if response.stop_reason == "refusal":
                trace.record("refusal", details=str(getattr(response, "stop_details", None)))
                return None
            if not uses:
                nudges += 1
                if nudges > 2:
                    return None
                messages.append({"role": "user", "content": "Please finish by calling submit_plan with your final plan."})
                continue
            results, accepted = [], None
            for block in uses:
                try:
                    if response.stop_reason == "max_tokens":
                        raise ToolError("Your reply was cut off (max_tokens). Send a shorter tool call.")
                    if block.name == "submit_plan":
                        submissions += 1
                        plan, errors, warnings, extras = assemble_plan(ctx, block.input)
                        trace.record("review", attempt=submissions, errors=errors, warnings=warnings, **extras,
                                     test_spec=block.input.get("test_spec"), asks=block.input.get("asks"),
                                     understanding=block.input.get("understanding"),
                                     instructions=block.input.get("instructions"))
                        if errors and submissions < MAX_SUBMISSIONS:
                            raise ToolError("Plan rejected. Fix and resubmit:\n- " + "\n- ".join(errors))
                        if errors:
                            trace.record("review_failed", errors=errors)
                            return None
                        accepted = plan
                        content = "Plan accepted." + (" Notes: " + "; ".join(warnings) if warnings else "")
                    else:
                        content = self.dispatch(ctx, block.name, block.input)
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": content})
                    preview = content if isinstance(content, str) else "[media]"
                    trace.record("tool", name=block.name, ok=True, result=preview[:_RESULT_PREVIEW])
                except ToolError as error:
                    results.append({"type": "tool_result", "tool_use_id": block.id, "content": str(error),
                                    "is_error": True})
                    trace.record("tool", name=block.name, ok=False, result=str(error)[:_RESULT_PREVIEW])
            messages.append({"role": "user", "content": results})
            if accepted is not None:
                return accepted
        trace.record("turn_limit", turns=MAX_TURNS)
        return None

    def dispatch(self, ctx: CaseContext, name: str, args: Record):
        if name == "read_skill":
            try:
                return read_skill(args.get("name", ""))
            except KeyError as error:
                raise ToolError(str(error)) from error
        if name == "calculate":
            return calculate(str(args.get("expression", "")))
        if name == "run_allocation":
            allocations, _, notes = ctx.allocate(args.get("instructions") or {})
            allocated = sum((a.amount_usd for a in allocations), Decimal(0))
            got = {(a.ad_id, a.scope_id): a.amount_usd for a in allocations}
            return json.dumps({"allocations": [asdict(a) for a in allocations], "allocated_usd": allocated,
                               "unallocated_usd": ctx.facts.budget_usd - allocated,
                               "differs_from_baseline": got != ctx.baseline, "notes": notes}, default=_json_default)
        ad = ctx.ads.get(args.get("ad_id"))
        if ad is None or not ad.get("media_path"):
            raise ToolError(f"Unknown ad or no media: {args.get('ad_id')!r}")
        if name == "get_media_notes":
            notes = self.cache.media(ad["media_path"])
            if notes is None:
                return "No cached notes for this media yet. Use view_media to look at it."
            return json.dumps({"ad_id": ad["ad_id"], "media_path": ad["media_path"], **notes}, ensure_ascii=False)
        if name == "view_media":
            if not getattr(self.llm, "supports_images", True):
                raise ToolError("This model cannot inspect images. Use deepseek-flash or cached media notes")
            source = self.store.root / ad["media_path"]
            if source.suffix.lower() != ".mp4":
                return [{"type": "text", "text": f"{ad['ad_id']} image {ad['media_path']}"}, image_block(image_bytes(source))]
            try:
                frames = video_frames(source, self.cache.frames_dir(ad["media_path"]))
            except (OSError, RuntimeError, SubprocessError) as error:
                raise ToolError(f"Could not sample video frames: {error}") from error
            seconds = (args.get("seconds") or list(range(min(len(frames), MAX_FRAMES_PER_CALL))))[:MAX_FRAMES_PER_CALL]
            content = [{"type": "text", "text": f"{ad['ad_id']} video, {len(frames)} s long"}]
            for s in seconds:
                if 0 <= s < len(frames):
                    content += [{"type": "text", "text": f"t={timestamp(s)}"}, image_block(frames[s].read_bytes())]
            return content
        raise ToolError(f"Unknown tool {name!r}")
