"""Account numbers for HQ's Analyst: followers, likes and every recent video's views, likes, comments
and shares, pulled read-only from TikTok and kept as snapshots so changes over time can be shown.

Snapshots live in state/hq_stats.json. tiktok.stats() holds the tokens; nothing here sees them.
"""
from __future__ import annotations

import threading
import time

import store
import tiktok

from . import data

EVERY_S = 3 * 3600  # how often HQ refreshes on its own
KEEP = 400          # snapshots kept per account
_lock = threading.Lock()


def _snaps() -> list[dict]:
    return store.load("hq_stats", [])


def collect() -> list[dict]:
    """Pull fresh numbers for every connected account; returns one result per account."""
    results = []
    with _lock:
        for a in data.accounts():
            snap = dict(at=time.time(), account_id=a["id"], account=a["name"], platform=a["platform"])
            try:
                raw = tiktok.stats(a["id"])
                u = raw["user"]
                vids = [dict(id=v.get("id"), title=(v.get("title") or v.get("video_description") or "")[:120],
                             created=v.get("create_time"), seconds=v.get("duration"), url=v.get("share_url"),
                             views=v.get("view_count") or 0, likes=v.get("like_count") or 0,
                             comments=v.get("comment_count") or 0, shares=v.get("share_count") or 0)
                        for v in raw["videos"]]
                snap.update(ok=True, followers=u.get("follower_count") or 0, following=u.get("following_count") or 0,
                            total_likes=u.get("likes_count") or 0, video_count=u.get("video_count") or 0,
                            recent_views=sum(v["views"] for v in vids), videos=vids)
            except Exception as exc:  # noqa: BLE001 - one account failing shouldn't stop the rest
                msg = str(exc)
                if "scope" in msg.lower():
                    msg = "Needs the stats permission: reconnect this account in the dashboard."
                snap.update(ok=False, error=msg[:300])
            results.append(snap)

        def fn(d):
            d.extend(results)
            by = {}
            for s in d:
                by.setdefault(s["account_id"], []).append(s)
            d[:] = sorted((s for v in by.values() for s in v[-KEEP:]), key=lambda s: s["at"])
        store.update("hq_stats", [], fn)
    return results


def latest() -> dict:
    """Newest good snapshot per account id."""
    out = {}
    for s in _snaps():
        if s.get("ok"):
            out[s["account_id"]] = s
    return out


def _before(account_id: str, seconds: float) -> dict | None:
    """The newest good snapshot at least `seconds` old."""
    cut = time.time() - seconds
    old = [s for s in _snaps() if s["account_id"] == account_id and s.get("ok") and s["at"] <= cut]
    return old[-1] if old else None


def _delta(now: dict, then: dict | None, key: str):
    return None if not then else now.get(key, 0) - then.get(key, 0)


def summary() -> list[dict]:
    """Per account: current numbers, change over the last day and week, top videos, and the last error."""
    snaps, last = _snaps(), latest()
    out = []
    for a in data.accounts():
        s = last.get(a["id"])
        err = next((x for x in reversed(snaps) if x["account_id"] == a["id"]), None)
        row = dict(account_id=a["id"], account=a["name"], platform=a["platform"],
                   error=None if not err or err.get("ok") else err.get("error"))
        if s:
            day, week = _before(a["id"], 20 * 3600), _before(a["id"], 6.5 * 86400)
            vids = s.get("videos") or []
            row.update(updated=s["at"], followers=s["followers"], total_likes=s["total_likes"],
                       video_count=s["video_count"], recent_views=s["recent_views"],
                       followers_day=_delta(s, day, "followers"), followers_week=_delta(s, week, "followers"),
                       likes_day=_delta(s, day, "total_likes"), views_day=_delta(s, day, "recent_views"),
                       avg_views=round(s["recent_views"] / len(vids)) if vids else 0,
                       top=sorted(vids, key=lambda v: v["views"], reverse=True)[:5])
        out.append(row)
    return out


def video_history(video_id: str) -> list[dict]:
    """Views/likes of one video across snapshots (how fast it's growing)."""
    out = []
    for s in _snaps():
        for v in s.get("videos") or []:
            if v["id"] == video_id:
                out.append(dict(at=s["at"], views=v["views"], likes=v["likes"], comments=v["comments"],
                                shares=v["shares"]))
    return out


def start_background():
    """Refresh now and then every few hours while HQ runs."""
    def loop():
        while True:
            try:
                if data.accounts():
                    collect()
            except Exception:  # noqa: BLE001
                pass
            time.sleep(EVERY_S)
    threading.Thread(target=loop, daemon=True).start()
