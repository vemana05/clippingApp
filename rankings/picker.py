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


def clip_cuts(video: Path) -> list:
    """Hard cuts in the source (where one clip of a compilation ends and the
    next begins), cached next to the video. Reuses render.scene_cuts."""
    import json
    import render
    cache = video.with_name(video.stem + ".cuts.json")
    if cache.exists():
        try:
            return json.loads(cache.read_text())
        except Exception:
            pass
    cuts = render.scene_cuts(video, threshold=0.4)
    try:
        cache.write_text(json.dumps(cuts))
    except OSError:
        pass
    return cuts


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
                    max_candidates: int | None = None, log=print, model: str | None = None) -> list:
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
    curve = moments.audience_curve(info, duration)
    sents = moments.build_sentences(words) if words else []

    if duration <= SHORT_SOURCE_S:
        # an uploaded short clip: the whole thing is the moment (minus dead air at the start)
        start = 0.0
        loud = np.where(energy > 0.25)[0]
        if len(loud) and loud[0] > 0:
            start = float(max(0, loud[0] - 0.4))
        windows = [(round(start, 2), round(duration, 2), int(np.argmax(spike)) if len(spike) else 0)]
    else:
        mix = spike if curve is None else 0.6 * spike + 0.4 * np.interp(np.arange(n), np.arange(len(curve)), curve)
        k = max_candidates or int(min(14, max(4, duration / 25)))
        cuts = clip_cuts(video)
        windows = []
        for p in _peaks(mix, k + 4, PEAK_GAP_S):
            a, b = _window(p, sents, words, duration)
            a, b = inside_one_clip(a, b, p, cuts)
            if b - a >= 3.5:      # shorter means a fast montage, not a moment
                windows.append((a, b, p))
            if len(windows) >= k:
                break

    if model is None:
        model = moments._pick_model(JUDGE_MODELS)
    cands = []
    for a, b, p in windows:
        text = _text_in(words, a, b)
        c = {"source_index": source_index, "start": a, "end": b, "peak": p, "text": text,
             "label": "", "summary": "",
             "signals": {"spike": round(float(spike[min(p, n - 1)]) if n else 0.0, 3),
                         "audience": round(moments.span_audience(curve, a, b), 3) if curve is not None else None}}
        j = None
        if model:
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
            c["summary"] = (j.get("summary") or "").strip()[:200]
        c["fp"] = fingerprint(video, a, b)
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
