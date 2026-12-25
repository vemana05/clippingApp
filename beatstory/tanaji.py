"""Tanaji film: Tanaji, Udaybhan, the wedding couple, shield and arm cloth"""
import math, numpy as np
import modern
from people import *
from people import P
from pratap import warrior
from sets import obj, box, link
from rani import queen, FEM
def tanaji(name='Tanaji', sword=True, cape=True, garland=False, **k):
    p = warrior(name, **{'cloth': '7a1c08', 'motif': 'e8a02c', 'capec': 'e06008', 'cape': cape, 'head': 'turban', 'sword': sword, 'beard': 0, 'sun': False, 'metal': '8c96aa', 'skin': '8f5632', 'seed': 41, 'scale': 1.07, **k})
    if garland: garl(p)
    return p
def tanaji_wed(name='Tanaji', sword=True, garland=True):
    """the same man in wedding clothes, no armour"""
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': 0, 'macrodetails/universal-male-young-maxmuscle-averageweight': 1.0, 'nose/nose-hump-incr': .45, 'nose/nose-scale-depth-incr': .25, 'chin/chin-prominent-incr': .75, 'head/head-square': .6, 'eyes/l-eye-scale-incr': .25, 'eyes/r-eye-scale-incr': .25, 'cheek/l-cheek-bones-incr': .9, 'cheek/r-cheek-bones-incr': .9}, seed=41, skin='8f5632'); gold = mat('gold', 'f2b23c', .22, 1)
    p.robe(mat('wedr', 'a8180c', .55, sheen=.1, bump=.3, bscale=400, motif='f0b040', var=.04), gold, mat('sash_wed', 'f0a018', .5, bump=.3, bscale=260, var=.12), hem=.30, flare=.30, trousers=mat('wedt', 'f0e4c8', .7)); p.necklaces(); p.earrings()
    p.brows('070403', thick=2.0, arch=-.001); p.moustache('070403', curl=.022, width=.060, thick=.0040, n=54); modern.sideburns(p, '070403', 620); p.tilak('d8201a'); p.sidelocks('070403', n=520, length=.10, thick=.0026); p.shoes('5a2414')
    p.turban_royal(mat('turbe06008', 'e06008', .5, sheen=.05, bump=.3, bscale=260, var=.16), mat('turban_gold', 'f0b030', .35, .25, bump=.3, bscale=300)); p.windy(); garland and garl(p); sword and p.held('Right'); p.build_skin(); p.arm.scale = (1.07,) * 3; return p
def udaybhan(name='Uday'):
    return warrior(name, cloth='0c2a22', motif='b8c0c8', capec='0a1c1a', plume='1c8a5a', cape=True, head='helmet', sword=True, beard=.9, sun=False, metal='3c4250', skin='9a6440', seed=63, scale=1.12, face={'head/head-square': 1.0, 'nose/nose-hump-incr': .9})
def garl(p, cols=('ff8a00', 'ffc010')):
    """marigold garland lying on the chest"""
    q = [p.front(s * (.105 * math.sin(math.pi * min(1, t * 1.25) * .5 + 0) if t < .8 else .105 * (1 - (t - .8) / .2)), p.nk[2] - .05 - .36 * t, .022, p.tbvh) for s in (1, -1) for t in np.linspace(0, 1, 18)]; q = [x for x in q if x is not None]
    for j, c in enumerate(cols): v, f = balls(q[j::2], [.027] * len(q[j::2]), 10); p.add('garl', v, f, mat('mg%d' % j, c, .7, sheen=.3, bump=.6, bscale=120), 'Spine2')
def groom(name='Groom'):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .8, 'macrodetails/universal-male-young-maxmuscle-averageweight': .2, 'eyes/l-eye-scale-incr': .7, 'eyes/r-eye-scale-incr': .7}, seed=44, skin='95603c'); gold = mat('gold', 'f2b23c', .22, 1)
    p.robe(mat('groomr', 'f6ecd2', .55, sheen=.1, bump=.3, bscale=400, motif='e0a030', var=.03), gold, mat('sash_groom', 'c01428', .5, bump=.3, bscale=260), hem=.34, flare=.26, trousers=mat('groomt', 'e8dcc0', .7)); p.brows('0a0605', thick=1.1); modern.slick(p, '0a0605', n=1200, length=.07, volume=.01)
    p.necklaces(pendant=False); p.turban_royal(mat('turb_groom', 'd01830', .5, sheen=.08, bump=.3, bscale=260, var=.15), mat('turban_gold', 'f0b030', .35, .25, bump=.3, bscale=300)); garl(p, ('ffffff', 'ff5070')); p.shoes(); p.build_skin(); return p
def bride(name='Bride'):
    p = queen(name, 'b00c28', 'd81838'); garl(p, ('ffffff', 'ff5070')); return p
def on_arm(p, make):
    """meshes fixed to the left forearm; returns them so they can be switched on and off"""
    n = len(p.meshes); a, b = np.array(p.s.joint('l-elbow')), np.array(p.s.joint('l-hand')); d = (b - a) / np.linalg.norm(b - a); s = np.array([0, -1., 0]); s -= d * (s @ d); s /= np.linalg.norm(s); o = np.cross(d, s); o = o if o[2] + o[0] > 0 else -o; make(p, a, b, d, s, o); return p.meshes[n:]
def shield(p):
    def mk(p, a, b, d, s, o):
        c = a + (b - a) * .55 + o * .085; rd, g = mat('tsh', '1a0c0c', .35, .3, bump=.2, bscale=60), mat('gold', 'f2b23c', .22, 1); R = .27
        W = lambda q: np.array([c + d * x + s * y + o * z for x, y, z in q]); v, f = lathe(lambda u, t: (math.cos(u) * R * t, math.sin(u) * R * t, .085 * (1 - t * t)), 40, 9); p.add('shd', W(v), f, rd, 'LeftForeArm', solid=.008); v, f = tubes([[(math.cos(u) * R, math.sin(u) * R, 0) for u in np.linspace(0, 6.2832, 60)]], [.012], 8); p.add('shr', W(v), f, g, 'LeftForeArm'); v, f = balls([(math.cos(u) * .11, math.sin(u) * .11, .075) for u in (.8, 2.4, 3.9, 5.5)] + [(0, 0, .09)], [.022] * 4 + [.034], 12); p.add('shb', W(v), f, g, 'LeftForeArm')
    return on_arm(p, mk)
def armcloth(p):
    def mk(p, a, b, d, s, o):
        q = [a + (b - a) * (.02 + .98 * t) + (s * math.cos(9 * 2 * math.pi * t) + o * math.sin(9 * 2 * math.pi * t)) * (.066 + .006 * math.sin(23 * t)) for t in np.linspace(0, 1, 260)]; m = mat('armc', 'e8640c', .7, sheen=.1, bump=.5, bscale=200, var=.2); v, f = tubes([q], [.024], 8, flat=.55, up=list(d)); p.add('armc', v, f, m, 'LeftForeArm')
        e = b - d * .05 + o * .06; v, f = tubes([[e + np.array([.03 * math.sin(5 * t + k), .02 * k, -.42 * t]) for t in np.linspace(0, 1, 14)] for k in (0, 1)], [np.linspace(.035, .022, 14)] * 2, 8, flat=.25, up=[0, 1, 0]); p.add('armt', v, f, m, 'LeftForeArm')
    return on_arm(p, mk)
