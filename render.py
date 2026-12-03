"""
Renderer v2: turns a selected moment (see moments.py) into a finished
1080x1920 clip.

Pipeline per clip:
  1. assemble  - cut [teaser] + body straight from the source on sentence
                 boundaries, removing dead air (pauses > MAX_PAUSE are
                 shortened to KEEP_PAUSE), with tiny audio fades at every
                 join so nothing clicks. Output: one landscape intermediate
                 plus a time map (source time -> clip time) for the words.
  2. frame     - active-speaker tracking on the intermediate; the crop is
                 smoothed PER SHOT (camera cuts / teaser join snap instantly
                 instead of a slow pan across the cut).
  3. layout    - "podcast" layout (default): blurred backdrop, the speaker
                 in a large 1080x1200 panel, the headline in its own band
                 ABOVE the panel - it can never cover a face. "full" is the
                 classic full-height 9:16 crop (headline then sits in the
                 top safe zone and is kept short).
  4. captions  - word-synced, 1-3 words at a time, bold Montserrat with a
                 heavy outline, active word highlighted, inside the lower
                 part of the panel (below the chin, above TikTok's UI).
"""
from __future__ import annotations

import math
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import clip as core

W, H = 1080, 1920
FONT_DIR = Path(__file__).parent / "fonts"
CAPTION_FONT = FONT_DIR / "Montserrat-Black.ttf"
TITLE_FONT = FONT_DIR / "Montserrat-ExtraBold.ttf"
FALLBACK_FONT = core.TEXT_FONT_PATH

MAX_PAUSE = 0.55      # silences longer than this inside a clip get shortened...
KEEP_PAUSE = 0.22     # ...to this, so speech keeps a natural rhythm (never zero)
FADE = 0.02

# podcast layout geometry (1080x1920 canvas)
PANEL_Y, PANEL_H = 470, 1200          # speaker panel occupies y 470..1670
TITLE_BOX = (60, 215, 1020, 445)      # headline band: under TikTok's top tabs, above the panel
CAPTION_Y_PODCAST = 1330              # caption block centre (lower third of the panel)
CAPTION_Y_FULL = 1240
ACCENT = (255, 214, 10, 255)          # active-word yellow
WHITE = (255, 255, 255, 255)
STROKE = (0, 0, 0, 255)


def _font(path: Path, size: int):
    try:
        return ImageFont.truetype(str(path), size)
    except Exception:
        return ImageFont.truetype(FALLBACK_FONT, size)


# ---------------------------------------------------------------------------
# 1. assemble
# ---------------------------------------------------------------------------
def keep_intervals(words: list, start: float, end: float) -> list:
    """Source-time intervals to keep inside [start, end], with long pauses
    between words shortened. Returns [(s, e)]."""
    ws = [w for w in words if w["end"] > start and w["start"] < end]
    if not ws:
        return [(start, end)]
    out, cur_s = [], start
    for w, nxt in zip(ws, ws[1:]):
        gap = nxt["start"] - w["end"]
        if gap > MAX_PAUSE:
            half = KEEP_PAUSE / 2
            out.append((cur_s, w["end"] + half))
            cur_s = nxt["start"] - half
    out.append((cur_s, end))
    return [(s, e) for s, e in out if e - s > 0.05]


class TimeMap:
    """Maps source timestamps to output-clip timestamps across the kept
    intervals (and the optional teaser, which plays first)."""

    def __init__(self):
        self.pieces = []   # (src_s, src_e, out_s, group)
        self.length = 0.0

    def add(self, s: float, e: float, group: str):
        self.pieces.append((s, e, self.length, group))
        self.length += e - s

    def map_words(self, words: list, group: str) -> list:
        out = []
        for w in words:
            for s, e, o, g in self.pieces:
                if g == group and s - 0.05 <= w["start"] < e:
                    ws = o + max(0.0, w["start"] - s)
                    we = o + min(e, w["end"]) - s
                    out.append({"word": w["word"], "start": ws, "end": max(ws + 0.05, we)})
                    break
        return out

    def joins(self) -> list:
        return [o for _, _, o, _ in self.pieces[1:]]

    def group_bounds(self, group: str) -> tuple:
        ps = [(o, o + e - s) for s, e, o, g in self.pieces if g == group]
        return (ps[0][0], ps[-1][1]) if ps else (0.0, 0.0)


def assemble(video: Path, clip: dict, all_words: list, out: Path) -> TimeMap:
    tm = TimeMap()
    t = clip.get("teaser")
    if t:
        tm.add(t["start"], t["end"], "teaser")
    for s, e in keep_intervals(all_words, clip["start"], clip["end"]):
        tm.add(s, e, "body")
    cmd = [core.FFMPEG_BIN, "-y", "-loglevel", "error"]
    for s, e, _, _ in tm.pieces:
        cmd += ["-ss", f"{max(0.0, s):.3f}", "-t", f"{e - s:.3f}", "-i", str(video)]
    parts, filt = [], []
    for i, (s, e, _, _) in enumerate(tm.pieces):
        d = e - s
        filt.append(f"[{i}:v]setpts=PTS-STARTPTS,fps=30[v{i}]")
        filt.append(f"[{i}:a]asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d={FADE},"
                    f"afade=t=out:st={max(0.0, d - FADE):.3f}:d={FADE}[a{i}]")
        parts.append(f"[v{i}][a{i}]")
    filt.append("".join(parts) + f"concat=n={len(tm.pieces)}:v=1:a=1[v][a]")
    cmd += ["-filter_complex", ";".join(filt), "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-c:a", "aac", "-b:a", "192k", str(out)]
    subprocess.run(cmd, check=True)
    return tm


# ---------------------------------------------------------------------------
# 2. frame
# ---------------------------------------------------------------------------
def scene_cuts(video: Path, threshold: float = 0.28) -> list:
    proc = subprocess.run(
        [core.FFMPEG_BIN, "-hide_banner", "-i", str(video), "-vf",
         f"scale=320:-2,select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"],
        stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
    return [float(m) for m in re.findall(r"pts_time:([0-9.]+)", proc.stderr)]


WIDE_FACE_FRAC = 0.085   # a shot whose biggest face is narrower than this (of frame width) is a wide shot


def shot_bounds(video: Path, duration: float, extra_cuts: list) -> list:
    cuts = sorted({round(c, 2) for c in scene_cuts(video) + list(extra_cuts) if 0.3 < c < duration - 0.3})
    b = [0.0] + cuts + [duration]
    return list(zip(b, b[1:]))


_S3FD = None


def _faces_s3fd(frame_bgr):
    """Face boxes [(x, y, w, h)] from the S3FD detector (far fewer false
    positives than Haar - a framed photo on a shelf isn't a face)."""
    global _S3FD
    import cv2
    if _S3FD is None:
        from asd_model.infer import _get_models
        _S3FD = _get_models()[2]
    h, w = frame_bgr.shape[:2]
    scale = 480 / w
    small = cv2.resize(frame_bgr, (480, int(h * scale)))
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    out = []
    for x1, y1, x2, y2, conf in _S3FD.detect_faces(rgb, conf_th=0.85, scales=[1]):
        out.append((x1 / scale, y1 / scale, (x2 - x1) / scale, (y2 - y1) / scale))
    return out


def classify_shots(video: Path, shots: list) -> list:
    """For each (start, end) shot: 'close' when a reasonably large face is
    visible (crop to it), else 'wide' (show the whole frame letterboxed -
    a 9:16 crop of a wide two-shot is an empty chair and someone's boots)."""
    import cv2
    cap = cv2.VideoCapture(str(video))
    kinds = []
    for s, e in shots:
        n = max(2, min(6, int((e - s) / 0.7)))
        hits = 0
        for k in range(n):
            t = s + (e - s) * (k + 0.5) / n
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, frame = cap.read()
            if not ok:
                continue
            w = frame.shape[1]
            if any(f[2] >= WIDE_FACE_FRAC * w for f in _faces_s3fd(frame)):
                hits += 1
        kinds.append("close" if hits >= max(1, n * 0.4) else "wide")
    cap.release()
    return kinds


def face_band(video: Path, duration: float, step: float = 0.5, shots: list | None = None) -> tuple | None:
    """(top, bottom) of the main speaker's face as fractions of frame height
    (15th-percentile top, 85th-percentile bottom across sampled frames) -
    used to keep captions and the headline below the face."""
    import cv2
    cap = cv2.VideoCapture(str(video))
    tops, bottoms = [], []
    t = 0.2
    while t < duration:
        if shots and not any(a <= t < b for a, b in shots):
            t += step
            continue
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if not ok:
            break
        sh, w = frame.shape[:2]
        faces = [f for f in _faces_s3fd(frame) if f[2] >= WIDE_FACE_FRAC * w]
        if faces:
            fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
            tops.append(fy / sh)
            bottoms.append((fy + fh * 1.25) / sh)   # + chin/neck margin below the detected box
        t += step
    cap.release()
    if len(bottoms) < 3:
        return None
    import numpy as np
    return float(np.percentile(tops, 15)), float(np.percentile(bottoms, 85))


def crop_keyframes(video: Path, duration: float, shots: list) -> list:
    """[(t, x_frac)] keyframes; smoothing restarts at every shot boundary."""
    track = core._track_smart_crop_x(video, 0.0, duration)
    if not track:
        return [(0.0, 0.5), (duration, 0.5)]
    keys = []
    for s, e in shots:
        seg = [(t - s, x) for t, x in track if s <= t < e]
        if not any(x is not None for _, x in seg):
            # no face in this shot: borrow the nearest known face position
            near = min((p for p in track if p[1] is not None), key=lambda p: min(abs(p[0] - s), abs(p[0] - e)))
            seg = [(0.0, near[1])]
        sm = core.smooth_face_track(seg, e - s)
        keys += [(s + t, x) for t, x in sm if s + t < e or e == duration]
    return keys


def _sendcmd(keys: list, crop_w: int, iw: int, path: Path, target: str):
    lines = []
    for t, x in keys:
        px = int(max(0, min(iw - crop_w, round(x * iw - crop_w / 2))))
        lines.append(f"{t:.3f} {target} x {px};")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# 4. captions + headline overlay frames
# ---------------------------------------------------------------------------
def caption_groups(words: list, max_words: int = 3, max_chars: int = 16) -> list:
    """Groups words for on-screen captions: at most 3 words / 16 chars, and
    never across a sentence end or a pause."""
    groups, cur = [], []
    for i, w in enumerate(words):
        txt = w["word"].strip()
        if not re.sub(r"[\W_]+", "", txt):
            continue
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        chars = sum(len(x["word"]) + 1 for x in cur)
        if (nxt is None or len(cur) >= max_words or re.search(r"[.?!,;:]$", txt)
                or nxt["start"] - w["end"] > 0.35
                or chars + len(nxt["word"]) > max_chars):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def _clean_caption_word(w: str) -> str:
    w = re.sub(r"[\"“”]", "", w)
    w = re.sub(r"[.,;:\-–—…]+$", "", w)    # keep ? and ! - they carry tone
    w = re.sub(r"^[\-–—…]+", "", w)
    return w.strip().upper()


def _wrap_title(draw, text: str, font, max_w: int) -> list:
    words = text.split()
    if draw.textlength(text, font=font) <= max_w:
        return [text]
    # balanced 2-line split: choose the break that minimises the wider line
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        wmax = max(draw.textlength(a, font=font), draw.textlength(b, font=font))
        if best is None or wmax < best[0]:
            best = (wmax, [a, b])
    return best[1] if best and best[0] <= max_w else None


def _draw_title(img: Image.Image, title: str, credit: str | None, layout: str, center_y: int | None = None):
    """podcast layout: big white text in the band above the panel.
    full layout: black text on a white rounded box at chest level (the look
    of the biggest podcast clip pages), centred on center_y."""
    draw = ImageDraw.Draw(img)
    if layout == "podcast":
        x0, y0, x1, y1 = TITLE_BOX
        sizes, max_w = (76, 70, 64, 58, 52), x1 - x0
    else:
        sizes, max_w = (58, 54, 50, 46, 42), 860
    for size in sizes:
        font = _font(TITLE_FONT, size)
        lines = _wrap_title(draw, title, font, max_w)
        if lines:
            break
    else:
        lines = [title]
    asc, desc = font.getmetrics()
    lh = asc + desc
    gap = int(size * 0.10)
    if layout == "podcast":
        credit_h = 44 if credit else 0
        block = lh * len(lines) + gap * (len(lines) - 1) + credit_h
        y = y0 + (y1 - y0 - block) / 2
        for t in lines:
            tw = draw.textlength(t, font=font)
            draw.text(((W - tw) / 2, y), t, font=font, fill=WHITE)
            y += lh + gap
        if credit:
            cf = _font(TITLE_FONT, 30)
            tw = draw.textlength(credit, font=cf)
            draw.text(((W - tw) / 2, y + 8), credit, font=cf, fill=(255, 255, 255, 170))
        return
    block = lh * len(lines) + gap * (len(lines) - 1)
    pad_x, pad_y = 26, 16
    y = (center_y or 1380) - block / 2
    tw_max = max(draw.textlength(t, font=font) for t in lines)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(((W - tw_max) / 2 - pad_x, y - pad_y + 6,
                                              (W + tw_max) / 2 + pad_x, y + block + pad_y + 6), 20,
                                             fill=(0, 0, 0, 90))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(((W - tw_max) / 2 - pad_x, y - pad_y, (W + tw_max) / 2 + pad_x, y + block + pad_y),
                           20, fill=(255, 255, 255, 255))
    for t in lines:
        tw = draw.textlength(t, font=font)
        draw.text(((W - tw) / 2, y - asc * 0.04), t, font=font, fill=(10, 10, 10, 255))
        y += lh + gap


def _draw_caption(img: Image.Image, group: list, active: int, layout: str, center_y: int | None = None):
    draw = ImageDraw.Draw(img)
    size = 84 if layout == "podcast" else 78
    font = _font(CAPTION_FONT, size)
    toks = [_clean_caption_word(w["word"]) for w in group]
    space = draw.textlength(" ", font=font)
    while sum(draw.textlength(t, font=font) for t in toks) + space * (len(toks) - 1) > 960 and size > 50:
        size -= 6
        font = _font(CAPTION_FONT, size)
        space = draw.textlength(" ", font=font)
    widths = [draw.textlength(t, font=font) for t in toks]
    total = sum(widths) + space * (len(toks) - 1)
    cy = center_y or (CAPTION_Y_PODCAST if layout == "podcast" else CAPTION_Y_FULL)
    asc, desc = font.getmetrics()
    y = cy - (asc + desc) / 2
    # shadow layer
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    x = (W - total) / 2
    for t, w in zip(toks, widths):
        sd.text((x + 4, y + 7), t, font=font, fill=(0, 0, 0, 160), stroke_width=9, stroke_fill=(0, 0, 0, 160))
        x += w + space
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
    x = (W - total) / 2
    for k, (t, w) in enumerate(zip(toks, widths)):
        draw.text((x, y), t, font=font, fill=ACCENT if k == active else WHITE, stroke_width=8, stroke_fill=STROKE)
        x += w + space


def overlay_frames(words: list, duration: float, title: str | None, credit: str | None, layout: str,
                   frame_dir: Path, caption_y: int | None = None, title_y: int | None = None) -> Path:
    """One transparent PNG per caption state (group x active word), plus an
    ffmpeg concat list with exact durations."""
    frame_dir.mkdir(parents=True, exist_ok=True)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if title:
        _draw_title(base, title, credit, layout, title_y)
    states = []  # (start, end, group, active)
    groups = caption_groups(words)
    for gi, g in enumerate(groups):
        g_end = g[-1]["end"]
        nxt_start = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else duration
        hold_until = nxt_start if nxt_start - g_end < 0.6 else g_end + 0.15   # no flicker on short gaps
        for k, w in enumerate(g):
            s = w["start"] if k else g[0]["start"]
            e = g[k + 1]["start"] if k + 1 < len(g) else hold_until
            states.append((s, max(s + 0.04, e), g, k))
    timeline, t = [], 0.0
    for s, e, g, k in states:
        s = max(s, t)
        if s > t + 0.01:
            timeline.append((t, s, None, -1))
        if e > s:
            timeline.append((s, min(e, duration), g, k))
            t = min(e, duration)
    if t < duration:
        timeline.append((t, duration, None, -1))
    lst = frame_dir / "frames.txt"
    cache = {}
    with open(lst, "w", encoding="utf-8") as f:
        last = None
        for i, (s, e, g, k) in enumerate(timeline):
            key = (id(g), k)
            if key not in cache:
                img = base.copy()
                if g:
                    _draw_caption(img, g, k, layout, caption_y)
                name = f"{len(cache):05d}.png"
                img.save(frame_dir / name)
                cache[key] = name
            f.write(f"file '{cache[key]}'\nduration {max(0.02, e - s):.3f}\n")
            last = cache[key]
        f.write(f"file '{last}'\n")
    return lst


# ---------------------------------------------------------------------------
# 3. layout + compose
# ---------------------------------------------------------------------------
def render_clip(video: Path, clip: dict, all_words: list, out: Path, layout: str = "full",
                credit: str | None = None, keep_temp: bool = False, captions: bool = True) -> dict:
    """Renders one selected moment to `out`. Returns info about the render."""
    tmp = out.with_name(out.stem + "_tmp")
    tmp.mkdir(parents=True, exist_ok=True)
    inter = tmp / "assembled.mp4"
    tm = assemble(video, clip, all_words, inter)
    dur = tm.length
    words = []
    if clip.get("teaser"):
        words += tm.map_words(clip["teaser"]["words"], "teaser")
    words += tm.map_words(clip["words"], "body")

    iw, ih = core.get_resolution(inter)
    low_res = ih < core.LOW_RES_THRESHOLD
    shots = shot_bounds(inter, dur, tm.joins())
    if layout == "letterbox":
        kinds = ["wide"] * len(shots)
    elif layout == "podcast":
        kinds = ["close"] * len(shots)
    else:
        kinds = classify_shots(inter, shots)
    keys = crop_keyframes(inter, dur, shots)
    wide = [sh for sh, k in zip(shots, kinds) if k == "wide"]
    cmdfile = tmp / "crop.cmd"
    if layout == "podcast":
        crop_h = (ih // 2) * 2
        crop_w = min(iw, int(round(crop_h * W / PANEL_H / 2)) * 2)
        _sendcmd(keys, crop_w, iw, cmdfile, "crop@fg")
        cf = str(cmdfile).replace("\\", "\\\\").replace("'", r"\'")
        vf = (f"[0:v]split=2[a][b];"
              f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,"
              f"eq=brightness=-0.32:saturation=0.8[bg];"
              f"[b]sendcmd=f='{cf}',crop@fg={crop_w}:{crop_h}:{(iw - crop_w) // 2}:0,"
              f"scale={W}:{PANEL_H}:flags=lanczos,unsharp=5:5:0.6[fg];"
              f"[bg][fg]overlay=0:{PANEL_Y}[base]")
    else:
        crop_h = (ih // 32) * 32
        crop_w = crop_h * 9 // 16
        _sendcmd(keys, crop_w, iw, cmdfile, "crop@fg")
        cf = str(cmdfile).replace("\\", "\\\\").replace("'", r"\'")
        crop_chain = (f"sendcmd=f='{cf}',crop@fg={crop_w}:{crop_h}:{(iw - crop_w) // 2}:0,"
                      f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.6")
        if wide:
            enable = "+".join(f"between(t,{a:.3f},{b - 0.001:.3f})" for a, b in wide)
            vf = (f"[0:v]split=3[c][l][b];[c]{crop_chain}[crop];"
                  f"[b]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,"
                  f"eq=brightness=-0.30:saturation=0.8[bg];"
                  f"[l]scale={W}:-2:flags=lanczos[lb];[bg][lb]overlay=0:(H-h)/2-120[letter];"
                  f"[crop][letter]overlay=0:0:enable='{enable}'[base]")
        else:
            vf = f"[0:v]{crop_chain}[base]"

    caption_y = title_y = None
    placement = None
    if layout != "podcast":
        close = [sh for sh, k in zip(shots, kinds) if k == "close"]
        band = face_band(inter, dur, shots=close) if close else None
        face_bottom = band[1] if band else 0.52
        caption_y = int(min(1290, max(1060, face_bottom * H + 95)))
        title_y = caption_y + 165
        placement = {"face_bottom": round(face_bottom, 3), "caption_y": caption_y, "title_y": title_y,
                     "shots": len(shots), "wide_shots": len(wide)}
    lst = overlay_frames(words if captions else [], dur, clip.get("title"), credit, layout, tmp / "frames",
                         caption_y, title_y)
    cmd = [core.FFMPEG_BIN, "-y", "-loglevel", "error", "-i", str(inter),
           "-f", "concat", "-safe", "0", "-i", str(lst),
           "-filter_complex", vf + ";[1:v]format=rgba[ov];[base][ov]overlay=format=auto,format=yuv420p[out]",
           "-map", "[out]", "-map", "0:a", "-r", "30",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",   # short-form platforms normalise to about -14 LUFS
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    if not keep_temp:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"duration": round(dur, 2), "teaser": bool(clip.get("teaser")), "low_res": low_res,
            "pieces": len(tm.pieces), "words": words, "placement": placement}
