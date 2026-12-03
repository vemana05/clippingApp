"""Exhaustive window scan with a scores-only judge; reports where the real
official Shorts rank among all windows of the episode."""
import sys, json, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import clip, moments
from gt_eval import overlap

def main(stem, stride=20.0, length=45.0):
    words = clip.transcribe(ROOT / "downloads" / f"{stem}.mp4", "small")
    _, info = clip.load_local_video(ROOT / "downloads" / f"{stem}.mp4")
    gt = json.loads((ROOT / "eval" / f"gt_{stem}.json").read_text())["shorts"]
    t0 = time.time()
    res = moments.scan_windows(words, info, stride=stride, length=length, log=lambda *a: None)
    print(f"{len(res)} windows in {time.time()-t0:.0f}s")
    ranked = sorted(res, key=lambda r: -r["score"])
    for r in gt:
        rk = [k + 1 for k, w in enumerate(ranked) if overlap(w["start"], w["end"], r["start"], r["end"]) > 0.5]
        print(f"{r['views']:>8,} best rank {rk[0] if rk else '-':>4} of {len(ranked)}  {r['title']}")
    print("top 10 windows:")
    for w in ranked[:10]:
        m = [r for r in gt if overlap(w["start"], w["end"], r["start"], r["end"]) > 0.5]
        print(f"  {w['start']:7.1f} {w['score']:.2f} {'GT ' + format(m[0]['views'], ',') if m else ''}  {w['text'][:80]}")

if __name__ == "__main__":
    main(sys.argv[1])
