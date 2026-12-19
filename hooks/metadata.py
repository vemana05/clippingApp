"""
The small metadata file saved next to every finished video, so the tracker
can read what each video is without asking the code that made it.

For `clips/foo.mp4` the file is `clips/foo.meta.json`. Format "clip-meta/1":

{
  "schema": "clip-meta/1",
  "video_file": "foo.mp4",
  "video_type": "streamer_clip" | "reddit_story" | "top5" | ...,
  "created": "2026-12-19T15:04:05",
  "source_url": "https://www.youtube.com/watch?v=..." or null,
  "source_title": "...", "source_channel": "...",
  "start": 812.4, "end": 846.9, "peak": 818.2,   # seconds in the source (null if not a cut)
  "duration": 34.5,                              # length of the finished video
  "hook_text": "He did NOT expect this",         # on-screen hook, or null
  "hook_version": "A",                           # A / B / C variant label (same clip, different opening)
  "hook_variant": "cold_open",                   # what's different in this version
  "group_id": "pPRiKjYDnB8-812",                 # same for all A/B/C versions of one moment
  "caption": "...", "hashtags": ["#..."],
  "ai_generated": false,
  "picked_by": {"method": "...", "score": 0.81, "scores": {...}, "reason": "..."},
  "part": null,                                  # 1, 2, ... for multi-part stories
  "extra": {}                                    # anything type-specific
}

Unknown fields must be ignored by readers; new fields may be added, never
renamed or removed without bumping the schema version.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

SCHEMA = "clip-meta/1"
FIELDS = ["video_type", "source_url", "source_title", "source_channel", "start", "end", "peak", "duration",
          "hook_text", "hook_version", "hook_variant", "group_id", "caption", "hashtags", "ai_generated",
          "picked_by", "part", "extra"]


def meta_path(video_path) -> Path:
    p = Path(video_path)
    return p.with_name(p.stem + ".meta.json")


def write_metadata(video_path, **fields) -> Path:
    """Writes <video>.meta.json. Unknown keyword names are rejected so typos
    don't silently produce files the tracker can't read; put extras in extra={}."""
    unknown = set(fields) - set(FIELDS)
    if unknown:
        raise ValueError(f"unknown metadata field(s) {sorted(unknown)}; use extra={{...}}")
    data = {"schema": SCHEMA, "video_file": Path(video_path).name, "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    data.update({k: fields.get(k) for k in FIELDS})
    data["hashtags"] = data["hashtags"] or []
    data["extra"] = data["extra"] or {}
    data["ai_generated"] = bool(data["ai_generated"])
    out = meta_path(video_path)
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    return out


def read_metadata(video_path) -> dict | None:
    p = meta_path(video_path)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
