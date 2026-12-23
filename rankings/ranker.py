"""
Chooses which candidates make the video and which slot each one gets.

Slot rule (agreed with the user 2026-12-19, see STYLE_GUIDE.md):
  #N (first shown)  = the strongest clip overall, so the video opens hard
  #1 (last shown)   = the second-strongest, so the payoff is still great
  #N-1 .. #2        = the rest (3rd best and down), calmer middle; the
                      better of them sits nearer #1 so energy rises
"""
from __future__ import annotations

import re

import numpy as np


def _tokens(text: str) -> set:
    return set(re.sub(r"[^a-z0-9 ]", " ", (text or "").lower()).split())


def same_picture(fa: list, fb: list, thresh: float = 14.0) -> bool:
    """True when any frame of one moment closely matches a frame of the
    other (mean pixel difference on tiny grayscale thumbnails)."""
    if not fa or not fb:
        return False
    A, B = np.array(fa, dtype=float), np.array(fb, dtype=float)
    hits = 0
    for x in A:
        d = np.abs(B - x).mean(axis=1).min()
        if d < thresh:
            hits += 1
    return hits >= max(1, len(A) // 2)


def _label_tokens(c: dict) -> set:
    return _tokens(re.sub(r"[^\w\s]", "", c.get("label") or ""))


def near_duplicate(a: dict, b: dict) -> bool:
    """Same source and overlapping/near in time, or (across sources) the
    same speech - e.g. the same clip re-uploaded by two channels."""
    if a["source_index"] == b["source_index"]:
        # talk moments: too close in time = the same bit; action clips are whole
        # compilation clips, so only an actual overlap is a repeat
        margin = -0.3 if a.get("action") and b.get("action") else 6
        if a["start"] < b["end"] + margin and b["start"] < a["end"] + margin:
            return True
    ta, tb = _tokens(a.get("text")), _tokens(b.get("text"))
    if len(ta) >= 5 and len(tb) >= 5:
        jac = len(ta & tb) / len(ta | tb)
        if jac >= 0.6:
            return True
    la, lb = _label_tokens(a), _label_tokens(b)
    if la and la == lb:
        return True
    return same_picture(a.get("fp"), b.get("fp"))


MIN_INTENSITY = 4   # the AI scored it as nothing much happening: better a Top 4 than filler


def choose(cands: list, n: int = 5) -> list:
    """Best n non-duplicate candidates, strongest first. Skips ones the AI
    judged as nothing happening, even if that leaves fewer than n."""
    picked = []
    n_sources = len({c["source_index"] for c in cands})
    per_source = 2 if n_sources >= 3 else n          # variety: one compilation can't fill the whole list
    for c in sorted(cands, key=lambda c: -c.get("score", 0)):
        if len(picked) >= n:
            break
        if c.get("signals", {}).get("intensity", 10) < MIN_INTENSITY:
            continue
        if sum(p["source_index"] == c["source_index"] for p in picked) >= per_source:
            continue
        if any(near_duplicate(c, p) for p in picked):
            continue
        picked.append(c)
    return picked


def final_order(shortlist: list, rates: dict, votes: dict, same: list, n: int = 5) -> list:
    """The shortlist re-ordered by what matters most, strongest first, cut to
    n: head-to-head wins lead; viewers (Most Replayed + comments) and the
    AI's own score back them up. Repeats (the same clip from two channels)
    keep only the stronger copy; one source still fills at most 2 spots when
    there are 3+ sources."""
    def crowd(c):
        aud = c.get("signals", {}).get("audience")
        v = votes.get(c["id"])
        have = [x for x in (aud, v) if x is not None]
        return max(have) if have else None

    def final(c):
        base, r, cr = c.get("score", 0.0), rates.get(c["id"]), crowd(c)
        if r is None:
            return base if cr is None else 0.75 * base + 0.25 * cr
        if cr is None:
            return 0.7 * r + 0.3 * base
        return 0.55 * r + 0.25 * cr + 0.2 * base

    ordered = sorted(shortlist, key=lambda c: -final(c))
    dup_of = {}
    for p, q in same:
        dup_of.setdefault(p, set()).add(q)
        dup_of.setdefault(q, set()).add(p)
    n_sources = len({c["source_index"] for c in shortlist})
    per_source = 2 if n_sources >= 3 else n
    out = []
    for c in ordered:
        if len(out) >= n:
            break
        if any(o["id"] in dup_of.get(c["id"], ()) for o in out):
            continue
        if sum(o["source_index"] == c["source_index"] for o in out) >= per_source:
            continue
        out.append(dict(c, final=round(final(c), 3), crowd=crowd(c), won=rates.get(c["id"])))
    return out


def assign_slots(best_first: list) -> list:
    """Takes candidates sorted strongest-first and returns them in PLAY
    order (#N first ... #1 last), each with "rank" set."""
    n = len(best_first)
    if n == 0:
        return []
    if n == 1:
        return [dict(best_first[0], rank=1)]
    first, payoff, middle = best_first[0], best_first[1], best_first[2:]
    # middle plays #N-1 .. #2; put the weaker ones first so energy rises into #1
    middle_play = list(reversed(middle))
    play = [first] + middle_play + [payoff]
    return [dict(c, rank=n - i) for i, c in enumerate(play)]


def remaining(cands: list, chosen: list) -> list:
    """Alternates the user can swap in: everything not chosen, best first."""
    keys = {(c["source_index"], c["start"]) for c in chosen}
    return [c for c in sorted(cands, key=lambda c: -c.get("score", 0))
            if (c["source_index"], c["start"]) not in keys]
