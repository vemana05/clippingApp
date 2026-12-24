"""First look test of the town (shots: street, hero, aerial, bedroom; add --day for the sunny version)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worldkit import *  # noqa
from worldkit import SHOT  # noqa

LEO = dict(shirt="#f1ece0", jacket="#c9342c", pants="#22305e", hair="#5a2415")
if SHOT == "street":
    street(); night()
    crowd([(-12.5, 14, math.pi), (-14, 21, 0), (12.5, 20, math.pi), (14.5, 30, 0), (-4, 34, .3), (3, 43, math.pi), (-12.5, 41, 0), (12.8, 48, math.pi), (0, 60, 0), (-5, 72, 0), (5, 80, 3), (-12, 66, 3), (13, 70, 0)])
    person((.6, 7.5, 0), math.pi - .25, walk=.45, **LEO)
    light((12, 3, 7), "#ffa860", 3500, 1); light((2, 2, 9), "#ffb070", 1800, 1)
    camera((-6.8, -7, 3.2), (6.5, 22, 9.6), 20, None)
elif SHOT == "hero":
    street(); night(.005)
    crowd([(-5.5, 5, 1.9), (-8, -1, 1.7), (12.2, 5, -2.2), (9.5, 14, 2.6), (-2.5, 15, 2.6), (4, 20, -2.6), (-12.5, 14, 2.2)])
    person((.6, -6, 0), math.pi, mood="ok" if DAY else "scared", lamp_on=False, arms=(.25, 2.7 if DAY else .15), look=.15, **LEO)
    light((-5, -15, 7), "#a8c4ff", 1700, 1.5)
    light((8, -3, 9), "#ff8a3d", 5000, 1)
    camera((-3.4, -21, 3.0), (1.6, -6, 6.1), 24, 1.2)
elif SHOT == "aerial":
    hs, lp, ts = protos()
    box((0, 100, -1), (700, 700, 2), M("#5cb347" if DAY else "#1d3a44", .9, kind="noise", scale=.2, color2="#86d05a" if DAY else "#2c5a4a"), bevel=0)
    for ix in range(-7, 8):
        rx = ix * 46
        box((rx, 100, .05), (10, 520, .3), STONE(.6), bevel=0)
        for k in range(26):
            y = -40 + k * 14.5
            if k % 7 == 6:
                continue
            for s in (-1, 1):
                inst(hs[rng.randrange(6)], (rx + s * 10, y, 0), s * math.pi / 2, rng.uniform(.9, 1.1))
                if rng.random() < .35:
                    inst(ts[rng.randrange(2)], (rx + s * 21, y + 5, 0), k, 1)
            if k % 2 == 0 and abs(ix) < 4 and k < 15:
                DAY or blob((rx + 6, y, 9), .5, M(GLOW, .4, 16), 0)
                if k % 4 == 0 and k < 12 and abs(ix) < 3:
                    light((rx, y, 9), "#ffa14d", 26000, 1)
    for k in range(0 if DAY else 420):                                        # thousands of lanterns rising over the town
        d = rng.uniform(0, 1) ** .6
        blob((rng.uniform(-150, 150), 5 + d * 260, rng.uniform(16, 74)), rng.uniform(.28, .62), M(("#ff9330", "#ff7a2a", "#ffb45e")[k % 3], .4, 4.5), 1)
    for x, y, z in ((-7, -20, 41), (6, -8, 45), (13, 10, 38)):
        lantern((x, y, z), GLOW, True, 2.2)
    for k in range(11):
        blob((-300 + k * 60, 400, -14), 75, M(("#6cc04a", "#4fae4e")[k % 2] if DAY else "#26305e", .9), k, .3, .8)
    if DAY:
        night(); clouds(520, 62, 330, 6, 20)
    else:
        world("#0b1a5e", "#c05a9a", .7)
        light((0, 0, 50), "#7f9cff", 1.4, .03, "SUN", (.75, -.45, 0))
        fog((0, 180, 34), (700, 520, 70), .0026, "#9a86e8")
    camera((0, -58, 58), (2, 70, 14), 24)
elif SHOT == "bedroom":
    wall = M("#1f3f94", .85, kind="stripe", scale=.55, color2="#2a55b8", bump=.05)
    box((0, 0, -.25), (22, 22, .5), M("#5e2f1c", .4, kind="plank", scale=.7, color2="#a05a34", bump=.35), bevel=0)
    box((0, 9, 6), (22, .5, 13), wall, bevel=0)
    for y, s in ((-7, 8), (5.6, 7)):
        box((9, y, 6), (.5, s, 13), wall, bevel=0)
    box((9, -.45, .9), (.5, 5.2, 3.4), wall, bevel=0); box((9, -.45, 11), (.5, 5.2, 4), wall, bevel=0)
    box((-9, 0, 6), (.5, 22, 13), wall, bevel=0)
    box((0, 0, 12.4), (22, 22, .4), M("#cbb8ea", .9), bevel=0)
    for z, h in ((.6, 1.2), (11.9, .8)):
        box((0, 8.6, z), (18, .4, h), M("#efe6f4", .5)); box((8.6, 0, z), (.4, 18, h), M("#efe6f4", .5))
    F = M("#efe6f4", .5)                                       # window with the night and a lantern outside
    for y in (-3, -.45, 2.1): box((8.75, y, 5.8), (.4, .3, 6.6), F)
    for z in (2.6, 5.8, 9): box((8.75, -.45, z), (.5 if z != 5.8 else .3, 5.6, .3), F)
    for side in (-1, 1):
        for q in range(7): cyl((8.15, -.45 + side * (2.5 + q * .27), 6), .24, 8, M("#d23b32", .85), 10)
    cyl((8.1, -.45, 10.2), .12, 9.6, M("#d9a441", .3), 10, rot=(1.571, 0, 0))
    W = M("#5a2415", .4, kind="noise", scale=2, color2="#7a3820", bump=.1)
    box((2.6, 8.2, 3.2), (6.2, .5, 5.6), W, bevel=.15); box((2.6, 4, 1.1), (6, 8.6, 1.2), W, bevel=.12)
    box((2.6, 4.1, 2.1), (5.7, 8.3, 1), M("#eef0fb", .9), bevel=.3)
    blob((2.6, 2.6, 2.35), 1, M("#2f62d0", .95, kind="stripe", scale=1.3, color2="#6f9bf0", bump=.3), 3, .1).scale = (3.35, 3.5, 1.75)
    for x in (1.3, 4): blob((x, 7, 3.1), 1, M("#ffffff", .95), 5, .1).scale = (1.35, .8, .55)
    box((7.2, 7.2, 1.5), (2.3, 2.3, 3), W, bevel=.1)
    for z in (1, 2.1): box((7.2, 5.98, z), (1.9, .15, .9), W); cyl((7.2, 5.85, z), .12, .15, M("#ffcf5a", .2), rot=(1.571, 0, 0))
    cyl((7.2, 7.3, 3.7), .35, 1.4, M("#e0a030", .3), 16, .15); cyl((7.2, 7.3, 4.9), .95, 1.3, M("#ffdf9a", .7, 3.2), 20, .6)
    light((7.2, 6.6, 4.6), "#ff9d45", 3000, .7)
    for x, c1, c2 in ((-4.6, "#f08a5a", "#5a3f9c"), (-1.8, "#f3e6c8", "#d23b32")):
        box((x, 8.65, 7.6), (2.3, .15, 3.1), W); box((x, 8.55, 7.6), (1.95, .12, 2.75), M(c1), bevel=0)
        cyl((x, 8.45, 8.1), .55, .08, M(c2), 24, rot=(1.571, 0, 0)); box((x, 8.46, 6.7), (1.4, .06, .5), M(c2), bevel=0)
    box((-5.6, 7.7, 2), (4, 1.6, 4), W, bevel=.08)
    for sh in range(2):
        x = -7.3
        while x < -4:
            w_, h_ = rng.uniform(.22, .42), rng.uniform(1, 1.45)
            box((x, 6.86, .5 + sh * 1.85 + h_ / 2), (w_, .4, h_), M(rng.choice(["#d23b32", "#e8b23a", "#2f80c8", "#5aa85a", "#b05ac8", "#f1ece0"]), .7), bevel=.03); x += w_ + .05
    box((-1, -1.5, .06), (8.5, 6, .12), M("#c8327a", .95, kind="noise", scale=12, color2="#e05a9a", bump=.4), bevel=.05)
    box((-1, -1.5, .09), (7.6, 5.1, .12), M("#3a2f8c", .95, kind="noise", scale=12, color2="#4a3fb0", bump=.4), bevel=.05)
    for k in range(5): blob((-3.6 + k * 1.3, -1.5, .17), .32, M("#ffd44d", .9), k, 0, .15)
    person((1.3, 3.6, 1.0), math.pi, mood="scared", lamp_on=None, shirt="#eef0fb", pants="#2f62d0", hair=LEO["hair"], arms=(.9, .7), look=.25, sit=True)
    lantern((1.2, 3.4, 9.0), on=False, s=1.25)
    light((14, -3, 9.5), "#6f98ff", 14000, .6); light((-5, -8, 10.5), "#b79aff", 2400, 3); light((2.6, -1, 8), "#ffc9a0", 700, 1.5)
    world("#0a1452", "#3a3d9c", .55)
    camera((-5.4, -9.8, 6.6), (2.7, 4.2, 5.3), 19, 3)

render_still()
