"""The shower story: every place in it. blender -b --python shower_town.py -- <scene> <out.png> [--res] [--samples] [--day]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worldkit as K  # noqa
from worldkit import *  # noqa
from worldkit import SHOT
K.DAY = True
PI = math.pi
FONT = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.bin/town_kit/assets/fonts", FONTFILE)) if (FONTFILE := os.environ.get("TOWN_FONT")) else None


def text(s, c, size, color, rot=(PI / 2, 0, 0), emit=0, depth=.04, align="CENTER"):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = s, size, depth, align, "CENTER"
    if FONT:
        cu.font = FONT
    ob = bpy.data.objects.new("t", cu)
    ob.location, ob.rotation_euler = c, rot
    cu.materials.append(M(color, .5, emit))
    CUR[0].objects.link(ob)
    return ob


CASH = {}
def bill_proto():
    if "b" not in CASH:
        with proto() as c:
            box((0, 0, 0), (1.3, .62, .03), M("#3f9d4d", .7), bevel=0)
            box((0, 0, 0), (1.14, .48, .045), M("#a5dc96", .7), bevel=0)
            cyl((0, 0, 0), .17, .06, M("#2f7d3e", .7), 14)
        CASH["b"] = c
    return CASH["b"]


def bill(c, rot, s=1):
    b = inst(bill_proto(), c, 0, s)
    b.rotation_euler = rot
    return b


def cash_rain(n, x, y, z, s=1):
    for _ in range(n):
        c, q = (rng.uniform(*x), rng.uniform(*y), rng.uniform(*z)), [rng.uniform(0, 6.3) for _ in range(3)]
        FALL.append((bill(c, q, s), z[0], z[1], rng.uniform(4.5, 7), [rng.uniform(-4, 4) for _ in range(3)], Vector(c), q))


def cash_pile(c, r, h, n=90, s=1):
    blob((c[0], c[1], c[2]), 1, M("#4aa857", .8, kind="noise", scale=6, color2="#8fce84", bump=.6), 2, .15).scale = (r, r, h)
    for _ in range(n):
        a, q = rng.uniform(0, 6.3), rng.random() ** .5
        bill((c[0] + math.cos(a) * q * r * 1.12, c[1] + math.sin(a) * q * r * 1.12, c[2] + h * math.sqrt(max(0, 1 - q * q)) + .05),
             (rng.uniform(-.6, .6), rng.uniform(-.6, .6), a), s)


CHROME = lambda: M("#e8eef4", .12)
def shower(c, yaw=0, gold=False, h=8.6, flow=True, wall=None, cash=16, tray=True):
    """A shower head on a pipe; the person stands at c. Water and cash fall on them. Pipe is behind (+y at yaw 0)."""
    x, y, z = c
    m = M("#f2c14a", .18) if gold else M("#cfd8e2", .18)
    X = lambda a, b: (x + a * math.cos(yaw) - b * math.sin(yaw), y + a * math.sin(yaw) + b * math.cos(yaw))
    if tray:
        box((x, y, z + .15), (4.2, 4.2, .4), M("#f6f8fb", .3), (0, 0, yaw), .12)
    if wall:
        px, py = X(0, 2.1)
        box((px, py, z + 4.3), (4.4, .3, 8.6), M(wall, .25, kind="brick", scale=1.1, color2="#ffffff", bump=.25), (0, 0, yaw))
    px, py = X(0, 1.75)
    cyl((px, py, z + h / 2), .14, h, m, 12)
    qx, qy = X(0, .85)
    cyl((qx, qy, z + h), .14, 1.9, m, 12, rot=(PI / 2, 0, yaw))
    cyl((x, y, z + h - .25), .95, .5, m, 24, .3)
    cyl((x, y, z + h - .53), .86, .08, M("#5b6672", .4), 24)
    kx, ky = X(.0, 1.55)
    for s_, col in ((-.55, "#e23b3b"), (.55, "#3b7de2")):
        vx, vy = X(s_, 1.55)
        cyl((vx, vy, z + 4.2), .26, .3, M(col, .3), 12, rot=(PI / 2, 0, yaw))
    if flow:
        W = M("#c9efff", .08)
        for k in range(26):
            a, q = rng.uniform(0, 6.3), rng.random() ** .5 * 1.25
            l = rng.uniform(.5, 1.5)
            c = (x + math.cos(a) * q, y + math.sin(a) * q, z + rng.uniform(.8, h - 1))
            FALL.append((cyl(c, .03, l, W, 5), z + .5, z + h - .8, 17, None, Vector(c), None))
        cash_rain(cash, (x - 1.5, x + 1.5), (y - 1.5, y + 1.4), (z + 1, z + h - .8), .8)
        for k in range(12):
            a = rng.uniform(0, 6.3)
            bill((x + math.cos(a) * rng.uniform(1.2, 2.2), y + math.sin(a) * rng.uniform(1.2, 2.2), z + .4), (rng.uniform(-.2, .2), rng.uniform(-.2, .2), a), .9)


def on_head(p, c, s, m, rot=(0, 0, 0), bv=.05):
    return box(c, s, m, rot, bv, p.head)


def cap(p, color="#ff8fc0"):
    b = blob((0, -.08, .84), 1, M(color, .5), 1, .08)
    b.scale, b.parent = (1.06, 1.08, .82), p.head
    cyl((0, -.08, .62), 1.04, .2, M("#ffffff", .5), 24, parent=p.head)


def tophat(p, c="#1c1626"):
    cyl((0, 0, .85), 1.05, .12, M(c, .5), 24, parent=p.head)
    cyl((0, 0, 1.5), .68, 1.3, M(c, .5), 24, parent=p.head)
    cyl((0, 0, 1.05), .7, .22, M("#d23b32", .5), 24, parent=p.head)


def gasmask(p):
    G, D = M("#3f4a3c", .5), M("#1b1f1c", .4)
    on_head(p, (0, .5, -.12), (1.4, .5, 1.05), G, bv=.15)
    for s in (-1, 1):
        cyl((s * .33, .78, .1), .27, .12, D, 20, rot=(-PI / 2, 0, 0), parent=p.head)
        cyl((s * .33, .86, .1), .2, .06, M("#8fe0ff", .08), 20, rot=(-PI / 2, 0, 0), parent=p.head)
        cyl((s * .5, .85, -.45), .2, .4, M("#8a9a5a", .5), 14, rot=(-PI / 2, 0, -s * .5), parent=p.head)
    cyl((0, .9, -.38), .22, .35, D, 14, rot=(-PI / 2, 0, 0), parent=p.head)


def tie(p, c="#d23b32"):
    box((0, .55, 3.35), (.34, .08, 1.3), M(c, .6), parent=p.root)
    box((0, .56, 4.0), (.42, .1, .26), M(c, .6), parent=p.root)


def mushroom(parent, c, s=1.0, face=False):
    e = bpy.data.objects.new("m", None)
    e.location, e.scale, e.parent = c, (s, s, s), parent
    CUR[0].objects.link(e)
    cyl((0, 0, .35), .2, .8, M("#fbeed6", .7), 14, .15, parent=e)
    b = blob((0, 0, .72), 1, M("#e23b34", .45), 1, .02)
    b.scale, b.parent = (.62, .62, .42), e
    for k in range(12):
        a = k * 1.05
        q = .0 if k == 0 else (.34 if k < 6 else .54)
        d = blob((math.cos(a) * q, math.sin(a) * q, .72 + .42 * math.sqrt(max(0, 1 - (q / .62) ** 2))), .11, M("#ffffff", .6), k, 0, .5)
        d.parent = e
    if face:
        for s_ in (-1, 1):
            q = blob((s_ * .07, .17, .42), .035, M("#1a1218", .3), 0, 0)
            q.parent = e
    return e


def benny(loc, yaw, dirty=True, mood="ok", walk=0, arms=(0, 0), look=0, sit=False):
    if dirty:
        p = person(loc, yaw, "#8a7a52", "#5a4a38", "#b98a5c", "#3a2618", 0, mood, None, walk, arms=arms, look=look, sit=sit)
        D = M("#4a3220", .95, kind="noise", scale=5, color2="#33210f", bump=.6)
        r = random.Random(3)
        for c, s in (((-.35, .62, -.12), .16), ((.42, .6, -.3), .13), ((.1, .6, .3), .12), ((-.55, .55, .3), .14)):
            b = blob(c, 1, D, 1, .3)
            b.scale, b.parent = (s * 1.2, .05, s), p.head
        for k in range(12):
            f = 1 if k % 4 else -1
            b = blob((r.uniform(-.8, .8), f * .5, r.uniform(2.3, 3.9)), 1, D, k, .35)
            b.scale, b.parent = (r.uniform(.14, .32), .06, r.uniform(.12, .28)), p.root
        for a_ in p.arms + p.legs:
            for k in range(3):
                b = blob((r.uniform(-.3, .3), .47, r.uniform(-1.5, -.3)), 1, D, k, .35)
                b.scale, b.parent = (.2, .06, .18), a_
        mushroom(p.head, (.28, .05, .82), .95)
        for k in range(8):                                     # flies
            a = k * .8
            b = blob((math.cos(a) * 1.25, math.sin(a) * 1.0, .5 + .7 * math.sin(k * 2.1)), .055, M("#15131a", .5), k, 0)
            b.parent = p.head
    else:
        p = person(loc, yaw, "#ffd23f", "#2f62d0", "#f6c79f", "#8a4a22", 0, mood, None, walk, arms=arms, look=look, sit=sit)
    p.root.scale = (.8, .8, .8)
    return p


def townie(i, loc, yaw, mask=False, **kw):
    sh, pa, sk, ha, st = CROWD[i % 6]
    p = person(loc, yaw, sh, pa, sk, ha, st, lamp_on=None, **kw)
    if mask:
        gasmask(p)
    return p


def day():
    night()


def room(w=20, d=20, h=12, wall="#ffd98a", floor="#c98a55", trim="#fff6e6"):
    box((0, 0, -.25), (w, d, .5), M(floor, .45, kind="plank", scale=.7, color2="#e0a870", bump=.3), bevel=0)
    box((0, d / 2, h / 2), (w, .5, h), M(wall, .8), bevel=0)
    for s in (-1, 1):
        box((s * w / 2, 0, h / 2), (.5, d, h), M(wall, .8), bevel=0)
        box((s * (w / 2 - .3), 0, .5), (.2, d, 1), M(trim, .5))
    box((0, d / 2 - .3, .5), (w, .2, 1), M(trim, .5))
    box((0, 0, h + .2), (w, d, .4), M("#fffaf0", .9), bevel=0)
    K.DAY = False
    light((-w * .2, -d * .25, h - 1), "#fff1da", 3600, 2)
    light((w * .3, d * .1, h - 1.5), "#ffe2b5", 1700, 1.5)
    K.DAY = True
    world("#8fc8f5", "#dff2ff", .75, False)


def hook():
    street(); day()
    for i, (x, y) in enumerate(((1.4, 9), (-5.6, 17), (6.2, 21), (-4.6, 32), (4.6, 36), (-5, 47), (5, 53))):
        shower((x, y, 0), 0, cash=26 if i == 0 else 12, wall=("#66c7e8", "#ff9fb8", "#8fd67a", "#ffd257")[i % 4] if i else None)
        p = townie(i, (x, y, .3), PI, arms=(2.75, 2.75) if i % 2 == 0 else (.4, 2.6))
        cap(p, ("#ff8fc0", "#ffe066", "#7fd8ff")[i % 3])
    cash_pile((4.6, 7.4, 0), 1.9, 1.3); cash_pile((-2, 10.5, 0), 1.5, 1.0, 60)
    cash_rain(40, (-6, 8), (4, 24), (3, 15))
    camera((-2.2, -5.5, 2.6), (1.2, 9, 6.4), 21)


def classroom():
    room(wall="#a8e0c8")
    box((-1, 9.6, 6.6), (12.5, .3, 6), M("#8a5a34", .6)); box((-1, 9.42, 6.6), (11.9, .2, 5.4), M("#22624a", .8), bevel=0)
    text("$20 + $20 = $40", (-1.9, 9.25, 8.3), .7, "#ffffff"); text("x 9 = RICH", (-1.9, 9.25, 6.7), .7, "#fff2a0")
    shower((1.6, 5.4, 0), 0, cash=22, tray=True)
    t = person((1.6, 5.4, .3), PI - .15, "#b05ac8", "#3a3f6e", "#f0bd94", "#d9d2e6", 1, "ok", None, arms=(.3, 2.5))
    cap(t, "#ffe066")
    for s in (-1, 1): box((s * .3, .66, .06), (.44, .05, .4), M("#222038", .3), parent=t.head); 
    for s in (-1, 1): box((s * .3, .69, .06), (.33, .05, .29), M("#dff4ff", .1), parent=t.head)
    for k, (x, y) in enumerate(((-3.9, .2), (4.6, 1), (7, -1.5), (-6.6, 3))):
        box((x, y, 2.3), (3, 1.9, .25), M("#e8a85a", .5)); box((x, y, 1.1), (.4, 1.2, 2.2), M("#7f8aa0", .4))
        townie(k + 1, (x, y - 2, 0), .1, arms=(.9, .9) if k != 1 else (.9, 2.8)).root.scale = (.78,) * 3
        bill((x + .5, y, 2.5), (0, 0, k), .9)
    cash_pile((5.2, 6.4, 0), 1.7, 1.2, 70)
    camera((-.9, -9.4, 5.2), (.4, 6, 5.3), 22)


def mayor():
    street(); day()
    for k in range(4):
        box((0, 12 + k * .9, .3 + k * .45), (13 - k, 9, .5), M("#efe3cc", .7))
    for s in (-1, 1):
        cyl((s * 4.4, 14.5, 7.5), .75, 11.5, M("#fff6e6", .5), 20); cyl((s * 4.4, 14.5, 2.2), 1.05, .7, M("#fff6e6", .5), 20)
    box((0, 14.6, 13.6), (12, 3, 1.5), M("#fff6e6", .5)); text("TOWN HALL", (0, 13, 13.6), 1.15, "#2f62d0")
    box((0, 15.6, 7), (8, .4, 12), M("#e8686a", .6))
    shower((0, 10.6, 1.6), 0, gold=True, cash=22)
    p = person((0, 10.6, 1.9), PI, "#6a3f8c", "#33224a", "#8d5a86", "#c9c3d6", 0, "ok", None, arms=(.25, 2.4), jacket="#4a2a6a")
    tophat(p)
    W = M("#5f3560", .8)                                        # raisin wrinkles
    for k in range(5):
        on_head(p, (0, .605, .53 - .05 * k) if k < 2 else ((-.52 if k % 2 else .5), .605, -.12 - .1 * (k - 2)), (1.0 - .2 * k if k < 2 else .22, .05, .035), W, (0, .12 * (-1) ** k, 0), 0)
    for a in p.arms:
        for k in range(4): box((0, 0, -.35 - k * .42), (1.0, 1.0, .05), M("#33224a", .8), (0, .12 * (-1) ** k, 0), 0, a)
    box((0, .56, 3.1), (.45, .06, 2.4), M("#ffd23f", .5), (0, .75, 0), .02, p.root)
    cash_pile((-3.6, 8.6, .3), 1.8, 1.3, 70)
    camera((-1.3, 0, 4.4), (.1, 11, 6.9), 23)


def office():
    room(14, 16, 11.5, wall="#bfe3f5", floor="#c9d3de")
    box((0, 7.55, 5.7), (13.4, .3, 11.4), M("#7fcbe6", .2, kind="brick", scale=.8, color2="#e8fbff", bump=.25))
    shower((.4, 4.2, 0), 0, cash=22)
    p = person((.4, 4.2, .3), PI, "#ffffff", "#2b3350", "#f0bd94", "#3a2618", 0, "ok", None, arms=(1.35, 1.35))
    tie(p); cap(p, "#7fd8ff")
    box((.4, 1.5, 2.8), (6.4, 2, .3), M("#a8642f", .4)); 
    for s in (-1, 1): box((.4 + s * 2.8, 1.5, 1.4), (.4, 1.8, 2.8), M("#7a4520", .5))
    box((.4, 1.6, 3.0), (2.2, 1.3, .1), M("#c9d3de", .3)); box((.4, .95, 3.7), (2.2, .1, 1.4), M("#c9d3de", .3), (.25, 0, 0))
    cyl((.4, .87, 3.75), .2, .04, M("#7f8aa0", .2), 16, rot=(PI / 2 + .25, 0, 0))
    cyl((2.9, 1.3, 3.35), .3, .65, M("#ffffff", .3), 16); cash_pile((-1.9, 1.5, 2.95), .75, .55, 26, .6)
    box((.4, .42, 1.6), (4.4, .12, 1.1), M("#ffd23f", .4)); text("THE OFFICE", (.4, .3, 1.6), .56, "#22203a")
    duck = blob((-1.0, .9, 3.35), .3, M("#ffd23f", .3), 0, .03); 
    cash_pile((5, 3.5, 0), 1.7, 1.6, 60); cash_pile((-4.6, 4.4, 0), 1.6, 1.3, 60)
    camera((-.9, -8.4, 5.4), (.4, 4, 4.6), 20)


def boat(c=(0, 0, 0)):
    e = bpy.data.objects.new("boat", None); e.location = c; CUR[0].objects.link(e)
    W, R_ = M("#ffffff", .25), M("#e23b3b", .35)
    prof = [(-7, 0), (-7, 2.8), (4, 3), (9.5, 0)]
    vs, fs = [], []
    for z, k, dz in ((0, .8, 0), (3.2, 1, .9)):
        for px, py in [(-7, 3), (3, 3), (9.5 if z else 7.5, 0), (3, -3), (-7, -3)]:
            vs.append((px, py * k, z + (dz if px > 5 else 0)))
    fs = [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
    mesh(vs, fs, W, bevel=.15).parent = e
    box((-2, 0, 2.2), (10.2, 6.06, .5), R_, parent=e)
    box((-3.4, 0, 4.4), (5.6, 4.4, 2.4), W, bevel=.25, parent=e)
    for k in range(3): cyl((-5 + k * 1.6, -2.25, 4.5), .5, .12, M("#5fb4e8", .08), 20, rot=(PI / 2, 0, 0), parent=e)
    box((-3.6, 0, 5.85), (6.4, 5, .3), R_, parent=e)
    cyl((-5, 0, 8), .1, 4.4, W, 8, parent=e); box((-6, 0, 9.4), (1.9, .06, 1.2), M("#4aa857", .6), parent=e)
    t = text("$", (-6, -.08, 9.4), 1.0, "#ffffff"); t.parent = e
    t = text("BABY'S BOAT", (1.0, -3.12, 1.35), .62, "#e23b3b"); t.parent = e
    for k in range(6): cyl((2 + k * 1.1, -2.7 + k * .45, 4.1), .05, 1.5, CHROME(), 8, parent=e)
    return e


def baby():
    sea = box((0, 150, -1), (900, 500, 2), M("#1ba7d8", .08, kind="noise", scale=.35, color2="#5fd4ee", bump=.55), bevel=0)
    day()
    for k in range(3):
        blob((-60 + k * 55, 210, -4), 22, M("#f4dca0", .9), k, .2, .35)
        for q in range(3):
            cyl((-62 + k * 55 + q * 9, 200, 8), .8, 14, M("#8a5a34", .8), 8, .5)
            for a in range(6): box((-62 + k * 55 + q * 9 + 3 * math.cos(a), 200 + 3 * math.sin(a), 15), (6, 1.4, .3), M("#4fb04a", .7), (0, .35, a))
    b = boat((0, 12, -.6)); b.rotation_euler = (0, -.03, -.35)
    p = person((3.3, 9.7, 3.0), PI + .1, "#ffffff", "#ffffff", "#f6c79f", "#e0b860", 0, "ok", None, arms=(.5, 2.6))
    p.root.scale = (.85, .85, .68); p.head.scale = (1.45, 1.45, 1.75)
    for s in (-1, 1): on_head(p, (s * .31, .67, .07), (.52, .08, .34), M("#15131a", .1), bv=.04)
    on_head(p, (0, .67, .16), (.3, .08, .08), M("#15131a", .1))
    cyl((0, 0, .92), .85, .5, M("#ffffff", .5), 20, parent=p.head); on_head(p, (0, .75, .75), (1.1, .5, .1), M("#1c2a5a", .3))
    cyl((0, .75, .98), .16, .08, M("#ffd23f", .2), 14, rot=(-PI / 2, 0, 0), parent=p.head)
    cyl((0, .72, -.33), .17, .12, M("#7fd8ff", .3), 16, rot=(-PI / 2, 0, 0), parent=p.head)
    cash_pile((.2, 11, 3.0), 1.5, 1, 50); cash_rain(24, (-6, 9), (4, 20), (6, 18))
    camera((4.6, -2.2, 6.4), (2.0, 11, 5.9), 21)


def cents():
    street(); day()
    p = benny((0, 6, 0), PI, arms=(1.45, .1), look=.1)
    for k, (x, m) in enumerate(((-.25, "#c87a3a"), (.25, "#d9dde4"))):
        cyl((x, 0, -2.0), .22, .07, M(m, .25), 20, rot=(PI / 2, 0, 0), parent=p.arms[0])
    for i, (x, y) in enumerate(((-6.5, 17), (6.5, 20))):
        shower((x, y, 0), 0, cash=12, wall=("#66c7e8", "#ff9fb8")[i]); cap(townie(i + 1, (x, y, .3), PI, arms=(2.7, 2.7)))
    for k in range(9):                                          # stink swirls
        a = k * .75
        b = blob((math.cos(a) * 1.9, 6.6 + math.sin(a) * .6, 1 + k * .55), .16, M("#a9d64a", .8), k, .2); b.scale = (.32, .1, .12)
    camera((-.9, -3.4, 3.3), (.1, 6, 4.2), 25, 2)


def stare():
    street(); day()
    k = 0
    for row, (y, n) in enumerate(((10, 4), (13.4, 5), (17, 6), (21, 6), (25.5, 7), (31, 8))):
        for q in range(n):
            x = (q - (n - 1) / 2) * 2.75 + rng.uniform(-.25, .25)
            p = townie(k, (x, y + rng.uniform(-.5, .5), 0), PI - math.atan2(x, y) * .6)
            if k % 3 != 2: cap(p, ("#ff8fc0", "#ffe066", "#7fd8ff")[k % 3])
            k += 1
    benny((.1, 2.4, 0), 0, mood="scared")
    camera((-1.2, -7.4, 6.6), (.2, 10, 4.7), 22)


def carry():
    street(); day()
    for i, (x, y) in enumerate(((-1.9, 8), (1.9, 8), (-1.9, 11.2), (1.9, 11.2))):
        townie(i, (x, y, 0), PI, True, arms=(2.9, 2.9), walk=.35 * (-1) ** i)
    box((0, 9.6, 6.0), (6, 5.4, .4), M("#b3262e", .7), bevel=.12)
    G = M("#ffd23f", .2)
    for s in (-1, 1):
        box((s * 3.05, 9.6, 6), (.3, 6.6, .5), G); box((s * 1.45, 9.8, 7.5), (.4, 1.9, 1.8), G)
        blob((s * 1.45, 11, 12.2), .4, G, 0, 0)
    box((0, 11, 9), (3.3, .5, 6), G, bevel=.15); box((0, 10.7, 9.1), (2.5, .2, 5), M("#d23b46", .8), bevel=.1); box((0, 9.8, 6.9), (2.7, 2, 1), M("#d23b46", .8), bevel=.2)
    p = benny((0, 9.6, 6.1), PI, sit=True, arms=(.4, 2.5))
    for i, (x, y) in enumerate(((-6.4, 9), (6.5, 10), (-6, 15), (6.2, 16), (0, 17), (-3.4, 19), (3.5, 20), (-7, 21), (7, 24), (0, 24))):
        townie(i + 2, (x, y, 0), PI, True, arms=(2.6, .2) if i % 2 else (.3, 2.6))
    cash = None
    for k in range(60):
        b = box((rng.uniform(-9, 9), rng.uniform(4, 28), rng.uniform(6, 17)), (.28, .04, .28), M(("#ff5c8a", "#ffd34d", "#5fd4ee", "#8fd67a")[k % 4], .5), [rng.uniform(0, 6) for _ in range(3)], 0)
    camera((-2.2, -5, 3.0), (0, 9.6, 7.2), 21)


def boom():
    hs, lp, ts = protos()
    box((0, 60, -1), (500, 400, 2), M("#5cb347", .9, kind="noise", scale=.2, color2="#86d05a"), bevel=0)
    box((0, 60, .05), (12, 300, .3), STONE(.6), bevel=0)
    for k in range(13):
        for s in (-1, 1):
            if k == 2 and s == 1: continue
            inst(hs[rng.randrange(6)], (s * 13, -14 + k * 15, 0), s * PI / 2)
            if k % 2: inst(ts[1], (s * 26, -8 + k * 15, 0), k)
    X, Y = 13.5, 16                                              # Benny's house with the roof gone
    W = M("#ffcf6a", .8); T = M("#7a4a2c", .7)
    for s in (-1, 1): box((X + 5.5, Y + s * 6, 5), (11, .6, 10), W)
    box((X, Y, 5), (.6, 12, 10), W); box((X + 11, Y, 5), (.6, 12, 10), W)
    for z in (5.3, 10.1): box((X - .1, Y, z), (.7, 12.8, .5), T)
    for q in (-3.4, 0, 3.4): box((X - .4, Y + q, 7.6), (.2, 1.9, 2.6), M("#5fb4e8", .08)); box((X - .35, Y + q, 7.6), (.2, 2.4, 3.1), M("#fff6e6", .5))
    box((X - .4, Y, 2.4), (.2, 2.4, 4.4), M("#2d6e6a", .4))
    box((X + 1, Y - 5, 31), (9, 14, .6), M("#d8482f", .7), (.5, .7, .3)); box((X + 13, Y + 3, 27), (9, 14, .6), M("#d8482f", .7), (-.5, -.8, .2))
    for k in range(26): box((X + rng.uniform(-8, 18), Y + rng.uniform(-9, 9), rng.uniform(14, 34)), (rng.uniform(.4, 1.8), .5, .4), T, [rng.uniform(0, 6) for _ in range(3)])
    for _ in range(620):                                        # a fountain of cash
        u = rng.random(); a = rng.uniform(0, 6.3); q = (1.2 + 15 * u ** 2.2) * rng.random() ** .5
        bill((X + 5.5 + math.cos(a) * q, Y + math.sin(a) * q, 8 + 40 * u - (q * .35 if u > .7 else 0)), [rng.uniform(0, 6.3) for _ in range(3)], 1.5)
    cash_rain(170, (-22, 30), (-14, 60), (3, 46), 1.4)
    for i, (x, y) in enumerate(((-1, 0), (2.5, 4), (-3.5, 7), (1, 11), (-2, 16), (3, 20), (-4, 24))):
        townie(i, (x, y, .2), PI * .9 + i, arms=(2.8, 2.8))
    for k in range(11): blob((-300 + k * 60, 400, -14), 75, M(("#6cc04a", "#4fae4e")[k % 2], .9), k, .3, .8)
    day()
    camera((-9, -30, 11), (8.6, 18, 21), 21)


def waterbill():
    room(18, 18, 12, wall="#8fa3d9", floor="#9a6a45")
    p = benny((-1.9, 1.5, 0), PI, dirty=False, mood="scared", arms=(.2, .2), look=-.3)
    d = person((-4.7, 3.2, 0), PI - .3, "#ffffff", "#2b3350", "#f0bd94", "#3a2618", 0, "scared", None, arms=(2.9, 2.9)); tie(d)
    P = M("#fffdf5", .8)
    box((2.3, 2.6, 5.9), (4.7, .12, 11.8), P, bevel=0)
    for k in range(9): box((2.3, 2.4 - .13 * k * k * .28 - k * .55, .12 + .16 * math.sin(k * 1.3) + .1), (4.7, 1, .08), P, (.25 * math.cos(k * 1.3), 0, 0), 0)
    text("WATER BILL", (2.3, 2.5, 10.4), .56, "#2f62d0")
    for k in range(9):
        box((1.2, 2.52, 9.2 - k * .55), (2 + .3 * math.sin(k * 3), .04, .14), M("#9aa3b5", .8), bevel=0); box((3.9, 2.52, 9.2 - k * .55), (.9, .04, .14), M("#9aa3b5", .8), bevel=0)
    text("TOTAL:", (2.3, 2.5, 3.8), .7, "#22203a"); text("ALL OF IT", (2.3, 2.5, 2.7), .74, "#e23b3b")
    cash_rain(5, (-6, 6), (-3, 6), (.1, .15))
    camera((-.4, -8.8, 4.6), (.45, 3, 5.7), 17.5)


def hook2():
    hook()                                                      # looking up into the shower head: cash pours at us
    cash_rain(70, (-.3, 3.1), (7.2, 10.6), (3.5, 8.1), .9)
    camera((-.9, 4.2, 2.7), (1.5, 9.2, 7.9), 20)


def hook3():
    hook()
    camera((-7, -3, 12.5), (1.5, 20, 3.5), 20)


def classroom2():
    classroom()
    camera((-.6, -1.2, 5.0), (1.5, 5.4, 5.6), 24)


globals()[SHOT]()
render_still()
