"""
Finds new videos on the approved channels and scores them.

How a check works, per channel that's switched on:
  1. List the channel's newest ~30 uploads with yt-dlp (titles, dates,
     lengths, view counts; nothing is downloaded). This reuses
     watcher.list_recent, which reads the channel's /videos tab, so
     Shorts aren't listed there in the first place.
  2. Work out the channel's "usual views": the median views of its older
     uploads (the ones outside the look-back window, whose views have
     mostly settled).
  3. Drop videos that are outside the look-back window, already processed,
     already picked before, live, Shorts, too short or too long.
  4. For what's left, open each video's page (no download) to get the
     exact upload time, view count, and the "Most Replayed" heatmap.
  5. Score each one out of 100:
       - up to 50: views compared with what the channel usually gets
         by that age (1x usual = 25, 2x = 50, half = 0)
       - up to 20: how recent it is (just posted = 20, at the edge of the
         look-back window = 0)
       - up to 30: has a Most Replayed heatmap (15), plus up to 15 more if
         the heatmap has a clear spike (a moment people rewatch a lot)
"""
from __future__ import annotations

import math
import statistics
import time

import watcher

LIST_PER_CHANNEL = 30       # newest uploads listed per channel
SHORTS_MAX_S = 180          # YouTube Shorts are at most 3 minutes
MAX_DETAIL_LOOKUPS = 25     # video pages opened per check (each takes ~2-3 s)
VIEWS_SETTLE_HOURS = 48     # assume a video gets most of its views in its first 2 days
APPROX_DATE_SLACK_H = 24    # channel listings only say "2 days ago", so allow a day of slack before the exact check


def fetch_details(url: str) -> dict:
    """Opens one video's page with yt-dlp (no download)."""
    import yt_dlp

    watcher._ensure_path()
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:  # type: ignore[arg-type]
        info = ydl.extract_info(url, download=False)
    return {
        "views": info.get("view_count"),
        "timestamp": info.get("timestamp"),
        "duration": info.get("duration"),
        "live_status": info.get("live_status"),
        "channel_id": info.get("channel_id"),
        "heatmap": info.get("heatmap") or None,
    }


def list_uploads(channel: dict) -> list:
    return watcher.list_recent(channel, LIST_PER_CHANNEL)


# ------------------------------------------------------------------ scoring
def usual_views(videos: list, lookback_days: int, now: float) -> float | None:
    """Median views of the channel's regular-length uploads, preferring the
    older ones whose view counts have settled. None if there's too little
    to go on (a brand-new channel)."""
    regular = [v for v in videos if v.get("views") and (v.get("duration") or 0) > SHORTS_MAX_S]
    settled = [v["views"] for v in regular
               if v.get("timestamp") and now - v["timestamp"] > lookback_days * 86400]
    if len(settled) >= 3:
        return float(statistics.median(settled))
    if len(regular) >= 3:
        return float(statistics.median(v["views"] for v in regular))
    return None


def heatmap_spike(heatmap: list | None) -> tuple[float, float | None]:
    """How strongly one part of the video stands out in the Most Replayed
    graph: 0 (flat) to 1 (a big spike), plus the spike's time in seconds.
    The first few percent are ignored: the start of a video is always high."""
    if not heatmap or len(heatmap) < 10:
        return 0.0, None
    body = heatmap[len(heatmap) // 20 + 1:]
    values = [float(p.get("value") or 0) for p in body]
    peak_i = max(range(len(values)), key=values.__getitem__)
    spike = (values[peak_i] - statistics.median(values)) / 0.5
    return max(0.0, min(1.0, spike)), body[peak_i].get("start_time")


def fmt_age(hours: float) -> str:
    if hours < 1.5:
        return "1 hour"
    if hours < 48:
        return f"{round(hours)} hours"
    return f"{round(hours / 24)} days"


def _clock(seconds: float | None) -> str:
    s = int(seconds or 0)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def score(video: dict, usual: float | None, lookback_days: int, now: float) -> tuple[float, list]:
    """Returns (score out of 100, list of plain-English reasons)."""
    age_h = max(1.0, (now - video["timestamp"]) / 3600)
    reasons = []

    if usual and video.get("views") is not None:
        expected = usual * min(1.0, max(0.15, age_h / VIEWS_SETTLE_HOURS))
        ratio = max(video["views"], 1) / expected
        views_pts = max(0.0, min(50.0, 25 + 25 * math.log2(ratio)))
        reasons.append(f"{ratio:.1f}x the views this channel usually has by this age (+{views_pts:.0f})")
    else:
        views_pts = 25.0
        reasons.append("not enough older videos on this channel to compare views (+25, neutral)")

    recent_pts = 20 * max(0.0, min(1.0, 1 - age_h / (lookback_days * 24)))
    reasons.append(f"posted {fmt_age(age_h)} ago (+{recent_pts:.0f})")

    if video.get("heatmap"):
        spike, at = heatmap_spike(video["heatmap"])
        heat_pts = 15 + 15 * spike
        where = f", most rewatched around {_clock(at)}" if at is not None and spike >= 0.3 else ""
        strength = "a strong spike" if spike >= 0.7 else "a clear spike" if spike >= 0.3 else "a fairly flat graph"
        reasons.append(f"has a Most Replayed graph with {strength}{where} (+{heat_pts:.0f})")
    else:
        heat_pts = 0.0
        reasons.append("no Most Replayed graph yet (+0)")

    return round(views_pts + recent_pts + heat_pts, 1), reasons


# -------------------------------------------------------------------- check
def check_channels(channels: list, settings: dict, already: set, now: float | None = None,
                   lister=list_uploads, detailer=fetch_details) -> dict:
    """Checks the given channels. Returns
        {"found": [every video inside the look-back window, with what happened to it],
         "candidates": [the ones worth clipping, best first],
         "errors": [{"channel", "error"}], "older_ignored": int, "channels_checked": int}
    Each video in "found" has "result": "candidate" or "skipped", and a
    "reason" when skipped."""
    now = now or time.time()
    lookback_days = int(settings["lookback_days"])
    window_h = lookback_days * 24
    min_s = int(settings["min_minutes"]) * 60
    max_s = float(settings["max_hours"]) * 3600

    found, errors, to_detail = [], [], []
    older = 0
    for ch in channels:
        try:
            vids = lister(ch)
        except Exception as e:
            errors.append({"channel": ch.get("nickname") or ch.get("name"), "error": _short_error(e)})
            continue
        usual = usual_views(vids, lookback_days, now)
        for v in vids:
            v = {**v, "nickname": ch.get("nickname") or ch.get("name"), "usual_views": usual}
            if v.get("timestamp") and (now - v["timestamp"]) / 3600 > window_h + APPROX_DATE_SLACK_H:
                older += 1
                continue
            v["age_hours"] = round((now - v["timestamp"]) / 3600, 1) if v.get("timestamp") else None
            reason = _skip_reason(v, already, min_s, max_s)
            if reason:
                found.append({**v, "result": "skipped", "reason": reason})
            else:
                to_detail.append(v)

    candidates = []
    for i, v in enumerate(to_detail):
        if i >= MAX_DETAIL_LOOKUPS:
            found.append({**v, "result": "skipped", "reason": "too many new videos in one check; will be looked at next time"})
            continue
        try:
            d = detailer(v["url"])
            v.update({k: d[k] for k in ("views", "timestamp", "duration", "live_status") if d.get(k) is not None})
            v["heatmap"] = d.get("heatmap")
        except Exception as e:
            v["detail_error"] = _short_error(e)
        if not v.get("timestamp"):
            found.append({**v, "result": "skipped", "reason": "couldn't tell when it was posted"})
            continue
        v["age_hours"] = round((now - v["timestamp"]) / 3600, 1)
        if v["age_hours"] > window_h:
            found.append({**v, "result": "skipped", "reason": f"posted more than {lookback_days} days ago"})
            continue
        reason = _skip_reason(v, already, min_s, max_s)  # again, now with exact numbers
        if reason:
            found.append({**v, "result": "skipped", "reason": reason})
            continue
        v["score"], v["reasons"] = score(v, v.get("usual_views"), lookback_days, now)
        if v.get("detail_error"):
            v["reasons"].append(f"(couldn't open the video page, so this uses rougher numbers: {v['detail_error']})")
        v["has_heatmap"] = bool(v.get("heatmap"))
        v.pop("heatmap", None)  # big; not needed after scoring
        candidates.append(v)
        found.append({**v, "result": "candidate"})

    candidates.sort(key=lambda c: -c["score"])
    for f in found:
        f.pop("heatmap", None)
    return {"found": found, "candidates": candidates, "errors": errors,
            "older_ignored": older, "channels_checked": len(channels)}


def _skip_reason(v: dict, already: set, min_s: int, max_s: float) -> str | None:
    dur = v.get("duration")
    if v["video_id"] in already:
        return "already processed or picked before"
    if v.get("live_status") in ("is_live", "is_upcoming", "post_live"):
        return "live stream (not finished yet)"
    if "/shorts/" in (v.get("url") or ""):
        return "YouTube Short"
    if not dur:
        return "unknown length"
    if dur <= SHORTS_MAX_S:
        return f"YouTube Short ({dur}s)"
    if dur < min_s:
        return f"too short to clip from ({dur // 60} min)"
    if dur > max_s:
        return f"too long ({dur / 3600:.1f} hours)"
    return None


def _short_error(e: Exception) -> str:
    msg = str(e).replace("ERROR: ", "").strip()
    return msg[:300] or e.__class__.__name__
