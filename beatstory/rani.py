"""Rani Lakshmibai film: the Rani, her son, redcoats, cannon"""
import inspect, math, re, numpy as np
import pratap as PM, modern
from people import *
from people import P
from sets import obj, box, link
FEM = {'macrodetails/caucasian-male-young': 0, 'macrodetails/asian-male-young': 0, 'macrodetails/african-male-young': 0, 'macrodetails/universal-male-young-averagemuscle-averageweight': 0, 'macrodetails/universal-male-young-maxmuscle-averageweight': 0, 'macrodetails/caucasian-female-young': .6, 'macrodetails/asian-female-young': .2, 'macrodetails/african-female-young': .2, 'macrodetails/universal-female-young-averagemuscle-averageweight': 1, 'nose/nose-hump-incr': 0, 'nose/nose-scale-depth-incr': 0, 'chin/chin-prominent-incr': .1, 'head/head-square': 0, 'eyes/l-eye-scale-incr': .85, 'eyes/r-eye-scale-incr': .85, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5}
_s = inspect.getsource(PM.warrior); _s = '\n'.join(l for l in _s.split('\n') if "'scar'" not in l)
for a, b in (("p.moustache('070403', curl=.022, width=.060, thick=.0040, n=54); modern.sideburns(p, '070403', 620); ", "modern.slick(p, '070403', n=2400, length=.30, volume=.012); "), ("p.brows('070403', thick=2.0, arch=-.001)", "p.brows('070403', thick=1.0, arch=.006); _extra(p)"), ('.108 - .008 * k, .110 - .008 * k', '.092 - .008 * k, .096 - .008 * k'), ("p.sidelocks('070403', n=520, length=.10, thick=.0026); ", "p.necklaces(rows=((.080, .10, .0055),), pendant=False); "), ('def warrior', 'def _fem')):
    assert a in _s, a; _s = _s.replace(a, b)
_G = dict(vars(PM)); _G['_extra'] = lambda p: (mane(p), makeup(p)); exec(_s, _G)
def rani(name='Rani', helmet=False, cape=True, **k):
    return _G['_fem'](name, **{'cloth': '7a0a4a', 'motif': 'e8a02c', 'capec': 'e07808', 'plume': 'e07808', 'cape': cape, 'head': 'helmet' if helmet else 'turban', 'face': FEM, 'skin': 'a8683f', 'beard': 0, 'metal': 'b8c0d0', 'scale': 1.0, 'hem': .36, 'seed': 31, **k})
def mane(p, n=420, L=.44, seed=4, front=True, color='070403'):
    """long loose hair: falls behind the shoulders and over the front of both, follows the head at the top and the chest below"""
    rng = np.random.default_rng(seed); z0 = p.ez + .030; rx, ry, cy = p.head_ring(z0); B = p.s.bones; h, sp = B.index(P + 'Head'), B.index(P + 'Spine2'); ps, rs, ws = [], [], []; K = 14; tt = np.linspace(0, 1, K)
    for i in range(n):
        sx = 1 if i % 2 else -1; fr_ = front and i % 5 < 2; ph = rng.uniform(0, 6.28); l = L * rng.uniform(.75, 1.05) * (.80 if fr_ else 1); a = rng.uniform(-.10, .35) if fr_ else rng.uniform(.25, 1.55); x0, y0 = sx * math.cos(a) * (rx + .003), cy + math.sin(a) * (ry + .003); u = rng.uniform(0, 1)
        q = []
        for t in tt:
            d = l * t; k = sst(.06, .20, d)
            if fr_: x = x0 + sx * (.004 + .018 * u) * (1 - k) + (sx * (.070 + .050 * u) - x0) * k; y = y0 + (p.nk[1] - .105 - .050 * sst(.12, .32, d) - .02 * u - y0) * k
            else: x = x0 * (1 + .10 * sst(0, .08, d)) + (sx * .135 * rng.uniform(.98, 1.02) * (1 - a / 1.7) - x0 * .1) * k * .6; y = y0 + (p.nk[1] + .105 + .035 * u - y0) * k
            q.append((x + .010 * math.sin(ph + 9 * t) * t, y + .008 * math.cos(ph + 8 * t) * t, z0 - .01 - d))
        ps.append(q); rs.append(.0034 * rng.uniform(.6, 1.2) * (np.clip(tt * 9 + .4, 0, 1) * (1 - tt ** 5) + .05)); k = sst(.05, .22, l * tt); ws.append(np.repeat(k, 5))
    V, F = tubes(ps, rs, 5); k = np.concatenate(ws); w = np.zeros((len(V), len(B))); w[:, h] = 1 - k; w[:, sp] = k; p.add('mane', V, F, mat('hairs_' + color, color, rough=.42, spec=.45, sheen=.05), w)
def makeup(p):
    """dark kohl line above and below the eyes, a small nose ring"""
    ex = p.eyes['l'][0][0]; T = np.linspace(-1, 1, 13); L = []
    for s in (1, -1):
        for up in (1, -1):
            q = [p.front(s * (ex + .0175 * t + .003 * max(0, t)), p.ez + (.0095 * up if up > 0 else -.0085) * (1 - t * t) ** .7 + .004 * max(0, t) ** 2, .0010) for t in T]
            if all(v is not None for v in q): L.append(q)
    if L: v, f = tubes(L, [.0015 * np.sin(np.pi * np.linspace(.08, .92, 13)) ** .6] * len(L), 6); p.add('kohl', v, f, mat('kohl', '080404', .5), 'Head', expr=True)
def musket(p, S='Right'):
    """long gun with a bayonet, held upright like the spear"""
    c = p.palm(S); z = np.array(p.blade(S)); y = np.array(p.bdir[P + S + 'Hand']); y -= z * (y @ z); y /= np.linalg.norm(y); x = np.cross(y, z); H = S + 'Hand'; M = lambda q: c + np.asarray(q)[:, :1] * x + np.asarray(q)[:, 1:2] * y + np.asarray(q)[:, 2:3] * z
    wd, ir, st = mat('gunstock', '4a2412', .5, bump=.2), mat('iron', '1c1c22', .45, .8), mat('steel', 'f2f4f8', .28, .75, emit=.12)
    v, f = tubes([[(0, .05, -.62), (0, .03, -.40), (0, 0, -.12), (0, 0, .30), (0, 0, .62)]], [[.045, .036, .022, .019, .012]], 10); p.add('stock', M(v), f, wd, H); v, f = tubes([[(0, -.02, -.10), (0, -.02, .78)]], [.012], 10); p.add('gunb', M(v), f, ir, H); v, f = tubes([[(0, -.035, .74), (0, -.04, 1.12)]], [[.011, .0008]], 6); p.add('bayo', M(v), f, st, H)
def queen(name='Queen', robe='f0e6d8', veil='f6efe4', gold_=True):
    p = Person(name, {k: v for k, v in FEM.items()}, seed=31, skin='a8683f', lod=1); gold = mat('gold', 'f2b23c', .22, 1); p.robe(mat('q_' + robe, robe, .6, sheen=.08, bump=.3, bscale=400, var=.05, motif='e0a040', mscale=.05), gold, mat('sash_' + veil, veil, .55), hem=.10, flare=.34, pleats=24); p.brows('070403', thick=1.0, arch=.005); makeup(p); mane(p, 300, .40); modern.slick(p, '070403', n=1500, length=.24); p.tilak('d8201a'); p.earrings(); p.necklaces(rows=((.080, .10, .0055),), pendant=False)
    z0 = p.ez - .02; rx, ry, cy = p.head_ring(p.ez + .05)
    def veilf(u, t):
        a = (u / (2 * math.pi) - .5) * 2 * 2.0; k = 1 + .75 * max(0, t - .45) ** 1.2; zz = p.ez + .178 * math.cos(min(1, t / .45) * 1.571) - .62 * max(0, t - .45); q = math.sin(min(1, t / .45) * 1.571) ** .7; return (math.sin(a) * (rx + .040) * q * k, cy + .030 + math.cos(a) * (ry + .045) * q * k, zz)
    v, f = lathe(veilf, 48, 22); f = [x for x in f if abs(x[0] % 48 - x[1] % 48) < 2]; p.add('veil', v, f, mat('veil_' + veil, veil, .55, sheen=.1, var=.1), solid=.004); p.build_skin(); return p
def son(name='Son', s=.60):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': 1, 'eyes/l-eye-scale-incr': 1.0, 'eyes/r-eye-scale-incr': 1.0, 'head/head-round': .8}, seed=21, skin='b27446', head=1.50); gold = mat('gold', 'f2b23c', .22, 1)
    p.robe(mat('sonr', 'f4e8cc', .6, sheen=.08, bump=.25, bscale=500, motif='e08a2a', var=.03), gold, mat('sash_son', 'e07808', .5, bump=.3, bscale=260), hem=.48, flare=.26, trousers=mat('sont', 'e8dcc0', .7)); p.brows('0d0806', thick=.95); modern.slick(p, '0d0806', n=1700, length=.09, volume=.012)
    p.turban_round(mat('turb_son', 'c0145a', .5, sheen=.08, bump=.3, bscale=260, var=.15), gold); p.shoes('5a2414'); p.build_skin(); p.arm.scale = (s,) * 3; return p
def red(name, i=0, officer=False, kind='gun'):
    """a Company soldier: red coat, white cross belts, black cap"""
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .5, 'macrodetails/universal-male-young-maxmuscle-averageweight': .5}, seed=90 + i, skin=('d8a888', 'c89878', 'e0b090')[i % 3], lod=1 if officer else 0)
    p.robe(mat('redcoat', 'b00c14', .7, bump=.3, bscale=400, var=.08), mat('gold', 'f2b23c', .22, 1) if officer else mat('whitet', 'e8e4dc', .7), mat('rbelt', 'e8e4dc', .6), hem=.62, flare=.17, pleats=10, trousers=mat('rtrs', '20243a' if not officer else 'e8e4dc', .7)); p.brows('3a2414', thick=1.2)
    p.moustache('3a2414', curl=.010, width=.05, thick=.0028)
    for s in (1, -1):       # cross belts lie on the coat
        pts = [q for q in (p.front(s * (.13 - .25 * t), p.nk[2] - .06 - (p.nk[2] - .06 - p.wz) * t, .012, p.tbvh) for t in np.linspace(0, 1, 20)) if q is not None]
        if len(pts) > 6: v, f = tubes([pts], [.016], 8, flat=.35, up=[0, 1, 0]); p.add('belt', v, f, mat('beltw', 'f0ece4', .6), 'Spine1')
    z0 = p.ez + .040; rx, ry, cy = p.head_ring(z0); H = .17; blk = mat('shako', '0c0c12', .45)
    v, f = lathe(lambda u, t: (math.cos(u) * (rx + .014 + .010 * t), cy + math.sin(u) * (ry + .014 + .010 * t), z0 + H * t), 40, 10, cap=True); p.add('shako', v, f, blk, 'Head'); v, f = lathe(lambda u, t: (math.cos(u) * (rx + .024) * (1 - t), cy + math.sin(u) * (ry + .024) * (1 - t), z0 + H + .004), 40, 4); p.add('shakot', v, f, blk, 'Head')
    v, f = tubes([[(math.cos(u) * (rx + .02), cy + math.sin(u) * (ry + .02), z0 + .012) for u in np.linspace(0, 6.2832, 60)]], [.008], 8); p.add('shband', v, f, mat('gold', 'f2b23c', .22, 1), 'Head'); v, f = balls([(0, cy - ry - .024, z0 + .085)], [.026], 14); p.add('badge', v, f, mat('gold', 'f2b23c', .22, 1), 'Head')
    v, f = tubes([[(math.sin(a) * (rx + .02 + .03 * math.cos(a)), cy - math.cos(a) * (ry + .02 + .035), z0 + .004 - .012 * math.cos(a)) for a in np.linspace(-1.1, 1.1, 20)]], [.018], 8, flat=.3); p.add('peak', v, f, blk, 'Head')
    p.shoes('0a0a0c'); musket(p) if kind == 'gun' else kind and p.held('Right', kind); p.build_skin(); return p
def cannon(name='Cannon', s=1.0):
    """field gun facing -y; returns the empty that moves it and the muzzle point"""
    import bpy
    E = link(bpy.data.objects.new(name, None)); br = mat('bronze', '8a5a24', .28, .95, bump=.2, bscale=40); wd = mat('gunwood', '4a2c18', .7, bump=.5, bscale=60); ir = mat('iron', '1c1c22', .45, .8)
    def a(n, v, f, m): o = obj(n, v, f, m); o.parent = E; return o
    prof = [(0, .02), (.03, .10), (.06, .17), (.10, .175), (.16, .16), (.55, .135), (.90, .115), (.94, .15), (.97, .15), (1, .10), (1, .06), (.8, .06)]
    def barrel(u, t): k = t * (len(prof) - 1); i = min(int(k), len(prof) - 2); q = k - i; y = prof[i][0] + (prof[i + 1][0] - prof[i][0]) * q; r = prof[i][1] + (prof[i + 1][1] - prof[i][1]) * q; return (math.cos(u) * r, .7 - 1.9 * y, .82 + .12 * y + math.sin(u) * r)
    a('barrel', *lathe(barrel, 36, 60), br)
    for x in (-.52, .52):
        a('tyre', *tubes([[(x, math.cos(u) * .58, .60 + math.sin(u) * .58) for u in np.linspace(0, 6.2832, 60)]], [.045], 8), ir); a('hub', *balls([(x, 0, .60)], [.10], 14), br); a('spokes', *tubes([[(x, math.cos(u) * r, .60 + math.sin(u) * r) for r in (.05, .56)] for u in np.linspace(0, 6.2832, 12, endpoint=False)], [.026] * 12, 6), wd)
    a('axle', *tubes([[(-.6, 0, .60), (.6, 0, .60)]], [.05], 10), wd); a('trail', *tubes([[(x, .1, .66), (x * .5, 1.0, .40), (x * .3, 1.9, .06)] for x in (-.2, .2)], [.075] * 2, 8), wd); E.scale = (s,) * 3; return E, np.array([0, -1.2 * s, .95 * s])

HUG = {'LeftUpLeg': (.80, -.62, -.25), 'RightUpLeg': (-.80, -.62, -.25), 'LeftLeg': (.05, -.35, -1), 'RightLeg': (-.05, -.35, -1), 'LeftArm': (.42, -.85, -.10), 'RightArm': (-.42, -.85, -.10), 'LeftForeArm': (-.25, -.95, -.05), 'RightForeArm': (.25, -.95, -.05), 'fist': (.5, .5), 'Head': ('e', 4, 26, 0), 'robe': {'flare': -.6}}
def wrap(par, y, z, rx=.178, ry=.215, tilt=.12):
    """the cloth that ties the boy to her: two wide turns round both bodies and a knot in front"""
    ps = [[(math.cos(u) * rx * (1 + .02 * k), y + math.sin(u) * ry * (1 + .02 * k), z + k * .05 + tilt * math.sin(u) * (1 if k else -.4)) for u in np.linspace(0, 6.2832, 60)] for k in (0, 1, 2)]; m = mat('wrap', 'e07808', .55, sheen=.1, bump=.3, bscale=260, var=.15)
    V, F = tubes(ps, [.034] * 3, 10, flat=.45, up=[0, 0, 1]); o = obj('wrap', V, F, m); V, F = balls([(0, y - ry - .02, z + .03)], [.045], 14); k = obj('knot', V, F, m)
    for q in (o, k): q.parent = par
    return o, k
# sitting on the saddle, not in it: hips above the leather, thighs over the sides, shins down outside the cloth
RIDE = {**PM.RIDE, "LeftUpLeg": (.98, -.70, -.34), "RightUpLeg": (-.98, -.70, -.34), "LeftLeg": (.02, .16, -1), "RightLeg": (-.02, .16, -1), "LeftFoot": (.12, -1, -.05), "RightFoot": (-.12, -1, -.05), "LeftReach": (.10, -.44, .98, 1, .3, -.5)}
def mount(p, h, z=.93, y=.03): return PM.mount(p, h, z, y)
HUGR = {**HUG, 'LeftUpLeg': (.86, -.72, .02), 'RightUpLeg': (-.86, -.72, .02), 'LeftLeg': (.10, -.80, -.42), 'RightLeg': (-.10, -.80, -.42)}
def duo(h, mount_=None, **k):
    """the Rani on horseback with her son tied to her back; returns her, her root pose and a function that poses the boy"""
    p = rani(**{'sword': True, 'cape': False, **k}); r = mount(p, h); c = son(); c.arm.parent = p.seat; wrap(p.seat, r[1] + .10, r[2] + 1.12); root = (0, r[1] + .215, r[2] + .52, 0); return p, r, c, {**HUGR, 'root': root}
