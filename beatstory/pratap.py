"""The hero of the horse film, and riding helpers."""
import math, numpy as np
from mathutils import Vector, Matrix
from people import *
from people import P
import modern

def sun_disc(p, c, r, bone, f_, gold):
    """the sun of Mewar: a face-less gold sun with wavy rays laid on surface f_(x, z, off)"""
    rays = []; n = 20
    v, f = lathe(lambda u, t: tuple(f_(c[0] + math.cos(u) * r * .52 * (1 - t), c[1] + math.sin(u) * r * .52 * (1 - t), .006 + .016 * math.sin(t * 1.57))), 40, 8); p.add('sun', v, f, gold, bone)
    for i in range(n): a = 6.2832 * i / n; L = r * (1 if i % 2 == 0 else .78); rays.append([f_(c[0] + math.cos(a + .10 * math.sin(q * 6)) * (r * .55 + (L - r * .55) * q), c[1] + math.sin(a + .10 * math.sin(q * 6)) * (r * .55 + (L - r * .55) * q), .010) for q in np.linspace(0, 1, 7)])
    v, f = tubes(rays, [np.array([1, .95, .85, .7, .5, .3, .06]) * r * .085] * n, 6, up=[0, 1, 0]); p.add('rays', v, f, gold, bone)

def pratap(name='Pratap', cape=True, lod=1, hem=.46, spear=False, sword=False, shield=True):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .15, 'macrodetails/universal-male-young-maxmuscle-averageweight': .85, 'nose/nose-hump-incr': .35, 'nose/nose-scale-depth-incr': .25, 'chin/chin-prominent-incr': .5, 'head/head-square': .35, 'eyes/l-eye-scale-incr': .7, 'eyes/r-eye-scale-incr': .7, 'cheek/l-cheek-bones-incr': .55, 'cheek/r-cheek-bones-incr': .55}, seed=17, skin='a8673e', lod=lod)
    gold = mat('gold', 'f2b23c', .22, 1); steel = mat('plate', '8c96aa', .26, .92, bump=.12, bscale=30); mail = mat('mail', '5a6274', .42, .85, bump=1.0, bscale=520)
    p.robe(mat('ivory_r', 'efe2c6', .6, sheen=.08, bump=.25, bscale=500, motif='d8942a', var=.03), gold, mat('sash_crim', 'a00c1c', .5, sheen=.08, bump=.3, bscale=260, var=.15), hem=hem, flare=.31, trousers=mat('ptrouser', '8a0e1a', .6, sheen=.2))
    vs, W = p.vs, p.vW; tb = p.tbvh; F = lambda x, z, off=.0: p.front(x, z, off, tb)
    # polished chest plate, shaped to the body, with the sun of Mewar
    zt, zb = p.nk[2] - .100, p.wz + .055; nu, nv = 30, 26; V = []
    for j in range(nv):
        t = j / (nv - 1); z = zt + (zb - zt) * t; w = .118 + .030 * math.sin(math.pi * min(1, t * 1.15)) - .010 * t; w *= 1 - .55 * max(0, 1 - t / .16) ** 2
        for i in range(nu): x = -w + 2 * w * i / (nu - 1); q = F(x, z, .013); V.append(q if q is not None else np.array([x, -.1, z]))
    G = np.array(V).reshape(nv, nu, 3)
    for _ in range(3): G[1:-1, 1:-1] = .4 * G[1:-1, 1:-1] + .15 * (G[2:, 1:-1] + G[:-2, 1:-1] + G[1:-1, 2:] + G[1:-1, :-2])
    f = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]; V = G.reshape(-1, 3); Wc = lambda q: np.tile(np.eye(len(p.s.bones))[p.s.bones.index(P + 'Spine2')] * .75 + np.eye(len(p.s.bones))[p.s.bones.index(P + 'Spine1')] * .25, (len(q), 1))
    p.add('plate', V, f, steel, Wc(V), solid=.007); e = [*G[0], *G[1:, -1], *G[-1][::-1][1:], *G[::-1][1:, 0]]; v, f = tubes([e], [.0065], 8); p.add('platee', v, f, gold, Wc(v)); from mathutils.bvhtree import BVHTree; pb = BVHTree.FromPolygons(V.tolist(), [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)])
    fs = lambda x, z, off: (lambda q: np.array(q[0]) + [0, -off - .008, 0] if q[0] else np.array([x, -.15, z]))(pb.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))); sun_disc(p, (0, zt - .085), .066, 'Spine2', fs, gold)
    for s, S in ((1, 'Left'), (-1, 'Right')):      # layered shoulder plates and forearm guards
        c = p.s.joint(S[0].lower() + '-shoulder') + [s * .018, 0, .018]
        for k in range(3): v, f = lathe(lambda u, t: tuple(c + np.array([s * (.040 * k) + math.cos(u) * (.088 - .006 * k) * math.sin(t * 1.5), math.sin(u) * (.092 - .006 * k) * math.sin(t * 1.5), -.040 * k + .075 * math.cos(t * 1.5)])), 28, 9); p.add('pauld', v, f, steel, S + 'Arm', solid=.005); v, f = tubes([[c + [s * (.040 * k) + math.cos(u) * (.090 - .006 * k), math.sin(u) * (.094 - .006 * k), -.040 * k + .006] for u in np.linspace(0, 6.284, 40)]], [.0045], 8); p.add('pauldg', v, f, gold, S + 'Arm')
        el, h = p.s.joint(S[0].lower() + '-elbow'), p.s.joint(S[0].lower() + '-hand'); d = (h - el) / np.linalg.norm(h - el); a1 = np.cross(d, [0, 0, 1]); a1 /= np.linalg.norm(a1); a2 = np.cross(d, a1); L = np.linalg.norm(h - el); v, f = lathe(lambda u, t: tuple(el + d * L * (.22 + .62 * t) + (a1 * math.cos(u) + a2 * math.sin(u)) * (.060 - .012 * t)), 28, 8); p.add('vamb', v, f, steel, S + 'ForeArm', solid=.004)
        for t in (0, 1): v, f = tubes([[el + d * L * (.22 + .62 * t) + (a1 * math.cos(u) + a2 * math.sin(u)) * (.063 - .012 * t) for u in np.linspace(0, 6.284, 36)]], [.0055], 8); p.add('vambg', v, f, gold, S + 'ForeArm')
    p.necklaces(rows=((.080, .10, .0055),), pendant=False); p.earrings(); p.brows('0a0604', thick=1.5, arch=.001); p.moustache('0a0604', curl=.026, width=.058, thick=.0034, n=44); modern.sideburns(p, '0a0604', 620); p.sidelocks('0a0604', n=420, length=.075, thick=.0024); p.tilak('d8201a'); p.shoes('4a1a10')
    p.turban_royal(mat('turban_crim', 'b00f20', .5, sheen=.08, bump=.3, bscale=260, var=.16), mat('turban_gold', 'f0b030', .35, .25, bump=.3, bscale=300)); p.windy()
    if cape: p.cape(mat('cape_crim', 'a80e1e', .55, sheen=.1, bump=.2, bscale=220, var=.10), length=1.0)
    if spear: p.held('Right', 'spear')
    if sword: p.held('Right')
    p.build_skin(); return p

def helmet(p, gold, steel, mail, plume='8a0c14', spike=True, nasal=True, cheek=True):
    """steel war helmet: ribbed dome, gold brow band, spike, nose bar, mail curtain, two plumes"""
    z0 = p.ez + .048; rx, ry, cy = p.head_ring(z0); rx += .020; ry += .022; H = .150
    def dome(u, t): a = t * 1.5708; r = math.cos(a) ** .75 * (1 + .012 * math.cos(16 * u) * math.sin(2 * a)); return (math.cos(u) * rx * r, cy + math.sin(u) * ry * r, z0 + H * math.sin(a) ** .92)
    v, f = lathe(dome, 96, 26, cap=True); p.add('dome', v, f, steel, 'Head')
    ring = lambda z, o, r, m: p.add('band', *tubes([[(math.cos(u) * (rx + o), cy + math.sin(u) * (ry + o), z) for u in np.linspace(0, 6.2832, 80)]], [r], 10, flat=1.6), m, 'Head'); ring(z0 + .012, .004, .0085, gold); ring(z0 + .040, .001, .0045, gold)
    v, f = tubes([[dome(u, t) for t in np.linspace(.12, .93, 12)] for u in np.linspace(0, 6.2832, 8, endpoint=False)], [.0042] * 8, 6); p.add('ribs', v, f, gold, 'Head')
    if spike: T = np.linspace(0, 1, 18); v, f = tubes([[(0, cy, z0 + H - .012 + .165 * t) for t in T]], [.020 * (1 - T) ** .9 + .012 * np.exp(-((T - .18) / .07) ** 2) + .0006], 14, up=[0, 1, 0]); p.add('hspike', v, f, gold, 'Head')
    y = cy - ry - .010
    if nasal: v, f = tubes([[(0, y - .002, z0 + .062), (0, y - .008, z0 + .02), (0, y - .016, z0 - .030), (0, y - .026, z0 - .068)]], [[.010, .011, .009, .015]], 10, flat=.35, up=[0, 1, 0]); p.add('nasal', v, f, gold, 'Head')
    v, f = lathe(lambda u, t: (math.cos(u) * .030 * (1 - t), y - .004 - .012 * math.sin(t * 1.57), z0 + .074 + math.sin(u) * .030 * (1 - t)), 28, 8); p.add('hsun', v, f, gold, 'Head'); ps = [[(math.cos(a) * (.030 + .026 * w), y + .004 + .014 * w, z0 + .074 + math.sin(a) * (.030 + .026 * w)) for w in np.linspace(0, 1, 5)] for a in np.linspace(0, 6.283, 14, endpoint=False)]; v, f = tubes(ps, [np.linspace(.0048, .0004, 5)] * 14, 6, up=[0, 1, 0]); p.add('hrays', v, f, gold, 'Head')
    if cheek:
        nu = 72; V = []; nv = 16; g = .62
        for j in range(nv):
            t = j / (nv - 1); o = .004 + .016 * t + .020 * max(0, t - .55)
            for i in range(nu): a = -math.pi / 2 + g + (2 * math.pi - 2 * g) * i / (nu - 1); fr = min(1, min(i, nu - 1 - i) / 9); L = .085 + .085 * fr; V.append((math.cos(a) * (rx + o), cy + math.sin(a) * (ry + o), z0 + .008 - L * t - .006 * abs(math.sin(9 * a)) * t))
        w = np.zeros((len(V), len(p.s.bones))); k = np.repeat(np.linspace(0, 1, nv), nu); w[:, p.s.bones.index(P + 'Head')] = 1 - .25 * k; w[:, p.s.bones.index(P + 'Neck')] = .25 * k; p.add('avent', V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], mail, w, solid=.004); v, f = tubes([V[-nu:]], [.004], 6); p.add('aventg', v, f, gold, w[-nu:].repeat(6, 0))
    if plume:
        ps = []
        for s in (1, -1):
            b = np.array([s * (rx * .80), cy - ry * .55, z0 + .065])
            for q in p.rng.normal(0, .30, 46): ps.append([b + [s * (.020 * w + .035 * w * w) + .05 * q * w ** 1.4, .10 * w * w + .03 * abs(q) * w, .235 * w - .10 * w ** 2.4] for w in np.linspace(0, 1, 9)])
        v, f = tubes(ps, [.0042 * np.array([.8, 1, 1.1, 1.2, 1.2, 1.1, .9, .6, .1])] * len(ps), 4); p.add('hplume', v, f, mat('plume' + plume, plume, .7), 'Head')

def warrior(name='Pratap', cloth='4a0a14', motif='c8902c', capec='7a0a14', plume='8a0c14', cape=True, lod=1, hem=.40, spear=False, sword=False, head='helmet', seed=17, skin='965a34', face=None, beard=.55, sun=True, scale=1.06, eyes=None, metal='7c869c', gems=True):
    """battle version: dark coat, heavy plate and mail, war helmet, scar"""
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': 0, 'macrodetails/universal-male-young-maxmuscle-averageweight': 1.0, 'nose/nose-hump-incr': .45, 'nose/nose-scale-depth-incr': .25, 'chin/chin-prominent-incr': .75, 'head/head-square': .6, 'eyes/l-eye-scale-incr': .25, 'eyes/r-eye-scale-incr': .25, 'cheek/l-cheek-bones-incr': .9, 'cheek/r-cheek-bones-incr': .9, **(face or {})}, seed=seed, skin=skin, lod=lod)
    gold = mat('gold', 'f2b23c', .22, 1); steel = mat('plate' + metal, metal, .30, .92, bump=.35, bscale=26, var=.15); mail = mat('mail', '4a5060', .42, .85, bump=1.0, bscale=520)
    p.robe(mat('wrobe' + cloth, cloth, .6, sheen=.05, bump=.3, bscale=400, motif=motif, var=.08, mscale=.06), gold, mat('sash_w' + capec, capec, .5, bump=.3, bscale=260, var=.15), hem=hem, flare=.27, pleats=14, trousers=mat('wtrouser', '1a1216', .6))
    tb = p.tbvh; F = lambda x, z, off=.0: p.front(x, z, off, tb); from mathutils.bvhtree import BVHTree; B = p.s.bones
    wt = lambda q, a='Spine2', b='Spine1', k=.75: np.tile(np.eye(len(B))[B.index(P + a)] * k + np.eye(len(B))[B.index(P + b)] * (1 - k), (len(q), 1))
    def panel(zt, zb, w0, w1, off, W, nm, m=steel, bulge=.0):
        nu, nv = 30, 18; V = []
        for j in range(nv):
            t = j / (nv - 1); z = zt + (zb - zt) * t; w = w0 + (w1 - w0) * t
            for i in range(nu): x = -w + 2 * w * i / (nu - 1); q = F(x, z, off + bulge * math.sin(math.pi * t)); V.append(q if q is not None else (V[-1] if V else np.array([x, -.1, z])))
        G = np.array(V, float).reshape(nv, nu, 3)
        for _ in range(4): G[1:-1, 1:-1] = .4 * G[1:-1, 1:-1] + .15 * (G[2:, 1:-1] + G[:-2, 1:-1] + G[1:-1, 2:] + G[1:-1, :-2])
        f = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]; V = G.reshape(-1, 3); p.add(nm, V, f, m, W(V), solid=.007); e = [*G[0], *G[1:, -1], *G[-1][::-1][1:], *G[::-1][1:, 0]]; v, g = tubes([e], [.006], 8); p.add(nm + 'e', v, g, gold, W(v)); return BVHTree.FromPolygons(V.tolist(), f)
    zt = p.nk[2] - .092; zb = p.wz + .045; H = zt - zb; pb = panel(zt, zb + .36 * H, .112, .148, .016, wt, 'plate', bulge=.008)
    for k in range(3): z = zb + .36 * H - k * .12 * H; panel(z + .012, z - .13 * H, .142 - .008 * k, .138 - .008 * k, .014 - .002 * k, lambda q: wt(q, 'Spine1', 'Spine', .5), 'lame%d' % k)
    fs = lambda x, z, off: (lambda q: np.array(q[0]) + [0, -off - .008, 0] if q[0] else np.array([x, -.15, z]))(pb.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))); sun and sun_disc(p, (0, zt - .100), .076, 'Spine2', fs, gold)
    for s, S in ((1, 'Left'), (-1, 'Right')):      # big layered shoulders with spikes, full mail arms, gauntlets
        c = p.s.joint(S[0].lower() + '-shoulder') + [s * .022, 0, .024]
        for k in range(4):
            R1, R2 = .108 - .008 * k, .110 - .008 * k; dome = lambda u, t: tuple(c + np.array([s * (.040 * k) + math.cos(u) * R1 * math.sin(t * 1.5), math.sin(u) * R2 * math.sin(t * 1.5), -.040 * k + .088 * math.cos(t * 1.5)])); v, f = lathe(dome, 32, 9); p.add('pauld', v, f, steel, S + 'Arm', solid=.005); v, f = tubes([[c + [s * (.040 * k) + math.cos(u) * (R1 + .002), math.sin(u) * (R2 + .002), -.040 * k + .006] for u in np.linspace(0, 6.284, 44)]], [.0052], 8); p.add('pauldg', v, f, gold, S + 'Arm')
        ps = [[c + np.array([s * (.03 + .10 * w * math.cos(a)), .05 * math.sin(a) * w, .080 + .085 * w - .03 * abs(a)]) for w in np.linspace(0, 1, 5)] for a in (-.9, 0, .9)]; v, f = tubes(ps, [np.array([.013, .011, .008, .005, .0004])] * 3, 8, up=[0, 1, 0]); p.add('pspk', v, f, gold, S + 'Arm')
        el, h = p.s.joint(S[0].lower() + '-elbow'), p.s.joint(S[0].lower() + '-hand'); sh = p.s.joint(S[0].lower() + '-shoulder')
        def tube(a, b, r0, r1, m, bn, nm, fl=0.0):
            d = (b - a) / np.linalg.norm(b - a); a1 = np.cross(d, [0, 0, 1]); a1 /= np.linalg.norm(a1); a2 = np.cross(d, a1); v, f = lathe(lambda u, t: tuple(a + (b - a) * t + (a1 * math.cos(u) + a2 * math.sin(u)) * (r0 + (r1 - r0) * t + fl * max(0, t - .8) * 5)), 30, 10); p.add(nm, v, f, m, bn, solid=.004)
            for t in (0, 1): v, f = tubes([[a + (b - a) * t + (a1 * math.cos(u) + a2 * math.sin(u)) * (r0 + (r1 - r0) * t + (fl if t else 0) + .003) for u in np.linspace(0, 6.284, 36)]], [.005], 8); p.add(nm + 'g', v, f, gold, bn)
        tube(sh + (el - sh) * .52, sh + (el - sh) * .93, .068, .060, mail, S + 'Arm', 'sleeve'); tube(el + (h - el) * .10, el + (h - el) * .92, .064, .046, steel, S + 'ForeArm', 'vamb'); v, f = balls([el + (h - el) * .02], [.050], 14); p.add('elbow', v, f, steel, S + 'ForeArm')
    p.brows('070403', thick=2.0, arch=-.001); p.moustache('070403', curl=.022, width=.060, thick=.0040, n=54); modern.sideburns(p, '070403', 620); beard and p.beard('070403', full=beard, chin=.022, side=.012, n=2600, rad=.0016); p.tilak('d8201a')
    a = [p.front(-.030 - .010 * t, p.ez + .034 - .075 * t, .0008) for t in np.linspace(0, 1, 12)]; v, f = tubes([a], [.0019 * np.sin(np.pi * np.linspace(.08, .92, 12))], 6); p.add('scar', v, f, mat('scar', '5a2418', .5), 'Head', expr=True)
    if eyes: v, f = balls([p.front(s * p.eyes['l'][0][0], p.ez, .0016) for s in (1, -1)], [.0062, .0062], 12); p.add('eglow', v, f, mat('eglow' + eyes, eyes, .2, emit=14), 'Head')
    p.shoes('120c0a')
    if head == 'helmet': helmet(p, gold, steel, mail, plume)
    else: p.sidelocks('070403', n=520, length=.10, thick=.0026); p.turban_royal(mat('turb' + capec, capec, .5, sheen=.05, bump=.3, bscale=260, var=.16), mat('turban_gold', 'f0b030', .35, .25, bump=.3, bscale=300)); p.earrings()
    p.windy(); cape and p.cape(mat('wcape' + capec, capec, .6, sheen=.05, bump=.2, bscale=220, var=.15), length=1.12); spear and p.held('Right', 'spear'); sword and p.held('Right'); p.build_skin(); p.arm.scale = (scale,) * 3; return p

RIDE = {'LeftUpLeg': (.80, -.55, -.40), 'RightUpLeg': (-.80, -.55, -.40), 'LeftLeg': (-.05, .22, -1), 'RightLeg': (.05, .22, -1), 'LeftFoot': (.15, -1, -.15), 'RightFoot': (-.15, -1, -.15), 'LeftReach': (.10, -.42, 1.10, 1, .3, -.5), 'LeftHand': (-.3, -1, .1), 'fist': (.85, 1.1), 'RightArm': (-.55, -.05, -.85), 'RightForeArm': (-.25, -.8, -.4), 'robe': {'flare': -.9}}
def mount(p, h, z=.62, y=-.04):
    """put a person on the animal's back; returns the root to use in poses"""
    e = h.seat(); e.scale = (1 / h.scale,) * 3; p.arm.parent = e; p.seat = e; return (0, y * h.scale, z * h.scale, 0)
