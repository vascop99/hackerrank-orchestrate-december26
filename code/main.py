"""CLI for inspecting cases, validating CSVs, and running the agent."""

import argparse
import json
import sqlite3
import sys
from functools import partial
from pathlib import Path

from campaign_agent.evidence import EvidenceStore
from campaign_agent.models import CaseFacts, read_requests
from campaign_agent.output import write_plans
from campaign_agent.trace import write_traces, write_usage_report
from campaign_agent.workflow import evidence_summary, run_case, run_cases
from evaluation.main import validate_submission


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

    validate = commands.add_parser("validate", parents=[common], help="Validate an existing CSV's output contract")
    validate.add_argument("csv", type=Path)

    run = commands.add_parser("run", parents=[common], help="Generate plans with the implemented agent stages")
    run.add_argument("--workers", type=int, default=4)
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
        if args.command == "inspect":
            if args.case_id:
                missing = set(args.case_id) - {case.case_id for case in cases}
                if missing:
                    raise ValueError(f"Unknown case IDs: {', '.join(sorted(missing))}")
                cases = [case for case in cases if case.case_id in args.case_id]
            print(json.dumps(run_cases(partial(inspect_case, store), cases, args.workers), indent=2))
            return 0

        check_run_paths(args, requests)
        results = run_cases(partial(run_case, store), cases, args.workers)
        plans = [plan for plan, _ in results]
        traces = [trace for _, trace in results]
        write_plans(args.output, cases, plans)
        write_traces(args.traces, traces)
        write_usage_report(args.usage_report, traces)
        print(f"Wrote {len(plans)} plans to {args.output}")
        return 0
    except (ValueError, KeyError, OSError, sqlite3.Error, NotImplementedError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
