"""
Dev/evaluation driver: run the v2 selection + renderer on an already
downloaded video (uses the cached transcript and YouTube info), save every
candidate with its scores, and render the chosen clips plus a contact sheet
for review.

  ./venv/bin/python tools/eval_run.py downloads/<id>.mp4 --out eval/<name> [--num 5] [--layout podcast]
  ./venv/bin/python tools/eval_run.py downloads/<id>.mp4 --out eval/<name> --select-only
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import clip as core  # noqa: E402
import moments  # noqa: E402
import render  # noqa: E402


def contact_sheet(video: Path, out: Path, times=(0.4, 1.5, 4, 10, 20)):
    dur = core.probe_duration(video)
    tiles = []
    for i, t in enumerate(times):
        if t >= dur:
            continue
        p = out.with_name(f"{out.stem}_{i}.jpg")
        subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-y", "-ss", str(t), "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=216:384", str(p)], check=True)
        tiles.append(p)
    args = [core.FFMPEG_BIN, "-loglevel", "error", "-y"]
    for p in tiles:
        args += ["-i", str(p)]
    args += ["-filter_complex", f"hstack=inputs={len(tiles)}" if len(tiles) > 1 else "null", str(out)]
    subprocess.run(args, check=True)
    for p in tiles:
        p.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", required=True)
    ap.add_argument("--num", type=int, default=5)
    ap.add_argument("--layout", default="full")
    ap.add_argument("--whisper", default="small")
    ap.add_argument("--select-only", action="store_true")
    ap.add_argument("--from-report", help="re-render clips saved in a previous selection.json")
    a = ap.parse_args()

    video = Path(a.video)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    _, info = core.load_local_video(video)
    words = core.transcribe(video, a.whisper)
    credit = info.get("channel") or info.get("uploader")

    if a.from_report:
        clips = json.loads(Path(a.from_report).read_text())["clips"]
    else:
        comments = core.comment_timestamp_scores(info, int(info["duration"]) + 1) if info.get("comments") else None
        t0 = time.time()
        clips, report = moments.select_clips(words, info, a.num, comment_scores=comments, cache_dir=str(video.parent))
        report["clips"] = clips
        (out / "selection.json").write_text(json.dumps(report, indent=1, default=str))
        print(f"selection took {time.time() - t0:.0f}s")
    if a.select_only:
        return
    for i, c in enumerate(clips, 1):
        dst = out / f"clip_{i}.mp4"
        t0 = time.time()
        r = render.render_clip(video, c, words, dst, layout=a.layout, credit=credit)
        contact_sheet(dst, out / f"clip_{i}_sheet.jpg")
        print(f"rendered {dst} ({r['duration']}s, teaser={r['teaser']}) in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
