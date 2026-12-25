# The rest of the favela story's places (loaded by favela_town.py).
VOICE, TS = os.environ.get("VOICE_WAV", os.path.join(HERE, "../../output/town/favela/full/voice.wav")), float(os.environ.get("TS", 0))
def _lines():
    import json
    try: return json.load(open(os.path.join(os.path.dirname(VOICE), "timing.json")))["lines"]
    except OSError: return []


def quotes():
    """When somebody in the story speaks: the words between quote marks, as [from, to] in seconds of the voice track."""
    out = []
    for l in _lines():
        on = None
        for a, b, w in l["words"]:
            if w.startswith('"'): on = a
            if on is not None and w.endswith('"'): out.append((on - .04, b + .06)); on = None
        if on is not None: out.append((on - .04, l["t1"] + .06))
    return out


QUOTES = quotes()
def spoken(t): return any(a <= TS + t <= b for a, b in QUOTES)


def talk(p, who="all"):
    """The narrator talks all the time ("all"); anybody else only on their own quoted words ("quote"), with a resting mouth in between."""
    if who == "all": return mouth(p, VOICE, TS)
    rest = [o for o in p.head.children if abs(o.location.y - .61) < .03 and o.location.z < -.2]
    for o in rest: o.location.y = .9                                # mouth() takes the drawn mouth off: keep it
    g = mouth(p, VOICE, TS); size = [o.scale.copy() for o in rest]
    for o in rest: o.location.y = .61
    def fn(t, u):
        s = spoken(t)
        if not s: g.scale = (.001,) * 3
        for o, z in zip(rest, size): o.scale = (.001,) * 3 if s else z
    ANIM.append(fn); return g


def real(p, a, b): return mouth(p, COURT, a, b)


def T(i, loc, yaw=PI, **k):
    sh, pa, sk, ha, st = CROWD[i % 6]; return dancer(loc, yaw, sh, pa, sk, ha, st, **k)


def teacher(loc, yaw=PI, **k):
    p = dancer(loc, yaw, "#b05ac8", "#3a3f6e", "#f0bd94", "#8f86a8", 1, **k)
    for s in (-1, 1):
        box((s * .3, .66, .06), (.46, .05, .42), M("#222038", .3), parent=p.head); box((s * .3, .67, .06), (.34, .05, .3), M("#dff4ff", .1), parent=p.head)
        cyl((s * .28, .7, .05), .1, .03, M("#1a1218", .3), 16, rot=(-PI / 2, 0, 0), parent=p.head)
    return p


def babe(loc, yaw=PI, scale=.62, **k):
    p = dancer(loc, yaw, "#9fdcff", "#ffffff", "#f6c79f", "#e0b860", scale=scale, **k); p.head.scale = (1.35,) * 3; p.head.location.z += .2
    attach(blob((0, -.05, .8), .3, M("#e0b860", .8), 3, .2), p.head); return p


def idle(p, k=0, lift=0):
    """Small talking gestures."""
    r = random.Random(k + 5); ks = [(0, dict(ao0=.2, ao1=.2, el0=.4, el1=.4))]
    for j in range(1, 9): ks.append((j * .42 + r.uniform(-.08, .08), dict(af0=lift + r.uniform(0, 1.1), el0=r.uniform(.5, 1.5), af1=lift + r.uniform(0, .9), el1=r.uniform(.4, 1.4), hroll=r.uniform(-.09, .09), hyaw=r.uniform(-.15, .15), lean=r.uniform(-.04, .04))))
    keys(p, ks)


def panic(p, k=0):
    keys(p, [(j * .16, dict(af0=2.7 + .3 * (-1) ** (j + k), af1=2.7 - .3 * (-1) ** (j + k), el0=.4, el1=.4, ao0=.3, ao1=.3, z=.18 * (j % 2), hroll=.08 * (-1) ** j)) for j in range(20)])


def run(p, k, v, d):
    x0 = p.root.location.copy()
    def fn(t, u):
        w = math.sin(t * 13 + k); p.root.location = x0 + Vector(d) * v * t
        pose(p, dict(af0=2.7 + .3 * w, af1=2.7 - .3 * w, el0=.4, el1=.4, ao0=.3, ao1=.3, lf0=w * .8, lf1=-w * .8, kn0=max(0, -w) * .9, kn1=max(0, w) * .9, pitch=-.12, z=abs(w) * .15))
    ANIM.append(fn)


def fly(o, A, B, h, t0, Tm, spin=9):
    A, B = Vector(A), Vector(B)
    def fn(t, u):
        q = min(1, max(0, (t - t0) / Tm)); o.location = A.lerp(B, q) + Vector((0, 0, h * 4 * q * (1 - q))); o.rotation_euler = (-spin * q * Tm, 0, spin * .4 * q * Tm)
    ANIM.append(fn)


def quake(a=.12, t0=0, t1=99):
    CAMSHAKE.append(lambda t, u: setattr(S.camera, "location", S.camera.location + Vector((math.sin(t * 61) * a, 0, math.cos(t * 73) * a))) if t0 <= t <= t1 else None)


def grow(o, t0=0, d=.18, s=1.0):
    ANIM.append(lambda t, u: setattr(o, "scale", (max(.001, s * min(1, (t - t0) / d) * (1 + .18 * math.sin(min(1, max(0, (t - t0) / d)) * PI))),) * 3))


def aura(p, col="#ffd23f", n=26, fade=None):
    """Flames of aura around somebody; fade = second when they go out."""
    x, y, z = p.root.location; s = p.root.scale.x
    for k in range(n):
        a = k * 6.28 / n; o = cyl((0, 0, 0), .3 * s, 1.7 * s, M(col, .4, 2.2), 6, .02); q = 1.9 * s
        def fn(t, u, o=o, a=a, k=k):
            f = 1 if fade is None else max(.001, 1 - (t - fade) / .5 if t > fade else 1); v = (t * 1.5 + k * .37) % 1
            o.location = (x + math.cos(a) * q, y + .8 + math.sin(a) * q * .5, z + .4 + v * 5.2 * s); o.scale = (max(.001, (1 - v) * f),) * 2 + (max(.001, (1.2 - v * .6) * f),)
        ANIM.append(fn)


def redsky(sun=3.4):
    K.DAY = True; world("#b3142a", "#ff9a5c", .62, False); light((0, 0, 50), "#fff0e2", sun, .02, "SUN", (.85, -.5, 0)); light((0, 0, 50), "#cfe0ff", 1.1, .2, "SUN", (1.1, .7, 0)).data.use_shadow = False
    c = M("#5a1020", 1, .1)
    for k in range(6):
        x, z = -170 + k * 70, 100 + 22 * (k % 3)
        for j in range(5): blob((x + (j - 2) * 12, 330 + 3 * j, z + 5 * (j % 2)), 13 + 4 * (j == 2), c, j + k, .1, .7)


def monster(loc, yaw=PI, scale=6.0, talkto=None):
    """Big purple block monster with horns, teeth and three eyes."""
    p = dancer(loc, yaw, "#6d32c9", "#3b1a78", "#8d4fe8", scale=scale)
    for o in list(p.head.children): bpy.data.objects.remove(o)
    F = M("#8d4fe8", .75, kind="noise", scale=6, color2="#6d32c9", bump=.5); p.head.scale = (1.25,) * 3; p.head.location.z += .12
    box((0, 0, .05), (1.6, 1.25, 1.5), F, bevel=.2, parent=p.head)
    for s in (-1, 1):
        for q in range(4): cyl((s * (.62 + q * .13), 0, .85 + q * .2), .22 - q * .05, .28, M("#ffe9b0", .4), 14, .19 - q * .05, (0, s * (.5 - q * .12), 0), parent=p.head)
    p.eyes = []
    for x, z, r in ((-.45, .28, .22), (.45, .28, .22), (0, .52, .19)):
        e = _empty((x, .63, z), p.head); p.eyes.append(e)
        attach(cyl((0, 0, 0), r, .06, M("#fff36a", .3, 1.0), 24, rot=(-PI / 2, 0, 0)), e); attach(cyl((0, .04, -.02), r * .42, .06, M("#1a0a12", .2), 18, rot=(-PI / 2, 0, 0)), e)
    p.brow = [box((s * .42, .68, .56), (.55, .1, .12), M("#3b1a78", .6), (0, -s * .4, 0), .03, p.head) for s in (-1, 1)]
    p.jaw = _empty((0, .66, -.28), p.head)
    attach(box((0, 0, 0), (1.05, .06, .62), M("#3a0612", .5), bevel=.02), p.jaw)
    for k in range(6):
        for s in (-1, 1): attach(cyl((-.42 + k * .168, .04, s * .22), .085, .2, M("#ffffff", .3), 4, .005, (0 if s < 0 else PI, 0, PI / 4)), p.jaw)
    for k in range(4): box((0, .5, 1.6 - k * .42), (1.2 - k * .12, .06, .3), M("#c9a2ff", .7), bevel=.03, parent=p.hip)
    for i in (0, 1):
        for q in (-1, 0, 1): cyl((q * .3, .3, -1.2), .1, .3, M("#ffe9b0", .4), 8, .01, (PI, 0, 0), parent=p.J[f"e{i}"])
    p.open = .25
    ANIM.append(lambda t, u: setattr(p.jaw, "scale", (1, 1, p.open(t) if callable(p.open) else p.open)))
    return p


def mtalk(p):
    """The monster's mouth follows the narrator."""
    g = mouth(p, VOICE, TS); g.location = (0, -9, 0)                # hidden; only its size is used
    p.open = lambda t: .12 + 1.0 * max(0, g.scale.z - .13) * spoken(t)


ALIEN = [dict(lean=.10, x=-.15, hroll=-.16, ao0=.55, el0=1.6, af0=-.1, ao1=.75, af1=.3, el1=2.0, kn0=.1, lf0=.05, lf1=.35, kn1=.55), dict(lean=-.10, x=.2, hroll=.14, ao0=1.15, el0=.5, af0=.3, ao1=.35, af1=.2, el1=1.3, lf0=.35, kn0=.55, lf1=.05, kn1=.1),
         dict(lean=-.12, x=.25, hroll=.2, ao0=1.35, el0=.9, af0=.7, ao1=.3, el1=.7, af1=.1, lf0=.3, kn0=.5), dict(lean=.0, x=0, hroll=.0, ao0=.8, af0=.4, el0=2.1, ao1=.6, af1=-.1, el1=1.6, z=-.22, lf0=.5, kn0=.9, lf1=.5, kn1=.9)]
def alien_dance(p, beat=.375):
    """The giant's dance from the second video: hip sway, one hand on the hip, the other thrown out, then the other side."""
    flip = lambda d: {(k[:-1] + "10"[int(k[-1])] if k[-1] in "01" else k): (-v if k in ("lean", "x", "hroll", "hyaw", "yaw") else v) for k, v in d.items()}
    full = lambda d: {**dict.fromkeys("lean x hroll z af0 af1 lf0 lf1 kn0 kn1".split(), 0), **d}
    seq = [full(d) for d in ALIEN + [flip(d) for d in ALIEN]]; keys(p, [(k * beat, seq[k % 8]) for k in range(24)])


def lot():
    """The Walmart and its parking lot."""
    box((0, 40, -.25), (300, 300, .5), M("#59606e", .85, kind="noise", scale=.6, color2="#6b7382", bump=.15), bevel=0)
    box((0, 24, 6), (46, 18, 12), M("#c9d3de", .7)); box((0, 14.8, 6.6), (22, 1.6, 13.2), M("#1f5fd0", .5)); box((0, 14.6, 2.6), (9, 1.6, 5.2), M("#8fd0f0", .1))
    for x in (-3, 0, 3): box((x, 13.7, 2.6), (.25, .2, 5.2), M("#ffffff", .4))
    text("WALMART", (0, 13.85, 9.6), 3.5, "#ffffff", emit=.6)
    for k in range(9): box((-20 + k * 5, 2, .02), (.25, 7, .05), M("#f4f4f4", .8), bevel=0)
    for k, c in ((0, "#e23b3b"), (2, "#ffd23f"), (6, "#33b6ff"), (7, "#ffffff")): car((-17.5 + k * 5, 2.4, 0), c)


def car(c, col, yaw=0):
    e = _empty(c, None); e.rotation_euler.z = yaw
    for o in (box((0, 0, 1.1), (3.4, 6.4, 1.3), M(col, .3), bevel=.3), box((0, .3, 2.2), (2.8, 3.2, 1.3), M("#3b4a66", .1), bevel=.3), box((0, .3, 2.9), (2.6, 2.8, .2), M(col, .3))): attach(o, e)
    for x in (-1.6, 1.6):
        for y in (-2, 2): attach(cyl((x, y, .6), .6, .5, M("#17171c", .6), 18, rot=(0, PI / 2, 0)), e)
    return e


# ---------- the rule
def court():
    day(); box((0, 40, -.3), (200, 200, .5), M("#5fc24d", .9, kind="noise", scale=1.2, color2="#7bd95f", bump=.4), bevel=0)
    box((0, 8, -.05), (30, 40, .3), M("#e0703c", .7, kind="noise", scale=1, color2="#d2622f", bump=.1), bevel=0); box((0, 16, .12), (10, 16, .04), M("#2f6fd0", .7), bevel=0)
    for k in range(40):
        a = PI * k / 39 + PI; box((math.cos(a) * 12, 22 + math.sin(a) * 19, .12), (.25, 1.7, .04), M("#ffffff", .7), (0, 0, a), bevel=0)
    hoop((0, 23, 0), 0, 10.4)
    for k in range(7): inst(protos()[0][k % 6], (-48 + k * 16, 50, 0), PI)
    for k in range(6): inst(protos.t[k % 2], (-34 + k * 13.6, 36, 0), k, 1)


def rule():
    court(); a, b = T(4, (-1.9, 0, .1), PI + .9), T(0, (1.9, 0, .1), PI - .9)
    keys(a, [(0, dict(af0=.3, el0=.4)), (.3, dict(ao0=.1, af0=1.55, el0=.1, pitch=-.08)), (.6, dict(af0=1.35, el0=.4)), (.8, dict(af0=1.6, el0=.1)), (1.2, dict(af0=1.3, el0=.3))])
    keys(b, [(0, {}), (.4, dict(af0=.4, el0=.4, hpitch=.1, pitch=.1)), (.8, dict(ao0=.7, ao1=.7, el0=1.2, el1=1.2, pitch=0))])
    camera((-.4, -9, 4.4), (0, 0, 4.2), 23)


def three():
    court(); p = T(0, (0, 0, .1), 0); shoot(p, ball((0, 1, 7)), (0, 1.1, 7.4), (0, 21.9, 10.6), .25, .75, 5)
    camera((2.6, -9.2, 4.6), (-.2, 6, 6.6), 22)


def noaura():
    court(); p = T(0, (0, 0, .1)); aura(p, fade=.7)
    keys(p, [(0, dict(ao0=.9, ao1=.9, el0=1.7, el1=1.7, hpitch=.1)), (.6, dict(ao0=.9, ao1=.9, el0=1.7, el1=1.7, hpitch=.1)), (1.1, dict(ao0=.05, ao1=.05, el0=.1, el1=.1, hpitch=-.4, pitch=-.2, z=-.1))])
    x = text("AURA: GONE", (0, -.2, 7.6), .72, "#ff4b4b", emit=.6); grow(x, .85); camera((-.6, -9.6, 4.6), (0, 0, 4.7), 23)


def schoolroom(msg=("GRAMMAR:", "TEACHER = MID")):
    room(wall="#a8e0c8"); box((0, 9.6, 6.6), (12.5, .3, 6), M("#8a5a34", .6)); box((0, 9.42, 6.6), (11.9, .2, 5.4), M("#22624a", .8), bevel=0)
    text(msg[0], (0, 9.25, 8.1), .8, "#ffffff"); text(msg[1], (0, 9.25, 6.6), 1.15, "#fff2a0")


def mid():
    schoolroom(); t = teacher((1.7, 5, 0), PI - .1, mood="mad"); keys(t, [(0, dict(el0=.4)), (.4, dict(ao0=.6, ao1=.6, el0=1.9, el1=1.9, hroll=.12)), (.9, dict(hroll=-.1, z=-.05))])
    for k, x in enumerate((-4.6, -1.2, 5.2)):
        box((x, -.6, 2.3), (3, 1.7, .25), M("#e8a85a", .5)); q = T(k + 1, (x, -2.2, 0), 0, scale=.8); keys(q, [(0, dict(af0=1.2 + k * .3)), (.4, dict(af0=1.7 if k == 1 else 2.6, el0=.1, z=.1)), (.9, dict(af0=1.5))])
    camera((-.8, -9.4, 5.6), (.3, 5, 5), 24)


def teachersay():
    schoolroom(); t = teacher((0, 3, 0), PI, mood="mad"); real(t, 0, 1.08); aura(t, "#ff8a2a")
    keys(t, [(0, dict(af0=1.0, el0=1.6, ao0=.2)), (.35, dict(af0=1.5, el0=.6, pitch=-.12)), (.7, dict(af0=1.1, el0=1.4, pitch=0)), (1.0, dict(af0=1.5, el0=.7))]); camera((-.5, -4.8, 4.2), (0, 3, 4.6), 24); PUSH[0] = .3


def airball():
    court(); t = teacher((-1.2, 0, .1), 0); b = ball((0, 1, 7)); keys(t, [(0, dict(af0=2.3, af1=2.3, el0=1.2, el1=1.2, z=-.3, lf0=.5, lf1=.5, kn0=.9, kn1=.9)), (.2, dict(af0=2.7, af1=2.7, el0=.2, el1=.2, z=.4, lf0=0, lf1=0, kn0=.1, kn1=.1)), (.6, dict(z=0)), (1.3, dict(af0=2.9, af1=2.9, el0=1.9, el1=1.9, hpitch=-.3))])
    fly(b, (-1.2, 1, 7.2), (11, 30, 14), 7, .15, 1.0); x = text("-9,000 AURA", (0, 6, 12.2), 1.75, "#ff3b3b", emit=.7); grow(x, .95); camera((1.8, -9.6, 4.4), (.2, 6, 7.0), 21)


# ---------- dentist
def dental():
    room(16, 18, 12, wall="#bfeee6", floor="#dfe8ee")
    box((-4.6, 8.4, 6.5), (4, .2, 5), M("#ffffff", .4)); t = M("#ffffff", .3)
    for x in (-5.2, -4.0): attach(blob((x, 8.2, 7), .75, t, 1, .05), None); blob((x, 8.2, 5.7), .35, t, 1, .05, 1.8)
    blob((-4.6, 8.2, 7.1), .75, t, 1, .05); box((1.6, 2.6, 1.6), (3, 3.4, 1), M("#33b6c9", .4), bevel=.3); box((1.6, 4.6, 4.2), (3, .9, 5), M("#33b6c9", .4), (-.25, 0, 0), .3); cyl((1.6, 2.8, .6), .5, 1.2, CHROME(), 16)
    cyl((4.9, 5, 5), .13, 10, CHROME(), 10); cyl((3.4, 4, 9.6), 1.1, .5, M("#ffffff", .3), 24); cyl((3.4, 4, 9.3), .9, .1, M("#fff7d0", .3, 4), 24)


def dentist():
    dental(); j = joao((1.6, 3.4, .9), PI, mood="scared"); keys(j, [(0, dict(lf0=1.45, lf1=1.45, kn0=1.3, kn1=1.3, z=-.4)), (3, dict(lf0=1.45, lf1=1.45, kn0=1.3, kn1=1.3, z=-.4, hyaw=.3))])
    d = dancer((-2.1, 1.6, 0), PI - .35, "#ffffff", "#7fc6d6", "#8a5a3c", "#1c1416"); talk(d); idle(d, 3); cyl((0, .1, .74), .5, .08, M("#dfe8f0", .15), 24, rot=(-1.1, 0, 0), parent=d.head)
    camera((-.9, -9.0, 5.0), (-.3, 2, 4.5), 20)


def seven():
    dental(); j = joao((1.6, 1.0, 0), PI + .1); talk(j); keys(j, [(0, dict(ao0=.1, af0=.6, el0=1.6, hroll=0)), (.35, dict(af0=1.5, el0=1.2, at0=.5, hroll=.18, hyaw=.12)), (.8, dict(af0=1.3, el0=1.5, hroll=.2))])
    x = text("6 7", (.6, 3.2, 8.3), 1.9, "#ffd23f", emit=.5); grow(x, .35); camera((.2, -7.8, 4.9), (.7, 1, 5.6), 21); PUSH[0] = .3


def evac():
    day(); box((0, 40, -.25), (200, 200, .5), STONE(.6), bevel=0); box((0, 22, 7), (26, 12, 14), M("#bfeee6", .7)); box((0, 15.8, 3), (6, .5, 6), M("#24406a", .2)); box((0, 15.7, 9.6), (14, .4, 2.8), M("#ffffff", .4)); text("DENTIST", (0, 15.4, 9.6), 2.1, "#1f7aa8")
    for x in (-8.5, 8.5): box((x, 15.9, 6), (4, .3, 4.4), M("#5fb4e8", .1))
    al = cyl((0, 15.6, 12.4), .7, 1, M("#ff2a2a", .3, 5), 16)
    for k in range(9):
        x = -5.2 + (k % 4) * 3.4 + rng.uniform(-.4, .4); p = T(k, (x * .7, 14 - 1.9 * k, 0), PI + rng.uniform(-.1, .1), mood="scared"); run(p, k, 6.5, (x * .07, -1, 0))
    camera((-1.6, -13, 4.6), (0, 6, 5.4), 23); quake(.05)


# ---------- baby
def ward():
    room(18, 18, 12, wall="#ffd6e4", floor="#e8ddf0"); box((0, 8.6, 7), (9, .2, 4.4), M("#9fdcff", .2, .5)); text("BABIES", (0, 8.3, 10), 1.1, "#ff5c8a")
    for x in (-5.6, 0, 5.6):
        box((x, 4.4, 2.4), (3.6, 2.4, .3), M("#ffffff", .3), bevel=.1); box((x, 3.25, 3.2), (3.6, .12, 1.4), M("#cfeaf5", .05)); box((x, 5.6, 3.2), (3.6, .12, 1.6), M("#ffffff", .3)); cyl((x, 4.4, 1.2), .2, 2.4, CHROME(), 10)


def mom(loc, yaw=PI, **k):
    """The baby's mom, with a big round belly."""
    p = dancer(loc, yaw, "#ff9ec4", "#6a5acd", "#f0bd94", "#a8562a", 1, **k)
    b = blob((0, .5, .62), 1, M("#ff9ec4", .85, kind="noise", scale=14, color2="#ff9ec4", bump=.18), 0, 0); b.scale = (.98, .95, .82); b.parent = p.hip; p.belly = b
    return p


HUG = dict(ao0=.12, af0=.75, el0=1.0, at0=.75, ao1=.12, af1=.75, el1=1.0, at1=.75)
def born():
    ward(); m = mom((3.0, 3.4, 0), PI - .3, mood="scared"); keys(m, [(0, HUG), (.4, dict(HUG, hroll=.12, hyaw=.4)), (1, dict(HUG, hroll=-.05, hyaw=.45)), (2, dict(HUG, hroll=.1))]); b = babe((0, 4.4, 2.5)); talk(b, "quote"); keys(b, [(0, dict(z=-1.6, ao0=2.4, ao1=2.4)), (.3, dict(z=.5)), (.5, dict(z=0, ao0=1.9, ao1=1.9)), (.9, dict(ao0=2.4, ao1=1.8, hroll=.1)), (1.3, dict(ao0=1.8, ao1=2.4, hroll=-.1)), (1.9, dict(ao0=2.3, ao1=2.3))])
    n = dancer((-4.0, 2.2, 0), PI - .5, "#ffffff", "#7fc6d6", "#c98f66", "#4a2417", 1, "scared"); panic(n); camera((.2, -7.6, 5.4), (1.0, 4, 4.8), 21)


def babysay():
    ward(); b = babe((0, 4.4, 2.5), mood="mad"); real(b, 0, 1.08); b_ = b
    for s in (-1, 1): box((s * .32, .68, .06), (.52, .08, .32), M("#15131a", .15), parent=b.head)
    box((0, .68, .14), (.3, .08, .08), M("#15131a", .15), parent=b.head); aura(b, "#ffd23f")
    keys(b, [(0, dict(af0=1.0, el0=1.5)), (.35, dict(af0=1.5, el0=.3, pitch=-.1)), (.7, dict(af0=1.1, el0=1.4)), (1.0, dict(af0=1.5, el0=.4))]); camera((-.3, -1.6, 5.2), (0, 4.4, 5.3), 25); PUSH[0] = .3


def net():
    court(); b = babe((0, 14, .1), 0, .75); fly(ball((0, 1, 7)), (0, 14.6, 5.6), (0, 21.9, 10.2), 4.6, .1, .5); keys(b, [(0, dict(af0=2.4, af1=2.4, el0=1, el1=1)), (.15, dict(af0=2.8, af1=2.8, el0=.1, el1=.1, z=.6)), (.5, dict(z=0)), (.8, dict(z=.5)), (1.0, dict(z=0))])
    x = text("+1,000,000 AURA", (0, 20, 14.6), 1.25, "#ffd23f", emit=.6); grow(x, .6); camera((2.2, 4.4, 3.2), (-.1, 20, 8.2), 23)


def cortisol():
    day(); street(); m = mayor_((0, 0, 0), glasses=False, mood="scared"); m.head.scale = (1.12,) * 3
    keys(m, [(j * .07, dict(ao0=.5, ao1=.5, el0=2.2, el1=2.2, af0=.5, af1=.5, x=.05 * (-1) ** j, hroll=.07 * (-1) ** j)) for j in range(50)])
    for k in range(16):
        s = blob((0, 0, 0), .3, M("#ffffff", 1, .4), k, .1); q = (-1) ** k
        ANIM.append(lambda t, u, s=s, k=k, q=q: (setattr(s, "location", (q * (.9 + ((t * 1.6 + k * .13) % 1) * 2.4), 0, 4.9 + ((t * 1.6 + k * .13) % 1) * 1.3)), setattr(s, "scale", (.15 + ((t * 1.6 + k * .13) % 1) * .7,) * 3)))
    cyl((3.3, 3.2, 4.6), .13, 9.2, M("#8b9aa0", .4), 10); box((1.2, 3.0, 9.6), (5.6, .2, 2.6), M("#1f7a45", .5)); text("STRESS CITY", (1.2, 2.85, 10.2), .66, "#ffffff"); text("ZIP 99999", (1.2, 2.85, 9.2), .86, "#ffe04a")
    camera((-.4, -10.4, 4.4), (.2, 0, 5.7), 22); quake(.03)


# ---------- João
def boxes_():
    for x, y, s in ((-4.4, 2.6, 2.6), (-4.2, 2.4, 0), (4.0, 3.0, 2.2), (-6.6, 1.2, 2)):
        if s: box((x, y, s / 2 + .1), (s, s, s), M("#c98f55", .8), (0, 0, x), .05); box((x, y, s + .12), (s * 1.0, .4, .03), M("#e8cfa0", .6), (0, 0, x), 0)
    box((-4.3, 2.6, 3.5), (1.7, 1.7, 1.7), M("#d8a066", .8), (0, 0, .4), .05)


def me():
    driveway(); boxes_(); j = joao((0, 0, .05)); talk(j)
    keys(j, [(0, dict(ao0=.2, ao1=.2)), (.5, dict(ao0=.3, af0=2.6, el0=.5)), (.75, dict(af0=2.6, el0=.9)), (1.0, dict(af0=2.6, el0=.4)), (1.25, dict(af0=2.6, el0=.9)), (1.9, dict(af0=.4, el0=.6, af1=.9, el1=.8)), (2.5, dict(ao1=.9, af1=.5, el1=.5))]); camera((-.5, -8.4, 4.2), (0, 0, 4.4), 23)


def please():
    day(); street(); j = joao((-1.7, 0, 0), PI + .55); talk(j); g = T(3, (2.0, .4, 0), PI - .6)
    keys(j, [(0, dict(af0=.8, el0=.9)), (.35, dict(af0=1.4, el0=.4, pitch=-.15)), (1.0, dict(af0=1.3, el0=.5, pitch=-.3, hpitch=-.1)), (1.6, dict(pitch=0, af0=1.1))]); idle(g, 2)
    f = _empty((0, .3, -1.25), j.J["e0"])
    for k in range(6): attach(blob((math.cos(k) * .3, .35 + math.sin(k) * .3, -.3), .24, M(("#ff5c8a", "#ffd34d", "#ffffff")[k % 3], .7), k), f)
    camera((-.3, -9.2, 4.6), (0, 0, 4.4), 23)


def zero():
    day(); street(); j = joao((0, 0, 0)); keys(j, [(0, dict(hpitch=0)), (.5, dict(hpitch=-.3, ao0=.05, ao1=.05, pitch=-.1)), (1.2, dict(hpitch=-.32))]); x = text("AURA: 0", (0, 0, 7.2), 1.25, "#ff5b5b", emit=.6); grow(x, .25)
    for k, (a, y) in enumerate(((-3.6, 2.6), (3.6, 2.8), (-5.6, 5), (5.8, 5.2))): q = T(k, (a, y, 0), PI + (-.5 if a > 0 else .5) * -1); keys(q, [(0, dict(af0=1.5, el0=.1)), (.4, dict(af0=1.4, z=.12)), (.8, dict(af0=1.5, z=0))])
    camera((-.6, -9.6, 4.6), (0, 0, 4.9), 23)


# ---------- the monster
def skyred():
    redsky(); street(); W2 = S.world.node_tree.nodes; bg = next(n for n in W2 if n.type == "BACKGROUND")
    for k in range(9): q = T(k, (-6 + (k % 5) * 3 + (k // 5) * 1.5, 1 + 3.2 * (k // 5), 0), PI + rng.uniform(-.3, .3), mood="scared"); keys(q, [(0, dict(hpitch=0)), (.4 + .05 * k, dict(hpitch=.5, pitch=.08)), (.9, dict(ao0=.5, ao1=.5, el0=1.8, el1=1.8))])
    ANIM.append(lambda t, u: setattr(bg.inputs["Strength"], "default_value", 1.5 - .75 * min(1, t / .5))); camera((-.8, -9.5, 2.4), (0, 4, 7.4), 19); quake(.05, .6)


def walmart():
    redsky(); lot(); m = monster((0, 56, 0), PI, 6.5); r0 = m.root.location.copy()
    keys(m, [(0, dict(lf0=1.1, kn0=1.0, lf1=-.1, ao0=.5, ao1=.5, el0=.8, el1=.8, pitch=-.05)), (.7, dict(lf0=1.45, kn0=.9, pitch=-.1)), (1.3, dict(lf0=.5, kn0=.1, pitch=-.12, hpitch=-.1)), (1.7, dict(lf0=.2, kn0=.1))])
    ANIM.append(lambda t, u: setattr(m.root, "location", r0 + Vector((0, -14 * min(1, t / 1.3), 0)))); m.open = .7
    for k in range(6): run(T(k, (-9 + k * 3.6, 0 - (k % 2) * 3, 0), PI, mood="scared"), k, 4, (0, -1, 0))
    camera((-3, -22, 3.2), (0, 20, 17), 17); quake(.22, 1.2, 1.7)


def mstage(scale=6.0, y=26):
    redsky(); street(); return monster((0, y, 0), PI, scale)


def demand():
    m = mstage(); mtalk(m); keys(m, [(0, dict(ao0=.6, ao1=.6, el0=1.4, el1=1.4, pitch=-.2)), (.5, dict(af0=1.6, el0=.3, ao0=.2, pitch=-.3)), (1.0, dict(af0=1.2, el0=.8)), (1.5, dict(af0=1.7, el0=.2, af1=1.4))])
    for k in range(6): q = T(k, (-5 + k * 2, 4 - (k % 2), 0), 0); keys(q, [(0, dict(hpitch=.4, ao0=.4, ao1=.4)), (.6, dict(z=.1)), (.9, dict(z=0))])
    camera((-2.2, -7, 2.0), (0, 24, 23), 21)


def monsterdance():
    m = mstage(5.6, 30); alien_dance(m); m.open = lambda t: .3 + .25 * abs(math.sin(t * 8)); camera((-1.5, -14, 2.4), (0, 30, 17), 20); PUSH[0] = .06
    for b in m.brow: b.rotation_euler.y *= -.4
    for k in range(6): q = T(k, (-7 + k * 2.8, 5 - (k % 2) * 1.4, 0), 0); keys(q, [(0, dict(hpitch=.35)), (1.5, dict(ao0=.8, ao1=.8, el0=.9, el1=.9)), (3, dict(hroll=.1))])


def stagefor(mk, start, sway=.6):
    redsky(); street(); m = monster((0, 34, 0), PI, 5.2); keys(m, [(0, dict(ao0=.7, ao1=.7, el0=1.9, el1=1.9, pitch=-.25, hpitch=-.15)), (1.2, dict(hroll=.12)), (2.4, dict(hroll=-.12))])
    p = mk((0, 0, 0)); dance(p, start, sway)
    for k in range(4): q = T(k + 1, ((-5.4, 5.4, -7.2, 7.2)[k], 4 + 2.4 * (k // 2), 0), PI, mood="scared"); keys(q, [(0, dict(ao0=.4, ao1=.4, el0=2, el1=2, af0=.5, af1=.5)), (1.5, dict(hroll=.1))])
    camera((-.6, -11.4, 3.2), (0, 0, 4.9), 22); PUSH[0] = .12


AT = float(os.environ.get("AT", 3.3))
def mayordance(): stagefor(mayor_, AT)
def teacherdance(): stagefor(teacher, AT)


def eaten():
    """The monster tosses someone into its mouth."""
    redsky(); m = monster((0, 0, 0), PI, 5.0); m.head.rotation_quaternion = (1, 0, 0, 0); keys(m, [(0, dict(hpitch=.12, ao0=.8, ao1=.8, el0=1.6, el1=1.6)), (.45, dict(hpitch=.2)), (.6, dict(hpitch=-.05)), (.8, dict(hpitch=.04)), (1, dict(hpitch=-.05))])
    p = (mayor_ if os.environ.get("WHO", "mayor") == "mayor" else teacher)((0, 0, 0), scale=.95); panic(p)
    A, B = Vector((-3.6, -9.6, 25.2)), Vector((0, -2.6, 20.2))
    def fn(t, u):
        q = min(1, t / .75); p.root.location = A.lerp(B, q) + Vector((0, 0, 3.2 * 4 * q * (1 - q) * .5)); p.root.rotation_euler = (0, 5.5 * q, PI); p.root.scale = (max(.001, .95 * (1 - .45 * q)) if t < .76 else .001,) * 3
    ANIM.append(fn); m.open = lambda t: 1.9 if t < .72 else .12 + .5 * max(0, math.sin((t - .75) * 17)) * (t < 1.5); camera((-3, -23, 21.5), (0, 0, 22.9), 24); quake(.12, .75, .95)


def babynope():
    """The baby points at mom's belly: he should've stayed in there."""
    redsky(); street(); b = babe((-1.6, 0, 0), PI + .5, mood="scared", scale=.72); talk(b, "quote"); m = mom((1.35, .9, 0), PI + .35, mood="scared")
    keys(b, [(0, dict(ao0=.2, ao1=.2, hyaw=0)), (.4, dict(hyaw=.15, af0=.6)), (1.1, dict(ao1=.05, af1=1.65, el1=.05)), (1.5, dict(af1=1.45, el1=.25)), (1.8, dict(af1=1.65, el1=.05)), (2.2, dict(af1=1.5, hpitch=-.15))])
    keys(m, [(0, HUG), (.8, dict(HUG, hpitch=-.15, hyaw=.2)), (1.6, dict(HUG, hpitch=-.3, hyaw=.45)), (2.4, dict(HUG, hroll=.12, hyaw=.4))]); camera((-.5, -9.4, 3.4), (-.15, 0, 3.8), 23); PUSH[0] = .12


def point():
    m = mstage(6.0, 26); mtalk(m); keys(m, [(0, dict(ao0=.4, el0=1.2)), (.45, dict(ao0=.12, af0=1.5, el0=.05, pitch=-.3)), (1.2, dict(af0=1.35)), (2, dict(af0=1.5, hroll=.12))])
    j = joao((0, 1, 0), 0); keys(j, [(0, dict(hpitch=.4))]); camera((2.4, -6.6, 3.2), (-.6, 24, 20), 20)


def chopped():
    m = mstage(6.0, 26); mtalk(m); keys(m, [(0, dict(pitch=-.55, hpitch=.1, ao0=.5, ao1=.5, el0=1, el1=1)), (.5, dict(hroll=.15)), (1, dict(hroll=-.1))]); camera((-1.5, -6, 14), (0, 18, 24.0), 24); PUSH[0] = .1


def tiny():
    redsky(); street(); j = joao((0, 6, 0), mood="scared"); keys(j, [(0, dict(hpitch=.3)), (.8, dict(hpitch=.45, ao0=.05, ao1=.05))]); camera((1.5, -8, 26), (0, 7, 1), 24)


def roll():
    """Silence. A basketball slowly rolls to his foot."""
    redsky(); street(); j = joao((1.1, 0, 0), mood="scared"); keys(j, [(0, dict(hpitch=.3)), (1.6, dict(hpitch=.3)), (2.1, dict(hpitch=-.55, pitch=-.1))])
    b = ball((0, 0, 0)); ANIM.append(lambda t, u: (setattr(b, "location", (-7.4 + 6.6 * min(1, t / 1.9) ** .8, -.9, .64)), setattr(b, "rotation_euler", (0, (6.6 / .62) * min(1, t / 1.9) ** .8, 0))))
    for k in range(7): q = T(k, (-7.5 + k * 2.5, 6 + (k % 2) * 1.5, 0), PI, mood="scared"); keys(q, [(0, dict(ao0=.2, ao1=.2)), (.3, dict(af0=1.5, af1=1.5, el0=2.1, el1=2.1, ao0=-.2, ao1=-.2, pitch=.08))])
    camera((-.6, -9.4, 1.5), (0, 0, 2.7), 21); PUSH[0] = .22


def pickup():
    redsky(); street(); j = joao((0, 0, 0)); talk(j); b = ball((0, 0, 0))
    keys(j, [(0, dict(pitch=-1.0, z=-.5, lf0=.8, lf1=.8, kn0=1.2, kn1=1.2, af0=1.4, af1=1.4, ao0=-.05, ao1=-.05, el0=.2, el1=.2)), (.6, dict(pitch=0, z=0, lf0=0, lf1=0, kn0=.1, kn1=.1, af0=.9, af1=.9, el0=.9, el1=.9)), (1.4, dict(hpitch=.2))])
    ANIM.append(lambda t, u: setattr(b, "location", (0, -1.55 - .25 * (1 - min(1, t / .6)), .65 + 2.6 * (lambda q: q * q * (3 - 2 * q))(min(1, t / .6))))); camera((-.5, -8.6, 3.6), (0, 0, 4.2), 23)


def joaosay():
    redsky(); street(); j = joao((0, 0, 0), mood="mad"); real(j, 0, 1.1); aura(j, "#ffd23f"); keys(j, [(0, dict(af1=.7, el1=1.2, af0=.9, el0=1.5)), (.35, dict(af0=1.5, el0=.4, pitch=-.08, hpitch=.12)), (.75, dict(af0=1.0, el0=1.4)), (1.05, dict(af0=1.5, el0=.4))])
    camera((.4, -6.2, 3.6), (0, 0, 4.7), 24); PUSH[0] = .35


def mface(kind):
    redsky(); m = monster((0, 0, 0), PI, 5.0); camera((-2.6, -25, 21.4), (0, 0, 22.2), 24); return m


def laugh():
    m = mface(0); mtalk(m); keys(m, [(j * .11, dict(hpitch=.22 + .1 * (j % 2), z=.05 * (j % 2), ao0=.7, ao1=.7, el0=1.8, el1=1.8, af0=.4, af1=.4)) for j in range(30)]); o = m.open; m.open = lambda t: max(o(t), .5 + .5 * abs(math.sin(t * 14)))


def actually():
    redsky(); street(); j = joao((0, 0, 0)); talk(j); keys(j, [(0, dict(af0=.5, el0=.7, hyaw=0)), (.3, dict(hyaw=.2)), (.5, dict(hyaw=-.2)), (.8, dict(hyaw=0, ao0=.6, ao1=.6, el0=1.2, el1=1.2)), (1.6, dict(af0=1.0, el0=1.3, hroll=.12)), (2.4, dict(hroll=0))]); camera((-.4, -7.2, 4.4), (0, 0, 4.6), 24)


def grandma():
    """Grandma on her balcony, the colourful hillside behind her."""
    K.DAY = True; night(); C_ = ("#ff8a5c", "#ffd23f", "#5cc8ff", "#ff7fb0", "#8fe07a", "#c79bff", "#ffffff", "#ff6b6b"); rr = random.Random(9)
    for r_ in range(9):
        for k in range(12):
            x, z = -36 + k * 6.6 + (r_ % 2) * 3, r_ * 4.4 - 4; y = 26 + r_ * 5; h = 5 + rr.uniform(0, 1.5); box((x, y, z), (6, 6, h), M(C_[rr.randrange(8)], .8), bevel=.05); box((x, y, z + h / 2), (6.4, 6.4, .3), M("#b9583c", .8), bevel=0)
            for q in (-1.4, 1.4): box((x + q, y - 3.02, z + .4), (1.2, .1, 1.5), M("#2f5d86" if q > 0 else "#ffffff", .2), bevel=0)
    box((0, 0, -.2), (9, 5, .4), M("#e8c9a0", .8)); 
    for k in range(9): cyl((-4 + k, -1.9, 1.2), .1, 2.4, M("#ffffff", .4), 8)
    box((0, -1.9, 2.4), (9, .3, .25), M("#ffffff", .4)); g = dancer((0, 0, 0), PI, "#ff7fb0", "#7a4fc0", "#b97f55", "#e4e2ea", 1)
    attach(blob((0, -.3, 1.05), .5, M("#e4e2ea", .8), 1, .1), g.head)
    for s in (-1, 1): attach(cyl((s * .3, .68, .06), .24, .04, M("#8a4fd0", .3), 20, rot=(-PI / 2, 0, 0)), g.head); attach(cyl((s * .3, .7, .06), .18, .04, M("#eaf6ff", .1), 20, rot=(-PI / 2, 0, 0)), g.head); attach(cyl((s * .3, .72, .06), .07, .04, M("#1a1218", .1), 14, rot=(-PI / 2, 0, 0)), g.head)
    keys(g, [(j * .16, dict(ao0=2.35 + .4 * (j % 2), af0=0, el0=.1, hroll=.1, af1=.8, el1=1.2)) for j in range(20)]); camera((-.5, -8.2, 4.8), (0, 0, 4.7), 24)


def stopped():
    m = mface(0); m.open = lambda t: .9 if t < .35 else .1; keys(m, [(0, dict(hpitch=.3, ao0=.7, ao1=.7, el0=1.8, el1=1.8)), (.35, dict(hpitch=.28)), (.6, dict(hpitch=-.05, ao0=.2, ao1=.2, el0=.3, el1=.3))])
    for b in m.brow: b.rotation_euler.y *= -.6
    PUSH[0] = .3


def forreal():
    m = mface(0); mtalk(m); keys(m, [(0, dict(hpitch=-.05, hroll=0)), (.6, dict(hroll=.2, hpitch=-.1, af0=1.1, af1=1.1, el0=2.0, el1=2.0, ao0=-.1, ao1=-.1))])
    for b in m.brow: b.rotation_euler.y *= -.9; b.location.z += .12
    for e in m.eyes: e.scale = (1.25,) * 3
    PUSH[0] = .3


def showdown():
    """You disrespect me."""
    redsky(); street(); m = monster((0, 30, 0), PI, 5.2, None); keys(m, [(0, dict(ao0=.3, ao1=.3, hpitch=-.2)), (1, dict(hroll=.1))]); j = joao((0, 0, 0), mood="mad"); real(j, 1.38, 2.6); aura(j, "#ffd23f")
    b = ball((0, 0, 0)); ANIM.append(lambda t, u: setattr(b, "location", (-1.25, -1.35, 3.4))); keys(j, [(0, dict(af0=.95, el0=.9, af1=.4, el1=.4)), (.35, dict(af1=1.5, el1=.3, pitch=-.08)), (.8, dict(af1=1.1, el1=1.2)), (1.1, dict(hpitch=.1))]); camera((.5, -7.6, 3.0), (0, 0, 4.9), 22); PUSH[0] = .3


def bigshot():
    """I SHOTTA YOU!"""
    driveway(); redsky(2.2); light((0, 0, 50), "#fff0e2", 3.6, .02, "SUN", (-.8, -.4, 0)).data.use_shadow = False; across(); p = joao((0, 0, .05), 0, mood="mad"); aura(p, "#ffd23f"); shoot(p, ball((0, 1, 7)), (0, 1.1, 7.4), (0, 6.6, 15.5), .3, .6, 1); real(p, 2.9, 3.95); camera((-2.6, 6.6, 3.0), (.1, .2, 6.4), 21); PUSH[0] = .15


def trail(b, n=14, col="#ffb02a"):
    H = [blob((0, 0, 0), .5 * (1 - k / n) + .08, M(col, .4, 2.5), k, .1) for k in range(n)]
    P = []
    def fn(t, u):
        P.insert(0, b.location.copy())
        for k, o in enumerate(H): o.location = P[min(len(P) - 1, k)]
    ANIM.append(fn)


def fly1():
    driveway(); b = ball((0, 0, 0), 1.5); fly(b, (.4, 1, 8), (1.5, -13, 25), 2, 0, .85); trail(b); redsky(); camera((-3.4, 9, 3.2), (.4, 0, 8), 20)
    CAMSHAKE.append(lambda t, u: setattr(S.camera, "rotation_euler", ((b.location * .75 + Vector((0, 0, 7)) * .25) - S.camera.location).to_track_quat("-Z", "Y").to_euler()))
    across(); j = joao((0, 0, .05), 0); keys(j, [(0, dict(af0=2.7, af1=2.6, z=.4, hpitch=.4)), (.4, dict(z=0))])


def fly2():
    redsky(); lot(); b = ball((0, 0, 0), 1.3); fly(b, (-19, 6, 13), (21, 16, 21), 5, 0, .9); trail(b); camera((-2, -18, 5), (0, 14, 13), 19)
    for k in range(4): q = T(k, (-6 + k * 4, 0, 0), 0); keys(q, [(0, dict(hpitch=.45, af0=2.0, el0=.2))])


def fly3():
    K.DAY = False; world("#02030f", "#0a0f38", 1, True); light((-20, -25, 25), "#fff6e0", 60000, 3); blob((3, 14, 3), 9, M("#d9dbe6", .9, kind="noise", scale=1.2, color2="#a7abc0", bump=.8), 2, .05)
    for a, q, r in ((-.6, .3, 1.5), (.3, -.5, 1.1), (.5, .6, 1.8), (-.2, -.1, .8)): cyl((3 + a * 9 * .75, 14 - 8.0, 3 + q * 9 * .75), r, .5, M("#8f93aa", .9), 24, rot=(-PI / 2, 0, 0))
    blob((-13, 60, -16), 11, M("#2f7fe0", .5, kind="noise", scale=1.4, color2="#4fc06a", bump=.1), 1, 0); b = ball((0, 0, 0), 1.0); A, H, B = Vector((-9, -4, -9)), Vector((-1.6, 5.2, 4.2)), Vector((-12, -8, 12))
    ANIM.append(lambda t, u: setattr(b, "location", A.lerp(H, t / .4) if t < .4 else H.lerp(B, min(1.4, (t - .4) / .6)))); trail(b); x = text("BOINK", (-2.2, 2.2, 7.6), 1.9, "#ffe04a", emit=1); grow(x, .4); camera((-2, -17, 1), (0, 4, 2), 21); quake(.12, .4, .55)


def swish():
    m = mface(0); b = ball((0, 0, 0), 1.0); fly(b, (7, -22, 34), (0, -2.6, 20.7), 2, 0, .55); trail(b, 10); keys(m, [(0, dict(hpitch=.05, ao0=.8, ao1=.8, el0=.6, el1=.6)), (.5, dict(hpitch=.1)), (.7, dict(hpitch=.28)), (1.1, dict(af0=1.5, af1=1.5, el0=2.2, el1=2.2, ao0=-.15, ao1=-.15, hpitch=.1)), (1.5, dict(hpitch=-.05)), (1.8, dict(hpitch=.12))])
    ANIM.append(lambda t, u: setattr(b, "scale", (1 if t < .55 else .001,) * 3)); m.open = lambda t: 1.7 if t < .55 else .2 + .15 * math.sin(t * 20); quake(.15, .55, .8)
    for e in m.eyes: ANIM.append(lambda t, u, e=e: setattr(e, "scale", (1.35 if t > .5 else 1,) * 3))


def cough():
    m = mstage(5.0, 24); m.open = lambda t: 1.8 if (t % .8) < .4 else .4; keys(m, [(j * .4, dict(pitch=-.45 if j % 2 else -.2, hpitch=0, ao0=.6, ao1=.6, el0=1.2, el1=1.2)) for j in range(9)])
    a, t_ = mayor_((0, 0, 0)), teacher((0, 0, 0)); panic(a); panic(t_, 1); g = _empty((0, 0, 0), None)
    for o in (box((0, 0, 0), (3.6, .5, 4.6), M("#1a1230", .3)), box((0, -.27, 0), (3.3, .05, 4.3), M("#ff5fa8", .4, .3)), text("GTA", (0, -.34, .75), 1.35, "#ffffff"), text("6", (0, -.34, -.95), 2.1, "#ffe04a", emit=.4)): attach(o, g)
    for o, to, t0, s in ((a.root, (-3.0, 1.0, 0), .1, 1), (t_.root, (2.7, 1.0, 0), .65, 1), (g, (-.2, 1.0, 9.0), 1.2, 1)):
        yw, A, B = (PI if o is not g else 0), Vector((0, 15.5, 20)), Vector(to)
        def fn(t, u, o=o, A=A, B=B, t0=t0, yw=yw):
            q = min(1, max(0, (t - t0) / .75)); o.location = A.lerp(B, q) + Vector((0, 0, 14 * q * (1 - q))); o.rotation_euler = (6.28 * q if q < 1 else 0, 0, yw); o.scale = (min(1, max(.001, q * 4)),) * 3
        ANIM.append(fn)
    camera((-1.2, -12.5, 3.4), (0, 10, 10.6), 18); quake(.06)


# ---------- the truth
def silent(off=True):
    day(); street(); m = mayor_((0, 0, 0))
    keys(m, [(0, dict(ao0=.1)), (1.2, dict(af0=.2, el0=.3)), (1.7, dict(af0=1.75, el0=1.55, ao0=-.05)), (2.2, dict(af0=1.0, el0=1.4, hpitch=-.18)), (3, dict(hpitch=-.2))])
    ANIM.append(lambda t, u: (setattr(m.glasses, "location", (.0, .35 * min(1, max(0, (t - 1.75) / .4)), -1.6 * min(1, max(0, (t - 1.75) / .4)))), setattr(m.glasses, "rotation_euler", (0, .5 * min(1, max(0, (t - 1.75) / .4)), 0))))
    for k in range(8): q = T(k, (-7.5 + (k % 4) * 5, 3.6 + 2.6 * (k // 4), 0), PI); keys(q, [(0, dict(hpitch=-.05)), (1.5, dict(hpitch=-.3))])
    camera((-.6, -9.8, 4.4), (0, 0, 4.9), 22); PUSH[0] = .3


def honest():
    day(); street(); m = mayor_((0, 0, 0), glasses=False); talk(m); keys(m, [(0, dict(af0=.6, el0=1.2)), (.5, dict(af0=1.1, el0=1.7, at0=-.6, hpitch=-.1)), (1.3, dict(hroll=.12)), (2.0, dict(ao0=.7, ao1=.7, el0=.9, el1=.9, af0=.5, hroll=-.08, hpitch=-.2))])
    for k in range(4): keys(T(k + 1, ((-4, 4, -6.6, 6.6)[k], 4 + k // 2 * 2, 0), PI), [(0, dict(hpitch=-.3)), (2, dict(hpitch=-.35, hroll=.1))])
    camera((.5, -6.8, 4.4), (0, 0, 4.9), 23); PUSH[0] = .25


def cornfield():
    day(); box((0, 40, -.25), (240, 240, .5), M("#8a6a3e", .9, kind="noise", scale=1, color2="#a07c48", bump=.4), bevel=0); field(9, 5)


def corneverywhere():
    cornfield(); j = joao((0, 0, 0)); talk(j); keys(j, [(0, dict(ao0=.2, ao1=.2)), (.5, dict(hroll=.1)), (1.0, dict(ao0=1.3, ao1=1.3, el0=.5, el1=.5, af0=.3, af1=.3)), (1.7, dict(ao0=1.0, ao1=1.0, hyaw=.4)), (2.2, dict(hyaw=-.4))]); camera((-.5, -8.6, 4.4), (0, 1, 5.2), 21)


def cob(c, par, s=1.0):
    e = _empty(c, par); e.scale = (s,) * 3; attach(blob((0, 0, .5), .42, M("#ffd23f", .5, kind="noise", scale=26, color2="#e8a81f", bump=.7), 1, .02, 2.0), e)
    for k in range(4): attach(cyl((math.cos(k * 1.57) * .25, math.sin(k * 1.57) * .25, -.25), .3, 1.1, M("#58b04a", .7), 6, .03, (math.sin(k * 1.57) * -.35, math.cos(k * 1.57) * .35, 0)), e)
    return e


def newrule():
    cornfield(); hoop((0, 4.4, 0), 0, 10.2)
    for k, x in enumerate((-4.6, -1.6, 1.6, 4.6)):
        p = (mayor_ if k == 1 else teacher if k == 2 else (lambda l: T(k, l)))((x, .3 * (k % 2), 0)); cob((0, .5, -1.35), p.J["e0"], 1.0).rotation_euler.x = -1.2; keys(p, [(0, dict(af0=1.2, el0=1.1)), (.3 + .1 * k, dict(af0=2.7, el0=.2, z=.25)), (.6 + .1 * k, dict(z=0)), (.9 + .1 * k, dict(z=.25)), (1.2 + .1 * k, dict(z=0, af0=2.4))])
    camera((-.6, -10.6, 3.6), (0, 0, 5.4), 21)


def ending(kind=0):
    cornfield(); j = joao((0, 0, 0), mood="mad"); aura(j, "#ffd23f"); c = cob((0, .5, -1.35), j.J["e0"], 1.1); c.rotation_euler.x = -1.2
    for k, x in enumerate((-3.6, 3.6)): q = (mayor_ if k else teacher)((x, 3.0, 0)); keys(q, [(0, dict(ao0=.5, ao1=.5, el0=1.8, el1=1.8)), (.5, dict(hroll=.1)), (1.0, dict(hroll=-.1))])
    return j, c


def nebr():
    j, c = ending(); talk(j); keys(j, [(0, dict(af0=1.1, el0=1.4)), (.4, dict(af0=1.5, el0=.5, pitch=-.06)), (.9, dict(af0=1.1, el0=1.4))]); camera((-.4, -7.2, 4.0), (0, 0, 4.8), 23); PUSH[0] = .25


def disrespect():
    j, c = ending(); real(j, 1.38, 2.55); keys(j, [(0, dict(af0=1.1, el0=1.4)), (.35, dict(af0=1.55, el0=.2, pitch=-.1)), (.8, dict(af0=1.1, el0=1.3)), (1.1, dict(hpitch=.1))]); camera((.4, -5.6, 4.2), (0, 0, 5.0), 24); PUSH[0] = .25


def cornyou():
    """He throws the corn right at us."""
    j, c = ending(); talk(j); c.scale = (.001,) * 3; f = cob((0, 0, 0), None, 1.0)
    keys(j, [(0, dict(af0=2.6, el0=1.3, pitch=.12)), (.45, dict(af0=2.7, el0=1.4, pitch=.15)), (.62, dict(af0=1.3, el0=.1, pitch=-.2)), (1.3, dict(af0=1.0, el0=.4, pitch=0)), (1.8, dict(ao0=.6, ao1=.6, el0=1.9, el1=1.9))])
    A, B = Vector((-1.6, -.4, 6.4)), Vector((-.3, -6.5, 5.0))
    ANIM.append(lambda t, u: (setattr(f, "location", A.lerp(B, min(1.0, max(0, (t - .55) / .35)))), setattr(f, "rotation_euler", (max(0, t - .5) * 14 if t < .9 else 5.0, .4, 0)), setattr(f, "scale", (1.0 if t < 1.0 else .001,) * 3)))
    camera((.3, -8.0, 4.3), (0, 0, 4.9), 23)


# ---------- version 2: the election, the mirror, the sign, the monster's reason
def dog(c, yaw=PI):
    e = _empty(c, None); e.rotation_euler.z = yaw; B, W_, K_ = M("#c98a4b", .85), M("#fff3e0", .8), M("#1a1218", .3); A = lambda o: attach(o, e)
    A(box((0, 0, 1.3), (1.2, 2.2, 1.1), B, bevel=.15)); A(box((0, 1.3, 2.3), (1.2, 1.1, 1.1), B, bevel=.15)); A(box((0, 1.95, 2.05), (.6, .5, .5), W_, bevel=.1)); A(box((0, 2.22, 2.2), (.26, .1, .18), K_, bevel=.03))
    for q in (-1, 1): A(box((q * .55, 1.2, 2.95), (.3, .25, .6), M("#8a5a2c", .8), (0, q * .3, 0), .06)); A(cyl((q * .3, 1.87, 2.5), .1, .05, K_, 12, rot=(-PI / 2, 0, 0)))
    for x, y in ((-.4, -.8), (.4, -.8), (-.4, .8), (.4, .8)): A(box((x, y, .4), (.34, .34, .8), W_, bevel=.06))
    A(box((0, -1.3, 2.0), (.22, .22, .9), B, (.5, 0, 0), .06)); return e


def rally(won=False):
    day(); street(); box((0, 3, .5), (13, 6, 1), M("#e23b3b", .5), bevel=.1); box((0, 5.6, 10.2), (11.6, .3, 6.2), M("#ffffff", .5)); box((0, 5.4, 10.2), (11.1, .1, 5.7), M("#1f4fb8", .5))
    if won: text("STILL", (0, 5.28, 11.5), 1.5, "#ffffff"); text("THE MAYOR", (0, 5.28, 9.5), 1.45, "#ffe04a"); return
    text("ELECTION RESULTS", (0, 5.28, 12.2), .92, "#ffffff"); text("A DOG   900", (0, 5.28, 10.7), 1.3, "#7dff8a"); text("MAYOR   1", (0, 5.28, 9.1), 1.3, "#ff6b6b")


def election():
    rally(); m = mayor_((-1.9, 1.6, 1), PI, glasses=False, mood="scared"); keys(m, [(0, dict(hpitch=.2)), (.4, dict(hpitch=-.1, ao0=.8, ao1=.8, el0=1.6, el1=1.6)), (.8, dict(hroll=.12)), (1.2, dict(hpitch=-.3, hroll=0))])
    d = dog((2.1, 1.8, 1)); ANIM.append(lambda t, u: setattr(d, "location", (2.1, 1.8, 1 + .5 * abs(math.sin(t * 8))))); cash_rain(26, (-7, 7), (0, 5), (1, 15), .7); camera((-.6, -12.4, 4.2), (0, 2, 7.0), 21)


def mayorsay():
    rally(); m = mayor_((0, 1.6, 1), PI, glasses=False, mood="mad"); real(m, 0, 1.1); aura(m, "#ffd23f"); keys(m, [(0, dict(af0=1.0, el0=1.5, ao0=.2)), (.35, dict(af0=1.5, el0=.4, pitch=-.1)), (.7, dict(af0=1.1, el0=1.4)), (1.0, dict(af0=1.5, el0=.4))])
    camera((-.4, -5.8, 5.2), (0, 1.6, 6.0), 23); PUSH[0] = .3


def halfcourt():
    court(); m = mayor_((0, -4, .1), 0); shoot(m, ball((0, 1, 7)), (0, -2.9, 7.4), (0, 21.9, 10.6), .15, .62, 6); camera((2.4, -14.5, 5.0), (-.2, 6, 7.6), 24)


def stillmayor():
    rally(True); m = mayor_((0, 1.6, 1)); g = cyl((0, .1, -1.75), .5, 1.0, M("#ffd23f", .2), 20, .7, (PI, 0, 0), parent=m.J["e0"]); attach(box((0, .1, -1.35), (.25, .25, .4), M("#ffd23f", .2)), m.J["e0"])
    keys(m, [(0, dict(ao0=.3, af0=2.0, el0=.4)), (.2, dict(ao0=.45, af0=2.8, el0=.1, z=.35)), (.45, dict(z=0)), (.7, dict(z=.35)), (.95, dict(z=0))]); d = dog((3.4, 1.0, 1)); cash_rain(30, (-7, 7), (-1, 5), (1, 16), .8); camera((-.5, -11.6, 4.4), (0, 2, 7.2), 21)


def mirror(mood="ok", night_=True):
    """João at the bathroom mirror; we look out of the mirror at him."""
    room(13, 12, 11, wall="#5aa5c8", floor="#dfe8ee"); box((0, 5.7, 6), (12.6, .2, 10.4), M("#3f8fb5", .4, kind="brick", scale=1.1, color2="#6fb9d8", bump=.2)); box((4.0, 5.4, 6.6), (2.8, .3, 3.6), M("#ffffff", .4)); box((4.0, 5.25, 6.6), (2.3, .1, 3.1), M("#0d1440", .3), bevel=0)
    blob((4.4, 5.1, 7.3), .4, M("#fff3c0", .3, 2), 0, 0)
    j = joao((0, 1.2, 0), mood=mood); box((0, -1.0, 2.5), (6.4, 1.8, .4), M("#ffffff", .25), bevel=.12); cyl((0, -1.0, 2.75), .95, .15, M("#dff4ff", .1), 24)
    cyl((2.1, -1.0, 3.2), .28, .8, M("#ff8ab0", .4), 16); box((2.1, -1.0, 3.9), (.1, .1, .8), M("#33b6ff", .4), (0, .2, 0))
    F = M("#ffd23f", .25)                                      # the mirror's golden frame around the picture
    for c, s in (((0, -4.6, 7.2), (2.7, .15, .22)), ((-1.24, -4.6, 5.0), (.22, .15, 4.6)), ((1.24, -4.6, 5.0), (.22, .15, 4.6)), ((0, -4.6, 2.8), (2.7, .15, .22))): box(c, s, F, bevel=.08)
    camera((0, -9.2, 5.0), (0, 0, 5.0), 24); PUSH[0] = 0; return j


def practice():
    j = mirror(); talk(j); keys(j, [(0, dict(af0=.4, el0=.6)), (.4, dict(af0=1.7, el0=1.9, at0=-.7)), (.8, dict(af0=.5, el0=.6, pitch=-.1)), (1.2, dict(hroll=.08))])


def stutter(word, col):
    j = mirror("scared"); talk(j); keys(j, [(0, dict(af0=.9, el0=1.4)), (.2, dict(hpitch=.05, pitch=-.1))] + [(.25 + k * .07, dict(hroll=.1 * (-1) ** k, ao0=.3, ao1=.3, el0=1.8, el1=1.8, hpitch=.12)) for k in range(9)] + [(1.0, dict(hpitch=.2, hroll=0)), (1.35, dict(hpitch=-.35, ao0=.1, ao1=.1, el0=.2, el1=.2, pitch=-.15)), (1.8, dict(hpitch=-.4))])
    for k in range(5):                                         # sweat
        d = blob((0, 0, 0), .11, M("#8fdcff", .1, .3), k, 0, 1.4); a = -1 if k % 2 else 1; hop(d, (a * .8, .6, 6.0), (a * 1.6, -.4, 2.5), .5, k * .2, 14)
    x = text(word, (0, -1.6, 7.0), .78, col, emit=.6); grow(x, float(os.environ.get("POP", 1.0))); return j


def stutter1(): stutter("FAJITA?!", "#ff5b5b")
def stutter2(): stutter("FALAFEL?!", "#ff5b5b")


def zeroaura():
    j = mirror("scared"); keys(j, [(0, dict(hpitch=-.2)), (.3, dict(pitch=-.75, hpitch=-.4, ao0=.1, ao1=.1)), (.5, dict(pitch=-.7))]); x = text("AURA: 0", (0, -1.6, 7.0), .85, "#ff5b5b", emit=.6); grow(x, .1)


def cameout():
    j = mirror(); talk(j); keys(j, [(0, dict(hpitch=-.2)), (.5, dict(hpitch=0)), (.9, dict(hpitch=.12, pitch=-.05, af0=.9, el0=1.6, af1=.9, el1=1.6)), (1.4, dict(hpitch=.05, pitch=-.12))])


def finallysay():
    j = mirror("mad"); real(j, 0, 1.12); aura(j, "#ffd23f", 34); keys(j, [(0, dict(af0=1.0, el0=1.5, af1=.7, el1=1.3)), (.35, dict(af0=1.55, el0=.3, pitch=-.12)), (.7, dict(af0=1.1, el0=1.4, z=.1)), (1.0, dict(af0=1.6, el0=.2, z=0))]); PUSH[0] = .12; quake(.06, .3)


def sign():
    """DISRESPECT ME (please): and everybody is just being nice."""
    day(); street(); j = joao((0, 0, 0)); talk(j); keys(j, [(0, dict(af0=1.2, af1=1.2, el0=.7, el1=.7, ao0=.24, ao1=.24)), (.8, dict(hyaw=.35, z=.1)), (1.2, dict(z=0)), (1.6, dict(hyaw=-.35))])
    e = _empty((0, -1.7, 3.0), None)
    for o in (box((0, 0, 0), (4.6, .15, 2.3), M("#ffffff", .5)), box((0, -.09, 0), (4.35, .05, 2.05), M("#ffd23f", .5)), text("DISRESPECT", (0, -.14, .72), .42, "#17191f"), text("ME", (0, -.14, .2), .62, "#e23b3b"), text("(please)", (0, -.14, -.8), .42, "#17191f")): attach(o, e)
    for k, (x, y) in enumerate(((-4.2, 1.6), (4.2, 1.8), (-3, 6), (3.2, 6.4))):
        q = T(k + 1, (x, y, 0), PI + (-.6 if x < 0 else .6)); keys(q, [(0, dict(af0=.3)), (.35 + k * .1, dict(ao0=.2, af0=2.5, el0=.4, hroll=.1)), (.7 + k * .1, dict(af0=2.6, el0=.9)), (1.05 + k * .1, dict(af0=2.5, el0=.3)), (1.4 + k * .1, dict(af0=2.6, el0=.9))])
    camera((-.4, -10.4, 4.2), (0, 0, 4.4), 23)


def laughed():
    """Why he's like this: the talent show where everybody laughed at his dance."""
    K.DAY = False; world("#160b33", "#3b1a5e", .5, False); box((0, 20, -.25), (80, 80, .5), M("#33203f", .7), bevel=0); box((0, 14, 1), (18, 9, 2.4), M("#b9753f", .5, kind="plank", scale=.7, color2="#9c5f30", bump=.2)); box((0, 18.8, 11), (24, .5, 18), M("#b01e35", .85))
    for k in range(12): cyl((-11 + k * 2, 18.4, 11), .7, 18, M("#c92a42" if k % 2 else "#a01a30", .85), 10)
    box((0, 17.6, 16.4), (13, .3, 2.6), M("#ffffff", .4)); text("TALENT SHOW", (0, 17.3, 16.4), 1.6, "#e23b3b"); m = monster((0, 14, 2.2), PI, 1.55); alien_dance(m); m.open = .3
    for b in m.brow: b.rotation_euler.y *= -.9
    light((0, 2, 17), "#fff2cc", 9000, 1); light((0, -6, 9), "#cdb8ff", 1500, 2); light((-9, 6, 9), "#ff8ad0", 1800, 1)
    for k in range(9):
        x, y = -5 + (k % 5) * 2.5 + (k // 5) * 1.2, 5.0 - (k // 5) * 2.6; q = T(k, (x, y, 0), rng.uniform(-.2, .2)); keys(q, [(j * .13, dict(af0=1.6 if k % 2 else .7, el0=.1 if k % 2 else 1.9, af1=.7, el1=1.9, pitch=.12 * (-1) ** (j + k), z=.1 * ((j + k) % 2))) for j in range(18)])
    for k, (x, z) in enumerate(((-2.9, 9.2), (2.9, 10.4))): w = text("HA HA", (x, 8, z), 1.05, "#ffe04a", emit=.6); grow(w, .1 + .3 * k)
    camera((-.6, -7.4, 6.4), (0, 14, 8.6), 21)


def verdict():
    m = mface(0); mtalk(m); keys(m, [(0, dict(hyaw=.25)), (.25, dict(hyaw=-.25)), (.5, dict(hyaw=.2)), (.75, dict(hyaw=0))]); PUSH[0] = .15


def finally_():
    """Somebody finally disrespected him: best day of his life."""
    redsky(); street(); j = joao((0, 0, 0)); talk(j); aura(j, "#ffd23f", 30); keys(j, [(0, dict(hpitch=-.3)), (.35, dict(hpitch=.05)), (.7, dict(hpitch=.12, ao0=.5, ao1=.5, el0=2.0, el1=2.0)), (1.0, dict(z=.2)), (1.2, dict(z=0)), (1.5, dict(hroll=.12))]); camera((-.4, -7.0, 3.6), (0, 0, 4.6), 24); PUSH[0] = .3
