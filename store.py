"""
Tiny JSON-file state store for the automation features. Everything lives
in state/ (gitignored): processed videos, the review queue, scheduler
settings, job history, TikTok tokens. Writes are atomic (temp file +
rename) and serialized with one process-wide lock, which is plenty for a
single local Flask process.
"""
from __future__ import annotations

import copy
import json
import os
import threading
from pathlib import Path

PROJECT_DIR = Path(__file__).parent
STATE_DIR = PROJECT_DIR / "state"

_lock = threading.RLock()


def path(name: str) -> Path:
    return STATE_DIR / f"{name}.json"


def load(name: str, default):
    with _lock:
        p = path(name)
        if not p.exists():
            return copy.deepcopy(default)
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return copy.deepcopy(default)


def save(name: str, data):
    with _lock:
        STATE_DIR.mkdir(exist_ok=True)
        p = path(name)
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(tmp, p)


def update(name: str, default, fn):
    """Read-modify-write under the lock. fn(data) mutates data in place
    (or returns a replacement). Returns the saved data."""
    with _lock:
        data = load(name, default)
        out = fn(data)
        if out is not None:
            data = out
        save(name, data)
        return data


def lock():
    return _lock
