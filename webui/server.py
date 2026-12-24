#!/usr/bin/env python3
"""
Local web UI + automation server for clip.py.

- Generate: paste a YouTube URL (must be from an allowlisted channel) or
  upload a file; clip.py runs as a subprocess and its stdout drives a
  progress bar. Each job writes to its own folder: output/<job folder>/.
- Review: every generated clip lands in a review queue (state/review.json)
  with a preview, an editable caption, and Approve / Reject. Approving
  uploads the clip to your TikTok inbox/drafts when TikTok is connected.
- Sources: the allowlist of channels you're allowed to clip (sources.json).
- Automation: a watcher ranks recent uploads from those channels by views
  per hour; a scheduler (OFF by default) clips the top one every N hours.

Usage:
    ./venv/bin/python webui/server.py
    -> open http://127.0.0.1:5050
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

from flask import Flask, jsonify, redirect, request, send_from_directory, abort

PROJECT_DIR = Path(__file__).parent.parent
VENV_PYTHON = PROJECT_DIR / "venv" / "bin" / "python"
CLIP_PY = PROJECT_DIR / "clip.py"
OUTPUT_DIR = PROJECT_DIR / "output"
DOWNLOAD_DIR = PROJECT_DIR / "downloads"
CAMPAIGNS_DIR = PROJECT_DIR / "campaigns"  # uploaded campaign-brief PDFs, one per job

sys.path.insert(0, str(PROJECT_DIR))
import clip  # noqa: E402 - reuses clip.py's Ollama helpers for the caption chatbox
import sources  # noqa: E402
import store  # noqa: E402
import publisher  # noqa: E402
import tiktok  # noqa: E402
import watcher  # noqa: E402
import channel_finder  # noqa: E402 - daily channel check -> clipping queue (channel_finder/)

app = Flask(__name__)
from rankings.web import bp as rankings_bp  # noqa: E402 - Rankings tab (rankings/)
app.register_blueprint(rankings_bp)
from town.web import bp as town_bp  # noqa: E402 - "In this town" videos (town/)
app.register_blueprint(town_bp)
# Horror stories (videotypes/reddit_story/) are served under /stories. Mounted here so
# the Generate screen can make them however the app is started; if that part
# can't load (missing packages), the rest of the app still runs.
STORIES_DIR: Path | None = None
STORIES_ERROR: str | None = None
try:
    from werkzeug.middleware.dispatcher import DispatcherMiddleware  # noqa: E402
    from videotypes.reddit_story.studio import app as _stories_app, output as STORIES_DIR  # noqa: E402
    app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {"/stories": _stories_app})
except Exception as _e:  # noqa: BLE001
    STORIES_ERROR = f"Horror stories couldn't load: {_e}"
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024 * 1024  # 4GB - covers a campaign PDF or an uploaded video file

_VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}

# Live progress for running jobs lives in memory; finished jobs are
# persisted to state/jobs.json so history survives a restart.
jobs: dict = {}
jobs_lock = threading.Lock()
_procs: dict = {}  # job id -> running clip.py process, for Cancel
active_job_id: str | None = None  # only one job runs at a time

NUM_CLIPS = 5
# Whisper size for web-UI jobs. CLIP_WHISPER_MODEL=tiny for quick tests.
WHISPER_MODEL = os.environ.get("CLIP_WHISPER_MODEL", "small")  # small: much better punctuation -> cleaner sentence cuts
# Rough phase weights for the overall progress bar. Transcription dominates
# real runtime, so it gets the biggest share.
DOWNLOAD_RANGE = (0, 15)
TRANSCRIBE_RANGE = (15, 65)
HIGHLIGHT_RANGE = (65, 70)
CLIPS_RANGE = (70, 100)

DOWNLOAD_PCT_RE = re.compile(r"\[download\]\s+([\d.]+)%\s+of")
WHISPER_PCT_RE = re.compile(r"^\s*(\d+)%\|")
CLIP_DONE_RE = re.compile(r"===\s*Clip\s+(\d+)/(\d+)\s+rendered\s*===")
RANKING_LINE_RE = re.compile(r"^\s*#\d+\s+Clip\s+(\d+):\s+(\d+)%")
DONE_RE = re.compile(r"^Done! (\d+) clip")
FILE_LINE_RE = re.compile(r"^\s{2}(\S.*\.mp4)\s*$")
CAPTION_LINE_RE = re.compile(r"^\s{4}caption:\s*(.*)$")

_JOBS_DEFAULT: dict = {"jobs": {}}
_REVIEW_DEFAULT: dict = {"items": []}
_SCHED_DEFAULT: dict = {"enabled": False, "interval_hours": 4.0, "last_run": None, "next_run": None,
                        "last_result": None, "running": False}


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


# ===================================================================== jobs
def _iter_progress_chunks(stream):
    """Yields each chunk of output split on \\r OR \\n, so progress bars
    that overwrite a line in place (yt-dlp, Whisper's tqdm) still produce
    a stream of updates instead of one giant buffered line."""
    buf = ""
    while True:
        char = stream.read(1)
        if char == "":
            if buf:
                yield buf
            break
        if char in ("\r", "\n"):
            if buf:
                yield buf
            buf = ""
        else:
            buf += char


def _scale(pct: float, lo: float, hi: float) -> float:
    return lo + (hi - lo) * max(0.0, min(100.0, pct)) / 100.0


def _persist_job(job: dict):
    keep = {k: v for k, v in job.items() if k not in ("log_tail",)}
    keep["log_tail"] = job.get("log_tail", [])[-30:]
    store.update("jobs", _JOBS_DEFAULT, lambda d: d["jobs"].__setitem__(job["id"], keep))


def _get_job(job_id: str) -> dict | None:
    with jobs_lock:
        if job_id in jobs:
            return jobs[job_id]
    return store.load("jobs", _JOBS_DEFAULT)["jobs"].get(job_id)


def _new_job(origin: str, url: str | None, label: str, video_meta: dict | None = None,
             num_clips: int | None = None) -> dict:
    job_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    job = {
        "id": job_id, "origin": origin, "url": url, "label": label, "video": video_meta or {},
        "status": "running", "progress": 0, "stage": "Queued",
        "files": [], "rankings": [], "captions": [], "campaign": None, "chat": {},
        "warnings": [], "failures": [], "shortfall": None, "summary": None,
        "output_dir": str(OUTPUT_DIR / f"job_{job_id}"),
        "error": None, "log_tail": [], "started_at": time.time(), "created": _now(),
        "num_clips": num_clips or NUM_CLIPS,
    }
    with jobs_lock:
        jobs[job_id] = job
    return job


def _job_dir(job: dict) -> Path:
    return Path(job["output_dir"])


def _handle_status_line(job: dict, payload: dict):
    kind = payload.get("kind")
    if kind == "download_fallback":
        job["warnings"].append({"kind": kind, "text": "High-res download failed - fell back to 360p. "
                                f"Reason: {payload.get('reason', '')}"})
    elif kind == "low_res":
        job["warnings"].append({"kind": kind, "text": payload.get("message") or "Low-resolution source"})
    elif kind == "shortfall":
        job["shortfall"] = payload
        job["warnings"].append({"kind": kind, "text": f"Only {payload.get('found')} of "
                                f"{payload.get('requested')} clips found: {payload.get('reason')}"})
    elif kind == "clip_failed":
        job["failures"].append({"clip": payload.get("clip"), "error": payload.get("error")})
    elif kind == "summary":
        job["summary"] = payload
    elif kind == "output_dir":
        job["output_dir"] = payload.get("path") or job["output_dir"]
    elif kind == "source_not_allowed":
        job["error"] = payload.get("message")


_VIDEO_ID_RE = re.compile(r"(?:v=|youtu\.be/|/shorts/|/live/|/embed/)([\w-]{11})")


def _video_id(url: str | None) -> str | None:
    m = _VIDEO_ID_RE.search(url or "")
    return m.group(1) if m else None


def run_job_blocking(job: dict, local_video: Path | None, campaign_pdf: Path | None) -> dict:
    """Runs clip.py for one job, updating `job` live. Returns the job.
    Any YouTube video it runs on is recorded in the watcher's processed
    list (manual runs too), so the scheduler never clips it again."""
    global active_job_id
    vid = _video_id(job.get("url"))
    if vid:
        watcher.mark_processed(vid, "started", job_id=job["id"], origin=job.get("origin"))
    cmd = [str(VENV_PYTHON), "-u", str(CLIP_PY)]
    cmd += [job["url"]] if job["url"] else ["--local-video", str(local_video)]
    cmd += ["--whisper-model", WHISPER_MODEL, "--vertical", "--num-clips", str(job.get("num_clips") or NUM_CLIPS),
            "--output-dir", job["output_dir"]]
    if campaign_pdf:
        cmd += ["--campaign-pdf", str(campaign_pdf)]
    try:
        proc = subprocess.Popen(cmd, cwd=str(PROJECT_DIR), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1, start_new_session=True)  # own group, so Cancel stops ffmpeg too
        _procs[job["id"]] = proc
    except Exception as e:
        with jobs_lock:
            job.update(status="error", error=f"Couldn't start clip.py: {e}")
            active_job_id = None
        _persist_job(job)
        return job

    stage = "starting"
    completed_clips: set = set()
    collecting_files = False
    files, captions, rankings = [], [], {}

    def set_progress(pct, stage_text):
        with jobs_lock:
            job["progress"] = round(pct, 1)
            job["stage"] = stage_text

    set_progress(1, "Starting...")
    for chunk in _iter_progress_chunks(proc.stdout):
        with jobs_lock:
            job["log_tail"].append(chunk)
            job["log_tail"] = job["log_tail"][-50:]

        if chunk.startswith(clip.STATUS_PREFIX):
            try:
                payload = json.loads(chunk[len(clip.STATUS_PREFIX):])
                with jobs_lock:
                    _handle_status_line(job, payload)
            except json.JSONDecodeError:
                pass
            continue
        if "Downloading video" in chunk:
            stage = "download"
            set_progress(DOWNLOAD_RANGE[0], "Downloading video...")
        elif "Using local video file" in chunk:
            stage = "download"
            set_progress(DOWNLOAD_RANGE[1], "Using your uploaded video...")
        elif m := DOWNLOAD_PCT_RE.search(chunk):
            if stage == "download":
                set_progress(_scale(float(m.group(1)), *DOWNLOAD_RANGE), "Downloading video...")
        elif "Transcribing" in chunk:
            stage = "transcribe"
            set_progress(TRANSCRIBE_RANGE[0], "Transcribing audio...")
        elif m := WHISPER_PCT_RE.match(chunk):
            if stage == "transcribe":
                set_progress(_scale(float(m.group(1)), *TRANSCRIBE_RANGE), "Transcribing audio...")
        elif "Finding top" in chunk:
            stage = "highlights"
            set_progress(HIGHLIGHT_RANGE[0], "Finding the best highlights...")
        elif m := RANKING_LINE_RE.match(chunk):
            rankings[int(m.group(1))] = int(m.group(2))
        elif "Rendering" in chunk and "clip(s)" in chunk:
            stage = "clips"
            set_progress(CLIPS_RANGE[0], "Rendering clips...")
        elif (m := CLIP_DONE_RE.search(chunk)) or re.search(r"===\s*Clip\s+\d+/\d+\s+FAILED", chunk):
            stage = "clips"
            mm = m or re.search(r"Clip\s+(\d+)/(\d+)", chunk)
            completed_clips.add(int(mm.group(1)))
            total = int(mm.group(2))
            set_progress(_scale((len(completed_clips) / total) * 100, *CLIPS_RANGE),
                         f"Rendering clips ({len(completed_clips)}/{total})...")
        elif DONE_RE.match(chunk):
            collecting_files = True
        elif collecting_files and (m := FILE_LINE_RE.match(chunk)):
            files.append(Path(m.group(1)).name)
            captions.append("")
        elif collecting_files and (m := CAPTION_LINE_RE.match(chunk)) and captions:
            captions[-1] = m.group(1)
        elif collecting_files and re.match(r"^\d+ of \d+ clip\(s\) failed", chunk):
            collecting_files = False

    proc.wait()

    campaign = None
    for f in _job_dir(job).glob("*_campaign.json"):
        try:
            campaign = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
        break

    # rankings are keyed by the clip's index in the highlight list; files
    # only contains survivors, so map through the "_final_N" suffix.
    def clip_index(name: str, fallback: int) -> int:
        m = re.search(r"_final_(\d+)\.mp4$", name)
        return int(m.group(1)) if m else fallback

    _procs.pop(job["id"], None)
    with jobs_lock:
        if job.get("cancelled"):
            job["status"] = "cancelled"
            job["stage"] = "Cancelled"
            job["error"] = "Cancelled by you"  # the channel finder shows this and offers Retry
        elif proc.returncode == 0 and files:
            job["status"] = "done"
            job["progress"] = 100
            n_fail = len(job["failures"])
            total = (job.get("summary") or {}).get("total") or (len(files) + n_fail)
            job["stage"] = "Done" if not n_fail else f"Done - {n_fail} of {total} clips failed"
            job["files"] = files
            job["campaign"] = campaign
            job["rankings"] = [rankings.get(clip_index(n, i + 1)) for i, n in enumerate(files)]
            job["captions"] = captions if len(captions) == len(files) else [""] * len(files)
            job["chat"] = {name: [] for name in files}
        else:
            job["status"] = "error"
            if not job.get("error"):
                job["error"] = "".join(job["log_tail"][-15:])
        job["finished"] = _now()
        job["elapsed"] = round(time.time() - job["started_at"], 1)
        if active_job_id == job["id"]:
            active_job_id = None

    if job["status"] == "done":
        _add_to_review(job)
    if vid:
        refused = "not in sources.json" in (job.get("error") or "")
        if refused or job["status"] == "cancelled":  # never actually clipped - don't block it if the channel is added later
            store.update("processed", {"videos": {}}, lambda d: d["videos"].pop(vid, None))
        else:
            watcher.mark_processed(vid, "done" if job["status"] == "done" else "failed", job_id=job["id"],
                                   origin=job.get("origin"), clips=len(job["files"]))
    _persist_job(job)
    return job


def _start_job_thread(job, local_video, campaign_pdf):
    threading.Thread(target=run_job_blocking, args=(job, local_video, campaign_pdf), daemon=True).start()


def _claim_runner(job_id: str) -> bool:
    global active_job_id
    with jobs_lock:
        if active_job_id and jobs.get(active_job_id, {}).get("status") == "running":
            return False
        active_job_id = job_id
        return True


def _busy() -> bool:
    with jobs_lock:
        return bool(active_job_id and jobs.get(active_job_id, {}).get("status") == "running")


def _clear_downloads():
    """Source videos are big and only needed during a job - clear the
    previous one's. Generated clips (output/) are never cleared."""
    if not DOWNLOAD_DIR.exists():
        return
    for f in DOWNLOAD_DIR.iterdir():
        if f.is_file():
            f.unlink(missing_ok=True)


@app.post("/api/generate")
def api_generate():
    if request.content_type and "multipart/form-data" in request.content_type:
        url = (request.form.get("url") or "").strip()
        pdf_file = request.files.get("campaign_pdf")
        video_file = request.files.get("video_file")
        num_raw = request.form.get("num_clips")
    else:
        data = request.get_json(force=True) or {}
        url = (data.get("url") or "").strip()
        pdf_file = None
        video_file = None
        num_raw = data.get("num_clips")
    try:
        num_clips = max(1, min(10, int(num_raw))) if num_raw not in (None, "") else NUM_CLIPS
    except (TypeError, ValueError):
        return jsonify({"error": "Number of clips must be a whole number from 1 to 10"}), 400

    has_video_file = bool(video_file and video_file.filename)
    if not url and not has_video_file:
        return jsonify({"error": "Provide a YouTube url or upload a video file"}), 400
    if url and has_video_file:
        return jsonify({"error": "Provide only one of a YouTube url or an uploaded video file"}), 400
    if pdf_file and pdf_file.filename and not pdf_file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Campaign brief must be a PDF"}), 400
    if has_video_file and Path(video_file.filename).suffix.lower() not in _VIDEO_EXTS:
        return jsonify({"error": f"Video file must be one of: {', '.join(sorted(_VIDEO_EXTS))}"}), 400
    if url and not sources.channels():
        return jsonify({"error": "No source channels yet. Add the channel to the Sources page first - this app "
                                 "only clips channels you have permission to clip."}), 400

    job = _new_job("manual", url or None, url or video_file.filename, num_clips=num_clips)
    if not _claim_runner(job["id"]):
        with jobs_lock:
            jobs.pop(job["id"], None)
        return jsonify({"error": "A job is already running - wait for it to finish first"}), 409

    _clear_downloads()
    campaign_pdf_path = None
    if pdf_file and pdf_file.filename:
        CAMPAIGNS_DIR.mkdir(exist_ok=True)
        campaign_pdf_path = CAMPAIGNS_DIR / f"{job['id']}.pdf"
        pdf_file.save(str(campaign_pdf_path))
    local_video_path = None
    if has_video_file:
        DOWNLOAD_DIR.mkdir(exist_ok=True)
        local_video_path = DOWNLOAD_DIR / f"{job['id']}{Path(video_file.filename).suffix.lower()}"
        video_file.save(str(local_video_path))

    _start_job_thread(job, local_video_path, campaign_pdf_path)
    return jsonify({"job_id": job["id"]})


def _job_public(job: dict) -> dict:
    elapsed = (time.time() - job["started_at"]) if job.get("status") == "running" else (
        job.get("elapsed") or time.time() - job["started_at"])
    return {
        "id": job["id"], "origin": job.get("origin"), "label": job.get("label"), "created": job.get("created"),
        "status": job["status"], "progress": job["progress"], "stage": job["stage"],
        "files": job["files"], "rankings": job.get("rankings", []),
        "captions": job.get("captions", []), "campaign": job.get("campaign"),
        "warnings": job.get("warnings", []), "failures": job.get("failures", []),
        "shortfall": job.get("shortfall"), "summary": job.get("summary"),
        "output_dir": job.get("output_dir"), "error": job["error"], "elapsed": round(elapsed, 1),
        "num_clips": job.get("num_clips") or NUM_CLIPS, "url": job.get("url"),
        "title": (job.get("video") or {}).get("title") or "",
    }


@app.get("/api/status/<job_id>")
def api_status(job_id):
    job = _get_job(job_id)
    if not job:
        return jsonify({"error": "Unknown job"}), 404
    with jobs_lock:
        return jsonify(_job_public(job))


@app.post("/api/jobs/<job_id>/cancel")
def api_cancel(job_id):
    """Stops a running clip job (clip.py and the ffmpeg it started). Clips
    already rendered are not added to Review."""
    import signal
    with jobs_lock:
        job = jobs.get(job_id)
        if not job or job.get("status") != "running":
            return jsonify({"error": "That video isn't being made right now"}), 409
        job["cancelled"] = True
        job["stage"] = "Cancelling..."
    proc = _procs.get(job_id)
    if proc and proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            proc.terminate()
    return jsonify({"ok": True})


@app.get("/api/jobs")
def api_jobs():
    saved = store.load("jobs", _JOBS_DEFAULT)["jobs"]
    with jobs_lock:
        merged = {**saved, **{k: v for k, v in jobs.items()}}
        out = [_job_public(j) for j in merged.values()]
    out.sort(key=lambda j: j.get("created") or "", reverse=True)
    return jsonify({"jobs": out[:50], "busy": _busy(), "active_job_id": active_job_id})


def _job_file_or_404(job_id: str, filename: str) -> Path:
    job = _get_job(job_id)
    if not job or filename not in job.get("files", []):
        abort(404)
    return _job_dir(job) / filename


@app.get("/api/download/<job_id>/<filename>")
def api_download(job_id, filename):
    p = _job_file_or_404(job_id, filename)
    return send_from_directory(p.parent, p.name, as_attachment=True)


@app.get("/api/media/<job_id>/<filename>")
def api_media(job_id, filename):
    """Served inline (not as an attachment) for <video> previews."""
    p = _job_file_or_404(job_id, filename)
    return send_from_directory(p.parent, p.name, as_attachment=False, conditional=True)


# ============================================================ caption chat
def _revise_caption(campaign: dict | None, current_caption: str, history: list, message: str) -> str:
    """Reuses clip.py's own Ollama helpers so the chatbox's tone/hashtag
    rules stay identical to the caption clip.py drafted in the first
    place. Returns the caption UNCHANGED (never raises) if Ollama isn't
    reachable, so a chat request just becomes a no-op rather than an error."""
    if not clip._ensure_ollama_ready():
        return current_caption

    if campaign:
        rules_text = (
            f"Brand/campaign: {campaign.get('brand', '')}\n"
            "Required hashtag(s) - MUST appear verbatim in the caption: "
            f"{', '.join(campaign.get('required_hashtags') or []) or '(none)'}\n"
            f"Tone: {campaign.get('tone') or 'engaging, casual, like a meme/entertainment page'}\n"
            f"Avoid: {', '.join(campaign.get('avoid') or []) or '(nothing specific)'}\n"
        )
    else:
        rules_text = "Tone: short, punchy, engaging TikTok caption.\n"

    convo = "\n".join(f"{h['role']}: {h['text']}" for h in history[-6:])
    prompt = (
        f"{rules_text}\n"
        f'Current caption: "{current_caption}"\n\n'
        f"{'Conversation so far:' + chr(10) + convo + chr(10) + chr(10) if convo else ''}"
        f'The user now says: "{message}"\n\n'
        "Revise the caption to satisfy their request. Keep it under 150 characters. If a required "
        "hashtag is listed above, it MUST still appear verbatim. Reply with ONLY the new caption text, "
        "nothing else - no quotes, no explanation."
    )
    reply = clip._ollama_chat(prompt, timeout=60.0)
    if not reply:
        return current_caption
    caption = reply.strip().strip('"').strip()
    if campaign:
        for tag in campaign.get("required_hashtags") or []:
            if tag and tag.lower() not in caption.lower():
                caption = f"{caption} {tag}"
    return caption or current_caption


def _review_item(item_id: str) -> dict | None:
    return next((i for i in store.load("review", _REVIEW_DEFAULT)["items"] if i["id"] == item_id), None)


def _update_review_item(item_id: str, **changes) -> dict | None:
    found = {}

    def fn(d):
        for it in d["items"]:
            if it["id"] == item_id:
                for k, v in changes.items():
                    if k == "upload":
                        it.setdefault("upload", {}).update(v)
                    else:
                        it[k] = v
                found["item"] = dict(it)
    store.update("review", _REVIEW_DEFAULT, fn)
    return found.get("item")


def _write_caption_file(job_dir: Path, filename: str, caption: str):
    try:
        (job_dir / filename).with_suffix(".txt").write_text(caption, encoding="utf-8")
    except OSError:
        pass


@app.post("/api/caption/<job_id>/<filename>")
def api_revise_caption_route(job_id, filename):
    data = request.get_json(force=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Missing message"}), 400
    job = _get_job(job_id)
    if not job or filename not in job.get("files", []):
        abort(404)
    idx = job["files"].index(filename)
    item_id = f"{job_id}:{filename}"
    item = _review_item(item_id)
    current = (item or {}).get("caption") or (job.get("captions") or [""] * (idx + 1))[idx]
    history = list((item or {}).get("chat") or [])
    try:
        new_caption = _revise_caption(job.get("campaign"), current, history, message)
    except Exception as e:
        return jsonify({"error": f"Caption revision failed: {e}"}), 500
    history += [{"role": "user", "text": message}, {"role": "assistant", "text": new_caption}]
    _update_review_item(item_id, caption=new_caption, chat=history)
    _write_caption_file(_job_dir(job), filename, new_caption)
    return jsonify({"caption": new_caption, "history": history})


# ================================================================== review
def _title_from_clip_meta(job: dict) -> str:
    """Pasted-link jobs have no title up front; clip.py writes it to each
    clip's .meta.json (source_title)."""
    for name in job.get("files") or []:
        try:
            meta = json.loads((Path(job["output_dir"]) / name).with_suffix(".meta.json").read_text(encoding="utf-8"))
            if meta.get("source_title"):
                return meta["source_title"]
        except Exception:
            continue
    return ""


def _add_to_review(job: dict):
    if not (job.get("video") or {}).get("title"):
        title = _title_from_clip_meta(job)
        if title:
            job["video"] = {**(job.get("video") or {}), "title": title}

    def fn(d):
        existing = {i["id"] for i in d["items"]}
        for i, name in enumerate(job["files"]):
            item_id = f"{job['id']}:{name}"
            if item_id in existing:
                continue
            d["items"].append({
                "id": item_id, "job_id": job["id"], "filename": name, "origin": job.get("origin"),
                "source_label": job.get("label"), "source_url": job.get("url"),
                "video_title": (job.get("video") or {}).get("title") or "",
                "caption": (job.get("captions") or [""] * len(job["files"]))[i],
                "ranking": (job.get("rankings") or [None] * len(job["files"]))[i],
                "status": "pending", "created": _now(), "chat": [],
                "upload": {"state": "none"},
            })
    store.update("review", _REVIEW_DEFAULT, fn)


@app.get("/api/review")
def api_review_list():
    items = store.load("review", _REVIEW_DEFAULT)["items"]
    status = request.args.get("status")
    if status:
        items = [i for i in items if i["status"] == status]
    items = sorted(items, key=lambda i: i.get("created") or "", reverse=True)
    counts: dict = {}
    for i in store.load("review", _REVIEW_DEFAULT)["items"]:
        counts[i["status"]] = counts.get(i["status"], 0) + 1
    tt = _tiktok_status()
    for i in items:
        i["post_text"] = publisher.post_text(i.get("caption") or "", i.get("hashtags"))
    return jsonify({"items": items, "counts": counts, "tiktok": tt})


@app.post("/api/review/<path:item_id>/caption")
def api_review_caption(item_id):
    caption = ((request.get_json(force=True) or {}).get("caption") or "").strip()
    item = _update_review_item(item_id, caption=caption, edited=_now())
    if not item:
        abort(404)
    job = _get_job(item["job_id"])
    if job:
        _write_caption_file(_job_dir(job), item["filename"], caption)
    return jsonify(item)


@app.post("/api/review/<path:item_id>/reject")
def api_review_reject(item_id):
    item = _update_review_item(item_id, status="rejected", decided=_now())
    if not item:
        abort(404)
    return jsonify(item)


def _chosen_account(kind: str):
    """The TikTok account picked in the page's "Post to" dropdown (remembered
    for next time), else the one last used for this kind of video."""
    account = ((request.get_json(silent=True) or {}).get("account") or "").strip()
    if account:
        tiktok.remember(kind, account)
        return tiktok.resolve(account) or account
    return tiktok.account_for(kind)


@app.post("/api/review/<path:item_id>/approve")
def api_review_approve(item_id):
    item = _review_item(item_id)
    if not item:
        abort(404)
    item = _update_review_item(item_id, status="approved", decided=_now(), account=_chosen_account("review"))
    started = _maybe_start_upload(item)
    return jsonify({**(_review_item(item_id) or item), "upload_started": started})


@app.post("/api/review/<path:item_id>/upload")
def api_review_upload(item_id):
    """Retry / start a TikTok upload for an already-approved clip."""
    item = _review_item(item_id)
    if not item or item["status"] != "approved":
        return jsonify({"error": "Only approved clips can be uploaded"}), 400
    item = _update_review_item(item_id, account=_chosen_account("review"))
    started = _maybe_start_upload(item, force=True)
    return jsonify({**(_review_item(item_id) or item), "upload_started": started})


_uploads_running: set = set()
_uploads_lock = threading.Lock()


def _maybe_start_upload(item: dict, force: bool = False) -> bool:
    if not tiktok.is_configured() or not tiktok.is_connected(item.get("account")):
        msg = tiktok.status()["message"] if not tiktok.status().get("connected") else \
            "The TikTok account picked for this clip isn't connected any more - pick another and retry"
        _update_review_item(item["id"], upload={"state": "not_connected", "message": msg, "updated": _now()})
        return False
    state = (item.get("upload") or {}).get("state")
    if state in ("uploading", "processing", "in_inbox", "posted") and not force:
        return False
    with _uploads_lock:
        if item["id"] in _uploads_running:
            return False
        _uploads_running.add(item["id"])
    threading.Thread(target=_upload_worker, args=(item["id"],), daemon=True).start()
    return True


UPLOAD_POLL_SECS = 10
UPLOAD_POLL_MAX_SECS = 15 * 60


def _upload_worker(item_id: str, poll_secs: float | None = None, poll_max: float | None = None):
    """Sends one review item to TikTok drafts through publisher.py (daily
    limit, retries, plain-English errors, send log) and mirrors progress
    onto the review card."""
    try:
        item = _review_item(item_id)
        job = _get_job(item["job_id"]) if item else None
        if not item or not job:
            _update_review_item(item_id, upload={"state": "failed", "message": "Clip not found",
                                                 "updated": _now()})
            return
        _update_review_item(item_id, upload={"state": "uploading", "message": "Starting upload...",
                                             "error": None, "updated": _now()})

        def mirror(rec):
            up = {"state": rec.get("state"), "message": rec.get("message"), "error": rec.get("error"),
                  "updated": _now(), "send_id": rec.get("send_id")}
            for k in ("publish_id", "tiktok_status"):
                if rec.get(k):
                    up[k] = rec[k]
            _update_review_item(item_id, upload=up)
        publisher.send_to_drafts(
            _job_dir(job) / item["filename"], caption=item.get("caption") or "",
            hashtags=item.get("hashtags") or [], ai_generated=bool(item.get("ai_generated")),
            video_type=item.get("video_type") or "streamer_clip", source=item.get("source_url"), ref=item_id,
            account=item.get("account"),
            on_update=mirror, poll_secs=UPLOAD_POLL_SECS if poll_secs is None else poll_secs,
            poll_max=UPLOAD_POLL_MAX_SECS if poll_max is None else poll_max)
    except Exception as e:
        _update_review_item(item_id, upload={"state": "failed", "message": f"Upload failed: {e}",
                                             "error": str(e), "updated": _now()})
    finally:
        with _uploads_lock:
            _uploads_running.discard(item_id)


@app.get("/api/tiktok/sends")
def api_tiktok_sends():
    """The send log (newest first) and today's draft quota."""
    return jsonify({"quota": publisher.quota(account=request.args.get("account")), "sends": publisher.sends()[:100]})


# ================================================================= stories
_STORY_KEY_RE = re.compile(r"^[0-9a-f]{32}$")
_STORIES_DEFAULT: dict = {"stories": {}}


def _story_video(key: str) -> Path:
    if not STORIES_DIR or not _STORY_KEY_RE.match(key or ""):
        abort(404)
    p = Path(STORIES_DIR) / key / "story.mp4"
    if not p.is_file():
        abort(404)
    return p


@app.get("/api/stories")
def api_stories():
    """Caption, hashtags and TikTok send state for each horror story, keyed
    by the story's id (the videos themselves come from /stories/recent)."""
    return jsonify({**store.load("stories", _STORIES_DEFAULT), "available": STORIES_DIR is not None,
                    "error": STORIES_ERROR})


@app.post("/api/stories/<key>/caption")
def api_story_caption(key):
    _story_video(key)
    body = request.get_json(force=True) or {}
    caption = (body.get("caption") or "").strip()[:2200]
    tags = publisher.normalize_hashtags(body.get("hashtags") or [])
    store.update("stories", _STORIES_DEFAULT,
                 lambda d: d["stories"].setdefault(key, {}).update(caption=caption, hashtags=tags))
    return jsonify({"caption": caption, "hashtags": tags})


@app.post("/api/stories/<key>/send")
def api_story_send(key):
    """Sends one horror story to a TikTok account's drafts through publisher.py
    (same daily limit, send log and plain-English errors as every video type)."""
    video = _story_video(key)
    body = request.get_json(silent=True) or {}
    account = (body.get("account") or "").strip()
    if account:
        tiktok.remember("stories", account)
        account = tiktok.resolve(account) or account
    else:
        account = tiktok.account_for("stories")
    saved = store.load("stories", _STORIES_DEFAULT)["stories"].get(key, {})
    caption = body.get("caption") if isinstance(body.get("caption"), str) else saved.get("caption", "")
    hashtags = body.get("hashtags") if isinstance(body.get("hashtags"), list) else saved.get("hashtags", [])
    if (saved.get("send") or {}).get("state") in ("uploading", "processing"):
        return jsonify({"error": "This story is already being sent"}), 409

    def mirror(rec):
        send = {k: rec.get(k) for k in ("state", "message", "post_text", "started", "account", "send_id")}
        store.update("stories", _STORIES_DEFAULT, lambda d: d["stories"].setdefault(key, {}).update(send=send))

    def work():
        publisher.send_to_drafts(video, caption or "", hashtags or [], True, video_type="horror_story",
                                 source=key, ref=key, on_update=mirror, account=account)
    mirror({"state": "uploading", "message": "Starting upload..."})
    store.update("stories", _STORIES_DEFAULT,
                 lambda d: d["stories"].setdefault(key, {}).update(caption=caption or "",
                                                                   hashtags=publisher.normalize_hashtags(hashtags)))
    threading.Thread(target=work, daemon=True).start()
    return jsonify({"ok": True})


# ================================================================= sources
@app.get("/api/sources")
def api_sources():
    return jsonify({"channels": sources.channels(), "example": sources.EXAMPLE_ENTRY})


@app.post("/api/sources")
def api_sources_add():
    data = request.get_json(force=True) or {}
    text = (data.get("channel") or "").strip()
    if not text:
        return jsonify({"error": "Enter a channel URL, @handle, or channel ID"}), 400
    try:
        entry = sources.resolve_channel(text)
        entry["notes"] = (data.get("notes") or "").strip()
        sources.add_channel(entry)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(entry)


@app.delete("/api/sources/<channel_id>")
def api_sources_remove(channel_id):
    if not sources.remove_channel(channel_id):
        return jsonify({"error": "Not in the list"}), 404
    return jsonify({"ok": True})


# =============================================================== automation
@app.get("/api/candidates")
def api_candidates():
    return jsonify(store.load("candidates", {"checked_at": None, "candidates": [], "skipped": [], "errors": []}))


@app.post("/api/candidates/refresh")
def api_candidates_refresh():
    try:
        return jsonify(watcher.rank_candidates())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def _sched() -> dict:
    s = store.load("scheduler", _SCHED_DEFAULT)
    for k, v in _SCHED_DEFAULT.items():
        s.setdefault(k, v)
    return s


def _set_next_run(s: dict, from_time: float | None = None):
    base = from_time or time.time()
    s["next_run_ts"] = base + float(s["interval_hours"]) * 3600 if s["enabled"] else None
    s["next_run"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(s["next_run_ts"])) if s["next_run_ts"] else None


@app.get("/api/scheduler")
def api_scheduler_get():
    s = _sched()
    s["busy"] = _busy()
    return jsonify(s)


@app.post("/api/scheduler")
def api_scheduler_set():
    data = request.get_json(force=True) or {}

    def fn(s):
        for k, v in _SCHED_DEFAULT.items():
            s.setdefault(k, v)
        if "interval_hours" in data:
            try:
                hours = float(data["interval_hours"])
            except (TypeError, ValueError):
                hours = s["interval_hours"]
            s["interval_hours"] = max(0.25, min(168.0, hours))
        if "enabled" in data:
            s["enabled"] = bool(data["enabled"])
        _set_next_run(s)
    s = store.update("scheduler", _SCHED_DEFAULT, fn)
    return jsonify(s)


_sched_run_lock = threading.Lock()


def run_scheduled_once(trigger: str = "schedule") -> dict:
    """Takes the top candidate from the watcher, clips it, and the clips
    land in the review queue. Returns a result dict (also saved as the
    scheduler's last_result)."""
    if not _sched_run_lock.acquire(blocking=False):
        return {"ok": False, "message": "An automated run is already in progress"}
    result: dict = {"ok": False, "message": "Automated run didn't finish"}
    try:
        store.update("scheduler", _SCHED_DEFAULT, lambda s: s.update(running=True))
        result = _run_scheduled_inner(trigger)
    except Exception as e:
        result = {"ok": False, "message": f"Automated run failed: {e}"}
    finally:
        result["trigger"] = trigger
        result["at"] = _now()
        store.update("scheduler", _SCHED_DEFAULT,
                     lambda s: s.update(running=False, last_run=_now(), last_result=result))
        _sched_run_lock.release()
    return result


def _run_scheduled_inner(trigger: str) -> dict:
    if _busy():
        return {"ok": False, "message": "Skipped - another job is running; will retry shortly"}
    if not sources.channels():
        return {"ok": False, "message": "No source channels - add some on the Sources page"}
    cand = watcher.top_candidate()
    if not cand:
        return {"ok": True, "message": "No new videos to clip from your sources"}
    job = _new_job(trigger, cand["url"], f"{cand['channel_name']}: {cand['title']}", cand)
    if not _claim_runner(job["id"]):
        with jobs_lock:
            jobs.pop(job["id"], None)
        return {"ok": False, "message": "Skipped - another job is running; will retry shortly"}
    watcher.mark_processed(cand["video_id"], "started", job_id=job["id"], title=cand["title"])
    _clear_downloads()
    run_job_blocking(job, None, None)
    if job["status"] == "done":
        n_fail = len(job.get("failures") or [])
        return {"ok": True, "job_id": job["id"],
                "message": f"Clipped \"{cand['title']}\" - {len(job['files'])} clip(s) added to Review"
                           + (f" ({n_fail} failed)" if n_fail else "")}
    return {"ok": False, "job_id": job["id"],
            "message": f"Clipping \"{cand['title']}\" failed: {(job.get('error') or '')[-300:]}"}


@app.post("/api/scheduler/run-now")
def api_scheduler_run_now():
    if _busy() or _sched_run_lock.locked():
        return jsonify({"error": "A job is already running - wait for it to finish first"}), 409
    threading.Thread(target=run_scheduled_once, args=("run_now",), daemon=True).start()
    return jsonify({"ok": True, "message": "Started - the newest clips will appear in Review"})


SCHED_TICK_SECS = 30


def _scheduler_loop():
    while True:
        time.sleep(SCHED_TICK_SECS)
        try:
            s = _sched()
            if not s["enabled"]:
                continue
            if not s.get("next_run_ts"):
                store.update("scheduler", _SCHED_DEFAULT, lambda d: _set_next_run(d))
                continue
            if time.time() < s["next_run_ts"] or _busy() or _sched_run_lock.locked():
                continue  # not due yet, or a job is running (stays due -> retried next tick)
            # schedule the following run first, so a long clip job can't stack runs
            store.update("scheduler", _SCHED_DEFAULT, lambda d: _set_next_run(d))
            run_scheduled_once("schedule")
        except Exception as e:  # never let the loop die
            print(f"[scheduler] error: {e}", flush=True)


# =========================================================== channel finder
def _finder_clip(video: dict) -> dict | None:
    """Clips one video picked by the channel finder through the normal
    pipeline (same as the Generate tab). Returns the finished job, or None
    if another job is running (the finder then tries again later)."""
    job = _new_job("channel_finder", video["url"], f"{video.get('nickname') or video.get('channel_name')}: "
                   f"{video['title']}", video)
    if not _claim_runner(job["id"]):
        with jobs_lock:
            jobs.pop(job["id"], None)
        return None
    _clear_downloads()
    return run_job_blocking(job, None, None)


app.register_blueprint(channel_finder.blueprint)
channel_finder.configure(clip_one=_finder_clip, is_busy=lambda: _busy() or _sched_run_lock.locked())


# ================================================================== tiktok
def _tiktok_status() -> dict:
    """tiktok.status() plus each account's draft quota and the account each
    page's "Post to" dropdown should start on."""
    st = tiktok.status()
    for a in st.get("accounts", []):
        if a["connected"]:
            a["quota"] = publisher.quota(account=a["id"])
    if st.get("connected"):
        st["quota"] = publisher.quota()
    st["for_kind"] = {k: tiktok.account_for(k) for k in ("review", "rankings", "stories", "town")}
    return st


@app.get("/api/tiktok/status")
def api_tiktok_status():
    return jsonify(_tiktok_status())


@app.get("/tiktok/connect")
def tiktok_connect():
    try:
        return redirect(tiktok.build_auth_url())
    except tiktok.TikTokError as e:
        return redirect("/?tiktok_error=" + _q(str(e)) + "#review")


@app.get("/tiktok/callback/")
@app.get("/tiktok/callback")
def tiktok_callback():
    if request.args.get("error"):
        return redirect("/?tiktok_error=" + _q(request.args.get("error_description") or request.args["error"])
                        + "#review")
    try:
        tiktok.exchange_code(request.args.get("code", ""), request.args.get("state", ""))
    except Exception as e:
        return redirect("/?tiktok_error=" + _q(str(e)) + "#review")
    return redirect("/?tiktok_connected=1#review")


@app.post("/api/tiktok/disconnect")
def api_tiktok_disconnect():
    tiktok.disconnect((request.get_json(silent=True) or {}).get("account"))
    return jsonify(_tiktok_status())


def _q(s: str) -> str:
    import urllib.parse
    return urllib.parse.quote(s[:300])


# =================================================================== pages
@app.get("/")
def index():
    return send_from_directory(Path(__file__).parent, "index.html")


@app.get("/classic")
def classic():
    """The old one-page layout, kept for a while in case something is missing."""
    return send_from_directory(Path(__file__).parent, "classic.html")


def _recover_interrupted_jobs():
    """Jobs that were 'running' when the server last stopped can't still be
    running - mark them so the UI doesn't spin forever."""
    def fn(d):
        for j in d["jobs"].values():
            if j.get("status") == "running":
                j["status"] = "error"
                j["error"] = "Server stopped while this job was running"
    store.update("jobs", _JOBS_DEFAULT, fn)
    store.update("scheduler", _SCHED_DEFAULT, lambda s: s.update(running=False))


def start_background():
    _recover_interrupted_jobs()
    threading.Thread(target=_scheduler_loop, daemon=True).start()
    channel_finder.start()


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(exist_ok=True)
    start_background()
    app.run(host="127.0.0.1", port=5050, debug=False, threaded=True)
