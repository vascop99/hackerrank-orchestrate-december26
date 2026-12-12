"""Case-level trace and model usage records."""

import json
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from pathlib import Path

from .models import Record


@dataclass(frozen=True)
class ModelUsage:
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: Decimal


@dataclass
class CaseTrace:
    case_id: str
    events: list[Record] = field(default_factory=list)
    usage: list[ModelUsage] = field(default_factory=list)

    def record(self, stage: str, **details) -> None:
        self.events.append({"stage": stage, **details})


def write_traces(path: Path, traces: list[CaseTrace]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for trace in traces:
            handle.write(json.dumps(asdict(trace), default=str, ensure_ascii=False) + "\n")


def write_usage_report(path: Path, traces: list[CaseTrace]) -> None:
    lines = ["# Model usage", "", f"Requests: {len(traces)}", ""]
    groups: dict[tuple[str, str], list[ModelUsage]] = {}
    for trace in traces:
        for call in trace.usage:
            groups.setdefault((call.provider, call.model), []).append(call)

    lines.extend([
        "| Provider | Model | Calls | Input tokens | Output tokens | Estimated USD |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ])
    total_calls = total_input = total_output = 0
    total_cost = Decimal(0)
    for (provider, model), calls in sorted(groups.items()):
        input_tokens = sum(call.input_tokens for call in calls)
        output_tokens = sum(call.output_tokens for call in calls)
        cost = sum(call.estimated_cost_usd for call in calls)
        lines.append(f"| {provider} | {model} | {len(calls)} | {input_tokens} | {output_tokens} | {cost} |")
        total_calls += len(calls)
        total_input += input_tokens
        total_output += output_tokens
        total_cost += cost
    total_tokens = total_input + total_output
    lines.extend([
        f"| **Total** | | {total_calls} | {total_input} | {total_output} | {total_cost} |",
        "",
        f"Total tokens: {total_tokens}",
    ])
    if traces:
        lines.append(f"Average tokens per request: {Decimal(total_tokens) / len(traces):.2f}")
        lines.append(f"Estimated USD per request: {total_cost / len(traces):.6f}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
