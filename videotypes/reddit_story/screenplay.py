"""Any story, told word for word, drawn by the horror kit's Screenplay composition.

A story file (screenplays/<name>.json) gives the cast, one fixed voice per speaker, and the lines in
order. Each line lists its spoken parts as [speaker, words] (so narration and dialogue get their own
voices), the shot that draws it, and its sound effects. Nothing in the words is rewritten.

    python -m videotypes.reddit_story.screenplay screenplays/fordney_valet.json

writes output/stories/<key>/story.mp4 (and story.json), so it appears in the dashboard.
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
from . import kit, performance, voices
from .sound import _bank, _loop

FPS = kit.FPS
HERE = Path(__file__).with_name("screenplays")


def load(path):
    path = Path(path)
    if not path.is_absolute() and not path.exists():
        path = HERE / path.name
    return json.loads(path.read_text())


def problems(story):
    """Reasons a story file can't be drawn; empty when it's fine."""
    out = []
    names = set(story["voices"])
    shots = set(_shot_names())
    for n, line in enumerate(story["lines"], 1):
        for who, _ in line["parts"]:
            if who not in names and who != STATIC:
                out.append(f"line {n}: no voice for {who!r}")
        for name in [line["shot"]] + [t["shot"] for t in _thens(line)]:
            if shots and name not in shots:
                out.append(f"line {n}: unknown shot {name!r}")
        for t in _thens(line):
            if "word" in t:
                said = " ".join(t for _, t in line["parts"]).lower()
                if t["word"].lower() not in said:
                    out.append(f"line {n}: cut word {t['word']!r} is not in the line")
    js = story.get("jumpscare")
    if js and shots and js.get("shot", "yaga_jump") not in shots:
        out.append(f"jumpscare: unknown shot {js.get('shot')!r}")
    if not story.get("long_form"):
        out += pacing(story)
    return out


# Pacing taken from the example videos: short, a new picture every few seconds, no dead air.
MAX_WORDS = 260        # about 90 seconds of narration
MAX_LINE_WORDS = 16    # a longer line must cut to another shot partway through
MAX_HOLD = 1.2         # longest silent beat, in seconds


def pacing(story):
    """Pacing problems; a story marked long_form (a multi-part serial) is exempt."""
    out = []
    words = len(script(story).split())
    if words > MAX_WORDS:
        out.append(f"{words} words is over {MAX_WORDS} (about 90 s): split it into parts or tighten the lines")
    for n, line in enumerate(story["lines"], 1):
        said = " ".join(t for _, t in line["parts"]).split()
        if len(said) > MAX_LINE_WORDS and not _thens(line):
            out.append(f"line {n}: {len(said)} words on one picture; add a cut (then) or split the line")
        if line.get("pause", 0.35) > MAX_HOLD:
            out.append(f"line {n}: {line['pause']} s pause is dead air (max {MAX_HOLD})")
    return out


STATIC = "static"  # a part in this voice is a name that won't come through: static instead of words


def _thens(line):
    t = line.get("then")
    return [] if not t else t if isinstance(t, list) else [t]


def _shot_names():
    """Shot names from the screenplay's shot tables, so a story file can't ask for a drawing that doesn't exist."""
    names = []
    for f in sorted((kit.KIT / "src/screenplay").glob("*.tsx")):
        src = f.read_text()
        for marker in ("const SHOTS: Record<string, Shot> = {", "export const NET_SHOTS: Record<string, Shot> = {", "export const FOLK_SHOTS: Record<string, Shot> = {"):
            if marker in src:
                names += re.findall(r"^\t([a-z_]+): \(c\)", src.split(marker, 1)[-1], re.M)
    return names


def script(story):
    """The words exactly as told (no quote marks added or removed inside parts)."""
    return " ".join(t for line in story["lines"] for _, t in line["parts"])


def shown(story):
    """What appears on screen without being spoken (codes, speaker tags), by line number."""
    return {n: line["shown"] for n, line in enumerate(story["lines"], 1) if line.get("shown")}


def _speakers(story):
    def speakers(role, line, _story):
        n = int(role[1:]) - 1
        out = []
        for who, text in story["lines"][n]["parts"]:
            if who == STATIC:
                out.append((text, dict(id=STATIC)))
                continue
            v = story["voices"][who]
            sp = dict(id=who, **{k: v[k] for k in v if k not in ("ref",)})
            if story["lines"][n].get("pace"):  # a section edit can slow or speed up one line
                sp["pace"] = sp.get("pace", 1.0) * story["lines"][n]["pace"]
            out.append((text, sp))
        return out

    return speakers


def voice_track(story, work, log):
    """Record every part in its speaker's one fixed voice; returns (cues, seconds, starts in seconds)."""
    # Each designed voice reads its own reference sentence (voices.py keeps the text beside the recording).
    for who, v in story["voices"].items():
        if v.get("ref"):
            voices.REF_TEXT[v["voice"]] = v["ref"]
    beats = [(f"scn_s{n + 1:02}", " ".join(t for _, t in line["parts"])) for n, line in enumerate(story["lines"])]
    pauses = {f"s{n + 1:02}": line.get("pause", 0.35) for n, line in enumerate(story["lines"])}
    silent = {f"s{n + 1:02}" for n, line in enumerate(story["lines"]) if not line["parts"]}
    for role in silent:  # a held beat with no words is just its pause
        pauses[role] = max(pauses[role], 0.3)
    real = performance.part

    def part(text, speaker, folder):
        if speaker.get("id") == STATIC:  # a burst of static the length of a short name
            return np.zeros(int(0.9 * performance.RATE), "float32"), [(0.0, "(REDACTED)")]
        return real(text, speaker, folder)

    performance.part = part
    try:
        return performance.track(beats, dict(pauses=pauses, edits={}), work, _speakers(story), log)
    finally:
        performance.part = real


def soundtrack(story, work, starts, total_seconds, card):
    """Dialogue + room tone + each line's effects + a whoosh into and out of every memory."""
    with wave.open(str(work / "voice.wav"), "rb") as w:
        rate = w.getframerate()
        voice = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float)
    n = int(total_seconds * rate)
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
    bank = _bank(rate)
    rms = float(np.sqrt(np.mean(voice[voice != 0] ** 2))) if np.any(voice) else 3000.0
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

    ends = starts[1:] + [card]
    lines = story["lines"]
    for i, line in enumerate(lines):
        a, b = starts[i], ends[i]
        for at, kind, gain in line.get("sfx", []):
            cue(a + at * (b - a), kind, gain)
        if i and bool(lines[i - 1].get("flash")) != bool(line.get("flash")):
            cue(a - 0.25, "whoosh", 0.45)
    for p in json.loads((work / "parts.json").read_text()):
        if p["speaker"] == STATIC:
            cue(p["start"], "static", 0.55)
            cue(p["start"] + 0.3, "static", 0.5)
            cue(p["start"] + 0.55, "glitch", 0.5)
    if story.get("card"):
        cue(card, "thump", 0.5)
    elif story.get("jumpscare"):
        # The jumpscare after the last line: its own hits, timed from the moment it starts.
        for at, kind, gain in story["jumpscare"].get("sfx", [[0, "boom", 1.0], [0, "crash", 0.6]]):
            cue(card + at, kind, gain)
    amb = story.get("ambience") or {}
    t = np.arange(n) / rate
    bed = np.zeros(n)
    if amb.get("bed") in bank:
        bed += _loop(bank[amb["bed"]], n) * amb.get("bed_gain", 0.3)
    if amb.get("present") in bank:
        # A slow clock in the room while they talk (not inside the memories).
        tick = np.zeros(n)
        clip = bank[amb["present"]][: int(0.35 * rate)]
        for i, line in enumerate(lines):
            if line.get("flash"):
                continue
            s = starts[i]
            while s < ends[i] - 0.2:
                k = int(s * rate)
                seg = tick[k:k + len(clip)]
                seg += clip[:len(seg)]
                s += 1.0
        bed += tick * amb.get("present_gain", 0.2)
    # Duck the bed under the voice.
    env = np.convolve(np.abs(voice) / max(rms, 1), np.ones(rate // 10) / (rate // 10), mode="same")
    duck = 1 - 0.55 * np.clip(env, 0, 1)
    fade = np.clip(t / 1.0, 0, 1) * np.clip((total_seconds - t) / 0.8, 0, 1)
    mix = voice + (bed * duck + fx) * rms * 1.6 * fade
    peak = np.max(np.abs(mix)) or 1
    mix = mix * min(1.0, 30000 / peak)
    with wave.open(str(work / "mix.wav"), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes(mix.astype("<i2").tobytes())
    return events


def kit_props(story, work, cues, starts, total_frames, card_frame):
    parts = json.loads((work / "parts.json").read_text())
    frames = [round(s * FPS) for s in starts]
    ends = frames[1:] + [card_frame]
    sections = []
    for i, line in enumerate(story["lines"]):
        sec = dict(role=f"s{i + 1:02}", line=" ".join(t for _, t in line["parts"]), start=frames[i], end=ends[i],
                   shot=line["shot"], opt=line.get("opt") or {}, flash=bool(line.get("flash")))
        cuts = []
        for then in _thens(line):
            at = then.get("at", 0.5)
            if "word" in then:
                # Cut on the word itself.
                hit = next((t for t, w in cues if starts[i] <= t < (starts[i + 1] if i + 1 < len(starts) else 1e9)
                            and re.sub(r"\W", "", w).lower() == re.sub(r"\W", "", then["word"]).lower()), None)
                if hit is not None:
                    at = (hit * FPS - frames[i]) / max(1, ends[i] - frames[i])
            cuts.append(dict(shot=then["shot"], at=round(max(0.02, min(0.95, at)), 3), opt=then.get("opt") or {}))
        if cuts:
            sec["then"] = cuts[0] if len(cuts) == 1 else cuts
        sections.append(sec)
    js = story.get("jumpscare")
    card_start = card_frame
    if js and not story.get("card") and total_frames > card_frame:
        sections.append(dict(role="jump", line="", start=card_frame, end=total_frames, shot=js.get("shot", "yaga_jump"),
                             opt=js.get("opt") or {}, flash=False))
        card_start = total_frames
    talk = [dict(start=math.floor(p["start"] * FPS), end=math.ceil(p["end"] * FPS), speaker=p["speaker"]) for p in parts]
    return dict(title=story["title"], cast=story["cast"], sections=sections, captions=kit.captions(cues, parts, frames, card_frame),
                talk=talk, vol=kit.loudness(work / "dialogue.wav", total_frames), colors=story.get("colors") or {},
                card=story.get("card"), cardStart=card_start, total=total_frames)


def render(story, dest, log=print):
    bad = problems(story)
    if bad:
        raise ValueError("; ".join(bad))
    dest = Path(dest)
    work = dest / "work"
    work.mkdir(parents=True, exist_ok=True)
    log("Recording voices")
    cues, seconds, starts = voice_track(story, work, log)
    shutil.copy(work / "voice.wav", work / "dialogue.wav")
    card_s = float(story.get("card_seconds", 3.0)) if story.get("card") else 0.0
    if not card_s and story.get("jumpscare"):
        card_s = float(story["jumpscare"].get("seconds", 1.8))
    total_s = seconds + card_s
    total_frames = math.ceil(total_s * FPS)
    card_frame = round(seconds * FPS)
    log("Mixing sound")
    events = soundtrack(story, work, starts, total_s, seconds)
    props = kit_props(story, work, cues, starts, total_frames, card_frame)
    stills = dest / "illustrations"
    stills.mkdir(exist_ok=True)
    (stills / "kit_props.json").write_text(json.dumps(props))
    movie = stills / "animation.mp4"
    log("Animating")
    proc = subprocess.Popen(
        [kit.npx(), "remotion", "render", "src/Root.tsx", "Screenplay", str(movie), f"--props={stills / 'kit_props.json'}",
         "--gl=angle", "--concurrency=50%", "--log=info"],
        cwd=kit.KIT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        env=dict(os.environ, PATH=os.environ.get("PATH", "") + ":/usr/local/bin:/opt/homebrew/bin"))
    tail, shown = [], -1
    for row in proc.stdout:
        tail = (tail + [row.rstrip()])[-15:]
        m = re.search(r"Rendered (\d+)/(\d+)", row)
        if m:
            pct = int(100 * int(m.group(1)) / max(1, int(m.group(2))))
            if pct // 10 != shown:
                shown = pct // 10
                log(f"Animating · {pct}%")
    if proc.wait() or not movie.exists():
        raise RuntimeError("Remotion failed: " + " | ".join(tail)[-500:])
    log("Joining picture and sound")
    target = dest / "story.mp4"
    ffmpeg("-i", movie, "-i", work / "mix.wav", "-map", "0:v:0", "-map", "1:a:0", "-t", f"{total_s:.3f}",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", target)
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    for i, sec in enumerate(props["sections"]):
        at = (sec["start"] + 0.6 * (sec["end"] - sec["start"])) / FPS
        subprocess.run([ff, "-nostdin", "-loglevel", "error", "-y", "-ss", f"{at:.3f}", "-i", str(movie), "-frames:v", "1",
                        str(stills / f"scene{i:04}.png")], check=False)
    text = script(story)
    meta = dict(video_type=TYPE_ID, source="pasted", hook_text=text.split(".")[0] + ".", duration_seconds=total_s,
                created_at=datetime.datetime.now().astimezone().isoformat(), ai_generated=True, voice="designed per speaker",
                style="screenplay", rewritten=False, script=text, timing=[dict(start=float(t), word=w) for t, w in cues],
                title=story["title"], art="Original vector cartoon (Screenplay)", hook_version="original",
                sound_events=events, beat_times=starts)
    (dest / "story.json").write_text(json.dumps(meta, indent=2))
    write_board(story, props, dest)
    shutil.rmtree(work, ignore_errors=True)
    return target


def write_board(story, props, dest):
    """What the dashboard's section editor reads: one section per line, plus the story file to edit."""
    (dest / "screenplay.json").write_text(json.dumps(story, indent=2))
    shots = [dict(start_frame=sec["start"], shot_type=f"lib_s{n + 1:02}_{line['shot']}", picture=line["shot"],
                  narration=" ".join(t for _, t in line["parts"]) or "(silent beat)")
             for n, (line, sec) in enumerate(zip(story["lines"], props["sections"]))]
    (dest / "storyboard.json").write_text(json.dumps(dict(model="Drawn library", engine="screenplay", fps=FPS, shots=shots,
                                                          story=dict(edits={})), indent=2))


def interpret(story, n, text):
    """Turn a plain-language request for line n into concrete changes to the story file."""
    from .shorts import SOUND_WORDS, _aspects
    from .storyboard import ask, schema

    t = text.lower()
    has = _aspects(text)
    line = story["lines"][n]
    notes = []
    if has["sound"] or has["silence"]:
        kinds = [k for k, rx in SOUND_WORDS.items() if re.search(rx, t)]
        sfx = line.setdefault("sfx", [])
        if has["silence"] and not kinds:
            line["sfx"] = []
            notes.append("Removed the sound effects here.")
        elif has["remove"]:
            line["sfx"] = [e for e in sfx if e[1] not in kinds]
            notes.append("Removed sound: " + ", ".join(kinds or ["none matched"]) + ".")
        elif kinds:
            for i, k in enumerate(kinds):
                sfx.append([round(0.15 + 0.3 * i, 2), k, 0.55])
            notes.append("Added sound: " + ", ".join(kinds) + ".")
    if has["pause"]:
        m = re.search(r"(\d+(\.\d+)?) ?(s\b|sec)", t)
        target = story["lines"][n - 1] if re.search(r"\bbefore\b", t) and n else line
        if re.search(r"short|less|tight|remove|no pause|quick", t):
            target["pause"] = 0.15
        else:
            target["pause"] = min(MAX_HOLD, float(m.group(1)) if m else 0.9)
        notes.append(f"Pause {'before' if target is not line else 'after'} this line is now {target['pause']} s.")
    if has["pace"] and not has["pause"]:
        line["pace"] = 0.85 if re.search(r"slow|rush", t) else 1.15
        notes.append("Read " + ("slower." if line["pace"] < 1 else "faster."))
    if re.search(r"flash|jump ?scare|flicker", t) and not has["remove"]:
        line["flash"] = True
        notes.append("Added a flash on this cut.")
    if has["picture"] and re.search(r"show|picture|drawing|image|shot|scene", t):
        names = _shot_names()
        got = ask("Pick the shot that best shows what the request asks for. Answer with one shot name from shots.",
                  dict(request=text, line=" ".join(w for _, w in line["parts"]), current=line["shot"], shots=names),
                  schema(dict(shot=dict(type="string", enum=names))))["shot"]
        if got and got != line["shot"]:
            line["shot"] = got
            notes.append(f"Now shown with the '{got}' shot.")
    if has["words"] and line["parts"]:
        old = [w for _, w in line["parts"]]
        for _ in range(3):
            got = ask("Rewrite the spoken parts of one line of a short second-person horror story as the request asks. "
                      "Return exactly as many parts as given, each short and spoken, never the same as before.",
                      dict(request=text, parts=old, previous=script(dict(lines=story["lines"][max(0, n - 1):n])),
                           next=script(dict(lines=story["lines"][n + 1:n + 2]))),
                      schema(dict(parts=dict(type="array", items=dict(type="string")))))["parts"]
            got = [g.strip() for g in got]
            if len(got) == len(old) and got != old and all(1 <= len(g.split()) <= 20 for g in got):
                line["parts"] = [[who, g] for (who, _), g in zip(line["parts"], got)]
                notes.append("New line: " + " ".join(got))
                break
        else:
            notes.append("Couldn't rewrite the line, so the words were kept.")
    if not notes:
        notes.append("Couldn't tell what to change. Try naming the line, a sound, a pause, the speed or the picture.")
    return notes


def revise(original, dest, requests, log):
    """Re-render a saved screenplay video with plain-language edits to some lines; the original stays."""
    story = json.loads((original / "screenplay.json").read_text())
    results = {}
    for role, text in requests.items():
        n = int(role[1:3]) - 1
        if not 0 <= n < len(story["lines"]):
            raise ValueError("Unknown section")
        log(f"Reading your edit for section {n + 1}")
        results[role] = interpret(story, n, text)
    target = render(story, dest, log)
    meta = json.loads((dest / "story.json").read_text())
    meta.update(revised_from=original.name, edit_requests=requests, edit_results=results)
    (dest / "story.json").write_text(json.dumps(meta, indent=2))
    return target


if __name__ == "__main__":
    story = load(sys.argv[1])
    key = uuid.uuid4().hex
    dest = ROOT / "output" / "stories" / key
    print("KEY", key, flush=True)
    print("DONE", render(story, dest, lambda m: print(m, flush=True)), flush=True)
