"""Independent checks of the published CSV contract.

Evidence, reasoning, and decision verdicts require the completed evaluator.
This module validates coverage, structure, and arithmetic without a model.
"""

import csv
import json
from decimal import Decimal
from pathlib import Path

from campaign_agent.agent import CaseContext
from campaign_agent.case_file import limit_in_force
from campaign_agent.evidence import EvidenceStore
from campaign_agent.models import CaseFacts, Record
from campaign_agent.output import JSON_COLUMNS, OUTPUT_COLUMNS, validate_row
from campaign_agent.test_requirements import check_test_proposals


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


def evaluate_case(case: CaseFacts, row: dict[str, str], trace: Record, dataset: Path,
                  store: EvidenceStore | None = None, expected: dict[str, str] | None = None) -> Record:
    """Audit one case's row and trace against the raw evidence. Returns a verdict with reasons.

    FAIL: a hard rule is broken (contract, budget, ineligible or over-cap funding, hidden or unknown
    evidence, wrong test arithmetic, invented test arms). WARN: weaker signals (fallback plan, no
    support cited for a funded pair, rationale missing a stated deviation, disagreement with a worked
    answer). PASS otherwise.
    """
    store = store or EvidenceStore(dataset)
    fails: list[str] = []
    warns: list[str] = []
    checks: dict[str, bool] = {}
    try:
        validate_row(row, case)
        checks["contract"] = True
    except ValueError as error:
        return {"case_id": case.case_id, "verdict": "FAIL", "fails": [f"contract: {error}"], "warns": [], "checks": {}}

    cells = {c: json.loads(row[c], parse_float=Decimal) for c in JSON_COLUMNS}
    ctx = CaseContext(store, case)
    metrics = {(m["ad_variant_id"], m["scope"]["scope_id"]): m for m in ctx.metrics}
    scopes = {s["scope_id"]: s for s in ctx.file["scopes"]}
    as_of = case.as_of.isoformat()
    funded = {(a["ad_variant_id"], a["scope"]["scope_id"]): Decimal(str(a["allocation_usd"])) for a in cells["allocations_json"]}
    total = sum(funded.values(), Decimal(0))

    # decision: eligibility, caps, limits in force
    per_scope: dict[str, Decimal] = {}
    for (ad, scope), amount in funded.items():
        per_scope[scope] = per_scope.get(scope, Decimal(0)) + amount
        s = scopes.get(scope)
        if s is None or not s["eligible"]:
            fails.append(f"funds {ad} in {scope}, which is not an eligible scope of this case")
            continue
        if ctx.ads.get(ad, {}).get("ad_source") != "campaign":
            fails.append(f"funds {ad}, which is not a campaign ad")
        m = metrics.get((ad, scope))
        if m is None or m["primary"]["status"] != "confirmed" and m.get("outcomes_status") != "confirmed":
            fails.append(f"funds {ad}/{scope} without confirmed primary evidence")
        elif m["secondary"]["status"] != "confirmed" or m["secondary"]["meets_limit"] is not True:
            fails.append(f"funds {ad}/{scope} although the secondary metric is {m['secondary']['status']} "
                         f"(meets_limit={m['secondary']['meets_limit']})")
        lim = limit_in_force(ctx.evidence.limits, scope, ad, as_of)
        if lim and lim.get("max_spend_usd") is not None and amount > Decimal(str(lim["max_spend_usd"])):
            fails.append(f"{ad}/{scope} gets ${amount}, above the ad limit in force {lim['limit_id']} (${lim['max_spend_usd']})")
    for scope, amount in per_scope.items():
        cap = scopes.get(scope, {}).get("max_spend_usd")
        if cap is not None and amount > Decimal(str(cap)):
            fails.append(f"{scope} gets ${amount}, above its ${cap} cap")
    checks["decision_within_limits"] = not fails
    if total > case.budget_usd:
        fails.append("allocations exceed the budget")

    # evidence: every cited ID exists and was visible at as_of
    cited = [r.get("source_id") for r in cells["evidence_refs_json"]]
    hidden = [i for i in cited if i in ctx.hidden_ids]
    unknown = [i for i in cited if i not in ctx.valid_ids and i not in ctx.hidden_ids]
    if hidden:
        fails.append(f"cites records published after as_of: {hidden}")
    if unknown:
        fails.append(f"cites unknown IDs: {unknown}")
    for pair in funded:
        m = metrics.get(pair)
        support = set((m or {}).get("delivery_ids", [])) | {x for x in (m or {}).get("source_ids", {}).get("outcome_reports", []) if x}
        if not support & set(cited):
            warns.append(f"no delivery or outcome report cited for funded pair {pair}")
    checks["evidence_grounded"] = not hidden and not unknown

    # comparisons: required proposals, real test arms, and test arithmetic
    proposal_issues = check_test_proposals(ctx.test_requirement, cells["comparisons_json"])
    fails.extend(proposal_issues)
    checks["test_proposal_complete"] = not proposal_issues
    for comp in cells["comparisons_json"]:
        if comp.get("status") == "analyzed":
            test = ctx.tests.get(comp.get("comparison_id"))
            if test is None:
                fails.append(f"analyzed comparison {comp.get('comparison_id')} is not visible in this case")
            elif set(comp.get("arms") or []) - {a["arm_id"] for a in test["arms"]}:
                fails.append(f"comparison {test['comparison_id']} lists arms that do not exist")
        elif comp.get("status") == "proposed":
            est, avail = comp.get("estimated_cost_usd"), comp.get("available_for_test_usd")
            if avail is not None and Decimal(str(avail)) != case.budget_usd - total:
                warns.append(f"available_for_test_usd {avail} differs from budget minus rollout {case.budget_usd - total}")
            if est is not None and avail is not None and "fits_budget" in comp \
                    and comp["fits_budget"] != (Decimal(str(est)) <= Decimal(str(avail))):
                fails.append("fits_budget contradicts estimated_cost_usd and available_for_test_usd")
    checks["comparisons_consistent"] = not any("comparison" in f or "fits_budget" in f for f in fails)

    # decision metrics agree with the evidence
    for dm in cells["decision_metrics_json"]:
        m = metrics.get((dm.get("ad_variant_id"), (dm.get("scope") or {}).get("scope_id")))
        if m is None:
            warns.append(f"decision metric for unknown pair {dm.get('ad_variant_id')}")
        elif dm["secondary"].get("status") != m["secondary"]["status"]:
            warns.append(f"secondary status for {dm['ad_variant_id']} differs from the evidence")

    # trace: what the agent retrieved and did
    events = trace.get("events", []) if trace else []
    final = next((e for e in reversed(events) if e.get("stage") == "final"), {})
    if not trace:
        warns.append("no trace for this case")
    elif final.get("source") != "agent":
        warns.append(f"plan came from the deterministic fallback ({final.get('reason', 'agent failed')})")
    reviews = [e for e in events if e.get("stage") == "review"]
    tools = [e.get("name") for e in events if e.get("stage") == "tool"]
    if reviews and reviews[-1].get("differs_from_baseline"):
        understanding = reviews[-1].get("understanding") or {}
        if not understanding.get("constraints"):
            warns.append("allocation differs from the baseline but no constraint was recorded to justify it")
    if not row["rationale"].strip() or len(row["rationale"]) > 1500:
        warns.append("rationale missing or too long")

    if expected:
        want = {(a["ad_variant_id"], a["scope"]["scope_id"]): Decimal(str(a["allocation_usd"]))
                for a in json.loads(expected["allocations_json"])}
        checks["matches_worked_allocation"] = want == funded
        if want != funded:
            warns.append(f"allocation differs from the worked answer {want}")

    verdict = "FAIL" if fails else "WARN" if warns else "PASS"
    return {"case_id": case.case_id, "verdict": verdict, "fails": fails, "warns": warns, "checks": checks,
            "source": final.get("source"), "model_calls": len(trace.get("usage", [])) if trace else 0,
            "tools_used": sorted(set(tools)), "review_attempts": len(reviews)}


def write_evaluation(path: Path, results: list[Record], title: str) -> None:
    counts = {v: sum(r["verdict"] == v for r in results) for v in ("PASS", "WARN", "FAIL")}
    check_names = sorted({k for r in results for k in r.get("checks", {})})
    lines = [f"# Evaluation: {title}", "", f"Cases: {len(results)} | PASS {counts['PASS']} | WARN {counts['WARN']} | FAIL {counts['FAIL']}", ""]
    if check_names:
        lines += ["| Check | Passed |", "| --- | ---: |"]
        for name in check_names:
            ran = [r for r in results if name in r.get("checks", {})]
            lines.append(f"| {name} | {sum(r['checks'][name] for r in ran)}/{len(ran)} |")
        lines.append("")
    lines += ["Verdicts are computed by code (no model) from the output row, the run trace and the raw dataset.",
              "FAIL = a hard rule broken; WARN = weaker signal worth a look; PASS = no issue found.", "",
              "| Case | Verdict | Source | Calls | Tools | Reviews | Issues |", "| --- | --- | --- | ---: | --- | ---: | --- |"]
    for r in results:
        issues = "; ".join(r["fails"] + r["warns"]).replace("|", "/") or "-"
        lines.append(f"| {r['case_id']} | {r['verdict']} | {r.get('source') or '-'} | {r.get('model_calls', 0)} | "
                     f"{', '.join(r.get('tools_used', [])) or '-'} | {r.get('review_attempts', 0)} | {issues} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
