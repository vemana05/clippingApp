"""Films drawn from scratch: each story brings its own people, places and scenes.

A film is one folder, horror-kit/src/studio/stories/<slug>/:
    story.json   the words, the voices, the scene for each line, the sounds
    index.tsx    the scenes, drawn for this story (cast.tsx and sets.tsx beside it)
    sounds/      extra wav files only this story uses (optional)
The engine (horror-kit/src/studio/engine.tsx, rig.tsx) stays the same for every film.

    python -m videotypes.reddit_story.films <slug> --check     words, voices, scenes and sounds line up
    python -m videotypes.reddit_story.films <slug> --stills    three contact sheets to look at (about a minute)
    python -m videotypes.reddit_story.films <slug>             the finished video, in the dashboard

story.json uses the same voices and lines as screenplays/*.json (see screenplay.py).
"""
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import uuid
import wave
from pathlib import Path

import numpy as np

from . import ROOT, TYPE_ID, ffmpeg
from . import kit, performance, screenplay

FPS = kit.FPS
STORIES = kit.KIT / "src" / "studio" / "stories"
SFX = Path(__file__).with_name("sfx")


def load(slug):
    folder = STORIES / slug
    story = json.loads((folder / "story.json").read_text())
    story["slug"] = slug
    return story


def said(line):
    return " ".join(t for _, t in line["parts"])


def scene_names(slug):
    """Scenes drawn in index.tsx: the keys of its `scenes` table."""
    code = (STORIES / slug / "index.tsx").read_text()
    m = re.search(r"const scenes[^=]*= \{(.*?)^\};", code, re.S | re.M)
    return set(re.findall(r"^  (\w+):", m.group(1), re.M)) if m else set()


def problems(story):
    """Everything that would stop this film or make it look thin; empty when it's ready."""
    out, slug, lines = [], story["slug"], story["lines"]
    drawn = scene_names(slug)
    index = (STORIES / "index.ts").read_text()
    if f'"{slug}"' not in index:
        out.append(f"{slug!r} is not registered in studio/stories/index.ts")
    sounds = {f.stem for d in (SFX, STORIES / slug / "sounds") for f in d.glob("*.wav")}
    used = [line["shot"] for line in lines]
    for n, line in enumerate(lines, 1):
        for who, _ in line["parts"]:
            if who not in story["voices"]:
                out.append(f"line {n}: no voice for {who!r}")
        if line["shot"] not in drawn:
            out.append(f"line {n}: scene {line['shot']!r} is not drawn in index.tsx")
        if used.count(line["shot"]) > 1 and used.index(line["shot"]) != n - 1:
            out.append(f"line {n}: scene {line['shot']!r} is used twice; draw a new one")
        if len(said(line).split()) > 22:
            out.append(f"line {n}: {len(said(line).split())} words on one picture; split it")
        for _, kind, _ in line.get("sfx", []):
            if kind not in sounds:
                out.append(f"line {n}: no sound called {kind!r}")
    for name in sorted(drawn - set(used)):
        out.append(f"scene {name!r} is drawn but never used")
    return out


def _bank_with(slug, real):
    """The shared sounds plus the film's own."""
    def bank(rate):
        out = dict(real(rate))
        for f in (STORIES / slug / "sounds").glob("*.wav"):
            with wave.open(str(f), "rb") as w:
                x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32767
                if w.getframerate() != rate:
                    x = np.interp(np.arange(0, len(x), w.getframerate() / rate), np.arange(len(x)), x)
            out[f.stem] = x
        return out
    return bank


def props(story, cues, parts, starts, card_frame, total, vol):
    frames = [round(s * FPS) for s in starts]
    ends = frames[1:] + [card_frame]
    card = story.get("card") or {}
    sections = [dict(role=f"s{i + 1:02}", shot=line["shot"], line=said(line), start=frames[i], end=ends[i])
                for i, line in enumerate(story["lines"])]
    talk = [dict(start=math.floor(p["start"] * FPS), end=math.ceil(p["end"] * FPS), speaker=p["speaker"])
            for p in parts if not story["voices"].get(p["speaker"], {}).get("narrator")]
    return dict(story=dict(title=story["title"], studio=story["slug"], card_q=card.get("q", ""), card_a=card.get("a", ""), card_b=card.get("b", "")),
                sections=sections, words=[[round(t * FPS), w] for t, w in cues], talk=talk, vol=vol, cardStart=card_frame, total=total)


def draft_props(story):
    """Guessed timing, so the pictures can be checked before any voice is recorded."""
    at, starts, cues, parts = 0.0, [], [], []
    for line in story["lines"]:
        starts.append(at)
        for who, text in line["parts"]:
            a = at
            for w in text.split():
                cues.append((at, w))
                at += 0.36
            parts.append(dict(start=a, end=at, speaker=who))
        at = max(at + line.get("pause", 0.35), starts[-1] + 1.4)
    card, total = round(at * FPS), round((at + 3) * FPS)
    return props(story, cues, parts, starts, card, total, [0.4 + 0.4 * ((i // 3) % 2) for i in range(total)])


def radio(x, seed=0):
    """A voice coming through a small speaker, from a long way out."""
    f = np.fft.rfftfreq(len(x), 1 / 24000)
    y = np.fft.irfft(np.fft.rfft(x) / (1 + (420 / np.maximum(f, 1)) ** 6) / (1 + (f / 2700) ** 6), len(x))
    y = np.tanh(y / max(1e-6, float(np.sqrt(np.mean(y ** 2)))) * 0.8)
    r = np.random.default_rng(seed)
    hiss = np.convolve(r.normal(size=len(x)), [1, -0.9], "same") * 0.05
    drop = np.repeat(r.random(len(x) // 1800 + 1) > 0.94, 1800)[: len(x)]
    y = y * np.where(drop, 0.35, 1) + hiss * np.where(drop, 3, 1)
    return (y * 0.16).astype("float32")


def _hushed(story, starts, end, real):
    """The room tone, dropped to nothing where a line asks for it: "hush": [from, to], as shares of the line."""
    def loop(clip, n):
        x = real(clip, n)
        rate = n / end
        env = np.ones(n)
        for i, line in enumerate(story["lines"]):
            if line.get("hush"):
                a, b = starts[i], starts[i + 1] if i + 1 < len(starts) else end
                p, q = (a + u * (b - a) for u in line["hush"])
                t = np.arange(n) / rate
                env *= 1 - np.clip((t - p) / 0.15, 0, 1) * np.clip((q - t) / 0.15, 0, 1)
        return x * env
    return loop


def loud(work):
    """Bring the speech to a steady level and leave the screams louder than it. (loudnorm would turn them down.)"""
    with wave.open(str(work / "voice.wav"), "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
    with wave.open(str(work / "mix.wav"), "rb") as w:
        m = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
    n = min(len(x), len(m))
    talk = np.abs(x[:n]) > 0.02
    rms = float(np.sqrt(np.mean(m[:n][talk] ** 2))) or 0.1
    return f"volume={0.16 / rms:.3f},alimiter=limit=0.89:attack=2:release=60:level=false"


def _env():
    return dict(os.environ, PATH=os.environ.get("PATH", "") + ":/usr/local/bin:/opt/homebrew/bin")


def stills(story, dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "props.json").write_text(json.dumps(draft_props(story)))
    node = shutil.which("node", path=_env()["PATH"]) or "node"
    subprocess.run([node, "tools/studio_sheet.mjs", str(dest / "props.json"), str(dest)], cwd=kit.KIT, env=_env(), check=True)
    sheets = []
    for part in ("start", "middle", "end"):
        n = len(list((dest / part).glob("*.jpg")))
        sheet = dest / f"{part}.jpg"
        ffmpeg("-start_number", "0", "-i", dest / part / "%02d.jpg", "-vf", f"scale=324:-1,tile=6x{math.ceil(n / 6)}:padding=6", "-frames:v", "1", "-update", "1", sheet)
        sheets.append(sheet)
    return sheets


def render(story, dest, log=print):
    bad = problems(story)
    if bad:
        raise ValueError("; ".join(bad))
    dest = Path(dest)
    work = dest / "work"
    work.mkdir(parents=True, exist_ok=True)
    log("Recording voices")
    plain = performance.part

    def part(text, speaker, folder):
        x, words = plain(text, {k: v for k, v in speaker.items() if k != "radio"}, folder)
        return (radio(x, len(text)) if speaker.get("radio") else x), words

    performance.part = part
    try:
        cues, seconds, starts = screenplay.voice_track(story, work, log)
    finally:
        performance.part = plain
    shutil.copy(work / "voice.wav", work / "dialogue.wav")
    total_s = seconds + (float(story.get("card_seconds", 3.0)) if story.get("card") else 0.0)
    total, card = math.ceil(total_s * FPS), round(seconds * FPS)
    log("Mixing sound")
    real, screenplay._bank = screenplay._bank, _bank_with(story["slug"], screenplay._bank)
    loop, screenplay._loop = screenplay._loop, _hushed(story, starts, total_s, screenplay._loop)
    try:
        events = screenplay.soundtrack(story, work, starts, total_s, seconds)
    finally:
        screenplay._bank = real
        screenplay._loop = loop
    parts = json.loads((work / "parts.json").read_text())
    p = props(story, cues, parts, starts, card, total, kit.loudness(work / "dialogue.wav", total))
    pics = dest / "illustrations"
    pics.mkdir(exist_ok=True)
    (pics / "kit_props.json").write_text(json.dumps(p))
    movie = pics / "animation.mp4"
    _animate(pics / "kit_props.json", movie, log)
    log("Joining picture and sound")
    target = dest / "story.mp4"
    ffmpeg("-i", movie, "-i", work / "mix.wav", "-map", "0:v:0", "-map", "1:a:0", "-t", f"{total_s:.3f}", "-c:v", "copy",
           "-af", loud(work), "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", target)
    for i, sec in enumerate(p["sections"]):
        at = (sec["start"] + 0.6 * (sec["end"] - sec["start"])) / FPS
        ffmpeg("-ss", f"{at:.3f}", "-i", movie, "-frames:v", "1", "-update", "1", pics / f"scene{i:04}.png")
    text = " ".join(said(line) for line in story["lines"])
    meta = dict(video_type=TYPE_ID, source="pasted", hook_text=text.split(".")[0] + ".", duration_seconds=total_s,
                created_at=datetime.datetime.now().astimezone().isoformat(), ai_generated=True, voice="designed per speaker",
                style="film", rewritten=False, script=text, timing=[dict(start=float(t), word=w) for t, w in cues],
                title=story["title"], art="Drawn for this story (Studio)", hook_version="original", sound_events=events, beat_times=starts)
    (dest / "story.json").write_text(json.dumps(meta, indent=2))
    shutil.rmtree(work, ignore_errors=True)
    return target


def _animate(props_file, movie, log):
    log("Animating")
    proc = subprocess.Popen([kit.npx(), "remotion", "render", "src/Root.tsx", "Studio", str(movie), f"--props={props_file}", "--crf=22",
                             "--gl=angle", "--concurrency=50%", "--log=info"], cwd=kit.KIT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=_env())
    tail, shown = [], -1
    for row in proc.stdout:
        tail = (tail + [row.rstrip()])[-15:]
        m = re.search(r"Rendered (\d+)/(\d+)", row)
        if m and int(10 * int(m.group(1)) / max(1, int(m.group(2)))) != shown:
            shown = int(10 * int(m.group(1)) / max(1, int(m.group(2))))
            log(f"Animating · {shown * 10}%")
    if proc.wait() or not movie.exists():
        raise RuntimeError("Remotion failed: " + " | ".join(tail)[-500:])


def main(args):
    story = load(args[0])
    bad = problems(story)
    if bad:
        print("\n".join(bad))
        return 1
    if "--check" in args:
        print(f"OK: {len(story['lines'])} scenes, about {draft_props(story)['total'] // FPS} seconds")
    elif "--stills" in args:
        for sheet in stills(story, kit.KIT / "out" / "stills" / story["slug"]):
            print(sheet)
    else:
        key = uuid.uuid4().hex
        print("KEY", key, flush=True)
        print("DONE", render(story, ROOT / "output" / "stories" / key, lambda m: print(m, flush=True)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
