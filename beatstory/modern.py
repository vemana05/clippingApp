"""1970s-80s characters for the beat videos: suits, long leather coat, slicked long hair, aviators."""
import math, numpy as np, bpy
from mathutils.bvhtree import BVHTree
from people import Person, P, mat, tubes, balls, lathe, smooth, normals, sst

def suit(p, shirt, trousers, coat=None, trim=None, length=.95, open_=.085, collar=True, belt=True):
    """fitted shirt + trousers, and an open coat with lapels and a long tail that can blow in the wind"""
    a, z = p.b['groups']['helper-tights'][0]; v = p.s.v[a:z + 1]; W = p.s.W[a:z + 1]; F = [[i - a for i in f] for f, g in zip(p.b['f'], p.b['g']) if g == 'helper-tights']; B = p.s.bones
    wz = p.wz = p.s.joint('spine-4')[2] + .02; n = normals(v, F); armw = W[:, [i for i, k in enumerate(B) if 'Arm' in k or 'Hand' in k]].sum(1); handw = W[:, [i for i, k in enumerate(B) if 'Hand' in k]].sum(1)
    hp = np.minimum(np.linalg.norm(v - p.s.joint('l-hand'), axis=1), np.linalg.norm(v - p.s.joint('r-hand'), axis=1)); neckz = p.nk[2] - .028; gold = trim or mat('gold', 'f2b23c', .22, 1)
    sm = smooth(v, F, 5); vs = sm + n * .009; vee = lambda c: c[1] < p.nk[1] and c[2] > neckz - .15 and abs(c[0]) < .045 * sst(neckz - .15, neckz - .01, c[2]) + .004
    top = [f for f in F if v[f][:, 2].mean() > wz - .10 and hp[f].min() > .022 and handw[f].max() < .85 and p.nd(v[f].mean(0)) > .078 and not vee(vs[f].mean(0))]
    p.cloth_mesh('shirt', vs, top, W, shirt, .003); low = [f for f in F if .045 < v[f][:, 2].mean() < wz + .035]; p.cloth_mesh('trousers', smooth(v, F, 3) + n * .012, low, W, trousers, .003); p.tbvh = BVHTree.FromPolygons(vs.tolist(), [f for f in F if v[f][:, 2].mean() > wz - .10]); p.vs, p.vW = vs, W
    b = p.s.v[:13380]; Wb = p.s.W[:13380]; hw = Wb[:, [i for i, k in enumerate(B) if 'Hand' in k]].sum(1); hb = np.minimum(np.linalg.norm(b - p.s.joint('l-hand'), axis=1), np.linalg.norm(b - p.s.joint('r-hand'), axis=1)); hd = Wb[:, B.index(P + 'Head')] + Wb[:, B.index(P + 'Neck')]
    p.hide = (hw < .5) & (hb > .05) & (hd < .02) & (b[:, 2] < neckz - .17) | (b[:, 2] < .9)
    m = (np.abs(v[:, 2] - wz) < .03) & (np.abs(v[:, 0]) < .2) & (armw < .3); q = vs[m]; rx = (q[:, 0].max() - q[:, 0].min()) / 2; ry = (q[:, 1].max() - q[:, 1].min()) / 2; cy = (q[:, 1].max() + q[:, 1].min()) / 2; p.w = (rx, ry, cy)
    if belt:
        sv, sf = lathe(lambda u, t: (math.cos(u) * (rx + .012 + .004 * math.sin(math.pi * t)), cy + math.sin(u) * (ry + .012 + .004 * math.sin(math.pi * t)), wz - .055 + .042 * t), 90, 8); p.add('belt', sv, sf, mat('belt', '1a0f0a', .35, spec=.6), p._waistw(sv))
        V, G = tubes([[(.030 * math.cos(u) * (1 + .12 * math.cos(4 * u)), cy - ry - .020, wz - .034 + .024 * math.sin(u) * (1 + .12 * math.cos(4 * u))) for u in np.linspace(0, 2 * np.pi, 41)]], [.0055], 8); p.add('buckle', V, G, gold, p._waistw(V))
    if coat:
        half = lambda zz: open_ * (.55 + .45 * sst(neckz, neckz - .18, zz)) + .02 * sst(neckz - .18, wz, zz); cs = smooth(v, F, 7) + n * (.021 + .008 * sst(.3, .9, armw)[:, None]); ct = [f for f in F if v[f][:, 2].mean() > wz - .02 and hp[f].min() > .03 and handw[f].max() < .7 and p.nd(v[f].mean(0)) > .090 and not (cs[f].mean(0)[1] < p.nk[1] + .0 and abs(cs[f].mean(0)[0]) < half(cs[f].mean(0)[2]) and armw[f].mean() < .5)]
        E = {}      # straighten the cut edge down the chest
        for f in ct:
            for i in range(len(f)): k = tuple(sorted((f[i], f[(i + 1) % len(f)]))); E[k] = E.get(k, 0) + 1
        cb0 = BVHTree.FromPolygons(cs.tolist(), F); cs0 = cs.copy()
        for i in {q for k, c in E.items() if c == 1 for q in k}:
            c = cs0[i]
            if c[1] < p.nk[1] and abs(c[0]) < .16 and wz - .01 < c[2] < neckz + .01 and armw[i] < .5:
                h = p.front(math.copysign(half(c[2]) + .004, c[0]), c[2], 0, cb0)
                if h is not None: cs[i] = h
        p.cloth_mesh('coat', cs, ct, W, coat, .006); cb = cb0; R = lambda x, zz, o: p.front(x, zz, o, cb)
        gap = .52; H = length
        def sk(u, t):
            an = -math.pi / 2 + gap + (2 * math.pi - 2 * gap) * u; fl = sst(0, 1, t ** .8); r = 1 + .035 * t * math.sin(13 * an) + .02 * t * math.sin(5 * an + 1); return (math.cos(an) * (rx + .030 + .10 * fl) * r, cy + math.sin(an) * (ry + .030 + .11 * fl) * r, wz + .02 - H * t)
        nu, nv = 120, 30; V = np.array([sk(i / (nu - 1), j / (nv - 1)) for j in range(nv) for i in range(nu)]); G = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]; p.add('skirt_coat', V, G, coat, p._skirtw(V), solid=.007)
        for s in (0, 1):       # stitched front edges, lapels and collar
            e = V[(np.arange(nv) * nu) + (nu - 1) * s]; T, G = tubes([e], [.007], 8); p.add('hemtrim_c%d' % s, T, G, coat, p._skirtw(T)); sg = -1 if s == 0 else 1; lap = []; N = 26
            for i in range(N):
                t = i / (N - 1); zz = neckz - .015 - .27 * t; x0 = half(zz) + .002; w = .062 * math.sin(math.pi * min(1, .28 + t * .72)) ** .8 * (1 if t > .16 else .72)
                for k in range(6): h = R(sg * (x0 + w * k / 5), zz + .022 * k / 5, .010 + .006 * math.sin(math.pi * k / 5)); lap.append(h if h is not None else lap[-1])
            G = [(i * 6 + k, i * 6 + k + 1, i * 6 + k + 7, i * 6 + k + 6) for i in range(N - 1) for k in range(5)]; lap = np.array(lap); p.add('lapel%d' % s, lap, G, coat, p.near_cloth(lap, vs, W), solid=.006, sub=1)
            path = [R(sg * (half(zz) + .001), zz, .008) for zz in np.linspace(neckz - .28, wz - .01, 14)]; path = [q for q in path if q is not None]; T, G = tubes([path], [.006], 8); p.add('edge', T, G, coat, p.near_cloth(T, vs, W))
        def col(u, t): an = -math.pi / 2 + .62 + (2 * math.pi - 1.24) * u; c = p.nk + np.array([0, .016 - .012 * t, -.030 + .050 * t]); r = .082 + .012 * (1 - t) + .014 * t; return c + np.array([math.cos(an) * r, math.sin(an) * r * .95, .012 * math.sin(an) * 1.2])
        V = np.array([col(i / 49, j / 7) for j in range(8) for i in range(50)]); G = [(j * 50 + i, j * 50 + i + 1, (j + 1) * 50 + i + 1, (j + 1) * 50 + i) for j in range(7) for i in range(49)]; w_ = np.zeros((len(V), len(B))); w_[:, B.index(P + 'Spine2')] = 1; p.add('ccollar', V, G, coat, w_, solid=.008, sub=1)
        for x, zz in ((half(wz + .07) + .022, wz + .07), (half(wz + .16) + .022, wz + .16)): c = R(x, zz, .004); V, G = balls([c], [.010], 12); V = (V - c) * [1, .5, 1] + c; p.add('btn', V, G, gold, p.near_cloth(V, vs, W))
    if collar:
        for sg in (1, -1):     # pointed shirt collar
            pts = [(.010, -.004), (.060, .024), (.082, -.030), (.040, -.085)]; V = [p.front(sg * x, neckz + y, .016, p.tbvh) for x, y in pts]
            if all(q is not None for q in V): V = np.array(V); p.add('scol', V, [(0, 1, 2, 3)], shirt, p.near_cloth(V, vs, W), solid=.004)
    return p

def slick(p, color='070403', n=2100, length=.225, rad=.0026, volume=.017):
    """long hair combed straight back to the shoulders"""
    v = p.s.v[:13380]; hw = p.s.W[:13380, p.s.bones.index(P + 'Head')]; ex = p.eyes['l'][0][0]; hl = lambda x: p.ez + .078 - .010 * min(1, abs(x) / .05) - .85 * max(0, abs(x) - .052)
    ear = p.nk[1] - .02; tri = [f for f in p.bf if hw[f].min() > .6 and ((abs(v[f][:, 0].mean()) > .060 and ear - .042 < v[f][:, 1].mean() < ear + .004 and p.ez - .022 < v[f][:, 2].mean() < p.ez + .08) or (v[f][:, 1].mean() < ear and v[f][:, 2].mean() > hl(v[f][:, 0].mean())) or (v[f][:, 1].mean() >= ear and v[f][:, 2].mean() > p.ez - .035))]; side = lambda q: abs(q[0]) > .058 and q[1] < ear + .012 and q[2] < p.ez + .05
    A = np.array([np.linalg.norm(np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])) for f in tri]); A /= A.sum(); R, D, L, Q = [], [], [], []
    idx = np.unique([i for f in tri for i in f]); mp = {k: i for i, k in enumerate(idx)}; p.add('scalp', v[idx] + p.nb[idx] * .0012, [[mp[i] for i in f] for f in tri], mat('hair_' + color, color, rough=.38, spec=.6, sheen=.2), 'Head', expr=True, src=idx)
    B = p.bvh; ps, rs, src = [], [], []; K = 16; back = p.nk[1] + .045; rng = p.rng
    for k in rng.choice(len(tri), n, p=A):
        f = tri[k]; w = rng.dirichlet([1] * len(f)); q = w @ v[f]
        if side(q): continue
        Ln = (length + .15 * sst(back, p.eyes['l'][0][1], q[1])) * rng.uniform(.82, 1.08); h = volume * rng.uniform(.25, 1.0); st = Ln / (K - 1); path = []; free = False; ph = rng.uniform(0, 6.28); sx = np.sign(q[0]) or 1; d = np.array([0, 1., 0]); c = q.copy()
        for g in range(K):
            t = g / (K - 1); loc, nm, _, dist = B.find_nearest(c.tolist()); m = np.array(nm); surf = np.array(loc)
            if not free and (surf[2] < p.ez - .045): free = True          # leaves the head at the nape and hangs
            if not free: c = surf + m * (.0015 + h * math.sin(math.pi * min(.5, t * 2.2)) + .002)
            elif (c - surf) @ m < .010: c = surf + m * .010
            path.append(c.copy()); want = np.array([sx * .10, 1.0, -.25]) if c[1] < p.nk[1] - .01 else np.array([-c[0] * 1.5, .55 - 9 * max(0, c[1] - back), -1.0])
            if free: want = np.array([.10 * math.sin(ph), .10 + .22 * math.sin(ph + 7 * t) * t + .25 * max(0, t - .75), -1.0])
            elif want @ m > -2: want = want - m * (want @ m)
            want /= np.linalg.norm(want) + 1e-9; d = .35 * d + .65 * want; d /= np.linalg.norm(d); c = c + d * st
        ps.append(path); t = np.linspace(0, 1, K); rs.append(rad * rng.uniform(.6, 1.25) * (np.clip(t * 9 + .35, 0, 1) * (1 - t ** 5) + .05)); src.append(q)
    V, F = tubes(ps, rs, 5); p.add('slick', V, F, mat('hairs_' + color, color, rough=.42, spec=.45, sheen=.05), 'Head', expr=True, src=np.repeat(p.near(src), K * 5))

def sideburns(p, color='070403', n=420):
    v = p.s.v[:13380]; R, D, L, Q = [], [], [], []; ear = p.nk[1] - .02; idx = [i for i in range(13380) if abs(v[i][0]) > .056 and ear - .046 < v[i][1] < ear - .012 and p.ez - .040 < v[i][2] < p.ez + .06]
    for i in p.rng.choice(idx, n): R.append(v[i] + p.rng.normal(0, .002, 3) * [0, 1, 1] + p.nb[i] * .001); D.append([0, .35, -1]); L.append(p.rng.uniform(.014, .024)); Q.append(.0013)
    p.strands('sideb', R, D, L, Q, color, droop=0, k=5)

def aviators(p, lens='3a1c06', frame='f2b23c'):
    g = mat('gold_' + frame, frame, .2, 1); le = mat('lens' + lens, lens, .06, .55, spec=.9, coat=1); ex, y0 = p.eyes['l'][0][0], p.front(0, p.ez + .004)[1] - .004
    for s in (1, -1):
        c = np.array([s * (ex + .003), y0 - .003, p.ez - .006]); sh = lambda a, k=1: c + np.array([s * k * (.0300 * math.cos(a) + .0055 * math.cos(a) * math.sin(a) * 0 + .0045 * (1 - math.sin(a)) * .8), .010 * (k * math.cos(a)) ** 2 * .9 + (.008 * k * max(0, math.cos(a))), (.0215 if math.sin(a) > 0 else .0275) * k * math.sin(a) + (.004 * k * math.cos(a) if math.sin(a) < 0 else 0)])
        A = np.linspace(0, 2 * np.pi, 49); V, F = tubes([[sh(a) for a in A]], [.0016], 8); p.add('rim', V, F, g); V = np.array([c] + [sh(a, k) + [0, -.0035 * (1 - k * k), 0] for k in (.33, .66, 1) for a in A[:-1]]); F = [(0, 1 + (i + 1) % 48, 1 + i) for i in range(48)] + [(1 + 48 * r + i, 1 + 48 * r + (i + 1) % 48, 49 + 48 * r + (i + 1) % 48, 49 + 48 * r + i) for r in range(2) for i in range(48)]; V[0] -= [0, .0035, 0]; p.add('lens', V, F, le)
        e = sh(0.35); V, F = tubes([[e, e + [s * .006, .012, .001], [s * .088, p.nk[1] - .03, p.ez + .004]]], [.0015], 8); p.add('arm', V, F, g)
    for dz in (.012, -.001): V, F = tubes([[(x, y0 - .006 - .004 * (1 - (x / .018) ** 2), p.ez + dz) for x in np.linspace(-(ex - .028), ex - .028, 9)]], [.0014], 8); p.add('bridge', V, F, g)

def _boss(name='Boss', coatc='8a4a1c', shirtc='f3ead8', lod=1, glasses=False, beard=True, chain=True):
    """the hero of the gold mine film: our own design"""
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .15, 'macrodetails/universal-male-young-maxmuscle-averageweight': .85, 'nose/nose-hump-incr': .25, 'nose/nose-scale-horiz-incr': .2, 'chin/chin-prominent-incr': .45, 'eyes/l-eye-scale-incr': .6, 'eyes/r-eye-scale-incr': .6, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5, 'head/head-rectangular': .35}, seed=21, skin='b27446', lod=lod)
    suit(p, mat('shirt_' + shirtc, shirtc, .6, sheen=.1, bump=.15, bscale=500) if chain else mat('dirty_' + shirtc, shirtc, .85, bump=.5, bscale=14, var=.55), mat('btrouser', '1c1a22', .6, bump=.2), mat('leather_' + coatc, coatc, .46, bump=.5, bscale=45, var=.22, spec=.45) if coatc else None)
    p.brows('070403', thick=1.55, arch=.002); beard and (p.beard('070403', full=.6, chin=.055, side=.030, n=4600, rad=.0016), p.moustache('070403', curl=-.010, width=.043, thick=.0034, n=40)); slick(p); sideburns(p); p.shoes('1a100b')
    if not chain: p.windy(); p.finish = None; return p
    pts, last = [], None; zt = p.nk[2] - .05
    for t in np.linspace(-1, 1, 300):
        q = p.front(.062 * t, zt - .125 * (1 - abs(t) ** 2.2), .004, p.tbvh)
        if q is not None and (last is None or np.linalg.norm(q - last) > .0085): pts.append(q); last = q
    V, F = balls(pts, [.0052] * len(pts), 8); p.add('chain', V, F, mat('gold', 'f2b23c', .22, 1), p.near_cloth(V, p.vs, p.vW))
    if glasses: aviators(p)
    p.windy(); p.build_skin(); return p


class _B:
    """boss(...) gives the finished hero; boss.__wrapped__ stops before the skin so more can be added"""
    def __call__(s, *a, **k): return _boss(*a, **k)
    @staticmethod
    def __wrapped__(name, coatc, shirtc, lod, chain=False): return _boss(name, coatc, shirtc, lod, chain=chain)
boss = _B()

# ---------- the rest of the cast ----------
WORK = ('b0a080', '4a3c34')
def hold(p, S, kind):
    """extra things to hold: pick, club, greatsword"""
    c = p.palm(S); z = np.array(p.blade(S)); y = np.array(p.bdir[P + S + 'Hand']); y -= z * (y @ z); y /= np.linalg.norm(y); x = np.cross(y, z); M = lambda q: c + np.asarray(q)[:, :1] * x + np.asarray(q)[:, 1:2] * y + np.asarray(q)[:, 2:3] * z; H = S + 'Hand'; wood = mat('wood', '4b2a16', .5); st = mat('steel', 'f2f4f8', .28, .75, emit=.12); gold = mat('gold', 'f2b23c', .22, 1)
    if kind == 'pick':
        v, f = tubes([[(0, 0, q) for q in np.linspace(-.25, .62, 8)]], [.018], 8, up=[0, 1, 0]); p.add('shaft', M(v), f, wood, H); a = np.linspace(-1, 1, 17); v, f = tubes([[(0, .34 * t, .62 - .10 * t * t) for t in a]], [.026 * (1 - np.abs(a) ** 3) + .004], 8, up=[1, 0, 0]); p.add('pick', M(v), f, st, H)
    elif kind == 'club': v, f = tubes([[(0, 0, q) for q in np.linspace(-.12, .75, 9)]], [np.linspace(.016, .036, 9)], 10, up=[0, 1, 0]); p.add('club', M(v), f, wood, H)
    elif kind == 'great':
        V = []; n = 30
        for i in range(n): t = i / (n - 1); w = .060 * (1 - .15 * t) * (1 if t < .86 else max(.02, 1 - (t - .86) / .14)); V += [(0, -w, .10 + 1.25 * t), (.007, 0, .10 + 1.25 * t), (0, w, .10 + 1.25 * t), (-.007, 0, .10 + 1.25 * t)]
        p.add('blade', M(V), [(i * 4 + a, i * 4 + (a + 1) % 4, i * 4 + 4 + (a + 1) % 4, i * 4 + 4 + a) for i in range(n - 1) for a in range(4)], st, H, shade=False); v, f = tubes([[(0, 0, q) for q in np.linspace(-.24, .09, 8)]], [.017], 10, up=[0, 1, 0]); p.add('grip', M(v), f, mat('grip', '4a1410', .6), H); v, f = tubes([[(0, q, .09) for q in np.linspace(-.15, .15, 9)]], [.016], 10); p.add('guard', M(v), f, gold, H)

def rags(name='Rags', shirtc='74706c', hood=False, lod=1, tool=None):
    """the hero as a prisoner: dirty shirt, no coat, no glasses"""
    p = boss.__wrapped__(name, None, shirtc, lod, chain=False); tool and (p.held('Right', 'sword') if tool == 'sword' else hold(p, 'Right', tool)); hood and hoodie(p); p.build_skin(); return p

def hoodie(p, c='1a1418'):
    rx, ry, cy = p.head_ring(p.ez + .05); n0 = len(p.meshes)
    def f_(u, t): a = (u / (2 * math.pi) - .5) * 2 * 2.45; k = 1 + .75 * max(0, t - .45) ** 1.2; zz = p.ez + .165 * math.cos(min(1, t / .45) * 1.571) - .50 * max(0, t - .45); q = math.sin(min(1, t / .45) * 1.571) ** .7; fr = .035 * math.exp(-((abs(a) - 2.45) / .5) ** 2); return (math.sin(a) * (rx + .040) * q * k, cy + math.cos(a) * (ry + .040 + fr) * q * k - .012, zz)
    v, f = lathe(f_, 60, 22); f = [x for x in f if abs(x[0] % 60 - x[1] % 60) < 2]; p.add('hood', v, f, mat('hood' + c, c, .8, bump=.4, bscale=120), 'Head', solid=.006)

def fur(p, c='3a2a1e', n=900, z=.0, ln=.10):
    J = p.s.joint; a = (J('l-shoulder') + J('r-shoulder')) / 2; R, D, L, Q = [], [], [], []
    ps, rs = [], []
    for i in range(n):
        u = p.rng.uniform(0, 2 * np.pi); t = p.rng.random(); r = np.array([math.cos(u) * (.12 + .15 * t), math.sin(u) * (.10 + .07 * t) + .02, .065 - .075 * t]) + a + [0, .0, .045]; d = np.array([math.cos(u), math.sin(u) * .8, -.45]) + p.rng.normal(0, .25, 3); d /= np.linalg.norm(d); l = ln * p.rng.uniform(.6, 1.2); ps.append([r + d * l * q + np.array([0, 0, -.35 * l * q * q]) for q in np.linspace(0, 1, 5)]); rs.append(.0065 * np.array([.8, 1, .8, .5, .08]))
    v, f = tubes(ps, rs, 5); w = np.zeros((len(v), len(p.s.bones))); w[:, p.s.bones.index(P + 'Spine2')] = 1; p.add('fur', v, f, mat('fur' + c, c, .7, sheen=.3, var=.2), w)

BIG = {'macrodetails/universal-male-young-averagemuscle-averageweight': 0, 'macrodetails/universal-male-young-maxmuscle-averageweight': .35, 'macrodetails/universal-male-young-maxmuscle-maxweight': .65}
def garuda(name='Garuda', sword=True):
    p = Person(name, {**BIG, 'nose/nose-scale-horiz-incr': .6, 'chin/chin-prominent-incr': .5, 'head/head-square': .5}, seed=33, skin='8f5a36'); gold = mat('gold', 'f2b23c', .22, 1); p.robe(mat('gar', '17121a', .5, sheen=.1, bump=.3, bscale=300, motif='b8862c', var=.05, mscale=.07), gold, mat('sash_gar', '8c0f18', .5, bump=.3, bscale=260), trousers=mat('btrouser', '1c1a22', .6), hem=.12, flare=.36)
    p.brows('070403', thick=1.9, arch=.001); p.beard('070403', full=1, chin=.11, side=.035, n=3600, rad=.0019); p.moustache('070403', curl=-.012, width=.046, thick=.0036, n=40); slick(p, length=.26, volume=.03); p.shoes('1a100b'); p.tilak('c20a12'); p.necklaces(rows=((.085, .14, .009),), pendant=True); p.windy(); p.cape(mat('capegar', '6a0a12', .55, sheen=.1, var=.1), length=1.2); fur(p, '1c1512'); sword and p.held('Right'); p.build_skin(); p.arm.scale = (1.13,) * 3; return p

def adheera(name='Adheera'):
    p = Person(name, {**BIG, 'nose/nose-hump-incr': .5, 'nose/nose-scale-horiz-incr': .3, 'chin/chin-prominent-incr': .6, 'cheek/l-cheek-bones-incr': .8, 'cheek/r-cheek-bones-incr': .8}, seed=44, skin='a56c48'); st = mat('armour', '9aa2b4', .32, .85, bump=.2, bscale=40); p.robe(mat('adh', '3a2e2c', .6, bump=.5, bscale=60, var=.2), st, mat('sash_adh', '5a3a22', .5, bump=.4, bscale=80), trousers=mat('btrouser', '1c1a22', .6), hem=.34, flare=.32)
    p.brows('8a8078', thick=1.6, arch=.002); p.beard('b4aaa0', full=1, chin=.15, side=.030, n=3800, rad=.0018); p.moustache('b4aaa0', curl=-.016, width=.047, thick=.0034, n=40); slick(p, 'a89c90', length=.30, volume=.035); p.shoes('1a100b')
    for x in (-.03, 0, .03): V = [(x * (1 - .3 * t), p.front(0, p.lipz - .045)[1] - .012 - .02 * t, p.lipz - .06 - .20 * t) for t in np.linspace(0, 1, 14)]; v, f = tubes([V], [.009 * (1 + .35 * np.sin(np.linspace(0, 30, 14))) * np.linspace(1, .5, 14)], 8); p.add('braid', v, f, mat('hairs_a89c90', 'a89c90', .4), 'Head', expr=True)
    for s, S in ((1, 'Left'), (-1, 'Right')):
        c = p.s.joint(S[0].lower() + '-shoulder') + [s * .02, 0, .03]; v, f = lathe(lambda u, t: tuple(c + np.array([math.cos(u) * .115 * math.sin(t * 1.6), math.sin(u) * .115 * math.sin(t * 1.6), .10 * math.cos(t * 1.6)])), 28, 10); p.add('pauldron', v, f, st, S + 'Arm', solid=.006)
    p.windy(); p.cape(mat('capeadh', '2c2430', .6, sheen=.1, var=.15), length=1.2); fur(p, '8a7c6c', n=1100, ln=.13); hold(p, 'Right', 'great'); p.build_skin(); p.arm.scale = (1.15,) * 3; return p

def thug(name, i=0, kind='club', lod=0, uniform=None):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .3, 'macrodetails/universal-male-young-maxmuscle-averageweight': .7}, seed=90 + i, skin=['7a4a2e', '8f5a38', '6a3e26'][i % 3], lod=lod); c = uniform or ['1c1c24', '2a1a1c', '20242c'][i % 3]
    suit(p, mat('ts' + c, c, .6, bump=.2), mat('tt' + c, c, .65)); p.brows(thick=1.4)
    if uniform:      # peaked cap
        rx, ry, cy = p.head_ring(p.ez + .06); m = mat('ts' + c, c, .6); v, f = lathe(lambda u, t: (math.cos(u) * (rx + .010 + .030 * sst(.3, .7, t)) * (1 if t < .75 else (1 - t) * 4 + .001), cy + math.sin(u) * (ry + .010 + .030 * sst(.3, .7, t)) * (1 if t < .75 else (1 - t) * 4 + .001), p.ez + .060 + .075 * min(1, t / .75)), 40, 14); p.add('cap', v, f, m); v = [(math.sin(a) * (rx + .012 + k * .010), cy - math.cos(a) * (ry + .012 + k * .045 * math.cos(a)), p.ez + .062 - .020 * k) for k in (0, 1) for a in np.linspace(-1.1, 1.1, 20)]; p.add('visor', v, [(q, q + 1, q + 21, q + 20) for q in range(19)], mat('visor', '0c0a0c', .2), solid=.004); p.moustache(n=30); v, f = balls([p.front(0, p.ez + .082) + [0, -.034, .012]], [.012], 10); p.add('badge', v, f, mat('gold', 'f2b23c', .22, 1))
    else: p.beard(full=.5, chin=.05, side=.03, n=900, rad=.0023); p.turban_round(mat('tb' + c, '0e0c10', .7, bump=.3), mat('tb2', '5a0f14', .6))
    kind and (p.held('Right', kind) if kind in ('sword', 'spear') else hold(p, 'Right', kind)); p.shoes('140c08'); p.windy(); p.build_skin(); return p

def boy(name='Boy', shirtc='7a8a9a'):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': 1, 'eyes/l-eye-scale-incr': 1.0, 'eyes/r-eye-scale-incr': 1.0, 'head/head-round': .7}, seed=21, skin='b27446', head=1.52); suit(p, mat('bs' + shirtc, shirtc, .75, bump=.4, bscale=200, var=.2), mat('bt', '4a3a30', .75, bump=.4), belt=False); p.brows('0d0806', thick=1.0); slick(p, '0d0806', n=1700, length=.10, volume=.016); p.build_skin(); p.arm.scale = (.62,) * 3; return p

def lady(name, robe, sash_, seed=5, skin='9a6240'):
    p = Person(name, {'macrodetails/caucasian-male-young': 0, 'macrodetails/asian-male-young': 0, 'macrodetails/african-male-young': 0, 'macrodetails/universal-male-young-averagemuscle-averageweight': 0, 'macrodetails/caucasian-female-young': .6, 'macrodetails/asian-female-young': .2, 'macrodetails/african-female-young': .2, 'macrodetails/universal-female-young-averagemuscle-averageweight': 1, 'eyes/l-eye-scale-incr': .8, 'eyes/r-eye-scale-incr': .8}, seed=seed, skin=skin, lod=1)
    p.robe(mat('g_' + robe, robe, .7, sheen=.08, bump=.3, bscale=400, var=.12), mat('trim' + sash_, sash_, .6), mat('sash_' + sash_, sash_, .55), hem=.10, flare=.34, pleats=24); p.brows('0d0806', thick=.8); slick(p, '0d0806', n=2300, length=.36, volume=.012); p.build_skin(); return p
