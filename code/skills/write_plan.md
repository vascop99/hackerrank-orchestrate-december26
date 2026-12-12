# Writing the plan (`submit_plan`)

Code fills `allocations_json`, `unallocated_budget_usd` and `decision_metrics_json`, and recomputes test
budget fields. You provide the rest.

## `instructions` and the other optimizer inputs

The normalized constraints from the question (see `allocation_constraints`): `{}` when the question adds
nothing beyond the data.

## `decision_metric_pairs`

The (ad, scope) pairs that affect the decision: everything you funded, plus every pair you considered and
rejected (cheaper but over the secondary limit, pending, below the minimum outcomes, blocked by
creative). Leave it out to report every pair with metrics.

## `creative_recommendations`

Zero or more objects with `ad_variant_id` (null for a new idea), `element`, `proposed_change`, and,
when a timestamp, image detail or copy line matters, `reference`. Add `reason` and `source_id`. Give an
empty list if the question does not call for creative work and nothing in the creative changes the
decision.

## `comparisons`

Analyzed completed tests and/or proposed tests (see `comparisons`). Use an empty list when neither
applies.

## `evidence_refs`

One object per record you relied on: `{"source_id": "...", "detail": "..."}`. Include:

- the case ID for request facts (budget, limit, test prices),
- each funded scope (its cap) and ad limit in force,
- the outcome and secondary reports behind every funded or rejected pair,
- completed tests, video segments, ads or peer deliveries you used.

Write the detail with the numbers: "ad_139 produced 19 verified first workflows", "1 failure in 20
reviewed attempts", "Signed $120 rollout cap for ad_139". Never cite a record listed in `after_cutoff`.
To mention a pending result, cite the visible report that shows it pending.

## `rationale`

Three or four short sentences. Start with the decision. Then give the reason on both metrics, what was
rejected and why, what remains unallocated and why, and what would change the plan: a pending result
and whether it lands before the decision deadline, or a test. Plain words, no headings. Examples:

- "Keep ad_139. Cheaper ad_142 misses the 6% verification failure limit at 8.33%. Defer the test because its two arms cost $20 more than the balance after rollout."
- "Use Boston text. The video is cheaper per order but misses the uninstall limit. In Seattle, the text ad’s uninstall report arrives Jun 8, a day late for this decision. Keep the Seattle video and try the order-ahead phone shot as its opener."

## `test_spec`

Give it whenever the question mentions a test (asked for, conditional, priced, or "awaiting approval"):

```json
{"requested": "yes | no | conditional", "condition": "settled count of zero for ad_46's current cohort",
 "condition_check": {"ad_variant_id": "ad_46", "scope_id": "scope_120", "required_status": "confirmed", "required_count": 0},
 "arm_count": 2, "media_per_arm_usd": 24, "one_time_fees_usd": 0,
 "result_needed_by": null, "budget_policy": "evaluate_after_rollout",
 "source_text": "A useful comparison requires at least $24 of media per arm."}
```

Code checks `condition_check` against the latest visible snapshot. It also computes the estimated cost
(arms × media per arm + fees), the balance after rollout and `fits_budget`, and writes them onto your
proposed comparison. Put `result_needed_by` only when the request states a date for the result. Leave
unknown prices null.

The case file's `test_requirement` is derived from the client's question. A required test, or a
conditional test whose condition is met, needs a proposed comparison even if it is over budget.
Code uses this requirement when reviewing the plan and returns a revision error if the proposal is missing.

## `asks`

Every distinct thing the question asks for, each with the output field that answers it:
`[{"ask": "cite the timestamp, image detail or line of copy", "answered_in": "creative_recommendations"}]`.
Allowed fields: `allocations`, `rationale`, `comparisons`, `creative_recommendations`, `evidence_refs`.
Code rejects the plan if a named field is empty.

## `understanding`

For the trace and the evaluator. Give `families` (question family numbers or names), `constraints`
(each with the quoted `source_text` and how you normalized it, or why it needed no instruction) and
`open_issues` (anything ambiguous that could change the decision).
