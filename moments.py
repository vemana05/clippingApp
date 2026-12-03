"""
Moment selection v2: picks WHICH parts of a long video become clips, where
each clip starts and ends, whether it gets a spoken teaser, and its
on-screen title.

Built from the research in reports/Viral short form clipping formula.md:

* Cut points are never LLM-guessed timestamps. The transcript is split into
  numbered SENTENCES (Whisper word timings), the LLM answers with sentence
  numbers, and the cut snaps to that sentence's first/last word. A clip can
  therefore never start or end mid-sentence.
* Selection is a two-stage editor: a "proposer" reads the transcript in
  overlapping chunks and suggests self-contained moments; a strict "judge"
  scores each one on a weighted rubric (hook 25%, stands alone 20%, payoff
  20%, interest 20%, one idea 15%). Loudness/keywords are gone; YouTube's
  "most replayed" heatmap and timestamped comments (real audience signals)
  are a bonus on top of the judge score.
* Hard filters drop the cold-open/intro montage, sponsor reads and outros.
* The teaser is optional: if the clip's own first sentence is already a
  strong hook, the clip just starts there.
* Titles are context ("who + what's at stake"), 3-9 words, sanitized in code.

The LLM runs locally through Ollama (clip._ollama_chat). Everything here
degrades to "no clips" rather than to bad clips when the LLM is missing.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

import numpy as np

# Which local models to use, best first. The proposer reads a lot of text
# (speed matters); the judge reads one clip at a time (quality matters).
PROPOSER_MODELS = ["gemma3:12b", "qwen3:14b", "llama3.2:3b"]
JUDGE_MODELS = ["gemma3:12b", "qwen3:14b", "llama3.2:3b"]

MIN_CLIP_S = 18.0
TARGET_MAX_S = 60.0
HARD_MAX_S = 75.0
MIN_FINAL_SCORE = 6.0          # judge score (1-10 scale) a clip needs to be kept at all
CHUNK_S = 540.0                # proposer reads ~9 minutes of transcript at a time...
CHUNK_OVERLAP_S = 90.0         # ...overlapping, so a moment on a chunk border isn't lost
USE_PROPOSER = False          # extra LLM-proposed candidates on top of the scan (slower, rarely adds)
TEASER_MAX_S = 6.0
TEASER_MAX_WORDS = 18
HOOK_OK = 7                    # an opening line scoring this or more needs no teaser

# chosen against real Shorts views - see judge_moment
RUBRIC_WEIGHTS = {"curiosity": 0.25, "personal": 0.20, "specific": 0.20, "emotion": 0.15,
                  "standalone": 0.10, "payoff": 0.10}

_END_PUNCT = re.compile(r"[.?!]+[\"')\]]*$")
_LEAD_FILLER = {"so", "and", "but", "um", "uh", "like", "yeah", "well", "okay", "ok", "right", "now",
                "anyway", "because", "cause", "'cause", "also", "plus", "oh", "mm", "hmm", "yes", "no", "then",
                "basically", "honestly", "literally"}
_LEAD_FILLER_PAIRS = {("you", "know"), ("i", "mean"), ("and", "so"), ("so", "yeah"), ("and", "then"),
                     ("kind", "of"), ("sort", "of")}
_AD_RE = re.compile(
    r"\b(sponsor(ed)?|promo code|use code|discount code|brought to you by|link in (the )?(description|bio)|"
    r"dot com slash|\.com/|free trial|percent off|% off|subscribe|hit the bell|notification bell|"
    r"leave a (comment|review)|five[- ]star|rate (and|&) review|patreon|merch)\b", re.I)
_INTRO_CHAPTER_RE = re.compile(r"\b(intro(duction)?|teaser|trailer|preview|cold open|welcome|sponsor|ad|ads|"
                               r"outro|end|credits)\b", re.I)


# ---------------------------------------------------------------------------
# Sentences
# ---------------------------------------------------------------------------
def build_sentences(words: list, max_gap: float = 0.7, max_words: int = 45) -> list:
    """Splits the whole transcript into sentences using Whisper's own
    punctuation, a real pause, or (for run-ons) a length cap at a comma.
    Each sentence: {id, start, end, text, w0, w1} where w0/w1 index `words`."""
    sents, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        nxt = words[i + 1] if i + 1 < len(words) else None
        tok = w["word"]
        brk = (nxt is None or _END_PUNCT.search(tok) or nxt["start"] - w["end"] > max_gap
               or (len(cur) >= max_words and tok.endswith(",")) or len(cur) >= max_words + 15)
        if brk:
            sents.append({"id": len(sents) + 1, "start": words[cur[0]]["start"], "end": words[cur[-1]]["end"],
                          "text": " ".join(words[j]["word"] for j in cur).strip(), "w0": cur[0], "w1": cur[-1]})
            cur = []
    return sents


def _norm_tokens(text: str) -> list:
    return re.sub(r"[^a-z0-9' ]", " ", text.lower()).split()


def lead_trim_index(words: list, sent: dict) -> int:
    """Index of the first word of `sent` worth starting a clip on - skips
    leading "So, / And / But / Um / You know" so the opening is the actual
    statement. Never trims more than 4 words or past the sentence's middle."""
    i, end = sent["w0"], sent["w1"]
    limit = min(sent["w0"] + 4, sent["w0"] + (end - sent["w0"]) // 2)
    while i < limit:
        t = _norm_tokens(words[i]["word"])
        t2 = _norm_tokens(words[i + 1]["word"]) if i + 1 <= end else []
        if t and t2 and (t[0], t2[0]) in _LEAD_FILLER_PAIRS:
            i += 2
            continue
        if t and t[0] in _LEAD_FILLER:
            i += 1
            continue
        break
    return i


# ---------------------------------------------------------------------------
# Excluded zones: intro montage, sponsor reads, outro
# ---------------------------------------------------------------------------
def excluded_mask(sents: list, info: dict, duration: float) -> list:
    """True for sentences that must never be in a clip."""
    zones = []
    chapters = info.get("chapters") or []
    for ch in chapters:
        if _INTRO_CHAPTER_RE.search(ch.get("title") or ""):
            zones.append((ch.get("start_time", 0), ch.get("end_time", 0)))
    first_real = chapters[1]["start_time"] if len(chapters) > 1 and _INTRO_CHAPTER_RE.search(
        chapters[0].get("title") or "") else None
    # podcasts usually open with a montage of the best lines from later in
    # the episode (out of context, music under it) - skip at least 60s
    zones.append((0.0, max(60.0, min(first_real or 0.0, 240.0))))
    zones.append((duration - 45.0, duration + 1))
    out = []
    for s in sents:
        bad = any(a - 0.5 <= s["start"] < b for a, b in zones) or bool(_AD_RE.search(s["text"]))
        out.append(bad)
    # an ad read is several sentences - also drop the 2 sentences either side of a hit
    hits = [i for i, s in enumerate(sents) if _AD_RE.search(s["text"])]
    for i in hits:
        for j in range(max(0, i - 2), min(len(sents), i + 3)):
            out[j] = True
    return out


# ---------------------------------------------------------------------------
# Audience signals (heatmap / comment timestamps) -> 0..1 per sentence span
# ---------------------------------------------------------------------------
def audience_curve(info: dict, duration: float, comment_scores=None) -> np.ndarray | None:
    n = int(duration) + 1
    curve = np.zeros(n)
    have = False
    for seg in info.get("heatmap") or []:
        a, b = int(seg.get("start_time", 0)), int(seg.get("end_time", 0)) + 1
        curve[a:min(b, n)] = np.maximum(curve[a:min(b, n)], float(seg.get("value", 0)))
        have = True
    if have and curve.max() > 0:
        curve = curve / curve.max()
    if comment_scores is not None and len(comment_scores) and np.max(comment_scores) > 0:
        c = np.zeros(n)
        m = min(n, len(comment_scores))
        c[:m] = np.asarray(comment_scores[:m]) / np.max(comment_scores)
        curve = 0.6 * curve + 0.4 * c if have else c
        have = True
    return curve if have else None


def span_audience(curve, start: float, end: float) -> float:
    """Audience score of a span, 0..1, as a PERCENTILE against the whole
    video - peaks mark the payoff, so the span gets credit for its best
    part (top-quartile mean), not its average."""
    if curve is None:
        return 0.0
    a, b = int(start), max(int(start) + 1, int(end))
    seg = np.sort(curve[a:b])[::-1]
    if not len(seg):
        return 0.0
    top = float(seg[:max(1, len(seg) // 4)].mean())
    return float((curve < top).mean())


# ---------------------------------------------------------------------------
# LLM plumbing
# ---------------------------------------------------------------------------
def _pick_model(candidates: list) -> str | None:
    import clip
    if not clip._ensure_ollama_ready():
        return None
    for m in candidates:
        if clip._ollama_has_model(m):
            return m
    return None


def _llm_json(prompt: str, schema: dict, model: str, max_tokens: int = 900, temperature: float = 0.3,
              timeout: float = 300.0) -> dict | None:
    import clip
    for attempt in range(2):
        try:
            reply = clip._ollama_chat(prompt, timeout=timeout, max_tokens=max_tokens, temperature=temperature,
                                      json_schema=schema, model=model)
            reply = re.sub(r"<think>.*?</think>", "", reply or "", flags=re.S)
            return json.loads(reply or "{}")
        except Exception as e:
            print(f"  (LLM call failed: {e}{' - retrying' if attempt == 0 else ''})")
    return None


# ---------------------------------------------------------------------------
# Stage 1: proposer
# ---------------------------------------------------------------------------
_PROPOSE_SCHEMA = {
    "type": "object",
    "properties": {
        "topic": {"type": "string"},
        "moments": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "start": {"type": "integer"},
                "end": {"type": "integer"},
                "kind": {"type": "string"},
                "why": {"type": "string"},
            },
            "required": ["start", "end", "kind", "why"],
        }},
    },
    "required": ["topic", "moments"],
}

_WHAT_WORKS = (
    "WHAT GETS VIEWS (learned from real Shorts performance - in this order):\n"
    "- someone (especially a famous guest) revealing something SPECIFIC about their OWN life: their "
    "relationship or partner, family, kids, a confession, an insecurity, a private habit, a behind-the-scenes "
    "moment, a vivid memory with concrete details (an object, a place, an exact conversation)\n"
    "- a story with stakes that builds to a reveal or punchline\n"
    "- funny banter or a perfectly delivered line\n"
    "- a bold or counter-intuitive claim with the reasoning behind it\n"
    "- a surprising fact, number or insider detail\n\n"
    "WHAT FLOPS: generic advice or philosophy anyone could say ('protect your peace', 'be kind to "
    "yourself') - even from a celebrity; abstract talk with no concrete example; small talk; the host "
    "introducing or thanking the guest; anything that needs earlier context; sponsor reads; clips that trail "
    "off instead of ending on a strong line.\n"
)


def _format_lines(sents: list, ids: range, excluded: list) -> str:
    lines = []
    for i in ids:
        s = sents[i]
        tag = " [EXCLUDED]" if excluded[i] else ""
        lines.append(f"{s['id']} ({s['end'] - s['start']:.0f}s){tag}: {s['text']}")
    return "\n".join(lines)


def propose_moments(sents: list, excluded: list, video_title: str, model: str, per_chunk: int = 3,
                    log=print) -> list:
    """Returns candidate (start_idx, end_idx, kind, why) tuples (0-based)."""
    if not sents:
        return []
    out = []
    total = sents[-1]["end"]
    t0 = sents[0]["start"]
    chunk_starts = []
    while t0 < total:
        chunk_starts.append(t0)
        t0 += CHUNK_S - CHUNK_OVERLAP_S
    for ci, cs in enumerate(chunk_starts, 1):
        ids = [i for i, s in enumerate(sents) if cs <= s["start"] < cs + CHUNK_S]
        if not ids or all(excluded[i] for i in ids):
            continue
        text = _format_lines(sents, range(ids[0], ids[-1] + 1), excluded)
        prompt = (
            "You are the head editor of a podcast clip page with millions of followers on TikTok. You pick "
            "the moments that become 20-60 second vertical clips. You are picky: most of any conversation is "
            "NOT clip-worthy.\n\n"
            f'Episode: "{video_title}"\n\n'
            "Transcript excerpt - one numbered sentence per line, with how long it takes to say:\n"
            f"{text}\n\n"
            f"{_WHAT_WORKS}\n"
            "RULES for each moment you pick:\n"
            "- start = the sentence the clip OPENS on. It must grab a stranger in the first 3 seconds and make "
            "sense with ZERO context: a bold statement, a question, a surprising fact, or the tense start of "
            "a story. Never start on a sentence that refers back to something earlier ('that', 'he', "
            "'like I said', 'and then') or on small talk.\n"
            "- end = the sentence with the PAYOFF: the punchline, reveal, conclusion or most quotable line. "
            "The clip ends right after it.\n"
            "- The clip covers ONE idea or ONE story. Add up the seconds: 20 to 60 seconds total.\n"
            "- Never include lines marked [EXCLUDED].\n"
            f"- Pick at most {per_chunk} moments. If nothing here would make a stranger stop scrolling, "
            "return an empty list - that is the right answer for most excerpts.\n\n"
            'Reply as JSON: {"topic": "<what this excerpt is about, 1 line>", "moments": [{"start": <n>, '
            '"end": <n>, "kind": "claim|story|fact|funny|emotion|advice", "why": "<why a stranger keeps '
            'watching, 1 sentence>"}]}'
        )
        log(f"  reading transcript part {ci}/{len(chunk_starts)}...")
        res = _llm_json(prompt, _PROPOSE_SCHEMA, model, max_tokens=700, temperature=0.4)
        for m in (res or {}).get("moments", [])[:per_chunk]:
            try:
                a, b = int(m["start"]) - 1, int(m["end"]) - 1
            except Exception:
                continue
            if 0 <= a <= b < len(sents):
                out.append((a, b, str(m.get("kind", "")), str(m.get("why", ""))))
    return out


# ---------------------------------------------------------------------------
# Stage 1 (v2b): exhaustive scan - every ~45s window gets a quick judge score
# ---------------------------------------------------------------------------
_SCAN_KEYS = ["curiosity", "personal", "specific", "emotion", "standalone", "payoff"]
_SCAN_SCHEMA = {"type": "object", "properties": {k: {"type": "integer"} for k in _SCAN_KEYS}, "required": _SCAN_KEYS}


def _scan_prompt(text: str, video_title: str) -> str:
    return (
        "You predict how many views a TikTok clip from a podcast will get. Viewers know nothing about the "
        f'episode ("{video_title}").\n\nCLIP TRANSCRIPT:\n{text}\n\n'
        "Rate 1-10 using the FULL range (1 = nobody watches, 5 = typical clip, 10 = millions of views):\n"
        "- curiosity: after the first two sentences, does a stranger NEED to know what comes next?\n"
        "- personal: does someone reveal something private, specific or insider about THEIR OWN life or "
        "experience (relationship, family, a confession, an insecurity, a behind-the-scenes story)? Generic "
        "advice or philosophy anyone could say = 1-3.\n"
        "- specific: concrete details (a named person, an object, a place, a number, a vivid scene) vs "
        "abstract talk.\n"
        "- emotion: funny, moving, surprising or relatable enough to share or comment on.\n"
        "- standalone: understandable with zero context.\n"
        "- payoff: ends on a strong line, reveal or punchline.\n"
        'Reply JSON: {"curiosity": n, "personal": n, "specific": n, "emotion": n, "standalone": n, "payoff": n}'
    )


def window_ranges(sents: list, excluded: list, stride: float = 20.0, length: float = 45.0) -> list:
    """Sentence-aligned (a, b) windows starting roughly every `stride`
    seconds, each about `length` seconds long, never touching excluded
    sentences."""
    out, next_t = [], -1.0
    for a, s in enumerate(sents):
        if s["start"] < next_t or excluded[a]:
            continue
        b = a
        while b + 1 < len(sents) and not excluded[b + 1] and sents[b]["end"] - s["start"] < length:
            b += 1
        if sents[b]["end"] - s["start"] >= MIN_CLIP_S:
            out.append((a, b))
            next_t = s["start"] + stride
    return out


def scan_windows(words: list, info: dict, stride: float = 20.0, length: float = 45.0, model: str | None = None,
                 log=print, sents: list | None = None, excluded: list | None = None,
                 cache_dir: str | None = None) -> list:
    duration = float(info.get("duration") or words[-1]["end"])
    sents = sents or build_sentences(words)
    excluded = excluded or excluded_mask(sents, info, duration)
    model = model or _pick_model(JUDGE_MODELS)
    title = info.get("title") or ""
    wins = window_ranges(sents, excluded, stride, length)
    cache_key = hashlib.sha1((model + _scan_prompt("", title) + json.dumps(wins)).encode()).hexdigest()[:16]
    if cache_dir:
        cf = Path(cache_dir) / f"scan_{cache_key}.json"
        if cf.exists():
            try:
                log("  (using cached scan)")
                return json.loads(cf.read_text())
            except Exception:
                pass
    out = []
    for k, (a, b) in enumerate(wins, 1):
        if k % 20 == 0:
            log(f"  scanned {k}/{len(wins)} windows...")
        text = "\n".join(s["text"] for s in sents[a:b + 1])
        r = _llm_json(_scan_prompt(text, title), _SCAN_SCHEMA, model, max_tokens=80, temperature=0.2)
        if not r:
            continue
        try:
            sc = sum(RUBRIC_WEIGHTS[k2] * max(1, min(10, int(r[k2]))) for k2 in RUBRIC_WEIGHTS)
        except Exception:
            continue
        out.append({"a": a, "b": b, "start": sents[a]["start"], "end": sents[b]["end"], "score": sc,
                    "text": text.replace("\n", " ")})
    if cache_dir and out:
        try:
            (Path(cache_dir) / f"scan_{cache_key}.json").write_text(json.dumps(out))
        except Exception:
            pass
    return out


# ---------------------------------------------------------------------------
# Boundary repair (deterministic)
# ---------------------------------------------------------------------------
def repair_bounds(a: int, b: int, sents: list, excluded: list) -> tuple | None:
    """Pulls a proposed [a, b] sentence range into shape: no excluded
    sentences, 18-75s long. Returns (a, b) or None."""
    if any(excluded[a:b + 1]):
        # keep the longest clean run inside the range
        best, run = None, None
        for i in range(a, b + 1):
            if excluded[i]:
                run = None
                continue
            run = (run[0], i) if run else (i, i)
            if best is None or run[1] - run[0] > best[1] - best[0]:
                best = run
        if best is None:
            return None
        a, b = best
    dur = lambda x, y: sents[y]["end"] - sents[x]["start"]  # noqa: E731
    # too short: grow forward (the payoff may be a beat later), then back
    while dur(a, b) < MIN_CLIP_S:
        if b + 1 < len(sents) and not excluded[b + 1] and dur(a, b + 1) <= TARGET_MAX_S:
            b += 1
        elif a - 1 >= 0 and not excluded[a - 1] and dur(a - 1, b) <= TARGET_MAX_S:
            a -= 1
        else:
            return None
    if dur(a, b) > HARD_MAX_S:
        return None
    return a, b


_ANSWER_RE = re.compile(r"^(?:(?:so|well|yeah|um|uh)[, ]+)*(?:for me|i would say|i'd say|i'd have to say|"
                        r"i would have to say|i think for me|honestly,? for me|definitely|absolutely|yes|no)\b", re.I)
_BACKREF_RE = re.compile(
    r"^(?:(?:and|so|but|yeah|well|um|uh|then|like)[, ]+)*(?:i did that|i did it|that'?s (?:why|what|how|when)|that was|"
    r"that is|this is why|which|because of that|it was|it's (?:like|just)|so that|and that|he |she |they |"
    r"it |that |this |those |these |him |her |them )", re.I)


def fix_start(a: int, sents: list, excluded: list, max_back: int = 3) -> int:
    """Deterministic safety net for openings that can't stand alone:
    a sentence Whisper started in lowercase is a fragment of the previous
    one, and an opening that points back ('I did that', 'that's why', a
    leading 'she'/'it' in continuous speech) needs the sentence before it."""
    for _ in range(max_back):
        if a == 0 or excluded[a - 1]:
            break
        t = sents[a]["text"].lstrip(" \"'-")
        prev_gap = sents[a]["start"] - sents[a - 1]["end"]
        fragment = bool(t) and t[0].islower() and not t.lower().startswith(("i ", "i'"))
        backref = bool(_BACKREF_RE.match(t)) and prev_gap < 2.0
        if not (fragment or backref):
            break
        a -= 1
    # an answer ("So for me, I'd say...") needs its question: start on it if it's just before
    if _ANSWER_RE.match(sents[a]["text"].lstrip(" \"'-")):
        for q in range(a - 1, max(-1, a - 5), -1):
            if excluded[q]:
                break
            if sents[q]["text"].rstrip().endswith("?"):
                return q
    return a


def opening_broken(a: int, sents: list) -> bool:
    """True when the clip still starts on a fragment / back-reference (fix_start
    couldn't pull in the setup without breaking the length limit)."""
    t = sents[a]["text"].lstrip(" \"'-")
    if not t or a == 0:
        return False
    gap = sents[a]["start"] - sents[a - 1]["end"]
    return (t[0].islower() and not t.lower().startswith(("i ", "i'"))) or \
        (bool(_BACKREF_RE.match(t)) and gap < 2.0)


_REFINE_SCHEMA = {
    "type": "object",
    "properties": {"start": {"type": "integer"}, "end": {"type": "integer"}, "reason": {"type": "string"}},
    "required": ["start", "end", "reason"],
}


def refine_bounds(a: int, b: int, sents: list, excluded: list, model: str, before: int = 8,
                  after: int = 5) -> tuple:
    """Editor pass: shows the LLM the proposed clip PLUS the sentences around
    it and lets it move the start earlier (to include setup a stranger needs
    - e.g. 'my therapist told me to find a photo of myself' before 'so I
    pasted it on my mirror') or later (skip throat-clearing), and the end to
    the payoff. Falls back to the original range on any problem."""
    lo = max(0, a - before)
    while lo < a and excluded[lo]:
        lo += 1
    hi = min(len(sents) - 1, b + after)
    while hi > b and excluded[hi]:
        hi -= 1
    lines = []
    for i in range(lo, hi + 1):
        mark = ">>" if a <= i <= b else "  "
        lines.append(f"{mark} {sents[i]['id']} ({sents[i]['end'] - sents[i]['start']:.0f}s): {sents[i]['text']}")
    prompt = (
        "You are editing a short vertical clip from a podcast. The lines marked >> are the rough cut; the "
        "unmarked lines around it are the surrounding conversation.\n\n" + "\n".join(lines) + "\n\n"
        "Choose the exact first and last line numbers for the final clip:\n"
        "- START: the clip must make complete sense to a stranger AND grab them immediately. Check the first "
        "line: if it says 'I did that', 'that's why', 'she', 'it', 'he' or continues a story, the stranger is "
        "lost - include the earlier line(s) that set it up (e.g. the advice someone gave before 'so I did "
        "that'). If the rough cut "
        "opens mid-story or depends on something said just before (who 'she' is, what 'it' refers to, the "
        "setup of a story), move the start EARLIER to include that setup. If it opens with throat-clearing, "
        "filler or a dull lead-in, move it LATER to the first strong line.\n"
        "- END: the line with the payoff (punchline, reveal, conclusion, best quote). Cut right after it - "
        "don't trail off into the next topic.\n"
        "- Total length 20-75 seconds (add up the seconds).\n"
        'Reply JSON: {"start": <line number>, "end": <line number>, "reason": "<short>"}'
    )
    res = _llm_json(prompt, _REFINE_SCHEMA, model, max_tokens=200, temperature=0.0)
    if not res:
        return a, b
    try:
        na, nb = int(res["start"]) - 1, int(res["end"]) - 1
    except Exception:
        return a, b
    if not (lo <= na <= nb <= hi) or any(excluded[na:nb + 1]):
        return a, b
    if not (MIN_CLIP_S <= sents[nb]["end"] - sents[na]["start"] <= HARD_MAX_S):
        return a, b
    return na, nb


# ---------------------------------------------------------------------------
# Stage 2: judge
# ---------------------------------------------------------------------------
_JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "curiosity": {"type": "integer"},
        "personal": {"type": "integer"},
        "specific": {"type": "integer"},
        "emotion": {"type": "integer"},
        "standalone": {"type": "integer"},
        "payoff": {"type": "integer"},
        "hook": {"type": "integer"},
        "best_opening_line": {"type": "integer"},
        "best_ending_line": {"type": "integer"},
        "teaser_line": {"type": "integer"},
    },
    "required": ["summary", "curiosity", "personal", "specific", "emotion", "standalone", "payoff", "hook",
                 "best_opening_line", "best_ending_line", "teaser_line"],
}


def judge_moment(sents: list, a: int, b: int, video_title: str, model: str) -> dict | None:
    """Scores one candidate clip. The rubric was chosen by testing against
    REAL Shorts performance (tools/judge_lab.py): it separates a channel's
    official Shorts from random stretches of the same episode (AUC ~0.9),
    where the earlier 'hook/standalone/payoff/interest/focus' rubric ranked
    them backwards. What it rewards most: a stranger NEEDING to know what
    comes next, a person revealing something specific about their own life,
    and concrete details - not generic advice."""
    lines = "\n".join(f"{k}. {sents[i]['text']}" for k, i in enumerate(range(a, b + 1), 1))
    n = b - a + 1
    prompt = (
        "You predict how many views a TikTok clip from a podcast will get. Viewers know nothing about the "
        f'episode ("{video_title}").\n\nCLIP TRANSCRIPT (numbered lines):\n{lines}\n\n'
        "Rate 1-10 using the FULL range (1 = nobody watches, 5 = typical clip, 10 = millions of views):\n"
        "- curiosity: after the first two sentences, does a stranger NEED to know what comes next?\n"
        "- personal: does someone reveal something private, specific or insider about THEIR OWN life or "
        "experience (relationship, family, a confession, an insecurity, a behind-the-scenes story)? Generic "
        "advice or philosophy anyone could say = 1-3.\n"
        "- specific: concrete details (a named person, an object, a place, a number, a vivid scene) vs "
        "abstract talk.\n"
        "- emotion: funny, moving, surprising or relatable enough to share or comment on.\n"
        "- standalone: understandable with zero context.\n"
        "- payoff: ends on a strong line, reveal or punchline.\n"
        "- hook: does line 1 ON ITS OWN stop the scroll?\n"
        f"Also give, by line number 1-{n}: best_opening_line (usually 1; later only if the lines before it "
        f"are throat-clearing), best_ending_line (the payoff line - usually {n}), and teaser_line (the most "
        "gripping complete line to flash at the very start as a teaser; 0 if line 1 already is).\n"
        'Reply JSON: {"summary": "...", "curiosity": n, "personal": n, "specific": n, "emotion": n, '
        '"standalone": n, "payoff": n, "hook": n, "best_opening_line": n, "best_ending_line": n, '
        '"teaser_line": n}'
    )
    res = _llm_json(prompt, _JUDGE_SCHEMA, model, max_tokens=380, temperature=0.0)
    if not res:
        return None
    try:
        scores = {k: max(1, min(10, int(res[k]))) for k in list(RUBRIC_WEIGHTS) + ["hook"]}
    except Exception:
        return None
    res.update(scores)
    res["score"] = sum(RUBRIC_WEIGHTS[k] * scores[k] for k in RUBRIC_WEIGHTS)
    return res


_SPEAKER_SCHEMA = {"type": "object",
                   "properties": {"reasoning": {"type": "string"},
                                  "speaker": {"type": "string", "enum": ["host", "guest", "both"]}},
                   "required": ["reasoning", "speaker"]}


def host_name(info: dict) -> str:
    """'Jay Shetty Podcast' -> 'Jay Shetty'."""
    ch = (info.get("channel") or info.get("uploader") or "").strip()
    return re.sub(r"\s*\b(podcast|show|official|clips|tv|channel)\b\s*", " ", ch, flags=re.I).strip()


def speaker_of(sents: list, a: int, b: int, host: str, guests: list, model: str) -> str:
    """Who talks in the clip: 'host', 'guest' or 'both'. The transcript has no
    speaker labels, so the model gets the names (and its own knowledge of
    their lives) plus the lines before the clip. Tested: it catches the host
    telling his own story (Jay Shetty on losing his teacher, in the Kendall
    Jenner episode) that the clip-only judge credited to the guest."""
    if not host:
        return "both"
    before = "\n".join("  " + x["text"] for x in sents[max(0, a - 6):a])
    clip_t = "\n".join(">> " + x["text"] for x in sents[a:b + 1])
    prompt = (f"A podcast transcript without speaker labels. HOST: {host}. GUEST(S): "
              f"{', '.join(guests) or 'unknown'}.\nUse what you know about these people (their life story, job, "
              "family, history) and conversational clues (who asks questions, who says 'you' to whom, who "
              f"answers).\n\nBEFORE THE CLIP:\n{before}\n\nCLIP (>>):\n{clip_t}\n\n"
              "Who speaks MOST of the CLIP lines? Think briefly, then answer. "
              'Reply JSON: {"reasoning": "...", "speaker": "host|guest|both"}')
    r = _llm_json(prompt, _SPEAKER_SCHEMA, model, max_tokens=250, temperature=0.0)
    return r["speaker"] if r and r.get("speaker") in ("host", "guest", "both") else "both"


# ---------------------------------------------------------------------------
# Title (on-screen headline)
# ---------------------------------------------------------------------------
_TITLE_SCHEMA = {
    "type": "object",
    "properties": {"speaker": {"type": "string"}, "speaker_sure": {"type": "boolean"},
                   "options": {"type": "array", "items": {"type": "string"}}, "best": {"type": "integer"}},
    "required": ["speaker", "speaker_sure", "options", "best"],
}
_HYPE = re.compile(r"\b(insane|shocking|crazy|unbelievable|mind[- ]?blowing|truth|secret|you won'?t believe|"
                   r"jaw[- ]?dropping|epic|wild|must[- ]?watch|game[- ]?changer|this changes everything)\b", re.I)
_PROFANITY = re.compile(r"\b(shit\w*|fuck\w*|bitch\w*|ass(hole)?|damn|dick|pussy|cunt|bastard|hell)\b", re.I)


def people_in_title(video_title: str) -> list:
    """Names in the episode title: the part before the first ':' / '|' / '-'
    (when it's a short name), plus names after with/and/until/&/feat
    ('Selena Gomez: I Never Felt Safe Until Benny' -> Selena Gomez, Benny)."""
    out = []
    g = guest_from_title(video_title)
    if g:
        out += [x.strip().title() if x.isupper() else x.strip()
                for x in re.split(r"\s*(?:&|,| and | x )\s*", g) if x.strip()]
    for m in re.finditer(r"\b(?:with|and|until|&|ft\.?|feat\.?)\s+([A-Z][a-z'’]+(?:\s[A-Z][a-z'’]+)?)", video_title,
                         re.I):
        n = m.group(1)
        if n.split()[0].lower() not in {"the", "how", "why", "what", "this", "my", "i", "you", "your", "me"} \
                and n not in out and not any(n in o for o in out):
            out.append(n)
    return out


def guest_from_title(video_title: str) -> str:
    """'Matthew McConaughey: Life Got Easy...' -> 'Matthew McConaughey';
    'Kim Kardashian on Failing...' -> 'Kim Kardashian';
    '"How I Knew" - Selena Gomez & Benny Blanco EXCLUSIVE' -> 'Selena Gomez & Benny Blanco'."""
    t = re.sub(r"[‘’“”\"]", "", video_title).strip()
    def name_like(x: str) -> bool:
        ws = x.split()
        return (1 <= len(ws) <= 7 and all(w[:1].isupper() or w in ("&", "and", "x") for w in ws)
                and ws[0].lower() not in ("how", "why", "what", "the", "this", "do", "i", "my", "you", "if", "when"))
    for sep in (":", " | ", " - ", " — ", " – "):
        if sep in t:
            head, tail = t.split(sep, 1)
            head = head.strip()
            if name_like(head) and len(head.split()) <= 4:
                return head
            tail = re.sub(r"\b(EXCLUSIVE|PODCAST|INTERVIEW|FULL EPISODE)\b.*$", "", tail.strip()).strip(" |-")
            if name_like(tail):
                return tail
    m = re.match(r"^([A-Z][\w.-]+(?: [A-Z][\w.-]+){0,3}) (?:on|talks|says|reveals|opens up|explains|shares|"
                 r"gets real|breaks down)\b", t)
    if m:
        return m.group(1)
    m = re.match(r"^([A-Z][\w.-]+(?: [A-Z][\w.-]+){1,2})['’]s\b", t)   # "Kim Kardashian's Life Fell Apart"
    return m.group(1) if m else ""


def sanitize_title(text: str) -> str:
    """Cleans an LLM headline: no quotes/markdown/emoji/hashtags/brackets,
    at most one 'Name: phrase' colon, single spaces, no trailing period."""
    t = re.sub(r"#\w+", "", text or "")                                 # hashtags, whole
    t = re.sub(r"[*_`#\"“”«»]|\[.*?\]|\(.*?\)", "", t)
    t = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️]", "", t)   # emoji
    t = t.replace("\n", " ").replace("—", "-").replace("–", "-").replace("’", "'").replace("‘", "'")
    if t.count(":") > 1:
        head, rest = t.split(":", 1)
        t = head + ":" + rest.replace(":", " -")
    t = re.sub(r"\s+", " ", t).strip(" .-,;")
    t = re.sub(r"\s+:", ":", t)
    words = t.split()
    if sum(1 for w in words if w.isupper() and len(w) > 1) > 2:   # SHOUTING -> sentence case
        head, sep, rest = t.partition(":") if ":" in t else ("", "", t)
        rest = rest.lower()
        head = head.title() if head.isupper() else head
        t = f"{head}:{rest}" if sep else rest
    t = re.sub(r"\bi\b", "I", t)
    t = re.sub(r"\bi'(m|ve|ll|d)\b", lambda m: "I'" + m.group(1), t)
    return t[:1].upper() + t[1:] if t else t


_VAGUE = {"this", "that", "what", "when", "really", "changed", "whole", "life", "want", "feel", "felt", "like",
          "about", "just", "know", "thing", "things", "everything", "something", "always", "never", "love",
          "have", "having", "being", "with", "them", "they", "your", "were", "will", "would", "could",
          "away", "time", "much", "very", "there", "their", "people", "lot", "good", "great", "best", "make"}


def title_ok(t: str, clip_text: str) -> bool:
    words = t.replace(":", " ").split()
    if not 3 <= len(words) <= 10 or len(t) > 56:
        return False
    if _HYPE.search(t) or _PROFANITY.search(t):
        return False
    phrase = t.split(":", 1)[1] if ":" in t else t
    # the phrase must be grounded in the clip: most of its content words appear in the transcript
    clip_tokens = set(_norm_tokens(clip_text))
    content = [w for w in _norm_tokens(phrase) if len(w) > 3 and w not in _VAGUE]
    if not content:
        return False
    if content and sum(1 for w in content if w in clip_tokens or w.rstrip("s") in clip_tokens) / len(content) < 0.5:
        return False
    return True


def write_title(sents: list, a: int, b: int, video_title: str, summary: str, model: str,
                host: str = "", speaker_role: str = "guest") -> str | None:
    clip_text = " ".join(s["text"] for s in sents[a:b + 1])
    people = people_in_title(video_title)
    prompt = (
        "Write the on-screen headline for a podcast TikTok clip, in the style of the most-viewed clip pages. "
        "Format: \"<Speaker name>: <short phrase in the speaker's own voice>\" - the phrase is 3-7 lowercase "
        "words, close to something they actually say, that makes a stranger curious WITHOUT giving away the "
        "punchline.\n\n"
        "Real examples that got millions of views:\n"
        "- Priyanka: Nick wrote my roast jokes\n"
        "- Michelle Obama: he can't be everything\n"
        "- Kendall: the photo on my bathroom mirror\n"
        "- Kim Kardashian: I packed shoes, not photos\n"
        "- Cardi B: the question no one wants to ask\n\n"
        f'Episode title: "{video_title}"\n'
        f"People on this episode: {', '.join(people) if people else 'unknown'}"
        + (f"; host: {host}" if host else "") + "\n"
        f"What happens in the clip: {summary}\n"
        f"Clip transcript: {clip_text}\n\n"
        "FIRST decide who is speaking the key line, using clues in the transcript: someone who says "
        "'she'/'her' about a person is not that person; someone describing their own career, partner or "
        "childhood is that person. Set speaker_sure to true ONLY if the clues make it clear; a wrong name is "
        "much worse than no name.\n"
        "Rules: use the name people know them by (first name is fine for very famous people); the phrase "
        "must name the CONCRETE topic (an object, person, place, event or number from the transcript - e.g. "
        "'shoes', 'the bar exam', 'my kids', 'teenage phase'), never just pronouns and feelings like 'it "
        "changed my life' or 'you want to run away'; the phrase uses words from the transcript; no hype words (insane, shocking, crazy, secret, truth); no swearing; no "
        "hashtags, emojis or quote marks; never invent facts.\n"
        'Reply JSON: {"speaker": "<name or unknown>", "speaker_sure": true|false, "options": ["<Name>: ...", '
        '"<Name>: ...", "<Name>: ...", "<Name>: ..."], "best": <1-4>}'
    )
    res = _llm_json(prompt, _TITLE_SCHEMA, model, max_tokens=300, temperature=0.2)
    if not res:
        return None
    sure = bool(res.get("speaker_sure")) and str(res.get("speaker", "")).lower() not in ("", "unknown")
    # Without speaker diarization a transcript can't reliably say WHO is
    # talking (tested: a clip of Benny Blanco got titled "Selena Gomez: ...").
    # So a name is only used for a single-guest episode, and only for that
    # guest - never the host, never when two or more guests are on.
    spk = str(res.get("speaker", "")).lower()
    is_host = bool(host) and host.split()[0].lower() in spk
    if len(people) != 1:
        sure = False
    else:
        # one guest: they say most quotable lines, so name them unless the
        # model thinks the host is the one talking
        sure = not is_host and speaker_role == "guest"
    opts = []
    for o in res.get("options", []):
        if not isinstance(o, str):
            continue
        o = sanitize_title(o)
        if ":" in o:
            o = o.split(":", 1)[1].strip()
        if sure:
            # the name the model used if it's a form of the guest's name ("Kim K"), else the full name
            name = str(res.get("speaker", "")).strip()
            guest = people[0]
            if not name or not (name.lower() in guest.lower() or guest.split()[0].lower() in name.lower()) \
                    or len(name) > 24:
                name = guest
            o = f"{name}: {o[:1].lower() + o[1:] if not o.startswith(('I ', "I'")) else o}"
        else:
            o = o[:1].upper() + o[1:]
        opts.append(o)
    best = res.get("best", 1)
    order = ([best - 1] if isinstance(best, int) and 0 < best <= len(opts) else []) + list(range(len(opts)))
    for i in order:
        if title_ok(opts[i], clip_text):
            return opts[i]
    return None


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def select_clips(words: list, info: dict, num_clips: int = 5, comment_scores=None,
                 required_keywords: list | None = None, log=print, want_teaser: bool = True,
                 want_title: bool = True, cache_dir: str | None = None) -> tuple:
    """Main entry point. Returns (clips, report). Each clip is a dict:
        start, end        - cut points in seconds (sentence-snapped, padded)
        words             - Whisper words inside the cut
        teaser            - None or {start, end, words} (one whole sentence)
        title             - on-screen headline or None
        score, judge      - final score and the judge's rubric
    `report` holds every candidate with its scores (saved for grading)."""
    t_start = time.time()
    duration = float(info.get("duration") or words[-1]["end"])
    video_title = info.get("title") or ""
    sents = build_sentences(words)
    excluded = excluded_mask(sents, info, duration)
    if required_keywords:
        pat = re.compile("|".join(re.escape(k) for k in required_keywords if k.strip()), re.I)
    else:
        pat = None
    curve = audience_curve(info, duration, comment_scores)

    proposer = _pick_model(PROPOSER_MODELS)
    judge = _pick_model(JUDGE_MODELS)
    if not proposer or not judge:
        log("Local LLM unavailable - can't pick moments with judgment; no clips (a bad clip is worse "
            "than none)")
        return [], {"error": "no LLM"}
    log(f"Picking moments with {proposer} (proposer) and {judge} (judge); "
        f"{len(sents)} sentences, {sum(excluded)} excluded (intro/ads/outro)"
        + ("; using YouTube audience data" if curve is not None else ""))

    # Candidates come from an exhaustive scan: every ~45s window of the episode
    # gets a quick judge score (validated against real Shorts views: the best
    # official Short of a test episode ranked #2 of 100 windows). The LLM
    # "proposer" that read whole chunks missed different moments every run.
    log("Scanning the whole episode for clip-worthy moments...")
    scanned = scan_windows(words, info, model=judge, log=log, sents=sents, excluded=excluded,
                           cache_dir=cache_dir)
    for w in scanned:
        w["score"] += 0.6 * span_audience(curve, w["start"], w["end"])
    raw = []
    for w in sorted(scanned, key=lambda w: -w["score"]):
        if len(raw) >= max(8, num_clips * 3):
            break
        if any(w["start"] < sents[r[1]]["end"] - 10 and w["end"] > sents[r[0]]["start"] + 10 for r in raw):
            continue  # overlaps a better window already taken
        raw.append((w["a"], w["b"], "scan", f"scan score {w['score']:.2f}"))
    if USE_PROPOSER:
        raw += propose_moments(sents, excluded, video_title, proposer, log=log)
    log(f"{len(raw)} candidate moment(s) to edit and judge")

    seen, cands = set(), []
    for a, b, kind, why in raw:
        fixed = repair_bounds(a, b, sents, excluded)
        if not fixed or fixed in seen:
            continue
        seen.add(fixed)
        ra, rb = refine_bounds(fixed[0], fixed[1], sents, excluded, judge)
        fa = fix_start(ra, sents, excluded)
        if sents[rb]["end"] - sents[fa]["start"] <= HARD_MAX_S:
            ra = fa
        if (ra, rb) in seen and (ra, rb) != fixed:
            continue
        seen.add((ra, rb))
        # two proposals that refine to nearly the same clip are one candidate
        if any(abs(sents[ra]["start"] - sents[c["a"]]["start"]) < 4 and abs(sents[rb]["end"] - sents[c["b"]]["end"]) < 4
               for c in cands):
            continue
        cands.append({"a": ra, "b": rb, "kind": kind, "why": why, "proposed": fixed})

    host, guests = host_name(info), people_in_title(video_title)
    for c in cands:
        j = judge_moment(sents, c["a"], c["b"], video_title, judge)
        if not j:
            continue
        c["judge"] = j
        # the judge may tighten the clip: start later / end earlier
        n = c["b"] - c["a"] + 1
        ob = j.get("best_ending_line", n)
        na, nb = c["a"], c["b"]
        # (the start is owned by refine_bounds, which can see the setup before
        # the clip; the judge only sees the clip, so it may only trim the end)
        if isinstance(ob, int) and 1 <= ob < n:
            nb = c["a"] + ob - 1
        if (na, nb) != (c["a"], c["b"]) and nb >= na and \
                sents[nb]["end"] - sents[na]["start"] >= MIN_CLIP_S:
            c["a"], c["b"] = na, nb
            c["tightened"] = True
        c["audience"] = span_audience(curve, sents[c["a"]]["start"], sents[c["b"]]["end"])
        c["score"] = j["score"] + 1.0 * c["audience"]
        if opening_broken(c["a"], sents):
            c["score"] -= 1.0          # starts mid-thought and the setup didn't fit
        if pat and not pat.search(" ".join(s["text"] for s in sents[c["a"]:c["b"] + 1])):
            c["score"] -= 100  # campaign requires a keyword this clip doesn't have
        log(f"  {sents[c['a']]['start']:7.1f}s {sents[c['b']]['end'] - sents[c['a']]['start']:4.0f}s  "
            f"score {c['score']:.2f} (judge {j['score']:.1f}, audience {c['audience']:.2f})  "
            f"{j.get('summary', '')[:90]}")

    judged = sorted([c for c in cands if "score" in c], key=lambda c: -c["score"])
    chosen = []
    for c in judged:
        if len(chosen) >= num_clips:
            break
        if c["judge"]["score"] < MIN_FINAL_SCORE and chosen:
            continue
        s0, e0 = sents[c["a"]]["start"], sents[c["b"]]["end"]
        if any(not (e0 + 40 < sents[o["a"]]["start"] or s0 > sents[o["b"]]["end"] + 40) for o in chosen):
            continue
        chosen.append(c)

    clips = []
    for c in chosen:
        a, b = c["a"], c["b"]
        w_first = lead_trim_index(words, sents[a])
        prev_end = words[w_first - 1]["end"] if w_first > 0 else 0.0
        start = max(prev_end + 0.02, words[w_first]["start"] - 0.10)
        nxt_start = words[sents[b]["w1"] + 1]["start"] if sents[b]["w1"] + 1 < len(words) else duration
        end = min(nxt_start - 0.03, words[sents[b]["w1"]]["end"] + 0.30)
        clip = {"start": start, "end": end, "words": words[w_first:sents[b]["w1"] + 1],
                "teaser": None, "title": None, "score": round(c["score"], 2), "judge": c["judge"],
                "kind": c["kind"], "why": c["why"], "audience": round(c["audience"], 2),
                "first_sentence": sents[a]["text"], "last_sentence": sents[b]["text"]}
        j = c["judge"]
        if want_teaser and j["hook"] < HOOK_OK:
            tl = j.get("teaser_line", 0)
            if isinstance(tl, int) and 1 < tl <= (b - a + 1):
                ts = sents[a + tl - 1]
                n_words = ts["w1"] - ts["w0"] + 1
                if ts["end"] - ts["start"] <= TEASER_MAX_S and 4 <= n_words <= TEASER_MAX_WORDS \
                        and a + tl - 1 != b:  # never spoil the payoff line itself
                    tw0 = lead_trim_index(words, ts)
                    clip["teaser"] = {"start": max(0.0, words[tw0]["start"] - 0.08),
                                      "end": words[ts["w1"]]["end"] + 0.25,
                                      "words": words[tw0:ts["w1"] + 1], "text": ts["text"]}
        if want_title:
            try:
                # only decides whether the title may carry the guest's name (a wrong
                # 'host' just means no name); it no longer changes the ranking - text-only
                # speaker guesses were wrong too often (see BUILD_NOTES)
                c["speaker"] = speaker_of(sents, a, b, host, guests, judge)
                clip["title"] = write_title(sents, a, b, video_title, j.get("summary", ""), judge,
                                            host=info.get("channel") or "",
                                            speaker_role=c.get("speaker", "both"))
            except Exception as e:  # a missing title must never cost the clip
                log(f"  (title failed: {e})")
        clips.append(clip)
        log(f"Clip {len(clips)}: {start:.1f}-{end:.1f}s score {clip['score']} | opens: \"{sents[a]['text'][:70]}\""
            + (f" | teaser: \"{clip['teaser']['text'][:60]}\"" if clip["teaser"] else "")
            + (f" | title: \"{clip['title']}\"" if clip["title"] else ""))

    report = {
        "video_title": video_title, "proposer": proposer, "judge": judge, "seconds": round(time.time() - t_start),
        "candidates": [{"start": round(sents[c["a"]]["start"], 1), "end": round(sents[c["b"]]["end"], 1),
                        "kind": c["kind"], "why": c["why"], "score": round(c.get("score", 0), 2),
                        "judge": c.get("judge"), "audience": round(c.get("audience", 0), 2), "speaker": c.get("speaker"),
                        "text": " ".join(s["text"] for s in sents[c["a"]:c["b"] + 1])} for c in cands],
    }
    return clips, report
