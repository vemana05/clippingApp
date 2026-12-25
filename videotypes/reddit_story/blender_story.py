"""A story told word for word over a 3D night scene rendered in Blender (blender_scene.py).

    python -m videotypes.reddit_story.blender_story screenplays/sunroof.json [--still FRAME]

Each line of the story file names its shots ([[shot, start_fraction], ...]) and its sound effects
([fraction, effect, gain]). The narration is recorded with the same voices as the screenplay videos,
then Blender renders every frame and ffmpeg adds the mix, big word-by-word captions, grain and a
vignette. Output: output/stories/<key>/story.mp4 + story.json, so it shows up in the dashboard and HQ.
"""
import datetime
import json
import math
import re
import shutil
import subprocess
import sys
import uuid
import wave
from pathlib import Path

import numpy as np

from . import ROOT, TYPE_ID, ffmpeg
from .screenplay import load, script, voice_track
from .sound import _bank, _loop

FPS = 24
SCENE = Path(__file__).with_name("blender_scene.py")
BLENDER = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"


def plan(story, starts, seconds):
    """Shots in frames (1-based), the jumpscare frame and the cut to black."""
    js = story.get("jumpscare") or {}
    hold, after = js.get("hold", 0.0), js.get("after", 0.0)
    total_s = seconds + hold + after
    total = math.ceil(total_s * FPS)
    ends = starts[1:] + [total_s]
    shots = []
    for i, line in enumerate(story["lines"]):
        a, b = starts[i], ends[i]
        cuts = line.get("shots") or [[line["shot"], 0]]
        for k, (name, at) in enumerate(cuts):
            s = a + at * (b - a)
            e = a + cuts[k + 1][1] * (b - a) if k + 1 < len(cuts) else b
            shots.append(dict(name=name, start=round(s * FPS) + 1, end=round(e * FPS) + 1, line=i + 1))
    for k in range(len(shots) - 1):
        shots[k]["end"] = shots[k + 1]["start"]
    shots[0]["start"], shots[-1]["end"] = 1, total + 1
    jump = round((seconds + hold) * FPS) + 1
    black = min(total, jump + round(0.55 * FPS))
    return dict(fps=FPS, total=total, shots=shots, jump=jump, black=black, samples=16), total_s


def mix(story, work, starts, seconds, total_s, jump_s, black_s):
    """Narration + road hum that dies whenever the thing is overhead + each line's effects + the jumpscare."""
    with wave.open(str(work / "voice.wav"), "rb") as w:
        rate = w.getframerate()
        voice = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
    n = int(total_s * rate)
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
    bank = {k: v / (np.max(np.abs(v)) or 1) for k, v in _bank(rate).items()}
    t = np.arange(n) / rate
    rms = float(np.sqrt(np.mean(voice[np.abs(voice) > 1e-4] ** 2))) if np.any(voice) else 0.1
    ends = starts[1:] + [total_s]
    road = _loop(bank["engine"], n) * 0.5 + _loop(bank["rumble"], n) * 0.35
    level = np.ones(n)
    for i, line in enumerate(story["lines"]):  # silence where the story says it was silent / overhead
        names = [s for s, _ in line.get("shots") or [[line["shot"], 0]]]
        if any(x in ("up_sunroof_pass", "up_sunroof_dark", "ext_low_pass") for x in names) or "single sound" in line["parts"][0][1]:
            a, b = int(starts[i] * rate), int(ends[i] * rate)
            level[a:b] = 0.12
    level[int((jump_s - 0.9) * rate):] = 0.0  # the vacuum before it hits
    k = rate // 4
    level = np.convolve(level, np.ones(k) / k, mode="same")
    fx = np.zeros(n)
    events = []

    def cue(at, kind, gain):
        clip = bank.get(kind)
        if clip is None:
            return
        a = int(max(0, at) * rate)
        seg = fx[a:a + len(clip)]
        seg += clip[:len(seg)] * gain
        events.append(dict(time=round(at, 3), effect=kind))

    for i, line in enumerate(story["lines"]):
        a, b = starts[i], min(ends[i], seconds + 0.5)
        for at, kind, gain in line.get("sfx", []):
            cue(a + at * (b - a), kind, gain)
    # jumpscare: a rush, a hit, a sting, then the cut to black and one low thump
    cue(jump_s - 0.18, "whoosh", 1.0)
    cue(jump_s, "crash", 1.0)
    cue(jump_s, "thump", 1.0)
    cue(jump_s + 0.02, "sting", 1.0)
    cue(jump_s + 0.05, "growl", 0.5)
    cue(black_s, "thump", 0.6)
    duck = 1 - 0.6 * np.clip(np.convolve(np.abs(voice) / max(rms, 1e-3), np.ones(rate // 10) / (rate // 10), mode="same"), 0, 1)
    fade = np.clip(t / 1.0, 0, 1)
    out = voice / max(rms, 1e-3) * 0.25 + (road * 0.16 * level * duck + fx * 0.32) * fade
    out[int(black_s * rate) + int(0.9 * rate):] *= np.linspace(1, 0, n - min(n, int(black_s * rate) + int(0.9 * rate)))
    out = out / (np.max(np.abs(out)) or 1) * 0.95
    with wave.open(str(work / "mix.wav"), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes((out * 32767).astype("<i2").tobytes())
    return events


def _ts(s):
    h, s = divmod(max(0.0, s), 3600)
    m, s = divmod(s, 60)
    return f"{int(h)}:{int(m):02}:{s:05.2f}"


def captions(cues, path, end_s):
    """Big bold words, three at a time, the spoken word in yellow."""
    words = [(float(t), w) for t, w in cues]
    groups, cur = [], []
    for i, (t, w) in enumerate(words):
        cur.append(i)
        if len(cur) == 3 or re.search(r"[.,:;!?]$", w):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    rows = []
    for g in groups:
        for j, i in enumerate(g):
            a = words[i][0]
            nxt = words[i + 1][0] if i + 1 < len(words) else end_s
            b = min(nxt, a + 1.2) if j == len(g) - 1 else nxt
            text = " ".join(("{\\c&H00F0FF&}" + words[k][1] + "{\\c&HFFFFFF&}") if k == i else words[k][1] for k in g)
            rows.append(f"Dialogue: 0,{_ts(a)},{_ts(b)},Cap,,0,0,0,,{text.upper()}")
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial Black,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,7,3,2,70,70,620,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    path.write_text(head + "\n".join(rows) + "\n")


CHUNK = 150


def blender(plan_path, out_dir, log, still=None):
    cmd = [BLENDER, "-b", "--factory-startup", "-P", str(SCENE), "--", str(plan_path), str(out_dir)]
    if still:
        cmd.append(str(still))
    total = json.loads(Path(plan_path).read_text())["total"]
    if still:
        chunks = [cmd]
    else:  # a fresh Blender per chunk keeps memory from piling up; done frames are skipped
        chunks = [cmd + ["range", str(a), str(min(total, a + CHUNK - 1))] for a in range(1, total + 1, CHUNK)]
    shown = -1
    for c in chunks:
        if not still:
            a, b = int(c[-2]), int(c[-1])
            if all((Path(out_dir) / f"f_{f:04}.jpg").exists() for f in range(a, b + 1)):
                continue
        proc = subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        tail = []
        for row in proc.stdout:
            tail = (tail + [row.rstrip()])[-20:]
            if "Saved:" in row:
                done = len(list(Path(out_dir).glob("f_*.jpg")))
                pct = int(100 * done / max(1, total))
                if pct != shown:
                    shown = pct
                    log(f"Rendering in Blender · {pct}% ({done}/{total} frames)")
        if proc.wait():
            raise RuntimeError("Blender failed: " + " | ".join(tail)[-800:])


def render(story, dest, log=print, still=None):
    dest = Path(dest)
    work = dest / "work"
    work.mkdir(parents=True, exist_ok=True)
    log("Recording the narration")
    cues, seconds, starts = voice_track(story, work, log)
    p, total_s = plan(story, starts, seconds)
    (work / "plan.json").write_text(json.dumps(p, indent=1))
    frames = work / "frames"
    if still:
        blender(work / "plan.json", frames, log, still)
        return frames
    log("Mixing sound")
    jump_s, black_s = (p["jump"] - 1) / FPS, (p["black"] - 1) / FPS
    events = mix(story, work, starts, seconds, total_s, jump_s, black_s)
    captions(cues, work / "captions.ass", seconds + 0.5)
    blender(work / "plan.json", frames, log)
    log("Joining picture, sound and captions")
    target = dest / "story.mp4"
    b0, b1 = black_s, black_s + 0.0001
    vf = (f"split[m][g];[g]curves=all='0/0 0.6/0 1/1',gblur=sigma=30[g2];[m][g2]blend=all_mode=screen:all_opacity=0.6,"
          f"noise=alls=6:allf=t,vignette=PI/4.5,"
          f"eq=brightness='if(between(t,{jump_s:.3f},{jump_s + 0.08:.3f}),0.35,0)':eval=frame,"
          f"ass={work / 'captions.ass'}:fontsdir=/System/Library/Fonts/Supplemental,"
          f"drawbox=c=black:t=fill:enable='gte(t,{b0:.3f})',format=yuv420p")
    ffmpeg("-framerate", FPS, "-i", frames / "f_%04d.jpg", "-i", work / "mix.wav", "-vf", vf,
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{total_s:.3f}", "-movflags", "+faststart", target)
    stills = dest / "illustrations"
    stills.mkdir(exist_ok=True)
    picks = [s for s in p["shots"] if s["name"] in ("ext_low_pass", "up_sunroof_pass", "pov_front", "ext_top_high", "ext_wide")]
    for i, s in enumerate(picks):
        f = (s["start"] + s["end"]) // 2
        src = frames / f"f_{f:04}.jpg"
        if src.exists():
            shutil.copy(src, stills / f"scene{i:04}.png")
    text = script(story)
    meta = dict(video_type=TYPE_ID, source="pasted", hook_text=text.split(".")[0] + ".", duration_seconds=total_s,
                created_at=datetime.datetime.now().astimezone().isoformat(), ai_generated=True, voice="narrator",
                style="blender", rewritten=False, script=text, timing=[dict(start=float(t), word=w) for t, w in cues],
                title=story["title"], art="3D scene rendered in Blender", hook_version="original",
                sound_events=events, beat_times=starts, shots=p["shots"])
    (dest / "story.json").write_text(json.dumps(meta, indent=2))
    shutil.copy(work / "plan.json", dest / "plan.json")
    shutil.rmtree(work, ignore_errors=True)
    return target


if __name__ == "__main__":
    story = load(sys.argv[1])
    still = int(sys.argv[sys.argv.index("--still") + 1]) if "--still" in sys.argv else None
    key = sys.argv[sys.argv.index("--resume") + 1] if "--resume" in sys.argv else uuid.uuid4().hex
    dest = ROOT / "output" / "stories" / key if not still else ROOT / "output" / "_blender_test"
    print("KEY", key, flush=True)
    print("DONE", render(story, dest, lambda m: print(m, flush=True), still), flush=True)
