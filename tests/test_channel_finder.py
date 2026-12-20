"""
Channel finder tests with FAKE YouTube data (no internet, no real clipping).
Covers: filters (Shorts, too short/long, old, already done, live), scoring
(views vs. the channel's usual, recency, Most Replayed heatmap), the daily
pick limit, the one-at-a-time clipping queue, the daily schedule with
catch-up after the computer was off, and the web routes.

Run:  ./venv/bin/python tests/test_channel_finder.py
Uses temporary folders, so it never touches your real channels or state.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "webui"))

import sources  # noqa: E402
import store  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="finder-test-"))
store.STATE_DIR = TMP / "state"
sources.SOURCES_PATH = TMP / "sources.json"

from channel_finder import channels, finder, runner, settings, storage  # noqa: E402

storage.DATA_DIR = TMP / "finder"

import watcher  # noqa: E402

NOW = time.time()
H = 3600
CH_A = {"name": "Streamer A", "url": "https://www.youtube.com/@a", "channel_id": "UCaaaaaaaaaaaaaaaaaaaaaa", "handle": "@a"}
CH_B = {"name": "Streamer B", "url": "https://www.youtube.com/@b", "channel_id": "UCbbbbbbbbbbbbbbbbbbbbbb", "handle": "@b"}
sources.save({"channels": [CH_A, CH_B]})


def vid(vid_id, ch, age_h, views, minutes, **kw):
    return {"video_id": vid_id, "title": f"Video {vid_id}", "url": f"https://www.youtube.com/watch?v={vid_id}",
            "views": views, "timestamp": NOW - age_h * H, "duration": int(minutes * 60), "live_status": None,
            "channel_id": ch["channel_id"], "channel_name": ch["name"], **kw}


OLDER_A = [vid(f"oldA{i}", CH_A, 24 * (5 + i), 100_000, 20) for i in range(6)]   # usual views = 100k
OLDER_B = [vid(f"oldB{i}", CH_B, 24 * (5 + i), 10_000, 20) for i in range(6)]    # usual views = 10k
NEW_A = [
    vid("hotA00000", CH_A, 20, 300_000, 25),          # 3x usual, recent -> top pick
    vid("meh000000", CH_A, 30, 40_000, 30),           # below usual
    vid("shortsAAA", CH_A, 5, 900_000, 0.8),          # a Short
    vid("tooShort0", CH_A, 10, 500_000, 6),           # under 8 minutes
    vid("tooLong00", CH_A, 10, 500_000, 4 * 60),      # 4 hours
    vid("liveNow00", CH_A, 1, 5_000, 30, live_status="is_live"),
    vid("doneBefor", CH_A, 12, 200_000, 20),          # already processed
]
NEW_B = [vid("goodB0000", CH_B, 40, 25_000, 15), vid("staleB000", CH_B, 24 * 3 + 12, 90_000, 15)]
LISTS = {CH_A["channel_id"]: NEW_A + OLDER_A, CH_B["channel_id"]: NEW_B + OLDER_B}
HEATMAP_SPIKY = [{"start_time": i * 10, "end_time": i * 10 + 10, "value": 0.3} for i in range(100)]
HEATMAP_SPIKY[60]["value"] = 1.0
HEATMAP_SPIKY[0]["value"] = 1.0


def fake_lister(ch):
    if ch["channel_id"] == "broken":
        raise RuntimeError("HTTP Error 404")
    return [dict(v) for v in LISTS[ch["channel_id"]]]


def fake_details(url):
    v = next(x for lst in LISTS.values() for x in lst if x["url"] == url)
    return {"views": v["views"], "timestamp": v["timestamp"], "duration": v["duration"],
            "live_status": v["live_status"], "heatmap": HEATMAP_SPIKY if v["video_id"] == "goodB0000" else None}


finder.list_uploads = fake_lister
finder.fetch_details = fake_details
_orig_check = finder.check_channels
finder.check_channels = lambda chs, cfg, already, now=None: _orig_check(chs, cfg, already, now=now or NOW,
                                                                        lister=fake_lister, detailer=fake_details)
watcher.mark_processed("doneBefor", "done")

passed = 0


def ok(cond, what):
    global passed
    if not cond:
        raise AssertionError(what)
    passed += 1
    print(f"  ok  {what}")


# ----------------------------------------------------------------- scoring
print("Scoring")
s_hot, r_hot = finder.score(NEW_A[0], 100_000, 3, NOW)
s_meh, _ = finder.score(NEW_A[1], 100_000, 3, NOW)
ok(s_hot > s_meh, f"a video doing better than usual scores higher ({s_hot}) than one below usual ({s_meh})")
ok(any("7.2x" in r for r in r_hot), "reason explains the views comparison: " + r_hot[0])
with_heat, r_heat = finder.score({**NEW_B[0], "heatmap": HEATMAP_SPIKY}, 10_000, 3, NOW)
no_heat, _ = finder.score(NEW_B[0], 10_000, 3, NOW)
ok(with_heat - no_heat >= 25, f"a spiky Most Replayed graph adds points ({no_heat} -> {with_heat})")
ok(any("10:00" in r for r in r_heat), "reason says where the most-rewatched moment is: " + r_heat[-1])
ok(finder.usual_views(OLDER_A + NEW_A, 3, NOW) == 100_000, "usual views = median of the channel's older videos")

# ------------------------------------------------------------------- check
print("Check + picking")
ok(settings.DEFAULTS["lookback_days"] == 5, "default look-back window is 5 days")
settings.save({"lookback_days": 3})  # the fake videos below are dated for a 3-day window
r = runner.run_check("manual")
by_id = {f["video_id"]: f for f in r["found"]}
ok(r["ok"] and not r["errors"], "check succeeds")
ok(by_id["shortsAAA"]["result"] == "skipped" and "Short" in by_id["shortsAAA"]["reason"], "Shorts skipped")
ok("too short" in by_id["tooShort0"]["reason"], "under 8 minutes skipped")
ok("too long" in by_id["tooLong00"]["reason"], "4-hour video skipped")
ok("live" in by_id["liveNow00"]["reason"], "live stream skipped")
ok("already" in by_id["doneBefor"]["reason"], "already-processed video skipped")
ok("more than 3 days" in by_id["staleB000"]["reason"], "3.5-day-old video skipped (exact date checked)")
ok(not any(f["video_id"].startswith("old") for f in r["found"]), "older videos aren't listed as found")
ok([p["video_id"] for p in r["picked"]] == ["goodB0000", "hotA00000"], f"top 2 picked (the one with a Most Replayed spike first): {[p['video_id'] for p in r['picked']]}")
ok(by_id["meh000000"]["result"] == "not picked" and "ranked #3" in by_id["meh000000"]["reason"], "third one not picked, with reason")
ok(runner.picked_today() == 2, "2 picked today")
r2 = runner.run_check("manual")
ok(r2["picked"] == [] and r2["room_before"] == 0, "a second check the same day picks nothing (daily limit)")
ok("limit" in {f["video_id"]: f for f in r2["found"]}["meh000000"]["reason"], "and says the daily limit is used up")

channels.set_prefs(CH_B["channel_id"], enabled=False, nickname="Bee")
ok([c["enabled"] for c in channels.list_channels()] == [True, False], "channel switch off is saved")
ok(channels.list_channels()[1]["nickname"] == "Bee", "nickname is saved")

# ------------------------------------------------------------------- queue
print("Queue")
calls, busy = [], [False]


def fake_clip(item):
    calls.append(item["video_id"])
    if item["video_id"] == "goodB0000":
        return {"id": "job2", "status": "error", "error": "Whisper crashed", "files": []}
    return {"id": "job1", "status": "done", "files": ["a.mp4", "b.mp4", "c.mp4"]}


runner.configure(clip_one=fake_clip, is_busy=lambda: busy[0])
busy[0] = True
ok(runner.work_once() is None and calls == [], "nothing is clipped while another job is running")
busy[0] = False
runner.work_once()
q = {i["video_id"]: i for i in runner.state()["queue"]}
ok(calls == ["goodB0000"] and q["goodB0000"]["status"] == "failed" and "Whisper" in q["goodB0000"]["error"],
   "first pick sent to clipping on its own; a failed clip job is shown as failed")
ok(q["hotA00000"]["status"] == "queued", "second pick still waiting its turn")
runner.work_once()
q = {i["video_id"]: i for i in runner.state()["queue"]}
ok(calls == ["goodB0000", "hotA00000"] and q["hotA00000"]["status"] == "done" and q["hotA00000"]["clips"] == 3,
   "second pick clipped next, 3 clips recorded")
ok(runner.retry_item("goodB0000") and q["goodB0000"]["status"] == "failed", "Retry is allowed on the failed one")
runner.configure(clip_one=lambda item: None, is_busy=lambda: False)
runner.work_once()
q = {i["video_id"]: i for i in runner.state()["queue"]}
ok(q["goodB0000"]["status"] == "queued", "if the runner is taken at the last second, it stays queued")
ok(runner.remove_item("goodB0000") and runner.picked_today() == 1, "Remove frees up a slot for today")
events = [e["event"] for e in storage.read_log()]
ok(events.count("check") == 2 and "clip_done" in events and "clip_failed" in events, f"log has checks and clips: {events}")

# ---------------------------------------------------------------- schedule
print("Daily schedule")
settings.save({"daily_time": "09:00", "daily_check_on": True})
nine = dt.datetime.fromtimestamp(NOW).replace(hour=9, minute=0, second=0, microsecond=0).timestamp()
storage.update("state", {}, lambda s: s.update(schedule_base_ts=None, last_check=None))
ok(runner.check_due(nine + 60) is None, "very first start never fires a surprise check")
base = nine - 2 * 86400  # app first opened two days ago
storage.update("state", {}, lambda s: s.update(schedule_base_ts=base, last_check={"at_ts": nine - 86400 + 30, "ok": True}))
ok(runner.check_due(nine - 600) is None, "8:50 - yesterday's check already ran, nothing due")
ok(runner.check_due(nine + 60) == "scheduled", "9:01 - the daily check is due")
ok(runner.check_due(nine + 5 * H) == "catch-up", "14:00 after the computer was off at 9 - catch-up check runs")
storage.update("state", {}, lambda s: s.update(last_check={"at_ts": nine + 120, "ok": False, "trigger": "scheduled"}))
ok(runner.check_due(nine + 1000) is None and runner.check_due(nine + 2 * H) == "retry", "a failed check is retried an hour later")
settings.save({"daily_check_on": False})
ok(runner.check_due(nine + 60) is None, "nothing runs when the daily check is off")
ok(runner.next_check_ts() is None, "no next check shown when off")

# ------------------------------------------------------------------ web UI
print("Web routes")
import server  # noqa: E402

c = server.app.test_client()
d = c.get("/api/finder").get_json()
ok(len(d["channels"]) == 2 and d["picked_today"] == 1 and d["last_check"] is not None, "GET /api/finder")
ok(c.get("/channel-finder/panel.js").status_code == 200, "panel script is served")
ok(c.post("/api/finder/settings", json={"daily_time": "25:99"}).status_code == 400, "bad time rejected")
ok(c.post("/api/finder/settings", json={"videos_per_day": 50}).get_json()["videos_per_day"] == 10, "videos per day capped at 10")
ok(c.post(f"/api/finder/channels/{CH_B['channel_id']}", json={"enabled": True}).get_json()["enabled"], "switch a channel on")
ok(c.post("/api/finder/channels/UCnope", json={"enabled": True}).status_code == 404, "unknown channel -> 404")
sources.resolve_channel = lambda link: {**CH_A, "channel_id": "UCcccccccccccccccccccccc", "name": "Streamer C",
                                        "added": "now", "notes": ""}
ok(c.post("/api/finder/channels", json={"link": "@c", "nickname": "Cee"}).get_json()["nickname"] == "Cee", "add a channel")
ok(any(x["channel_id"] == "UCcccccccccccccccccccccc" for x in sources.channels()), "...and it's on the approved Sources list")
ok(c.post("/api/finder/queue/nope/remove").status_code == 400, "removing a non-queued video is refused")
ok(json.loads(c.get("/api/finder/log").data)["events"][0]["event"] == "channel_added", "log route")

# the real server hookup: _finder_clip runs one job through the normal pipeline
ran = []
server.run_job_blocking = lambda job, lv, pdf: (ran.append(job), job.update(status="done", files=["x.mp4"]))[1] or job
job = server._finder_clip({"url": "https://www.youtube.com/watch?v=hotA00000", "title": "Video hot",
                           "nickname": "A", "video_id": "hotA00000"})
ok(ran and job["origin"] == "channel_finder" and job["label"] == "A: Video hot", "server clips via the normal job runner")
with server.jobs_lock:
    server.active_job_id = "other"
    server.jobs["other"] = {"status": "running"}
ok(server._finder_clip({"url": "u", "title": "t", "video_id": "x"}) is None, "server refuses while another job runs")

print(f"\nAll {passed} checks passed.")
