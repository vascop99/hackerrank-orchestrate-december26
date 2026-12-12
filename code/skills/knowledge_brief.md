# Digest a campaign brief (prepared once per campaign, cached)

You receive one campaign brief in Markdown. Return only a JSON object (no prose, no code fence) that a
budget agent can use later without rereading the brief. Copy facts exactly. Don't infer what the brief
doesn't say: use null or an empty list.

{
  "campaign_id": "...", "brand": "...", "goal": "one sentence",
  "primary_metric": "as stated", "qualifying_outcome": "exact definition, windows included",
  "exclusions": ["canceled, refunded, duplicate ..."],
  "secondary_metric": {"name": "...", "limit_text": "as stated"},
  "markets_and_audiences": ["approved markets, audiences, platforms, languages as stated"],
  "budget": {"total_usd": null, "testing_allowance_usd": null, "other": "as stated"},
  "decision_deadline_rule": "as stated",
  "attribution_and_settlement_windows": ["e.g. install within 24h, order within 48h, 30-day return window"],
  "creative_requirements": ["must show / must say / placement or brand rules, language, disclaimers"],
  "creative_restrictions": ["claims or content not allowed"],
  "measurement_rules": ["compare settled cohorts only, how to pool, which reports count"],
  "peer_or_benchmark_notes": ["what the brief says about competitors or past campaigns"],
  "test_rules": ["minimum media per arm, fees, timing, what counts as a valid test"],
  "other_constraints": ["anything else that could change funding"],
  "quotes": [{"field": "creative_requirements", "text": "exact sentence from the brief"}]
}
