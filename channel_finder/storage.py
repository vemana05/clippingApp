"""
Small JSON files for the channel finder, kept in channel_finder/data/
(git-ignored: it's per-computer). Writes are atomic (temp file + rename).
The log is one JSON object per line in data/log.jsonl.
"""
from __future__ import annotations

import copy
import json
import os
import threading
import time
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
_lock = threading.RLock()


def now_iso(ts: float | None = None) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(ts if ts is not None else time.time()))


def load(name: str, default):
    with _lock:
        p = DATA_DIR / f"{name}.json"
        if not p.exists():
            return copy.deepcopy(default)
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return copy.deepcopy(default)


def save(name: str, data):
    with _lock:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        p = DATA_DIR / f"{name}.json"
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(tmp, p)


def update(name: str, default, fn):
    """Read-modify-write under the lock; fn mutates data in place."""
    with _lock:
        data = load(name, default)
        out = fn(data)
        if out is not None:
            data = out
        save(name, data)
        return data


def log(event: str, **fields):
    with _lock:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"at": now_iso(), "event": event, **fields})
        with open(DATA_DIR / "log.jsonl", "a", encoding="utf-8") as f:
            f.write(line + "\n")


def read_log(limit: int = 200) -> list:
    p = DATA_DIR / "log.jsonl"
    if not p.exists():
        return []
    with _lock:
        lines = p.read_text(encoding="utf-8").splitlines()[-limit:]
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except json.JSONDecodeError:
            pass
    return out
