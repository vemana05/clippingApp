"""Web endpoints for the 'In this town' tab (/api/town/...). Plugged into webui/server.py as a
blueprint; the tab itself is webui/static/types/town.js.

Jobs live in output/town/jobs/<job id>/: story.json (the lines + storyboard you edit),
status.json (progress), preview.mp4 / video.mp4. One drawing job runs at a time."""
from __future__ import annotations

import subprocess
import json
import threading
import time

from flask import Blueprint, abort, jsonify, request, send_from_directory

from town import core, draft

bp = Blueprint("town", __name__)
_run = {"job": None, "proc": None, "cancelled": False}
_lock = threading.Lock()
_BUSY = ("drafting", "rendering")


def _dir(job_id):
    d = core.job_dir(job_id)
    if d is None:
        abort(404)
    return d


def _status(job_id, d):
    st = core.read_json(d / "status.json", {}) or {}
    if st.get("state") in _BUSY and _run["job"] != job_id:
        st.update(state="error", error=st.get("error") or "The app stopped while this was running. Try again.")
    return st


def _spawn(job_id, cmd):
    with _lock:
        if _run["job"]:
            return False
        _run.update(job=job_id, cancelled=False)
    d = core.job_dir(job_id)
    logf = open(d / "run.log", "a", encoding="utf-8")
    proc = subprocess.Popen([str(core.APP_PY), "-u", "-m", "town.pipeline", cmd, job_id], cwd=str(core.ROOT),
                            stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
    _run["proc"] = proc
    writing = cmd in ("draft", "revise", "revise_preview")
    core.set_status(d, started=time.time(), state="drafting" if writing else "rendering",
                    quality=None if writing else cmd, error=None,
                    stage="Applying your notes..." if cmd.startswith("revise") else None)

    def wait():
        code = proc.wait()
        logf.close()
        if _run["cancelled"]:
            core.set_status(d, state="cancelled", stage="Cancelled")
        elif code != 0 and (core.read_json(d / "status.json", {}) or {}).get("state") in _BUSY:
            core.set_status(d, state="error", error="It stopped unexpectedly (see run.log)")
        _run.update(job=None, proc=None, cancelled=False)
    threading.Thread(target=wait, daemon=True).start()
    return True


@bp.get("/api/town/choices")
def choices():
    return jsonify(core.choices())


@bp.post("/api/town/jobs")
def create():
    b = request.get_json(silent=True) or {}
    idea = (b.get("idea") or "").strip()
    if not idea:
        return jsonify(error="Type your idea first"), 400
    if _run["job"]:
        return jsonify(error="Another town video is being worked on. Wait for it to finish."), 409
    jid, d = core.new_job()
    story = {"idea": idea, "notes": (b.get("notes") or "").strip(), "tone": b.get("tone") or "creepy mystery"}
    if b.get("blank"):
        core.write_json(d / "story.json", draft.blank(**story))
        core.set_status(d, state="story", stage="Write your story, then make a preview")
    else:
        core.write_json(d / "story.json", story)
        _spawn(jid, "draft")
    return jsonify(job_id=jid)


@bp.get("/api/town/jobs")
def jobs():
    out = []
    if core.JOBS.is_dir():
        for d in sorted(core.JOBS.iterdir(), reverse=True)[:60]:
            if not d.is_dir():
                continue
            st = _status(d.name, d)
            story = core.read_json(d / "story.json", {}) or {}
            out.append({"id": d.name, "state": st.get("state", "story"), "title": story.get("title") or story.get("idea", ""),
                        "has_video": (d / "video.mp4").exists(), "has_preview": (d / "preview.mp4").exists(),
                        "sent": (story.get("send") or {}).get("state")})
    return jsonify(jobs=out)


@bp.get("/api/town/jobs/<job_id>")
def get(job_id):
    d = _dir(job_id)
    return jsonify(status=_status(job_id, d), story=core.read_json(d / "story.json", {}),
                   preview=(d / "preview.mp4").exists(), video=(d / "video.mp4").exists())


@bp.post("/api/town/jobs/<job_id>/story")
def save(job_id):
    d = _dir(job_id)
    if _run["job"] == job_id:
        return jsonify(error="Wait until it finishes drawing"), 409
    b = request.get_json(silent=True) or {}
    old = core.read_json(d / "story.json", {}) or {}
    new = draft.tidy({**old, **{k: b[k] for k in ("title", "lines", "cast", "caption") if k in b}})
    new["feedback"] = old.get("feedback", [])
    new["changed_lines"] = []
    core.write_json(d / "story.json", new)
    if (d / "preview.mp4").exists() and core.script_text(new) + json.dumps(new["lines"]) != core.script_text(old) + json.dumps(old.get("lines")):
        core.set_status(d, story_newer=True)       # edited by hand: the preview is now the old version
    return jsonify(ok=True, story=new)


@bp.post("/api/town/jobs/<job_id>/feedback")
def feedback(job_id):
    """Your notes in plain words: the free AI applies them to the story and storyboard (then a new preview)."""
    d = _dir(job_id)
    b = request.get_json(silent=True) or {}
    text = (b.get("text") or "").strip()
    if not text:
        return jsonify(error="Type what you'd like changed"), 400
    if _run["job"]:
        return jsonify(error="Something is still being made. Wait for it to finish."), 409
    story = core.read_json(d / "story.json", {}) or {}
    story.setdefault("feedback", []).append({"text": text, "at": time.time(),
                                             "on": "preview" if (d / "preview.mp4").exists() else "story"})
    core.write_json(d / "story.json", story)
    _spawn(job_id, "revise_preview" if b.get("preview") else "revise")
    return jsonify(ok=True)


@bp.post("/api/town/jobs/<job_id>/listen")
def listen(job_id):
    """The whole script read in the real voice, so you can hear the pacing before anything is drawn."""
    from town import stage
    d = _dir(job_id)
    b = request.get_json(silent=True) or {}
    text = core.script_text({"lines": b.get("lines") or (core.read_json(d / "story.json", {}) or {}).get("lines", [])})
    if not text:
        return jsonify(error="There are no lines to read yet"), 400
    out = d / "listen.mp3"
    stage.make_voice(stage.voice_lines(story), out)
    return jsonify(url=f"/api/town/media/{job_id}/listen.mp3?t={int(time.time())}")


@bp.post("/api/town/jobs/<job_id>/render")
def render(job_id):
    _dir(job_id)
    q = (request.get_json(silent=True) or {}).get("quality", "preview")
    if q not in ("preview", "final"):
        abort(400)
    if not _spawn(job_id, q):
        return jsonify(error="Another town video is being drawn. Wait for it to finish."), 409
    return jsonify(ok=True)


@bp.post("/api/town/jobs/<job_id>/cancel")
def cancel(job_id):
    if _run["job"] == job_id and _run["proc"]:
        import os
        import signal
        _run["cancelled"] = True
        try:
            os.killpg(_run["proc"].pid, signal.SIGTERM)
        except Exception:
            pass
    return jsonify(ok=True)


@bp.get("/api/town/media/<job_id>/<name>")
def media(job_id, name):
    d = _dir(job_id)
    if name not in ("preview.mp4", "video.mp4", "listen.mp3"):
        abort(404)
    return send_from_directory(d, name, conditional=True, as_attachment=request.args.get("dl") == "1")


@bp.post("/api/town/jobs/<job_id>/send")
def send(job_id):
    import publisher
    import tiktok
    d = _dir(job_id)
    video = d / "video.mp4"
    if not video.exists():
        return jsonify(error="Make the full video first"), 404
    story = core.read_json(d / "story.json", {}) or {}
    account = ((request.get_json(silent=True) or {}).get("account") or "").strip()
    if account:
        tiktok.remember("town", account)
    account = (tiktok.resolve(account) or account) if account else tiktok.account_for("town")
    caption = story.get("caption") or story.get("title") or ""
    tags = ["inthistown", "roblox", "robloxstory", "animation", "story"]

    def mirror(rec):
        s = core.read_json(d / "story.json", {}) or {}
        s["send"] = {k: rec.get(k) for k in ("state", "message", "post_text", "started", "account")}
        core.write_json(d / "story.json", s)

    def work():
        publisher.send_to_drafts(video, caption, tags, True, video_type="town", source=job_id, ref="video.mp4",
                                 meta={"title": story.get("title")}, on_update=mirror, account=account)
    mirror({"state": "uploading", "message": "Starting upload..."})
    threading.Thread(target=work, daemon=True).start()
    return jsonify(ok=True)
