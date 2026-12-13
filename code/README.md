# Campaign planning agent

Use Python 3.10+ and run the following from the challenge repository root. See the provider setup below for model-backed runs.

```bash
python3 code/main.py inspect --requests dataset/sample_marketing_requests.csv --case-id case_01 --case-id case_637
python3 code/main.py validate --requests dataset/sample_marketing_requests.csv dataset/sample_output.csv
```

`inspect` reads request facts and reports the visible evidence counts per case. It opens SQLite inputs read-only. `validate` checks case coverage, the published CSV shape, and budget arithmetic. Use `evaluate` to audit plans and traces.

## Reproduce the submitted `output.csv`

Unpack `code.zip` as `code/` in the challenge checkout, next to `dataset/`. Then run from the repository root:

```bash
export DEEPSEEK_API_KEY=...                              # DeepSeek uses the standard library: no pip install
python3 code/main.py run --provider deepseek --workers 8  # -> output.csv, code/evaluation/scored_traces.jsonl,
                                                          #    code/evaluation/usage_report.md
python3 code/main.py evaluate output.csv                  # -> code/evaluation/evaluation.md
```

No preparation step is needed: `code/knowledge_cache/` ships the 80 frame-checked media notes and the 30 brief
digests, which `deepseek-flash` made with `prepare-knowledge` for about $0.12.

Facts of the submitted run:
- **Model:** `deepseek-flash` through DeepSeek's Anthropic-compatible Messages endpoint.
- **Plans:** 500 cases, all 500 written by the agent, none by the fallback.
- **Usage:** 2,888 model calls in the final traces, $7.12 at DeepSeek's published peak rates (about $0.014 per case).
- **Evaluator:** 317 PASS / 183 WARN / 0 FAIL. The warnings are review notes, mostly creative details that code
  cannot confirm.
- **Samples:** on the 37 sample requests, the same setup matched 37/37 worked allocations.

**Nondeterminism and how the file was assembled.** Model output varies between runs, so a fresh run gives different
wording and occasionally a different decision. `run` saves each finished case under
`agent_runs/<provider>_<model>_<effort>/`. Running the same command again reuses every saved plan that came from the
agent and still passes the evaluator, and re-runs the others: fallbacks, crashes, and plans that fail the current
checks. An earlier result moves to `history/` and is never overwritten. The submitted file came from three runs of
the command above:
1. **First run:** 498 cases. Two crashed: a connection reset, and a malformed tool argument. Both are now handled.
2. **Second run:** re-ran 21 cases, after false alarms in the creative-quote and A/B-finding checks were fixed.
3. **Third run:** re-ran the last 2 fallbacks.

`--fresh` ignores saved results and runs everything again.

**How comparison results are used.** For a completed A/B test, code pools each arm's visible deliveries and computes
the arm's metrics and statuses. The agent reports the test in `comparisons_json` as `analyzed`, giving the varied
and held-fixed elements from the recorded design. The checks then confirm:
- every recorded arm is reported exactly once;
- quoted costs, rates and limit results match the arm metrics;
- nothing claimed as held fixed actually changed between arms;
- a single element is not credited when several changed.

The result informs the allocation through the pair metrics and through blocked pairs. For a proposed test:
- code fills the cost, `available_for_test_usd` (the budget minus the rollout) and `fits_budget`;
- `fits_deadline` comes from signed quotes, as delivery days plus reporting days;
- the decision rule must state an improvement on the client's objective and the secondary limit, with its operator
  and threshold.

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
| `evaluation/main.py` | Output validation and one verdict per scored case. |

The allocation stage can run independently with hand-authored `CaseSpec` and metric inputs. See [the active model-backed pipeline](#the-agent-one-model-assisted-agent-per-case) below for the orchestration used by `run`.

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

## The agent (one model-agnostic agent per case)

The working pipeline is in `campaign_agent/agent.py`. The scaffold stages in `workflow.py`
(`normalization`, `comparisons`, `creative`, `planning`, `review`) are not used by `run`.

| File | Responsibility |
| --- | --- |
| `campaign_agent/case_file.py` | Builds the per-case JSON "case file" from every table: all records visible at `as_of`, the IDs of later records (`after_cutoff`, values withheld), other campaign ads, peer benchmarks, and computed pair/arm metrics with the baseline allocation. |
| `skills/*.md`, `campaign_agent/skills.py` | The agent's playbooks: `agent_core.md` (system prompt), `question_families`, `allocation_constraints`, `comparisons`, `creative`, `write_plan`, and the team's `skills.md` as `normalize_request`. `knowledge_*.md` are the Phase-0 prompts. |
| `campaign_agent/knowledge.py` | Phase 0. Reads every brief and media file once and caches a JSON digest under `code/knowledge_cache/` (shipped; DeepSeek runs rely on the media notes), keyed by source hash and prompt version (the model is recorded, not keyed, so every provider shares one cache). Video frames are sampled at 1 fps with GStreamer. |
| `campaign_agent/llm.py` | Provider-agnostic model layer. The loop uses neutral types (`Reply`, `ToolCall`, `ToolResult`, text and image blocks); one adapter per provider translates them: `AnthropicAdapter` (Claude: prompt caching, server-side refusal fallback), `DeepSeekAdapter` (DeepSeek's Anthropic-compatible Messages endpoint over the standard library, no SDK) and `OpenAICompatibleAdapter` (ChatGPT). Also per-provider token and cost accounting. |
| `campaign_agent/agent.py` | The per-case tool loop (`read_skill`, `get_media_notes`, `view_media`, `run_allocation`, `calculate`, `submit_plan`). Code computes allocations, decision metrics and test-budget fields and validates every ID. A deterministic fallback plan is used if the model fails. |
| `campaign_agent/runner.py` | Runs cases in parallel and saves each finished case under `agent_runs/`, so a rerun resumes without paying again. |
| `evaluation/main.py`, `evaluation/decision.py`, `evaluation/reasoning.py`, `evaluation/timing.py`, `evaluation/answers.py` | Code-only verdict per case from the output, trace, source records and checked media notes. |
| `campaign_agent/test_terms.py` | Test pricing and result dates from explicit request terms and signed quotes visible and effective at the cutoff. |

### Run (any provider)

```bash
# Pick one provider (Python 3.10+):
pip install -r code/requirements.txt                 # or only what you need:
pip install anthropic; export ANTHROPIC_API_KEY=...   # Claude (or: ant auth login)       --provider anthropic
export DEEPSEEK_API_KEY=...                          # DeepSeek: no SDK needed           --provider deepseek
pip install openai;    export OPENAI_API_KEY=...      # ChatGPT, needs --model <id>      --provider openai
python3 code/main.py build-cases                                    # optional: case files to inspect
python3 code/main.py prepare-knowledge --status                     # what Phase 0 still needs
python3 code/main.py prepare-knowledge --workers 4                  # Phase 0 (30 briefs + 80 media)
python3 code/main.py run --requests dataset/sample_marketing_requests.csv --output /tmp/sample_out.csv \
    --traces /tmp/sample_traces.jsonl --usage-report /tmp/sample_usage.md      # try on the samples
python3 code/main.py evaluate --requests dataset/sample_marketing_requests.csv /tmp/sample_out.csv \
    --traces /tmp/sample_traces.jsonl --expected dataset/sample_output.csv --out /tmp/sample_eval.md
python3 code/main.py run --workers 4                                # 500 scored cases -> output.csv
python3 code/main.py evaluate output.csv                            # -> evaluation/evaluation.md
```

The agent's submission tool checks creative references, completed comparisons, and proposed test
design and feasibility. It sends factual contradictions and missing decision criteria back to the
agent for revision before accepting the plan. The evaluator reruns those checks on the final CSV and
verifies reported decision metrics against visible records. It also checks allocation feasibility and
compares the allocation's objective score with the optimum under the normalized constraints recorded
in the trace. Equal-scoring allocations pass. If a standalone CSV has a different allocation from
the default case model, discrepancies that may depend on unrecorded free-text constraints are flagged
for review. If the run used a custom checked-media cache, pass the same `--knowledge` directory to
`evaluate`.

Timing checks (`evaluation/timing.py`) recompute each metric status with plain SQL from the raw
`reported_on` and `settles_on` dates, without the agent's metric code: a report settling after `as_of` is
`partial_window`, one with no value yet is `pending`. A result that settles after `decision_deadline` must
be cited and its date given in the plan, as in the worked answers ("arrives Jun 8, a day late for this
decision"). "Require at least N confirmed outcomes" is checked against every funded pair, and every ID
written in free text must exist and be visible at `as_of`. `evaluation/answers.py` re-checks the agent's
list of asks against the final row and warns when a creative ask has no creative recommendation.

The usage report computes scored totals and averages from the case traces. When the knowledge cache
has a preparation usage log, the report lists those costs separately.

### Run with DeepSeek

Set `DEEPSEEK_API_KEY` in your shell and select `--provider deepseek`. The DeepSeek path uses Python's
standard library (no pip install) and calls DeepSeek's [Messages endpoint](https://api-docs.deepseek.com/api/create-message/).
Start with the Copilot case, which exercises test proposal generation using copy and metrics.

```bash
live_dir=$(mktemp -d)
python3 code/main.py run --provider deepseek --model deepseek-flash \
    --requests dataset/sample_marketing_requests.csv --case-id case_637 --workers 1 \
    --run-dir "$live_dir/runs" --output "$live_dir/output.csv" \
    --traces "$live_dir/traces.jsonl" --usage-report "$live_dir/usage.md"
```

The runner reports `agent` when a model-written plan passes review. In this case, look for a $50
proposed test with $30 available and `fits_budget: false`. A `fallback` result signals that the live
loop failed to produce an acceptable plan. Inspect the trace for error and review events.

`deepseek-flash` (the default) supports [image input](https://api-docs.deepseek.com/guides/vision/) and can inspect
images or video frames through the existing tools; `deepseek-v4-pro` is text-only. Video frame extraction still uses
GStreamer. `python3 code/main.py prepare-knowledge --provider deepseek` fills what is missing in the shared cache (today
only the 30 brief digests: all media notes are already there) and makes one model call per missing item. The usage
report estimates DeepSeek cost at its published [peak rates](https://api-docs.deepseek.com/quick_start/pricing/).

Choose the model with `--provider` (`anthropic`, `deepseek`, `openai`; env `CAMPAIGN_AGENT_PROVIDER`, default
`anthropic`), `--model` (env `CAMPAIGN_AGENT_MODEL`; defaults `claude-opus-5-5` and `deepseek-flash`; ChatGPT needs
an explicit ID) and `--effort` (env `CAMPAIGN_AGENT_EFFORT`). `run` stops before starting if the SDK or the key is
missing. Use `--offline` to run deterministic fallback plans without credentials.

Provider differences the code handles:
- **Media notes (why the knowledge cache is inside `code/`).** DeepSeek runs depend on these notes: `deepseek-v4-pro`
  cannot read images at all, so without them it has no evidence about any creative, and `deepseek-flash` can cite
  them instead of paying for every frame. So the cache lives in `code/knowledge_cache/` (the `--knowledge` default) and
  ships in `code.zip` (media notes are about 350 KB). Video frames are large and can be regenerated, so they go to the
  repository-root `knowledge_cache/frames/` (`--frames`) and are not shipped. All 80 media items used by the 537
  cases have a note in `code/knowledge_cache/media/` written by Claude Code (claude-opus-5-5) after viewing every
  frame at 1 fps, or the whole image: per-second timeline with verbatim on-screen text for videos, visible text with
  measured positions (% of height) for images, and per-card text for carousels. These records carry
  `"method": "viewed_all_frames"`, and `get_media_notes` returns them as `frame_checked_description`, which the agent
  may cite. Notes written by a model's own Phase 0 run are returned as `general_description_index_only`. Tools used:
  `code/tools/contact_sheets.py` (per-second contact sheets) and `code/tools/save_media_note.py` (stores a note under
  the cache key). Phase 0 does not overwrite them because their keys are already current.
- **Text-only models.** With a model that has no image input (e.g. `deepseek-v4-pro`), `view_media` and
  `record_media_finding` are withdrawn, the agent relies on the media notes, and Phase 0 skips media digests.
- **Images in tool results.** OpenAI tool results cannot carry images, so frames returned by `view_media` go in a
  user message right after the tool message.
- **Costs.** Claude and DeepSeek prices are built in. For other models, set `CAMPAIGN_AGENT_PRICES` to a JSON file
  `{"model-id": {"input": ..., "output": ..., "cache_read": ...}}` (USD per million tokens); otherwise the usage
  report shows tokens with the cost marked "unpriced".
Checks: `python3 code/tests/compare_samples.py` (metrics and allocation against the worked answers),
`python3 code/tests/audit_case_files.py` (case files against independent SQL) and
`python3 code/tests/test_agent_tools.py` (tools, review, and the full loop through each provider's adapter with scripted native responses; no network) and
`python3 code/tests/test_evaluator.py` (evaluator calibration: no timing or answer issue on the 37 worked answers, and each
mutation of a worked answer, such as a flipped status, a dropped late date, an uncited late report, an after-cutoff ID or
funding below a confirmed minimum, is caught).
