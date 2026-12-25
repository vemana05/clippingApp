"""Maharana Pratap film, one shot at a time. blender -b -P pratap_film.py -- <shot> <outdir> [scale] [every nth frame] [samples] [f=N ...]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import people, look, sets, beast
from people import mat, guard, woman, tubes, lathe, balls
from sets import *
from pratap import pratap, warrior, mount, RIDE
from mathutils import Vector
import warp
sets.BEAT = 60 / 98.25 if sys.argv[sys.argv.index('--') + 1] not in ('poster', 'portrait', 'gallop') else .534182
SHOTS = {'poster': (0, 1), 'portrait': (0, 1), 'gallop': (0, 10), 'court': (0, 4), 'envoy': (4, 8), 'burn': (8, 13), 'army': (13, 17), 'charge': (17, 21), 'clash': (21, 25), 'whip': (25, 29), 'tusk': (29, 33), 'run': (33, 37), 'rear': (37, 41), 'rear2': (41, 45), 'hit': (45, 49), 'ring': (49, 53), 'jhala': (53, 57), 'stand': (57, 62), 'fall': (62, 65), 'leap': (65, 68), 'death': (68, 71), 'cave': (71, 74), 'forts': (74, 78), 'peak': (78, 84), 'dawn': (84, 92), 'hook': (0, 4), 'bond': (10, 13), 'burst': (53, 57), 'flee': (57, 62), 'limp': (62, 65), 'sink': (68, 72), 'kneel': (72, 78), 'shrine': (78, 84), 'finale': (84, 92)}
a = sys.argv[sys.argv.index('--') + 1:]; ARGS = a; S = a[0]; OUT = a[1]; SC = float(a[2]) if len(a) > 2 else 1; NTH = int(a[3]) if len(a) > 3 else 1; SMP = int(a[4]) if len(a) > 4 else 48
b0, b1 = SHOTS[S]; SHOT = S; T0 = time.time(); scn = look.setup(int(1080 * SC), int(1920 * SC), SMP); gold = mat('gold', 'f2b23c', .22, 1)
STAND = {'LeftUpLeg': (.10, -.02, -1), 'RightUpLeg': (-.10, -.02, -1), 'LeftLeg': (.05, .05, -1), 'RightLeg': (-.05, .05, -1)}
def mountains(seed=0, cols=('5a2a3a', '8a4a50', 'c4735c', 'e59a6a', 'f3b880'), y0=26, base=-4):
    rng = np.random.default_rng(seed)
    for i, c in enumerate(cols):
        y = y0 + i * 18; n = 260; xs = np.linspace(-70 - 14 * i, 70 + 14 * i, n); h = np.zeros(n)
        for o in range(1, 7): h += np.abs(np.sin(xs * .035 * 1.9 ** o / (1 + .25 * i) + rng.uniform(0, 6))) * (5.2 / 1.75 ** o)
        h = np.clip(h, 0, 5.6 + .5 * i) * (1 + .22 * i) + base          # flat topped, like the Sahyadri hills
        V = [(x, y + .8 * math.sin(x), z) for x, z in zip(xs, h)] + [(x, y, -40) for x in xs]; m = glow('mt%s' % c, c, .85); obj('mt', V, [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], m, False)

def mist(y, z, c, seed=0, s=60, h=6, a=.8):
    m = bpy.data.materials.new('mist'); m.use_nodes = True; m.surface_render_method = 'BLENDED'; N = m.node_tree.nodes; L = m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); mx = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent'); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = srgb(c); e.inputs[1].default_value = 1
    g = N.new('ShaderNodeAttribute'); g.attribute_name = 'rest'; n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .16; n.inputs['Detail'].default_value = 6; L.new(g.outputs['Vector'], n.inputs['Vector']); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'fade'; k = N.new('ShaderNodeMapRange'); k.inputs[1].default_value = .38; k.inputs[2].default_value = .66; L.new(n.outputs[0], k.inputs[0]); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(k.outputs[0], mu.inputs[0]); L.new(at.outputs['Fac'], mu.inputs[1]); L.new(mu.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    V = [(x, y, z + h * (q - .5) + seed * 0) for q in np.linspace(0, 1, 12) for x in np.linspace(-s, s, 40)]; ob = obj('mist', V, [(j * 40 + i, j * 40 + i + 1, (j + 1) * 40 + i + 1, (j + 1) * 40 + i) for j in range(11) for i in range(39)], m, False); fd = np.repeat(np.sin(np.pi * np.linspace(0, 1, 12)) * a, 40); ob.data.attributes.new('fade', 'FLOAT', 'POINT').data.foreach_set('value', fd); ob.visible_shadow = False
    ob.keyframe_insert('location', frame=0); ob.location.x = 1.5 * (1 if seed % 2 else -1); ob.keyframe_insert('location', frame=320); return ob

def A_(p, c, e, col, s, to): return light('AREA', p, e, col, s, to=to)
DAWN = [(-1, '6a3a20'), (-.03, 'ffc878'), (.07, 'ff9a5a'), (.2, 'e8707a'), (.42, '8a5aa8'), (.75, '3a4a9a'), (1, '26357c')]
REAR = {'ThL': 42, 'ThR': 34, 'GaL': 6, 'GaR': 12, 'HoL': -10, 'HoR': -12, 'ShL': -52, 'ShR': -34, 'FoL': -30, 'FoR': -40, 'CaL': 95, 'CaR': 80, 'FeL': 45, 'FeR': 45, 'Neck1': 14, 'Neck2': 12, 'Head': -8, 'T1': 20}
LANCE = {**RIDE, 'Spine1': ('e', 16, 0, 0), 'Head': ('e', -8, 0, 0), 'RightReach': (-.36, .02, 1.42, -1, .5, -.2), 'RightHand': ('m', -.2, -.9, .2, .1, -1, -.12), 'face': {'brow_down': 1, 'open': .8}, 'cape': {'blow': .8, 'side': .2}}
RAISE = {**RIDE, 'Spine1': ('e', 26, 0, 0), 'Head': ('e', -6, 6, 0), 'RightReach': (-.38, .02, 1.98, -1, .3, .2), 'RightHand': ('m', -.2, -.5, .8, -.12, -.40, 1), 'face': {'brow_down': 1, 'open': 1}, 'cape': {'blow': .9, 'side': .35, 'wide': .4}}
def grass(n, lo, hi, seed=0, c='8a8a3a', keep=None):
    rng = np.random.default_rng(seed); ps = []
    for i in range(n):
        x, y = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1])
        if keep and not keep(x, y): continue
        for k in range(7): a = rng.uniform(0, 6.28); h = rng.uniform(.10, .30); ps.append([(x + .05 * math.cos(a) + math.cos(a) * h * .55 * q * q, y + .05 * math.sin(a) + math.sin(a) * h * .55 * q * q, h * q) for q in (0, .35, .7, 1)])
    V, F = tubes(ps, [np.array([.010, .008, .005, .0006])] * len(ps), 3); obj('grass', V, F, mat('grass' + c, c, .7, var=.35))
def rocks(n, lo, hi, seed=0, s=(.05, .30), keep=None):
    rng = np.random.default_rng(seed); m = stone('rock', '8a5a40', 5, .9, .9, .3)
    for i in range(n):
        x, y, r = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1]), rng.uniform(*s) ** 1.0
        if keep and not keep(x, y): continue
        V, F = balls([(0, 0, 0)], [r], 9); V = np.array(V) * (1 + rng.normal(0, .09, (len(V), 1))) * [1, 1.2, .7]; obj('rock', V + [x, y, r * .25], F, m)
def clods(evs, seed=0, back=(0, 1, 0), c='7a4a2c'):
    """dirt kicked up: evs = [(beat, (x, y))]"""
    rng = np.random.default_rng(seed); V, F = balls([(0, 0, 0)], [1], 6); o = obj('clod', V, F, mat('clod', c, .9, var=.3)); me = o.data; bpy.data.objects.remove(o)
    for b, p in evs:
        for i in range(26):
            o = link(bpy.data.objects.new('clod', me)); r = rng.uniform(.010, .046); v = np.array(back) * rng.uniform(1.0, 4.0) + [rng.normal(0, .8), rng.normal(0, .5), rng.uniform(1.2, 3.6)]; g0 = int(math.ceil(fr(b))); o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=g0 - 1)
            for f in range(g0, g0 + 24): t = (f - fr(b)) / 30; q = np.array([p[0], p[1], .03]) + v * t + [0, 0, -4.9 * t * t]; k = r if q[2] > 0 else 0; o.location = q; o.scale = (k, k, k); o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
def riders(kind='mewar', n=3, faces=9000):
    """stand-in mounted soldiers, frozen in a gallop: list of (horse mesh parts, rider) is heavy, so used sparingly"""
    return []

if S == 'poster':
    sky(DAWN, .85, (-.16, 1, .16), 'ffe2a0', 9); mountains(3, ('6a3c44', '8a4c4c', 'b0685a', 'd08a68', 'e8aa80'), y0=30, base=-2); ground(stone('dirt', 'a8744a', 3, .7, .9, .3), 90, .03); grass(260, (-6, -4), (6, 12), 2, keep=lambda x, y: abs(x) > 1.0 or y > 2.5); rocks(40, (-5, -2.4), (5, 9), 3, keep=lambda x, y: abs(x) > 1.4 or y < -1.6)
    E = beast.elephant(); E.pose({**beast.ewalk(.32, .8), 'P1': -26, 'P2': -40, 'P3': -40, 'P4': -35, 'P5': -30, 'Head': (-10, 0, -6)}, loc=(2.05, 6.0, 0), yaw=-20)
    m = guard('Man', '1c5a78', 'e0a020', 9, 1, .2, '9a6038'); m.held('Right', 'sword'); e = E.seat(); m.arm.parent = e; m.apply({**STAND, 'root': (0, .05, 2.62, 0), 'RightReach': (-.40, -.05, 1.95, -1, .2, .1), 'RightHand': ('m', -.3, -.9, .2, .1, .1, 1), 'LeftReach': (.42, -.42, 1.05, 1, .2, -.2), 'fist': (.7, 1.1), 'face': {'brow_down': 1, 'open': .8}})
    d = guard('Mah', 'c9a878', 'b8431c', 12, 0, 0, '7a4a2e'); e2 = E.seat('Head'); d.arm.parent = e2; d.apply({'root': (0, -1.08, 1.80, 0), 'LeftUpLeg': (.70, -.6, -.35), 'RightUpLeg': (-.70, -.6, -.35), 'LeftLeg': (0, -.1, -1), 'RightLeg': (0, -.1, -1), 'LeftReach': (.16, -.40, 1.0, 1, .2, -.3), 'RightReach': (-.16, -.40, 1.0, -1, .2, -.3), 'fist': (.8, .8), 'Spine1': ('e', 14, 0, 0)})
    h = beast.horse(); p = pratap(spear=True); r = mount(p, h); p.apply({**RAISE, 'root': r}); h.pose(REAR, loc=(-.62, .3, 0), yaw=66, pitch=-44, stand=['HfL', 'HfR'], wind=1.1, t=.3)
    cols = (('6a2a2a', '2b2b3a'), ('27506b', 'c98a1e'), ('4a5a2a', '8c1526')); ms = []
    for i, (c1, c2) in enumerate(cols): g = guard('G%d' % i, c1, c2, 60 + i, lod=0, full=.4 * i, skin=['7a4a2e', '8f5a38', '6a3e26'][i]); g.held('Right', 'spear' if i != 1 else 'sword'); ms.append(bake(g, {**STAND, 'RightReach': (-.42, -.30, 1.35, -1, .1, -.4), 'RightHand': ('m', -.1, -.9, .2, .05, -.12, 1), 'fist': (.6, 1.0)}, {**STAND, 'LeftUpLeg': (.12, -.45, -1), 'RightUpLeg': (-.14, .30, -1), 'RightReach': (-.38, -.12, 1.80, -1, .1, -.1), 'RightHand': ('m', -.1, -.8, .4, .08, -.35, 1), 'LeftArm': (.6, -.4, -.3), 'fist': (.6, 1.0), 'face': {'open': .9, 'brow_down': 1}}, 5200))
    [cheer(q, b0, b1, 0, 0, 1) for q in ms]; scatter(ms, field(-7, 7, 6.8, 20, 0, 1.0, 4, keep=lambda q: abs(q[0] - 1.5) > 1.5 or q[1] > 10), 0, 14, 3)
    for i, (x, y, z, c) in enumerate(((-2.6, 6.5, 5.2, 'e8600c'), (-4.2, 10, 6, 'b00f18'), (4.4, 8.5, 5.6, '0e6a44'), (3.6, 13, 6.4, '0e6a44'), (-1.6, 14, 6.4, 'e8600c'))): flag(x, y, z, .9, 1.7, mat('fl' + c, c, .6, emit=.12), 1, i)
    sparks(140, (-3, -2.5, 0), (3, 5, 5), b0, b1, up=.5, seed=4, c='ffd080'); A_((2.2, -4.6, 2.6), 0, 420, 'fff0dc', 1.4, (-.3, 0, 2.0)); A_((-3.0, 2.2, 3.6), 0, 700, 'ff9a50', 1.4, (-.2, .2, 2.0)); A_((3.2, 1.8, 3.2), 0, 420, 'ffb870', 1.2, (-.2, .2, 2.0)); A_((-3.2, -3.0, 1.2), 0, 150, '8fa8ff', 2, (-.2, 0, 1.6)); A_((2.5, 0, 5), 0, 500, 'ffe0c0', 2, (1.5, 5.5, 3)); camera([(0, (.35, -6.0, .62), (.20, .4, 2.35), 33)], b0, b1, punch=0, focus=(-.1, -.4, 2.4), fstop=5)

if S == 'portrait':
    sky(DAWN, .8, (-.12, 1, .10), 'ffe2a0', 9); mountains(3, ('6a3c44', '8a4c4c', 'b0685a', 'd08a68', 'e8aa80'), y0=30, base=-2); ground(stone('dirt', 'a8744a', 3, .7, .9, .3), 90, .03); h = beast.horse(); p = pratap(spear=True); r = mount(p, h); h.pose({'Neck1': (6, 0, 0), 'Neck2': (4, 0, -8), 'Head': (6, 0, -10)}, yaw=28, stand=['FeL', 'FeR', 'HfL', 'HfR'], wind=.8, t=.2); p.apply({**RIDE, 'root': r, 'RightReach': (-.42, -.10, 1.35, -1, .2, -.4), 'RightHand': ('m', -.2, -.9, .2, .05, -.1, 1), 'Head': ('e', 2, -18, 0), 'face': {'brow_down': .8}, 'cape': {'blow': .7, 'side': .5, 'wide': .4}})
    sparks(120, (-3, -3, .6), (3, 5, 4), b0, b1, up=.4, seed=4, c='ffd080'); A_((1.8, -3.6, 3.0), 0, 260, 'fff0dc', 1.2, (0, -.4, 2.1)); A_((-2.4, 1.6, 3.4), 0, 420, 'ff9a50', 1.2, (0, -.2, 2.1)); A_((2.6, 1.6, 3.0), 0, 300, 'ffb870', 1.2, (0, -.2, 2.1)); A_((-2.8, -2.6, 1.8), 0, 80, '8fa8ff', 1.6, (0, -.4, 2.0)); camera([(0, (.75, -4.6, 1.75), (.16, -.5, 2.10), 48)], b0, b1, punch=0, focus=(0, -.2, 2.4), fstop=4)

if S == 'gallop':
    V_ = 5.6; sky(DAWN, .85, (-.45, 1, .14), 'ffe2a0', 9); mountains(5, ('6a3c44', '8a4c4c', 'b0685a', 'd08a68', 'e8aa80'), y0=34, base=-2); ground(stone('dirt', 'a8744a', 3, .7, .9, .3), 170, .02, 170); lane = lambda x, y: abs(y - 0) > .95
    grass(2600, (-66, -5), (12, 16), 2, keep=lane); rocks(300, (-66, -5), (12, 18), 3, keep=lane); h = beast.horse(); p = pratap(spear=True); r = mount(p, h); X = lambda b: 4 - V_ * b
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): b = f / fr(1); h.pose(beast.gallop(b), loc=(X(b), 0, beast.bounce(b)), yaw=-90, frame=f, wind=1.3, t=b)
    act(p, [(0, {**LANCE, 'root': r}), (8, {**RAISE, 'root': r, 'Spine1': ('e', 10, 0, 0)})], b0, b1, pulse=.6, wind=1.2, extra=lambda b, s: {**s, 'hip': (0, 0, .035 + .035 * math.sin(2 * math.pi * b))})
    clods([(k + o, (X(k + o) - w, sx)) for k in range(0, 10) for o, w, sx in ((.02, -.5, .16), (.13, -.5, -.16), (.42, .6, .16), (.55, .6, -.16))], back=(1, 0, 0)); E = link(bpy.data.objects.new('E', None)); K = [A_((-1.8, -4.6, 3.0), 0, 380, 'fff0dc', 1.4, (0, 0, 1.7)), A_((2.2, 3.0, 3.6), 0, 560, 'ff9a50', 1.4, (0, 0, 1.7)), A_((-3.0, 2.4, 3.0), 0, 380, 'ffb870', 1.2, (0, 0, 1.7)), A_((3, -3, 1.6), 0, 120, '8fa8ff', 2, (0, 0, 1.4))]
    for l in K: l.parent = E
    for f in (int(fr(b0)) - 2, int(fr(b1)) + 3): E.location = (X(f / fr(1)), 0, 0); E.keyframe_insert('location', frame=f)
    c = camera([(0, (0, -6, 1), (0, 0, 1.6), 34)], b0, b1, punch=0); KC = [(0, (.6, -7.0, .75), (.0, 0, 1.52), 33), (4, (-3.6, -4.6, .55), (-.1, 0, 1.62), 33), (7, (-5.4, -1.2, .9), (-.1, 0, 1.66), 36), (10, (-4.4, .6, 1.5), (0, 0, 1.75), 36)]
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3):
        b = f / fr(1); i = max([j for j, q in enumerate(KC) if q[0] <= b] or [0]); P_, Q_ = KC[i], KC[min(i + 1, len(KC) - 1)]; t = 0 if P_ is Q_ else (b - P_[0]) / (Q_[0] - P_[0]); t = min(1, max(0, t)); t = t * t * (3 - 2 * t); l, g = (np.array(P_[j]) * (1 - t) + np.array(Q_[j]) * t + [X(b), 0, .012 * math.sin(b * 9) if j == 1 else 0] for j in (1, 2)); c.location = l; c.rotation_euler = (Vector(g) - Vector(l)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = (P_[3] * (1 - t) + Q_[3] * t) * (1 + .05 * math.exp(-5.5 * (b % 1))); c.data.dof.focus_distance = (Vector(g) - Vector(l)).length - .3; c.data.dof.aperture_fstop = 4; [c.keyframe_insert(q, frame=f) for q in ('location', 'rotation_euler')]; c.data.keyframe_insert('lens', frame=f); c.data.dof.keyframe_insert('focus_distance', frame=f)

# ---- soft fire and smoke materials ----
_glow0 = sets.glow
def _soft(name, ramp, alo, ahi, strength=None, zk=.45, nk=.55, ns=3.0, base=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; N = T.nodes; N.clear(); L = T.links.new
    try: m.surface_render_method = 'DITHERED'
    except Exception: pass
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs[0]); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = ns; no.inputs['Detail'].default_value = 4; L(tc.outputs['Generated'], no.inputs['Vector'])
    def M(op, a, b):
        q = N.new('ShaderNodeMath'); q.operation = op
        for i, x in enumerate((a, b)):
            if hasattr(x, 'links'): L(x, q.inputs[i])
            else: q.inputs[i].default_value = x
        return q.outputs[0]
    fac = M('ADD', M('ADD', M('MULTIPLY', lw.outputs['Facing'], .8), M('MULTIPLY', sp.outputs[2], zk)), M('MULTIPLY', M('SUBTRACT', no.outputs[0], .5), nk)); cr = N.new('ShaderNodeValToRGB'); E = cr.color_ramp.elements
    while len(E) < len(ramp): E.new(.5)
    for e, (p, c) in zip(E, ramp): e.position = p; e.color = srgb(c)
    L(fac, cr.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; L(fac, mr.inputs[0]); mr.inputs[1].default_value = alo; mr.inputs[2].default_value = ahi; mr.inputs[3].default_value = 1; mr.inputs[4].default_value = 0; tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); L(mr.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1])
    if strength: sh = N.new('ShaderNodeEmission'); L(cr.outputs[0], sh.inputs[0]); sh.inputs[1].default_value = strength; L(sh.outputs[0], mx.inputs[2])
    else:
        sh = N.new('ShaderNodeBsdfDiffuse'); L(cr.outputs[0], sh.inputs[0]); ge = N.new('ShaderNodeNewGeometry'); sz = N.new('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'], sz.inputs[0]); em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = srgb('ff6a20'); L(M('MULTIPLY', M('MAXIMUM', M('MULTIPLY', sz.outputs[2], -1.0), 0.0), .16), em.inputs[1]); ad = N.new('ShaderNodeAddShader'); L(sh.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], mx.inputs[2])
    o = N.new('ShaderNodeOutputMaterial'); L(mx.outputs[0], o.inputs[0]); return m
def glow(name, c, s_):
    if name[:2] in ('fl', 'fb') or name == 'afl': return _soft('fire' + name, [(0, 'ffd25a'), (.30, 'ffa428'), (.58, 'ff5c0a'), (.95, 'b41c00')], .34, .96, 1.75 if name != 'afl' else 1.9)
    return _glow0(name, c, s_)
sets.glow = glow
def flame(c, s, b0, b1, seed=0):
    """licking flames: thin tongues that bend and climb, stronger on every beat"""
    rng = np.random.default_rng(seed + 77)
    for i in range(6):
        a = i * 2.4 + seed; r0 = 0 if i == 0 else rng.uniform(.03, .085); H = .46 if i == 0 else rng.uniform(.18, .38); w = .058 if i == 0 else rng.uniform(.026, .044); nu, nv = 10, 16; ph = rng.uniform(0, 6)
        def shape(q, amp=1): return np.array(lathe(lambda u, t: (math.cos(u) * w * (math.sin(math.pi * min(1, t ** .5)) ** .8 * (1 - .75 * t) + .002) + amp * .062 * t ** .9 * math.sin(6.4 * t - q + ph), math.sin(u) * w * (math.sin(math.pi * min(1, t ** .5)) ** .8 * (1 - .75 * t) + .002) + amp * .03 * t * math.cos(5 * t - q), H * t), nu, nv)[0])
        F = lathe(lambda u, t: (0, 0, 0), nu, nv)[1]; o = obj('flame', shape(0, 0), F, glow('fl%d' % (i % 3), 'ff8a1f', 7)); o.shape_key_add(name='B')
        for nm, q in (('a', 0), ('b', math.pi / 2)): k = o.shape_key_add(name=nm); k.slider_min = -2; k.slider_max = 2; k.data.foreach_set('co', shape(q).ravel())
        o.location = Vector(c) + Vector((math.cos(a) * r0 * s, math.sin(a) * r0 * s, 0)); o.visible_shadow = False; kb = o.data.shape_keys.key_blocks; sp = rng.uniform(.42, .62)
        for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3, 2):
            p_ = (f / fr(1)) % 1; k = 1 + .35 * math.exp(-4 * p_) + .14 * math.sin(f * .55 + i * 2); o.scale = (s, s, s * k); o.keyframe_insert('scale', frame=f); kb['a'].value = math.cos(f * sp); kb['b'].value = math.sin(f * sp); kb['a'].keyframe_insert('value', frame=f); kb['b'].keyframe_insert('value', frame=f)
sets.flame = flame
def puff(c='4a3a42'): return _soft('puff' + c, [(0, c), (.6, c), (1, '1c161c')], .12, .74, None, .0, .9, 3.4)
def flagp(E, *a, **k):
    n0 = set(bpy.data.objects); flag(*a, **k); new_ = [o for o in bpy.data.objects if o not in n0]
    if E is not None: [setattr(o, 'parent', E) for o in new_]
    return new_
def boom(c, b, s=1.0, seed=0, life=1.0, smoke=True):
    """fireball with sparks, light and smoke, exactly on beat b"""
    rng = np.random.default_rng(seed); f0 = int(math.ceil(fr(b))); V, F = balls([(0, 0, 0)], [1], 22); mes = []; V = np.array(V); V = V * (1 + .16 * np.sin(5 * V[:, :1] + 3 * V[:, 2:]) + .12 * np.sin(7 * V[:, 1:2]))
    for col, e in (('ff7a1a', 9), ('ffc04a', 14), ('fff0c0', 22), ('ff4a10', 6)): o = obj('fb', V, F, glow('fb' + col, col, e)); mes.append(o.data); bpy.data.objects.remove(o)
    o = obj('sm', V, F, puff('4a3a42')); sm = o.data; bpy.data.objects.remove(o)
    for i in range(30 if smoke else 18):
        k = i >= 18; o = link(bpy.data.objects.new('fb', sm if k else mes[i % 4])); d = rng.normal(size=3); d /= np.linalg.norm(d); d[2] = abs(d[2]) + .15; r = s * rng.uniform(.22, .5) * (1.25 if k else 1); sp = s * rng.uniform(.6, 1.5); L = life * rng.uniform(.5, 1) * (1.9 if k else 1); o.rotation_euler = rng.uniform(0, 6, 3); o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f0 - 1); o.visible_shadow = False
        for f in range(f0, f0 + int(L * 30) + 2, 1 if not k else 2):
            t = (f - f0 + .4) / 30; g = (1 - math.exp(-14 * t)) * max(0, 1 - (t / L) ** 1.8); q = np.array(c) + d * sp * (1 - math.exp(-5 * t)) + [0, 0, .9 * s * t]; o.location = q; o.scale = (r * g,) * 3; o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
        o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f0 + int(L * 30) + 3)
    burst(c, b, 60, seed, 1.5 * s ** .5, life=1.0); l = light('POINT', (c[0], c[1] - .6 * s, c[2] + .3 * s), 0, 'ff9a40', .5 * s)
    for f in range(f0 - 1, f0 + 26): l.data.energy = 900 * s * s * math.exp(-5 * (f - f0) / 30) if f >= f0 else 0; l.data.keyframe_insert('energy', frame=f)
def lightning(bs, e=6.0, c='b8c8ff'):
    l = light('SUN', (0, -6, 10), 0, c, .1, to=(1, 4, 0))
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): b = f / fr(1); l.data.energy = e * max([math.exp(-7 * (b - q)) for q in bs if b >= q] + [0]); l.data.keyframe_insert('energy', frame=f)
def spin(o, b, d, up=2.2, dist=4.0, turns=1.2, yaw=0):
    """throw a frozen figure away from a hit on beat b"""
    p0 = np.array(o.location); r0 = np.array(o.rotation_euler); ax = np.array([-d[1], d[0]])
    for f in range(int(fr(b)) - 1, int(fr(b1)) + 3):
        t = max(0, (f - fr(b)) / 30); T = .9; k = min(1, t / T); z = up * 1.0 * (4 * k * (1 - k)) * .55; o.location = p0 + np.array([d[0] * dist * (1 - (1 - k) ** 1.6), d[1] * dist * (1 - (1 - k) ** 1.6), z + .12 * k]); a = 1.5 * (1 - (1 - k) ** 2); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector((ax[0], ax[1], 0)).normalized() and __import__('mathutils').Quaternion(Vector((ax[0], ax[1], 0)).normalized(), -a)) @ __import__('mathutils').Euler(r0).to_quaternion(); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
def own(me): o = link(bpy.data.objects.new('t', me.copy())); return o
def setk(o, fn):
    kb = o.data.shape_keys.key_blocks['k']
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): kb.value = fn(f / fr(1)); kb.keyframe_insert('value', frame=f)
def arcglow(pts, b, w=.10, col='ffd27a', life=.55, e=16):
    """glowing sword trail that draws itself on beat b"""
    N = len(pts); V, F = tubes([pts], [w * np.sin(np.pi * np.linspace(.02, .98, N)) ** .8], 8, flat=.18); o = obj('arc', V, F, glow('arc' + col, col, e)); o.visible_shadow = False; f0 = int(math.ceil(fr(b))); o.shape_key_add(name='Basis'); k = o.shape_key_add(name='thin'); P_ = np.repeat(np.array(pts), len(V) // N, 0) if len(V) % N == 0 else np.array(V) * 0 + np.mean(pts, 0); k.data.foreach_set('co', P_.ravel()); o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 - 1); o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
    for f in range(f0, f0 + int(life * 30) + 1): k.value = ((f - f0) / (life * 30)) ** .7; k.keyframe_insert('value', frame=f)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 + int(life * 30) + 1)
ARMS = {'LeftArm': (.38, .05, -1), 'LeftForeArm': (.15, -.35, -.95), 'RightArm': (-.38, .05, -1), 'RightForeArm': (-.15, -.35, -.95), 'fist': (.7, .7)}
COAT = {**STAND, **ARMS, 'robe': {'sway': .3, 'back': .6, 'flare': .4}, 'face': {'brow_down': .8}}
SWORDARM = {'RightArm': (-.5, -.1, -.85), 'RightForeArm': (-.3, -.7, -.5), 'RightHand': ('m', -.1, -1, -.3, -.55, -.3, -.8)}
def rain(b0, b1, lo, hi, n=700, speed=11, slant=.12, seed=0, c='9ab4e8'):
    rng = np.random.default_rng(seed); T = (fr(b1) - fr(b0) + 6) / 30; ps = []
    for i in range(int(n * (1 + speed * T / (hi[2] - lo[2])))): x, y, z = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1]), rng.uniform(lo[2], hi[2] + speed * T); ps.append([(x, y, z), (x + slant * .22, y, z + .22)])
    V, F = tubes(ps, [.0022] * len(ps), 3); o = obj('rain', V, F, glow('rain', c, .9)); o.visible_shadow = False
    for f in (fr(b0) - 3, fr(b1) + 3): t = (f - fr(b0) + 3) / 30; o.location = (-slant * speed * t, 0, -speed * t); o.keyframe_insert('location', frame=f)
WAR = [(-1, '1a0806'), (-.02, 'ffa040'), (.06, 'ff6428'), (.2, 'b02c3c'), (.45, '5a2050'), (.8, '241840'), (1, '120e2a')]
GOLDEN = [(-1, '5a3018'), (-.03, 'ffd890'), (.07, 'ffb050'), (.2, 'f07a4a'), (.42, 'b04a6a'), (.75, '503a80'), (1, '2a2a66')]
NIGHT_ = [(-1, '04060e'), (-.02, '2a4a7a'), (.1, '1c3466'), (.4, '101c44'), (1, '060a20')]
MT = {'war': ('1a0c14', '2a1018', '46161c', '6a2420', '943a26'), 'gold': ('6a3420', '8a4828', 'b06434', 'd08444', 'eaa860'), 'night': ('060a16', '0a1224', '101c38', '182a50', '223a6a')}
F0, F1 = int(fr(b0)) - 2, int(fr(b1)) + 3
def Bt(f): return f / fr(1)
def mix(A, B, t):
    o = {}
    for n in set(A) | set(B):
        a, b = A.get(n, 0), B.get(n, 0); a = a if isinstance(a, tuple) else (a, 0, 0); b = b if isinstance(b, tuple) else (b, 0, 0); o[n] = tuple(x + (y - x) * t for x, y in zip(a, b))
    return o
def sm(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def cine(fn, fstop=4, punch=.05, hand=.012):
    """fn(beat) -> (camera place, look-at, lens[, roll[, focus distance]])"""
    from mathutils import Quaternion
    c = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); scn.camera = c; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 36; c.rotation_mode = 'QUATERNION'; c.data.clip_end = 400; prev = None
    if fstop: c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop
    for f in range(F0, F1):
        b = Bt(f); l, g, z, *r = fn(b); l = Vector(l) + Vector((math.sin(b * 5.1), math.sin(b * 4.3 + 1), math.cos(b * 6.7))) * hand; q = (Vector(g) - l).to_track_quat('-Z', 'Y')
        if r and r[0]: q = q @ Quaternion((0, 0, 1), math.radians(r[0]))
        if prev and prev.dot(q) < 0: q = -q
        prev = q; c.location = l; c.rotation_quaternion = q; c.data.lens = z * (1 + punch * math.exp(-5.5 * (b % 1))); c.data.dof.focus_distance = r[1] if len(r) > 1 else (Vector(g) - l).length
        c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f); c.data.keyframe_insert('lens', frame=f); c.data.dof.keyframe_insert('focus_distance', frame=f)
    return c
def path(K, b):
    """smooth travel through keys [(beat, values...)]"""
    i = max([j for j, q in enumerate(K) if q[0] <= b] or [0]); A, B = K[i], K[min(i + 1, len(K) - 1)]; t = 0 if A is B else sm((b - A[0]) / (B[0] - A[0])); return [np.array(x, float) * (1 - t) + np.array(y, float) * t for x, y in zip(A[1:], B[1:])]
def move(o, fn, step=1):
    for f in range(F0, F1 + step, step): o.location = fn(Bt(f)); o.keyframe_insert('location', frame=f)
# ---- armies ----
def fighter(i, side='foe', kind='spear', lod=0):
    if side == 'foe': p = warrior('F%d' % i, ('0e2e26', '14202e', '2a2a1a')[i % 3], None, '0a2a22', ('1c7a5a', 'c8c0a8', '2a5a8a')[i % 3], cape=False, lod=lod, seed=70 + i, skin=('7a4a2e', '8f5a38', '6a3e26')[i % 3], beard=0, sun=False, metal='4a505e', hem=.42)
    else: p = warrior('M%d' % i, ('8a2410', '6a1410', 'b8540e')[i % 3], None, 'b8480c', ('ff7a10', 'e8300c', 'ffb020')[i % 3], cape=False, lod=lod, seed=50 + i, skin=('8a5334', '7a4a2e', '965a34')[i % 3], beard=0, sun=False, metal='8c96aa', hem=.42)
    kind and p.held('Right', kind); return p
GUARDP = {**STAND, 'RightArm': (-.5, -.3, -.8), 'RightForeArm': (-.1, -1, .4), 'RightHand': ('m', 0, -1, .1, 0, 0, 1), 'LeftArm': (.45, 0, -1), 'LeftForeArm': (.15, -.4, -.9), 'fist': (.8, 1.0), 'face': {'brow_down': 1}}
ATT = {**STAND, 'LeftUpLeg': (.16, -.5, -1), 'RightUpLeg': (-.2, .4, -1), 'RightReach': (-.36, .0, 1.80, -1, .2, .1), 'RightHand': ('m', -.1, -.4, 1, -.1, -.3, .9), 'LeftArm': (.6, -.4, -.3), 'LeftForeArm': (.2, -.9, .4), 'fist': (.8, 1.1), 'face': {'open': .8, 'brow_down': 1}}
FLY = {'LeftUpLeg': (.25, -.7, -.7), 'RightUpLeg': (-.2, -.4, -1), 'LeftLeg': (.05, .2, -1), 'RightLeg': (-.05, .5, -1), 'LeftArm': (.7, -.5, .5), 'LeftForeArm': (.5, -.8, .5), 'RightArm': (-.8, -.4, .5), 'RightForeArm': (-.5, -.7, .6), 'RightHand': ('m', -.4, -.6, .6, -.5, .2, .8), 'Spine1': ('e', -20, 0, 0), 'Head': ('e', -20, 0, 0), 'fist': (.2, .9), 'face': {'open': 1, 'wide': 1}}
WALK1 = {**GUARDP, 'LeftUpLeg': (.05, -.38, -1), 'RightUpLeg': (-.05, .30, -1)}; WALK2 = {**GUARDP, 'LeftUpLeg': (.05, .30, -1), 'RightUpLeg': (-.05, -.38, -1), 'hip': (0, 0, .03)}
def troop(side, kinds, lo, hi, faces=7000): return [bake(fighter(i, side, q), lo, hi, faces) for i, q in enumerate(kinds)]
def swing(ms, fn):
    for i, me in enumerate(ms):
        kb = me.shape_keys.key_blocks['k']
        for f in range(F0, F1): kb.value = fn(Bt(f), i); kb.keyframe_insert('value', frame=f)
def cycle(parts, pose, K=8, name='cyc'):
    """freeze a moving animal and rider into one mesh with K shape keys, one per part of the stride"""
    Vs = []
    for k in range(K):
        pose(k / K); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); V = []
        if k == 0: F, M, ms, T, n = [], [], [], [], 0
        for o in parts:
            e = o.evaluated_get(dg); me = e.to_mesh(); q = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', q); q = q.reshape(-1, 3); mw = np.array(e.matrix_world); V.append(q @ mw[:3, :3].T + mw[:3, 3])
            if k == 0:
                m = o.data.materials[0]; ms.append(m) if m not in ms else None; j = ms.index(m); F += [tuple(i + n for i in g.vertices) for g in me.polygons]; M += [j] * len(me.polygons); c = np.ones(len(q) * 4); a = me.color_attributes.get('tint') if hasattr(me, 'color_attributes') else None
                if a and len(a.data) == len(q): a.data.foreach_get('color', c)
                T.append(c); n += len(q)
            e.to_mesh_clear()
        Vs.append(np.concatenate(V))
    me = bpy.data.meshes.new(name); me.from_pydata(Vs[0].tolist(), [], F); [me.materials.append(m) for m in ms]; me.polygons.foreach_set('material_index', M); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.attributes.new('tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate(T)); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', Vs[0].ravel()); t = bpy.data.objects.new('tmp', me); t.shape_key_add(name='Basis')
    for k in range(1, K): t.shape_key_add(name='c%d' % k).data.foreach_set('co', Vs[k].ravel())
    for o in parts: bpy.data.objects.remove(o)
    return me
def stride(me, fn):
    kb = me.shape_keys.key_blocks; K = len(kb)
    for f in range(F0, F1):
        x = (fn(Bt(f)) % 1) * K; i = int(x) % K; q = x - int(x)
        for k in range(1, K): kb['c%d' % k].value = (1 - q if k == i else 0) + (q if k == (i + 1) % K else 0); kb['c%d' % k].keyframe_insert('value', frame=f)
def rider(i=0, side='foe', up=True, solo=False):
    h = beast.horse('H%s%d' % (side, i), ('2c2224', '4a2c1c', '6a665e')[i % 3] if side == 'foe' else ('5a3018', '3a2418', '8a7c6c')[i % 3], cloth='0c3a2c' if side == 'foe' else 'b0440c', vox=.021, hair_k=.22, plume='1c7a5a' if side == 'foe' else 'e8600c', armour=(i % 3 != 1)); pt = list(h.meshes); P_ = [h.arm]
    if not solo:
        p = fighter(i, side, 'spear' if i % 2 == 0 else 'sword'); r = mount(p, h); p.apply(people.REST and sets.full(p, {**(RAISE if up else LANCE), 'cape': {}, 'root': r})); pt += p.meshes; P_ += [p.arm, p.seat]
    me = cycle(pt, lambda t: h.pose(beast.gallop(t), loc=(0, 0, beast.bounce(t)), wind=1.2, t=t), name='rider'); [bpy.data.objects.remove(o) for o in P_]; return me
def hathi(crew=True, i=0):
    E = beast.elephant('E%d' % i, vox=.026); pt = list(E.meshes); P_ = [E.arm]
    if crew:
        for seat, spec in (('Body', {**GUARDP, 'root': (0, .1, 2.62, 0), 'RightReach': (-.42, -.1, 1.75, -1, .1, 0)}), ('Head', {'root': (0, -1.05, 1.80, 0), **{q: RIDE[q] for q in ('LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg')}, 'fist': (.8, .9)})): p = fighter(3 + i, 'foe', 'spear' if seat == 'Body' else None); e = E.seat(seat); p.arm.parent = e; p.apply(sets.full(p, spec)); pt += p.meshes; P_ += [p.arm, e]
    me = cycle(pt, lambda t: E.pose({**beast.ewalk(t), 'P1': -8}), name='hathi'); [bpy.data.objects.remove(o) for o in P_]; return me
_CO = {}
def inst(me):
    """a light copy: every copy of a figure shares one mesh, so whole armies cost little memory"""
    if me.name not in _CO: c = bpy.data.collections.new('co_' + me.name); c.objects.link(bpy.data.objects.new('src', me)); _CO[me.name] = c
    o = link(bpy.data.objects.new('in', None)); o.instance_type = 'COLLECTION'; o.instance_collection = _CO[me.name]; o.empty_display_size = .01; return o
def scatter(mes, pts, yaw=0, jit=12, seed=0, s=(.93, 1.07)):
    rng = np.random.default_rng(seed); out = []
    for q in pts: o = inst(mes[rng.integers(len(mes))]); o.location = q; o.rotation_euler = (0, 0, math.radians(yaw + rng.uniform(-jit, jit))); o.scale = (rng.uniform(*s),) * 3; out.append(o)
    return out
def place(me, loc, yaw=0, s=1.0): o = inst(me); o.location = loc; o.rotation_euler = (0, 0, math.radians(yaw)); o.scale = (s,) * 3; return o
_CR = {}
def rath(fn, yaw, dist, side='foe', horse=None, i=0):
    """a whole war chariot with two horses and crew; fn(beat) -> place, dist(beat) -> metres rolled"""
    E, mv = beast.chariot('Rath%d' % i, '0c3a2c' if side == 'foe' else '6a0a12')
    for f in range(F0, F1): b = Bt(f); mv(tuple(fn(b)), yaw, dist(b), f)
    for sx in (-.52, .52): h = place(horse, (sx, -3.0, 0), 0, .92); h.parent = E
    if side not in _CR: _CR[side] = [bake(fighter(6, side, 'spear'), ATT, {**ATT, 'RightReach': (-.36, -.3, 1.6, -1, .2, .1)}, 7000), bake(fighter(7, side, None), {**STAND, 'LeftReach': (.12, -.5, 1.1, 1, .2, -.3), 'RightReach': (-.12, -.5, 1.1, -1, .2, -.3), 'fist': (.9, .9)}, {**STAND, 'fist': (.9, .9)}, 6000)]
    for me, (x, y) in zip(_CR[side], ((-.24, .12), (.26, -.12))): q = place(me, (x, y, .68)); q.parent = E
    flagp(E, .0, .55, 2.75, .55, 1.0, mat('rf' + side, '0e6a44' if side == 'foe' else 'e8600c', .6, emit=.15), 1, i, f0=F0, f1=F1)
    return E
# ---- things that fly and burn ----
_J = {}
def junk(c, b, n=26, seed=0, pw=1.0, up=1.0):
    """shields, helmets, planks, swords and stones thrown into the air on beat b"""
    if not _J:
        st = mat('jsteel', '8c96aa', .3, .9); g = mat('gold', 'f2b23c', .22, 1); wd = mat('jwood', '5a3018', .7, bump=.4, var=.3); rk = stone('jrock', '6a4a3a', 5, .9, .9, .3); rd = mat('jshield', '4a0a12', .4, .2)
        def keep(n_, V, F, m): o = obj(n_, V, F, m); _J[n_] = o.data; bpy.data.objects.remove(o)
        keep('sh', *lathe(lambda u, t: (math.cos(u) * .30 * t, math.sin(u) * .30 * t, .09 * (1 - t * t)), 26, 7), rd); keep('sh2', *lathe(lambda u, t: (math.cos(u) * .27 * t, math.sin(u) * .27 * t, .08 * (1 - t * t)), 26, 7), g); keep('he', *lathe(lambda u, t: (math.cos(u) * .13 * math.cos(t * 1.57), math.sin(u) * .13 * math.cos(t * 1.57), .16 * math.sin(t * 1.57)), 20, 8), st)
        keep('pl', *tubes([[(0, 0, z) for z in (-.4, 0, .4)]], [.05], 4, up=[0, 1, 0]), wd); keep('sw', *tubes([[(0, 0, z) for z in (-.4, -.2, .2, .45)]], [np.array([.012, .024, .022, .002])], 6, flat=.25, up=[0, 1, 0]), st)
        rng = np.random.default_rng(1)
        for q in range(3): V, F = balls([(0, 0, 0)], [.11], 8); keep('rk%d' % q, np.array(V) * (1 + rng.normal(0, .14, (len(V), 1))), F, rk)
        keep('wh', *tubes([[(.45 * math.cos(u), .45 * math.sin(u), 0) for u in np.linspace(0, 6.2832, 30)]], [.04], 8), wd)
    rng = np.random.default_rng(seed); K_ = ['sh', 'sh2', 'he', 'pl', 'sw', 'rk0', 'rk1', 'rk2', 'pl', 'rk0', 'wh']; g0 = int(math.ceil(fr(b)))
    for i in range(n):
        o = link(bpy.data.objects.new('jk', _J[K_[rng.integers(len(K_))]])); a = rng.uniform(0, 6.283); sp = rng.uniform(.8, 4.2) * pw; v = np.array([math.cos(a) * sp, math.sin(a) * sp, rng.uniform(3.2, 8.4) * up * pw ** .5]); w = rng.uniform(-11, 11, 3); s_ = rng.uniform(.7, 1.3); o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=g0 - 1); r0 = rng.uniform(0, 6, 3)
        for f in range(g0, min(F1, g0 + 62), 1):
            t = (f - fr(b)) / 30; q = np.array(c) + v * t + [0, 0, -4.9 * t * t]
            if q[2] < .06: q[2] = .06; w = w * .6
            o.location = q; o.rotation_euler = r0 + w * t; o.scale = (s_,) * 3; [o.keyframe_insert(z, frame=f) for z in ('location', 'rotation_euler', 'scale')]
def blast(c, b, s=1.2, seed=0, n=20): boom(c, b, s, seed, .9); junk(c, b, n, seed, 1.0 + .3 * s)
def arrows(n, lo, hi, dlo, dhi, t0, t1, T=1.3, seed=0, arc=5.0, fire=True):
    """volley of burning arrows: from box lo..hi to box dlo..dhi, launched between beats t0 and t1; stay stuck in the ground"""
    rng = np.random.default_rng(seed); V, F = tubes([[(0, 0, z) for z in (-.45, 0, .42)]], [.011], 6, up=[0, 1, 0]); a = obj('ar', V, F, mat('awood', '2a1a10', .6)); am = a.data; bpy.data.objects.remove(a); V, F = lathe(lambda u, t: (math.cos(u) * .030 * math.sin(math.pi * t ** .6), math.sin(u) * .030 * math.sin(math.pi * t ** .6), .52 - .70 * t), 10, 9); fl = obj('af', V, F, glow('afl', 'ff9a30', 11)); fm = fl.data; bpy.data.objects.remove(fl); V, F = tubes([[(0, 0, .5), (0, 0, .62)]], [np.array([.022, .001])], 6, up=[0, 1, 0]); tp = obj('at', V, F, mat('jsteel', '8c96aa', .3, .9)); tm = tp.data; bpy.data.objects.remove(tp)
    for i in range(n):
        p, d = rng.uniform(lo, hi), rng.uniform(dlo, dhi); t_ = rng.uniform(t0, t1); g0, g1 = fr(t_), fr(t_ + T * rng.uniform(.85, 1.15)); o = link(bpy.data.objects.new('ar', am)); x = link(bpy.data.objects.new('at', tm)); x.parent = o; ob = [o, x]
        if fire: q = link(bpy.data.objects.new('af', fm)); q.parent = o; q.visible_shadow = False; ob.append(q)
        h = arc * rng.uniform(.8, 1.2)
        if fire:
            for f_, z_ in ((g1, 1), (g1 + 5, .45)): q.scale = (z_,) * 3; q.keyframe_insert('scale', frame=int(f_))
        for f in range(max(F0, int(g0) - 1), min(F1, int(g1) + 2)):
            k = min(1, max(0, (f - g0) / (g1 - g0))); q = p + (d - p) * k + [0, 0, 4 * h * k * (1 - k)]; v = (d - p) + [0, 0, 4 * h * (1 - 2 * k)]; o.location = q; o.rotation_euler = Vector(v).to_track_quat('Z', 'Y').to_euler(); s_ = 1.35 if 0 < k else 0; o.scale = (s_,) * 3; [o.keyframe_insert(z, frame=f) for z in ('location', 'rotation_euler', 'scale')]
def smoke(x, y, h=9, r=1.0, seed=0, c='241c22'):
    """tall column of rolling smoke"""
    rng = np.random.default_rng(seed); V, F = balls([(0, 0, 0)], [1], 20); V = np.array(V); V = V * (1 + .13 * np.sin(5 * V[:, :1] + 3 * V[:, 2:]) + .11 * np.sin(7 * V[:, 1:2] + 2 * V[:, :1])); o = obj('smk', V, F, puff('3c2e38')); me = o.data; bpy.data.objects.remove(o); N = int(h * 1.8)
    for i in range(N):
        o = link(bpy.data.objects.new('smk', me)); a, a2 = rng.uniform(0, 6, 2); k0 = i / N; o.visible_shadow = False
        for f in range(F0, F1 + 4, 4): k = (k0 + (f - F0) / 30 * .045) % 1; q = r * (.35 + 1.5 * k ** .8); o.location = (x + 1.6 * k * k * h * .16 + .4 * r * math.sin(a + 5 * k), y + .4 * r * math.cos(a2 + 4 * k), h * k); o.scale = (q * min(1, k * 8) * min(1, (1 - k) * 9),) * 3; o.rotation_euler = (a + 2 * k, a2, 3 * k); [o.keyframe_insert(z, frame=f) for z in ('location', 'scale', 'rotation_euler')]
def fires(pts, s=(1.6, 3.2), seed=0): rng = np.random.default_rng(seed); [flame((x, y, 0), rng.uniform(*s), b0, b1, i) for i, (x, y) in enumerate(pts)]
def rig(fn, L):
    """lights that travel with the action"""
    E = link(bpy.data.objects.new('rig', None)); [setattr(l, 'parent', E) for l in L]; move(E, fn); return E
def halls(col='3a2018', n=7, w=3.4, gap=2.6, h=5.2, y0=-3):
    m = stone('hall', col, 6, .5, .5, .2); g = mat('gold', 'f2b23c', .22, 1)
    for i in range(n):
        for sx in (-1, 1):
            x, y = sx * w, y0 + gap * i; V, F = lathe(lambda u, t: (x + math.cos(u) * (.24 + .10 * math.exp(-t * 14) + .20 * max(0, t - .86) / .14) * (1 + .03 * math.cos(12 * u)), y + math.sin(u) * (.24 + .10 * math.exp(-t * 14) + .20 * max(0, t - .86) / .14) * (1 + .03 * math.cos(12 * u)), h * t), 48, 30); obj('col', V, F, m)
            for z in (.35, h * .80): V, F = tubes([[(x + .29 * math.cos(u), y + .29 * math.sin(u), z) for u in np.linspace(0, 6.2832, 30)]], [.03], 8); obj('cg', V, F, g)
    box((0, y0 + gap * n / 2, h + .25), (2 * w + 1.4, gap * n + 2, .5), m, .02)
def throne(x, y, z, c='0c3a2c'):
    g = mat('gold', 'f2b23c', .22, 1); r = mat('tcloth' + c, c, .5, sheen=.1)
    box((x, y, z + .24), (1.25, .9, .48), g, .03); box((x, y - .05, z + .52), (1.0, .75, .12), r, .05)
    V = [(x + .62 * math.cos(a) * (1 + .05 * math.cos(9 * a)), y + .42, z + 1.35 + .95 * math.sin(a) * (1 + .05 * math.cos(9 * a))) for a in np.linspace(0, math.pi, 60)]; poly = V + [(x - .62, y + .42, z + .3), (x + .62, y + .42, z + .3)]; obj('back', [*poly, *[(a, b_ + .10, c_) for a, b_, c_ in poly]], [tuple(range(62)), tuple(range(123, 61, -1))] + [(i, (i + 1) % 62, 62 + (i + 1) % 62, 62 + i) for i in range(62)], r, False); v, f = tubes([[(a, b_ - .02, c_) for a, b_, c_ in V]], [.05], 10); obj('bt', v, f, g)
    ps = [[(x + math.cos(a) * r_, y + .50, z + 1.55 + math.sin(a) * r_) for r_ in np.linspace(.7, 1.45 if i % 2 else 1.15, 6)] for i, a in enumerate(np.linspace(-.25, math.pi + .25, 27))]; v, f = tubes(ps, [np.linspace(.06, .004, 6)] * 27, 8, up=[0, 1, 0]); obj('rays', v, f, g)
    for sx in (-1, 1): box((x + sx * .58, y - .05, z + .72), (.13, .8, .10), g, .04); v, f = balls([(x + sx * .58, y - .48, z + .76)], [.11], 14); obj('kn', v, f, g)
SIT = {'LeftUpLeg': (.30, -1, -.02), 'RightUpLeg': (-.24, -1, .02), 'LeftLeg': (.10, .06, -1), 'RightLeg': (-.06, -.06, -1), 'LeftReach': (.50, -.20, 1.16, 1, .2, .2), 'RightReach': (-.50, -.20, 1.16, -1, .2, .2), 'LeftHand': (.1, -.9, -.4), 'RightHand': (-.1, -.9, -.4), 'fist': (.6, .6)}
KNEEL = {'LeftUpLeg': (.12, -.9, -.35), 'RightUpLeg': (-.12, -.55, -.75), 'LeftLeg': (.02, .15, -1), 'RightLeg': (-.02, .85, -.35)}
BOW = {'LeftUpLeg': (.12, -.8, -.5), 'RightUpLeg': (-.12, -.8, -.5), 'LeftLeg': (.02, .85, -.35), 'RightLeg': (-.02, .85, -.35), 'root': (0, 0, -.46, 0), 'Spine': ('e', 25, 0, 0), 'Spine1': ('e', 32, 0, 0), 'Head': ('e', 34, 0, 0), 'LeftArm': (.35, -.8, -.5), 'RightArm': (-.35, -.8, -.5), 'LeftForeArm': (-.2, -.9, -.4), 'RightForeArm': (.2, -.9, -.4)}
TUFF = {'brow_down': 1.1, 'squint': .3}
def pratapR(**k): return warrior(**{'spear': True, **k})
def scroll(p, S='Right', burn=False):
    c = p.palm(S); z = np.array(p.blade(S)); V, F = tubes([[c + z * q for q in np.linspace(-.16, .16, 5)]], [.028], 12); p.add('scr', V, F, mat('paper', 'e8d4a0', .8), S + 'Hand'); x = np.cross(z, [0, 1, 0]); x /= np.linalg.norm(x) + 1e-9; V = [c + z * a + x * (.02 + .05 * math.sin(4 * t)) + np.array([0, -.02, 0]) * t + np.array([0, 0, 0]) for t in np.linspace(0, 1, 2) for a in (-.14, .14)]; V, F = balls([c + z * .17, c - z * .17], [.034] * 2, 12); p.add('scrk', V, F, mat('gold', 'f2b23c', .22, 1), S + 'Hand')

def strike(q, r, i, big=False):
    """two keys: spear wound up high behind, then swept down and across exactly on beat q"""
    sd = 1 if i % 2 else -1; return [(q - .34, {**RIDE, 'root': r, 'RightReach': (-.48, .12, 1.98, -1, .3, .2), 'RightHand': ('m', -.1, -.2, 1, -.35 * sd, .75, .6), 'Spine1': ('e', 10, 0, 0), 'Spine2': ('e', -10, -28 * sd, 0), 'Head': ('e', 0, 10 * sd, 0), 'face': {'brow_down': 1.2, 'open': .5}, 'cape': {'blow': .8, 'side': .35 * sd, 'wide': .4}}),
        (q, {**RIDE, 'root': r, 'RightReach': (-.22 - .26 * (sd < 0), -.52, 1.22, -.9, .1, -.4), 'RightHand': ('m', .2 * sd, -1, -.2, .62 * sd, -.75, -.22), 'Spine1': ('e', 30, 0, 0), 'Spine2': ('e', 12, 28 * sd, 0), 'Head': ('e', -4, -8 * sd, 0), 'face': {'brow_down': 1.4, 'open': 1}, 'cape': {'blow': 1, 'side': -.35 * sd, 'wide': .3}})]
FOLD = {'ShL': -46, 'FoL': -30, 'CaL': 138, 'FeL': 60, 'ShR': -34, 'FoR': -34, 'CaR': 140, 'FeR': 60, 'ThL': -46, 'GaL': 92, 'HoL': -104, 'HfL': 46, 'ThR': -52, 'GaR': 92, 'HoR': -104, 'HfR': 46}
def stuck(h, n=4, seed=3):
    """arrows caught in the saddle cloth and armour of a wounded horse"""
    rng = np.random.default_rng(seed); w = mat('awood', '2a1a10', .6); t = mat('afl', 'e8e0d0', .8)
    for i in range(n):
        s_ = -1 if i % 2 else 1; a = np.array(h.hit((0, .35 + .22 * i, 1.30), (s_ * .8, .1, .55), 0.0)); d = np.array([s_ * .5, .45 + .1 * i, .75]) + rng.normal(0, .08, 3); d /= np.linalg.norm(d); v, f = tubes([[a - d * .05, a + d * .30, a + d * .62]], [.010], 6); h.add('stk', v, f, w, 'Body'); v, f = tubes([[a + d * .50, a + d * .56, a + d * .64]], [np.array([.006, .030, .022])], 5); h.add('stf', v, f, t, 'Body')
SLUMP = {**RIDE, 'Spine': ('e', 14, 0, 0), 'Spine1': ('e', 36, 0, 6), 'Head': ('e', 16, 0, 0), 'LeftReach': (.02, -.52, 1.16, 1, .3, -.5), 'RightReach': (-.20, -.50, 1.10, -1, .3, -.5), 'RightHand': (0, -1, -.2), 'fist': (.9, .8), 'face': {'brow_down': 1, 'squint': .7}, 'cape': {'blow': .8, 'wide': .2}}

if S in ('hook', 'kneel', 'bond'):
    warm = S == 'kneel'; night = S != 'kneel'
    if S == 'bond': sky(WAR, .8, (.35, 1, .06), 'ffb060', 6)
    elif warm: sky([(-1, '1a1420'), (-.02, 'ffb070'), (.06, 'e0705a'), (.18, '8a4a78'), (.42, '3a3a80'), (1, '10163e')], 1.0, (-.10, 1, .05), 'ffe0b0', 8)
    else: sky(NIGHT_, .9); V, F = balls([(2, 60, 17)], [9], 48); obj('moon', V, F, glow('moon', 'e8f0ff', 3.2))
    mountains(8, MT['gold' if warm else 'war' if S == 'bond' else 'night'], y0=46, base=-3); ground(stone('dirtk', '3a2c30' if night else '4a3432', 3, .7, .9, .3), 80, .03); grass(420, (-7, -1.6), (7, 12), 3, '5a6a4a', keep=lambda x, y: math.hypot(x + .4, y) > 2.4)
    h = beast.horse(tack=True); lying = S != 'bond'; 
    if lying: stuck(h)
    p = warrior('Pratap', head='turban', cape=True); bz = -.86 if lying else 0
    for f in range(F0, F1):
        b = Bt(f); br = math.sin(b * (1.6 if lying else 2.2))
        if lying: h.pose({**FOLD, 'Neck1': 30 + 1.2 * br, 'Neck2': 26, 'Head': -8 - 3 * sm((b - 75) / 2) * (S == 'kneel'), 'T1': 6}, loc=(.55, 0, bz + .006 * br), yaw=-90, frame=f, wind=.3, t=b * .5)
        else: h.pose({'Neck1': 14 + 2 * br, 'Neck2': 14, 'Head': 4, 'T1': 16 + 6 * math.sin(2 * b), 'CaL': 30 * sm((b - 11.7) * 4) * (1 - sm((b - 12) * 6)), 'ShL': -14 * sm((b - 11.7) * 4) * (1 - sm((b - 12) * 6))}, loc=(.55, 0, 0), yaw=-90, stand=['FeR', 'HfL', 'HfR'], frame=f, wind=.5, t=b * .6)
    if lying:
        w = {**KNEEL, 'root': (-1.62, .02, -.40, 90), 'Spine': ('e', 14, 0, 0), 'Spine1': ('e', 26, 0, 0), 'Head': ('e', 26, 0, 0), 'LeftReach': (.14, -.50, .98, 1, .2, -.3), 'RightReach': (-.14, -.50, .98, -1, .2, -.3), 'LeftHand': (-.2, -1, -.2), 'RightHand': (.2, -1, -.2), 'fist': (.15, .15), 'face': {'brow_up': .8, 'blink': .85}, 'cape': {'blow': .3, 'wide': .3}}; lo = {**w, 'Spine': ('e', 20, 0, 0), 'Spine1': ('e', 38, 0, 0), 'Head': ('e', 34, 0, 0), 'face': {'brow_up': 1, 'blink': 1}}
        up_ = {**w, 'Spine': ('e', 4, 0, 0), 'Spine1': ('e', 8, 0, 0), 'Head': ('e', 20, 0, 0)}; act(p, [(71, up_), (75, lo)] if S == 'kneel' else [(-1, lo)], b0, b1, pulse=0, wind=.5, slow=.5)
    else: w = {**STAND, 'root': (-1.62, -.04, 0, 90), 'LeftReach': (.12, -.52, 1.50, 1, .2, -.3), 'RightArm': (-.42, 0, -1), 'RightForeArm': (-.1, -.35, -1), 'LeftHand': (-.1, -1, .3), 'fist': (.1, .8), 'Head': ('e', 6, 0, 0), 'face': {'brow_down': .5, 'smile': .3}, 'cape': {'blow': .4, 'wide': .3}}; act(p, [(9, w), (12, {**w, 'Head': ('e', 16, 0, 0), 'Spine1': ('e', 8, 0, 0), 'face': {'brow_down': .4, 'blink': .9}})], b0, b1, pulse=.1, wind=.8, slow=.6)
    if S == 'bond': fires([(-3.4, 4), (2.8, 4.6), (4.2, 3.4), (-1.0, 6.5)], (1.6, 2.6), 3); ms = troop('ally', ['spear', 'sword'], GUARDP, {**GUARDP, 'Head': ('e', -6, 8, 0)}, 6000); scatter(ms, field(-9, 9, 7, 16, 0, 1.4, 4), 0, 12, 3); [flag(x, 9, 5.0, .8, 1.6, mat('bf', 'ff6a10', .6, emit=.2), 1, i, f0=F0, f1=F1) for i, x in enumerate((-4, -1, 3))]
    sparks(130 if S == 'bond' else 70, (-4, -3, 0), (4, 5, 4), b0, b1, up=.4 if S == 'bond' else .2, seed=4, c='ffc070' if S != 'hook' else 'cfe0ff', s=8); warm and petals(60, (-4, -3, 0), (4, 4, 5), b0, b1, size=.028, wind=(.4, 0))
    kc = {'hook': 'c8d8ff', 'kneel': 'ffd0a0', 'bond': 'ffc890'}[S]; A_((-1.0, -3.4, 2.6), 0, {'hook': 150, 'kneel': 190, 'bond': 420}[S], kc, 1.4, (-1.0, 0, .9)); A_((-3.6, 1.8, 2.8), 0, 420, {'hook': '8fb0ff', 'kneel': 'ff9a50', 'bond': 'ff7a30'}[S], 1.2, (-1.0, 0, 1.0)); A_((2.6, 2.8, 3.2), 0, 620, {'hook': '9ab8ff', 'kneel': 'ffb070', 'bond': 'ff9a40'}[S], 1.6, (0, 0, .9))
    K_ = {'hook': [(0, (.2, -7.6, 1.5), (-.35, 0, 1.15), 34), (4, (-.4, -5.4, 1.2), (-.75, 0, .95), 36)], 'kneel': [(72, (-.2, -4.9, 1.0), (-.85, 0, .85), 36), (78, (-1.05, -3.2, .85), (-1.12, 0, .84), 39)], 'bond': [(10, (-.5, -5.4, 1.35), (-.85, 0, 1.45), 36), (13, (-.9, -3.5, 1.5), (-1.12, 0, 1.62), 40)]}[S]; cine(lambda b: path(K_, b), 3.2, 0, .006)

if S == 'sink':
    sky(NIGHT_, .95); V, F = balls([(-7, 60, 21)], [6], 48); obj('moon', V, F, glow('moon', 'e8f0ff', 4)); mountains(8, MT['night'], y0=46, base=-3); ground(stone('dirtk', '2a2c40', 3, .7, .9, .3), 80, .03); grass(420, (-9, -3), (9, 12), 3, '4a6a5a', keep=lambda x, y: abs(y) > .9); h = beast.horse(); stuck(h); p = warrior(head='turban'); r = mount(p, h)
    for f in range(F0, F1):
        b = Bt(f); go = 1 - sm((b - 68.2) / 1.6); x = 1.5 - 1.15 * min(1, (b - 68) / 1.8) * (1 - .3 * sm((b - 68) / 2)); a = beast.gallop(b * .5, .38 * go); a.update({'Neck1': 12 - 0 * b, 'Neck2': 10, 'Head': 2, 'T1': 20}); fr1 = ease(b - 70); fr2 = ease(b - 71); lo = {**{k: v for k, v in FOLD.items() if k[:2] in ('Sh', 'Fo', 'Ca', 'Fe')}, 'Neck1': 24, 'Neck2': 20, 'Head': 0}; a = mix(a, lo, min(1, fr1)); a = mix(a, {**FOLD, 'Neck1': 30, 'Neck2': 24, 'Head': -6, 'T1': 8}, min(1, fr2))
        h.pose(a, loc=(x, 0, -.50 * min(1.03, fr1) - .36 * min(1.03, fr2) + .03 * abs(math.sin(math.pi * b)) * go), yaw=-90, pitch=11 * min(1, fr1) * (1 - min(1, fr2)), frame=f, wind=.4, t=b * .5)
    act(p, [(67, {**SLUMP, 'root': r}), (70, {**SLUMP, 'root': r, 'Spine1': ('e', 44, 0, 0)}), (71, {**SLUMP, 'root': r, 'Spine1': ('e', 26, 0, 0), 'Head': ('e', 26, 0, 0), 'LeftReach': (.06, -.60, 1.06, 1, .3, -.4), 'face': {'brow_up': .9}})], b0, b1, wind=.5, slow=.6); clods([(q, (sx, .3 * sx)) for q in (70, 71) for sx in (-1, 0, 1)], back=(0, 0, 0)); sparks(90, (-4, -3, 0), (4, 5, 4), b0, b1, up=.25, seed=4, c='cfe0ff', s=7); A_((-2.4, -3.8, 3.0), 0, 420, 'dce8ff', 1.4, (0, 0, 1.1)); A_((1.5, 3.4, 4.0), 0, 900, '8fb4ff', 1.6, (0, 0, 1.2)); A_((-3.6, 1.2, 2), 0, 200, 'ffb070', 1.2, (-.5, 0, 1)); cine(lambda b: path([(68, (-1.4, -6.6, 1.0), (.1, 0, 1.45), 31), (72, (-1.8, -5.2, .75), (-.35, 0, .95), 31)], b), 5, .03, .012)

if S in ('burst', 'flee', 'limp'):
    V_ = {'burst': 5.2, 'flee': 6.4, 'limp': 2.6}[S]; X = lambda b: 10 - V_ * (b - b0); sky(NIGHT_ if S == 'limp' else [(-1, '0a0a14'), (-.02, 'd8602a'), (.07, '8a3040'), (.22, '342a5a'), (.55, '14204e'), (1, '080c26')], 1.0, None if S == 'limp' else (.55, 1, .05), 'ffb070', 5) if S != 'limp' else sky(NIGHT_, .95); mountains(8, MT['night'], y0=60, base=-3); ground(stone('dirtk', '3a2c34', 3, .7, .9, .3), 200, .04, 170); h = beast.horse(); stuck(h, 4 if S != 'burst' else 2); p = warrior(); r = mount(p, h)
    for f in range(F0, F1):
        b = Bt(f); g = beast.gallop(b if S != 'limp' else b * .5, 1 if S != 'limp' else .62); st = 0
        if S == 'flee': st = math.exp(-((b - 60.05) / .22) ** 2)      # he stumbles, and gets back up
        if S == 'limp': lm = max(0, math.sin(math.pi * b)); g.update({'Neck1': 14 + 9 * lm, 'Neck2': 10 + 5 * lm, 'Head': 2}); st = .18 * lm
        g = mix(g, {**g, 'CaL': 110, 'CaR': 100, 'ShL': -30, 'ShR': -20, 'Neck1': 34, 'Neck2': 20}, min(1, st)); h.pose(g, loc=(X(b), 0, beast.bounce(b) * (S != 'limp') - (.52 if S == 'flee' else .34) * st), yaw=-90, pitch=13 * st, frame=f, wind=1.3 if S != 'limp' else .6, t=b)
    if S == 'burst': ks = [(52, {**SLUMP, 'root': r})]
    elif S == 'flee': ks = [(56, {**SLUMP, 'root': r}), (60, {**SLUMP, 'root': r, 'Spine1': ('e', 50, 0, 0), 'face': {'open': .6, 'brow_up': .6}}), (61, {**SLUMP, 'root': r})]
    else: ks = [(61, {**SLUMP, 'root': r}), (63, {**SLUMP, 'root': r, 'LeftReach': (.06, -.62, 1.16, 1, .3, -.4), 'fist': (.2, .8), 'Head': ('e', 24, 0, 0), 'face': {'brow_up': .8}})]
    act(p, ks, b0, b1, wind=1.2 if S != 'limp' else .7, slow=1 if S != 'limp' else .6); hz = [(q + o, (X(q + o) + w, sx)) for q in range(int(b0), int(b1)) for o, w, sx in ((.02, .5, .16), (.13, .5, -.16), (.42, -.6, .16), (.55, -.6, -.16))]; S != 'limp' and clods(hz, back=(1, 0, 0))
    if S == 'burst':
        fs = troop('foe', ['spear', 'sword', 'spear'], ATT, FLY, 9000); rng = np.random.default_rng(11)
        for i, q in enumerate(np.arange(53, 57.01, .5)):
            for j, sy in enumerate((.85, .1) if q % 1 == 0 else (.6,)): o = own(fs[(i + j) % 3]); o.hide_render = True; o.keyframe_insert('hide_render', frame=F0 - 1); o.hide_render = False; o.keyframe_insert('hide_render', frame=int(fr(q - 1.4))); o.location = (X(q) - 1.8, sy, 0); o.rotation_euler = (0, 0, math.radians(90 + rng.uniform(-15, 15))); setk(o, lambda b, q=q: min(1, max(0, (b - q) * 6))); spin(o, q, np.array([-1.0, sy * 1.7 + rng.uniform(-.2, .2)]), rng.uniform(2.6, 4.6), rng.uniform(3, 6))
            if q % 1 == 0: burst((X(q) - 1.4, 0, 1.4), q, 110, i, 1.6); junk((X(q) - 1.8, 0, .6), q, 16, i, 1.1, .9)
        wl = troop('foe', ['spear', 'sword'], GUARDP, ATT, 6000); [cheer(m, b0, b1, .5 * i, 0, 1) for i, m in enumerate(wl)]; scatter(wl, field(-20, 16, 2.6, 13, 0, 1.25, 4), 40, 25, 2); [blast((X(q) - 1, 5.5, .4), q, 1.9, i, 18) for i, q in enumerate((53, 55))]
    if S == 'flee': rng = np.random.default_rng(5); [place(m_, (X(b0) + 13 + i * 1.6, 3 + (i * 2.3) % 7, 0), -90) for i, m_ in enumerate(troop('foe', ['spear', 'sword'], GUARDP, ATT, 6000) * 5)]; fires([(x, rng.uniform(3.0, 9)) for x in np.arange(-24, 16, 2.0)], (1.6, 3.4), 2); arrows(150, (14, -3, 4), (26, 6, 7), (-26, -1.6, 0), (8, 4, 0), 56.4, 61, 1.5, 6, 5); [blast((X(q) + 3.0, 3.2, .4), q, 1.7, i, 18) for i, q in enumerate((57, 58, 59, 61))]
    if S == 'limp': grass(500, (-6, -4), (16, 12), 3, '4a6a5a', keep=lambda x, y: abs(y) > .8)
    sparks(120, (X(b1) - 4, -4, 0), (12, 5, 5), b0, b1, up=.6, seed=4, c='ffb060' if S != 'limp' else 'cfe0ff')
    rig(lambda b: (X(b), 0, 0), [A_((-3.0, -4.6, 3.0), 0, 480, 'ffe8d0' if S != 'limp' else 'dce8ff', 1.4, (-.5, 0, 1.5)), A_((2.2, 3.6, 4.2), 0, 1000, 'ff8a40' if S != 'limp' else '8fb4ff', 1.5, (0, 0, 1.6)), A_((-4, 3, 3.6), 0, 700, '7a98ff', 1.5, (-1, 0, 1.6))]); KC = {'burst': [(53, (-3.4, -5.8, .6), (-.7, 0, 1.6), 28), (55, (-1.6, -6.4, .5), (-.5, 0, 1.6), 28), (57, (1.0, -6.2, 1.2), (-.3, 0, 1.6), 28)], 'flee': [(57, (-1.0, -6.4, .8), (-.1, 0, 1.3), 30), (59.5, (-2.4, -5.4, .5), (-.4, 0, 1.25), 30), (62, (-4.4, -4.0, .8), (-.7, 0, 1.35), 30)], 'limp': [(62, (-3.6, -2.7, 1.5), (-1.25, 0, 1.55), 38), (65, (-3.2, -3.1, 1.35), (-1.1, 0, 1.55), 36)]}[S]; cine(lambda b: (lambda l, g, z: (l + [X(b), 0, 0], g + [X(b), 0, 0], z, 0 if S == 'limp' else 3 * math.sin(b * 3)))(*path(KC, b)), 4.5, .05 if S != 'limp' else .02, .02)

if S == 'shrine':
    sky([(-1, '6a4a3a'), (-.03, 'ffe0a8'), (.05, 'ffc070'), (.16, 'ff9a6a'), (.34, 'c878a0'), (.65, '6a7ad0'), (1, '3a5ab8')], 1.0, (.0, 1, .10), 'fff0c0', 11); mountains(5, ('5a4060', '7a5a74', '9a7484', 'c09488', 'e8b89a'), y0=50, base=-4); ground(stone('dirts', '6a5038', 3, .7, .9, .3), 120, .04); st = stone('smb', 'd8c4a4', 5, .35, .7, .2); rd = stone('srd', 'a8583c', 5, .4, .7, .2)
    for i in range(3): box((0, 0, .14 + .28 * i), (4.4 - .7 * i, 4.4 - .7 * i, .28), (rd, st, st)[i], .03)
    for sx in (-1, 1):
        for sy in (-1, 1): V, F = lathe(lambda u, t: (sx * 1.05 + math.cos(u) * (.12 + .09 * math.exp(-t * 16) + .10 * max(0, t - .86) / .14), sy * 1.05 + math.sin(u) * (.12 + .09 * math.exp(-t * 16) + .10 * max(0, t - .86) / .14), .84 + 1.9 * t), 24, 30); obj('pil', V, F, st)
    box((0, 0, 2.84), (2.9, 2.9, .20), st, .03); box((0, 0, 2.98), (3.4, 3.4, .08), rd, .03); V, F = lathe(lambda u, t: (math.cos(u) * 1.28 * max(0, math.cos(t * 1.5708)) ** .75 * (1 + .015 * math.cos(16 * u)), math.sin(u) * 1.28 * max(0, math.cos(t * 1.5708)) ** .75 * (1 + .015 * math.cos(16 * u)), 3.02 + 1.15 * math.sin(t * 1.5708)), 96, 30); obj('dome', V, F, st); T_ = np.linspace(0, 1, 16); V, F = tubes([[(0, 0, 4.12 + .62 * t) for t in T_]], [.07 * (1 - T_) + .05 * np.exp(-((T_ - .3) / .1) ** 2) + .004], 16, up=[0, 1, 0]); obj('fin', V, F, gold)
    h = beast.horse(tack=False, armour=False, hair_k=.5); h.pose({'ShL': -34, 'FoL': -14, 'CaL': 88, 'Neck1': 4, 'Neck2': 6, 'Head': -2}, loc=(0, .1, 0), yaw=-62, stand=['FeR', 'HfL', 'HfR']); bpy.context.view_layer.update(); parts = list(h.meshes); me = cycle(parts, lambda t: None, K=1, name='stat'); me.materials.clear(); me.materials.append(mat('bronze', '8a5a2c', .34, .85, bump=.3, bscale=40)); me.polygons.foreach_set('material_index', [0] * len(me.polygons)); o = link(bpy.data.objects.new('stat', me)); o.scale = (.62,) * 3; o.location = (0, 0, 1.02); box((0, 0, .93), (1.5, .8, .20), rd, .03); bpy.data.objects.remove(h.arm)
    gm = [mat('mar1', 'ff8a00', .6, emit=.15), mat('mar2', 'ffc020', .6, emit=.15)]
    for k_, (a, c_) in enumerate((((-1.35, -1.38, 2.72), (0, -1.38, 2.72)), ((0, -1.38, 2.72), (1.35, -1.38, 2.72)))): a, c_ = np.array(a), np.array(c_); q = [a + (c_ - a) * t - np.array([0, 0, 1.6 * .32 * t * (1 - t) * 2.2]) for t in np.linspace(0, 1, 30)]; [obj('gar', *balls(q[j::2], .055, 8), gm[j]) for j in (0, 1)]
    dy = mat('diya', '9a4a24', .6)
    for i, (x, y, z) in enumerate([(x, -2.12, .28) for x in np.linspace(-1.8, 1.8, 9)] + [(x, -1.72, .56) for x in np.linspace(-1.4, 1.4, 7)] + [(x, -1.38, .84) for x in np.linspace(-.8, .8, 5)]): V, F = lathe(lambda u, t: (x + math.cos(u) * .075 * t, y + math.sin(u) * .075 * t, z + .05 * t ** 2), 14, 5); obj('dy', V, F, dy, solid=.008); flame((x, y, z + .035), .34, b0, b1, i)
    l_ = A_((0, -2.4, .8), 0, 90, 'ff9a40', 1.0, (0, 0, 1.6)); flash(l_, 90, .5, b0, b1); wood = mat('trk', '4a3020', .85, bump=1, bscale=8, var=.3); lf = mat('leaf', '4a6a24', .7, emit=.05); rng = np.random.default_rng(6); P0 = np.array([-3.4, 2.6, 0]); br = [[P0, P0 + [.2, 0, 1.6], P0 + [0, .1, 3.0]]] + [[P0 + [.05, .05, 2.4], P0 + [math.cos(a) * 1.2, math.sin(a) * 1.0, 3.7], P0 + [math.cos(a) * 2.4, math.sin(a) * 2.0, 4.5 + .4 * math.sin(3 * a)]] for a in np.linspace(0, 6.283, 8, endpoint=False)]; V, F = tubes(br, [np.array([.38, .30, .26])] + [np.array([.20, .13, .05])] * 8, 10, up=[0, 1, .1]); obj('trk', V, F, wood); g_ = [(x * (1 - .3 * y * y), y, .3 * x * x) for y in np.linspace(-1, 1, 4) for x in (-.5, 0, .5)]; V, F, n0 = [], [], 0; lfF = [(r_ * 3 + k_, r_ * 3 + k_ + 1, r_ * 3 + k_ + 4, r_ * 3 + k_ + 3) for r_ in range(3) for k_ in range(2)]
    from mathutils import Euler
    for i in range(5200):
        c_ = P0 + [0, 0, 4.7] + rng.normal(0, 1, 3) * [1.7, 1.5, .62]; M_ = np.array(Euler(rng.uniform(0, 6, 3)).to_matrix()); V.append(np.array(g_) * rng.uniform(.13, .20) @ M_.T + c_); F += [tuple(i_ + n0 for i_ in q) for q in lfF]; n0 += 12
    obj('leaves', np.concatenate(V), F, lf); petals(150, (-4, -4, 0), (4, 4, 6), b0, b1, size=.035, wind=(.5, 0)); sparks(80, (-4, -4, 0), (4, 5, 5), b0, b1, up=.2, seed=4, c='ffe0a0', s=8); [flag(sx * 2.6, -.6, 4.2, .7, 1.3, mat('sf', 'ff6a10', .6, emit=.2), 1, i, f0=F0, f1=F1) for i, sx in enumerate((-1, 1))]
    A_((-3.0, -5.0, 4.0), 0, 330, 'fff0dc', 1.8, (0, 0, 1.8)); A_((3.6, 2.6, 4.6), 0, 1100, 'ffb060', 2, (0, 0, 2)); cine(lambda b: path([(78, (1.6, -11.0, 1.0), (0, 0, 2.3), 34), (84, (.3, -6.4, 1.5), (0, 0, 1.95), 34)], b), 6, .012, .006)

if S == 'finale':
    sky([(-1, '4a2418'), (-.03, 'ffd080'), (.06, 'ff9a40'), (.18, 'f0584a'), (.36, 'a83a6a'), (.7, '4a2a80'), (1, '1c1a58')], 1.0, None or (0, 1, .115), 'ffeab0', 13); V, F = balls([(0, 70, 11.5)], [9.5], 64); obj('sunb', V, F, glow('sunb', 'ffe2a0', 2.2)); mountains(4, MT['gold'], y0=60, base=-6); rk = stone('cliffp', '4a3028', 1.0, 1.0, .9, .3); nx, ny = 160, 40; V = [(-9 + 18 * i / (nx - 1), -5 + 9 * j / (ny - 1), -.0 - .34 * max(0, abs(-9 + 18 * i / (nx - 1)) - 2.2) ** 1.2 - 1.2 * max(0, abs(-5 + 9 * j / (ny - 1)) - 1.4) ** 1.3 + .04 * math.sin(i * .9) * math.cos(j * 1.3) + .05 * math.sin(i * .31 + j)) for j in range(ny) for i in range(nx)]; obj('ridge', V, [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)], rk); h = beast.horse(); p = pratapR(); r = mount(p, h)
    for f in range(F0, F1):
        b = Bt(f); k = sm((b - 87.1) / .9) * (1 - .10 * sm((b - 88.3) / 2)); idle = {'Neck1': 8 + 2 * math.sin(b * 1.5), 'Neck2': 4, 'Head': -2, 'T1': 26 + 5 * math.sin(2 * b), 'T2': 8}; pp = mix(idle, {**REAR, 'ShL': -58, 'ShR': -38}, k); pp['CaR'] = (pp['CaR'][0] + 10 * k * math.sin(b * 2), 0, 0); h.pose(pp, loc=(.35, 0, .02), yaw=-90, pitch=-44 * k, stand=['HfL', 'HfR'] if k > .02 else ['FeL', 'FeR', 'HfL', 'HfR'], frame=f, wind=1.0, t=b * .6)
    w = {**RIDE, 'root': r, 'RightReach': (-.42, -.16, 1.34, -1, .1, -.3), 'RightHand': ('m', -.1, -1, .1, 0, 0, 1), 'face': TUFF, 'cape': {'blow': .7, 'wide': .3}}; act(p, [(83, w), (88, {**RAISE, 'root': r, 'Spine1': ('e', 28, 0, 0), 'RightReach': (-.40, -.10, 2.0, -1, .1, .1), 'RightHand': ('m', -.1, -.8, .4, 0, -.25, 1)})], b0, b1, pulse=.1, wind=1.1, slow=.6); sparks(170, (-4, -4, -1), (4, 4, 5), b0, b1, up=.35, seed=4, c='ffd890', s=9); petals(60, (-4, -3, 0), (4, 4, 6), b0, b1, size=.028, wind=(.6, 0)); burst((-.4, -.1, .1), 88, 60, 3, 1.2, life=1.2)
    A_((-3.0, -4.6, 3.2), 0, 260, 'ffe8d0', 1.6, (0, 0, 1.7)); A_((-3.0, 2.6, 3.4), 0, 900, 'ff9a40', 1.4, (0, 0, 1.8)); A_((3.4, 2.6, 3.6), 0, 900, 'ffb050', 1.4, (0, 0, 1.8)); cine(lambda b: path([(84, (-1.2, -8.8, .9), (0, 0, 1.7), 34), (88, (-.6, -7.6, .7), (0, 0, 2.0), 33), (92, (0, -8.6, .7), (0, 0, 2.05), 33)], b), 7, .02, .008)

if S == 'court':
    sky([(-1, '05030a'), (0, '3a1a10'), (1, '05030a')], .35); tiles(mat('cf1', '1a1016', .12), mat('cf2', '3a1a16', .14), .8, 12, -10); halls('4a2418', 9, 3.7, 2.6, 6.0, -8); st = mat('stepg', '6a1218', .4, bump=.2, coat=.2)
    for i in range(5): box((0, 8.6 + .0 * i, .14 + .28 * i), (5.2 - .5 * i, 4.4 - .6 * i, .28), st, .03); V, F = tubes([[(-2.6 + .25 * i, 6.4 + .3 * i, .28 + .28 * i), (2.6 - .25 * i, 6.4 + .3 * i, .28 + .28 * i)]], [.025], 8); obj('sg', V, F, gold)
    throne(0, 9.0, 1.40); k = warrior('Akbar', '0c3a2c', 'e0a83c', '0a4a34', None, cape=False, seed=81, skin='a8764c', beard=0, sun=False, head='turban', metal='c89a3a', hem=.20); act(k, [(0, {**SIT, 'root': (0, 8.62, 1.52, 0), 'face': TUFF, 'Head': ('e', 10, 0, 0)}), (3, {**SIT, 'root': (0, 8.62, 1.52, 0), 'face': {**TUFF, 'smirk': .8}, 'Head': ('e', 6, 6, 4)})], b0, b1, pulse=.4)
    ms = [bake(warrior('K%d' % i, c, None, c, ('c8c0a8', '2a5a8a', 'e8600c')[i], cape=False, lod=0, seed=30 + i, beard=0, sun=False, metal=m_), {**STAND, 'LeftArm': (.42, 0, -1), 'RightArm': (-.42, 0, -1), 'LeftForeArm': (.15, -.3, -1), 'RightForeArm': (-.15, -.3, -1)}, BOW, 30000) for i, (c, m_) in enumerate((('6a1a10', '8c96aa'), ('1c2a5a', 'c89a3a'), ('5a3a0c', '6a7284')))]
    for r in range(3): swing([ms[r]], lambda b, i, r=r: ease(b - 1 - r)); scatter([ms[r]], [(sx * x, 4.6 - 2.7 * r, 0) for sx in (-1, 1) for x in (.95, 2.1)], 180, 5, r)
    for sx in (-1, 1): [torch(sx * 2.5, y, 1.6, b0, b1, 130, 2.4, int(y) + 9, 'ff8a40') for y in (-1.5, 2.6, 6.4)]
    A_((0, 5.0, 5.4), 0, 800, 'ffd090', 1.2, (0, 8.8, 2.4)); A_((0, 10.6, 5.0), 0, 260, 'ff9a40', 1.4, (0, 8.6, 2.6)); A_((0, -6, 4.6), 0, 620, '8098ff', 3, (0, 3, .8)); sparks(110, (-3, -4, 0), (3, 9, 5), b0, b1, up=.35, seed=2, c='ffc860'); cine(lambda b: path([(0, (.0, -7.6, .75), (0, 6, 1.8), 40), (4, (0, .9, 1.35), (0, 8.4, 2.45), 56)], b), 5, .03)

if S == 'envoy':
    sky([(-1, '2a2030'), (0, 'ffd8a0'), (.25, 'f09a70'), (.6, '9a6a9a'), (1, '4a4a8a')], .7, (-.5, 1, .35), 'fff4d8', 6); tiles(mat('mf1', 'e8dcc8', .16), mat('mf2', 'b89a78', .18), .7, 12, -8); halls('d8c0a0', 7, 3.0, 2.4, 5.2, -4); mountains(4, ('6a4a5a', '84586a', 'a46a70', 'c88478', 'e8a888'), y0=34, base=-3)
    for i in range(3): box((0, 5.0, .12 + .24 * i), (4.4 - .6 * i, 3.4 - .5 * i, .24), stone('mst', 'c8a888', 6, .3, .5), .03)
    throne(0, 5.2, .72, '6a0a12'); p = warrior('Pratap', head='turban', spear=False); s_ = {**SIT, 'root': (0, 4.80, .82, 0), 'face': TUFF, 'Head': ('e', 6, 0, 0), 'cape': {'wide': .2}}; up = {**STAND, 'root': (0, 4.0, .74, 0), 'LeftArm': (.42, 0, -1), 'LeftForeArm': (.1, -.35, -1), 'RightArm': (-.42, 0, -1), 'RightForeArm': (-.1, -.35, -1), 'fist': (.9, .9), 'face': {'brow_down': 1.3, 'squint': .4}, 'Head': ('e', 16, 0, 0), 'cape': {'blow': .4, 'wide': .3}, 'LeftReach': None}
    up.pop('LeftReach'); act(p, [(3, s_), (6.2, sets.full(p, up))], b0, b1, wind=.7)
    e = warrior('Env', '0e3a2c', 'c8902c', '0a4a34', None, cape=True, seed=35, beard=0, sun=False, head='turban', metal='c89a3a'); scroll(e); h_ = {**STAND, 'root': (-.50, 1.1, 0, 168), 'RightReach': (-.10, -.52, 1.42, -1, .2, -.4), 'RightHand': ('m', .3, -1, .1, 1, .1, .1), 'LeftReach': (.10, -.48, 1.30, 1, .2, -.4), 'fist': (.4, .9), 'Spine1': ('e', 10, 0, 0), 'cape': {}}; act(e, [(3, {**h_, 'RightReach': (-.24, -.30, 1.10, -1, .2, -.4)}), (5, h_), (6.4, {**h_, 'Spine1': ('e', -10, 0, 0), 'root': (-.66, .60, 0, 168)})], b0, b1)
    ms = troop('ally', ['spear', 'spear'], GUARDP, {**GUARDP, 'Head': ('e', -6, 10, 0)}); scatter(ms, [(sx * 2.0, y, 0) for sx in (-1, 1) for y in (1.6, 3.2)] + [(sx * 1.8, 6.0, .5) for sx in (-1, 1)], 0, 8); A_((2.6, -1.0, 4.4), 0, 520, 'fff0d8', 1.2, (0, 4, 1.8)); A_((-3.4, 4.0, 4.0), 0, 380, 'ffc890', 1.2, (0, 4, 1.8)); A_((0, 6.5, 3.9), 0, 240, 'ffe0b0', 1.4, (0, 4.4, 2)); sparks(60, (-3, -2, 0), (3, 6, 4), b0, b1, up=.12, seed=2, c='fff0c0', s=5)
    cine(lambda b: path([(4, (1.05, -3.3, 1.7), (-.12, 4.2, 1.7), 36), (6.1, (.85, -2.2, 1.45), (-.05, 4.2, 1.85), 38), (8, (.45, .2, 1.05), (.0, 4.0, 2.15), 42)], b), 3.5, .05)

if S == 'burn':
    sky([(-1, '2a0804'), (0, '6a1808'), (.5, '3a0a10'), (1, '14040a')], .5); rng = np.random.default_rng(4); fires([(rng.uniform(-3.4, 3.4), rng.uniform(2.6, 7)) for _ in range(26)], (4.0, 7.5), 3); p = warrior('Pratap', head='turban', spear=False); scroll(p); hd = {**STAND, 'RightReach': (-.34, -.34, 1.34, -1, .1, -.6), 'RightHand': ('m', .05, -.25, 1, 1, -.1, .1), 'LeftArm': (.42, 0, -1), 'LeftForeArm': (.1, -.35, -1), 'fist': (.8, 1.0), 'face': {'brow_down': .9, 'blink': 1}, 'Head': ('e', 16, 0, 0), 'cape': {'blow': .5, 'wide': .4}}
    ey = {'eye_l': ('e', -6, 0, 0), 'eye_r': ('e', -6, 0, 0)}; act(p, [(7, {**hd, 'eye_l': ('e', 0, 0, 0), 'eye_r': ('e', 0, 0, 0)}), (10, {**hd, **ey, 'face': {'brow_down': 1.3, 'squint': .25}, 'Head': ('e', 9, 0, 0)}), (12, {**hd, **ey, 'face': {'brow_down': 1.4, 'squint': .4}, 'Head': ('e', 7, 0, 0), 'fist': (1, 1.25)})], b0, b1, pulse=.5, wind=1); [flame((-.33 + dx, -.40, 1.44), .50 + .14 * q, b0, b1, q + 5) for q, dx in enumerate((-.09, 0, .09))]; l = light('POINT', (-.34, -.62, 1.66), 26, 'ff8a30', .08); flash(l, 26, .5, b0, b1)
    A_((1.5, -1.6, 2.2), 0, 34, 'ffd0a0', .6, (0, 0, 1.7)); A_((0, 1.8, 2.8), 0, 260, 'ff5a1a', 1, (0, 0, 1.7)); A_((-1.9, -.6, 1.8), 0, 30, '6a80ff', .8, (0, 0, 1.7)); sparks(200, (-1.6, -1.2, .8), (1.6, 3, 3.0), b0, b1, up=.7, seed=8); cine(lambda b: (*path([(8, (.42, -1.85, 1.62), (-.03, -.1, 1.70), 50), (13, (.06, -1.22, 1.72), (-.01, -.1, 1.76), 56)], b), 5 * math.sin((b - 8) * .6), None)[:4], 3.2, .05)

if S == 'army':
    sky(WAR, 1.0, (.05, 1, .07), 'ffb060', 9); mountains(3, MT['war'], y0=70, base=-3); ground(stone('dirt', '543226', 3, .7, .9, .3), 200, .05, 160); W1, W2 = troop('foe', ['spear', 'sword'], WALK1, WALK2, 7000); swing([W1, W2], lambda b, i: .5 - .5 * math.cos(math.pi * (b + .3 * i))); el = hathi(); stride(el, lambda b: b / 2); hs = rider(0, 'foe', solo=True); stride(hs, lambda b: b); rd = [rider(i, 'foe', up=False) for i in (0, 1)]; [stride(m, lambda b, i=i: b + .4 * i) for i, m in enumerate(rd)]; G = link(bpy.data.objects.new('G', None)); Y = lambda b: (0, -1.05 * (b - 13), 0); move(G, Y)
    EL = [(2.3, 5.5), (-3.6, 9), (6.8, 13), (-8.5, 16), (1.0, 20), (-14, 26), (11, 27), (-3, 33)]; ok = lambda q: all(abs(q[0] - x) > 1.7 or not -4.5 < q[1] - y < 2.6 for x, y in EL)
    for o in scatter([W1, W2], field(-26, 27, 7, 62, 0, 1.35, 2, keep=ok), 0, 5, 3): o.parent = G
    for x, y in EL: place(el, (x, y, 0), 0, 1.12).parent = G
    for i, (x, y) in enumerate(((-1.3, 4.0), (5.0, 7.5), (-6.4, 6.5))): rath(lambda b, x=x, y=y: (x, y - 2.2 * (b - 13), 0), 0, lambda b: 2.2 * (b - 13), 'foe', hs, i)
    for i in range(16): x = -20 + 2.7 * i; flag(x, 12 + (i * 7) % 23, 5.2 + (i % 3), .9, 1.9, mat('mf%d' % (i % 2), ('0e6a44', 'e0d8c0')[i % 2], .6, emit=.12), 1, i, f0=F0, f1=F1)
    [blast((x, y, .3), q, 1.7, i, 14) for i, (x, y, q) in enumerate(((-3.4, 1.0, 13), (4.2, 2.6, 14), (-6.5, 4.5, 15), (6.0, 1.5, 16)))]; [smoke(x, y, 16, 1.7, i) for i, (x, y) in enumerate(((-12, 38), (13, 44), (3, 52)))]; arrows(90, (-22, 20, 3), (22, 44, 5), (-8, -14, 0), (8, -6, 0), 12.6, 16.5, 2.2, 2, 9); sparks(160, (-5, -5, 0), (5, 9, 5), b0, b1, up=.8, seed=4)
    A_((3, -7, 6), 0, 1500, 'ffd8b0', 3, (0, 5, 1.6)); A_((-7, 0, 7), 0, 1100, 'ff7a3a', 3, (0, 8, 1.5)); A_((0, 14, 12), 0, 3600, 'ff9a50', 8, (0, 18, 0)); A_((-6, -8, 3), 0, 500, '6a80ff', 4, (0, 4, 1)); cine(lambda b: path([(13, (.5, -3.6, .55), (1.2, 4, 2.3), 26), (14.4, (.2, -6.5, 1.8), (.6, 6, 2.2), 26), (17, (-1.5, -13, 7.5), (0, 14, 1.5), 27)], b), 6, .06, .03)

if S == 'charge':
    V_ = 6.4; sky(GOLDEN, 1.0, (.04, 1, .10), 'ffe0a0', 9); mountains(8, MT['gold'], y0=60, base=-3); ground(stone('dirt', '6e4a34', 3, .7, .9, .3), 200, .04, 170); Yh = lambda b: 14 - V_ * (b - 17); h = beast.horse(); p = pratapR(); r = mount(p, h)
    for f in range(F0, F1): b = Bt(f); h.pose(beast.gallop(b), loc=(0, Yh(b), beast.bounce(b)), frame=f, wind=1.4, t=b)
    act(p, [(16, {**RAISE, 'root': r}), *strike(18, r, 0), (18.62, {**RAISE, 'root': r}), (19, {**LANCE, 'root': r, 'face': {'brow_down': 1.3, 'open': 1}}), *strike(20, r, 1)], b0, b1, wind=1.3); rs = [rider(i, 'ally', up=i % 2 == 0) for i in range(3)]; [stride(m, lambda b, i=i: b + .31 * i) for i, m in enumerate(rs)]; G = link(bpy.data.objects.new('G', None)); move(G, lambda b: (0, Yh(b), 0)); hs = rider(1, 'ally', solo=True); stride(hs, lambda b: b + .5)
    rng = np.random.default_rng(3)
    for i, (x, y) in enumerate([(sx * (1.7 + .55 * j + .4 * (k % 2)), 2.4 + 3.1 * j + 2.9 * k) for k in range(4) for j in range(3) for sx in (-1, 1)] + [(rng.uniform(-9, 9), rng.uniform(13, 26)) for _ in range(16)]): place(rs[i % 3], (x, y, 0), rng.uniform(-3, 3)).parent = G
    for i, (x, y) in enumerate(((-6.0, 6.5), (6.2, 8.5))): rath(lambda b, x=x, y=y: (x, Yh(b) + y, 0), 0, lambda b: V_ * (b - 17), 'ally', hs, i)
    for i in range(7): flagp(G, -4.5 + 1.5 * i, 7 + 2.2 * (i % 3), 4.0, .7, 1.5, mat('cf%d' % (i % 2), ('ff6a10', 'c8101c')[i % 2], .6, emit=.2), 1, i, f0=F0, f1=F1)
    [blast((sx * rng.uniform(2.6, 4.2), Yh(q) - rng.uniform(-1, 2.5), .3), q, 1.6, i, 22) for i, (q, sx) in enumerate(((17, -1), (17.5, 1), (18, 1), (18.5, -1), (19, -1), (19.5, 1), (20, 1), (20.5, -1)))]; arrows(110, (-14, -40, 6), (14, -24, 9), (-9, -14, 0), (9, 18, 0), 16.4, 20.4, 1.4, 5, 6); clods([(q + o, (sx, Yh(q + o) + w)) for q in range(17, 21) for o, w, sx in ((.02, .5, .16), (.13, .5, -.16), (.42, -.6, .16), (.55, -.6, -.16))])
    rig(lambda b: (0, Yh(b), 0), [A_((2.4, -4.8, 3.0), 0, 520, 'fff0dc', 1.4, (0, 0, 2)), A_((-3.0, 2.4, 4.2), 0, 900, 'ff9a40', 1.5, (0, 0, 2)), A_((3.2, 2.6, 4), 0, 700, 'ffc070', 1.5, (0, 0, 2)), A_((-3.4, -3.6, 1.6), 0, 200, '8fa8ff', 2, (0, 0, 1.6)), A_((0, 6, 9), 0, 2200, 'ffc080', 6, (0, 9, 0))]); cine(lambda b: (lambda l, g, z: (l + [0, Yh(b), 0], g + [0, Yh(b), 0], z, 4 * math.sin(b * 2)))(*path([(17, (3.3, -7.0, .6), (.1, 0, 1.9), 31), (19, (2.9, -4.7, .8), (0, 0, 2.0), 29), (21, (2.4, -3.0, 1.5), (0, .1, 2.15), 29)], b)), 4.5, .07, .03)

if S == 'clash':
    V_ = 6.4; sky([(-1, '4a2a1c'), (-.02, 'ffcf80'), (.08, 'ff9048'), (.25, 'd04a3a'), (.5, '7a2a4a'), (1, '2a1a4a')], 1.0, (.25, 1, .12), 'ffd890', 9); mountains(12, MT['gold'], y0=60, base=-3); ground(stone('dirt', '64402e', 3, .7, .9, .3), 200, .04, 170); X = lambda b: 13 - V_ * (b - 21); h = beast.horse(); p = pratapR(); r = mount(p, h)
    for f in range(F0, F1): b = Bt(f); h.pose(beast.gallop(b), loc=(X(b), 0, beast.bounce(b)), yaw=-90, frame=f, wind=1.4, t=b)
    act(p, [k_ for i, q in enumerate((21, 22, 23, 24)) for k_ in strike(q, r, i)], b0, b1, wind=1.3); fs = troop('foe', ['spear', 'sword', 'spear'], ATT, FLY, 9000); rng = np.random.default_rng(7)
    for i, q in enumerate([q_ + o_ for q_ in range(21, 26) for o_ in (0, .02, .5)][:-2]):       # the line that gets hit
        o = own(fs[i % 3]); sy = (.1, .7, .55)[i % 3]; o.location = (X(q) - 1.75, sy, 0); o.rotation_euler = (0, 0, math.radians(90 + rng.uniform(-15, 15))); setk(o, lambda b, q=q: min(1, max(0, (b - q) * 6))); spin(o, q, np.array([-1.0, sy * 1.6 + rng.uniform(-.3, .3)]), rng.uniform(2.6, 4.4), rng.uniform(3, 6)); burst((X(q) - 1.4, sy, 1.4), q, 34, i, 1.2)
    wl = troop('foe', ['spear', 'sword'], GUARDP, ATT, 6000); [cheer(m, b0, b1, .5 * i, 0, 1) for i, m in enumerate(wl)]; scatter(wl, field(-26, 16, 3.4, 13, 0, 1.25, 4), 40, 25, 2); rs = [rider(i, 'ally') for i in (0, 2)]; [stride(m, lambda b, i=i: b + .37 * i) for i, m in enumerate(rs)]; G = link(bpy.data.objects.new('G', None)); move(G, lambda b: (X(b), 0, 0)); [setattr(place(rs[i % 2], (x, y, 0), -90 + 3 * i % 5), 'parent', G) for i, (x, y) in enumerate(((4.2, 1.7), (3.0, 3.2), (6.4, .4), (7.6, 2.6), (9.6, 1.2), (5.6, 4.4)))]
    hs = rider(1, 'foe', solo=True); stride(hs, lambda b: b); rath(lambda b: (X(24) + 6 - 3.0 * (b - 24) - 14 * 0 + 0, 5.6, 0) if 0 else (X(22.5) - 2.5 + 4.2 * (b - 22.5), 4.6, 0), 90, lambda b: 4.2 * (b - 21), 'foe', hs, 0); rath(lambda b: (X(24) - 3.5 + 4.2 * (b - 24), 5.4, 0), 90, lambda b: 4.2 * (b - 21), 'foe', hs, 1)
    [blast((X(q) - dx, y, .4), q, s_, i, 30) for i, (q, dx, y, s_) in enumerate(((21, 1.5, 3.2, 1.9), (22, 2.5, 4.4, 2.2), (23, 1.5, 3.0, 1.9), (24, 2.5, 5.2, 2.3), (21.5, 4, 6, 1.6), (23.5, 4, 6.5, 1.6)))]; [smoke(x, y, 13, 1.3, i) for i, (x, y) in enumerate(((8, 20), (-4, 24), (-16, 20)))]; arrows(70, (-34, 12, 4), (10, 22, 6), (-22, -5, 0), (12, 3, 0), 20.6, 24.5, 1.3, 6, 5); clods([(q + o, (X(q + o) + w, sx)) for q in range(21, 25) for o, w, sx in ((.02, .5, .16), (.13, .5, -.16), (.42, -.6, .16), (.55, -.6, -.16))], back=(1, 0, 0))
    rig(lambda b: (X(b), 0, 0), [A_((-2.6, -4.8, 3.2), 0, 560, 'fff0dc', 1.4, (-.4, 0, 1.8)), A_((2.6, 3.4, 4.2), 0, 900, 'ff9040', 1.5, (0, 0, 1.8)), A_((-4, 3, 4), 0, 700, 'ffc070', 1.5, (-1, 0, 1.6)), A_((3.4, -3.6, 1.6), 0, 200, '8fa8ff', 2, (0, 0, 1.6)), A_((0, 6, 8), 0, 1700, 'ffc080', 5, (-2, 6, 0))]); cine(lambda b: (lambda l, g, z: (l + [X(b), 0, 0], g + [X(b), 0, 0], z, -4 + 3 * math.sin(b * 3)))(*path([(21, (-1.0, -6.6, .8), (-.9, 0, 1.6), 28), (23, (-3.4, -5.6, .6), (-.8, 0, 1.7), 28), (25, (-5.6, -3.6, 1.0), (-.6, 0, 1.8), 28)], b)), 5, .08, .035)

if S in ('whip', 'stand'):
    red_ = S == 'whip'; sky(WAR if red_ else [(-1, '0a0810'), (-.02, 'ff7a30'), (.08, 'b83a3a'), (.25, '4a2050'), (.6, '141a48'), (1, '080c26')], 1.0); ground(stone('dirt', '543226' if red_ else '4a3838', 3, .7, .9, .3), 80, .03); fs = troop('foe', ['spear', 'sword', 'spear'], ATT, FLY, 9000); rng = np.random.default_rng(2)
    ST = 45; HITS = [b0 + .5 * i for i in range(int((b1 - b0) * 2))]; TH = [20 + (ST if red_ else -ST) * i for i in range(len(HITS))]; R0 = 2.35 if red_ else 1.42; cam_ = (lambda b: 85 + whip(b, 90, .22) - 90 * b0) if red_ else (lambda b: 140 + whip(b, -90, .22) + 90 * b0)
    for i, (a, q) in enumerate(zip(TH, HITS)):
        o = own(fs[i % 3]); d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a))]); o.rotation_euler = (0, 0, math.radians(a + 180)); setk(o, lambda b, q=q: min(1, max(0, (b - q) * 6)))
        for f in range(F0, int(fr(q))): t = max(0, (fr(q) - f) / fr(1)); o.location = (*(d * (R0 + .9 * min(1.2, t))), 0); o.keyframe_insert('location', frame=f)
        blk = [f for f in range(F0, int(fr(q - .3))) if abs((cam_(Bt(f)) - a + 180) % 360 - 180) < 30]
        if not red_:        # nobody may stand or fall between the camera and the hero
            for f in range(F0 - 1, F1 + 1): bb = Bt(f); o.hide_render = bb < q - .75 or abs((cam_(bb) - a + 180) % 360 - 180) < 42; o.keyframe_insert('hide_render', frame=f)
        elif blk: o.hide_render = True; o.keyframe_insert('hide_render', frame=F0 - 1); o.hide_render = False; o.keyframe_insert('hide_render', frame=blk[-1] + 1)
        o.location = (*(d * R0), 0); spin(o, q, d, 2.0, 2.0); burst((d[0] * (R0 - .4), d[1] * (R0 - .4), 1.5), q, 80, i, 1.4); junk((d[0] * R0, d[1] * R0, 1.0), q, 7 if red_ else 4, i, .8 if red_ else .5)
    rg = troop('foe', ['spear', 'sword'], GUARDP, ATT, 5500); [cheer(m, b0, b1, .5 * i, 0, 1) for i, m in enumerate(rg)]; [scatter([rg[k % 2]], [(R * math.sin(u), -R * math.cos(u), 0)], math.degrees(u) + 180, 8, k) for R, n in ((8.2, 30), (9.6, 36), (11, 42)) for k, u in enumerate(np.linspace(0, 6.283, n, endpoint=False))]
    fires([(6.6 * math.sin(u), 6.6 * math.cos(u)) for u in np.linspace(0, 6.283, 13, endpoint=False)], (2.4, 3.8)); [flash(light('POINT', (6.2 * math.sin(u), 6.2 * math.cos(u), 1.6), 260, 'ff8030', .3), 260, .8, b0, b1) for u in np.linspace(0, 6.283, 5, endpoint=False)]; [blast((9.5 * math.sin(u), 9.5 * math.cos(u), .4), b0 + i, 2.0, i, 16) for i, u in enumerate((.4, 2.6, 4.4, 1.5, 5.6)[:int(b1 - b0)])]; sparks(170, (-5, -5, 0), (5, 5, 4.5), b0, b1, up=1.1, seed=8); A_((0, 0, 6.4), 0, 900, 'ffd8b0', 2.4, (0, 0, 0)); A_((-5, -5, 4), 0, 420, '7d9cff', 2, (0, 0, 1.6)); A_((5, 5, 4), 0, 420, 'ff9a50', 2, (0, 0, 1.6))
    if red_:
        h = beast.horse(); p = warrior(spear=True); r = mount(p, h); PS = [REAR, {**beast.gallop(.42), 'Head': -20}]
        for f in range(F0, F1):
            b = Bt(f); a = 20 + ST * 2 * whip(b - b0, 1, .3) - 20; k = .5 - .5 * math.cos(math.pi * (b - b0)); k = sm(k); h.pose(mix({'Neck1': 8, 'Neck2': 4, 'ShL': -20 * (1 - k), 'CaL': 50 * (1 - k), 'T1': 24}, REAR, k * .85), loc=(0, 0, 0), yaw=a, pitch=-36 * k, stand=['HfL', 'HfR'] if k > .02 else ['FeL', 'FeR', 'HfL', 'HfR'], frame=f, wind=1.2, t=b)
        ks = []
        for i, q in enumerate(HITS): sd = 1 if i % 2 else -1; ks += [(q - .22, {**RIDE, 'root': r, 'RightReach': (-.46, .05, 1.95, -1, .2, .1), 'RightHand': ('m', -.1, -.2, 1, -.1, .55, .8), 'Spine2': ('e', -6, -22 * sd, 0), 'face': {'brow_down': 1.2, 'open': .6}, 'cape': {'blow': .8, 'side': .3 * sd, 'wide': .3}}), (q, {**RIDE, 'root': r, 'RightReach': (-.30 - .2 * (sd < 0), -.46, 1.25, -.9, .1, -.4), 'RightHand': ('m', .2 * sd, -1, -.2, .4 * sd, -.85, -.35), 'Spine2': ('e', 12, 20 * sd, 0), 'face': {'brow_down': 1.3, 'open': 1}, 'cape': {'blow': .9, 'side': -.3 * sd, 'wide': .3}})]
        act(p, ks, b0, b1, wind=1.3); cine(lambda b: (lambda u, R, z: ((R * math.sin(u), -R * math.cos(u), z), (0, 0, 1.95), 27, 6 * math.sin(math.pi * b)))(math.radians(cam_(b)), 6.5 - .5 * math.exp(-4 * (b % 1)), 1.7 + .9 * math.sin(b * .9)), 5.6, .07, .02)
    else:
        j = warrior('Jhala', '4a0a14', 'c8902c', '7a0a14', 'ff7a10', sword=True, seed=23, skin='8a5230', beard=1.0, face={'nose/nose-scale-horiz-incr': .3}); ks = []
        for i, q in enumerate(HITS): z_ = 1.35 + .22 * (i % 3); L = {**STAND, 'LeftUpLeg': (.2, -.5, -1), 'RightUpLeg': (-.22, .42, -1), 'LeftLeg': (.05, .25, -1), 'RightLeg': (-.08, .30, -1), 'hip': (0, 0, -.11), 'LeftArm': (.6, .1, -.6), 'LeftForeArm': (.4, -.6, .2), 'fist': (.8, 1.12), 'cape': {'blow': .6, 'side': .3, 'wide': .3}}; ks += [(q - .22, {**L, 'RightReach': (-.42, .12, 1.80 if i % 2 else 1.2, -1, .2, .1), 'RightHand': ('m', -.1, -.2, 1, -.1, .75, .65), 'Spine2': ('e', -6, -26, 0), 'face': {'brow_down': 1.2, 'open': .5}, 'root': (0, 0, 0, TH[i] + 40)}), (q, {**L, 'RightReach': (-.10, -.50, z_, -.8, .1, -.4), 'RightHand': ('m', .2, -1, 0, .55, -.8, .1), 'Spine2': ('e', 8, 24, 0), 'face': {'brow_down': 1.3, 'open': .9}, 'root': (0, 0, 0, TH[i])})]
        act(j, ks, b0, b1, wind=1.2); arrows(60, (-14, 10, 5), (14, 16, 7), (-5, -5, 0), (5, 5, 0), b0 - .5, b1 - 1, 1.2, 4, 5); cine(lambda b: (lambda u, R, z: ((R * math.sin(u), -R * math.cos(u), z), (0, 0, 1.28), 33, -6 * math.sin(math.pi * b)))(math.radians(cam_(b)), 4.2 - .4 * math.exp(-4 * (b % 1)), 2.5 + .5 * math.sin(b * .9)), 5.6, .07, .02)

if S == 'tusk':
    sky([(-1, '0a0c10'), (-.02, 'c86a2a'), (.07, '7a3a34'), (.22, '34344e'), (.6, '141a34'), (1, '080c1e')], 1.0, (0, 1, .16), 'ffb060', 5); ground(stone('dirt', '4a3a34', 3, .8, .9, .3), 120, .04); mountains(5, MT['war'], y0=50, base=-3); E = beast.elephant(); Yy = lambda b: 7.0 - 1.25 * (b - 29); m = warrior('ManS', '0c2a24', 'a8883a', '0a2a22', '0c5a42', seed=33, skin='8a5230', beard=1.0, sun=False, metal='3a3c44', sword=True); e = E.seat(); m.arm.parent = e; d = fighter(4, 'foe', None, 1); e2 = E.seat('Head'); d.arm.parent = e2; d.apply(sets.full(d, {'root': (0, -1.05, 1.80, 0), **{q: RIDE[q] for q in ('LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg')}, 'LeftReach': (.2, -.4, 1.1, 1, .2, -.2), 'RightReach': (-.2, -.4, 1.1, -1, .2, -.2), 'fist': (.9, .9)}))
    for f in range(F0, F1): b = Bt(f); g = sm((b - 31) * 2) * (1 - sm((b - 32.4) * 2)); E.pose(mix(beast.ewalk(b / 2 + .1, 1.25), {'P1': -20, 'P2': -30, 'P3': -44, 'P4': -44, 'P5': -36, 'Head': (-8, 0, 0), 'ErL': (0, 0, 40), 'ErR': (0, 0, -40)}, g * .9), loc=(.25, Yy(b), .03 * abs(math.sin(math.pi * b))), frame=f)
    ps = {**STAND, 'root': (0, -.15, 2.66, 0), 'LeftReach': (.44, -.40, 1.12, 1, .2, -.2), 'RightReach': (-.40, -.30, 1.40, -1, .1, -.3), 'RightHand': ('m', 0, -1, .1, -.1, -.1, 1), 'fist': (.8, 1.1), 'face': TUFF, 'Head': ('e', 20, 0, 0), 'cape': {'blow': .3}}; act(m, [(28, ps), (31, {**ps, 'RightReach': (-.42, -.30, 1.95, -1, .1, .1), 'RightHand': ('m', -.1, -.8, .4, 0, -.8, .55), 'face': {'brow_down': 1.3, 'open': 1}})], b0, b1, wind=.8); wk = troop('foe', ['spear', 'sword'], WALK1, WALK2, 6500); swing(wk, lambda b, i: .5 - .5 * math.cos(math.pi * (b + i * .5))); G = link(bpy.data.objects.new('G', None)); move(G, lambda b: (0, -1.05 * (b - 29), 0)); [setattr(o, 'parent', G) for o in scatter(wk, field(-12, 12, 8, 30, 0, 1.25, 2, keep=lambda q: abs(q[0] - .25) > 1.9 or q[1] > 13), 0, 6, 3)]; hs = rider(0, 'foe', solo=True); stride(hs, lambda b: b); [rath(lambda b, x=x: (x, 11 - 1.9 * (b - 29), 0), 0, lambda b: 1.9 * b, 'foe', hs, i) for i, x in enumerate((-3.6, 4.2))]
    [junk((.25 + sx * .4, Yy(q) - .8, .1), q, 16, i, .7, .6) for i, (q, sx) in enumerate(((29, 1), (30, -1), (31, 1), (32, -1)))]; [clods([(q, (.25 + sx * .4, Yy(q) - 1))], q, (0, -1, 0)) for q, sx in ((29, 1), (30, -1), (31, 1), (32, -1))]; [blast((x, y, .4), q, 2.2, i, 18) for i, (x, y, q) in enumerate(((-4.4, 7, 29), (5, 9, 30), (-5.5, 11, 31), (4.5, 5, 32)))]; rng = np.random.default_rng(3); fires([(rng.uniform(2.6, 8) * rng.choice([-1, 1]), rng.uniform(3, 14)) for _ in range(12)], (2, 4)); lightning([29, 31], 4); [smoke(x, 24, 15, 1.8, i) for i, x in enumerate((-9, 9))]; sparks(170, (-4, -4, 0), (4, 6, 6), b0, b1, up=.9, seed=4)
    A_((2.8, -3.0, 4.6), 0, 700, 'ffe0c0', 1.6, (.2, 4.5, 3.2)); A_((-4, 7, 7), 0, 1700, 'ff7a30', 2.5, (.2, 5, 3)); A_((4.5, 7, 7), 0, 1300, 'ff9a50', 2.5, (.2, 5, 3)); A_((-4, -2, 2), 0, 420, '6a86ff', 2, (.2, 4.5, 2)); cine(lambda b: path([(29, (-2.9, -2.8, .5), (.2, 5, 2.6), 25), (31, (-3.3, -2.8, .8), (.1, 4, 2.9), 25), (33, (-3.7, -3.0, 1.3), (.1, 2.4, 3.0), 25)], b), 6, .08, .03)

def duel_set(sun=(1, .30, .16)):
    sky([(-1, '4a2418'), (-.02, 'ffc070'), (.08, 'ff7a40'), (.22, 'd0405a'), (.45, '7a2a7a'), (.8, '2a2068'), (1, '1a1650')], 1.0, sun, 'ffe0a0', 10); ground(stone('dirt', '5a3a2c', 3, .7, .9, .3), 160, .04, 120); m = troop('foe', ['spear', 'sword'], GUARDP, {**ATT}, 6000) + troop('ally', ['spear', 'sword'], GUARDP, {**ATT}, 6000); [cheer(q, b0, b1, .5 * (i % 2), 0, 1) for i, q in enumerate(m)]
    for k, ms in ((0, m[:2]), (1, m[2:])):
        for sx in (1,): scatter(ms, [(sx * q[0], q[1], 0) for q in field(7.5, 17, *((1, 16) if k == 0 else (-17, -1)), 0, 1.35, 3 + k)], -sx * 90, 14, 5 + k)
    scatter(m[:2], field(-9, 7.5, 9.5, 18, 0, 1.35, 9), 0, 12, 8)
    for i, (x, y, c) in enumerate(((9, 5, '0e6a44'), (10, 12, '0e6a44'), (-9, 6, '0e6a44'), (9.5, -7, 'ff6a10'), (-9, -5, 'ff6a10'), (-10, -12, 'c8101c'))): flag(x, y, 5.6, .9, 1.9, mat('df' + c, c, .6, emit=.15), 1, i, f0=F0, f1=F1)
    rng = np.random.default_rng(3); fires([(sx * rng.uniform(5.4, 7), y) for sx in (1,) for y in np.arange(-9, 14, 1.7)], (1.8, 3.6), 2); [smoke(x, y, 15, 1.6, i) for i, (x, y) in enumerate(((20, 6), (22, -8), (-20, 4)))]

if S == 'run':
    V_ = 6.4; sky(WAR, 1.0, (.06, 1, .12), 'ffc070', 9); mountains(9, MT['war'], y0=70, base=-3); ground(stone('dirt', '543226', 3, .7, .9, .3), 200, .04, 160); Yh = lambda b: -24 + V_ * (b - 33); h = beast.horse(); p = pratapR(); r = mount(p, h); el = hathi(); stride(el, lambda b: b / 2)
    for f in range(F0, F1): b = Bt(f); h.pose(beast.gallop(b), loc=(.25 * math.sin(b * 2), Yh(b), beast.bounce(b)), yaw=180, frame=f, wind=1.4, t=b)
    act(p, [k_ for i, q in enumerate((33, 34, 35, 36)) for k_ in strike(q, r, i)], b0, b1, wind=1.4); E = place(el, (0, 0, 0), 0, 1.15); move(E, lambda b: (0, 11 - .8 * (b - 33), 0)); fs = troop('foe', ['spear', 'sword', 'spear'], ATT, FLY, 9000); rng = np.random.default_rng(5)
    for i, q in enumerate(sorted([q_ + o_ for q_ in range(33, 37) for o_ in (0, .02, .5)])): o = own(fs[i % 3]); sx = 1 if i % 2 else -1; o.location = (sx * .85, Yh(q) + 1.8, 0); setk(o, lambda b, q=q: min(1, max(0, (b - q) * 6))); spin(o, q, np.array([sx * 1.1, .55]), rng.uniform(2, 3.6), rng.uniform(3, 5)); burst((sx * .7, Yh(q) + 1.5, 1.4), q, 30, i, 1.1)
    w = troop('foe', ['spear', 'sword'], GUARDP, ATT, 6000); [cheer(m, b0, b1, .5 * i, 0, 1) for i, m in enumerate(w)]; [scatter(w, [(sx * q[0], q[1], 0) for q in field(3.4, 11, -24, 26, 0, 1.5, 3)], -sx * 60, 20, 6) for sx in (-1, 1)]; fires([(sx * 2.7, y) for sx in (-1, 1) for y in np.arange(-20, 12, 3.4)], (1.8, 3.4), 2); [blast((sx * 3.4, Yh(q) + 6, .4), q, 2.0, i, 24) for i, (q, sx) in enumerate(((33, -1), (34, 1), (35, -1), (36, 1)))]; arrows(80, (-9, 14, 4), (9, 24, 6), (-5, -24, 0), (5, 4, 0), 32.4, 36.4, 1.2, 6, 4); clods([(q + o, (sx, Yh(q + o) - w_)) for q in range(33, 37) for o, w_, sx in ((.02, .5, .16), (.13, .5, -.16), (.42, -.6, .16), (.55, -.6, -.16))], back=(0, -1, 0))
    rig(lambda b: (0, Yh(b), 0), [A_((2.6, -5, 4.0), 0, 620, 'fff0dc', 1.6, (0, 0, 1.9)), A_((-3.4, 3.4, 4.6), 0, 1000, 'ff8a40', 1.6, (0, 0, 2)), A_((-3.0, -4, 2), 0, 260, '7088ff', 2, (0, 0, 1.6)), A_((0, 10, 9), 0, 2200, 'ff9a50', 5, (0, 14, 1))]); A_((0, 2, 8), 0, 1500, 'ffc890', 3, (0, 10, 2.8)); cine(lambda b: (lambda l, g, z: (l + [0, Yh(b), 0], g + [0, Yh(b), 0], z, 3 * math.sin(b * 3)))(*path([(33, (1.7, -6.0, 1.5), (-.1, 4, 2.0), 26), (35, (-1.6, -5.2, 2.7), (0, 5, 2.0), 25), (37, (.9, -5.6, .9), (0, 6, 2.6), 25)], b)), 6, .08, .035)

THROW = {**RAISE, 'Spine1': ('e', 6, 0, 0), 'Spine2': ('e', -14, -26, 0), 'RightReach': (-.44, .20, 1.95, -1, .3, .2), 'RightHand': ('m', -.1, -.2, 1, .10, -1, .22)}
if S in ('rear', 'rear2'):
    duel_set(); E = beast.elephant(); E.arm.scale = (1.08,) * 3; h = beast.horse(); p = pratapR(); r = mount(p, h); m = warrior('ManS', '0c2a24', 'a8883a', '0a2a22', '0c5a42', seed=33, skin='8a5230', beard=1.0, sun=False, metal='3a3c44', sword=True, cape=False); e = E.seat(); m.arm.parent = e; d = fighter(4, 'foe', None, 1); e2 = E.seat('Head'); d.arm.parent = e2; d.apply(sets.full(d, {'root': (0, -1.05, 1.80, 0), **{q: RIDE[q] for q in ('LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg')}, 'LeftReach': (.25, -.4, 1.5, 1, .2, -.2), 'RightReach': (-.25, -.4, 1.5, -1, .2, -.2), 'fist': (.9, .9), 'Spine1': ('e', -14, 0, 0)}))
    gb = {**STAND, 'root': (0, -.05, 2.66, 0), 'LeftReach': (.44, -.40, 1.12, 1, .2, -.2), 'RightReach': (-.42, -.20, 1.7, -1, .1, 0), 'RightHand': ('m', -.1, -.8, .4, 0, -.2, 1), 'fist': (.8, 1.1), 'face': {'brow_down': .8, 'open': .8}, 'Head': ('e', 12, 0, 0)}; act(m, [(36, gb), (42, {**gb, 'Spine1': ('e', -14, 0, 0), 'face': {'wide': 1, 'open': 1}})], b0, b1); yS = -1.75
    for f in range(F0, F1):
        b = Bt(f); g = sm((b - 40) / 2.2); E.pose(mix(beast.ewalk(b / 2.5, .6), {'P1': -20, 'P2': -36, 'P3': -40, 'P4': -40, 'P5': -30, 'Head': (-12, 0, 0), 'ErL': (0, 0, 40), 'ErR': (0, 0, -40)}, g), loc=(0, 3.1, 0), frame=f)
        if b < 39.5: h.pose(beast.gallop(b), loc=(0, yS - .75 - 6.0 * (39.5 - b), beast.bounce(b)), yaw=180, frame=f, wind=1.3, t=b)
        else:
            k = 1 - (1 - min(1, (b - 39.5) / 3.2)) ** 2.2; pp = mix(beast.gallop(39.5), {**REAR, 'ShL': -58, 'ShR': -40}, min(1, k * 1.25)); pp['ShL'] = (pp['ShL'][0] + 7 * math.sin(b * 2.4), 0, 0); pp['CaR'] = (pp['CaR'][0] + 16 * math.sin(b * 2.1), 0, 0); u = min(1, k * 3); h.pose(pp, loc=(0, yS, 0), yaw=180, pitch=-49 * k - .2, stand=['HfL', 'HfR'], frame=f, wind=1.1 if b < 42 else .7, t=b if b < 42 else 42 + (b - 42) * .35)
    act(p, [(36, {**LANCE, 'root': r}), (41, {**RAISE, 'root': r, 'Spine1': ('e', 30, 0, 0)}), (43.6, {**THROW, 'root': r, 'Spine1': ('e', 22, 0, 0), 'face': {'brow_down': 1.4, 'open': 1}})], b0, b1, wind=1.0, slow=.6); clods([(q, (sx * .16, yS + .2)) for q in (39.5, 40, 40.5) for sx in (-1, 1)], back=(0, -1, 0)); [blast((sx * 5.4, y, .4), q, 1.9, i, 24) for i, (q, sx, y) in enumerate(((37, 1.1, 5), (38, 1.3, 9), (39, 1, 1), (40, 1.4, 6), (41, 1.1, 10), (42, 1.2, 2), (43, 1.3, 7), (44, 1.1, 4)))]; arrows(110, (0, 12, 5), (9, 20, 7), (-3, -5, 0), (8, 1, 0), 36.5, 43.5, 2.0, 6, 5); arrows(90, (2, -20, 5), (12, -14, 7), (-1, 4, 0), (9, 13, 0), 36.5, 43.5, 2.0, 7, 5); sparks(220, (-5, -5, 0), (5, 6, 6), b0, b1, up=.7, seed=4)
    A_((-3.5, -4.4, 4.5), 0, 750, 'fff0dc', 1.8, (0, 0, 2.4)); A_((4.6, .4, 5.5), 0, 1700, 'ff8a40', 2.2, (0, .4, 2.6)); A_((-4.8, 4.0, 5), 0, 900, 'ffb870', 2, (0, 2.4, 2.8)); A_((-5, 0, 1.4), 0, 420, '7a90ff', 2.4, (0, 0, 2)); 
    if S == 'rear': cine(lambda b: (lambda u, R, z, tz, ln: ((R * math.sin(u) * -1, .3 - R * math.cos(u), z), (0, .55, tz), ln, 3 * math.sin(b * .8)))(math.radians(path([(37, 34), (40, 46), (42.5, 58), (45, 72)], b)[0]), *path([(37, 9.4, 1.0, 2.1, 27), (40, 9.2, .7, 2.3, 27), (42.5, 9.8, .8, 2.6, 27), (45, 10.4, 1.3, 2.7, 27)], b)), 7, .05, .02)
    else: cine(lambda b: (*path([(41, (-3.9, -.5, .35), (0, -.95, 2.55), 23), (43, (-4.4, -1.5, .30), (0, -.8, 2.75), 24), (45, (-4.4, -3.4, .8), (0, -.2, 2.95), 25)], b), -7 + 2 * (b - 41)), 7, .07, .025)

if S == 'hit':
    duel_set(); E = beast.elephant(howdah=False); E.arm.scale = (1.08,) * 3; h = beast.horse(); p = warrior(spear=False); r = mount(p, h); m = warrior('ManS', '0c2a24', 'a8883a', '0a2a22', '0c5a42', seed=33, skin='8a5230', beard=1.0, sun=False, metal='3a3c44', cape=False); e = E.seat(); m.arm.parent = e; wd = mat('hwood', '7a1a14', .4, bump=.2, bscale=60, coat=.3); v, f = lathe(lambda u, t: (math.cos(u) * .62 * t, .05 + math.sin(u) * .72 * t, 2.80 + .22 * max(0, t - .85) / .15), 34, 8); E.add('how', v, f, wd, 'Body', solid=.05)
    act(m, [(44, {**STAND, 'root': (0, -.05, 2.66, 0), 'LeftReach': (.44, -.40, 1.12, 1, .2, -.2), 'RightReach': (-.42, -.20, 1.7, -1, .1, 0), 'face': {'wide': 1, 'open': 1}}), (45.2, {**KNEEL, 'root': (0, .10, 2.32, 0), 'LeftReach': (.24, -.24, 1.72, 1, .1, .3), 'RightReach': (-.24, -.24, 1.72, -1, .1, .3), 'Spine1': ('e', 26, 0, 0), 'Head': ('e', 24, 0, 0), 'face': {'wide': 1, 'open': .8}})], b0, b1)
    for f in range(F0, F1): b = Bt(f); g = math.exp(-1.1 * max(0, b - 45.1)); g *= sm((b - 45) * 5); E.pose(mix(beast.ewalk(.15, .4), {'P1': -34, 'P2': -46, 'P3': -40, 'P4': -34, 'P5': -30, 'Head': (-20, 0, 8), 'ErL': (0, 0, 46), 'ErR': (0, 0, -46), 'Body': (-7, 0, 0)}, .35 + .65 * g), loc=(0, 3.1 + .5 * sm((b - 45) / 2), 0), frame=f); k = 1 - sm((b - 46.25) / .75) ** 1.4; h.pose(mix({'Neck1': 10, 'Neck2': 6, 'T1': 26, 'ThL': 8, 'ThR': -4, 'ShL': -14, 'CaL': 26, 'FoL': -10}, {**REAR, 'ShL': -58, 'ShR': -40}, k), loc=(0, -1.75, 0), yaw=180 + 28 * sm((b - 46) / 2), pitch=-49 * k - .2, stand=['HfL', 'HfR'] if k > .02 else ['FeR', 'HfL', 'HfR'], frame=f, wind=1.2, t=b)
    act(p, [(44, {**THROW, 'root': r, 'Spine1': ('e', 22, 0, 0)}), (45.05, {**RIDE, 'root': r, 'Spine1': ('e', 40, 0, 0), 'Spine2': ('e', 10, 26, 0), 'RightReach': (-.20, -.62, 1.55, -1, .2, .2), 'RightHand': ('m', 0, -1, .1, 0, -.1, 1), 'fist': (.8, .2), 'face': {'brow_down': 1.4, 'open': 1}, 'cape': {'blow': 1, 'wide': .4}}), (47, {**RIDE, 'root': r, 'RightReach': (-.42, -.25, 1.2, -1, .2, -.4), 'RightHand': ('m', 0, -1, -.2, 0, -.2, 1), 'fist': (.8, .8), 'face': TUFF, 'cape': {'blow': .6}, 'Head': ('e', 4, -20, 0)})], b0, b1, wind=1.2)
    [clods([(47, (sx * .3, .1))], back=(0, 1, 0)) for sx in (-1, 0, 1)]; junk((0, .2, .1), 47, 22, 9, 1.0, .7); C = (0, 3.2, 4.1); boom(C, 45, 2.6, 1, 1.4); boom((.3, 3.6, 3.8), 45.5, 1.8, 2, 1.2); junk((0, 3.2, 3.5), 45, 70, 3, 1.5, 1.0); burst((0, 2.6, 3.9), 45, 240, 5, 2.6, life=1.4); burst((0, -.4, 3.2), 45, 90, 6, 1.6); [blast((sx * 5.4, y, .4), q, 2.2, i + 5, 26) for i, (q, sx, y) in enumerate(((46, 1, 3), (46.5, 1, -4), (47, 1, 6), (48, 1, 0)))]; arrows(80, (2, -20, 5), (12, -14, 7), (0, 5, 0), (7, 13, 0), 44.5, 48, 1.6, 7, 5); sparks(240, (-5, -5, 0), (5, 6, 6), b0, b1, up=1.1, seed=4)
    A_((-3.5, -4.4, 4.5), 0, 750, 'fff0dc', 1.8, (0, 0, 2.4)); A_((4.6, .4, 5.5), 0, 1700, 'ff8a40', 2.2, (0, .4, 2.6)); A_((-4.8, 4.0, 5), 0, 900, 'ffb870', 2, (0, 2.4, 2.8)); A_((-5, 0, 1.4), 0, 420, '7a90ff', 2.4, (0, 0, 2)); cine(lambda b: (*path([(45, (-3.2, -6.6, 2.9), (.1, 1.8, 3.2), 27), (46.2, (-3.8, -7.4, 2.0), (.1, 1.4, 3.0), 27), (49, (-5.4, -6.6, 1.0), (0, .2, 2.5), 28)], b), -4 + 2 * (b - 45)), 7, .09, .035)

if S == 'ring':
    sky(NIGHT_, .9); ground(stone('dirt', '4a4048', 3, .7, .9, .3), 80, .03); h = beast.horse(); p = warrior(sword=True); r = mount(p, h); fs = troop('foe', ['spear', 'spear', 'sword'], {**ATT, 'RightReach': (-.36, -.2, 1.35, -1, .2, -.2), 'RightHand': ('m', -.1, -.9, .1, 0, -1, .12)}, {**ATT, 'RightReach': (-.30, -.46, 1.30, -1, .2, -.2), 'RightHand': ('m', -.1, -.9, .1, 0, -1, .05)}, 8000); [cheer(m, b0, b1, .5 * (i % 2), 0, 1) for i, m in enumerate(fs)]
    for R, n in ((4.6, 20), (5.9, 27), (7.2, 34), (8.6, 40), (10, 46)):
        for k_, u in enumerate(np.linspace(0, 6.283, n, endpoint=False)):
            o = place(fs[k_ % 3], (0, 0, 0), math.degrees(u) + 180)
            for f in (F0, F1): t = (Bt(f) - 49) / 4; q = R - 1.1 * t; o.location = (q * math.sin(u), -q * math.cos(u), 0); o.keyframe_insert('location', frame=f)
    for f in range(F0, F1): b = Bt(f); h.pose({'Neck1': 14 + 4 * math.sin(b * 3), 'Neck2': 8, 'Head': 6, 'T1': 20 + 8 * math.sin(3 * b), 'ShL': -16 * max(0, math.sin(math.pi * b)), 'CaL': 50 * max(0, math.sin(math.pi * b)), 'ShR': -16 * max(0, -math.sin(math.pi * b)), 'CaR': 50 * max(0, -math.sin(math.pi * b))}, yaw=30 + 34 * (b - 49), stand=['FeL', 'FeR', 'HfL', 'HfR'], frame=f, wind=.8, t=b)
    w_ = {**RIDE, 'root': r, 'Spine1': ('e', 30, 0, 8), 'Head': ('e', 12, 0, 0), 'LeftReach': (-.06, -.22, 1.22, 1, .2, -.4), 'RightReach': (-.52, -.20, 1.05, -1, .2, -.4), 'RightHand': ('m', -.2, -.8, -.4, -.3, -.6, -.6), 'face': {'brow_down': 1, 'open': .5, 'squint': .6}, 'cape': {'blow': .3}}; act(p, [(48, w_), (51, {**w_, 'Spine1': ('e', 14, 0, 4), 'Head': ('e', -6, 26, 0), 'face': TUFF}), (52, {**w_, 'Spine1': ('e', 14, 0, 4), 'Head': ('e', -4, -30, 0), 'face': TUFF})], b0, b1, wind=.8); arrows(170, (-16, -16, 5), (16, 16, 8), (-4, -4, 0), (4, 4, 0), 48.6, 52, 1.2, 3, 7); fires([(3.2 * math.sin(u), 3.2 * math.cos(u)) for u in (.5, 1.9, 3.1, 4.4, 5.5)], (1.0, 1.6)); [flash(light('POINT', (3 * math.sin(u), 3 * math.cos(u), 1.4), 170, 'ff8030', .3), 170, .7, b0, b1) for u in (.5, 2.6, 4.7)]; [blast((8.5 * math.sin(u), 8.5 * math.cos(u), .3), q, 2.0, i, 14) for i, (q, u) in enumerate(((49, 1), (50, 3), (51, 5), (52, 2.2)))]
    A_((0, 0, 9), 0, 1500, '9ab4ff', 3, (0, 0, 0)); A_((3, -3, 4), 0, 420, 'ffd0a0', 1.4, (0, 0, 1.7)); A_((-4, 4, 5), 0, 700, 'ff8a40', 1.6, (0, 0, 1.7)); cine(lambda b: (lambda u, R, z: ((R * math.sin(u), -R * math.cos(u), z), (0, 0, 1.3), 30, 0))(math.radians(20 + 30 * (b - 49)), *path([(49, 1.6, 13.5), (51, 3.8, 9.0), (53, 5.0, 4.2)], b)), 6, .05, .02)

def royal(x, y, z, yaw=0):
    """the king's gold parasol and sun standard"""
    E = link(bpy.data.objects.new('RY', None)); n0 = set(bpy.data.objects); V, F = tubes([[(0, 0, q) for q in np.linspace(0, 3.1, 6)]], [.030], 10, up=[0, 1, 0]); obj('rp', V, F, gold); V, F = lathe(lambda u, t: (math.cos(u) * .78 * math.sin(t * 1.5), math.sin(u) * .78 * math.sin(t * 1.5), 2.72 + .46 * math.cos(t * 1.5)), 64, 14); obj('rc', V, F, mat('royalc', 'a00c1c', .45, sheen=.1), solid=.012); V, F = tubes([[(math.cos(u) * .78, math.sin(u) * .78, 2.75 - .12 * w) for w in np.linspace(0, 1, 4)] for u in np.linspace(0, 6.283, 120)], [.009] * 120, 5); obj('rf', V, F, gold); V, F = tubes([[(math.cos(u) * .78 * math.sin(t), math.sin(u) * .78 * math.sin(t), 2.735 + .46 * math.cos(t)) for t in np.linspace(.05, 1.5, 12)] for u in np.linspace(0, 6.283, 12, endpoint=False)], [.012] * 12, 6); obj('rr', V, F, gold); V, F = balls([(0, 0, 3.24), (0, 0, 3.36)], [.07, .04], 12); obj('rk', V, F, gold)
    for o in set(bpy.data.objects) - n0: o.parent = E
    E.location = (x, y, z); return E
JH = dict(cloth='4a0a14', motif='c8902c', capec='7a0a14', plume='ff7a10', seed=23, skin='8a5230', beard=1.0, face={'nose/nose-scale-horiz-incr': .3})
if S == 'jhala':
    sky(WAR, 1.0, (0, 1, .13), 'ffb860', 9); mountains(3, MT['war'], y0=60, base=-3); ground(stone('dirt', '6a4434', 3, .7, .9, .3), 120, .04); j = warrior('Jhala', sword=True, **JH); w = {**STAND, 'root': (0, 0, 0, 0), 'LeftReach': (.44, -.16, 1.42, 1, .1, -.3), 'LeftHand': ('m', .1, -1, .1, 0, 0, 1), 'RightArm': (-.45, .05, -1), 'RightForeArm': (-.2, -.45, -.8), 'RightHand': ('m', -.1, -.5, -.9, -.2, -.6, -.8), 'fist': (1.0, 1.1), 'face': {'brow_down': 1, 'blink': 1}, 'Head': ('e', 26, 0, 0), 'cape': {'blow': .6, 'wide': .5}}; act(j, [(52, w), (54, {**w, 'Head': ('e', 6, 0, 0), 'face': {'brow_down': 1.3, 'squint': .3}}), (55, {**w, 'Head': ('e', -4, 0, 0), 'RightReach': (-.42, -.10, 2.0, -1, .2, -.1), 'RightHand': ('m', -.2, -.9, .2, .05, -.1, 1), 'face': {'brow_down': 1.3, 'open': 1}})], b0, b1, wind=1.2); c_ = royal(.50, -.17, 0)
    for f in range(F0, F1): b = Bt(f); c_.location = (.50, -.17, .35 * (1 - ease(b - 53))); c_.rotation_euler = (.03 * math.sin(b * 2), .03 * math.cos(b * 1.7), 0); c_.keyframe_insert('location', frame=f); c_.keyframe_insert('rotation_euler', frame=f)
    fs = troop('foe', ['spear', 'sword'], WALK1, WALK2, 7000); swing(fs, lambda b, i: .5 - .5 * math.cos(math.pi * (b + i * .5) * 1.5)); G = link(bpy.data.objects.new('G', None)); move(G, lambda b: (0, 9 - 1.1 * (b - 53), 0)); [setattr(o, 'parent', G) for o in scatter(fs, field(-14, 14, 0, 22, 0, 1.2, 3), 0, 10, 4)]; rng = np.random.default_rng(5); fires([(rng.uniform(1.6, 6) * rng.choice([-1, 1]), rng.uniform(2.5, 7)) for _ in range(16)], (2.0, 4.2), 1); [blast((sx * 4, 6, .4), q, 2.2, i, 26) for i, (q, sx) in enumerate(((53, -1), (54, 1), (55, -1), (56, 1)))]; burst((-.42, -.2, 3.0), 55, 140, 7, 1.8); arrows(70, (-9, 14, 4), (9, 24, 6), (-5, -3, 0), (5, 4, 0), 52.5, 55.8, 1.5, 6, 5); sparks(220, (-3, -2, 0), (3, 5, 5), b0, b1, up=1.0, seed=4)
    A_((1.8, -3.4, 2.8), 0, 260, 'ffe8d0', 1.2, (0, 0, 1.5)); A_((-2.4, 2.2, 3.6), 0, 700, 'ff6a28', 1.4, (0, 0, 1.6)); A_((2.4, 2.4, 3.6), 0, 560, 'ff9a40', 1.4, (0, 0, 1.6)); A_((-2.6, -2.0, 1.6), 0, 130, '7088ff', 1.6, (0, 0, 1.4)); cine(lambda b: path([(53, (.1, -2.0, 1.55), (.05, 0, 1.75), 40), (54.6, (.3, -2.7, 1.2), (.05, 0, 1.75), 36), (57, (-.5, -4.6, .55), (.05, 0, 1.75), 30)], b), 4, .07, .02)

if S == 'fall':
    sky([(-1, '0a0406'), (-.02, 'ff6a20'), (.10, 'e03a1c'), (.3, '7a1424'), (.6, '2a0c28'), (1, '0a0616')], 1.0, (0, 1, .10), 'ffc070', 12); ground(stone('dirt', '2a1a1a', 3, .7, .9, .3), 120, .05); mountains(6, ('0a0408', '14060c', '260a10', '3e1014', '5a1a18'), y0=60, base=-3); j = warrior('Jhala', sword=True, **JH); w = {**KNEEL, 'root': (0, 0, -.40, 24), 'RightReach': (-.10, -.46, 1.16, -1, .2, -.3), 'RightHand': ('m', .1, -.9, -.3, 0, -.1, -1), 'LeftReach': (.02, -.44, 1.22, 1, .2, -.3), 'fist': (1, 1.1), 'Spine1': ('e', 8, 0, 0), 'Head': ('e', -6, 0, 0), 'face': TUFF, 'cape': {'blow': .8, 'side': .5, 'wide': .4}}; act(j, [(61, {**w, 'root': (0, 0, -.2, 24)}), (62, w), (64, {**w, 'Spine1': ('e', 26, 0, 0), 'Head': ('e', 38, 0, 0), 'face': {'blink': 1}})], b0, b1, wind=1.1, slow=.7); royal(.95, .55, -.15); rng = np.random.default_rng(3); fires([(rng.uniform(2.2, 7) * rng.choice([-1, 1]), rng.uniform(4, 11)) for _ in range(14)], (1.8, 3.4), 1)
    fs = troop('foe', ['spear', 'sword'], GUARDP, {**GUARDP, 'Head': ('e', 10, 0, 0)}, 6000); scatter(fs, field(-14, 14, 10, 20, 0, 1.2, 3), 0, 10, 4); arrows(260, (-12, 16, 9), (12, 30, 14), (-5, -1.5, 0), (5, 7, 0), 61.0, 63.6, 1.5, 6, 6); sparks(200, (-4, -2, 0), (4, 6, 6), b0, b1, up=.7, seed=4); A_((-2.2, -2.8, 2.2), 0, 170, 'ffc8a0', 1.2, (0, 0, 1)); A_((0, 3.4, 4), 0, 900, 'ff6a28', 2, (0, 0, 1)); A_((3, -1, 2), 0, 60, '7088ff', 1.4, (0, 0, 1)); cine(lambda b: path([(62, (-.6, -5.6, .5), (.25, 0, 1.5), 32), (65, (-.2, -4.2, .7), (.2, 0, 1.35), 32)], b), 5, .04)

if S == 'leap':
    sky(NIGHT_, 1.0); V, F = balls([(3, 60, 26)], [6.5], 48); obj('moon', V, F, glow('moon', 'e8f0ff', 4)); mountains(6, MT['night'], y0=56, base=-14); rk = stone('cliff', '4a5068', 1.2, 1.0, .9, .3); rng = np.random.default_rng(4)
    for sx in (-1, 1):
        nx, nz = 46, 34; V = []
        for a in range(nz):
            for c in range(nx): t = c / (nx - 1); z = -a * .42; edge = sx * (3.0 + .5 * math.sin(a * .7 + sx) + .35 * math.sin(a * 1.9)); V.append((edge + sx * t * 16, -7 + 0 * t, z) if 0 else (edge * (1 if t > .001 else 1) + sx * (t ** 2) * .01, -6 + 14 * t, z + .10 * math.sin(3 * t * 6 + a)))
        obj('wall', np.array(V) + rng.normal(0, .13, (len(V), 3)), [(j_ * nx + i, j_ * nx + i + 1, (j_ + 1) * nx + i + 1, (j_ + 1) * nx + i) for j_ in range(nz - 1) for i in range(nx - 1)], rk); g = 30; V = [(sx * (3.0 + 18 * i / g), -6 + 14 * j_ / g, .06 * math.sin(i * 1.3 + j_)) for j_ in range(g + 1) for i in range(g + 1)]; obj('top', V, [(j_ * (g + 1) + i, j_ * (g + 1) + i + 1, (j_ + 1) * (g + 1) + i + 1, (j_ + 1) * (g + 1) + i) for j_ in range(g) for i in range(g)], stone('dirtn', '222a44', 3, .7, .9, .3)); 
    o = ocean(b0, b1, 30, .5, 1.2, y=0, speed=2.2, n=3); o.location[2] = -8.5; h = beast.horse(); stuck(h); p = warrior(); r = mount(p, h); X = lambda b: 5.6 - 11.2 * (b - 65) / 3; LP = {**beast.gallop(.62), 'ShL': -46, 'ShR': -34, 'FoL': -26, 'FoR': -20, 'CaL': 34, 'CaR': 62, 'ThL': 40, 'ThR': 30, 'GaL': 16, 'GaR': 24, 'HoL': -8, 'Neck1': 16, 'Neck2': 6, 'Head': -14, 'T1': 60}
    for f in range(F0, F1): b = Bt(f); u = (X(b) + 3.6) / 7.2; air = 4 * u * (1 - u) if 0 < u < 1 else 0; k = sm(min(1, air * 2.2)); h.pose(mix(beast.gallop(b * .8), LP, k), loc=(X(b), 0, 1.55 * air + beast.bounce(b) * (1 - k)), yaw=-90, pitch=-20 * (2 * u - 1) if 0 < u < 1 and 0 else -18 * (u - .5) * 2 * k, frame=f, wind=1.2, t=b * .6)
    act(p, [(64, {**RIDE, 'root': r, 'Spine1': ('e', 42, 0, 0), 'Head': ('e', 10, 0, 0), 'RightReach': (-.14, -.44, 1.12, -1, .2, -.4), 'face': {'brow_down': 1, 'squint': .6}, 'cape': {'blow': .9, 'wide': .3}}), (66.4, {**RIDE, 'root': r, 'Spine1': ('e', 30, 0, 0), 'Head': ('e', -4, 0, 0), 'RightReach': (-.14, -.44, 1.12, -1, .2, -.4), 'face': {'brow_down': 1.2, 'open': .5}, 'cape': {'blow': 1, 'wide': .4}})], b0, b1, wind=1.2, slow=.5); clods([(65.45, (3.0, 0)), (65.5, (3.1, .1)), (67.45, (-3.6, 0)), (67.5, (-3.7, .1))], back=(1, 0, 0)); arrows(60, (12, -2, 2), (18, 3, 4), (-3, -1.5, -8), (4, 3, -8), 64.6, 67, 1.6, 3, 3); fires([(9, 2), (11, 3.5), (8, 4.5), (13, 2)], (2, 3)); sparks(120, (-5, -3, -4), (6, 3, 4), b0, b1, up=.4, seed=3, c='9ac8ff', s=6)
    rig(lambda b: (X(b), 0, 1.0), [A_((-2.6, -4.6, 2.4), 0, 900, 'dfe8ff', 1.6, (0, 0, 1.4)), A_((1.5, 3.6, 4.4), 0, 1700, '8fb4ff', 1.6, (0, 0, 1.4)), A_((5, -1, 2), 0, 420, 'ff8a40', 1.4, (0, 0, 1.2))]); A_((0, -5, 3), 0, 1300, '7a9cff', 4, (0, 2, -4)); cine(lambda b: (*path([(65, (1.6, -7.0, -1.2), (2.3, 0, 1.5), 28), (66.5, (.4, -6.2, -1.3), (.1, 0, 2.0), 28), (68, (-1.4, -6.0, -.4), (-2.7, 0, 1.7), 28)], b), 4), 7, .04)

if S == 'death':
    sky(NIGHT_, .9); V, F = balls([(-5, 60, 20)], [6], 48); obj('moon', V, F, glow('moon', 'e8f0ff', 4)); mountains(8, MT['night'], y0=46, base=-3); ground(stone('dirtn', '222a44', 3, .7, .9, .3), 80, .03); grass(500, (-7, -4), (7, 12), 3, '4a6a5a', keep=lambda x, y: math.hypot(x, y) > 1.7); h = beast.horse(tack=True); h.pose({'ShL': -40, 'ShR': -26, 'CaL': 50, 'CaR': 34, 'ThL': 26, 'ThR': 40, 'GaL': 10, 'Neck1': (-6, 0, 0), 'Neck2': (-8, 0, 0), 'Head': (-10, 0, 0), 'T1': 10}, loc=(-.55, .55, .34), yaw=-104, roll=-84, wind=.25)
    p = warrior('Pratap', head='turban'); w = {**KNEEL, 'root': (-1.52, 1.62, -.40, 6), 'Spine1': ('e', 30, 0, 0), 'Head': ('e', 34, 0, 0), 'LeftReach': (.16, -.52, .92, 1, .2, -.3), 'RightReach': (-.16, -.54, .92, -1, .2, -.3), 'LeftHand': (0, -.8, -.6), 'RightHand': (0, -.8, -.6), 'face': {'brow_down': .5, 'brow_up': .7, 'blink': .8}, 'cape': {'blow': .2, 'wide': .3}}; act(p, [(67, w), (70, {**w, 'Spine1': ('e', 42, 0, 0), 'Head': ('e', 40, 0, 0), 'face': {'brow_up': .9, 'blink': 1}})], b0, b1, pulse=.2, wind=.5, slow=.5); sparks(150, (-4, -3, 0), (4, 5, 4), b0, b1, up=.35, seed=4, c='ffe0a0', s=9); V, F = tubes([[(.55, 2.1, 0), (.60, 2.1, 1.2), (.62, 2.1, 2.5)]], [.02], 8, up=[0, 1, 0]); obj('spr', V, F, mat('wood', '4b2a16', .5))
    A_((-2.8, -1.6, 2.4), 0, 260, 'ffc898', 1.4, (-.8, .7, .6)); A_((1.5, 4.0, 4.2), 0, 800, '9ab8ff', 1.8, (-.8, .8, .6)); A_((3, -1.5, 2), 0, 130, '7a98ff', 1.8, (-.4, .5, .5)); cine(lambda b: path([(68, (-3.0, -3.3, 1.25), (-.9, .8, .62), 30), (71, (-2.7, -2.4, 1.15), (-1.25, .95, .70), 32)], b), 4, .02)

if S == 'cave':
    sky([(-1, '030306'), (0, '0a0e20'), (1, '04050e')], .5); ground(stone('dirt', '4a342c', 3, .7, .9, .3), 40, .04); rk = stone('cavr', '4a3a3a', 1.4, 1.0, .9, .3); rng = np.random.default_rng(2)
    for i in range(46): u = rng.uniform(.15, 2.99); y = rng.uniform(1.5, 8); R = rng.uniform(4.2, 5.2); V, F = balls([(0, 0, 0)], [rng.uniform(.9, 1.7)], 10); V = np.array(V) * (1 + rng.normal(0, .08, (len(V), 1))); obj('cr', V + [R * math.cos(u), y, R * math.sin(u) * .9], F, rk)
    p = warrior('Pratap', head='turban', sword=True, spear=False); box((0, .55, .25), (1.0, .6, .5), rk, .10); w = {**SIT, 'root': (0, .30, -.42, 0), 'RightReach': (-.06, -.52, 1.18, -1, .2, -.4), 'RightHand': ('m', .1, -.9, -.2, 0, -.05, -1), 'LeftReach': (.08, -.50, 1.24, 1, .2, -.4), 'fist': (1, 1.1), 'Spine1': ('e', 14, 0, 0), 'Head': ('e', 18, 0, 0), 'face': {'brow_down': 1, 'blink': 1}, 'cape': {'wide': .3}, 'eye_l': ('e', 0, 0, 0), 'eye_r': ('e', 0, 0, 0)}; act(p, [(70, w), (72.6, {**w, 'Head': ('e', 0, 0, 0), 'face': {'brow_down': 1.4, 'squint': .3}, 'eye_l': ('e', -5, 0, 0), 'eye_r': ('e', -5, 0, 0)})], b0, b1, pulse=.5, wind=.3)
    ms = troop('ally', ['spear', 'sword'], {**GUARDP, 'Head': ('e', 10, 0, 0)}, GUARDP, 8000); swing(ms, lambda b, i: ease(b - 73)); scatter(ms, [(-1.5, 1.8, 0), (1.5, 1.9, 0), (-2.5, 2.8, 0), (2.5, 2.9, 0), (-.8, 3.2, 0), (.9, 3.3, 0)], 0, 10, 3); fires([(-.22, -1.75), (.22, -1.7), (0, -1.6)], (1.1, 1.5)); [obj('log', *tubes([[(-.45, -1.7 + .1 * q, .07), (.45, -1.75 - .1 * q, .10)]], [.06], 8), mat('wood', '4b2a16', .5)) for q in (-1, 1)]; l = light('POINT', (0, -1.55, .95), 150, 'ff8a34', .15); flash(l, 150, .5, b0, b1); A_((0, 4.4, 3.4), 0, 260, '5a78ff', 1.6, (0, .5, 1.4)); A_((-2.2, -1.4, 2.4), 0, 50, 'ffc090', .8, (0, .3, 1.3)); sparks(170, (-1.5, -2.4, .3), (1.5, .6, 3), b0, b1, up=.9, seed=4); cine(lambda b: path([(71, (0, -4.0, .75), (0, .3, 1.12), 42), (74, (0, -2.75, 1.15), (0, .2, 1.32), 46)], b), 4, .06)

if S == 'forts':
    sky([(-1, '06060e'), (-.02, 'ff6a28'), (.06, '9a2c34'), (.2, '3a2050'), (.5, '141c4a'), (1, '080c26')], 1.0); mountains(5, ('0a0c1a', '121428', '1e1c38', '342440', '58303c'), y0=60, base=-3); ground(stone('dirt', '5a4438', 3, .7, .9, .3), 200, .05, 150); st = stone('fst', '6a4a38', 5, .6, .85, .2); rng = np.random.default_rng(3); FT = [(-4.6, 9, 74), (4.8, 12, 75), (-5.0, 18, 76), (3.0, 23, 77)]
    for n, (x, y, q) in enumerate(FT):
        bl = []
        for dx in (-1.7, 1.7):
            for z in np.arange(.4, 5.2, .8):
                for u in np.linspace(0, 6.283, 7, endpoint=False): bl.append(box((x + dx + .62 * math.cos(u), y + .62 * math.sin(u), z), (.58, .58, .78), st, .03))
        for z in np.arange(.4, 3.6, .8):
            for dx in (-.9, -.3, .3, .9): bl.append(box((x + dx, y, z), (.58, .7, .78), st, .03))
        fl = flagp(None, x, y, 7.6, .9, 1.8, mat('ff0', '0e6a44', .6, emit=.2), 1, n, f0=F0, f1=F1); c = np.array([x, y - .2, 1.6])
        for o in fl: o.hide_render = False; o.keyframe_insert('hide_render', frame=int(fr(q))); o.hide_render = True; o.keyframe_insert('hide_render', frame=int(fr(q)) + 1)
        for o in bl:
            ce = np.mean([v.co for v in o.data.vertices], 0) if np.linalg.norm(o.location) < .01 else np.array(o.location)
            if np.linalg.norm(o.location) < .01: [setattr(v, 'co', v.co - Vector(ce)) for v in o.data.vertices]; o.location = ce
            d = ce - c + [0, -.8, .8]; d /= np.linalg.norm(d); v = d * rng.uniform(3, 9); w_ = rng.uniform(-6, 6, 3); t0 = q + .05 * np.linalg.norm(ce - c); o.keyframe_insert('location', frame=int(fr(t0))); o.keyframe_insert('rotation_euler', frame=int(fr(t0)))
            for f in range(int(fr(t0)) + 1, F1): t = (f - fr(t0)) / 30; z = ce + v * t + [0, 0, -4.9 * t * t]; z[2] = max(.3, z[2]); o.location = z; o.rotation_euler = w_ * min(t, 1.2); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        boom(tuple(c), q, 3.4, n, 1.5); boom((x + 1.2, y - .5, 3.4), q + .25, 2.2, n + 9, 1.2); burst(tuple(c), q, 140, n, 3.0, life=1.4); junk(tuple(c), q, 24, n, 1.8, 1.2)
    p_h = beast.horse('Kala', '1c1a20', cloth='6a0a16', plume='8a0c14'); p = warrior(sword=True); r = mount(p, p_h); V_ = 3.2; Yh = lambda b: -1 + V_ * (b - 74); 
    for f in range(F0, F1): b = Bt(f); p_h.pose(beast.gallop(b), loc=(0, Yh(b), beast.bounce(b)), yaw=180, frame=f, wind=1.4, t=b)
    act(p, [(73, {**RIDE, 'root': r, 'RightReach': (-.42, -.10, 2.0, -1, .2, -.1), 'RightHand': ('m', -.2, -.6, .7, .05, -.5, 1), 'Spine1': ('e', 10, 0, 0), 'face': {'open': 1, 'brow_down': 1.2}, 'cape': {'blow': .9, 'wide': .3}})], b0, b1, wind=1.3); rs = [rider(i, 'ally') for i in (0, 1)]; [stride(m, lambda b, i=i: b + .37 * i) for i, m in enumerate(rs)]; G = link(bpy.data.objects.new('G', None)); move(G, lambda b: (0, Yh(b), 0)); [setattr(place(rs[i % 2], (x, y, 0), 180), 'parent', G) for i, (x, y) in enumerate(((-1.9, -1.2), (2.0, -1.0), (-3.2, 1.2), (3.4, .8), (-2.4, 3.6), (2.6, 3.8), (-4.6, -1.4), (4.9, -1.6)))]; arrows(90, (-6, -14, 4), (6, -8, 6), (-7, 8, 0), (7, 24, 3), 73.2, 77, 1.6, 6, 6); [smoke(x, y, 16, 1.8, i) for i, (x, y) in enumerate(((-12, 30), (12, 34)))]; sparks(200, (-5, -6, 0), (5, 14, 7), b0, b1, up=.9, seed=4)
    rig(lambda b: (0, Yh(b), 0), [A_((2.6, -4.6, 4.4), 0, 560, 'ffe0c0', 1.6, (0, 0, 1.9)), A_((-3.4, 3.4, 4.6), 0, 900, 'ff8a40', 1.6, (0, 0, 2)), A_((-3.0, -4, 2), 0, 260, '7088ff', 2, (0, 0, 1.6))]); A_((0, 0, 14), 0, 2600, 'ffb880', 7, (0, 16, 1)); A_((8, 4, 8), 0, 1600, '6a80ff', 5, (0, 16, 2)); cine(lambda b: (lambda l, g, z: (l + [0, Yh(b), 0], g + [0, Yh(b), 0], z, 5 * math.sin(b * 2)))(*path([(74, (-1.2, -7.0, 2.0), (-1.4, 6, 2.7), 25), (75, (1.0, -7.0, 2.4), (1.4, 8, 2.8), 25), (76, (-1.0, -7.2, 2.2), (-1.2, 10, 2.8), 25), (78, (.4, -7.6, 3.0), (.6, 12, 2.6), 25)], b)), 7, .09, .035)

if S == 'peak':
    sky([(-1, '6a4a3a'), (-.04, 'ffe0a8'), (.05, 'ffc070'), (.16, 'ff9a6a'), (.34, 'c878a0'), (.65, '6a7ad0'), (1, '3a5ab8')], 1.0, (.10, 1, .09), 'fff0c0', 12); mountains(5, ('7a5a7a', '9a6e84', 'bc8a8a', 'dca894', 'f4caa4'), y0=60, base=-16); mountains(9, ('5a4060', '6a4c6a', '805c74', '94707c', 'a88084'), y0=38, base=-14); rk = stone('cliffp', '5e4034', 1.0, 1.0, .9, .3); rng = np.random.default_rng(3)
    def crag(u, t):
        z = -7.5 * t ** 1.25; r = .95 + 3.6 * t ** .8; q = .30 * abs(math.sin(2.5 * u + 1.3 * z)) + .22 * abs(math.sin(5.3 * u - 2.1 * z + 1)) + .13 * abs(math.sin(11 * u + 3.7 * z)) + .07 * math.sin(23 * u + 9 * z); r *= 1 + (q - .3) * (.35 + .5 * t); led = .16 * math.sin(4.2 * z + 2 * math.sin(3 * u)); return (math.cos(u) * (r + led), .35 + math.sin(u) * (r + led), z + .10 * math.sin(7 * u) * t)
    V, F = lathe(crag, 260, 130); V = np.array(V) + rng.normal(0, .018, (len(V), 3)); obj('pk', V, F, rk); V, F = lathe(lambda u, t: tuple(np.array(crag(u, 0)) * [t, 1, 1] + [0, .35 * (1 - t) - (1 - t) * (crag(u, 0)[1]), .05 * (1 - t) + .02 * math.sin(9 * u) * t]), 90, 10); obj('pt', V, F, rk)
    p = pratapR(); w = {**STAND, 'LeftUpLeg': (.2, -.35, -1), 'RightUpLeg': (-.2, .1, -1), 'LeftLeg': (.05, .15, -1), 'RightLeg': (-.05, .05, -1), 'root': (0, 0, .02, 0), 'RightReach': (-.46, -.14, 1.36, -1, .1, -.3), 'RightHand': ('m', -.1, -1, .1, 0, 0, 1), 'LeftArm': (.45, 0, -1), 'LeftForeArm': (.12, -.3, -1), 'fist': (.8, 1.1), 'face': TUFF, 'Head': ('e', 2, 10, 0), 'cape': {'blow': .8, 'side': .6, 'wide': .5}}; act(p, [(77, w), (81, {**w, 'Head': ('e', -2, -8, 0)})], b0, b1, pulse=.2, wind=1.3, slow=.6)
    ms = troop('ally', ['spear', 'sword', 'spear'], GUARDP, {**GUARDP, 'RightReach': (-.36, -.1, 1.95, -1, .1, -.1), 'RightHand': ('m', -.1, -.8, .4, .03, -.12, 1), 'Head': ('e', -14, 0, 0), 'face': {'open': 1, 'brow_down': .8}}, 6000); swing(ms, lambda b, i: .15 + .85 * ease((b - 80 - .3 * i))); g = 40; gy = lambda x, y: -5.2 + .04 * y; ground(stone('dirt', 'b07c54', 3, .7, .9, .3), 160, .05, 100).location[2] = -5.3; scatter(ms, field(-17, 17, 5, 34, -5.25, 1.25, 4, keep=lambda q: math.hypot(q[0], q[1]) > 4.6), 180, 25, 3)
    for i in range(18): flag(-14 + 1.7 * i, 8 + (i * 5) % 19, -.4 + (i % 3) * .5, .9, 1.9, mat('pf%d' % (i % 2), ('ff6a10', 'c8101c')[i % 2], .6, emit=.2), 1, i, f0=F0, f1=F1)
    petals(130, (-5, -4, -2), (5, 7, 6), b0, b1, size=.035, wind=(.6, 0)); sparks(100, (-4, -4, -1), (4, 5, 5), b0, b1, up=.3, seed=4, c='ffe0a0', s=8); A_((-2.4, -3.8, 3.0), 0, 300, 'fff0dc', 1.4, (0, 0, 1.4)); A_((2.8, 2.6, 3.4), 0, 800, 'ffb060', 1.6, (0, 0, 1.4)); A_((-2.8, 2.6, 3), 0, 500, 'ffd090', 1.4, (0, 0, 1.4)); A_((0, 10, 14), 0, 5200, 'ffd0a0', 9, (0, 16, -5)); cine(lambda b: (lambda u, R, z, tz: ((R * math.sin(u), -R * math.cos(u), z), (0, 0, tz), 31))(math.radians(path([(78, -34), (84, 30)], b)[0]), *path([(78, 7.4, 2.9, .75), (84, 5.0, 1.6, 1.1)], b)), 7, .02)

if S == 'dawn':
    sky([(-1, '6a3a20'), (-.04, 'ffd890'), (.06, 'ffb050'), (.18, 'ff7a4a'), (.38, 'c84a6a'), (.7, '5a3a90'), (1, '2a2a78')], 1.0, (0, 1, .085), 'ffeab0', 13); mountains(4, MT['gold'], y0=60, base=-4); ground(stone('dirt', '6e4a34', 3, .7, .9, .3), 120, .03); p = pratapR(eyes=None); w = {**STAND, 'RightReach': (-.46, -.14, 1.36, -1, .1, -.3), 'RightHand': ('m', -.1, -1, .1, 0, 0, 1), 'LeftArm': (.45, 0, -1), 'LeftForeArm': (.12, -.3, -1), 'fist': (.8, 1.1), 'face': {'brow_down': 1, 'blink': 1}, 'Head': ('e', 22, 0, 0), 'cape': {'blow': .8, 'wide': .7}, 'eye_l': ('e', 0, 0, 0), 'eye_r': ('e', 0, 0, 0)}; act(p, [(83, w), (87.5, {**w, 'Head': ('e', 4, 0, 0), 'face': {'brow_down': 1.2, 'squint': .3}, 'eye_l': ('e', -4, 0, 0), 'eye_r': ('e', -4, 0, 0)})], b0, b1, pulse=.15, wind=1.2, slow=.6)
    sparks(190, (-2.5, -3, 0), (2.5, 4, 4), b0, b1, up=.35, seed=4, c='ffd890', s=10); petals(70, (-3, -3, 0), (3, 4, 5), b0, b1, size=.022, wind=(.5, 0)); A_((1.6, -3.0, 2.6), 0, 120, 'fff0dc', 1.0, (0, 0, 1.6)); A_((-2.0, 1.8, 3.0), 0, 460, 'ff9a40', 1.0, (0, 0, 1.6)); A_((2.0, 1.8, 3.0), 0, 460, 'ffb050', 1.0, (0, 0, 1.6)); A_((-1.8, -2.2, 1.6), 0, 46, '8fa8ff', 1.2, (0, 0, 1.6)); cine(lambda b: path([(84, (0, -5.4, .9), (0, 0, 1.45), 36), (92, (0, -2.0, 1.60), (0, 0, 1.76), 44)], b), 4, 0, .006)

a = ARGS; linear(); f0, f1 = int(round(fr(b0))), int(round(fr(b1))) - 1
print('BUILT', SHOT, round(time.time() - T0, 1), flush=True); os.makedirs(OUT, exist_ok=True); t = time.time(); n = 0
only = [int(x[2:]) for x in a if x.startswith('f=')]
for f in only or range(f0, f1 + 1, NTH):
    p = '%s/f%04d.png' % (OUT, f)
    if os.path.exists(p) and '--keep' in a: continue
    fw = fr(warp.warp(SHOT, f / fr(1), b0)); i_ = math.floor(fw); scn.render.motion_blur_shutter = .45 * max(.15, min(1.6, warp.speed(SHOT, f / fr(1), b0))); scn.frame_set(i_, subframe=fw - i_); scn.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1
print('DONE', SHOT, n, 'frames', round((time.time() - t) / max(1, n), 2), 's each', flush=True)
