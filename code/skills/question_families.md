# Question families and how to answer each

The requests are written from recurring templates. One question often combines several families. Find
each family that applies, then use every sentence of the question: some constraints exist only in the
question text.

## 1. "Which version should we fund, where, and how much?" / "Where should the next $N go?"

The plain allocation question. The baseline usually answers it. Report decision metrics for every pair
that affects the decision, including the ones you rejected and why: a missed secondary limit, pending
results, a $0 limit in force or a scope cap.

## 2. "Explain which breakdown matters"

Compare delivery dimensions (region, platform, channel, device, OS, language, age band) and say which one
separates good from bad results on the primary metric while the secondary limit is respected. Cite the
deliveries behind each side. Don't credit a dimension that varies together with the ad or another
dimension: say they are confounded.

## 3. "Can we commit the last $N today?" + "Require at least N confirmed outcomes before funding an unproven option"

Set `rollout.min_confirmed_outcomes`. A pair below N confirmed outcomes stays unfunded even if it is cheap.
Name what it needs to clear ("needs N confirmed outcomes, has M"). Mention results that are pending or in
`after_cutoff` and whether they arrive before `decision_deadline`.

## 4. "A past campaign report looks stronger … Use delivery_X as the reference extract for this review"

`delivery_X` is the extract to judge. Check whether it measures the same success event (look at
`outcome_reports[].event` and `measurement_definition`), the same audience and market, and a settled
window by `as_of`. If it measures something else (engagement, a different sale type, another campaign),
it is not a usable benchmark: say exactly why and cite its reports. Fund only from this case's own
eligible evidence.

## 5. "The latest performance deck credits one creative …" / "The account team credits a single creative edit …" / "What can we claim and where could we repeat it?"

Test the claim against the records. A claim about one element holds only if a comparison isolated it
(same audience, placement, offer and spend; one element changed). Otherwise compare the full ads and say
what can and can't be claimed. "Where could we repeat it" means scopes where the same evidence (confirmed
primary, secondary within the limit) supports it. "Use the available room in each approved market where
the delivery-level results support it" is the baseline fill: respect scope caps and ad limits.

## 6. Shared caps over time ("The shared cap covers ad_A and ad_B together. The shared cap published and effective on D1 was $X. … on D2 is $Y")

Put every version in `rollout.shared_caps` with its dates. The optimizer applies the latest version
published and effective by `as_of`. Say which version applied and why the other did not.

## 7. Whole blocks, reservations and signed terms ("Book at most one complete block", "No partial blocks", "The reservations are full-budget alternatives", "Use the signed contribution …")

Use `rollout.booking` with quotes taken from the signed `ad_limits` (status `in_force`, and a `reason`
text saying it is signed). Ignore superseded or provisional quotes. For net value, take per-ad
contribution from the signed terms through `pair_terms` and subtract the request's incentive. Follow the
question's projection formula exactly: rounding down to whole outcomes is what the optimizer does. Check
the secondary limit with the settled historical rate. If no block has positive value, leave everything
unallocated.

## 8. "Decide what can go live today and cite the specific timestamp, image detail, or line of copy" / placement review ("Placement approval requires the shipped creative to use …")

Open the creative of every candidate ad (`get_media_notes`, then `view_media` if a detail is unclear).
Check it against the stated requirement and the brief. An ad whose shipped creative does not meet the
requirement goes into `blocked_pairs` with the exact timestamp, image detail or copy line as the reason.
Put that reference in `creative_recommendations[].reference` and cite the ad or segment in
`evidence_refs`. "What exactly should we keep visible" means naming the element (scene, line, product
shot) to keep.

## 9. "Report both completed arms and what actually changed"

Use `ab_tests`: report each arm's pooled primary and secondary results, spend and outcomes, which arms
meet the limit and which results are pending. Check whether `changed_element` really is the only
difference (compare the ads' copy, CTA and media, and the arms' scopes). See the `comparisons` skill.

## 10. "Propose one follow-up A/B test on the rollout-ready creative" / "Keep the currently approved cue, audience, placement, offer, destination, and CTA fixed …"

One proposed comparison on the ad you are funding. Change exactly one element. Name both arms, list the
held-fixed items the question names, and write a decision rule on both metrics. See `comparisons`.

## 11. Conditional test ("Recommend a follow-up creative test for ad_N only if the current cohort has a settled count of zero")

Check the condition literally: the latest snapshot of the success event for that ad's current delivery
must be confirmed (settled) with count 0. If it is not met (pending, or count above zero), do not
propose the test, and say why in the rationale ("What should happen to the test?").

## 12. Peer creative ("Suggest one idea from the peer creative and cite the detail that inspired it" / "Can we use <peer> to set an engagement target?")

Peer deliveries are in `peer_benchmarks`. Engagement or a different success event from a peer is not a
target for this client's qualifying outcome: say so. A creative idea from a peer is fine. Give one
`creative_recommendations` entry (`ad_variant_id` null for a new idea, or the client ad to adapt) citing
the peer ad, its copy line or media detail.

## 13. Test feasibility ("A useful comparison requires at least $N of media per arm", "Specify … whether the budget and any stated review date support it", "What each test arm could afford")

Rollout first. The money for the test is `budget − rollout`. Proposed cost = arms × media per arm +
one-time fees. Put `estimated_cost_usd` on the proposed comparison (use `calculate`). Code then fills
`available_for_test_usd` and `fits_budget` from the final rollout. Add `fits_deadline` only
if the request gives a date by which the result is needed: the test must deliver and settle (reporting
lag, attribution and return windows from the brief or the records) by then. If no date is stated, leave
`fits_deadline` out and say there is no stated review date.

## 14. "Say whether the proposed creative comparison should affect today's spend" / "The test is awaiting approval"

It doesn't: today's allocation uses settled evidence only. Say so explicitly, and keep the test as a
proposal with its decision rule.

## Counting-rule sentences ("Count one … once it is fulfilled", "Credit …")

These restate the success event. Confirm that `request.success_event` and the outcome report events
match it. Don't count other stages (funnel events, clicks, engagement) as outcomes.
