"""
Source watcher: checks each allowlisted channel's recent uploads with
yt-dlp (no API key) and ranks them by views per hour since upload - a
cheap "what's taking off right now" signal. Videos already processed (or
attempted) are tracked in state/processed.json and never offered again.

Upload times come from yt-dlp's `approximate_date` option on the channel's
/videos tab, which converts YouTube's "3 hours ago" / "2 days ago" text
into a timestamp. That's approximate (coarser for older videos), which is
fine for ranking - see BUILD_NOTES.md.

CLI:  ./venv/bin/python watcher.py        # print the current ranking
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import sources
import store

PROJECT_DIR = Path(__file__).parent
RECENT_PER_CHANNEL = 15        # newest uploads looked at per channel
MIN_DURATION_S = 120           # shorter than this can't yield 30-45s clips worth posting
MAX_DURATION_S = 3 * 3600      # skip multi-hour streams/VODs (slow, and usually live replays)
MAX_AGE_HOURS = 14 * 24        # only consider uploads from the last two weeks
MIN_AGE_HOURS = 1.0            # floor for the views/hour divisor so a 5-minute-old video isn't "infinite"

_PROCESSED_DEFAULT: dict = {"videos": {}}


def _ensure_path():
    # yt-dlp needs the bundled Deno (.bin/) on PATH for YouTube's JS challenges
    bin_dir = str(PROJECT_DIR / ".bin")
    if bin_dir not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")


def processed() -> dict:
    return store.load("processed", _PROCESSED_DEFAULT)["videos"]


def is_processed(video_id: str) -> bool:
    return video_id in processed()


def mark_processed(video_id: str, status: str, **extra):
    """status: 'started' | 'done' | 'failed'. A video is marked as soon as a
    job STARTS, so a crash or failure never causes the same video to be
    clipped again automatically (re-run it by hand from Generate if wanted)."""
    def fn(data):
        entry = data["videos"].setdefault(video_id, {"first_seen": time.strftime("%Y-%m-%dT%H:%M:%S")})
        entry.update({"status": status, "updated": time.strftime("%Y-%m-%dT%H:%M:%S"), **extra})
    store.update("processed", _PROCESSED_DEFAULT, fn)


def list_recent(channel: dict, limit: int = RECENT_PER_CHANNEL) -> list:
    import yt_dlp

    _ensure_path()
    url = channel["url"].rstrip("/")
    if "/channel/" not in url and "/@" not in url and channel.get("channel_id"):
        url = f"https://www.youtube.com/channel/{channel['channel_id']}"
    opts = {
        "extract_flat": "in_playlist",
        "playlistend": limit,
        "quiet": True,
        "no_warnings": True,
        "extractor_args": {"youtubetab": {"approximate_date": [""]}},
    }
    with yt_dlp.YoutubeDL(opts) as ydl:  # type: ignore[arg-type]
        info = ydl.extract_info(url + "/videos", download=False)
    out = []
    for e in info.get("entries") or []:
        if not e or not e.get("id"):
            continue
        out.append({
            "video_id": e["id"],
            "title": e.get("title") or "",
            "url": f"https://www.youtube.com/watch?v={e['id']}",
            "views": e.get("view_count"),
            "timestamp": e.get("timestamp"),
            "duration": e.get("duration"),
            "live_status": e.get("live_status"),
            "channel_id": channel.get("channel_id"),
            "channel_name": channel.get("name"),
        })
    return out


def rank_candidates(now: float | None = None, lister=list_recent) -> dict:
    """Checks every allowlisted channel and returns
    {"checked_at", "candidates": [...best first], "skipped": [...], "errors": [...]}.
    Also saved to state/candidates.json for the UI."""
    now = now or time.time()
    candidates, skipped, errors = [], [], []
    done = processed()
    for ch in sources.channels():
        try:
            vids = lister(ch)
        except Exception as e:
            errors.append({"channel": ch.get("name"), "error": str(e)[:300]})
            continue
        for v in vids:
            why = None
            if v["video_id"] in done:
                why = "already processed"
            elif v.get("live_status") in ("is_live", "is_upcoming", "post_live"):
                why = "live stream"
            elif not v.get("duration"):
                why = "unknown length"
            elif v["duration"] < MIN_DURATION_S:
                why = f"too short ({v['duration']}s)"
            elif v["duration"] > MAX_DURATION_S:
                why = f"too long ({v['duration'] // 60} min)"
            elif v.get("views") is None or not v.get("timestamp"):
                why = "no view count / upload time"
            if why is None:
                age_h = max(MIN_AGE_HOURS, (now - v["timestamp"]) / 3600)
                if age_h > MAX_AGE_HOURS:
                    why = f"older than {MAX_AGE_HOURS // 24} days"
                else:
                    v["age_hours"] = round(age_h, 1)
                    v["views_per_hour"] = round(v["views"] / age_h, 1)
                    candidates.append(v)
                    continue
            skipped.append({**v, "skip_reason": why})
    candidates.sort(key=lambda v: -v["views_per_hour"])
    result = {"checked_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "candidates": candidates,
              "skipped": skipped, "errors": errors}
    store.save("candidates", result)
    return result


def top_candidate(lister=list_recent) -> dict | None:
    """Freshly ranks and returns the best unprocessed candidate, re-checking
    the allowlist (a channel may have been removed since the last check)."""
    ranked = rank_candidates(lister=lister)
    allowed = {c.get("channel_id") for c in sources.channels()}
    for c in ranked["candidates"]:
        if c.get("channel_id") in allowed and not is_processed(c["video_id"]):
            return c
    return None


if __name__ == "__main__":
    r = rank_candidates()
    if not sources.channels():
        print("sources.json has no channels yet - add some on the Sources page.")
    for i, c in enumerate(r["candidates"][:20], 1):
        print(f"{i:2}. {c['views_per_hour']:>10,.0f} views/h  {c['age_hours']:>6}h old  "
              f"{c['channel_name']}: {c['title']}")
    for e in r["errors"]:
        print(f"ERROR {e['channel']}: {e['error']}")
