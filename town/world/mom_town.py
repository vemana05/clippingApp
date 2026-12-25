"""Everything your mom says happens. blender -b --python mom_town.py -- <scene> <out> [--res] [--samples] --day [--anim ...]"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "favela_town.py")).read(); __file__ = os.path.join(HERE, "favela_town.py")
exec(_src[:_src.rindex("\nglobals()[SHOT]()")])                     # all people, places and tools of the earlier stories
IN = lambda t, a, d=.3: min(1, max(0, (t - a) / d))                 # 0 -> 1 starting at second a


# ---------- people
def leo(loc, yaw=PI, mood="ok", pj=False, s=.8, **k):
    p = dancer(loc, yaw, "#5b8def" if pj else "#e8402f", "#5b8def" if pj else "#2b4a9e", "#f6c79f", "#8a4a22", 0, mood, scale=s, **k)
    if pj:
        r = random.Random(3)
        for q in range(14): attach(blob((r.uniform(-.85, .85), .5, r.uniform(.25, 1.8)), .11, M("#fff2a0", .5), q, 0, 1), p.hip)
    else:
        box((0, .52, 1.05), (1.98, .06, .5), M("#ffffff", .7), bevel=.02, parent=p.hip); text("LEO", (0, .57, 1.05), .4, "#e8402f", rot=(PI / 2, 0, PI)).parent = p.hip
    return p


def mama(loc, yaw=PI, mood="ok", shirt="#19a7a0", hair="#5a2d18", skin="#f6c79f", s=1.05, apron=True, ears=(1, 1)):
    p = dancer(loc, yaw, shirt, "#3b4a7a", skin, hair, 1, mood, scale=s)
    if mood == "mad":                                           # turn the smile upside down
        for o in p.head.children:
            if abs(o.location.y - .61) < .03 and o.location.z < -.2: o.location.z = -.6 - o.location.z
    attach(blob((0, -.35, 1.12), .52, M(hair, .75, kind="noise", scale=9, color2=hair, bump=.4), 2, .12), p.head)
    if apron:
        box((0, .55, .72), (1.5, .08, 1.75), M("#ffffff", .7), bevel=.05, parent=p.hip); box((0, .6, .5), (.8, .06, .5), M("#ffd6e4", .7), bevel=.03, parent=p.hip)
        box((0, 0, .5), (2.08, 1.08, .16), M("#ffffff", .7), bevel=.03, parent=p.hip)
    p.ear = []
    for i, sd in enumerate((1, -1)):
        e = _empty((sd * .86, .12, -.42), p.head); p.ear.append(e)
        if ears[i]: attach(hoopring(.2), e)
    return p


def hoopring(r):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * .2, major_segments=26, minor_segments=8, rotation=(0, PI / 2, 0))
    o = bpy.context.object; o.data.materials.append(M("#ffcf3a", .15, .25))
    for c_ in list(o.users_collection): c_.objects.unlink(o)
    CUR[0].objects.link(o); return o


GREEN = {"#8d4fe8": "#59c23a", "#6d32c9": "#2f8f3c", "#3b1a78": "#1d5a2c", "#c9a2ff": "#c8f59a", "#fff36a": "#ffffff", "#f4f4f4": "#f4f4f4"}
def beast(loc, yaw=PI, scale=6.0, shoes=True):
    """The monster of this story: green, and he keeps his shoes on."""
    p = monster(loc, yaw, scale); old = {m: k for k, m in MATS.items()}
    for o in p.root.children_recursive:
        for sl in getattr(o, "material_slots", []):
            k = old.get(sl.material)
            if k and k[0] in GREEN: sl.material = M(GREEN[k[0]], k[1], k[2], k[3], k[4], GREEN.get(k[5], k[5]), k[6])
    p.shoes = []
    for i in (0, 1):
        e = _empty((0, .12, -.95), p.J[f"k{i}"]); p.shoes.append(e)
        if shoes: shoe(e)
    return p


def shoe(e, s=1.0):
    A = lambda o: attach(o, e); A(box((0, .16, .02), (1.2, 1.75, .5), M("#e8402f", .5), bevel=.14)); A(box((0, .16, -.22), (1.26, 1.85, .16), M("#ffffff", .5), bevel=.05)); A(box((0, .05, .42), (1.08, 1.1, .5), M("#e8402f", .5), bevel=.12))
    for q in range(3): A(box((0, .42 + q * .2, .3 - q * .02), (.7, .08, .08), M("#ffffff", .5), bevel=.02))
    for q in range(6): A(blob((math.cos(q) * .55, .16 + math.sin(q) * .85, -.24), .17, M("#5a3a20", .95), q, .25))
    e.scale = (s,) * 3; return e


# ---------- things
def broccoli(c, s=1.0, parent=None):
    e = _empty(c, parent); e.scale = (s,) * 3; attach(cyl((0, 0, .3), .22, .8, M("#a8d66a", .7), 12, .3), e); G_ = M("#2f9a3c", .85, kind="noise", scale=9, color2="#1f7a2e", bump=.9)
    for k in range(7): attach(blob((math.cos(k) * .38 * (k > 0), math.sin(k) * .38 * (k > 0), .86 + .22 * (k == 0)), .36, G_, k, .3), e)
    return e


def burger(c, s=1.0):
    e = _empty(c, None); e.scale = (s,) * 3; A = lambda o: attach(o, e)
    for z, r, h, col in ((0, .9, .3, "#e0a04a"), (.26, .95, .2, "#6b3a1e"), (.42, .98, .08, "#ffc93a"), (.54, .9, .2, "#e0a04a"), (.76, .95, .2, "#6b3a1e"), (.92, 1.0, .1, "#5fc23a")): A(cyl((0, 0, z), r, h, M(col, .6), 28))
    b = blob((0, 0, 1.0), .92, M("#e0a04a", .5), 0, .02, .62); A(b)
    for k in range(14): A(blob((math.cos(k * 2.4) * .16 * k ** .5 * 1.1, math.sin(k * 2.4) * .16 * k ** .5 * 1.1, 1.0 + .57 * math.sqrt(max(.05, 1 - (.0375 * k)))), .05, M("#fff3d0", .6), k, 0, .6))
    return e


def bus(c, yaw=0, s=1.0):
    e = _empty(c, None); e.rotation_euler.z = yaw; e.scale = (s,) * 3; A = lambda o: attach(o, e); Y = M("#ffc21f", .4)
    A(box((0, 0, 2.2), (9, 3.4, 3.2), Y, bevel=.35)); A(box((5.1, 0, 1.6), (1.8, 3.1, 1.9), Y, bevel=.3)); A(box((0, 0, 1.5), (9.06, 3.46, .22), M("#17171c", .5), bevel=0)); text("SCHOOL BUS", (0, -1.76, 2.0), .62, "#17171c").parent = e
    for x in (-3.4, -1.7, 0, 1.7, 3.4): A(box((x, 0, 2.95), (1.25, 3.46, .95), M("#bfe6ff", .1), bevel=.05))
    for x in (-3, 3.4):
        for y in (-1.6, 1.6): A(cyl((x, y, .7), .75, .5, M("#17171c", .6), 20, rot=(PI / 2, 0, 0)))
    return e


def building(c, w, d, h, col, label, lab="#ffffff", size=2.0, s=1.0):
    e = _empty(c, None); e.scale = (s,) * 3; A = lambda o: attach(o, e); A(box((0, 0, h / 2), (w, d, h), M(col, .8, kind="brick", scale=.6, color2="#e9a08a" if col == "#c2513d" else col, bump=.25))); A(box((0, 0, h + .3), (w + 1, d + 1, .7), M("#ffffff", .5)))
    A(box((0, -d / 2 - .1, 2.2), (3.4, .3, 4.4), M("#24406a", .3))); A(box((0, -d / 2 - .15, h - 1.7), (len(label) * size * .8, .3, size * 1.5), M("#1f4fb8", .5))); text(label, (0, -d / 2 - .36, h - 1.7), size, lab).parent = e
    for x in (-w * .33, w * .33):
        for z in ([h * .32] if h < 9 else [h * .24, h * .56]): A(box((x, -d / 2 - .1, z), (w * .18, .3, h * .16), M("#5fb4e8", .1)))
    return e


def mudstep(c, yaw=0, s=1.0):
    e = _empty(c, None); e.rotation_euler.z = yaw; e.scale = (s, s, 1); D = M("#5a3a20", .95, kind="noise", scale=5, color2="#432a15", bump=.5)
    b = blob((0, .35, 0), 1, D, 3, .15); b.scale = (.55, .75, .05); attach(b, e); b = blob((0, -.75, 0), 1, D, 5, .15); b.scale = (.42, .42, .05); attach(b, e); return e


def mop(c, par=None):
    e = _empty(c, par); attach(cyl((0, 0, 2.6), .09, 5.2, M("#d9a45a", .6), 10), e); attach(box((0, 0, .15), (1.0, .3, .22), M("#e8402f", .5)), e)
    for k in range(16): attach(cyl((-.5 + (k % 8) * .14, -.12 + .24 * (k // 8), -.25), .07, .75, M("#f4f1e4", .9), 6, .05, ((k // 8 - .5) * -.5, (k % 8 - 3.5) * -.12, 0)), e)
    return e


def kitchen(shine=True, roof=False):
    """Mom's kitchen. No ceiling: the monster took it."""
    day(); box((0, 2, -.3), (24, 22, .5), M("#ffffff", .06 if shine else .3), bevel=0)
    for x in range(12):
        for y in range(11):
            if (x + y) % 2: box((-11 + x * 2, -8 + y * 2, -.04), (2, 2, .03), M("#8fd8e8", .06 if shine else .3), bevel=0)
    W_ = M("#ffe9a8", .8); box((0, 13, 3.6), (24, .5, 7.8), W_); 
    for s in (-1, 1): box((s * 12, 2, 3.6), (.5, 22, 7.8), M("#ffdf8f", .8))
    if not roof:
        for k in range(12): box((-11 + k * 2, 13, 7.6 + .5 * math.sin(k * 2.3)), (2.0, .6, .9), W_, (0, .3 * math.sin(k * 5), 0), .03)          # broken edge
    C_, T_ = M("#ff8a5c", .5), M("#ffffff", .3)
    for x in (-8.2, -5.4, -2.6, 5.4): box((x, 11.4, 1.6), (2.7, 2.4, 3.2), C_, bevel=.08); box((x, 10.15, 1.7), (2.1, .1, 2.2), M("#ffb08c", .5), bevel=.04)
    box((-5.4, 11.3, 3.35), (8.6, 2.8, .3), T_); box((5.4, 11.3, 3.35), (3, 2.8, .3), T_)
    box((1.4, 11.3, 1.7), (3.2, 2.5, 3.4), M("#e9eef3", .25), bevel=.1); box((1.4, 10.0, 1.6), (2.4, .1, 1.7), M("#22262f", .1), bevel=.05)
    for x in (.7, 2.1): cyl((x, 11.0, 3.45), .5, .08, M("#22262f", .4), 20)
    box((9.4, 11.2, 4.0), (3.4, 2.6, 8.0), M("#7fd8c8", .25), bevel=.2); box((8.2, 9.8, 5.2), (.15, .2, 1.8), CHROME(), bevel=.04)
    box((-5.4, 12.6, 5.9), (4.6, .2, 2.6), T_); box((-5.4, 12.5, 5.9), (4.1, .1, 2.1), M("#7fd0ff", .1), bevel=0)


def sparkles(n, xr, yr, z=.4):
    for k in range(n):
        x, y = rng.uniform(*xr), rng.uniform(*yr); e = _empty((x, y, z + rng.uniform(0, .5)), None); ph = rng.uniform(0, 1)
        for r_ in (0, PI / 2): attach(box((0, 0, 0), (.08, .03, .75), M("#ffffff", .3, 2.5), (0, r_, 0), 0), e)
        ANIM.append(lambda t, u, e=e, ph=ph: setattr(e, "scale", (max(.001, math.sin((t * 1.4 + ph) * PI) ** 2),) * 3))


def storm():
    redsky(3.4)


GRUMP = dict(ao0=.35, ao1=.35, el0=2.0, el1=2.0, af0=.35, af1=.35)      # hands on hips
POINT = dict(af1=1.55, el1=.1, ao1=.05)
def crowdkids(ys=(4, 7), n=8, mood="ok"):
    out = []
    for k in range(n): out.append(T(k, (-7 + (k % 4) * 4.7 + (k // 4) * 1.2, ys[k // 4], 0), PI + rng.uniform(-.2, .2), mood=mood, scale=.8 if k % 2 else 1))
    return out


# ---------- what moms say
def opening():
    """Leo tells the story, with the moms behind him."""
    day(); street(); l = leo((-.8, -1.0, 0)); talk(l); keys(l, [(0, dict(ao0=.2, ao1=.2)), (.35, dict(af0=1.2, el0=.9, ao0=.5, hroll=.06)), (.9, dict(af0=.6, el0=1.2)), (1.3, dict(af1=1.4, el1=.6, ao1=.6, hroll=-.06, hyaw=-.15)), (1.9, dict(af1=.7, el1=1.0, hyaw=0)), (2.3, dict(hpitch=.08))])
    m = mama((1.8, 2.4, 0), PI, "mad"); aura(m, "#ff8fd0", 22); keys(m, [(0, GRUMP), (.9, dict(GRUMP, hroll=.08)), (1.8, dict(GRUMP, hroll=-.05))])
    for k in range(4):
        x, y = (-4.4, 5.4, -6.6, 8)[k], (5, 6, 9, 10)[k]; q = mama((x, y, 0), PI, "ok", ("#ff7f50", "#8a6be0", "#3fae5a", "#e0559a")[k], ("#1c1416", "#a8562a", "#e0b860", "#3a2618")[k], ("#8a5a3c", "#f0bd94", "#c98f66", "#6a4430")[k], apron=k % 2); keys(q, [(0, GRUMP), (1, dict(GRUMP, hroll=.1)), (2, dict(GRUMP, hroll=-.1))])
    camera((-.5, -9.4, 3.6), (.1, 0, 4.4), 23); PUSH[0] = .2


def literally():
    """Raining cats and dogs. Really."""
    day(); street(); l = leo((-1.2, -1.2, 0)); talk(l); keys(l, [(0, dict(af1=2.6, el1=.2)), (.4, dict(af1=2.75, hpitch=.1, hroll=.06)), (.9, dict(af1=2.6, hpitch=0))]); m = mama((1.7, 2.0, 0), PI, "mad"); keys(m, [(0, GRUMP), (1, dict(GRUMP, hroll=.08))])
    for k in range(20):
        d = dog((0, 0, 0)); d.scale = (.62,) * 3
        if k % 2:
            for o in d.children:
                for sl in o.material_slots:
                    if sl.material == M("#c98a4b", .85): sl.material = M(("#8f98a8", "#f2a14a", "#3a3a46")[k % 3], .85)
        x, y, h, v = -7 + (k * 3.7) % 14.5, -1 + (k * 2.3) % 11, 5 + (k * 5.1) % 26, 13; w = rng.uniform(-3, 3)
        def fn(t, u, d=d, x=x, y=y, h=h, w=w):
            z = h - v * t; d.location = (x, y, max(.0, z) + (.9 * abs(math.sin(t * 7 + x)) if z < 0 else 0)); d.rotation_euler = (0 if z < 0 else w * z * .1, 0, PI + x)
        ANIM.append(fn)
    x = text("RAINING CATS AND DOGS", (0, 1, 8.7), .62, "#ffe04a", emit=.5); grow(x, .1); camera((-.4, -10.5, 3.4), (0, 1, 5.2), 21)


def uglyface(p, keep=False):
    """Cross-eyed, tongue out, mouth sideways."""
    for o in list(p.head.children):
        if not keep and abs(o.location.y - .61) < .03 and o.location.z < -.2: bpy.data.objects.remove(o)
    e = _empty((0, 0, 0), p.head); A = lambda o: attach(o, e)
    for s in (-1, 1): A(cyl((s * .3, .66, .08), .25, .05, M("#ffffff", .3), 24, rot=(-PI / 2, 0, 0))); A(cyl((s * .15, .7, .02 + .06 * s), .1, .05, M("#1a1218", .3), 16, rot=(-PI / 2, 0, 0)))
    A(box((.08, .64, -.34), (.75, .08, .26), M("#4a0f1a", .4), (0, .25, 0), .06)); A(box((.2, .72, -.56), (.3, .14, .5), M("#ff6f88", .5), (0, .1, 0), .1)); A(box((0, .62, .42), (1.0, .08, .1), M("#5a2d18", .7), (0, .3, 0), .02))
    return e


def tyler(loc, yaw=PI, ugly=True, **k):
    p = dancer(loc, yaw, "#ff9b2f", "#4a3a6a", "#f0bd94", "#e0b04a", 0, "ok", scale=.8, **k); p.face = uglyface(p) if ugly else None; return p


def tylerface():
    day(); street(); t = tyler((-1.5, 0, 0), PI + .1); keys(t, [(0, dict(ao0=.9, ao1=.9, el0=2.1, el1=2.1, af0=.9, af1=.9)), (.4, dict(hroll=.2)), (.8, dict(hroll=-.2)), (1.2, dict(hroll=.2)), (1.6, dict(hroll=-.15)), (2.2, dict(hroll=.1))])
    m = mama((2.0, 1.0, 0), PI + .5, "mad", "#8a6be0", "#e0b04a"); talk(m, "quote"); keys(m, [(0, GRUMP), (.9, dict(POINT, ao0=.35, el0=2, af0=.35)), (1.4, dict(af1=1.35, el1=.4)), (1.8, dict(af1=1.6, el1=.1))]); camera((-.2, -10.8, 3.8), (.35, 0, 4.0), 23)


def tylerstuck():
    day(); street(); t = tyler((0, 0, 0)); keys(t, [(0, dict(ao0=.1, ao1=.1)), (.7, dict(pitch=-.08, hpitch=-.05))]); box((0, 1.6, 6.9), (6.6, .2, 2.0), M("#ffffff", .5)); text("STUCK SINCE", (0, 1.45, 7.35), .72, "#17191f"); text("2019", (0, 1.45, 6.5), .85, "#e8402f"); camera((-.3, -8.6, 3.8), (0, 0, 4.6), 22); PUSH[0] = .25


def ground():
    day(); box((0, 40, -.25), (200, 200, .5), M("#5fc24d", .9, kind="noise", scale=1.2, color2="#7bd95f", bump=.4), bevel=0)
    for k in range(6): inst(protos()[0][k], (-40 + k * 16, 36, 0), PI); inst(protos.t[k % 2], (-34 + k * 14, 24, 0), k, 1)
    for k in range(18): box((-17 + k * 2, 12, 1.2), (1.5, .25, 2.4), M("#ffffff", .5), bevel=.1)


def marcus(loc, depth=2.6, **k):
    p = dancer(loc, PI, "#3fae5a", "#3a2f2a", "#8a5a3c", "#1c1416", 0, "scared", scale=.85, **k); p.root.location.z = -depth; D = M("#6b4526", .95, kind="noise", scale=4, color2="#4f3018", bump=.7)
    for q in range(16): a = q * PI / 8; blob((loc[0] + math.cos(a) * 1.75, loc[1] + math.sin(a) * 1.4, .1), rng.uniform(.4, .62), D, q, .3)
    cyl((loc[0], loc[1], .02), 1.7, .1, D, 24); return p


def grounded():
    ground(); p = marcus((-1.2, 0, 0), 0); r0 = p.root.location.copy(); ANIM.append(lambda t, u: setattr(p.root, "location", r0 + Vector((0, 0, -2.6 * IN(t, 1.05, .22))))); keys(p, [(0, dict(ao0=.2, ao1=.2)), (1.0, dict(ao0=.2, ao1=.2)), (1.2, dict(ao0=1.5, ao1=1.5))])
    m = mama((2.2, 1.0, 0), PI + .5, "mad", "#ff7f50", "#1c1416", "#8a5a3c"); talk(m, "quote"); keys(m, [(0, GRUMP), (.8, dict(POINT)), (1.1, dict(af1=1.0, el1=.2)), (1.5, dict(af1=1.2))]); quake(.12, 1.1, 1.35); camera((-.1, -11.2, 3.8), (.5, 0, 3.6), 22)


def watering():
    ground(); p = marcus((-.9, 0, 0)); keys(p, [(0, dict(ao0=1.3, ao1=1.3, el0=.4, el1=.4)), (.8, dict(hpitch=.2, hroll=.1)), (1.6, dict(hroll=-.1))]); l = leo((2.3, .3, 0), PI + .95); talk(l); keys(l, [(0, dict(af0=1.3, el0=.5, af1=.4)), (.4, dict(af0=1.5, pitch=-.1)), (2, dict(af0=1.45))])
    c = _empty((0, .55, -1.2), l.J["e0"]); c.rotation_euler = (-1.9, 0, 0); attach(cyl((0, 0, 0), .5, .8, M("#33b6c9", .3), 20), c); attach(cyl((0, .8, .2), .09, 1.1, M("#33b6c9", .3), 10, .16, (-1.0, 0, 0)), c)
    for k in range(26):
        d = blob((0, 0, 0), .07, M("#7fd0ff", .05, .3), k, 0, 1.6); b0 = Vector((.55 + rng.uniform(-.25, .25), .1 + rng.uniform(-.2, .2), 3.6)); hop(d, b0, (-1.9 + rng.uniform(-.5, .5), 0, .8), .62, k / 26, 14)
    x = text("PLEASE WATER", (-1.9, 2.2, 4.2), .33, "#17191f"); box((-1.9, 2.3, 4.2), (3.1, .15, .8), M("#ffe9b8", .7)); cyl((-1.9, 2.4, 2.0), .1, 4, M("#8a5a34", .7), 8); camera((0, -10.6, 3.4), (.4, 0, 2.7), 22)


def moneytree(full=True):
    ground(); t = _empty((2.4, 4, 0), None); attach(cyl((0, 0, 3), .6, 6, M("#51301f", .8, kind="noise", scale=4, color2="#38201a"), 12, .35), t); r = random.Random(2)
    for a, h in ((.4, 5.2), (1.7, 5.6), (2.9, 5.0), (4.1, 5.8), (5.3, 5.3)): attach(cyl((math.cos(a) * 1.2, math.sin(a) * 1.0, h + .7), .16, 3.2, M("#51301f", .8), 8, .08, (-math.sin(a) * .9, math.cos(a) * .9, 0)), t)
    for k in range(120):
        a, q, z = r.uniform(0, 6.3), r.random() ** .5 * 3.1, r.uniform(5.4, 10.2); c = Vector((2.4 + math.cos(a) * q, 4 + math.sin(a) * q * .8, z)); ro = [r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, 6)]; b = bill(c, ro, 1.0); d0 = r.uniform(0, .35)
        if full: ANIM.append(lambda t_, u, b=b, c=c, ro=ro, d0=d0: (setattr(b, "location", (c.x + .4 * math.sin(t_ * 5 + c.z) * IN(t_, 1.5 + d0, .2), c.y, max(.1, c.z - 9 * max(0, t_ - 1.5 - d0)))), setattr(b, "rotation_euler", (ro[0] + (3 * (t_ - 1.5 - d0) if t_ > 1.5 + d0 and c.z - 9 * (t_ - 1.5 - d0) > .1 else 0), ro[1], ro[2]))))
        elif k % 15: b.scale = (.001,) * 3
        else: b.location = (c.x, c.y - 2.5, .1); b.rotation_euler = (0, 0, ro[2])


def moneytalk():
    moneytree(); g = mama((-2.0, .4, 0), PI - .3, "mad", "#8a6be0", "#d9d2e6"); talk(g, "quote"); keys(g, [(0, GRUMP), (.9, dict(af0=1.5, el0=.3, ao0=.5)), (1.4, dict(af0=1.7, ao0=.7)), (2.0, dict(af0=1.3))]); t = teacher((.6, 1.8, 0), PI, mood="scared"); t.root.scale = (.85,) * 3; keys(t, [(0, dict(ao0=.3)), (1.6, dict(ao0=.3, ao1=.3)), (1.9, dict(ao0=.9, ao1=.9, el0=2.1, el1=2.1, af0=.7, af1=.7))]); camera((-.6, -10.8, 4.0), (.3, 1, 5.0), 20)


def treesad():
    moneytree(False); t = teacher((-1.5, .4, 0), PI, mood="scared"); keys(t, [(0, dict(hpitch=-.2)), (.6, dict(ao1=.4, af1=2.0, el1=.2, hyaw=-.3)), (1.4, dict(af1=.2, hpitch=-.35, pitch=-.12))]); box((2.4, 1.4, 2.5), (3.4, .2, 1.4), M("#ffffff", .5)); text("R.I.P.", (2.4, 1.26, 2.8), .55, "#17191f"); text("MONEY TREE", (2.4, 1.26, 2.2), .42, "#3f9d4d"); cyl((2.4, 1.5, 1), .1, 2, M("#8a5a34", .7), 8); camera((-.2, -11, 4.0), (.6, 1, 4.9), 20)


def diner():
    room(18, 18, 12, wall="#ffd23f", floor="#e8e2da"); box((0, 8.4, 8.2), (13, .3, 2.2), M("#d8261c", .4)); text("McDONALD'S", (0, 8.2, 8.2), 1.05, "#ffffff"); box((0, 6.4, 1.9), (15, 1.8, 3.8), M("#d8261c", .4), bevel=.1); box((0, 6.3, 3.9), (15.4, 2.2, .25), M("#ffffff", .3))
    box((0, -.9, 2.35), (5.4, 2.2, .25), M("#ffffff", .3), bevel=.1); cyl((0, -.9, 1.1), .25, 2.3, CHROME(), 12)


def mcd():
    diner(); l = leo((-1.2, 1.1, .55)); talk(l); b = burger((-1.2, -.9, 2.65), .62); keys(l, [(0, dict(af0=1.1, af1=1.1, el0=.5, el1=.5)), (.5, dict(af0=1.7, af1=1.7, ao0=.4, ao1=.4)), (1.0, dict(af0=1.2, af1=1.2, hroll=.1)), (1.6, dict(hyaw=-.4, hroll=0))]); m = mama((1.7, 1.2, 0)); keys(m, [(0, GRUMP), (1.2, dict(GRUMP, hyaw=.4, hpitch=-.1))]); camera((-.3, -9.6, 5.4), (.25, 1, 4.6), 22)


def foodhome():
    diner(); m = mama((0, 1.0, 0), PI, "mad"); talk(m, "quote"); aura(m, "#ff8fd0", 20); keys(m, [(0, GRUMP), (.35, dict(GRUMP, hroll=.1)), (.7, dict(af1=1.5, el1=.4, hroll=0, hpitch=-.05)), (1.1, dict(af1=1.2, el1=1.0))]); camera((-.3, -5.0, 5.0), (0, 1, 5.1), 24); PUSH[0] = .35


def turned():
    diner(); l = leo((0, 1.1, .55), mood="scared"); b = burger((0, -1.0, 2.6), .85); v = broccoli((0, -1.0, 2.5), 1.3); keys(l, [(0, dict(af0=1.2, af1=1.2, el0=.4, el1=.4)), (.45, dict(af0=2.3, af1=2.3, ao0=.5, ao1=.5, el0=.9, el1=.9)), (1.2, dict(af0=1.0, af1=1.0, ao0=.4, ao1=.4, el0=1.8, el1=1.8, hpitch=-.2)), (1.8, dict(hroll=.12))])
    ANIM.append(lambda t, u: (setattr(b, "scale", (.85 if t < .3 else .001,) * 3), setattr(v, "scale", (max(.001, 1.3 * IN(t, .3, .15) * (1 + .25 * math.sin(IN(t, .3, .35) * PI))),) * 3)))
    for k in range(12): s = blob((0, 0, 0), .3, M("#ffffff", 1, .3), k, .1); a = k * .52; ANIM.append(lambda t, u, s=s, a=a: (setattr(s, "location", (math.cos(a) * 1.9 * IN(t, .28, .4), -1.0, 3.0 + math.sin(a) * 1.5 * IN(t, .28, .4))), setattr(s, "scale", (max(.001, .9 * IN(t, .28, .08) * (1 - IN(t, .4, .4))),) * 3)))
    camera((-.3, -6.6, 5.0), (0, 0, 4.1), 24); quake(.1, .3, .5)


# ---------- Leo
def me():
    ground(); l = leo((0, 0, 0)); talk(l); keys(l, [(0, dict(ao0=.2, ao1=.2)), (.4, dict(ao0=1.3, af0=1.4, el0=1.2)), (.8, dict(ao0=1.5, af0=1.4, el0=.9)), (1.2, dict(ao0=1.3, el0=1.3)), (1.7, dict(af0=.3, el0=.5, ao0=.3))]); camera((-.4, -7.2, 3.6), (0, 0, 3.7), 24)


def power():
    day(); street(); m = mama((0, 0, 0)); aura(m, "#ffd23f", 40); keys(m, [(0, GRUMP), (.8, dict(GRUMP, hpitch=.1)), (1.6, dict(GRUMP, hroll=.06))]); x = text("MOST POWERFUL MOM", (0, 1.4, 8.3), .68, "#ffe04a", emit=.5); grow(x, .5)
    for k in range(6): q = T(k, (-6.5 + k * 2.6, 5 + (k % 2), 0), PI); keys(q, [(0, dict(ao0=.2)), (.3 + k * .08, dict(pitch=-.7, hpitch=-.2, af0=2.6, af1=2.6)), (.8 + k * .08, dict(pitch=-.1, af0=2.2, af1=2.2)), (1.3 + k * .08, dict(pitch=-.7))])
    camera((-.8, -8.6, 1.6), (0, 0, 5.1), 21); PUSH[0] = .2


def losehead():
    ground(); l = leo((-1.5, 0, 0), mood="scared"); talk(l); keys(l, [(0, dict(ao0=.4, ao1=.4, el0=1, el1=1)), (.7, dict(ao0=-.1, ao1=-.1, af0=2.2, af1=2.2, el0=1.2, el1=1.2)), (1.1, dict(z=-.05, hroll=.1)), (1.5, dict(hroll=-.1))]); m = mama((1.9, .8, 0), PI + .5, "mad"); keys(m, [(0, GRUMP), (.6, dict(POINT)), (1.0, dict(af1=1.2, el1=.5)), (1.4, dict(af1=1.6, el1=.1))]); camera((-.1, -10.6, 3.8), (.35, 0, 4.0), 23)


def careful():
    """Helmet, tape, neck brace."""
    ground(); l = leo((0, 0, 0)); talk(l); b = blob((0, -.05, .55), 1, M("#ffcf2f", .25), 1, .01); b.scale, b.parent = (1.06, 1.06, .78), l.head; cyl((0, -.05, .42), 1.1, .14, M("#ffcf2f", .25), 28, parent=l.head); cyl((0, 0, -.72), .74, .5, M("#ffffff", .8), 24, parent=l.head)
    for s in (-1, 1): box((s * .72, .05, -.35), (.1, .5, 1.5), M("#b9c2cc", .3), (0, s * .1, 0), .02, l.head)
    keys(l, [(0, dict(ao0=.9, ao1=.9, el0=.3, el1=.3)), (.35, dict(lf0=.4, kn0=.6, lean=.05)), (.7, dict(lf0=0, kn0=.1, lf1=.4, kn1=.6, lean=-.05)), (1.05, dict(lf1=0, kn1=.1, lf0=.4, kn0=.6, lean=.05)), (1.4, dict(lf0=0, kn0=.1))]); x = text("DAYS WITH HEAD: 3,285", (0, 1.0, 6.6), .4, "#ffffff"); box((0, 1.1, 6.6), (7.2, .2, 1.1), M("#3f9d4d", .5)); camera((-.3, -8.4, 3.6), (0, 0, 4.2), 22)


# ---------- three
def mystery():
    K.DAY = False; world("#0b0820", "#2a1a4a", .5, False); box((0, 20, -.25), (80, 80, .5), M("#2a2350", .35), bevel=0); light((0, -6, 12), "#ffe9b0", 4200, 1); light((0, 9, 9), "#ff4bd0", 5200, 1); light((-8, 2, 6), "#6a7cff", 1700, 1)
    q = text("3", (0, 7, 6.2), 8.5, "#ff3fa4", emit=.9, depth=.4)
    for k in range(9):
        cyl((-4.8 + k * 1.2, 4.6, 5.4), .13, 10.8, M("#8b9aa0", .3), 12)
    box((0, 4.3, 2.2), (6.6, .2, 1.3), M("#ffd23f", .5)); text("NEVER SEEN", (0, 4.15, 2.2), .78, "#17191f")
    for k in range(5): p = T(k, (-4.4 + k * 2.2, -.5 + (k % 2) * .8, 0), 0, scale=.75); keys(p, [(0, dict(hpitch=.3)), (.7, dict(hpitch=.35, hroll=.1 * (-1) ** k)), (1.5, dict(hroll=0, pitch=.05))])
    ANIM.append(lambda t, u: setattr(q, "scale", (1 + .05 * math.sin(t * 6),) * 3)); camera((-.5, -10.5, 3.6), (0, 5, 5.6), 21)


def count():
    """ONE... TWO..."""
    day(); street(); m = mama((0, 0, 0), PI, "mad"); talk(m, "quote"); aura(m, "#ff5b3a", 30); w2 = next((l["t0"] for l in _lines() if l["text"].startswith('"TWO...')), TS + .8) - TS
    keys(m, [(0, dict(GRUMP, af1=2.6, el1=.2)), (.3, dict(af1=2.75)), (w2, dict(af1=2.5)), (w2 + .2, dict(af1=2.8, hpitch=-.08))]); a, b = text("1", (-2.6, .6, 7.6), 2.2, "#ffe04a", emit=.6), text("2", (2.6, .6, 7.6), 2.2, "#ff8a2a", emit=.6); grow(a, .1); grow(b, w2); camera((-.3, -7.4, 3.8), (0, 0, 5.2), 23); PUSH[0] = .25


def runaway():
    day(); street()
    for k in range(9): run(T(k, (-5 + (k % 5) * 2.5, 15 - .9 * k, 0), PI, mood="scared", scale=.78), k, 6.5, (0, -1, 0))
    m = mama((0, 19, 0), PI, "mad", s=1.7); aura(m, "#ff5b3a", 30); keys(m, [(0, dict(GRUMP, af1=2.7, el1=.2)), (1, dict(af1=2.5)), (1.5, dict(af1=2.8))]); camera((-.8, -12, 3.0), (0, 6, 4.8), 22)


def lab():
    room(18, 18, 12, wall="#d8e8f2", floor="#c9d3de"); box((0, 8.5, 6.6), (11, .2, 5), M("#1f4fb8", .4)); text("OPERATION:", (0, 8.3, 8.0), .85, "#ffffff"); text("GET TO THREE", (0, 8.3, 6.6), 1.05, "#ffe04a"); m = mama((0, 6.0, 0), PI, "mad"); keys(m, [(0, dict(GRUMP, af1=2.7, el1=.2)), (.8, dict(af1=2.8))])
    for k, x in enumerate((-2.2, 2.2)):
        p = dancer((x, 1.4, 0), PI + (.35 if x > 0 else -.35), "#ffffff", "#4a5568", ("#8a5a3c", "#f0bd94")[k], ("#1c1416", "#d9d2e6")[k], mood="scared")
        for s in (-1, 1): cyl((s * .3, .68, .06), .26, .06, M("#33b6c9", .1), 20, rot=(-PI / 2, 0, 0), parent=p.head)
        keys(p, [(0, dict(af0=1.1, el0=1.2)), (.4, dict(af0=1.2, hyaw=.3)), (.8, dict(af0=2.6, af1=2.6, el0=.4, el1=.4, ao0=.3, ao1=.3, z=.2)), (1.0, dict(z=0))])
    camera((-.3, -10.4, 5.0), (0, 4, 5.4), 21)


def cleaning():
    room(16, 16, 12, wall="#a9c8ff", floor="#c98a55"); box((-4.6, 5.4, 1.3), (4.4, 4.4, 1.6), M("#e8402f", .7), bevel=.2); box((-4.6, 7.4, 2.5), (4.4, .4, 3.2), M("#b9753f", .5)); box((-4.6, 6.7, 2.4), (2.6, 1.2, .6), M("#ffffff", .8), bevel=.2); text("MY ROOM", (1.8, 7.6, 8.4), 1.0, "#1f4fb8")
    for k, x in enumerate((-1.7, 1.7)):
        p = dancer((x, 1.2 + k, 0), PI + (.3 - .6 * k), "#ffffff", "#4a5568", ("#8a5a3c", "#f0bd94")[k], ("#1c1416", "#d9d2e6")[k], mood="scared")
        keys(p, [(j * .17, dict(af0=.9 + .35 * (j % 2), af1=.9 + .35 * (j % 2), el0=.8, el1=.8, pitch=-.2, lean=.12 * (-1) ** j)) for j in range(14)]); b = mop((0, 1.5, -1.9), p.hip); ANIM.append(lambda t, u, b=b: setattr(b, "rotation_euler", (.25 + .2 * math.sin(t * 18), 0, 0)))
    for k in range(8): box((4 + rng.uniform(-1, 1), 5 + rng.uniform(-1, 1), .3 + k * .32), (1.6, 1.2, .28), M(CROWD[k % 6][0], .8), (0, 0, rng.uniform(-.3, .3)), .08)
    sparkles(12, (-5, 5), (-2, 5)); camera((-.3, -9.8, 5.0), (0, 3, 4.4), 21)


# ---------- the monster
def climb():
    storm(); street(); building((0, 26, 0), 30, 12, 15, "#c2513d", "SCHOOL", size=3.0); m = beast((0, 42, 0), PI, 5.6); r0 = m.root.location.copy(); m.open = .8; keys(m, [(0, dict(z=-1.2, af0=2.6, af1=2.6, ao0=.2, ao1=.2)), (.7, dict(z=0, af0=1.7, af1=1.7, el0=.3, el1=.3, pitch=-.15)), (1.4, dict(z=.5, lf0=1.4, kn0=1.0, pitch=-.3)), (2.2, dict(z=.7, pitch=-.35))])
    ANIM.append(lambda t, u: setattr(m.root, "location", r0 + Vector((0, -5 * IN(t, .7, 1.4), 0))))
    for k in range(6): run(T(k, (-6 + k * 2.4, 6 - (k % 2) * 3, 0), PI, mood="scared", scale=.85), k, 5, (0, -1, 0))
    camera((-2.4, -15, 3.0), (0, 24, 15.5), 17); quake(.18, .6, 1.0); quake(.18, 1.5, 1.8)


def eat(o, s0, a, b):
    storm(); m = beast((0, 0, 0), PI, 5.0); keys(m, [(0, dict(hpitch=.12, ao0=.8, ao1=.8, el0=1.6, el1=1.6)), (.55, dict(hpitch=.2)), (.7, dict(hpitch=-.05)), (.9, dict(hpitch=.04))]); A, B = Vector(a), Vector(b)
    def fn(t, u):
        q = min(1, t / .55); o.location = A.lerp(B, q) + Vector((0, 0, 4 * q * (1 - q))); o.rotation_euler = (0, 2.4 * q, .5 * q); o.scale = (max(.001, s0 * (1 - .45 * q)) if t < .56 else .001,) * 3
    ANIM.append(fn); m.open = lambda t: 1.9 if t < .52 else .12 + .5 * max(0, math.sin((t - .55) * 17)) * (t < 1.3); camera((-3, -23, 21.5), (0, 0, 22.9), 24); quake(.12, .55, .75)


def eatbus(): eat(bus((0, 0, 0)), .62, (-4.4, -9.6, 23.5), (0, -2.8, 20.0))
def eatgym(): eat(building((0, 0, 0), 8, 5, 6, "#c2513d", "GYM", size=1.5), .62, (4.0, -9.6, 22.5), (0, -2.8, 19.6))


def tank(c, yaw=0):
    e = _empty(c, None); e.rotation_euler.z = yaw; G_, D = M("#5f7a3a", .6), M("#2f3a24", .6); A = lambda o: attach(o, e)
    for s in (-1, 1): A(box((s * 1.7, 0, .8), (1, 6, 1.5), D, bevel=.4))
    A(box((0, 0, 1.5), (3, 5.4, 1.2), G_, bevel=.2)); A(cyl((0, -.2, 2.6), 1.4, 1.2, G_, 20, 1.2)); A(cyl((0, 2.6, 3.4), .22, 4.4, G_, 14, rot=(-1.25, 0, 0))); return e


def army():
    storm(); street(); m = beast((0, 38, 0), PI, 5.6); m.open = .15; keys(m, [(0, dict(ao0=.2, ao1=.2)), (.8, dict(hroll=.1)), (1.4, dict(hroll=-.05))])
    for k, x in enumerate((-5.4, 0, 5.4)): tank((x, 2 + 2 * (k % 2), 0), -.0 - x * .02)
    for k in range(16):
        x, t0 = (-5.4, 0, 5.4)[k % 3], (k * .115) % 1.7; b = blob((0, 0, 0), .5, M("#ffd23f", .3, 4), k, 0); f = blob((0, 0, 0), 1.0, M(("#ff8a2a", "#ffd23f", "#ffffff")[k % 3], .5, 3), k, .35); hx, hz = rng.uniform(-4, 4), rng.uniform(12, 25); A, B = Vector((x, 7, 5)), Vector((hx, 33, hz))
        def fn(t, u, b=b, f=f, A=A, B=B, t0=t0):
            q = (t - t0) / .28; b.location = A.lerp(B, min(1, max(0, q))); b.scale = (.5 if 0 < q < 1 else .001,) * 3; f.location = B; e_ = (t - t0 - .28) / .35; f.scale = (2.4 * math.sin(PI * e_) if 0 < e_ < 1 else .001,) * 3
        ANIM.append(fn)
    camera((-2, -13, 3.6), (0, 26, 14), 18); quake(.14)


def nothing():
    storm(); m = beast((0, 0, 0), PI, 5.0); camera((-2.6, -25, 21.4), (0, 0, 22.2), 24); m.open = .1; keys(m, [(0, dict(hroll=0, ao0=.3, ao1=.3)), (.35, dict(hroll=.2, hpitch=-.05))])
    for b in m.brow: b.rotation_euler.y = 0
    for k in range(6): s = blob((rng.uniform(-6, 6), -4, 17 + k * 2), 1, M("#c9c3cc", 1), k, .3); s.scale = (.7,) * 3; hop(s, s.location.copy(), (0, 0, 1.5), 1.6, k / 6, .3)


def offer():
    storm(); street(); m = mayor_((0, 0, 0), glasses=False, mood="scared"); m.root.rotation_euler.z = PI - .5; keys(m, [(0, dict(af0=1.3, af1=1.3, el0=.5, el1=.5, ao0=-.1, ao1=-.1)), (.5, dict(af0=1.9, af1=1.9, pitch=-.2)), (1.4, dict(af0=1.75, af1=1.75))])
    e = _empty((.75, -1.5, 5.0), None); attach(blob((0, 0, 0), .85, M("#ffd23f", .3, 2.2), 0, 0), e); x = text("ALL OUR AURA", (.3, -1.6, 6.7), .55, "#ffe04a", emit=.5)
    for k in range(10): a = k * .63; attach(cyl((math.cos(a) * 1.0, 0, math.sin(a) * 1.0), .14, .8, M("#ffd23f", .4, 2), 6, .01, (0, PI / 2 - a, 0)), e)
    ANIM.append(lambda t, u: setattr(e, "rotation_euler", (0, t * 2.5, 0))); g = beast((0, 30, 0), PI, 5.2); keys(g, [(0, dict(pitch=-.3)), (1, dict(hroll=.1))]); camera((-.5, -9.4, 3.2), (.1, 0, 5.2), 22)


def thatsit():
    storm(); m = beast((0, 0, 0), PI, 5.0); mtalk(m); camera((-2.6, -25, 21.4), (0, 0, 22.2), 24); keys(m, [(0, dict(hpitch=-.15)), (.5, dict(hpitch=-.05, hroll=.15)), (1, dict(hroll=-.1))]); x = text("+4 AURA", (0, -7, 28.0), 1.4, "#ffffff", emit=.6); grow(x, .4)
    for b in m.brow: b.rotation_euler.y *= -.4


# ---------- the kitchen
def stepin():
    kitchen(); e = _empty((0, 3.5, 0), None); s = _empty((0, 0, .55), e); shoe(s, 2.7); attach(cyl((0, -.1, 9), 1.5, 15, M("#2f8f3c", .75, kind="noise", scale=3, color2="#59c23a", bump=.4), 20), e); l = leo((-4.6, .4, 0), PI - .5, "scared")
    keys(l, [(0, dict(ao0=.2)), (.55, dict(ao0=.9, ao1=.9, el0=2, el1=2, af0=.7, af1=.7, z=.5)), (.8, dict(z=0))]); ANIM.append(lambda t, u: setattr(e, "location", (.8, 3.5, 13 * (1 - IN(t, 0, .45) ** 2))))
    for k in range(14): b = box((0, 0, 0), (.5, .3, .4), M("#ffe9a8", .8), bevel=.04); a = k * .45; ANIM.append(lambda t, u, b=b, a=a, k=k: (setattr(b, "location", (.8 + math.cos(a) * (2 + 5 * max(0, t - .45)), 3.5 + math.sin(a) * 3 * max(0, t - .45), max(.2, .3 + 7 * max(0, t - .45) * (1 + k % 3 * .3) - 14 * max(0, t - .45) ** 2))), setattr(b, "scale", (1 if t > .45 else .001,) * 3), setattr(b, "rotation_euler", (t * 9, t * 7, 0))))
    quake(.35, .45, .8); camera((-1.4, -10.5, 3.6), (0, 3, 4.0), 21)


def shoeson():
    kitchen()
    for k, x in enumerate((-1.9, 1.9)): s = _empty((x, 2.5 - k, .55), None); shoe(s, 2.2); s.rotation_euler.z = PI; attach(cyl((x, 2.9 - k, 8), 1.2, 13.4, M("#2f8f3c", .75, kind="noise", scale=3, color2="#59c23a", bump=.4), 20), None)
    for k in range(5): mudstep(((-1) ** k * 1.5 - 2.6 + k * .4, -3.4 + k * .9, .0), .3, 1.1)
    camera((-.6, -9.4, 2.2), (0, 2, 2.2), 24); PUSH[0] = .25


def mopped():
    kitchen(); m = mama((0, 1, 0), PI, "mad"); mo = mop((-1.75, -.2, .55)); keys(m, [(0, dict(ao0=.45, af0=1.0, el0=.5, ao1=.35, el1=2, af1=.35, hpitch=-.3)), (.45, dict(hpitch=-.3)), (.75, dict(hpitch=.12))]); sparkles(16, (-4, 4), (-5, 1)); mudstep((2.4, -1.4, 0), .4, 1.2); mudstep((3.3, .6, 0), .4, 1.2); camera((-.4, -8.4, 3.8), (0, 1, 4.6), 23); PUSH[0] = .25


def mopdrop():
    """The mop hits the floor. Nobody breathes."""
    kitchen(); mo = mop((0, 1.0, .55)); ANIM.append(lambda t, u: (setattr(mo, "rotation_euler", (0, 1.5 * min(1, max(0, t - .35) / .5) ** 2 - (.12 * math.sin(IN(t, .85, .3) * PI)), 0)), setattr(mo, "location", (-2.4, .6, .55 - .15 * IN(t, .5, .35)))))
    l = leo((2.6, 6.0, 0), PI, "scared"); keys(l, [(0, dict(ao0=.1, ao1=.1)), (.85, dict(z=0)), (1.0, dict(z=.3, ao0=.6, ao1=.6, el0=2, el1=2, af0=.8, af1=.8)), (1.15, dict(z=0)), (1.8, dict(hyaw=.5))]); m = mama((-2.5, 1.8, 0), PI - .1, "mad"); keys(m, [(0, dict(ao0=.1, ao1=.1, hpitch=-.05)), (2, dict(hpitch=.05))]); quake(.1, .85, 1.0); camera((-.2, -10.4, 2.6), (-.1, 2, 3.4), 21); PUSH[0] = .15


def faceoff(scale=3.0, y=8.5, shoes=True):
    kitchen(); b = beast((0, y, 0), PI, scale, shoes); return b


def earring():
    kitchen(); m = mama((0, 1, 0), PI, "mad"); aura(m, "#ff5b3a", 26); keys(m, [(0, dict(ao0=.1, ao1=.1, hpitch=-.02)), (.9, dict(ao0=.1)), (1.35, dict(ao0=.35, af0=2.25, el0=1.15, at0=0, hroll=.1)), (1.75, dict(af0=2.2)), (2.1, dict(af0=1.3, el0=1.0, ao0=.3, hroll=0))]); e = m.ear[0]
    def fn(t, u):
        if t > 1.7: bpy.context.view_layer.update(); e.parent = None; e.location = m.J["e0"].matrix_world @ Vector((0, .5, -1.0)); e.scale = (1.4,) * 3
    ANIM.append(fn); camera((-.3, -5.4, 4.8), (0, 1, 5.0), 23); PUSH[0] = .22


def say(word, col, y=0, lens=24, d=5.6):
    b = faceoff(3.0, 9.5); b.open = .1; keys(b, [(0, dict(hpitch=-.2, ao0=.2, ao1=.2)), (1, dict(hroll=.08))]); m = mama((0, 0, 0), PI, "mad", ears=(0, 1)); talk(m, "quote"); aura(m, col, 34); keys(m, [(0, dict(GRUMP, af1=2.4, el1=.6)), (.15, dict(af1=2.8, el1=.1, hpitch=-.06)), (.8, dict(af1=2.65))]); x = text(word, (0, -.6, 6.75), 1.3, col, emit=.7); grow(x, .05); quake(.08, .05, .4); camera((-.3, -d - 1.6, 3.8), (0, 0, 5.3), lens - 1); PUSH[0] = .3; return m


def one(): say("ONE", "#ffe04a")
def two(): say("TWO", "#ff8a2a")
def half():
    kitchen(); m = mama((0, 0, 0), PI, "mad", ears=(0, 1)); talk(m, "quote"); aura(m, "#ff2a2a", 44); keys(m, [(0, dict(af1=2.7, el1=.2, ao1=.15, hpitch=0)), (.5, dict(hpitch=-.08)), (.75, dict(af1=2.9, hpitch=.08, pitch=-.12)), (1.2, dict(pitch=-.15))]); x = text("2 1/2", (0, -.4, 6.75), 1.05, "#ff3b3b", emit=.8); grow(x, .4, .2, 1.1); quake(.14, .35); camera((-.2, -6.0, 3.6), (0, 0, 5.2), 23); PUSH[0] = .3


def birds():
    kitchen(); 
    for k in range(9):
        c = ("#4a9df0", "#ffcf3a", "#ff7070")[k % 3]; e = _empty((0, 0, 0), None); attach(blob((0, 0, 0), .5, M(c, .6), k, .02, .85), e); attach(blob((.42, 0, .35), .32, M(c, .6), k, 0), e); attach(cyl((.8, 0, .33), .1, .3, M("#ff9b2f", .5), 8, .01, (0, PI / 2, 0)), e); attach(blob((.6, -.26, .45), .07, M("#1a1218", .3), 0, 0), e)
        w = [attach(box((0, s * .55, .1), (.55, 1.0, .1), M(c, .6), bevel=.03), e) for s in (-1, 1)]; x0, y0 = -4.5 + k * 1.1, 11 + (k % 3) * .3
        def fn(t, u, e=e, w=w, k=k, x0=x0):
            q = max(0, t - .05 * k - .1); e.location = (x0 + 5.5 * q, 11 - 1.5 * q, 8.4 + 9 * q); e.rotation_euler = (0, -.6 * min(1, q * 4), 0)
            for i, o in enumerate(w): o.rotation_euler.x = (1 if i else -1) * (.8 * math.sin(t * 32 + k) if q > 0 else 1.2)
        ANIM.append(fn)
    l = leo((-1.2, 3, 0), 0); keys(l, [(0, dict(hpitch=.3)), (.8, dict(hpitch=.5))]); camera((-.6, -9, 4.0), (0, 8, 8.2), 21)


def sunhide():
    day(); ground_ = box((0, 60, -.3), (300, 200, .5), M("#5fc24d", .9), bevel=0); s = _empty((0, 60, 30), None); attach(blob((0, 0, 0), 8, M("#ffd23f", .4, 1.4), 0, 0), s)
    for k in range(12): a = k * PI / 6; attach(cyl((math.cos(a) * 11, .5, math.sin(a) * 11), 1.4, 4.4, M("#ffb01f", .4, 1.2), 4, .05, (0, PI / 2 - a, 0)), s)
    for x in (-2.7, 2.7): attach(blob((x, -7.2, 1.6), 1.5, M("#ffffff", .3), 0, 0), s); attach(blob((x + .1, -8.4, 1.4), .75, M("#1a1218", .3), 0, 0), s)
    attach(blob((0, -7.4, -2.6), 1.1, M("#7a2a12", .4), 0, 0), s); c = _empty((0, 48, 22), None)
    for k in range(7): u_ = 1 - abs(k - 3) / 4; attach(blob(((k - 3) * 5.2, 0, 3 * u_), 4.2 + 3 * u_, M("#ffffff", 1, .15), k, .08, .85), c)
    ANIM.append(lambda t, u: (setattr(s, "location", (1.0 * math.sin(t * 40) * .3 * (t < .7), 60, 44 - 12 * IN(t, .55, .45))), setattr(c, "location", (-34 + 34 * IN(t, .1, .6), 48, 28))))
    for k in range(5): inst(protos()[0][k], (-26 + k * 13, 34, 0), PI)
    camera((0, -16, 4), (0, 50, 22), 17)


def mlaugh():
    kitchen(); b = beast((0, 7, 0), PI, 3.0); mtalk(b); o_ = b.open; b.open = lambda t: o_(t) if spoken(t) else .55; keys(b, [(j * .12, dict(hpitch=.08 + .1 * (j % 2), z=.04 * (j % 2), ao0=.6, ao1=.6, el0=1.8, el1=1.8, af0=.5, af1=.5)) for j in range(10)] + [(1.4, dict(hpitch=-.15, hroll=.12, ao0=.9, ao1=.9, el0=.8, el1=.8)), (2.2, dict(hroll=-.05))]); camera((-1.6, -8.6, 10.5), (0, 7, 12.6), 22); PUSH[0] = .12


def unstuck():
    day(); street(); t = tyler((0, 0, 0), ugly=False); t.face = uglyface(t, True)
    ANIM.append(lambda t_, u: (setattr(t.face, "scale", (1 if t_ < .5 else .001,) * 3),)); keys(t, [(0, dict(hroll=.1)), (.45, dict(hroll=-.1)), (.55, dict(z=.25, hroll=0)), (.8, dict(z=0, af0=1.9, af1=1.9, el0=1.5, el1=1.5, ao0=0, ao1=0)), (1.2, dict(ao0=.8, ao1=.8, af0=2.6, af1=2.6, el0=.3, el1=.3, z=.3)), (1.4, dict(z=0))]); x = text("POP!", (.55, .4, 6.3), .8, "#ffe04a", emit=.6); grow(x, .5); camera((-.3, -6.2, 3.6), (0, 0, 4.1), 24)


def sweat():
    kitchen(); b = beast((0, 7, 0), PI, 3.0); b.open = .2; keys(b, [(0, dict(hpitch=-.05))] + [(j * .07, dict(ao0=-.05, ao1=-.05, af0=1.0, af1=1.0, el0=2.2, el1=2.2, hroll=.03 * (-1) ** j, hpitch=-.12)) for j in range(1, 30)])
    for b_ in b.brow: b_.rotation_euler.y *= -1.2
    for k in range(14): d = blob((0, 0, 0), .34, M("#8fdcff", .08, .3), k, 0, 1.5); a = rng.uniform(-1, 1); hop(d, (a * 2.2, 4.4, 15.8), (a * 3.2, -1, 4), .8, k / 14, 15)
    camera((-1.6, -8.6, 10.5), (0, 7, 12.8), 22); PUSH[0] = .1


def shoesoff():
    kitchen(); b = beast((0, 7, 0), PI, 2.2, shoes=False); b.open = .15; keys(b, [(0, dict(pitch=-.5, af0=1.0, af1=1.0)), (.5, dict(pitch=-.15)), (1.0, dict(ao0=.1, ao1=.1, hpitch=-.3))])
    for k, x in enumerate((-1.5, 1.5)): s = _empty((x, .8, .5), None); shoe(s, 1.7); s.rotation_euler.z = PI; ANIM.append(lambda t, u, s=s, x=x, k=k: setattr(s, "location", (x * (1 - 0) - 3.2 * 0, .8 + 3.0 * (1 - IN(t, .1 + .15 * k, .3)), .5 + 1.6 * math.sin(PI * IN(t, .1 + .15 * k, .3)))))
    box((0, .8, .03), (5.6, 3.2, .08), M("#c98f55", .9), bevel=.03); text("SHOES HERE", (0, -.62, .1), .5, "#ffffff", rot=(0, 0, 0)); m = mama((-4.4, 2.6, 0), PI - .8, "mad", ears=(0, 1)); keys(m, [(0, GRUMP), (1, dict(GRUMP, hpitch=-.1))]); camera((-.6, -10, 5.0), (0, 4, 5.4), 21)


def mmops():
    kitchen(); b = beast((.8, 6, 0), PI, 2.0, shoes=False); b.open = .2; keys(b, [(j * .2, dict(pitch=-.35, af0=1.0 + .3 * (j % 2), af1=1.0 + .3 * (j % 2), el0=.7, el1=.7, ao0=-.1, ao1=-.1, lean=.1 * (-1) ** j)) for j in range(12)])
    for b_ in b.brow: b_.rotation_euler.y *= -1.2
    mo = mop((.8, 2.0, .6)); mo.scale = (1.7,) * 3; ANIM.append(lambda t, u: (setattr(mo, "location", (.8 + 1.7 * math.sin(t * 15.7), 1.6, .6)), setattr(mo, "rotation_euler", (-.35, -.3 * math.sin(t * 15.7), 0)))); sparkles(14, (-5, 5), (-4, 3)); m = mama((-4.0, 1.8, 0), PI - .7, "mad", ears=(0, 1)); keys(m, [(0, GRUMP), (.7, dict(POINT))]); camera((-.6, -9.4, 5.0), (0, 4, 4.9), 21)


def parked():
    day(); street(); b = beast((0, 30, 0), PI, 4.6, shoes=False); b.open = lambda t: 1.7 if t < .5 else .2; keys(b, [(0, dict(pitch=-.45)), (.5, dict(pitch=-.25)), (1.0, dict(pitch=-.15, af0=1.2, af1=1.2, el0=1.8, el1=1.8))]); o = bus((0, 0, 0)); A, B = Vector((0, 22, 17)), Vector((0, 3.4, 0))
    ANIM.append(lambda t, u: (setattr(o, "location", A.lerp(B, IN(t, .03, .45)) + Vector((0, 0, 14 * IN(t, .03, .45) * (1 - IN(t, .03, .45))))), setattr(o, "rotation_euler", (0, 6.28 * IN(t, .03, .45), 0)), setattr(o, "scale", (.72 * max(.1, IN(t, .03, .2)),) * 3)))
    for x in (-4.1, 4.4): box((x, 2, .08), (.25, 6, .06), M("#ffffff", .7), bevel=0)
    x = text("PERFECT PARKING", (0, -.5, 4.6), .6, "#ffe04a", emit=.4); grow(x, .5); quake(.12, .48, .62); camera((-.8, -11.5, 4.0), (0, 12, 7.8), 20)


def sorry1():
    kitchen(); b = beast((0, 6.4, 0), PI, 2.4, shoes=False); mtalk(b); keys(b, [(0, dict(hpitch=-.3, af0=.9, af1=.9, el0=2.0, el1=2.0, ao0=-.1, ao1=-.1)), (.7, dict(hpitch=-.2, hroll=.12))]); camera((-1.2, -6.4, 8.2), (0, 6, 10.2), 23)
    for b_ in b.brow: b_.rotation_euler.y *= -1.4


def sorrywhat():
    kitchen(); m = mama((0, 0, 0), PI, "mad", ears=(0, 1)); talk(m, "quote"); aura(m, "#ff5b3a", 30); keys(m, [(0, GRUMP), (.4, dict(GRUMP, hroll=.18, pitch=-.12)), (.9, dict(GRUMP, hpitch=-.05))]); camera((-.3, -4.8, 4.6), (0, 0, 5.0), 24); PUSH[0] = .35


def sorry2():
    """On his knees, tiny voice."""
    kitchen(); b = beast((1.3, 4.6, 0), PI, 1.7, shoes=False); mtalk(b); keys(b, [(0, dict(z=-1.0, lf0=.25, lf1=.25, kn0=1.6, kn1=1.6, af0=1.2, af1=1.2, el0=1.9, el1=1.9, ao0=-.12, ao1=-.12, hpitch=-.25)), (.6, dict(hpitch=-.05, hroll=.15)), (1.1, dict(hpitch=-.3))])
    for b_ in b.brow: b_.rotation_euler.y *= -1.4
    for e in b.eyes: e.scale = (1.2,) * 3
    m = mama((-2.7, 1.0, 0), PI - .75, "mad", ears=(0, 1)); keys(m, [(0, GRUMP), (.9, dict(GRUMP, hpitch=-.12))]); camera((-.6, -8.4, 5.2), (0, 3, 4.8), 22)


# ---------- the moon
def cheer():
    day(); street(); m = mama((0, 0, 0)); keys(m, [(0, GRUMP), (.5, dict(ao0=.5, ao1=.5, el0=.4, el1=.4, hroll=.08))])
    for k, q in enumerate(crowdkids((3.2, 6.4), 8)): keys(q, [(j * .2 + k * .03, dict(af0=2.7, af1=2.7, el0=.2, el1=.2, ao0=.25, ao1=.25, z=.4 * (j % 2))) for j in range(10)])
    cash = [box((0, 0, 0), (.3, .22, .03), M(("#ff5c8a", "#ffd34d", "#33b6ff", "#7dff8a")[k % 4], .6), bevel=0) for k in range(60)]
    for k, b in enumerate(cash): c = Vector((rng.uniform(-7, 7), rng.uniform(-2, 7), rng.uniform(0, 13))); FALL.append((b, 0, 13, rng.uniform(3, 5), [rng.uniform(-6, 6) for _ in range(3)], c, [0, 0, 0]))
    camera((-.6, -10, 4.4), (0, 1, 4.9), 22)


EMBR = dict(af0=1.35, af1=1.35, el0=.75, el1=.75, ao0=-.2, ao1=-.2)
def hug():
    day(); street(); m = mama((.95, 0, 0), PI / 2, ears=(0, 1)); keys(m, [(0, dict(EMBR, hpitch=-.15)), (.8, dict(EMBR, hpitch=-.25, lean=.03)), (1.6, dict(EMBR, hpitch=-.2, lean=-.03))]); l = leo((-.75, 0, 0), -PI / 2); keys(l, [(0, dict(EMBR, hpitch=.1)), (.8, dict(EMBR, lean=-.03, hpitch=.15)), (1.6, dict(EMBR, lean=.03))])
    for k in range(3):
        h = _empty((0, 0, 0), None); R_ = M("#ff2f6d", .4, .3)
        for s in (-1, 1): attach(blob((s * .2, 0, .15), .27, R_, 0, 0), h)
        attach(cyl((0, 0, -.18), .42, .55, R_, 4, .02, (PI, 0, 0)), h); ANIM.append(lambda t, u, h=h, k=k: (setattr(h, "location", (-.8 + k * .8, -.6, 6.2 + ((t * .9 + k * .33) % 1) * 2.2)), setattr(h, "scale", (max(.001, math.sin(((t * .9 + k * .33) % 1) * PI)) * .9, .5, max(.001, math.sin(((t * .9 + k * .33) % 1) * PI)) * .9))))
    camera((-.5, -8.2, 4.0), (0, 0, 4.4), 24)


def saved():
    day(); street(); l = leo((0, 0, 0)); talk(l); keys(l, [(0, dict(ao0=.3, ao1=.3)), (.4, dict(hpitch=.12, ao0=.8, ao1=.8, el0=.9, el1=.9)), (1.0, dict(ao0=1.2, ao1=1.2, el0=.4, el1=.4, z=.1)), (1.3, dict(z=0))]); camera((.4, -6.0, 3.4), (0, 0, 3.9), 24); PUSH[0] = .2


def loveyou():
    day(); street(); m = mama((0, 0, 0), ears=(0, 1)); [bpy.data.objects.remove(o) for o in list(m.head.children) if abs(o.location.y - .61) < .03 and o.location.z < -.2]; g = talk(m, "quote"); sm = _empty((0, .62, -.38), m.head); [attach(box(((k - 4) * .085, 0, .009 * (k - 4) ** 2), (.1, .06, .07), M("#1a1218", .3), bevel=.01), sm) for k in range(9)]; ANIM.append(lambda t, u: (setattr(sm, "scale", (.001 if spoken(t) else 1,) * 3),)); [setattr(o.location, "z", .5) for o in m.head.children if .3 < o.location.z < .35 and o.location.y > .6]; keys(m, [(0, dict(ao0=.2, ao1=.2, hroll=.05)), (.7, dict(af0=1.3, af1=1.3, el0=2.0, el1=2.0, at0=.4, at1=.4, hroll=.12)), (1.6, dict(hroll=-.08)), (2.2, dict(af0=1.5, el0=.4, hroll=.05))]); camera((-.3, -5.4, 4.6), (0, 0, 4.9), 24); PUSH[0] = .3


def wide():
    """One second of silence."""
    day(); street(); l = leo((0, 0, 0), mood="scared"); keys(l, [(0, {}), (1, {})])
    for s in (-1, 1): e = _empty((s * .3, .66, .06), l.head); attach(cyl((0, 0, 0), .27, .05, M("#ffffff", .3), 26, rot=(-PI / 2, 0, 0)), e); attach(cyl((0, .04, 0), .085, .05, M("#1a1218", .3), 16, rot=(-PI / 2, 0, 0)), e); ANIM.append(lambda t, u, e=e: setattr(e, "scale", (.7 + .5 * IN(t, .3, .25),) * 3))
    camera((-.1, -4.4, 3.8), (0, 0, 4.0), 25); PUSH[0] = .3


def waitmom():
    day(); street(); l = leo((0, 0, 0), mood="scared"); talk(l); keys(l, [(0, dict(ao0=.2, ao1=.2)), (.25, dict(af0=1.6, af1=1.6, el0=.2, el1=.2, pitch=-.1)), (.7, dict(af0=1.7, af1=1.7, z=.1))]); quake(.07, .2); camera((-.2, -5.6, 3.2), (0, 0, 4.0), 24); PUSH[0] = .2


SKYPOSE = dict(af0=2.7, af1=2.7, el0=.3, el1=.3, ao0=.4, ao1=.4)
def flames(e, n=10):
    for k in range(n): f = attach(cyl((0, 0, 0), .45, 2.2, M(("#ff8a2a", "#ffd23f", "#ff4b2a")[k % 3], .4, 3), 8, .02, (PI, 0, 0)), e); ANIM.append(lambda t, u, f=f, k=k: (setattr(f, "location", (.35 * math.cos(k * 2.4), .35 * math.sin(k * 2.4), -.9 - .3 * math.sin(t * 40 + k))), setattr(f, "scale", (1, 1, .8 + .5 * abs(math.sin(t * 33 + k * 1.7))))))


def launch():
    """BOOM. Through the roof."""
    day(); street(); l = leo((0, 0, 0), mood="scared"); flames(l.root); keys(l, [(0, SKYPOSE)]); h = _empty((0, 4, 0), None); hs = inst(protos()[0][3], (0, 4, 0), PI)
    ANIM.append(lambda t, u: setattr(l.root, "location", (0, 3, 9 + 15 * max(0, t - .12) ** 1.2 if t > .12 else 6)))
    for k in range(34): b = box((0, 0, 0), (1.5, .2, .9), M(("#5a3f7c", "#7b5aa6", "#f0c869")[k % 3], .7), bevel=.03); a, v, up = k * .61, rng.uniform(3, 9), rng.uniform(5, 17); ANIM.append(lambda t, u, b=b, a=a, v=v, up=up: (setattr(b, "location", (math.cos(a) * v * max(0, t - .12), 2 + math.sin(a) * v * max(0, t - .12), 14 + up * max(0, t - .12) - 13 * max(0, t - .12) ** 2)), setattr(b, "scale", (1 if t > .12 else .001,) * 3), setattr(b, "rotation_euler", (t * 7 + a, t * 5, a))))
    m = mama((3.0, -3.4, 0), 0, ears=(0, 1)); keys(m, [(0, dict(hpitch=.1)), (.4, dict(hpitch=.55, ao1=.4, af1=2.4, el1=.3))]); quake(.3, .12, .6); camera((-1.6, -13, 3.2), (0, 3, 11.5), 17)


def flypast():
    """Past the birds, past a plane."""
    day(); l = leo((0, 0, 0), mood="scared"); flames(l.root); keys(l, [(j * .1, dict(SKYPOSE, hroll=.12 * (-1) ** j, lf0=.3 * (-1) ** j, lf1=-.3 * (-1) ** j)) for j in range(16)]); ANIM.append(lambda t, u: setattr(l.root, "location", (.25 * math.sin(t * 30), 0, 100)))
    for k in range(9): j = _empty((0, 0, 0), None); [attach(blob(((q - 1.5) * 2.4, 0, .6 * (q in (1, 2))), 2.0 + .7 * (q in (1, 2)), M("#ffffff", 1, .2), q + k, .1, .8), j) for q in range(4)]; x, y = (-1) ** k * rng.uniform(5, 10), rng.uniform(5, 16); ANIM.append(lambda t, u, j=j, x=x, y=y, k=k: setattr(j, "location", (x, y, 100 + 26 - ((t * 48 + k * 6.3) % 56))))
    for k in range(5): e = _empty((0, 0, 0), None); c = ("#4a9df0", "#ffcf3a", "#ff7070")[k % 3]; attach(blob((0, 0, 0), .5, M(c, .6), k, .02, .85), e); attach(blob((.42, 0, .35), .32, M(c, .6), k, 0), e); attach(box((0, 0, .1), (.55, 2.2, .1), M(c, .6), bevel=.03), e); attach(blob((.62, -.24, .45), .1, M("#ffffff", .3), 0, 0), e); ANIM.append(lambda t, u, e=e, k=k: (setattr(e, "location", (-3.4 + k * 1.7 + (2.4 if k > 1 else 0), 2, 112 - 30 * t + (k % 2))), setattr(e, "rotation_euler", (.4 * math.sin(t * 30 + k), 0, 0))))
    p = _empty((0, 0, 0), None); W_ = M("#ffffff", .3); A = lambda o: attach(o, p); A(cyl((0, 0, 0), 1.7, 15, W_, 24, rot=(0, PI / 2, 0))); A(blob((7.5, 0, 0), 1.7, W_, 0, 0)); A(box((-.5, 0, -.2), (3, 16, .4), M("#e8402f", .4))); A(box((-6.6, 0, 2.4), (2, .4, 3.4), M("#e8402f", .4)))
    for q in range(8): A(cyl((-4 + q * 1.3, -1.6, .4), .34, .2, M("#5fb4e8", .1), 14, rot=(PI / 2, 0, 0)))
    ANIM.append(lambda t, u: setattr(p, "location", (6.8 - 2 * t, 9, 131 - 30 * t))); camera((-1.2, -13, 98), (0, 2, 103), 20); quake(.12)


def space():
    K.DAY = False; world("#02030f", "#0a0f38", 1, True); light((-20, -25, 25), "#fff6e0", 60000, 3); light((0, -12, 4), "#cfe0ff", 1500, 2); blob((0, 46, -44), 34, M("#2f7fe0", .5, kind="noise", scale=1.4, color2="#4fc06a", bump=.1), 1, 0); blob((6, 60, 34), 12, M("#d9dbe6", .9, kind="noise", scale=1.2, color2="#a7abc0", bump=.8), 2, .05)
    l = leo((0, 0, 0), mood="scared"); flames(l.root); keys(l, [(j * .1, dict(SKYPOSE, hroll=.1 * (-1) ** j)) for j in range(16)]); ANIM.append(lambda t, u: (setattr(l.root, "location", (-3 + 6.5 * u, 12 * u, -7 + 19 * u)), setattr(l.root, "rotation_euler", (0, .35, PI + t * 5)))); x = text("SPACE", (0, 20, 18), 3.0, "#ffffff", emit=.3); camera((-1, -16, 0), (0, 10, 4), 20)


def moonset():
    K.DAY = False; world("#02030f", "#0a0f38", 1, True); light((-14, -14, 20), "#fff6e0", 21000, 2); light((9, -8, 6), "#9fb4ff", 1600, 2)
    box((0, 30, -.5), (140, 90, 1), M("#d2d5e2", .95, kind="noise", scale=.5, color2="#a9adc2", bump=.9), bevel=0)
    for k in range(9): x, y, r = rng.uniform(-13, 13), rng.uniform(5, 24), rng.uniform(1, 2.6); cyl((x, y, .06), r, .2, M("#b4b8cc", .9), 28, r * .85); cyl((x, y, .14), r * .72, .1, M("#8b90a8", .9), 28)
    for k in range(6): blob((-24 + k * 10, 34, -2), 9, M("#c3c7d8", .95, kind="noise", scale=1, color2="#9da2ba", bump=.8), k, .15, .7)
    e = blob((5.5, 60, 24), 9.5, M("#2f7fe0", .5, kind="noise", scale=1.3, color2="#4fc06a", bump=.1), 1, 0); ANIM.append(lambda t, u: setattr(e, "rotation_euler", (0, 0, t * .15)))


SIT = dict(z=-.95, lf0=1.4, lf1=1.4, kn0=1.0, kn1=1.0)
def lunchbox(c, s=1.0, hinge=True):
    e = _empty(c, None); e.scale = (s,) * 3; attach(box((0, 0, .35), (1.7, 1.1, .7), M("#ff5c8a", .4), bevel=.1), e); h = _empty((0, .55, .7), e); attach(box((0, -.55, .12), (1.74, 1.14, .24), M("#ff7fa8", .4), bevel=.08), h); attach(box((0, -.55, .4), (.7, .14, .3), M("#ffffff", .4), bevel=.05), h); t = text("LOVE MOM", (0, -.57, .36), .26, "#ffffff"); t.parent = e; return e, h


def moonleo(mood="ok", **k):
    moonset(); blob((0, .3, .55), 1.25, M("#b4b8cc", .95, kind="noise", scale=2, color2="#9196ae", bump=.7), 3, .1, .7); return leo((0, 0, .75), pj=True, mood=mood)


def moonsit():
    l = moonleo("scared"); lb, h = lunchbox((0, -1.55, 1.35), .72); keys(l, [(0, dict(SIT, af0=.95, af1=.95, el0=.4, el1=.4)), (.9, dict(SIT, hyaw=0)), (1.2, dict(SIT, hyaw=.35)), (1.7, dict(SIT, hyaw=0))]); camera((-1.2, -13.5, 3.6), (.6, 4, 5.0), 21); PUSH[0] = .25


def moonlive():
    l = moonleo(); talk(l); lb, h = lunchbox((0, -1.55, 1.35), .72); keys(l, [(0, dict(SIT, af0=.95, af1=.95, el0=.4, el1=.4)), (.6, dict(SIT, hroll=.1)), (1.2, dict(SIT, hroll=-.05, hpitch=-.05))]); box((-2.7, 2.6, 5.2), (2.9, .2, 1.9), M("#ffffff", .5)); text("LEO'S", (-2.7, 2.45, 5.65), .62, "#e8402f"); text("MOON", (-2.7, 2.45, 4.85), .75, "#17191f"); cyl((-2.7, 2.7, 2.4), .1, 4.8, M("#8a5a34", .7), 8); camera((-.5, -10.2, 3.8), (-.5, 0, 4.0), 22)


def thursday():
    l = moonleo(); talk(l); lb, h = lunchbox((0, -1.55, 1.35), .72); keys(l, [(0, dict(SIT, af0=.95, af1=.95, el0=.4, el1=.4)), (.5, dict(SIT, hyaw=-.3, hpitch=.1)), (1.2, dict(SIT, hyaw=0, hpitch=-.05))]); c = _empty((2.6, 1.6, 5.2), None); attach(box((0, 0, 0), (2.7, .15, 2.9), M("#ffffff", .5)), c); attach(box((0, -.1, 1.1), (2.7, .1, .7), M("#e8402f", .5)), c); t = text("THU", (0, -.17, 1.1), .52, "#ffffff"); t.parent = c; t = text("?", (0, -.1, -.35), 1.7, "#17191f"); t.parent = c; camera((0, -10.0, 3.9), (.6, 0, 4.1), 22)


def lunchopen():
    l = moonleo(); lb, h = lunchbox((0, -1.6, 1.35), .85); keys(l, [(0, dict(SIT, af0=1.0, af1=1.0, el0=.5, el1=.5, hpitch=-.2)), (.5, dict(SIT, hpitch=-.3)), (.8, dict(SIT, af0=1.4, af1=1.4, hpitch=-.3)), (1.4, dict(SIT, af0=1.2, af1=1.2, hpitch=-.35))]); ANIM.append(lambda t, u: setattr(h, "rotation_euler", (-1.9 * IN(t, .5, .4), 0, 0))); v = [broccoli((-.3 + .3 * k, 0, .28), .42, lb) for k in range(3)]; g = blob((0, -1.6, 2.4), .5, M("#c8f59a", .4, 2), 0, 0); ANIM.append(lambda t, u: setattr(g, "scale", (.001,) * 3)); camera((-.3, -6.6, 5.4), (0, -.4, 2.9), 24); PUSH[0] = .25


def brocc():
    l = moonleo("scared"); talk(l); v = broccoli((0, .55, -1.2), .95, l.J["e0"]); v.rotation_euler = (-1.9, 0, 0); keys(l, [(0, dict(SIT, af0=1.2, el0=.9, ao0=0)), (.35, dict(SIT, af0=1.35, el0=1.0, hpitch=-.05)), (.9, dict(SIT, af0=1.35, el0=1.0, hyaw=.25, hpitch=-.1)), (1.4, dict(SIT, af0=1.35, el0=1.0, hyaw=0, hpitch=.02))]); camera((-.4, -7.6, 3.8), (-.5, 0, 3.8), 22); PUSH[0] = .25


globals()[SHOT]()
render_still()
