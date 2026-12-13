"""CLI for inspecting cases, validating CSVs, and running the agent."""

import argparse
import json
import sqlite3
import sys
from functools import partial
from pathlib import Path

from campaign_agent.case_file import build_case_file, write_case_file
from campaign_agent.evidence import EvidenceStore
from campaign_agent.models import CaseFacts, read_requests
from campaign_agent.output import write_plans
from campaign_agent.trace import write_traces, write_usage_report
from campaign_agent.workflow import evidence_summary, run_cases
from campaign_agent.agent import CaseAgent
from campaign_agent.knowledge import KnowledgeCache
from campaign_agent.llm import DEFAULT_PROVIDER, PROVIDERS, LLMUnavailable, make_adapter
from campaign_agent.runner import append_phase0_usage, phase0_traces, run_all, write_rows
from campaign_agent.trace import CaseTrace
from evaluation.main import evaluate_case, validate_submission, write_evaluation
from evaluation.timing import RawData


CODE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = CODE_ROOT.parent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dataset", type=Path, default=REPO_ROOT / "dataset")
    common.add_argument("--requests", type=Path, help="Request CSV, defaults to marketing_requests.csv")

    inspect = commands.add_parser("inspect", parents=[common], help="Inspect input and cutoff-filtered evidence")
    inspect.add_argument("--case-id", action="append", help="Limit inspection to this case ID, repeatable")
    inspect.add_argument("--workers", type=int, default=4)

    build = commands.add_parser("build-cases", parents=[common], help="Write one as_of-filtered case file per request")
    build.add_argument("--out", type=Path, default=REPO_ROOT / "case_files")
    build.add_argument("--case-id", action="append", help="Limit to this case ID, repeatable")

    validate = commands.add_parser("validate", parents=[common], help="Validate an existing CSV's output contract")
    validate.add_argument("csv", type=Path)

    evaluate = commands.add_parser("evaluate", parents=[common], help="Code-only verdict per case -> evaluation.md")
    evaluate.add_argument("csv", type=Path)
    evaluate.add_argument("--traces", type=Path, default=CODE_ROOT / "evaluation" / "scored_traces.jsonl")
    evaluate.add_argument("--expected", type=Path, help="Worked answers to compare with (e.g. dataset/sample_output.csv)")
    evaluate.add_argument("--knowledge", type=Path, default=CODE_ROOT / "knowledge_cache", help="Checked creative evidence cache")
    evaluate.add_argument("--out", type=Path, default=CODE_ROOT / "evaluation" / "evaluation.md")

    model = argparse.ArgumentParser(add_help=False)
    model.add_argument("--provider", default=DEFAULT_PROVIDER, choices=list(PROVIDERS),
                       help="Model provider (env CAMPAIGN_AGENT_PROVIDER): anthropic = Claude, openai = ChatGPT, deepseek")
    model.add_argument("--model", help="Model ID (env CAMPAIGN_AGENT_MODEL); default per provider: "
                       + ", ".join(f"{p}={d or 'required'}" for p, (d, _) in PROVIDERS.items()))
    model.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"],
                       help="Reasoning effort where the provider supports it (Claude default medium)")
    # The knowledge cache ships inside code/ (and so in code.zip): DeepSeek runs rely on the media notes stored there
    # (deepseek-v4-pro cannot view creatives at all; deepseek-flash can cite them instead of paying for every frame).
    # One cache serves every provider because cache keys do not include the model. Frames are regenerable and stay
    # outside code/.
    model.add_argument("--knowledge", type=Path, default=CODE_ROOT / "knowledge_cache",
                       help="Knowledge cache (briefs, media notes, findings); default code/knowledge_cache")
    model.add_argument("--frames", type=Path, default=REPO_ROOT / "knowledge_cache" / "frames",
                       help="Where 1 fps video frames are extracted (not shipped); default knowledge_cache/frames")

    prepare = commands.add_parser("prepare-knowledge", parents=[common, model],
                                  help="Phase 0: digest every brief and media file once (cached, idempotent)")
    prepare.add_argument("--workers", type=int, default=4)
    prepare.add_argument("--status", action="store_true", help="Only report what is missing; no model calls")

    run = commands.add_parser("run", parents=[common, model], help="Run one agent per case and write output.csv")
    run.add_argument("--workers", type=int, default=4)
    run.add_argument("--case-id", action="append", help="Limit to this case ID, repeatable")
    run.add_argument("--offline", action="store_true", help="No model: deterministic fallback plans")
    run.add_argument("--run-dir", type=Path, help="Override the per-provider directory for saved case results")
    run.add_argument("--fresh", action="store_true", help="Ignore saved per-case results")
    run.add_argument("--output", type=Path, default=REPO_ROOT / "output.csv")
    run.add_argument("--traces", type=Path, default=CODE_ROOT / "evaluation" / "scored_traces.jsonl")
    run.add_argument("--usage-report", type=Path, default=CODE_ROOT / "evaluation" / "usage_report.md")
    return parser


def inspect_case(store: EvidenceStore, case: CaseFacts) -> dict:
    return {"case_id": case.case_id, "as_of": case.as_of.isoformat(), **evidence_summary(store.for_case(case))}


def check_run_paths(args: argparse.Namespace, requests: Path) -> None:
    dataset = args.dataset.resolve()
    outputs = [args.output.resolve(), args.traces.resolve(), args.usage_report.resolve()]
    if len(set(outputs)) != len(outputs):
        raise ValueError("CSV, trace, and usage paths must be different")
    if any(path.is_relative_to(dataset) or path == requests.resolve() for path in outputs):
        raise ValueError("Run outputs must be outside the input dataset and cannot overwrite the request CSV")
    if any(not path.parent.is_dir() for path in outputs):
        raise ValueError("Output directories must exist before running")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    requests = args.requests or args.dataset / "marketing_requests.csv"
    try:
        cases = read_requests(requests)
        if args.command == "validate":
            issues = validate_submission(args.csv, cases)
            if issues:
                for issue in issues:
                    print(issue, file=sys.stderr)
                return 1
            print(f"CSV contract passed for {len(cases)} case(s).")
            return 0

        store = EvidenceStore(args.dataset)
        if args.command == "evaluate":
            import csv as _csv
            rows = {r["case_id"]: r for r in _csv.DictReader(args.csv.open(encoding="utf-8", newline=""))}
            traces = {}
            if args.traces.exists():
                for line in args.traces.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        t = json.loads(line)
                        traces[t["case_id"]] = t
            expected = {r["case_id"]: r for r in _csv.DictReader(args.expected.open(encoding="utf-8"))} if args.expected else {}
            missing = [c.case_id for c in cases if c.case_id not in rows]
            if missing:
                raise ValueError(f"{len(missing)} case(s) missing from {args.csv}")
            cache = KnowledgeCache(args.knowledge, args.dataset)
            raw = RawData(args.dataset)
            try:
                results = [evaluate_case(c, rows[c.case_id], traces.get(c.case_id), args.dataset, store,
                                         expected.get(c.case_id), cache, raw)
                           for c in cases]
            finally:
                raw.close()
            write_evaluation(args.out, results, f"{args.csv.name} ({len(results)} cases)")
            summary = {v: sum(r["verdict"] == v for r in results) for v in ("PASS", "WARN", "FAIL")}
            print(f"Wrote {args.out}: {summary}")
            return 0
        if args.command == "build-cases":
            if args.out.resolve().is_relative_to(args.dataset.resolve()):
                raise ValueError("Case files must be written outside the input dataset")
            selected = [c for c in cases if not args.case_id or c.case_id in args.case_id]
            for case in selected:
                write_case_file(build_case_file(store, case), args.out)
            print(f"Wrote {len(selected)} case files to {args.out}")
            return 0
        if args.command == "inspect":
            if args.case_id:
                missing = set(args.case_id) - {case.case_id for case in cases}
                if missing:
                    raise ValueError(f"Unknown case IDs: {', '.join(sorted(missing))}")
                cases = [case for case in cases if case.case_id in args.case_id]
            print(json.dumps(run_cases(partial(inspect_case, store), cases, args.workers), indent=2))
            return 0

        if args.command == "prepare-knowledge":
            cache = KnowledgeCache(args.knowledge, args.dataset, args.frames)
            llm = make_adapter(args.provider, args.model, args.effort)
            if args.status:
                state = cache.status(store, llm.model)
                print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in state.items()}))
                return 0
            llm._sdk()
            trace = CaseTrace("phase0")
            result = cache.prepare(store, llm, args.workers, trace)
            append_phase0_usage(args.knowledge, trace)
            print(json.dumps(result, indent=1))
            return 1 if result["failed"] else 0

        check_run_paths(args, requests)
        if args.case_id:
            missing = set(args.case_id) - {case.case_id for case in cases}
            if missing:
                raise ValueError(f"Unknown case IDs: {', '.join(sorted(missing))}")
            cases = [case for case in cases if case.case_id in args.case_id]
        llm = None if args.offline else make_adapter(args.provider, args.model, args.effort)
        mode = "offline" if llm is None else f"{llm.provider}:{llm.model}:{llm.effort or 'default'}"
        run_dir = args.run_dir or REPO_ROOT / "agent_runs" / mode.replace(":", "_").replace("/", "_")
        cache = KnowledgeCache(args.knowledge, args.dataset, args.frames)
        if llm is not None:
            llm._sdk()  # preflight: SDK installed and credentials present, else stop instead of 500 fallbacks
            state = cache.status(store, llm.model)
            if state["briefs_stale"] or state["media_stale"]:
                print(f"Note: knowledge cache incomplete ({len(state['briefs_stale'])} briefs, "
                      f"{len(state['media_stale'])} media missing); run prepare-knowledge first for best results.")
        rows, traces = run_all(CaseAgent(store, cache, llm), cases, run_dir, args.workers, mode, args.fresh)
        write_rows(args.output, cases, rows)
        write_traces(args.traces, traces)
        write_usage_report(args.usage_report, traces, preparation=phase0_traces(args.knowledge))
        print(f"Wrote {len(rows)} plans to {args.output}")
        return 0
    except (ValueError, KeyError, OSError, sqlite3.Error, NotImplementedError, RuntimeError, LLMUnavailable) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
