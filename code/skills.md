# Normalize a campaign request

Use this guide to turn one marketing request into a `CaseSpec` that the evidence tools and allocation code can consume. Keep the original question in the case trace. The `CaseSpec` describes the decision to make. The solver produces the allocations, calculated metrics, and test feasibility results separately.

## Build the `CaseSpec`

1. Populate `facts` in code from the request CSV. Copy the case and campaign IDs, `as_of`, decision deadline, case budget, objective, qualifying event, and secondary metric rule. Preserve `outcome_value_usd` and `incentive_cost_usd` when present. Use the case budget as the allocation ceiling.
2. Extract `instructions` from the question. Use typed fields for scope filters, rollout priority, booking constraints, requested analyses, and creative or test work. Attach a short exact `source_text` quote to each extracted hard constraint.
3. Use evidence references for values that still need to be looked up. For example, “up to the signed cap” is a spending policy and the applicable dollar limit comes from the evidence available at `as_of`. Resolve region labels and named variants against the case records before calculating an allocation.
4. Validate the specification before the solver runs. Preserve an unspecified date or price as `null`. Flag ambiguous or unsupported instructions that could change the decision for review. Keep the booking deadline, evidence cutoff, and requested test-result deadline as distinct fields.

## Worked normalization

The [Copilot sample request `case_637`](../dataset/sample_marketing_requests.csv#L38) prioritizes filling the supported rollout cap, then asks what each test arm could afford and how far the plan is from the $25-per-arm minimum.

```json
{
  "facts": {
    "case_id": "case_637",
    "campaign_id": "campaign_30",
    "as_of": "2026-11-22",
    "decision_deadline": "2026-11-25",
    "budget_usd": 150,
    "objective": "cost_per_outcome",
    "success_event": "first_verified_assigned_workflow_after_install",
    "secondary_limit": {
      "metric": "workflow_verification_failure_rate",
      "operator": "<=",
      "value_pct": 6
    }
  },
  "instructions": {
    "rollout": {
      "scope_filter": {"region_label": "Northeast"},
      "spending_policy": "fill_supported_rollout_up_to_signed_cap",
      "source_text": "fully booked up to the signed cap before it considers a copy experiment"
    },
    "analyses": [
      {"type": "compare_settled_candidate_results"},
      {"type": "calculate_affordable_spend_per_test_arm"},
      {"type": "calculate_test_budget_shortfall"}
    ],
    "test": {
      "action": "propose",
      "target_element": "verification-message copy",
      "arm_count": 2,
      "min_media_per_arm_usd": 25,
      "budget_policy": "evaluate_after_rollout",
      "result_deadline": null,
      "source_text": "shortfall against the $25-per-arm minimum"
    }
  }
}
```

## Recurring instructions

| Request wording | Normalize as |
| --- | --- |
| Book at most one complete block | A booking rule with `max_blocks: 1` and `allow_partial_blocks: false`. |
| Two ads share a cap | A shared-cap rule with the affected ad IDs and a reference to the dated terms. |
| Require at least 10 confirmed outcomes | A minimum-evidence rule with the count and required reporting status. |
| Test only if a cohort has a settled zero | A test condition with the cohort selector, event, `confirmed` status, and zero count. |
| Project whole outcomes or stress-test a rate | An analysis with the requested formula or scenario change and any rounding rule. |
| Inspect or revise an ad | A creative task with the variant or scope selector, the element to inspect, and the evidence detail requested. |

For proposed tests, distinguish a request to design a test from an explicit instruction to reserve funds for it. If the request gives prices, compare both arms and fees with the post-rollout balance. In the submitted CSV, `unallocated_budget_usd` is always the case budget minus rollout allocations. See the [challenge’s test rules](../problem_statement.md#when-to-use-an-ab-comparison) and [JSON field guide](../dataset/output_json.md).

Use the [allocation input contract](README.md#allocation-inputs-and-assumptions) for rollout rules consumed by the deterministic solver. For example, an explicit test reservation uses `test.budget_policy: reserve` and `test.reserve_usd`, while a proposal assessed after rollout uses `evaluate_after_rollout`.
