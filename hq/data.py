"""What HQ shows and what its agents can see: every finished video, every connected account,
and HQ's own records (agents, chats, tasks, notes, posts waiting for approval).

Everything HQ keeps lives in state/hq_*.json (gitignored), written through store.py.
Account tokens never leave tiktok.py: agents and the page only see names and quotas.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from pathlib import Path

import publisher
import store
import tiktok

REPO = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get("CLIPPING_SHARED_HOME") or REPO).resolve()
if HOME != REPO:  # the launcher keeps state, tokens and clips one folder up
    store.STATE_DIR = HOME / "state"
    tiktok.ENV_PATH = HOME / ".env"

# Where finished videos land, and what kind each folder holds.
ROOTS = [(REPO / "output" / "stories", "story"), (REPO / "output", "story"), (HOME / "output", "clip")]


def _id(path: Path) -> str:
    return hashlib.sha1(str(path).encode()).hexdigest()[:12]


def _meta(folder: Path) -> dict:
    try:
        return json.loads((folder / "story.json").read_text())
    except (OSError, ValueError):
        return {}


def outputs() -> list[dict]:
    """Every finished video on this Mac, newest first."""
    seen, out = set(), []
    for root, kind in ROOTS:
        if not root.is_dir():
            continue
        for video in list(root.glob("*/story.mp4")) + list(root.glob("*/*.mp4")):
            if video in seen or video.name.startswith(".") or "illustrations" in video.parts or video.is_symlink():
                continue
            seen.add(video)
            folder, m = video.parent, _meta(video.parent)
            st = video.stat()
            title = m.get("title") or (" ".join((m.get("script") or "").split())[:70]) or folder.name
            out.append(dict(id=_id(video), title=title, kind=kind if kind == "clip" else (m.get("style") or "story"),
                            folder=folder.name, created=st.st_mtime, seconds=round(m.get("duration_seconds") or 0),
                            hook=m.get("hook_text", ""), revised_from=m.get("revised_from"),
                            thumb=next((str(p) for p in sorted(folder.glob("illustrations/scene*.png"))[:1]), None),
                            path=str(video)))
    sent = {}
    for s in publisher.sends():
        sent.setdefault(s.get("video"), s)
    for o in out:
        s = sent.get(o["path"])
        o["sent"] = dict(state=s.get("state"), account=s.get("account"), when=s.get("started")) if s else None
    return sorted(out, key=lambda o: o["created"], reverse=True)


def output(oid: str) -> dict | None:
    return next((o for o in outputs() if o["id"] == oid), None)


def accounts() -> list[dict]:
    """Connected accounts by platform. Only TikTok is wired today; others join this list as they connect."""
    out = []
    for a in tiktok.accounts():
        q = publisher.quota(account=a["id"])
        sends = [s for s in publisher.sends() if s.get("account_id") == a["id"]]
        out.append(dict(id=a["id"], platform="TikTok", name=a["display_name"], connected=a["connected"],
                        default=a["default"], slots_left=q["remaining"], slots_note=q["message"],
                        sent_total=len(sends), posted=sum(s.get("state") == "posted" for s in sends)))
    return out


def account(name: str | None) -> dict | None:
    key = tiktok.resolve(name)
    return next((a for a in accounts() if a["id"] == key), None)


# ------------------------------------------------------------------ HQ's own records
def _now() -> float:
    return time.time()


def items(kind: str) -> list[dict]:
    return store.load(f"hq_{kind}", [])


def add(kind: str, item: dict) -> dict:
    item = dict(id=uuid.uuid4().hex[:8], created=_now(), **item)
    store.update(f"hq_{kind}", [], lambda d: d.append(item))
    return item


def change(kind: str, iid: str, **fields) -> dict | None:
    hit = {}

    def fn(d):
        for it in d:
            if it["id"] == iid:
                it.update(fields, updated=_now())
                hit.update(it)
    store.update(f"hq_{kind}", [], fn)
    return hit or None


def remove(kind: str, iid: str):
    store.update(f"hq_{kind}", [], lambda d: [it for it in d if it["id"] != iid])


def chat(agent_id: str) -> list[dict]:
    return store.load(f"hq_chat_{agent_id}", [])


def save_chat(agent_id: str, messages: list[dict]):
    store.save(f"hq_chat_{agent_id}", messages[-200:])
