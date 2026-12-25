"""The gold mine film (KGF retelling), one shot at a time. blender -b -P kgf.py -- <shot> <outdir> [scale] [every nth frame] [samples]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import people, look
from people import mat, shivaji, guard, woman, tubes, lathe, balls
from sets import *
import modern, sets
from modern import *; from modern import _boss
from mathutils import Vector
sets.BEAT = 60 / 98.25        # the second song
SHOTS = {'look': (0, 1), 'lookb': (0, 1), 'face': (0, 1), 'faceg': (0, 1), 'faces': (0, 1), 'hero': (0, 1), 'herof': (0, 1), 'cast': (0, 1), 'mom': (0, 4), 'boy': (4, 8), 'street': (8, 13), 'dock': (13, 17), 'offer': (17, 21), 'garuda': (21, 25), 'dig': (25, 29), 'chain': (29, 33), 'mother': (33, 35), 'snap': (35, 37), 'fight': (37, 42), 'ritual': (42, 45), 'kill': (45, 49), 'king': (49, 53), 'gold': (53, 57), 'bar': (57, 59), 'gun': (59, 62), 'station': (62, 65), 'adheera': (65, 68), 'duel': (68, 74), 'navy': (74, 78), 'ship': (78, 84), 'sink': (84, 92)}
a = sys.argv[sys.argv.index('--') + 1:]; ARGS = a; S = a[0]; OUT = a[1]; SC = float(a[2]) if len(a) > 2 else 1; NTH = int(a[3]) if len(a) > 3 else 1; SMP = int(a[4]) if len(a) > 4 else 48
b0, b1 = SHOTS[S]; SHOT = S
T0 = time.time(); scn = look.setup(int(1080 * SC), int(1920 * SC), SMP)
red = stone('sandstone', '8a4a34'); marb = mat('marble', 'efe3cf', .3, bump=.1, bscale=20, var=.06); gold = mat('gold', 'f2b23c', .22, 1); dark = stone('sandstone2', '6d2718')
STAND = {'LeftUpLeg': (.10, -.02, -1), 'RightUpLeg': (-.10, -.02, -1), 'LeftLeg': (.05, .05, -1), 'RightLeg': (-.05, .05, -1)}

if S in ('look', 'lookb', 'face', 'faceg', 'faces'):
    sky([(-1, '1a0a06'), (0, 'c8641c'), (.2, '6a2414'), (.6, '1c0c1c'), (1, '0a0614')], .8, (.1, 1, .1), 'ffd890', 6); ground(stone('dirt', '6a4428', 3, .6, .9, .3), 60, .05); b = modern.boss(glasses=S == 'faceg'); sparks(90, (-2, -1.2, 0), (2, 3, 3), b0, b1, seed=4, c='ffc04a')
    light('AREA', (1.3, -2.8, 2.2), 120, 'ffe6cc', .9, to=(0, 0, 1.4)); light('AREA', (-1.6, 1.0, 2.1), 170, 'ff8a2a', .8, to=(0, 0, 1.4)); light('AREA', (1.6, 1.2, 2.1), 120, 'ffb050', .8, to=(0, 0, 1.4)); light('AREA', (-2, -1.8, 1.5), 30, '7d9cff', 1.2, to=(0, 0, 1.4))
    act(b, [(0, {**STAND, 'root': (0, 0, 0, {'lookb': 180, 'faces': 75}.get(S, 12)), 'LeftArm': (.35, 0, -1), 'LeftForeArm': (.15, -.3, -1), 'RightArm': (-.35, 0, -1), 'RightForeArm': (-.15, -.3, -1), 'fist': (.5, .5), 'robe': {'sway': .35, 'back': .35, 'flare': .2}, 'face': {'brow_down': .7}, 'Head': ('e', 4, -8, 0)})], b0, b1, pulse=0)
    camera([(0, (0, -4.4, 1.2), (0, 0, 1.0), 50)] if S.startswith('look') else [(0, (.1, -1.5, 1.62), (0, 0, 1.60), 62)], b0, b1, punch=0, fstop=5)


def cave(seed=3, gold_n=170, w=5.2, h=6.4, depth=26):
    """long rock tunnel with glowing gold veins"""
    rng = np.random.default_rng(seed); rk = stone('cave', '34303f', 1.6, 1.0, .9, .35); a = rng.uniform(0, 6, 8); nu, nv = 150, 90
    def pt(u, t, o=0): y = -7 + (depth + 7) * t; k = 1 + .10 * math.sin(3 * u + y * .5 + a[0]) + .08 * math.sin(7 * u - y * .9 + a[1]) + .05 * math.sin(13 * u + y * 2.1 + a[2]) + .03 * math.sin(23 * u - y * 3.3 + a[3]); return (math.cos(u) * (w * k - o), y, max(-.3, math.sin(u) * (h * k - o)))
    V = [pt(-.15 + (math.pi + .3) * i / (nu - 1), j / (nv - 1)) for j in range(nv) for i in range(nu)]; obj('cave', V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], rk)
    ps, rs = [], []
    for k in range(gold_n):
        u, t = rng.uniform(.02, math.pi - .02), rng.uniform(.18, .98); path = []; an = rng.uniform(0, 6.28); N = 34
        for q in range(N): an += rng.normal(0, .22); u += .012 * math.cos(an); t += .0022 * math.sin(an); path.append(pt(u, min(.999, max(0, t)), .015))
        ps.append(path); rs.append(rng.uniform(.010, .038) * np.sin(np.pi * np.linspace(.04, .96, N)) * (1 + .35 * np.sin(np.linspace(0, 25, N) + k)))
    V, F = tubes(ps, rs, 5); obj('veins', V, F, glow('vein', 'ffa81e', 3.2)); gm = mat('goldrock', 'ffb52e', .25, 1, emit=.25)
    for k in range(70): x = rng.uniform(1.6, w * .9) * rng.choice([-1, 1]); y = rng.uniform(-1, depth * .8); r = rng.uniform(.06, .24); V, F = balls([(0, 0, 0)], [r], 7); V = np.array(V) * (1 + rng.normal(0, .16, (len(V), 1))); o = obj('nug', V + [x, y, r * .5], F, gm if k % 3 else rk)
def workers(faces=5200):
    out = []; up = {'RightArm': (-.35, -.15, .95), 'RightForeArm': (-.02, -.12, 1), 'fist': (.3, .95), 'hip': (0, 0, .05), 'Head': ('e', -8, 0, 0), 'face': {'open': .9, 'brow_down': .8}}; dn = {'RightArm': (-.45, -.45, .25), 'RightForeArm': (.1, -.35, 1), 'fist': (.3, .95), 'face': {'brow_down': .8}}
    for i, (r, t) in enumerate((('9a8c78', 'c9b48c'), ('6a5a52', '8a2a20'), ('b0a080', '5a5048'), ('5a5a62', 'c46a12'))):
        g = guard('M%d' % i, r, t, 60 + i, lod=0, full=.25 * i, skin=['7a4a2e', '6a3e26', '8a5334', '744528'][i]); g.held('Right', 'spear') if i == 3 else None; out.append(bake(g, {**STAND, **dn}, {**STAND, **up}, faces))
    return out

if S in ('hero', 'herof'):
    sky([(-1, '100805'), (0, 'ff9a3a'), (1, '100805')], .35); ground(stone('dirt', '4a3c38', 3, .6, .9, .3), 60, .04); cave(); V, F = balls([(0, 40, 4)], [6.5], 40); obj('exit', V, F, glow('exit', 'ffd890', 5))
    ms = workers(); [cheer(m, b0, b1, 0, .7, 1) for m in ms]; scatter(ms, field(-4.2, 4.3, 1.5, 17, 0, .86, 2, keep=lambda q: abs(q[0]) > .55 or q[1] > 2.6), 0, 12, 3)
    for i, (x, y) in enumerate(((-2.1, .9), (2.2, 1.1), (-3.4, 4), (3.5, 5), (-3, 9), (3, 10))): torch(x, y, 1.9, b0, b1, 60, 1.6, i, 'ff9a48')
    b = modern.boss(glasses=True); sparks(190, (-3, -2, 0), (3, 7, 4), b0, b1, up=.8, seed=4, c='ffc04a')
    light('AREA', (1.4, -3.2, 2.4), 170, 'fff0e0', 1.0, to=(0, 0, 1.4)); light('AREA', (0, 2.4, 3.4), 330, 'ff9a3a', 1.2, to=(0, 0, 1.4)); light('AREA', (-2.4, -1.6, 1.6), 120, '5f7cff', 1.6, to=(0, 0, 1.3)); light('AREA', (0, 5, 5.5), 420, '7088ff', 5, to=(0, 8, 0)); light('AREA', (0, -3, 5.0), 260, '5a6cff', 4, to=(0, 9, 5))
    w = {**STAND, 'LeftUpLeg': (.10, -.38, -1), 'RightUpLeg': (-.10, .34, -1), 'LeftLeg': (.04, .0, -1), 'RightLeg': (-.04, .35, -1), 'LeftArm': (.38, .1, -1), 'LeftForeArm': (.15, -.4, -.9), 'RightArm': (-.38, -.1, -1), 'RightForeArm': (-.12, -.4, -.9), 'fist': (.8, .8), 'robe': {'sway': .3, 'back': .75, 'flare': .55}, 'face': {'brow_down': .9}, 'Head': ('e', 5, -4, 0)}
    act(b, [(0, w)], b0, b1, pulse=0); camera([(0, (.3, -4.5, .55), (0, 0, 1.28), 38)] if S == 'hero' else [(0, (.12, -1.75, 1.50), (0, 0, 1.58), 50)], b0, b1, punch=0, focus=(0, -.1, 1.6), fstop=3.2)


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

# ================= the film: local beats are the film's own beats =================
def A_(p, c, e, col, s, to): return light('AREA', p, e, col, s, to=to)
def trio(key=170, rim=300, cool=110, z=1.4, kc='fff0e0', rc='ff9a3a', cc='5f7cff'): A_((1.4, -3.2, 2.4), 0, key, kc, 1.0, (0, 0, z)); A_((0, 2.4, 3.4), 0, rim, rc, 1.2, (0, 0, z)); A_((-2.4, -1.6, 1.6), 0, cool, cc, 1.6, (0, 0, z))
def walkpose(base, b0, b1, amp=.40, step=1.0):
    ks = []; q = b0 - step
    i = 0
    while q <= b1 + step: sg = 1 if i % 2 else -1; ks.append((q, {**base, 'LeftUpLeg': (.07, -amp * sg, -1), 'RightUpLeg': (-.07, amp * sg, -1), 'LeftLeg': (.03, -.05 * sg + .18, -1), 'RightLeg': (-.03, .05 * sg + .18, -1), 'Spine1': ('e', 0, 7 * sg, 0)})); q += step; i += 1
    return ks
def goldbars(pts, s=1.0, yaw=None, seed=0):
    rng = np.random.default_rng(seed); g = mat('goldbar', 'ffb021', .22, 1, emit=.22); a, b, h = .105 * s, .046 * s, .036 * s; V = [(x * a * k, y * b * k2, z * h) for z, k, k2 in ((0, 1, 1), (1, .88, .72)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; o = obj('bar', V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], g, False, bevel=.006 * s); me = o.data; out = []
    for i, q in enumerate(pts):
        c = o if i == 0 else link(bpy.data.objects.new('bar', me))
        if i and o.modifiers: m = c.modifiers.new('b', 'BEVEL'); m.width = .006 * s; m.segments = 2
        c.location = q[:3]; c.rotation_euler = (0, 0, (q[3] if len(q) > 3 else 0) + rng.normal(0, .04)); out.append(c)
    return out
def stack(x, y, z, nx=4, ny=3, nz=4, s=1.0): return [(x + (i - (nx - 1) / 2) * .22 * s, y + (j - (ny - 1) / 2) * .10 * s, z + k * .037 * s) for k in range(nz) for i in range(max(1, nx - k // 2)) for j in range(max(1, ny - k // 3))]
def rain(b0, b1, lo, hi, n=700, speed=11, slant=.12, seed=0, c='9ab4e8'):
    rng = np.random.default_rng(seed); T = (fr(b1) - fr(b0) + 6) / 30; ps = []
    for i in range(int(n * (1 + speed * T / (hi[2] - lo[2])))): x, y, z = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1]), rng.uniform(lo[2], hi[2] + speed * T); ps.append([(x, y, z), (x + slant * .22, y, z + .22)])
    V, F = tubes(ps, [.0022] * len(ps), 3); o = obj('rain', V, F, glow('rain', c, .9)); o.visible_shadow = False
    for f in (fr(b0) - 3, fr(b1) + 3): t = (f - fr(b0) + 3) / 30; o.location = (-slant * speed * t, 0, -speed * t); o.keyframe_insert('location', frame=f)
def city(y=14, n=46, seed=0, c='141a38', x=16, h=(3, 11), win='ffb45a'):
    rng = np.random.default_rng(seed); m = mat('bld' + c, c, .8, var=.1); W = []
    for i in range(n):
        px, py, w, hh = rng.uniform(-x, x), y + rng.uniform(0, 14), rng.uniform(1.2, 2.8), rng.uniform(*h); box((px, py, hh / 2 - .5), (w, 1.4, hh + 1), m, .01)
        for z in np.arange(.6, hh - .3, .55):
            for q in np.arange(-w / 2 + .2, w / 2 - .1, .36):
                if rng.random() < .42: W.append((px + q, py - .72, z))
    V = [(x_ + a, y_, z + c_) for x_, y_, z in W for a, c_ in ((-.09, -.13), (.09, -.13), (.09, .13), (-.09, .13))]; obj('wins', V, [tuple(range(4 * i, 4 * i + 4)) for i in range(len(W))], glow('win' + win, win, 1.7), False)
def boom(c, b, s=1.0, seed=0, life=1.0, smoke=True):
    """fireball with sparks, light and smoke, exactly on beat b"""
    rng = np.random.default_rng(seed); f0 = int(math.ceil(fr(b))); V, F = balls([(0, 0, 0)], [1], 22); mes = []; V = np.array(V); V = V * (1 + .16 * np.sin(5 * V[:, :1] + 3 * V[:, 2:]) + .12 * np.sin(7 * V[:, 1:2]))
    for col, e in (('ff7a1a', 9), ('ffc04a', 14), ('fff0c0', 22), ('ff4a10', 6)): o = obj('fb', V, F, glow('fb' + col, col, e)); mes.append(o.data); bpy.data.objects.remove(o)
    o = obj('sm', V, F, mat('smoke', '2a2226', .95, bump=.5, bscale=6)); sm = o.data; bpy.data.objects.remove(o)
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

if S == 'cast':
    sky([(-1, '1a0a06'), (0, '8a5a4a'), (1, '20183a')], .9); ground(stone('dirt', '6a4428', 3, .6, .9, .3), 60, .02); trio(300, 400, 160)
    L_ = [boy(), rags(), rags('Rh', hood=True), garuda(), adheera(), thug('T', 0, lod=1), thug('C', 1, None, 1, 'a08a5a')]
    for i, p in enumerate(L_): act(p, [(0, {**STAND, **ARMS, 'root': ((i - 3) * .95, (i % 2) * .5, 0, 0)})], b0, b1, pulse=0)
    camera([(0, (0, -8.6, 1.5), (0, 0, 1.0), 48)], b0, b1, punch=0, fstop=None)

if S in ('mom', 'boy'):
    sky([(-1, '05070f'), (0, '182448'), (1, '060a1c')], .5); wl = stone('mud', '4a4a5c', 6, .7, .9, .25); box((0, 2.4, 1.6), (7, .2, 3.6), wl, .01) if 0 else [box(c, s_, wl, .01) for c, s_ in (((-2.35, 2.4, 1.6), (3.3, .2, 3.6)), ((2.35, 2.4, 1.6), (3.3, .2, 3.6)), ((0, 2.4, .5), (1.5, .2, 1.4)), ((0, 2.4, 3.0), (1.5, .2, .9)))]; ground(stone('dirt', '4a3a34', 3, .6, .9, .3), 20, .01)
    for x in (-.35, 0, .35): V, F = tubes([[(x, 2.35, 1.1), (x, 2.35, 2.6)]], [.022], 8, up=[0, 1, 0]); obj('gr', V, F, mat('iron', '1a1a20', .5))
    V, F = balls([(.5, 16, 7.2)], [1.5], 40); obj('moon', V, F, glow('moon', 'dfe8ff', 5)); A_((.2, 3.6, 3.4), 0, 260, '8fb0ff', .9, (0, -.2, .7)); rain(b0, b1, (-2, 3, 0), (2, 5, 4), 260)
    cot = stone('cot', '5a3a22', 20, .3); box((0, .1, .40), (2.1, .85, .10), cot, .03); [box((x, y, .2), (.08, .08, .42), cot, .02) for x in (-.98, .98) for y in (-.25, .45)]; box((0, .1, .49), (2.0, .8, .10), mat('bedw', '9a94a0', .8, bump=.3), .05); box((-.78, .1, .60), (.36, .6, .13), mat('pil', 'b8b0b8', .8, bump=.3), .06)
    m = lady('Mom', '7a3a48', 'a8707a', 5, 'a87250'); act(m, [(b0 - 1, {**STAND, 'LeftArm': (.25, -.25, -1), 'LeftForeArm': (.35, -.75, .15), 'LeftHand': (.2, -.6, .5), 'RightArm': (-.25, -.15, -1), 'RightForeArm': (.35, -.5, -.6), 'Head': ('e', 6, 34, 0), 'face': {'brow_up': .6, 'open': .15}}), (b0 + 2, {**STAND, 'LeftArm': (.25, -.25, -1), 'LeftForeArm': (.35, -.80, .22), 'LeftHand': (.2, -.6, .5), 'RightArm': (-.25, -.15, -1), 'RightForeArm': (.35, -.5, -.6), 'Head': ('e', 10, 38, 0), 'face': {'brow_up': .8, 'open': .3, 'smile': .3}})], b0, b1, pulse=.3, slow=.5); P0 = link(bpy.data.objects.new('lie', None)); m.arm.parent = P0; P0.rotation_euler = (math.radians(-90), 0, math.radians(90)); P0.location = (.80, .1, .66)
    k = boy(); box((.95, -.55, .30), (.34, .34, .60), cot, .02); V, F = lathe(lambda u, t: (.95 + math.cos(u) * (.03 + .05 * math.sin(math.pi * t)), -.55 + math.sin(u) * (.03 + .05 * math.sin(math.pi * t)), .60 + .08 * t), 20, 8); obj('lamp', V, F, mat('brass', 'd99a34', .28, 1)); flame((.95, -.55, .69), .55, b0, b1, 2); l = light('POINT', (.75, -.75, 1.0), 26, 'ff9a48', .1); flash(l, 26, .3, b0, b1)
    kp = {**STAND, 'root': (-.22, .92, 0, 8), 'RightReach': (-.30, -.62, 1.10, -1, .2, -.6), 'LeftReach': (.10, -.62, 1.10, 1, .2, -.6), 'RightHand': (.3, -1, -.2), 'LeftHand': (-.3, -1, -.2), 'fist': (.5, .5), 'Spine1': ('e', 10, 0, 0), 'Head': ('e', 16, 0, 0), 'face': {'brow_up': 1, 'open': .1}, 'eye_l': ('e', 10, 0, 0), 'eye_r': ('e', 10, 0, 0)}
    if S == 'mom': act(k, [(0, kp), (2, {**kp, 'Head': ('e', 20, -6, 0)})], b0, b1, pulse=.3, slow=.5); A_((-1.2, -2.2, 2.0), 0, 85, 'ffb890', .8, (-.2, .3, .8)); A_((-.9, -.4, 1.7), 0, 14, 'ffd0a8', .4, (-.6, .1, .75)); camera([(0, (.35, -3.3, 2.05), (-.12, .3, .74), 42), (4, (.0, -2.4, 1.85), (-.24, .3, .80), 44)], b0, b1, punch=0, focus=(-.2, .6, .95), fstop=2.8, smooth=True)
    else:
        up_ = {**kp, 'Head': ('e', -4, 4, 0), 'Spine1': ('e', 0, 0, 0), 'face': {'brow_down': .9}, 'eye_l': ('e', 0, 0, 0), 'eye_r': ('e', 0, 0, 0)}; act(k, [(3, {**kp, 'face': {'brow_up': 1, 'blink': 1}}), (6, up_), (7, {**up_, 'Head': ('e', 3, 0, 0), 'face': {'brow_down': 1, 'squint': .2}})], b0, b1, pulse=.3, slow=.5); A_((.7, -.6, 1.3), 0, 26, 'ffc090', .3, (-.22, .8, 1.0)); A_((-1.4, -.2, 1.4), 0, 24, '8fb0ff', .5, (-.22, .8, 1.0)); camera([(4, (.0, -1.15, 1.16), (-.21, .85, .98), 58), (8, (-.12, -.45, 1.08), (-.22, .85, 1.03), 62)], b0, b1, punch=0, focus=(-.22, .75, 1.04), fstop=2.4, smooth=True)

if S == 'street':
    sky([(-1, '05070f'), (0, '3a2a5a'), (.2, '1a2450'), (1, '060a1c')], .7); city(13, 60, 2); city(9, 14, 5, '1c1a38', 9, (4, 8), 'ff7ab0'); ground(mat('wet', '1a2034', .12, spec=.8, bump=.25, bscale=3), 60, .015); rain(b0, b1, (-4, -5, 0), (4, 9, 6), 1100)
    for i, (x, y, c) in enumerate(((-2.2, 1.5, 'ff3a7a'), (2.3, 2.5, '3ac8ff'), (-2.4, 5, 'ffb02e'), (2.5, 6.5, 'ff5a2a'))):
        box((x * 1.25, y, 1.7), (1.3, 1.8, 3.4), mat('shop', '2a2440', .7), .02); box((x * 1.25 - math.copysign(.67, x), y, 2.3), (.05, 1.3, .32), glow('neon' + c, c, 6), .02); l = light('POINT', (x * .7, y, 2.2), 70, c, .4); flash(l, 70, .6, b0, b1)
    k = boy(); bag = box((0, 0, 0), (.30, .17, .13), stone('crate', '7a5230', 20, .4), .01); g_ = goldbars([(.05, -.10, .10), (-.06, -.08, .11)], .55)
    ks = []
    for i, q in enumerate(np.arange(7, 14, .5)): sg = 1 if i % 2 else -1; ks.append((q, {**STAND, 'LeftUpLeg': (.08, -.75 * sg, -1), 'RightUpLeg': (-.08, .75 * sg, -1), 'LeftLeg': (.03, .5 if sg > 0 else 1.1, -1), 'RightLeg': (-.03, 1.1 if sg > 0 else .5, -1), 'LeftReach': (.10, -.38, 1.16, 1, .1, -.6), 'RightReach': (-.10, -.38, 1.10, -1, .1, -.6), 'LeftHand': (-.6, -.7, .2), 'RightHand': (.6, -.7, .2), 'fist': (.4, .4), 'Spine1': ('e', 8, 9 * sg, 0), 'Head': ('e', -2, -26 if 4 < i < 7 else 0, 0), 'face': {'open': .4, 'brow_down': .5}}))
    run = lambda b: (.12 * math.sin(b * .9), 3.4 - 1.05 * (b - 8), .05 * abs(math.sin(2 * math.pi * b)))
    act(k, ks, b0, b1, extra=lambda b, q: {**q, 'root': tuple(v / .62 for v in run(b)) + (0,)} if 0 else {**q, 'root': (*run(b), 0)})
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3):
        x, y, z = run(f / fr(1)); bag.location = (x, y - .30, z + .70); bag.keyframe_insert('location', frame=f)
        for o, d in zip(g_, ((.06, -.30, .775), (-.06, -.29, .775))): o.location = (x + d[0], y + d[1], z + d[2]); o.keyframe_insert('location', frame=f)
    A_((1.2, -3.4, 2.4), 0, 420, 'ffe0c8', 1.2, (0, 0, .9)); A_((.8, -1.0, 2.6), 0, 160, 'ffd0a0', 1.0, (0, 1.5, .8)); A_((-1.8, 4, 2.6), 0, 160, '6a8cff', 1.2, (0, 0, .8)); E = link(bpy.data.objects.new('E', None)); camera([(8, (.45, 1.25, .60), (.03, 3.3, .80), 36), (13, (-.35, -4.0, .62), (-.05, -1.9, .84), 36)], b0, b1, punch=.04, focus=None, fstop=4, smooth=True) if 0 else None
    c = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); scn.camera = c; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 36; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = 3.5
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3):
        b_ = f / fr(1); x, y, z = run(b_); u = (b_ - 8) / 5; p_ = Vector((x + .5 - .9 * u, y - 2.15 - .25 * u, .58)); g = Vector((x, y, .80)); c.location = p_; c.rotation_euler = (g - p_).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 36 * (1 + .04 * math.exp(-5.5 * (b_ % 1))); c.data.dof.focus_distance = (g - p_).length - .2; c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f); c.data.keyframe_insert('lens', frame=f)

if S == 'dock':
    sky([(-1, '16324a'), (-.05, 'ffb45a'), (.06, 'ff8a4a'), (.22, 'd9506a'), (.45, '6a3a8a'), (.8, '2a2a70'), (1, '1a1a4c')], .85, (.12, 1, .12), 'ffd890', 8); o = ocean(b0, b1, 46, .5, 1.1, y=20, speed=1.4, n=3); o.location[2] = -1.1; city(34, 40, 3, '3a2a4a', 24, (2, 9)); pl = mat('deck', '6a4a34', .6, bump=.5, bscale=20, var=.3)
    for i in range(26): box((0, -6 + i * .42, -.05), (9, .39, .1), pl, .01)
    [ (setattr(e_, 'scale', (1.5,) * 3)) for e_ in [ship('sh', 8, 'e8d8c0', '8a2a20', b0, b1)] if sail_on(e_, -7.5, 17, b0, b1, -.1, -1.3, 0, 30, .6) or True ]
    cr = stone('crate', '7a5230', 20, .4); rng = np.random.default_rng(2)
    for sx in (-1, 1):
        for i, y in enumerate((-.6, .7, 2.0, 3.2)):
            x = sx * (1.75 + .12 * i); box((x, y, .32), (.72, .62, .64), cr, .02); goldbars(stack(x, y, .65, 3, 4, 4 + i % 2), 1.0, seed=i)
            if i % 2: box((x + sx * .5, y + .3, .95), (.7, .6, .62), cr, .02)
    ms = [thug('T%d' % i, i, None) for i in range(3)]; tp = {**STAND, 'LeftArm': (.4, -.2, -.9), 'LeftForeArm': (-.8, -.6, .1), 'RightArm': (-.4, -.2, -.9), 'RightForeArm': (.8, -.6, .15), 'face': {'brow_down': 1}}; ms = [bake(p, tp, {**tp, 'Head': ('e', -8, 0, 0), 'hip': (0, 0, -.02)}, 7000) for p in ms]; [cheer(m, b0, b1, 0, 0, 1) for m in ms]; [scatter([ms[i % 3]], [(sx * 1.05, y, 0)], -sx * 16, 4, i) for i, (sx, y) in enumerate(((-1, .9), (1, 1.1), (-1, 2.3), (1, 2.5), (-1, 3.8), (1, 3.9)))]
    b = boss(glasses=True); act(b, walkpose({**COAT, 'Head': ('e', 5, 0, 0)}, b0, b1), b0, b1, wind=1.1, extra=lambda q, s_: {**s_, 'root': (0, 1.2 - .42 * (q - 13), .02 * abs(math.cos(math.pi * q)), 0)}); trio(210, 330, 90, kc='ffe6cc'); sparks(110, (-3, -2, 0), (3, 5, 3.6), b0, b1, up=.6, seed=4, c='ffc04a'); burst((0, .6, .1), 13, 130, 1, 1.6); camera([(13, (.25, -1.9, .50), (0, 1.1, 1.40), 32), (17, (-.2, -3.3, .75), (0, -.3, 1.36), 36)], b0, b1, punch=.07, focus=(0, .3, 1.5), fstop=4)

if S == 'offer':
    sky([(-1, '0a0608'), (0, '2a1410'), (1, '0a0608')], .4); wd = stone('panel', '5a2a18', 9, .35, .4, .3); [box((x, 2.3, 1.8), (.92, .1, 3.8), wd, .04) for x in np.arange(-3.3, 3.4, .96)]; tiles(mat('mf1', '3a1a14', .15), mat('mf2', '5a2a1c', .15), .6, 8, -4); [box((x, 2.22, 2.45), (.62, .05, .8), mat('frame', 'c8922e', .3, .8), .03) for x in (-.75, .75)]; [box((x, 2.18, 2.45), (.50, .03, .68), mat('pic%d' % (x > 0), ['2a4a4a', '6a2a24'][x > 0], .6, var=.4, bscale=4), .01) for x in (-.75, .75)]
    for x in (-1.9, 1.9): V, F = lathe(lambda u, t: (x + math.cos(u) * (.10 + .12 * t), 2.0 + math.sin(u) * (.10 + .12 * t), 2.3 - .25 * t), 24, 6); obj('shade', V, F, glow('shade', 'ffb45a', 3)); light('POINT', (x, 1.7, 2.0), 50, 'ffa04a', .15)
    box((0, .35, .76), (2.2, .9, .07), stone('desk', '6a3018', 9, .3, .25, .3), .02); box((0, .35, .38), (2.0, .7, .72), wd, .02); goldbars(stack(.12, .25, .80, 5, 5, 4)); l = light('POINT', (.12, .0, 1.25), 26, 'ffb82e', .2); flash(l, 26, .8, b0, b1); cs = mat('case', '14100e', .35, bump=.3, bscale=40); box((.12, .62, .90), (1.25, .05, .22), cs, .02)
    g = _boss('And', '4a4a58', 'e8e4e0', 1, beard=False); g.moustache('c8c0b8', curl=0, n=36, thick=.003); n_ = {**STAND, **ARMS, 'root': (.12, 1.15, 0, -4), 'face': {'smirk': 1, 'brow_down': .4}, 'Head': ('e', 4, 0, 0)}; opn = {**n_, 'LeftArm': (.75, -.45, -.35), 'LeftForeArm': (.55, -.8, .3), 'RightArm': (-.75, -.45, -.35), 'RightForeArm': (-.55, -.8, .3), 'fist': (.1, .1), 'face': {'smile': 1, 'open': .3}}; lean = {**n_, 'LeftReach': (.42, -.42, .92, 1, .2, .2), 'RightReach': (-.42, -.42, .92, -1, .2, .2), 'LeftHand': (0, -.8, -.4), 'RightHand': (0, -.8, -.4), 'Spine1': ('e', 14, 0, 0), 'Head': ('e', -8, 0, 0), 'fist': (.2, .2), 'face': {'brow_down': .9, 'open': .3}}
    act(g, [(16, n_), (17, lean), (19, opn), (20, {**opn, 'Head': ('e', 0, 8, 0)})], b0, b1); b = boss(glasses=False); act(b, [(16, {**STAND, **ARMS, 'root': (-.46, -.55, 0, 158), 'Head': ('e', 0, 0, 0)}), (20, {**STAND, **ARMS, 'root': (-.46, -.55, 0, 158), 'Head': ('e', 0, -40, 0), 'face': {'smirk': 1, 'brow_down': .6}})], b0, b1); A_((1.6, -2.4, 2.4), 0, 190, 'ffd8b0', .8, (.1, 1, 1.4)); A_((-2.2, -1.0, 2.0), 0, 50, '6f8cff', 1.0, (-.6, -.6, 1.4)); sparks(30, (-1.5, -1, .8), (1.5, 1.6, 2.4), b0, b1, up=.15, seed=2, c='ffd27a', s=6)
    camera([(17, (.75, -3.3, 1.75), (-.06, .5, 1.34), 40), (21, (.55, -2.6, 1.7), (-.06, .6, 1.40), 41)], b0, b1, punch=.05, focus=(.12, 1.0, 1.5), fstop=3)

if S == 'garuda':
    sky([(-1, '100805'), (0, 'ff7a2a'), (1, '100805')], .3); ground(stone('dirt', '4a3c38', 3, .6, .9, .3), 60, .04); cave(); V, F = balls([(0, 40, 4)], [6.5], 40); obj('exit', V, F, glow('exit', 'ff8a3a', 4)); [box((0, 1.6 - .3 * i, .12 + .0 * i + .24 * (2 - i) * .5), (4.6 - .0 * i, 3.4 - .6 * i, .24 * (1 + (2 - i) * .0) + .0), stone('step', '3a3440', 4, .8), .05) for i in range(1)]
    ms = [thug('T%d' % i, i, 'spear') for i in range(3)]; tp = {**STAND, 'RightArm': (-.5, -.3, -.8), 'RightForeArm': (-.1, -1, .4), 'RightHand': ('m', 0, -1, .1, 0, 0, 1), 'LeftArm': (.4, 0, -1), 'LeftForeArm': (.1, -.4, -.9), 'fist': (.6, .95), 'face': {'brow_down': 1}}; ms = [bake(p, tp, {**tp, 'Head': ('e', -10, 0, 0), 'RightReach': (-.42, -.42, 1.32, -1, 0, -.4)}, 6500) for p in ms]; [cheer(m, b0, b1, 0, 0, 1) for m in ms]; scatter(ms, [(sx * x, y, .0) for sx in (-1, 1) for x, y in ((1.25, .3), (1.9, 1.2), (1.4, 2.3), (2.2, 3.2), (1.5, 4.3), (2.4, 5.4))], 0, 5, 2)
    for i, (x, y) in enumerate(((-1.0, 1.6), (1.0, 1.7), (-3.0, 4), (3.1, 5))): torch(x, y, 2.0, b0, b1, 80, 1.8, i, 'ff7a35')
    g = garuda(); w = {**STAND, **ARMS, **SWORDARM, 'fist': (.6, 1.12), 'cape': {'blow': .45, 'wide': .4}, 'face': {'brow_down': 1}, 'Head': ('e', 8, 0, 0), 'root': (0, .1, .2, 0)}; act(g, [(20, {**w, 'Head': ('e', 24, 0, 0), 'face': {'brow_down': 1, 'blink': 1}}), (21.05, {**w, 'Head': ('e', 24, 0, 0), 'face': {'brow_down': 1, 'blink': 1}}), (22, w), (23, {**w, 'RightArm': (-.6, -.5, .3), 'RightForeArm': (-.2, -.6, .9), 'RightHand': ('m', -.3, -.9, .2, .1, .1, 1), 'face': {'brow_down': 1, 'open': .6}})], b0, b1, wind=.8); trio(200, 420, 150, 1.6, rc='ff5a2a'); sparks(170, (-3, -2, 0), (3, 7, 4), b0, b1, up=.9, seed=4); camera([(21, (.4, -2.4, .7), (0, 0, 1.75), 36), (25, (-.3, -3.6, .7), (0, 0, 1.62), 36)], b0, b1, punch=.06, focus=(0, -.1, 1.8), fstop=3.4)

if S == 'dig':
    sky([(-1, '100805'), (0, 'ff7a2a'), (1, '100805')], .3); ground(stone('dirt', '4a3c38', 3, .6, .9, .3), 60, .05); cave(5, 260); ms = []
    for i, (r, t) in enumerate((('9a8c78', 'c9b48c'), ('7a6458', '8a2a20'), ('b0a080', '5a5048'), ('6a6a72', 'c46a12'))):
        g = guard('M%d' % i, r, t, 60 + i, lod=0, full=.25 * i, skin=['7a4a2e', '6a3e26', '8a5334', '744528'][i]); hold(g, 'Right', 'pick'); lg = {'LeftUpLeg': (.12, -.45, -1), 'RightUpLeg': (-.14, .30, -1), 'LeftLeg': (.03, .25, -1), 'RightLeg': (-.03, .25, -1)}
        ms.append(bake(g, {**lg, 'RightReach': (-.16, .05, 1.92, -1, 0, 0), 'LeftReach': (.05, .0, 1.80, 1, 0, 0), 'RightHand': ('m', .2, -.3, 1, 0, .55, .8), 'LeftHand': (-.3, -.2, 1), 'fist': (.95, 1.1), 'Spine1': ('e', -10, 0, 0), 'face': {'open': .3}}, {**lg, 'RightReach': (-.10, -.55, .98, -1, 0, -.3), 'LeftReach': (.08, -.48, 1.05, 1, 0, -.3), 'RightHand': ('m', .2, -.8, -.4, 0, -.85, -.35), 'LeftHand': (-.3, -.8, -.4), 'fist': (.95, 1.1), 'Spine1': ('e', 24, 0, 0), 'Head': ('e', 10, 0, 0), 'face': {'open': .7, 'brow_up': .5}}, 7000))
    for i, m in enumerate(ms):
        kb = m.shape_keys.key_blocks['k']; off = 0 if i % 2 == 0 else .5
        for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): x = (f / fr(1) + off) % 1; kb.value = max(0, 1 - x / .55) ** 1.5 if x < .72 else ((x - .72) / .28) ** 2.4; kb.keyframe_insert('value', frame=f)
    pt_ = [(-1.05, .2, 65), (1.15, .5, -62), (-1.5, 1.7, 70), (1.6, 2.0, -70), (-1.2, 3.3, 60), (1.3, 3.7, -64), (-2.4, 4.6, 75), (2.4, 5.0, -75), (-1.4, 6.0, 65), (1.4, 6.6, -65), (-2.8, 7.6, 70), (2.8, 8.2, -70)]; rk = stone('rockd', '3f3a4a', 2.5, 1.0, .9, .35); gm = mat('goldrock', 'ffb52e', .25, 1, emit=.25); rng = np.random.default_rng(1)
    for i, (x, y, a) in enumerate(pt_):
        scatter([ms[i % 4]], [(x, y, 0)], a, 0, i); d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a))]) * 1.25; hx, hy = x + d[0] * .92, y + d[1] * .92
        for q in range(5): V, F = balls([(0, 0, 0)], [rng.uniform(.16, .36)], 8); V = np.array(V) * (1 + rng.normal(0, .10, (len(V), 1))); obj('rk', V + [hx + rng.normal(0, .2) , hy + rng.normal(0, .15) , .18], F, gm if q == 0 else rk)
        if i < 8: [burst((hx, hy, .50), b_ + (0 if i % 2 == 0 else .5), 22, i * 7 + b_, .75) for b_ in range(25, 29)]
    for i, (x, y) in enumerate(((-3.4, 1), (3.4, 1.6), (-3.6, 6), (3.6, 7))): torch(x, y, 2.4, b0, b1, 90, 1.7, i, 'ff8a40')
    A_((0, -2.5, 3.2), 0, 190, 'ffe0c0', 1.6, (0, 2, .8)); A_((0, 7, 5), 0, 500, '7088ff', 4, (0, 3, 0)); A_((-3, -1, 2), 0, 70, '5f7cff', 1.4, (0, 1, .8)); camera([(25, (.0, -3.4, 1.0), (0, 2, 1.05), 28), (29, (0, -1.7, 1.7), (0, 4, 1.0), 28)], b0, b1, punch=.06, fstop=6, focus=(0, 1, 1))

if S == 'chain':
    sky([(-1, '1a0a10'), (0, 'c8502c'), (.15, '7a2a3a'), (.5, '2a1a4a'), (1, '0a0a24')], .8, (.0, 1, .08), 'ffb870', 6); mountains(4, ('1a1428', '2a1c34', '4a2a3c', '7a3a3c', 'a8503a'), y0=30, base=-2); ground(stone('dirt', '5a4038', 3, .6, .9, .3), 60, .03); wd = stone('gate', '3a2418', 9, .5)
    for sx in (-1, 1): box((sx * 2.6, 7, 2.4), (.6, .6, 4.8), wd, .04); torch(sx * 2.0, 6.4, 2.6, b0, b1, 110, 2.0, sx + 1, 'ff8a40'); [box((sx * (3.4 + k * .7), 7.1, 1.4), (.62, .3, 3.0 + .3 * (k % 2)), wd, .03) for k in range(9)]
    box((0, 7, 4.5), (6.2, .5, .6), wd, .04); r = rags(); cl = mat('iron2', '5a5a66', .4, .9)
    ms = []
    for i, (c, t) in enumerate((('9a8c78', 'c9b48c'), ('7a6458', '8a2a20'), ('b0a080', '5a5048'))): g = guard('M%d' % i, c, t, 60 + i, lod=0, full=.25 * i, skin=['7a4a2e', '6a3e26', '8a5334'][i]); h = {'LeftReach': (.09, -.34, 1.0, 1, .2, -.4), 'RightReach': (-.09, -.34, 1.0, -1, .2, -.4), 'fist': (.8, .8), 'Head': ('e', 22, 0, 0), 'face': {'brow_up': .7}}; ms.append(bake(g, {**STAND, **h, 'LeftUpLeg': (.05, -.28, -1), 'RightUpLeg': (-.05, .22, -1)}, {**STAND, **h, 'LeftUpLeg': (.05, .22, -1), 'RightUpLeg': (-.05, -.28, -1), 'hip': (0, 0, .02)}, 6000))
    for m in ms:
        kb = m.shape_keys.key_blocks['k']
        for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): kb.value = .5 - .5 * math.cos(math.pi * f / fr(1)); kb.keyframe_insert('value', frame=f)
    E = link(bpy.data.objects.new('E', None))
    for o in scatter(ms, [(x, y, 0) for y in np.arange(1.0, 7.2, .95) for x in (-1.0, 0, 1.0) if not (x == 0 and y < 1.5)] + [(-1.05, .1, 0), (1.05, .15, 0)], 0, 5, 1): o.parent = E
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3, 2): E.location = (0, -.30 * (f / fr(1) - 29), 0); E.keyframe_insert('location', frame=f)
    th = [bake(thug('T%d' % i, i, 'spear'), {**STAND, 'RightArm': (-.5, -.3, -.8), 'RightForeArm': (-.1, -1, .4), 'RightHand': ('m', 0, -1, .1, 0, 0, 1), 'fist': (.6, .95)}, {**STAND, 'RightArm': (-.5, -.3, -.8), 'RightForeArm': (-.1, -1, .4), 'RightHand': ('m', 0, -1, .1, 0, 0, 1), 'fist': (.6, .95), 'Head': ('e', -8, 20, 0)}, 6000) for i in range(2)]; [cheer(m, b0, b1, 0, 0, 1) for m in th]; scatter(th, [(sx * 1.9, y, 0) for sx in (-1, 1) for y in (.4, 2.6, 4.8)], 0, 10)
    h = {**STAND, 'LeftReach': (.10, -.36, 1.02, 1, .2, -.4), 'RightReach': (-.10, -.36, 1.02, -1, .2, -.4), 'LeftHand': (-.2, -1, 0), 'RightHand': (.2, -1, 0), 'fist': (.85, .85), 'Head': ('e', 28, 0, 0), 'face': {'brow_down': .3}}; ks = walkpose(h, b0, b1, .28)
    for q, s_ in ks:
        if q >= 31: s_.update({'Head': ('e', 4, -6, 0), 'face': {'smirk': 1, 'brow_down': .9}, 'eye_l': ('e', -5, 0, 0), 'eye_r': ('e', -5, 0, 0)})
    act(r, ks, b0, b1, extra=lambda b, q: {**q, 'root': (0, .3 - .30 * (b - 29), .012 * abs(math.cos(math.pi * b)), 0)}); C_ = link(bpy.data.objects.new('C', None)); P_ = [(.115 * math.cos(a), -.36, .99 - .10 * math.sin(a)) for a in np.linspace(.2, math.pi - .2, 11)] + [(0, -.38 - .02 * k, .86 - .05 * k) for k in range(9)]; V, F = balls(P_, [.020] * len(P_), 8); o = obj('links', V, F, cl); o.parent = C_
    for sx in (-1, 1): V, F = tubes([[(sx * .10 + .045 * math.cos(a), -.31 + .0 * a, 1.0 + .045 * math.sin(a)) for a in np.linspace(0, 6.283, 20)]], [.014], 8); o = obj('cuff', V, F, cl); o.parent = C_
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): b_ = f / fr(1); C_.location = (0, .3 - .30 * (b_ - 29), .012 * abs(math.cos(math.pi * b_))); C_.keyframe_insert('location', frame=f)
    trio(150, 260, 110); sparks(60, (-2, -2, 0), (2, 4, 3), b0, b1, up=.4, seed=2); camera([(29, (.4, -3.2, 1.0), (0, .3, 1.22), 38), (31, (.2, -2.7, 1.2), (0, -.2, 1.35), 42), (33, (0, -2.35, 1.42), (0, -.8, 1.52), 50)], b0, b1, punch=.05, focus=(0, -.6, 1.5), fstop=3)

if S in ('mother', 'snap'):
    sky([(-1, '100408'), (0, '8a1a0c'), (.3, '3a0c18'), (1, '0a0410')], .7); ground(stone('dirt', '4a2c28', 3, .6, .9, .3), 60, .04); rng = np.random.default_rng(3); [flame((rng.uniform(1.4, 6) * rng.choice([-1, 1]), rng.uniform(3, 9), 0), rng.uniform(1.8, 3.6), b0, b1, k) for k in range(24)]
    sparks(130, (-3, -1.5, 0), (3, 5, 3.4), b0, b1, up=1.0, seed=8)
    if S == 'mother':
        w = lady('W', '8a5a68', 'c09a5a', 8, '9a6240'); k = boy('Kid', '8a7a5a'); kn = {'LeftUpLeg': (.12, -.9, -.35), 'RightUpLeg': (-.12, -.9, -.35), 'LeftLeg': (.02, .75, -.45), 'RightLeg': (-.02, .75, -.45), 'root': (-.10, 0, -.42, 20), 'LeftArm': (.35, -.75, -.4), 'LeftForeArm': (-.55, -.65, -.05), 'RightArm': (-.25, -.8, -.4), 'RightForeArm': (.6, -.6, .0), 'Spine1': ('e', 14, 8, 0), 'Head': ('e', -12, 24, 0), 'face': {'brow_up': 1, 'open': .5, 'wide': .7}}; act(w, [(32, kn), (34, {**kn, 'Head': ('e', 26, 10, 0), 'Spine1': ('e', 24, 8, 0), 'face': {'brow_up': 1, 'blink': 1}})], b0, b1)
        act(k, [(32, {**STAND, 'root': (.17, -.24, 0, 62), 'LeftReach': (.16, -.30, 1.1, 1, 0, 0), 'RightReach': (-.10, -.36, 1.15, -1, 0, 0), 'Head': ('e', 4, -40, 0), 'face': {'brow_up': 1, 'wide': .8, 'open': .4}})], b0, b1, pulse=.5)
        g = thug('T', 0, 'club', 1); hv = {**STAND, 'root': (.56, -1.25, 0, 165), **ARMS, 'RightReach': (-.35, .0, 1.75, -1, .2, 0), 'RightHand': ('m', -.2, -.3, 1, -.2, .5, .8), 'fist': (.6, 1.1)}; act(g, [(32, {**STAND, 'root': (.56, -1.25, 0, 165), **ARMS, 'RightHand': ('m', -.1, -.4, -1, -.1, -1, -.2), 'fist': (.6, 1.1)}), (34, hv)], b0, b1); A_((-1.6, -2.0, 1.8), 0, 170, 'ffc8a0', .8, (0, 0, .7)); A_((0, 2.4, 2.6), 0, 260, 'ff4a1a', 1.4, (0, 0, .8)); A_((1.8, 0, 2.2), 0, 40, '7088ff', 1, (0, 0, .8)); camera([(33, (-.35, -3.6, 1.0), (.18, 0, .92), 40), (35, (-.25, -3.0, .95), (.16, 0, .86), 42)], b0, b1, punch=.05, focus=(0, -.2, .9), fstop=3)
    else:
        r = rags(); q0 = {**STAND, **ARMS, 'Head': ('e', 26, 0, 0), 'face': {'brow_up': .4, 'blink': 1}}; act(r, [(34, q0), (36, {**q0, 'Head': ('e', 9, 0, 0), 'face': {'brow_down': 1.2, 'squint': .3}, 'eye_l': ('e', -8, 0, 0), 'eye_r': ('e', -8, 0, 0)})], b0, b1); A_((-1.2, -1.6, 1.9), 0, 45, 'ff7a3a', .5, (0, 0, 1.6)); A_((1.4, -1.0, 1.8), 0, 30, 'ff4a1a', .5, (0, 0, 1.6)); A_((0, 1.6, 2.6), 0, 220, 'ff6a2a', .8, (0, 0, 1.6)); A_((0, -1.6, 1.5), 0, 9, 'fff0e0', .4, (0, 0, 1.6)); camera([(35, (0, -1.75, 1.55), (0, 0, 1.60), 60), (36, (0, -1.35, 1.57), (0, 0, 1.62), 62), (37, (0, -1.05, 1.60), (0, 0, 1.64), 62)], b0, b1, punch=.08, focus=(0, -.13, 1.63), fstop=4)

if S == 'fight':
    sky([(-1, '05070f'), (0, '5a2a3a'), (.2, '1a2450'), (1, '060a1c')], .7); ground(stone('dirt', '5a4440', 3, .6, .9, .3), 44, .02); wl = stone('wl', '4a4250', 5, .9, .85, .25)
    for u in np.linspace(0, 2 * np.pi, 34, endpoint=False): o = box((0, 0, 0), (1.7, .9, rng_ if (rng_ := 2.4 + 1.2 * abs(math.sin(5 * u))) else 3), wl, .08); o.location = (8.4 * math.sin(u), 8.4 * math.cos(u), 1.2); o.rotation_euler = (0, 0, -u)
    for i, u in enumerate(np.linspace(0, 2 * np.pi, 9, endpoint=False)):
        x, y = 6.4 * math.sin(u + .2), 6.4 * math.cos(u + .2); V, F = lathe(lambda a, t: (x + math.cos(a) * (.10 + .30 * t ** .6), y + math.sin(a) * (.10 + .30 * t ** .6), .15 + .45 * t), 24, 8); obj('bowl', V, F, mat('brass', 'd99a34', .28, 1), solid=.02); flame((x, y, .50), 2.7, b0, b1, i)
        if i % 2 == 0: l = light('POINT', (x, y, 1.3), 170, 'ff8030', .3); flash(l, 170, .9, b0, b1)
    r = rags(tool='sword', shirtc='c8bca8'); foes = [thug('T%d' % i, i, ['club', 'sword', 'spear'][i]) for i in range(3)]; at = {**STAND, 'LeftUpLeg': (.16, -.5, -1), 'RightUpLeg': (-.2, .4, -1), 'RightReach': (-.36, .0, 1.80, -1, .2, .1), 'RightHand': ('m', -.1, -.4, 1, -.1, .3, .9), 'LeftArm': (.6, -.4, -.3), 'LeftForeArm': (.2, -.9, .4), 'fist': (.8, 1.1), 'face': {'open': .8, 'brow_down': 1}}; ht = {'LeftUpLeg': (.25, -.7, -.7), 'RightUpLeg': (-.2, -.4, -1), 'LeftLeg': (.05, .2, -1), 'RightLeg': (-.05, .5, -1), 'LeftArm': (.7, -.5, .5), 'LeftForeArm': (.5, -.8, .5), 'RightArm': (-.8, -.4, .5), 'RightForeArm': (-.5, -.7, .6), 'RightHand': ('m', -.4, -.6, .6, -.5, .2, .8), 'Spine1': ('e', -20, 0, 0), 'Head': ('e', -20, 0, 0), 'fist': (.2, .9), 'face': {'open': 1, 'wide': 1}}; ms = [bake(p, at, ht, 9000) for p in foes]
    TH = [20 + -45 * i for i in range(10)]; HITS = [37 + .5 * i for i in range(10)]
    for i, (a, h) in enumerate(zip(TH, HITS)):
        o = own(ms[i % 3]); d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a))]); kb = o.data.shape_keys.key_blocks['k']; o.rotation_euler = (0, 0, math.radians(a + 180)); st = 2.8
        for f in range(int(fr(b0)) - 2, int(fr(h))): t = max(0, (fr(h) - f) / fr(1)); o.location = (*(d * (1.42 + .8 * min(1.1, t))), 0); o.keyframe_insert('location', frame=f)
        cam_ = lambda b: 126 + whip(b, -75, .22) - -2775; blk = [f for f in range(int(fr(b0)) - 2, int(fr(h - .3))) if abs((cam_(f / fr(1)) - a + 180) % 360 - 180) < 30]
        if blk: o.hide_render = True; o.keyframe_insert('hide_render', frame=int(fr(b0)) - 3); o.hide_render = False; o.keyframe_insert('hide_render', frame=blk[-1] + 1)      # runs in once the view is clear
        o.location = (*(d * 1.42), 0); spin(o, h, d, 1.5, 1.35)
        for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): kb.value = min(1, max(0, (f - fr(h)) / 3)); kb.keyframe_insert('value', frame=f)
        burst((d[0] * .95, d[1] * .95, 1.35 + .25 * (i % 3)), h, 60 if i % 2 else 100, i, 1.0 if i % 2 else 1.4)
    scatter(ms[:2], [(6.0 * math.sin(u), 6.0 * math.cos(u), 0) for u in ()], 0, 0); ks = []; yaw = lambda i: TH[i]
    for i, h in enumerate(HITS): z_ = 1.35 + .25 * (i % 3); ks.append((h - .22, {**STAND, 'LeftUpLeg': (.2, -.45, -1), 'RightUpLeg': (-.22, .40, -1), 'LeftLeg': (.05, .25, -1), 'RightLeg': (-.08, .30, -1), 'hip': (0, 0, -.10), **ARMS, 'RightReach': (-.42, .12, 1.80 if i % 2 else 1.2, -1, .2, .1), 'RightHand': ('m', -.1, -.2, 1, -.1, .75, .65), 'Spine2': ('e', -6, -26, 0), 'fist': (.8, 1.12), 'face': {'brow_down': 1, 'open': .5}, 'root': (0, 0, 0, yaw(i) - 40)})); ks.append((h, {**STAND, 'LeftUpLeg': (.2, -.55, -1), 'RightUpLeg': (-.22, .45, -1), 'LeftLeg': (.05, .25, -1), 'RightLeg': (-.08, .30, -1), 'hip': (0, 0, -.12), **ARMS, 'RightReach': (-.10, -.50, z_, -.8, .1, -.4), 'RightHand': ('m', .2, -1, 0, .55, -.8, .1), 'Spine2': ('e', 8, 24, 0), 'fist': (.8, 1.12), 'face': {'brow_down': 1, 'open': .8}, 'root': (0, 0, 0, yaw(i))}))
    act(r, ks, b0, b1, wind=1); sparks(150, (-4, -4, 0), (4, 4, 3.5), b0, b1, up=1.1, seed=8); A_((0, 0, 5.2), 0, 560, 'ffd8b0', 2.2, (0, 0, 0)); A_((-4, -4, 3), 0, 320, '7d9cff', 2, (0, 0, 1.3)); A_((4, 4, 3), 0, 110, 'ff9a50', 2, (0, 0, 1.3)); orbit(b0, b1, (0, 0, 1.22), lambda b: 126 + whip(b, -75, .22) - -2775, lambda b: 4.3 - .4 * math.exp(-4 * (b % 1)), lambda b: 2.3 + .4 * math.sin(b * .8), lambda b: 36, fstop=5.6, punch=.07, roll=lambda b: 6 * math.sin(math.pi * b))

if S in ('ritual', 'kill'):
    sky([(-1, '100408'), (0, '9a2a10'), (.25, '3a0c20'), (.7, '0c0a28'), (1, '050514')], .8); ground(stone('dirt', '4a302c', 3, .6, .9, .3), 60, .04); mountains(6, ('140a18', '24101e', '3c1622', '5c2024', '8a3022'), y0=30, base=-2); st = stone('step', '4a3a44', 4, .8); [box((0, 2.6, .10 + .2 * i), (6 - i * .8, 3.4 - i * .6, .2), st, .03) for i in range(3)]
    for sx in (-1, 1):
        for y in (.9, 3.2): x = sx * 2.0; V, F = lathe(lambda a, t: (x + math.cos(a) * (.12 + .36 * t ** .6), y + math.sin(a) * (.12 + .36 * t ** .6), .5 + .5 * t), 24, 8); obj('bowl', V, F, mat('brass', 'd99a34', .28, 1), solid=.02); box((x, y, .3), (.4, .4, .6), st, .03); flame((x, y, .92), 3.4, b0, b1, int(y)); l = light('POINT', (x, y - .3, 1.8), 200, 'ff6a28', .4); flash(l, 200, .9, b0, b1)
        flag(sx * 3.0, 3.6, 4.6, .9, 1.8, mat('redf', 'b00f18', .6, emit=.25), 1, sx, f0=int(fr(b0)) - 2, f1=int(fr(b1)) + 3)
    ms = workers(5200); [cheer(m, b0, b1, 0, 0 if S == 'ritual' else .5, .5 if S == 'ritual' else 1) for m in ms]
    if S == 'ritual':
        g = garuda(); w = {**STAND, **ARMS, **SWORDARM, 'fist': (.6, 1.12), 'cape': {'blow': .5, 'wide': .5}, 'face': {'brow_down': 1}, 'root': (.42, 1.9, .6, 0)}; act(g, [(41, w), (43, {**w, 'RightReach': (-.40, -.05, 2.0, -1, .2, .1), 'RightHand': ('m', -.3, -.9, .2, .1, .1, 1), 'face': {'brow_down': 1, 'open': 1}, 'Head': ('e', -4, 0, 0)}), (44, {**w, 'RightReach': (-.40, -.05, 2.0, -1, .2, .1), 'RightHand': ('m', -.3, -.9, .2, .1, .1, 1), 'face': {'brow_down': .8}})], b0, b1, wind=.8)
        r = rags(hood=True); h = {**STAND, 'LeftReach': (.10, -.36, 1.02, 1, .2, -.4), 'RightReach': (-.10, -.36, 1.02, -1, .2, -.4), 'fist': (.85, .85), 'Head': ('e', 34, 0, 0), 'root': (-.32, -.2, 0, 8)}; act(r, [(41, h), (43.98, {**h, 'Head': ('e', 34, 0, 0)}), (44.5, {**h, 'Head': ('e', 8, 6, 0), 'face': {'brow_down': 1.1, 'smirk': .8}, 'eye_l': ('e', -8, 0, 0), 'eye_r': ('e', -8, 0, 0)})], b0, b1, pulse=.4); scatter(ms, field(-5, 5, 5.2, 12, 0, .9, 2), 0, 12, 3); A_((-1.3, -2.0, 1.9), 0, 42, 'ffb890', .5, (-.3, -.2, 1.5)); A_((.42, -.5, 3.2), 0, 120, 'ff7a3a', .8, (.42, 1.9, 2.0)); A_((1.5, .6, 2), 0, 60, '7088ff', 1, (-.3, -.2, 1.5)); sparks(120, (-3, -1.5, 0), (3, 4, 4), b0, b1, up=.9, seed=4); camera([(42, (.10, -3.6, 1.35), (.05, .6, 1.62), 38), (45, (-.12, -2.0, 1.55), (-.12, .3, 1.66), 44)], b0, b1, punch=.04, focus=(-.3, -.3, 1.6), fstop=3.4)
    else:
        g = garuda(sword=False); gb = bake(g, {**STAND, **ARMS, 'face': {'open': 1, 'wide': 1}}, {'LeftUpLeg': (.2, -.35, -1), 'RightUpLeg': (-.2, -.1, -1), 'LeftLeg': (.05, .3, -1), 'RightLeg': (-.05, .5, -1), 'LeftArm': (.9, -.3, .3), 'LeftForeArm': (.7, -.6, .4), 'RightArm': (-.9, -.3, .3), 'RightForeArm': (-.7, -.6, .4), 'Spine1': ('e', -22, 0, 0), 'Head': ('e', -24, 0, 0), 'face': {'open': 1, 'wide': 1}, 'cape': {'blow': .5, 'wide': .6}}, 26000); o = own(gb); o.location = (.55, 1.05, .0); spin(o, 45.15, np.array([.35, 1.0]), .8, 1.7); setk(o, lambda b: min(1, max(0, (b - 45.1) * 6)))
        r = rags(tool='sword'); base = {**STAND, 'LeftUpLeg': (.2, -.55, -1), 'RightUpLeg': (-.24, .45, -1), 'LeftLeg': (.05, .25, -1), 'RightLeg': (-.08, .30, -1), 'hip': (0, 0, -.12), **ARMS, 'fist': (.8, 1.12), 'face': {'brow_down': 1, 'open': .9}}; end = {**STAND, 'LeftUpLeg': (.2, -.1, -1), 'RightUpLeg': (-.2, .1, -1), **ARMS, 'RightReach': (-.42, -.02, 2.0, -1, .2, -.2), 'RightHand': ('m', -.3, -.9, .2, .15, .1, 1), 'fist': (.95, 1.12), 'face': {'brow_down': 1, 'open': 1}, 'Head': ('e', -10, 0, 0)}
        act(r, [(44.6, {**base, 'RightReach': (-.42, .12, 1.8, -1, .2, .1), 'RightHand': ('m', -.1, -.2, 1, -.1, .75, .65), 'Spine2': ('e', 0, -34, 0), 'root': (-.15, .1, 0, 120)}), (45.08, {**base, 'RightReach': (.16, -.46, 1.40, -.8, .1, -.4), 'RightHand': ('m', .6, -.8, 0, .85, -.4, .1), 'Spine2': ('e', 6, 30, 0), 'root': (-.15, .0, 0, 150)}), (46, {**base, **SWORDARM, 'root': (-.05, .0, 0, 20), 'Head': ('e', 10, 0, 0), 'face': {'brow_down': 1}}), (47, {**end, 'root': (0, 0, 0, 0)}), (48, {**end, 'root': (0, 0, 0, 0), 'Head': ('e', 2, 10, 0)})], b0, b1, wind=1)
        arcglow([(-.15 + 1.25 * math.sin(a), .1 + 1.15 * math.cos(a) * .8, 1.30 + .35 * math.sin(a * .8)) for a in np.linspace(-1.5, 1.3, 40)], 45.0, .12); burst((.45, .8, 1.5), 45, 220, 3, 2.2, life=1.3); burst((0, 0, 2.3), 47, 160, 4, 1.6); [flame((sx * (1.1 + .5 * k), 3.6 + .2 * k, .6), 3.6, b0, b1, k + 3) for sx in (-1, 1) for k in range(4)]; scatter(ms, field(-5.5, 5.5, 4.8, 13, .0, .86, 2), 0, 12, 3); trio(170, 420, 120, 1.5, rc='ff5a1a'); sparks(220, (-3, -2, 0), (3, 5, 4), b0, b1, up=1.3, seed=4); camera([(45, (.75, -2.6, 1.0), (.1, .3, 1.42), 32), (46, (.35, -3.3, .8), (0, 0, 1.42), 32), (49, (-.25, -3.9, .65), (0, 0, 1.52), 34)], b0, b1, punch=.09, focus=(0, 0, 1.5), fstop=4)

if S in ('king', 'gold'):
    sky([(-1, '100805'), (0, 'ff9a3a'), (1, '100805')], .35); ground(stone('dirt', '4a3c38', 3, .6, .9, .3), 60, .04); cave(); V, F = balls([(0, 40, 4)], [6.5], 40); obj('exit', V, F, glow('exit', 'ffd890', 5)); ms = workers(); [cheer(m, b0, b1, (i % 2) * .5 * 0, .15, 1) for i, m in enumerate(ms)]
    for i, (x, y) in enumerate(((-2.1, .9), (2.2, 1.1), (-3.4, 4), (3.5, 5), (-3, 9), (3, 10))): torch(x, y, 1.9, b0, b1, 60, 1.6, i, 'ff9a48')
    b = boss(glasses=True); sparks(190, (-3, -2, 0), (3, 7, 4), b0, b1, up=.8, seed=4, c='ffc04a'); trio(170, 330, 120); A_((0, 5, 5.5), 0, 420, '7088ff', 5, (0, 8, 0)); A_((0, -3, 5), 0, 260, '5a6cff', 4, (0, 9, 5)); A_((0, 6.4, 5.5), 0, 260, 'ffa850', 4, (0, 8, 0))
    if S == 'king': scatter(ms, field(-4.2, 4.3, 1.5, 17, 0, .86, 2, keep=lambda q: abs(q[0]) > .62 or q[1] > 2.6), 0, 12, 3); act(b, walkpose({**COAT, 'Head': ('e', 5, 0, 0), 'robe': {'sway': .3, 'back': .75, 'flare': .55}}, b0, b1), b0, b1, wind=1.2, extra=lambda q, s_: {**s_, 'root': (0, 1.3 - .40 * (q - 49), .02 * abs(math.cos(math.pi * q)), 0)}); camera([(49, (.12, -1.0, 1.35), (0, 1.0, 1.60), 40), (51, (.25, -2.4, .8), (0, .5, 1.42), 34), (53, (.1, -4.6, .8), (0, 0, 1.36), 33)], b0, b1, punch=.07, focus=None, fstop=4)
    else:
        P_ = []; rng = np.random.default_rng(1)
        for lv in range(9):
            for x in np.arange(-2.6 + lv * .20, 2.61 - lv * .20, .235):
                for j in range(3): P_.append((x + rng.normal(0, .01), .95 + lv * .10 + j * .12 - .30, .085 * lv + .003, 0))
                P_.append((x, .60 + lv * .10 - .0, .085 * lv + .045, 0))
        for sx in (-1, 1): P_ += [(sx * .62, .15 + .13 * j, .50 + .078 * k, 1.57 * (k % 2)) for k in range(5) for j in range(3)]
        P_ += [(x, .82, .55 + .078 * k) for k in range(0)]; P_ += [(x, .82, .55 + .0405 * k) for k in range(25) for x in (-.36, -.12, .12, .36)]; goldbars([q for q in P_ if not (abs(q[0]) < .50 and q[1] < .78 and q[2] > .42)], 1.12); box((0, .42, .44), (1.0, .72, .10), mat('goldbar', 'ffb021', .22, 1, emit=.22), .02)
        for i, (x, y) in enumerate(((-1.5, -.2), (1.55, -.1), (-1.1, -.55), (1.2, -.5))): goldbars(stack(x, y, 0, 3, 3, 4 + i % 2), 1.0, seed=i)
        scatter(ms, field(-4.4, 4.5, 3.2, 15, 0, .86, 2), 0, 12, 3); sit = {'root': (0, .32, -.44, 0), 'LeftUpLeg': (.30, -1, -.02), 'RightUpLeg': (-.24, -1, .02), 'LeftLeg': (.10, .06, -1), 'RightLeg': (-.06, -.06, -1), 'LeftReach': (.52, -.16, 1.24, 1, .2, .2), 'RightReach': (-.52, -.16, 1.24, -1, .2, .2), 'LeftHand': (.1, -.9, -.4), 'RightHand': (-.1, -.9, -.4), 'fist': (.5, .5), 'Head': ('e', 4, 0, 0), 'face': {'brow_down': .7}, 'robe': {'flare': .2}}
        act(b, [(52, sit), (54, {**sit, 'Head': ('e', 6, 9, 5)}), (55, {**sit, 'Head': ('e', 3, -4, -3), 'face': {'smirk': 1, 'brow_down': .8}})], b0, b1); A_((0, -1.2, .4), 0, 60, 'ffb82e', .8, (0, .3, 1.0)); petals(120, (-2.5, -1.8, 1), (2.5, 2, 5), b0, b1, size=.022, cols=('ffc21a', 'ffd86a', 'ff9a00')); camera([(53, (.6, -4.4, 1.15), (0, .3, 1.02), 38), (57, (-.2, -2.8, 1.05), (0, .3, 1.12), 40)], b0, b1, punch=.06, focus=(0, .2, 1.2), fstop=4)

if S == 'bar':
    sky([(-1, '0a0c10'), (0, '1c2430'), (1, '0a0c10')], .5); wl = stone('plas', '4a6058', 8, .3); box((0, 2.6, 1.8), (9, .2, 4), wl, .01); ground(mat('fl', '2a3034', .3), 20, 0); box((0, .1, .76), (2.6, 1.1, .07), stone('desk', '5a3a24', 9, .3, .3, .3), .02); [box((x, 2.3, .95), (.7, .45, 1.9), mat('cab', '5a6a60', .4, .3), .02) for x in (-1.5, 1.5)]; goldbars([(0, -.18, .80, .35)], 1.9); box((.34, -.28, .80), (.20, .13, .008), mat('tag', 'e8dcb8', .7), .002)
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'EVIDENCE'; cu.size = .036; cu.align_x = 'CENTER'; cu.extrude = .001; o = link(bpy.data.objects.new('t', cu)); o.location = (.34, -.295, .807); cu.materials.append(mat('ink', 'a01818', .8))
    V, F = lathe(lambda u, t: (math.cos(u) * (.04 + .26 * t), -.1 + math.sin(u) * (.04 + .26 * t), 2.35 - .2 * t), 30, 6); obj('sh', V, F, mat('shade2', '1c4a3a', .4), solid=.01); V, F = balls([(0, -.1, 2.17)], [.07], 12); obj('bulb', V, F, glow('bulb', 'ffe8b0', 14)); l = light('SPOT', (0, -.1, 2.15), 520, 'ffe0a8', .08, to=(0, -.1, .8), spot=95); 
    for i, (x, y, a) in enumerate(((-.42, .95, 10), (.42, 1.0, -10))): c = thug('C%d' % i, i, None, 1, 'a08a5a'); cp_ = {**STAND, 'root': (x, y, 0, a), 'LeftArm': (.4, -.2, -.9), 'LeftForeArm': (-.8, -.6, .1), 'RightArm': (-.4, -.2, -.9), 'RightForeArm': (.8, -.6, .15), 'fist': (.5, .5), 'Head': ('e', 16, 0, 0), 'face': {'smirk': 1}}; act(c, [(56, cp_), (58, {**cp_, 'Head': ('e', 6, -a * 1.6, 0), 'face': {'smile': 1, 'open': .4}})], b0, b1)
    A_((1.5, -2.4, 2.2), 0, 230, 'e8ecff', 1, (0, .6, 1.3)); camera([(57, (.10, -2.0, 1.30), (0, .3, 1.02), 34), (59, (.05, -1.65, 1.22), (0, .3, 1.02), 34)], b0, b1, punch=.06, focus=(0, .1, 1.0), fstop=4)

def bigsun(): V, F = balls([(0, 40, 4)], [5], 40); obj('exit', V, F, glow('exit', 'ff9a4a', 3))
if S == 'gun':
    sky([(-1, '0a0608'), (0, 'c8401c'), (.2, '5a1a2c'), (.6, '141036'), (1, '080818')], .9); ground(stone('dirt', '4a3834', 3, .6, .9, .3), 60, .03); city(16, 40, 4, '1a1428', 18, (2, 6), 'ff8a3a'); b = boss(glasses=True); iron = mat('gunm', '3a3e48', .32, .9, bump=.15); E = link(bpy.data.objects.new('G', None)); n0 = set(bpy.data.objects)
    box((0, -.92, 1.22), (.15, .72, .20), iron, .015); box((0, -.70, 1.36), (.10, .30, .06), iron, .01); V, F = tubes([[(0, y, 1.24) for y in np.linspace(-1.25, -2.35, 34)]], [.030 + .010 * (np.arange(34) % 2)], 14, up=[0, 0, 1]); obj('barrel', V, F, iron); V, F = lathe(lambda u, t: (math.cos(u) * (.035 + .045 * t), -2.35 - .16 * t, 1.24 + math.sin(u) * (.035 + .045 * t)), 20, 5); obj('muz', V, F, iron, solid=.008); box((-.19, -.92, 1.12), (.20, .28, .22), mat('ammo', '3c4a2c', .5), .015); V, F = balls([(-.09 - .08 * t, -.92 + .0 * t, 1.30 - .02 * t) for t in np.linspace(0, 1, 4)], [.022] * 4, 8); obj('belt', V, F, mat('gold', 'f2b23c', .22, 1))
    for sx in (-1, 1): V, F = tubes([[(sx * .10, -.56, 1.16), (sx * .10, -.52, 1.25), (sx * .10, -.56, 1.33)]], [.016], 8); obj('grip', V, F, iron)
    V, F = tubes([[(0, -.95, 1.12), (sx, sy, .02)] for sx, sy in ((-.55, -.55), (.55, -.55), (0, -1.9))], [.026] * 3, 10); obj('tri', V, F, iron)
    for o in set(bpy.data.objects) - n0: o.parent = E
    sh = lambda b: math.exp(-6 * ((b * 4) % 1))
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): b_ = f / fr(1); E.location = (0, .035 * sh(b_), .006 * math.sin(f * 2.1)); E.keyframe_insert('location', frame=f)
    ps = {**COAT, 'LeftUpLeg': (.24, -.42, -1), 'RightUpLeg': (-.26, .38, -1), 'LeftLeg': (.05, .2, -1), 'RightLeg': (-.08, .3, -1), 'hip': (0, 0, -.08), 'LeftReach': (.11, -.50, 1.24, 1, .3, -.5), 'RightReach': (-.11, -.50, 1.24, -1, .3, -.5), 'LeftHand': ('m', 0, -1, .1, .1, 0, 1), 'RightHand': ('m', 0, -1, .1, -.1, 0, 1), 'fist': (1, 1), 'face': {'brow_down': 1.1, 'open': .9}, 'robe': {'back': .9, 'flare': .6, 'sway': .3}, 'Head': ('e', 6, 0, 0)}
    act(b, [(58, ps), (60, {**ps, 'Head': ('e', 6, 10, 0)}), (61, {**ps, 'Head': ('e', 4, -8, 0)})], b0, b1, wind=1.4, extra=lambda q, s_: {**s_, 'root': (0, .03 * sh(q), 0, 0)})
    V, F = tubes([[(0, 0, 0), (math.cos(a) * r_, -.25 - .5 * (k % 3 == 0), math.sin(a) * r_)] for k, (a, r_) in enumerate((a, .28 + .22 * (k % 2)) for k, a in enumerate(np.linspace(0, 6.283, 14, endpoint=False)))], [np.array([.055, .002])] * 14, 6); fl = obj('mf', V, F, glow('muzf', 'ffd890', 26)); fl.location = (0, -2.5, 1.24); fl.visible_shadow = False; l = light('POINT', (0, -2.4, 1.7), 0, 'ffb050', .15); l2 = light('POINT', (.3, -1.6, 2.0), 0, 'ffb050', .3)
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): q = sh(f / fr(1)); fl.scale = (q * 1.3 + .001,) * 3; fl.rotation_euler = (0, f * 1.7, 0); fl.keyframe_insert('scale', frame=f); fl.keyframe_insert('rotation_euler', frame=f); l.data.energy = 170 * q; l2.data.energy = 110 * q; l.data.keyframe_insert('energy', frame=f); l2.data.keyframe_insert('energy', frame=f)
    V, F = tubes([[(0, 0, -.045), (0, 0, .045)]], [.012], 8, up=[0, 1, 0]); o = obj('shell', V, F, mat('gold', 'f2b23c', .22, 1)); me = o.data; bpy.data.objects.remove(o); rng = np.random.default_rng(2)
    for i in range(60):
        o = link(bpy.data.objects.new('shell', me)); t0 = 58.6 + i * .06; v = np.array([-rng.uniform(1.2, 2.2), rng.uniform(-.4, .4), rng.uniform(1.6, 2.8)]); o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=int(fr(t0)) - 1)
        for f in range(int(fr(t0)), int(fr(t0)) + 26): t = (f - fr(t0)) / 30; o.location = np.array([-.1, -.9, 1.3]) + v * t + [0, 0, -4.9 * t * t]; o.location[2] = max(.02, o.location[2]); o.rotation_euler = (9 * t, 5 * t, i); o.scale = (1, 1, 1); [o.keyframe_insert(k_, frame=f) for k_ in ('location', 'rotation_euler', 'scale')]
    [boom((x, 9 + (i % 2) * 3, .8), 59 + i * .75, 1.6, i) for i, x in enumerate((-3.4, 3.6, -4.6, 4.8))]; trio(130, 360, 130, 1.5, rc='ff5a1a'); sparks(200, (-3, -3, 0), (3, 6, 4), b0, b1, up=1.2, seed=4); camera([(59, (1.35, -4.5, 1.30), (.12, -.7, 1.34), 36), (62, (1.0, -4.1, 1.15), (.10, -.6, 1.38), 37)], b0, b1, punch=.05, hand=.012, focus=(0, 0, 1.6), fstop=5)

if S == 'station':
    sky([(-1, '0a0608'), (0, 'c8401c'), (.2, '5a1a2c'), (.6, '141036'), (1, '080818')], .9); ground(stone('dirt', '4a3834', 3, .6, .9, .3), 80, .03); city(22, 40, 4, '1a1428', 24, (2, 6), 'ff8a3a'); wl = stone('stw', 'd8c49a', 6, .3, .8, .12); tr = mat('stt', '2a4a7a', .6); rng = np.random.default_rng(5); blk = []
    for z in np.arange(.25, 4.6, .5):
        for x in np.arange(-3.5, 3.6, .70):
            win = (abs((x + 3.5) % 1.4 - .7) < .2) and (1.0 < z < 1.9 or 2.9 < z < 3.8)
            door = abs(x) < .4 and z < 1.6
            if not win and not door: blk.append(box((x + .0, 8, z), (.70, .7, .50), tr if z > 4.2 or z < .3 else wl, .02))
            elif win: blk.append(box((x, 8.1, z), (.70, .3, .50), glow('swin', 'ffc870', 2.0), .01))
    for x in (-1.0, 1.0): blk.append(box((x, 7.2, 1.0), (.3, .3, 2.0), wl, .03))
    blk.append(box((0, 7.2, 2.1), (2.8, 1.0, .25), tr, .02)); cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'POLICE STATION'; cu.size = .52; cu.align_x = 'CENTER'; cu.extrude = .05; o = link(bpy.data.objects.new('t', cu)); o.location = (0, 7.55, 2.35); o.rotation_euler = (math.radians(90), 0, 0); cu.materials.append(glow('sign', 'fff0d0', 2.2)); blk.append(o)
    BL = [(62, (-3.2, 7.6, .8)), (62.5, (2.4, 7.6, 3.0)), (63, (0, 7.4, 1.6)), (63.5, (-2.8, 7.6, 3.6)), (64, (.8, 7.4, 2.6)), (64.5, (2.8, 7.5, 1.0))]
    for i, (q, c) in enumerate(BL): boom(c, q, 1.2 if i == 0 else 1.9 if i % 2 == 0 else 1.4, i)
    for o in blk:      # each block is thrown by the first blast that reaches it
        p0 = np.array(o.location) if o.type == 'FONT' else np.array(o.location) + (np.mean([v.co for v in o.data.vertices], 0) if o.type == 'MESH' and np.linalg.norm(o.location) < .01 else 0); c = [(q + .06 * np.linalg.norm(p0 - np.array(c_)), c_) for q, c_ in BL if np.linalg.norm(p0 - np.array(c_)) < 1.75]
        if not c: continue
        q, c_ = min(c); d = p0 - np.array(c_) + [0, -.9, .5]; d /= np.linalg.norm(d); v = d * rng.uniform(3.5, 8); w = rng.uniform(-6, 6, 3); L0 = np.array(o.location); R0 = np.array(o.rotation_euler)
        if o.type == 'MESH' and np.linalg.norm(L0) < .01: ce = Vector(p0); [setattr(v_, 'co', v_.co - ce) for v_ in o.data.vertices]; o.location = ce; L0 = p0
        for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): t = max(0, (f - fr(q)) / 30); pz = L0 + v * t + [0, 0, -4.9 * t * t]; pz[2] = max(.1, pz[2]) if t > 0 else pz[2]; o.location = pz; o.rotation_euler = R0 + w * t; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    tm = glow('tracer', 'ffd27a', 24); V, F = tubes([[(0, 0, 0), (0, .9, 0)]], [.022], 6, up=[0, 0, 1]); o = obj('tr', V, F, tm); me = o.data; bpy.data.objects.remove(o)
    for i in range(44):
        o = link(bpy.data.objects.new('tr', me)); q = 61.9 + i * .07; a = np.array([.55, -2.0, 1.45]); tg = np.array([rng.uniform(-3, 3), 7.6, rng.uniform(.6, 4)]); d = tg - a; o.rotation_euler = (math.atan2(d[2], d[1]), 0, -math.atan2(d[0], d[1])); o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=int(fr(q)) - 1)
        for f in range(int(fr(q)), int(fr(q)) + 6): t = (f - int(fr(q))) / 5; o.location = a + d * t; o.scale = (1, 1, 1) if t < 1 else (0, 0, 0); o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
    b = boss(); act(b, [(61, {**COAT, 'root': (.10, -2.2, 0, 166), 'LeftUpLeg': (.24, -.42, -1), 'RightUpLeg': (-.26, .38, -1), 'LeftReach': (.20, -.27, 1.22, 1, .35, -.1), 'RightReach': (-.20, -.27, 1.22, -1, .35, -.1), 'fist': (1, 1), 'robe': {'back': .35, 'flare': .25}})], b0, b1, wind=1.3); iron = mat('gunm', '3a3e48', .32, .9, bump=.15); box((.10, -1.50, 1.24), (.17, .72, .22), iron, .015); V, F = tubes([[(.10 + sx * .08, -1.86, 1.24), (.10 + sx * .20, -1.93, 1.24)] for sx in (-1, 1)], [.022] * 2, 8, up=[0, 0, 1]); obj('grips', V, F, iron); V, F = tubes([[(.10, -1.5, 1.14), (.10 + sx, sy, .02)] for sx, sy in ((-.5, -1.75), (.5, -1.75), (0, -.7))], [.026] * 3, 10); obj('tri', V, F, iron); V, F = tubes([[(.10, y, 1.24) for y in np.linspace(-1.0, .15, 24)]], [.034], 12, up=[0, 0, 1]); obj('barrel', V, F, iron)
    l = light('POINT', (.1, .5, 1.6), 0, 'ffb050', .2)
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): l.data.energy = 240 * math.exp(-6 * ((f / fr(1) * 4) % 1)); l.data.keyframe_insert('energy', frame=f)
    A_((0, 1, 7), 0, 700, 'ff9a5a', 5, (0, 8, 1.5)); A_((-2.5, -3, 3), 0, 120, '7088ff', 1.5, (0, -2, 1.2)); A_((0, -6, 5), 0, 600, 'ffd0a0', 4, (0, 8, 2)); camera([(62, (-.75, -5.6, 1.9), (.15, 4, 1.95), 30), (65, (-.45, -4.7, 2.0), (.1, 4, 1.95), 30)], b0, b1, punch=.05, hand=.02, focus=(0, 6, 2), fstop=8)

if S in ('adheera', 'duel'):
    sky([(-1, '05070f'), (0, '3a4a6a'), (.2, '1c2a4c'), (.6, '0c1230'), (1, '060a1c')], .9); ground(mat('mud2', '2a2a30', .28, spec=.6, bump=.6, bscale=4), 60, .03); mountains(7, ('0a1024', '121a36', '1c284a', '283860', '3a4c78'), y0=26, base=-2); rain(b0, b1, (-5, -5, 0), (5, 8, 6), 900); lightning([65, 66.5, 67] if S == 'adheera' else [68, 70, 72, 73], 5)
    if S == 'adheera':
        ms = [thug('T%d' % i, i, 'spear') for i in range(3)]; h = {'RightArm': (-.5, -.3, -.8), 'RightForeArm': (-.1, -1, .4), 'RightHand': ('m', 0, -1, .1, 0, 0, 1), 'fist': (.9, .95)}; ms = [bake(g, {**STAND, **h, 'LeftUpLeg': (.05, -.38, -1), 'RightUpLeg': (-.05, .30, -1)}, {**STAND, **h, 'LeftUpLeg': (.05, .30, -1), 'RightUpLeg': (-.05, -.38, -1), 'hip': (0, 0, .03)}, 6000) for g in ms]
        for m in ms:
            kb = m.shape_keys.key_blocks['k']
            for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): kb.value = .5 - .5 * math.cos(math.pi * f / fr(1)); kb.keyframe_insert('value', frame=f)
        E = link(bpy.data.objects.new('E', None))
        for o in scatter(ms, field(-7, 7.1, 2.0, 18, 0, 1.05, 2, keep=lambda q: abs(q[0]) > .9 or q[1] > 3.4), 0, 6): o.parent = E
        for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3, 2): E.location = (0, -.42 * (f / fr(1) - 65), 0); E.keyframe_insert('location', frame=f)
        rng = np.random.default_rng(4); [flame((rng.uniform(1.3, 6) * rng.choice([-1, 1]), rng.uniform(4, 14), 0), rng.uniform(1.6, 3), b0, b1, k) for k in range(14)]; A_((0, 5, 4), 0, 500, 'ff6a2a', 3, (0, 1, 1))
        d = adheera(); w = {**STAND, **ARMS, 'RightReach': (-.36, -.26, 1.34, -1, 0, -.5), 'RightHand': ('m', -.1, -.5, .8, .0, .75, .65), 'fist': (.9, 1.12), 'face': {'brow_down': 1.1}, 'Head': ('e', 8, 0, 0), 'cape': {'blow': .6, 'side': .3, 'wide': .4}}; act(d, walkpose(w, b0, b1), b0, b1, wind=1.2, extra=lambda q, s_: {**s_, 'root': (0, .9 - .42 * (q - 65), .02 * abs(math.cos(math.pi * q)), 0)}); trio(200, 260, 220, 1.6, kc='dfe8ff'); sparks(120, (-3, -1, 0), (3, 7, 4), b0, b1, up=.9, seed=4); camera([(65, (.5, -2.6, .55), (0, .6, 1.62), 34), (68, (-.3, -3.4, .7), (0, -.3, 1.62), 35)], b0, b1, punch=.07, focus=(0, .2, 1.7), fstop=4)
    else:
        for i, u in enumerate(np.linspace(0, 2 * np.pi, 11, endpoint=False)): x, y = 4.4 * math.sin(u), 4.4 * math.cos(u); flame((x, y, 0), 2.6, b0, b1, i); i % 2 or flash(light('POINT', (x, y, 1.2), 190, 'ff8030', .3), 190, .9, b0, b1)
        s = _boss(glasses=False, coatc='8a4a1c'); s.held('Right'); g = adheera(); D = 1.95
        lg = {'LeftUpLeg': (.16, -.52, -1), 'LeftLeg': (.05, .22, -1), 'RightUpLeg': (-.22, .42, -1), 'RightLeg': (-.08, .30, -1), 'hip': (0, 0, -.09), 'LeftArm': (.7, .3, -.4), 'LeftForeArm': (.6, -.4, .35), 'fist': (.5, 1.12), 'face': {'brow_down': 1, 'open': .5}, 'cape': {'blow': .5, 'side': .3}, 'robe': {'back': .5, 'flare': .4}}; lg2 = {**lg, 'LeftUpLeg': (.22, .42, -1), 'LeftLeg': (.08, .30, -1), 'RightUpLeg': (-.16, -.52, -1), 'RightLeg': (-.05, .22, -1)}
        K = [(strike((-.12, -.42, 1.62), 1.98, D, (0, -.7, .7)), 1.98), (strike((-.36, -.42, 1.10), 1.12, D, (.1, -1, -.1)), 1.12), (strike((.10, -.44, 1.30), 1.50, D, (-.1, -1, .1), (-.4, 0, -.9)), 1.50), (strike((-.30, -.42, 1.45), 1.72, D, (0, -.8, .5)), 1.72)]; W_ = [{'RightReach': (-.42, .12, 1.88, -1, .2, .1), 'RightHand': ('m', -.1, -.2, 1, -.1, .75, .65), 'Spine2': ('e', -8, -24, 0)}, {'RightReach': (-.52, .05, 1.18, -1, .5, 0), 'RightHand': ('m', -.7, -.6, 0, -.6, .7, .3), 'Spine2': ('e', 0, -32, 0)}, {'RightReach': (.22, -.18, 1.62, -.5, -.2, -.8), 'RightHand': ('m', .4, -.3, .8, .8, .3, .5), 'Spine2': ('e', 0, 28, 0)}, {'RightReach': (-.34, .1, 1.95, -1, .1, .2), 'RightHand': ('m', -.2, -.1, 1, .2, .8, .5), 'Spine2': ('e', -10, -18, 0)}]
        fall = {'LeftUpLeg': (.12, -.9, -.35), 'RightUpLeg': (-.12, -.7, -.5), 'LeftLeg': (.02, .75, -.45), 'RightLeg': (-.02, .75, -.45), 'LeftArm': (.7, -.2, -.6), 'LeftForeArm': (.4, -.5, -.6), **SWORDARM, 'fist': (.3, 1.0), 'Head': ('e', 30, 0, 0), 'Spine1': ('e', 20, 0, 0), 'face': {'open': .8, 'blink': .6}, 'cape': {'blow': .2}}
        def keys(o, yaw, sg, lose):
            ks = []
            for q in range(67, 75):
                if lose and q >= 73: ks.append((q, {**fall, 'root': (sg * (D / 2 + .25), 0, -.46, yaw)})); continue
                L = lg if q % 2 == 0 else lg2; ks.append((q, {**L, **K[q % 4][0], 'root': (sg * D / 2, 0, 0, yaw), 'Spine2': ('e', 6, 8 if q % 2 else -6, 0), 'Head': ('e', 2, 0, 0)}))
                if q < 72 or (q < 73 and not lose): ks.append((q + .62, {**L, **W_[(q + 1) % 4], 'root': (sg * (D / 2 + .16), 0, 0, yaw), 'Head': ('e', 0, 0, 0)}))
            act(o, ks, b0, b1, wind=1.1)
        keys(s, 90, -1, False); keys(g, -90, 1, True); [burst((0, 0, K[q % 4][1]), q, 130, q, 1.5) for q in range(68, 73)]; burst((.6, 0, 1.3), 73, 220, 99, 2.2, life=1.2); sparks(120, (-4, -4, 0), (4, 4, 3.5), b0, b1, up=1.1, seed=8); A_((0, 0, 5.2), 0, 260, 'dfe4ff', 2.2, (0, 0, 0)); A_((-4, -4, 3), 0, 160, '7d9cff', 2, (0, 0, 1.3)); A_((4, 4, 3), 0, 110, 'ff9a50', 2, (0, 0, 1.3)); orbit(b0, b1, (0, 0, 1.38), lambda b: 20 + whip(b, 100, .22), lambda b: 4.1 - .5 * math.exp(-4 * (b % 1)), lambda b: 1.2 + .7 * math.sin(b * .8), lambda b: 30.5, fstop=5.6, punch=.07, roll=lambda b: 5 * math.sin(math.pi * b))

SEA = [(-1, '0c2036'), (-.05, 'ff9a5a'), (.06, 'ff7a4a'), (.20, 'c8506a'), (.42, '5a3a84'), (.75, '26306c'), (1, '16204c')]
def warship(L=9, seed=0):
    E = link(bpy.data.objects.new('ws', None)); n0 = set(bpy.data.objects); gm = mat('navy', '6a7484', .5, .3, bump=.2, bscale=6, var=.12); dk = mat('navyd', '3c4450', .5, .3); w = .62; sec = [(-.5, .02, 1.25), (-.42, .45, 1.1), (-.25, .85, .95), (0, 1, .85), (.3, 1, .85), (.5, .85, .88)]; V = []
    for y, k, h in sec: V += [(-w * k, y * L, h), (-w * k * .62, y * L + .1, -.4), (w * k * .62, y * L + .1, -.4), (w * k, y * L, h)]
    obj('hull', V, [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(5) for j in range(3)] + [(i * 4 + 3, i * 4, i * 4 + 4, i * 4 + 7) for i in range(5)] + [(20, 21, 22, 23), (3, 2, 1, 0)], gm, False)
    for c, s_ in (((0, .6, 1.3), (.8, 2.6, .9)), ((0, .3, 1.95), (.66, 1.3, .6)), ((0, .2, 2.5), (.45, .7, .5)), ((0, 1.9, 1.7), (.4, .5, 1.1))): box(c, s_, gm, .03)
    box((0, -.36, 2.0), (.6, .03, .16), glow('brg', 'ffd890', 3), .005); V, F = tubes([[(0, .4, 2.6), (0, .4, 4.2)], [(0, .4, 3.0), (0, 1.5, 1.9)]], [.04, .025], 6, up=[1, 0, 0]); obj('radar', *tubes([[(-.34, .34, 3.15), (.34, .34, 3.15)], [(-.34, .34, 3.27), (.34, .34, 3.27)], [(-.2, .4, 3.7), (.2, .4, 3.7)]], [.05, .05, .02], 6, up=[0, 1, 0]), dk); obj('mast', V, F, dk)
    for y in (-1.6, -2.6): box((0, y, 1.12), (.56, .62, .34), dk, .05); V, F = tubes([[(x, y - .2, 1.18), (x, y - 1.25, 1.42)] for x in (-.12, .12)], [.045] * 2, 10); obj('gun', V, F, dk)
    for o in set(bpy.data.objects) - n0: o.parent = E
    return E
if S == 'navy':
    sky(SEA, .85, (.10, 1, .10), 'ffd090', 8); ocean(b0, b1, 46, 1.0, 1.2, y=0, speed=1.7, n=4); light('SUN', (0, 10, 4), 4.0, 'ff9a60', .03, to=(-1, 0, 1.8)); light('SUN', (0, 0, 9), 1.6, 'c8d4ff', .3, to=(1.5, 6, 5)); WS = [(-.3, 5.5, 4, 74), (-4.6, 9, 8, 75), (4.8, 10, -8, 76), (-9.5, 17, 5, 77), (1.5, 19, 0, 75.5), (10, 18, -6, 76.5)]
    for i, (x, y, a, q) in enumerate(WS):
        E = warship(9, i); [(setattr(E, 'location', (x, y - .35 * (f / fr(1) - 74), .09 * math.sin(f * .045 + i) - .12)), setattr(E, 'rotation_euler', (.02 * math.sin(f * .04 + i), .03 * math.sin(f * .035 + 2 * i), math.radians(a))), E.keyframe_insert('location', frame=f), E.keyframe_insert('rotation_euler', frame=f)) for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3, 2)]
        for k in (0, 1): c = (x + math.sin(math.radians(a)) * 3.4, y - 4.3 - .35 * (q + 2 * k - 74), 1.5); boom(c, q + 2 * k, .75, i, .5, False) if q + 2 * k < 78 else None
    for i, (x, y, q) in enumerate(((-2.0, .6, 74.5), (2.3, 1.2, 75.5), (-2.6, 1.8, 76.5), (1.9, .2, 77.4))): 
        for k in range(110):
            rng = np.random.default_rng(i * 50 + k); V, F = balls([(0, 0, 0)], [rng.uniform(.010, .030)], 8); o = obj('spl', V, F, mat('foam', 'e8f0ff', .4, emit=.25)); v = np.array([rng.normal(0, .42), rng.normal(0, .42), rng.uniform(1.5, 6.4)]); o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=int(fr(q)) - 1)
            for f in range(int(fr(q)), int(fr(q)) + 32): t = (f - fr(q)) / 30; o.location = np.array([x, y, 0]) + v * t + [0, 0, -4.9 * t * t]; o.scale = (1, 1, 2.6); o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
    sparks(60, (-4, -6, .5), (4, 2, 5), b0, b1, up=.5, seed=5); camera([(74, (2.6, -8.2, 1.5), (.1, 4, 2.7), 30), (78, (1.7, -6.6, 1.35), (.1, 4, 2.8), 30)], b0, b1, punch=.09, hand=.02, fstop=None)

if S == 'ship':
    sky(SEA, .85, (-.12, 1, .12), 'ffd090', 8); ocean(b0, b1, 46, .8, 1.2, y=0, speed=.9, n=4); light('SUN', (0, 10, 4), 4.5, 'ffa060', .03, to=(1, 0, 1.8)); light('SUN', (0, 0, 9), 1.4, 'ffd8c0', .3, to=(1.5, 6, 5)); E = link(bpy.data.objects.new('D', None)); n0 = set(bpy.data.objects); rs = mat('rust', '6a3422', .7, bump=.6, bscale=8, var=.35); dk = mat('deck', '5a4438', .6, bump=.4, bscale=20, var=.3); V = []
    for y, k, h in ((-3.0, .04, 1.10), (-2.4, .55, 1.0), (-1.2, .9, .92), (1.5, 1, .9), (7, 1, .9)): V += [(-1.9 * k, y, h), (-1.3 * k, y + .3, -.6), (1.3 * k, y + .3, -.6), (1.9 * k, y, h)]
    obj('hull', V, [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(4) for j in range(3)], rs, False, solid=.05); obj('dk', [(-1.9 * k, y, h - .35) for y, k, h in ((-3, .04, 1.05), (-2.4, .55, 1.05), (-1.2, .9, 1.05), (1.5, 1, 1.05), (7, 1, 1.05))] + [(1.9 * k, y, h - .35) for y, k, h in ((-3, .04, 1.05), (-2.4, .55, 1.05), (-1.2, .9, 1.05), (1.5, 1, 1.05), (7, 1, 1.05))], [(i, i + 5, i + 6, i + 1) for i in range(4)], dk, False)
    for sx in (-1, 1): V, F = tubes([[(sx * 1.88 * k, y, h + .02) for y, k, h in ((-3, .04, 1.10), (-2.4, .55, 1.0), (-1.2, .9, .92), (1.5, 1, .9), (7, 1, .9))]], [.06], 8); obj('rl', V, F, rs)
    box((0, 5.2, 3.55), (2.0, 1.6, .16), mat('cabt', '8a2a1c', .6), .02); box((0, 5.2, 2.0), (2.4, 2.0, 3.0), mat('cabin', '7c8a92', .6, bump=.3, bscale=8, var=.2), .04); [box((x * .9, 4.17, 2.95), (.42, .04, .36), glow('brg', 'ffd890', 3), .01) for x in (-.8, 0, .8)]
    for i, (x, y) in enumerate(((-1.05, .3), (1.05, .4), (-1.15, 1.5), (1.15, 1.6), (-.4, 2.4), (.5, 2.5), (-.95, -.7), (.95, -.65))): goldbars(stack(x, y, .72, 4, 5, 9 + (i * 3) % 5), 1.0, seed=i)
    for o in set(bpy.data.objects) - n0:
        if o.parent is None: o.parent = E
    b = boss(glasses=True); b.arm.parent = E
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): t = f / 30; E.location = (0, 0, .10 * math.sin(1.3 * t) - .05); E.rotation_euler = (.025 * math.sin(1.1 * t), .03 * math.sin(.9 * t + 1), 0); E.keyframe_insert('location', frame=f); E.keyframe_insert('rotation_euler', frame=f)
    w = {**COAT, 'root': (0, -.9, .80, 0), 'robe': {'back': .7, 'sway': .5, 'flare': .4}, 'Head': ('e', 0, 14, 0)}; op = {**w, 'LeftArm': (.9, -.3, -.10), 'LeftForeArm': (.85, -.45, .25), 'RightArm': (-.9, -.3, -.10), 'RightForeArm': (-.85, -.45, .25), 'LeftHand': (.7, -.5, .4), 'RightHand': (-.7, -.5, .4), 'fist': (.08, .08), 'Spine2': ('e', -7, 0, 0), 'Head': ('e', -8, 0, 0), 'face': {'smirk': 1}}
    act(b, [(77, w), (80, {**w, 'Head': ('e', 2, -4, 0)}), (82, op)], b0, b1, wind=1.2, pulse=.4, slow=.5); [boom((x, y, z), q, 1.5, i, 1.2) for i, (x, y, z, q) in enumerate(((-6, 12, .5, 80), (6.5, 13, .5, 81), (-4.5, 9, .4, 82), (4.8, 9, .4, 83), (0, 8.5, 4.5, 83.6)))]; A_((1.6, -4.2, 3.4), 0, 190, 'ffe6d0', 1.4, (0, -.9, 2.2)); sparks(80, (-3, -4, .5), (3, 4, 5), b0, b1, up=.4, seed=5, c='ffc04a'); camera([(78, (1.0, -5.4, 2.9), (0, -.5, 1.82), 34), (84, (-.4, -4.7, 2.7), (0, -.5, 1.92), 34)], b0, b1, punch=.03, focus=(0, -.9, 2.3), fstop=4, smooth=True)

if S == 'sink':
    sky([(-1, '020a1c'), (0, '063058'), (.35, '0c5c8c'), (.75, '2a9ac0'), (1, 'a8f0ff')], .8); wm = bpy.data.materials.new('surf'); V, F = balls([(0, 6, 15)], [2.4], 30); obj('surf', V, F, glow('surf', 'd8fbff', 6)); rng = np.random.default_rng(3)
    for i in range(9): a = (i - 4) * .16 + rng.normal(0, .03); V = [(0 + i * .12 - .5, 6, 15), (.35 + i * .12 - .5, 6, 15), (math.sin(a) * 26 + 1.1, 4 + rng.uniform(-2, 3), -9), (math.sin(a) * 26 - .7, 4 + rng.uniform(-2, 3), -9)]; m = bpy.data.materials.new('ray%d' % i); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new('ShaderNodeOutputMaterial'); mx = nt.nodes.new('ShaderNodeMixShader'); t_ = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (.45, .85, 1, 1); em.inputs[1].default_value = .9; mx.inputs[0].default_value = .06; nt.links.new(t_.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0]); m.surface_render_method = 'BLENDED'; o = obj('ray', V, [(0, 1, 2, 3)], m, False); o.visible_shadow = False
    b = boss(glasses=False); T_ = link(bpy.data.objects.new('T', None)); b.arm.parent = T_; fl_ = {'LeftUpLeg': (.16, -.35, -1), 'RightUpLeg': (-.14, .05, -1), 'LeftLeg': (.05, .45, -1), 'RightLeg': (-.05, .35, -1), 'LeftArm': (.75, -.35, .45), 'LeftForeArm': (.45, -.55, .8), 'RightArm': (-.85, -.30, .25), 'RightForeArm': (-.6, -.5, .7), 'LeftHand': (.3, -.4, 1), 'RightHand': (-.4, -.4, 1), 'fist': (.2, .2), 'Head': ('e', -10, 10, 8), 'Spine1': ('e', -8, 0, 0), 'face': {'blink': 1, 'smile': .25}, 'robe': {'flare': 1.3, 'back': .5, 'sway': .2}}
    act(b, [(82, fl_), (88, {**fl_, 'LeftArm': (.85, -.30, .30), 'RightArm': (-.80, -.35, .40), 'Head': ('e', -14, -6, -5), 'face': {'blink': 1, 'smile': .6}}), (91, {**fl_, 'Head': ('e', -16, -2, -3), 'face': {'blink': 1, 'smile': .7}})], b0, b1, pulse=0, wind=1.0, slow=.25)
    for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3): t = (f - fr(b0)) / 30; T_.location = (.06 * math.sin(.8 * t), 0, .35 - .10 * t); T_.rotation_euler = (math.radians(-16 + 2 * math.sin(.7 * t)), math.radians(5 * math.sin(.5 * t)), math.radians(6 * math.sin(.4 * t))); T_.keyframe_insert('location', frame=f); T_.keyframe_insert('rotation_euler', frame=f)
    pts = [(rng.uniform(-3.0, 3.0), rng.uniform(-1.7, 6), rng.uniform(-1.5, 6.5)) for _ in range(110)]; pts = [q for q in pts if math.hypot(q[0], q[1]) > .75 and not (q[1] < 0 and abs(q[0]) < .6)]
    for i, o in enumerate(goldbars(pts, 1.25)):
        w = rng.uniform(-.7, .7, 3); r0 = rng.uniform(0, 6, 3); v = rng.uniform(.28, .55); q0 = np.array(o.location)
        for f in range(int(fr(b0)) - 2, int(fr(b1)) + 3, 4): t = (f - fr(b0)) / 30; o.location = q0 + [.08 * math.sin(t + i), 0, -v * t]; o.rotation_euler = r0 + w * t; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    sparks(170, (-2.6, -2.2, -2.5), (2.6, 4, 3.5), b0, b1, up=.55, seed=5, r=.018, c='c8f4ff', s=1.6, drift=.10); A_((0, 2.5, 5), 0, 520, 'a8ecff', 1.4, (0, 0, 1)); A_((1.4, -3, 2.8), 0, 260, 'fff0dc', 1.0, (0, 0, 1.5)); A_((-2, -1.5, .2), 0, 60, 'ffb84a', 1.2, (0, 0, 1.1)); camera([(84, (.4, -3.0, 1.15), (0, 0, 1.45), 36), (92, (-.2, -5.0, .55), (0, 0, 1.25), 36)], b0, b1, punch=0, focus=(0, 0, 1.3), fstop=4, smooth=True)

a = ARGS; linear(); f0, f1 = int(round(fr(b0))), int(round(fr(b1))) - 1
print('BUILT', SHOT, round(time.time() - T0, 1), flush=True); os.makedirs(OUT, exist_ok=True); t = time.time(); n = 0
only = [int(x[2:]) for x in a if x.startswith('f=')]
for f in only or range(f0, f1 + 1, NTH):
    p = '%s/f%04d.png' % (OUT, f)
    if os.path.exists(p) and '--keep' in a: continue
    scn.frame_set(f); scn.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1
print('DONE', SHOT, n, 'frames', round((time.time() - t) / max(1, n), 2), 's each', flush=True)
