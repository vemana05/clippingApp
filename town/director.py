"""The director: Claude stages every line of the story with the kit's full toolbox (sets, blocking, actions, props,
creatures, lighting, and a real shot list), then fixes what the kit's checker reports, then looks at preview frames
and fixes scenes whose picture doesn't match the line.

Runs the Claude Code on this Mac (the user's Claude plan). Guide for the director: town/DIRECTOR.md.
    direct(story)                    -> plan dict (one beat per story line)
    fix(plan, story, problems)       -> plan with the beats that had problems re-staged
    review(plan, story, clip_dir)    -> (plan, changed beat indexes) after looking at the preview frames
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import re
import shutil
import subprocess
from pathlib import Path

from town import core

GUIDE = (Path(__file__).parent / "DIRECTOR.md").read_text(encoding="utf-8")
MODEL = "opus"

SYSTEM = ("You are the director of blocky Roblox-style animated story videos rendered by a Blender kit. You answer "
          "ONLY with the JSON asked for. Follow this guide exactly:\n\n" + GUIDE)


def _claude(prompt: str, schema: dict, read_dir: str | None = None, timeout=1500) -> dict:
    exe = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    cmd = [exe, "-p", "--output-format", "json", "--json-schema", json.dumps(schema), "--model", MODEL,
           "--no-session-persistence", "--strict-mcp-config", "--setting-sources", "", "--system-prompt", SYSTEM]
    if read_dir:
        cmd += ["--tools", "Read", "--allowedTools", "Read", "--add-dir", read_dir]
    else:
        cmd += ["--tools", ""]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout, cwd=str(core.JOBS))
    try:
        d = json.loads(r.stdout)
    except Exception:
        raise RuntimeError(f"The director didn't answer ({(r.stderr or r.stdout or '').strip()[:300]})")
    if d.get("is_error") or not isinstance(d.get("structured_output"), dict):
        raise RuntimeError(f"The director couldn't do it: {str(d.get('result'))[:300]}")
    return d["structured_output"]


def _lines(story: dict) -> list:
    return [ln for ln in story.get("lines", []) if ln.get("text", "").strip()]


def _story_text(lines: list) -> str:
    out = []
    for i, ln in enumerate(lines):
        extra = ""
        if ln.get("action") not in (None, "stand"):
            extra = f"   (writer's hint: {', '.join(ln.get('who', []))} / {ln['action']} / {ln.get('place')})"
        out.append(f"{i}: {ln['text'].strip()}{extra}")
    return "\n".join(out)


BEAT_SCHEMA = {"type": "object", "properties": {"beats": {"type": "array", "items": {"type": "object"}}},
               "required": ["beats"]}


def bible(story: dict, log=print) -> dict:
    lines = _lines(story)
    log("The director is planning the scenes...")
    schema = {"type": "object", "properties": {
        "cast": {"type": "object", "additionalProperties": {"type": "string"}},
        "world": {"type": "string"},
        "scenes": {"type": "array", "items": {"type": "object", "properties": {
            "first": {"type": "integer"}, "last": {"type": "integer"}, "set": {"type": "string"},
            "look": {}, "who": {"type": "array", "items": {"type": "string"}},
            "plan": {"type": "string"}}, "required": ["first", "last", "set", "plan"]}}},
        "required": ["cast", "world", "scenes"]}
    prompt = (f"STORY TITLE: {story.get('title', '')}\nTHE STORY, one numbered line each:\n{_story_text(lines)}\n\n"
              "Make the production plan before staging:\n"
              "- cast: role id -> avatar for every PERSON who appears (lowercase ids like leo, jay, mom, mr_pell, mayor; "
              "the narrator is the kid in the red beanie: avatar \"red\"). Creatures (dog, monster) are NOT cast.\n"
              "- world: 3-6 sentences fixing continuity: which sets are Leo's house/bedroom/street/school etc., "
              "where people usually stand, the look of day vs night, recurring props.\n"
              "- scenes: split the lines into scenes (consecutive lines in one place and time; first/last are line "
              "numbers, covering every line exactly once, in order). For each: set, look, who is there, and plan = "
              "a short director's note: blocking, what each line SHOWS (props/actions/creatures), and the camera "
              "ideas. Joke lines about the town each get their own quick vignette (often their own scene) that "
              "literally shows the joke.")
    b = _claude(prompt, schema)
    n = len(lines)
    cover = sorted(i for s in b["scenes"] for i in range(int(s["first"]), int(s["last"]) + 1))
    if cover != list(range(n)):
        raise RuntimeError("The director's scene list didn't cover every line once")
    return b


def _stage_scene(story, lines, bib, k, prev_beat) -> list:
    sc = bib["scenes"][k]
    idx = list(range(int(sc["first"]), int(sc["last"]) + 1))
    todo = "\n".join(f'{i}: "{lines[i]["text"].strip()}"   (words: {len(lines[i]["text"].split())})' for i in idx)
    prompt = (f"STORY (for context):\n{_story_text(lines)}\n\nCAST: {json.dumps(bib['cast'])}\n"
              f"WORLD: {bib['world']}\n\nTHIS SCENE: {json.dumps(sc)}\n"
              + (f"\nTHE BEAT JUST BEFORE THIS SCENE (for continuity): {json.dumps(prev_beat)}\n" if prev_beat else "")
              + f"\nStage these lines, one beat each, in order (text exactly as given):\n{todo}\n\n"
              "Return {\"beats\": [...]} with one beat per line. Make every line's picture literally show the line, "
              "with 2-3 varied shots per line, cut on the words. Use only cast roles from CAST (plus hidden camera "
              "stand-ins if you need them, added to place and to a \"cast_extra\" object on the beat: role -> \"red\").")
    out = _claude(prompt, BEAT_SCHEMA)["beats"]
    if len(out) != len(idx):
        raise RuntimeError(f"scene {k}: {len(out)} beats for {len(idx)} lines")
    for i, b in zip(idx, out):
        b["text"] = lines[i]["text"].strip()
    return out


def _cast_from(bib: dict, beats: list) -> dict:
    cast = {k.lower(): v for k, v in bib["cast"].items()}
    for b in beats:
        for r, a in (b.pop("cast_extra", None) or {}).items():
            cast.setdefault(r.lower(), a if a in core.AVATARS else "red")
        for r in b.get("place", {}):
            cast.setdefault(r, "red")
    return {k: (v if v in core.AVATARS or v in ("santa", "mrsclaus", "pip", "holly", "greenhat") else "red")
            for k, v in cast.items()}


def direct(story: dict, log=print) -> dict:
    lines = _lines(story)
    bib = bible(story, log)
    log(f"The director is staging {len(lines)} lines in {len(bib['scenes'])} scenes...")
    beats: list = [None] * len(lines)
    # stage scenes in parallel (continuity: each scene sees the director's plan + world notes)
    with cf.ThreadPoolExecutor(4) as ex:
        futs = {ex.submit(_stage_scene, story, lines, bib, k, None): k for k in range(len(bib["scenes"]))}
        for f in cf.as_completed(futs):
            k = futs[f]
            sc = bib["scenes"][k]
            for j, b in enumerate(f.result()):
                beats[int(sc["first"]) + j] = b
    plan = {"cast": _cast_from(bib, beats), "voice_speedup": 1.0, "beats": beats,
            "_bible": bib}
    return plan


def fix(plan: dict, story: dict, problems: dict, log=print, shots: Path | None = None) -> dict:
    """problems: {beat index: [problem text, ...]} from the kit's check (or a crash). Re-stages just those beats."""
    if not problems:
        return plan
    lines = _lines(story)
    bib = plan.get("_bible", {})
    idx = sorted(problems)
    log(f"The director is fixing {len(idx)} scene{'s' if len(idx) > 1 else ''} the checker flagged...")
    chunks = [idx[i:i + 6] for i in range(0, len(idx), 6)]

    def one(ch):
        def pic(i):
            f = shots / f"beat_{i:03d}.jpg" if shots else None
            return f"\nSTILLS OF HOW IT RENDERED (read this image): {f}" if f and f.exists() else ""
        todo = "\n\n".join(f"BEAT {i}: {json.dumps(plan['beats'][i])}\nPROBLEMS: {problems[i]}{pic(i)}" for i in ch)
        prompt = (f"CAST: {json.dumps(plan['cast'])}\nWORLD: {bib.get('world', '')}\n\n"
                  f"The kit's checker found problems in these beats. Fix every problem while keeping what each beat "
                  f"shows (same text, same story moment). Return {{\"beats\": [...]}} with the fixed beats in this "
                  f"order: {ch}. If stills are given, look at them: a blank, dark or one-colour frame means the camera is inside "
                  f"a wall, a body or a prop, or aimed at nothing: change that shot's subject, size, height or az (not "
                  f"just a tiny tweak), keep the camera on the open side of the set, and avoid 'xclose'.\n\n{todo}")
        out = _claude(prompt, BEAT_SCHEMA, read_dir=str(shots) if shots else None)["beats"]
        if len(out) != len(ch):
            raise RuntimeError("the director's fix returned the wrong number of beats")
        return ch, out

    with cf.ThreadPoolExecutor(4) as ex:
        for ch, out in ex.map(one, chunks):
            for i, b in zip(ch, out):
                b["text"] = plan["beats"][i]["text"]
                plan["beats"][i] = b
    plan["cast"] = _cast_from({"cast": plan["cast"]}, plan["beats"])
    return plan


def stills(clip_dir: Path, beat_times: list) -> Path:
    """3 stills (start, middle, end) of every beat of out.mp4 -> <clip>/review/beat_NNN.jpg"""
    shots = clip_dir / "review"
    shutil.rmtree(shots, ignore_errors=True)
    shots.mkdir()
    import concurrent.futures as _cf

    def one(i, t0, t1):
        d = max(0.3, t1 - t0)
        parts = []
        for k, f in enumerate((0.15, 0.5, 0.85)):
            pth = shots / f"_{i:03d}_{k}.jpg"
            subprocess.run([str(core.FFMPEG), "-loglevel", "error", "-y", "-ss", f"{t0 + d * f:.2f}", "-i",
                            str(clip_dir / "out.mp4"), "-frames:v", "1", "-vf", "scale=200:-1", str(pth)], check=False)
            parts.append(pth)
        args = [str(core.FFMPEG), "-loglevel", "error", "-y"]
        for pth in parts:
            args += ["-i", str(pth)]
        subprocess.run(args + ["-filter_complex", "hstack=3", str(shots / f"beat_{i:03d}.jpg")], check=False)
        for pth in parts:
            pth.unlink(missing_ok=True)

    with _cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda a: one(*a), [(i, t0, t1) for i, (t0, t1) in enumerate(beat_times)]))
    return shots


def review(story: dict, shots: Path, n: int, log=print) -> dict:
    """The director looks at the stills of every beat. Returns {beat: [what's wrong]}."""
    lines = _lines(story)
    log("The director is watching the preview...")
    schema = {"type": "object", "properties": {"fix": {"type": "array", "items": {"type": "object", "properties": {
        "beat": {"type": "integer"}, "why": {"type": "string"}}, "required": ["beat", "why"]}}},
        "required": ["fix"]}
    groups = [list(range(i, min(i + 12, n))) for i in range(0, n, 12)]

    def look(g):
        listing = "\n".join(f"beat {i}: {shots / f'beat_{i:03d}.jpg'}  line: \"{lines[i]['text'].strip()}\"" for i in g)
        prompt = (f"Here are 3 stills (start, middle, end) from each beat of the rendered preview (the white word in "
                  f"the middle is the caption). Read EVERY image file listed with the Read tool, then judge each "
                  f"beat against its line.\n{listing}\n\n"
                  "List the beats that need re-staging: the picture doesn't show what the line says, the wrong place "
                  "or time of day (a night scene shown in daylight), nobody or the wrong person in focus, a face not "
                  "visible, someone tiny or cut off, the camera inside a wall/body or showing mostly floor/sky/blank, "
                  "or boring (the same framing as the beat before). Say concretely what's wrong and what it should "
                  "show. Only list real problems.")
        return _claude(prompt, schema, read_dir=str(shots))["fix"]

    found = {}
    with cf.ThreadPoolExecutor(3) as ex:
        for res in ex.map(look, groups):
            for f in res:
                if 0 <= int(f["beat"]) < n:
                    found.setdefault(int(f["beat"]), []).append(f"LOOKS WRONG ON SCREEN: {f['why']}")
    return found
