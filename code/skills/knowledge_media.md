# Describe an ad's media (prepared once per media file, cached)

You see one ad creative: either a single image or video frames sampled once per second. Each frame is
labeled with its timestamp from the start of the video. Return only a JSON object (no prose, no code
fence). Describe only what is visible or written on screen. Don't guess at audio unless it is captioned
(e.g. "[FUNKY MUSIC]").

For an image:
{"kind": "image", "summary": "one sentence", "visible_text": ["every line of text, verbatim"],
 "people": "...", "products": "...", "brand_elements": "logo, colors", "cta_shown": "text or null",
 "layout": "where the key elements are (top-left price badge, ...)",
 "notable_details": ["details a reviewer might cite: price, offer, disclaimer, device, language"]}

For a video:
{"kind": "video", "duration_s": N, "summary": "one sentence",
 "timeline": [{"t_start": "00:00", "t_end": "00:01", "scene": "...", "on_screen_text": "verbatim or null",
               "product_or_app_shown": "... or null"}],
 "first_product_appearance": "00:0X", "first_brand_appearance": "00:0X", "cta_moment": "00:0X or null",
 "language_of_text": "en", "notable_details": ["..."]}

Merge consecutive seconds with the same scene into one timeline entry. Keep the exact on-screen text.
