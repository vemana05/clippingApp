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


def hop(ob, c, v, T, phase, g):
    """ob jumps from c with speed v every T seconds, falling back with gravity g."""
    def fn(t, u):
        q = (t / T + phase) % 1 * T
        ob.location = (c[0] + v[0] * q, c[1] + v[1] * q, c[2] + v[2] * q - g * q * q / 2)
    ANIM.append(fn)


def coin(c, rot, s=1):
    if "c" not in CASH:
        with proto() as col:
            cyl((0, 0, 0), .36, .1, M("#ffc21f", .16, .22), 22); cyl((0, 0, 0), .27, .13, M("#ffe27a", .2, .25), 22)
            box((0, 0, 0), (.07, .34, .16), M("#c9850c", .3), bevel=0)
        CASH["c"] = col
    e = inst(CASH["c"], c, 0, s)
    e.rotation_euler = rot
    return e


def coins(c, n, floor, beat=.42, s=1.0):
    """Coins pop out of the top in bursts, spin, arc over and drop to the floor."""
    g, T = 15, beat * 4
    for k in range(n):
        a, out = rng.uniform(0, 6.3), rng.uniform(.7, 3.0)
        v = (math.cos(a) * out, math.sin(a) * out * .7, rng.uniform(5.5, 9.0))
        ob, ph = coin(c, (0, 0, 0), s * rng.uniform(.9, 1.2)), (k % 4) / 4 + rng.uniform(0, .05)
        sp = [rng.uniform(-9, 9) for _ in range(3)]
        def fn(t, u, ob=ob, v=v, ph=ph, sp=sp):
            q = (t / T + ph) % 1 * T
            ob.location = (c[0] + v[0] * q, c[1] + v[1] * q, max(floor, c[2] + v[2] * q - g * q * q / 2))
            ob.rotation_euler = [w * q for w in sp]
        ANIM.append(fn)


def coin_pile(c, r, h, n=90):
    if globals().get("NOCOIN"): return
    blob(c, 1, M("#e0a21c", .3, kind="noise", scale=7, color2="#ffd75a", bump=.8), 2, .15).scale = (r, r, h)
    for _ in range(int(n * 1.5)):
        a, q = rng.uniform(0, 6.3), rng.random() ** .5
        coin((c[0] + math.cos(a) * q * r * 1.1, c[1] + math.sin(a) * q * r * 1.1, c[2] + h * math.sqrt(max(0, 1 - q * q)) + .04), (rng.uniform(-.7, .7), rng.uniform(-.7, .7), a))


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
        W, S_ = M("#7fd0ff", .05, .25), M("#d8f3ff", .1, .3)
        for k in range(75):                                     # a real shower of water
            a, q = rng.uniform(0, 6.3), rng.random() ** .5
            l = rng.uniform(.7, 1.9)
            c = (x + math.cos(a) * q * 1.45, y + math.sin(a) * q * 1.3, z + rng.uniform(.8, h - 1))
            FALL.append((cyl(c, rng.uniform(.03, .055), l, W, 5), z + .5, z + h - .8, rng.uniform(17, 22), None, Vector(c), None))
        for k in range(22):                                     # splashes on the floor and off the shoulders
            top = k % 3 == 0
            a, v, T = rng.uniform(0, 6.3), rng.uniform(1.2, 3), rng.uniform(.3, .5)
            b0 = Vector((x + math.cos(a) * 1.1, y + math.sin(a) * .8, z + (4.6 if top else .4)))
            hop(blob(b0, rng.uniform(.06, .13), S_, k, .1), b0, (math.cos(a) * v, math.sin(a) * v, rng.uniform(3, 5)), T, rng.random(), 14)
        if cash and not globals().get("NOCOIN"):
            cyl((x, y, z + h + .3), .34, .75, M("#f2b632", .18), 20, .55)      # the golden spout on top
            coins((x, y, z + h + .7), cash * 2, z + .25)
            for k in range(cash):
                a, q = rng.uniform(0, 6.3), rng.uniform(1.1, 2.1)
                coin((x + math.cos(a) * q, y + math.sin(a) * q, z + .42), (rng.uniform(-.2, .2), rng.uniform(-.2, .2), a))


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
            q = blob((s_ * .08, .19, .2), .045, M("#1a1218", .3), 0, 0)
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


def bathroom(tile="#7fd0ea", wall="#ffe3a6", gold=False):
    """A home bathroom: tiled shower corner with a glass side and curtain, tub, sink, mirror, window, toilet, mat."""
    room(15, 16, 14, wall=wall, floor="#dfe8ee", trim="#ffffff")
    box((0, 0, .03), (14.8, 15.8, .06), M("#bcd3df", .25, kind="brick", scale=.55, color2="#ffffff", bump=.15), bevel=0)
    box((.6, 7.6, 5.2), (7.4, .3, 10.4), M(tile, .2, kind="brick", scale=.9, color2="#ffffff", bump=.25))
    G = M("#ffd23f", .2) if gold else M("#ffffff", .3)
    cyl((.6, 3.1, 10.2), .09, 7.4, CHROME(), 10, rot=(0, PI / 2, 0))
    for q in range(6):
        cyl((4.35 - q * .26, 3.1 + .12 * (q % 2), 5.6), .2, 9, M("#ff7fa8", .85), 10)
        cyl((-3.1 + q * .22, 3.1 + .12 * (q % 2), 5.6), .18, 9, M("#ff7fa8", .85), 10)
    box((-5.6, 6.2, 1.9), (3, 2.2, 3.4), M("#b9753f", .5)); box((-5.6, 6.1, 3.75), (3.3, 2.5, .35), G); cyl((-5.6, 5.9, 3.95), .8, .12, M("#dff4ff", .1), 20)
    cyl((-5.6, 6.9, 4.5), .1, 1.1, CHROME(), 10)
    box((-5.6, 7.6, 7.1), (3, .25, 3.8), G); box((-5.6, 7.45, 7.1), (2.5, .1, 3.3), M("#cfeaf5", .05), bevel=0)
    box((6.2, 6.3, 1.3), (1.9, 2.5, .5), G, bevel=.2); box((6.2, 7.2, 2.6), (2, .8, 2.2), G, bevel=.15); cyl((6.2, 6.2, .6), .6, 1.2, G, 16)
    box((-7.2, 1.2, 7), (.2, 3.6, 4), M("#ffffff", .4)); box((-7.1, 1.2, 7), (.2, 3, 3.4), M("#9fdcff", .3, .8), bevel=0)
    box((.6, .2, .12), (4.4, 2.2, .14), M("#ffb347", .95, kind="noise", scale=12, color2="#ffcf85", bump=.4), bevel=.05)
    blob((3.6, 1.0, .5), .45, M("#ffd23f", .35), 0, .03); blob((3.6, .75, 1.05), .28, M("#ffd23f", .35), 0, .03); box((3.6, .45, 1.02), (.22, .25, .1), M("#ff8a2a", .4))


def hook():
    bathroom()
    shower((.6, 5.4, 0), 0, cash=26)
    p = townie(0, (.6, 5.4, .3), PI, arms=(2.75, 2.75)); cap(p, "#ffe066")
    coin_pile((3.4, 3.7, 0), 1.6, 1.2); coin_pile((-2.6, 3.6, 0), 1.3, .9, 60)
    camera((-1.1, -7.4, 5.0), (.45, 5, 6.1), 19)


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
    coin_pile((5.2, 6.4, 0), 1.7, 1.2, 70)
    camera((-.9, -9.4, 5.2), (.4, 6, 5.3), 22)


def mayor():
    bathroom("#c9a5f0", "#f3dcff", True)                        # the mayor's fancy bathroom at home
    for s_ in (-1, 1):
        cyl((.6 + s_ * 4.0, 6.6, 5.5), .5, 11, M("#fff6e6", .4), 20); cyl((.6 + s_ * 4.0, 6.6, .5), .75, .8, M("#ffd23f", .2), 20)
    shower((.6, 5.4, 0), 0, gold=True, cash=22)
    p = person((.6, 5.4, .3), PI, "#6a3f8c", "#33224a", "#8d5a86", "#c9c3d6", 0, "ok", None, arms=(.25, 2.4), jacket="#4a2a6a")
    tophat(p)
    W = M("#5f3560", .8)                                        # raisin wrinkles
    for k in range(5):
        on_head(p, (0, .605, .53 - .05 * k) if k < 2 else ((-.52 if k % 2 else .5), .605, -.12 - .1 * (k - 2)), (1.0 - .2 * k if k < 2 else .22, .05, .035), W, (0, .12 * (-1) ** k, 0), 0)
    for a in p.arms:
        for k in range(4): box((0, 0, -.35 - k * .42), (1.0, 1.0, .05), M("#33224a", .8), (0, .12 * (-1) ** k, 0), 0, a)
    box((0, .56, 3.1), (.45, .06, 2.4), M("#ffd23f", .5), (0, .75, 0), .02, p.root)
    coin_pile((-2.4, 3.6, 0), 1.5, 1.1, 70); coin_pile((3.6, 3.8, 0), 1.3, 1.2, 50)
    camera((-1.0, -5.6, 4.6), (.5, 5, 5.2), 21)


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
    cyl((2.9, 1.3, 3.35), .3, .65, M("#ffffff", .3), 16); coin_pile((-1.9, 1.5, 2.95), .75, .55, 26)
    box((.4, .42, 1.6), (4.4, .12, 1.1), M("#ffd23f", .4)); text("THE OFFICE", (.4, .3, 1.6), .56, "#22203a")
    duck = blob((-1.0, .9, 3.35), .3, M("#ffd23f", .3), 0, .03); 
    coin_pile((5, 3.5, 0), 1.7, 1.6, 60); coin_pile((-4.6, 4.4, 0), 1.6, 1.3, 60)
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


def babyman(loc, yaw, rich=True, muddy=False, arms=(.5, 2.6), size=.85):
    p = person(loc, yaw, "#ffffff", "#ffffff", "#f6c79f", "#e0b860", 0, "ok", None, arms=arms)
    p.root.scale = (size, size, size * .8); p.head.scale = (1.45, 1.45, 1.75)
    cyl((0, .72, -.33), .17, .12, M("#7fd8ff", .3), 16, rot=(-PI / 2, 0, 0), parent=p.head)
    if rich:
        for s in (-1, 1): on_head(p, (s * .31, .67, .07), (.52, .08, .34), M("#15131a", .1), bv=.04)
        on_head(p, (0, .67, .16), (.3, .08, .08), M("#15131a", .1))
        cyl((0, 0, .92), .85, .5, M("#ffffff", .5), 20, parent=p.head); on_head(p, (0, .75, .75), (1.1, .5, .1), M("#1c2a5a", .3))
        cyl((0, .75, .98), .16, .08, M("#ffd23f", .2), 14, rot=(-PI / 2, 0, 0), parent=p.head)
    if muddy:
        mud_on(p, 5)
    return p


def mud_on(p, seed, n=16):
    D, r = M("#4a3220", .9, kind="noise", scale=5, color2="#33210f", bump=.6), random.Random(seed)
    for k in range(n):
        b = blob((r.uniform(-.85, .85), .5, r.uniform(2.3, 3.9)), 1, D, k, .35); b.scale, b.parent = (r.uniform(.16, .36), .07, r.uniform(.14, .3)), p.root
    for k in range(7):
        b = blob((r.choice((-1, 1)) * r.uniform(.35, .6), .6, r.uniform(-.5, .5)), 1, D, k, .35); b.scale, b.parent = (.17, .06, .15), p.head
    for a_ in p.arms + p.legs:
        for k in range(3):
            b = blob((r.uniform(-.3, .3), .47, r.uniform(-1.5, -.3)), 1, D, k, .35); b.scale, b.parent = (.2, .06, .18), a_


def baby():
    sea = box((0, 150, -1), (900, 500, 2), M("#1ba7d8", .08, kind="noise", scale=.35, color2="#5fd4ee", bump=.55), bevel=0)
    day()
    for k in range(3):
        blob((-60 + k * 55, 210, -4), 22, M("#f4dca0", .9), k, .2, .35)
        for q in range(3):
            cyl((-62 + k * 55 + q * 9, 200, 8), .8, 14, M("#8a5a34", .8), 8, .5)
            for a in range(6): box((-62 + k * 55 + q * 9 + 3 * math.cos(a), 200 + 3 * math.sin(a), 15), (6, 1.4, .3), M("#4fb04a", .7), (0, .35, a))
    b = boat((0, 12, -.6)); b.rotation_euler = (0, -.03, -.35)
    babyman((3.3, 9.7, 3.0), PI + .1)
    cash_pile((.2, 11, 3.0), 1.5, 1, 50); cash_rain(24, (-6, 9), (4, 20), (6, 18))
    camera((4.6, -2.2, 6.4), (2.0, 11, 5.9), 21)


def cents():
    street(); day()
    p = benny((0, 6, 0), PI, arms=(1.45, .1), look=.1)
    for k, (x, m) in enumerate(((-.25, "#c87a3a"), (.25, "#d9dde4"))):
        cyl((x, 0, -2.0), .22, .07, M(m, .25), 20, rot=(PI / 2, 0, 0), parent=p.arms[0])
    for i, (x, y) in enumerate(((-6.5, 17), (6.5, 20), (3.5, 27))):   # neighbours keeping their distance
        townie(i + 1, (x, y, 0), PI, mood="scared")
    for k in range(9):                                          # stink swirls
        a = k * .75
        b = blob((math.cos(a) * 1.9, 6.6 + math.sin(a) * .6, 1 + k * .55), .16, M("#a9d64a", .8), k, .2); b.scale = (.32, .1, .12)
    camera((-.9, -3.4, 3.3), (.1, 6, 4.2), 25, 2)


def stare(turn=True):
    street(); day()
    k = 0
    for row, (y, n) in enumerate(((10, 4), (13.4, 5), (17, 6), (21, 6), (25.5, 7), (31, 8))):
        for q in range(n):
            x = (q - (n - 1) / 2) * 2.75 + rng.uniform(-.25, .25)
            p = townie(k, (x, y + rng.uniform(-.5, .5), 0), PI - math.atan2(x, y) * .6)
            if k % 3 != 2: cap(p, ("#ff8fc0", "#ffe066", "#7fd8ff")[k % 3])
            if turn:                                            # they face away, then one by one turn to look at Benny
                z1, st = p.root.rotation_euler.z, .15 + .5 * rng.random()
                def fn(t, u, p=p, z1=z1, st=st):
                    q = min(1, max(0, (u - st) / .22)); p.root.rotation_euler.z = z1 - PI * (1 - q * q * (3 - 2 * q))
                ANIM.append(fn)
            k += 1
    benny((.1, 2.4, 0), 0, mood="scared")
    camera((-1.2, -7.4, 6.6), (.2, 10, 4.7), 22)


def carry():
    street(); day()
    for i, (x, y) in enumerate(((-1.9, 8), (1.9, 8), (-1.9, 11.2), (1.9, 11.2))):
        townie(i, (x, y, 0), PI, True, arms=(2.9, 2.9), walk=.35 * (-1) ** i).go = 0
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
    for k in range(520):                                        # a fountain of cash
        a, o = rng.uniform(0, 6.3), rng.random() ** .5
        c, v, T = Vector((X + 5.5 + math.cos(a) * 3 * o, Y + math.sin(a) * 3 * o, 8)), (math.cos(a) * 7 * o, math.sin(a) * 7 * o, rng.uniform(17, 31)), 2.6
        ob = coin(c, (0, 0, 0), 2) if k % 3 == 0 else bill(c, (0, 0, 0), 1.6)
        hop(ob, c, v, T, rng.random(), 12); ob.rotation_euler = [rng.uniform(0, 6.3) for _ in range(3)]
        def fn(t, u, ob=ob, w=[rng.uniform(-6, 6) for _ in range(3)], b0=list(ob.rotation_euler)): ob.rotation_euler = [b0[i] + w[i] * t for i in range(3)]
        ANIM.append(fn)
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
    for k in range(6):
        box((1.2, 2.52, 9.2 - k * .55), (2 + .3 * math.sin(k * 3), .04, .14), M("#9aa3b5", .8), bevel=0); box((3.9, 2.52, 9.2 - k * .55), (.9, .04, .14), M("#9aa3b5", .8), bevel=0)
    text("TOTAL:", (2.3, 2.5, 5.7), .7, "#22203a"); text("ALL OF IT", (2.3, 2.5, 4.7), .74, "#e23b3b")
    cash_rain(5, (-6, 6), (-3, 6), (.1, .15))
    camera((-.4, -8.8, 4.6), (.45, 3, 5.7), 17.5)


def hook2():
    hook()                                                      # looking up at the shower head as cash pours out
    camera((-1.6, -1.2, 7.0), (.6, 5.4, 8.6), 22)


def hook3():
    """Three houses cut open like a dollhouse: somebody is showering in every bathroom."""
    day()
    box((0, 60, -.6), (400, 300, 1), M("#5cb347", .9, kind="noise", scale=.3, color2="#86d05a"), bevel=0)
    box((0, -5, -.35), (400, 7, .6), M("#c9b79c", .7, kind="brick", scale=.35, color2="#f3e6cf", bump=.4), bevel=0)
    for k in range(9): blob((-160 + k * 40, 190, -10), 48, M(("#6cc04a", "#4fae4e")[k % 2], .9), k, .3, .8)
    with proto() as tr: tree("#5aa85a", "#2f7a4a")
    n = 0
    for h, (wall, roof, tile) in enumerate((("#ff9f8a", "#3c4a86", "#7fd0ea"), ("#ffd257", "#c8432f", "#a6e3a1"), ("#7fc4e8", "#8c3548", "#ffb3cf"))):
        X = (h - 1) * 10.4
        W_, F = M(wall, .8), M("#fffaf0", .6)
        for s_ in (-1, 1): box((X + s_ * 4.6, 4, 10.2), (.5, 8, 20.4), W_)
        box((X, 8, 10.2), (9.2, .4, 20.4), W_, bevel=0)
        for z in (.1, 10.2, 20.4): box((X, 3.9, z), (9.9, 8.4, .5), F)
        for s_ in (-1, 1): box((X + s_ * 2.75, 3.9, 23), (7.5, 9.4, .5), M(roof, .6), (0, s_ * .78, 0))
        mesh([(X - 4.9, 7.9, 20.6), (X + 4.9, 7.9, 20.6), (X, 7.9, 25.3)], [(0, 1, 2)], W_)
        for z in (.35, 10.45):
            box((X, 7.7, z + 4.8), (8.8, .2, 9.4), M(tile, .25, kind="brick", scale=.8, color2="#ffffff", bump=.25), bevel=0)
            shower((X - .6, 5, z), 0, h=8.2, cash=14)
            p = townie(n, (X - .6, 5, z + .3), PI, arms=(2.7, 2.7) if n % 2 else (.3, 2.7)); cap(p, ("#ff8fc0", "#ffe066", "#7fd8ff")[n % 3])
            coin_pile((X + 2.7, 3.6, z), 1.2, .9, 34); box((X - 3.5, 5.8, z + 1.7), (1.4, 1.6, 3.4), M("#ffffff", .3), bevel=.12)
            n += 1
        inst(tr, (X + 5.2, 14, 0), h, 1.5)
    camera((-2.5, -29, 9.5), (.3, 5, 11.6), 25)


def classroom2():
    classroom()
    camera((-.6, -1.2, 5.0), (1.5, 5.4, 5.6), 24)


def shake(amount, grow=True):
    def fn(t, u):
        q = amount * (u if grow else 1)
        S.camera.location += Vector((math.sin(t * 71) * q, 0, math.sin(t * 93 + 1) * q))
    CAMSHAKE.append(fn)


CAMSHAKE = K.CAMSHAKE
def mayor2():
    mayor(); camera((-.9, .6, 5.0), (.6, 5.4, 5.6), 25)


def office2():
    office(); camera((-1.6, -4.4, 3.4), (.4, 1.5, 2.4), 24)


def babymud():
    day()
    box((0, 60, -.5), (400, 300, 1), M("#5cb347", .9, kind="noise", scale=.3, color2="#86d05a"), bevel=0)
    for k in range(9): blob((-160 + k * 40, 190, -10), 48, M(("#6cc04a", "#4fae4e")[k % 2], .9), k, .3, .8)
    for q in range(16): box((-9 + q * 1.2, 11, 1.6), (.9, .25, 3.2), M("#ffffff", .5), bevel=.1)
    box((0, 11.1, 2.2), (20, .2, .4), M("#ffffff", .5))
    D = M("#5a3c22", .25, kind="noise", scale=2, color2="#3a2412", bump=.6)
    b = blob((0, 5, 0), 1, D, 3, .25); b.scale = (3.8, 2.8, .3)
    p = babyman((0, 5, .2), PI, False, True, arms=(2.6, 2.6), size=.9)
    for k in range(34):
        a, v = rng.uniform(0, 6.3), rng.uniform(1.5, 4.5)
        c = Vector((math.cos(a), 5 + math.sin(a), .2)); hop(blob(c, rng.uniform(.08, .24), D, k, .2), c, (math.cos(a) * v, math.sin(a) * v, rng.uniform(5, 9)), 1.0, rng.random() * .3, 16)
    camera((-1, -3.6, 3.0), (0, 5, 3.4), 24)


def babyshower():
    bathroom("#ffc4dc", "#dff3ff"); shower((.6, 5.4, 0), 0, cash=34)
    babyman((.6, 5.4, .3), PI, False, True, arms=(2.6, 2.6), size=.95); coin_pile((3.2, 3.7, 0), 1.6, 1.7); coin_pile((-2.3, 3.6, 0), 1.6, 1.5)
    camera((-.8, -3.4, 4.4), (.6, 5, 5.2), 21)


def baby2():
    baby(); camera((2.2, 2.2, 6.0), (3.3, 9.7, 5.6), 27)


def benny2():
    cents(); camera((-.5, .6, 4.2), (0, 6, 4.5), 30, 2)


def centsclose():
    cents(); camera((.9, 1.6, 4.3), (1.25, 4.6, 3.15), 30, 2)


def mushclose():
    cents(); camera((-1.0, 2.4, 5.6), (-.2, 6, 5.25), 34, 1.6)


def nightlights():
    world("#0a1452", "#3a3d9c", .55, False)
    for l in [o for o in S.objects if o.type == "LIGHT"]: bpy.data.objects.remove(l)
    K.DAY = False
    light((-4, -5, 9), "#a8b4ff", 6500, 2); light((6, 0, 7), "#ffb45e", 3000, 1)
    K.DAY = True


def bed():
    room(16, 16, 12, wall="#3557a8", floor="#7a4a30"); nightlights()
    Wd = M("#7a4520", .5)
    box((.5, 7, 3), (6, .5, 6), Wd, bevel=.15); box((.5, 3.6, 1.0), (5.8, 7, 1.3), Wd); box((.5, 3.6, 1.95), (5.5, 6.8, .8), M("#eef0fb", .9), bevel=.3)
    b = blob((.5, 2.2, 2.3), 1, M("#7a8a4a", .95, kind="stripe", scale=1.3, color2="#a3b46a", bump=.3), 3, .1); b.scale = (3.2, 2.7, .95)
    p = benny((.5, 4.2, 1.2), PI, mood="scared", sit=True, arms=(2.95, 2.95))
    box((-5.2, 7.6, 7), (3.4, .2, 4), M("#ffffff", .5)); box((-5.2, 7.5, 7), (2.9, .2, 3.5), M("#ffd27a", .3, 1.6), bevel=0)
    text("*SCRUB*", (-1.7, 5.8, 9.6), .62, "#7fd0ff", emit=1.5); t = text("CHA-CHING!", (1.6, 6, 8.5), .5, "#ffd23f", emit=1.5)
    camera((-1.2, -6.4, 6.6), (.2, 4, 5.6), 21)


def bird(c, r, ph, col):
    e = bpy.data.objects.new("bd", None); CUR[0].objects.link(e)
    b = blob((0, 0, 0), 1, M(col, .6), 1, .05); b.scale, b.parent = (.34, .5, .32), e
    blob((0, .48, .25), .26, M(col, .6), 1, .02).parent = e; cyl((0, .8, .22), .09, .28, M("#ff9a2e", .4), 8, .01, (-PI / 2, 0, 0), e)
    for s_ in (-1, 1): blob((s_ * .13, .66, .34), .055, M("#15131a", .3), 1, 0).parent = e
    W_ = [box((s_ * .5, 0, .1), (.85, .5, .08), M(col, .6), parent=e) for s_ in (-1, 1)]
    def fn(t, u):
        a = t * 3.2 + ph
        e.location, e.rotation_euler = (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r * .8, c[2] + .4 * math.sin(a * 2 + ph)), (0, 0, a)
        for s_, w in zip((-1, 1), W_): w.rotation_euler.y = s_ * .8 * math.sin(t * 22 + ph)
    ANIM.append(fn)


def birds():
    cents()
    for k in range(6): bird((0, 6, 4.7 + .28 * k), 2.1 + .12 * k, k * 1.05, ("#4a90e2", "#ff6b6b", "#ffd23f")[k % 3])
    camera((-1.0, -2.6, 3.8), (0, 6, 4.7), 24)


def skunk(c, yaw, ph=0, sign=None):
    e = bpy.data.objects.new("sk", None); e.location, e.rotation_euler = c, (0, 0, yaw); CUR[0].objects.link(e)
    B, Wt = M("#1d1a22", .8), M("#ffffff", .8)
    box((0, 0, 1), (1.1, 1.9, 1.05), B, bevel=.25, parent=e); box((0, -.05, 1.56), (.4, 1.9, .1), Wt, parent=e)
    box((0, 1.2, 1.6), (.95, .85, .85), B, bevel=.2, parent=e); box((0, 1.25, 2.04), (.26, .8, .06), Wt, parent=e)
    blob((0, 1.68, 1.5), .13, M("#ff7fa8", .4), 0, 0).parent = e
    for s_ in (-1, 1):
        blob((s_ * .24, 1.6, 1.75), .1, Wt, 0, 0).parent = e; blob((s_ * .24, 1.68, 1.75), .055, B, 0, 0).parent = e
        box((s_ * .3, 1.0, 2.12), (.24, .16, .28), B, parent=e)
        for y in (-.65, .65): box((s_ * .36, y, .3), (.32, .34, .6), B, parent=e)
    q = bpy.data.objects.new("tl", None); q.location, q.parent = (0, -.9, 1.3), e; CUR[0].objects.link(q)
    b = blob((0, -.25, 1.0), 1, B, 2, .15); b.scale, b.parent = (.45, .4, 1.15), q
    b = blob((0, -.42, 1.1), 1, Wt, 2, .15); b.scale, b.parent = (.22, .3, 1.05), q
    ANIM.append(lambda t, u: setattr(q, "rotation_euler", (.25 * math.sin(t * 6 + ph), .2 * math.sin(t * 5 + ph), 0)))
    if sign:
        cyl((1.1, 1.3, 1.6), .08, 3.2, M("#8a5a34", .7), 8, parent=e); box((1.1, 1.35, 3.6), (3.5, .15, 1.7), M("#fffdf5", .7), parent=e)
        for k, ln in enumerate(sign): text(ln, (1.1, 1.46, 3.95 - k * .66), .52, "#d23b32", (PI / 2, 0, PI)).parent = e


def skunks():
    street(); day()
    benny((-2.3, 9.5, 0), PI, mood="scared", look=.35)
    skunk((2.2, 6, 0), PI - .1, 0, ("PLEASE", "LEAVE")); skunk((4.3, 9.5, 0), PI + .2, 2); skunk((-.2, 12.5, 0), PI, 4)
    camera((-.6, -4.6, 3.4), (.1, 8, 3.3), 21)


def dry():
    bathroom(); shower((.6, 5.4, 0), 0, cash=0)
    p = townie(0, (.6, 5.4, .3), PI, mood="scared", arms=(.9, .9)); cap(p, "#ffe066")
    cyl((.6, 5.4, 9.2), .34, .75, M("#8a7a5a", .5), 20, .55)
    e = blob((.6, 5.4, 10), .4, M("#8a7f70", .8), 0, .1); W_ = [box((s_ * .35, 0, 0), (.6, .4, .05), M("#c9bfae", .8), parent=e) for s_ in (-1, 1)]
    e.scale = (.4, .4, .4)
    def fn(t, u):
        e.location = (.6 + .8 * math.sin(t * 3), 5.0, 9.6 + min(1.6, t * 1.1) + .15 * math.sin(t * 9))
        for s_, w in zip((-1, 1), W_): w.rotation_euler.y = s_ * .9 * math.sin(t * 30)
    ANIM.append(fn)
    camera((-1.1, -5.6, 5.0), (.5, 5, 6.6), 21)


def dry2():
    bathroom(); shower((.6, 5.4, 0), 0, cash=0); p = townie(4, (.6, 5.4, .3), PI, mood="scared", arms=(2.7, .5)); cap(p, "#7fd8ff")
    camera((-.6, -.6, 5.2), (.6, 5.4, 6.0), 22)


def mayordry():
    globals()["NOCOIN"] = True; mayor()


def nickel():
    bathroom("#c9a5f0", "#f3dcff", True); shower((.6, 5.4, 0), 0, gold=True, cash=0)
    person((.6, 6.2, .3), PI, "#6a3f8c", "#33224a", "#8d5a86", "#c9c3d6", 0, "scared", None, jacket="#4a2a6a", arms=(.5, .5))
    c = cyl((.6, 3.9, .5), .5, .12, M("#d5dbe2", .15), 28); text("5", (0, 0, .07), .6, "#6b7480", (0, 0, 0)).parent = c
    def fn(t, u):
        q = max(0, 1 - t / .35); b = abs(math.sin(max(0, t - .35) * 9)) * .7 * math.exp(-max(0, t - .35) * 4)
        c.location.z, c.rotation_euler = .45 + q * 6 + b, (.75 + 9 * q + b, .3 * b, 0)
    ANIM.append(fn); camera((-.1, -.7, 2.6), (.6, 4.2, 1.0), 26)


def coupon():
    globals()["NOCOIN"] = True; office()
    e = box((.4, .2, 3.35), (4.4, .1, 2.4), M("#fff27a", .7), (.05, .06, 0), .03)
    for k, (tx, z, c, sz) in enumerate((("COUPON", .72, "#d23b32", .72), ("10% OFF", -.02, "#22203a", .66), ("SOAP", -.74, "#2f62d0", .66))): text(tx, (0, -.1, z), sz, c).parent = e
    ANIM.append(lambda t, u: setattr(e, "rotation_euler", (.05, .06 + .05 * math.sin(t * 5), 0)))
    camera((-.9, -7.2, 5.0), (.4, 1, 3.0), 20)


def panic():
    street(); day()
    for i in range(18):
        x, y = rng.uniform(-7, 7), rng.uniform(5, 30)
        p = townie(i, (x, y, 0), rng.choice((PI, PI, PI + 1, PI - 1, .3, 1.5, -1.5)), mood="scared", walk=.6, arms=(2.9, 2.9)); p.go = 2.0
        if i % 2: cap(p, ("#ff8fc0", "#ffe066", "#7fd8ff")[i % 3])
    camera((-2.4, -5, 4.6), (.3, 14, 4.2), 20); shake(.05, False)


def teach():
    room(wall="#a8e0c8")
    box((-1, 9.6, 6.6), (12.5, .3, 6), M("#8a5a34", .6)); box((-1, 9.42, 6.6), (11.9, .2, 5.4), M("#22624a", .8), bevel=0)
    text("2 + 2 = ?", (-1.6, 9.25, 7.6), 1.3, "#ffffff"); text("(HELP)", (-1.6, 9.25, 5.6), .9, "#fff2a0")
    t = person((3.0, 6.2, 0), PI + .15, "#b05ac8", "#3a3f6e", "#f0bd94", "#d9d2e6", 1, "scared", None, arms=(.3, 2.2))
    for s in (-1, 1): box((s * .3, .66, .06), (.44, .05, .4), M("#222038", .3), parent=t.head); box((s * .3, .69, .06), (.33, .05, .29), M("#dff4ff", .1), parent=t.head)
    for k, (x, y) in enumerate(((-4.4, .6), (-.4, .2), (3.8, .6))):
        box((x, y, 2.3), (3, 1.9, .25), M("#e8a85a", .5)); box((x, y, 1.1), (.4, 1.2, 2.2), M("#7f8aa0", .4)); townie(k + 1, (x, y - 2, 0), .1 * (1 - k), arms=(.9, .9)).root.scale = (.72,) * 3
    camera((-.8, -8.2, 6.2), (.2, 6, 5.0), 20)


def babylook():
    baby(); D = M("#a8713f", .7, kind="plank", scale=.5, color2="#c98a55")
    box((-.5, 1.2, 1.6), (12, 4.6, .4), D); benny((.4, 1.6, 1.8), 0)
    camera((-1.2, -7.4, 6.6), (1.4, 9, 5.4), 22)


def idea():
    cents(); e = blob((0, 6, 7.7), .62, M("#ffe14d", .2, 2.5), 0, 0); cyl((0, 0, -1.05), .5, .7, M("#9aa3b5", .3), 16, parent=e)
    def fn(t, u):
        q = min(1, max(0, (t - .25) * 6)); k = q * (1 + .25 * math.sin(min(1, q) * PI)) + .001; e.scale = (.62 * k,) * 3
    ANIM.append(fn); camera((-.7, -.6, 4.2), (0, 6, 5.6), 25)


def dirt():
    cents()
    coins((0, 5.35, 2.9), 46, -3, .42, .55)
    camera((-.4, .9, 3.0), (0, 6, 3.1), 27)


def sparkle(c, s, ph):
    e = bpy.data.objects.new("sp", None); e.location = c; CUR[0].objects.link(e); m = M("#ffffff", .3, 3)
    for r_ in (0, PI / 2): box((0, 0, 0), (.1, .1, 1.1), m, (0, r_, 0), .04, e)
    ANIM.append(lambda t, u: setattr(e, "scale", (s * abs(math.sin(t * 4 + ph)) + .01,) * 3))


def clean():
    street(); day()
    for k, (x, y) in enumerate(((-3.6, 9), (0, 8), (3.6, 9), (-5.6, 13), (-1.9, 13), (1.9, 13), (5.6, 13), (-3.6, 17), (3.6, 17), (0, 17))):
        p = townie(k, (x, y, 0), PI, arms=(.3, 2.6) if k % 2 else (.2, .2))
        if k % 3 != 2: cap(p, ("#ff8fc0", "#ffe066", "#7fd8ff")[k % 3])
        for q in range(4): sparkle((x + rng.uniform(-1.5, 1.5), y - .9, rng.uniform(2, 6.4)), rng.uniform(.5, 1), rng.uniform(0, 6))
    camera((-1.5, -4.6, 4.2), (0, 9, 4.6), 21)


def carry2():
    carry(); camera((-.8, -1.6, 4.6), (0, 8, 5.0), 27)


def bennybath(**kw):
    bathroom("#9ad0a0", "#ffe3a6"); shower((.6, 5.4, 0), 0, flow=False); return benny((.6, 5.4, .35), PI, mood="scared", **kw)


def handle():
    bennybath(arms=(1.5, .1))
    e = bpy.data.objects.new("h", None); e.location = (1.75, 3.9, 4.0); CUR[0].objects.link(e); G = M("#ffd23f", .18)
    for k in range(4): cyl((.36 * math.cos(k * PI / 2), 0, .36 * math.sin(k * PI / 2)), .13, .72, G, 12, rot=(0, PI / 2 - k * PI / 2, 0), parent=e)
    cyl((0, .3, 0), .2, .9, G, 14, rot=(PI / 2, 0, 0), parent=e); cyl((0, -.12, 0), .24, .2, M("#e23b3b", .3), 16, rot=(PI / 2, 0, 0), parent=e)
    cyl((1.75, 4.6, 2.2), .12, 4.4, CHROME(), 10)
    ANIM.append(lambda t, u: setattr(e, "rotation_euler", (0, -3.2 * min(1, u * 1.3), 0)))
    camera((-.5, -1.4, 4.7), (1.0, 5, 4.4), 25)


def drop():
    bennybath(arms=(.15, .15))
    d = blob((.6, 4.7, 8), .2, M("#5fc4ff", .05, .3), 0, 0, 1.5); S_ = [blob((.6, 4.7, 5), .07, M("#8fdcff", .05, .3), k, 0) for k in range(9)]
    def fn(t, u):
        h = .62
        d.location.z = max(4.55, 8.2 - 3.6 * (u / h) ** 2); d.scale = (.2,) * 3 if u < h else (.001,) * 3
        for k, b in enumerate(S_):
            q = max(0, (u - h) / (1 - h)); a = k * .7
            b.location = (.6 + math.cos(a) * 1.3 * q, 4.6 - .3 * q, 4.6 + 1.6 * q * math.sin(a) - 1.2 * q * q); b.scale = (.08 * (1 - q) if 0 < q else .001,) * 3
    ANIM.append(fn); camera((.1, .5, 4.5), (.6, 5.2, 4.9), 27)


def rumble():
    bennybath(arms=(.15, .15)); PUSH[0] = .3
    P_ = [o for o in S.objects if o.type == "MESH" and o.location.y > 6.2 and o.parent is None and max(o.dimensions) < 9.5 and o.location.z > 1]
    B_ = [(o, o.location.copy()) for o in P_]
    def fn(t, u):
        for k, (o, b) in enumerate(B_): o.location = b + Vector((math.sin(t * 80 + k), 0, math.sin(t * 67 + k * 2))) * .13 * u * u
    ANIM.append(fn); shake(.16); camera((-.8, -4.6, 4.6), (.6, 5, 5.6), 21)


def burst():
    bennybath(arms=(2.8, 2.8))
    for k in range(230):
        a, o = rng.uniform(0, 6.3), rng.random() ** .5
        c, v = Vector((.6, 5.4, 9)), (math.cos(a) * 8 * o, math.sin(a) * 6 * o - 3.5, rng.uniform(-2, 7)); q = k % 2
        ob = bill(c, (0, 0, 0), 1) if q else coin(c, (0, 0, 0), 1.2); hop(ob, c, v, 1.3, rng.random() * .75, 13)
        def fn(t, u, ob=ob, w=[rng.uniform(-9, 9) for _ in range(3)], ph=rng.random() * .75):
            ob.rotation_euler = [x * t for x in w]; ob.scale = (1.1,) * 3 if t > .5 - ph * .6 else (.001,) * 3
        ANIM.append(fn)
    light((.6, 4, 8), "#ffd23f", 0); shake(.12, False); camera((-.8, -4.6, 4.4), (.6, 5, 5.9), 20)


def rain():
    street(); day()
    for i, (x, y) in enumerate(((-3.5, 8), (0, 10), (3.6, 8.5), (-5.6, 13), (5.8, 14), (-1.9, 15), (2.2, 17), (-4, 20), (4.4, 22))): townie(i, (x, y, 0), PI, arms=(2.8, 2.8))
    for x, y in ((-5.5, 7), (5.6, 6), (0, 6), (-3, 12), (6.5, 11)): cash_pile((x, y, 0), 1.6, 1.0, 45)
    cash_rain(330, (-13, 13), (-1, 36), (.2, 22), 1.25); camera((-2, -5.4, 3.8), (0, 11, 6.6), 20)


def rich(loc, yaw, **kw):
    p = benny(loc, yaw, False, **kw); G = M("#ffd23f", .15)
    cyl((0, 0, 1.0), .72, .4, G, 20, parent=p.head)
    for k in range(6): cyl((.62 * math.cos(k * 1.047), .62 * math.sin(k * 1.047), 1.38), .16, .45, G, 8, .01, parent=p.head)
    for s_ in (-1, 1): on_head(p, (s_ * .31, .66, .07), (.5, .08, .32), M("#15131a", .1), bv=.04)
    on_head(p, (0, .66, .16), (.3, .08, .08), M("#15131a", .1)); return p


def sold(c, s=1, yaw=0):
    e = bpy.data.objects.new("sold", None); e.location, e.rotation_euler = c, (0, 0, yaw); CUR[0].objects.link(e)
    cyl((0, 0, 1.6 * s), .11 * s, 3.2 * s, M("#8a5a34", .7), 8, parent=e); box((0, -.05, 3.6 * s), (3.9 * s, .2, 1.7 * s), M("#e23b32", .5), (0, .08, 0), parent=e)
    text("SOLD!", (0, -.2, 3.6 * s), 1.1 * s, "#ffffff", (PI / 2, .08, 0)).parent = e


def school():
    day(); box((0, 60, -.5), (400, 300, 1), M("#5cb347", .9, kind="noise", scale=.3, color2="#86d05a"), bevel=0)
    for k in range(9): blob((-160 + k * 40, 190, -10), 48, M(("#6cc04a", "#4fae4e")[k % 2], .9), k, .3, .8)
    box((0, 12, -.1), (7, 34, .3), STONE(1), bevel=0); B = M("#c8503c", .8, kind="brick", scale=.6, color2="#e07a5f")
    box((0, 30, 6.5), (34, 9, 13), B); box((0, 28, 9), (11, 8, 18), B)
    for z in (13.2,): box((0, 30, z), (35, 10, .8), M("#fffaf0", .5))
    for s_ in (-1, 1):
        for x in (8, 11.5, 15):
            for z in (3.6, 9.2): box((s_ * x, 25.4, z), (2.5, .3, 3.2), M("#ffffff", .5)); box((s_ * x, 25.25, z), (2, .2, 2.7), M("#5fb4e8", .08), bevel=0)
        box((0, 28, 20), (8.4, 9, .6), M("#3c4a86", .7), (0, s_ * .6, 0)) if s_ > 0 else None
    mesh([(-6.4, 23.4, 18), (6.4, 23.4, 18), (0, 23.4, 23), (-6.4, 33, 18), (6.4, 33, 18), (0, 33, 23)], [(0, 1, 2), (4, 3, 5), (0, 2, 5, 3), (2, 1, 4, 5)], M("#3c4a86", .7))
    box((0, 23.8, 12.6), (9, .4, 2), M("#fffaf0", .5)); text("SCHOOL", (0, 23.5, 12.6), 1.45, "#2f62d0"); box((0, 23.8, 3.4), (4.4, .4, 6.8), M("#8a5a34", .5))
    sold((-2.2, 10, 0), 1.2); rich((2.2, 8.5, 0), PI + .1, arms=(.4, 2.7)); cash_rain(30, (-10, 10), (4, 24), (1, 22)); camera((-1.2, -5, 3.4), (.2, 14, 7.6), 21)


def moon():
    K.DAY = False; world("#05071f", "#1a1f5c", 1, True); light((0, 0, 50), "#fff4dc", 3.2, .02, "SUN", (.75, -.6, 0)); K.DAY = True
    m = M("#c9ccd8", .95, kind="noise", scale=.35, color2="#9fa4b8", bump=.5); blob((0, 12, -21), 24, m, 2, .02)
    for x, y, z, q in ((-5, 8, 2.1, 1.6), (5.6, 13, 2.2, 2.1), (-1.6, 16, 2.6, 1.3)): cyl((x, y, z), q, .4, M("#8b90a6", .95), 24, q * .8)
    blob((-9, 70, 27), 8, M("#2f80d8", .5, kind="noise", scale=1.1, color2="#4fb05a"), 1, .01)
    sold((-1.9, 8.6, 2.6), 1.0); p = rich((1.9, 7.4, 2.6), PI + .1, arms=(.4, 2.7)); cash_rain(20, (-8, 8), (3, 18), (3, 18)); camera((-1, -5, 5.0), (0, 10, 7.6), 21)


def mansion():
    day(); box((0, 60, -.5), (400, 300, 1), M("#5cb347", .9, kind="noise", scale=.3, color2="#86d05a"), bevel=0)
    for k in range(9): blob((-160 + k * 40, 190, -10), 48, M(("#6cc04a", "#4fae4e")[k % 2], .9), k, .3, .8)
    W_ = M("#fffaf0", .5); box((0, 27, 6), (26, 9, 12), W_); box((0, 27, 12.4), (28, 11, .9), M("#ffd23f", .2)); box((0, 12, -.1), (5, 24, .3), M("#e23b46", .8), bevel=0)
    for x in (-9, -5.4, 5.4, 9): cyl((x, 21, 6), .65, 12, W_, 20)
    for x in (-10.8, -7.2, 7.2, 10.8):
        for z in (3.4, 8.8): box((x, 22.4, z), (1.9, .2, 2.8), M("#5fb4e8", .08))
    box((0, 22.3, 3.4), (4, .3, 6.8), M("#b3262e", .4)); d = blob((0, 27, 12.6), 1, M("#e23b34", .45), 1, .01); d.scale = (8, 6, 6)
    for k in range(9): blob((8 * math.cos(k * .7) * .7, 27 - 5 * abs(math.sin(k * .7 + .4)), 14.5 + 2.6 * abs(math.sin(k * 1.9))), 1.0, M("#ffffff", .6), k, 0, .8)
    e = bpy.data.objects.new("mm", None); e.location, e.rotation_euler = (0, 6.5, 0), (0, 0, PI); CUR[0].objects.link(e); g = mushroom(e, (0, 0, 0), 4.2, True)
    cyl((0, 0, 1.14), .3, .05, M("#1c1626", .5), 20, parent=g); cyl((0, 0, 1.34), .2, .42, M("#1c1626", .5), 20, parent=g)
    ANIM.append(lambda t, u: setattr(e, "location", (0, 6.5, .5 * abs(math.sin(t * 6)))))
    for s_ in (-1, 1): coin_pile((s_ * 3.8, 8.5, 0), 1.7, 1.5, 60)
    camera((-1.2, -6, 3.2), (0, 12, 6.8), 21)


def hug():
    room(16, 16, 12, wall="#ffd1a6")
    for x, y, q, h in ((-5, 5, 2.4, 2.6), (5, 5.4, 2.4, 3), (0, 7, 3, 2.2), (-5.6, 1, 1.4, 1), (5.8, 1.4, 1.4, 1.2)): coin_pile((x, y, 0), q, h, 80)
    d = person((-.9, 3.2, 0), -PI / 2 - .35, "#ffffff", "#2b3350", "#f0bd94", "#3a2618", 0, "ok", None, arms=(1.35, 1.35)); tie(d)
    b = benny((.95, 3.0, 0), PI / 2 + .35, False, arms=(1.5, 1.5)); H_ = M("#ff4f7a", .4, .6)
    for k in range(9):
        e = bpy.data.objects.new("hr", None); CUR[0].objects.link(e)
        for s_ in (-1, 1): box((s_ * .11, 0, .08), (.3, .12, .46), H_, (0, s_ * .78, 0), .1, e)
        FALL.append((e, 6, 11, -1.6, None, Vector((rng.uniform(-3, 3), 3, rng.uniform(6, 11))), None))
    camera((-.7, -5.6, 4.4), (0, 3.2, 4.4), 22)


def hug2():
    hug(); camera((1.6, -1.4, 4.7), (-.5, 3.2, 4.5), 25)


def final():
    room(18, 18, 12, wall="#9fb0dc", floor="#9a6a45")
    p = benny((-.6, 3, 0), PI, False, mood="scared", arms=(1.45, .1))
    for x, m in ((-.25, "#c87a3a"), (.25, "#d9dde4")): cyl((x, 0, -2.0), .24, .08, M(m, .25), 20, rot=(PI / 2, 0, 0), parent=p.arms[0])
    e = bpy.data.objects.new("mm", None); e.location, e.rotation_euler = (2.2, 2.6, 0), (0, 0, PI + .1); CUR[0].objects.link(e); mushroom(e, (0, 0, 0), 2.3, True)
    box((3.6, 3.4, .6), (1.2, .5, .9), M("#8a5a34", .5)); cyl((3.6, 3.4, 1.12), .2, .1, M("#5a3a20", .5), 12)
    camera((-.5, -7.6, 4.2), (.75, 3.4, 4.0), 22)


def final2():
    final(); camera((.55, -1.1, 4.4), (.35, 2.4, 3.2), 26)


globals()[SHOT]()
render_still()
