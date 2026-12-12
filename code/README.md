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
| `campaign_agent/allocation.py`, `campaign_agent/optimizer.py` | Candidate eligibility and deterministic budget allocation in whole cents. |
| `campaign_agent/planning.py` | Evidence-backed rationale, creative recommendations, and test design. |
| `campaign_agent/review.py` | Plan review and structured feedback. |
| `campaign_agent/workflow.py` | Independent case workers and one bounded revision. |
| `campaign_agent/output.py`, `campaign_agent/trace.py` | CSV, trace, and usage-report formats. |
| `evaluation/main.py` | Output validation and the extension point for a scored-case verdict. |

The unfinished stages raise `NotImplementedError` with their stage names. The allocation stage can run independently with hand-authored `CaseSpec` and metric inputs. The full pipeline still needs normalization, metric calculation, comparison and creative analysis, plan generation, and review. The evidence store currently retrieves the records attached to the case and exposes an ad lookup. Add targeted lookups for peer deliveries or related arms as needed. Record model calls and token usage on the case trace when provider integration is added.

## Allocation inputs and assumptions

- Supply one metric object per `(ad_variant_id, scope.scope_id)`, using the decision-metric fields from the [output guide](../dataset/output_json.md). Include `spend_usd` and `qualifying_outcomes` for a historical outcomes-per-dollar rate. For cost-per-outcome records, the allocator can use the confirmed `primary.value` when the counts are absent. Include the secondary numerator and denominator when available so the limit check uses the exact rate.
- For net value, use the case's `outcome_value_usd` and `incentive_cost_usd`, or supply these fields on a metric object when signed terms apply to a particular candidate. The allocator subtracts the incentive and media spend and funds only positive expected contribution.
- A case can narrow rollout with `rollout.scope_filter.region_label`, `rollout.scope_filter.scope_ids`, or `rollout.ad_ids`. It can set `rollout.min_confirmed_outcomes` and `rollout.effective_on`. The default effective date is `as_of`. A comparison or creative finding can block an exact pair by supplying its metric-style IDs and `eligible_for_rollout: false`.
- Use `rollout.shared_caps` for additional caps. Each item takes `max_spend_usd`, optional `ad_ids` and `scope_ids` selectors, and optional `reported_on` and `effective_on` dates. The allocator selects the latest visible, effective version for each group. Overlapping caps are enforced jointly.
- Use `rollout.booking` for whole-block cases. Set `allow_partial_blocks: false`, `max_blocks`, and `quotes`. Each quote identifies a pair by `ad_variant_id` and `scope.scope_id`, with either signed `amount_usd` or an applicable `limit_id`. Score each block using projected outcomes rounded down to a whole outcome.
- Use `test.budget_policy: reserve` and `test.reserve_usd` only for an explicit reservation. An `evaluate_after_rollout` proposal leaves the rollout budget available and checks feasibility separately.

The allocator assumes outcomes scale with historical spend for the purpose of comparing rollout options. For `cost_per_outcome`, it maximizes supported spend first and projected outcomes second, which minimizes projected cost per outcome at that spend. For volume or net value, it maximizes expected outcomes or expected net contribution respectively, and prefers lower spend on ties. The explicit `fill_supported_rollout_up_to_signed_cap` policy puts supported spend first. Use the normalization stage to supply these policies and constraints from the case rather than having the optimizer read prose.

Run the allocation tests from `code/`:

```bash
python3 -B -m unittest discover -s tests -v
```

## Scored run once the stages are implemented

```bash
python3 code/main.py run --workers 4
python3 code/main.py validate output.csv
```

`run` collects results in request order and writes `output.csv` at the repository root, with `scored_traces.jsonl` and `usage_report.md` under `code/evaluation/`. It stops on an unfinished stage or a blocking issue so it cannot produce a submission from partial case results. Complete the independent evaluator in `evaluation/main.py` to generate one verdict per scored case in `evaluation/evaluation.md`. Follow the repository's [submission guide](../SUBMISSION.md) when packaging.
