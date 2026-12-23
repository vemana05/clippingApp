"""Frame-by-frame cut-out animation in the style of horror story shorts.

Each story beat becomes a "move": a short animated shot where puppet parts
(the creature, the viewer's own hands, the narrator, footprints) move over a
flattened background plate. The threat escalates through the story: a glimpse
in the doorway, then closer, reaching, rising into frame, and a final stare.
"""

import math
import re
import subprocess

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from . import ROOT
from .puppets import sprite

W, H = 1080, 1920
PW, PH = 1210, 2150
FPS = 30

NARRATOR = {"woman", "phone", "panic", "tears", "fear", "self", "look", "double", "hall", "open"}
MAN = {"guard", "taken", "old"}
THREAT = {"shadow", "hand", "glove", "rope", "close", "chain", "camera", "monitor", "stairs"}
SCARES = {"rise", "stare"}

# Sound cues each move asks for: (fraction of the beat, effect, gain).
SOUNDS = {
    "lurk": [(0.02, "rumble", 0.8)],
    "approach": [(0.15, "step", 0.8), (0.45, "step", 0.9), (0.75, "step", 1.0)],
    "reach": [(0.05, "whoosh", 1.0)],
    "rise": [(0.25, "sting", 1.0)],
    "stare": [(0.0, "sting", 1.2), (0.05, "rumble", 1.0)],
    "steps": [(i / 7 + 0.02, "step", 0.6 + i * 0.07) for i in range(7)],
    "narrator_scared": [(0.1, "heart", 0.9)],
}


def plan(beats):
    """Choose one animated move per beat, escalating the threat over time."""
    n = len(beats)
    moves = []
    for i, (art, line) in enumerate(beats):
        p = i / max(1, n - 1)
        low = line.casefold()
        if i == 0:
            move = "lurk"
        elif i == n - 1:
            move = "stare"
        elif re.search(r"\bfoot(step|print)s?\b|\bsteps?\b|\bwalk", low):
            move = "steps"
        elif art in THREAT or re.search(r"\b(hand|arm|reach|grab|touch|finger)", low) and p > 0.4:
            move = "lurk" if p < 0.35 else "reach" if "hand" in low or art == "hand" else ["approach", "rise", "reach"][i % 3]
        elif art in MAN:
            move = "man"
        elif art in NARRATOR:
            move = "narrator_scared" if p > 0.35 else "narrator"
        else:
            move = "object"
        moves.append(move)
    # Keep the creature on screen often enough: force escalating threat shots
    # into the back half if the writer chose mostly props and people.
    for frac, move in ((0.3, "lurk"), (0.55, "approach"), (0.75, "reach"), (0.88, "rise")):
        k = round(frac * (n - 1))
        if 0 < k < n - 1 and moves[k] in ("object", "narrator", "narrator_scared", "man"):
            moves[k] = move
    return moves


def sound_cues(beats, starts):
    """Timed sound effects that match the animation, for the mixer."""
    cues = []
    for move, a, b in zip(plan(beats), starts, starts[1:]):
        for frac, kind, gain in SOUNDS.get(move, []):
            cues.append((a + frac * (b - a), kind, gain))
    return cues


def label_for(line):
    """Short on-screen tag for times, rules and counts, e.g. 3:12 or RULE FOUR."""
    m = re.search(r"\b\d{1,2}:\d{2}\s*(?:am|pm|a\.m\.|p\.m\.)?", line, re.I)
    if m:
        return m.group(0).upper().replace(".", "")
    m = re.search(r"\b(rule|floor|room|step|day|night|number|apartment)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen)\b", line, re.I)
    if m:
        return m.group(0).upper()
    m = re.search(r"\b\d+\s+[a-z]+", line, re.I)
    if m and len(m.group(0)) <= 14:
        return m.group(0).upper()
    return None


def ease(x):
    x = min(1.0, max(0.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def tremble(t, amp, seed=0.0):
    return amp * (math.sin(t * 37 + seed) + 0.6 * math.sin(t * 23 + 1 + seed))


PLACES = {
    "apartment": "old apartment",
    "gym": "old school gym",
    "cemetery": "cemetery",
    "elevator": "apartment building elevator hallway",
    "motel": "roadside motel",
}
STYLE = (
    ", no people, nobody, empty, (flat 2D cartoon background art:1.3), thick dark outlines, "
    "muted olive brown and grey palette, dim sickly light, deep shadows, creepy, clean flat shapes"
)


def flatten(img, dark=1.0):
    """Turn a painting into a flat, muted cut-out style backdrop."""
    img = img.convert("RGB").resize((PW, PH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))
    img = img.quantize(30, method=Image.Quantize.MEDIANCUT).convert("RGB")
    img = ImageEnhance.Color(img).enhance(0.68)
    img = ImageEnhance.Brightness(img).enhance(0.82 * dark)
    return Image.blend(img, Image.new("RGB", img.size, (58, 52, 38)), 0.16)


def drawn_room(kind):
    """Code-drawn fallback backdrop when ComfyUI is not available."""
    import io, resvg_py

    wall, floor, trim = "#4a4536", "#2f2a22", "#2a241d"
    body = f'<rect width="432" height="768" fill="{wall}"/>'
    body += "".join(f'<rect x="{x}" y="0" width="3" height="560" fill="#433e30"/>' for x in range(18, 432, 36))
    body += f'<rect y="560" width="432" height="208" fill="{floor}"/><rect y="548" width="432" height="16" fill="{trim}"/>'
    if kind in ("door", "wide"):
        x = 150 if kind == "door" else 270
        body += f'<rect x="{x}" y="250" width="120" height="305" fill="#3a2b22" stroke="#141110" stroke-width="6"/>'
        body += f'<rect x="{x+16}" y="270" width="88" height="110" fill="#33261e" stroke="#141110" stroke-width="4"/>'
        body += f'<circle cx="{x+100}" cy="410" r="8" fill="#b89548" stroke="#141110" stroke-width="3"/>'
    if kind == "wide":
        body += '<rect x="40" y="200" width="150" height="170" fill="#1c2430" stroke="#141110" stroke-width="7"/><path d="M115 200V370M40 285H190" stroke="#141110" stroke-width="6"/>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}" viewBox="0 0 432 768">{body}</svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))).convert("RGB")


def plates(place, folder, log, painted):
    """Backgrounds for one story: a wide room, a doorway, a close wall, and a dark version."""
    out = {}
    where = PLACES.get(place, place)
    prompts = {
        "wide": f"empty {where} interior at night, wide view",
        "door": f"a closed door at the end of a dark hallway, {where}",
        "wall": f"dark corner and wall of an {where} at night, close view",
    }
    ai = False
    if painted:
        try:
            from . import comfy

            comfy.ensure()
            ai = True
        except Exception as exc:  # fall back to drawn rooms
            log(f"Using drawn backgrounds ({exc})")
    import secrets

    seed = secrets.randbits(30)
    for i, (key, text) in enumerate(prompts.items()):
        if ai:
            log(f"Painting background {i+1} of 3")
            path = folder / f"plate_{key}.png"
            comfy.draw(text + STYLE, seed + i, path, painted=True)
            out[key] = flatten(Image.open(path))
        else:
            out[key] = drawn_room(key)
    out["dark"] = ImageEnhance.Brightness(out["wide"]).enhance(0.38)
    return out


def camera(plate, zoom, cx=0.5, cy=0.5, dx=0.0, dy=0.0):
    vw = PW / zoom
    vh = min(vw * H / W, PH)
    x = max(0, min(max(cx * PW - vw / 2 + dx, 0), PW - vw))
    y = max(0, min(max(cy * PH - vh / 2 + dy, 0), PH - vh))
    return plate.resize((W, H), Image.BILINEAR, box=(x, y, x + vw, y + vh)).convert("RGBA")


_CACHE = {}


def _prepared(img, scale, rot, alpha):
    """Resize/rotate/fade a sprite, reusing results for near-identical poses."""
    key = (id(img), round(scale / 0.006), round(rot * 2), round(alpha * 20))
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    scale, rot, alpha = key[1] * 0.006, key[2] / 2, key[3] / 20
    if abs(scale - 1.0) > 1e-3:
        img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.BILINEAR)
    if rot:
        img = img.rotate(rot, Image.BILINEAR, expand=True)
    if alpha < 1.0:
        img = img.copy()
        img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    if len(_CACHE) > 600:
        _CACHE.clear()
    _CACHE[key] = img
    return img


def put(canvas, img, x, y, scale=1.0, rot=0.0, alpha=1.0, anchor=(0.5, 0.5)):
    img = _prepared(img, scale, rot, alpha)
    left = round(x - img.width * anchor[0])
    top = round(y - img.height * anchor[1])
    if left >= W or top >= H or left + img.width <= 0 or top + img.height <= 0:
        return
    canvas.alpha_composite(img, (max(0, left), max(0, top)), (max(0, -left), max(0, -top)))


def vignette():
    """Dark edges that pull the eye to the centre of the frame."""
    import numpy as np

    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H * 0.47) / (H * 0.6)) ** 2)
    alpha = (np.clip((r - 0.42) / 0.6, 0, 1) ** 1.4 * 215).astype("uint8")
    out = Image.new("RGBA", (W, H), (6, 5, 4, 0))
    out.putalpha(Image.fromarray(alpha, "L"))
    return out


def tag(text):
    font = ImageFont.truetype(str(ROOT / "fonts/Montserrat-Black.ttf"), 84)
    box = ImageDraw.Draw(Image.new("RGB", (1, 1))).textbbox((0, 0), text, font=font)
    w, h = box[2] - box[0] + 80, box[3] - box[1] + 52
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 14, fill=(176, 22, 26, 235))
    d.text((40 - box[0], 26 - box[1]), text, font=font, fill=(255, 244, 236))
    return img


class Scene:
    def __init__(self, plates_, drawings, place):
        self.plates = plates_
        self.drawings = drawings
        self.vignette = vignette()
        self.dim = Image.new("RGBA", (W, H), (0, 0, 0, 70))
        self.flash = Image.new("RGBA", (W, H), (235, 230, 220, 0))
        self.objects = {}

    def object_plate(self, art, label=None):
        key = (art, label)
        if key not in self.objects:
            import io, resvg_py

            svg = self.drawings.get(art)
            if art in ("clock", "clock2") and label and re.match(r"\d{1,2}:\d{2}", label):
                from .cartoon import clockface

                svg = clockface(re.match(r"\d{1,2}:\d{2}", label).group(0))
            if svg is None:
                self.objects[key] = None
            else:
                doc = f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}" viewBox="0 0 432 768">{svg}</svg>'
                img = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=doc)))).convert("RGB")
                self.objects[key] = ImageEnhance.Brightness(ImageEnhance.Color(img).enhance(0.7)).enhance(0.8)
        return self.objects[key]

    def figure(self, canvas, x, head_y, scale, rot=0.0, grin=0.0, alpha=1.0):
        """The creature: long coat below a pale head, pivoting together."""
        body = sprite("body", 1.0)
        put(canvas, body, x + math.sin(math.radians(rot)) * 120 * scale, head_y + 230 * scale, scale, rot * 0.5, alpha, (0.5, 0.0))
        put(canvas, sprite("head", 1.0, grin=grin), x, head_y, scale, rot, alpha)

    def hands(self, canvas, t, amp):
        put(canvas, sprite("hand", 1.0), 330 + tremble(t, amp), 1930 + tremble(t, amp, 2), 1.15, 8 + tremble(t, amp * 0.4, 1), 1, (0.5, 1.0))
        put(canvas, sprite("hand", 1.0, flip=True), 750 + tremble(t, amp, 4), 1930 + tremble(t, amp, 5), 1.15, -8 + tremble(t, amp * 0.4, 3), 1, (0.5, 1.0))

    def frame(self, move, art, u, t, dur, label, f, beat_index, text=None):
        shake = {"approach": 3, "reach": 4, "rise": 7, "stare": 6, "narrator_scared": 3}.get(move, 0) * (0.5 + u)
        sx, sy = tremble(t, shake, 7), tremble(t, shake, 9)
        if move == "object" and self.object_plate(art, text) is not None:
            canvas = camera(self.object_plate(art, text), 1.0 + 0.16 * ease(u), 0.5, 0.45, sx, sy)
        elif move == "object":
            canvas = camera(self.plates["wall"], 1.0 + 0.12 * ease(u), 0.5, 0.5, sx, sy)
        elif move == "lurk":
            canvas = camera(self.plates["door"], 1.04 + 0.08 * ease(u), 0.5, 0.5, sx, sy)
            lean = ease(min(1, u * 2.2))
            self.figure(canvas, 1240 - 400 * lean, 700, 0.62, -6 + 4 * math.sin(t * 1.3), 0.0, 0.94)
        elif move == "approach":
            canvas = camera(self.plates["wide"], 1.02 + 0.1 * ease(u), 0.5, 0.5, sx, sy)
            s = 0.42 + 0.9 * ease(u) ** 1.4
            self.figure(canvas, 540 + sx, 980 - 360 * ease(u), s, 3 * math.sin(t * 1.1), 0.4 * ease(u))
            self.hands(canvas, t, 4 + 6 * u)
        elif move == "reach":
            canvas = camera(self.plates["wall"], 1.03 + 0.05 * ease(u), 0.5, 0.5, sx, sy)
            arm = sprite("arm", 1.0)
            tip = -120 + 1420 * ease(min(1, u * 1.25))
            put(canvas, arm, 600 + 40 * math.sin(t * 0.9), tip, 1.45, 6 + 3 * math.sin(t * 1.7), 1, (0.5, 1.0))
            self.hands(canvas, t, 6 + 8 * u)
        elif move == "rise":
            canvas = camera(self.plates["dark"], 1.05, 0.5, 0.5, sx, sy)
            up = ease(min(1, u * 1.6))
            grin = 0.0 if u < 0.45 else 0.5 if u < 0.6 else 1.0
            self.figure(canvas, 540 + sx, 2350 - 1450 * up, 1.45, 5 * math.sin(t * 0.9), grin)
            self.hands(canvas, t, 9)
        elif move == "stare":
            canvas = camera(self.plates["dark"], 1.1, 0.5, 0.5, sx, sy)
            grin = 0.5 if u < 0.25 else 1.0
            put(canvas, sprite("head", 1.0, grin=grin), 540 + sx, 880 + sy, 2.45 + 0.35 * ease(u), 10 * ease(u * 1.4) + tremble(t, 1.2))
        elif move == "steps":
            canvas = camera(self.plates["wide"], 1.03 + 0.05 * ease(u), 0.5, 0.55, sx, sy)
            for i in range(7):
                if u >= i / 7:
                    k = i / 6
                    put(canvas, sprite("footprint", 1.0), 540 + (70 if i % 2 else -70) * (0.4 + k), 1120 + 700 * k, 0.45 + 0.9 * k, 180 + (8 if i % 2 else -8), min(1, (u - i / 7) * 14) * 0.9)
        elif move in ("narrator", "narrator_scared", "man"):
            canvas = camera(self.plates["wall"], 1.02 + 0.06 * ease(u), 0.5, 0.5, sx, sy)
            scared = move == "narrator_scared"
            kind = "man" if move == "man" else "woman"
            bust = sprite("person", 1.0, kind=kind, scared=scared, hair="#3b2f2a" if kind == "man" else "#1b1820", top="#3c4a3e" if kind == "man" else "#5b3a3a")
            put(canvas, bust, 540 + (tremble(t, 4) if scared else 0), 1960 + 10 * math.sin(t * 2.2), 1.55, tremble(t, 0.8) if scared else 0, 1, (0.5, 1.0))
        else:  # establish
            canvas = camera(self.plates["wide"], 1.0 + 0.1 * ease(u), 0.5, 0.5, sx, sy)
        canvas.alpha_composite(self.vignette)
        # Flickering light, stronger as the story escalates.
        flick = (math.sin(f * 0.37) + math.sin(f * 1.91 + beat_index)) > 1.72
        if flick:
            canvas.alpha_composite(self.dim)
        if move in SCARES and t < 0.1:
            self.flash.putalpha(int(200 * (1 - t / 0.1)))
            canvas.alpha_composite(self.flash)
        if label is not None and t > 0.25:
            pop = min(1.0, (t - 0.25) / 0.18)
            put(canvas, label, W / 2, 330, 0.6 + 0.4 * pop + 0.08 * math.sin(pop * math.pi))
        return canvas.convert("RGB")


def render(beats, starts, dest, log, place, painted):
    """Animate every frame and return the silent video plus one still per beat."""
    import imageio_ffmpeg
    from .cartoon import drawings

    folder = dest / "illustrations"
    folder.mkdir(exist_ok=True)
    moves = plan(beats)
    scene = Scene(plates(place, folder, log, painted), drawings, place)
    target = folder / "animation.mp4"
    proc = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", str(target)],
        stdin=subprocess.PIPE,
    )
    stills = []
    try:
        for i, ((art, line), move) in enumerate(zip(beats, moves)):
            log(f"Animating scene {i+1} of {len(beats)} · {move.replace('_', ' ')}")
            a, b = starts[i], starts[i + 1]
            n = max(1, b - a)
            text = label_for(line)
            label = tag(text) if text else None
            still = folder / f"scene{i:04}.png"
            for k in range(n):
                img = scene.frame(move, art, k / max(1, n - 1), k / FPS, n / FPS, label, a + k, i, text)
                if k == int(n * 0.6):
                    img.save(still)
                proc.stdin.write(img.tobytes())
            stills.append(dict(move=move, image=str(still.relative_to(dest)), label=text))
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        from .storyboard import SceneError

        raise SceneError("The animation encoder failed. Please retry.")
    return target, stills
