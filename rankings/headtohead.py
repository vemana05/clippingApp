"""
Puts the shortlisted clips head to head: the local AI sees two clips at a
time and says which one would make more people stop scrolling. It's far
better at "which of these two?" than at a score out of 10 (its scores all
land on 7-8), so this decides the order - most of all which clip opens the
video (#N) and which closes it (#1).

Each pair is shown both ways round (A/B, then B/A) so the AI's habit of
favoring the first or second picture cancels out.

The same look also catches repeats: two channels uploading the same clip.
A pair is a repeat when the pictures match (visual_match) or the AI says
it's the same footage AND the pictures are at least loosely alike.
"""
from __future__ import annotations

import itertools
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import clip as core  # noqa: E402
import moments  # noqa: E402

from rankings import picker  # noqa: E402

SAME_STRONG = 0.80      # pictures this alike = same footage, whatever the AI says
SAME_LOOSE = 0.55       # with the AI also saying "same clip"

_SCHEMA = {
    "type": "object",
    "properties": {
        "why": {"type": "string"},
        "same_clip": {"type": "boolean"},
        "better": {"type": "string", "enum": ["A", "B"]},
    },
    "required": ["why", "same_clip", "better"],
}


def _prompt(topic: str, kind: str) -> str:
    return (
        f"Two candidate clips for a TikTok countdown titled \"{topic}\". {kind}\n"
        "why: one short sentence comparing them.\n"
        "same_clip: true only if A and B are the SAME footage (the same people, same place, same event - "
        "e.g. one clip re-uploaded by two channels). Similar kinds of fails are NOT the same clip.\n"
        "better: which clip would make more people stop scrolling, laugh out loud or gasp - the funnier, "
        "crazier, more surprising one, where the moment is clear right away. A or B."
    )


def _frames(video: Path, a: float, b: float, n: int = 10, size: int = 24) -> np.ndarray:
    """n small grayscale frames from the middle of the picture, each scaled to
    0 mean / unit spread - so borders, crops and brightness don't matter."""
    dur = max(0.5, b - a)
    try:
        p = subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-ss", f"{a + dur * 0.05:.2f}",
                            "-t", f"{dur * 0.9:.2f}", "-i", str(video), "-vf",
                            f"fps={n / (dur * 0.9):.4f},crop=iw*0.5:ih*0.6,scale={size}:{size},format=gray",
                            "-frames:v", str(n), "-f", "rawvideo", "-"], capture_output=True, timeout=60)
    except Exception:
        return np.zeros((0, size * size))
    raw = np.frombuffer(p.stdout, dtype=np.uint8)
    k = len(raw) // (size * size)
    f = raw[:k * size * size].reshape(k, size * size).astype(float)
    f -= f.mean(axis=1, keepdims=True)
    sd = f.std(axis=1, keepdims=True)
    return f / np.where(sd < 1e-3, 1.0, sd)


def visual_match(fa: np.ndarray, fb: np.ndarray) -> float:
    """0..1: how well frames of one clip find a near-twin in the other (the
    median over A's frames of the best correlation with any frame of B, both
    ways round, the lower). Same footage scores ~0.9, different ~0.2."""
    if len(fa) < 3 or len(fb) < 3:
        return 0.0
    c = fa @ fb.T / fa.shape[1]
    return float(max(0.0, min(np.median(c.max(axis=1)), np.median(c.max(axis=0)))))


def run(shortlist: list, sources: list, topic: str, model: str | None, log=print, on_look=None) -> tuple:
    """Returns ({id: win rate 0..1}, [(id, id) pairs that are the same clip]).
    Win rates are empty when there's no AI to ask."""
    ids = [c["id"] for c in shortlist]
    frames = {c["id"]: _frames(Path(sources[c["source_index"]]["file"]), c["start"], c["end"]) for c in shortlist}
    same = []
    for x, y in itertools.combinations(shortlist, 2):
        if x["source_index"] != y["source_index"] and visual_match(frames[x["id"]], frames[y["id"]]) >= SAME_STRONG:
            same.append((x["id"], y["id"]))
    if not model or len(shortlist) < 2:
        return {}, same
    vision = model.startswith(picker.VISION_MODELS)
    grids = {}
    if vision:
        for c in shortlist:
            grids[c["id"]] = picker._grid_b64(Path(sources[c["source_index"]]["file"]), c["start"], c["end"])
    wins = {i: 0.0 for i in ids}
    games = {i: 0 for i in ids}
    same_votes = {}
    pairs = list(itertools.combinations(shortlist, 2))
    log(f"  comparing the top {len(shortlist)} clips head to head ({2 * len(pairs)} looks)")
    looks = 0
    for x, y in pairs:
        for a, b in ((x, y), (y, x)):
            looks += 1
            if on_look:
                on_look(looks, 2 * len(pairs))  # so the progress screen moves during this long step
            if vision and grids.get(a["id"]) and grids.get(b["id"]):
                j = picker._vision_json(
                    _prompt(topic, "The FIRST image is clip A, the SECOND image is clip B; each shows 8 numbered "
                            "frames of its clip in order.") +
                    f"\nWhat's said in A: {a.get('text', '')[:200] or '(nothing)'}"
                    f"\nWhat's said in B: {b.get('text', '')[:200] or '(nothing)'}",
                    [grids[a["id"]], grids[b["id"]]], _SCHEMA, model)
            else:
                j = moments._llm_json(
                    _prompt(topic, "") +
                    f"\n\nA: {a.get('summary') or ''} | said: {a.get('text', '')[:500]}"
                    f"\nB: {b.get('summary') or ''} | said: {b.get('text', '')[:500]}",
                    _SCHEMA, model, max_tokens=200, temperature=0.1, timeout=120)
            if not j or j.get("better") not in ("A", "B"):
                continue
            win = a if j["better"] == "A" else b
            wins[win["id"]] += 1
            games[a["id"]] += 1
            games[b["id"]] += 1
            if j.get("same_clip"):
                key = tuple(sorted((a["id"], b["id"])))
                same_votes[key] = same_votes.get(key, 0) + 1
    for (p, q), v in same_votes.items():
        cp = next(c for c in shortlist if c["id"] == p)
        cq = next(c for c in shortlist if c["id"] == q)
        loose = visual_match(frames[p], frames[q]) >= SAME_LOOSE
        if v >= 2 and loose and (p, q) not in same and (q, p) not in same and cp["source_index"] != cq["source_index"]:
            same.append((p, q))
    rates = {i: round(wins[i] / games[i], 3) for i in ids if games[i]}
    for i in ids:
        c = next(c for c in shortlist if c["id"] == i)
        log(f"    {rates.get(i, 0):.2f} won  [{c['label']}]")
    for p, q in same:
        log(f"  same clip twice: {p} and {q} - keeping only one")
    return rates, same

