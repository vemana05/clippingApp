"""Look-dev for our own hand-built town (not the kit's stock sets). Renders one still per shot.
    blender -b --python town/world/lantern_town.py -- <shot> <out.png> [--res 720x1280] [--samples 48]
Shots: street, hero, aerial, bedroom.  1 unit = 1 stud; a person is about 5.4 tall and faces +y at yaw 0."""
import math
import random
import sys
import time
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


def person(loc, yaw=0, shirt="#d8412f", pants="#26335c", skin="#f0bd94", hair="#4a2417", style=0, mood="ok", lamp_on=True,
           walk=0.0, color=GLOW, arms=(0, 0), look=0, lamp_lit=True, jacket=None, sit=False):
    root = bpy.data.objects.new("p", None)
    root.location, root.rotation_euler = loc, (0, 0, yaw)
    CUR[0].objects.link(root)
    cl = lambda c: M(c, .85, kind="noise", scale=14, color2=c, bump=.18)
    def limb(x, z, s, m, ang, tip=None, tipc=None):
        e = bpy.data.objects.new("j", None)
        e.location, e.rotation_euler, e.parent = (x, 0, z), (ang, 0, 0), root
        CUR[0].objects.link(e)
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
    return root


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

# ---------- render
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
S.render.filepath = OUT
t = time.time()
bpy.ops.render.render(write_still=True)
print(f"RENDERED {SHOT} in {time.time() - t:.1f}s, objects {len(bpy.data.objects)}")
