"""Raju film: Alluri Sitarama Raju, the forest fighters, their bows. Our own designs, not portraits."""
import math, numpy as np, bpy
import modern
from modern import suit, slick
from people import *
from people import P
from sets import link, obj, box
from mathutils import Vector
from udham import soldier, man, kid
from wild import bow, frame_, arrowmesh, arrow1, take
def beads(p, c='5a2410', r=.0105, drop=.20, w=.085):
    pts = [p.front(s * w * math.sin(math.pi * .5 * min(1, t * 1.6)) * (1 if t < .75 else (1 - t) / .25), p.nk[2] - .045 - drop * t, .012, p.tbvh) for s in (1, -1) for t in np.linspace(0, 1, 17)]; pts = [q for q in pts if q is not None]; v, f = balls(pts, [r] * len(pts), 9); p.add('beads', v, f, mat('bead' + c, c, .5, bump=.6, bscale=300), 'Spine2')
def quiver(p):
    a, b = np.array([-.16, .19, p.nk[2] + .02]), np.array([.10, .17, p.nk[2] - .48]); d = (b - a) / np.linalg.norm(b - a); x = np.cross(d, [0, 1, 0]); x /= np.linalg.norm(x); y = np.cross(d, x); m = mat('quiv', '5a2c14', .6, bump=.5, bscale=120, var=.2); v, f = lathe(lambda u, t: tuple(a + (b - a) * t + (x * math.cos(u) + y * math.sin(u)) * (.058 - .012 * t)), 20, 8, cap=True); p.add('quiv', v, f, m, 'Spine2')
    ps = [[a + x * .03 * math.cos(k * 1.05) + y * .03 * math.sin(k * 1.05) - d * q for q in (0, .10, .20)] for k in range(6)]; v, f = tubes(ps, [.006] * 6, 6); p.add('qa', v, f, mat('arwd', 'c89858', .6), 'Spine2'); v, f = tubes([[q[1], (q[1] + q[2]) / 2, q[2]] for q in ps], [np.array([.004, .020, .012])] * 6, 4); p.add('qf', v, f, mat('arfe', 'd82a18', .7, emit=.1), 'Spine2')
def raju(name='Raju', bow_=True, cape=True):
    """young holy man: saffron robe, long hair, beard, wooden beads"""
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .25, 'macrodetails/universal-male-young-maxmuscle-averageweight': .75, 'nose/nose-hump-incr': .2, 'nose/nose-scale-depth-incr': .2, 'chin/chin-prominent-incr': .4, 'head/head-oval': .4, 'eyes/l-eye-scale-incr': .75, 'eyes/r-eye-scale-incr': .75, 'cheek/l-cheek-bones-incr': .6, 'cheek/r-cheek-bones-incr': .6}, seed=36, skin='9a6038')
    p.robe(mat('rjr', 'e8680c', .65, sheen=.12, bump=.4, bscale=300, var=.10), mat('rjt', 'f0a828', .5), mat('rjs', 'a81c10', .6, bump=.35, bscale=260, var=.15), hem=.36, flare=.24, pleats=16, trousers=mat('rjp', 'c8500c', .7))
    p.brows('070403', thick=1.7, arch=.001); p.beard('070403', full=.9, chin=.050, side=.028, n=4200, rad=.0017); p.moustache('070403', curl=-.004, width=.046, thick=.0036, n=44); slick(p, '070403', n=2300, length=.26, volume=.020); modern.sideburns(p); p.tilak('d8201a'); beads(p); beads(p, '7a3214', .008, .30, .10)
    p.shoes('3a1c0c'); p.windy(); cape and p.cape(mat('rjcape', 'c23c08', .6, sheen=.1, bump=.2, bscale=220, var=.12), length=1.0); p.tips = bow(p) if bow_ else None; bow_ and quiver(p); p.build_skin(); return p
def tribal(name, i=0, lod=0, bow_=True):
    c = ('b8a47c', '7a3c1c', '4a5a34')[i % 3]; p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .5, 'macrodetails/universal-male-young-maxmuscle-averageweight': .5}, seed=30 + i, skin=('6a3e24', '7a4a2c', '5c3620')[i % 3], lod=lod)
    p.robe(mat('tr' + c, c, .85, bump=.5, bscale=200, var=.25), mat('trt', 'c83018', .7), mat('trs', '6a1c10', .7, bump=.3), hem=.56, flare=.18, trousers=mat('trp', '5a4630', .85)); p.brows(thick=1.4); slick(p, '070403', n=700, length=.09, volume=.02); i % 2 == 0 and p.moustache(n=22)
    rx, ry, cy = p.head_ring(p.ez + .055); v, f = tubes([[(math.cos(u) * (rx + .010), cy + math.sin(u) * (ry + .010), p.ez + .055) for u in np.linspace(0, 6.2832, 50)]], [.014], 8, flat=.45, up=[0, 0, 1]); p.add('hb', v, f, mat('hband', 'd82a10', .7, bump=.3), 'Head')
    if bow_:
        t, H = bow(p, s=.95); v, f = tubes([[t[0], (t[0] + t[1]) / 2, t[1]]], [.003], 4); p.add('bstr', v, f, mat('bstr', 'e8dcc0', .6), H); quiver(p)
    p.windy(); p.build_skin(); return p
def string_(p, pull, shots, F0, F1, Bt, scn, fly=26.0, BEAT=.534):
    """live bowstring and arrows: pull(beat) 0..1 follows the drawing hand; an arrow leaves the bow on every shot"""
    tips, H = p.tips; cyl = take(obj('bs', *tubes([[(0, 0, 0), (0, 0, 1)]], [.0032], 6, up=[0, 1, 0]), mat('bstr', 'e8dcc0', .6))); S_ = [link(bpy.data.objects.new('bs', cyl)) for _ in (0, 1)]; ms = arrowmesh(); N = arrow1(ms); A = [arrow1(ms) for _ in shots]; rel = {}
    def put(o, a, b, f): v = Vector(b) - Vector(a); o.location = a; o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler(); o.scale = (1, 1, v.length); [o.keyframe_insert(q, frame=f) for q in ('location', 'rotation_euler', 'scale')]
    def bone(n): pb = p.arm.pose.bones[P + n]; return p.arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()
    rc = Vector(p.palm('Right')); lc = Vector(p.palm('Left'))
    for f in range(F0, F1):
        scn.frame_set(f); b = Bt(f); L, R = bone('LeftHand'), bone('RightHand'); a, z = L @ Vector(tips[0]), L @ Vector(tips[1]); h, g = R @ rc, L @ lc; mid = (a + z) / 2; k = pull(b); q = min([b - s for s in shots if b >= s] + [9]); d = (g - (h if k > .5 else mid)).normalized(); m = mid.lerp(h, k) + d * (.05 * math.exp(-9 * q) * math.sin(60 * q)); put(S_[0], a, m, f); put(S_[1], z, m, f)
        N.location = m + d * .86 * 1.0; N.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); N.scale = (1.0 if k > .25 else 0,) * 3; [N.keyframe_insert(w, frame=f) for w in ('location', 'rotation_euler', 'scale')]
        for i, s in enumerate(shots):
            if b < s: rel[i] = (Vector(g), Vector(d)) if k > .8 else rel.get(i, (Vector(g), Vector(d)))
            t = (b - s) * BEAT; o = A[i]; g0, d0 = rel.get(i, (Vector(g), Vector(d))); o.location = g0 + d0 * (.8 + fly * max(0, t)); o.rotation_euler = d0.to_track_quat('Z', 'Y').to_euler(); o.scale = (1.0 if 0 <= t < 1.2 else 0,) * 3; [o.keyframe_insert(w, frame=f) for w in ('location', 'rotation_euler', 'scale')]
