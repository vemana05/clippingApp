"""
Builds the finished countdown video from chosen entries (see STYLE_GUIDE.md).

Per entry: the source moment is cut, shown WHOLE (not face-cropped) under
the ranking board on a blurred copy of itself, with the board PNG on top
(labels for every entry shown so far). Entries are joined with hard cuts,
original audio only (loudness-matched, tiny fades so cuts don't click).

Hook versions (all share the same entries):
  A "board"  - like the examples: opens straight on the first entry
  B "tease"  - same, plus a yellow tease line under the title for 3s
  C "flash"  - a 0.6s flash of #1's peak with the tease text, then #N
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import clip as core  # noqa: E402
import render  # noqa: E402  (shared caption style)

from rankings import graphics as g  # noqa: E402

W, H, FPS = 1080, 1920, 30
CLIP_BOX = (0, g.CLIP_TOP, W, 1880)       # where the moment is shown (x0, y0, x1, y1)
TEASE_S = 3.0
FLASH_S = 0.6

VERSIONS = {
    "A": {"name": "Board", "desc": "Opens straight on the first entry with the empty board (like the examples)"},
    "B": {"name": "Tease text", "desc": "Same, plus a yellow tease line under the title for the first 3 seconds"},
    "C": {"name": "Flash #1", "desc": "A half-second flash of the #1 moment with the tease text, then the countdown"},
}

DEFAULT_TEASES = ["#1 is insane 😭", "wait for #1 😳", "#1 is actually crazy 💀"]


def _probe(path: Path) -> dict:
    p = subprocess.run([core.FFMPEG_BIN, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", p.stderr)
    rot = re.search(r"rotation of (-?\d+)", p.stderr) or re.search(r"rotate\s*:\s*(-?\d+)", p.stderr)
    w, h = (int(m.group(1)), int(m.group(2))) if m else (1920, 1080)
    if rot and abs(int(rot.group(1))) in (90, 270):
        w, h = h, w
    return {"w": w, "h": h, "audio": "Audio:" in p.stderr}


def _bars_crop(src: Path, a: float, dur: float, w: int, h: int) -> tuple | None:
    """Finds black bars baked into the source (e.g. a vertical phone clip
    saved inside a wide frame) so the real picture can fill the space.
    Returns (cw, ch, x, y) or None."""
    p = subprocess.run([core.FFMPEG_BIN, "-hide_banner", "-ss", f"{a:.2f}", "-t", f"{min(dur, 4):.2f}", "-i", str(src),
                        "-vf", "cropdetect=24:2:0", "-f", "null", "-"], capture_output=True, text=True)
    found = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", p.stderr)
    if not found:
        return None
    cw, ch, x, y = map(int, found[-1])
    if cw < w * 0.2 or ch < h * 0.2:          # nearly black shot - don't trust it
        return None
    if cw <= w * 0.92 or ch <= h * 0.92:
        return cw // 2 * 2, ch // 2 * 2, x, y
    return _blur_crop(src, a, dur, w, h)


def filler_edges(profile, side_frac: float = 0.15, max_ratio: float = 0.35):
    """For a per-column sharpness profile, the (left, right) fractions of the
    real picture when both sides are blurred filler, else None. Filler only
    counts when BOTH outer bands are far less sharp than the middle, so a
    normal full-frame video is never cropped."""
    import numpy as np
    p = np.convolve(np.asarray(profile, dtype=float), np.ones(8) / 8, mode="same")
    n = len(p)
    if n < 40:
        return None
    k = max(2, int(n * side_frac))
    left, right = float(np.median(p[2:k])), float(np.median(p[n - k:n - 2]))
    mid = float(np.median(p[int(n * 0.35):int(n * 0.65)]))
    if mid <= 0 or left > max_ratio * mid or right > max_ratio * mid:
        return None
    c = n // 2
    tl, tr = left + 0.25 * (mid - left), right + 0.25 * (mid - right)
    x0 = c
    while x0 > 0 and p[x0 - 1] >= tl:
        x0 -= 1
    x1 = c
    while x1 < n and p[x1] >= tr:
        x1 += 1
    f0, f1 = x0 / n, x1 / n
    if abs(f0 - (1 - f1)) > 0.08:        # these layouts are centered: lopsided means a mis-read
        f0 = min(f0, 1 - f1)
        f1 = 1 - f0
    if f1 - f0 < 0.2 or f1 - f0 > 0.9:
        return None
    return f0, f1


def _blur_crop(src: Path, a: float, dur: float, w: int, h: int) -> tuple | None:
    """Finds blurred filler baked into the source (a vertical phone clip
    shown over a blurred copy of itself inside a wide frame) so the real
    picture can fill the space. Returns (cw, ch, x, y) or None."""
    import numpy as np
    S = 320
    sh = max(2, int(S * h / w) // 2 * 2)
    try:
        p = subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-ss", f"{a:.2f}", "-t", f"{max(1.0, dur):.2f}",
                            "-i", str(src), "-vf", f"fps={min(4.0, 6.0 / max(1.0, dur)):.3f},scale={S}:{sh},format=gray",
                            "-frames:v", "6", "-f", "rawvideo", "-"], capture_output=True, timeout=120)
    except Exception:
        return None
    raw = np.frombuffer(p.stdout, dtype=np.uint8)
    k = len(raw) // (S * sh)
    if k == 0:
        return None
    f = raw[:k * S * sh].reshape(k, sh, S).astype(np.float32)
    e = filler_edges(np.abs(np.diff(f, axis=2)).mean(axis=(0, 1)))
    if not e:
        return None
    inset = 0.012                         # a hair inside the edge, so no strip of the side panel shows
    f0, f1 = e[0] + inset, e[1] - inset
    cw = int(w * (f1 - f0)) // 2 * 2
    return cw, h // 2 * 2, int(w * f0) // 2 * 2, 0


WIDE_ASPECT = 4 / 3     # a wide clip is zoomed to this shape so it isn't a thin strip on a tall phone


def action_center(motion_cols, keep: float) -> float:
    """Where (0-1 across the frame) to center a crop that keeps `keep` of
    the width: the window holding the most movement, so the person doing
    the thing stays in the picture. Middle when nothing moves."""
    import numpy as np
    m = np.asarray(motion_cols, dtype=float)
    n = len(m)
    k = max(1, int(round(n * keep)))
    if n == 0 or k >= n or m.sum() <= 0:
        return 0.5
    sums = np.convolve(m, np.ones(k), mode="valid")          # movement inside each possible window
    best = sums.max()
    # among near-best windows prefer the one closest to the middle (steadier, less surprising)
    good = np.flatnonzero(sums >= best * 0.97)
    mid = (n - k) / 2
    x = int(good[np.argmin(np.abs(good - mid))])
    return (x + k / 2) / n


def _wide_crop(src: Path, a: float, dur: float, w: int, h: int, base: tuple | None) -> tuple | None:
    """For a wide picture (after any bar / filler crop), a 4:3 window that
    follows the action. Returns (cw, ch, x, y) or `base` unchanged."""
    import numpy as np
    cw0, ch0, x0, y0 = base if base else (w, h, 0, 0)
    if cw0 / ch0 <= WIDE_ASPECT * 1.08:
        return base
    S = 160
    sh = max(2, int(S * ch0 / cw0) // 2 * 2)
    try:
        p = subprocess.run([core.FFMPEG_BIN, "-loglevel", "error", "-ss", f"{a:.2f}", "-t", f"{max(1.0, dur):.2f}",
                            "-i", str(src), "-vf", f"crop={cw0}:{ch0}:{x0}:{y0},fps=4,scale={S}:{sh},format=gray",
                            "-frames:v", "120", "-f", "rawvideo", "-"], capture_output=True, timeout=120)
        raw = np.frombuffer(p.stdout, dtype=np.uint8)
        k = len(raw) // (S * sh)
        f = raw[:k * S * sh].reshape(k, sh, S).astype(np.float32)
        cols = np.abs(np.diff(f, axis=0)).mean(axis=(0, 1)) if k >= 2 else np.zeros(S)
    except Exception:
        cols = np.zeros(S)
    cw = int(ch0 * WIDE_ASPECT) // 2 * 2
    c = action_center(cols, cw / cw0)
    x = int(min(max(0, c * cw0 - cw / 2), cw0 - cw)) // 2 * 2
    return cw, ch0 // 2 * 2, x0 + x, y0


def _fit_box(w: int, h: int) -> tuple:
    """Scale the whole frame into the clip box: full width for landscape,
    as big as fits for vertical. Returns (fw, fh, x, y)."""
    x0, y0, x1, y1 = CLIP_BOX
    bw, bh = x1 - x0, y1 - y0
    s = min(bw / w, bh / h)
    fw, fh = int(w * s) // 2 * 2, int(h * s) // 2 * 2
    x = x0 + (bw - fw) // 2
    y = y0 if fh < bh * 0.75 else y0 + (bh - fh) // 2
    return fw, fh, x, y


def _caption_words(words: list, a: float, b: float) -> list:
    return [{"word": w["word"], "start": max(0.0, w["start"] - a), "end": max(0.0, w["end"] - a)}
            for w in words if a <= w["start"] < b]


def render_segment(src: Path, a: float, b: float, overlay_png: Path, out: Path, tmp: Path,
                   captions_words: list | None = None, tease_png: Path | None = None,
                   tease_until: float = 0.0, mute: bool = False) -> Path:
    info = _probe(src)
    dur = max(0.3, b - a)
    crop = _wide_crop(src, a, dur, info["w"], info["h"], _bars_crop(src, a, dur, info["w"], info["h"]))
    pre = f"crop={crop[0]}:{crop[1]}:{crop[2]}:{crop[3]}," if crop else ""
    fw, fh, x, y = _fit_box(*(crop[:2] if crop else (info["w"], info["h"])))
    inputs = ["-ss", f"{a:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
              "-loop", "1", "-t", f"{dur:.3f}", "-i", str(overlay_png)]
    vf = (f"[0:v]{pre}fps={FPS},setsar=1,split=2[s1][s2];"
          f"[s1]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,crop={W // 4}:{H // 4},boxblur=8:2,"
          f"eq=brightness=-0.12:saturation=1.05,scale={W}:{H}[bg];"   # blur small, then enlarge: same look, far cheaper
          f"[s2]scale={fw}:{fh}:flags=lanczos[fg];"
          f"[bg][fg]overlay={x}:{y}[v0];[1:v]format=rgba[ov];[v0][ov]overlay=0:0[v1]")
    last, idx = "v1", 2
    if tease_png is not None and tease_until > 0:
        inputs += ["-loop", "1", "-t", f"{dur:.3f}", "-i", str(tease_png)]
        vf += f";[{idx}:v]format=rgba[tz];[{last}][tz]overlay=0:0:enable='lt(t,{tease_until:.2f})'[v2]"
        last, idx = "v2", idx + 1
    if captions_words:
        lst = render.overlay_frames(captions_words, dur, None, None, "full", tmp / f"cap_{out.stem}",
                                    caption_y=min(1560, y + fh + 90) if fh < 700 else 1500)
        inputs += ["-f", "concat", "-safe", "0", "-i", str(lst)]
        vf += f";[{idx}:v]format=rgba[cp];[{last}][cp]overlay=0:0:shortest=1[v3]"
        last, idx = "v3", idx + 1
    vf += (f";[{last}]setsar=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
           f"setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv[vout]")   # same shape in every part, or players stutter at joins
    if info["audio"] and not mute:
        af = (f"[0:a]aresample=44100,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11,"
              f"afade=t=in:d=0.03,afade=t=out:st={max(0, dur - 0.05):.3f}:d=0.05[aout]")
    else:
        af = f"anullsrc=r=44100:cl=stereo,atrim=0:{dur:.3f}[aout]"
    cmd = [core.FFMPEG_BIN, "-y", "-loglevel", "error", *inputs,
           "-filter_complex", vf + ";" + af, "-map", "[vout]", "-map", "[aout]",
           "-t", f"{dur:.3f}", "-frames:v", str(max(1, round(dur * FPS))), "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
           "-ac", "2", str(out)]
    subprocess.run(cmd, check=True)
    return out


def _concat(parts: list, out: Path, tmp: Path):
    lst = tmp / "concat.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts), encoding="utf-8")
    subprocess.run([core.FFMPEG_BIN, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", str(out)], check=True)


def build(plan: dict, version: str, out: Path, log=print) -> dict:
    """plan: {title, n, entries (play order, each with rank, label, source
    (path), start, end, peak, words?), captions, tease}. Returns render info."""
    entries = plan["entries"]
    n = plan.get("n") or len(entries)
    title = plan["title"]
    tease = plan.get("tease") or DEFAULT_TEASES[0]
    tmp = out.with_name(out.stem + "_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    t0 = time.time()
    parts = []

    if version == "C":
        one = next(e for e in entries if e["rank"] == 1)
        peak = float(one.get("peak", one["end"] - 1.5))
        fa = max(float(one["start"]), min(peak - FLASH_S / 2, float(one["end"]) - FLASH_S))
        ov = g.save_overlay(tmp / "flash.png", title, n, {}, tease=tease, tease_y=1180, tease_size=84)
        parts.append(render_segment(Path(one["source"]), fa, fa + FLASH_S, ov, tmp / "p00_flash.mp4", tmp))

    shown = {}
    tease_png = None
    if version == "B":
        # sits between the title and the board
        tease_png = g.tease_overlay(tmp / "tease.png", tease, g.TITLE_TOP + 2 * int(g.TITLE_SIZE * 1.12) - 4)
    for i, e in enumerate(entries):
        shown[e["rank"]] = e["label"]
        ov = g.save_overlay(tmp / f"board_{i}.png", title, n, dict(shown))
        caps = _caption_words(e.get("words") or [], e["start"], e["end"]) if plan.get("captions") else None
        parts.append(render_segment(Path(e["source"]), float(e["start"]), float(e["end"]), ov,
                                    tmp / f"p{i + 1:02d}.mp4", tmp, caps,
                                    tease_png if i == 0 else None, TEASE_S))
        log(f"  rendered #{e['rank']} ({e['end'] - e['start']:.1f}s) [{e['label']}]")
    _concat(parts, out, tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    dur = core.probe_duration(out)
    log(f"Version {version} done: {out.name} ({dur:.1f}s, {time.time() - t0:.0f}s to render)")
    return {"file": out.name, "duration": round(dur, 2), "version": version}


def write_meta(video: Path, plan: dict, version: str, sources: list, extra: dict | None = None) -> Path:
    """The per-video metadata file other sections and the tracker read.
    Saved as <video>.meta.json next to the video."""
    tease = plan.get("tease") or DEFAULT_TEASES[0]
    hook_text = {"A": None, "B": tease, "C": tease}[version]
    meta = {
        "schema": 1,
        "video_type": "ranking",
        "file": video.name,
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "duration": round(core.probe_duration(video), 2),
        "topic": plan.get("topic"),
        "title": re.sub(r"\*", "", plan["title"]),
        "hook_version": version,
        "hook_name": VERSIONS[version]["name"],
        "hook_description": VERSIONS[version]["desc"],
        "hook_text": hook_text,
        "how_picked": "audio loudness spikes + YouTube Most Replayed peaks -> local LLM scored intensity, "
                      "topic fit, standalone; strongest at the first slot, second-strongest at #1",
        "entries": [{"rank": e["rank"], "label": e["label"], "source_url": sources[e["source_index"]].get("url"),
                     "source_title": sources[e["source_index"]].get("title"), "start": e["start"], "end": e["end"],
                     "score": e.get("score"), "signals": e.get("signals"), "summary": e.get("summary")}
                    for e in plan["entries"]],
        "sources": [{"url": s.get("url"), "title": s.get("title"), "file": s.get("file")} for s in sources],
        "caption": plan.get("caption"),
        "hashtags": plan.get("hashtags"),
        "ai_generated": False,
    }
    if extra:
        meta.update(extra)
    p = video.with_suffix(".meta.json")
    p.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return p
