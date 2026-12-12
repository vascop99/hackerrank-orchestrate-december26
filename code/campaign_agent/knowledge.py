"""Phase 0: read every shared natural-language/media source once and cache what the agent needs.

Shared sources are the 30 campaign briefs and the media files of the ad catalogue (images and videos).
Each cache entry is keyed by sha256(source bytes) + prompt version + model, so a rerun only processes
what is new or changed. Writes are atomic. Model usage is recorded for the usage report.

Layout (outside the dataset, git-excluded):
  knowledge_cache/briefs/<campaign_id>.json
  knowledge_cache/media/<media file stem>.json
  knowledge_cache/frames/<media file stem>/f_000.jpg ...   (video frames, one per second)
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
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                        "data": base64.standard_b64encode(data).decode("ascii")}}


def timestamp(second: int) -> str:
    return f"{second // 60:02d}:{second % 60:02d}"


def sampled_frames(frames: list[Path]) -> list[tuple[int, Path]]:
    step = max(1, -(-len(frames) // MAX_VIDEO_FRAMES))
    return [(i, frames[i]) for i in range(0, len(frames), step)]


# ---------------------------------------------------------------- the cache

class KnowledgeCache:
    def __init__(self, root: Path, dataset: Path):
        self.root = root
        self.dataset = dataset.resolve()

    def brief_path(self, campaign_id: str) -> Path:
        return self.root / "briefs" / f"{campaign_id}.json"

    def media_path(self, media_path: str) -> Path:
        return self.root / "media" / f"{Path(media_path).stem}.json"

    def frames_dir(self, media_path: str) -> Path:
        return self.root / "frames" / Path(media_path).stem

    def brief(self, campaign_id: str) -> dict | None:
        path = self.brief_path(campaign_id)
        return json.loads(path.read_text(encoding="utf-8"))["data"] if path.exists() else None

    def media(self, media_path: str) -> dict | None:
        path = self.media_path(media_path)
        return json.loads(path.read_text(encoding="utf-8"))["data"] if path.exists() else None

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
        return sorted(p for p in paths if (self.dataset / p).is_file())

    def status(self, store: EvidenceStore, model: str) -> dict:
        """What is missing or stale for this model and prompt version (no model calls)."""
        brief_v, media_v = version(KNOWLEDGE_PROMPTS["brief"]), version(KNOWLEDGE_PROMPTS["media"])
        stale_briefs = [cid for cid, text in store.briefs.items()
                        if not self._fresh(self.brief_path(cid), self._key(text.encode(), brief_v, model))]
        media_sources = self.media_sources()
        stale_media = [m for m in media_sources if (self.dataset / m).exists()
                       and not self._fresh(self.media_path(m), self._key((self.dataset / m).read_bytes(), media_v, model))]
        return {"briefs_total": len(store.briefs), "briefs_stale": stale_briefs,
                "media_total": len(media_sources), "media_stale": stale_media}

    @staticmethod
    def _key(source: bytes, prompt_version: str, model: str) -> str:
        return _sha(source + prompt_version.encode() + model.encode())

    def prepare(self, store: EvidenceStore, llm, workers: int = 4, trace: CaseTrace | None = None) -> dict:
        """Build every missing or stale brief digest and media note. Idempotent."""
        trace = trace or CaseTrace("phase0")
        state = self.status(store, llm.model)
        brief_prompt = KNOWLEDGE_PROMPTS["brief"].read_text(encoding="utf-8")
        media_prompt = KNOWLEDGE_PROMPTS["media"].read_text(encoding="utf-8")
        brief_v, media_v = version(KNOWLEDGE_PROMPTS["brief"]), version(KNOWLEDGE_PROMPTS["media"])

        def do_brief(campaign_id: str) -> str:
            text = store.briefs[campaign_id]
            reply = llm.create(system=brief_prompt, purpose=f"phase0:brief:{campaign_id}", usage_sink=trace.usage,
                               messages=[{"role": "user", "content": f"Campaign brief for {campaign_id}:\n\n{text}"}])
            data = parse_json_reply(_text(reply))
            _atomic_json(self.brief_path(campaign_id), {
                "key": self._key(text.encode(), brief_v, llm.model), "source": f"campaign_briefs ({campaign_id})",
                "model": llm.model, "prompt_version": brief_v, "data": data})
            return campaign_id

        def do_media(media_path: str) -> str:
            source = self.dataset / media_path
            content: list[dict] = []
            if source.suffix.lower() == ".mp4":
                frames = video_frames(source, self.frames_dir(media_path))
                content.append({"type": "text", "text": f"Video {media_path}: {len(frames)} seconds, frames below."})
                for second, frame in sampled_frames(frames):
                    content.append({"type": "text", "text": f"t={timestamp(second)}"})
                    content.append(image_block(frame.read_bytes()))
            else:
                content.append({"type": "text", "text": f"Image {media_path}:"})
                content.append(image_block(image_bytes(source)))
            reply = llm.create(system=media_prompt, purpose=f"phase0:media:{media_path}", usage_sink=trace.usage,
                               messages=[{"role": "user", "content": content}])
            data = parse_json_reply(_text(reply))
            _atomic_json(self.media_path(media_path), {
                "key": self._key(source.read_bytes(), media_v, llm.model), "source": media_path,
                "model": llm.model, "prompt_version": media_v, "data": data})
            return media_path

        done, failed = [], []
        jobs = [(do_brief, c) for c in state["briefs_stale"]] + [(do_media, m) for m in state["media_stale"]]
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(fn, arg): arg for fn, arg in jobs}
            for future, arg in futures.items():
                try:
                    done.append(future.result())
                except Exception as error:  # keep going; the run reports what is still missing
                    failed.append({"source": arg, "error": f"{type(error).__name__}: {error}"})
        trace.record("phase0", prepared=done, failed=failed)
        return {"prepared": len(done), "failed": failed, "skipped_fresh":
                state["briefs_total"] + state["media_total"] - len(jobs)}


def _text(response) -> str:
    return "".join(block.text for block in response.content if getattr(block, "type", "") == "text")
