"""
Grades the moment picker against REAL performance data: the official
Shorts a channel already cut from an episode, with their view counts.

1. locate: each Short's auto-captions (eval/gt/<id>.en-orig.vtt) are
   aligned to the episode's Whisper transcript to find where it came from.
2. judge-vs-views: our judge scores every located moment; Spearman rank
   correlation with real views says whether the judge can tell a 300K-view
   moment from a 20K one.
3. recall: does our own top-N selection (from selection.json) overlap the
   moments that actually performed best?

  ./venv/bin/python tools/gt_eval.py downloads/<episode>.mp4 --guest "kendall" [--selection eval/x/selection.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import clip as core  # noqa: E402
import moments  # noqa: E402

GT = ROOT / "eval" / "gt"


def vtt_text(path: Path) -> str:
    lines, seen = [], set()
    for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "-->" in ln or not ln.strip() or ln.startswith(("WEBVTT", "Kind:", "Language:")):
            continue
        ln = re.sub(r"<[^>]+>", "", ln).strip()
        if ln and ln not in seen:
            seen.add(ln)
            lines.append(ln)
    return " ".join(lines)


def toks(text: str) -> list:
    return re.sub(r"[^a-z0-9' ]", " ", text.lower()).split()


def locate(short_text: str, words: list) -> tuple | None:
    """(start_s, end_s, match_ratio) of the best-aligned window."""
    st = toks(short_text)
    if len(st) < 8:
        return None
    ep = [toks(w["word"])[0] if toks(w["word"]) else "" for w in words]
    sb = set(zip(st, st[1:]))
    n = len(st)
    best = (0, 0)
    # coarse slide with bigram hits
    hits = [1 if (ep[i], ep[i + 1]) in sb else 0 for i in range(len(ep) - 1)]
    run = sum(hits[:n])
    for i in range(1, len(hits) - n):
        run += hits[i + n - 1] - hits[i - 1]
        if run > best[0]:
            best = (run, i)
    score, i0 = best
    if score < 0.3 * n:
        return None
    window = range(max(0, i0 - n // 3), min(len(hits), i0 + n + n // 3))
    idx = [i for i in window if hits[i]]
    return words[idx[0]]["start"], words[idx[-1] + 1]["end"], round(score / n, 2)


def spearman(x: list, y: list) -> float:
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for k, i in enumerate(order):
            r[i] = k
        return r
    rx, ry = ranks(x), ranks(y)
    n = len(x)
    if n < 3:
        return float("nan")
    d2 = sum((a - b) ** 2 for a, b in zip(rx, ry))
    return 1 - 6 * d2 / (n * (n * n - 1))


def overlap(a0, a1, b0, b1) -> float:
    inter = max(0.0, min(a1, b1) - max(a0, b0))
    return inter / max(1e-6, min(a1 - a0, b1 - b0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--guest", required=True, help="regex matching the guest's shorts titles in eval/gt/shorts.txt")
    ap.add_argument("--selection", help="selection.json from tools/eval_run.py to measure recall")
    ap.add_argument("--no-judge", action="store_true")
    a = ap.parse_args()

    video = Path(a.video)
    _, info = core.load_local_video(video)
    words = core.transcribe(video, "small")
    sents = moments.build_sentences(words)
    rows = []
    for line in (GT / "shorts.txt").read_text().splitlines():
        views, vid, title = line.split("|", 2)
        if not re.search(a.guest, title, re.I):
            continue
        vtts = sorted(GT.glob(f"{vid}.en*.vtt"))
        if not vtts:
            continue
        loc = locate(vtt_text(vtts[0]), words)
        if not loc:
            print(f"  could not locate {vid} {title}")
            continue
        rows.append({"id": vid, "views": int(views), "title": re.sub(r"\s*#.*$", "", title),
                     "start": round(loc[0], 1), "end": round(loc[1], 1), "match": loc[2]})
    rows.sort(key=lambda r: -r["views"])

    judge_model = moments._pick_model(moments.JUDGE_MODELS) if not a.no_judge else None
    for r in rows:
        ia = min(range(len(sents)), key=lambda i: abs(sents[i]["start"] - r["start"]))
        ib = min(range(len(sents)), key=lambda i: abs(sents[i]["end"] - r["end"]))
        r["sent_range"] = (ia, ib)
        if judge_model:
            j = moments.judge_moment(sents, ia, ib, info.get("title", ""), judge_model)
            r["judge"] = round(j["score"], 2) if j else None
            r["rubric"] = {k: j[k] for k in moments.RUBRIC_WEIGHTS} if j else None
        print(f"{r['views']:>8,}  {r['start']:7.1f}-{r['end']:7.1f}s ({r['end'] - r['start']:4.0f}s) "
              f"match {r['match']:.2f}  judge {r.get('judge')}  {r['title']}")

    out = {"episode": info.get("title"), "shorts": rows}
    js = [r for r in rows if r.get("judge") is not None]
    if len(js) >= 3:
        out["spearman_judge_vs_views"] = round(spearman([r["judge"] for r in js], [r["views"] for r in js]), 3)
        print(f"\nSpearman(judge score, real views) = {out['spearman_judge_vs_views']} over {len(js)} shorts")

    if a.selection:
        sel = json.loads(Path(a.selection).read_text())
        picks = sel["clips"]
        top = rows[:3]
        found = []
        for r in top:
            hit = [i + 1 for i, c in enumerate(picks) if overlap(c["start"], c["end"], r["start"], r["end"]) > 0.4]
            found.append(bool(hit))
            print(f"  top short {r['views']:>8,} '{r['title']}' -> {'picked as clip ' + str(hit) if hit else 'MISSED'}")
        anyhit = []
        for i, c in enumerate(picks, 1):
            m = [r for r in rows if overlap(c["start"], c["end"], r["start"], r["end"]) > 0.4]
            anyhit.append(m[0]["views"] if m else None)
            print(f"  our clip {i} ({c['start']:.0f}-{c['end']:.0f}s, score {c['score']}) "
                  f"-> {'matches official short with ' + format(m[0]['views'], ',') + ' views' if m else 'not an official short'}")
        out["recall_top3"] = sum(found) / max(1, len(top))
        out["our_clips_matching_official"] = anyhit
        # all candidates: where did the GT moments rank among our judged candidates?
        cands = sorted(sel["candidates"], key=lambda c: -c["score"])
        for r in top:
            rk = [k + 1 for k, c in enumerate(cands) if overlap(c["start"], c["end"], r["start"], r["end"]) > 0.4]
            print(f"  '{r['title']}' proposed? {'rank ' + str(rk[0]) + ' of ' + str(len(cands)) if rk else 'never proposed'}")
    dst = Path(a.selection).parent / "gt_eval.json" if a.selection else ROOT / "eval" / f"gt_{video.stem}.json"
    dst.write_text(json.dumps(out, indent=1))
    print(f"saved {dst}")


if __name__ == "__main__":
    main()
