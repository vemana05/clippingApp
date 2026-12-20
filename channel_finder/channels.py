"""
The finder's channel list. The channels themselves are the app's approved
list (sources.json, managed on the Sources tab), which the clipper already
enforces. This file only adds two things per channel, stored in
data/channels.json: a nickname and an on/off switch for the daily check.
Adding a channel here adds it to the approved list too.
"""
from __future__ import annotations

import sources

from . import storage

_DEFAULT: dict = {"channels": {}}


def _prefs() -> dict:
    return storage.load("channels", _DEFAULT)["channels"]


def list_channels() -> list:
    prefs = _prefs()
    out = []
    for c in sources.channels():
        p = prefs.get(c.get("channel_id"), {})
        out.append({
            "channel_id": c.get("channel_id"),
            "name": c.get("name"),
            "url": c.get("url"),
            "handle": c.get("handle") or "",
            "nickname": p.get("nickname") or c.get("name") or "",
            "enabled": p.get("enabled", True),
        })
    return out


def set_prefs(channel_id: str, nickname: str | None = None, enabled: bool | None = None) -> dict:
    if not any(c.get("channel_id") == channel_id for c in sources.channels()):
        raise KeyError(channel_id)

    def fn(d):
        p = d["channels"].setdefault(channel_id, {})
        if nickname is not None:
            p["nickname"] = nickname.strip()[:60]
        if enabled is not None:
            p["enabled"] = bool(enabled)
    storage.update("channels", _DEFAULT, fn)
    return next(c for c in list_channels() if c["channel_id"] == channel_id)


def add(link: str, nickname: str = "", notes: str = "") -> dict:
    """Looks the channel up on YouTube, adds it to the approved list (if it
    isn't there yet) and switches it on. Raises ValueError with a readable
    message if the link isn't a channel."""
    entry = sources.resolve_channel(link)
    if not any(c.get("channel_id") == entry["channel_id"] for c in sources.channels()):
        entry["notes"] = notes.strip() or "Added from the channel finder"
        sources.add_channel(entry)
    return set_prefs(entry["channel_id"], nickname=nickname or entry["name"], enabled=True)
