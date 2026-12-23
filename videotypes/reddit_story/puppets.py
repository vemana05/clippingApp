"""Cut-out puppet parts for animated horror scenes, drawn as flat vector art.

Every part is drawn on its own canvas so the animator can move, rotate and
scale it independently (reaching arms, rising heads, trembling hands).
"""

import functools
import io

import resvg_py
from PIL import Image

INK = "#141110"
PALE = "#d8d4c4"
PALE_SHADE = "#a9a596"
SKIN = "#e2ad88"
SKIN_SHADE = "#bf8466"


def _svg(width, height, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" stroke-linejoin="round" stroke-linecap="round">{body}</svg>'
    )


def _p(d, fill, width=7, stroke=INK):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


def monster_head(grin=0.0):
    """Pale long face, hollow eyes, a grin that widens with `grin` (0..1)."""
    w, h = 420, 560
    b = []
    # Wispy dark hair behind the head.
    b.append(_p("M70 210 Q60 70 210 48 Q360 60 352 205 L330 150 L300 190 L270 120 L230 170 L200 105 L160 168 L120 118 L100 190 Z", "#1d1b1f"))
    # Face.
    b.append(_p("M78 200 Q80 70 210 66 Q342 70 344 200 L336 380 Q320 500 210 528 Q100 500 86 380 Z", PALE, 8))
    # Cheek shading and hollows.
    b.append(_p("M96 300 Q120 360 112 430 Q96 400 92 330 Z", PALE_SHADE, 0))
    b.append(_p("M326 300 Q300 360 310 430 Q326 400 330 330 Z", PALE_SHADE, 0))
    # Hollow eyes with dripping stains.
    for x in (150, 272):
        b.append(f'<ellipse cx="{x}" cy="250" rx="50" ry="62" fill="#050505" stroke="{INK}" stroke-width="6"/>')
        b.append(_p(f"M{x-6} 310 L{x-2} 372 L{x+4} 312 Z", "#050505", 0))
        b.append(f'<circle cx="{x+14}" cy="234" r="5" fill="#3a3a3a"/>')
    # Thin nose slits.
    b.append(_p("M200 330 L194 350 M222 330 L228 350", "none", 5))
    # Grin: a crescent that opens into rows of teeth.
    top = 402 - 14 * grin
    bottom = 420 + 70 * grin
    left, right = 118 - 22 * grin, 304 + 22 * grin
    b.append(_p(f"M{left} {top-18} Q210 {top+10} {right} {top-18} Q{right-14} {bottom} 210 {bottom} Q{left+14} {bottom} {left} {top-18} Z", "#0a0707", 6))
    if grin > 0.15:
        teeth = []
        n = 13
        for i in range(n):
            x0 = left + 12 + i * (right - left - 24) / n
            x1 = x0 + (right - left - 24) / n
            teeth.append(f"M{x0:.1f} {top-6:.1f} L{(x0+x1)/2:.1f} {top+14+10*grin:.1f} L{x1:.1f} {top-6:.1f}")
            mid = (x0 + x1) / 2
            half = (right - left) / 2
            # Follow the curved lower lip so teeth stay inside the mouth.
            lip = top - 18 + (bottom - top + 18) * max(0.0, 1 - ((mid - 210) / half) ** 2) * 0.92
            if lip - (top + 16) > 26:
                teeth.append(f"M{x0:.1f} {lip:.1f} L{mid:.1f} {lip-16-10*grin:.1f} L{x1:.1f} {lip:.1f}")
        b.append(_p(" ".join(teeth), "#e9e4d0", 2))
    # Stitched mouth corners.
    b.append(_p(f"M{left} {top-18} L{left-26} {top-44} M{right} {top-18} L{right+26} {top-44}", "none", 5))
    return _svg(w, h, "".join(b))


def monster_body():
    """Long neck and narrow dark coat, drawn below a head of the same width."""
    w, h = 420, 1000
    b = [
        _p("M178 0 L242 0 L250 180 L170 180 Z", PALE_SHADE, 7),
        _p("M60 1000 L86 260 Q110 175 210 165 Q310 175 334 260 L360 1000 Z", "#24212a", 8),
        _p("M166 175 L210 330 L254 175", "none", 7, "#0e0c12"),
        _p("M200 360 L210 980", "none", 6, "#0e0c12"),
    ]
    return _svg(w, h, "".join(b))


def monster_arm(length=1100):
    """A very long, thin arm ending in a bony hand; anchored at the top centre."""
    w, h = 300, length + 330
    b = [
        _p(f"M120 0 L180 0 L172 {length*0.48} L166 {length} L134 {length} L128 {length*0.48} Z", PALE_SHADE, 7),
        f'<circle cx="150" cy="{length*0.48}" r="26" fill="{PALE}" stroke="{INK}" stroke-width="6"/>',
        _p(f"M112 {length} Q150 {length+40} 188 {length} L196 {length+70} L104 {length+70} Z", PALE, 7),
    ]
    for i, dx in enumerate((-66, -24, 24, 66)):
        tip = length + 300 - abs(dx) * 0.6
        knuckle = length + 165 - abs(dx) * 0.3
        x0 = 150 + dx * 0.45
        b.append(_p(f"M{x0} {length+60} L{150+dx*0.8} {knuckle} L{150+dx} {tip}", "none", 15, INK))
        b.append(_p(f"M{x0} {length+60} L{150+dx*0.8} {knuckle} L{150+dx} {tip}", "none", 8, PALE))
        b.append(f'<circle cx="{150+dx*0.8}" cy="{knuckle}" r="8" fill="{PALE}" stroke="{INK}" stroke-width="4"/>')
    return _svg(w, h, "".join(b))


def pov_hand(sleeve="#3a4658", flip=False):
    """The viewer's own raised hand and sleeve, entering from the bottom edge."""
    w, h = 300, 560
    b = [
        _p("M70 560 L96 300 Q150 270 214 300 L236 560 Z", sleeve, 8),
        _p("M84 330 Q150 300 222 330 L216 360 Q150 334 90 362 Z", "#2a3342", 5),
        _p("M96 300 Q86 230 100 186 L112 120 Q122 98 134 122 L136 182 L146 92 Q158 70 170 94 L168 178 L182 104 Q196 84 206 108 L200 190 L214 140 Q228 124 236 146 L224 236 Q214 290 196 300 Z", SKIN, 7),
        _p("M120 250 Q150 270 186 246", "none", 5, SKIN_SHADE),
    ]
    body = "".join(b)
    if flip:
        body = f'<g transform="translate({w} 0) scale(-1 1)">{body}</g>'
    return _svg(w, h, body)


def person(kind="woman", scared=False, hair="#1b1820", top="#5b3a3a"):
    """A head-and-shoulders bust; `scared` widens the eyes and opens the mouth."""
    w, h = 620, 760
    b = []
    if kind == "woman":
        b.append(_p("M150 380 Q120 120 310 92 Q500 120 470 380 L500 560 L120 560 Z", hair, 8))
    b.append(_p("M60 760 Q70 560 230 520 L390 520 Q550 560 560 760 Z", top, 8))
    b.append(_p("M262 440 L358 440 L362 540 Q310 566 258 540 Z", SKIN_SHADE, 7))
    b.append(_p("M190 260 Q194 140 310 136 Q426 140 430 260 L424 360 Q404 470 310 486 Q216 470 196 360 Z", SKIN, 8))
    if kind == "woman":
        b.append(_p("M180 270 Q200 130 310 126 Q420 130 440 270 Q380 180 310 190 Q240 180 180 270 Z", hair, 7))
    else:
        b.append(_p("M188 250 Q190 130 310 122 Q430 130 432 250 Q380 190 310 196 Q240 190 188 250 Z", hair, 7))
        b.append(_p("M206 380 Q230 470 310 478 Q390 470 414 380 Q380 420 310 424 Q240 420 206 380 Z", "#4a4038", 6))
    for x in (258, 362):
        if scared:
            b.append(f'<ellipse cx="{x}" cy="300" rx="30" ry="34" fill="#f6efdc" stroke="{INK}" stroke-width="6"/>')
            b.append(f'<circle cx="{x}" cy="302" r="8" fill="{INK}"/>')
        else:
            b.append(f'<ellipse cx="{x}" cy="302" rx="24" ry="16" fill="#f6efdc" stroke="{INK}" stroke-width="6"/>')
            b.append(f'<circle cx="{x}" cy="303" r="11" fill="{INK}"/>')
        b.append(_p(f"M{x-34} {262 if scared else 272} Q{x} {244 if scared else 262} {x+34} {262 if scared else 272}", "none", 8))
    b.append(_p("M304 320 L292 372 L318 376", "none", 5, SKIN_SHADE))
    if scared:
        b.append(f'<ellipse cx="310" cy="420" rx="26" ry="32" fill="#2a0f12" stroke="{INK}" stroke-width="6"/>')
    else:
        b.append(_p("M276 414 Q310 428 344 414", "none", 6))
    return _svg(w, h, "".join(b))


def footprint():
    w, h = 120, 220
    b = [
        _p("M30 120 Q20 60 60 50 Q100 60 92 120 Q88 180 60 210 Q34 180 30 120 Z", "#101317", 5, "#8fa3ad"),
        _p("M44 90 Q58 74 76 86", "none", 5, "#c9dbe2"),
    ]
    for x, y, r in ((34, 30, 11), (54, 20, 12), (74, 22, 11), (90, 34, 9)):
        b.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#101317" stroke="#8fa3ad" stroke-width="4"/>')
    return _svg(w, h, "".join(b))


def coin():
    return _svg(120, 120, f'<circle cx="60" cy="60" r="50" fill="#c9a24a" stroke="{INK}" stroke-width="7"/><circle cx="60" cy="60" r="30" fill="none" stroke="#8a6a26" stroke-width="5"/>')


@functools.lru_cache(maxsize=64)
def sprite(name, scale=1.0, **options):
    """Rasterise one part to an RGBA image at `scale` times its drawn size."""
    maker = {
        "head": monster_head,
        "body": monster_body,
        "arm": monster_arm,
        "hand": pov_hand,
        "person": person,
        "footprint": footprint,
        "coin": coin,
    }[name]
    svg = maker(**options)
    if scale != 1.0:
        import re

        w, h = (int(v) for v in re.search(r'width="(\d+)" height="(\d+)"', svg).groups())
        svg = svg.replace(f'width="{w}" height="{h}"', f'width="{round(w*scale)}" height="{round(h*scale)}"', 1)
    png = bytes(resvg_py.svg_to_bytes(svg_string=svg))
    return Image.open(io.BytesIO(png)).convert("RGBA")
