"""
One-click ranking videos: picks a recent video from the ranking channel list
(rankings/channels.json, managed in the Rankings tab - separate from the
Sources tab list the other clip types use) to turn into a Top 5.

Which video: from the chosen channel (or all approved channels), the recent
uploads that aren't live, are 1-40 minutes long and haven't been used for a
ranking video before. Videos 4+ days old come first (YouTube's Most Replayed
graph exists by then); among them the one getting the most views per hour wins. Used
videos are remembered in state/rankings_used.json.
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import store  # noqa: E402
import watcher  # noqa: E402
from rankings import channels as rk_channels  # noqa: E402

RECENT_PER_CHANNEL = 20
MIN_S, MAX_S = 60, 40 * 60        # shorter has too few moments; longer takes ages to download and transcribe
_USED = "rankings_used"
MIN_AGE_H = 96                   # YouTube shows Most Replayed only once a video is ~3-4 days old


class NoVideo(ValueError):
    """Nothing usable on the channels; the message is shown as-is."""


def used() -> dict:
    return store.load(_USED, {})


def mark_used(video_id: str, job_id: str):
    store.update(_USED, {}, lambda d: d.__setitem__(video_id, {"job": job_id, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}))


def _usable(vids: list, done: dict, now: float) -> list:
    """Unused, not live, right length; videos old enough to have Most
    Replayed come first (best views per hour), then newer ones."""
    out = []
    for v in vids:
        d = v.get("duration") or 0
        if v["video_id"] in done or v.get("live_status") in ("is_live", "is_upcoming", "post_live"):
            continue
        if not (MIN_S <= d <= MAX_S):
            continue
        age_h = max(6.0, (now - v["timestamp"]) / 3600) if v.get("timestamp") else 24 * 30.0
        out.append({**v, "views_per_hour": (v.get("views") or 0) / age_h,
                    "has_replayed": age_h >= MIN_AGE_H})
    return sorted(out, key=lambda v: (not v["has_replayed"], -v["views_per_hour"]))


def choose_videos(channel_id: str | None, log=print, lister=None, now: float | None = None,
                  max_videos: int = 3) -> list:
    """Videos to take clips from, best first. Any channel: the best unused
    video from each of up to max_videos channels, so one ranking mixes
    channels. One chosen channel: its best 2 unused videos."""
    lister = lister or (lambda ch: watcher.list_recent(ch, RECENT_PER_CHANNEL))
    now = now or time.time()
    chans = [c for c in rk_channels.channels() if not channel_id or c.get("channel_id") == channel_id]
    if not chans:
        raise NoVideo("No ranking channels yet - add one in the Rankings tab first"
                      if not channel_id else "That channel isn't on your ranking channel list anymore")
    done = used()
    per_channel, reasons = [], []
    for ch in chans:
        log(f"Checking {ch.get('name')} for videos...")
        try:
            vids = _usable(lister(ch), done, now)
        except Exception as e:
            reasons.append(f"{ch.get('name')}: couldn't load its videos ({str(e)[:120]})")
            continue
        if vids:
            per_channel.append(vids)
    if not per_channel:
        raise NoVideo("No usable video found on " + (chans[0].get("name") if channel_id else "your ranking channels")
                      + " (every recent one is too short, too long, live, or already used)"
                      + (". " + "; ".join(reasons) if reasons else ""))
    if channel_id:
        picked = per_channel[0][:2]
    else:
        per_channel.sort(key=lambda vs: (not vs[0]["has_replayed"], -vs[0]["views_per_hour"]))
        picked = [vs[0] for vs in per_channel[:max_videos]]
    for v in picked:
        log(f"Picked: {v['title']} ({v.get('channel_name')}, {round((v.get('duration') or 0) / 60)} min"
            + ("" if v.get("has_replayed") else ", too new for Most Replayed") + ")")
    return picked


def choose_video(channel_id: str | None, log=print, lister=None, now: float | None = None) -> dict:
    """The single best unused recent video."""
    return choose_videos(channel_id, log, lister, now, max_videos=1)[0]


_NOISE = re.compile(r"(?i)\b(compilation|part\s*\d+|pt\.?\s*\d+|vol\.?\s*\d+|episode\s*\d+|ep\.?\s*\d+|20\d\d|"
                    r"official|video|full|hd|4k|new|#\w+)\b")


def topic_from_title(title: str, n: int = 5) -> str:
    """'Funniest Sports Fails Compilation 2024 | Part 3' -> 'Top 5 Funniest Sports Fails'."""
    t = re.split(r"\s[|\-–—:]\s|\s\|", title or "")[0]
    t = re.sub(r"[\[\(].*?[\]\)]", " ", t)
    t = re.sub(r"(?i)^\s*(the\s+)?(top|best)\s+\d+\s+", "", t)
    t = _NOISE.sub(" ", t)
    t = re.sub(r"[^\w' &!?]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" -&")
    if len(t) < 3:
        return f"Top {n} moments"
    if len(t.split()) > 7:
        t = " ".join(t.split()[:7])
    return f"Top {n} {t}"


def topic_for(title: str, channel: str, n: int = 5, model: str | None = None) -> str:
    """A short countdown title for the video, written by the local AI
    ('Top 5 craziest soccer fails'); falls back to cleaning up the title."""
    try:
        import moments
        model = model or moments._pick_model(["gemma3:12b", "qwen3:14b", "llama3.2:3b"])
        if model:
            j = moments._llm_json(
                f"A TikTok countdown video will show the {n} best moments from the YouTube video "
                f"\"{title}\" by {channel}. Write its on-screen title: start with \"Top {n}\", then 2-5 words "
                f"saying what kind of moments they are, like \"Top {n} craziest soccer fails\" or "
                f"\"Top {n} most savage podcast moments\". No hashtags, no emoji, no quotes.",
                {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"]},
                model, max_tokens=60, temperature=0.3, timeout=90)
            t = re.sub(r"[\"#]", "", (j or {}).get("title", "")).strip()
            if re.match(rf"(?i)^top {n}\b", t) and 3 <= len(t.split()) <= 9:
                return t
    except Exception:
        pass
    return topic_from_title(title, n)
