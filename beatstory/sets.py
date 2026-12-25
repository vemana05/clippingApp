"""props, places, lights and the beat-snapping animation"""
import bpy, math, random
import numpy as np
from mathutils import Vector, Quaternion
from people import mat, tubes, balls, lathe, srgb, sst, REST, P
BEAT = .534182; FPS = 30
def fr(b): return b * BEAT * FPS
def link(o): bpy.context.scene.collection.objects.link(o); return o

def obj(name, V, F, m, smooth=True, solid=0, sub=0, bevel=0):
    V = np.asarray(V, float); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], [tuple(f) for f in F]); me.update(); me.materials.append(m)
    me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.ravel())
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(F))
    o = link(bpy.data.objects.new(name, me))
    if bevel: q = o.modifiers.new('b', 'BEVEL'); q.width = bevel; q.segments = 2
    if solid: q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = solid
    if sub: q = o.modifiers.new('u', 'SUBSURF'); q.levels = q.render_levels = sub
    return o

def box(c, s, m, bevel=.01, name='box'):
    c, s = np.array(c), np.array(s) / 2; V = [c + s * [a, b, d] for d in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return obj(name, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, False, bevel=bevel)

def stone(name, c, scale=14, bump=.5, rough=.8, var=.18): return mat(name, c, rough, bump=bump, bscale=scale, var=var)

def arch(w, h, n=9, k=40):
    """cusped Mughal arch outline, open at the bottom: list of (x, z)"""
    sp = h - w * .62; out = []
    pts = []
    for i in range(n * k + 1):
        t = i / (n * k); a = math.pi * t; e = abs(math.sin(a)); r = 1 - .085 * abs(math.sin(math.pi * n * t)) ** .7 * (1 if 0 < t < 1 else 0)
        x = -math.cos(a) * w / 2 * r; z = sp + (e ** .92) * w * .54 * r + .08 * w * max(0, 1 - abs(t - .5) * 9)
        pts.append((x, z))
    return [(-w / 2, 0)] + pts + [(w / 2, 0)]

def wall(x0, x1, z1, arches, y, depth, m, trim=None, trimr=.03):
    """flat wall with arch openings [(centre x, width, height, z0)]"""
    cu = bpy.data.curves.new('wall', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = depth / 2; cu.bevel_depth = .012
    def poly(p): s = cu.splines.new('POLY'); s.points.add(len(p) - 1); [setattr(s.points[i], 'co', (q[0], q[1], 0, 1)) for i, q in enumerate(p)]; s.use_cyclic_u = True
    poly([(x0, -.2), (x1, -.2), (x1, z1), (x0, z1)]); T = []
    for cx, w, h, z in arches: a = [(cx + p[0], z + p[1]) for p in arch(w, h)]; a[0] = (a[0][0], z + .001); poly(a); T.append([(q[0], y - depth / 2 - .01, q[1]) for q in a])
    cu.materials.append(m); o = link(bpy.data.objects.new('wall', cu)); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, y, 0)
    if trim: 
        for off, r in ((1.0, trimr),):
            V, F = tubes(T, [r] * len(T), 8, up=[0, 1, 0]); obj('trim', V, F, trim)
    return o

def light(kind, loc, e, c, size=.5, to=None, spot=None, shadow=True):
    l = bpy.data.lights.new('l', kind); l.energy = e; l.color = srgb(c)[:3] if isinstance(c, str) else c; l.use_shadow = shadow
    if kind == 'AREA': l.size = size
    elif kind == 'SUN': l.angle = size
    else: l.shadow_soft_size = size
    if spot: l.spot_size = math.radians(spot); l.spot_blend = .6
    o = link(bpy.data.objects.new('l', l)); o.location = loc
    if to is not None: o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def flash(o, base, amp, b0, b1, decay=5):
    """light swells on every beat"""
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3):
        ph = (f / fr(1)) % 1; o.data.energy = base * (1 + amp * math.exp(-decay * ph) + .06 * math.sin(f * 1.7) + .05 * math.sin(f * .9 + 1)); o.data.keyframe_insert('energy', frame=f)

def glow(name, c, s):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = srgb(c); e.inputs[1].default_value = s; o = N.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], o.inputs[0])
    return m

def flame(c, s, b0, b1, seed=0):
    rng = np.random.default_rng(seed)
    for i in range(7):
        a = i * 2.4; r = .0 if i == 0 else .05; H = (.42 if i == 0 else rng.uniform(.18, .32)); w = .065 if i == 0 else .038
        V, F = lathe(lambda u, t: (math.cos(u) * w * math.sin(math.pi * min(1, t ** .55)) * (1 - t * .2) + .03 * t * t * math.sin(a), math.sin(u) * w * math.sin(math.pi * min(1, t ** .55)), H * t), 10, 12)
        o = obj('flame', V, F, glow('fl%d' % (i % 3), ['ffb347', 'ff8a1f', 'ff6410'][i % 3], [9, 7, 5][i % 3])); o.location = Vector(c) + Vector((math.cos(a) * r * s, math.sin(a) * r * s, 0)); o.visible_shadow = False
        for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3, 2):
            ph = (f / fr(1)) % 1; k = 1 + .35 * math.exp(-4 * ph) + .16 * math.sin(f * .55 + i * 2) + rng.uniform(-.08, .08); o.scale = (s, s, s * k); o.rotation_euler = (.1 * math.sin(f * .3 + i), .12 * math.sin(f * .37 + i * 1.7), 0); o.keyframe_insert('scale', frame=f); o.keyframe_insert('rotation_euler', frame=f)

def torch(x, y, z, b0, b1, e=60, s=1.0, seed=0, c='ff8a35'):
    iron = mat('iron', '2a211c', .45, .8); br = mat('brass', 'd99a34', .28, 1)
    V, F = tubes([[(x, y, 0), (x, y, z)]], [.022], 10, up=[0, 1, 0]); obj('pole', V, F, iron)
    V, F = lathe(lambda u, t: (x + math.cos(u) * (.03 + .09 * t ** .6), y + math.sin(u) * (.03 + .09 * t ** .6), z + .12 * t), 24, 8); obj('bowl', V, F, br, solid=.01)
    flame((x, y, z + .09), s, b0, b1, seed); l = light('POINT', (x, y - .05, z + .38), e, c, .12); flash(l, e, .7, b0, b1); return l

def sparks(n, lo, hi, b0, b1, up=.9, seed=0, r=.007, c='ffa64d', s=14, drift=.25):
    rng = np.random.default_rng(seed); m = glow('spark' + c, c, s); V, F = balls([(0, 0, 0)], [1], 6); me = None; f0, f1 = fr(b0) - 2, fr(b1) + 2; H = hi[2] - lo[2]
    for i in range(n):
        o = obj('sp', V, F, m) if me is None else link(bpy.data.objects.new('sp', me)); me = o.data; o.visible_shadow = False
        q = rng.uniform(lo, hi); rr = r * rng.uniform(.5, 1.4); o.scale = (rr,) * 3; v = up * rng.uniform(.5, 1.3); a, w = rng.uniform(0, 6), rng.uniform(1, 3)
        for f in np.arange(f0, f1 + 4, 4):
            t = (f - f0) / 30; o.location = (q[0] + drift * math.sin(a + w * t), q[1] + drift * .5 * math.cos(a + w * t), q[2] + v * t); o.keyframe_insert('location', frame=f)

def petals(n, lo, hi, b0, b1, seed=1, fall=1.0, wind=(0, 0), size=.03, cols=('ff8a00', 'ffb000', 'e5261f')):
    rng = np.random.default_rng(seed); mes = []
    for c in cols:
        m = mat('petal' + c, c, .5, emit=.25); g = [(x * (1 - .25 * y * y), y * .8, .35 * x * x + .2 * y * y) for y in np.linspace(-1, 1, 5) for x in (-.6, -.3, 0, .3, .6)]
        o = obj('p', g, [(r * 5 + k, r * 5 + k + 1, r * 5 + k + 6, r * 5 + k + 5) for r in range(4) for k in range(4)], m); mes.append(o.data); bpy.data.objects.remove(o)
    f0, f1 = fr(b0) - 2, fr(b1) + 2
    for i in range(n):
        o = link(bpy.data.objects.new('petal', mes[i % len(mes)])); q = rng.uniform(lo, hi); s = size * rng.uniform(.6, 1.3); o.scale = (s, s, s); v = fall * rng.uniform(.6, 1.3); a = rng.uniform(0, 6, 5); H = hi[2] - lo[2]
        for f in np.arange(f0, f1 + 4, 4):
            t = (f - f0) / 30; o.location = (q[0] + wind[0] * t + .12 * math.sin(a[0] + 2.2 * t), q[1] + wind[1] * t + .12 * math.cos(a[1] + 2 * t), q[2] - v * t); o.rotation_euler = (a[2] + 3.5 * t, a[3] + 2.5 * t, a[4]); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)

def sky(stops, strength=1.0, sun=None, sunc='fff0c8', suns=6, ambient=None):
    """stops: [(elevation -1..1, hex)]; sun: direction"""
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; N = w.node_tree.nodes; L = w.node_tree.links; bg = N['Background']; g = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Generated'], sp.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1; L.new(sp.outputs[2], mr.inputs[0]); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    for i, (p, h) in enumerate(stops): q = e[i] if i < 2 else e.new((p + 1) / 2); q.position = (p + 1) / 2; q.color = srgb(h)
    L.new(mr.outputs[0], r.inputs[0]); out = r.outputs[0]
    if sun:
        d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; d.inputs[1].default_value = Vector(sun).normalized(); nn = N.new('ShaderNodeVectorMath'); nn.operation = 'NORMALIZE'; L.new(g.outputs['Generated'], nn.inputs[0]); L.new(nn.outputs[0], d.inputs[0])
        rr = N.new('ShaderNodeValToRGB'); ee = rr.color_ramp.elements; cs = srgb(sunc)
        for i, (p, k) in enumerate([(.6, 0), (.93, .07), (.988, .25), (.9972, .6), (.9978, suns)]): q = ee[i] if i < 2 else ee.new(p); q.position = p; q.color = (cs[0] * k, cs[1] * k, cs[2] * k, 1)
        L.new(d.outputs['Value'], rr.inputs[0]); a = N.new('ShaderNodeVectorMath'); a.operation = 'ADD'; L.new(out, a.inputs[0]); L.new(rr.outputs[0], a.inputs[1]); out = a.outputs[0]
    L.new(out, bg.inputs[0]); bg.inputs[1].default_value = strength
    return w

def haze(c, density, lo, hi, aniso=.4):
    m = bpy.data.materials.new('haze'); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); v = N.new('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value = srgb(c); v.inputs['Density'].default_value = density; v.inputs['Anisotropy'].default_value = aniso; o = N.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(v.outputs[0], o.inputs['Volume'])
    c0 = (np.array(lo) + hi) / 2; b = box(c0, np.array(hi) - lo, m, 0); b.visible_shadow = False; return b

def ground(m, size=30, amp=.02, n=90, seed=0):
    rng = np.random.default_rng(seed); g = np.linspace(-size / 2, size / 2, n); a = rng.uniform(0, 6, 8)
    V = [(x, y, amp * (math.sin(x * 1.3 + a[0]) + math.sin(y * 1.7 + a[1]) + .5 * math.sin(3.1 * x + 2.3 * y + a[2]))) for y in g for x in g]
    return obj('ground', V, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)], m)

def tiles(m1, m2, s=.6, n=10, y0=-3):
    for a, m in ((0, m1), (1, m2)):
        V, F = [], []
        for i in range(-n, n):
            for j in range(0, 2 * n):
                if (i + j) % 2 != a: continue
                o = len(V); V += [(i * s, y0 + j * s, 0), (i * s + s, y0 + j * s, 0), (i * s + s, y0 + j * s + s, 0), (i * s, y0 + j * s + s, 0)]; F.append((o, o + 1, o + 2, o + 3))
        obj('tiles', V, F, m, False)

def flag(x, y, z, h, w, m, wind=1, seed=0, pole=True, f0=0, f1=420):
    if pole: V, F = tubes([[(x, y, z - 3), (x, y, z + .15)]], [.03], 10, up=[0, 1, 0]); obj('fp', V, F, mat('brass', 'd99a34', .28, 1)); V, F = balls([(x, y, z + .2)], [.075], 14); obj('fb', V, F, mat('brass', 'd99a34', .28, 1))
    nx, ny = 34, 18; V, T = [], []
    for j in range(ny):
        for i in range(nx):
            t = i / (nx - 1); s = j / (ny - 1); L = w * (.62 + .38 * abs(s * 2 - 1) ** 1.0); V.append((x + wind * L * t, y, z - h * s + (s - .5) * -.0)); T.append((t, s))
    V = np.array(V); t, s = np.array(T).T; o = obj('flag', V, [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)], m, solid=.004); o.shape_key_add(name='B')
    A = w * .10 * t ** .7
    for nm, g in (('a', np.cos), ('b', np.sin)): k = o.shape_key_add(name=nm); k.slider_min = -2; ph = 8.5 * t + 1.5 * s; k.data.foreach_set('co', (V + np.c_[-.25 * A * g(2 * ph) * wind, A * g(ph) * 1.3, A * 1.0 * g(ph + .6)]).ravel())
    kb = o.data.shape_keys.key_blocks
    for f in range(f0, f1): a = -f * .42 + seed; kb['a'].value = math.cos(a); kb['b'].value = -math.sin(a); kb['a'].keyframe_insert('value', frame=f); kb['b'].keyframe_insert('value', frame=f)
    return o

def basket(R=.46, H=.62, fill=True, seed=0):
    wic = mat('wicker', 'b9792f', .65, bump=.4, bscale=160, var=.25); wd = mat('wicker2', '7d4a1a', .65, bump=.4, bscale=160, var=.2)
    def b(u, t): r = R * (.80 + .20 * t ** .6); row = int(t * 22 * .999); return (math.cos(u) * r * (1 + .022 * math.sin(26 * u + math.pi * row)), math.sin(u) * r * (1 + .022 * math.sin(26 * u + math.pi * row)), H * t)
    V, F = lathe(b, 208, 89); o = obj('basket', V, F, wic, solid=.012); parts = [o]
    for z, r, k, m in ((H, R * 1.01, .028, wd), (H * .55, R * .985, .016, wd), (.02, R * .82, .026, wd)): V, F = tubes([[(math.cos(u) * r, math.sin(u) * r, z + .006 * math.sin(40 * u)) for u in np.linspace(0, 2 * np.pi, 161)]], [k + .004 * np.sin(np.linspace(0, 2 * np.pi, 161) * 40)], 10); parts.append(obj('rim', V, F, m))
    return parts

def lid(R=.48):
    wic = mat('wicker', 'b9792f', .65, bump=.4, bscale=160, var=.25); wd = mat('wicker2', '7d4a1a', .65)
    V, F = lathe(lambda u, t: (math.cos(u) * R * math.cos(t * 1.5) * (1 + .014 * math.sin(26 * u + math.pi * int(t * 12))), R + math.sin(u) * R * math.cos(t * 1.5), .17 * math.sin(t * 1.5)), 156, 49, True); a = obj('lid', V, F, wic, solid=.012)
    V, F = tubes([[(math.cos(u) * R, R + math.sin(u) * R, 0) for u in np.linspace(0, 2 * np.pi, 97)]], [.022], 10); b = obj('lidrim', V, F, wd); V, F = balls([(0, R, .19)], [.035], 12); c = obj('knob', V, F, mat('brass', 'd99a34', .28, 1)); b.parent = a; c.parent = a
    return a       # hinge at the origin (back edge must be placed by the caller), opens by rotating about x

def sweets(c, R, z, n=90, seed=2, hole=0):
    rng = np.random.default_rng(seed); K = [('ff9a1a', 'l'), ('ffb52e', 'l'), ('fff1d6', 'l'), ('ff7fa8', 'b'), ('8fce5a', 'b'), ('fff1d6', 'b'), ('d1301f', 'l')]; out = []
    for i in range(n):
        a = rng.uniform(0, 6.283); r = math.sqrt(rng.uniform((hole / R) ** 2, .9)) * R; col, kd = K[rng.integers(len(K))]; q = np.array([c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z + rng.uniform(0, .05) + .06 * (1 - r / R)]); m = mat('sweet' + col, col, .4, sss=.15, bump=.6 if kd == 'l' else .1, bscale=120)
        if kd == 'l': V, F = balls([q], [rng.uniform(.036, .046)], 14); o = obj('laddu', V, F, m)
        else: o = box((0, 0, 0), (.075, .075, .035), m, .008); o.location = q; o.rotation_euler = (rng.uniform(-.4, .4), rng.uniform(-.4, .4), a)
        out.append(o)
    return out

# ---------- animation ----------
def ease(t):
    """lands on the beat (t=0), slightly overshoots, settles"""
    a, b = -.30, 0
    if t <= a: return 0
    if t < b: x = (t - a) / (b - a); return 1.06 * x ** 2.2
    return 1 + .06 * math.exp(-7 * t) * math.cos(9 * t)

def full(p, s):
    return {**REST, **p.reach(s)}

def dflt(p, k, like):
    if like[0] == 'e': return ('e', 0, 0, 0)
    if like[0] == 'm': return like
    if k in REST: return REST[k]
    n = P + k; b = p.bdir.get(n); return tuple(b) if b else (0, 0, -1)

def mixv(a, b, k):
    if isinstance(a, dict): return {q: a.get(q, 0) * (1 - k) + b.get(q, 0) * k for q in set(a) | set(b)}
    if isinstance(a, str): return a
    if isinstance(a, (tuple, list)): return tuple(mixv(x, y, k) for x, y in zip(a, b))
    return a * (1 - k) + b * k

def act(p, keys, b0, b1, pulse=1.0, wind=None, extra=None, slow=1.0):
    """keys: [(beat, pose)] -> snaps into each pose on its beat and keyframes every frame"""
    keys = [(b, full(p, s)) for b, s in keys]; names = set().union(*[s.keys() for _, s in keys])
    Z = {'fist': (.25, .25), 'root': (0, 0, 0, 0), 'hip': (0, 0, 0), 'face': {}, 'cape': {}, 'robe': {}}
    for _, s in keys:
        for n in names:
            if n not in s: like = next(q[n] for _, q in keys if n in q); s[n] = Z[n] if n in Z else dflt(p, n, like)
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3):
        b = f / fr(1); s = keys[0][1]
        for bb, nx in keys[1:]:
            e = ease(b - bb)
            if e > 0: s = {n: mixv(s[n], nx[n], e) for n in names}
        s = dict(s); ph = b % 1; hit = math.exp(-5 * ph) * pulse
        sp = s.get('Spine1', ('e', 0, 0, 0)); 
        if sp[0] == 'e': s['Spine1'] = ('e', sp[1] + 2.2 * hit + .8 * math.sin(b * 1.3), sp[2], sp[3])
        h = s.get('Head', ('e', 0, 0, 0))
        if h[0] == 'e': s['Head'] = ('e', h[1] + 2.6 * hit, h[2] + .8 * math.sin(b * .9), h[3])
        if wind is not None and getattr(p, 'capeo', None):
            a = -b * 3.6 * slow; W = wind; c = dict(s.get('cape', {})); c.update(w0=math.cos(a) * W, w1=-math.sin(a) * W, w2=math.cos(1.7 * a) * W, w3=-math.sin(1.7 * a) * W); s['cape'] = c; r = dict(s.get('robe', {})); r.update(r0=math.cos(1.2 * a) * W, r1=-math.sin(1.2 * a) * W); s['robe'] = r
        if extra: s = extra(b, s) or s
        p.apply(s, f)

def camera(keys, b0, b1, punch=.03, fstop=2.2, focus=None, hand=.004, smooth=False):
    """keys: [(beat, loc, target, lens)] eased between; a little zoom kick on every beat"""
    c = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); bpy.context.scene.camera = c; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 36
    if fstop: c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3):
        b = f / fr(1); i = max([j for j, k in enumerate(keys) if k[0] <= b] or [0]); A = keys[i]; B = keys[min(i + 1, len(keys) - 1)]; t = 0 if A is B else (b - A[0]) / (B[0] - A[0]); t = 1 - (1 - min(1, max(0, t))) ** 2.2
        l, g, z = (mixv(A[q], B[q], t) for q in (1, 2, 3)); l = np.array(l) + hand * np.array([math.sin(b * 2.1), 0, math.cos(b * 1.7)])
        c.location = l; c.rotation_euler = (Vector(g) - Vector(l)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = z * (1 + punch * math.exp(-5.5 * (b % 1))); c.data.dof.focus_distance = (Vector(focus if focus else g) - Vector(l)).length
        for q in ('location', 'rotation_euler'): c.keyframe_insert(q, frame=f)
        c.data.keyframe_insert('lens', frame=f); c.data.dof.keyframe_insert('focus_distance', frame=f)
    return c

def linear():
    for a in bpy.data.actions:
        try: fcs = a.fcurves
        except AttributeError: fcs = [fc for l in a.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
        for fc in fcs:
            fc.keyframe_points.foreach_set('interpolation', [1] * len(fc.keyframe_points))


# ---------- crowds ----------
def bake(p, lo, hi, faces=5000, name='bk'):
    """freeze a person into one light mesh; shape key 'k' goes from pose lo to pose hi"""
    from mathutils.kdtree import KDTree
    def snap(spec):
        p.apply(full(p, spec)); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); V, F, M, ms, n = [], [], [], [], 0
        for o in p.meshes:
            if o.hide_render: continue
            e = o.evaluated_get(dg); me = e.to_mesh(); q = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', q); q = q.reshape(-1, 3); mw = np.array(e.matrix_world); V.append(q @ mw[:3, :3].T + mw[:3, 3])
            m = o.data.materials[0]; ms.append(m) if m not in ms else None; k = ms.index(m); F += [tuple(i + n for i in g.vertices) for g in me.polygons]; M += [k] * len(me.polygons); n += len(q); e.to_mesh_clear()
        return np.concatenate(V), F, M, ms
    B, _, _, _ = snap(hi); A, F, M, ms = snap(lo); me = bpy.data.meshes.new(name); me.from_pydata(A.tolist(), [], F); [me.materials.append(m) for m in ms]; me.polygons.foreach_set('material_index', M); me.update()
    o = link(bpy.data.objects.new(name, me)); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, faces / max(1, sum(len(f) - 2 for f in F))); bpy.context.view_layer.update(); new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    n = len(new.vertices); q = np.empty(n * 3); new.vertices.foreach_get('co', q); q = q.reshape(-1, 3); kd = KDTree(len(A)); [kd.insert(x, i) for i, x in enumerate(A.tolist())]; kd.balance(); ix = [kd.find(x)[1] for x in q.tolist()]
    new.attributes.new('tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.ones(n * 4)); new.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q.ravel()); new.polygons.foreach_set('use_smooth', [True] * len(new.polygons))
    t = bpy.data.objects.new('tmp', new); t.shape_key_add(name='Basis'); k = t.shape_key_add(name='k'); k.slider_max = 2; k.data.foreach_set('co', (q + (B - A)[ix]).ravel())
    for m in p.meshes: bpy.data.objects.remove(m)
    bpy.data.objects.remove(p.arm); return new

def cheer(me, b0, b1, ph=0, lo=.25, hi=1.0, div=1, decay=2.6, floor=0):
    kb = me.shape_keys.key_blocks['k']
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3):
        x = ((f / fr(1) + ph) / div) % 1; up = 1 - (1 - min(1, x / .14)) ** 2 if x < .14 else math.exp(-decay * (x - .14)); pre = 0; kb.value = floor + lo + (hi - lo) * up; kb.keyframe_insert('value', frame=f)

def scatter(mes, pts, yaw=0, jit=12, seed=0, s=(.93, 1.07)):
    rng = np.random.default_rng(seed); out = []
    for i, q in enumerate(pts):
        o = link(bpy.data.objects.new('cr', mes[rng.integers(len(mes))])); o.location = q; o.rotation_euler = (0, 0, math.radians(yaw + rng.uniform(-jit, jit))); o.scale = (rng.uniform(*s),) * 3; out.append(o)
    return out

def field(x0, x1, y0, y1, z, step, seed=0, slope=0, keep=None):
    rng = np.random.default_rng(seed); P_ = []
    for j, y in enumerate(np.arange(y0, y1, step * .95)):
        for x in np.arange(x0, x1, step): 
            q = (x + (j % 2) * step / 2 + rng.uniform(-.18, .18) * step, y + rng.uniform(-.2, .2) * step, z + slope * (y - y0))
            if keep is None or keep(q): P_.append(q)
    return P_

# ---------- sea and ships ----------
def ocean(b0, b1, size=60, scale=.55, chop=1.1, c='0d4a6b', speed=1.0, y=0, n=2):
    me = bpy.data.meshes.new('sea'); me.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0)], [], [(0, 1, 2)]); me.materials.append(mat('sea' + c, c, .10, spec=.7)); o = link(bpy.data.objects.new('sea', me)); m = o.modifiers.new('o', 'OCEAN'); m.geometry_mode = 'GENERATE'; m.repeat_x = m.repeat_y = n; m.spatial_size = size; m.size = 1; m.resolution = m.viewport_resolution = 14; m.wave_scale = scale; m.choppiness = chop; m.wind_velocity = 9; m.wave_alignment = .3; m.random_seed = 3; o.location = (-0, y, 0)
    p = o.modifiers.new('sm', 'SMOOTH') if 0 else None
    for f in (int(fr(b0)) - 2, int(fr(b1)) + 3): m.time = f / 30 * speed; m.keyframe_insert('time', frame=f)
    return o

def ship(name, L=7.0, sail='f3e6c8', stripe='ff6a00', b0=0, b1=8, seed=0):
    """wooden war galley, bow toward -Y; returns the parent empty"""
    E = link(bpy.data.objects.new(name, None)); keep = set(bpy.data.objects); wd = mat('hull', '6b3a1c', .55, bump=.5, bscale=30, var=.25); dk = mat('deck', 'a8743c', .6, bump=.3, bscale=40, var=.2); gold = mat('gold', 'f2b23c', .22, 1); w = L * .15; nu, nv = 60, 12; V = []
    for i in range(nu):
        t = i / (nu - 1); y = L * (t - .5); k = max(.02, math.sin(math.pi * min(1, .10 + t * .82)) ** .55 * (1 if t > .3 else (t / .3) ** .55 + .02)); top = .9 + .9 * (max(0, .35 - t) / .35) ** 2 + .75 * (max(0, t - .7) / .3) ** 1.6
        for j in range(nv): a = j / (nv - 1); ang = math.pi * a; cx = -math.cos(ang); V.append((w * k * math.copysign(abs(cx) ** .55, cx), y - .5 * (1 - math.sin(ang)) * (max(0, .25 - t) / .25), top - (top + .55) * math.sin(ang) ** .75))
    F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]; F.append(tuple((nu - 1) * nv + j for j in range(nv))); F.append(tuple(range(nv))[::-1]); v, f = tubes([[(0, L * -.5 - .03, 1.95), (0, L * -.5 - .05, 1.2), (0, L * -.5 + .02, .4), (0, L * -.5 + .25, -.3)]], [.13], 10); obj('stem', v, f, gold); obj('hull', V, F, wd, solid=.05)
    V = np.array(V).reshape(nu, nv, 3)
    for sd in (0, nv - 1): v, f = tubes([V[:, sd]], [.055], 8); obj('rail', v, f, gold); v, f = tubes([V[:, 1 if sd == 0 else nv - 2]], [.04], 8); obj('rail', v, f, dk)
    dv = np.concatenate([V[:, 0] * [.98, 1, 1] - [0, 0, .28], V[:, -1] * [.98, 1, 1] - [0, 0, .28]]); obj('deck', dv, [(i, i + 1, nu + i + 1, nu + i) for i in range(nu - 1)], dk)
    for my, h, sw in ((-.6, 5.2, 2.5), (1.55, 4.3, 2.0)):
        v, f = tubes([[(0, my, .3), (0, my, h + .5)]], [.075], 10, up=[0, 1, 0]); obj('mast', v, f, wd); v, f = tubes([[(-sw * .62, my - .15, h * .98), (sw * .62, my - .15, h * .98)]], [.055], 10); obj('yard', v, f, wd); nn = 26; sv = []
        for a in range(nn):
            t = a / (nn - 1)
            for q in range(nn): u = q / (nn - 1) * 2 - 1; bl = .75 * math.sin(math.pi * min(1, t * .95 + .05)) ** .8 * (1 - .45 * u * u); sv.append((u * sw * (.58 + .06 * t), my - .15 - bl, h * .97 - (h - 1.5) * t + .12 * u * u * t))
        F = [(a * nn + q, a * nn + q + 1, (a + 1) * nn + q + 1, (a + 1) * nn + q) for a in range(nn - 1) for q in range(nn - 1)]; o = obj('sail', sv, F, mat('sail' + sail, sail, .7, bump=.3, bscale=60, var=.06, emit=.06), solid=.015); o.data.materials.append(mat('stripe' + stripe, stripe, .6, emit=.12)); o.data.polygons.foreach_set('material_index', [1 if (i % (nn - 1)) in (4, 5, 6, 18, 19, 20) else 0 for i in range(len(F))])
        flag(0, my, h + .95, .42, 1.3, mat('bhagwa', 'ff6a00', .55, sheen=.1, var=.08, emit=.35), 1, seed + my, pole=False)
    for o in set(bpy.data.objects) - keep: 
        if o.parent is None: o.parent = E
    return E

def sail_on(E, x, y, b0, b1, vy=-.5, z=-.15, seed=0, yaw=0, amp=1.0):
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3, 2): t = f / 30; E.location = (x, y + vy * t, z + .16 * amp * math.sin(1.5 * t + seed)); E.rotation_euler = (.045 * amp * math.sin(1.3 * t + seed + 1), .05 * amp * math.sin(1.05 * t + seed), math.radians(yaw)); E.keyframe_insert('location', frame=f); E.keyframe_insert('rotation_euler', frame=f)


# ---------- fighting ----------
def burst(c, b, n=46, seed=0, pw=1.0, col=('ffd27a', 'ff8a2a', 'fff4d0'), life=.75):
    """sparks thrown from a sword clash exactly on beat b, plus a flash of light"""
    rng = np.random.default_rng(seed); f0 = fr(b); V, F = tubes([[(0, 0, z) for z in (-.5, -.2, .2, .5)]], [np.array([.1, 1, .8, .1])], 5, up=[0, 1, 0]); mes = []
    for q in col: o = obj('bs', V, F, glow('spk' + q, q, 22)); mes.append(o.data); bpy.data.objects.remove(o)
    for i in range(n):
        o = link(bpy.data.objects.new('bs', mes[i % len(mes)])); o.visible_shadow = False; d = rng.normal(size=3); d /= np.linalg.norm(d); d[2] = abs(d[2]) * .9 + .1; sp = rng.uniform(1.4, 5.2) * pw; L = rng.uniform(.4, 1) * life; w = rng.uniform(.0035, .008); o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=int(f0) - 1)
        for f in range(int(math.ceil(f0)), int(f0 + L * 30) + 2):
            t = max(0, (f - f0) / 30); dr = math.exp(-1.8 * t); p = np.array(c) + d * sp * (1 - dr) / 1.8 + [0, 0, -3.2 * t * t]; v = d * sp * dr + [0, 0, -6.4 * t]; k = max(0, 1 - t / L); o.location = p; o.rotation_euler = Vector(v).to_track_quat('Z', 'Y').to_euler(); o.scale = (w * k ** .5, w * k ** .5, (.03 + .035 * np.linalg.norm(v)) * k)
            for q in ('location', 'rotation_euler', 'scale'): o.keyframe_insert(q, frame=f)
        o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=int(f0 + L * 30) + 3)
    l = light('POINT', c, 0, 'ffc070', .08); st = glow('star', 'fff2c8', 30); sv, sf = balls([(0, 0, 0)], [1], 10); s = obj('core', sv, sf, st); s.location = c; s.visible_shadow = False
    for f in range(int(f0) - 2, int(f0) + 14): t = (f - f0) / 30; k = math.exp(-13 * t) if t >= -.01 else 0; l.data.energy = 420 * k * pw; l.data.keyframe_insert('energy', frame=f); s.scale = (.055 * k * pw,) * 3; s.keyframe_insert('scale', frame=f)

def orbit(b0, b1, centre, ang, rad, hgt, lens, fstop=2.8, punch=.05, roll=None, tz=0):
    """camera on a circle; every argument is a function of the beat"""
    c = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); bpy.context.scene.camera = c; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 36; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop; prev = None; c.rotation_mode = 'QUATERNION'
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3):
        b = f / fr(1); a = math.radians(ang(b)); r = rad(b); l = np.array(centre) + [math.sin(a) * r, -math.cos(a) * r, 0]; l[2] = hgt(b); g = np.array(centre) + [0, 0, tz]; q = (Vector(g) - Vector(l)).to_track_quat('-Z', 'Y')
        if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll(b)))
        if prev and prev.dot(q) < 0: q = -q
        prev = q; c.location = l; c.rotation_quaternion = q; c.data.lens = lens(b) * (1 + punch * math.exp(-5.5 * (b % 1))); c.data.dof.focus_distance = (Vector(g) - Vector(l)).length - .25
        c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f); c.data.keyframe_insert('lens', frame=f); c.data.dof.keyframe_insert('focus_distance', frame=f)
    return c

def whip(b, step=90, soft=.25):
    """steady drift plus a hard swing right after each beat"""
    k = math.floor(b); x = b - k; return step * (k + soft * x + (1 - soft) * (1 - (1 - min(1, x / .62)) ** 3))

def strike(H, zc, D, hd=(0, -1, .25), elbow=(-.8, .2, -.5), xo=0):
    """pose bits that put the blade through the shared clash point (xo, -D/2, zc)"""
    hd = np.array(hd, float); hd /= np.linalg.norm(hd); palm = np.array(H) + hd * .10; d = np.array([xo, -D / 2, zc]) - palm; d /= np.linalg.norm(d)
    return {'RightReach': (*H, *elbow), 'RightHand': ('m', *hd, *d)}
