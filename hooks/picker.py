"""
Multi-signal moment picker.

1. Cheap signals over the whole video, per second:
   - audio excitement (hooks/audio.py): yelling, reactions, sudden loudness
   - YouTube "Most Replayed" heatmap, when the video has one
   - transcript cues: exclamations, "oh my god", "no way", swearing, laughter
2. The top peaks of that combined curve become candidates.
3. The LLM reads each candidate with context, every word NUMBERED, and words
   that were spoken loudly tagged (LOUD). It returns word numbers (start,
   peak, end) - never timestamps - plus rubric scores. Real times come from
   Whisper's word timings, so a clip can't start mid-sentence by arithmetic
   mistake.
4. Final score = LLM judgment + audio at the peak + replay at the peak;
   overlapping or repeated moments are dropped.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import numpy as np

from . import audio as haudio

JUDGE_MODELS = ["gemma3:12b", "qwen3:14b", "llama3.2:3b"]

CONTEXT_BEFORE_S = 45.0     # transcript the judge sees before the candidate peak...
CONTEXT_AFTER_S = 30.0      # ...and after it
MIN_CLIP_S = 20.0           # finished length (after dead air is cut) - shorter can't carry a story
HARD_MIN_CLIP_S = 15.0      # below this, drop the moment rather than pad it with unrelated talk
MAX_CLIP_S = 50.0           # finished length
MAX_LEAD_S = 15.0           # the strongest moment must come within this many seconds of the start
MIN_JUDGE = 5.0             # overall judge score (0-10) a moment needs to be kept
WEIGHTS = {"llm": 0.50, "audio": 0.30, "replay": 0.20}
FINAL_RANK_MAX = 10         # how many top candidates the judge ranks side by side

_CUE_RE = re.compile(
    r"\b(oh my god|omg|no way|what the|wtf|holy|bro+|yo+|let'?s go+|run+|dude|wait wait|stop|"
    r"f+u+c+k\w*|shit\w*|damn|hell no|are you serious|oh no|ha(ha)+|lol)\b", re.I)

RUBRIC = ["question", "shocking", "punchline", "reaction", "conflict", "payoff", "standalone"]
_JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "has_moment": {"type": "boolean"},
        "start_word": {"type": "integer"},
        "peak_word": {"type": "integer"},
        "end_word": {"type": "integer"},
        **{k: {"type": "integer"} for k in RUBRIC},
        "overall": {"type": "integer"},
        "kind": {"type": "string"},
        "summary": {"type": "string"},
        "hook_text": {"type": "string"},
    },
    "required": ["has_moment", "start_word", "peak_word", "end_word", *RUBRIC, "overall", "kind", "summary",
                 "hook_text"],
}


# --------------------------------------------------------------- signals
def replay_curve(info: dict, duration: float) -> np.ndarray | None:
    """YouTube "Most Replayed" heatmap as a 0..1 per-second array, or None
    when the video doesn't have one (smaller videos usually don't)."""
    n = int(duration) + 1
    curve = np.zeros(n)
    have = False
    for seg in (info or {}).get("heatmap") or []:
        a, b = int(seg.get("start_time", 0)), int(seg.get("end_time", 0)) + 1
        curve[a:min(b, n)] = np.maximum(curve[a:min(b, n)], float(seg.get("value", 0)))
        have = True
    if not have or curve.max() <= 0:
        return None
    # the first ~minute is always "replayed" (people scrubbing at the start) - don't trust it
    curve[:min(n, 45)] *= 0.3
    lo = np.percentile(curve, 50)
    return np.clip((curve - lo) / (curve.max() - lo + 1e-9), 0, 1)


def transcript_cues(words: list, n_seconds: int) -> np.ndarray:
    cue = np.zeros(n_seconds)
    for i, w in enumerate(words):
        t = int(w["start"])
        if t >= n_seconds:
            break
        tok = w["word"]
        pair = tok + " " + (words[i + 1]["word"] if i + 1 < len(words) else "")
        s = 0.0
        if _CUE_RE.search(pair):
            s += 1.0
        if tok.endswith("!"):
            s += 0.6
        if tok.isupper() and len(tok) > 2:
            s += 0.4
        cue[t] += s
    cue = np.convolve(cue, np.ones(5) / 5, mode="same")
    hi = np.percentile(cue, 99)
    return np.clip(cue / hi, 0, 1) if hi > 0 else cue


def _percentile_of(curve: np.ndarray | None, value: float) -> float:
    if curve is None or not len(curve):
        return 0.0
    return float((curve < value).mean())


# ------------------------------------------------------------------- LLM
def _judge_prompt(numbered: str, video_title: str, video_type: str) -> str:
    return f"""You are a top short-form video editor choosing ONE moment from a {video_type} video titled "{video_title}" to post on TikTok.

Below is part of the transcript. Every word has its number in brackets. Words marked (LOUD) were shouted or said with a burst of energy - the transcript can't show tone, so trust those marks.

Find the single strongest moment in this passage: a big reaction, yelling, a shocking or controversial line, a punchline, a confrontation, or a clear payoff. Then choose the clip around it:
- start_word: the first word of the clip: the FIRST word of the sentence where this little story starts, so a stranger understands what's happening. Include only the setup that's needed - no greetings, no "so anyway", no slow build-up. The peak should come within about 10 seconds of the start.
- peak_word: the exact word where the strongest moment hits (the scream, the punchline, the shocking line).
- end_word: the last word, once the reaction and its aftermath have played out (people reacting, the result, the punchline landing). Aim for a clip of 20-45 seconds in total; don't trail into a new topic.
Copy the numbers exactly as shown in the brackets.

Score 0-10 each: question (an open question or mystery that pulls you in), shocking (controversial / shocking / bold statement), punchline (funny), reaction (big emotional or physical reaction), conflict (argument, confrontation, tension), payoff (a clear resolution or result), standalone (makes sense with zero context).
overall (0-10): how likely a random TikTok viewer is to stop scrolling and watch to the end. Be strict and use the whole scale: in a typical video most passages are 3-6 even when people are loud; 7-8 is a clearly great clip; 9-10 is reserved for the single best moment of the whole video.
kind: one or two words (e.g. "reaction", "confrontation", "punchline", "reveal").
summary: one sentence, what happens.
hook_text: 3-7 words of on-screen text for the first 2 seconds that makes people need to see what happens - a question, bold claim or tease. It must be true to the clip; no emoji, no hashtags, no quotes.
If nothing here is worth posting, set has_moment false and overall below 4.

TRANSCRIPT:
{numbered}"""


def _numbered(words: list, w0: int, w1: int, loud_at) -> str:
    parts = []
    for i in range(w0, w1 + 1):
        w = words[i]
        tag = "(LOUD)" if loud_at(w["start"], w["end"]) else ""
        parts.append(f"[{i}]{w['word']}{tag}")
    return " ".join(parts)


def _pick_model(models=JUDGE_MODELS) -> str | None:
    import moments
    return moments._pick_model(models)


def _llm_json(prompt, schema, model, max_tokens=500):
    import moments
    return moments._llm_json(prompt, schema, model, max_tokens=max_tokens, temperature=0.0)


# ---------------------------------------------------------------- picker
def _sentences(words):
    import moments
    return moments.build_sentences(words)


def _sentence_of(sents: list, wi: int) -> int:
    lo, hi = 0, len(sents) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sents[mid]["w1"] < wi:
            lo = mid + 1
        else:
            hi = mid
    return lo


def find_moments(words: list, video_path: Path, info: dict | None = None, num: int = 5,
                 video_type: str = "streamer", log=print, max_candidates: int | None = None,
                 model: str | None = None, min_judge: float = MIN_JUDGE, excluded: list | None = None) -> list:
    """See hooks.find_moments."""
    t0 = time.time()
    info = info or {}
    duration = float(info.get("duration") or words[-1]["end"])
    n = int(duration) + 1
    sents = _sentences(words)
    if excluded is None:
        try:
            import moments
            excluded = moments.excluded_mask(sents, info, duration)
        except Exception:
            excluded = [False] * len(sents)

    starts = np.array([w["start"] for w in words])

    def is_excluded(t: float) -> bool:
        k = _sentence_of(sents, max(0, int(np.searchsorted(starts, t)) - 1))
        return bool(excluded[k]) if k < len(excluded) else False

    log("Scoring audio excitement...")
    ac = haudio.excitement_curve(Path(video_path))
    a_sec = haudio.per_second(ac, n_seconds=n)
    rc = replay_curve(info, duration)
    cue = transcript_cues(words, n)
    if rc is not None:
        prior = 0.55 * a_sec + 0.30 * rc[:n] + 0.15 * cue
        log("Using YouTube Most Replayed data")
    else:
        prior = 0.80 * a_sec + 0.20 * cue
        log("No Most Replayed data for this video - using audio + transcript only")
    prior_curve = {"score": np.repeat(prior, int(round(1 / ac["hop"]))), "hop": ac["hop"]}
    k = max_candidates or min(20, max(8, num * 3 + 4))
    cands = haudio.peaks(prior_curve, n=k, min_gap_s=25.0, exclude=is_excluded)
    log(f"{len(cands)} candidate moments from the signals; asking the judge about each")

    model = model or _pick_model()
    if not model:
        log("Local LLM unavailable - can't judge moments; no clips (a bad clip is worse than none)")
        return []
    loud_thr = float(np.percentile(ac["score"], 90))

    def loud_at(a, b):
        return haudio.value_at(ac, (a + b) / 2, radius=max(0.05, (b - a) / 2)) >= loud_thr

    title = info.get("title") or ""
    judged = []
    for rank, (t, prior_score) in enumerate(cands, 1):
        w0 = int(np.searchsorted(starts, t - CONTEXT_BEFORE_S))
        w1 = int(np.searchsorted(starts, t + CONTEXT_AFTER_S)) - 1
        if w1 - w0 < 15:
            continue
        j = _llm_json(_judge_prompt(_numbered(words, w0, w1, loud_at), title, video_type), _JUDGE_SCHEMA, model)
        if not j:
            continue
        m = _validate(j, words, sents, w0, w1, excluded)
        if not m:
            log(f"  {t:7.0f}s  rejected ({j.get('summary', '')[:60]!r}: unusable word numbers or length)")
            continue
        if not j.get("has_moment") or j["overall"] < min_judge:
            log(f"  {t:7.0f}s  judge {j['overall']}/10 - not strong enough: {j.get('summary', '')[:70]}")
            continue
        m["peak"] = haudio.loudest_near(ac, m["peak"]) if loud_at(m["peak"] - 1.5, m["peak"] + 2.5) else m["peak"]
        m["peak"] = min(max(m["peak"], m["start"]), m["end"] - 0.5)
        a_score = haudio.value_at(ac, m["peak"], radius=1.5)
        # replay: the most-rewatched point anywhere in the clip (viewers rewatch the payoff,
        # which can sit a few seconds from where the judge put the peak)
        r_score = (float(rc[int(m["start"]):max(int(m["start"]) + 1, int(m["end"]))].max())
                   if rc is not None else None)
        w = dict(WEIGHTS)
        if r_score is None:
            w = {"llm": 0.62, "audio": 0.38, "replay": 0.0}
        score = w["llm"] * j["overall"] / 10 + w["audio"] * a_score + w["replay"] * (r_score or 0)
        m.update(score=round(float(score), 3),
                 scores={"llm": j["overall"], **{kk: j[kk] for kk in RUBRIC}, "audio": round(a_score, 2),
                         "replay": None if r_score is None else round(r_score, 2),
                         "signal_prior": round(prior_score, 2)},
                 kind=j.get("kind", ""), summary=j.get("summary", ""), hook_text=_clean_hook(j.get("hook_text")),
                 picked_by="hooks.find_moments v1 (audio + replay + transcript cues -> LLM judge)",
                 model=model)
        judged.append(m)
        log(f"  {t:7.0f}s  score {m['score']:.2f}  (judge {j['overall']}, audio {a_score:.2f}"
            f"{'' if r_score is None else f', replay {r_score:.2f}'})  {m['start']:.0f}-{m['end']:.0f}s "
            f"peak {m['peak']:.1f}s  {m['summary'][:70]}")

    _rank_side_by_side(judged, title, video_type, model, log)
    chosen = []
    for m in sorted(judged, key=lambda m: -m["score"]):
        if len(chosen) >= num:
            break
        if any(_overlap(m, o) > 0.3 or abs(m["peak"] - o["peak"]) < 15 or _similar(m, o, words) for o in chosen):
            continue
        chosen.append(m)
    log(f"Picked {len(chosen)} of {len(judged)} judged moments in {time.time() - t0:.0f}s")
    return chosen


_RANK_SCHEMA = {"type": "object", "properties": {"ranking": {"type": "array", "items": {"type": "integer"}}},
                "required": ["ranking"]}


def _rank_side_by_side(judged: list, title: str, video_type: str, model: str, log=print):
    """One-at-a-time scores bunch up (everything is an 8 or 9), so the top
    candidates are also ranked against each other in a single call. The
    judge part of the score becomes half absolute score, half relative rank."""
    top = sorted(judged, key=lambda m: -m["score"])[:FINAL_RANK_MAX]
    if len(top) < 3:
        return
    listing = "\n\n".join(f"CLIP {i}: ({m['kind']}) {m['summary']}\nTranscript: {m['text'][:600]}"
                           for i, m in enumerate(top, 1))
    prompt = (f"These are {len(top)} candidate TikTok clips from the {video_type} video \"{title}\". Rank ALL of "
              "them from best to worst by how likely a random viewer is to stop scrolling in the first 2 seconds "
              "and watch to the end. Prefer clips that make sense on their own and have a real payoff; loud is "
              "not enough. Return the clip numbers in order, best first, each exactly once.\n\n" + listing)
    j = _llm_json(prompt, _RANK_SCHEMA, model, max_tokens=200) or {}
    order = []
    for k in j.get("ranking") or []:
        if isinstance(k, int) and 1 <= k <= len(top) and k not in order:
            order.append(k)
    if len(order) < len(top) // 2:
        log("  (side-by-side ranking failed - keeping the individual scores)")
        return
    order += [k for k in range(1, len(top) + 1) if k not in order]
    n = len(top)
    for pos, k in enumerate(order):
        m = top[k - 1]
        rel = 1 - pos / (n - 1)
        llm_part = 0.5 * m["scores"]["llm"] / 10 + 0.5 * rel
        w = WEIGHTS if m["scores"]["replay"] is not None else {"llm": 0.62, "audio": 0.38, "replay": 0.0}
        m["scores"]["rank"] = pos + 1
        m["score"] = round(w["llm"] * llm_part + w["audio"] * m["scores"]["audio"]
                           + w["replay"] * (m["scores"]["replay"] or 0), 3)
    log("  side-by-side ranking: " + ", ".join(f"{top[k - 1]['start']:.0f}s" for k in order))


def finished_length(words: list, start: float, end: float) -> float:
    """How long the clip will be once render.py shortens the long pauses."""
    import render
    return sum(e - s for s, e in render.keep_intervals(words, start, end))


def _validate(j: dict, words: list, sents: list, w0: int, w1: int, excluded: list) -> dict | None:
    try:
        s, p, e = int(j["start_word"]), int(j["peak_word"]), int(j["end_word"])
    except (TypeError, ValueError, KeyError):
        return None
    if not (w0 <= s <= w1 and w0 <= e <= w1):
        return None
    if not (s <= p <= e):
        p = min(max(p, s), e)
    # snap the start to the beginning of its sentence, the end to the end of its sentence
    si, ei = _sentence_of(sents, s), _sentence_of(sents, e)
    s, e = sents[si]["w0"], sents[ei]["w1"]
    if any(excluded[si:ei + 1]):
        return None
    start, end, peak = words[s]["start"], words[e]["end"], words[p]["start"]
    # too long a run-up: move the start forward, sentence by sentence, toward the peak
    while peak - start > MAX_LEAD_S and si < _sentence_of(sents, p):
        si += 1
        s = sents[si]["w0"]
        start = words[s]["start"]
    def flen():
        return finished_length(words, start, end)

    while flen() > MAX_CLIP_S and ei > _sentence_of(sents, p):
        ei -= 1
        e = sents[ei]["w1"]
        end = words[e]["end"]
    # too short: first let the aftermath play out (up to 4 more sentences), then add
    # setup before the start as long as the peak stays within MAX_LEAD_S
    added = 0
    while flen() < MIN_CLIP_S and added < 4 and ei + 1 < len(sents) and not excluded[ei + 1] \
            and sents[ei + 1]["start"] - words[e]["end"] < 3.0:
        ei += 1
        added += 1
        e = sents[ei]["w1"]
        end = words[e]["end"]
    while flen() < MIN_CLIP_S and si > 0 and not excluded[si - 1] and peak - sents[si - 1]["start"] <= MAX_LEAD_S:
        si -= 1
        s = sents[si]["w0"]
        start = words[s]["start"]
    if flen() < HARD_MIN_CLIP_S or flen() > MAX_CLIP_S + 10 or peak > end:
        return None
    nxt = words[e + 1]["start"] if e + 1 < len(words) else end + 1.0
    return {"start": round(max(0.0, start - 0.08), 3), "end": round(min(nxt - 0.03, end + 0.6), 3),
            "peak": round(peak, 3), "w0": s, "w1": e, "peak_w": p,
            "first_sentence": sents[si]["text"], "peak_text": " ".join(w["word"] for w in words[p:p + 12]),
            "text": " ".join(w["word"] for w in words[s:e + 1])}


def _overlap(a: dict, b: dict) -> float:
    inter = max(0.0, min(a["end"], b["end"]) - max(a["start"], b["start"]))
    return inter / max(1e-6, min(a["end"] - a["start"], b["end"] - b["start"]))


def _similar(a: dict, b: dict, words) -> bool:
    ta = set(re.findall(r"[a-z']+", a["text"].lower()))
    tb = set(re.findall(r"[a-z']+", b["text"].lower()))
    return len(ta & tb) / max(1, len(ta | tb)) > 0.6


_BAD_HOOK = re.compile(r"[#@\U0001F300-\U0001FAFF]")


def _clean_hook(text) -> str | None:
    if not text:
        return None
    t = re.sub(r"\s+", " ", str(text)).strip().strip("\"'“”")
    if _BAD_HOOK.search(t) or not 2 <= len(t.split()) <= 9:
        return None
    return t
