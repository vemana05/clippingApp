"""Our own hand-built town: materials, shapes, houses, people, sky and the render setup.
Scripts that use it run as: blender -b --python <script> -- <shot> <out.png> [--res 720x1280] [--samples 48] [--day]
1 unit = 1 stud; a person is about 5.4 tall and faces +y at yaw 0."""
import math
import random
import sys
import time
from types import SimpleNamespace
import bpy
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
SHOT, OUT = A[0], A[1]
def opt(n, d): return A[A.index(n) + 1] if n in A else d
RES = [int(v) for v in opt("--res", "720x1280").split("x")]
rng = random.Random(7)
DAY = "--day" in A          # bright sunny version: no lanterns, blue glass, clouds, green hills
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
CUR = [S.collection]


# ---------- materials
def lin(h):
    h = h.lstrip("#")
    return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
                 for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))) + (1,)


MATS = {}
def M(color, rough=.6, emit=0, kind=None, scale=1.0, color2=None, bump=.3):
    key = (color, rough, emit, kind, scale, color2, bump)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links.new
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = lin(color)
        b.inputs["Emission Strength"].default_value = emit
    if kind:
        tc = N.new("ShaderNodeTexCoord")
        mp = N.new("ShaderNodeMapping")
        L(tc.outputs["Object"], mp.inputs["Vector"])
        c2 = lin(color2 or color)
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value, mix.inputs[7].default_value = lin(color), c2
        if kind == "cobble":
            t = N.new("ShaderNodeTexVoronoi")
            t.feature = "DISTANCE_TO_EDGE"
            t.inputs["Scale"].default_value = scale
            L(mp.outputs[0], t.inputs["Vector"])
            r = N.new("ShaderNodeMapRange")
            r.inputs[1].default_value, r.inputs[2].default_value = .01, .09
            L(t.outputs["Distance"], r.inputs[0])
            fac = r.outputs[0]
        elif kind in ("brick", "roof", "plank"):
            t = N.new("ShaderNodeTexBrick")
            t.inputs["Scale"].default_value = scale
            t.inputs["Mortar Size"].default_value = .025
            t.inputs["Color1"].default_value, t.inputs["Color2"].default_value = (1, 1, 1, 1), (.55, .55, .55, 1)
            t.inputs["Mortar"].default_value = (0, 0, 0, 1)
            if kind == "plank":
                t.inputs["Brick Width"].default_value, t.inputs["Row Height"].default_value = 2.6, .32
            L(mp.outputs[0], t.inputs["Vector"])
            fac = t.outputs["Color"]
        elif kind == "stripe":
            t = N.new("ShaderNodeTexWave")
            t.inputs["Scale"].default_value = scale
            L(mp.outputs[0], t.inputs["Vector"])
            fac = t.outputs["Fac"]
        else:
            t = N.new("ShaderNodeTexNoise")
            t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = scale, 5
            L(mp.outputs[0], t.inputs["Vector"])
            r = N.new("ShaderNodeMapRange")
            r.inputs[1].default_value, r.inputs[2].default_value = .35, .65
            L(t.outputs[0], r.inputs[0])
            fac = r.outputs[0]
        L(fac, mix.inputs[0])
        L(mix.outputs[2], b.inputs["Base Color"])
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .12
        L(fac, bp.inputs["Height"])
        L(bp.outputs[0], b.inputs["Normal"])
        if kind == "cobble":                                   # puddles: patches of near-mirror wet stone
            w = N.new("ShaderNodeTexNoise")
            w.inputs["Scale"].default_value = .13
            L(mp.outputs[0], w.inputs["Vector"])
            r2 = N.new("ShaderNodeMapRange")
            r2.inputs[1].default_value, r2.inputs[2].default_value = .42, .58
            r2.inputs[3].default_value, r2.inputs[4].default_value = .06, rough
            L(w.outputs[0], r2.inputs[0])
            L(r2.outputs[0], b.inputs["Roughness"])
    MATS[key] = m
    return m


# ---------- shapes
def add(ob, m=None, bevel=0.0, smooth=False):
    CUR[0].objects.link(ob)
    if m:
        ob.data.materials.append(m)
    if bevel:
        b = ob.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
    if smooth or bevel:
        for p in ob.data.polygons:
            p.use_smooth = smooth
    return ob


def mesh(vs, fs, m, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, smooth=False):
    me = bpy.data.meshes.new("g")
    me.from_pydata(vs, [], fs)
    me.update()
    ob = bpy.data.objects.new("g", me)
    ob.location, ob.rotation_euler = loc, rot
    return add(ob, m, bevel, smooth)


def box(c, s, m, rot=(0, 0, 0), bevel=.05, parent=None):
    x, y, z = (v / 2 for v in s)
    vs = [(a * x, b * y, d * z) for d in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh(vs, fs, m, c, rot, min(bevel, min(s) * .3))
    ob.parent = parent
    return ob


def cyl(c, r, h, m, n=16, r2=None, rot=(0, 0, 0), parent=None):
    r2 = r if r2 is None else r2
    vs = [(q * math.cos(i * math.tau / n), q * math.sin(i * math.tau / n), z) for q, z in ((r, -h / 2), (r2, h / 2)) for i in range(n)]
    fs = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = mesh(vs, fs, m, c, rot)
    ob.parent = parent
    return ob


def blob(c, r, m, seed=0, lump=.12, squash=1):
    import bmesh
    from mathutils import noise
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in bm.verts:
        v.co *= 1 + lump * noise.noise(v.co * 2.2 + Vector((seed, 0, 0)))
        v.co.z *= squash
    me = bpy.data.meshes.new("blob")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("blob", me)
    ob.location, ob.scale = c, (r, r, r)
    return add(ob, m, smooth=True)


def light(c, color, e, r=.4, kind="POINT", rot=None, size=None):
    if DAY and kind == "POINT":
        e = 0
    d = bpy.data.lights.new("l", kind)
    d.energy, d.color = e, lin(color)[:3]
    if kind == "AREA":
        d.size = size or 4
    elif kind == "SUN":
        d.angle = r
    else:
        d.shadow_soft_size = r
    ob = bpy.data.objects.new("l", d)
    ob.location = c
    if rot:
        ob.rotation_euler = rot
    CUR[0].objects.link(ob)
    return ob


class proto:
    """with proto() as col: build once; inst(col, ...) places cheap copies."""
    def __enter__(self):
        self.prev, self.col = CUR[0], bpy.data.collections.new("proto")
        CUR[0] = self.col
        return self.col

    def __exit__(self, *a):
        CUR[0] = self.prev


def inst(col, loc, yaw=0, s=1):
    e = bpy.data.objects.new("i", None)
    e.instance_type, e.instance_collection = "COLLECTION", col
    e.location, e.rotation_euler, e.scale = loc, (0, 0, yaw), (s, s, s)
    CUR[0].objects.link(e)
    return e


# ---------- the town
WARM, GLOW = "#ff8c3a", "#ff7d26"
def window(x, z, y, w=2.0, h=2.8, lit=True, shutters=None, flowers=False):
    fr = M("#f3e9d8", .5)
    box((x, y, z), (w + .5, .35, h + .5), fr)
    box((x, y + .12, z), (w, .2, h), (M("#5fb4e8", .08) if DAY else M(WARM, .4, 1.5)) if lit else M("#3f86c4" if DAY else "#20386e", .1), bevel=0)
    box((x, y + .26, z), (.12, .1, h), fr, bevel=0)
    box((x, y + .26, z + h * .12), (w, .1, .12), fr, bevel=0)
    box((x, y + .3, z - h / 2 - .3), (w + 1, .8, .25), fr)
    if shutters:
        for s in (-1, 1):
            sx = x + s * (w / 2 + .75)
            box((sx, y + .08, z), (.9, .2, h + .4), M(shutters, .55))
            for k in range(6):
                box((sx, y + .22, z - h / 2 + .3 + k * h / 6), (.68, .1, .16), M(shutters, .5), rot=(.4, 0, 0), bevel=0)
    if flowers:
        box((x, y + .75, z - h / 2 - .2), (w + .5, .7, .55), M("#6b3d25", .7))
        for k in range(7):
            blob((x - w / 2 + k * w / 6, y + .8, z - h / 2 + .2), .33, M(("#ff5c8a", "#ffd34d", "#4f9e4a")[k % 3], .7), k)


def house(wall, roof, shut, storeys=2, w=13, timber=True, shop=None, tower=False):
    """Front faces +y with its base at y=0."""
    r = random.Random(wall + roof)
    d, h = 11, 5.2 * storeys + .8
    W = M(wall, .85, kind="noise", scale=1.4, color2=wall, bump=.12)
    T = M("#4a2c22", .7, kind="noise", scale=3, color2="#35201a")
    box((0, -d / 2, h / 2), (w, d, h), W, bevel=.08)
    box((0, -d / 2, .5), (w + .5, d + .5, 1), M("#7a7787", .8, kind="brick", scale=.9, color2="#5b5868"))
    if timber:
        for x in (-w / 2 + .25, w / 2 - .25, -w / 6, w / 6):
            box((x, .1, h / 2 + 2.8), (.45, .4, h - 5.6), T)
        for z in [5.6 + 5.2 * k for k in range(storeys)]:
            box((0, .14, z), (w + .4, .5, .5), T)
        for s in (-1, 1):
            box((s * w / 3, .08, 6.9), (.35, .3, 3.2), T, rot=(0, s * .85, 0))
    rh = w * .52                                               # steep front gable with real tile rows
    for s in (-1, 1):
        ln = math.hypot(w / 2 + 1, rh)
        ang = math.atan2(rh, w / 2 + 1)
        cx, cz = s * (w / 2 + 1) / 2, h + rh / 2 - .3
        box((cx, -d / 2, cz), (ln, d + 2.4, .45), M(roof, .7), rot=(0, s * ang, 0))
        n = int(ln / .95)
        for k in range(n):
            q = (k + .5) / n
            px, pz = s * (w / 2 + 1) * (1 - q), h - .3 + rh * q
            box((px + s * .12, -d / 2, pz + .32), (1.15, d + 2.6, .2), M(roof, .6 + .1 * (k % 2)), rot=(0, s * (ang - .1), 0))
        box((cx, 1.25, cz), (ln, .25, .8), M("#f3e9d8", .6), rot=(0, s * ang, 0))
    mesh([(-w / 2, 0, h - .1), (w / 2, 0, h - .1), (0, 0, h + rh - .6), (-w / 2, -d, h - .1), (w / 2, -d, h - .1), (0, -d, h + rh - .6)],
         [(1, 0, 2), (3, 4, 5)], W)
    window(0, h + 1.9, .1, 1.7, 2.1, True)
    for k in range(1, storeys):
        for x in (-w / 3, 0, w / 3):
            window(x, 3.3 + 5.2 * k, .1, 1.7, 2.7, r.random() < .75, shut, flowers=k == 1 and x == 0)
    box((w * .28, -d * .6, h + rh * .8), (1.6, 1.6, 5), M("#8a4a3c", .8, kind="brick", scale=1.4, color2="#5f2f28"))
    box((w * .28, -d * .6, h + rh * .8 + 2.6), (2.1, 2.1, .4), M("#6d6a78"))
    if shop:
        box((0, .15, 3), (w - 1.5, .5, 4.2), M(shop, .5))
        for x in (-w * .27, w * .2):
            box((x, .35, 3.1), (w * .33, .3, 3.2), M("#8fd0f0", .1) if DAY else M("#ffb45e", .3, 1.25), bevel=0)
            for q in (-1, 0, 1):
                box((x + q * w * .165, .55, 3.1), (.18, .2, 3.4), M(shop, .5))
            for q in range(5):                                 # goods in the window
                cyl((x - 1.4 + q * .7, .62, 1.9), .22, .7, M(("#c0392b", "#2f80c8", "#3b9b5a", "#e0a030", "#7d4bb0")[q], .4), 10)
        for q in range(9):                                     # striped awning
            box((-w / 2 + 1.3 + q * (w - 2.6) / 8, 1.6, 5.3), ((w - 2) / 9, 3, .16), M(shop if q % 2 else "#fbf3e4", .8), rot=(-.42, 0, 0), bevel=.02)
        box((0, .6, 6.6), (w * .62, .35, 1.3), M("#2c1c18", .5))
    else:
        box((0, .2, 2.6), (2.9, .4, 4.6), M("#f3e9d8", .5))
        box((0, .38, 2.5), (2.2, .35, 4.2), M(shut, .4))
        box((0, .6, 3.6), (1.3, .1, 1.0), M("#5fb4e8", .08) if DAY else M(WARM, .4, 1.5), bevel=0)
        cyl((.8, .65, 2.4), .13, .2, M("#ffcf5a", .25), rot=(1.57, 0, 0))
        for k in range(3):
            box((0, 1 + .8 * k, .75 - .25 * k), (4, .9, .5), M("#9a97a8", .8))
        for x in (-w / 3, w / 3):
            window(x, 3.2, .1, 2, 2.6, True, shut, True)
    if tower:
        cyl((-w / 2 + .5, -.5, h / 2 + 2), 2.6, h + 4, W, 20)
        cyl((-w / 2 + .5, -.5, h + 7), 3.4, 6.5, M(roof, .65), 20, 0.05)


def lamp():
    I = M("#1c1a2a", .35)
    cyl((0, 0, .5), .55, 1, I, 12, .35)
    cyl((0, 0, 5), .16, 9, I, 10)
    cyl((0, 0, 9.5), .3, .3, I, 12, .55)
    cyl((0, 0, 10.4), .42, 1.5, M("#fff3d0", .3) if DAY else M("#ffb765", .4, 3.6), 8, .55)
    for k in range(4):
        a = k * math.pi / 2
        cyl((.5 * math.cos(a), .5 * math.sin(a), 10.4), .05, 1.6, I, 6)
    cyl((0, 0, 11.5), .8, .8, I, 8, .1)
    box((0, 0, 8.3), (2.6, .12, .12), I)
    for s in (-1, 1):
        cyl((s * 1.2, 0, 7.8), .45, .6, M("#5a3a28"), 12)
        for q in range(5):
            blob((s * 1.2 + .3 * math.cos(q * 1.26), .3 * math.sin(q * 1.26), 8.1), .26, M(("#ff4f86", "#ffd44d", "#3f8f4a")[q % 3], .7), q)


def tree(c1, c2):
    cyl((0, 0, 3), .5, 6, M("#51301f", .8, kind="noise", scale=4, color2="#38201a"), 10, .3)
    L = M(c1, .8, kind="noise", scale=5, color2=c2, bump=.6)
    for i, (x, y, z, r) in enumerate(((0, 0, 8.4, 2.7), (1.9, .3, 7.2, 2), (-1.9, -.2, 7.4, 2.1), (.2, 1.6, 6.9, 1.8), (.3, -1.5, 9.7, 1.8))):
        blob((x, y, z), r, L, i, .22)


def lantern(c, color=GLOW, on=True, s=1.0, lit=True):
    if DAY:
        return
    F = M("#2b1d2e", .3) if on else M("#3a3745", .7)
    x, y, z = c
    cyl((x, y, z), .42 * s, .95 * s, M(color, .3, 3.2) if on else M("#55535f", .3), 6)
    for k in range(6):
        a = k * math.tau / 6
        cyl((x + .45 * s * math.cos(a), y + .45 * s * math.sin(a), z), .045 * s, 1.05 * s, F, 6)
    cyl((x, y, z - .55 * s), .55 * s, .14 * s, F, 6)
    cyl((x, y, z + .7 * s), .62 * s, .45 * s, F, 6, .12 * s)
    if on and lit:
        light((x, y, z - .1), color, 620 * s, .35).data.use_shadow = False   # many small lights: no shadows
        for k in range(9):                                      # drifting sparks
            q = rng.random() * math.tau
            blob((x + math.cos(q) * rng.uniform(.6, 1.5), y + math.sin(q) * rng.uniform(.6, 1.5), z + rng.uniform(-1.2, 1.3)),
                 rng.uniform(.025, .055), M(color, .4, 14), k)


PEOPLE, FALL, ANIM = [], [], []          # who and what moves: people, falling things (cash, water), extra functions of t


def person(loc, yaw=0, shirt="#d8412f", pants="#26335c", skin="#f0bd94", hair="#4a2417", style=0, mood="ok", lamp_on=True,
           walk=0.0, color=GLOW, arms=(0, 0), look=0, lamp_lit=True, jacket=None, sit=False):
    root = bpy.data.objects.new("p", None)
    root.location, root.rotation_euler = loc, (0, 0, yaw)
    CUR[0].objects.link(root)
    J = []
    cl = lambda c: M(c, .85, kind="noise", scale=14, color2=c, bump=.18)
    def limb(x, z, s, m, ang, tip=None, tipc=None):
        e = bpy.data.objects.new("j", None)
        e.location, e.rotation_euler, e.parent = (x, 0, z), (ang, 0, 0), root
        CUR[0].objects.link(e)
        J.append(e)
        box((0, 0, -s[2] / 2), s, m, bevel=.09, parent=e)
        if tip:
            box((0, .08 if tipc == "shoe" else 0, -s[2] - tip / 2 + .05), (s[0] * 1.03, s[1] * (1.25 if tipc == "shoe" else 1.0), tip),
                M("#f4f4f4", .5) if tipc == "shoe" else M(skin, .55), bevel=.1, parent=e)
    la = (1.5, 1.35) if sit else (walk, -walk)
    limb(-.5, 2.1, (.96, .96, 1.75), cl(pants), la[0], .4, "shoe")
    limb(.5, 2.1, (.96, .96, 1.75), cl(pants), la[1], .4, "shoe")
    box((0, 0, 3.1), (2, 1, 2), cl(shirt), bevel=.1, parent=root)
    if jacket:
        for s in (-1, 1):
            box((s * .72, .06, 3.1), (.62, 1.04, 2.04), cl(jacket), bevel=.08, parent=root)
        box((0, .02, 4.05), (1.5, 1.12, .3), cl("#f1ece0"), bevel=.1, parent=root)
    limb(-1.5, 4.0, (.94, .94, 1.45), cl(jacket or shirt), arms[0] - walk, .5, "hand")
    limb(1.5, 4.0, (.94, .94, 1.45), cl(jacket or shirt), arms[1] + walk, .5, "hand")
    hd = bpy.data.objects.new("h", None)
    hd.location, hd.rotation_euler, hd.parent = (0, 0, 4.75), (0, 0, look), root
    CUR[0].objects.link(hd)
    H = lambda c, s, m, rot=(0, 0, 0), bv=.05: box(c, s, m, rot, bv, hd)
    H((0, 0, 0), (1.32, 1.2, 1.25), M(skin, .55), bv=.16)
    K, Wh = M("#1a1218", .3), M("#ffffff", .3)
    for s in (-1, 1):                                          # eyes: white, iris, pupil, shine; brow; ear
        cyl((s * .3, .605, .06), .17, .03, Wh, 20, rot=(-1.571, 0, 0), parent=hd)
        cyl((s * .28, .622, .05), .115, .03, M("#6b3f22", .3), 18, rot=(-1.571, 0, 0), parent=hd)
        cyl((s * .28, .637, .05), .065, .03, K, 16, rot=(-1.571, 0, 0), parent=hd)
        cyl((s * .28 - .04, .655, .1), .025, .02, Wh, 10, rot=(-1.571, 0, 0), parent=hd)
        H((s * .3, .62, .33 if mood == "ok" else .37), (.32, .06, .07), M(hair, .7), (0, {"ok": 0, "scared": s * .4, "mad": -s * .4}[mood], 0), .02)
    if mood == "scared":
        cyl((0, .61, -.33), .1, .04, M("#5a1620", .4), 16, rot=(-1.571, 0, 0), parent=hd)
    else:
        for k in range(5):
            H(((k - 2) * .09, .61, -.3 + .022 * (k - 2) ** 2), (.1, .04, .045), K, bv=.01)
    hm = M(hair, .75, kind="noise", scale=9, color2=hair, bump=.4)
    r = random.Random(hair + str(style))
    H((0, -.12, .62), (1.46, 1.22, .4), hm, bv=.12)
    H((0, -.55, .15), (1.46, .35, 1.2 if style != 1 else 2.2), hm, bv=.12)
    for s in (-1, 1):
        H((s * .7, -.2, .2), (.14, .85, .8 if style != 1 else 1.9), hm, bv=.05)
    for k in range(7):                                         # chunky fringe and tufts
        H((-.6 + k * .2, .5 + .06 * (k % 2), .62 + r.uniform(-.1, .1)), (.27, .32, .42 + r.uniform(-.1, .12)), hm, (r.uniform(-.2, .3), r.uniform(-.25, .25), 0), .07)
        H((-.55 + k * .18, r.uniform(-.4, .3), .86), (.34, .4, .24), hm, (r.uniform(-.3, .3), r.uniform(-.3, .3), 0), .07)
    if style == 2:
        H((0, 0, .75), (1.55, 1.42, .55), cl(jacket or "#c0392b"), bv=.2)
        H((0, .85, .6), (1.3, .6, .12), cl(jacket or "#c0392b"), bv=.05)
    if lamp_on is not None:
        lx = Vector(loc)
        lantern((lx.x, lx.y, lx.z + 7.1), color, lamp_on, 1.0, lamp_lit)
    P = SimpleNamespace(root=root, head=hd, legs=J[:2], arms=J[2:], walk=walk, sit=sit, seed=len(PEOPLE) * 1.7)
    PEOPLE.append(P)
    return P


def world(top, hor, strength=1.0, stars=True):
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links.new
    bg = next(n for n in N if n.type == "BACKGROUND")
    tc, sp, rp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
    L(tc.outputs["Generated"], sp.inputs[0])
    L(sp.outputs["Z"], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.0, lin(hor), .55, lin(top)
    out = rp.outputs[0]
    if stars:
        v = N.new("ShaderNodeTexVoronoi")
        v.inputs["Scale"].default_value = 95
        L(tc.outputs["Generated"], v.inputs["Vector"])
        lt = N.new("ShaderNodeMapRange")
        lt.inputs[1].default_value, lt.inputs[2].default_value, lt.inputs[3].default_value, lt.inputs[4].default_value = .03, .09, 1.6, 0
        L(v.outputs["Distance"], lt.inputs[0])
        ad = N.new("ShaderNodeMix")
        ad.data_type, ad.blend_type = "RGBA", "ADD"
        ad.inputs[0].default_value = 1
        L(out, ad.inputs[6])
        L(lt.outputs[0], ad.inputs[7])
        out = ad.outputs[2]
    L(out, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def fog(c, s, dens, color):
    ob = box(c, s, None, bevel=0)
    m = bpy.data.materials.new("fog")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links.new
    N.clear()
    o, v = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value, v.inputs["Color"].default_value = dens, lin(color)
    v.inputs["Anisotropy"].default_value = .35
    L(v.outputs[0], o.inputs["Volume"])
    ob.data.materials.append(m)


def camera(loc, target, lens, fstop=None):
    cd = bpy.data.cameras.new("c")
    ob = bpy.data.objects.new("c", cd)
    S.collection.objects.link(ob)
    S.camera = ob
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    CAM[:] = [Vector(loc), Vector(target)]
    cd.sensor_fit, cd.sensor_height, cd.lens, cd.clip_end = "VERTICAL", 24, lens, 2000
    if fstop:
        cd.dof.use_dof, cd.dof.aperture_fstop = True, fstop
        cd.dof.focus_distance = (Vector(target) - Vector(loc)).length


def STONE(sc):
    if DAY:
        return M("#9c8672", .85, kind="brick", scale=.28, color2="#e6d5bb", bump=.5)
    return M("#14152a", .5, kind="cobble", scale=sc, color2="#474a78", bump=.7)


def clouds(y, z, spread, n, size):
    c = M("#ffffff", 1, .22)
    for k in range(n):
        x, q = -spread + 2 * spread * (k + .5) / n + rng.uniform(-14, 14), z + rng.uniform(-.25, .3) * z
        for j in range(6):                                      # round puffs on a flat base
            u = 1 - abs(j - 2.5) / 3.2
            blob((x + (j - 2.5) * size * .62, y + rng.uniform(-4, 4), q + size * .45 * u), size * (.35 + .5 * u) * rng.uniform(.9, 1.1), c, j + k, .1, .85)


HOUSES = [dict(wall="#e9d3b4", roof="#a8402f", shut="#2d6e6a", shop="#1f6f5c", storeys=3), dict(wall="#d98b86", roof="#3c4a86", shut="#f0e2c8"),
          dict(wall="#7fb0c4", roof="#8c3548", shut="#37406e", storeys=3, tower=True), dict(wall="#f0c869", roof="#5a3f7c", shut="#8c3548", shop="#9c2f43"),
          dict(wall="#b9a3d6", roof="#2f5f6e", shut="#5a3f7c", storeys=3), dict(wall="#e8e0d2", roof="#8a4a2c", shut="#2f5f9e", shop="#27518c", storeys=2)]
def protos():
    hs = []
    for h in HOUSES:
        with proto() as c:
            house(**h)
        hs.append(c)
    with proto() as lp:
        lamp()
    ts = []
    for c in (("#e27fb0", "#b84f8d"), ("#5aa85a", "#2f7a4a")):
        with proto() as t:
            tree(*c)
        ts.append(t)
    return hs, lp, ts


def street():
    hs, lp, ts = protos()
    box((0, 60, -.5), (18, 260, 1), M("#3d3f66", .55, kind="cobble", scale=.75, color="#11121f" and "#15162a", bump=.7) if False else
        STONE(.75), bevel=0)
    for s in (-1, 1):
        box((s * 14, 60, .05), (10, 260, .7), M(*(("#c9b79c",) if DAY else ("#4a4766",)), .7, kind="brick", scale=.35, color2="#f3e6cf" if DAY else "#8b87ab", bump=.4), bevel=0)
        box((s * 9.2, 60, .1), (.6, 260, .9), M("#fbf3e4" if DAY else "#a29fbc", .6))
        for k in range(16):
            y = -28 + k * 14.2
            inst(hs[(k * 2 + (s > 0) * 3 + k // 3) % 6], (s * 19, y, .3), s * math.pi / 2, 1)
            if k % 2 == 0:
                inst(lp, (s * 10.6, y + 7, .4), math.pi / 2)
                if k < 9:
                    light((s * 10.6, y + 7, 10.6), "#ffa14d", 9000, .5).data.use_shadow = k < 5
            elif k % 3:
                inst(ts[k % 2], (s * 11.6, y + 6, .4), k, .85)
    for k in range(9):                                          # strings of bulbs across the street
        y = 34 + k * 21
        for q in range(21):
            u = q / 20
            blob((-17 + 34 * u, y, 15.5 - 3.6 * (1 - (2 * u - 1) ** 2)), .15, M(("#ffb45e", "#ff6a4a", "#4ab8ff")[q % 3], .4, 3.5), 1)
    # skyline: clock tower and hills
    box((0, 196, 17), (13, 13, 36), M("#cbb58f", .8, kind="brick", scale=.5, color2="#a18c6c"))
    cyl((0, 196, 42), 10, 16, M("#2f5f6e", .6), 4, .1, (0, 0, math.pi / 4))
    cyl((0, 189.2, 28), 4.2, .5, M("#fff0c4", .4, 3), 32, rot=(1.571, 0, 0))
    for a, l in ((.0, 3.1), (2.2, 2.1)):
        box((math.sin(a) * l / 2, 188.7, 28 + math.cos(a) * l / 2), (.4, .3, l), M("#20182a"), rot=(0, a, 0))
    for k in range(9):
        blob((-160 + k * 40, 290, -10), 48, M(("#6cc04a", "#4fae4e")[k % 2] if DAY else "#26305e", .9), k, .3, .8)


CROWD = [("#3f8fd6", "#2a2f4c", "#8a5a3c", "#1c1416", 0), ("#e8b23a", "#4a3a6a", "#f0bd94", "#a8562a", 1), ("#5aa85a", "#3a2f2a", "#c98f66", "#2b1a14", 2),
         ("#b05ac8", "#26335c", "#f0bd94", "#e0b860", 1), ("#e86a5a", "#394a7a", "#6a4430", "#120c10", 0), ("#f1ece0", "#6a3f2c", "#e8b088", "#7a7a86", 0)]
def crowd(spots):
    for i, (x, y, yaw) in enumerate(spots):
        sh, pa, sk, ha, st = CROWD[i % 6]
        person((x, y, 0 if abs(x) < 9 else .4), yaw, sh, pa, sk, ha, st, walk=.5 * (1 if i % 2 else -1), lamp_lit=i < 9)


def night(density=.006):
    if DAY:
        world("#3b9cf2", "#cfeeff", .85, False)
        light((0, 0, 50), "#fff0d2", 3.9, .02, "SUN", (.7, -.6, 0))
        clouds(330, 120, 230, 5, 17)
        return
    world("#0b1a5e", "#7a4fb8", .62)
    light((0, 0, 50), "#a9b4ff", 1.0, .03, "SUN", (.75, -.45, 0))
    fog((0, 90, 30), (300, 330, 62), density, "#b79ae0")




def render_setup():
    S.render.engine = "BLENDER_EEVEE"
    S.render.resolution_x, S.render.resolution_y = RES
    S.eevee.taa_render_samples = int(opt("--samples", 48))
    for a, v in (("use_shadows", True), ("use_raytracing", True), ("use_fast_gi", True), ("volumetric_tile_size", "4"), ("volumetric_samples", 48),
                 ("volumetric_end", 320.0), ("use_volumetric_shadows", False), ("shadow_ray_count", 2), ("shadow_step_count", 8)):
        try: setattr(S.eevee, a, v)
        except Exception as e: print("skip", a, e)
    S.view_settings.view_transform, S.view_settings.look = "Standard", "None"
    S.view_settings.exposure = .0 if DAY else .35
    ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl, g, hs_, o = (ng.nodes.new(t) for t in ("CompositorNodeRLayers", "CompositorNodeGlare", "CompositorNodeHueSat", "NodeGroupOutput"))
    g.inputs["Type"].default_value = "Bloom"
    for k, v in (("Threshold", 1.0), ("Strength", .15 if DAY else .55), ("Size", .6)): g.inputs[k].default_value = v
    hs_.inputs["Saturation"].default_value = 1.15
    ng.links.new(rl.outputs["Image"], g.inputs["Image"]); ng.links.new(g.outputs["Image"], hs_.inputs["Image"]); ng.links.new(hs_.outputs["Image"], o.inputs[0])
    S.compositing_node_group = ng


def update(t, dur):
    """Everything that moves, at time t of a shot that lasts dur seconds."""
    if not PEOPLE or not hasattr(PEOPLE[0], "base"):
        for p in PEOPLE:
            p.base = (p.root.location.copy(), p.head.rotation_euler.copy(), [a.rotation_euler.copy() for a in p.arms], [a.rotation_euler.copy() for a in p.legs])
    for p in PEOPLE:
        loc, hd, arms, legs = p.base
        if p.walk:                                             # walkers: legs and arms swing, the body travels forward
            w = math.sin(t * 7.5 + p.seed)
            for k, l in enumerate(p.legs): l.rotation_euler.x = w * .62 * (1 if k else -1)
            for k, a in enumerate(p.arms): a.rotation_euler.x = arms[k].x if arms[k].x > 2 else w * .5 * (-1 if k else 1)
            yaw = p.root.rotation_euler.z
            p.root.location = loc + Vector((-math.sin(yaw), math.cos(yaw), 0)) * 3.6 * t * getattr(p, "go", 1) + Vector((0, 0, abs(math.cos(t * 7.5 + p.seed)) * .12))
        else:                                                  # everyone else bobs, looks around, moves their arms
            b = math.sin(t * 5.2 + p.seed)
            if not p.sit: p.root.location.z = loc.z + .07 * max(0, b)
            for k, a in enumerate(p.arms):
                up = arms[k].x > 1.8
                a.rotation_euler.x = arms[k].x + (.32 if up else .07) * math.sin(t * (9 if up else 3) + p.seed + k * PIH)
                a.rotation_euler.y = (.16 * math.cos(t * 9 + p.seed + k)) if up else 0
        p.head.rotation_euler = (hd.x + .05 * math.sin(t * 4 + p.seed), .05 * math.sin(t * 3.1 + p.seed), hd.z + .12 * math.sin(t * 1.7 + p.seed))
    for ob, z0, z1, v, spin, base, rot in FALL:
        ob.location.z = z0 + (base.z - z0 - v * t) % (z1 - z0)
        if spin:
            ob.rotation_euler = [rot[k] + spin[k] * t for k in range(3)]
            ob.location.x = base.x + .3 * math.sin(t * 3 + base.y * 5)
    u = t / max(dur, .01)
    for fn in ANIM: fn(t, u)
    if CAM: S.camera.location = CAM[0].lerp(CAM[1], PUSH[0] * (u * u * (3 - 2 * u) * .5 + u * .5))
    for fn in CAMSHAKE: fn(t, u)


PIH, CAM, PUSH, CAMSHAKE = math.pi / 2, [], [.13], []


def render_anim(out, t0, dur, fps, total):
    """Frames f00000.png... of [t0, t0+dur) from a shot of `total` seconds."""
    render_setup()
    S.render.image_settings.file_format = "JPEG"
    S.render.image_settings.quality = 96
    t = time.time()
    n = round(dur * fps)
    for i in range(n):
        k = round(t0 * fps) + i
        update(k / fps, total)
        S.render.filepath = f"{out}/f{k:05d}.jpg"
        bpy.ops.render.render(write_still=True)
    print(f"RENDERED {SHOT} {n} frames in {time.time() - t:.1f}s = {(time.time() - t) / n:.2f}s each")


def render_still():
    if "--anim" in A:                                          # --anim <start> <seconds> <fps> <shot length>
        i = A.index("--anim")
        return render_anim(OUT, *(float(v) for v in A[i + 1:i + 5]))
    update(1.1, 2)
    render_setup()
    S.render.filepath = OUT
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {SHOT} in {time.time() - t:.1f}s, objects {len(bpy.data.objects)}")
