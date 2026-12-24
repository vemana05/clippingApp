"""Turns an edited story (lines + storyboard dropdowns) into the kit's plan.json, records the
narration, and runs the kit (check, preview, final)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path

from town import core

PRE = "town_"           # kit clip folder: .bin/town_kit/bounce/clips/town_<job id>
_ALONG_Y = {"sunny_village", "snow_village", "driveway"}      # streets run along y: walk in along the street


def clip_dir(job_id: str):
    return core.KIT / "bounce" / "clips" / (PRE + job_id.replace("-", "_"))


def _rid(role: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", role.lower()).strip("_") or "x"


def _spots(n: int, y: float):
    if n == 1:
        return [(0.0, y, 0.0)]
    if n == 2:
        return [(-2.2, y, 20.0), (2.2, y, -20.0)]
    return [(0.0, y, 0.0), (-3.8, y, 15.0), (3.8, y, -15.0)]


# the word an action belongs to: the move starts when the narrator says it ("...I TRIPPED...")
_CUE = {"flip": r"flip", "fall": r"fell|fall|trip|slip|collaps|crash|faint", "jump": r"jump|leap|hop",
        "shock": r"scream|gasp|froze|shock|saw|heard|realiz|suddenly", "nod": r"nod|yes|agree|okay",
        "point": r"point|look|saw|that|there", "wave": r"wave|hi|hello|bye", "hug": r"hug|hold|grab"}


def _cue(text: str, act: str, default: str) -> str:
    pat = _CUE.get(act)
    if pat:
        for i, w in enumerate(text.split()):
            if re.match(r"\W*(" + pat + ")", w.lower()):
                return "w%d" % i
    return default


def plan_for(story: dict) -> dict:
    cast = {_rid(r): a for r, a in story.get("cast", {}).items()}
    beats = []
    for ln in story["lines"]:
        text = ln["text"].strip()
        if not text:
            continue
        label, set_name, look, y = core.PLACES[ln["place"]]
        who = [_rid(w) for w in ln["who"]][:3]
        for w in who:
            cast.setdefault(w, core.ROLES.get(w.replace("_", " "), "red"))
        spots = _spots(len(who), y)
        wide = ln["action"] in ("fall", "lie", "flip")
        # wide shots: everyone squarely faces the lens, so the far-back camera stays on the street (not in a yard)
        place = {w: [x, yy, 0.0 if wide else yaw] for w, (x, yy, yaw) in zip(who, spots)}
        n_words = len(text.split())
        mid = "w%d" % max(0, min(n_words - 1, n_words // 2))
        main, other = who[0], (who[1] if len(who) > 1 else None)
        do = [{"who": main, "do": "face", "face": ln["face"], "at": 0}]
        act = ln["action"]
        mx, my, _ = spots[0]
        if act in ("walk_in", "run_in"):
            if set_name in _ALONG_Y:
                place[main] = [mx, my - 9, 0]
            else:
                place[main] = [mx - 8, my, -90]
            do.append({"who": main, "do": "walk" if act == "walk_in" else "run", "to": [mx, my], "at": 0})
        elif act == "point":
            tx, ty = (place[other][0], place[other][1]) if other else (0.0, 8.0)
            do.append({"who": main, "do": "point", "xy": [tx, ty], "at": _cue(text, "point", "w1" if n_words > 1 else 0)})
        elif act == "wave":
            do.append({"who": main, "do": "wave", "at": 0, "face": ln["face"]})
        elif act == "shock":
            do.append({"who": main, "do": "shock", "at": _cue(text, "shock", mid)})
        elif act == "fall":
            do.append({"who": main, "do": "fall", "at": _cue(text, "fall", mid)})
        elif act == "nod":
            do.append({"who": main, "do": "nod", "at": _cue(text, "nod", mid)})
        elif act == "flip":            # everyone in the line flips, a beat apart, starting on the word "flip"
            w0 = int(_cue(text, "flip", "w1" if n_words > 1 else "w0")[1:])
            for k, w in enumerate(who):
                do.append({"who": w, "do": "flip", "at": "w%d" % min(n_words - 1, w0 + k)})
        elif act == "jump":
            do.append({"who": main, "do": "jump", "at": _cue(text, "jump", mid)})
        elif act == "phone":
            do.append({"who": main, "do": "hold", "item": "phone", "at": 0})
        elif act == "hug" and other:
            do.append({"who": main, "do": "hug", "to": other, "at": "w1" if n_words > 1 else 0})
        elif act == "lie":
            do.append({"who": main, "do": "lie", "at": 0, "x": mx, "y": my, "z": 0.0, "yaw": 0})
        # camera: always set, so it never wanders into walls; facing the person, a cut to the next one mid-line
        moving = act in ("walk_in", "run_in")
        shots = [{"at": 0, "on": main, "size": "wide" if act in ("fall", "lie", "flip") else "medium",
                  "height": "high" if act == "lie" else "chest",
                  "az": 20 if moving else 0, "follow": moving}]
        if other and n_words >= 6 and act != "flip":
            shots.append({"at": mid, "on": other, "size": "medium", "height": "chest", "az": 0})
        elif act == "flip":
            pass                      # one steady wide shot so the whole flip stays in the frame
        elif n_words >= 8:            # long line: a second angle so no shot runs past 3 seconds
            shots.append({"at": mid, "on": main, "size": "wide" if (moving or act in ("fall", "lie")) else "close",
                          "height": "high" if act == "lie" else "chest", "az": 20 if moving else 0, "follow": moving})
        b = {"text": text, "set": set_name, "place": place, "do": do, "shots": shots}
        if look:
            b["look"] = look
        if set_name in ("bedroom", "dining_room", "doctor_office") or (look and "night" in str(look)):
            b["life"] = [0, 0]
        else:
            b["life"] = [2, 1]          # a few people in the background, spread out
        beats.append(b)
    return {"cast": cast, "voice_speedup": 1.0, "beats": beats}


def make_voice(lines, out_mp3, log=print):
    """Kokoro Adam, sped up and pitched up together (VOICE_PITCH), read line by line so each line gets its mood:
    sad and big-reveal lines drop deeper and slow down, excited ones rise, with a pause after the heavy ones.
    `lines`: list of {"text", "mood"} (or plain text = all normal)."""
    import numpy as np
    from kokoro_onnx import Kokoro
    if isinstance(lines, str):
        lines = [{"text": lines, "mood": "normal"}]
    k = Kokoro(str(core.ROOT / ".bin" / "voices" / "kokoro.onnx"), str(core.ROOT / ".bin" / "voices" / "voices.bin"))
    P = core.VOICE_PITCH
    parts = []
    tmp = Path(str(out_mp3) + "_parts").resolve()
    tmp.mkdir(parents=True, exist_ok=True)
    for i, ln in enumerate(l for l in lines if l.get("text", "").strip()):
        m = core.MOODS.get(ln.get("mood") or "normal", core.MOODS["normal"])
        samples, rate = k.create(ln["text"].strip(), voice="am_adam", lang="en-us", speed=1.0)
        wav = tmp / f"{i:03d}.wav"
        with wave.open(str(wav), "wb") as o:
            o.setparams((1, 2, rate, 0, "NONE", ""))
            o.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
        pitch = P * m["pitch"]                    # asetrate shifts pitch AND speed by `pitch`
        tempo = P * m["tempo"] / pitch            # then atempo sets the speed we actually want
        out = tmp / f"{i:03d}_m.wav"
        subprocess.run([str(core.FFMPEG), "-loglevel", "error", "-y", "-i", str(wav), "-af",
                        f"asetrate={int(rate * pitch)},aresample=44100,atempo={tempo:.4f},volume={m['gain']}dB,"
                        f"apad=pad_dur={m['pause']}", "-ac", "1", str(out)], check=True)
        parts.append(out)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    subprocess.run([str(core.FFMPEG), "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-b:a", "192k", str(out_mp3)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)


def voice_lines(story: dict) -> list:
    return [{"text": ln["text"], "mood": ln.get("mood", "normal")} for ln in story.get("lines", []) if ln["text"].strip()]


def _kit(args: list, log, logfile):
    env = dict(os.environ, PATH=f"{core.ROOT / '.bin'}:{os.environ.get('PATH', '')}")
    p = subprocess.run([str(core.KIT_PY), "make_video.py", *args], cwd=str(core.KIT), env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    with open(logfile, "a", encoding="utf-8") as f:
        f.write(p.stdout)
    if p.returncode != 0:
        tail = "\n".join(p.stdout.strip().splitlines()[-6:])
        raise RuntimeError(f"The video kit stopped ({args[0]}):\n{tail}")
    return p.stdout


def build(job_id: str, story: dict, quality: str, log=print):
    """quality "preview" (small, ~3-5 min) or "final" (1080x1920, ~20+ min). Returns the mp4 path."""
    d = core.job_dir(job_id)
    cd = clip_dir(job_id)
    name = cd.name
    text = core.script_text(story)
    plan = plan_for(story)
    logfile = d / "run.log"
    old = core.read_json(cd / "plan.json") if cd.exists() else None
    moods = json.dumps([l["mood"] for l in voice_lines(story)])
    same_words = (cd.exists() and (cd / "script.txt").exists() and (cd / "script.txt").read_text(encoding="utf-8") == text
                  and (cd / "moods.json").exists() and (cd / "moods.json").read_text() == moods)
    if not same_words:
        if cd.exists():
            shutil.rmtree(cd)
        log("Recording the narration...")
        _kit(["new", name, "--text", text], log, logfile)
        make_voice(voice_lines(story), cd / "audio" / "vo_raw.mp3", log)
    elif old != plan:
        shutil.rmtree(cd / "segs", ignore_errors=True)       # storyboard changed: redraw every scene
    (cd / "moods.json").write_text(moods)
    core.write_json(cd / "plan.json", plan)
    core.write_json(cd / "meta.json", {"title": story.get("title", ""), "keywords": []})
    if not same_words:
        _kit(["voice", name, "--target", "400"], log, logfile)
    log("Checking the scenes...")
    out = _kit(["check", name], log, logfile)
    problems = [ln.strip("- ").strip() for ln in out.splitlines() if ln.startswith("    - ")]
    core.set_status(d, problems=problems[:20])
    log("Drawing the preview (about 3 to 5 minutes)..." if quality == "preview"
        else "Drawing the full video (about 20 to 30 minutes)...")
    _kit(["preview" if quality == "preview" else "final", name], log, logfile)
    dst = d / ("preview.mp4" if quality == "preview" else "video.mp4")
    shutil.copy(cd / "out.mp4", dst)
    return dst
