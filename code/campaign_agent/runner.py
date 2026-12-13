"""Run the agent over many cases, one agent per case, with resumable per-case results.

Each finished case is saved to <run_dir>/<case_id>.json (CSV row + trace). A rerun skips saved cases,
so an interrupted or partly failed run never pays twice for the same case. When a case is run again,
the earlier result moves to <run_dir>/history/<case_id>.<UTC time>.json.
"""

from __future__ import annotations

import csv
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from evaluation.main import evaluate_case

from .agent import CaseAgent
from .models import CaseFacts
from .output import OUTPUT_COLUMNS, to_csv_row, validate_row
from .trace import CaseTrace, ModelUsage


def _save(path: Path, row: dict, trace: CaseTrace, mode: str) -> None:
    """Save a finished case. An earlier result for the case is kept under history/, never overwritten."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        history = path.parent / "history"
        history.mkdir(exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path.replace(history / f"{path.stem}.{stamp}.json")
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"mode": mode, "row": row, "trace": asdict(trace)}, default=str, ensure_ascii=False),
                   encoding="utf-8")
    tmp.replace(path)


def load_trace(data: dict) -> CaseTrace:
    usage = [ModelUsage(**{**u, "estimated_cost_usd": Decimal(str(u["estimated_cost_usd"]))}) for u in data["usage"]]
    return CaseTrace(data["case_id"], data["events"], usage)


def run_all(agent: CaseAgent, cases: list[CaseFacts], run_dir: Path, workers: int, mode: str,
            fresh: bool = False, progress=print) -> tuple[list[dict], list[CaseTrace]]:
    results: dict[str, tuple[dict, CaseTrace]] = {}
    todo = []
    for case in cases:
        path = run_dir / f"{case.case_id}.json"
        if path.exists() and not fresh:
            saved = json.loads(path.read_text(encoding="utf-8"))
            if saved.get("mode") == mode:
                row = saved["row"]
                trace_data = saved["trace"]
                final = next((e for e in reversed(trace_data["events"]) if e.get("stage") == "final"), {})
                # Retry fallbacks and cached plans that fail the current checks in a model-backed run.
                if mode == "offline" or (final.get("source") == "agent" and not evaluate_case(
                    case, row, trace_data, agent.store.root, agent.store, cache=agent.cache,
                )["fails"]):
                    results[case.case_id] = (row, load_trace(trace_data))
                    continue
        todo.append(case)
    progress(f"{len(results)} case(s) reused from {run_dir}, {len(todo)} to run")

    def one(case: CaseFacts):
        plan, trace = agent.run(case)
        row = to_csv_row(plan)
        validate_row(row, case)
        _save(run_dir / f"{case.case_id}.json", row, trace, mode)
        return case.case_id, row, trace

    failures = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(one, case): case for case in todo}
        for n, future in enumerate(as_completed(futures), 1):
            case = futures[future]
            try:
                case_id, row, trace = future.result()
                results[case_id] = (row, trace)
                cost = sum((u.estimated_cost_usd for u in trace.usage), Decimal(0))
                source = next((e.get("source") for e in reversed(trace.events) if e["stage"] == "final"), "?")
                progress(f"[{n}/{len(todo)}] {case_id}: {source}, {len(trace.usage)} call(s), ${cost}")
            except Exception as error:  # report and continue; the case can be rerun
                failures.append(f"{case.case_id}: {type(error).__name__}: {error}")
                progress(f"[{n}/{len(todo)}] {case.case_id}: FAILED {type(error).__name__}: {error}")
    if failures:
        raise RuntimeError(f"{len(failures)} case(s) failed; rerun to retry them:\n" + "\n".join(failures))
    rows = [results[c.case_id][0] for c in cases]
    traces = [results[c.case_id][1] for c in cases]
    return rows, traces


def write_rows(path: Path, cases: list[CaseFacts], rows: list[dict]) -> None:
    for case, row in zip(cases, rows):
        validate_row(row, case)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def phase0_traces(cache_root: Path) -> list[CaseTrace]:
    log = cache_root / "usage.jsonl"
    if not log.exists():
        return []
    return [load_trace(json.loads(line)) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_phase0_usage(cache_root: Path, trace: CaseTrace) -> None:
    cache_root.mkdir(parents=True, exist_ok=True)
    with (cache_root / "usage.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(asdict(trace), default=str, ensure_ascii=False) + "\n")
