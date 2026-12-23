"""Turns an edited story (lines + storyboard dropdowns) into the kit's plan.json, records the
narration, and runs the kit (check, preview, final)."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import wave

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
        place = {w: [x, yy, yaw] for w, (x, yy, yaw) in zip(who, spots)}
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
            do.append({"who": main, "do": "point", "xy": [tx, ty], "at": "w1" if n_words > 1 else 0})
        elif act == "wave":
            do.append({"who": main, "do": "wave", "at": 0, "face": ln["face"]})
        elif act == "shock":
            do.append({"who": main, "do": "shock", "at": mid})
        elif act == "fall":
            do.append({"who": main, "do": "fall", "at": mid})
        elif act == "nod":
            do.append({"who": main, "do": "nod", "at": mid})
        elif act == "jump":
            do.append({"who": main, "do": "jump", "at": mid})
        elif act == "phone":
            do.append({"who": main, "do": "hold", "item": "phone", "at": 0})
        elif act == "hug" and other:
            do.append({"who": main, "do": "hug", "to": other, "at": "w1" if n_words > 1 else 0})
        elif act == "lie":
            do.append({"who": main, "do": "lie", "at": 0, "x": mx, "y": my, "z": 0.0, "yaw": 0})
        # camera: always set, so it never wanders into walls; facing the person, a cut to the next one mid-line
        moving = act in ("walk_in", "run_in")
        shots = [{"at": 0, "on": main, "size": "wide" if act in ("fall", "lie") else "medium",
                  "height": "high" if act == "lie" else "chest",
                  "az": 20 if moving else 0, "follow": moving}]
        if other and n_words >= 6:
            shots.append({"at": mid, "on": other, "size": "medium", "height": "chest", "az": 0})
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


def make_voice(text: str, out_mp3, log=print):
    """Voice B: Kokoro Adam pitched up 10% at a normal talking speed."""
    from kokoro_onnx import Kokoro
    k = Kokoro(str(core.ROOT / ".bin" / "voices" / "kokoro.onnx"), str(core.ROOT / ".bin" / "voices" / "voices.bin"))
    samples, rate = k.create(text, voice="am_adam", lang="en-us", speed=1.0)
    wav = str(out_mp3) + ".wav"
    with wave.open(wav, "wb") as o:
        o.setparams((1, 2, rate, 0, "NONE", ""))
        o.writeframes((samples.clip(-1, 1) * 32767).astype("<i2").tobytes())
    p = core.VOICE_PITCH
    subprocess.run([str(core.FFMPEG), "-loglevel", "error", "-y", "-i", wav, "-af",
                    f"asetrate={int(rate * p)},aresample=44100,atempo={1 / p:.4f}", "-b:a", "192k", str(out_mp3)],
                   check=True)
    os.remove(wav)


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
    same_words = cd.exists() and (cd / "script.txt").exists() and (cd / "script.txt").read_text(encoding="utf-8") == text
    if not same_words:
        if cd.exists():
            shutil.rmtree(cd)
        log("Recording the narration...")
        _kit(["new", name, "--text", text], log, logfile)
        make_voice(text, cd / "audio" / "vo_raw.mp3", log)
    elif old != plan:
        shutil.rmtree(cd / "segs", ignore_errors=True)       # storyboard changed: redraw every scene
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
