"""Drawn library for second-person horror shorts.

Flat vector art in the style of the reference shorts: dim warm rooms, a
protector (Grandpa, Mom or Dad), one creature, and plain props that carry the
exact words of the story (the rule on a note, the time on a clock).
Every drawing is an SVG body in a 432x768 viewBox (9:16). All designs are our own.
"""

import io
import math
from xml.sax.saxutils import escape

INK = "#12181c"
WALL = "#24363d"
WALL_DARK = "#18252b"
STRIPE = "#2c414a"
WOOD = "#6b4a2e"
WOOD_DARK = "#4a3220"
FLOOR = "#1d2427"
GLOW = "#f0b552"
CHAIR = "#5f6b3a"
CHAIR_DARK = "#4a5430"
SKIN = "#e7bd96"
SKIN_SHADE = "#c99a74"
PJ = "#d8a93a"
PJ_STRIPE = "#a8761f"
VOID = "#0c0d10"
NIGHT = "#0f1a2a"

# ---------------------------------------------------------------- cast
# Each protector: clothes, hair and how the note starts.
PROTECTORS = {
    "grandpa": dict(name="Grandpa", sleeve="#d9d2c0", shirt="#d9d2c0", top="#8a5a3a", hair="#ecebe6", greeting="Kiddo,"),
    "mom": dict(name="Mom", sleeve="#3f6f73", shirt="#e8dcc4", top="#3f6f73", hair="#5a2e22", greeting="Sweetie,"),
    "dad": dict(name="Dad", sleeve="#9c3b32", shirt="#9c3b32", top="#9c3b32", hair="#3a2a20", greeting="Buddy,"),
}

# Each creature: what it is, for the writer, and its colours.
CREATURES = {
    "hollow": dict(name="the Hollow Man", about="an original creature: tall, thin and ink-black with a smooth pale face; the face splits open down the middle", body=VOID, limb=VOID, nail=VOID),
    "rougarou": dict(name="the Rougarou", about="the Cajun legend from the Louisiana bayou: a hunched wolf-headed man with yellow eyes", body="#2b2522", limb="#2b2522", nail="#d8d0bc"),
    "llorona": dict(name="La Llorona", about="the Mexican legend of the weeping woman in white who wanders near water at night, crying for her children", body="#e4e1da", limb="#b9bcb6", nail="#1a1a1a"),
}


def wallpaper(dark=False):
    base = WALL_DARK if dark else WALL
    stripes = "".join(f'<rect x="{x}" y="0" width="14" height="768" fill="{STRIPE}" opacity="{.5 if dark else .8}"/>' for x in range(8, 432, 40))
    return f'<rect width="432" height="768" fill="{base}"/>{stripes}'


def glow(cx, cy, r, alpha=0.35, key="g"):
    gid = f"{key}{cx}{cy}{r}".replace(".", "_")
    return (
        f'<defs><radialGradient id="{gid}"><stop offset="0" stop-color="{GLOW}" stop-opacity="{alpha:.3f}"/>'
        f'<stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></radialGradient></defs>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid})"/>'
    )


def dim(alpha):
    return f'<rect width="432" height="768" fill="#000" opacity="{alpha:.3f}"/>' if alpha > 0 else ""


# ---------------------------------------------------------------- creatures: heads
# Every head is drawn centred on (0, 0), about 280 wide and 460 tall.
# `split` (0..1) opens its mouth for the scare.

def _hollow_head(split):
    gap = 70 * split
    teeth = "".join(
        f'<path d="M{-gap / 2:.1f} {-120 + i * 34} l{gap * 0.45:.1f} 14 l{-gap * 0.45:.1f} 14Z" fill="#f2efe6"/>'
        f'<path d="M{gap / 2:.1f} {-106 + i * 34} l{-gap * 0.45:.1f} 14 l{gap * 0.45:.1f} 14Z" fill="#f2efe6"/>'
        for i in range(9)
    )
    mouth = (
        f'<path d="M0 -150 Q{-gap:.1f} 0 0 170 Q{gap:.1f} 0 0 -150Z" fill="#2a0a0e" stroke="#7a1d25" stroke-width="5"/>' + teeth
        if split > 0.05 else '<path d="M0 -130V150" stroke="#b9b2a4" stroke-width="3"/>'
    )
    return (
        '<ellipse rx="140" ry="230" fill="#e6e1d6" stroke="#12181c" stroke-width="5"/>'
        '<ellipse cx="30" cy="20" rx="110" ry="210" fill="#cfc8ba" opacity=".45"/>'
        '<circle cx="-52" cy="-70" r="7" fill="#12181c"/><circle cx="52" cy="-70" r="7" fill="#12181c"/>' + mouth
    )


def _rougarou_head(split):
    drop = 150 * split
    fangs = "".join(f'<path d="M{x} 150 l8 {22 + 10 * split:.0f} l8 -{22 + 10 * split:.0f}Z" fill="#efe8d4"/>' for x in (-44, -20, 4, 28))
    low = "".join(f'<path d="M{x} {150 + drop * 0.55:.0f} l8 -18 l8 18Z" fill="#efe8d4"/>' for x in (-36, -12, 12)) if split > 0.05 else ""
    return (
        '<path d="M-120 -150 L-86 -260 L-36 -170Z M120 -150 L86 -260 L36 -170Z" fill="#3b3430" stroke="#12181c" stroke-width="5"/>'
        '<path d="M-100 -170 L-84 -222 L-58 -176Z M100 -170 L84 -222 L58 -176Z" fill="#5a3a34"/>'
        '<path d="M-140 -60 l-30 30 l26 6 l-22 34 l30 -2 l-10 36 l40 -26Z M140 -60 l30 30 l-26 6 l22 34 l-30 -2 l10 36 l-40 -26Z" fill="#3b3430"/>'
        '<ellipse cy="-80" rx="130" ry="140" fill="#3b3430" stroke="#12181c" stroke-width="5"/>'
        + (f'<path d="M-50 150 Q0 {150 + drop * 1.15:.0f} 50 150Z" fill="#3a0c10"/>' + low if split > 0.05 else "")
        + '<path d="M-74 -30 Q-60 120 -40 150 Q0 172 40 150 Q60 120 74 -30 Q0 -60 -74 -30Z" fill="#4a413b" stroke="#12181c" stroke-width="5"/>'
        + fangs
        + '<ellipse cy="138" rx="26" ry="16" fill="#12181c"/>'
        '<circle cx="-58" cy="-86" r="40" fill="#f0c84a" opacity=".18"/><circle cx="58" cy="-86" r="40" fill="#f0c84a" opacity=".18"/>'
        '<path d="M-82 -92 Q-58 -112 -32 -84 Q-58 -72 -82 -92Z M82 -92 Q58 -112 32 -84 Q58 -72 82 -92Z" fill="#f0c84a"/>'
        '<path d="M-58 -100 V-78 M58 -100 V-78" stroke="#12181c" stroke-width="5"/>'
        '<path d="M-96 -120 L-30 -104 M96 -120 L30 -104" stroke="#12181c" stroke-width="7"/>'
    )


def _llorona_head(split):
    mouth = (
        f'<ellipse cy="{60 + 50 * split:.0f}" rx="{14 + 10 * split:.0f}" ry="{8 + 90 * split:.0f}" fill="#0b0b0d"/>'
        f'<ellipse cy="{70 + 50 * split:.0f}" rx="{8 + 6 * split:.0f}" ry="{4 + 50 * split:.0f}" fill="#3a0c10"/>'
    )
    return (
        '<path d="M-150 -190 Q0 -300 150 -190 L180 300 Q0 250 -180 300Z" fill="#0b0b0d"/>'
        '<ellipse cy="-20" rx="96" ry="140" fill="#c9cbc6" stroke="#12181c" stroke-width="4"/>'
        '<ellipse cx="24" cy="-10" rx="70" ry="120" fill="#aeb2ad" opacity=".45"/>'
        '<ellipse cx="-38" cy="-50" rx="20" ry="27" fill="#0b0b0d"/><ellipse cx="38" cy="-50" rx="20" ry="27" fill="#0b0b0d"/>'
        '<path d="M-40 -22 Q-44 30 -36 80 M40 -22 Q46 30 38 80" stroke="#3a3d3b" stroke-width="4" fill="none" opacity=".7"/>'
        + mouth
        + '<path d="M-100 -140 Q-60 -60 -82 120 L-120 150 Q-110 0 -100 -140Z M100 -140 Q60 -60 82 120 L120 150 Q110 0 100 -140Z" fill="#0b0b0d"/>'
        '<path d="M-176 -170 Q0 -330 176 -170 L196 130 Q170 0 140 -120 Q0 -220 -140 -120 Q-170 0 -196 130Z" fill="#ebe8e1" opacity=".92"/>'
    )


HEADS = {"hollow": _hollow_head, "rougarou": _rougarou_head, "llorona": _llorona_head}


def head(kind, split=0.0, x=216, y=370, scale=1.0, rot=0.0):
    return f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f}) scale({scale:.3f})">{HEADS[kind](split)}</g>'


def creature_face(kind, split=0.0, shake=0.0):
    """Close-up: shoulders and head filling the frame."""
    c = CREATURES[kind]
    body = (
        f'<path d="M60 768 Q80 600 216 584 Q352 600 372 768Z" fill="{c["body"]}"/>'
        if kind != "llorona" else
        '<path d="M40 768 Q70 590 216 570 Q362 590 392 768Z" fill="#e4e1da"/><path d="M110 768 L150 600 L282 600 L322 768Z" fill="#0b0b0d" opacity=".9"/>'
    )
    return f'<rect width="432" height="768" fill="{VOID}"/>' + body + head(kind, split, 216 + shake, 350, 1.0)


def creature_arm(kind, reach=1.0, x0=0, y0=None):
    """A long arm feeling its way forward; its hand matches the creature."""
    c = CREATURES[kind]
    x, y = 90 + 170 * reach, 250 + 300 * reach
    y0 = y - 230 if y0 is None else y0
    width = 26 if kind == "rougarou" else 16
    nails = "".join(
        f'<path d="M{x:.0f} {y:.0f} q{14 + i * 10} {-14 + i * 8} {44 + i * 12} {34 + i * 4}" stroke="{c["limb"]}" stroke-width="{9 if kind == "rougarou" else 6}" fill="none" stroke-linecap="round"/>'
        f'<circle cx="{x + 44 + i * 12:.0f}" cy="{y + 34 + i * 4:.0f}" r="3.5" fill="{c["nail"]}"/>'
        for i in range(4)
    )
    return f'<path d="M{x0} {y0:.0f} Q{x - 80:.0f} {y - 160:.0f} {x:.0f} {y:.0f}" stroke="{c["limb"]}" stroke-width="{width}" fill="none" stroke-linecap="round"/>' + nails


def creature_body(kind, x, bend, top=330):
    """Standing body from the floor up to the neck at (x - 40*bend, top)."""
    c = CREATURES[kind]
    nx = x - 40 * bend
    if kind == "llorona":
        return (
            f'<path d="M{x - 90:.0f} 768 Q{x - 40:.0f} 500 {nx - 30:.0f} {top + 20:.0f} L{nx + 30:.0f} {top + 20:.0f} Q{x + 50:.0f} 500 {x + 110:.0f} 768Z" fill="#e4e1da"/>'
            f'<path d="M{nx - 40:.0f} {top:.0f} L{nx - 60:.0f} {top + 180:.0f} L{nx + 60:.0f} {top + 180:.0f} L{nx + 40:.0f} {top:.0f}Z" fill="#0b0b0d" opacity=".9"/>'
        )
    w = 120 if kind == "rougarou" else 70
    return f'<path d="M{x} 790 L{x + 10} {top + 60} Q{x} {top} {nx:.0f} {top - 20}" stroke="{c["body"]}" stroke-width="{w}" fill="none" stroke-linecap="round"/>'


# ---------------------------------------------------------------- protectors

def protector(kind, eyes="closed", mouth="calm", chair=True):
    """The protector, sitting, from the chest up. eyes: closed/open/wide/hollow. mouth: calm/open/talk/smile."""
    p = PROTECTORS[kind]
    eye = {
        "closed": f'<path d="M160 312q14 8 28 0M244 312q14 8 28 0" stroke="{INK}" stroke-width="4" fill="none"/>',
        "open": f'<circle cx="174" cy="312" r="7" fill="{INK}"/><circle cx="258" cy="312" r="7" fill="{INK}"/>',
        "wide": f'<circle cx="174" cy="312" r="15" fill="#fff"/><circle cx="258" cy="312" r="15" fill="#fff"/><circle cx="174" cy="314" r="5" fill="{INK}"/><circle cx="258" cy="314" r="5" fill="{INK}"/>',
        "hollow": '<ellipse cx="174" cy="312" rx="16" ry="20" fill="#050506"/><ellipse cx="258" cy="312" rx="16" ry="20" fill="#050506"/>',
    }[eyes]
    mo = {
        "calm": f'<path d="M198 398q18 6 36 0" stroke="{INK}" stroke-width="4" fill="none"/>',
        "open": '<ellipse cx="216" cy="400" rx="16" ry="20" fill="#5a1f24"/>',
        "talk": '<ellipse cx="216" cy="400" rx="14" ry="8" fill="#5a1f24"/>',
        "smile": f'<path d="M160 386 Q216 446 272 386 Q216 420 160 386Z" fill="#2a0a0e" stroke="{INK}" stroke-width="3"/>',
    }[mouth]
    back = ""
    if chair:
        back = f'<rect x="30" y="230" width="372" height="600" rx="50" fill="{CHAIR}"/>' + "".join(
            f'<path d="M{x} 230V768" stroke="{CHAIR_DARK}" stroke-width="10"/>' for x in (90, 150, 282, 342))
    if kind == "grandpa":
        clothes = (
            f'<path d="M70 768 Q80 480 216 466 Q352 480 362 768Z" fill="{p["shirt"]}"/>'
            f'<path d="M70 768 Q80 480 170 470 L216 600 L262 470 Q352 480 362 768Z" fill="{p["top"]}"/>'
            + "".join(f'<circle cx="216" cy="{620 + i * 40}" r="6" fill="#e0c9a0"/>' for i in range(3))
        )
        hair_back = ""
        hair_front = f'<path d="M118 300q-10 -40 20 -60M314 300q10 -40 -20 -60" stroke="{p["hair"]}" stroke-width="18" fill="none" stroke-linecap="round"/>'
        extra = (
            f'<rect x="146" y="290" width="58" height="44" rx="14" fill="none" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="228" y="290" width="58" height="44" rx="14" fill="none" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M204 310h24" stroke="{INK}" stroke-width="5"/>'
        )
        after = f'<path d="M168 384 Q216 352 264 384 Q240 396 216 386 Q192 396 168 384Z" fill="{p["hair"]}"/>'
    elif kind == "mom":
        clothes = (
            f'<path d="M70 768 Q80 480 216 466 Q352 480 362 768Z" fill="{p["shirt"]}"/>'
            f'<path d="M70 768 Q80 480 176 470 Q196 560 186 768Z M362 768 Q352 480 256 470 Q236 560 246 768Z" fill="{p["top"]}"/>'
        )
        hair_back = f'<path d="M106 330 Q100 190 216 186 Q332 190 326 330 L340 500 Q300 470 286 420 L146 420 Q132 470 92 500Z" fill="{p["hair"]}"/>'
        hair_front = f'<path d="M122 300 Q130 200 216 204 Q300 200 312 290 Q262 236 196 250 Q150 262 122 300Z" fill="{p["hair"]}"/>'
        extra = '<circle cx="118" cy="360" r="6" fill="#e0b84a"/><circle cx="314" cy="360" r="6" fill="#e0b84a"/>'
        after = ""
    else:
        checks = "".join(f'<path d="M{x} 470V768" stroke="#6e2621" stroke-width="10" opacity=".7"/>' for x in (110, 170, 262, 322)) + "".join(
            f'<path d="M70 {y}H362" stroke="#6e2621" stroke-width="10" opacity=".55"/>' for y in (560, 640, 720))
        clothes = f'<path d="M70 768 Q80 480 216 466 Q352 480 362 768Z" fill="{p["top"]}"/>' + checks + f'<path d="M186 470 L216 540 L246 470Z" fill="{SKIN_SHADE}"/>'
        hair_back = ""
        hair_front = f'<path d="M122 300 Q118 214 216 212 Q314 214 310 300 Q290 252 216 256 Q142 252 122 300Z" fill="{p["hair"]}"/>'
        extra = f'<path d="M126 340 Q130 440 216 444 Q302 440 306 340 Q290 420 216 424 Q142 420 126 340Z" fill="{p["hair"]}" opacity=".85"/>'
        after = ""
    return (
        back + hair_back + clothes
        + f'<rect x="196" y="420" width="40" height="60" fill="{SKIN_SHADE}"/>'
        + f'<ellipse cx="216" cy="330" rx="96" ry="108" fill="{SKIN}"/>'
        + f'<ellipse cx="118" cy="330" rx="16" ry="24" fill="{SKIN}"/><ellipse cx="314" cy="330" rx="16" ry="24" fill="{SKIN}"/>'
        + hair_front + eye + extra
        + f'<path d="M216 320l-8 36h14" stroke="{SKIN_SHADE}" stroke-width="5" fill="none"/>'
        + mo + after
    )


def protector_small(kind, x=70, y=470, scale=0.42, eyes="closed"):
    """The protector asleep in the recliner, for wide room shots."""
    return f'<g transform="translate({x - 216 * scale:.1f} {y - 230 * scale:.1f}) scale({scale})">{protector(kind, eyes)}</g>'


# ---------------------------------------------------------------- rooms

def bedroom(who=None, door_open=0.0, light=1.0, window_open=0.0, chair_dark=False):
    """Wide shot: the recliner (with the protector asleep in it), your bed, a lamp, the door, the window.
    chair_dark hides the chair in shadow, for shots where you can't see who is (or isn't) in it."""
    gap = 100 * door_open
    chair = (
        protector_small(who, 75, 470) if who else
        f'<rect x="-20" y="420" width="170" height="250" rx="30" fill="{CHAIR}" stroke="{INK}" stroke-width="4"/>'
        + "".join(f'<path d="M{x} 420V670" stroke="{CHAIR_DARK}" stroke-width="6"/>' for x in (20, 60, 100))
    )
    sash = 60 * window_open
    return (
        wallpaper()
        + f'<rect y="560" width="432" height="208" fill="{FLOOR}"/>'
        + f'<rect x="40" y="120" width="110" height="140" fill="{NIGHT}" stroke="{WOOD_DARK}" stroke-width="8"/>'
        + '<circle cx="118" cy="160" r="16" fill="#e8e6d8" opacity=".85"/>'
        + f'<rect x="44" y="{124 - sash:.0f}" width="102" height="66" fill="none" stroke="{WOOD_DARK}" stroke-width="6"/>'
        + f'<path d="M95 120V260M40 190H150" stroke="{WOOD_DARK}" stroke-width="6"/>'
        + f'<rect x="260" y="250" width="110" height="312" fill="{VOID}"/>'
        + f'<rect x="{260 + gap:.1f}" y="250" width="{110 - gap:.1f}" height="312" fill="{WOOD}" stroke="{INK}" stroke-width="4"/>'
        + f'<circle cx="{358 if door_open < .5 else 360}" cy="410" r="7" fill="{GLOW}"/>'
        + glow(200, 470, 140, 0.45 * light, "lamp")
        + f'<path d="M178 500h44l-8-36h-28z" fill="{GLOW}" opacity="{0.3 + 0.7 * light:.2f}"/><rect x="196" y="500" width="8" height="40" fill="{INK}"/>'
        + f'<rect x="160" y="540" width="80" height="90" fill="{WOOD_DARK}"/>'
        + f'<rect x="270" y="560" width="200" height="40" rx="8" fill="{WOOD}"/>'
        + '<rect x="262" y="600" width="200" height="180" rx="10" fill="#e9e4d8"/><rect x="262" y="640" width="200" height="140" fill="#355e6b"/>'
        + chair
        + (f'<defs><radialGradient id="chairshade"><stop offset=".6" stop-color="#050607" stop-opacity=".97"/>'
           f'<stop offset="1" stop-color="#050607" stop-opacity="0"/></radialGradient></defs>'
           f'<ellipse cx="60" cy="540" rx="170" ry="220" fill="url(#chairshade)"/>' if chair_dark else "")
        + dim(0.35 * (1 - light))
    )


def stairs():
    """Dark staircase seen from the top, banister down the right."""
    steps = "".join(
        f'<path d="M{40 + i * 22} {300 + i * 32}h{360 - i * 22}v32H{40 + i * 22}z" fill="{WOOD_DARK if i % 2 else WOOD}" opacity=".85"/>'
        for i in range(14)
    )
    rails = "".join(f'<rect x="{150 + i * 18}" y="{250 + i * 26}" width="4" height="70" fill="{GLOW}" opacity=".5"/>' for i in range(14))
    return wallpaper(dark=True) + steps + f'<path d="M140 240L400 600" stroke="{GLOW}" stroke-width="6" opacity=".65"/>' + rails


def door_close(turn=0.0, open_=0.0, shake=0.0):
    """Close shot of the door; the round knob turns, then it opens a crack."""
    gap = 90 * open_
    return (
        f'<rect width="432" height="768" fill="{VOID}"/>'
        + f'<g transform="translate({shake:.1f} 0)">'
        + f'<rect x="{30 + gap:.1f}" y="0" width="372" height="768" fill="{WOOD}" stroke="{INK}" stroke-width="6"/>'
        + f'<rect x="{70 + gap:.1f}" y="40" width="292" height="300" fill="none" stroke="{WOOD_DARK}" stroke-width="10"/>'
        + f'<rect x="{70 + gap:.1f}" y="400" width="292" height="330" fill="none" stroke="{WOOD_DARK}" stroke-width="10"/>'
        + f'<g transform="translate({320 + gap:.1f} 380) rotate({-70 * turn:.1f})">'
        + f'<circle r="34" fill="#c9a23e" stroke="{INK}" stroke-width="5"/><circle r="22" fill="#e0bb55"/>'
        + '<rect x="-4" y="-30" width="8" height="18" fill="#a5822c"/></g></g>'
    )


def door_under(feet=1.0, light=1.0):
    """Low shot of the bottom of the door: hall light under it, two shadows standing there."""
    shadows = "".join(f'<rect x="{x}" y="636" width="46" height="18" fill="{VOID}" opacity="{feet:.2f}"/>' for x in (150, 240))
    return (
        wallpaper(dark=True)
        + f'<rect x="40" y="0" width="352" height="636" fill="{WOOD}" stroke="{INK}" stroke-width="6"/>'
        + f'<rect x="80" y="380" width="272" height="220" fill="none" stroke="{WOOD_DARK}" stroke-width="10"/>'
        + f'<rect x="40" y="636" width="352" height="18" fill="{GLOW}" opacity="{0.35 + 0.6 * light:.2f}"/>'
        + shadows
        + glow(216, 700, 200, 0.25 * light, "under")
        + f'<rect y="654" width="432" height="114" fill="{FLOOR}"/>'
        + f'<path d="M60 680 L130 654 M300 654 L380 690" stroke="{GLOW}" stroke-width="2" opacity="{0.3 * light:.2f}"/>'
    )


def window_close(kind=None, peek=0.0, open_=0.0, latch=0.0, shake=0.0, silhouette=0.0, split=0.0):
    """Close shot of the bedroom window at night. A creature can rise into it, stand behind the glass, or lean through."""
    inside = head(kind, split, 216, 700 - 380 * peek, 0.62) if kind and peek > 0 else ""
    shadow = (
        f'<g opacity="{silhouette:.2f}"><ellipse cx="216" cy="300" rx="64" ry="96" fill="{VOID}"/>'
        f'<path d="M110 768 Q120 420 216 396 Q312 420 322 768Z" fill="{VOID}"/></g>' if silhouette > 0 else ""
    )
    lift = 250 * open_
    return (
        wallpaper(dark=True)
        + f'<g transform="translate({shake:.1f} 0)">'
        + f'<rect x="56" y="100" width="320" height="520" fill="{NIGHT}"/>'
        + '<circle cx="300" cy="170" r="34" fill="#e8e6d8" opacity=".8"/>'
        + '<path d="M56 260 Q150 240 200 180 M120 250 l-20 -30" stroke="#0a0f18" stroke-width="10" fill="none"/>'
        + f'<clipPath id="pane"><rect x="56" y="100" width="320" height="520"/></clipPath><g clip-path="url(#pane)">{shadow}{inside}</g>'
        + f'<rect x="56" y="{100 - lift:.0f}" width="320" height="260" fill="#9fb6c4" opacity=".08" stroke="{WOOD_DARK}" stroke-width="14"/>'
        + f'<path d="M216 {100 - lift:.0f}V{360 - lift:.0f}" stroke="{WOOD_DARK}" stroke-width="12"/>'
        + f'<rect x="56" y="360" width="320" height="260" fill="#9fb6c4" opacity=".06" stroke="{WOOD_DARK}" stroke-width="14"/>'
        + f'<path d="M216 360V620" stroke="{WOOD_DARK}" stroke-width="12"/>'
        + f'<rect x="40" y="84" width="352" height="552" fill="none" stroke="{WOOD}" stroke-width="20"/>'
        + f'<g transform="translate(216 {356 - lift:.0f}) rotate({-120 * latch:.1f})"><rect x="-6" y="-6" width="52" height="14" rx="6" fill="#c9a23e" stroke="{INK}" stroke-width="3"/><circle r="10" fill="#e0bb55" stroke="{INK}" stroke-width="3"/></g>'
        + '<path d="M0 0 Q30 300 10 768 L0 768Z M432 0 Q402 300 422 768 L432 768Z" fill="#5b2a2a"/>'
        + f'<rect x="20" y="636" width="392" height="30" fill="{WOOD}"/></g>'
    )


# ---------------------------------------------------------------- props

_FONTS = {}


def text_width(text, size, bold=False):
    """Width of Georgia italic text in drawing units, so underlines end at the last letter."""
    key = (size, bold)
    if key not in _FONTS:
        try:
            from PIL import ImageFont

            name = "Georgia Bold Italic.ttf" if bold else "Georgia Italic.ttf"
            _FONTS[key] = ImageFont.truetype("/System/Library/Fonts/Supplemental/" + name, size)
        except Exception:
            _FONTS[key] = None
    font = _FONTS[key]
    if font is not None:
        return font.getlength(text)
    return len(text) * size * (0.62 if bold else 0.5)


def note(lines, red=(), drop=0.0, underline=1.0):
    """A pinned paper with handwriting. `red` = indexes written in red capitals and underlined."""
    body = (
        f'<rect width="432" height="768" fill="{WALL_DARK}"/>'
        + f'<g transform="translate(0 {-80 * drop:.1f}) rotate({2 - 6 * drop:.1f} 216 380)">'
        + '<path d="M60 150H372L366 580H66Z" fill="#efe6cf"/>'
        + f'<circle cx="216" cy="168" r="10" fill="#b8312f" stroke="{INK}" stroke-width="3"/>'
    )
    for i, text in enumerate(lines):
        colour = "#b3262c" if i in red else "#4a3f38"
        size = 26 if i in red else 20
        body += (
            f'<text x="86" y="{232 + i * 40}" font-family="Georgia, serif" font-style="italic" '
            f'font-weight="{"bold" if i in red else "normal"}" font-size="{size}" fill="{colour}">{escape(text)}</text>'
        )
        if i in red:
            width = min(270, text_width(text, size, True))
            body += f'<path d="M86 {240 + i * 40}h{width * underline:.0f}" stroke="#b3262c" stroke-width="3" fill="none"/>'
    return body + "</g>"


def clock(time="12:03", tick=1.0):
    """Red twin-bell alarm clock on the nightstand; the minute hand ticks onto the given time."""
    h, m = (int(x) for x in time.split(":"))
    m = m - 1 + tick
    ma = math.radians(m * 6 - 90)
    ha = math.radians((h % 12) * 30 + m * 0.5 - 90)
    cx, cy = 216, 380
    return (
        wallpaper(dark=True)
        + glow(216, 380, 240, 0.25, "clock")
        + f'<rect y="560" width="432" height="208" fill="{WOOD_DARK}"/>'
        + f'<circle cx="140" cy="240" r="44" fill="#b9b6ad" stroke="{INK}" stroke-width="6"/>'
        + f'<circle cx="292" cy="240" r="44" fill="#b9b6ad" stroke="{INK}" stroke-width="6"/>'
        + f'<path d="M150 560l-30 40M282 560l30 40" stroke="{INK}" stroke-width="12"/>'
        + f'<circle cx="{cx}" cy="{cy}" r="150" fill="#c43c33" stroke="{INK}" stroke-width="8"/>'
        + f'<circle cx="{cx}" cy="{cy}" r="122" fill="#f2ecdc" stroke="{INK}" stroke-width="4"/>'
        + "".join(
            f'<rect x="{cx - 3}" y="{cy - 116}" width="6" height="{20 if i % 3 == 0 else 10}" fill="{INK}" transform="rotate({i * 30} {cx} {cy})"/>'
            for i in range(12)
        )
        + f'<path d="M{cx} {cy}L{cx + 70 * math.cos(ha):.1f} {cy + 70 * math.sin(ha):.1f}" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>'
        + f'<path d="M{cx} {cy}L{cx + 104 * math.cos(ma):.1f} {cy + 104 * math.sin(ma):.1f}" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
        + f'<circle cx="{cx}" cy="{cy}" r="10" fill="{INK}"/>'
    )


# ---------------------------------------------------------------- your hands, their hands

def _hand(sleeve, stripe=None, grip=0.0):
    """A hand reaching up from below, drawn pointing up at the origin."""
    stripes = "".join(f'<path d="M-46 {150 + k * 46} H46" stroke="{stripe}" stroke-width="10"/>' for k in range(4)) if stripe else ""
    curl = 18 * grip
    fingers = "".join(
        f'<rect x="{x - 9}" y="{-64 + abs(x) * 0.35 + curl:.0f}" width="18" height="{62 - curl:.0f}" rx="9" fill="{SKIN}" stroke="{SKIN_SHADE}" stroke-width="2"/>'
        for x in (-27, -9, 9, 27)
    )
    return (
        f'<path d="M-52 340 L-44 100 L44 100 L52 340Z" fill="{sleeve}"/>' + stripes
        + f'<path d="M-36 104 Q-44 40 -36 -8 L36 -8 Q44 40 36 104Z" fill="{SKIN}"/>'
        + fingers
        + f'<rect x="-58" y="{20 + curl * .5:.0f}" width="18" height="52" rx="9" fill="{SKIN}" stroke="{SKIN_SHADE}" stroke-width="2" transform="rotate(-30 -49 46)"/>'
    )


def pov_hands(shake=0.0):
    """Your hands, yellow striped pajama sleeves, gripping someone's shoulders."""
    return (
        f'<g transform="translate({120 + shake:.1f} 560) rotate(28)">{_hand(PJ, PJ_STRIPE, 0.6)}</g>'
        f'<g transform="translate({312 + shake:.1f} 560) rotate(-28) scale(-1 1)">{_hand(PJ, PJ_STRIPE, 0.6)}</g>'
    )


def grab_arm(sleeve, squeeze=0.0):
    """The protector's hand grips your pajama arm."""
    t = squeeze
    return (
        f'<rect width="432" height="768" fill="{WALL_DARK}"/>'
        + f'<path d="M0 410 L432 360 L432 480 L0 520Z" fill="{PJ}"/>'
        + "".join(f'<path d="M{x} {410 - x * 0.12:.0f} L{x + 10} {520 - x * 0.1:.0f}" stroke="{PJ_STRIPE}" stroke-width="8"/>' for x in (40, 120, 330, 400))
        + f'<path d="M160 -40 L250 -40 L262 300 L170 310Z" fill="{sleeve}"/>'
        + f'<path d="M170 312 Q160 {380 + t * 6:.0f} 176 470 L262 462 Q282 390 264 312Z" fill="{SKIN}"/>'
        + "".join(
            f'<path d="M{x} {y}q{dx} {30 - t * 6:.0f} 0 {52 - t * 8:.0f}" stroke="{SKIN_SHADE}" stroke-width="22" stroke-linecap="round" fill="none"/>'
            for x, y, dx in ((180, 468, -20), (206, 472, -8), (232, 470, 2), (258, 462, 12))
        )
        + f'<path d="M262 330 q30 20 22 60" stroke="{SKIN_SHADE}" stroke-width="22" stroke-linecap="round" fill="none"/>'
    )


def hush(sleeve, cover=1.0):
    """A hand comes in from the side and clamps over your mouth."""
    x = -260 + 260 * cover
    return (
        f'<g transform="translate({x:.0f} 0)">'
        + f'<path d="M-100 520 L160 560 L150 700 L-100 690Z" fill="{sleeve}"/>'
        + f'<path d="M150 540 Q260 500 340 540 Q360 600 330 660 Q240 700 150 690Z" fill="{SKIN}" stroke="{SKIN_SHADE}" stroke-width="3"/>'
        + "".join(f'<rect x="300" y="{536 + k * 34}" width="120" height="28" rx="14" fill="{SKIN}" stroke="{SKIN_SHADE}" stroke-width="3"/>' for k in range(4))
        + "</g>"
    )


def pov_hush(sleeve, cover=1.0):
    """Your point of view: the person beside you reaches toward you and their hand closes over your
    mouth. The arm comes from their own shoulder; the hand grows as it nears the camera."""
    k = max(0.0, min(1.0, cover))
    sc = 0.45 + 0.75 * k
    cx, cy = 150 + 80 * k, 600 + 150 * k
    wx, wy = cx - 95 * sc, cy + 10 * sc
    fingers = "".join(
        f'<rect x="55" y="{-62 + n * 34}" width="{120 - abs(n - 1.5) * 14:.0f}" height="30" rx="15" fill="{SKIN}" stroke="{SKIN_SHADE}" stroke-width="3"/>'
        for n in range(4))
    return (
        f'<path d="M95 560 L165 575 L{wx + 25 * sc:.0f} {wy + 40 * sc:.0f} L{wx - 25 * sc:.0f} {wy - 45 * sc:.0f}Z" fill="{sleeve}"/>'
        f'<g transform="translate({cx:.0f} {cy:.0f}) scale({sc:.3f})">'
        f'<path d="M-40 -60 Q-110 -90 -120 -40" stroke="{SKIN_SHADE}" stroke-width="34" stroke-linecap="round" fill="none"/>'
        f'<ellipse cx="0" cy="0" rx="105" ry="80" fill="{SKIN}" stroke="{SKIN_SHADE}" stroke-width="3"/>'
        + fingers + "</g>"
    )


# ---------------------------------------------------------------- cards

def step_label(text):
    return (
        '<rect x="136" y="60" width="160" height="48" rx="6" fill="#2a0d10" stroke="#b3262c" stroke-width="2"/>'
        f'<text x="216" y="92" text-anchor="middle" font-family="Arial Black, Arial" font-weight="900" font-size="22" fill="#e0353b">{escape(text)}</text>'
    )


def end_card(a="RUN", b="TURN AROUND", pop=1.0):
    s = 0.85 + 0.15 * pop
    return (
        '<rect width="432" height="768" fill="#0a0a0c"/>'
        f'<g transform="translate(216 370) scale({s:.3f}) translate(-216 -370)">'
        '<text x="216" y="330" text-anchor="middle" font-family="Arial Black, Arial" font-weight="900" font-size="48" fill="#ffffff">WHAT DO</text>'
        '<text x="216" y="390" text-anchor="middle" font-family="Arial Black, Arial" font-weight="900" font-size="48" fill="#e0353b">YOU DO?</text>'
        f'<text x="216" y="440" text-anchor="middle" font-family="Arial Black, Arial" font-weight="900" font-size="17" fill="#cfcfcf">Comment <tspan fill="#e0353b">{escape(a)}</tspan> or <tspan fill="#e0353b">{escape(b)}</tspan></text>'
        "</g>"
    )


def render(svg_body, w=720, h=1280):
    """Rasterise a full-frame drawing to an RGB PIL image."""
    import resvg_py
    from PIL import Image

    doc = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 432 768">{svg_body}</svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=doc)))).convert("RGB")
