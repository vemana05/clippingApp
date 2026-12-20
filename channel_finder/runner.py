"""
Runs the channel finder: the check itself, the daily schedule, and the
clipping queue.

- run_check(): checks the switched-on channels, picks the best videos
  (never more than `videos_per_day` per calendar day, counting every check
  that day), and adds them to the queue.
- The queue worker sends queued videos into the app's normal clipping
  pipeline one at a time, and only when nothing else is clipping. The web
  server hands us that pipeline through configure(clip_one=...), so the
  finder clips videos exactly the way the Generate tab does; clips land in
  Review and nothing is sent to TikTok.
- The daily timer runs a check at the set time. If the app wasn't open
  then (computer off or asleep), it runs as soon as the app is open again.
  If a scheduled check fails completely (say, no internet), it tries again
  every hour that day.

Everything that happens is written to data/log.jsonl.
"""
from __future__ import annotations

import datetime as dt
import threading
import time

import sources
import watcher

from . import channels, finder, settings, storage

WORKER_TICK_SECS = 10
SCHEDULE_TICK_SECS = 30
RETRY_FAILED_CHECK_SECS = 3600
KEEP_QUEUE_ITEMS = 300

_STATE_DEFAULT: dict = {"schedule_base_ts": None, "last_check": None, "checking": False, "queue": []}

_clip_one = None            # set by configure(): fn(video dict) -> finished job dict, or None if busy
_is_busy = lambda: False    # noqa: E731 - set by configure()
_check_lock = threading.Lock()
_started = False


def configure(clip_one, is_busy):
    global _clip_one, _is_busy
    _clip_one, _is_busy = clip_one, is_busy


def state() -> dict:
    s = storage.load("state", _STATE_DEFAULT)
    for k, v in _STATE_DEFAULT.items():
        s.setdefault(k, v)
    return s


def _today() -> str:
    return time.strftime("%Y-%m-%d")


def picked_today(st: dict | None = None) -> int:
    st = st or state()
    return sum(1 for q in st["queue"] if q.get("picked_date") == _today() and q.get("status") != "removed")


# -------------------------------------------------------------------- check
def run_check(trigger: str = "manual", now: float | None = None) -> dict:
    """Checks channels, queues the picks, saves and returns a summary.
    trigger: "manual" (Check now button), "scheduled", or "catch-up"."""
    if not _check_lock.acquire(blocking=False):
        return {"ok": False, "error": "A check is already running"}
    try:
        storage.update("state", _STATE_DEFAULT, lambda s: s.update(checking=True))
        try:
            summary = _check_inner(trigger, now or time.time())
        except Exception as e:  # never leave the UI stuck on "checking"
            summary = {"ok": False, "error": f"The check crashed: {e}", "found": [], "errors": []}
        summary.update(trigger=trigger, at=storage.now_iso(), at_ts=time.time())

        def fn(s):
            s["checking"] = False
            s["last_check"] = summary
        storage.update("state", _STATE_DEFAULT, fn)
        storage.log("check", trigger=trigger, ok=summary["ok"], error=summary.get("error"),
                    errors=summary.get("errors"), picked=[_brief(p) for p in summary.get("picked", [])],
                    found=[_brief(f) for f in summary.get("found", [])])
        return summary
    finally:
        _check_lock.release()


def _check_inner(trigger: str, now: float) -> dict:
    cfg = settings.load()
    on = [c for c in channels.list_channels() if c["enabled"]]
    if not on:
        return {"ok": False, "error": "No channels are switched on. Add a channel or switch one on first.",
                "found": [], "errors": [], "picked": []}
    st = state()
    already = set(watcher.processed()) | {q["video_id"] for q in st["queue"]}
    res = finder.check_channels(on, cfg, already, now=now)

    room = max(0, int(cfg["videos_per_day"]) - picked_today(st))
    picks = res["candidates"][:room]
    pick_ids = {p["video_id"] for p in picks}
    rank = {c["video_id"]: i + 1 for i, c in enumerate(res["candidates"])}
    for f in res["found"]:
        if f["result"] != "candidate":
            continue
        if f["video_id"] in pick_ids:
            f["result"] = "picked"
        else:
            f["result"] = "not picked"
            f["reason"] = (f"ranked #{rank[f['video_id']]}; today's limit of {cfg['videos_per_day']} "
                           f"video(s) is already used" if room == 0 else
                           f"ranked #{rank[f['video_id']]}; only the top {room} were picked today")
    res["found"].sort(key=lambda f: ({"picked": 0, "not picked": 1}.get(f["result"], 2), -(f.get("score") or 0)))

    if picks:
        def fn(s):
            for p in picks:
                s["queue"].append({
                    "video_id": p["video_id"], "url": p["url"], "title": p["title"],
                    "channel_id": p.get("channel_id"), "channel_name": p.get("channel_name"),
                    "nickname": p.get("nickname"), "duration": p.get("duration"), "views": p.get("views"),
                    "score": p["score"], "reasons": p["reasons"], "trigger": trigger,
                    "picked_at": storage.now_iso(), "picked_date": _today(),
                    "status": "queued", "job_id": None, "clips": None, "error": None,
                })
            s["queue"] = s["queue"][-KEEP_QUEUE_ITEMS:]
        storage.update("state", _STATE_DEFAULT, fn)

    all_failed = bool(res["errors"]) and len(res["errors"]) >= res["channels_checked"]
    return {
        "ok": not all_failed,
        "error": "Couldn't reach any of the channels (is the internet connected?)" if all_failed else None,
        "found": res["found"], "errors": res["errors"], "older_ignored": res["older_ignored"],
        "channels_checked": res["channels_checked"], "candidates": len(res["candidates"]),
        "picked": [_brief(p) for p in picks], "room_before": room,
    }


def _brief(v: dict) -> dict:
    keep = ("video_id", "title", "nickname", "url", "result", "reason", "score", "reasons", "views",
            "duration", "age_hours", "usual_views", "has_heatmap")
    return {k: v[k] for k in keep if k in v}


# -------------------------------------------------------------------- queue
def remove_item(video_id: str) -> bool:
    """Takes a queued video off the queue. It stays in the history (so it
    isn't picked again) and frees up today's slot."""
    hit = []

    def fn(s):
        for q in s["queue"]:
            if q["video_id"] == video_id and q["status"] == "queued":
                q.update(status="removed", finished_at=storage.now_iso())
                hit.append(q)
    storage.update("state", _STATE_DEFAULT, fn)
    if hit:
        storage.log("removed", video_id=video_id, title=hit[0]["title"])
    return bool(hit)


def retry_item(video_id: str) -> bool:
    hit = []

    def fn(s):
        for q in s["queue"]:
            if q["video_id"] == video_id and q["status"] == "failed":
                q.update(status="queued", error=None, job_id=None)
                hit.append(q)
    storage.update("state", _STATE_DEFAULT, fn)
    return bool(hit)


def _next_queued() -> dict | None:
    return next((q for q in state()["queue"] if q["status"] == "queued"), None)


def _set_item(video_id: str, **changes):
    def fn(s):
        for q in s["queue"]:
            if q["video_id"] == video_id and q["status"] in ("queued", "clipping"):
                q.update(changes)
    storage.update("state", _STATE_DEFAULT, fn)


def work_once() -> str | None:
    """Clips the next queued video, if any and if nothing else is running.
    Returns the video id it handled (or None)."""
    item = _next_queued()
    if not item or _clip_one is None or _is_busy():
        return None
    vid = item["video_id"]
    if not any(c.get("channel_id") == item.get("channel_id") for c in sources.channels()):
        _set_item(vid, status="skipped", error="The channel was removed from the approved list",
                  finished_at=storage.now_iso())
        storage.log("clip_skipped", video_id=vid, title=item["title"], reason="channel no longer approved")
        return vid

    _set_item(vid, status="clipping", started_at=storage.now_iso())
    storage.log("clip_started", video_id=vid, title=item["title"])
    try:
        job = _clip_one(item)
    except Exception as e:
        job = {"status": "error", "error": str(e), "id": None, "files": []}
    if job is None:  # someone else started a job first; try again later
        _set_item(vid, status="queued")
        return None
    if job.get("status") == "done":
        n = len(job.get("files") or [])
        _set_item(vid, status="done", job_id=job.get("id"), clips=n, finished_at=storage.now_iso())
        storage.log("clip_done", video_id=vid, title=item["title"], job_id=job.get("id"), clips=n)
    else:
        err = (job.get("error") or "Clipping failed").strip()[-400:]
        _set_item(vid, status="failed", job_id=job.get("id"), error=err, finished_at=storage.now_iso())
        storage.log("clip_failed", video_id=vid, title=item["title"], job_id=job.get("id"), error=err)
    return vid


def _worker_loop():
    while True:
        time.sleep(WORKER_TICK_SECS)
        try:
            work_once()
        except Exception as e:  # never let the loop die
            print(f"[channel finder] queue error: {e}", flush=True)


# ----------------------------------------------------------------- schedule
def _due_ts(now: float, hhmm: str) -> float:
    """The most recent moment (today or yesterday) the daily check was due."""
    h, m = (int(x) for x in hhmm.split(":"))
    t = dt.datetime.fromtimestamp(now).replace(hour=h, minute=m, second=0, microsecond=0)
    if t.timestamp() > now:
        t -= dt.timedelta(days=1)
    return t.timestamp()


def next_check_ts(now: float | None = None) -> float | None:
    cfg = settings.load()
    if not cfg["daily_check_on"]:
        return None
    return _due_ts(now or time.time(), cfg["daily_time"]) + 86400


def schedule_reset(now: float | None = None):
    """Called when the daily time or switch changes, and on first run, so
    changing a setting never triggers an instant 'missed' check."""
    storage.update("state", _STATE_DEFAULT, lambda s: s.update(schedule_base_ts=now or time.time()))


def check_due(now: float | None = None) -> str | None:
    """Returns "scheduled"/"catch-up"/"retry" if a check should run now."""
    now = now or time.time()
    cfg = settings.load()
    if not cfg["daily_check_on"]:
        return None
    st = state()
    if st.get("schedule_base_ts") is None:
        schedule_reset(now)
        return None
    due = _due_ts(now, cfg["daily_time"])
    last = (st.get("last_check") or {})
    last_ts = last.get("at_ts") or 0
    if max(last_ts, st["schedule_base_ts"]) < due:
        return "scheduled" if now - due < 15 * 60 else "catch-up"
    if (last.get("trigger") != "manual" and not last.get("ok") and last_ts >= due
            and now - last_ts > RETRY_FAILED_CHECK_SECS):
        return "retry"
    return None


def _schedule_loop():
    time.sleep(5)  # let the server finish starting
    while True:
        try:
            trigger = check_due()
            if trigger:
                run_check(trigger)
        except Exception as e:
            print(f"[channel finder] schedule error: {e}", flush=True)
        time.sleep(SCHEDULE_TICK_SECS)


def _recover():
    """After a restart nothing can still be clipping or checking."""
    def fn(s):
        s["checking"] = False
        for q in s["queue"]:
            if q["status"] == "clipping":
                q.update(status="failed", error="The app was closed while this video was clipping. "
                                                "Click Retry to clip it again.", finished_at=storage.now_iso())
    storage.update("state", _STATE_DEFAULT, fn)


def start():
    global _started
    if _started:
        return
    _started = True
    _recover()
    threading.Thread(target=_schedule_loop, daemon=True, name="finder-schedule").start()
    threading.Thread(target=_worker_loop, daemon=True, name="finder-queue").start()
