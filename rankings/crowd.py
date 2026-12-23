"""
What real viewers say about each clip, from the source video's YouTube
comments.

Two kinds of comment count:
  - timestamp comments ("2:31 💀") - turned into a per-second curve by
    clip.comment_timestamp_scores and mixed with Most Replayed in
    picker.find_candidates;
  - describing comments ("the guy on the slide had me crying") - the local
    AI matches each one to the clip it's about (comment_votes below).

Each comment counts more the more likes it has.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import moments  # noqa: E402

MAX_COMMENTS = 60          # the most-liked ones; past this it's mostly noise
_TS_ONLY = re.compile(r"^\W*(\d{1,2}:\d{2}(:\d{2})?\W*)+$")
_SKIP = re.compile(r"(?i)\b(first|who('s| is) (here|watching)|subscribe|giveaway|sponsor|nobody|anyone (in|watching) 20)\b")


def slim_comments(comments, limit: int = 200) -> list:
    """Top comments as [{text, likes}], most-liked first (what's saved with a job)."""
    out = []
    for c in comments or []:
        t = re.sub(r"\s+", " ", str(c.get("text") or "")).strip()
        if t:
            out.append({"text": t[:300], "likes": int(c.get("like_count") or c.get("likes") or 0)})
    out.sort(key=lambda c: -c["likes"])
    return out[:limit]


def usable(comments: list) -> list:
    """Comments that can describe a clip: not bare timestamps, not spam."""
    out = []
    for c in comments or []:
        t = c.get("text") or ""
        if len(t) < 8 or _TS_ONLY.match(t) or _SKIP.search(t):
            continue
        out.append(c)
    return out[:MAX_COMMENTS]


_SCHEMA = {
    "type": "object",
    "properties": {"matches": {"type": "array", "items": {
        "type": "object",
        "properties": {"comment": {"type": "integer"}, "clip": {"type": "integer"}},
        "required": ["comment", "clip"]}}},
    "required": ["matches"],
}


def comment_votes(cands: list, comments_by_source: dict, model: str | None, log=print) -> dict:
    """{candidate id: 0..1} - how much viewers talk about each clip, from
    comments that describe it. Comments of one source only vote for clips
    from that source. Empty when there are no comments or no AI."""
    if not model:
        return {}
    raw = {}
    for si, comments in comments_by_source.items():
        mine = [c for c in cands if c["source_index"] == si]
        coms = usable(comments)
        if not mine or len(coms) < 3:
            continue
        clips = "\n".join(f"{k + 1}. {c.get('summary') or c.get('label') or c.get('text', '')[:120]}"
                          for k, c in enumerate(mine))
        lines = "\n".join(f"{k + 1}. {c['text'][:200]}" for k, c in enumerate(coms))
        j = moments._llm_json(
            "These are clips from one YouTube compilation, and the video's top comments.\n"
            "For each comment that is clearly about ONE of the clips (it mentions what happens in it), "
            "say which clip. Skip comments that are general or don't match any clip - most won't match.\n\n"
            f"CLIPS:\n{clips}\n\nCOMMENTS:\n{lines}\n\n"
            "Answer with matches: [{comment: number, clip: number}].",
            _SCHEMA, model, max_tokens=700, temperature=0.1, timeout=240)
        n = 0
        for m in (j or {}).get("matches") or []:
            ci, k = int(m.get("comment") or 0) - 1, int(m.get("clip") or 0) - 1
            if 0 <= ci < len(coms) and 0 <= k < len(mine):
                cid = mine[k]["id"]
                raw[cid] = raw.get(cid, 0.0) + 1.0 + math.log1p(coms[ci]["likes"])
                n += 1
        log(f"  comments: {n} of {len(coms)} top comments point at a clip from source {si + 1}")
    if not raw:
        return {}
    top = max(raw.values())
    return {k: round(v / top, 3) for k, v in raw.items()}
