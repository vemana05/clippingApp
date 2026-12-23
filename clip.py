#!/usr/bin/env python3
"""
Download a YouTube video, transcribe it, auto-detect short (30-45s) highlight
clips, and burn in plain TikTok-style word-by-word captions.

Usage:
    ./venv/bin/python clip.py "https://youtube.com/watch?v=..." \
        --min-duration 30 --max-duration 45 --whisper-model small --vertical

Pipeline:
    1. Download video with yt-dlp (optionally its top comments too)
    2. Transcribe with Whisper (word-level timestamps)
    3. Score transcript windows for "highlight-worthiness" (audio energy,
       transcript keywords, an optional local-LLM funniness read, and
       optional comment-timestamp mentions) and pick the best, most
       concentrated one(s), each sized to fit its own engaging moment
    4. Cut that window out of the video with ffmpeg (optional face-tracking
       vertical crop) with a short attention-grabbing "hook" teaser first
    5. Render plain rolling word-by-word subtitles as PNG frames with
       Pillow and composite them onto the clip
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# ffmpeg setup: use the binary bundled by imageio-ffmpeg so this works with
# no system-wide install (no Homebrew/sudo required). imageio-ffmpeg's binary
# isn't literally named "ffmpeg" (e.g. "ffmpeg-macos-aarch64-v7.1"), but
# Whisper's internal audio loader hardcodes the command name "ffmpeg" - so we
# symlink it into a local bin dir and put that on PATH.
# ---------------------------------------------------------------------------
WORK_DIR = Path(__file__).parent
DOWNLOAD_DIR = WORK_DIR / "downloads"
OUTPUT_DIR = WORK_DIR / "output"

_bin_dir = WORK_DIR / ".bin"
_bin_dir.mkdir(exist_ok=True)
FFMPEG_BIN = str(_bin_dir / "ffmpeg")
if not os.path.exists(FFMPEG_BIN):
    os.symlink(imageio_ffmpeg.get_ffmpeg_exe(), FFMPEG_BIN)
os.environ["PATH"] = str(_bin_dir) + os.pathsep + os.environ.get("PATH", "")

# Local, free LLM for scoring transcript content (funniest/weirdest moments -
# see llm_funniness_scores below): a small model served by Ollama's CLI
# binary (bundled in .ollama/, no system-wide install / no account needed).
OLLAMA_BIN = str(WORK_DIR / ".ollama" / "ollama")
OLLAMA_MODELS_DIR = str(WORK_DIR / ".ollama" / "models")
OLLAMA_HOST = "http://127.0.0.1:11434"
OLLAMA_MODEL = "llama3.2:3b"
# Hooks get a bigger model: judging whether a line makes sense out of
# context and actually pulls you in is a language-taste call the 3B model
# measurably gets wrong (it passed "For the new drop." as a hook and wrote
# text hooks about things that never happened). These calls are short, so
# the slower model costs only a few seconds per clip. Used only if it's
# already pulled (`ollama pull gemma3:12b`, ~8GB) - otherwise falls back.
HOOK_MODEL = "gemma3:12b"

EXCITEMENT_WORDS = {
    "crazy", "insane", "amazing", "incredible", "unbelievable", "wow",
    "wild", "huge", "massive", "best", "worst", "never", "literally",
    "secret", "shocking", "seriously", "no way", "what the", "oh my god",
    "omg", "actually", "honestly", "ridiculous", "genius", "brutal",
    "terrifying", "hilarious", "insanely", "perfect", "epic",
}

# Caption rendering: plain, standard-size text - no emoji, no per-word
# color/caps/punctuation flourishes.
STATUS_PREFIX = "@@STATUS@@ "


def emit_status(kind: str, **data):
    """Prints one machine-readable status line (alongside the normal human
    log) that webui/server.py parses into warnings / partial-failure info.
    Format: '@@STATUS@@ {"kind": ..., ...}' on its own line."""
    print(STATUS_PREFIX + json.dumps({"kind": kind, **data}), flush=True)


def loud_warning(message: str):
    """A warning that's hard to miss in a scrolling terminal log."""
    bar = "!" * 78
    print(f"\n{bar}\n!! WARNING: {message}\n{bar}\n", flush=True)


LOW_RES_THRESHOLD = 720  # below this source height, face-tracking crops look terrible (5x upscale) - use blur

TEXT_FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
_FONT_CACHE: dict = {}


def _get_text_font(size: int):
    key = ("text", size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(TEXT_FONT_PATH, size)
    return _FONT_CACHE[key]


# ---------------------------------------------------------------------------
# 1. Download
# ---------------------------------------------------------------------------
# High-res path (diagnosed 2026-11-30 with `yt-dlp -v`, see BUILD_NOTES.md):
# YouTube's "n" signature challenge has to be solved by running yt-dlp's
# solver script in a JS runtime (the bundled Deno in .bin/, found via the
# PATH set above). yt-dlp 2026.08.19's solver broke against YouTube's
# current player ("a.addOnDisposeCallback is not a function"), so every
# high-res format was dropped and only 360p format 18 survived. Fixed by
# upgrading yt-dlp (+ the yt-dlp-ejs solver package). Separately, forcing
# the "mweb" client now only yields 360p (YouTube's SABR-only streaming
# experiment strips its https formats), while yt-dlp's DEFAULT client
# selection returns real 1080p - so the high-res attempt uses defaults.
# The getpot-wpc plugin still supplies a Chrome-minted PO token whenever a
# client needs one (a Chrome window may briefly open - leave it be).
_HIGH_RES_ARGS: dict = {}
_RELIABLE_ARGS = {"youtube": {"player_client": ["android", "web"]}}


def _try_download(url: str, extractor_args: dict, max_height: int, remote_components=None,
                   get_comments: bool = False, check_info=None):
    import yt_dlp

    outtmpl = str(DOWNLOAD_DIR / "%(id)s.%(ext)s")
    ydl_opts = {
        # H.264 first: OpenCV decodes it several times faster than AV1/VP9
        # for the face-tracking pass, at the same resolution.
        "format": (
            f"bestvideo[height<={max_height}][vcodec^=avc1]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={max_height}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={max_height}]+bestaudio/best[height<={max_height}]/best"
        ),
        "merge_output_format": "mp4",
        "outtmpl": outtmpl,
        "ffmpeg_location": os.path.dirname(FFMPEG_BIN),
        "quiet": False,
        "noplaylist": True,
        "extractor_args": extractor_args,
    }
    if remote_components:
        ydl_opts["remote_components"] = remote_components
    if get_comments:
        # Top-level comments only, sorted by likes, capped so this doesn't
        # turn into an unbounded fetch on a video with tens of thousands of
        # comments - a few hundred of the most-liked ones is plenty of
        # signal for "which moments did viewers actually react to".
        ydl_opts["getcomments"] = True
        merged_args = dict(extractor_args)
        merged_args["youtube"] = {
            **merged_args.get("youtube", {}),
            "max_comments": ["200"],   # yt-dlp wants each value as its own list item, not one comma string
            "comment_sort": ["top"],
        }
        ydl_opts["extractor_args"] = merged_args
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore[arg-type]
        # Metadata first, so the allowlist check runs BEFORE any video bytes
        # are fetched; then download from that same extraction.
        info = ydl.extract_info(url, download=False)
        if check_info is not None:
            check_info(info)
        info = ydl.process_ie_result(info, download=True)
        path = Path(ydl.prepare_filename(info))
        if not path.exists():
            path = path.with_suffix(".mp4")
        save_info_cache(path, info)
        return path, info


_INFO_KEYS = ("id", "title", "duration", "heatmap", "channel", "channel_id", "uploader", "description",
              "view_count", "chapters", "comments", "webpage_url", "upload_date")


def save_info_cache(video_path: Path, info: dict):
    """Keeps the bits of the YouTube metadata the pipeline uses (title,
    heatmap, chapters, comments...) next to the download, so a re-run on the
    same file - or a --local-video run of a file that came from YouTube -
    still has the audience signals."""
    try:
        slim = {k: info.get(k) for k in _INFO_KEYS if info.get(k) is not None}
        video_path.with_suffix(".info.json").write_text(json.dumps(slim), encoding="utf-8")
    except Exception as e:
        print(f"(couldn't cache video info: {e})")


def download_video(url: str, max_height: int = 1080, get_comments: bool = False, check_info=None):
    """Returns (video_path, info_dict). info_dict includes duration, and,
    when YouTube has generated one for this video, the public 'most replayed'
    audience-engagement heatmap and/or (if get_comments) the video's top
    comments. Tries for max_height first (see _HIGH_RES_ARGS); if that's
    unavailable for any reason, falls back to the 360p route - LOUDLY, since
    a 360p source makes every vertical clip a blurry 5x upscale.
    check_info(info) runs on the metadata before downloading (allowlist)."""
    from yt_dlp.utils import DownloadError

    DOWNLOAD_DIR.mkdir(exist_ok=True)

    if max_height > 360:
        try:
            print(f"Downloading up to {max_height}p (a Chrome window may briefly open for a PO token - "
                  "leave it be)...")
            return _try_download(url, _HIGH_RES_ARGS, max_height, remote_components=["ejs:github"],
                                  get_comments=get_comments, check_info=check_info)
        except DownloadError as e:
            reason = str(e).replace("\n", " ")[:300]
            loud_warning(f"High-res download failed - falling back to 360p. Clips will be low quality.\n"
                         f"!! Reason: {reason}\n"
                         "!! Most common fix: ./venv/bin/pip install -U 'yt-dlp[default]'")
            emit_status("download_fallback", reason=reason)

    return _try_download(url, _RELIABLE_ARGS, 360, get_comments=get_comments, check_info=check_info)


def probe_duration(video_path: Path) -> float:
    """Reads a video's duration straight from ffmpeg's own probe output
    (the header it prints before erroring out with no output specified) -
    fast, no decoding, works on any local file regardless of source."""
    proc = subprocess.run(
        [FFMPEG_BIN, "-i", str(video_path)],
        stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 0.0
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)


def load_local_video(video_path: Path) -> tuple:
    """Returns (video_path, info_dict) for an already-local video file, in
    the same shape download_video returns - so the rest of the pipeline
    (transcribe, highlight-finding, etc.) doesn't need to know or care
    whether the source came from YouTube or a file the user uploaded. No
    heatmap and no comments are possible here (there's no YouTube page to
    pull them from), so those two signals just sit out for this run - the
    other signals (audio, transcript, LLM funniness) are unaffected."""
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    info = {"duration": probe_duration(video_path), "title": video_path.stem, "heatmap": None}
    cached = video_path.with_suffix(".info.json")
    if cached.exists():
        try:
            info.update(json.loads(cached.read_text(encoding="utf-8")))
            info["duration"] = info.get("duration") or probe_duration(video_path)
        except Exception:
            pass
    return video_path, info


# ---------------------------------------------------------------------------
# 2. Transcribe
# ---------------------------------------------------------------------------
def transcribe(video_path: Path, model_size: str = "small"):
    """Word-level Whisper transcript, cached next to the video
    (<video>.<model>.words.json) so re-running on the same file is instant."""
    cache = video_path.with_name(f"{video_path.stem}.{model_size}.words.json")
    if cache.exists():
        try:
            words = json.loads(cache.read_text(encoding="utf-8"))
            if words:
                print(f"Using cached transcript ({cache.name})")
                return words
        except Exception:
            pass
    words = _transcribe_uncached(video_path, model_size)
    try:
        cache.write_text(json.dumps(words), encoding="utf-8")
    except Exception:
        pass
    return words


def _transcribe_uncached(video_path: Path, model_size: str):
    import whisper

    print(f"Loading whisper model '{model_size}'...")
    model = whisper.load_model(model_size)
    print("Transcribing (this can take a while)...")
    result = model.transcribe(str(video_path), word_timestamps=True, verbose=False)

    words = []
    for segment in result["segments"]:  # type: ignore[index]
        for w in segment.get("words", []):  # type: ignore[union-attr]
            words.append({
                "word": w["word"].strip(),
                "start": w["start"],
                "end": w["end"],
            })
    if not words:
        raise RuntimeError("Whisper returned no word-level timestamps.")
    return words


# ---------------------------------------------------------------------------
# 3. Highlight detection
# ---------------------------------------------------------------------------
def score_word(word: str) -> float:
    w = word.lower().strip(".,!?\"'")
    score = 0.0
    if w in EXCITEMENT_WORDS:
        score += 3.0
    if word.endswith("!"):
        score += 1.5
    if word.isupper() and len(word) > 2:
        score += 1.0
    return score


def heatmap_scores(heatmap: list, n_seconds: int) -> np.ndarray:
    """YouTube's public 'most replayed' audience-engagement heatmap (the graph
    under the seek bar), when yt-dlp is able to extract one for this video.
    This is the real public signal for 'where users are most engaged' -
    the official YouTube Analytics API only works for videos on channels
    you own, so this is what's available for arbitrary videos."""
    scores = np.zeros(n_seconds)
    for bucket in heatmap:
        start = max(0, int(bucket["start_time"]))
        end = min(n_seconds, int(bucket["end_time"]))
        scores[start:end] = bucket["value"]
    return scores


def audio_energy_scores(video_path: Path, n_seconds: int, sr: int = 4000) -> np.ndarray:
    """Per-second loudness envelope (RMS) of the audio track - the 'loudest /
    most energetic' signal (reactions, shouting, music stings, laughter)."""
    cmd = [FFMPEG_BIN, "-i", str(video_path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    audio = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32)

    total_samples = n_seconds * sr
    if len(audio) < total_samples:
        audio = np.pad(audio, (0, total_samples - len(audio)))
    else:
        audio = audio[:total_samples]

    rms = np.sqrt(np.mean(audio.reshape(n_seconds, sr) ** 2, axis=1))
    peak = np.percentile(rms, 99)
    return np.clip(rms / peak, 0, 1) if peak > 0 else rms


def transcript_scores(words: list, n_seconds: int):
    """Per-second excitement-keyword score and speech density (words/sec)."""
    keyword = np.zeros(n_seconds)
    density = np.zeros(n_seconds)
    for w in words:
        idx = int(w["start"])
        if 0 <= idx < n_seconds:
            keyword[idx] += score_word(w["word"])
            density[idx] += 1

    def normalize(arr):
        peak = arr.max()
        return arr / peak if peak > 0 else arr

    return normalize(keyword), normalize(density)


_TIMESTAMP_RE = re.compile(r"(?<!\d)(\d{1,2}):([0-5]\d)(?::([0-5]\d))?(?!\d)")


def comment_timestamp_scores(info: dict, n_seconds: int) -> np.ndarray:
    """Real audience signal: parses the video's own YouTube comments (see
    download_video's get_comments) for timestamp references people actually
    left - "2:15 lol", "omg at 1:30", "1:02:40 is unreal" - and turns
    like-weighted mention density into a per-second score. This is what
    viewers themselves flagged as worth going back to, not a heuristic
    guessing at it from the transcript."""
    scores = np.zeros(n_seconds)
    comments = info.get("comments") or []
    if not comments:
        return scores

    found = 0
    for c in comments:
        text = c.get("text") or ""
        likes = max(0, c.get("like_count") or 0)
        weight = 1.0 + math.log1p(likes)
        for m in _TIMESTAMP_RE.finditer(text):
            a, b, c_ = m.group(1), m.group(2), m.group(3)
            t = (int(a) * 3600 + int(b) * 60 + int(c_)) if c_ is not None else (int(a) * 60 + int(b))
            if 0 <= t < n_seconds:
                lo, hi = max(0, t - 3), min(n_seconds, t + 4)
                scores[lo:hi] += weight
                found += 1

    if found:
        print(f"Found {found} timestamp mention(s) across {len(comments)} comment(s)")
        peak = scores.max()
        if peak > 0:
            scores = scores / peak
    return scores


def _ollama_available() -> bool:
    try:
        urllib.request.urlopen(f"{OLLAMA_HOST}/api/version", timeout=2)
        return True
    except Exception:
        return False


def _ensure_ollama_ready() -> bool:
    """Starts the local Ollama server (bundled in .ollama/, no system-wide
    install) if it isn't already running, and pulls its small model if it
    isn't cached yet. Returns False if Ollama isn't set up in this project
    at all, so the caller can skip the LLM-based signal gracefully."""
    if not os.path.exists(OLLAMA_BIN):
        return False

    if not _ollama_available():
        print("Starting local Ollama server...")
        env = {**os.environ, "OLLAMA_MODELS": OLLAMA_MODELS_DIR}
        subprocess.Popen(
            [OLLAMA_BIN, "serve"], env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        for _ in range(30):
            if _ollama_available():
                break
            time.sleep(1)
        else:
            print("Local Ollama server didn't come up in time - skipping funniness scoring")
            return False

    try:
        with urllib.request.urlopen(f"{OLLAMA_HOST}/api/tags", timeout=5) as resp:
            tags = json.loads(resp.read())
        have_model = any(m.get("model") == OLLAMA_MODEL for m in tags.get("models", []))
    except Exception:
        have_model = False

    if not have_model:
        print(f"Pulling {OLLAMA_MODEL} model (~2GB, one-time download)...")
        env = {**os.environ, "OLLAMA_MODELS": OLLAMA_MODELS_DIR}
        subprocess.run([OLLAMA_BIN, "pull", OLLAMA_MODEL], env=env, check=True)

    return True


def _ollama_has_model(model: str) -> bool:
    try:
        with urllib.request.urlopen(f"{OLLAMA_HOST}/api/tags", timeout=5) as resp:
            tags = json.loads(resp.read())
        return any(m.get("model") == model for m in tags.get("models", []))
    except Exception:
        return False


def _ollama_chat(prompt: str, timeout: float = 120.0, max_tokens: int = 700,
                  temperature: float | None = None, json_schema: dict | None = None,
                  model: str = OLLAMA_MODEL) -> str | None:
    # num_predict must be set explicitly - Ollama's own default caps output
    # around ~128 tokens, which silently truncates anything longer (a JSON
    # rules object, a caption plus reasoning) with no error, just a cut-off
    # reply that then fails to parse. temperature defaults to the model's
    # own (creative) default - callers that need reliably well-formed
    # structured output (JSON) should pass something low like 0.2.
    #
    # num_ctx must ALSO be set explicitly: Ollama's default context is 4096
    # tokens and anything longer is silently truncated from the FRONT -
    # measured directly, a 118k-char prompt was evaluated as only ~2050
    # tokens and the model couldn't see its own first line. A 20+ minute
    # transcript is ~7k tokens, so every whole-transcript prompt (title,
    # instructions, most of the transcript) was being thrown away before
    # the model ever read it. Sized from the prompt (~3.5 chars/token for
    # English) plus the reply budget, capped to keep RAM use sane.
    est_tokens = len(prompt) // 3 + max_tokens + 256
    num_ctx = int(min(32768, max(4096, 2 ** math.ceil(math.log2(est_tokens)))))
    options: dict = {"num_predict": max_tokens, "num_ctx": num_ctx}
    if temperature is not None:
        options["temperature"] = temperature
    body: dict = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": options,
    }
    if json_schema is not None:
        body["format"] = json_schema  # Ollama structured outputs - reply is guaranteed to parse
    if model.startswith(("qwen3", "deepseek-r1", "gpt-oss")):
        body["think"] = False  # reasoning models otherwise burn the whole token budget on hidden "thinking"
    payload = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA_HOST}/api/chat", data=payload, headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    return data.get("message", {}).get("content")


def _build_timestamped_transcript(words: list, max_chars: int = 60000) -> str:
    """Collapses word-level timestamps into ~6-second-chunk lines like
    "[12s] some words here" - compact enough for an LLM prompt while
    keeping enough timing resolution to locate a moment within a few
    seconds. Shared by every LLM signal that reads the full transcript."""
    lines = []
    chunk_words, chunk_start = [], words[0]["start"]
    for w in words:
        if w["start"] - chunk_start > 6 and chunk_words:
            lines.append(f"[{int(chunk_start)}s] {' '.join(chunk_words)}")
            chunk_words, chunk_start = [], w["start"]
        chunk_words.append(w["word"])
    if chunk_words:
        lines.append(f"[{int(chunk_start)}s] {' '.join(chunk_words)}")
    return "\n".join(lines)[:max_chars]  # defensive cap even though the model's context is huge


_TIME_TOKEN_RE = r"\[?\s*(?:(\d+)\s*m)?\s*(\d+(?:\.\d+)?)\s*s?\s*\]?"


def _parse_time_token(minutes_str, seconds_str) -> float:
    minutes = float(minutes_str) if minutes_str else 0.0
    return minutes * 60 + float(seconds_str)


def llm_funniness_scores(words: list, n_seconds: int, video_title: str = "") -> np.ndarray:
    """Asks the local LLM to read the actual transcript and flag the
    funniest/weirdest/most entertaining moments - a genuine content-
    understanding signal that catches things pure audio-loudness misses
    (a deadpan line, an absurd claim, a twist), not just "loud". Returns an
    all-zero array (safe no-op) if the local LLM isn't available."""
    scores = np.zeros(n_seconds)
    if not words or not _ensure_ollama_ready():
        if not words:
            return scores
        print("Local LLM not available - skipping funniness scoring signal")
        return scores

    transcript = _build_timestamped_transcript(words)

    prompt = (
        f'Video title: "{video_title}"\n\n'
        f"Timestamped transcript:\n{transcript}\n\n"
        "Find the funniest, weirdest, or most surprising/entertaining moments "
        "in this transcript - the kind of moment that would make a great "
        "TikTok clip hook. For each one, reply on its own line as:\n"
        "SECONDS: SCORE\n"
        "where SECONDS is the timestamp (just the number) and SCORE is 0-10 "
        "for how funny/entertaining it is. List up to 15 moments, most "
        "entertaining first. Reply with ONLY those lines, nothing else."
    )

    print("Asking the local LLM to find the funniest/weirdest moments...")
    try:
        reply = _ollama_chat(prompt)
    except Exception as e:
        print(f"LLM funniness scoring failed ({e}) - skipping that signal")
        return scores
    if not reply:
        return scores

    found = 0
    for line in reply.splitlines():
        # Tolerant of however the model actually formats it: "12: 8",
        # "[12s] 8", "12s - 8", "[1m15s] 10", etc. - it doesn't reliably
        # follow the exact "SECONDS: SCORE" format asked for in the prompt,
        # and switches to minutes+seconds for anything past ~a minute.
        m = re.match(r"\s*\[?\s*(?:(\d+)\s*m)?\s*(\d+(?:\.\d+)?)\s*s?\s*\]?\s*[:,\-]?\s*(\d+(?:\.\d+)?)", line)
        if not m:
            continue
        minutes = float(m.group(1)) if m.group(1) else 0.0
        t = minutes * 60 + float(m.group(2))
        score = min(10.0, float(m.group(3)))
        idx = int(t)
        if 0 <= idx < n_seconds:
            lo, hi = max(0, idx - 3), min(n_seconds, idx + 4)
            scores[lo:hi] = np.maximum(scores[lo:hi], score / 10.0)
            found += 1
    print(f"LLM flagged {found} candidate funny/weird moment(s)")
    return scores


def find_curiosity_gaps(words: list, n_seconds: int, video_title: str = "") -> list:
    """Asks the local LLM to find "curiosity gap" pairs in the transcript:
    a moment that poses a question, teases a claim, or builds real tension
    (a HOOK - something that makes a viewer need to know what happens
    next), and the LATER moment where that actually gets answered,
    resolved, or revealed (the PAYOFF). This is the classic hook/story/
    payoff structure - open on the question, hold it open through the
    middle, land the answer near the end as the reward for watching the
    whole thing. Returns a list of (hook_seconds, payoff_seconds) tuples,
    strongest gap first - empty (safe no-op) if the local LLM isn't
    available or finds nothing usable."""
    pairs: list = []
    if not words or not _ensure_ollama_ready():
        return pairs

    transcript = _build_timestamped_transcript(words)
    prompt = (
        f'Video title: "{video_title}"\n\n'
        f"Timestamped transcript:\n{transcript}\n\n"
        'Find "curiosity gap" moments: a point where a QUESTION is asked, a claim or mystery is teased, '
        "or real tension/suspense builds - something that makes a viewer need to know what happens next "
        "(the HOOK) - and the LATER point where that actually gets answered, resolved, or revealed (the "
        "PAYOFF). Only include a pair if the payoff comes at least 5 seconds after its hook. For each "
        "pair, reply on its own line as:\n"
        "HOOK: <seconds> PAYOFF: <seconds>\n"
        "List up to 10 pairs, strongest curiosity gap first. Reply with ONLY those lines, nothing else."
    )

    print("Asking the local LLM to find hook/payoff (curiosity gap) moments...")
    try:
        reply = _ollama_chat(prompt)
    except Exception as e:
        print(f"Curiosity-gap detection failed ({e}) - skipping that signal")
        return pairs
    if not reply:
        return pairs

    pair_re = re.compile(
        r"HOOK\s*:?\s*" + _TIME_TOKEN_RE + r".*?PAYOFF\s*:?\s*" + _TIME_TOKEN_RE,
        re.IGNORECASE,
    )
    for line in reply.splitlines():
        m = pair_re.search(line)
        if not m:
            continue
        hook_t = _parse_time_token(m.group(1), m.group(2))
        payoff_t = _parse_time_token(m.group(3), m.group(4))
        if 0 <= hook_t < n_seconds and 0 <= payoff_t < n_seconds and payoff_t > hook_t + 5:
            pairs.append((hook_t, payoff_t))

    print(f"Found {len(pairs)} hook/payoff pair(s)")
    return pairs


def _normalize_words_for_match(text: str) -> list:
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).split()


# Hedge/discourse filler - words that pad out rambling speech without
# carrying content. A line that's mostly THESE isn't a question or a
# statement with substance, no matter how verbatim the quote match is -
# measured directly: "Honestly, like, I feel my most, you know, expressive"
# matched its source perfectly and still wasn't a usable hook.
_FILLER_WORDS = {
    "honestly", "like", "know", "feel", "kind", "sort", "mean", "um", "uh",
    "well", "basically", "literally", "actually", "just", "really", "very",
    "gonna", "wanna", "okay", "ok", "yeah", "yea", "right", "so", "uhh", "umm",
}


def _is_low_substance(quote: str) -> bool:
    """True if `quote` is too short, too repetitive, or too filler-heavy
    to work as a real hook, even if it's a perfectly verbatim match - a
    scored STATEMENT label from the LLM doesn't guarantee the line
    actually says anything. This is a coarse net, not a real coherence
    judge (catching every vague-but-grammatical line, like "we're going
    to end it, OK", needs actual semantic judgment no word list can do -
    see the score-threshold filter applied alongside this one)."""
    tokens = _normalize_words_for_match(quote)
    if len(tokens) < 4:
        return True
    filler = sum(1 for t in tokens if t in _FILLER_WORDS)
    if (filler / len(tokens)) > 0.3:
        return True
    unique_ratio = len(set(tokens)) / len(tokens)
    return unique_ratio < 0.65  # heavy repetition ("no, no, no, no, that's terrible")


_SENTENCE_END_RE = re.compile(r"[.?!]+[\"')\]]*$")


def split_sentences(words: list, start: float, end: float, max_gap: float = 0.8, max_words: int = 30) -> list:
    """Groups the words inside [start, end] into sentences, breaking on
    Whisper's own end punctuation or on a real pause. Hooks are picked BY
    SENTENCE NUMBER from this list - never by fuzzy-matching an LLM's quote
    back to the transcript (which produced half-sentences and lines glued
    together from two different moments) or by a fixed-length time slice
    (which produced random 2-second bursts of noise). Returns a list of
    {start, end, text, words}."""
    span = [w for w in words if w["start"] >= start and w["end"] <= end]
    sentences, current = [], []
    for i, w in enumerate(span):
        current.append(w)
        nxt = span[i + 1] if i + 1 < len(span) else None
        if (nxt is None or _SENTENCE_END_RE.search(w["word"])
                or nxt["start"] - w["end"] > max_gap or len(current) >= max_words):
            sentences.append({"start": current[0]["start"], "end": current[-1]["end"],
                              "text": " ".join(x["word"] for x in current), "words": current})
            current = []
    return sentences


# What actually stops a scroll, per short-form retention guidance: an open
# QUESTION, an EMOTIONAL statement (shock, anger, joy, disbelief - said with
# real feeling), a BOLD CLAIM someone could argue with, or clear STAKES
# (something about to be won/lost/go wrong). Everything else - reactions,
# callouts, filler, half-thoughts - is noise to someone who hasn't seen the
# video yet, however loud it is.
_HOOK_CRITERIA = (
    "A GOOD hook line is ONE of these, and makes sense to a stranger who has NOT seen the video:\n"
    "- QUESTION: a real question that makes you need the answer (\"How did nobody notice he was gone?\")\n"
    "- EMOTIONAL: a statement full of real feeling - shock, anger, joy, disbelief, fear "
    "(\"I have never been this embarrassed in my entire life.\")\n"
    "- BOLD_CLAIM: a strong opinion or surprising claim people would argue about "
    "(\"This is the worst decision anyone on this team has ever made.\")\n"
    "- STAKES: something big is about to be won, lost, or go wrong (\"If this doesn't work, we lose everything.\")\n\n"
    "A BAD hook line is any of these - never pick them:\n"
    "- pure reactions or noises (\"No no no no\", \"Oh my god\", \"Yes!\", \"Bro.\")\n"
    "- callouts, instructions, or play-by-play (\"He's on the left\", \"Reload\", \"Go go go\", \"Pass it\")\n"
    "- filler or rambling (\"So, like, I was kind of, you know...\")\n"
    "- fragments that aren't a complete thought (\"For the new drop.\", \"If me and you played.\")\n"
    "- anything that only makes sense if you already know what happened\n"
)

_HOOK_PICK_SCHEMA = {
    "type": "object",
    "properties": {
        "line": {"type": "integer"},
        "kind": {"type": "string", "enum": ["question", "emotional", "bold_claim", "stakes", "none"]},
        "score": {"type": "integer"},
    },
    "required": ["line", "kind", "score"],
}

# Scores, not yes/no: a yes/no "is this a good hook?" check passed nearly
# everything (measured: "I'm gonna guess we're gonna start at 12 40." got
# through). Asking for a one-line reason FIRST, then 1-10 scores, makes the
# model actually look at the line before grading it.
_HOOK_JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "stranger_understands": {"type": "integer"},
        "makes_you_keep_watching": {"type": "integer"},
        "true_to_clip": {"type": "integer"},
    },
    "required": ["reason", "stranger_understands", "makes_you_keep_watching", "true_to_clip"],
}

_HOOK_TEXT_SCHEMA = {
    "type": "object",
    "properties": {"options": {"type": "array", "items": {"type": "string"}}},
    "required": ["options"],
}

HOOK_MIN_SCORE = 7  # every judge score (1-10) must reach this for a hook to be used


def _judge_hook(hook: str, transcript: str, spoken: bool, model: str) -> int | None:
    """Strictly grades one hook candidate. Returns the total score when
    every criterion reaches HOOK_MIN_SCORE, or None if it fails any."""
    what = ("a video that OPENS with this line spoken out loud" if spoken
            else "a video with this text in big letters at the top for the first 3 seconds")
    # The candidate goes LAST and clearly fenced: with it placed before the
    # criteria, the model graded the criteria's own example lines instead
    # (measured - its "reason" quoted an example, not the candidate).
    prompt = (
        "You are a strict, experienced short-form video editor grading hook candidates. Most lines "
        "are NOT good hooks; a 7 or higher means you would actually ship it.\n\n"
        "Score these, each 1-10:\n"
        "- stranger_understands: makes sense to someone who knows nothing about this video\n"
        "- makes_you_keep_watching: creates real curiosity or emotion - a question, real feeling, a bold "
        "claim, or stakes. Logistics, callouts, small talk and filler score 1-3 here.\n"
        "- true_to_clip: matches what actually happens in the clip transcript, nothing invented\n\n"
        "Calibration examples (stranger_understands / makes_you_keep_watching):\n"
        '- "I think we\'re starting around 4 30." -> 8 / 2 (logistics: clear, but nobody cares)\n'
        '- "He\'s on the left, push him." -> 3 / 2 (callout, needs context)\n'
        '- "Is he talking about the prints?" -> 4 / 3 (confusing, no stakes)\n'
        '- "Things are about to get crazy" -> 8 / 5 (generic, could be any video)\n'
        '- "Why would you sell it for twenty bucks?" -> 8 / 8 (specific question you need answered)\n'
        '- "I have never been this scared in my entire life." -> 9 / 9 (real emotion)\n\n'
        f"Clip transcript (for checking true_to_clip only):\n{transcript}\n\n"
        f"Someone scrolling TikTok sees {what}. THE CANDIDATE TO GRADE:\n"
        f"<<<{hook}>>>\n\n"
        "Grade ONLY the candidate between <<< >>>, not the examples. Reply as JSON: "
        '{"reason": "<one sentence about the candidate>", "stranger_understands": <n>, '
        '"makes_you_keep_watching": <n>, "true_to_clip": <n>}'
    )
    try:
        v = json.loads(_ollama_chat(prompt, max_tokens=150, temperature=0.0,
                                    json_schema=_HOOK_JUDGE_SCHEMA, model=model) or "{}")
        scores = [int(v["stranger_understands"]), int(v["makes_you_keep_watching"]), int(v["true_to_clip"])]
    except Exception:
        return None
    if min(scores) < HOOK_MIN_SCORE:
        print(f'  rejected hook "{hook}" {scores}: {v.get("reason", "")}')
        return None
    return sum(scores)


def pick_hook_sentence(sentences: list, clip_start: float, video_title: str = "",
                        max_len: float = 7.0, votes: int = 3, model: str = OLLAMA_MODEL) -> dict | None:
    """Picks the single best spoken hook line from INSIDE this clip - a
    question, an emotional line, a bold claim, or stakes - to flash
    forward to as the teaser. Because it comes from the clip itself, the
    viewer hears it again in context later, so the teaser always pays off
    (a line pulled from elsewhere in the video never does - that's what
    made old hooks feel like random garbage cutting to an unrelated clip).

    At least two of three independent LLM votes must agree on the same
    line (a single pick swings a lot between calls), then a separate strict
    judge call has to score it as understandable, gripping, and true to
    the clip. Returns the sentence dict, or None when nothing in the clip
    clears that bar - no teaser beats a bad one."""
    eligible = [
        i for i, s in enumerate(sentences, 1)
        if s["start"] >= clip_start + 3.0             # the clip's own first line would just play twice in a row
        and 1.0 <= s["end"] - s["start"] <= max_len  # a whole thought, but short enough to be a teaser
        and not _is_low_substance(s["text"])
    ]
    if not eligible:
        return None

    numbered = "\n".join(f"{i}. {s['text']}" for i, s in enumerate(sentences, 1))
    prompt = (
        f'Video title: "{video_title}"\n\n'
        f"Transcript of one short clip from this video, one numbered line per sentence:\n{numbered}\n\n"
        "Pick the ONE line that would make the best opening hook - it will be played FIRST, on its own, "
        "before the clip starts, to stop people from scrolling past.\n\n"
        f"{_HOOK_CRITERIA}\n"
        f"You may only pick from these line numbers: {', '.join(map(str, eligible))}.\n"
        'Reply as JSON: {"line": <number>, "kind": "question"|"emotional"|"bold_claim"|"stakes", '
        '"score": <0-10, how strongly it hooks>}. If NONE of the allowed lines is a good hook, reply '
        '{"line": 0, "kind": "none", "score": 0} - picking nothing is much better than picking a bad line.'
    )

    tally: dict = {}
    for _ in range(votes):
        try:
            reply = _ollama_chat(prompt, max_tokens=80, temperature=0.4, json_schema=_HOOK_PICK_SCHEMA,
                                 model=model)
            pick = json.loads(reply or "{}")
        except Exception:
            continue
        line, score = pick.get("line"), pick.get("score", 0)
        if pick.get("kind") == "none" or line not in eligible or not isinstance(score, (int, float)) or score < 7:
            continue
        tally.setdefault(line, []).append(score)
    if not tally:
        return None
    line, scores = max(tally.items(), key=lambda kv: (len(kv[1]), sum(kv[1]) / len(kv[1])))
    if len(scores) < 2:
        return None  # no agreement between votes - not a confident pick
    chosen = sentences[line - 1]

    transcript = " ".join(s["text"] for s in sentences)
    if _judge_hook(chosen["text"], transcript, spoken=True, model=model) is None:
        return None
    return chosen


def write_hook_text(sentences: list, video_title: str = "", model: str = OLLAMA_MODEL) -> str | None:
    """Writes the short on-screen text hook shown over the opening seconds
    (the title card most clipping tools put at the top of the frame). This
    is the hook that works even when nobody in the clip says anything
    quotable - a gaming clip that's all callouts and yelling can still get
    "He had ONE job..." on screen. Three options are drafted and each is
    strictly judged against the clip's own transcript, so it can't promise
    something the clip doesn't deliver; the best-scoring one that passes
    wins. A second round of three is drafted if none pass. Returns None if
    nothing passes after that."""
    transcript = " ".join(s["text"] for s in sentences)
    if not transcript.strip():
        return None
    prompt = (
        f'Video title: "{video_title}"\n\n'
        f"Transcript of a short clip:\n{transcript}\n\n"
        "Write 3 different options for the on-screen text hook shown in big letters at the top of the "
        "video for its first 3 seconds. It must make someone stop scrolling. Each option is ONE of: a "
        "curiosity question, an emotional statement, a bold claim, or the stakes of what's about to happen.\n"
        "Rules:\n"
        "- 3 to 8 words. Plain words, no hashtags, no emojis, no quotation marks.\n"
        "- About the MAIN thing happening or being argued about in this clip - not a throwaway remark.\n"
        "- Only use what actually happens in this transcript - do not invent events, names, numbers, or "
        "twists. If you can't tell what's going on, write about the feeling or the moment instead.\n"
        "- Don't give away the ending - make them need to watch it.\n"
        "Good examples of the STYLE (not the content): \"He did NOT see that coming\", "
        "\"Why would anyone do this?\", \"This is where it all went wrong\", \"She was NOT ready for this\".\n"
        'Reply as JSON: {"options": ["<hook 1>", "<hook 2>", "<hook 3>"]}'
    )
    best, best_score = None, -1
    for _ in range(2):
        try:
            options = json.loads(_ollama_chat(prompt, max_tokens=120, temperature=0.9,
                                              json_schema=_HOOK_TEXT_SCHEMA, model=model) or "{}").get("options", [])
        except Exception:
            continue
        for text in options[:3]:
            if not isinstance(text, str):
                continue
            text = re.sub(r"[#\"“”*_]", "", text).strip().rstrip(".")  # no hashtags, quotes, or markdown
            if not 2 <= len(text.split()) <= 10:
                continue
            score = _judge_hook(text, transcript, spoken=False, model=model)
            if score is not None and score > best_score:
                best, best_score = text, score
        if best is not None:
            break
    return best


# ---------------------------------------------------------------------------
# Campaign briefs (monetized "clip farm" style deals): read a brand's rules
# PDF and turn it into constraints/guidance this pipeline can actually act
# on - a required hashtag, a required on-screen segment every clip needs,
# a caption tone, and things to avoid.
# ---------------------------------------------------------------------------
def _close_unclosed_json(text: str) -> str:
    """Appends whatever closing quote/bracket/brace characters are needed
    to make `text` structurally balanced, by walking it and tracking what's
    still open. Doesn't validate VALUES, just syntax - a cheap fix for a
    reply that was cut off before finishing, not a general JSON repair."""
    stack = []
    in_string = False
    escape = False
    for ch in text:
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch in "{[":
            stack.append(ch)
        elif ch in "}]":
            if stack:
                stack.pop()
    closer = {"{": "}", "[": "]"}
    suffix = ('"' if in_string else "") + "".join(closer[c] for c in reversed(stack))
    return text + suffix


def _parse_json_object_lenient(reply: str) -> dict | None:
    """Finds and parses the JSON object in an LLM reply, tolerating the
    common small-model failure of stopping generation just before the
    final closing brace(s). Tries, in order: the text trimmed to its last
    literal '}' (handles trailing commentary after otherwise-valid JSON),
    the raw text as-is, and the raw text with missing closers appended."""
    start = reply.find("{")
    if start == -1:
        return None
    raw = reply[start:]

    candidates = []
    end = raw.rfind("}")
    if end != -1:
        candidates.append(raw[:end + 1])
    candidates.append(raw)
    candidates.append(_close_unclosed_json(raw))

    for text in candidates:
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    return None


def extract_pdf_text(pdf_path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_campaign_rules(pdf_text: str) -> dict | None:
    """Asks the local LLM to read a campaign brief (brand-deal / ClipFarm-
    style PDF, already extracted to plain text) and pull out the parts
    this pipeline can actually act on. Returns None - never raises - if
    Ollama isn't available or the reply can't be parsed as JSON, so a bad
    PDF or a flaky LLM reply just means "run unconstrained", not a crash."""
    if not pdf_text.strip() or not _ensure_ollama_ready():
        return None

    prompt = (
        "Below is a brand/creator campaign brief (a PDF's extracted text). "
        "Read it and extract ONLY the following as JSON, nothing else - no "
        "markdown fences, no commentary, just a single JSON object:\n\n"
        "{\n"
        '  "brand": "<brand or campaign name, short>",\n'
        '  "required_hashtags": ["<hashtag(s) that MUST appear in the caption, include the # symbol>"],\n'
        '  "required_keywords": ["<word(s)/short phrase(s) that must be SAID OR CLEARLY VISIBLE in every '
        'clip - the product name, brand name, or the described visual moment, e.g. \\"Goli\\", \\"gummies\\". '
        'Keep each one short (1-3 words) since these get matched against a spoken transcript.>"],\n'
        '  "tone": "<one sentence describing how the caption should be written/sound>",\n'
        '  "avoid": ["<short phrases describing things that get a clip rejected or are forbidden>"],\n'
        '  "summary": "<2-3 sentence plain-English summary of the whole campaign>"\n'
        "}\n\n"
        'If the brief does not specify one of these fields, use "" or [] for it. Reply with ONLY the JSON '
        "object and nothing else - no text before it, no text after it, and make sure every brace, "
        "bracket, and quote is properly closed.\n\n"
        f"CAMPAIGN BRIEF:\n{pdf_text[:20000]}"
    )

    print("Reading campaign brief with the local LLM...")
    # A 3B model consistently stops right after writing the "summary" field
    # on this kind of long structured-JSON reply, before emitting the final
    # closing brace - a real attention/tracking limitation, reproducible
    # regardless of temperature, not sampling noise. A strict "must contain
    # a literal '}'" regex match fails outright against that, so this tries
    # progressively more forgiving parses - trimmed to the last real '}' in
    # the reply, then as-is, then with the missing closing brackets/braces
    # appended - before giving up and retrying the whole call.
    rules = None
    for attempt in range(5):
        try:
            reply = _ollama_chat(prompt)
        except Exception as e:
            print(f"Campaign rule extraction failed ({e}) - continuing without campaign rules")
            return None
        candidate = _parse_json_object_lenient(reply) if reply else None
        if isinstance(candidate, dict):
            rules = candidate
            break
        print(f"  (attempt {attempt + 1}/5 didn't parse cleanly, retrying...)")

    if rules is None:
        print("Couldn't parse campaign rules from the LLM's reply after retrying - continuing without "
              "campaign rules")
        return None

    rules.setdefault("brand", "")
    rules.setdefault("required_hashtags", [])
    rules.setdefault("required_keywords", [])
    rules.setdefault("tone", "")
    rules.setdefault("avoid", [])
    rules.setdefault("summary", "")

    print(f"Campaign: {rules.get('brand') or '(unnamed)'}")
    if rules["required_hashtags"]:
        print(f"  Required hashtag(s): {', '.join(rules['required_hashtags'])}")
    if rules["required_keywords"]:
        print(f"  Required segment/keyword(s): {', '.join(rules['required_keywords'])}")
    if rules["tone"]:
        print(f"  Tone: {rules['tone']}")

    return rules


def generate_caption(words: list, campaign: dict | None, video_title: str = "") -> str:
    """Drafts a caption for one clip with the local LLM: matches the
    campaign's required hashtag(s) and tone when campaign rules are given,
    otherwise just writes a plain engaging caption from the clip's own
    content. Falls back to a plain (never-empty) caption built straight
    from the transcript if the LLM isn't available - never crashes the
    pipeline over a caption."""
    text = " ".join(w["word"] for w in words).strip()
    fallback = (text[:80] + "...") if len(text) > 80 else (text or video_title or "check this out")
    if campaign:
        tags = " ".join(campaign.get("required_hashtags") or [])
        fallback = f"{fallback} {tags}".strip()

    if not _ensure_ollama_ready():
        return fallback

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

    prompt = (
        f"{rules_text}\n"
        f'This clip\'s spoken content: "{text[:1500]}"\n\n'
        "Write ONE short TikTok/Reels caption for this clip (under 150 characters). Follow the tone "
        "exactly. If a required hashtag is listed above, it MUST appear verbatim in your caption. Reply "
        "with ONLY the caption text, nothing else - no quotes, no explanation."
    )
    try:
        reply = _ollama_chat(prompt, timeout=60.0)
    except Exception:
        return fallback
    if not reply:
        return fallback

    caption = reply.strip().strip('"').strip()
    if campaign:
        # Safety net: if the model dropped a required hashtag, append it
        # rather than silently shipping a non-compliant caption - a missing
        # hashtag is an automatic rejection in these campaigns.
        for tag in campaign.get("required_hashtags") or []:
            if tag and tag.lower() not in caption.lower():
                caption = f"{caption} {tag}"
    return caption or fallback


def _snap_to_words(words: list, best_start: float, best_end: float):
    """Snap a raw [start, end) second-range to the surrounding words so the
    cut doesn't land mid-word."""
    candidates = [w for w in words if w["start"] < best_end and w["end"] > best_start]
    if candidates:
        start_time = max(0.0, candidates[0]["start"] - 0.3)
        end_time = candidates[-1]["end"] + 0.3
    else:
        start_time, end_time = float(best_start), float(best_end)
    highlight_words = [w for w in words if w["start"] >= start_time and w["end"] <= end_time]
    return start_time, end_time, highlight_words


HOOK_TEXT_SECONDS = 3.5  # how long the on-screen text hook stays up at the start of the final video
_CURIOSITY_BONUS = 1.25  # a real detected hook->payoff arc beats a generically loud/funny window of similar quality


def find_top_highlights(video_path: Path, words: list, info: dict,
                         min_duration: float = 15.0, max_duration: float = 45.0, num_highlights: int = 1,
                         funniness: np.ndarray | None = None, comment_scores: np.ndarray | None = None,
                         required_keywords: list | None = None, curiosity_pairs: list | None = None):
    """Combine YouTube's audience-engagement heatmap (if available), audio
    loudness, transcript excitement/speech-density, an optional LLM-based
    funniness signal, and an optional comment-timestamp signal (real viewer
    reactions - see comment_timestamp_scores) into one per-second score,
    then greedily pick the `num_highlights` best-scoring, non-overlapping
    windows across the whole video. Each pick's own LENGTH is chosen too
    (anywhere from min_duration to max_duration), not just its position -
    for each candidate length, find that length's best-scoring position,
    then take whichever (length, position) combo has the highest average
    score density. A short, tightly-concentrated peak beats a longer window
    that's diluted by weaker padding, so this naturally favors cutting
    right around the actual engaging moment instead of always maxing out
    the duration. Each optional signal claims its own share of the weight
    only when it's actually available, so this degrades gracefully with
    whatever subset of signals this particular video has.

    required_keywords (campaign-brief mode): when given, ONLY windows whose
    transcript mentions at least one of these words/phrases are eligible at
    all - this is a hard requirement (e.g. "every clip must include a Goli
    segment"), not just a scoring nudge, since missing it means a clip is
    unpaid. It's a transcript proxy for an on-screen visual requirement, so
    it only catches segments people actually talk about - if the transcript
    never mentions any of them, this prints a warning and falls back to
    unconstrained selection rather than returning nothing.

    curiosity_pairs (hook/story/payoff mode - see find_curiosity_gaps): each
    (hook_seconds, payoff_seconds) pair proposes a window starting right at
    the hook and ending just after the payoff, so the clip IS the arc -
    open on the question, land the answer near the end. These compete
    directly against the density-based candidates with a scoring bonus,
    so a genuine hook->payoff arc wins over a merely-loud window of similar
    quality, but doesn't override a much stronger one.

    Returns (highlights, composite, shortfall_reason): a list of (start, end,
    highlight_words) tuples ranked best-first, the whole-video per-second
    composite score array, and - when fewer than num_highlights fit - a
    plain-English reason why (else None)."""
    duration = info.get("duration") or words[-1]["end"]
    n_seconds = int(duration) + 1

    print("Analyzing audio loudness...")
    audio = audio_energy_scores(video_path, n_seconds)
    keyword, density = transcript_scores(words, n_seconds)

    heatmap = info.get("heatmap")
    heat = heatmap_scores(heatmap, n_seconds) if heatmap else None
    fun = funniness if funniness is not None and funniness.any() else None
    comments = comment_scores if comment_scores is not None and comment_scores.any() else None

    # Comments are weighted well above everything else, on purpose: real
    # viewers pointing at a specific timestamp ("2:15 lol") is the single
    # most direct signal for "this is the entertaining part" this pipeline
    # has access to - more direct than a heuristic guessing from audio or
    # transcript keywords, and more direct than even the local LLM's read.
    weighted = [(audio, 0.15, "audio"), (keyword, 0.05, "keywords"), (density, 0.03, "speech density")]
    if heat is not None:
        weighted.append((heat, 0.20, "YouTube 'most replayed' heatmap"))
    if fun is not None:
        weighted.append((fun, 0.12, "LLM funniness"))
    if comments is not None:
        weighted.append((comments, 0.45, "comment timestamps (prioritized)"))
    total_w = sum(w for _, w, _ in weighted)
    composite = np.zeros(n_seconds)
    for arr, w, _ in weighted:
        composite += (w / total_w) * arr
    print("Highlight signals: " + ", ".join(name for _, _, name in weighted))

    max_window = max(1, min(int(max_duration), n_seconds))
    min_window = max(1, min(int(min_duration), max_window))
    step = 5
    lengths = sorted(set(range(min_window, max_window, step)) | {max_window})

    keyword_mask = None
    if required_keywords:
        terms = [k.strip() for k in required_keywords if k and k.strip()]
        if terms:
            pattern = re.compile("|".join(re.escape(k) for k in terms), re.IGNORECASE)
            keyword_mask = np.zeros(n_seconds, dtype=bool)
            for w in words:
                if pattern.search(w["word"]):
                    idx = int(w["start"])
                    if 0 <= idx < n_seconds:
                        keyword_mask[max(0, idx - 2):min(n_seconds, idx + 3)] = True
            if keyword_mask.any():
                print(f"Campaign requires: {', '.join(terms)} - only considering clips whose transcript "
                      "mentions this")
            else:
                print(f"WARNING: transcript never mentions the required keyword(s) ({', '.join(terms)}) - "
                      "can't guarantee any clip contains the required segment this way. Falling back to "
                      "unconstrained selection; you'll need to manually verify the required segment is "
                      "visible before posting.")
                keyword_mask = None

    working = composite.copy()
    highlights = []
    raw_scores = []
    shortfall_reason = None
    pad = max(1, max_window // 4)  # keep picks from landing right next to each other

    for _ in range(num_highlights):
        best = None  # (score, start, length) - score favors density but leans toward longer on close calls
        for length in lengths:
            if length > n_seconds:
                continue
            sums = np.convolve(working, np.ones(length), mode="valid")
            if keyword_mask is not None:
                kw_sums = np.convolve(keyword_mask.astype(np.float64), np.ones(length), mode="valid")
                sums = np.where(kw_sums > 0, sums, -1e9)
            idx = int(np.argmax(sums))
            if sums[idx] <= -1e8:
                continue  # this length has no un-suppressed (and, if required, keyword-containing) room left
            density = sums[idx] / length
            length_bonus = 1.0 + 0.08 * (length - min_window) / max(1, max_window - min_window)
            score = density * length_bonus
            if best is None or score > best[0]:
                best = (score, idx, length)

        for hook_t, payoff_t in (curiosity_pairs or []):
            span = payoff_t - hook_t
            if span > max_window:
                continue  # can't fit the whole hook->payoff arc within the max clip length - skip it
            c_length = max(min_window, min(max_window, int(span) + 3))  # a little pad after the payoff
            c_start = int(hook_t)
            c_end = min(n_seconds, c_start + c_length)
            if c_end - c_start < 1:
                continue
            c_window = working[c_start:c_end]
            if c_window.max() <= -1e8:
                continue  # overlaps an already-picked/suppressed region
            if keyword_mask is not None and not keyword_mask[c_start:c_end].any():
                continue  # campaign's required-segment rule still applies to curiosity-gap picks
            c_density = float(c_window.mean())
            c_length_bonus = 1.0 + 0.08 * (c_length - min_window) / max(1, max_window - min_window)
            c_score = c_density * c_length_bonus * _CURIOSITY_BONUS
            if best is None or c_score > best[0]:
                best = (c_score, c_start, c_length)

        if best is None:
            # video's run out of un-suppressed room for another pick - work
            # out WHY, so the user isn't left guessing at "only 2 of 5"
            free_secs = int((working > -1e8).sum())
            if keyword_mask is not None:
                shortfall_reason = (
                    f"the campaign requires the transcript to mention {', '.join(required_keywords or [])}, "
                    f"and every stretch of the video that does is already used by an earlier clip"
                )
            elif n_seconds < num_highlights * (min_window + 2 * pad):
                shortfall_reason = (
                    f"the video is only {n_seconds // 60}m{n_seconds % 60:02d}s long; each clip needs at least "
                    f"{min_window}s plus {pad}s of spacing on each side so clips don't overlap, so only "
                    f"{len(highlights)} fit"
                )
            else:
                shortfall_reason = (
                    f"after {len(highlights)} clip(s) (each with {pad}s of spacing on both sides), the "
                    f"remaining {free_secs}s of video is broken into gaps shorter than the {min_window}s "
                    f"minimum clip length"
                )
            break
        _, best_start, length = best
        best_end = min(best_start + length, n_seconds)

        h_start, h_end, h_words = _snap_to_words(words, best_start, best_end)
        # _snap_to_words aligns to word boundaries, which can shrink OR grow
        # the picked length - re-enforce [min_window, max_window] afterward
        # so a duration bound the caller asked for doesn't quietly slip.
        snapped_len = h_end - h_start
        if snapped_len < min_window:
            h_end = min(n_seconds, h_start + min_window)
            h_words = [w for w in words if w["start"] >= h_start and w["end"] <= h_end]
        elif snapped_len > max_window:
            h_end = h_start + max_window
            h_words = [w for w in words if w["start"] >= h_start and w["end"] <= h_end]
        highlights.append((h_start, h_end, h_words))
        raw_scores.append(float(composite[best_start:best_end].mean()))

        lo, hi = max(0, best_start - pad), min(n_seconds, best_end + pad)
        working[lo:hi] = -1e9

    if len(highlights) > 1:
        _print_hook_strength_ranking(raw_scores)

    return highlights, composite, shortfall_reason


def _print_hook_strength_ranking(raw_scores: list):
    """Prints each clip's estimated hook strength RELATIVE TO YOUR OTHER
    PICKS HERE - derived from the same audio/keyword/funniness/comment
    signals used to pick them, scaled so the strongest pick reads 100%.
    This is a heuristic ranking of this video's own candidates against each
    other, not a prediction of real-world TikTok performance - there's no
    legitimate way to know that without access to TikTok's own algorithm
    and other creators' real engagement data, which nobody outside TikTok
    has."""
    peak = max(raw_scores) or 1.0
    pcts = [round(100 * s / peak) for s in raw_scores]
    order = sorted(range(len(raw_scores)), key=lambda i: -raw_scores[i])
    print("\nEstimated hook strength (relative to your OTHER clips from this video only - "
          "not a real virality prediction, just a ranking by audio/keyword/funniness/comment signal strength):")
    for rank, i in enumerate(order, 1):
        print(f"  #{rank}  Clip {i + 1}: {pcts[i]}%")


def choose_hooks(words: list, highlights: list, video_title: str = "", spoken: bool = True,
                  text: bool = True, max_spoken_len: float = 7.0) -> list:
    """Builds each highlight's hook from two layers, both drawn from that
    highlight's OWN transcript:

    1. Spoken teaser (flash-forward): the clip's single best question /
       emotional line / bold claim / stakes line, played first and then
       heard again in context - see pick_hook_sentence. Skipped entirely
       when no line in the clip clears the bar; there is deliberately no
       loud-moment fallback, because a loud 2-second fragment out of
       context is exactly the "random noise" a hook must never be.
    2. On-screen text hook: a short title card over the opening seconds -
       see write_hook_text. Works even for clips with nothing quotable.

    Returns a list of {"span": (start, end, words) | None, "text": str | None}
    aligned with `highlights`."""
    hooks: list = []
    if not _ensure_ollama_ready():
        print("Local LLM not available - no hooks (a bad hook is worse than none)")
        return [{"span": None, "text": None} for _ in highlights]
    model = HOOK_MODEL if _ollama_has_model(HOOK_MODEL) else OLLAMA_MODEL
    if model != HOOK_MODEL:
        print(f"Hook model {HOOK_MODEL} isn't pulled - using {OLLAMA_MODEL} for hooks (weaker judgment). "
              f"Run `ollama pull {HOOK_MODEL}` for better hooks.")
    for i, (start, end, _) in enumerate(highlights, 1):
        sentences = split_sentences(words, start, end)
        hook: dict = {"span": None, "text": None}

        if spoken:
            chosen = pick_hook_sentence(sentences, start, video_title, max_len=max_spoken_len, model=model)
            if chosen is not None:
                # tight pads - the sentence boundaries are already real word boundaries
                h_start = max(0.0, chosen["start"] - 0.15)
                h_end = chosen["end"] + 0.25
                hook["span"] = (h_start, h_end, chosen["words"])
                print(f'Clip {i}: spoken hook "{chosen["text"]}"')
            else:
                print(f"Clip {i}: no line in this clip is a strong enough spoken hook - skipping the teaser")

        if text:
            hook["text"] = write_hook_text(sentences, video_title, model=model)
            if hook["text"]:
                print(f'Clip {i}: on-screen hook "{hook["text"]}"')

        hooks.append(hook)
    return hooks


def concat_clips(clip_paths: list, out_path: Path):
    """Concatenates already-rendered clips (e.g. a hook teaser + the full
    highlight) into one final video. Uses ffmpeg's concat FILTER (re-encodes)
    rather than the concat demuxer, since it's robust to the small encoding
    differences between separately-rendered segments."""
    cmd = [FFMPEG_BIN, "-y"]
    for p in clip_paths:
        cmd += ["-i", str(p)]
    n = len(clip_paths)
    parts = "".join(f"[{i}:v][{i}:a]" for i in range(n))
    filter_complex = f"{parts}concat=n={n}:v=1:a=1[outv][outa]"
    cmd += [
        "-filter_complex", filter_complex,
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-c:a", "aac",
        "-movflags", "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------------------
# 4. Clip
# ---------------------------------------------------------------------------
def get_resolution(video_path: Path):
    proc = subprocess.run(
        [FFMPEG_BIN, "-i", str(video_path)],
        stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    match = re.search(r"(\d{2,5})x(\d{2,5})", proc.stderr)
    if match:
        return int(match.group(1)), int(match.group(2))
    return 1920, 1080


_FACE_CASCADES = None


def _get_face_cascades():
    """Frontal + profile cascades. Frontal alone misses a lot of real
    footage - interview/podcast framing has people angled toward each other
    rather than straight at the camera, which only the profile cascade
    catches (checked in both left/right directions via a horizontal flip)."""
    global _FACE_CASCADES
    if _FACE_CASCADES is None:
        base = cv2.data.haarcascades  # type: ignore[attr-defined]
        _FACE_CASCADES = (
            cv2.CascadeClassifier(base + "haarcascade_frontalface_default.xml"),
            cv2.CascadeClassifier(base + "haarcascade_profileface.xml"),
        )
    return _FACE_CASCADES


def _detect_faces(gray: np.ndarray, min_size: int):
    frontal, profile = _get_face_cascades()
    candidates = list(frontal.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(min_size, min_size)))
    candidates += list(profile.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(min_size, min_size)))
    flipped = cv2.flip(gray, 1)
    w = gray.shape[1]
    for fx, fy, fw, fh in profile.detectMultiScale(flipped, scaleFactor=1.1, minNeighbors=4, minSize=(min_size, min_size)):
        candidates.append((w - fx - fw, fy, fw, fh))  # mirror x back to the unflipped frame
    return candidates


_MIN_FACE_FRAC = 0.08  # a detection narrower than this fraction of frame width is a
                        # facecam-overlay-sized face (e.g. gameplay commentary), not the main subject


def track_face_x(video_path: Path, start: float, end: float, sample_fps: float = 3.0):
    """Samples the highlight window and returns [(t_relative, center_x_frac)].
    When multiple faces are detected, prefers whichever is closest to the
    previous pick (identity continuity) rather than always the largest -
    otherwise a two-person shot can flicker between faces frame to frame,
    which is what made the old tracking look choppy. A tiny (facecam-sized)
    detection is ignored entirely and resolves to frame-center instead -
    the "standard POV" look for gameplay commentary, where the only face
    on screen is a small webcam overlay, not the actual subject."""
    cap = cv2.VideoCapture(str(video_path))
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    cap.set(cv2.CAP_PROP_POS_MSEC, start * 1000)
    track = []
    prev_x = None
    # Seek once, then decode forward sequentially (see asd_model/infer.py
    # for why: re-seeking before every read is ~25x slower on AV1 source).
    native_idx = 0
    t = start
    step = 1.0 / sample_fps
    while t < end:
        target_native = round((t - start) * src_fps)
        ok = True
        while native_idx < target_native:
            ok = cap.grab()
            if not ok:
                break
            native_idx += 1
        if not ok:
            break
        ok, frame = cap.read()
        if not ok:
            break
        native_idx += 1
        h, w = frame.shape[:2]
        work_w = min(w, 480)  # don't downscale low-res sources further than they already are
        small = cv2.resize(frame, (work_w, int(work_w * h / w))) if work_w < w else frame
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        sw = small.shape[1]
        faces = [f for f in _detect_faces(gray, max(20, work_w // 20)) if f[2] >= _MIN_FACE_FRAC * sw]
        if faces:
            if prev_x is None:
                fx, _, fw, _ = max(faces, key=lambda f: f[2] * f[3])
            else:
                anchor = prev_x
                fx, _, fw, _ = min(faces, key=lambda f: abs((f[0] + f[2] / 2) / sw - anchor))
            x_frac = (fx + fw / 2) / sw
            track.append((t - start, x_frac))
            prev_x = x_frac
        else:
            track.append((t - start, None))  # no face: smooth_face_track decides (hold, then drift)
        t += step
    cap.release()
    if not any(x is not None for _, x in track):
        return []  # no faces at all - caller uses a static center crop
    return track


def _track_smart_crop_x(video_path: Path, start: float, end: float):
    """Finds who's actually SPEAKING (not just whichever face is biggest or
    closest to the last pick) using a real trained active-speaker-detection
    model (audio/lip-sync correlation - see asd_model/infer.py), which is
    what actually fixes tracking the wrong person in multi-person footage.
    Falls back to the plain face-position tracker if the model errors out
    or finds nothing (e.g. no faces at all)."""
    try:
        from asd_model.infer import track_active_speaker_x
        track = track_active_speaker_x(video_path, start, end)
        if track:
            return track
    except Exception as e:
        print(f"Active-speaker detection failed ({e}) - falling back to plain face tracking")
    return track_face_x(video_path, start, end)


# Crop-motion tuning. Everything is in SECONDS or frame-width fractions, so
# the pan behaves identically whether the track came from the 25 samples/s
# active-speaker model or the 3 samples/s Haar fallback (the old per-sample
# alpha made one snap in ~0.2s and the other glide over ~1.7s).
CROP_GRID_FPS = 25.0          # output keyframe rate (the track is resampled onto this grid)
CROP_MEDIAN_SECS = 0.5        # median filter span - kills single stray detections
CROP_PAN_TAU_SECS = 0.6       # low-pass time constant: alpha = 1 - exp(-dt / tau)
CROP_DEAD_ZONE = 0.06         # subject must move > 6% of frame width before the crop re-targets
CROP_MAX_PAN_SPEED = 0.35     # max pan speed, in frame widths per second
CROP_FACELESS_HOLD_SECS = 3.0  # with no face, hold the last position this long...
CROP_CENTER_DRIFT_TAU = 2.5    # ...then drift toward center with this time constant


def smooth_face_track(track: list, duration: float) -> list:
    """Turns a raw [(t, x_frac | None)] track (None = no usable face in
    that sample) into smooth crop keyframes on a uniform CROP_GRID_FPS grid:

    1. Sample-and-hold the raw track onto the grid. A faceless stretch
       HOLDS the last face position (a face briefly turning away or
       dropping a detection no longer yanks the crop to center); only after
       CROP_FACELESS_HOLD_SECS does it ease toward center - the right
       framing for long gameplay/B-roll stretches. A faceless START is
       back-filled from the first face found.
    2. Median filter over CROP_MEDIAN_SECS.
    3. Dead-zone: the target only moves when the subject has moved more
       than CROP_DEAD_ZONE, so small head movements don't cause drift.
    4. Time-constant low-pass toward the target, capped at
       CROP_MAX_PAN_SPEED so a speaker switch is a quick deliberate pan,
       never a jump."""
    dt = 1.0 / CROP_GRID_FPS
    pts = sorted(track, key=lambda p: p[0])
    known = [x for _, x in pts if x is not None]
    if not known or duration <= 0:
        return [(0.0, 0.5), (max(duration, 0.0), 0.5)]
    first_x = known[0]

    n = int(math.ceil(duration / dt)) + 1
    grid_t = [min(i * dt, duration) for i in range(n)]

    # 1. sample-and-hold with faceless hold/drift
    raw = []
    drifting = []  # True where the value is the faceless ease-to-center (bypasses the dead-zone)
    j = 0
    last_x, last_face_t = None, 0.0
    for t in grid_t:
        while j + 1 < len(pts) and pts[j + 1][0] <= t:
            j += 1
        st, sx = pts[j]
        if sx is not None and st <= t:
            last_x, last_face_t = sx, st
            raw.append(sx)
            drifting.append(False)
        elif last_x is None:
            raw.append(first_x)
            drifting.append(False)
        else:
            gap = t - last_face_t
            if gap <= CROP_FACELESS_HOLD_SECS:
                raw.append(last_x)
                drifting.append(False)
            else:
                k = math.exp(-(gap - CROP_FACELESS_HOLD_SECS) / CROP_CENTER_DRIFT_TAU)
                raw.append(0.5 + (last_x - 0.5) * k)
                drifting.append(True)

    # 2. median filter (window in seconds -> odd sample count)
    half = max(0, int(round(CROP_MEDIAN_SECS / dt)) // 2)
    med = [float(np.median(raw[max(0, i - half):i + half + 1])) for i in range(n)] if half else raw

    # 3 + 4. dead-zone target, time-constant low-pass, pan speed cap
    alpha = 1.0 - math.exp(-dt / CROP_PAN_TAU_SECS)
    max_step = CROP_MAX_PAN_SPEED * dt
    target = pos = med[0]
    out = []
    for t, x, drift in zip(grid_t, med, drifting):
        if drift or abs(x - target) > CROP_DEAD_ZONE:
            target = x
        step = alpha * (target - pos)
        pos += max(-max_step, min(max_step, step))
        out.append((t, pos))
    return out


def build_sendcmd_file(keyframes: list, crop_w: int, iw: int, path: Path):
    lines = []
    for t, x_frac in keyframes:
        x_px = int(max(0, min(iw - crop_w, round(x_frac * iw - crop_w / 2))))
        lines.append(f"{t:.3f} crop x {x_px};")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def clip_video(video_path: Path, start: float, end: float, out_path: Path,
                vertical: bool = False, vertical_mode: str = "smart"):
    duration = end - start
    vf = None
    if vertical and vertical_mode in ("crop", "smart"):
        iw, ih = get_resolution(video_path)
        if iw * 16 <= ih * 9:
            # source is taller than 9:16 - constrain by width instead (rare)
            crop_w = (iw // 32) * 32
            crop_h = crop_w * 16 // 9
        else:
            # normal case: landscape source, crop the sides, keep full height.
            # Rounding to a multiple of 32 (not just "even") keeps crop_w:crop_h
            # EXACTLY 9:16, not just approximately - approximate ratios force
            # ffmpeg to inject a corrective non-square pixel aspect ratio when
            # scaled to a fixed 1080x1920, which some players mishandle.
            crop_h = (ih // 32) * 32
            crop_w = crop_h * 9 // 16

        track = _track_smart_crop_x(video_path, start, end) if vertical_mode == "smart" else []
        if track:
            print(f"Smart crop: tracking face across {len(track)} samples")
            keyframes = smooth_face_track(track, duration)
            sendcmd_path = out_path.with_suffix(".facecmd.txt")
            build_sendcmd_file(keyframes, crop_w, iw, sendcmd_path)
            sendcmd_str = str(sendcmd_path).replace("\\", "\\\\").replace("'", r"\'")
            vf = (
                f"sendcmd=f='{sendcmd_str}',"
                f"crop={crop_w}:{crop_h}:{(iw - crop_w) // 2}:{(ih - crop_h) // 2},"
                f"scale=1080:1920:flags=lanczos,unsharp=5:5:0.8:5:5:0.0,format=yuv420p"
            )
        else:
            if vertical_mode == "smart":
                print("Smart crop: no face detected, falling back to a static center crop")
            vf = (
                f"crop={crop_w}:{crop_h}:{(iw - crop_w) // 2}:{(ih - crop_h) // 2},"
                "scale=1080:1920:flags=lanczos,unsharp=5:5:0.8:5:5:0.0"
            )
    elif vertical:
        # blur mode: letterbox the full original frame (nothing cropped out)
        # over a blurred, zoomed-in copy of itself filling the 9:16 canvas -
        # the standard "TikTok repost" look for widescreen source video.
        vf = (
            "split=2[bg][fg];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
            "crop=1080:1920,boxblur=40:20,eq=brightness=-0.08[bgblur];"
            "[fg]scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos,"
            "unsharp=5:5:0.8:5:5:0.0[fgscaled];"
            "[bgblur][fgscaled]overlay=(W-w)/2:(H-h)/2,format=yuv420p"
        )

    cmd = [FFMPEG_BIN, "-y", "-ss", f"{start:.3f}", "-i", str(video_path), "-t", f"{duration:.3f}"]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac",
            "-movflags", "+faststart", str(out_path)]

    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------------------
# 5. Build plain rolling subtitles - rendered as PNG frames with Pillow and
#    composited onto the clip with one ffmpeg overlay. Uniform white text,
#    one size, no color cycling, no emoji, no caps/punctuation flourishes.
# ---------------------------------------------------------------------------
NORMAL_COLOR = (255, 255, 255, 255)    # white text, classic unobtrusive caption look
OUTLINE_COLOR = (0, 0, 0, 255)         # thin black outline for legibility over any footage - no background box


def _measure(draw, text: str, font) -> tuple:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1], bbox


def _wrap_words(draw, words: list, font, max_width: int) -> list:
    """Greedily wraps whole words onto lines no wider than max_width."""
    space_w, _, _ = _measure(draw, " ", font)
    lines, current, current_w = [], [], 0
    for word in words:
        word_w, _, _ = _measure(draw, word, font)
        extra = space_w if current else 0
        if current and current_w + extra + word_w > max_width:
            lines.append(current)
            current, current_w = [], 0
            extra = 0
        current.append(word)
        current_w += extra + word_w
    if current:
        lines.append(current)
    return lines


def _draw_plain_lines(draw, lines: list, width: int, height: int, anchor: str, margin: int, font, font_size: int):
    """Draws wrapped lines directly over the footage - no background box,
    just plain white text with a thin black outline for legibility against
    any footage (the classic, unobtrusive caption look). anchor='top'|'bottom'
    anchors that edge at `margin` px and grows the block inward, so a
    caption that wraps to many lines can't run off-frame."""
    if not lines:
        return
    ascent, descent = font.getmetrics()
    line_height = ascent + descent
    line_gap = int(font_size * 0.25)
    stroke_width = max(2, font_size // 14)

    line_texts = [" ".join(words) for words in lines]
    line_widths = [draw.textlength(t, font=font) for t in line_texts]
    block_h = line_height * len(lines) + line_gap * (len(lines) - 1)
    y = margin if anchor == "top" else height - margin - block_h

    for text, w in zip(line_texts, line_widths):
        x = (width - w) / 2
        draw.text((x, y), text, font=font, fill=NORMAL_COLOR, stroke_width=stroke_width, stroke_fill=OUTLINE_COLOR)
        y += line_height + line_gap


def _draw_title_card(draw, title: str, width: int, height: int):
    """Draws the on-screen text hook: black text on a white rounded box near
    the top of the frame - the standard short-form title-card look, kept
    below the top ~10% that TikTok/Reels cover with their own UI."""
    font_size = max(24, height // 22)
    font = _get_text_font(font_size)
    lines = _wrap_words(draw, title.split(), font, int(width * 0.8))
    ascent, descent = font.getmetrics()
    line_height = ascent + descent
    line_gap = int(font_size * 0.15)
    pad = int(font_size * 0.4)
    line_texts = [" ".join(ws) for ws in lines]
    block_w = max(draw.textlength(t, font=font) for t in line_texts)
    block_h = line_height * len(lines) + line_gap * (len(lines) - 1)
    top = int(height * 0.13)
    left = (width - block_w) / 2
    draw.rounded_rectangle((left - pad, top - pad, left + block_w + pad, top + block_h + pad),
                           radius=pad, fill=(255, 255, 255, 240))
    y = top
    for t in line_texts:
        draw.text(((width - draw.textlength(t, font=font)) / 2, y), t, font=font, fill=(0, 0, 0, 255))
        y += line_height + line_gap


def render_subtitle_frame(width: int, height: int, group: list | None, font_size: int,
                          title: str | None = None) -> Image.Image:
    """One frame's worth of the rolling subtitle: the current few-word group,
    plain and uniform - no per-word highlighting - plus the on-screen text
    hook if one is showing at this point."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if title:
        _draw_title_card(draw, title, width, height)
    if not group:
        return img

    font = _get_text_font(font_size)
    lines = _wrap_words(draw, group, font, int(width * 0.9))
    _draw_plain_lines(draw, lines, width, height, "bottom", int(height * 0.08), font, font_size)
    return img


def render_caption_overlay(words: list, clip_start: float, clip_end: float, width: int, height: int,
                            frame_dir: Path, group_size: int = 3, title: str | None = None,
                            title_until: float = 0.0) -> Path:
    """Renders one transparent PNG per group of words and writes an ffmpeg
    concat list for them. `title` (the on-screen text hook) is drawn on
    every frame for the first `title_until` seconds. Returns the path to
    that list."""
    font_size = max(22, height // 20)  # nonchalant, not obstructing
    clip_duration = clip_end - clip_start

    rel_words = []
    for w in words:
        s = w["start"] - clip_start
        e = w["end"] - clip_start
        if e <= 0 or s >= clip_duration:
            continue
        rel_words.append({"word": w["word"], "start": max(0.0, s), "end": min(clip_duration, e)})

    # (start, end, group-or-None) states, contiguous across the whole clip -
    # a leading/trailing gap just means no caption. One state per GROUP (not
    # per word), since there's no per-word visual difference to animate.
    states = []
    if rel_words and rel_words[0]["start"] > 0:
        states.append((0.0, rel_words[0]["start"], None))
    for gi in range(0, len(rel_words), group_size):
        group = rel_words[gi:gi + group_size]
        states.append((group[0]["start"], group[-1]["end"], [w["word"] for w in group]))
    if rel_words and rel_words[-1]["end"] < clip_duration:
        states.append((rel_words[-1]["end"], clip_duration, None))
    if not states:
        states = [(0.0, clip_duration, None)]

    # Split whichever state straddles the moment the title card disappears,
    # so it shows for exactly title_until seconds rather than until the
    # next word group happens to change.
    if title and 0 < title_until < clip_duration:
        split = []
        for s, e, g in states:
            if s < title_until < e:
                split += [(s, title_until, g), (title_until, e, g)]
            else:
                split.append((s, e, g))
        states = split

    list_path = frame_dir / "frames.txt"
    last_name = ""
    with open(list_path, "w", encoding="utf-8") as f:
        for idx, (start_t, end_t, group) in enumerate(states):
            show_title = title if start_t < title_until else None
            img = render_subtitle_frame(width, height, group, font_size, show_title)
            png_path = frame_dir / f"{idx:04d}.png"
            img.save(png_path)
            duration = max(0.02, end_t - start_t)
            f.write(f"file '{png_path.name}'\nduration {duration:.3f}\n")
            last_name = png_path.name
        # concat demuxer needs the last file repeated without a duration line
        f.write(f"file '{last_name}'\n")

    return list_path


def burn_captions(clip_path: Path, frames_list: Path, out_path: Path):
    cmd = [
        FFMPEG_BIN, "-y", "-i", str(clip_path),
        "-f", "concat", "-safe", "0", "-i", str(frames_list),
        "-filter_complex", "[1:v]format=rgba[ovl];[0:v][ovl]overlay=format=auto,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)


def _render_segment(video_path: Path, start: float, end: float, seg_words: list,
                     out_path: Path, args, title: str | None = None, title_until: float = 0.0):
    """Clips [start, end] from video_path and (optionally) burns rolling
    subtitles and the on-screen text hook onto it, writing the result to
    out_path. Used for both the hook teaser and the main highlight body,
    since they're rendered independently and then concatenated. Temp files
    are named after out_path itself (e.g. <id>_body_1_raw.mp4), which is
    already unique per segment."""
    raw_clip = out_path.with_name(out_path.stem + "_raw.mp4")
    facecmd = raw_clip.with_suffix(".facecmd.txt")
    print("== Clipping video ==")
    clip_video(video_path, start, end, raw_clip, vertical=args.vertical, vertical_mode=args.vertical_mode)

    if args.subtitles or (title and title_until > 0):
        print("== Burning subtitles ==")
        width, height = get_resolution(raw_clip)
        frame_dir = out_path.with_name(out_path.stem + "_frames")
        frame_dir.mkdir(exist_ok=True)
        frames_list = render_caption_overlay(seg_words if args.subtitles else [], start, end, width, height,
                                             frame_dir, args.subtitle_group_size, title, title_until)
        burn_captions(raw_clip, frames_list, out_path)
        if not args.keep_temp:
            shutil.rmtree(frame_dir, ignore_errors=True)
            raw_clip.unlink(missing_ok=True)
    else:
        raw_clip.rename(out_path)

    if not args.keep_temp:
        facecmd.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def _process_highlight(idx: int, total: int, video_path: Path, highlight: tuple,
                        hook: tuple | None, args, stem: str, n_workers: int,
                        campaign: dict | None = None, video_title: str = "",
                        out_dir: Path = OUTPUT_DIR):
    """Renders one highlight (hook + body, or just the body) end to end and
    returns (idx, final_path). Runs in its own process - highlights are
    independent given the same source video, so num_clips of them can be
    rendered concurrently instead of one at a time, which is where most of
    a multi-clip run's wall time goes (each involves its own face-tracking
    pass, the single most CPU-heavy step)."""
    import cv2 as _cv2
    import torch as _torch
    threads = max(1, (os.cpu_count() or 4) // max(1, n_workers))
    _torch.set_num_threads(threads)
    _cv2.setNumThreads(threads)

    # Test hook: CLIP_TEST_FAIL_CLIPS="2,4" makes those clips fail on purpose,
    # to exercise the partial-failure path end to end. Unset in normal use.
    if str(idx) in os.environ.get("CLIP_TEST_FAIL_CLIPS", "").split(","):
        raise RuntimeError(f"simulated failure for clip {idx} (CLIP_TEST_FAIL_CLIPS)")

    start, end, highlight_words = highlight
    suffix = f"_{idx}" if total > 1 else ""
    print(f"\n--- Clip {idx}/{total}: {start:.1f}s -> {end:.1f}s ({end - start:.1f}s) ---")

    final_path = out_dir / f"{stem}_final{suffix}.mp4"

    # The text hook stays up for at least HOOK_TEXT_SECONDS of the final
    # video: across the whole spoken teaser, carrying over into the body if
    # the teaser was shorter than that.
    title = hook["text"] if hook else None
    span = hook["span"] if hook else None

    if span is not None:
        hstart, hend, hook_words = span
        print(f"Clip {idx}/{total}: hook {hstart:.1f}s -> {hend:.1f}s ({hend - hstart:.1f}s)")

        hook_path = out_dir / f"{stem}_hook{suffix}.mp4"
        body_path = out_dir / f"{stem}_body{suffix}.mp4"
        _render_segment(video_path, hstart, hend, hook_words, hook_path, args, title, hend - hstart)
        _render_segment(video_path, start, end, highlight_words, body_path, args,
                        title, HOOK_TEXT_SECONDS - (hend - hstart))

        concat_clips([hook_path, body_path], final_path)
        if not args.keep_temp:
            hook_path.unlink(missing_ok=True)
            body_path.unlink(missing_ok=True)

        total_len = (hend - hstart) + (end - start)
        print(f"Clip {idx}/{total}: total length {total_len:.1f}s")
    else:
        _render_segment(video_path, start, end, highlight_words, final_path, args, title, HOOK_TEXT_SECONDS)

    caption = ""
    if args.captions:
        caption = generate_caption(highlight_words, campaign, video_title)
        final_path.with_suffix(".txt").write_text(caption, encoding="utf-8")

    print(f"=== Clip {idx}/{total} rendered ===")
    return idx, final_path, caption


def _process_moment(idx: int, total: int, video_path: Path, moment: dict, words: list, args, stem: str,
                    n_workers: int, campaign: dict | None, video_title: str, out_dir: Path, credit: str | None,
                    info: dict | None = None):
    """v2: renders one selected moment (render.render_clip) in its own process."""
    import cv2 as _cv2
    import torch as _torch
    import render
    threads = max(1, (os.cpu_count() or 4) // max(1, n_workers))
    _torch.set_num_threads(threads)
    _cv2.setNumThreads(threads)
    if str(idx) in os.environ.get("CLIP_TEST_FAIL_CLIPS", "").split(","):
        raise RuntimeError(f"simulated failure for clip {idx} (CLIP_TEST_FAIL_CLIPS)")
    suffix = f"_{idx}" if total > 1 else ""
    final_path = out_dir / f"{stem}_final{suffix}.mp4"
    print(f"\n--- Clip {idx}/{total}: {moment['start']:.1f}s -> {moment['end']:.1f}s ---")
    info_ = render.render_clip(video_path, moment, words, final_path, layout=args.layout, credit=credit,
                               keep_temp=args.keep_temp, captions=args.subtitles)
    print(f"Clip {idx}/{total}: {info_['duration']:.1f}s, teaser={'yes' if info_['teaser'] else 'no'}, "
          f"title={moment.get('title')!r}")
    caption = ""
    if args.captions:
        caption = generate_caption(moment["words"], campaign, video_title)
        final_path.with_suffix(".txt").write_text(caption, encoding="utf-8")
    _write_clip_meta(final_path, moment, info or {}, args, caption, info_.get("duration"))
    print(f"=== Clip {idx}/{total} rendered ===")
    return idx, final_path, caption


def _source_url(info: dict) -> str | None:
    if info.get("webpage_url"):
        return info["webpage_url"]
    vid = info.get("id")
    return f"https://www.youtube.com/watch?v={vid}" if vid and len(str(vid)) == 11 else None


def _write_clip_meta(final_path: Path, moment: dict, info: dict, args, caption: str, duration):
    """<clip>.meta.json for the tracker (format: hooks/metadata.py)."""
    try:
        import hooks
        hooks.write_metadata(
            final_path, video_type=getattr(args, "video_type", "streamer_clip"), source_url=_source_url(info),
            source_title=info.get("title"), source_channel=info.get("channel") or info.get("uploader"),
            start=round(moment["start"], 2), end=round(moment["end"], 2), peak=moment.get("peak"),
            duration=duration, hook_text=moment.get("title"), hook_version=moment.get("hook_version", "A"),
            hook_variant=moment.get("hook_variant", "default"),
            group_id=f"{info.get('id') or final_path.stem}-{int(moment['start'])}",
            caption=caption, hashtags=re.findall(r"#\w+", caption or ""), ai_generated=False,
            picked_by={"method": moment.get("picked_by") or f"engine {moment.get('engine')}",
                       "score": moment.get("score"), "scores": moment.get("scores") or moment.get("judge"),
                       "reason": moment.get("summary") or (moment.get("judge") or {}).get("summary")},
            extra={"kind": moment.get("kind"), "first_sentence": moment.get("first_sentence"),
                   "engine": moment.get("engine")})
    except Exception as e:  # metadata must never cost the clip
        print(f"(couldn't write clip metadata: {e})")


def _select_v3(args, video_path: Path, info: dict, words: list, required_keywords) -> tuple:
    """hooks.find_moments -> the clip dicts render.render_clip expects."""
    import hooks
    found = hooks.find_moments(words, video_path, info, num=args.num_clips,
                               video_type=args.video_type.replace("_", " "))
    if required_keywords:
        pat = re.compile("|".join(re.escape(k) for k in required_keywords if k.strip()), re.I)
        keep = [m for m in found if pat.search(m["text"])]
        if keep or not found:
            found = keep
        else:
            print("No picked moment mentions the campaign keyword - keeping the picks without it")
    selected = []
    for m in found:
        selected.append({**m, "words": words[m["w0"]:m["w1"] + 1], "teaser": None,
                         "title": m.get("hook_text") if args.hook_text else None,
                         "score": round(m["score"] * 10, 2), "engine": "v3"})
        print(f"Clip {len(selected)}: {m['start']:.1f}-{m['end']:.1f}s peak {m['peak']:.1f}s "
              f"score {m['score']:.2f} | opens: \"{m['first_sentence'][:70]}\" | hook: {m.get('hook_text')!r}")
    return selected, {"engine": "v3", "candidates": found}


def _run_v2(args, video_path: Path, info: dict, words: list, out_dir: Path, campaign: dict | None,
            comment_scores):
    import moments

    video_title = info.get("title") or ""
    credit = info.get("channel") or info.get("uploader")
    required_keywords = campaign.get("required_keywords") if campaign else None
    print(f"== 4/5 Finding top {args.num_clips} highlight(s) ==")
    if args.engine == "v3":
        selected, report = _select_v3(args, video_path, info, words, required_keywords)
    else:
        selected, report = moments.select_clips(words, info, args.num_clips, comment_scores=comment_scores,
                                                required_keywords=required_keywords, want_teaser=args.hook,
                                                want_title=args.hook_text, cache_dir=str(video_path.parent))
    for m in selected:
        m.setdefault("engine", args.engine)
    stem = video_path.stem
    try:
        (out_dir / f"{stem}_selection.json").write_text(
            json.dumps({**report, "clips": selected}, indent=1, default=str), encoding="utf-8")
    except Exception as e:
        print(f"(couldn't save selection report: {e})")
    if not selected:
        reason = ("no moment in this video was strong enough to clip" if report.get("candidates")
                  else report.get("error") or "the moment picker found nothing usable")
        emit_status("shortfall", found=0, requested=args.num_clips, reason=reason)
        raise RuntimeError(f"Couldn't find any clip-worthy moments in this video: {reason}")
    if len(selected) < args.num_clips:
        reason = (f"only {len(selected)} moment(s) scored high enough to be worth posting - fewer, better "
                  "clips beats padding the batch")
        print(f"Only found {len(selected)} of {args.num_clips} requested clip(s): {reason}.")
        emit_status("shortfall", found=len(selected), requested=args.num_clips, reason=reason)

    print("\nClip scores (judge rubric + audience data, 0-100):")
    for rank, (i, m) in enumerate(sorted(enumerate(selected, 1), key=lambda x: -x[1]["score"]), 1):
        print(f"  #{rank}  Clip {i}: {min(100, round(m['score'] * 10))}%")

    n_workers = max(1, min(len(selected), 3))
    print(f"== 5/5 Rendering {len(selected)} clip(s) ({n_workers} at a time) ==")
    results: dict = {}
    failures: dict = {}

    def _record_failure(i: int, err: BaseException):
        msg = f"{type(err).__name__}: {err}".replace("\n", " ")[:400]
        failures[i] = msg
        print(f"\n=== Clip {i}/{len(selected)} FAILED: {msg} ===", flush=True)
        emit_status("clip_failed", clip=i, total=len(selected), error=msg)

    # Only plain metadata goes to the worker processes: the full yt-dlp info
    # dict can hold plugin functions (e.g. the getpot_wpc plugin's) that can't
    # be pickled, which used to make every clip fail.
    slim_info = {k: info.get(k) for k in _INFO_KEYS if info.get(k) is not None} if info else None
    with ProcessPoolExecutor(max_workers=n_workers) as executor:
        futs = {executor.submit(_process_moment, i, len(selected), video_path, m, words, args, stem, n_workers,
                                campaign, video_title, out_dir, credit, slim_info): i
                for i, m in enumerate(selected, 1)}
        for fut in as_completed(futs):
            i = futs[fut]
            try:
                idx, path, caption = fut.result()
                results[idx] = (path, caption)
            except Exception as e:
                _record_failure(i, e)

    final_paths = [results[i] for i in sorted(results)]
    total = len(selected)
    emit_status("summary", succeeded=len(final_paths), failed=len(failures), total=total,
                requested=args.num_clips, output_dir=str(out_dir))
    if not final_paths:
        print(f"\nAll {total} clip(s) failed - nothing was produced.")
        for i, msg in sorted(failures.items()):
            print(f"  Clip {i}: {msg}")
        raise SystemExit(1)
    print(f"\nDone! {len(final_paths)} clip(s):")
    for p, caption in final_paths:
        print(f"  {p}")
        if caption:
            print(f"    caption: {caption}")
    if failures:
        print(f"\n{len(failures)} of {total} clip(s) failed:")
        for i, msg in sorted(failures.items()):
            print(f"  Clip {i}: {msg}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default=None, help="YouTube video URL (omit if using --local-video)")
    parser.add_argument("--local-video", type=str, default=None,
                         help="Path to an already-downloaded video file to use instead of a YouTube URL - "
                              "skips the download step entirely. No YouTube heatmap or comments are "
                              "possible for a local file; every other signal still works.")
    parser.add_argument("--min-duration", type=float, default=30.0,
                         help="Minimum TOTAL clip length in seconds, hook included (default 30 - enough room "
                              "for actual context, not just a punchy fragment)")
    parser.add_argument("--max-duration", type=float, default=45.0,
                         help="Maximum TOTAL clip length in seconds, hook included (default 45 - each clip's "
                              "actual length is chosen within [min, max] to fit just the concentrated engaging "
                              "part, not padded out to the max)")
    parser.add_argument("--whisper-model", default="small",
                         choices=["tiny", "base", "small", "medium", "large"],
                         help="Whisper model size (bigger = more accurate, slower)")
    parser.add_argument("--vertical", action="store_true", help="Reframe output to 9:16 for TikTok")
    parser.add_argument("--vertical-mode", default="smart", choices=["smart", "crop", "blur"],
                         help="smart: face-tracking crop that pans to follow the detected face (default). "
                              "crop: fill the whole 9:16 frame with a fixed center-crop, no face tracking. "
                              "blur: keeps the full frame but letterboxes it over a blurred background")
    parser.add_argument("--subtitles", action=argparse.BooleanOptionalAction, default=True,
                         help="Plain rolling word-by-word subtitles, uniform size and color (default on)")
    parser.add_argument("--subtitle-group-size", type=int, default=3,
                         help="Words shown on screen at once in the rolling subtitles")
    parser.add_argument("--hook", action=argparse.BooleanOptionalAction, default=True,
                         help="Flash-forward teaser: play the clip's own best question / emotional line / bold "
                              "claim first, then the clip from the top. Skipped for any clip with no line good "
                              "enough - never a random loud moment (needs Ollama; default on)")
    parser.add_argument("--hook-max-duration", type=float, default=7.0,
                         help="Longest spoken line (seconds) allowed as the teaser (default 7)")
    parser.add_argument("--hook-text", action=argparse.BooleanOptionalAction, default=True,
                         help="Show a short on-screen text hook (title card) over the first few seconds, "
                              "written by the local LLM from the clip's own transcript (default on)")
    parser.add_argument("--funniness", action=argparse.BooleanOptionalAction, default=True,
                         help="Ask the local LLM to flag funny/weird/surprising moments beyond just loud ones, "
                              "for highlight picking (needs Ollama; auto-starts it; default on)")
    parser.add_argument("--comments", action=argparse.BooleanOptionalAction, default=True,
                         help="Parse the video's own YouTube comments for timestamp mentions (e.g. '2:15 lol') "
                              "as a real-audience-reaction signal for highlight picking (default on)")
    parser.add_argument("--curiosity-gaps", action=argparse.BooleanOptionalAction, default=True,
                         help="Ask the local LLM to find hook/payoff (curiosity gap) pairs - a question or "
                              "tense moment and where it's later resolved - and prefer clips that span that "
                              "arc (default on)")
    parser.add_argument("--captions", action=argparse.BooleanOptionalAction, default=True,
                         help="Auto-draft a posting caption per clip with the local LLM, saved next to the "
                              "clip as a .txt file (default on)")
    parser.add_argument("--campaign-pdf", type=str, default=None,
                         help="Path to a campaign brief PDF (brand-deal / ClipFarm style). Its rules - "
                              "required hashtag, a required on-screen segment/keyword, caption tone, things "
                              "to avoid - are extracted with the local LLM and applied to highlight picking "
                              "and captions. Omit for a plain, unconstrained run.")
    parser.add_argument("--num-clips", type=int, default=5,
                         help="Cut the top N best-scoring, non-overlapping highlights per video (default 5)")
    parser.add_argument("--max-height", type=int, default=1080,
                         help="Max video resolution to download (e.g. 1080, 1440). Higher = bigger download, "
                              "slower to decode/encode")
    parser.add_argument("--engine", default="v3", choices=["v3", "v2", "legacy"],
                         help="v3 (default): multi-signal picker in hooks/ (audio excitement + YouTube Most "
                              "Replayed + transcript cues, then an LLM judge that picks word numbers) and the "
                              "renderer in render.py. v2: the podcast-tuned transcript scan (moments.py). "
                              "legacy: the old loudness/heatmap window picker")
    parser.add_argument("--video-type", default="streamer_clip",
                        help="Label saved in each clip's .meta.json (default streamer_clip)")
    parser.add_argument("--layout", default="full", choices=["full", "podcast", "letterbox"],
                         help="v2 vertical layout. full: face-tracked 9:16 crop, text below the face "
                              "(default). podcast: speaker panel with the headline in a band above it. "
                              "letterbox: whole frame over a blurred background (auto for sources under 720p)")
    parser.add_argument("--keep-temp", action="store_true", help="Keep intermediate files")
    parser.add_argument("--output-dir", type=str, default=None,
                         help="Folder for this run's clips (default: output/<video-id>_<timestamp>/, a new "
                              "folder per run so earlier clips are never overwritten)")
    args = parser.parse_args()
    if not args.url and not args.local_video:
        parser.error("provide either a YouTube url or --local-video PATH")
    if args.url and args.local_video:
        parser.error("provide only one of a YouTube url or --local-video PATH, not both")

    OUTPUT_DIR.mkdir(exist_ok=True)

    if args.local_video:
        print("== 1/5 Using local video file ==")
        video_path, info = load_local_video(Path(args.local_video))
        print(f"Using: {video_path}")
    else:
        import sources

        print("== 1/5 Downloading video ==")
        try:
            video_path, info = download_video(args.url, args.max_height, get_comments=args.comments,
                                              check_info=sources.require_allowed)
        except sources.SourceNotAllowed as e:
            print(f"REFUSED: {e}")
            emit_status("source_not_allowed", message=str(e))
            raise SystemExit(3)
        print(f"Downloaded: {video_path}")

    out_dir = Path(args.output_dir) if args.output_dir else (
        OUTPUT_DIR / f"{video_path.stem}_{time.strftime('%Y%m%d-%H%M%S')}")
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Output folder: {out_dir}")
    emit_status("output_dir", path=str(out_dir))

    src_w, src_h = get_resolution(video_path)
    print(f"Source resolution: {src_w}x{src_h}")
    if src_h < LOW_RES_THRESHOLD:
        msg = f"Source video is only {src_h}p (under {LOW_RES_THRESHOLD}p)."
        if args.engine in ("v2", "v3") and args.layout != "letterbox":
            msg += f" Using the letterbox layout instead of '{args.layout}' (a crop would be a blurry upscale)."
            args.layout = "letterbox"
        elif args.vertical and args.vertical_mode != "blur":
            msg += (f" Switching --vertical-mode from '{args.vertical_mode}' to 'blur' - a 9:16 crop of it "
                    f"would be a ~{1920 / max(1, src_h):.0f}x upscale.")
            args.vertical_mode = "blur"
        loud_warning(msg)
        emit_status("low_res", height=src_h, width=src_w, vertical_mode=args.vertical_mode, message=msg)

    print("== 2/5 Transcribing ==")
    words = transcribe(video_path, args.whisper_model)
    print(f"Transcribed {len(words)} words")

    n_seconds = int(info.get("duration") or words[-1]["end"]) + 1  # type: ignore[union-attr]
    video_title: str = info.get("title") or ""  # type: ignore[union-attr]

    campaign = None
    if args.campaign_pdf:
        print(f"== Reading campaign brief: {args.campaign_pdf} ==")
        try:
            pdf_text = extract_pdf_text(Path(args.campaign_pdf))
            campaign = extract_campaign_rules(pdf_text)
        except Exception as e:
            print(f"Couldn't read campaign PDF ({e}) - continuing without campaign rules")
        if campaign is None:
            print("No usable campaign rules extracted - running unconstrained")
        else:
            (out_dir / f"{video_path.stem}_campaign.json").write_text(
                json.dumps(campaign, indent=2), encoding="utf-8")

    if args.engine in ("v2", "v3"):
        comment_scores = comment_timestamp_scores(info, n_seconds) if args.comments else None  # type: ignore[arg-type]
        _run_v2(args, video_path, info, words, out_dir, campaign, comment_scores)
        return

    funniness = None
    if args.funniness:
        print("== 3/5 Scoring transcript for funny/weird moments ==")
        funniness = llm_funniness_scores(words, n_seconds, info.get("title", ""))  # type: ignore[union-attr]

    comment_scores = None
    if args.comments:
        comment_scores = comment_timestamp_scores(info, n_seconds)  # type: ignore[arg-type]

    curiosity_pairs = []
    if args.curiosity_gaps:
        curiosity_pairs = find_curiosity_gaps(words, n_seconds, video_title)

    # min_main is NOT hook-reduced (unlike max_main) - the hook is
    # additional on top, and word-boundary snapping (_snap_to_words) can trim
    # a candidate window slightly, so this leaves real margin between the
    # body's floor and the user's requested TOTAL floor instead of cutting
    # it exactly at the line, which measurably let a clip land under the
    # floor before this fix.
    min_main = max(5.0, args.min_duration)
    # max_main must reserve room for the WORST-CASE teaser length - hooks
    # are picked after highlights, and a teaser is a whole sentence of up to
    # --hook-max-duration plus choose_hooks' small padding.
    max_hook_reserve = args.hook_max_duration + 0.5 if args.hook else 0.0
    max_main = max(min_main + 1.0, args.max_duration - max_hook_reserve)

    required_keywords = campaign.get("required_keywords") if campaign else None

    print(f"== 4/5 Finding top {args.num_clips} highlight(s) ==")
    highlights, _, shortfall_reason = find_top_highlights(
        video_path, words, info, min_main, max_main,  # type: ignore[arg-type]
        args.num_clips, funniness, comment_scores, required_keywords, curiosity_pairs)
    if not highlights:
        reason = shortfall_reason or "no window of the required length was found"
        emit_status("shortfall", found=0, requested=args.num_clips, reason=reason)
        raise RuntimeError(f"Couldn't find any highlight windows in this video: {reason}")
    if len(highlights) < args.num_clips:
        reason = shortfall_reason or "not enough non-overlapping room"
        print(f"Only found room for {len(highlights)} of {args.num_clips} requested clip(s): {reason}.")
        emit_status("shortfall", found=len(highlights), requested=args.num_clips, reason=reason)

    hooks = ([None] * len(highlights) if not (args.hook or args.hook_text) else
             choose_hooks(words, highlights, video_title, spoken=args.hook, text=args.hook_text,
                          max_spoken_len=args.hook_max_duration))

    stem = video_path.stem
    n_workers = max(1, min(len(highlights), 4))
    print(f"== 5/5 Rendering {len(highlights)} clip(s) ({n_workers} at a time) ==")

    # Fail-safe: each clip is independent, so one clip's ffmpeg/tracking
    # error must not throw away the others. Failures are logged and
    # reported; the run succeeds (exit 0) if at least one clip was made.
    results: dict = {}
    failures: dict = {}

    def _record_failure(i: int, err: BaseException):
        msg = f"{type(err).__name__}: {err}".replace("\n", " ")[:400]
        failures[i] = msg
        print(f"\n=== Clip {i}/{len(highlights)} FAILED: {msg} ===", flush=True)
        emit_status("clip_failed", clip=i, total=len(highlights), error=msg)

    if n_workers > 1:
        with ProcessPoolExecutor(max_workers=n_workers) as executor:
            future_to_idx = {
                executor.submit(_process_highlight, i, len(highlights), video_path,
                                 highlight, hooks[i - 1], args, stem, n_workers, campaign, video_title,
                                 out_dir): i
                for i, highlight in enumerate(highlights, 1)
            }
            for fut in as_completed(future_to_idx):
                i = future_to_idx[fut]
                try:
                    idx, path, caption = fut.result()
                    results[idx] = (path, caption)
                except Exception as e:  # includes BrokenProcessPool if a worker died outright
                    _record_failure(i, e)
    else:
        try:
            idx, path, caption = _process_highlight(1, 1, video_path, highlights[0], hooks[0], args, stem, 1,
                                                      campaign, video_title, out_dir)
            results[idx] = (path, caption)
        except Exception as e:
            _record_failure(1, e)

    final_paths = [results[i] for i in sorted(results)]
    total = len(highlights)
    emit_status("summary", succeeded=len(final_paths), failed=len(failures), total=total,
                requested=args.num_clips, output_dir=str(out_dir))

    if not final_paths:
        print(f"\nAll {total} clip(s) failed - nothing was produced.")
        for i, msg in sorted(failures.items()):
            print(f"  Clip {i}: {msg}")
        raise SystemExit(1)

    print(f"\nDone! {len(final_paths)} clip(s):")
    for p, caption in final_paths:
        print(f"  {p}")
        if caption:
            print(f"    caption: {caption}")
    if failures:
        print(f"\n{len(failures)} of {total} clip(s) failed:")
        for i, msg in sorted(failures.items()):
            print(f"  Clip {i}: {msg}")


if __name__ == "__main__":
    main()
