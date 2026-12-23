"""
Finds short (about 5-14s) ranking-worthy moments in one source video and
scores them.

Reuses the existing building blocks instead of the podcast clip picker
(moments.select_clips makes 18-75s talking clips, and a ranking entry is a
short burst):
  - clip.audio_energy_scores   loudness per second (reactions, screams, crowds)
  - moments.audience_curve     YouTube "Most Replayed" (+ timestamped comments)
  - moments.build_sentences    Whisper sentences, so cuts land on whole lines
  - moments._llm_json          the local LLM (Ollama) to judge each moment

How a candidate is found:
  1. Per second, "spike" = how much louder it is than the 30s around it,
     mixed with the Most Replayed curve when YouTube has one.
  2. The strongest peaks (at least 12s apart) become candidates. Each
     window ends a beat after the peak (or at the end of the line being
     said) and starts about 8s earlier, on a sentence start.
  3. The LLM reads each window's transcript plus the topic and scores how
     intense / funny / shocking it is, how well it fits the topic, and
     whether it makes sense alone. It also writes the 1-4 word board label.
  4. Final score = LLM judgment + loudness spike + Most Replayed.

Action videos (little talking, e.g. sports fails) work differently, because
the moment is what you see: the source is split at its real cuts (looking
only at the picture area), and the vision AI looks at ~1 frame a second of
each clip to say where the build-up starts, where the fail happens and when
it has settled. Clips where nothing happens are dropped.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import clip as core  # noqa: E402
import moments  # noqa: E402

JUDGE_MODELS = ["gemma3:12b", "qwen3:14b", "llama3.2:3b"]

MIN_S, TARGET_S, MAX_S = 5.0, 9.0, 14.0
PEAK_GAP_S = 12.0
SHORT_SOURCE_S = 16.0      # an uploaded clip this short is one candidate as-is

_JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "intensity": {"type": "integer"},
        "topic_fit": {"type": "integer"},
        "standalone": {"type": "integer"},
        "label": {"type": "string"},
        "summary": {"type": "string"},
    },
    "required": ["intensity", "topic_fit", "standalone", "label", "summary"],
}


def _smooth(x: np.ndarray, k: int) -> np.ndarray:
    if len(x) < k:
        return x
    return np.convolve(x, np.ones(k) / k, mode="same")


def spike_curve(energy: np.ndarray) -> np.ndarray:
    """0..1 per second: loudness relative to its own surroundings, so a
    sudden scream in a quiet stream beats a constantly loud music video."""
    n = len(energy)
    if n == 0:
        return energy
    e = _smooth(energy, 2)
    base = np.array([np.median(energy[max(0, i - 15):i + 15]) for i in range(n)])
    spike = np.clip(e - base, 0, None)
    s = 0.65 * (spike / spike.max() if spike.max() > 0 else spike) + 0.35 * e
    return s / s.max() if s.max() > 0 else s


def _peaks(curve: np.ndarray, k: int, gap: float) -> list:
    order = np.argsort(-curve)
    out = []
    for i in order:
        if len(out) >= k:
            break
        if curve[i] <= 0:
            break
        if all(abs(int(i) - p) >= gap for p in out):
            out.append(int(i))
    return out


def extend_to_answer(start: float, end: float, sents: list, duration: float) -> tuple:
    """If the moment ends on a question, the answer is the joke: run on
    through the next line (the answer), up to MAX_S, moving the start
    later if needed."""
    last = None
    for s in sents:
        if s["start"] < end and s["end"] <= end + 0.5:
            last = s
    if not last or not last["text"].rstrip().endswith("?"):
        return start, end
    nxt = [s for s in sents if s["start"] >= last["end"] - 0.05]
    if not nxt or nxt[0]["start"] - last["end"] > 3.0:
        return start, end
    new_end = min(duration, nxt[0]["end"] + 0.6)        # the answer plus a beat for the reaction
    if len(nxt) > 1 and nxt[1]["start"] - nxt[0]["end"] < 0.8 and nxt[1]["end"] + 0.6 - start <= MAX_S \
            and len(nxt[0]["text"].split()) <= 3:
        new_end = min(duration, nxt[1]["end"] + 0.6)    # a one-word answer often gets a follow-up line
    if new_end - start > MAX_S:
        later = [s["start"] for s in sents if start < s["start"] <= last["start"] and new_end - s["start"] >= MIN_S]
        start = max(later) - 0.1 if later else new_end - MAX_S
        if new_end - start > MAX_S:
            start = new_end - MAX_S
    return round(start, 2), round(new_end, 2)


def _window(peak: int, sents: list, words: list, duration: float) -> tuple:
    """Cut around a peak: end shortly after it (finishing the line being
    said), start ~TARGET_S earlier on a sentence start."""
    end = min(duration, peak + 2.5)
    for s in sents:  # finish the sentence that's running at the end, if it ends soon
        if s["start"] <= end <= s["end"] and s["end"] - end <= 3.5:
            end = min(duration, s["end"] + 0.35)
            break
    start = max(0.0, end - TARGET_S)
    # snap the start to the nearest sentence start that keeps MIN_S..MAX_S
    best = None
    for s in sents:
        L = end - s["start"]
        if MIN_S <= L <= MAX_S:
            d = abs(s["start"] - start)
            if best is None or d < best[0]:
                best = (d, s["start"])
    if best and best[0] <= 3.5:
        start = max(0.0, best[1] - 0.1)
    return extend_to_answer(round(start, 2), round(end, 2), sents, duration)


VIS_FPS = 10
CUT_GAP_S = 0.7            # cuts closer than this are one transition (a wipe / graphic), not separate clips


def _active_crop(video: Path) -> str:
    """ffmpeg crop for the part of the frame that's actually video: drops the
    black side/top bars a vertical clip gets inside a 16:9 upload. Uses the
    median over time, so a full-width transition graphic doesn't count."""
    import subprocess
    p = subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-i", str(video), "-vf",
                        "fps=2,scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True, timeout=600)
    a = np.frombuffer(p.stdout, dtype=np.uint8)
    k = len(a) // (160 * 90)
    if k == 0:
        return ""
    a = a[:k * 160 * 90].reshape(k, 90, 160)
    colmax = np.median(a.max(axis=1), axis=0)
    rowmax = np.median(a.max(axis=2), axis=0)
    cols, rows = np.where(colmax > 30)[0], np.where(rowmax > 30)[0]
    if len(cols) < 16 or len(rows) < 9:
        return ""
    x0, x1, y0, y1 = cols[0] / 160, (cols[-1] + 1) / 160, rows[0] / 90, (rows[-1] + 1) / 90
    if x1 - x0 > 0.95 and y1 - y0 > 0.95:
        return ""
    return f"crop=iw*{x1 - x0:.4f}:ih*{y1 - y0:.4f}:iw*{x0:.4f}:ih*{y0:.4f},"


def merge_cuts(times: list, gap: float = CUT_GAP_S) -> list:
    """Groups cut times that sit close together (a transition graphic flashes
    several 'cuts' in a row) into (first, last) zones."""
    zones = []
    for t in sorted(times):
        if zones and t - zones[-1][1] <= gap:
            zones[-1][1] = t
        else:
            zones.append([t, t])
    return [(round(a, 2), round(b, 2)) for a, b in zones]


def shots_from_zones(zones: list, duration: float, min_len: float = 2.0) -> list:
    """The pieces of video between cut zones, as (start, end). A zone longer
    than a single cut is a transition graphic and belongs to no shot."""
    out, a = [], 0.0
    for z0, z1 in zones:
        if z0 - a >= min_len:
            out.append((round(a, 2), round(z0 - 0.05, 2)))
        a = z1 + (0.15 if z1 > z0 else 0.0)
    if duration - a >= min_len:
        out.append((round(a, 2), round(duration, 2)))
    return out


def visual_profile(video: Path) -> dict:
    """Cuts, motion and colors, looking only at the real picture area (black
    bars and fixed overlay text otherwise hide cuts: a soccer compilation with
    ~12 clips showed just 1 cut). Cached next to the video.
        cuts:   cut times (s)
        motion: picture change per 1/VIS_FPS s
        colors: per 1/VIS_FPS s, a 24-number color mix (8 levels each of R, G, B)"""
    import json
    import subprocess
    cache = video.with_name(video.stem + ".vis2.json")
    if cache.exists():
        try:
            return json.loads(cache.read_text())
        except Exception:
            pass
    S = 64
    p = subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-i", str(video), "-vf",
                        f"fps={VIS_FPS},{_active_crop(video)}scale={S}:{S}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                       capture_output=True, timeout=3600)
    raw = np.frombuffer(p.stdout, dtype=np.uint8)
    k = len(raw) // (S * S * 3)
    out = {"cuts": [], "motion": [], "colors": []}
    if k >= 3:
        rgb = raw[:k * S * S * 3].reshape(k, S, S, 3)
        f = rgb.mean(axis=3).astype(np.int16)
        d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))
        hist = np.array([np.bincount(x.ravel() >> 4, minlength=16) / x.size for x in f.astype(np.uint8)])
        hd = np.abs(np.diff(hist, axis=0)).sum(axis=1)
        med = np.array([np.median(d[max(0, i - 10):i + 10]) for i in range(len(d))])
        cuts = [(i + 1) / VIS_FPS for i in range(len(d)) if (d[i] / (med[i] + 1) > 3 and d[i] > 12) or hd[i] > 0.5]
        colors = np.concatenate([np.stack([np.bincount(fr[..., c].ravel() >> 5, minlength=8) for fr in rgb]) / (S * S)
                                 for c in range(3)], axis=1)
        out = {"cuts": [round(c, 2) for c in cuts], "motion": [round(float(x), 2) for x in d],
               "colors": np.round(colors, 3).tolist()}
    try:
        cache.write_text(json.dumps(out))
    except OSError:
        pass
    return out


def color_similarity(colors: list, t_end: float, t_start: float, span: float = 0.5) -> float:
    """0..1: how alike the colors are just before t_end and just after t_start
    (1 = same scene). Same camera angle or the same place keeps its colors;
    the next clip of a compilation almost never does."""
    if not colors:
        return 0.0
    c = np.asarray(colors)
    i0, i1 = int(t_end * VIS_FPS), int(t_start * VIS_FPS)
    n = max(1, int(span * VIS_FPS))
    a = c[max(0, i0 - n):max(1, i0)]
    b = c[min(len(c) - 1, i1):min(len(c), i1 + n)]
    if len(a) == 0 or len(b) == 0:
        return 0.0
    a, b = a.mean(axis=0), b.mean(axis=0)
    return float(np.minimum(a, b).sum() / 3.0)


def clip_cuts(video: Path) -> list:
    """Hard cuts in the source (where one clip of a compilation ends and the
    next begins): one time per cut zone, at its start."""
    return [z0 for z0, _ in merge_cuts(visual_profile(video)["cuts"])]


def inside_one_clip(a: float, b: float, peak: float, cuts: list) -> tuple:
    """Shrinks [a, b] so it doesn't cross a hard cut: keeps the piece
    holding the peak. A piece that starts on a cut starts right on the
    action, which is what the examples do."""
    before = [c for c in cuts if a + 0.3 < c <= peak + 0.3]
    after = [c for c in cuts if peak + 0.3 < c < b - 0.3]
    if before:
        a = before[-1] + 0.04
    if after:
        b = after[0] - 0.04
    return round(a, 2), round(b, 2)


def _text_in(words: list, a: float, b: float) -> str:
    return " ".join(w["word"].strip() for w in words if a - 0.05 <= w["start"] < b).strip()


VISION_MODELS = ("gemma3",)      # local models that can look at frames


def _frames_b64(video: Path, times: list) -> list:
    import base64
    import subprocess
    out = []
    for t in times:
        p = subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-ss", f"{max(0.0, t):.2f}", "-i", str(video),
                            "-frames:v", "1", "-vf", "scale=512:-2", "-f", "image2", "-c:v", "mjpeg", "-"],
                           capture_output=True, timeout=60)
        if p.stdout:
            out.append(base64.b64encode(p.stdout).decode())
    return out


_vision_failures = {"n": 0}


def _vision_json(prompt: str, images: list, schema: dict, model: str) -> dict | None:
    """Returns None on failure; after 2 failures in a row the caller stops
    sending frames (text-only judging) instead of waiting on a stuck AI."""
    import json
    import urllib.request
    body = {"model": model, "stream": False, "format": schema,
            "options": {"num_predict": 300, "temperature": 0.2},  # default context: shares the copy other sessions have loaded
            "messages": [{"role": "user", "content": prompt, "images": images}]}
    for attempt in range(2):
        try:
            req = urllib.request.Request(f"{core.OLLAMA_HOST}/api/chat", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=150) as r:
                out = json.loads(json.loads(r.read())["message"]["content"] or "{}")
                _vision_failures["n"] = 0
                return out
        except Exception as e:
            print(f"  (vision call failed: {e}{' - retrying' if attempt == 0 else ''})")
    _vision_failures["n"] += 1
    return None


def _judge(topic: str, title: str, before: str, text: str, after: str, model: str,
           images: list | None = None) -> dict | None:
    look = ("You also get 3 frames from the moment, in order (start, the loudest point, the end). "
            "Judge what you SEE as much as what is said.\n" if images else "")
    prompt = (look + 
        f"You are picking moments for a TikTok countdown video titled \"{topic}\".\n"
        f"Source video: \"{title}\".\n\n"
        "Below is the transcript of ONE short moment (5-14 seconds), with a little context. "
        "The moment was found because the audio suddenly got loud (a reaction, scream, crowd, crash) "
        "or viewers replayed it a lot, so a short or empty transcript can still be a great visual moment.\n\n"
        f"CONTEXT BEFORE: {before or '(nothing)'}\n"
        f"THE MOMENT: {text or '(no speech - just sound/action)'}\n"
        f"CONTEXT AFTER: {after or '(nothing)'}\n\n"
        "Score 0-10:\n"
        "- intensity: how crazy, funny, shocking or impressive it is (10 = people replay it)\n"
        f"- topic_fit: how well it fits \"{topic}\"\n"
        "- standalone: does it make sense with no context (10 = instantly clear)\n"
        "Then write:\n"
        "- label: a 2-4 word name for the moment (never a single word or sound), like the examples \"NOW PULL\", \"Is he dead?\", "
        "\"not happening\", \"Peanuts incident\", \"Honey Calm Down\". Prefer a short quote or the "
        "punchline from the moment. No swear words. You may end it with ONE fitting emoji (😭 💀 😂 🔥 😳 🥀). No hashtags.\n"
        "- summary: one plain sentence saying what visibly happens.\n"
        "Be strict: ordinary talking is intensity 2-4."
    )
    if images:
        j = _vision_json(prompt, images, _JUDGE_SCHEMA, model)
        if j:
            return j
        prompt = prompt.replace(look, "")
    return moments._llm_json(prompt, _JUDGE_SCHEMA, model, max_tokens=300, temperature=0.2, timeout=180)


ACTION_SPEECH_FRAC = 0.25   # sources talking less than this are judged by what you SEE (fails, stunts)
SHOT_AS_IS_S = 8.0          # a compilation shot this short is already edited tight: use all of it
ACTION_MIN_SHOT_S = 3.0     # a compilation clip shorter than this is over before you see it
LONG_TAKE_LEAD_S = 5.0      # in a long single take, show at least this much before the fail
AFTER_PEAK_MAX_S = 4.0      # end at most this long after the fail: the reaction, not a minute of lying there
ACTION_MIN_INTENSITY = 4    # below this the AI saw nothing happen (an empty trail before the crash)

_ACTION_SCHEMA = {   # summary first: the AI describes what it sees, then judges it
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "has_moment": {"type": "boolean"},
        "buildup_frame": {"type": "integer"},
        "peak_frame": {"type": "integer"},
        "settled_frame": {"type": "integer"},
        "intensity": {"type": "integer"},
        "topic_fit": {"type": "integer"},
        "standalone": {"type": "integer"},
        "label": {"type": "string"},
    },
    "required": ["summary", "has_moment", "buildup_frame", "peak_frame", "settled_frame", "intensity",
                 "topic_fit", "standalone", "label"],
}


def speech_fraction(words: list, duration: float) -> float:
    if not words or duration <= 0:
        return 0.0
    return sum(min(w["end"] - w["start"], 1.5) for w in words) / duration


def window_from_frames(j: dict, times: list, step: float, shot: tuple) -> tuple | None:
    """Turns the AI's frame numbers into a cut: from the build-up a beat
    before, through the fail, to once it has settled. Keeps the build-up
    and at least ~2s after the fail; MIN_S..MAX_S where the shot allows."""
    n = len(times)
    def t(key, default):
        k = j.get(key)
        return times[k - 1] if isinstance(k, int) and 1 <= k <= n else default
    sa, sb = shot
    peak = t("peak_frame", None)
    if peak is None:
        return None
    # a long single take needs the ride-up / run-up shown; a tight compilation clip already starts on it
    lead = LONG_TAKE_LEAD_S if sb - sa > SHOT_AS_IS_S else 1.5
    a = min(t("buildup_frame", peak - 4), peak - lead) - step / 2 - 0.3
    b = min(max(t("settled_frame", peak + 2.5), peak + 2.0) + step / 2, peak + AFTER_PEAK_MAX_S)
    a, b = max(sa, a), min(sb, b)
    if b - a > MAX_S:                       # too long: keep ~4s of build-up, the rest after the peak
        a = max(a, peak - max(4.5, lead + 0.5))
        b = min(b, a + MAX_S)
    if b - a < MIN_S:                       # too short: grow around the peak inside the shot
        need = MIN_S - (b - a)
        a = max(sa, a - need * 0.6)
        b = min(sb, max(b, a + MIN_S))
    return round(a, 2), round(b, 2), peak


def _action_look(video: Path, topic: str, title: str, seg: tuple, model: str) -> tuple | None:
    """One AI look at a stretch of frames: is there a moment, where does it
    start/peak/settle, and how good is it. Returns (window, judgment)."""
    a, b = seg
    n = int(max(6, min(12, round((b - a) / 0.8))))
    step = (b - a) / n
    times = [a + step * (i + 0.5) for i in range(n)]
    imgs = _frames_b64(video, times)
    if len(imgs) < n:
        return None
    prompt = (
        f"These {n} frames are in time order, numbered 1 to {n}, {step:.1f}s apart, from a clip for a TikTok "
        f"countdown titled \"{topic}\" (source: \"{title}\").\n"
        "summary: first, one plain sentence saying what visibly happens.\n"
        "has_moment: does something happen that fits the title (a fail, crash, fall, wild or funny moment)? "
        "False only for a setup with no payoff, scenery, a title card or nothing happening.\n"
        "buildup_frame: the first frame where the person is doing the thing that leads to it.\n"
        "peak_frame: the frame where it happens (the fall, the impact, the miss).\n"
        "settled_frame: the first frame after the reaction is over.\n"
        "Score 0-10: intensity (how crazy/funny/painful/shocking; someone clearly falling, tripping, crashing "
        "or failing badly is at least 6, a wild wipeout people would replay is 9-10, nothing happening is 0-2), "
        "topic_fit, standalone (instantly clear with no context).\n"
        "label: a 2-4 word name for THIS clip, like \"NOW PULL\", \"Is he dead?\", \"Goalpost said no\". "
        "Name what's specific here - never generic like \"Epic Fail\" or \"Fail\". No swear words. "
        "You may end it with ONE fitting emoji (😭 💀 😂 🔥 😳 🥀).\n"
    )
    j = _vision_json(prompt, imgs, _ACTION_SCHEMA, model)
    if not j:
        return None
    w = window_from_frames(j, times, step, seg)
    return w, j


def _action_candidates(video: Path, duration: float, topic: str, title: str, mix: np.ndarray,
                       k: int, model: str | None, log, sents: list | None = None, words: list | None = None,
                       judge_cap: int = 60) -> list:
    """Candidates for a low-talk source: one per clip of a compilation (or
    per strong peak in a long single shot), timed by looking at the frames.
    Returns [(a, b, peak, judgment)]; judgment is None when there's no AI."""
    prof = visual_profile(video)
    all_shots = shots_from_zones(merge_cuts(prof["cuts"]), duration, min_len=0.0)
    if len(all_shots) >= COMPILATION_MIN_SHOTS:
        return _compilation_candidates(video, topic, title, all_shots, prof, mix, sents or [], words or [],
                                       judge_cap, model, log)
    shots = shots_from_zones(merge_cuts(prof["cuts"]), duration, min_len=ACTION_MIN_SHOT_S)
    if not shots:
        shots = [(0.0, round(duration, 2))]
    segs = []
    for sa, sb in shots:
        if sb - sa <= 30:
            segs.append((sa, sb))
        else:                               # a long single shot: look around its strongest peaks
            sub = mix[int(sa):int(sb)]
            for p in _peaks(sub, 3, 20):
                p += int(sa)
                segs.append((max(sa, p - 12.0), min(sb, p + 10.0)))
    # strongest-sounding segments first, so the cap keeps the best ones
    segs.sort(key=lambda s: -float(mix[int(s[0]):max(int(s[0]) + 1, int(s[1]))].max()))
    segs = segs[:max(k, 6)]
    out = []
    for seg in segs:
        sa, sb = seg
        if model is None or not model.startswith(VISION_MODELS) or _vision_failures["n"] >= 2:
            # no eyes: whole short shot, or ~9s ending a beat after the loudest second
            p = int(sa + np.argmax(mix[int(sa):max(int(sa) + 1, int(sb))]))
            a, b = (sa, sb) if sb - sa <= MAX_S else (max(sa, p - 6.0), min(sb, p + 3.0))
            out.append((round(a, 2), round(b, 2), p, None))
            continue
        r = _action_look(video, topic, title, seg, model)
        if r is None:
            continue
        w, j = r
        weak = int(j.get("intensity", 0)) < ACTION_MIN_INTENSITY or (not j.get("has_moment") and int(j.get("intensity", 0)) < 6)
        if w is None or weak:
            log(f"  {sa:7.1f}-{sb:6.1f}s  skipped: nothing happens ({(j.get('summary') or '')[:60]})")
            continue
        a, b, peak = w
        if sb - sa <= SHOT_AS_IS_S:       # already edited tight
            a, b = sa, sb
        out.append((a, b, int(peak), j))
    return out


COMPILATION_MIN_SHOTS = 6   # a source with this many separate clips is a compilation
CLIP_MAX_S = 30.0           # a compilation clip is kept whole up to this long
SAME_CLIP_COLOR = 0.8       # colors this alike across a cut MAY be the same clip (a camera move, zoom or angle change)...
SURE_SAME_COLOR = 0.9       # ...this alike is (the water slide stays blue); in between, the picture must match too
SAME_PICTURE_DIFF = 30.0    # average brightness change (0-255) across a cut below which the picture is the same scene


def picture_alike(video: Path, t_end: float, t_start: float) -> bool:
    """True when the frame just before t_end and just after t_start show
    the same scene (same camera, same room layout). Two different home
    videos shot in similar beige living rooms match on colors alone, but
    not on where things are in the picture: on 17 real cuts every pair of
    different videos changed by 32+ and most continuations by under 30."""
    import subprocess

    def thumb(t):
        p = subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-ss", f"{max(0.0, t):.2f}", "-i", str(video),
                            "-frames:v", "1", "-vf", "scale=32:18,format=gray", "-f", "rawvideo", "-"],
                           capture_output=True, timeout=60)
        a = np.frombuffer(p.stdout, dtype=np.uint8)
        return a[:32 * 18].astype(np.float32) if len(a) >= 32 * 18 else None
    try:
        x, y = thumb(t_end - 0.25), thumb(t_start + 0.35)
    except Exception:
        return True               # can't tell: fall back to the colors alone
    if x is None or y is None:
        return True
    return float(np.abs(x - y).mean()) < SAME_PICTURE_DIFF

_CLIP_SCHEMA = {
    "type": "object",
    "properties": {
        "what_happens": {"type": "string"},
        "payoff_visible": {"type": "boolean"},
        "funny": {"type": "integer"},
        "wild": {"type": "integer"},
        "standalone": {"type": "integer"},
        "fits_title": {"type": "integer"},
        "label": {"type": "string"},
        "goes_wrong_frame": {"type": "integer"},
        "one_moment": {"type": "boolean"},
    },
    "required": ["what_happens", "payoff_visible", "funny", "wild", "standalone", "fits_title", "label",
                 "goes_wrong_frame", "one_moment"],
}


MAX_WORD_S = 1.2            # speech-to-text sometimes stretches one word over seconds: not real talk


def compilation_clips(shots: list, colors: list, words: list, max_len: float = CLIP_MAX_S,
                      same_color: float = SAME_CLIP_COLOR, looks_same=None) -> list:
    """Joins the pieces between cuts back into whole clips: across a cut that
    keeps the colors (the water slide stays blue through a shaky camera
    move) or that a word is being spoken across. A clip only ends where the
    picture really changes to something else. looks_same(t_end, t_start)
    double-checks joins whose colors are only somewhat alike."""
    if not shots:
        return []
    clips = [list(shots[0])]
    for a, b in shots[1:]:
        pa, pb = clips[-1]
        if a - pb < 1.0 and b - pa <= max_len:
            talk_across = any(w["end"] - w["start"] <= MAX_WORD_S and w["start"] < pb - 0.1 and w["end"] > a + 0.1
                              for w in words)
            sim = color_similarity(colors, pb - 0.1, a + 0.2)
            if talk_across or sim >= max(same_color, SURE_SAME_COLOR) or (
                    sim >= same_color and (looks_same is None or looks_same(pb, a))):
                clips[-1][1] = b
                continue
        clips.append([a, b])
    return [(round(a, 2), round(b, 2)) for a, b in clips]


def _grid_b64(video: Path, a: float, b: float, n: int = 8) -> str | None:
    """n frames spread over [a, b] in one image (2 rows), so the AI judges a
    whole clip in one quick look (~4s instead of ~30s for separate frames)."""
    import base64
    import cv2
    times = [a + (b - a) * (i + 0.5) / n for i in range(n)]
    ims = [cv2.imdecode(np.frombuffer(base64.b64decode(x), np.uint8), 1) for x in _frames_b64(video, times)]
    ims = [i for i in ims if i is not None]
    if len(ims) < n:
        return None
    h = min(i.shape[0] for i in ims)
    ims = [cv2.resize(i, (max(1, int(i.shape[1] * h / i.shape[0])), h)) for i in ims]
    for k, im in enumerate(ims):          # numbered, so the AI can say WHICH frame the moment is in
        sz = max(1.0, h / 180)
        cv2.putText(im, str(k + 1), (int(8 * sz), int(34 * sz)), cv2.FONT_HERSHEY_SIMPLEX, sz, (0, 0, 0), int(6 * sz))
        cv2.putText(im, str(k + 1), (int(8 * sz), int(34 * sz)), cv2.FONT_HERSHEY_SIMPLEX, sz, (0, 255, 255), int(2 * sz))
    half = n // 2
    w = min(sum(i.shape[1] for i in ims[:half]), sum(i.shape[1] for i in ims[half:]))
    rows = [cv2.resize(np.hstack(r), (w, h)) for r in (ims[:half], ims[half:])]
    g = np.vstack(rows)
    g = cv2.resize(g, (1024, max(1, int(g.shape[0] * 1024 / g.shape[1]))))
    ok, buf = cv2.imencode(".jpg", g, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return base64.b64encode(buf).decode() if ok else None


def _judge_clip(video: Path, a: float, b: float, topic: str, text: str, model: str) -> dict | None:
    img = _grid_b64(video, a, b)
    if not img:
        return None
    prompt = (
        f"This image is 8 numbered frames from ONE short video clip ({b - a:.0f}s), in order 1-8 (top row left "
        f"to right, then bottom row). It's a candidate for a TikTok countdown titled \"{topic}\".\n"
        f"What's said in the clip: {text or '(nothing)'}\n\n"
        "what_happens: one plain sentence.\n"
        "payoff_visible: is the funny / crazy moment itself shown (not just a setup)?\n"
        "Score 0-10, strictly - most clips are ordinary (2-4), only real standouts get 8+:\n"
        "- funny: would people laugh out loud?\n"
        "- wild: how shocking, crazy, painful or unbelievable is it?\n"
        "- standalone: instantly clear with no context?\n"
        "- fits_title: does it fit the title?\n"
        "label: a 2-4 word name for THIS clip, like \"NOW PULL\", \"Is he dead?\", \"Slide said no\" - "
        "specific, never generic like \"Epic Fail\". No swear words. May end with ONE emoji (😭 💀 😂 🔥 😳 🥀).\n"
        "goes_wrong_frame: the number (1-8) of the FIRST frame where the funny / crazy thing starts happening "
        "(the slip, the fall, the hit) - not the aftermath.\n"
        "one_moment: true if this is ONE continuous moment (same people, same place); false if it's several "
        "different clips or incidents edited together."
    )
    return _vision_json(prompt, [img], _CLIP_SCHEMA, model)


STILL_FRAC = 0.55     # a clip still this much of the time ...
FLAT_FRAC = 0.35      # ... and this much flat color is a title card / text screen, not footage


def still_fraction(motion, a: float, b: float) -> float:
    """Share of [a, b] where the picture barely moves, against this video's
    own typical movement."""
    m = np.asarray(motion or [0.0], dtype=float)
    seg = m[int(a * VIS_FPS):max(int(a * VIS_FPS) + 1, int(b * VIS_FPS))]
    ref = float(np.median(m)) or 1.0
    return float((seg < 0.15 * ref).mean()) if len(seg) else 0.0


def flat_fraction(video: Path, a: float, b: float) -> float:
    """Share of the picture that's flat color (median of 3 frames). Title
    cards and text screens are mostly flat; real footage has texture."""
    import base64
    import cv2
    out = []
    for f in _frames_b64(video, [a + (b - a) * k / 4 for k in (1, 2, 3)]):
        im = cv2.imdecode(np.frombuffer(base64.b64decode(f), np.uint8), 0)
        if im is None:
            continue
        im = cv2.resize(im, (160, max(1, int(160 * im.shape[0] / im.shape[1])))).astype(float)
        g = np.abs(cv2.Sobel(im, cv2.CV_64F, 1, 0)) + np.abs(cv2.Sobel(im, cv2.CV_64F, 0, 1))
        out.append(float((g < 8).mean()))
    return float(np.median(out)) if out else 0.0


def is_graphic(video: Path, a: float, b: float, motion) -> bool:
    """A title card, text screen or channel intro: still AND flat. (A fixed
    security camera is still too, but its picture is full of texture.)
    Checked before the AI ever sees it - the AI will happily describe a car
    crash on a plain title card if the video's title is about cars."""
    st = still_fraction(motion, a, b)
    if st < STILL_FRAC:
        return False
    return st >= 0.85 or flat_fraction(video, a, b) >= FLAT_FRAC


def _compilation_candidates(video: Path, topic: str, title: str, shots: list, prof: dict, mix: np.ndarray,
                            sents: list, words: list, judge_cap: int, model: str | None, log) -> list:
    """Every whole clip of a compilation is a candidate; the AI rates the
    most promising ones (up to judge_cap) on how funny / wild they are."""
    clips = [c for c in compilation_clips(shots, prof.get("colors") or [], words,
                                          looks_same=lambda t0, t1: picture_alike(video, t0, t1))
             if ACTION_MIN_SHOT_S <= c[1] - c[0] <= CLIP_MAX_S]
    motion = np.asarray(prof.get("motion") or [0.0])
    mref = float(np.percentile(motion, 90)) or 1.0

    def promise(c):          # cheap pre-sort: loud reactions + sudden action + some length to it
        a, b = c
        loud = float(mix[int(a):max(int(a) + 1, int(b))].max()) if len(mix) else 0.0
        mov = float(motion[int(a * VIS_FPS):max(int(a * VIS_FPS) + 1, int(b * VIS_FPS))].max()) / mref
        return 0.6 * loud + 0.3 * min(1.5, mov) + 0.1 * min(1.0, (b - a) / 10)
    log(f"  compilation: {len(shots)} shots joined into {len(clips)} whole clips; "
        f"rating {min(len(clips), judge_cap)} of them")
    clips.sort(key=lambda c: -promise(c))
    kept = []
    for c in clips:
        if len(kept) >= judge_cap:
            break
        if is_graphic(video, c[0], c[1], prof.get("motion")):
            log(f"  {c[0]:7.1f}-{c[1]:6.1f}s  skipped: title card / text screen, not a real clip")
            continue
        kept.append(c)
    clips = kept
    out = []
    for a, b in clips:
        p = int(a + np.argmax(mix[int(a):max(int(a) + 1, int(b))])) if len(mix) else int(a)
        if model is None or not model.startswith(VISION_MODELS) or _vision_failures["n"] >= 2:
            out.append((a, b, p, None))
            continue
        j = _judge_clip(video, a, b, topic, _text_in(words, a, b), model)
        if not j:
            continue
        ent = max(int(j.get("funny", 0)), int(j.get("wild", 0)))
        if not j.get("payoff_visible") or ent < ACTION_MIN_INTENSITY:
            continue
        if j.get("one_moment") is False:          # several incidents mashed together: no clear moment to rank
            log(f"  {a:7.1f}-{b:6.1f}s  skipped: several clips in one ({(j.get('what_happens') or '')[:60]})")
            continue
        info = {}
        gw = j.get("goes_wrong_frame")
        if isinstance(gw, (int, float)) and 1 <= gw <= 8:     # when it starts going wrong: trims keep from just before
            info["moment"] = round(a + (b - a) * (gw - 0.5) / 8, 2)
        out.append((a, b, p, {**info, "intensity": ent, "topic_fit": j.get("fits_title", 5),
                              "standalone": j.get("standalone", 5), "label": j.get("label", ""),
                              "summary": j.get("what_happens", "")}))
    log(f"  {len(out)} clips worth considering")
    return out


_SWEAR_RE = re.compile(r"(?i)\b(fuck\w*|shit\w*|bitch\w*|nigg\w*|cunt\w*|dick\w*|pussy|whore|slut|fag\w*)\b")


def fingerprint(video: Path, a: float, b: float, n: int = 4) -> list:
    """A few tiny grayscale frames of the moment, to spot the same clip
    showing up twice (compilations often reuse a clip in their intro, and
    two channels often upload the same moment)."""
    import subprocess
    dur = max(0.5, b - a)
    try:
        p = subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-ss", f"{a + dur * 0.1:.2f}", "-t", f"{dur * 0.8:.2f}",
                            "-i", str(video), "-vf", f"fps={n / (dur * 0.8):.4f},scale=24:14,format=gray",
                            "-frames:v", str(n), "-f", "rawvideo", "-"], capture_output=True, timeout=60)
        raw = np.frombuffer(p.stdout, dtype=np.uint8)
        k = len(raw) // (24 * 14)
        return raw[:k * 24 * 14].reshape(k, 24 * 14).astype(int).tolist() if k else []
    except Exception:
        return []


def _clean_label(s: str) -> str:
    s = re.sub(r"[#\"“”]", "", s or "").strip()
    s = _SWEAR_RE.sub("", s).strip(" ,.-")
    s = re.sub(r"\s+", " ", s)
    words = s.split()
    if len(re.sub(r"[^A-Za-z0-9]", "", s)) < 3:
        return ""          # "I!", "Ah" - too thin to be a label; caller falls back
    if len(words) > 5:
        s = " ".join(words[:5])
    return s[:34]


def find_candidates(video: Path, info: dict, words: list, topic: str, source_index: int,
                    max_candidates: int | None = None, log=print, model: str | None = None,
                    action: bool | None = None, judge_cap: int = 60) -> list:
    """Returns candidate dicts (unsorted):
        source_index, start, end, text, label, summary,
        signals: {spike, audience, intensity, topic_fit, standalone, llm}, score (0..1)
    """
    duration = float(info.get("duration") or core.probe_duration(video) or (words[-1]["end"] if words else 0))
    n = max(1, int(duration))
    title = info.get("title") or video.stem
    try:
        energy = core.audio_energy_scores(video, n)
    except Exception as e:  # silent / no audio track
        log(f"  (no audio energy for {video.name}: {e})")
        energy = np.zeros(n)
    spike = spike_curve(energy)
    cs = core.comment_timestamp_scores(info, n) if info.get("comments") else None
    curve = moments.audience_curve(info, duration, cs)
    sents = moments.build_sentences(words) if words else []

    mix = spike if curve is None else 0.6 * spike + 0.4 * np.interp(np.arange(n), np.arange(len(curve)), curve)
    k = max_candidates or int(min(14, max(4, duration / 25)))
    if model is None:
        model = moments._pick_model(JUDGE_MODELS)
    if action is None:
        action = speech_fraction(words, duration) < ACTION_SPEECH_FRAC
    looks = {}
    if action:
        # fails, stunts, sports: the moment is what you SEE, so time it from the frames
        log(f"  (action video: little talking, timing moments from the picture)")
        windows = []
        for a, b, p, j in _action_candidates(video, duration, topic, title, mix, k, model, log,
                                             sents=sents, words=words, judge_cap=judge_cap):
            windows.append((a, b, p))
            looks[(a, b)] = j
    elif duration <= SHORT_SOURCE_S:
        # an uploaded short clip: the whole thing is the moment (minus dead air at the start)
        start = 0.0
        loud = np.where(energy > 0.25)[0]
        if len(loud) and loud[0] > 0:
            start = float(max(0, loud[0] - 0.4))
        windows = [(round(start, 2), round(duration, 2), int(np.argmax(spike)) if len(spike) else 0)]
    else:
        cuts = clip_cuts(video)
        windows = []
        for p in _peaks(mix, k + 4, PEAK_GAP_S):
            a, b = _window(p, sents, words, duration)
            a, b = inside_one_clip(a, b, p, cuts)
            if b - a >= 3.5:      # shorter means a fast montage, not a moment
                windows.append((a, b, p))
            if len(windows) >= k:
                break

    cands = []
    for a, b, p in windows:
        text = _text_in(words, a, b)
        c = {"source_index": source_index, "start": a, "end": b, "peak": p, "text": text, "action": bool(action),
             "label": "", "summary": "",
             "signals": {"spike": round(float(spike[min(int(p), n - 1)]) if n else 0.0, 3),
                         "audience": round(moments.span_audience(curve, a, b), 3) if curve is not None else None}}
        j = looks.get((a, b))
        if j is None and model:
            imgs = None
            if model.startswith(VISION_MODELS) and _vision_failures["n"] < 2:
                imgs = _frames_b64(video, [a + 0.6, min(max(p + 0.5, a + 1), b - 0.5), b - 0.4])
            j = _judge(topic, title, _text_in(words, a - 12, a), text, _text_in(words, b, b + 6), model, imgs)
        if j:
            sig = c["signals"]
            for key in ("intensity", "topic_fit", "standalone"):
                sig[key] = int(max(0, min(10, j.get(key, 0))))
            sig["llm"] = round((0.5 * sig["intensity"] + 0.3 * sig["topic_fit"] + 0.2 * sig["standalone"]) / 10, 3)
            c["label"] = _clean_label(j.get("label", ""))
            if j.get("moment") is not None:
                c["moment"] = j["moment"]
            c["summary"] = (j.get("summary") or "").strip()[:200]
        c["fp"] = fingerprint(video, a, b)
        if action:
            c["signals"]["spike"] = round(float(spike[int(a):max(int(a) + 1, int(np.ceil(b)))].max()) if n else 0.0, 3)
            sig = c["signals"]
            if sig.get("llm") is None:
                c["score"] = combined_score(sig)
            elif sig.get("audience") is None:
                c["score"] = round(0.8 * sig["llm"] + 0.2 * sig["spike"], 3)
            else:                       # real viewers (Most Replayed / timestamp comments) back the AI up
                c["score"] = round(0.6 * sig["llm"] + 0.15 * sig["spike"] + 0.25 * sig["audience"], 3)
        else:
            c["score"] = combined_score(c["signals"])
        if not c["label"]:
            c["label"] = _clean_label(" ".join(text.split()[:3])) or f"Moment {len(cands) + 1}"
        cands.append(c)
        log(f"  {a:7.1f}-{b:6.1f}s  score {c['score']:.2f}  [{c['label']}]  {c['summary'][:70]}")
    return cands


def combined_score(sig: dict) -> float:
    """0..1. LLM judgment leads; loudness spike and Most Replayed back it up.
    With no LLM, loudness (and audience) decide alone."""
    llm, spike, aud = sig.get("llm"), sig.get("spike", 0.0), sig.get("audience")
    if llm is None:
        return round(spike if aud is None else 0.6 * spike + 0.4 * aud, 3)
    if aud is None:
        return round(0.65 * llm + 0.35 * spike, 3)
    return round(0.5 * llm + 0.3 * spike + 0.2 * aud, 3)
