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
        "point": r"point|look|saw|that|there", "wave": r"wave|hi|hello|bye", "hug": r"hug|hold|grab",
        "transform": r"stood|grew|grow|turn|stretch|chang|rose|bigger|taller", "growl": r"growl|snarl|roar|whisper"}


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
        who_all = [_rid(w) for w in ln["who"]][:3]
        crs = [w for w in who_all if w in core.CREATURES]
        if ln["action"] == "transform" and "dog" in who_all and "creature" not in crs:
            crs.append("creature")                    # the creature appears where the dog was
        spots = _spots(len(who_all), y)
        spot = dict(zip(who_all, spots))
        if "creature" in crs and "creature" not in spot:
            spot["creature"] = spot["dog"]
        who = [w for w in who_all if w not in core.CREATURES]
        ghost = None
        if crs and (not who or who_all[0] in core.CREATURES):
            ghost = "cam%d" % len(beats)              # an invisible stand-in the camera can follow
            spot[ghost] = spot[crs[0]]
            who = [ghost] + who
            cast[ghost] = "red"
        for w in who:
            cast.setdefault(w, core.ROLES.get(w.replace("_", " "), "red"))
        spots = [spot[w] for w in who]
        wide = ln["action"] in ("fall", "lie", "flip", "transform", "growl") or bool(crs)
        # wide shots: everyone squarely faces the lens, so the far-back camera stays on the street (not in a yard)
        place = {w: [x, yy, 0.0 if wide else yaw] for w, (x, yy, yaw) in zip(who, spots)}
        n_words = len(text.split())
        mid = "w%d" % max(0, min(n_words - 1, n_words // 2))
        main, other = who[0], (who[1] if len(who) > 1 else None)
        do = [{"who": main, "do": "face", "face": ln["face"], "at": 0}]
        act = ln["action"]
        turk = []
        tall = None                                   # stand-in raised to the creature's head height
        if ghost:
            do.append({"who": ghost, "do": "hide", "at": 0})
            act = act if act in ("transform", "growl") else "stand"
        if "creature" in crs:
            tall = "tall%d" % len(beats)
            cast[tall] = "red"
            place[tall] = [spot["creature"][0], spot["creature"][1], 0.0]
            do += [{"who": tall, "do": "hide", "at": 0}, {"who": tall, "do": "lift", "h": 5.2, "at": 0}]
        for w in crs:
            style, sc = core.CREATURES[w]
            cx, cy, _ = spot[w]
            turk.append({"id": f"{w}{len(beats)}", "style": style, "at": [cx, cy, 0.0], "scale": sc})
        if act == "transform" and "dog" in crs:
            cue = _cue(text, "transform", mid)
            for tk in turk:
                if tk["style"] == "dog":
                    tk["hide"] = cue
                else:
                    tk.update(show=cue, scale_keys=[[cue, 0.3], [cue + "+0.9", 1.0]])
            anchor = ghost or main
            do += [{"who": anchor, "do": "sfx", "name": "transform", "gain": 0.9, "at": cue},
                   {"who": anchor, "do": "sfx", "name": "growl", "gain": 0.8, "at": cue + "+0.9"}]
            if ghost:
                do.append({"who": ghost, "do": "vanish", "at": cue})          # a burst of sparkles at the dog
        elif "creature" in crs:
            do.append({"who": ghost or main, "do": "sfx", "name": "growl" if act == "growl" else "stomp",
                       "gain": 0.8 if act == "growl" else 0.6, "at": _cue(text, "growl", "w0+0.3")})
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
        if tall and act == "transform":
            shots = [{"at": 0, "on": ghost or main, "size": "wide", "height": "chest", "az": 0},
                     {"at": _cue(text, "transform", mid) + "+0.5", "on": tall, "size": "wide", "height": "chest", "az": 0}]
            if who_all and who_all[-1] not in core.CREATURES and n_words >= 9:
                shots.append({"at": "w%d" % max(0, n_words - 3), "on": who_all[-1], "size": "medium", "height": "chest", "az": 0})
        elif tall:
            shots = [{"at": 0, "on": tall, "size": "wide", "height": "chest", "az": 0}]
            people = [w for w in who if w != ghost]
            if people and n_words >= 6:
                shots.append({"at": mid, "on": people[0], "size": "medium", "height": "chest", "az": 0})
        b = {"text": text, "set": set_name, "place": place, "do": do, "shots": shots}
        if turk:
            b["turkeys"] = turk
        if look:
            b["look"] = look
        if set_name in ("bedroom", "dining_room", "doctor_office") or (look and "night" in str(look)):
            b["life"] = [0, 0]
        else:
            b["life"] = [2, 1]          # a few people in the background, spread out
        beats.append(b)
    return {"cast": cast, "voice_speedup": 1.0, "beats": beats}


def make_voice(lines, out_mp3, log=print):
    """Kokoro Adam, sped up and pitched up together (VOICE_PITCH), the SAME voice for the whole video.
    Read sentence by sentence (each one ends naturally, like someone telling a story) with real pauses between
    sentences and longer ones between lines; a line's mood only changes the pacing (see core.MOODS).
    `lines`: list of {"text", "mood"} (or plain text)."""
    import numpy as np
    from kokoro_onnx import Kokoro
    if isinstance(lines, str):
        lines = [{"text": lines, "mood": "normal"}]
    k = Kokoro(str(core.ROOT / ".bin" / "voices" / "kokoro.onnx"), str(core.ROOT / ".bin" / "voices" / "voices.bin"))
    P = core.VOICE_PITCH
    chunks, rate = [], 24000
    for ln in (l for l in lines if l.get("text", "").strip()):
        m = core.MOODS.get(ln.get("mood") or "normal", core.MOODS["normal"])
        said = re.sub(r"\b(Mr|Mrs|Ms|Dr|St)\.\s", lambda m: {"Mr": "Mister ", "Mrs": "Missus ", "Ms": "Miz ",
                                                              "Dr": "Doctor ", "St": "Saint "}[m.group(1)], ln["text"].strip())
        sents = [x for x in re.split(r'(?<=[.!?…])["\u201d]?\s+(?=["\u201c]?[A-Z0-9])', said) if x.strip()]
        for j, sent in enumerate(sents):
            samples, rate = k.create(sent.strip(), voice="am_adam", lang="en-us", speed=m["tempo"])
            chunks.append(np.asarray(samples, dtype=np.float32))
            gap = m["gap"] if j < len(sents) - 1 else m["pause"]
            if sent.rstrip().endswith(("...", "…")):
                gap += 0.25
            chunks.append(np.zeros(int(rate * gap / P), dtype=np.float32))   # pauses shrink with the speed-up
    audio = np.concatenate(chunks) if chunks else np.zeros(rate, dtype=np.float32)
    wav = Path(str(out_mp3) + ".wav").resolve()
    with wave.open(str(wav), "wb") as o:
        o.setparams((1, 2, rate, 0, "NONE", ""))
        o.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run([str(core.FFMPEG), "-loglevel", "error", "-y", "-i", str(wav), "-af",
                    f"asetrate={int(rate * P)},aresample=44100", "-b:a", "192k", str(out_mp3)], check=True)
    os.remove(wav)


def voice_lines(story: dict) -> list:
    return [{"text": ln["text"], "mood": ln.get("mood", "normal")} for ln in story.get("lines", []) if ln["text"].strip()]


def _kit(args: list, log, logfile, only=None):
    env = dict(os.environ, PATH=f"{core.ROOT / '.bin'}:{os.environ.get('PATH', '')}")
    if only:
        env["ONLY_SEGS"] = ",".join(str(i) for i in only)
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
    only = None
    drawn_q = (cd / "drawn_quality.txt").read_text().strip() if (cd / "drawn_quality.txt").exists() else ""
    if same_words and old and drawn_q == quality and (cd / "segs").exists() and old.get("cast") == plan.get("cast") \
            and len(old.get("beats", [])) == len(plan["beats"]):
        changed = [i for i, (a, b) in enumerate(zip(old["beats"], plan["beats"])) if a != b]
        only = changed                                        # same words, same quality: redraw only changed scenes
    elif same_words:
        shutil.rmtree(cd / "segs", ignore_errors=True)        # cast or quality changed: redraw every scene
    (cd / "moods.json").write_text(moods)
    core.write_json(cd / "plan.json", plan)
    core.write_json(cd / "meta.json", {"title": story.get("title", ""), "keywords": []})
    if not same_words:
        _kit(["voice", name, "--target", "400"], log, logfile)
    log("Checking the scenes...")
    out = _kit(["check", name], log, logfile)
    problems = [ln.strip("- ").strip() for ln in out.splitlines() if ln.startswith("    - ")]
    core.set_status(d, problems=problems[:20])
    if only == []:
        log("Nothing changed on screen: reusing every scene.")
        only = None if not (cd / "out.mp4").exists() else []
    if only:
        log(f"Redrawing only the {len(only)} changed scene{'s' if len(only) > 1 else ''}...")
    elif only is None:
        log("Drawing the preview..." if quality == "preview" else "Drawing the full video...")
    if only != []:
        (cd / "drawn_quality.txt").unlink(missing_ok=True)
        _kit(["preview" if quality == "preview" else "final", name], log, logfile, only=only)
        (cd / "drawn_quality.txt").write_text(quality)
    dst = d / ("preview.mp4" if quality == "preview" else "video.mp4")
    shutil.copy(cd / "out.mp4", dst)
    return dst
