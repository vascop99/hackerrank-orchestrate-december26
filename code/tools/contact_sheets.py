"""Contact sheets for reviewing ad media by eye (used to write the code/knowledge_cache/media notes).

Videos: the 1-fps frames (knowledge_cache/frames/<stem>/) are grouped into runs of near-identical
consecutive seconds; one frame per run goes on the sheet, labeled with its time range. Images and
carousels are copied at review size. Usage:

    python3 code/tools/contact_sheets.py OUT_DIR [media_key ...]
"""
import sqlite3
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
from campaign_agent.knowledge import KnowledgeCache, media_files, media_key, timestamp, video_frames  # noqa: E402

REPO = CODE.parent
SHEET_WIDTH = 1560
THRESHOLD = 2.0  # mean absolute difference (0-255) on a 96px grayscale thumbnail


def runs(frames: list[Path]) -> list[tuple[int, int]]:
    thumbs = [Image.open(f).convert("L").resize((96, 96)) for f in frames]
    out, start = [], 0
    for i in range(1, len(frames)):
        if ImageStat.Stat(ImageChops.difference(thumbs[start], thumbs[i])).mean[0] > THRESHOLD:
            out.append((start, i - 1))
            start = i
    out.append((start, len(frames) - 1))
    return out


def sheets(frames: list[Path], out: Path, stem: str) -> list[Path]:
    groups = runs(frames)
    w, h = Image.open(frames[0]).size
    cols = 4 if h > w else 3
    cell_w = SHEET_WIDTH // cols
    cell_h = int(h * cell_w / w) + 22
    rows_per_sheet = max(1, 1500 // cell_h)
    paths = []
    per = cols * rows_per_sheet
    for n in range(0, len(groups), per):
        chunk = groups[n:n + per]
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "white")
        draw = ImageDraw.Draw(sheet)
        for k, (a, b) in enumerate(chunk):
            x, y = (k % cols) * cell_w, (k // cols) * cell_h
            sheet.paste(Image.open(frames[a]).convert("RGB").resize((cell_w - 4, cell_h - 26)), (x + 2, y + 22))
            label = f"{timestamp(a)}-{timestamp(b + 1)}" + (f"  ({b - a + 1}s)" if b > a else "")
            draw.text((x + 4, y + 4), label, fill="black")
        path = out / f"{stem}__{n // per + 1}.jpg"
        sheet.save(path, quality=88)
        paths.append(path)
    return paths


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    wanted = set(sys.argv[2:])
    cache = KnowledgeCache(CODE / "knowledge_cache", REPO / "dataset", REPO / "knowledge_cache" / "frames")
    for media in cache.media_sources():
        key = media_key(media)
        if wanted and key not in wanted:
            continue
        files = media_files(media)
        if files[0].endswith(".mp4"):
            frames = video_frames(REPO / "dataset" / files[0], cache.frames_dir(media))
            made = sheets(frames, out, key)
            print(key, f"video {len(frames)}s -> {len(runs(frames))} runs, {len(made)} sheet(s)")
        else:
            for i, f in enumerate(files, 1):
                img = Image.open(REPO / "dataset" / f).convert("RGB")
                img.thumbnail((1200, 1200))
                img.save(out / f"{key}__img{i}.jpg", quality=90)
            print(key, f"image x{len(files)}", Image.open(REPO / "dataset" / files[0]).size)


if __name__ == "__main__":
    main()
