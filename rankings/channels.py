"""
The channels used for one-click ranking (Top 5) videos. A separate list
from sources.json (the Sources tab), which the other clip types use: ranking
videos want compilation channels, podcast clips want podcasts.

Stored in rankings/channels.json (in git, so both of you share it). Managed
from the Rankings tab. Same entry shape as sources.json.
"""
from __future__ import annotations

import json
import os
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sources  # noqa: E402 - reuses its channel lookup (resolve_channel)

PATH = Path(__file__).resolve().parent / "channels.json"
_lock = threading.Lock()


def load() -> dict:
    with _lock:
        try:
            data = json.loads(PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
    data.setdefault("channels", [])
    return data


def save(data: dict):
    with _lock:
        tmp = PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, PATH)


def channels() -> list:
    return list(load()["channels"])


def add(text: str, notes: str = "", resolver=None) -> dict:
    """text: a channel link, @handle or UC... id. Raises ValueError with a plain reason."""
    text = (text or "").strip()
    if not text:
        raise ValueError("Paste a channel link or @handle first")
    entry = (resolver or sources.resolve_channel)(text)
    entry["notes"] = (notes or "").strip()[:200]
    data = load()
    if any(c.get("channel_id") == entry["channel_id"] for c in data["channels"]):
        raise ValueError(f"{entry['name']} is already in the list")
    data["channels"].append(entry)
    save(data)
    return entry


def remove(channel_id: str) -> bool:
    data = load()
    before = len(data["channels"])
    data["channels"] = [c for c in data["channels"] if c.get("channel_id") != channel_id]
    save(data)
    return len(data["channels"]) < before
