# Campaign planning agent scaffold

This scaffold uses Python 3.10+ and the standard library. Run the following from the challenge repository root.

```bash
python3 code/main.py inspect --requests dataset/sample_marketing_requests.csv --case-id case_01 --case-id case_637
python3 code/main.py validate --requests dataset/sample_marketing_requests.csv dataset/sample_output.csv
```

`inspect` reads request facts and reports the visible evidence counts per case. It opens SQLite inputs read-only. `validate` checks case coverage, the published CSV shape, and budget arithmetic. The full case evaluator still needs evidence, reasoning, and decision checks.

## Implementation map

| File | Responsibility |
| --- | --- |
| `main.py` | Inspect, validate, and run commands. |
| `campaign_agent/models.py` | Request, evidence, and plan contracts. |
| `campaign_agent/evidence.py` | Campaign briefs, case scopes, and cutoff-filtered SQLite records. |
| `skills.md`, `campaign_agent/normalization.py` | Normalization instructions and the model stage that creates a `CaseSpec`. |
| `campaign_agent/metrics.py` | Latest visible snapshots, metric statuses, cohort math, and forecasts when requested. |
| `campaign_agent/comparisons.py` | Completed comparison analysis and proposed-test cost and timing checks. |
| `campaign_agent/creative.py` | Creative evidence, including copy, image details, video intervals, and placement requirements. |
| `campaign_agent/allocation.py` | Candidate eligibility and deterministic budget allocation. |
| `campaign_agent/planning.py` | Evidence-backed rationale, creative recommendations, and test design. |
| `campaign_agent/review.py` | Plan review and structured feedback. |
| `campaign_agent/workflow.py` | Independent case workers and one bounded revision. |
| `campaign_agent/output.py`, `campaign_agent/trace.py` | CSV, trace, and usage-report formats. |
| `evaluation/main.py` | Output validation and the extension point for a scored-case verdict. |

The unfinished stages raise `NotImplementedError` with their stage names. Start with normalization and metrics, then implement allocation. Creative observations and completed comparisons can inform eligibility and the allocation before planning writes the explanation. The evidence store currently retrieves the records attached to the case and exposes an ad lookup. Add targeted lookups for peer deliveries or related arms as needed. Record model calls and token usage on the case trace when provider integration is added.

## Scored run once the stages are implemented

```bash
python3 code/main.py run --workers 4
python3 code/main.py validate output.csv
```

`run` collects results in request order and writes `output.csv` at the repository root, with `scored_traces.jsonl` and `usage_report.md` under `code/evaluation/`. It stops on an unfinished stage or a blocking issue so it cannot produce a submission from partial case results. Complete the independent evaluator in `evaluation/main.py` to generate one verdict per scored case in `evaluation/evaluation.md`. Follow the repository's [submission guide](../SUBMISSION.md) when packaging.
