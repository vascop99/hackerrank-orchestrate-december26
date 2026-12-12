# Creative inspection: copy, images, video and peers

## Where creative evidence lives

- `ads[].ad_copy`, `ads[].cta` and `ads[].media_path` (a `.jpg` image or an `.mp4` video).
- `media_knowledge` / `get_media_notes(ad_id)`: notes prepared once per media file. Images have a
  description, visible text, people, products and layout. Videos have a timeline of one-second
  intervals (`t_start`–`t_end`, scene, on-screen text, product or app shown).
- `view_media(ad_id, seconds)`: the actual image, or video frames at the given seconds. Use it to
  confirm a detail before you cite it.
- `video_segments`: per-delivery segment metrics. Starts and ends are in milliseconds from the start of
  the original video, with playbacks at start and end and CTA clicks. Retention = playbacks_at_end ÷
  playbacks_at_start. CTA clicks per segment show which moment drives action. Segment engagement can
  suggest what to test. Only qualifying outcomes decide funding.

## Rules

- Cite exactly: the timestamp written as `00:03–00:04`, the image detail ("the price badge in the top
  right reads $39"), or the copy line in quotes. Put it in `reference`, and cite the ad ID or the
  `video-segment_…` ID in `evidence_refs`.
- When a request depends on which portion of a video played, give the window's bounds.
- Placement or brand requirements (from the question or the brief: language, required explainer,
  disclaimer, product shown, aspect) are pass/fail checks on the creative people actually saw. If an ad
  fails, block that pair (`blocked_pairs`) and say what is missing. If it passes, say what to keep
  visible.
- Language checks: compare the language of the ad copy and on-screen text with the scope's `language`.
- A creative edit is a recommendation. Fund it only through results. Recommend testing the edit when
  the evidence shows a weak point (for example, the product demo appears late and retention falls before
  it).
- New creative brief (no base ad): set `ad_variant_id` to null and describe the scene or image, the
  headline or copy, and the CTA. Cite the creative details and results that led to the idea.
- Peer ads give ideas, not targets. Use peer performance as a benchmark only when the goal (same success
  event), audience and measurement window are comparable. Otherwise say why it isn't comparable.

## Output

```json
{"ad_variant_id": "ad_13", "element": "video opening", "reference": "00:03–00:04",
 "proposed_change": "Open with the phone shot and the on-screen line “Order ahead in the app.”",
 "reason": "The 00:03–00:04 segment had the most CTA clicks (36) despite the drop after the opening.",
 "source_id": "video-segment_02"}
```
