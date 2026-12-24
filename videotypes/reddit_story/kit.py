"""Draws library horror shorts with the Remotion horror kit (stories-work/horror-kit).

The kit keeps one fixed hand-drawn style (STYLE.md) and builds new characters for every story.
This module turns a short's lines, timings, captions and voices into the kit's props, renders the
silent picture with Remotion, and returns it with one still per line for the section editor.
"""
import json
import math
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

KIT = Path(__file__).resolve().parents[2] / "horror-kit"
FPS = 30
CARD_SECONDS = 2.3


def npx():
    found = shutil.which("npx")
    for path in (found, "/usr/local/bin/npx", "/opt/homebrew/bin/npx"):
        if path and Path(path).exists():
            return path
    return None


def available():
    return os.environ.get("HORROR_KIT", "1") != "0" and (KIT / "node_modules/.bin/remotion").exists() and npx() is not None


def _speaker_at(parts, t):
    best = "narrator"
    for p in parts:
        if p["start"] - 0.05 <= t:
            best = p["speaker"]
        else:
            break
    return best


def captions(cues, parts, starts, card):
    """Group spoken words into short captions (max 3 words), never across a speaker or a cut."""
    cuts = set(starts)
    words = [(round(t * FPS), w, _speaker_at(parts, t)) for t, w in cues if re.search(r"[A-Za-z0-9]", w)]
    chunks = []
    for frame, word, who in words:
        word = word.strip("“”\"")
        last = chunks[-1] if chunks else None
        crosses = last and any(last["start"] < c <= frame for c in cuts)
        if (not last or last["speaker"] != who or len(last["words"]) >= 3 or crosses
                or frame - last["at"] > 15 or re.search(r"[.!?]$", last["words"][-1])):
            chunks.append(dict(start=frame, at=frame, speaker=who, words=[word]))
        else:
            last["words"].append(word)
            last["at"] = frame
    out = []
    for i, c in enumerate(chunks):
        end = chunks[i + 1]["start"] if i + 1 < len(chunks) else c["at"] + 20
        end = min(end, c["at"] + 24, card)
        nxt = [s for s in starts if s > c["start"]]
        if nxt:
            end = min(end, nxt[0])
        out.append(dict(start=c["start"], end=max(c["start"] + 6, end), text=" ".join(c["words"]), speaker=c["speaker"]))
    return out


def loudness(path, total):
    """Dialogue loudness per video frame, 0..1 (drives the speaking character's jaw)."""
    try:
        with wave.open(str(path), "rb") as w:
            rate = w.getframerate()
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
    except (OSError, wave.Error):
        return [0.0] * total
    hop = rate // FPS
    rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(x) else 0.0 for i in range(total)])
    top = np.percentile(rms[rms > 0], 95) if np.any(rms > 0) else 1
    return [round(float(v), 3) for v in np.clip(rms / max(top, 1e-6), 0, 1)]


def props(beats, starts, story, cues, parts, vol):
    total = starts[-1]
    card = total - round(CARD_SECONDS * FPS)
    info = {k: story.get(k) for k in ("title", "who", "creature", "entry", "twist", "time", "twist_note", "card_a", "card_b", "pet", "sleeps", "close_shot")}
    info["card_a"] = info.get("card_a") or "RUN"
    info["card_b"] = info.get("card_b") or "STAY STILL"
    sections = [dict(role=name[4:], line=line, start=starts[i], end=starts[i + 1]) for i, (name, line) in enumerate(beats)]
    # The approved look (horror-kit/src/quill/story) also draws the rule on its note, and free-form tales.
    from . import tales

    info.update(rule=story.get("rule"), note_extra=story.get("note_extra"))
    if tales.is_tale(story):
        info["creature"] = tales.monster_kind(story)
        for sec in sections:
            edit = (story.get("edits") or {}).get(sec["role"]) or {}
            sec.update(shot=tales.shown(story, sec["role"]), text=tales.scene(story, sec["role"])["text"])
            sec.update({k: edit[k] for k in ("zoom", "shake") if k in edit})
    talk = [dict(start=math.floor(p["start"] * FPS), end=math.ceil(p["end"] * FPS), speaker=p["speaker"]) for p in parts]
    return dict(story=info, sections=sections, captions=captions(cues, parts, starts[:-1], card), talk=talk,
                vol=vol, cardStart=card, total=total)


def look(story):
    """Which Remotion composition draws this story. Stories with their own special shots stay on the older one."""
    return "Story" if story.get("close_shot") else "QuillStory"


def render(beats, starts, dest, log, story, cues):
    """Render the picture; returns (silent video path, {role: still path relative to dest})."""
    import imageio_ffmpeg

    folder = dest / "illustrations"
    folder.mkdir(exist_ok=True)
    work = Path(story.get("_dir") or dest)
    parts = json.loads((work / "parts.json").read_text()) if (work / "parts.json").exists() else []
    total = starts[-1]
    vol = loudness(work / "dialogue.wav", total)
    data = props(beats, starts, story, cues, parts, vol)
    (folder / "kit_props.json").write_text(json.dumps(data))
    target = folder / "animation.mp4"
    log("Animating scenes · drawing with the horror kit")
    proc = subprocess.Popen(
        [npx(), "remotion", "render", "src/Root.tsx", look(story), str(target), f"--props={folder / 'kit_props.json'}",
         "--gl=angle", "--concurrency=50%", "--log=info"],
        cwd=KIT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        env=dict(os.environ, PATH=os.environ.get("PATH", "") + ":/usr/local/bin:/opt/homebrew/bin"),
    )
    tail, shown = [], -1
    for line in proc.stdout:
        tail = (tail + [line.rstrip()])[-15:]
        m = re.search(r"Rendered (\d+)/(\d+)", line)
        if m:
            pct = int(100 * int(m.group(1)) / max(1, int(m.group(2))))
            if pct // 10 != shown:
                shown = pct // 10
                log(f"Animating · {pct}%")
    if proc.wait() or not target.exists():
        from .storyboard import SceneError

        raise SceneError("The horror kit could not draw this video: " + " | ".join(t for t in tail if t)[-400:])
    stills = {}
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    for i, sec in enumerate(data["sections"]):
        at = (sec["start"] + 0.6 * (min(sec["end"], data["cardStart"]) - sec["start"])) / FPS
        still = folder / f"scene{i:04}.png"
        subprocess.run([ff, "-nostdin", "-loglevel", "error", "-y", "-ss", f"{at:.3f}", "-i", str(target), "-frames:v", "1", str(still)], check=False)
        if still.exists():
            stills[sec["role"]] = str(still.relative_to(dest))
    return target, stills
