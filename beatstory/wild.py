"""Outdoor and 1900s things shared by the Azad and Raju films: trees, forest, ferns, pistol, bow, train, police car, wanted posters"""
import math, numpy as np, bpy
from people import mat, tubes, balls, lathe, P
from sets import obj, box, link
def take(o): me = o.data; bpy.data.objects.remove(o); return me
_T = {}
def treemesh(seed=0, h=7.0, r=.42, leaves=5200, leafc='4a7a2a', bark='5a4030', spread=1.0, low=.42, size=.115):
    """one tree as (wood, leaves) meshes, made once and copied"""
    key = (seed, h, r, leaves, leafc, bark, spread, low)
    if key in _T: return _T[key]
    rng = np.random.default_rng(seed); ps, rs, tips = [], [], []; n = 14
    tr = [np.array([.10 * h * .12 * math.sin(2.2 * t + seed) * t, .08 * h * .12 * math.cos(1.7 * t + seed) * t, h * .72 * t]) for t in np.linspace(0, 1, n)]; ps.append(tr); rs.append(r * (1 - .62 * np.linspace(0, 1, n)) * (1 + .55 * np.exp(-np.linspace(0, 1, n) * 16)))
    for k in range(7): a = k * .9 + seed; ps.append([(math.cos(a) * r * (.5 + 1.9 * t), math.sin(a) * r * (.5 + 1.9 * t), .42 * (1 - t) ** 2 * r / .42 - .03) for t in np.linspace(0, 1, 7)]); rs.append(r * np.linspace(.42, .06, 7))
    def grow(p, d, L, rad, lv):
        q = [p]; d = d / np.linalg.norm(d)
        for i in range(6): d = d + rng.normal(0, .14, 3) + [0, 0, .05]; d /= np.linalg.norm(d); q.append(q[-1] + d * L / 6)
        ps.append(q); rs.append(np.linspace(rad, rad * .42, 7)); tips.append(q[-1]); tips.append(q[4])
        if lv:
            for j in range(3): a = rng.normal(0, .75, 3); grow(q[int(rng.integers(3, 7))], d + a, L * rng.uniform(.55, .75), rad * .5, lv - 1)
    for k in range(8): t = low + (1 - low) * k / 7; p = tr[min(n - 1, int(t * (n - 1)))]; a = 2.4 * k + seed; grow(p, np.array([math.cos(a), math.sin(a), rng.uniform(.25, .75)]), h * .30 * spread * rng.uniform(.8, 1.15) * (1.1 - .35 * (t - low)), r * .34, 1)
    grow(tr[-1], np.array([.1, 0, 1.]), h * .25, r * .36, 1)
    V, F = tubes(ps, rs, 10); V = np.array(V); V[:, :2] *= (1 + .05 * np.sin(9 * np.arctan2(V[:, 1], V[:, 0]) + 2 * V[:, 2]))[:, None]
    w = take(obj('wood', V, F, mat('bark' + bark, bark, .9, bump=1.0, bscale=14, var=.35)))
    T = np.array(tips); c = T[rng.integers(len(T), size=leaves)] + rng.normal(0, .085 * h * spread, (leaves, 3)) * [1, 1, .62]; a, b = rng.normal(size=(leaves, 3)), rng.normal(size=(leaves, 3)); a[:, 2] *= .45; a /= np.linalg.norm(a, axis=1)[:, None]; b -= a * (a * b).sum(1)[:, None]; b /= np.linalg.norm(b, axis=1)[:, None]; s = size * rng.uniform(.6, 1.3, (leaves, 1)); V = np.stack([c - a * s, c + b * s * .42, c + a * s, c - b * s * .42], 1).reshape(-1, 3); q = np.arange(leaves) * 4
    l = take(obj('leaves', V, np.stack([q, q + 1, q + 2, q + 3], 1).tolist(), mat('leaf' + leafc, leafc, .55, sheen=.2, var=.5, emit=.05), False)); _T[key] = (w, l); return w, l
def tree(place, x, y, z=0, s=1.0, yaw=0, **k): return [place(m, (x, y, z), yaw, s) for m in treemesh(**k)]
def forest(place, pts, seed=0, kinds=3, **k):
    rng = np.random.default_rng(seed)
    for x, y in pts: tree(place, x, y, 0, rng.uniform(.8, 1.35), rng.uniform(0, 360), seed=int(rng.integers(kinds)), **k)
def ferns(n, lo, hi, seed=0, c='3a6a2a', keep=None, s=1.0):
    """low jungle plants"""
    rng = np.random.default_rng(seed); ps, rs = [], []
    for i in range(n):
        x, y = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1])
        if keep and not keep(x, y): continue
        for k in range(8): a = k * .785 + rng.uniform(-.3, .3); L = s * rng.uniform(.35, .75); ps.append([(x + math.cos(a) * L * t, y + math.sin(a) * L * t, L * (1.25 * t - 1.05 * t * t)) for t in np.linspace(0, 1, 7)]); rs.append(.055 * s * np.sin(np.pi * np.linspace(.06, .98, 7)) ** .8)
    if ps: V, F = tubes(ps, rs, 5, flat=.12, up=[0, 0, 1]); obj('fern', V, F, mat('fern' + c, c, .6, sheen=.2, var=.4))
def frame_(p, S):
    c = p.palm(S); z = np.array(p.blade(S)); y = np.array(p.bdir[P + S + 'Hand']); y -= z * (y @ z); y /= np.linalg.norm(y); x = np.cross(y, z); return (lambda q: c + np.asarray(q, float)[:, :1] * x + np.asarray(q, float)[:, 1:2] * y + np.asarray(q, float)[:, 2:3] * z), S + 'Hand'
def bx(c, s): return [(c[0] + a * s[0] / 2, c[1] + b * s[1] / 2, c[2] + d * s[2] / 2) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def pistol(p, S='Right', flash_=True):
    """points where the hand points; returns the muzzle flash so it can be switched on per shot"""
    M, H = frame_(p, S); ir, gr = mat('gunm', '4a4e5a', .28, .95, emit=.03), mat('gung', '3a1c0e', .5, bump=.5, bscale=200)
    for c, s, m, n in (((0, .085, .062), (.026, .20, .034), ir, 'slide'), ((0, .06, .040), (.022, .13, .016), ir, 'frame'), ((0, .180, .079), (.004, .010, .008), ir, 'sight')): V, F = bx(c, s); p.add('pg' + n, M(V), F, m, H, shade=False)
    V, F = tubes([[(0, .012, .045), (0, -.004, -.01), (0, -.018, -.065)]], [[.022, .021, .024]], 10, flat=.75, up=[1, 0, 0]); p.add('pggrip', M(V), F, gr, H); V, F = tubes([[(0, .035 + .022 * math.cos(a), .022 + .020 * math.sin(a)) for a in np.linspace(-3.0, .6, 12)]], [.003], 6); p.add('pgtg', M(V), F, ir, H); V, F = tubes([[(0, .17, .064), (0, .215, .064)]], [.009], 10); p.add('pgb', M(V), F, ir, H)
    if not flash_: return []
    n = len(p.meshes); V, F = lathe(lambda u, t: (math.cos(u) * .062 * math.sin(math.pi * t ** .42) * (1 + .75 * math.cos(5 * u)), .22 + .30 * t, .064 + math.sin(u) * .062 * math.sin(math.pi * t ** .42) * (1 + .75 * math.cos(5 * u))), 40, 14); p.add('pgfl', M(V), F, glowm('mzl', 'ffd890', 22), H); return p.meshes[n:]
def glowm(n, c, e):
    import sets; return sets.glow(n, c, e)
def bullet(p, S='Left'):
    M, H = frame_(p, S); V, F = lathe(lambda u, t: (math.cos(u) * .0075 * (1 if t < .62 else math.sqrt(max(0, 1 - ((t - .62) / .38) ** 2))), .034 + math.sin(u) * .0075 * (1 if t < .62 else math.sqrt(max(0, 1 - ((t - .62) / .38) ** 2))), .048 + .05 * t), 18, 14, cap=True); p.add('bul', M(V), F, mat('brassb', 'f0b040', .18, 1, emit=.25), H)
def bow(p, S='Left', s=1.0):
    """long forest bow with its string drawn to rest; pull keys are done with bowstring()"""
    M, H = frame_(p, S); T = np.linspace(-1, 1, 33); V, F = tubes([[(0, .03 - .30 * s * t * t + .05 * max(0, abs(t) - .85), .80 * s * t) for t in T]], [.017 * (1 - .55 * np.abs(T)) + .003], 10, up=[0, 1, 0]); p.add('bow', M(V), F, mat('bowwood', '7a4420', .4, bump=.3, bscale=40, var=.25), H); V, F = tubes([[(0, .035, z) for z in (-.07, 0, .07)]], [.022], 10, up=[0, 1, 0]); p.add('bgrip', M(V), F, mat('bowgrip', 'b01a10', .7, bump=.5, bscale=200), H)
    return M([(0, .03 - .30 * s, .80 * s), (0, .03 - .30 * s, -.80 * s)]), H
def arrowmesh():
    """wooden arrow along +Z, tip at 0"""
    V, F = tubes([[(0, 0, z) for z in (-.86, -.4, -.05)]], [.0075], 8, up=[0, 1, 0]); a = obj('arw', V, F, mat('arwd', 'c89858', .6)); V, F = tubes([[(0, 0, -.07), (0, 0, -.045), (0, 0, .03)]], [np.array([.006, .022, .0006])], 4, up=[0, 1, 0]); t = obj('art', V, F, mat('jsteel', '8c96aa', .3, .9))
    v, f = [], []
    for k in range(3): c, s = math.cos(k * 2.094), math.sin(k * 2.094); n = len(v); v += [(c * .006, s * .006, -.84), (c * .038, s * .038, -.82), (c * .038, s * .038, -.72), (c * .006, s * .006, -.66)]; f.append((n, n + 1, n + 2, n + 3))
    e = obj('arf', v, f, mat('arfe', 'd82a18', .7, emit=.1), False); return [take(o) for o in (a, t, e)]
def arrow1(ms): E = link(bpy.data.objects.new('AR', None)); [setattr(link(bpy.data.objects.new('ar', m)), 'parent', E) for m in ms]; return E
def wheel(x, y, z, r, m, w=.10, spokes=10):
    os_ = [obj('wh', *tubes([[(x, y + r * math.cos(u), z + r * math.sin(u)) for u in np.linspace(0, 6.2832, 40)]], [w / 2], 8, up=[1, 0, 0]), m)]; E = link(bpy.data.objects.new('WH', None)); E.location = (x, y, z); V, F = tubes([[(x, y, z), (x, y + r * math.cos(a), z + r * math.sin(a))] for a in np.linspace(0, 6.2832, spokes, endpoint=False)], [.022 * r / .4] * spokes, 6); os_.append(obj('sp', V, F, m)); os_.append(obj('hub', *balls([(x, y, z)], [.16 * r + .03], 12), m))
    for o in os_: o.data.transform(__import__('mathutils').Matrix.Translation((-x, -y, -z))); o.parent = E
    return E
def car(c='1c2430'):
    """1930s police car facing -Y; returns its holder"""
    n0 = set(bpy.data.objects); m, k, g = mat('car' + c, c, .22, .3, spec=.8, coat=1), mat('tyre', '0e0e10', .8), mat('chrome', 'd8dce4', .12, 1)
    box((0, .35, .72), (1.45, 2.9, .50), m, .12); box((0, -1.15, .80), (.92, 1.35, .52), m, .16); box((0, .55, 1.28), (1.32, 1.75, .74), mat('cargl', '182028', .08, .2, spec=1), .10); box((0, .55, 1.66), (1.42, 1.95, .12), m, .06)
    [box((sx * .66, y, 1.28), (.09, .09, .76), m, .02) for sx in (-1, 1) for y in (-.32, .55, 1.42)]; box((0, -1.84, .80), (.66, .06, .50), g, .02); [box((x, -1.88, .80), (.02, .03, .46), k, 0) for x in np.linspace(-.28, .28, 9)]; box((0, -2.05, .46), (1.55, .08, .12), g, .03)
    for sx in (-1, 1):
        obj('hl', *balls([(sx * .55, -1.72, .95)], [.15], 20), g); obj('hb', *balls([(sx * .55, -1.80, .95)], [.115], 18), glowm('hbulb', 'fff0c8', 14)); V, F = tubes([[(sx * .78, y0 + .52 * math.cos(a), .42 + .50 * math.sin(a)) for a in np.linspace(.1, 3.04, 16)] for y0 in (-1.25, 1.25)], [.13] * 2, 10, flat=.5, up=[1, 0, 0]); obj('fend', V, F, m)
    W_ = [wheel(sx * .74, y, .40, .36, k, .15, 12) for sx in (-1, 1) for y in (-1.25, 1.25)]; E = link(bpy.data.objects.new('CAR', None)); [setattr(o, 'parent', E) for o in set(bpy.data.objects) - n0 if o.parent is None and o is not E]; return E, W_
def coach(L=9.0, c='5a1a16', lit='ffc070', door=None):
    """passenger coach along Y, centre 0, near side at -X"""
    m, k, r = mat('coach' + c, c, .35, .1, bump=.1), mat('under', '14141a', .6, .5), mat('croof', '3a3a42', .6); box((0, 0, 1.95), (2.5, L, 1.95), m, .06); box((0, 0, .86), (2.2, L - .4, .26), k, .02); V, F = tubes([[(0, -L / 2 - .1, 2.90), (0, L / 2 + .1, 2.90)]], [1.36], 24, flat=.30, up=[0, 0, 1]); obj('rf', V, F, r); [box((sx * 1.26, 0, z), (.03, L, .05), mat('gold', 'f2b23c', .22, 1), 0) for sx in (-1, 1) for z in (1.62, 2.72)]; box((-1.42, 0, .92), (.36, L - .6, .06), k, .01)
    for y in np.arange(-L / 2 + .8, L / 2 - .4, 1.15):
        for sx in (-1, 1):
            if door is not None and sx == -1 and abs(y - door) < .6: continue
            box((sx * 1.255, y, 2.18), (.03, .72, .74), glowm('cwin' + lit, lit, 3.2), 0)
    if door is not None: box((-1.262, door, 1.92), (.04, .86, 1.78), glowm('cdoor', 'ffb868', 2.4), 0); [box((-1.30, door + q * .50, 1.92), (.06, .06, 1.86), mat('gold', 'f2b23c', .22, 1), .01) for q in (-1, 1)]
    return [wheel(sx * .86, y, .46, .44, k, .12, 10) for sx in (-1, 1) for y in (-L / 2 + 1.0, -L / 2 + 2.1, L / 2 - 2.1, L / 2 - 1.0)]
def engine():
    """steam engine facing -Y, buffers at y = -4"""
    m, k, g, rd = mat('eng', '16201c', .30, .5, spec=.6), mat('under', '14141a', .6, .5), mat('gold', 'f2b23c', .22, 1), mat('engr', 'a01814', .4)
    along = lambda y0, y1, r, z, mt, n='bl': obj(n, *lathe(lambda u, t: (math.cos(u) * r, y0 + (y1 - y0) * t, z + math.sin(u) * r), 40, 6, cap=True), mt); along(-3.4, 1.6, .80, 2.05, m); along(-3.75, -3.35, .84, 2.05, k); obj('door', *lathe(lambda u, t: (math.cos(u) * .80 * t, -3.76 - .16 * (1 - t * t), 2.05 + math.sin(u) * .80 * t), 40, 8), k); [along(y, y + .07, .815, 2.05, g, 'band') for y in (-2.6, -1.4, -.2, 1.0)]
    obj('chim', *lathe(lambda u, t: (math.cos(u) * (.22 + .16 * max(0, t - .7) / .3), -3.0 + math.sin(u) * (.22 + .16 * max(0, t - .7) / .3), 2.75 + 1.0 * t), 30, 12), k); obj('dome', *lathe(lambda u, t: (math.cos(u) * .30 * math.cos(t * 1.5), -1.0 + math.sin(u) * .30 * math.cos(t * 1.5), 2.78 + .42 * math.sin(t * 1.5)), 30, 10), g); box((0, 2.35, 2.35), (2.35, 1.7, 2.2), m, .05); box((0, 2.3, 3.55), (2.6, 2.1, .14), k, .05); box((0, -.6, 1.12), (1.9, 6.4, .24), k, .02); box((0, -4.0, 1.05), (2.3, .16, .40), rd, .03); [obj('buf', *lathe(lambda u, t, sx=sx: (sx * .72 + math.cos(u) * .20 * t, -4.32, 1.05 + math.sin(u) * .20 * t), 20, 4), k) for sx in (-1, 1)]; obj('hlamp', *balls([(0, -3.95, 3.02)], [.26], 20), glowm('hbulb', 'fff0c8', 14)); box((-1.19, 2.35, 2.75), (.04, .8, .7), glowm('cwinffb060', 'ffb060', 4), 0); return [wheel(sx * .92, y, .74, .70, rd, .14, 14) for sx in (-1, 1) for y in (-1.9, -.3, 1.3)] + [wheel(sx * .92, -3.2, .42, .40, rd, .12, 10) for sx in (-1, 1)]
def words(tx, x, y, z, s, c, yaw=0, font=None, up=True):
    import os; cu = bpy.data.curves.new('tx', 'FONT'); cu.body = tx; cu.size = s; cu.align_x = 'CENTER'; cu.font = bpy.data.fonts.load(os.path.dirname(os.path.abspath(__file__)) + '/fonts/Anton-Regular.ttf', check_existing=True); cu.materials.append(mat('ink' + c, c, .9)); o = link(bpy.data.objects.new('tx', cu)); o.location = (x, y, z); o.rotation_euler = (math.pi / 2, 0, yaw); return o
def safe_act(act):
    """act() that lets relaxed hands blend into hands that hold something at an exact angle"""
    def f(p, keys, *a, **k):
        out = []
        for b, s in keys:
            s = dict(s)
            for S, x in (('LeftHand', .05), ('RightHand', -.05)):
                if any(S in q and q[S][0] == 'm' for _, q in keys) and (S not in s or s[S][0] != 'm'): h = s.get(S, (x, -.2, -1)); s[S] = ('m', *h, 0, -1, .1) if abs(h[1]) < .9 else ('m', *h, 0, 0, 1)
            out.append((b, s))
        return act(p, out, *a, **k)
    return f
