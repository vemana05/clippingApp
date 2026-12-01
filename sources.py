"""
Source-channel allowlist (sources.json): the ONLY YouTube channels this app
is allowed to clip. clip.py refuses any YouTube URL whose channel isn't in
this list, and the watcher/scheduler only ever looks at these channels.

Channels are matched by YouTube channel ID (UC...), which is resolved once
when a channel is added - handles and custom URLs can change, IDs can't.

sources.json shape:
    {
      "_example": {...},            # documentation only, never matched
      "channels": [
        {"name": "Some Channel", "url": "https://www.youtube.com/@somechannel",
         "channel_id": "UCxxxxxxxxxxxxxxxxxxxxxx", "handle": "@somechannel",
         "added": "2026-11-30T20:00:00", "notes": "permission email 2026-11-01"}
      ]
    }
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from pathlib import Path

PROJECT_DIR = Path(__file__).parent
SOURCES_PATH = PROJECT_DIR / "sources.json"

EXAMPLE_ENTRY = {
    "name": "Example Channel (documentation only - never matched)",
    "url": "https://www.youtube.com/@examplechannel",
    "channel_id": "UCxxxxxxxxxxxxxxxxxxxxxx",
    "handle": "@examplechannel",
    "added": "2026-11-30T00:00:00",
    "notes": "Where/when you got permission to clip this channel",
}

_lock = threading.Lock()


class SourceNotAllowed(Exception):
    """Raised when a video's channel isn't on the allowlist."""


def _default() -> dict:
    return {"_example": EXAMPLE_ENTRY, "channels": []}


def load() -> dict:
    with _lock:
        if not SOURCES_PATH.exists():
            return _default()
        try:
            data = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            # A corrupt allowlist must fail CLOSED (nothing allowed), never open.
            return _default()
        data.setdefault("channels", [])
        return data


def save(data: dict):
    with _lock:
        data.setdefault("_example", EXAMPLE_ENTRY)
        tmp = SOURCES_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, SOURCES_PATH)


def channels() -> list:
    return list(load().get("channels", []))


def is_allowed(info: dict) -> bool:
    """True if a yt-dlp info dict (video or channel) belongs to an
    allowlisted channel. Matches on channel ID only."""
    cid = info.get("channel_id")
    if not cid:
        return False
    return any(c.get("channel_id") == cid for c in channels())


def require_allowed(info: dict):
    if not is_allowed(info):
        who = info.get("channel") or info.get("uploader") or info.get("channel_id") or "unknown channel"
        raise SourceNotAllowed(
            f"'{who}' ({info.get('channel_id') or 'no channel id'}) is not in sources.json - this app only "
            "clips channels you've added to the allowlist (Sources page in the web UI)."
        )


def normalize_channel_url(text: str) -> str:
    """Accepts '@handle', a channel URL, or a bare UC... ID and returns a
    channel URL yt-dlp can resolve."""
    text = text.strip()
    if re.fullmatch(r"UC[\w-]{22}", text):
        return f"https://www.youtube.com/channel/{text}"
    if text.startswith("@"):
        return f"https://www.youtube.com/{text}"
    if not re.match(r"https?://", text):
        text = "https://" + text
    # strip a trailing tab (/videos, /shorts, /featured ...) - we add our own
    return re.sub(r"/(videos|shorts|streams|featured|playlists|community|about)/?$", "", text.rstrip("/"))


def resolve_channel(text: str) -> dict:
    """Looks a channel up with yt-dlp (no API key) and returns an entry
    ready to store. Raises ValueError if it can't be resolved."""
    import yt_dlp

    url = normalize_channel_url(text)
    opts = {"extract_flat": "in_playlist", "playlistend": 1, "quiet": True, "no_warnings": True}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:  # type: ignore[arg-type]
            info = ydl.extract_info(url + "/videos", download=False)
    except Exception as e:
        raise ValueError(f"Couldn't find a YouTube channel at {url} ({e})") from e
    cid = info.get("channel_id") or (info.get("id") if str(info.get("id", "")).startswith("UC") else None)
    if not cid:
        raise ValueError(f"{url} doesn't look like a YouTube channel")
    return {
        "name": info.get("channel") or info.get("uploader") or cid,
        "url": info.get("channel_url") or url,
        "channel_id": cid,
        "handle": info.get("uploader_id") or "",
        "added": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "notes": "",
    }


def add_channel(entry: dict) -> dict:
    data = load()
    if any(c.get("channel_id") == entry["channel_id"] for c in data["channels"]):
        raise ValueError(f"{entry['name']} is already in the list")
    data["channels"].append(entry)
    save(data)
    return entry


def remove_channel(channel_id: str) -> bool:
    data = load()
    before = len(data["channels"])
    data["channels"] = [c for c in data["channels"] if c.get("channel_id") != channel_id]
    save(data)
    return len(data["channels"]) < before
