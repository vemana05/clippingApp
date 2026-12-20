"""Channel finder settings (data/settings.json), with safe limits."""
from __future__ import annotations

import re

from . import storage

DEFAULTS = {
    "daily_check_on": True,   # run a check automatically every day while the app is open
    "daily_time": "09:00",    # local time, 24-hour clock
    "lookback_days": 5,       # only consider videos posted in the last N days
    "min_minutes": 8,         # skip videos shorter than this (too little to clip from)
    "max_hours": 3.0,         # skip very long videos (multi-hour streams are slow to process)
    "videos_per_day": 2,      # source videos picked per day; each gives up to 5 clips
}

_LIMITS = {
    "lookback_days": (1, 14, int),
    "min_minutes": (1, 120, int),
    "max_hours": (0.5, 12.0, float),
    "videos_per_day": (0, 10, int),
}


def load() -> dict:
    s = storage.load("settings", {})
    return {**DEFAULTS, **{k: v for k, v in s.items() if k in DEFAULTS}}


def save(changes: dict) -> dict:
    """Applies the valid parts of `changes`; raises ValueError on a bad time."""
    s = load()
    for key, (lo, hi, kind) in _LIMITS.items():
        if key in changes and changes[key] not in (None, ""):
            try:
                s[key] = max(lo, min(hi, kind(float(changes[key]))))
            except (TypeError, ValueError):
                pass
    if "daily_check_on" in changes:
        s["daily_check_on"] = bool(changes["daily_check_on"])
    if "daily_time" in changes:
        t = str(changes["daily_time"]).strip()
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", t)
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            raise ValueError("Daily check time must look like 09:00 (24-hour clock)")
        s["daily_time"] = f"{int(m.group(1)):02d}:{m.group(2)}"
    storage.save("settings", s)
    return s
