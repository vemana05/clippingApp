"""Art-directed episodes, in playback order."""

from pathlib import Path

ART = Path(__file__).with_name("art")
TITLE = "The Photo Booth"
LINES = [
    "The photo booth at my station saved my life. It hadn't been plugged in for years.",
    "At midnight, it spat out a picture of a sleeping man.",
    "I knew that coat.",
    "He was on the bench across the tracks. He'd been there since the last train left.",
    "I went over and shook his shoulder. He didn't move.",
    "Then I heard the booth click again. I went back for the picture.",
    "His eyes were open. Behind his back, he was holding a knife.",
    "I ran for the ticket office and threw the bolt.",
    "His fist hit the glass before I could even dial.",
    "The police caught him trying to pry open the door.",
    "Behind the curtain, they found pictures of six women who'd vanished from our station.",
    "Every strip started the same way. Him pretending to sleep. Somebody kind enough to stop.",
]
BEATS = [(f"booth{i:02}", line) for i, line in enumerate(LINES)]


def panel(i, target):
    """Decode a panel from the two original storyboard sheets for the video timeline."""
    from . import ffmpeg

    x = (i % 3) * 418 + 35
    y = ((i % 6) // 3) * 627 + 5
    ffmpeg(
        "-i",
        ART / f"booth{i//6}.png",
        "-vf",
        f"crop=346:616:{x}:{y},scale=1440:2560:flags=lanczos",
        "-frames:v",
        1,
        target,
    )


def framing(index, total):
    """Escalate like the reference shorts: wide, closer, first person, then the threat fills the frame."""
    p = index / max(1, total - 1)
    if index == 0:
        return "(close up:1.2) of something wrong, eerie hook shot"
    if p < 0.25:
        return ["wide shot", "medium wide shot"][index % 2]
    if p < 0.5:
        return ["medium shot", "(first person view:1.2), the viewer's small hands in the foreground"][index % 2]
    if p < 0.75:
        return ["(first person view:1.2), trembling hands in the foreground", "over the shoulder shot", "low angle shot"][index % 3]
    return ["(extreme close up:1.3)", "(first person view:1.2), hands raised in fear", "(extreme close up:1.3) of a face in the dark"][index % 3]


LURKER = "(uncanny tall pale figure with hollow black eyes and a wide grin:1.15) half hidden in the dark"


def paint_prompt(place, label, description, actor, cast, index, total=12, line=""):
    """Repeat wardrobe and setting across shots, and push the camera closer as the story escalates."""
    places = {
        "apartment": "dim old apartment at night",
        "gym": "empty old gym at night, flickering lights",
        "cemetery": "cemetery at night, bare trees, old gravestones",
        "elevator": "worn apartment elevator, flickering ceiling light",
        "motel": "roadside motel at night, rain",
    }
    people = []
    for i, role in enumerate(["lead", "guest", "man"]):
        if actor not in (role, "pair") or (actor == "pair" and i == 2):
            continue
        n = cast[i]
        hair = [
            "black curls",
            "blonde braid",
            "auburn bob",
            "dark ponytail",
            "silver pixie haircut",
            "brown waves",
            "black bun",
            "copper curls",
        ][n % 8]
        outfit = [
            "mustard hoodie",
            "maroon coat",
            "navy jacket",
            "teal sweater",
            "olive raincoat",
            "red scarf",
            "denim jacket",
        ][(n // 8 + i) % 7]
        people.append(
            (
                f"woman with {hair}"
                if i < 2
                else "middle-aged man with short hair and beard"
            )
            + ", "
            + outfit
        )
    subject = description.strip()
    if len(subject.split()) < 4 and line:
        subject = f"{subject}, {line.strip()[:120]}"
    late = index / max(1, total - 1) >= 0.5
    parts = [framing(index, total), subject[:175], *people]
    if late and index % 2 == 0:
        parts.append(LURKER)
    parts.append(places.get(place, place))
    return (
        "(flat 2D horror cartoon illustration:1.3), "
        + ", ".join(parts)
        + ", thick dark outlines, muted olive brown and grey palette, dim sickly light, deep shadows,"
        " unsettling, creepy atmosphere, clean flat shapes, cel shaded"
    )
