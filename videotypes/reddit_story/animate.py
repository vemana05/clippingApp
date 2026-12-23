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
SCARES = {"rise", "stare"}

# Every animated shot a story line can use. The writer picks one per line;
# guess() reads the line itself when it does not, or picks badly.
MENU = {
    "narrator": "the narrator talking, calm",
    "narrator_scared": "the narrator frightened",
    "man": "another person talking or being described",
    "ghost": "a person who is dead or should not be there, pale and flickering",
    "prop": "close-up of this line's picture or object",
    "screen": "this line's picture on a security monitor, phone or recording",
    "clock": "a clock ticking to the time said in the line",
    "lights_out": "the lights flicker and go out",
    "door": "a door shaking, knocking, locking or opening",
    "hands": "the narrator's own trembling hands, holding or receiving something",
    "footprints": "footprints or footsteps appearing",
    "lurk": "something glimpsed watching from a doorway",
    "approach": "something walking closer",
    "reach": "a long arm reaching for the narrator",
    "rise": "the creature rising into view, a jump scare",
    "stare": "the creature's grinning face, close up",
}
MONSTER = {"lurk", "approach", "reach", "rise", "stare"}
# Shots the line names so plainly that they beat a generic writer pick.
STRONG = {"clock", "screen", "lights_out", "footprints", "ghost", "door"}

# Sound cues each move asks for: (fraction of the beat, effect, gain).
SOUNDS = {
    "lurk": [(0.02, "rumble", 0.8)],
    "approach": [(0.15, "step", 0.8), (0.45, "step", 0.9), (0.75, "step", 1.0)],
    "reach": [(0.05, "whoosh", 1.0)],
    "rise": [(0.25, "sting", 1.0)],
    "stare": [(0.0, "sting", 1.2), (0.05, "rumble", 1.0)],
    "footprints": [(i / 7 + 0.02, "step", 0.6 + i * 0.07) for i in range(7)],
    "narrator_scared": [(0.1, "heart", 0.9)],
    "ghost": [(0.05, "breath", 0.7), (0.1, "rumble", 0.6)],
    "screen": [(0.03, "phone", 0.25)],
    "clock": [(i / 8, "wood", 0.35) for i in range(8)],
    "lights_out": [(0.1, "metal", 0.4), (0.48, "door", 0.6), (0.52, "rumble", 0.9)],
    "door": [(0.2, "door", 0.9), (0.36, "door", 1.0), (0.52, "door", 1.1)],
    "hands": [(0.1, "heart", 0.7)],
}

THREAT = r"\b(something|someone|somebody|figure|shape|creature|thing|shadow|grin(ning)?|teeth|eyes|watching|behind me|cold hand|it was (there|standing|inside|here))\b|\bsomething cold\b"
HAND_WORDS = r"\b(hand|hands|arm|reach(ed|ing)?|grab(bed)?|touch(ed)?|finger|pull(ed)?|put)\b"


def guess(art, line, i, n):
    """Pick the shot that shows what this line is about."""
    low = line.casefold()
    has = lambda pat: re.search(pat, low)
    p = i / max(1, n - 1)
    threat = has(THREAT)
    if has(r"\bclock\b") or art in ("clock", "clock2") or len(re.findall(r"\b\d{1,2}:\d{2}", low)) > 1:
        return "clock"
    if has(r"\b(lights?|power|bulbs?|lamps?)\b[^.]*\b(off|out|died|flicker)|\bturned off\b|\bwent dark\b|\bpitch black\b"):
        return "lights_out"
    if has(r"\bfoot(print|step)s?\b|\bwalked\b|\bsteps\b"):
        return "footprints"
    if has(r"\bknock(s|ed|ing)?\b|\bbang(ed|ing)? on\b|\bpound(ed|ing)?\b"):
        return "door"
    if threat:
        if has(HAND_WORDS):
            return "reach"
        if has(r"\b(closer|coming|toward|towards|crawl|walk)"):
            return "approach"
        if has(r"\b(face|grin|grinning|smil|teeth|behind me|stood up|rose)"):
            return "rise" if i < n - 1 else "stare"
        return "lurk" if p < 0.6 else "rise"
    if has(r"\b(died|dead|ghost|buried|funeral|passed away|corpse|grave)\b"):
        return "ghost"
    if has(r"\b(cameras?|footage|monitor|screen|recording|video|feed|tape)\b") or art in ("monitor", "camera", "old", "self", "fear"):
        return "screen"
    if has(r"\b(knock(ed|ing)?|lock(ed)?|unlock(ed)?|deadbolt|doorknob|handle)\b") or art in ("lock", "chain", "porch", "office", "lift", "close"):
        return "door"
    if has(r"\b(my hands?|in my hand|held out|holding out)\b") or art == "hand":
        return "hands"
    if has(r"\b(scream|froze|frozen|shaking|shook|panic|terrified|couldn.t breathe|ran\b|run\b|heart)"):
        return "narrator_scared"
    if art in MAN:
        return "man"
    if art in NARRATOR:
        return "narrator_scared" if p > 0.6 else "narrator"
    return "prop"


def plan(beats, picks=None):
    """One shot per line, matched to what the line says."""
    n = len(beats)
    picks = list(picks or []) + [None] * n
    moves = []
    for i, (art, line) in enumerate(beats):
        rule = guess(art, line, i, n)
        pick = picks[i]
        if pick not in MENU:
            move = rule
        elif pick in MONSTER and not re.search(THREAT, line.casefold()) and rule not in MONSTER:
            move = rule  # no creature on lines that never mention it
        elif rule in STRONG and pick in ("narrator", "narrator_scared", "man", "prop"):
            move = rule
        else:
            move = pick
        moves.append(move)
    if n and not MONSTER & set(moves):
        moves[-1] = "stare"  # every short still ends on the creature
    return moves


def finale(moves, i):
    """The last line cuts to the creature's face partway through."""
    return i == len(moves) - 1 and moves[i] in MONSTER - {"stare"}


def sound_cues(beats, starts, picks=None):
    """Timed sound effects that match the animation, for the mixer."""
    if beats and beats[0][0].startswith("lib_"):
        from .shorts import sound_cues as short_cues

        return short_cues(beats, starts, picks)
    cues = []
    moves = plan(beats, picks)
    for i, (move, a, b) in enumerate(zip(moves, starts, starts[1:])):
        for frac, kind, gain in SOUNDS.get(move, []):
            cues.append((a + frac * (b - a), kind, gain))
        if finale(moves, i):
            cues.append((a + 0.62 * (b - a), "sting", 1.2))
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
    img = ImageEnhance.Brightness(img).enhance(0.97 * dark)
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
    out["dark"] = ImageEnhance.Brightness(out["wide"]).enhance(0.45)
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
                self.objects[key] = ImageEnhance.Brightness(ImageEnhance.Color(img).enhance(0.75)).enhance(0.95)
        return self.objects[key]

    def figure(self, canvas, x, head_y, scale, rot=0.0, grin=0.0, alpha=1.0):
        """The creature: long coat below a pale head, pivoting together."""
        body = sprite("body", 1.0)
        put(canvas, body, x + math.sin(math.radians(rot)) * 120 * scale, head_y + 230 * scale, scale, rot * 0.5, alpha, (0.5, 0.0))
        put(canvas, sprite("head", 1.0, grin=grin), x, head_y, scale, rot, alpha)

    def hands(self, canvas, t, amp):
        put(canvas, sprite("hand", 1.0), 330 + tremble(t, amp), 1930 + tremble(t, amp, 2), 1.15, 8 + tremble(t, amp * 0.4, 1), 1, (0.5, 1.0))
        put(canvas, sprite("hand", 1.0, flip=True), 750 + tremble(t, amp, 4), 1930 + tremble(t, amp, 5), 1.15, -8 + tremble(t, amp * 0.4, 3), 1, (0.5, 1.0))

    def svg_plate(self, key, svg):
        if key not in self.objects:
            import io, resvg_py

            doc = f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{PH}" viewBox="0 0 432 768">{svg}</svg>'
            img = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=doc)))).convert("RGB")
            self.objects[key] = ImageEnhance.Brightness(ImageEnhance.Color(img).enhance(0.75)).enhance(0.95)
        return self.objects[key]

    def clock_plate(self, time):
        from .cartoon import clockface

        return self.svg_plate(("clock", time), clockface(time))

    def screen_plate(self, art, me=False):
        """This line's picture shown on a grainy green security monitor."""
        key = ("screen", art, me)
        if key not in self.objects:
            import numpy as np

            if me:  # the narrator herself, calm, caught on camera
                inner = self.plates["wall"].convert("RGBA")
                bust = sprite("person", 1.0, kind="woman", scared=False, hair="#1b1820", top="#5b3a3a")
                bust = bust.resize((round(bust.width * 1.9), round(bust.height * 1.9)))
                inner.alpha_composite(bust, ((PW - bust.width) // 2, PH - bust.height))
                hand = sprite("hand", 1.0, flip=True)
                hand = hand.resize((round(hand.width * 1.6), round(hand.height * 1.6)))
                inner.alpha_composite(hand, (PW - hand.width - 60, PH - hand.height - 200))
                inner = inner.convert("RGB")
            else:
                inner = self.object_plate(art) or self.plates["wide"]
            iw, ih = 1000, 1240
            feed = ImageEnhance.Color(inner.resize((iw, ih), Image.BILINEAR)).enhance(0.1)
            feed = Image.blend(feed, Image.new("RGB", (iw, ih), (40, 90, 60)), 0.28)
            arr = np.asarray(feed).astype("int16")
            arr[::6] = (arr[::6] * 0.55).astype("int16")
            feed = Image.fromarray(arr.clip(0, 255).astype("uint8"))
            back = ImageEnhance.Brightness(self.plates["wall"]).enhance(0.35).filter(ImageFilter.GaussianBlur(10))
            d = ImageDraw.Draw(back)
            x0, y0 = (PW - iw) // 2, 330
            d.rounded_rectangle((x0 - 60, y0 - 60, x0 + iw + 60, y0 + ih + 150), 40, fill=(34, 33, 30), outline=(12, 11, 10), width=14)
            back.paste(feed, (x0, y0))
            d.ellipse((x0 + iw - 40, y0 + ih + 60, x0 + iw - 10, y0 + ih + 90), fill=(70, 160, 80))
            self.objects[key] = (back, (x0, y0, iw, ih))
        return self.objects[key]

    def ghost(self, kind):
        key = ("ghost", kind)
        if key not in self.objects:
            bust = sprite("person", 1.0, kind=kind, scared=False, hair="#8c9290", top="#5d6866")
            rgb = ImageEnhance.Brightness(ImageEnhance.Color(bust.convert("RGB")).enhance(0.05)).enhance(1.25)
            rgb = Image.blend(rgb, Image.new("RGB", rgb.size, (150, 185, 190)), 0.25).convert("RGBA")
            rgb.putalpha(bust.getchannel("A"))
            self.objects[key] = rgb
        return self.objects[key]

    def frame(self, move, art, u, t, dur, label, f, beat_index, text=None, line="", last=False):
        if last and u > 0.62:
            move, u, t = "stare", (u - 0.62) / 0.38, t - 0.62 * dur
        shake = {"approach": 3, "reach": 4, "rise": 7, "stare": 6, "narrator_scared": 3, "hands": 2}.get(move, 0) * (0.5 + u)
        sx, sy = tremble(t, shake, 7), tremble(t, shake, 9)
        low = line.casefold()
        coins = re.search(r"\b(change|coins?|quarters?|money|cash)\b", low)
        if move == "prop":
            plate = self.object_plate(art, text)
            canvas = camera(plate if plate is not None else self.plates["wall"], 1.0 + 0.16 * ease(u), 0.5, 0.45, sx, sy)
            if coins:
                for i in range(4):
                    drop = ease(min(1, max(0, u * 3 - i * 0.35)))
                    if drop:
                        put(canvas, sprite("coin", 1.0), 400 + i * 90, -100 + 1500 * drop, 1.0, i * 40, 1)
        elif move == "screen":
            me = art in NARRATOR and bool(re.search(r"\b(i'm|i am|i was|me|myself|my own)\b", low))
            back, (x0, y0, iw, ih) = self.screen_plate(art, me)
            canvas = camera(back, 1.0 + 0.12 * ease(u), 0.5, 0.42, sx, sy)
            d = ImageDraw.Draw(canvas)
            z = (1.0 + 0.12 * ease(u))
            if int(t * 2) % 2 == 0:
                d.ellipse((120, 300, 160, 340), fill=(220, 30, 30))
            font = ImageFont.truetype(str(ROOT / "fonts/Montserrat-Black.ttf"), 44)
            d.text((175, 296), "REC", font=font, fill=(235, 235, 225))
            stamp = (text if text and re.match(r"\d{1,2}:\d{2}", text) else "03:12") + f":{int(t) % 60:02}"
            d.text((640, 296), stamp, font=font, fill=(235, 235, 225))
            band = int((t * 340) % H)
            d.rectangle((0, band, W, band + 14), fill=(255, 255, 255, 30))
        elif move == "clock":
            times = re.findall(r"\b\d{1,2}:\d{2}", line) or ([text] if text and re.match(r"\d{1,2}:\d{2}$", text) else ["3:00"])
            now = times[0] if u < 0.55 or len(times) == 1 else times[-1]
            jolt = 14 if len(times) > 1 and 0.55 <= u < 0.6 else 0
            canvas = camera(self.clock_plate(now), 1.05 + 0.3 * ease(u), 0.5, 0.25, sx + tremble(t, jolt), sy)
        elif move == "lights_out":
            canvas = camera(self.plates["wide"], 1.02 + 0.06 * ease(u), 0.5, 0.5, sx, sy)
            if u < 0.48:
                if (math.sin(f * 0.9) + math.sin(f * 2.3)) > 0.9:
                    canvas.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 170)))
            else:
                canvas.alpha_composite(Image.new("RGBA", (W, H), (2, 2, 3, 238)))
        elif move == "door":
            hits = [0.2, 0.36, 0.52]
            kick = sum(max(0.0, 1 - abs(u - h) * 25) for h in hits)
            canvas = camera(self.plates["door"], 1.08 + 0.18 * ease(u), 0.5, 0.48, sx + tremble(t, 16 * kick), sy + 6 * kick)
        elif move == "hands":
            canvas = camera(self.plates["wall"], 1.03 + 0.05 * ease(u), 0.5, 0.5, sx, sy)
            self.hands(canvas, t, 4 + 4 * u)
            if coins:
                for i in range(3):
                    drop = ease(min(1, max(0, u * 2.5 - i * 0.3)))
                    if drop:
                        put(canvas, sprite("coin", 1.0), 520 + (i - 1) * 70, -100 + 1620 * drop, 0.9, i * 50, 1)
        elif move == "ghost":
            canvas = camera(self.plates["door"], 1.03 + 0.06 * ease(u), 0.5, 0.5, sx, sy)
            kind = "woman" if re.search(r"\b(she|her|woman|girl|mother|mom|sister|wife)\b", low) else "man"
            alpha = 0.55 + 0.25 * math.sin(t * 3) + (0.2 if (f // 3) % 7 else -0.35)
            put(canvas, self.ghost(kind), 540 + 18 * math.sin(t * 0.8), 2000 - 60 * ease(u), 1.4, 0, max(0.15, min(0.95, alpha)), (0.5, 1.0))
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
            if coins and u > 0.7:
                for i in range(3):
                    put(canvas, sprite("coin", 1.0), 470 + i * 70, 1500 + 10 * i, 0.8, i * 50, 1)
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
        elif move in ("steps", "footprints"):
            canvas = camera(self.plates["wide"], 1.03 + 0.05 * ease(u), 0.5, 0.55, sx, sy)
            for i in range(7):
                if u >= i / 7:
                    k = i / 6
                    put(canvas, sprite("footprint", 1.0), 540 + (70 if i % 2 else -70) * (0.4 + k), 1120 + 700 * k, 0.45 + 0.9 * k, 180 + (8 if i % 2 else -8), min(1, (u - i / 7) * 14))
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
        if flick and move != "lights_out":
            canvas.alpha_composite(self.dim)
        if move in SCARES and t < 0.1:
            self.flash.putalpha(int(200 * (1 - max(0, t) / 0.1)))
            canvas.alpha_composite(self.flash)
        if label is not None and t > 0.25 and move not in ("clock", "screen"):
            pop = min(1.0, (t - 0.25) / 0.18)
            put(canvas, label, W / 2, 330, 0.6 + 0.4 * pop + 0.08 * math.sin(pop * math.pi))
        return canvas.convert("RGB")


def render(beats, starts, dest, log, place, painted, picks=None):
    """Animate every frame and return the silent video plus one still per beat."""
    import imageio_ffmpeg
    from .cartoon import drawings

    folder = dest / "illustrations"
    folder.mkdir(exist_ok=True)
    moves = plan(beats, picks)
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
                img = scene.frame(move, art, k / max(1, n - 1), k / FPS, n / FPS, label, a + k, i, text, line, finale(moves, i))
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


def preview(beats, out, place="apartment", picks=None, plate_dir=None, log=print):
    """A quick sheet: one frame per line with the line under it, to approve before rendering."""
    import textwrap
    from .cartoon import drawings

    moves = plan(beats, picks)
    if plate_dir and (plate_dir / "plate_wide.png").exists():
        pl = {k: flatten(Image.open(plate_dir / f"plate_{k}.png")) for k in ("wide", "door", "wall")}
        pl["dark"] = ImageEnhance.Brightness(pl["wide"]).enhance(0.45)
    else:
        pl = {k: drawn_room(k) for k in ("wide", "door", "wall")}
        pl["dark"] = ImageEnhance.Brightness(pl["wide"]).enhance(0.45)
    scene = Scene(pl, drawings, place)
    tw, th, cap, cols = 300, 533, 190, 4
    rows = (len(beats) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + cap)), (16, 15, 14))
    font = ImageFont.truetype(str(ROOT / "fonts/Montserrat-Black.ttf"), 17)
    big = ImageFont.truetype(str(ROOT / "fonts/Montserrat-Black.ttf"), 20)
    d = ImageDraw.Draw(sheet)
    for i, ((art, line), move) in enumerate(zip(beats, moves)):
        text = label_for(line)
        last = finale(moves, i)
        u = 0.85 if last else 0.6
        img = scene.frame(move, art, u, u * 4, 4.0, tag(text) if text else None, 40 + i, i, text, line, last)
        x, y = i % cols * tw, i // cols * (th + cap)
        sheet.paste(img.resize((tw, th)), (x, y))
        name = move.replace("_", " ").upper() + ("  → FACE" if last else "")
        d.text((x + 10, y + th + 8), f"{i+1}. {name}", font=big, fill=(255, 215, 0))
        for k, row in enumerate(textwrap.wrap(line, 30)[:6]):
            d.text((x + 10, y + th + 38 + k * 24), row, font=font, fill=(235, 232, 225))
    sheet.save(out)
    return moves
