# Allocation constraints: how to pass the question's rules to the optimizer

The optimizer (`run_allocation`, and again inside `submit_plan`) is deterministic code. It funds only
eligible scopes of the case, with campaign ads that have confirmed primary results and a confirmed
secondary result that meets the limit. It respects scope caps (`scopes[].max_spend_usd`, shared by every
ad in the scope) and the ad limit in force for each pair. It works in whole cents. You can't type
amounts: you describe the rules and the optimizer finds the amounts.

With no instructions it reproduces `computed.baseline_allocation`. Add instructions only for rules that
the question, brief or records actually state, and attach the exact `source_text`.

Checks and what-ifs are reported in the plan. They do not decide funding. Wording like "test whether a
second error would still meet the limit", "check whether the pending variant would beat it" or "how much
room is there" asks for an answer in the rationale or a comparison. Funding still follows today's
confirmed evidence. Make a check a funding rule only when the question says so, e.g. "fund only if it
would still pass". A plain description of the buy ("the pickup ad", "the video", "today's booking") is
not a creative filter either. Block an ad on its creative only when the question or a record names what
it must show or avoid.

## Instruction object

```json
{
  "rollout": {
    "scope_filter": {"region_label": "Northeast", "scope_ids": ["scope_328"]},
    "ad_ids": ["ad_139"],
    "min_confirmed_outcomes": 9,
    "effective_on": "2026-11-25",
    "spending_policy": "fill_supported_rollout_up_to_signed_cap",
    "shared_caps": [
      {"ad_ids": ["ad_135", "ad_136"], "scope_ids": [], "max_spend_usd": 110,
       "reported_on": "2026-10-05", "effective_on": "2026-10-05", "source_text": "..."}
    ],
    "booking": {
      "allow_partial_blocks": false, "max_blocks": 1,
      "quotes": [
        {"ad_variant_id": "ad_41", "scope": {"scope_id": "scope_336"}, "limit_id": "ad-limit_713"},
        {"ad_variant_id": "ad_42", "scope": {"scope_id": "scope_336"}, "amount_usd": 71}
      ]
    },
    "source_text": "..."
  },
  "test": {"budget_policy": "evaluate_after_rollout"},
  "pair_terms": [
    {"ad_variant_id": "ad_101", "scope_id": "scope_340", "outcome_value_usd": 9.20,
     "source_id": "ad-limit_737", "reported_on": "2026-07-23", "effective_on": "2026-07-23"}
  ],
  "blocked_pairs": [
    {"ad_variant_id": "ad_50", "scope_id": "scope_1017", "reason": "Shipped video lacks the required explainer",
     "source_id": "ad_50"}
  ]
}
```

Every key is optional. Leave out what the case does not state.

| Key | Use it when | Notes |
| --- | --- | --- |
| `rollout.scope_filter.region_label` / `scope_ids` | The request limits the rollout to named markets or scopes. | Prefer `scope_ids`. When they are given they decide alone. Otherwise `region_label` must equal one `scopes[].region` (case-insensitive). For several markets, list their scope IDs. |
| `rollout.ad_ids` | Only some ads may be bought (e.g. "which existing ad can we fund under the placement review"). | Prefer `blocked_pairs` with a reason when the exclusion comes from a creative check. |
| `rollout.min_confirmed_outcomes` | "Require at least N confirmed outcomes before funding…" | Pairs below N confirmed outcomes are not funded. |
| `rollout.effective_on` | The rollout starts on a stated date and a limit becomes effective by then. | A limit must still be published (`reported_on`) by `as_of`. The default is `as_of`. |
| `rollout.spending_policy` | "Fill … up to the signed cap first" | Only the value `fill_supported_rollout_up_to_signed_cap` exists. |
| `rollout.shared_caps` | One cap covers several ads and/or scopes together ("the shared cap covers ad_135 and ad_136"). | List every dated version the question gives. The optimizer keeps the latest version published by `as_of` and effective by the rollout date. An empty or missing `scope_ids` means all scopes. |
| `rollout.booking` | Whole blocks or reservations ("book at most one complete block", "reservations are full-budget alternatives", "no partial blocks"). | Each quote names a pair and either the signed `limit_id` (preferred) or `amount_usd`. Projected outcomes = floor(price × historical outcomes ÷ historical spend). For net value: projected outcomes × (contribution − incentive) − price, and a block is bought only if this is positive. |
| `test.budget_policy` | `evaluate_after_rollout` (default) when a test is assessed with the money left after rollout; `reserve` with `test.reserve_usd` only when the request explicitly sets money aside for the test before rollout. | A reservation lowers the rollout budget. A proposal does not. |
| `pair_terms` | Signed per-ad economics differ from the request row (e.g. "contribution is $9.20 per qualifying order" in an `ad_limits.reason`, or "$22 per qualifying unit for ad_09" in the question). | `outcome_value_usd` is the contribution before incentives. `incentive_cost_usd` defaults to the request's value. Give `reported_on`/`effective_on` when the terms are dated: the latest version published by `as_of` wins, and terms published later are ignored. |
| `blocked_pairs` | A creative, placement or comparison finding makes an exact pair unfit to buy. | Always give the reason and the `source_id` that proves it. |

## Checks before you submit

- Did every hard constraint in the question become an instruction, or is it already enforced by the
  data (scope caps, ad limits in force)? Don't duplicate a scope cap or an ad limit as a shared cap.
- Dated terms: compare `reported_on`/`effective_on` with `as_of`. Terms announced for after `as_of` are
  not yet usable. Say so in the rationale when they would change the answer.
- If the result differs from `computed.baseline_allocation`, the rationale must say which rule caused
  the difference.
- If nothing qualifies, submit no allocation and explain what evidence would unlock spending.
