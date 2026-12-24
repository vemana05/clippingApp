"""Second-person horror shorts in the structure of the reference videos.

Every story has the same sixteen jobs, in order (rule, time, protector asleep,
steps closer, the knob, the grab, the hush, the lean-in, the twist, the last
line), and each job always shows its own drawing from library.py, so the
picture always matches what is being said. A "WHAT DO YOU DO?" card ends it.
"""

import json
import math
import re
import subprocess
import textwrap

from . import library as L
from . import tales as T

FPS = 30
W, H = 720, 1280

# The job each line does, in order, and what the writer must say in it.
ROLES = {
    "hook": "Who has one rule. 3 to 8 words. Example: 'Grandpa has one rule.'",
    "rule": "The rule itself, said plainly, starting with 'If'.",
    "first_sign": "The time and the first sign, starting with 'At' and the time, e.g. 'At 12:03, someone taps on the glass.'",
    "asleep": "The protector is asleep in the chair by your bed.",
    "wake": "You shake them. They won't wake up.",
    "step1": "The first sign it is getting closer (a step on the stairs, a tap on the window, or a knock). The door or window stays shut: no knob, nothing opens.",
    "mimic": "It speaks in a familiar voice, quoted, asking you to open up or come out.",
    "step2": "It is closer now: another step, tap or knock, louder. Still shut: no knob, nothing opens.",
    "knob": "The doorknob (or window latch) starts turning by itself. Nothing comes in yet.",
    "grab": "The protector's hand suddenly grabs your arm.",
    "whisper": "The protector whispers a warning, quoted.",
    "hush": "They put a hand over your mouth (use their name, e.g. 'Mom presses her hand over your mouth.').",
    "enters": "The creature comes into the room.",
    "close": "It leans in close to your face.",
    "twist": "The twist: something about the protector or the rule is not what you thought.",
    "last": "The creature's last line, quoted, 2 to 4 words.",
}
ORDER = list(ROLES)
ENTRIES = ("stairs", "window", "door")
TWISTS = {
    "empty_chair": "the protector's chair is empty",
    "protector_turn": "the protector is not who they seem: black eyes and a wide smile",
    "note": "a second note in the protector's handwriting",
    "window_face": "the creature's face is at the window, looking in",
}

# Hand-written stories that render before the writer is used.
STORIES = [
    dict(
        title="Grandpa's One Rule", who="grandpa", creature="hollow", entry="stairs", time="12:03",
        rule="Don't answer him.", note_extra="It isn't me.", twist="empty_chair", twist_note="",
        lines=[
            "Grandpa has one rule.",
            "If you hear me call your name after midnight, don't answer.",
            "At 12:03, someone calls your name from downstairs.",
            "But Grandpa is asleep in the chair by your bed.",
            "You shake him. He won't wake up.",
            "The stairs creak. One step.",
            "“Kiddo, come help me,” says Grandpa's voice, from the hallway.",
            "Another step. Closer.",
            "The doorknob turns. Slowly.",
            "Grandpa's hand grabs your arm.",
            "“That's not me,” he whispers. “Don't make a sound.”",
            "He presses his hand over your mouth.",
            "Something tall leans into the room.",
            "Its neck bends down until its face is next to yours.",
            "Then you see Grandpa's chair is empty. So whose hand is on your mouth?",
            "“Found you.”",
        ],
    ),
    dict(
        title="Don't Look Outside", who="mom", creature="llorona", entry="window", time="1:14",
        rule="Don't look outside.", note_extra="Not even for me.", twist="protector_turn", twist_note="",
        lines=[
            "Mom has one rule at the river house.",
            "If you hear a woman crying outside, don't look out the window.",
            "At 1:14, a woman starts crying under your window.",
            "Mom is asleep in the chair by your bed.",
            "You shake her. She doesn't move.",
            "Something taps on the glass. Once.",
            "“Sweetie, let me in, it's cold,” the crying says, in Mom's voice.",
            "Tap. Tap. It's right on the other side.",
            "The window latch starts turning by itself.",
            "Mom's hand grabs your wrist.",
            "“Close your eyes,” she whispers. “She takes the ones who look.”",
            "She covers your mouth so you won't scream.",
            "The window slides open. Wet hair spills over the sill.",
            "Something cold leans over your bed and drips onto your pillow.",
            "Then Mom's voice calls from outside. “Sweetie, who's in there with you?”",
            "“Look at me.”",
        ],
    ),
    dict(
        title="Never Open the Back Door", who="dad", creature="rougarou", entry="door", time="2:40",
        rule="Never open the back door.", note_extra="Not even for me.", twist="note", twist_note="I'm not home tonight.",
        lines=[
            "Dad has one rule when the moon is full.",
            "If anything knocks after dark, don't open the door. Not even for me.",
            "At 2:40, something knocks on the back door.",
            "Dad is asleep in the chair beside your bed.",
            "You shake him. He just keeps snoring.",
            "Knock. Knock. Something heavy is out there.",
            "“Buddy, let me in. I forgot my keys,” says Dad's voice.",
            "Claws scrape slowly down the door.",
            "The doorknob turns. The lock clicks open.",
            "Dad's hand grabs your arm.",
            "“The rougarou can copy anyone,” he whispers. “Stay still.”",
            "He clamps his hand over your mouth.",
            "Something hunched and furry squeezes through the doorway.",
            "It sniffs your hair. Its breath is hot.",
            "Then you find a note on your pillow. Dad's handwriting.",
            "“Gotcha, buddy.”",
        ],
    ),
    # Adapted from a reader's true story (apartment intruder).
    dict(
        title='The Water Heater Closet', who='mom', creature='hollow', entry='door', time='2:13', rule='Wake me if the cat leaves.', note_extra="Don't call out.", twist='note', twist_note='Drawings of you asleep.', card_a='TELL THE POLICE', card_b='CHECK THE CLOSET', pet='cat', sleeps='bed', close_shot='window_escape',
        lines=[
            'Mom has one rule in the new apartment.',
            'If the cat leaves the bed at night, wake her up.',
            'At 2:13, the cat jumps off the bed and stares across the hall.',
            'Mom is fast asleep right next to you.',
            "You shake her arm. She doesn't wake up.",
            'Across the hall, something knocks inside your empty bedroom.',
            "“Baby, come to your room,” it calls, in Mom's voice.",
            'Then slow footsteps cross the hall, closer.',
            "Mom's doorknob starts turning.",
            "Mom's eyes snap open. She grabs your arm.",
            "“The window. Now,” she whispers. “Don't look back.”",
            'Mom presses her hand over your mouth.',
            'The door opens. A tall man in black steps inside.',
            'As his hand reaches your hair, Mom throws you out the window.',
            'A week later, Mom finds his notebook in the water heater closet. Every note is about you.',
            '“I never left.”',
        ],
    ),
]


def clamp(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def _balanced(text, width):
    """Wrap without leaving one short word alone on the last line."""
    rows = textwrap.wrap(text, width)
    while len(rows) > 1 and len(rows[-1]) < 6 and width > 8:
        width -= 1
        rows = textwrap.wrap(text, width)
    return rows


def rule_parts(story):
    """(condition, command, extra) for the note, taken from the spoken rule line so the two always match."""
    line = story["lines"][1].strip().strip("“”\"")
    head, comma, tail = line.partition(",")
    if comma and head.lower().startswith("if") and tail.strip():
        sentences = re.split(r"(?<=[.!?])\s+", tail.strip())
        command = sentences[0].rstrip(".!") + "."
        extra = " ".join(sentences[1:]) or story.get("note_extra", "")
        return head.strip() + ",", command[0].upper() + command[1:], extra
    return "After dark,", story["rule"], story.get("note_extra", "")


def note_lines(story):
    p = L.PROTECTORS[story["who"]]
    condition, command, extra = rule_parts(story)
    when = _balanced(condition, 24)
    if len(when) > 3:
        when = ["After dark,"]
    rule = _balanced(command.upper(), 15)[:3]
    lines = [p["greeting"]] + when + rule
    red = tuple(range(1 + len(when), 1 + len(when) + len(rule)))
    if extra and len(lines) < 7:
        lines += textwrap.wrap(extra, 24)[:2]
    lines += ["", "- " + p["name"]]
    return lines[:9], red


TWIST_WORDS = [
    ("empty_chair", r"chair is empty|empty chair|chair.{0,20}empty|nobody in the chair"),
    ("note", r"\bnote\b|handwriting|letter"),
    ("window_face", r"window|glass"),
    ("protector_turn", r"eyes|smile|grin|teeth|isn't (grandpa|mom|dad)|not (grandpa|mom|dad)|calls from outside|voice calls"),
]
ENTRY_WORDS = [("stairs", r"stair|downstairs|steps? (up|on)"), ("window", r"window|glass|tap"), ("door", r"door|knock|knob")]


def settle_entry(lines, default="door"):
    """How it comes in (stairs, window, door), from what the approach lines say."""
    path = " ".join(lines[i].lower() for i in (ORDER.index("step1"), ORDER.index("step2"), ORDER.index("knob")))
    return next((k for k, rx in ENTRY_WORDS if re.search(rx, path)), default if default in ENTRIES else "door")


def settle(story):
    """Make the drawing choices agree with what the lines actually say (twist, entry, time)."""
    if T.is_tale(story):
        return T.finish(story)
    story = dict(story)
    lines = story["lines"] = list(story["lines"])
    for n, role in enumerate(ORDER):
        if role not in TALKING:
            lines[n] = re.sub(r"\s+", " ", re.sub(r"[“”\"]", "", lines[n])).strip()
    if not TIME.search(lines[2]) and story.get("time") and lines[2].startswith("At "):
        head, comma, tail = lines[2].partition(",")
        lines[2] = f"At {story['time']}," + tail if comma else lines[2]
    twist_line = lines[ORDER.index("twist")].lower()
    story["twist"] = next((k for k, rx in TWIST_WORDS if re.search(rx, twist_line)), story.get("twist", "empty_chair"))
    story["entry"] = settle_entry(lines, story.get("entry", "door"))
    m = TIME.search(lines[2])
    if m:
        story["time"] = m.group(0)
    return story


def shot(role, u, s):
    """The drawing for one line of the story at progress u (0..1), plus camera zoom and shake."""
    k, who, entry = s["creature"], s["who"], s["entry"]
    p = L.PROTECTORS[who]
    zoom, jolt, label = 1 + 0.05 * u, 0.0, None
    held = ORDER.index(role) >= ORDER.index("grab") if role in ORDER else False
    if role == "hook":
        # "<Who> has one rule": show who, awake and calm. The creature is saved for later.
        body = L.wallpaper(dark=True) + L.glow(216, 380, 260, 0.3, "hook") + L.protector(who, "open", "calm")
        zoom = 1.04 + 0.06 * ease(u)
    elif role == "rule":
        lines, red = note_lines(s)
        body = L.note(lines, red, drop=1 - ease(u / 0.15), underline=ease((u - 0.25) / 0.35))
    elif role == "first_sign":
        body = L.clock(s["time"], tick=ease((u - 0.35) / 0.06))
        jolt = 3 * max(0, 1 - abs(u - 0.38) * 20)
    elif role == "asleep":
        flicker = 1 - 0.25 * (math.sin(u * 37) > 0.93)
        body = L.bedroom(who, light=flicker)
    elif role == "wake":
        rock = 9 * math.sin(u * 60) * (u < 0.85) * (1.6 if s.get("_shake_person") else 1)
        body = (f'<g transform="translate({rock:.1f} {abs(rock) * 0.3:.1f}) rotate({rock * 0.15:.2f} 216 500)">'
                + L.protector(who, "closed") + "</g>" + L.pov_hands(shake=rock * 1.2))
    elif role in ("step1", "step2"):
        n = 1 if role == "step1" else 2
        base = 0.25 if n == 1 else 0.6
        if entry == "stairs":
            body = L.stairs() + L.creature_arm(k, base + 0.3 * ease(u))
            label = f"STEP {n}"
        elif entry == "window":
            # Nothing to see yet at the first tap; then only a shadow behind the glass. Its face is
            # saved for when it comes in.
            taps = 6 * math.sin(u * 90) * (u % 0.3 < 0.08)
            body = L.window_close(silhouette=(0.12 if n == 1 else 0.35) * ease(u / 0.5), shake=taps)
        else:
            knocks = 8 * math.sin(u * 120) * (u % 0.25 < 0.07)
            # Knocking shakes the closed door; the second time harder and closer in.
            body = L.door_close(shake=knocks * (1.5 if n == 2 else 1))
            if re.search(r"scrap|scratch|claw", s["lines"][ORDER.index(role)].lower()):
                # Only when the line says so: claw marks drawn down the door as it's said.
                body += "".join(
                    f'<path d="M{150 + i * 30} {180 + 300 * ease(u):.0f} l8 60" stroke="#2a1a10" stroke-width="5"/>' for i in range(4))
            zoom = (1.02 if n == 1 else 1.1) + 0.06 * u
    elif role == "mimic":
        if entry == "window":
            body = L.window_close(silhouette=0.5 + 0.4 * ease(u))
        else:
            body = L.door_under(feet=ease(u / 0.5), light=0.8 + 0.2 * math.sin(u * 23))
    elif role == "knob":
        if entry == "window":
            body = L.window_close(latch=ease(u / 0.85), silhouette=0.9)
        else:
            body = L.door_close(turn=ease(u / 0.8), open_=0.18 * ease((u - 0.82) / 0.18))
        zoom = 1.1 + 0.08 * u
    elif role == "grab":
        body = L.grab_arm(p["sleeve"], squeeze=ease(u / 0.3))
        jolt = 14 * max(0, 1 - u / 0.15)
    elif role == "whisper":
        # Right beside you in the dark, not back in the chair.
        talk = "talk" if math.sin(u * 40) > 0 else "calm"
        body = L.wallpaper(dark=True) + L.dim(0.35) + L.protector(who, "wide", talk, chair=False) + L.dim(0.25)
        zoom = 1.08 + 0.08 * u
    elif role == "hush":
        # Your point of view: she is right beside you in the dark, her hand comes across your mouth
        # (the bottom of the screen).
        body = (L.wallpaper(dark=True) + L.dim(0.35) + L.protector(who, "wide", "calm", chair=False) + L.dim(0.4)
                + L.pov_hush(p["sleeve"], cover=ease(u / 0.25)))
        jolt = 6 * max(0, 1 - abs(u - 0.18) * 12)
    elif role == "enters":
        if entry == "window":
            # The top half is open; it leans in through the gap and reaches down into the room.
            body = L.window_close(k, peek=0.75 + 0.25 * ease(u), open_=1) + L.creature_arm(k, 0.5 + 0.4 * ease(u), 216, 250)
        else:
            x = 430 - 90 * ease(u / 0.6)
            bend = 0.3 + 0.6 * ease(u)
            body = (
                L.bedroom(who, door_open=1, light=0.45, chair_dark=held)
                + L.creature_body(k, x, bend, 330)
                + L.head(k, 0, x - 40 * bend - 20 * bend, 250, 0.45, -10 - 35 * bend)
            )
    elif role == "close":
        hx, hy = 300 - 90 * ease(u), 330 + 60 * ease(u)
        neck = L.CREATURES[k]["body"] if k != "llorona" else "#0b0b0d"
        body = (
            L.bedroom(None, light=0.2, chair_dark=True)
            + f'<path d="M480 -60 Q{hx + 160:.0f} {hy - 200:.0f} {hx:.0f} {hy:.0f}" stroke="{neck}" stroke-width="80" fill="none" stroke-linecap="round"/>'
            + L.head(k, 0, hx, hy, 0.85, -15 - 35 * ease(u))
        )
        zoom = 1.0 + 0.1 * u
    elif role == "twist":
        t = s["twist"]
        if t == "empty_chair":
            body = L.bedroom(None, light=1 - 0.4 * (math.sin(u * 31) > 0.9))
            zoom = 1 + 0.25 * ease(u)
            return body, zoom, 0.0, None, (0.2, 0.75)
        if t == "protector_turn":
            body = L.protector(who, "hollow", "smile")
            jolt = 2 * math.sin(u * 50)
        elif t == "note":
            lines = textwrap.wrap(s["twist_note"] or "It was never me.", 18)[:4]
            body = L.note(lines + ["", "- " + p["name"]], tuple(range(len(lines))), drop=1 - ease(u / 0.15), underline=ease((u - 0.2) / 0.3))
        else:
            body = L.window_close(k, peek=1)
            zoom = 1 + 0.12 * ease(u)
    elif role == "last":
        split = ease((u - 0.12) / 0.2)
        body = L.creature_face(k, split, shake=5 * math.sin(u * 80) * split)
        zoom = 1 + 0.18 * ease(u)
        jolt = 8 * max(0, 1 - abs(u - 0.2) * 10)
    elif role == "card":
        body = L.end_card(s.get("card_a", "RUN"), s.get("card_b", "TURN AROUND"), pop=ease(u / 0.12))
        zoom = 1.0
    else:
        raise ValueError(role)
    return body, zoom, jolt, label, (0.5, 0.5)


def frame_svg(role, u, s, seed=0):
    edit = (s.get("edits") or {}).get(role) or {}
    if edit.get("shake_person"):
        s = dict(s, _shake_person=True)
    body, zoom, jolt, label, (fx, fy) = shot(edit.get("shot") or role, u, s)
    zoom *= max(0.8, min(1.6, float(edit.get("zoom", 1))))
    jolt += 6 * math.sin(u * 70) * bool(edit.get("shake"))
    cx, cy = 432 * fx, 768 * fy
    dx = jolt * math.sin(seed * 2.1)
    dy = jolt * math.cos(seed * 1.7)
    out = (
        f'<g transform="translate({cx + dx:.1f} {cy + dy:.1f}) scale({zoom:.4f}) translate({-cx:.1f} {-cy:.1f})">{body}</g>'
        '<defs><radialGradient id="vig"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient></defs>'
        '<rect width="432" height="768" fill="url(#vig)"/>'
    )
    if label:
        out += L.step_label(label)
    return out


SOUND_KINDS = ("creak", "step", "knock", "tap", "tick", "rattle", "thump", "hiss", "heart", "rumble",
               "sting", "whoosh", "breath", "metal", "paper", "door", "wood", "water", "phone", "growl")


# Sound for each job: (fraction of the line, effect, gain).
def _sounds(role, entry):
    if role in ("step1", "step2"):
        return {
            "stairs": [(0.05, "creak", 1.0), (0.1, "step", 1.0), (0.55, "creak", 0.9), (0.6, "step", 1.1)],
            "window": [(0.05, "tap", 1.0), (0.35, "tap", 1.0), (0.65, "tap", 1.1)],
            "door": [(0.05, "knock", 1.0), (0.13, "knock", 1.0), (0.3, "knock", 1.1), (0.38, "knock", 1.1)],
        }[entry]
    return {
        "hook": [(0.0, "rumble", 0.8)],
        "rule": [(0.02, "paper", 0.8)],
        "first_sign": [(i / 9, "tick", 0.9) for i in range(9)] + [(0.38, "metal", 0.6)],
        "wake": [(0.1, "heart", 0.7)],
        "knob": [(0.05, "rattle", 1.0), (0.55, "rattle", 0.9)] + ([(0.85, "creak", 0.8)] if entry != "window" else []),
        "grab": [(0.0, "whoosh", 0.8), (0.04, "thump", 1.2)],
        "whisper": [(0.1, "heart", 0.8)],
        "hush": [(0.02, "whoosh", 0.6), (0.05, "thump", 0.7), (0.3, "heart", 0.9)],
        "enters": [(0.0, "creak", 0.9), (0.05, "rumble", 1.0), (0.3, "growl", 0.8)],
        "close": [(0.1, "hiss", 0.8), (0.2, "growl", 0.6), (0.4, "heart", 0.8)],
        "mimic": [(0.05, "breath", 0.8), (0.1, "hiss", 0.4)],
        "twist": [(0.05, "rumble", 0.9)],
        "last": [(0.12, "sting", 1.2), (0.15, "rumble", 1.0)],
    }.get(role, [])


def roles_of(beats):
    return [art[4:] for art, _ in beats]


def sound_cues(beats, starts, story):
    """Timed sound effects that match each line's animation, for the mixer."""
    cues = []
    for role, a, b in zip(roles_of(beats), starts, starts[1:]):
        end = min(b, a + 4.5)
        edit = (story.get("edits") or {}).get(role) or {}
        sounds = [] if edit.get("silence") else [c for c in (T.sounds(story, role) if T.is_tale(story) else _sounds(role, story["entry"])) if c[1] not in edit.get("remove", ())]
        sounds += [(max(0.0, min(1.0, float(x.get("at", 0.1)))), x["kind"], max(0.2, min(1.6, float(x.get("gain", 1.0)))))
                   for x in edit.get("add", ()) if x.get("kind") in SOUND_KINDS]
        words = [(t, w) for t, w in story.get("_words") or () if a - 0.05 <= t < b]
        hit = {}
        for frac, kind, gain in sounds:
            at = a + frac * (end - a)
            # Land the effect on the word it belongs to ("one STEP", "the knob TURNS").
            if kind not in hit:
                rx = HIT_WORDS.get(kind)
                found = next((t for t, w in words if rx and re.match(rx, w.lower().strip("“\"'(,.!?"))), None)
                hit[kind] = (found - at + 0.03) if found is not None else 0.0
            cues.append((max(a, at + hit[kind]), kind, gain))
    return cues


# The spoken word each effect is timed to, when the line has it.
HIT_WORDS = {
    "creak": r"creak|door|open", "step": r"step|stair|foot", "knock": r"knock|bang", "tap": r"tap|glass|window",
    "rattle": r"knob|turn|handle|rattl|jiggl", "thump": r"grab|slam|hand|clamp", "whoosh": r"grab|hand|yank",
    "paper": r"rule|note", "metal": r"\d|clock|midnight|twelve", "sting": r"look\b|me\b|face|mouth",
    "hiss": r"breath|hiss|whisper", "phone": r"phone|ring",
}


def timeline(beats, starts, total):
    """(role, u, frame) for every video frame; the card takes the last 2.3 seconds."""
    card = total - round(2.3 * FPS)
    out = []
    roles = roles_of(beats)
    for i, role in enumerate(roles):
        a, b = starts[i], min(starts[i + 1], card) if i == len(roles) - 1 else starts[i + 1]
        n = max(1, b - a)
        out += [(role, k / max(1, n - 1), a + k) for k in range(b - a)]
    out += [("card", k / max(1, total - card - 1), card + k) for k in range(total - card)]
    return out


def _draw(job):
    role, u, f, story = job
    return L.render(frame_svg(role, u, story, f), W, H).tobytes()


def render(beats, starts, dest, log, story):
    """Animate every frame; returns the silent video and one still per line."""
    if T.is_tale(story):
        from .storyboard import SceneError

        raise SceneError("This story needs the horror kit. Run npm install in horror-kit, then try again.")
    import imageio_ffmpeg
    from multiprocessing import get_context

    folder = dest / "illustrations"
    folder.mkdir(exist_ok=True)
    target = folder / "animation.mp4"
    plan = timeline(beats, starts, starts[-1])
    proc = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", str(target)],
        stdin=subprocess.PIPE,
    )
    stills = {}
    try:
        with get_context("spawn").Pool(6) as pool:
            for n, data in enumerate(pool.imap(_draw, [(r, u, f, story) for r, u, f in plan], chunksize=8)):
                proc.stdin.write(data)
                role, u, f = plan[n]
                if n % 150 == 0:
                    log(f"Animating · {round(100 * n / len(plan))}%")
                if role not in stills and u >= 0.6:
                    from PIL import Image

                    still = folder / f"scene{len(stills):04}.png"
                    Image.frombytes("RGB", (W, H), data).save(still)
                    stills[role] = str(still.relative_to(dest))
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        from .storyboard import SceneError

        raise SceneError("The animation encoder failed. Please retry.")
    return target, stills


def preview(story, out):
    """A sheet with one frame per line and the line under it, to check before rendering."""
    from PIL import Image, ImageDraw, ImageFont
    from . import ROOT

    rows = list(zip(ORDER, story["lines"])) + [("card", "")]
    tw, th, cap, cols = 270, 480, 110, 6
    sheet = Image.new("RGB", (cols * tw, -(-len(rows) // cols) * (th + cap)), (14, 14, 14))
    font = ImageFont.truetype(str(ROOT / "fonts/Montserrat-Black.ttf"), 15)
    d = ImageDraw.Draw(sheet)
    for i, (role, line) in enumerate(rows):
        u = {"last": 0.6, "grab": 0.5, "hush": 0.5, "knob": 0.7, "card": 0.5}.get(role, 0.7)
        img = L.render(frame_svg(role, u, story, i), tw, th)
        x, y = i % cols * tw, i // cols * (th + cap)
        sheet.paste(img, (x, y))
        d.text((x + 8, y + th + 6), f"{i + 1}. {role.upper()}", font=font, fill=(255, 215, 0))
        for k, row in enumerate(textwrap.wrap(line, 30)[:4]):
            d.text((x + 8, y + th + 28 + k * 19), row, font=font, fill=(235, 232, 225))
    sheet.save(out)


# ---------------------------------------------------------------- writing

TIME = re.compile(r"\b(1[0-2]|[1-9]):([0-5]\d)\b")


TALKING = ("mimic", "whisper", "twist", "last")


# What each section's narration must say, so the words match the fixed picture and the order of
# events makes physical sense: it knocks/steps, speaks, the knob turns, and only then does it come in.
MUST_SAY = {
    "hook": r"\brule\b",
    "asleep": r"asleep|sleep",
    "wake": r"shake|wake",
    "step1": {"stairs": r"step|stair|creak|foot", "window": r"tap|knock|glass|window|scratch", "door": r"knock|bang|tap|pound"},
    "step2": {"stairs": r"step|stair|creak|foot|closer|top", "window": r"tap|knock|glass|window|scratch|closer",
              "door": r"knock|bang|tap|pound|closer|louder|again|scrap|scratch|claw"},
    "knob": {"stairs": r"knob|handle", "window": r"latch|lock|handle|window", "door": r"knob|handle"},
    "grab": r"grab|hand|arm",
    "hush": r"mouth",
    "enters": r"\b(in|into|inside|enters?|comes?|steps?|leans?|crawls?|through|opens?|spills?|slides?|over)\b",
    "close": r"face|close|lean|near|next to|over you|sniff|breath|hair|pillow",
}
# Things that can't happen yet in a section: opening before the knob, the knob before its turn,
# the creature in the room before it enters.
MUST_NOT = {
    "step1": r"\bopen|knob|handle|latch|\bin the room|beside you",
    "step2": r"\bopen|knob|handle|latch|\bin the room|beside you",
    "mimic": r"\bopens?\b|\bopened\b|knob|handle|latch|\bin the room",
    "knob": r"\bin the room|beside you|swings open|wide open",
    "asleep": r"\bawake\b|opens (her|his) eyes",
    "wake": r"\bwakes up\b|opens (her|his) eyes",
}
# Words from the app's own labels that must never be read out.
LABEL_WORDS = re.compile(r"\bprotector\b|\bcreature'?s?\b|\bentry\b|\btwist\b|\brole\b", re.I)


def narration(line):
    """The narrator's words only, without what characters say in quotes."""
    return re.sub(r"[“\"][^”\"]*[”\"]", " ", line).lower()


def line_problems(lines, only=None, entry=None):
    """Rules every version of the lines must keep, including after an edit. only: check just these roles."""
    bad = []
    if entry not in ENTRIES:
        entry = settle_entry(lines)
    for role, line in zip(ORDER, lines):
        if only and role not in only:
            continue
        quotes = len(re.findall(r"[“”\"]", line))
        if quotes and role not in TALKING:
            bad.append(f"{role} line has quote marks but nobody speaks in it")
        elif quotes % 2:
            bad.append(f"{role} line has an unclosed quote")
        said = narration(line)
        if LABEL_WORDS.search(line):
            bad.append(f"{role} line uses a label word ({LABEL_WORDS.search(line).group(0)}); name the person or say 'it'")
        need = MUST_SAY.get(role)
        if isinstance(need, dict):
            need = need[entry]
        if need and not re.search(need, said if role not in TALKING else line.lower()):
            bad.append(f"{role} line must match its picture: {ROLES[role]}")
        if role in MUST_NOT and re.search(MUST_NOT[role], said):
            bad.append(f"{role} line says something that can't happen yet ({re.search(MUST_NOT[role], said).group(0).strip()})")
    if (not only or "first_sign" in only) and (not TIME.search(lines[2]) or not lines[2].lstrip().startswith("At")):
        bad.append("first_sign must start with 'At' and a time like 12:01")
    if (not only or "rule" in only) and not lines[1].lstrip("“\"").startswith("If"):
        bad.append("rule must start with If")
    return bad


def check(story, used_titles=()):
    """Reasons a written story can't be used; empty when it's good."""
    bad = []
    lines = story.get("lines") or []
    if len(lines) != len(ORDER):
        return [f"needs exactly {len(ORDER)} lines"]
    if story.get("who") not in L.PROTECTORS or story.get("creature") not in L.CREATURES:
        bad.append("unknown protector or creature")
    if story.get("entry") not in ENTRIES or story.get("twist") not in TWISTS:
        bad.append("unknown entry or twist")
    if not story.get("title") or story["title"].casefold() in used_titles:
        bad.append("title already used")
    for role, line in zip(ORDER, lines):
        words = len(line.split())
        if not 2 <= words <= 18 or "[[" in line:
            bad.append(f"{role} line length")
    m = TIME.search(lines[2])
    if not m or not lines[2].lstrip().startswith("At"):
        bad.append("first_sign must start with 'At' and a time")
    elif story.get("time") != m.group(0):
        story["time"] = m.group(0)
    if not lines[1].lstrip("“\"").startswith("If"):
        bad.append("rule must start with If")
    if len(lines[-1].split()) > 5:
        bad.append("last line too long")
    bad += line_problems(lines, entry=story.get("entry"))
    if not any(re.search(rx, lines[ORDER.index("twist")].lower()) for _, rx in TWIST_WORDS):
        bad.append("twist line doesn't say a twist we can draw")
    if not 3 <= len(story.get("rule", "").split()) <= 7:
        bad.append("rule note must be 3-7 words")
    return bad


def write(log, used_titles):
    """Ask the local writer for a new story in the fixed structure."""
    import secrets
    from .storyboard import ask, schema

    string = dict(type="string")
    spec = schema(dict(
        title=string,
        who=dict(type="string", enum=list(L.PROTECTORS)),
        creature=dict(type="string", enum=list(L.CREATURES)),
        entry=dict(type="string", enum=list(ENTRIES)),
        rule=string,
        note_extra=string,
        twist=dict(type="string", enum=list(TWISTS)),
        twist_note=string,
        lines=schema({role: string for role in ORDER}),
    ))
    example = STORIES[0]
    problems = []
    for attempt in range(4):
        creature = secrets.choice(list(L.CREATURES))
        log("Writing a new story" if not attempt else "Rewriting the story after quality checks")
        got = ask(
            "Write a short second-person horror story, told to 'you', a kid in bed at night, in exactly the structure of the example. "
            "One protector, one creature, one rule. Every line does exactly the job named in jobs, in that order, so a drawing can show it. "
            "Lines are short, plain and spoken, 4 to 14 words. Quote spoken words. No gore. "
            f"Use creature {creature}. Entry is how it comes: stairs, window or door, and the lines must match it. "
            "rule is the rule written on the protector's note, 3 to 7 words. note_extra is one short extra line on the note, like 'It isn't me.' "
            "twist picks the twist drawing from twists and the twist line must say exactly that. twist_note is only used when twist is note. "
            "Things happen in a physically possible order: it knocks or steps, speaks, the knob turns, and only then does it come in. "
            "Never write the words protector or creature: name the person (Mom, Dad, Grandpa) and call the monster 'it' or 'something'. "
            "Use a new title and a new rule."
            + (" Your last draft broke these rules, fix them: " + "; ".join(problems) if problems else ""),
            dict(
                jobs=ROLES,
                protectors={k: v["name"] for k, v in L.PROTECTORS.items()},
                creatures={k: v["name"] + ": " + v["about"] for k, v in L.CREATURES.items()},
                twists=TWISTS,
                example={**{k: v for k, v in example.items() if k not in ("lines", "time")}, "lines": dict(zip(ORDER, example["lines"]))},
                used_titles=list(used_titles)[-30:],
                inspiration=secrets.token_hex(4),
            ),
            spec,
            release=True,
        )
        story = dict(got, lines=[got["lines"][r].strip() for r in ORDER])
        story["creature"] = story.get("creature") or creature
        problems = check(story, used_titles)
        if not problems:
            return settle(story)
        log("Story failed checks: " + "; ".join(problems[:3]))
    return None


def order_of(story):
    """The names of a story's sections, in order."""
    return T.order(story) if T.is_tale(story) else ORDER


def job_of(story, role):
    return "The picture shows: " + T.SHOTS[T.shown(story, role)][0] if T.is_tale(story) else ROLES[role]


def talks(story, role):
    return bool(QUOTE.search(T.scene(story, role)["line"])) if T.is_tale(story) else role in TALKING


def make_tale(story, folder, log):
    from .episodes import render as voice_and_render

    shots = [dict(role=r, image=r, actor="none", story=story) for r in order_of(story)]
    return voice_and_render(story["title"], beats_of(story), folder, log, shots)


def beats_of(story):
    if T.is_tale(story):
        return [("lib_" + s["id"], s["line"]) for s in story["scenes"]]
    return [("lib_" + role, line) for role, line in zip(ORDER, story["lines"])]


def next_short(folder, log, history):
    """Render the next unused hand-written story, then new written ones."""
    from .storyboard import SceneError
    from . import kit

    if kit.available():
        # Many story shapes (tales.py). The fixed sixteen-beat stories below are only the last resort.
        tale = T.pick(folder, log, history)
        if tale:
            return make_tale(tale, folder, log)
    used = set(history)
    story = next((dict(s) for s in STORIES if s["title"].casefold() not in used), None)
    if story is None:
        story = write(log, used)
    if story is None:
        raise SceneError("The writer could not finish a story that fits the format. Try Generate again.")
    story = settle(story)
    from .episodes import render as voice_and_render

    shots = [dict(role=r, image=r, actor="none", story=story) for r in ORDER]
    return voice_and_render(story["title"], beats_of(story), folder, log, shots)


# ---------------------------------------------------------------- voices
# The narrator reads everything outside quotes; quoted words are spoken by the character.
# "design" describes the voice for models that build a voice from words; "kokoro" is the
# fallback local voice. "mood" is how this line is delivered.
SPEAKERS = {
    "narrator": dict(narrator=True, design="A deep, calm adult male storyteller voice, low and slow, quiet suspense, like telling a scary story late at night.",
                     kokoro=dict(voice="am_onyx", speed=0.9)),
    "grandpa": dict(design="An old man in his seventies with a raspy, frail, kind voice.",
                    kokoro=dict(voice="bm_george", speed=0.86, pitch=0.93)),
    "mom": dict(design="A warm woman in her thirties with a soft, gentle voice.",
                kokoro=dict(voice="af_heart", speed=0.95)),
    "dad": dict(design="A man in his forties with a steady, low, warm voice.",
                kokoro=dict(voice="am_eric", speed=0.95)),
    "grandma": dict(design="A kind old woman in her seventies with a soft, slightly shaky, warm voice.",
                    kokoro=dict(voice="bf_emma", speed=0.86, pitch=0.94)),
    "kid": dict(design="A nervous nine-year-old child with a small, quiet, curious voice.",
                kokoro=dict(voice="af_nicole", speed=1.0, pitch=1.2)),
    "creature": dict(creature=True, design="A deep, guttural, inhuman monster voice, slow and menacing, hoarse whisper.",
                     kokoro=dict(voice="am_fenrir", speed=0.8, pitch=0.89), pitch=0.9, echo=0.35),
}
NARRATOR_MOOD = {
    "hook": "low and ominous", "rule": "serious, slow", "first_sign": "hushed, tense",
    "step1": "tense, almost whispering", "step2": "tense, almost whispering", "knob": "slow, dreading",
    "grab": "sudden, sharp", "enters": "breathless, quiet", "close": "barely a whisper, terrified",
    "twist": "slow realization, horrified",
}
CHARACTER_MOOD = {"mimic": "sweet and friendly, but slightly wrong and hollow", "whisper": "terrified urgent whisper",
                  "last": "slow, menacing, satisfied"}


def speaker(name, role, story):
    edit = (story.get("edits") or {}).get(role) or {}
    base = SPEAKERS[name]
    mood = NARRATOR_MOOD.get(role, "calm, quiet suspense") if name == "narrator" else CHARACTER_MOOD.get(role, "worried, quiet")
    out = dict(base, id=name, mood=(edit.get("mood") or mood), pace=max(0.6, min(1.4, float(edit.get("pace", 1)))))
    if name != "narrator" and edit.get("whisper", role == "whisper"):
        out["whisper"] = True
    if role == "mimic" and name != "narrator":
        # The creature borrowing the protector's voice: same voice, slightly wrong.
        out.update(pitch=0.96, echo=0.3, id=name + "_mimic")
    return out


QUOTE = re.compile(r"[“\"]([^”\"]+)[”\"]")


def speakers(role, line, story):
    """Split a line into (text, speaker) parts."""
    who = "creature" if role == "last" else story["who"]
    borrowed = False
    if T.is_tale(story):
        who, borrowed = T.voice_of(story, role)
    parts, at = [], 0
    for m in QUOTE.finditer(line):
        parts.append((line[at:m.start()], "narrator"))
        parts.append((m.group(1), who))
        at = m.end()
    parts.append((line[at:], "narrator"))
    say = ((story.get("edits") or {}).get(role) or {}).get("say") or {}
    out = []
    for t, n in parts:
        if re.search(r"[A-Za-z0-9]", t):
            who = speaker(n, role, story)
            if borrowed and n != "narrator":
                who.update(id=n + "_mimic")
            if n != "narrator" and (n == "creature" or who["id"].endswith("_mimic")):
                who = T.monster_speaker(who, story, role)
            elif n != "narrator" and T.is_tale(story) and T.scene(story, role).get("voice") == "buried":
                who.update(monster="buried")
            used = {w: sp for w, sp in say.items() if w in t}
            out.append((t.strip(" ,"), dict(who, say=used) if used else who))
    return out


# ---------------------------------------------------------------- section editor

def sections(story):
    """What the editor shows for each section."""
    edits = story.get("edits") or {}
    return [dict(role=r, line=line, job=job_of(story, r), edit=edits.get(r) or {}) for r, line in zip(order_of(story), story["lines"])]


# Words in an edit request that name a sound effect.
SOUND_WORDS = {
    "heart": r"heart ?beat|heart|pulse", "creak": r"creak", "step": r"foot ?steps?|steps?\b|walking",
    "knock": r"knock|bang(ing)? on", "tap": r"tap|glass", "tick": r"tick|clock", "rattle": r"rattl|jiggl",
    "thump": r"thump|thud|bang|slam|hit", "hiss": r"hiss", "rumble": r"rumble|drone|bass|low hum|hum",
    "sting": r"sting|jump ?scare|scream|shriek|stab", "whoosh": r"whoosh|swoosh|swish", "breath": r"breath|breathing|pant",
    "metal": r"metal|clang", "paper": r"paper|rustl", "door": r"door (open|clos|slam)", "wood": r"wood|scratch|claw",
    "water": r"water|drip", "phone": r"phone|ringing|rings?\b", "growl": r"growl|snarl",
}
# Whole words only, so "whispering" doesn't read as a phone "ring".
SOUND_WORDS = {k: r"\b(?:" + rx + ")" for k, rx in SOUND_WORDS.items()}
DRAWING_WORDS = [
    ("close", r"(its|the|monster'?s?|creature'?s?) face|lean|close ?up of (it|the (monster|creature))"),
    ("hook", r"(monster|creature) at the start|its face (still|calm)"),
    ("enters", r"(whole|full) (monster|creature|body)|coming in|enter"),
    ("whisper", r"show (grandpa|mom|dad|him|her)\b|(grandpa|mom|dad)'?s? face"),
    ("asleep", r"bedroom|the room|(grandpa|mom|dad) (asleep|sleeping)"),
    ("knob", r"door ?knob|handle|latch"), ("rule", r"\bnote\b"), ("first_sign", r"clock"),
    ("grab", r"hand grab|grabs? (my|your) arm"), ("hush", r"hand over|cover(s|ing)? (my|your) mouth"),
]


def _aspects(text):
    t = text.lower()
    return dict(
        sound=bool(re.search(r"sound ?effect|sfx|noise|effects?\b|" + "|".join(SOUND_WORDS.values()), t)),
        silence=bool(re.search(r"no (sound|effects|sfx)|(remove|mute|cut) (all )?(the )?(sound|effects|sfx)|silen", t)),
        remove=bool(re.search(r"\b(remove|no|without|less|stop|cut|mute|get rid|drop)\b", t)),
        pause=bool(re.search(r"pause|wait|hold|breathe|beat before|silence after|linger|gap", t)),
        pace=bool(re.search(r"slow(er)?|fast(er)?|quick(er)?|rush|speed", t)),
        voice=bool(re.search(r"voice|sound(s)? (more|less|like|scared|angr|creep|deep|old|young|happ|sad|calm)|tone|whisper|"
                             r"emotion|delivery|scared(er)?|terrified|angr|menac|softer|louder|quieter", t)),
        picture=bool(re.search(r"show|picture|drawing|image|visual|zoom|closer|wider|camera|shak|frame|see", t)),
        pronounce=bool(re.search(r"pronounc|\bsay(s|ing)? (it|that|this|the)?\s*(as|like)\b|don'?t say|instead of saying \d|read (it|that|this)? ?(as|like)|\bsaid like|\d ?(zero|oh|o)\b|['\"“]o['\"”]", t)),
        fixed=bool(re.search(r"red line|underline|line(s)? (go|goes|going) past|past the (text|letter|word)", t)),
        person_shake=bool(re.search(r"\b(she|he|her|him|grandpa|mom|dad)\b[^.]{0,25}\bshak|shak\w*\s+(her|him)\b", t)),
        words=bool(re.search(r"\bline\b|\bsays?\b|\bsaid\b|\bwords?\b|\btext\b|rewrite|reword|creepier|scarier|change (it|this) to|"
                             r"instead of saying|dialogue|“|\"", t)),
    )


def interpret(story, role, instruction):
    """Turn a plain request for one section into concrete changes."""
    from .storyboard import ask, schema

    t = instruction.lower()
    order = order_of(story)
    i = order.index(role)
    has = _aspects(instruction)
    change, notes = {}, []
    line = story["lines"][i]
    if has["fixed"]:
        notes.append("The note's red underlines now stop at the last letter.")
    if has["pronounce"]:
        if TIME.search(line) and re.search(r"\d|zero|oh\b|\bo\b|time|clock", t):
            notes.append("Times are now read like a clock: 12:01 is said 'twelve oh one'.")
        else:
            got = ask(
                "The request asks for a word in the line to be said differently. Give the exact word or words as written "
                "in the line, and how they should be spoken, spelled out in plain letters.",
                dict(request=instruction, line=line),
                schema(dict(written=dict(type="string"), spoken=dict(type="string"))),
            )
            w, sp = got["written"].strip(), re.sub(r"[^A-Za-z' -]", "", got["spoken"]).strip()
            if w and sp and w in line and len(w.split()) <= 4 and len(sp.split()) <= 8:
                change["say"] = [w, sp]
                notes.append(f"'{w}' is now spoken as '{sp}'.")
    if has["person_shake"]:
        change["shake_person"] = True
        notes.append("The character shakes, not the camera.")
    if has["sound"] or has["silence"]:
        kinds = [k for k, rx in SOUND_WORDS.items() if re.search(rx, t)]
        if has["silence"] and not kinds:
            change["silence"] = True
        elif has["remove"]:
            change["remove_sounds"] = kinds
        else:
            change["add_sounds"] = kinds
            change["silence"] = False
    if has["pause"]:
        n = re.search(r"(\d+(\.\d+)?) ?(s\b|sec)", t)
        shorter = re.search(r"short|less|tight|remove|no pause|quick", t)
        change["pause_seconds"] = -0.3 if shorter else float(n.group(1)) if n else 1.0
        if re.search(r"\bbefore\b", t) and i > 0:
            change["pause_before"] = True
    if has["pace"]:
        change["pace"] = 0.85 if re.search(r"slow|rush", t) else 1.15
    if re.search(r"whisper", t) and talks(story, role):
        change["whisper"] = not re.search(r"(no|stop|not|n't|less) whisper", t) or re.search(r"(isn'?t|not|n't) whispering", t) is not None
    elif has["voice"]:
        m = re.search(r"sounds? (more |less )?([\w ,'-]{3,40})", t)
        mood = ((m.group(1) or "") + m.group(2)) if m else instruction
        change["mood"] = re.split(r",|\band\b|\bplus\b", mood)[0].strip()[:80]
    if has["picture"]:
        if re.search(r"closer|zoom in|tighter|close ?up", t):
            change["zoom"] = 1.3
        elif re.search(r"wider|zoom out|further", t):
            change["zoom"] = 0.9
        if re.search(r"shak|jolt|tremb", t) and not has["person_shake"]:
            change["shake"] = not re.search(r"(no|stop|less|without) (camera )?shak", t)
        drawings = {k: v[0] for k, v in T.SHOTS.items()} if T.is_tale(story) else {r: ROLES[r] for r in ORDER}
        drawing = None if T.is_tale(story) else next((d for d, rx in DRAWING_WORDS if re.search(rx, t)), None)
        if drawing is None and re.search(r"show|picture|drawing|image", t):
            drawing = ask(
                "Pick the drawing that best shows what the request asks for. Answer with one key from drawings.",
                dict(request=instruction, drawings=drawings, current=T.shown(story, role) if T.is_tale(story) else role),
                schema(dict(drawing=dict(type="string", enum=list(drawings)))),
            )["drawing"]
        if drawing:
            change["drawing"] = drawing
    handled = has["fixed"] or has["pronounce"] or has["person_shake"]
    if has["words"] and not (has["pronounce"] or has["fixed"]):
        for attempt in range(3):
            got = ask(
                "Rewrite one line of a short second-person horror story as the request asks. Keep it doing the same job, "
                "spoken, plain and short (3 to 16 words). If the line has quoted dialogue, keep quoted dialogue. "
                "Return the new line only, never the same line.",
                dict(request=instruction, job=job_of(story, role), line=line,
                     previous_line=story["lines"][i - 1] if i else "", next_line=story["lines"][i + 1] if i + 1 < len(order) else ""),
                schema(dict(line=dict(type="string"))),
            )["line"].strip()
            got = got.replace('"', "“", 1).replace('"', "”", 1)
            trial = list(story["lines"])
            trial[i] = got
            if (got and got != line and 2 <= len(got.split()) <= 20
                    and (("“" in line) <= ("“" in got)) and (T.is_tale(story) or not line_problems(trial, [role], story.get("entry")))):
                change["line"] = got
                notes.append(f"New line: {got}")
                break
        else:
            notes.append("Couldn't rewrite the line within the story's rules, so the words were kept.")
    if change.get("add_sounds"):
        notes.append("Added sound: " + ", ".join(change["add_sounds"]) + ".")
    elif change.get("silence"):
        notes.append("Removed all sound effects here.")
    if change.get("remove_sounds"):
        notes.append("Removed sound: " + ", ".join(change["remove_sounds"]) + ".")
    if "pause_seconds" in change:
        where = "before this line" if change.get("pause_before") else "after this line"
        notes.append(("Shorter" if change["pause_seconds"] < 0 else "Longer") + f" pause {where}.")
    if change.get("pace"):
        notes.append("Read " + ("slower." if change["pace"] < 1 else "faster."))
    if "whisper" in change:
        notes.append("The quoted words are now whispered." if change["whisper"] else "The quoted words are now spoken normally.")
    if change.get("mood"):
        notes.append("Each character keeps one fixed voice, so the tone itself can't change; try a slower pace or a longer pause.")
    if change.get("zoom"):
        notes.append("Closer shot." if change["zoom"] > 1 else "Wider shot.")
    if change.get("shake"):
        notes.append("Camera shake added.")
    if change.get("drawing") and change["drawing"] != role:
        notes.append(f"Now shows the {change['drawing'].replace('_', ' ')} drawing.")
    if not change and not handled:
        notes.append(f"Couldn't turn this into a change: '{instruction}'. Try naming the sound, the picture, the pause or the words.")
    change["notes"] = notes
    return change


def apply(story, role, change):
    """Merge an interpreted change into a copy of the story."""
    story = json.loads(json.dumps(story))
    order = order_of(story)
    i = order.index(role)
    edit = dict((story.setdefault("edits", {})).get(role) or {})
    line = " ".join((change.get("line") or "").split())
    if line and 2 <= len(line.split()) <= 24 and "[[" not in line:
        trial = list(story["lines"])
        trial[i] = line
        if T.is_tale(story) or not line_problems(trial, [role], story.get("entry")):
            story["lines"][i] = line
            if T.is_tale(story):
                story["scenes"][i]["line"] = line
    if change.get("drawing") in (T.SHOTS if T.is_tale(story) else ORDER):
        if change["drawing"] == (story["scenes"][i]["shot"] if T.is_tale(story) else role):
            edit.pop("shot", None)
        else:
            edit["shot"] = change["drawing"]
    if change.get("zoom"):
        edit["zoom"] = max(0.8, min(1.6, float(change["zoom"])))
    if change.get("shake") is not None:
        edit["shake"] = bool(change["shake"])
    if "whisper" in change:
        edit["whisper"] = bool(change["whisper"])
    if change.get("shake_person"):
        edit["shake_person"] = True
        edit.pop("shake", None)
    say = change.get("say")
    if say and len(say) == 2 and say[0] in story["lines"][i]:
        edit["say"] = dict(edit.get("say") or {}, **{say[0]: say[1]})
    adds = [k for k in change.get("add_sounds") or () if k in SOUND_KINDS]
    if adds:
        have = {x["kind"] for x in edit.get("add", ())}
        edit["add"] = edit.get("add", []) + [dict(kind=k, at=0.1 + 0.25 * n, gain=1.0) for n, k in enumerate(adds) if k not in have]
    removes = [k for k in change.get("remove_sounds") or () if k in SOUND_KINDS]
    if removes:
        edit["remove"] = sorted(set(edit.get("remove", ())) | set(removes))
        edit["add"] = [x for x in edit.get("add", ()) if x["kind"] not in removes]
    if change.get("silence") is not None:
        edit["silence"] = bool(change["silence"])
    if change.get("pause_seconds"):
        if change.get("pause_before") and i > 0:
            # The silence before this line is the pause after the previous one.
            prev = order[i - 1]
            before = dict(story["edits"].get(prev) or {})
            before["pause"] = max(-0.3, min(3.0, float(before.get("pause", 0)) + float(change["pause_seconds"])))
            story["edits"][prev] = before
        else:
            edit["pause"] = max(-0.3, min(3.0, float(edit.get("pause", 0)) + float(change["pause_seconds"])))
    if change.get("pace") and abs(float(change["pace"]) - 1) > 0.02:
        edit["pace"] = max(0.6, min(1.4, float(change["pace"])))
    if (change.get("mood") or "").strip():
        edit["mood"] = change["mood"].strip()[:80]
    story["edits"][role] = {k: v for k, v in edit.items() if v not in (None, [], "")}
    return story


def revise(original, dest, requests, log):
    """Re-render a saved short with plain-language changes to some sections; the original stays."""
    from .storyboard import SceneError

    story = settle(json.loads((original / "storyboard.json").read_text())["story"])
    order = order_of(story)
    bad = [r for r in requests if r not in order]
    if bad or not requests:
        raise ValueError("Unknown section")
    results = {}
    for n, (role, text) in enumerate(requests.items()):
        log(f"Reading your edit for section {order.index(role) + 1} ({n + 1} of {len(requests)})")
        try:
            change = interpret(story, role, text)
        except Exception as exc:
            raise SceneError("The local writer couldn't read that edit. Try wording it more simply.") from exc
        results[role] = change.pop("notes", [])
        for note in results[role]:
            log(f"Section {order.index(role) + 1}: {note}")
        story = apply(story, role, change)
    story = settle(story)
    from .episodes import render as voice_and_render

    shots = [dict(role=r, image=r, actor="none", story=story) for r in order]
    result = voice_and_render(story["title"], beats_of(story), dest, log, shots)
    meta = json.loads((dest / "story.json").read_text())
    meta.update(revised_from=original.name, edit_requests=requests, edit_results=results)
    (dest / "story.json").write_text(json.dumps(meta, indent=2))
    return result
