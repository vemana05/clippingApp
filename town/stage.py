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
        err = RuntimeError(f"The video kit stopped ({args[0]}):\n{tail}")
        err.output = p.stdout
        raise err
    return p.stdout


_VERBS = None
_NEEDS = {"walk": ("to",), "run": ("to",), "scurry": ("to",), "carry": ("to",), "pose": ("pose",), "hold": ("item",),
          "sit": ("on",), "give": ("to", "item"), "hug": ("to",), "high_five": ("to",), "eat": ("item",),
          "ride": ("to",), "sfx": ("name",), "lie": (("x", "on"),), "face": ("face",)}
_POSES = {"arms_crossed", "both_arms_up", "carry", "cover", "facepalm", "flex_l", "flex_r", "hands_on_face",
          "hands_on_head", "headscrub", "hips", "hold_forward", "neutral", "point", "rest", "scrub", "shrug", "ta-da",
          "tada", "think", "wave"}
_CREATURE_STYLES = {"turkey", "pigeon", "beetle", "ladybug", "firefly", "cootie", "queen", "dog", "gatekeeper", "shadow"}
_PROPS = {"bike", "bleachers", "camera", "cereal_bowl", "console", "controller", "cookie", "cookie_jar", "door_leaf",
          "exam_bed", "fallen_slab", "finish_ribbon", "homework", "homework_desk", "jungle_gym", "knife", "lamp",
          "lamp_broken", "mailbag", "map_paper", "map_pile", "map_stack", "marker", "maze_door", "maze_slab",
          "medical_cabinet", "microphone", "mud", "mug", "nest", "night_light", "oven_mitt", "phone", "pizza_box",
          "pizza_box_open", "pizza_slice", "plate_stack", "plates_broken", "pool_noodle", "puddle", "remote",
          "remote_floor", "rocking_chair", "sandbox", "shelf_photo", "skateboard", "slide", "soccer_ball", "soda",
          "stairs", "statue_broken", "swing_set", "ticket", "toothbrush", "tray", "wedding_arch"}


def _known_verbs() -> set:
    global _VERBS
    if _VERBS is None:
        src = (core.KIT / "bounce" / "tools" / "plan_story.py").read_text(encoding="utf-8")
        v = set(re.findall(r'verb == "(\w+)"', src))
        for grp in re.findall(r"verb in \(([^)]*)\)", src):
            v |= set(re.findall(r'"(\w+)"', grp))
        _VERBS = v
    return _VERBS


def _validate(plan: dict) -> dict:
    """Catches what would crash the kit (unknown people or moves) before it runs. {beat: [problem]}"""
    out = {}
    verbs = _known_verbs()
    for i, b in enumerate(plan["beats"]):
        p = []
        place = b.get("place") or {}
        if not place:
            p.append("the beat has no 'place' (nobody on stage): put at least one person (or a hidden stand-in)")
        for r in place:
            if r not in plan["cast"]:
                p.append(f"'{r}' is in place but not in the cast {sorted(plan['cast'])}")
        for d in b.get("do", []):
            if d.get("who") and d["who"] not in place:
                p.append(f"do: '{d['who']}' is not in this beat's place")
            v = d.get("do")
            if v not in verbs:
                p.append(f"unknown verb {v!r}")
            for need in _NEEDS.get(v, ()):
                if isinstance(need, tuple):
                    if not any(k in d for k in need):
                        p.append(f"'{v}' needs one of {list(need)}: {d}")
                elif need not in d:
                    p.append(f"'{v}' needs \"{need}\": {d}")
            if v == "pose" and d.get("pose") not in _POSES:
                p.append(f"pose {d.get('pose')!r} doesn't exist; use one of {sorted(_POSES)}")
            if v in ("wave", "point") and d.get("side") not in (None, "l", "r"):
                p.append(f"'side' must be \"l\" or \"r\": {d}")
            if v == "loop" and d.get("kind") not in ("scrub", "headscrub", "swat", "draw", "tantrum"):
                p.append(f"loop kind {d.get('kind')!r} doesn't exist")
            if d.get("who") and d["who"] not in place and d["who"] not in plan["cast"]:
                pass
        for tk in b.get("turkeys", []):
            if str(tk.get("style", "turkey")).partition(":")[0] not in _CREATURE_STYLES:
                p.append(f"creature style {tk.get('style')!r} doesn't exist; use one of {sorted(_CREATURE_STYLES)}")
        for pr in b.get("props", []):
            if pr.get("prop") and pr["prop"] not in _PROPS:
                p.append(f"prop {pr['prop']!r} doesn't exist (use a box prop instead)")
            if not pr.get("prop") and not ("pos" in pr and "size" in pr):
                p.append(f"a box prop needs pos and size: {pr}")
        for sh in b.get("shots", []):
            on = sh.get("on")
            for o in (on if isinstance(on, list) else [on]):
                if isinstance(o, str) and not o.startswith("prop:") and o not in place:
                    p.append(f"shot on '{o}', who is not in this beat's place")
        if p:
            out[i] = p
    return out


def _check(name: str, log, logfile):
    """Runs the kit's checker. Returns (problems {beat: [...]}, beat times [(t0, t1)])."""
    try:
        out = _kit(["check", name], log, logfile)
    except RuntimeError as e:
        full = getattr(e, "output", str(e))
        done = re.findall(r"^beat\s+(\d+)\s", full, re.M)             # the crash is in the beat after the last one printed
        m = re.findall(r"in beat (\d+)", full)
        bi = int(m[-1]) if m else (int(done[-1]) + 1 if done else 0)
        return {bi: [f"the kit crashed on this beat: {full.strip()[-400:]}"]}, []
    probs, times, cur = {}, [], None
    for ln in out.splitlines():
        m = re.match(r"beat\s+(\d+)\s+\S+\s+([\d.]+)-\s*([\d.]+)", ln)
        if m:
            cur = int(m.group(1))
            while len(times) < cur:
                times.append(times[-1] if times else (0.0, 0.0))
            times[cur:cur + 1] = [(float(m.group(2)), float(m.group(3)))]
            continue
        if ln.startswith("    - ") and cur is not None:
            t = ln[6:].strip()
            if re.search(r"(mcam|cam\d*|_spot)\w* overlaps", t):          # hidden camera stand-ins: harmless
                continue
            m2 = re.search(r"is ([\d.]+)s long", t)
            if m2 and float(m2.group(1)) <= 3.4:                         # a hair over 3 s is fine
                continue
            probs.setdefault(cur, []).append(t)
    return probs, times


def _directed(job_id: str, story: dict, log):
    """The director's plan for these exact lines (made once, then kept and improved)."""
    from town import director
    d = core.job_dir(job_id)
    key = json.dumps([ln["text"].strip() for ln in story["lines"] if ln["text"].strip()])
    saved = core.read_json(d / "directed.json", {}) or {}
    if saved.get("key") == key and saved.get("plan"):
        return saved
    saved = {"key": key, "plan": director.direct(story, log), "checked": False, "reviewed": False}
    core.write_json(d / "directed.json", saved)
    return saved


def _kit_plan(plan: dict) -> dict:
    return {k: v for k, v in plan.items() if not k.startswith("_")}


def _qc(mp4: Path, times: list) -> dict:
    """Blank / blocked frames (camera inside a wall or body, aimed at nothing): {beat: [problem]}"""
    import numpy as np
    W, H, FPS = 72, 128, 4
    raw = subprocess.run([str(core.FFMPEG), "-loglevel", "error", "-i", str(mp4), "-vf",
                          f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    if not raw:
        return {}
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(float)
    rows = [r for r in range(0, H, 8) if not 48 <= r < 80]          # skip the caption band
    bad = []
    for k, x in enumerate(f):                                      # share of 8x8 blocks with no detail at all
        flat = np.mean([x[r:r + 8, c:c + 8].std() < 4 for r in rows for c in range(0, W, 8)])
        if flat > 0.8:
            bad.append(k / FPS)
    out = {}
    for i, (t0, t1) in enumerate(times):
        hits = [t - t0 for t in bad if t0 <= t < t1]
        if len(hits) >= 2:
            out[i] = [f"BLANK FRAMES at {hits[0]:.1f}-{hits[-1] + 0.25:.1f} s into this line: the camera is inside a "
                      f"wall/body/prop or aimed at nothing (the frame is almost one flat colour). Re-stage that shot."]
    return out


def _fix_until_valid(plan, story, director, log, shots=None):
    for _ in range(3):
        bad = _validate(plan)
        if not bad:
            return plan, set()
        plan = director.fix(plan, story, bad, log, shots)
    return plan, set(_validate(plan))


def _polish(d, story, saved, plan, cd, name, log, logfile, rounds=2):
    """Look -> fix -> redraw only what changed, until the preview is clean (or rounds run out)."""
    from town import director
    for rnd in range(rounds):
        probs, times = _check(name, log, logfile)
        if not times:
            break
        qc = _qc(cd / "out.mp4", times)
        shots = director.stills(cd, times)
        seen = director.review(story, shots, len(times), log)
        allp = {}
        for src in (probs, qc, seen):
            for k, v in src.items():
                allp.setdefault(k, []).extend(v)
        log(f"Polish round {rnd + 1}: {len(qc)} scenes with blank frames, {len(seen)} the director wants to "
            f"re-stage, {len(probs)} with checker notes")
        core.write_json(d / f"polish_{rnd + 1}.json", {str(k): v for k, v in sorted(allp.items())})
        serious = {k: v for k, v in allp.items() if k in qc or k in seen or any(
            re.search(r"BACK|BLOCK|INSIDE|EDGE|TINY|PROP|crashed", x) for x in v)}
        if not serious:
            break
        before = json.dumps(plan["beats"])
        old_beats = [json.dumps(b, sort_keys=True) for b in plan["beats"]]
        plan = director.fix(plan, story, serious, log, shots)
        plan, still_bad = _fix_until_valid(plan, story, director, log, shots)
        for i in still_bad:                                   # give up on a broken fix: keep the old beat
            plan["beats"][i] = json.loads(old_beats[i])
        saved["plan"] = plan
        core.write_json(d / "directed.json", saved)
        core.write_json(cd / "plan.json", _kit_plan(plan))
        changed = [i for i, b in enumerate(plan["beats"]) if json.dumps(b, sort_keys=True) != old_beats[i]]
        if not changed or json.dumps(plan["beats"]) == before:
            break
        p2, _t = _check(name, log, logfile)
        crash = {k: v for k, v in p2.items() if any("crashed" in x for x in v)}
        for i in crash:                                       # a fix that crashes the kit: keep the old beat
            plan["beats"][i] = json.loads(old_beats[i])
        if crash:
            core.write_json(cd / "plan.json", _kit_plan(plan))
            changed = [i for i in changed if i not in crash]
        core.set_status(d, problems=[x for v in p2.values() for x in v][:20])
        log(f"Redrawing the {len(changed)} scenes the director fixed...")
        _kit(["preview", name], log, logfile, only=changed)
        shutil.copy(cd / "out.mp4", d / "preview.mp4")
    # last resort for scenes that still show blank frames: the kit's own automatic camera (always safe)
    probs, times = _check(name, log, logfile)
    if times:
        qc = _qc(cd / "out.mp4", times)
        if qc:
            for i in qc:
                plan["beats"][i].pop("shots", None)
            core.write_json(cd / "plan.json", _kit_plan(plan))
            log(f"Using the automatic camera for {len(qc)} stubborn scenes...")
            _kit(["preview", name], log, logfile, only=sorted(qc))
            shutil.copy(cd / "out.mp4", d / "preview.mp4")
    saved.update(plan=plan, reviewed=True)
    core.write_json(d / "directed.json", saved)
    return plan


def build(job_id: str, story: dict, quality: str, log=print):
    """quality "preview" (small, ~3-5 min) or "final" (1080x1920, ~20+ min). Returns the mp4 path."""
    d = core.job_dir(job_id)
    cd = clip_dir(job_id)
    name = cd.name
    text = core.script_text(story)
    directed = story.get("directed", story.get("writer") == "claude")
    saved = _directed(job_id, story, log) if directed else None
    plan = saved["plan"] if saved else plan_for(story)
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
    core.write_json(cd / "plan.json", _kit_plan(plan))
    core.write_json(cd / "meta.json", {"title": story.get("title", ""), "keywords": []})
    if not same_words:
        _kit(["voice", name, "--target", "400"], log, logfile)
    log("Checking the scenes...")
    if saved and not saved.get("checked"):
        from town import director
        for rnd in range(3):                                   # the director fixes what the checker finds
            probs = _validate(plan)
            if not probs:
                core.write_json(cd / "plan.json", _kit_plan(plan))
                probs, _times = _check(name, log, logfile)
            log(f"Checker round {rnd + 1}: {sum(len(v) for v in probs.values())} problem(s) in {len(probs)} scene(s)")
            if not probs or rnd == 2:
                break
            plan = director.fix(plan, story, probs, log)
            saved["plan"] = plan
            core.write_json(d / "directed.json", saved)
        saved["checked"] = True
        core.write_json(d / "directed.json", saved)
        core.write_json(cd / "plan.json", _kit_plan(plan))
        if same_words and old and len(old.get("beats", [])) == len(plan["beats"]) and only is not None:
            only = [i for i, (a, b) in enumerate(zip(old["beats"], plan["beats"])) if a != b]
    probs, times = _check(name, log, logfile)
    problems = [p for v in probs.values() for p in v]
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
    if saved and quality == "preview" and not saved.get("reviewed"):
        shutil.copy(cd / "out.mp4", d / "preview.mp4")             # a first look while the director polishes
        plan = _polish(d, story, saved, plan, cd, name, log, logfile)
    dst = d / ("preview.mp4" if quality == "preview" else "video.mp4")
    shutil.copy(cd / "out.mp4", dst)
    return dst
