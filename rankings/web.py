"""
Web endpoints for the Rankings tab. Plugged into webui/server.py as a Flask
blueprint (two lines there), and the tab's UI is rankings/static/tab.js, so
the shared files barely change.

Jobs live in output/rankings/<job id>/ (plan.json = the editable plan,
status.json = progress). One ranking job runs at a time.
"""
from __future__ import annotations

import json
import re
import subprocess
import threading
import time
import traceback
from pathlib import Path

from flask import Blueprint, abort, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from rankings import builder, pipeline

bp = Blueprint("rankings", __name__, static_folder="static", static_url_path="/rankings")

JOBS = pipeline.OUTPUT_ROOT
_VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
_ID_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
_lock = threading.Lock()
_running: dict = {"job": None, "proc": None}
PYTHON = Path(__file__).resolve().parent.parent / "venv" / "bin" / "python"
ROOT = Path(__file__).resolve().parent.parent


def _job_dir(job_id: str) -> Path:
    if not _ID_RE.match(job_id or ""):
        abort(404)
    d = JOBS / job_id
    if not d.is_dir():
        abort(404)
    return d


def _write_status(job_id: str, **changes):
    p = JOBS / job_id / "status.json"
    try:
        st = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"log": []}
    except Exception:
        st = {"log": []}
    st.update(changes, updated=time.time())
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def _get_status(job_id: str) -> dict:
    p = JOBS / job_id / "status.json"
    st = None
    if p.exists():
        try:
            st = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            st = None
    if st is None:
        plan = _read_plan(JOBS / job_id)
        if plan:  # made from the command line - no live status
            return {"state": "rendered" if plan.get("renders") else "picked", "log": []}
        return {"state": "unknown", "log": []}
    if st.get("state") in ("picking", "rendering") and _running["job"] != job_id:
        st.update(state="error", error=st.get("error") or "The app stopped while this was running - try again")
    return st


def _claim(job_id: str) -> bool:
    with _lock:
        if _running["job"]:
            return False
        _running["job"] = job_id
        return True


def _spawn(job_id: str, args: list):
    """Runs the pipeline as its own process (like Generate runs clip.py):
    Whisper/torch run at full speed there, and a crash can't take the app
    down. Progress comes back through status.json."""
    d = JOBS / job_id
    logf = open(d / "run.log", "a", encoding="utf-8")
    proc = subprocess.Popen([str(PYTHON), "-u", "-m", "rankings.pipeline", *args], cwd=str(ROOT),
                            stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
    _running["proc"] = proc
    _write_status(job_id, pid=proc.pid)

    def wait():
        code = proc.wait()
        logf.close()
        if _running.get("cancelled"):  # the child may have written progress after Cancel: Cancel wins
            _write_status(job_id, state="cancelled", stage="Cancelled", error=None)
        elif code != 0 and _get_status(job_id).get("state") in ("picking", "rendering"):
            _write_status(job_id, state="error", error=f"It stopped unexpectedly (see {d.name}/run.log)")
        _running.update(job=None, proc=None, cancelled=False)
    threading.Thread(target=wait, daemon=True).start()


# ------------------------------------------------------------------- jobs
@bp.post("/api/rankings/jobs")
def create_job():
    topic = (request.form.get("topic") or "").strip()
    try:
        n = max(3, min(10, int(request.form.get("n") or 5)))
    except ValueError:
        n = 5
    links = [u.strip() for u in re.split(r"[\s,]+", request.form.get("links") or "") if u.strip()]
    bad = [u for u in links if not re.match(r"^https?://", u)]
    if bad:
        return jsonify(error=f"These don't look like links: {', '.join(bad[:3])}"), 400
    files = [f for f in request.files.getlist("files") if f and f.filename]
    if not topic:
        return jsonify(error="Type a topic first, e.g. \"Top 5 craziest Speed moments\""), 400
    if not links and not files:
        return jsonify(error="Add at least one YouTube link or upload a clip"), 400
    job_id = time.strftime("%Y%m%d-%H%M%S")
    if not _claim(job_id):
        return jsonify(error="Another ranking video is being made right now - wait for it to finish"), 409
    d = JOBS / job_id
    (d / "uploads").mkdir(parents=True, exist_ok=True)
    sources = [{"url": u} for u in links]
    for f in files:
        name = secure_filename(f.filename) or "upload.mp4"
        if Path(name).suffix.lower() not in _VIDEO_EXTS:
            _running["job"] = None
            return jsonify(error=f"{f.filename} isn't a video file"), 400
        p = d / "uploads" / name
        f.save(p)
        sources.append({"file": str(p)})
    (d / "request.json").write_text(json.dumps({"topic": topic, "n": n, "sources": sources}), encoding="utf-8")
    _write_status(job_id, state="picking", stage="Starting...", pct=0, topic=topic, error=None, log=[])
    _spawn(job_id, ["--web-pick", str(d)])
    return jsonify(job_id=job_id)


@bp.get("/api/rankings/channels")
def channels():
    """The ranking channel list (separate from the Sources tab's list)."""
    from rankings import channels as rk
    return jsonify(channels=[{k: c.get(k) for k in ("channel_id", "name", "handle", "url", "notes")}
                             for c in rk.channels()])


@bp.post("/api/rankings/channels")
def add_channel():
    from rankings import channels as rk
    body = request.get_json(silent=True) or {}
    try:
        entry = rk.add(body.get("channel") or "", body.get("notes") or "")
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(channel={k: entry.get(k) for k in ("channel_id", "name", "handle", "url", "notes")})


@bp.delete("/api/rankings/channels/<channel_id>")
def remove_channel(channel_id):
    from rankings import channels as rk
    if not _ID_RE.match(channel_id) or not rk.remove(channel_id):
        return jsonify(error="That channel isn't in the list"), 404
    return jsonify(ok=True)


@bp.post("/api/rankings/auto")
def auto_job():
    """One click: pick a video from a ranking channel, find the moments and
    render all 3 versions with no stops in between."""
    from rankings import channels as rk
    body = request.get_json(silent=True) or {}
    if not rk.channels():
        return jsonify(error="No ranking channels yet - add a compilation channel to the list first"), 400
    try:
        n = max(3, min(10, int(body.get("n") or 5)))
    except (TypeError, ValueError):
        n = 5
    job_id = time.strftime("%Y%m%d-%H%M%S")
    if not _claim(job_id):
        return jsonify(error="Another ranking video is being made right now - wait for it to finish"), 409
    d = JOBS / job_id
    d.mkdir(parents=True, exist_ok=True)
    topic = (body.get("topic") or "").strip()
    (d / "request.json").write_text(json.dumps({"topic": topic, "n": n, "sources": [],
                                                "auto": {"channel_id": body.get("channel_id") or None}}),
                                    encoding="utf-8")
    _write_status(job_id, state="picking", stage="Looking for a video on your channels", pct=0,
                  topic=topic or "(from the video's title)", error=None, log=[])
    _spawn(job_id, ["--web-pick", str(d)])
    return jsonify(job_id=job_id)


@bp.get("/api/rankings/jobs")
def list_jobs():
    out = []
    if JOBS.exists():
        for d in sorted(JOBS.iterdir(), reverse=True):
            if not d.is_dir() or not _ID_RE.match(d.name):
                continue
            st = _get_status(d.name)
            plan = _read_plan(d)
            if not plan and st.get("state") == "unknown":
                continue
            out.append({"id": d.name, "topic": (plan or st).get("topic"), "state": st.get("state"),
                        "videos": sum(len(r["files"]) for r in (plan or {}).get("renders", []))})
    return jsonify(jobs=out[:30], running=_running["job"])


def _read_plan(d: Path) -> dict | None:
    try:
        return pipeline.load_plan(d)
    except Exception:
        return None


def _public_cand(c: dict, plan: dict) -> dict:
    src = plan["sources"][c["source_index"]]
    return {"id": c["id"], "source_index": c["source_index"], "source_title": src.get("title"),
            "source_url": src.get("url"), "start": c["start"], "end": c["end"],
            "label": plan.get("labels", {}).get(c["id"]) or c["label"], "summary": c.get("summary"),
            "score": c.get("score"), "signals": c.get("signals"), "text": (c.get("text") or "")[:300],
            "head_to_head": c.get("head_to_head"), "comment_votes": c.get("comment_votes")}


@bp.get("/api/rankings/jobs/<job_id>")
def get_job(job_id):
    d = _job_dir(job_id)
    st = dict(_get_status(job_id))
    st["log"] = st.get("log", [])[-6:]
    plan = _read_plan(d)
    res = {"id": job_id, "status": st}
    if plan:
        by_id = {c["id"]: c for c in plan["candidates"]}
        chosen = [_public_cand(by_id[i], plan) for i in plan["entries"] if i in by_id]
        n = len(chosen)
        for k, c in enumerate(chosen):
            c["rank"] = n - k
        alts = [_public_cand(c, plan) for c in sorted(plan["candidates"], key=lambda c: -c.get("score", 0))
                if c["id"] not in plan["entries"]]
        last = plan.get("renders", [])[-1]["files"] if plan.get("renders") else []
        for r in last:
            r["desc"] = builder.VERSIONS.get(r["version"], {}).get("desc")
        res["plan"] = {"topic": plan["topic"], "title": plan["title"], "n": n, "captions": plan.get("captions"),
                       "tease": plan.get("tease"), "caption": plan.get("caption"), "hashtags": plan.get("hashtags"),
                       "entries": chosen, "alternates": alts[:20], "videos": last, "model": plan.get("model"),
                       "sends": plan.get("sends", {})}
    return jsonify(res)


@bp.post("/api/rankings/jobs/<job_id>/final_times")
def final_times(job_id):
    """Where each entry will really start and end in the rendered video (long
    clips get their setup trimmed), for the given play order, so the
    previews show exactly what gets rendered."""
    plan = _read_plan(_job_dir(job_id))
    if not plan:
        abort(404)
    ids = (request.get_json(silent=True) or {}).get("entries") or plan["entries"]
    try:
        times = pipeline.final_times(plan, [str(i) for i in ids])
    except Exception as e:
        return jsonify(error=f"Couldn't work out the final timings: {e}"), 500
    return jsonify(times={k: [a, b] for k, (a, b) in times.items()})


@bp.post("/api/rankings/jobs/<job_id>/plan")
def save_plan(job_id):
    d = _job_dir(job_id)
    plan = _read_plan(d)
    if not plan:
        return jsonify(error="This job has no picked moments yet"), 400
    body = request.get_json(silent=True) or {}
    ids = {c["id"] for c in plan["candidates"]}
    entries = body.get("entries")
    if entries is not None:
        if not isinstance(entries, list) or not entries or any(e not in ids for e in entries) \
                or len(set(entries)) != len(entries):
            return jsonify(error="That list of moments isn't valid"), 400
        plan["entries"] = entries
        plan["n"] = len(entries)
    for cid, lab in (body.get("labels") or {}).items():
        if cid in ids and isinstance(lab, str):
            plan.setdefault("labels", {})[cid] = lab.strip()[:40]
    for key, lim in (("title", 80), ("tease", 60), ("caption", 300)):
        if isinstance(body.get(key), str):
            plan[key] = body[key].strip()[:lim] or plan.get(key)
    if isinstance(body.get("captions"), bool):
        plan["captions"] = body["captions"]
    if isinstance(body.get("hashtags"), list):
        plan["hashtags"] = [re.sub(r"[^\w]", "", str(t)) for t in body["hashtags"] if str(t).strip()][:8]
    pipeline.save_plan(plan)
    return jsonify(ok=True)


@bp.post("/api/rankings/jobs/<job_id>/render")
def render_job(job_id):
    d = _job_dir(job_id)
    plan = _read_plan(d)
    if not plan:
        return jsonify(error="Pick moments first"), 400
    versions = "".join(v for v in (request.get_json(silent=True) or {}).get("versions", "ABC") if v in "ABC") or "ABC"
    if not _claim(job_id):
        return jsonify(error="Another ranking video is being made right now - wait for it to finish"), 409
    _write_status(job_id, state="rendering", stage="Rendering...", pct=0, error=None, log=[])
    _spawn(job_id, ["--web-render", str(d), versions])
    return jsonify(ok=True)


@bp.post("/api/rankings/jobs/<job_id>/cancel")
def cancel_job(job_id):
    """Stops finding moments or rendering for this job. A cancelled render
    keeps the picked moments, so it can be rendered again later."""
    import os
    import signal
    _job_dir(job_id)
    proc = _running.get("proc")
    if _running.get("job") != job_id or not proc or proc.poll() is not None:
        return jsonify(error="This ranking video isn't being made right now"), 409
    was = _get_status(job_id).get("state")
    _running["cancelled"] = True
    _write_status(job_id, state="cancelled", stage="Cancelled", error=None,
                  cancelled_from=was)
    try:
        os.killpg(proc.pid, signal.SIGTERM)  # started with start_new_session=True: stops ffmpeg/whisper too
    except (ProcessLookupError, PermissionError):
        proc.terminate()
    return jsonify(ok=True)


# ------------------------------------------------------------------ media
@bp.get("/api/rankings/source/<job_id>/<int:idx>")
def source_video(job_id, idx):
    d = _job_dir(job_id)
    plan = _read_plan(d)
    if not plan or not (0 <= idx < len(plan["sources"])):
        abort(404)
    p = Path(plan["sources"][idx]["file"]).resolve()
    return send_from_directory(p.parent, p.name, conditional=True)


@bp.get("/api/rankings/media/<job_id>/<path:filename>")
def media(job_id, filename):
    d = _job_dir(job_id)
    if "/" in filename or not filename.endswith((".mp4", ".meta.json")):
        abort(404)
    return send_from_directory(d, filename, conditional=True, as_attachment=request.args.get("dl") == "1")


# ------------------------------------------------------------------- send
@bp.post("/api/rankings/jobs/<job_id>/send/<filename>")
def send(job_id, filename):
    import publisher
    d = _job_dir(job_id)
    plan = _read_plan(d)
    video = d / secure_filename(filename)
    if not plan or not video.is_file() or video.suffix != ".mp4":
        return jsonify(error="Video not found"), 404
    meta = {}
    mp = video.with_suffix(".meta.json")
    if mp.exists():
        meta = json.loads(mp.read_text(encoding="utf-8"))

    def mirror(rec):
        p = _read_plan(d) or plan
        p.setdefault("sends", {})[video.name] = {k: rec.get(k) for k in ("state", "message", "post_text", "started", "account")}
        pipeline.save_plan(p)

    import tiktok
    account = ((request.get_json(silent=True) or {}).get("account") or "").strip()
    if account:
        tiktok.remember("rankings", account)
    account = (tiktok.resolve(account) or account) if account else tiktok.account_for("rankings")

    def work():
        publisher.send_to_drafts(video, plan.get("caption") or "", plan.get("hashtags") or [], False,
                                 video_type="ranking", source=job_id, ref=video.name,
                                 meta={"hook_version": meta.get("hook_version"), "topic": plan.get("topic")},
                                 on_update=mirror, account=account)
    mirror({"state": "uploading", "message": "Starting upload..."})
    threading.Thread(target=work, daemon=True).start()
    return jsonify(ok=True)
