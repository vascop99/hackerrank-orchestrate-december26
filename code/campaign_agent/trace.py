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
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0
    purpose: str = ""
    priced: bool = True  # False when no price is configured for the model (cost shown as 0)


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


def _usage_table(traces: list[CaseTrace]) -> tuple[list[str], int, Decimal]:
    groups: dict[tuple[str, str], list[ModelUsage]] = {}
    for trace in traces:
        for call in trace.usage:
            groups.setdefault((call.provider, call.model), []).append(call)

    lines = [
        "| Provider | Model | Calls | Input tokens | Cache write | Cache read | Output tokens | Estimated USD |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    total_calls = total_input = total_output = total_write = total_read = 0
    total_cost = Decimal(0)
    for (provider, model), calls in sorted(groups.items()):
        input_tokens = sum(call.input_tokens for call in calls)
        output_tokens = sum(call.output_tokens for call in calls)
        cost = sum((call.estimated_cost_usd for call in calls), Decimal(0))
        write = sum(call.cache_creation_input_tokens for call in calls)
        read = sum(call.cache_read_input_tokens for call in calls)
        shown = cost if all(call.priced for call in calls) else f"{cost} (unpriced model: set CAMPAIGN_AGENT_PRICES)"
        lines.append(f"| {provider} | {model} | {len(calls)} | {input_tokens} | {write} | {read} | {output_tokens} | {shown} |")
        total_write += write
        total_read += read
        total_calls += len(calls)
        total_input += input_tokens
        total_output += output_tokens
        total_cost += cost
    total_tokens = total_input + total_output + total_write + total_read
    lines.extend([
        f"| **Total** | | {total_calls} | {total_input} | {total_write} | {total_read} | {total_output} | {total_cost} |",
        "",
        f"Total tokens: {total_tokens} "
        f"(uncached input {total_input}, cache write {total_write}, cache read {total_read}, output {total_output})",
    ])
    return lines, total_tokens, total_cost


def write_usage_report(path: Path, traces: list[CaseTrace], *, preparation: list[CaseTrace] | None = None) -> None:
    lines = ["# Model usage", "", f"Requests: {len(traces)}", ""]
    scored, total_tokens, total_cost = _usage_table(traces)
    lines.extend(scored)
    if traces:
        lines += [f"Average tokens per request: {Decimal(total_tokens) / len(traces):.2f}",
                  f"Estimated USD per request: {total_cost / len(traces):.6f}"]
    if preparation:
        prep, _, _ = _usage_table(preparation)
        lines += ["", "## Knowledge preparation recorded in the cache", "", *prep]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
