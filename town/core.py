"""Shared pieces: where things live, the story template, and the storyboard choices
(places, actions, faces, characters) the tab offers as dropdowns."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / ".bin" / "town_kit"
KIT_PY = KIT / ".venv" / "bin" / "python"
FFMPEG = ROOT / ".bin" / "ffmpeg"
JOBS = ROOT / "output" / "town" / "jobs"
APP_PY = ROOT / "venv" / "bin" / "python"

# ---------------------------------------------------------------- the template
# The shape the viral ones follow. Each section lists how many lines it wants and a hint
# shown next to its boxes. "joke": True marks the spots meant for your own jokes / trends.
SECTIONS = [
    dict(id="hook", name="The rule", lines=1, hint='Start with "In this town, ..." Say the rule in one punchy sentence.'),
    dict(id="world", name="How the town lives with it", lines=3, joke=True,
         hint="Quick examples of everyday life with the rule. Best spot for jokes and trends."),
    dict(id="me", name="But me...", lines=2, hint='"But me? ..." What makes the narrator different, or their secret.'),
    dict(id="problem", name="The problem", lines=3, joke=True, hint="What it costs them: a rule, a secret, someone who can't find out."),
    dict(id="night", name="The night it goes wrong", lines=4, hint="Something happens. Tension builds, line by line."),
    dict(id="twist", name="The twist", lines=2, hint="The last line people repeat in the comments. A shock, a reveal, or a cliffhanger."),
]

# ---------------------------------------------------------------- storyboard choices
# id -> (label, kit set, look override or None, actors' y on that set)
_NIGHT_ROOM = {"base": "hall_night", "exposure": -0.4, "ambient": {"strength": 0.6}}
PLACES = {
    "street": ("Town street", "sunny_village", None, 0.5),
    "street_night": ("Town street at night", "sunny_village", {"base": "night", "exposure": -0.5}, 0.5),
    "street_snow": ("Snowy street at night", "snow_village", None, 0.5),
    "home": ("Outside our house", "driveway", None, 1.0),
    "bedroom": ("Bedroom", "bedroom", None, 0.5),
    "bedroom_night": ("Bedroom at night", "bedroom", _NIGHT_ROOM, 0.5),
    "kitchen": ("Kitchen / dinner table", "dining_room", None, 3.5),
    "kitchen_night": ("Kitchen at night", "dining_room", _NIGHT_ROOM, 3.5),
    "school_front": ("Outside school", "school_front", None, 0.5),
    "hallway": ("School hallway", "school_hall", None, 0.5),
    "hallway_night": ("Dark hallway / building at night", "school_hall_night",
                      {"exposure": -0.8, "contrast": 0.16, "ambient": {"strength": 0.55}}, 0.5),
    "cafeteria": ("Cafeteria", "cafeteria", None, 0.5),
    "park": ("Park", "park", None, 0.5),
    "playground_night": ("Playground at night", "playground", None, 0.5),
    "doctor": ("Doctor's office", "doctor_office", None, 1.0),
    "square": ("Town square", "maze_gate", None, 2.0),
    "square_night": ("Town square at night", "maze_gate", {"base": "night", "exposure": -0.55}, 2.0),
    "void": ("Plain Roblox world (explainers)", "baseplate", None, 0.5),
}

# what the first person in the line does
ACTIONS = {
    "stand": "Just stand there",
    "walk_in": "Walk in",
    "run_in": "Run in",
    "point": "Point at the next person",
    "wave": "Wave",
    "shock": "Jump in shock",
    "fall": "Fall over",
    "nod": "Nod",
    "jump": "Jump",
    "phone": "Talk on the phone",
    "hug": "Hug the next person",
    "lie": "Lie down / sleep",
}

FACES = ["neutral", "happy", "joy", "grin", "smug", "sus", "worried", "sad", "teary", "cry", "shock", "scream",
         "terror", "angry", "furious", "evil", "love", "dizzy", "sleep", "blushing"]

# role -> default character (assets/avatars_classic/<name>); the tab lets you change both
ROLES = {"me": "red", "mom": "mom", "dad": "dad", "best friend": "mia", "friend": "jax", "little sister": "lily",
         "brother": "theo", "teacher": "teacher", "principal": "principal", "mayor": "mayor", "doctor": "doctor",
         "grandma": "grandma", "neighbor": "fogg", "kid": "kai", "stranger": "gary"}
AVATARS = ["red", "greenhat", "mia", "jax", "nora", "theo", "zoe", "ben", "kai", "lily", "remy", "tess", "skye", "rosa",
           "milo", "ivy", "dex", "mom", "dad", "dad_rain", "teacher", "principal", "lunchlady", "mayor", "grandma",
           "doctor", "doctor_suit", "fogg", "gary", "pizza_guy"]

VOICE_PITCH = 1.1     # Adam pitched up like the trend; talking speed stays normal (voice B)


def choices() -> dict:
    return {"sections": SECTIONS, "places": {k: v[0] for k, v in PLACES.items()}, "actions": ACTIONS,
            "faces": FACES, "roles": ROLES, "avatars": AVATARS}


# ---------------------------------------------------------------- jobs on disk
_ID_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")


def job_dir(job_id: str) -> Path | None:
    if not _ID_RE.match(job_id or ""):
        return None
    d = JOBS / job_id
    return d if d.is_dir() else None


def new_job() -> tuple[str, Path]:
    jid = time.strftime("%Y%m%d-%H%M%S")
    d = JOBS / jid
    d.mkdir(parents=True, exist_ok=False)
    return jid, d


def read_json(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(p: Path, data):
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def set_status(d: Path, **changes):
    st = read_json(d / "status.json", {}) or {}
    st.update(changes, updated=time.time())
    write_json(d / "status.json", st)
    return st


def script_text(story: dict) -> str:
    return re.sub(r"\s+", " ", " ".join(ln["text"].strip() for ln in story.get("lines", []) if ln.get("text", "").strip())).strip()
