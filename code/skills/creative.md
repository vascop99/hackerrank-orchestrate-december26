# Creative inspection: copy, images, video and peers

## Where creative evidence lives

- `ads[].ad_copy`, `ads[].cta` and `ads[].media_path` (a `.jpg` image, an `.mp4` video, or a carousel:
  several image paths separated by newlines, shown to you as image 1/N, 2/N, …). Videos have no
  audio track for you: judge only what is visible, including captions written on screen.
- `get_media_notes(ad_id)`: what is already written about the media.
  - `verified_findings`: points that earlier runs checked by viewing the frames. Each has a topic, the
    observation (verbatim on-screen text), whether the thing was found, and the seconds covered.
  - `frame_checked_description`: a description written by viewing every frame (1 fps) of the video or the
    whole image: per-second timeline with verbatim on-screen text, first product/brand appearance, CTA
    moment; for images the visible text and where it sits (% of height). You may cite it like a
    finding (timestamps, quoted text). It does not cover audio.
  - `general_description_index_only`: a description made without viewing every frame. Use it to
    orient, never as evidence: it can miss the detail your question is about.
- `view_media(ad_id)`: the actual creative. Without `seconds` you get the whole video at one frame per
  second, each frame labeled `t=00:03`. Pass `seconds` to look again at specific moments.
- `record_media_finding(...)`: saves what you verified so that later runs can reuse it.
- `video_segments`: per-delivery segment metrics. Starts and ends are in milliseconds from the start of
  the original video, with playbacks at start and end and CTA clicks. Retention = playbacks_at_end ÷
  playbacks_at_start. CTA clicks per segment show which moment drives action. Segment engagement can
  suggest what to test. Only qualifying outcomes decide funding.

## How to inspect a creative

1. Decide what exactly the question needs from the creative: a required element (e.g. "the
   football-season first-app-session explainer"), what is visible in the first seconds, a line to
   cite, the framing, the product shown, the language.
2. Call `get_media_notes`. If a verified finding or the `frame_checked_description` covers exactly that
   point, you may rely on it: cite its window (or image position) and the ad.
3. Otherwise call `view_media` for the whole video (or the image) and look for that point in every frame.
   Don't stop at the first match: requirements such as "in the first seconds" or "kept visible" depend on
   when and how long something appears.
4. Record what you established with `record_media_finding`: one finding per point. Write visible facts
   (what is shown or written, from when to when), not case judgments like "fails the placement review".
   Record negative results too: "no explainer screen anywhere in 00:00–00:16" is valuable.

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
