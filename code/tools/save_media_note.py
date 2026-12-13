"""Save a media note (JSON on stdin) for one media item: python3 code/tools/save_media_note.py MEDIA_KEY < note.json

The note follows code/skills/knowledge_media.md. Written by a reviewer who viewed every frame (contact sheets
from contact_sheets.py) or the full image; recorded with method="viewed_all_frames".
"""
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
from campaign_agent.knowledge import KnowledgeCache, media_key  # noqa: E402

REPO = CODE.parent
cache = KnowledgeCache(CODE / "knowledge_cache", REPO / "dataset")  # shipped in code.zip; DeepSeek relies on it
by_key = {media_key(m): m for m in cache.media_sources()}
key = sys.argv[1]
data = json.loads(sys.stdin.read())
model = sys.argv[2] if len(sys.argv) > 2 else "claude-opus-5-5 (Claude Code)"
print(cache.save_media_note(by_key[key], data, model, "viewed_all_frames"))
