# Comparisons: completed A/B tests and proposed tests

## Completed tests (`status: "analyzed"`)

`ab_tests` in the case file groups each comparison's arms. Each arm has `delivery_ids`,
`assignment_method`, `changed_element` and `held_fixed`. `computed.arm_metrics` gives pooled results per
arm: spend, qualifying outcomes, primary and secondary values with statuses, and the source report IDs.

1. Identify each arm's ad and scope from its deliveries. Pool an arm's deliveries (sum spend, outcomes,
   numerators and denominators) when they share the ad, the scope and the measurement window. The
   code's arm metrics already do this.
2. Check what actually differed. Compare the two ads' copy, CTA and media, and the arms' scopes and
   dates. If more than `changed_element` differs, the test compares full ads: say so and do not credit the
   element. Random assignment with everything else held fixed is what isolates an element.
3. Report for each arm the primary result (with spend and outcomes for cost per outcome), the secondary
   result with its counts, whether it meets the limit, and which results are pending.
4. Say whether the result changes the recommendation. A winner on the primary metric that misses the
   secondary limit is not fundable.

Output (one object per comparison you analyzed):

```json
{"status": "analyzed", "comparison_id": "ab-test_01", "arms": ["arm_01", "arm_02"],
 "varied": ["video attached versus text only"],
 "held_fixed": ["copy", "CTA", "offer", "audience", "placement", "spend"],
 "finding": "Video was cheaper at $6 per fulfilled order (12 orders, $72), but 12% uninstalls (3/25) missed the 10% limit. Text passed at 4% (1/25) and cost $9 per order."}
```

Use the recorded `comparison_id` and `arm_id`s. When an arm spans several deliveries, name them in the
finding and report the pooled result.

## Proposed tests (`status: "proposed"`)

Propose a test when the question asks for one, or when more evidence would change the plan. Make it
specific:

- `arms`: two short names ("A: ad_139 current second sentence", "B: ad_139 with the expected-output check spelled out").
- `varied`: exactly one element for a creative test.
- `held_fixed`: audience/scope, placement, offer, CTA, destination, dates, media budget per arm, plus
  everything the question tells you to keep fixed.
- `decision_rule`: the result on both metrics that would make you switch. For example: "Switch to B if
  its cost per verified workflow is lower once both arms settle and verification failures stay at or
  below 6%. Otherwise keep A."
- `comparison_id`: null.

Price and timing, only when the request gives them:

- `estimated_cost_usd` = number of arms × media per arm + any one-time fees named in the request. Use
  `computed_test_terms` when the case file includes a signed quote. Use `calculate` for arithmetic.
- `available_for_test_usd` and `fits_budget` are filled in by code: the budget minus the final rollout,
  and whether the estimate fits. Don't reserve test money in the allocation unless the request explicitly
  says to.
- `fits_deadline`: include it only if the request gives a date for using the test result. Count delivery
  days plus the reporting and settlement lag. Use the signed slot's `result_date` when available.
  Otherwise take the lag from the brief's attribution or return windows and from typical
  `reported_on`/`settles_on` gaps in the records. If the result can't settle by that date, set it to
  false and say so.
- Add sample size or timing notes in `decision_rule` when they decide feasibility.

A proposed test never changes the allocation or `unallocated_budget_usd`. If it does not fit the budget
or the date, keep it as a deferred proposal and state the shortfall ("the two arms cost $20 more than
the $30 left after rollout").

## Conditional tests

When the question allows a test only under a condition (for example "only if the current cohort has a
settled count of zero"), check the condition on the latest visible snapshot. If it isn't met, do not
include a proposed comparison, and explain why in the rationale.
