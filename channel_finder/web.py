"""Web routes for the channel finder (all under /api/finder, plus the panel script)."""
from __future__ import annotations

import threading
import time
from pathlib import Path

from flask import Blueprint, jsonify, request, send_from_directory

from . import channels, runner, settings, storage

blueprint = Blueprint("channel_finder", __name__)
_HERE = Path(__file__).parent


@blueprint.get("/channel-finder/panel.js")
def panel_js():
    resp = send_from_directory(_HERE, "panel.js", mimetype="text/javascript")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@blueprint.get("/api/finder")
def overview():
    st = runner.state()
    cfg = settings.load()
    nxt = runner.next_check_ts()
    queue = sorted(st["queue"], key=lambda q: q.get("picked_at") or "", reverse=True)[:60]
    return jsonify({
        "settings": cfg,
        "channels": channels.list_channels(),
        "checking": st["checking"],
        "last_check": st["last_check"],
        "next_check": storage.now_iso(nxt) if nxt else None,
        "picked_today": runner.picked_today(st),
        "queue": queue,
        "busy": runner._is_busy(),
    })


@blueprint.post("/api/finder/settings")
def save_settings():
    data = request.get_json(force=True) or {}
    before = settings.load()
    try:
        cfg = settings.save(data)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    if (cfg["daily_time"], cfg["daily_check_on"]) != (before["daily_time"], before["daily_check_on"]):
        runner.schedule_reset()
    return jsonify(cfg)


@blueprint.post("/api/finder/channels")
def add_channel():
    data = request.get_json(force=True) or {}
    link = (data.get("link") or "").strip()
    if not link:
        return jsonify({"error": "Paste a YouTube channel link, @handle, or channel ID"}), 400
    try:
        ch = channels.add(link, nickname=(data.get("nickname") or "").strip())
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    storage.log("channel_added", channel_id=ch["channel_id"], name=ch["name"], nickname=ch["nickname"])
    return jsonify(ch)


@blueprint.post("/api/finder/channels/<channel_id>")
def edit_channel(channel_id):
    data = request.get_json(force=True) or {}
    try:
        ch = channels.set_prefs(channel_id, nickname=data.get("nickname"),
                                enabled=data.get("enabled") if "enabled" in data else None)
    except KeyError:
        return jsonify({"error": "That channel isn't on the approved list anymore"}), 404
    return jsonify(ch)


@blueprint.post("/api/finder/check")
def check_now():
    if runner.state()["checking"]:
        return jsonify({"error": "A check is already running"}), 409
    threading.Thread(target=runner.run_check, args=("manual",), daemon=True).start()
    time.sleep(0.2)  # so the next poll already shows "checking"
    return jsonify({"ok": True})


@blueprint.post("/api/finder/queue/<video_id>/remove")
def remove(video_id):
    if not runner.remove_item(video_id):
        return jsonify({"error": "Only videos still waiting in the queue can be removed"}), 400
    return jsonify({"ok": True})


@blueprint.post("/api/finder/queue/<video_id>/retry")
def retry(video_id):
    if not runner.retry_item(video_id):
        return jsonify({"error": "Only failed videos can be retried"}), 400
    return jsonify({"ok": True})


@blueprint.get("/api/finder/log")
def log():
    return jsonify({"events": list(reversed(storage.read_log(300)))})
