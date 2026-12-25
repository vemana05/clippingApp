"""Udham Singh film: people and props. Udham is our own design, not a portrait."""
import math, numpy as np, bpy
import modern
from modern import suit, slick
from people import *
from people import P
from sets import obj, box, link
from rani import musket, makeup, FEM
FACE = {'nose/nose-hump-incr': .3, 'chin/chin-prominent-incr': .4, 'head/head-rectangular': .3, 'eyes/l-eye-scale-incr': .7, 'eyes/r-eye-scale-incr': .7, 'cheek/l-cheek-bones-incr': .5, 'cheek/r-cheek-bones-incr': .5}
def hat(p, c='1c1a20', band='0a0a0c'):
    z0 = p.ez + .050; rx, ry, cy = p.head_ring(z0); m = mat('hat' + c, c, .75, sheen=.2, bump=.3, bscale=300)
    v, f = lathe(lambda u, t: (math.cos(u) * (rx + .014 - .016 * t) * (1 if t < .85 else 1 - ((t - .85) / .15) ** 2 * .98), cy + math.sin(u) * (ry + .014 - .010 * t) * (1 if t < .85 else 1 - ((t - .85) / .15) ** 2 * .98), z0 + .125 * min(1, t / .85) - .022 * (math.cos(u) ** 2 < .2) * max(0, t - .8) * 5), 56, 22); p.add('crown', v, f, m, 'Head')
    v, f = lathe(lambda u, t: (math.cos(u) * (rx + .010 + .066 * t), cy + math.sin(u) * (ry + .010 + .070 * t), z0 + .006 + .012 * t * t * abs(math.cos(u)) - .012 * t * max(0, -math.sin(u))), 56, 8); p.add('brim', v, f, m, 'Head', solid=.006)
    v, f = tubes([[(math.cos(u) * (rx + .015), cy + math.sin(u) * (ry + .015), z0 + .022) for u in np.linspace(0, 6.2832, 60)]], [.013], 8, flat=.4, up=[0, 0, 1]); p.add('hband', v, f, mat('hbd' + band, band, .5), 'Head')
def tie(p, c='6a0c14'):
    q = [p.front(0, p.nk[2] - .045 - .30 * t, .012, p.tbvh) for t in np.linspace(0, 1, 14)]; q = [x for x in q if x is not None]
    if len(q) > 5: v, f = tubes([q], [np.interp(np.linspace(0, 1, len(q)), [0, .1, .85, 1], [.016, .011, .026, .004])], 8, flat=.25, up=[0, 1, 0]); p.add('tie', v, f, mat('tie' + c, c, .5), 'Spine2')
def udham(name='Udham', coat='24262e', hat_=True, tash=True, lod=1, shirt='e8e4dc', prison=False):
    """grown up: long dark coat, white shirt, hat"""
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .5, 'macrodetails/universal-male-young-maxmuscle-averageweight': .5, **FACE}, seed=27, skin='a56a42', lod=lod)
    
    if prison: c = mat('pr' + shirt, shirt, .85, bump=.5, bscale=220, var=.15); p.robe(c, c, mat('prs', '6a665a', .85, bump=.3), hem=.50, flare=.14, trousers=c)
    else: suit(p, mat('us' + shirt, shirt, .7, bump=.2, bscale=300), mat('ut', '1a1a22', .7, bump=.2), mat('uc' + coat, coat, .75, sheen=.15, bump=.4, bscale=240, var=.1) if coat else None); tie(p)
    p.brows('070403', thick=1.6, arch=.001); tash and p.moustache('070403', curl=-.004, width=.044, thick=.0030, n=40); slick(p, '070403', n=1900, length=.10, volume=.014); modern.sideburns(p); hat_ and hat(p); p.shoes('120c0a'); prison or p.windy(); p.build_skin(); return p
def young(name='Young', turb='c8501a', robe='efe2c6', s=1.0):
    """nineteen in 1919: smooth face, no moustache, bigger eyes, slighter and shorter than the grown man"""
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .5, 'macrodetails/universal-male-child-averagemuscle-averageweight': .5, 'nose/nose-hump-incr': .1, 'head/head-round': .45, 'eyes/l-eye-scale-incr': 1.0, 'eyes/r-eye-scale-incr': 1.0, 'cheek/l-cheek-bones-incr': .15, 'cheek/r-cheek-bones-incr': .15}, seed=27, skin='ae7248', lod=1, head=1.20)
    p.robe(mat('yr' + robe, robe, .7, sheen=.1, bump=.35, bscale=400, var=.08), mat('ytr', 'c8a878', .7), mat('ys', '8a3a1a', .6, bump=.3, bscale=260), hem=.42, flare=.22, trousers=mat('yt', 'd8c8a8', .75)); p.brows('0a0604', thick=1.05, arch=.003); p.sidelocks('0a0604', n=160, length=.03)
    p.turban_round(mat('yturb' + turb, turb, .6, sheen=.1, bump=.35, bscale=260, var=.18), mat('ytb' + turb, turb, .6, bump=.3)); p.shoes('5a3018'); p.build_skin(); p.arm.scale = (s,) * 3; return p
def kid(name='Kid', robe='8a7a68', s=.62):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': 1, 'eyes/l-eye-scale-incr': 1.0, 'eyes/r-eye-scale-incr': 1.0, 'head/head-round': .8}, seed=21, skin='a56a42', head=1.46); p.robe(mat('kr' + robe, robe, .85, bump=.5, bscale=200, var=.25), mat('ktr', '6a5a4a', .8), mat('ks', '6a4a34', .7), hem=.46, flare=.20, trousers=mat('kt', 'b8a888', .8)); p.brows('0d0806', thick=.95); slick(p, '0d0806', n=1900, length=.07, volume=.014); p.build_skin(); p.arm.scale = (s,) * 3; return p
def soldier(name, i=0, gun=True):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .4, 'macrodetails/universal-male-young-maxmuscle-averageweight': .6}, seed=90 + i, skin=('b88a68', '8f5a38', 'c89878')[i % 3], lod=0); suit(p, mat('khaki', '7a6a44', .8, bump=.4, bscale=300, var=.1), mat('khakt', '6a5a3a', .8, bump=.3)); p.brows(thick=1.4); p.moustache(n=26); p.turban_round(mat('kturb', '8a7a50', .75, bump=.35, bscale=260, var=.15), mat('kband', '5a1a14', .6)); gun and musket(p); p.shoes('140c08'); p.windy(); p.build_skin(); return p
def governor(name='Gov', lod=1):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .3, 'macrodetails/universal-male-young-maxmuscle-maxweight': .7, 'head/head-square': .5, 'eyes/l-eye-scale-incr': .2, 'eyes/r-eye-scale-incr': .2}, seed=44, skin='dcae90', lod=lod); suit(p, mat('gs', 'f0ece4', .6), mat('gt', '15151c', .6), mat('gc', '15151c', .55, sheen=.1, bump=.2)); tie(p, '1c2a5a'); p.brows('b8b2a8', thick=1.7, arch=-.001); p.moustache('b8b2a8', curl=-.006, width=.052, thick=.0042, n=54); slick(p, 'b0aaa0', n=1500, length=.07, volume=.008); modern.sideburns(p, 'b0aaa0'); p.shoes('0a0808'); p.windy(); p.build_skin(); return p
def man(name, i=0, lod=0):
    c = ('2a2a34', '3a2a24', '24303a', '40382c')[i % 4]; p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': 1}, seed=60 + i, skin=('e0b090', 'd8a888', 'c89878')[i % 3], lod=lod); suit(p, mat('ms', 'e0dcd4', .7), mat('mt' + c, c, .7), mat('mc' + c, c, .7, bump=.2)); p.brows('4a3420', thick=1.2); slick(p, ('3a2414', '6a4a2c', '1a120c', '8a8478')[i % 4], n=700, length=.07, volume=.010); i % 2 and p.moustache('4a3420', n=20); p.shoes('0a0808'); p.windy(); p.build_skin(); return p
def book(p, S='Left', c='5a1018'):
    q = p.palm(S); z = np.array(p.blade(S)); y = np.array(p.bdir[P + S + 'Hand']); y -= z * (y @ z); y /= np.linalg.norm(y); x = np.cross(y, z); H = S + 'Hand'
    def b(dx, dy, dz, sx, sy, sz, m, n): V = [q + x * (dx + a * sx) + y * (dy + b_ * sy) + z * (dz + c_ * sz) for a in (-1, 1) for b_ in (-1, 1) for c_ in (-1, 1)]; p.add(n, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, H, shade=False)
    b(.0, .05, 0, .022, .085, .115, mat('pages', 'e8dcc0', .8), 'pg'); [b(s * .026, .046, 0, .004, .092, .122, mat('cover' + c, c, .5, bump=.3), 'cv%d' % s) for s in (-1, 1)]; b(0, -.044, 0, .030, .004, .122, mat('cover' + c, c, .5, bump=.3), 'sp')
CLAY = lambda: mat('clay', '9a4a24', .65, bump=.4, bscale=30, var=.2)
POTR = [(0, .02), (.05, .12), (.2, .20), (.42, .235), (.62, .20), (.76, .11), (.84, .085), (.92, .10), (1, .125)]
def potfn(s=1.0, h=.42): return lambda u, t: (math.cos(u) * s * np.interp(t, [a for a, _ in POTR], [b for _, b in POTR]), math.sin(u) * s * np.interp(t, [a for a, _ in POTR], [b for _, b in POTR]), s * h * t)
def pot(s=1.0): V, F = lathe(potfn(s), 40, 34); return obj('pot', V, F, CLAY(), solid=.01)
def cup(s=1.0): V, F = lathe(lambda u, t: (math.cos(u) * s * (.028 + .020 * t), math.sin(u) * s * (.028 + .020 * t), s * .065 * t), 24, 10, cap=False); return obj('cup', V, F, mat('brass', 'd89a3a', .25, 1, bump=.2, bscale=60), solid=.003)
