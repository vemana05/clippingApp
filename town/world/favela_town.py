"""The favela story. blender -b --python favela_town.py -- <scene> <out> [--res] [--samples] --day [--anim ...]"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
__file__ = os.path.join(HERE, "shower_town.py")
exec(open(__file__).read().split("\nglobals()[SHOT]()")[0])
exec(open(os.path.join(HERE, "rig.py")).read())
CLIPS = os.path.join(HERE, "../../output/town/favela/clips/")
COURT, HUSS = CLIPS + "court.wav", CLIPS + "huss.wav"


_p = protos
def protos():
    if not hasattr(protos, "v"): protos.v = _p(); protos.t = protos.v[2]
    return protos.v


def ball(c, r=.62, parent=None):
    e = _empty(c, parent)
    attach(blob((0, 0, 0), r, M("#f07a24", .6, kind="noise", scale=30, color2="#d9641a", bump=.25), 0, 0), e)
    for ro in ((0, 0, 0), (PI / 2, 0, 0), (0, PI / 2, 0)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.022, major_segments=40, minor_segments=6, rotation=ro)
        o = bpy.context.object; o.data.materials.append(M("#2a1712", .6)); o.parent = e
        for c_ in list(o.users_collection): c_.objects.unlink(o)
        CUR[0].objects.link(o)
    return e


def hoop(c, yaw=0, h=10.5, s=1.0):
    """The rim sticks out toward local -y."""
    e = _empty(c, None); e.rotation_euler.z = yaw; e.scale = (s,) * 3
    A = lambda o: attach(o, e)
    A(cyl((0, 1.6, h / 2), .22, h, M("#5b6672", .35), 14)); A(cyl((0, .8, h + .4), .14, 1.8, M("#5b6672", .35), 10, rot=(PI / 2, 0, 0)))
    A(box((0, 0, h + 1.3), (6, .2, 4), M("#ffffff", .3)))
    for a, b in (((0, -.12, h + 1), (2.2, .05, 1.6)), ((0, -.14, h + 1), (1.85, .06, 1.28))): A(box(a, b, M("#e23b3b" if b[0] > 2 else "#ffffff", .4), bevel=0))
    bpy.ops.mesh.primitive_torus_add(major_radius=.95, minor_radius=.07, major_segments=32, minor_segments=8, location=(0, -1.1, h))
    o = bpy.context.object; o.data.materials.append(M("#ff5a1f", .3)); o.parent = e
    for c_ in list(o.users_collection): c_.objects.unlink(o)
    CUR[0].objects.link(o)
    for k in range(12):
        a = k * PI / 6
        for d in (-1, 1): A(cyl((math.cos(a) * .77, -1.1 + math.sin(a) * .77, h - .65), .025, 1.36, M("#ffffff", .6), 5, rot=(d * .25 * math.sin(a), -d * .25 * math.cos(a), 0)))
    return e


def joao(loc, yaw=PI, **k):
    p = dancer(loc, yaw, "#18a558", "#2456d6", "#c68a5c", "#24140e", **k)
    box((0, 0, 1.95), (1.1, 1.04, .14), M("#ffd93b", .7), parent=p.hip)
    text("10", (0, .54, 1.05), .85, "#ffd93b", rot=(PI / 2, 0, PI)).parent = p.hip
    r = random.Random(4)                                       # curly hair
    for k_ in range(34):
        a, q = r.uniform(0, 6.3), r.random() ** .5
        b = blob((math.cos(a) * q * .66, math.sin(a) * q * .6 - .05, .72 + .28 * math.sqrt(1 - q * q)), r.uniform(.17, .25), M("#24140e", .8), k_, .1); b.parent = p.head
    return p


def mayor_(loc, yaw=PI, glasses=True, **k):
    p = dancer(loc, yaw, "#6a3f8c", "#33224a", "#f0bd94", "#c9c3d6", **k); tophat(p)
    box((0, .54, 1.0), (.42, .06, 2.3), M("#ffd23f", .5), (0, .72, 0), .02, p.hip)
    p.glasses = _empty((0, 0, 0), p.head)
    if glasses:
        for q in (-1, 1): box((q * .32, .68, .06), (.52, .08, .34), M("#15131a", .15), parent=p.glasses)
        box((0, .68, .14), (.3, .08, .08), M("#15131a", .15), parent=p.glasses)
    return p


def night_court(n=20):
    """The night court from the real clip: floodlight, palms, a crowd all around."""
    K.DAY = False
    world("#0c2a35", "#2f6f73", .55, False)
    box((0, 30, -.25), (120, 120, .5), M("#6d7f80", .7, kind="noise", scale=.35, color2="#9db0ad", bump=.15), bevel=0)
    for x in (-6, 7): box((x, 20, .02), (.25, 60, .04), M("#e8f2ee", .6), bevel=0)
    cyl((-3.5, 34, 11), .22, 22, M("#8b9aa0", .4), 10); attach(blob((-3.5, 33.4, 22), 1.5, M("#f4fff8", .3, 12), 0, 0), None)
    light((-3.5, 30, 21), "#d9fff2", 26000, 2); light((-7, -9, 11), "#fff2dd", 3000, 2); light((8, -4, 8), "#8fe8d8", 1300, 2)
    rr = random.Random(5)
    for k in range(11):
        x, y, h = -26 + k * 5.4, 38 + rr.uniform(-4, 6), rr.uniform(13, 19)
        cyl((x, y, h / 2), .35, h, M("#4a4a38", .9), 8, .22)
        for q in range(9):
            a = q * .7; box((x + math.cos(a) * 2, y + math.sin(a) * 2, h - .5), (4.4, .9, .1), M(("#1f6b4a", "#2c8a55")[q % 2], .8), (0, .5, a), .03)
    for k in range(n):
        x = -11 + 22 * k / (n - 1); y = 13 + 3.2 * (k % 3) + rr.uniform(-.5, .5)
        townie(k, (x, y, 0), PI + rr.uniform(-.25, .25), arms=(2.7, 2.7) if k % 5 == 0 else (rr.uniform(.2, 1.3), rr.uniform(.2, 1.3)))


def says(start, end):
    """Two players nose to nose, like the clip; the left one says the line with the real voice."""
    night_court()
    a = dancer((-1.55, .2, 0), PI + .62, "#17191f", "#d8263c", "#f0bd94", "#2a1a12", sleeve="#f3f3f3"); a.root.rotation_euler.z = PI + .75
    b = dancer((1.65, .2, 0), PI - 1.05, "#101512", "#f3f3f3", "#7a4d30", "#120c0a", 1, "mad", sleeve="#7a4d30")
    box((0, .53, 1.1), (.9, .05, .4), M("#38e04a", .5), parent=b.hip)
    for s_ in (-1, 1): box((s_ * 1.01, 0, 1.0), (.05, .5, 2), M("#38e04a", .5), parent=b.hip)
    mouth(a, COURT, start, end)
    K1 = [(0, dict(ao0=.25, af0=.9, el0=1.0, at0=.2, af1=.1, el1=.4, hpitch=.02, lean=.0)), (.35, dict(af0=1.35, el0=.75, hpitch=-.05, lean=.05)), (.8, dict(af0=.75, el0=1.3, hpitch=.05, lean=0)),
          (1.4, dict(af0=.35, el0=.7, hpitch=.03)), (1.75, dict(af0=1.1, el0=1.5, at0=-.6, hpitch=-.06, pitch=-.06)), (2.4, dict(af0=.5, el0=.8, at0=0, hpitch=.03)),
          (2.95, dict(af0=.6, el0=.9, af1=.6, el1=.9)), (3.3, dict(af0=1.75, el0=.25, ao0=.1, af1=1.5, el1=.6, ao1=-.05, hpitch=-.04, pitch=-.1)), (3.95, dict(af0=1.4, el0=.6, af1=1.2, el1=.9, pitch=-.05))]
    keys(a, [(t - start, d) for t, d in K1 if t >= start - .4])
    keys(b, [(0, dict(hroll=.05, pitch=-.03, el0=.3, el1=.3)), (1.2, dict(hroll=-.06, hpitch=.04)), (2.4, dict(hroll=.05, pitch=-.08)), (3.4, dict(hroll=0, hpitch=-.08, pitch=.04))])
    camera((-.35, -9.6, 5.0), (.0, 1, 5.0), 26); PUSH[0] = .08


def line(): says(0.0, 3.98)


def driveway():
    day()
    box((0, 40, -.3), (160, 160, .5), M("#5fc24d", .9, kind="noise", scale=1.2, color2="#7bd95f", bump=.4), bevel=0)
    box((0, 0, -.1), (15, 34, .3), M("#d9d4cb", .8, kind="noise", scale=.8, color2="#c4beb4", bump=.2), bevel=0)
    for y in (-6, 0, 6): box((0, y, .06), (15, .12, .03), M("#a8a298", .9), bevel=0)
    W, T = M("#ffe9b8", .8), M("#ffffff", .5)                   # the house with its garage
    box((0, 16, 6), (17, 10, 12), W); box((15, 18, 5), (14, 12, 10), M("#ffd98a", .8))
    for z, w in ((12.2, 19), (13.6, 15), (15, 11), (16.4, 7), (17.6, 3)): box((0, 16, z), (w, 12, 1.5), M("#d2524a", .7), bevel=.15)
    for z, w in ((10.4, 15.5), (11.8, 12), (13.1, 8)): box((15, 18, z), (w, 13.5, 1.4), M("#d2524a", .7), bevel=.15)
    box((0, 10.9, 4), (11.4, .3, 8), T)
    for k in range(4):
        box((0, 10.7, 1.1 + 1.95 * k), (10.6, .25, 1.8), M("#f4f7fb", .4), bevel=.06)
        for q in range(4): box((-3.9 + 2.6 * q, 10.55, 1.1 + 1.95 * k), (2.1, .1, 1.2), M("#5fb4e8" if k == 3 else "#dfe6ee", .2), bevel=.04)
    for x in (12, 18): box((x, 11.9, 5.4), (3.4, .3, 3.8), T); box((x, 11.75, 5.4), (2.8, .2, 3.2), M("#5fb4e8", .1), bevel=0)
    hoop((0, 8.6, 0), 0, 10.4)
    t1, t2 = protos()[2]
    inst(t1, (-12.5, 9, 0), 0, 1.0); inst(t2, (-20, 24, 0), 1, 1.4); inst(t2, (10.5, 3, 0), 2, .55)
    for k in range(9): box((-13 - k * .0, -14 + k * 2.6, 1.2), (.25, 1.9, 2.4), T, bevel=.1)
    for k in range(12): blob((-8.6 + (k % 2) * .8, -4 + k * 1.1, .35), .4, M(("#ff5c8a", "#ffd34d", "#ffffff")[k % 3], .7), k)
    box((9.9, -1.5, 1.9), (.3, .3, 3.8), M("#8a5a34", .7)); box((9.9, -1.5, 4), (1.3, 1.9, 1.2), M("#e23b3b", .4), bevel=.2)


def huss():
    """João alone in the driveway: the real dance, locked to the real song."""
    driveway(); p = joao((0, 0, .05)); ball((-3.4, 1.8, .7)).rotation_euler = (.4, .5, 0)
    dance(p, float(os.environ.get("AT", 2.25)))
    camera((-.6, -10.6, 3.9), (0, 0, 4.3), 24); PUSH[0] = .16


def huss2():
    driveway(); p = joao((0, 0, .05)); ball((-3.4, 1.8, .7))
    dance(p, float(os.environ.get("AT", 5.3))); camera((-3.6, -8.6, 2.0), (.1, 0, 4.0), 24); PUSH[0] = .1


def joao_wait():
    """In the driveway with his ball, looking off toward the party."""
    driveway(); p = joao((0, 0, .05)); b = ball((0, 0, 0))
    keys(p, [(0, dict(af0=.7, el0=.5, ao0=.15, hyaw=.55, hpitch=.05)), (.5, dict(hyaw=.55)), (.75, dict(hyaw=0, hpitch=-.05)), (1.2, dict(pitch=-.05))])
    ANIM.append(lambda t, u: setattr(b, "location", (1.45 * -1, -1.35, .75 + 1.75 * abs(math.cos(t * 7.5)))))
    camera((.8, -9.6, 3.2), (-.2, 0, 4.2), 24)


def across():
    """The other side of the street, for shots that look back from the house."""
    hs = protos()[0]
    box((0, -27, -.05), (160, 12, .3), M("#6b7080", .9), bevel=0)
    for k in range(12): box((-55 + k * 10, -27, .13), (4, .4, .03), M("#ffe27a", .6), bevel=0)
    for k in range(5): inst(hs[k], (-34 + k * 17, -40, 0), 0)
    for k in range(4): inst(protos.t[k % 2], (-26 + k * 17, -35, 0), k, 1)


def shoot(p, b, at, to, t0=.12, T=.55, h=3.2):
    """Knees bend, the ball leaves the hands at t0 and arcs to the rim."""
    keys(p, [(0, dict(af0=2.2, af1=2.2, el0=1.3, el1=1.3, ao0=-.05, ao1=-.05, z=-.35, lf0=.5, lf1=.5, kn0=.95, kn1=.95)), (t0, dict(af0=2.75, af1=2.6, el0=.15, el1=.5, z=.55, lf0=0, lf1=0, kn0=.1, kn1=.1, hpitch=.1)),
             (t0 + .3, dict(z=.4, af0=2.6)), (t0 + .5, dict(z=0, af0=2.45))])
    A, B = Vector(at), Vector(to)
    def fn(t, u):
        q = (t - t0) / T
        if q < 0: b.location = A + Vector((0, 0, -.9 + .9 * t / t0))
        elif q < 1: b.location = A.lerp(B, q) + Vector((0, 0, h * 4 * q * (1 - q)))
        else: b.location = B - Vector((0, 0, min(9, 9 * (t - t0 - T) + 14 * (t - t0 - T) ** 2)))
        b.rotation_euler.x = -t * 9
    ANIM.append(fn)


def shotta(cam=((2.6, 7.6, 11.2), (0, .4, 5.6), 22)):
    """SHOTTA! Seen from behind the rim, the ball flies at us; he shouts it with the real voice."""
    driveway(); across(); p = joao((0, 0, .05), 0)
    shoot(p, ball((0, 1, 7)), (0, 1.1, 7.4), (0, 7.5, 10.4), .16, .5); mouth(p, COURT, 3.0, 3.75)
    camera(*cam); PUSH[0] = .1


def shotta2(): shotta(((-3.2, 6.2, 2.4), (.1, .2, 6.0), 21))


def corn(x, y, h, m, k):
    cyl((x, y, h / 2), .16, h, m[0], 6)
    for q in range(5):
        a = k + q * 2.4; box((x + math.cos(a) * .75, y + math.sin(a) * .75, 1.4 + q * h * .16), (1.8, .34, .06), m[q % 2], (0, -.55, a), 0)
    if k % 2: attach(blob((x + .3, y - .3, h * .6), .3, m[2], k, .05, 2.0), None)


def field(rows=9, y0=9):
    m = (M("#4fae3a", .7), M("#78cf4c", .7), M("#ffd23f", .5))
    ps = []
    for v in range(4):
        with proto() as c: corn(0, 0, 7 + v * .5, m, v)
        ps.append(c)
    for y in range(rows):
        for x in range(26): inst(ps[(x * 3 + y) % 4], (-32 + x * 2.6 + (y % 2) * 1.2, y0 + y * 3.2, 0), x + y, rng.uniform(.9, 1.1))


def nebraska():
    day(); box((0, 40, -.25), (240, 240, .5), M("#8a6a3e", .9, kind="noise", scale=1, color2="#a07c48", bump=.4), bevel=0); field()
    for s in (-1, 1): box((s * 3.6, 2, 2.4), (.5, .5, 9), M("#8a5a34", .7))
    box((0, 1.8, 9.0), (10.4, .4, 4.6), M("#1f7a45", .5), bevel=.15); box((0, 1.6, 9.0), (9.9, .1, 4.1), M("#ffffff", .5)); box((0, 1.54, 9.0), (9.6, .1, 3.8), M("#1f7a45", .5))
    text("WELCOME TO", (0, 1.42, 10.15), .8, "#ffffff"); text("NEBRASKA", (0, 1.42, 8.9), 1.42, "#ffe04a"); text("(it's just corn)", (0, 1.42, 7.65), .62, "#ffffff")
    a, b = dancer((-2.2, -.6, 0), PI + .25, "#e8b23a", "#4a3a6a", "#f0bd94", "#a8562a"), dancer((2.2, -.6, 0), PI - .25, "#3f8fd6", "#2a2f4c", "#8a5a3c", "#1c1416", 2)
    for p, s in ((a, 0), (b, 1)): keys(p, [(0, dict(ao0=.3, ao1=.3, el0=.5, el1=.5)), (.7, dict(ao0=1.0, ao1=1.0, af0=.5, af1=.5, el0=1.4, el1=1.4, hroll=.14 - .28 * s)), (1.1, dict(z=-.05))])
    camera((-1.0, -14.5, 4.0), (0, 1, 6.0), 23)


def opening():
    """Everybody in town, one behind the other, about to say it."""
    day(); street()
    for k, (x, y) in enumerate(((0, 0), (-3, 3.2), (3, 3.4), (-5.4, 7), (0, 6.6), (5.4, 7.2), (-2.6, 10.5), (2.8, 10.8), (6.6, 12), (-6.6, 12))):
        sh, pa, sk, ha, st = CROWD[(k + 1) % 6]; p = mayor_((x, y, 0)) if k == 0 else dancer((x, y, 0), PI + rng.uniform(-.12, .12), sh, pa, sk, ha, st)
        d = .04 * k; keys(p, [(d, dict(ao0=.2, ao1=.2, el0=.3, el1=.3)), (.35 + d, dict(af0=1.2, el0=1.7, ao0=.3, pitch=-.05)), (.7 + d, dict(af0=1.5, el0=.9, hroll=.08)), (1.2 + d, dict(af0=1.1, el0=1.8, hroll=-.08))])
        ball((x + 1.25, y - 1.3, .62)) if k < 3 else None
    camera((-.9, -7.8, 4.4), (0, 3, 4.6), 22); PUSH[0] = .2


def party():
    """Everyone else is out partying."""
    K.DAY = False; world("#1a0f4e", "#c04fd0", .7, True); STONE_ = K.DAY
    box((0, 30, -.25), (120, 120, .5), M("#2a2350", .3, kind="noise", scale=.5, color2="#3b2f73", bump=.1), bevel=0)
    for k in range(48): box((-10.5 + 3 * (k % 8), 1 + 3 * (k // 8), .03), (2.8, 2.8, .1), M(("#ff3fa4", "#ffd23f", "#33d6ff", "#7a5cff")[(k + k // 8) % 4], .4, 1.3))
    for k in range(6): inst(protos()[0][k], (-26 + k * 11, 34, 0), PI)
    attach(blob((0, 9, 13), 1.6, M("#f2f7ff", .08), 0, 0), None); cyl((0, 9, 17), .05, 6, M("#ffffff"), 6)
    for c, x in (("#ff3fa4", -7), ("#33d6ff", 7), ("#ffd23f", 0)): light((x, 2, 11), c, 5200, 1)
    light((0, -8, 8), "#ffe9ff", 2200, 2)
    for k in range(13):
        x, y = -7.6 + 3.8 * (k % 5) + 1.9 * (k // 5 % 2), 1.5 + 3.6 * (k // 5); sh, pa, sk, ha, st = CROWD[k % 6]
        p = mayor_((x, y, .1)) if k == 2 else dancer((x, y, .1), PI, sh, pa, sk, ha, st); dance(p, 9.6 + .02 * k, .5)
    camera((0, -9, 6.2), (0, 4, 4.8), 21); PUSH[0] = .15


exec(open(os.path.join(HERE, "favela_more.py")).read())
globals()[SHOT]()
render_still()
