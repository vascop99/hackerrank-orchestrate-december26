"""Phase 0: read every shared natural-language/media source once and cache what the agent needs.

Shared sources are the 30 campaign briefs and the media files of the ad catalogue (images and videos).
Each cache entry is keyed by sha256(source bytes) + prompt version (model recorded, not keyed), so a rerun only processes
what is new or changed. Writes are atomic. Model usage is recorded for the usage report.

Layout. The cache lives in code/knowledge_cache/ so that it ships inside code.zip. DeepSeek runs depend on the
media notes stored here: text-only models such as deepseek-v4-pro cannot view images or video and have no creative
evidence without them, and deepseek-flash can cite them instead of paying for every frame. One cache serves every
provider (keys do not include the model). Video frames are kept outside code/ because they are large and can be
regenerated:
  code/knowledge_cache/briefs/<campaign_id>.json
  code/knowledge_cache/media/<media file stem>.json        (one note per media item; all 80 written by viewing
                                                             every frame, method "viewed_all_frames")
  code/knowledge_cache/findings/<media file stem>.jsonl    (point-specific findings recorded by case agents
                                                             after viewing the frames; reused later)
  knowledge_cache/frames/<media file stem>/f_000.jpg ...   (repository root, not shipped: 1 fps video frames)
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import shutil
import sqlite3
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from .evidence import EvidenceStore
from .skills import KNOWLEDGE_PROMPTS, version
from .trace import CaseTrace

MAX_VIDEO_FRAMES = 40
FRAME_WIDTH = 480
IMAGE_MAX_SIDE = 1024


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    tmp.replace(path)


def parse_json_reply(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("No JSON object in the model reply")
    return json.loads(text[start:end + 1])


# ---------------------------------------------------------------- media helpers (no model needed)

def video_frames(video: Path, frames_dir: Path) -> list[Path]:
    """One JPEG per second via GStreamer (cached on disk)."""
    existing = sorted(frames_dir.glob("f_*.jpg"))
    if existing:
        return existing
    if shutil.which("gst-launch-1.0") is None:
        raise RuntimeError("gst-launch-1.0 is required to sample video frames")
    frames_dir.mkdir(parents=True, exist_ok=True)
    pipeline = [
        "gst-launch-1.0", "-q", "filesrc", f"location={video}", "!", "decodebin", "!", "videoconvert", "!",
        "videoscale", "!", f"video/x-raw,width={FRAME_WIDTH},pixel-aspect-ratio=1/1", "!", "videorate", "!",
        "video/x-raw,framerate=1/1", "!", "jpegenc", "quality=70", "!", "multifilesink",
        f"location={frames_dir / 'f_%03d.jpg'}",
    ]
    subprocess.run(pipeline, check=True, timeout=300, capture_output=True)
    return sorted(frames_dir.glob("f_*.jpg"))


def image_bytes(path: Path) -> bytes:
    """JPEG bytes, downscaled so the longest side is at most IMAGE_MAX_SIDE."""
    try:
        from PIL import Image
    except ImportError:
        return path.read_bytes()
    with Image.open(path) as image:
        if max(image.size) <= IMAGE_MAX_SIDE:
            return path.read_bytes()
        image.thumbnail((IMAGE_MAX_SIDE, IMAGE_MAX_SIDE))
        buffer = io.BytesIO()
        image.convert("RGB").save(buffer, format="JPEG", quality=85)
        return buffer.getvalue()


def image_block(data: bytes) -> dict:
    """Neutral image block; each model adapter converts it to its provider's format."""
    return {"type": "image", "media_type": "image/jpeg", "data": base64.standard_b64encode(data).decode("ascii")}


def timestamp(second: int) -> str:
    return f"{second // 60:02d}:{second % 60:02d}"


def sampled_frames(frames: list[Path]) -> list[tuple[int, Path]]:
    step = max(1, -(-len(frames) // MAX_VIDEO_FRAMES))
    return [(i, frames[i]) for i in range(0, len(frames), step)]


def media_files(media_path: str) -> list[str]:
    """An ad's media: one image, one video, or a carousel (several image paths separated by newlines)."""
    return [line.strip() for line in (media_path or "").splitlines() if line.strip()]


def media_key(media_path: str) -> str:
    files = media_files(media_path)
    stem = Path(files[0]).stem if files else "none"
    return f"{stem}-carousel{len(files)}" if len(files) > 1 else stem


# ---------------------------------------------------------------- the cache

class KnowledgeCache:
    _findings_lock = threading.Lock()

    def __init__(self, root: Path, dataset: Path, frames_root: Path | None = None):
        self.root = root
        self.dataset = dataset.resolve()
        # Video frames are regenerable (GStreamer) and large, so they may live outside `root`, which ships in code.zip.
        self.frames_root = frames_root or root / "frames"

    # -- findings: what a case agent verified about a specific point of a creative
    def findings_path(self, media_path: str) -> Path:
        return self.root / "findings" / f"{media_key(media_path)}.jsonl"

    def findings(self, media_path: str) -> list[dict]:
        path = self.findings_path(media_path)
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def add_finding(self, media_path: str, record: dict) -> None:
        path = self.findings_path(media_path)
        with self._findings_lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    def brief_path(self, campaign_id: str) -> Path:
        return self.root / "briefs" / f"{campaign_id}.json"

    def media_path(self, media_path: str) -> Path:
        return self.root / "media" / f"{media_key(media_path)}.json"

    def frames_dir(self, media_path: str) -> Path:
        return self.frames_root / Path(media_path).stem

    def brief(self, campaign_id: str) -> dict | None:
        path = self.brief_path(campaign_id)
        return json.loads(path.read_text(encoding="utf-8"))["data"] if path.exists() else None

    def media(self, media_path: str) -> dict | None:
        record = self.media_record(media_path)
        return record["data"] if record else None

    def media_record(self, media_path: str) -> dict | None:
        """The stored note with its provenance (model, method); `method` is "viewed_all_frames" when the
        description was written by looking at every frame (1 fps) or the whole image."""
        path = self.media_path(media_path)
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def _fresh(self, path: Path, key: str) -> bool:
        if not path.exists():
            return False
        try:
            return json.loads(path.read_text(encoding="utf-8")).get("key") == key
        except (OSError, json.JSONDecodeError):
            return False

    def media_sources(self) -> list[str]:
        uri = (self.dataset / "ads.sqlite").as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as con:
            paths = {row[0] for row in con.execute("SELECT media_path FROM ads WHERE media_path IS NOT NULL AND media_path <> ''")}
        return sorted(p for p in paths if media_files(p) and all((self.dataset / f).is_file() for f in media_files(p)))

    def status(self, store: EvidenceStore, model: str) -> dict:
        """What is missing or stale for this model and prompt version (no model calls)."""
        brief_v, media_v = version(KNOWLEDGE_PROMPTS["brief"]), version(KNOWLEDGE_PROMPTS["media"])
        stale_briefs = [cid for cid, text in store.briefs.items()
                        if not self._fresh(self.brief_path(cid), self._key(text.encode(), brief_v, model))]
        media_sources = self.media_sources()  # carousel-aware, files already checked to exist
        stale_media = [m for m in media_sources
                       if not self._fresh(self.media_path(m), self._key(self._media_bytes(m), media_v, model))]
        return {"briefs_total": len(store.briefs), "briefs_stale": stale_briefs,
                "media_total": len(media_sources), "media_stale": stale_media}

    def save_media_note(self, media_path: str, data: dict, model: str, method: str) -> Path:
        """Store a media description written outside `prepare` (e.g. by a reviewer viewing the frames)."""
        media_v = version(KNOWLEDGE_PROMPTS["media"])
        path = self.media_path(media_path)
        _atomic_json(path, {"key": self._key(self._media_bytes(media_path), media_v, model), "source": media_path,
                            "model": model, "prompt_version": media_v, "method": method, "data": data})
        return path

    def _media_bytes(self, media_path: str) -> bytes:
        return b"".join((self.dataset / f).read_bytes() for f in media_files(media_path))

    @staticmethod
    def _key(source: bytes, prompt_version: str, model: str = "") -> str:
        # The model is recorded in each entry but not part of the key: knowledge describes the data,
        # so a digest written by one provider is reused by the others (a text-only model cannot make media notes).
        return _sha(source + prompt_version.encode())

    def prepare(self, store: EvidenceStore, llm, workers: int = 4, trace: CaseTrace | None = None) -> dict:
        """Build every missing or stale brief digest and media note. Idempotent."""
        trace = trace or CaseTrace("phase0")
        state = self.status(store, llm.model)
        brief_prompt = KNOWLEDGE_PROMPTS["brief"].read_text(encoding="utf-8")
        media_prompt = KNOWLEDGE_PROMPTS["media"].read_text(encoding="utf-8")
        brief_v, media_v = version(KNOWLEDGE_PROMPTS["brief"]), version(KNOWLEDGE_PROMPTS["media"])

        def do_brief(campaign_id: str) -> str:
            text = store.briefs[campaign_id]
            reply = llm.complete(system=brief_prompt, purpose=f"phase0:brief:{campaign_id}", usage_sink=trace.usage,
                                 messages=[{"role": "user", "content": [
                                     {"type": "text", "text": f"Campaign brief for {campaign_id}:\n\n{text}"}]}])
            data = parse_json_reply(reply.text)
            _atomic_json(self.brief_path(campaign_id), {
                "key": self._key(text.encode(), brief_v, llm.model), "source": f"campaign_briefs ({campaign_id})",
                "model": llm.model, "prompt_version": brief_v, "data": data})
            return campaign_id

        def do_media(media_path: str) -> str:
            files = media_files(media_path)
            content: list[dict] = []
            if files[0].lower().endswith(".mp4"):
                frames = video_frames(self.dataset / files[0], self.frames_dir(media_path))
                content.append({"type": "text", "text": f"Video {files[0]}: {len(frames)} seconds, frames below."})
                for second, frame in sampled_frames(frames):
                    content.append({"type": "text", "text": f"t={timestamp(second)}"})
                    content.append(image_block(frame.read_bytes()))
            else:
                for n, f in enumerate(files, 1):
                    content.append({"type": "text", "text": f"Image {n}/{len(files)}: {f}"})
                    content.append(image_block(image_bytes(self.dataset / f)))
            reply = llm.complete(system=media_prompt, purpose=f"phase0:media:{media_path}", usage_sink=trace.usage,
                                 messages=[{"role": "user", "content": content}])
            data = parse_json_reply(reply.text)
            _atomic_json(self.media_path(media_path), {
                "key": self._key(self._media_bytes(media_path), media_v, llm.model), "source": media_path,
                "model": llm.model, "prompt_version": media_v, "data": data})
            return media_path

        done, failed = [], []
        media_jobs = state["media_stale"] if llm.supports_images else []
        jobs = [(do_brief, c) for c in state["briefs_stale"]] + [(do_media, m) for m in media_jobs]
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(fn, arg): arg for fn, arg in jobs}
            for future, arg in futures.items():
                try:
                    done.append(future.result())
                except Exception as error:  # keep going; the run reports what is still missing
                    failed.append({"source": arg, "error": f"{type(error).__name__}: {error}"})
        skipped_no_vision = [] if llm.supports_images else state["media_stale"]
        trace.record("phase0", prepared=done, failed=failed, skipped_no_vision=skipped_no_vision)
        return {"prepared": len(done), "failed": failed, "skipped_no_vision": len(skipped_no_vision),
                "skipped_fresh": state["briefs_total"] + state["media_total"] - len(state["briefs_stale"]) - len(state["media_stale"])}
