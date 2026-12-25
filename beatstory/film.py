"""The full Shivaji film, one shot at a time. blender -b -P film.py -- <shot> <outdir> [scale] [every nth frame] [samples]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import people, look
from people import mat, shivaji, guard, woman, tubes, lathe, balls
from sets import *
SHOTS = {'A': (0, 2), 'B': (2, 4), 'C': (4, 6), 'D': (6, 8), 'E': (8, 10), 'H': (10, 11), 'F': (11, 13), 'I': (13, 15), 'G': (15, 26), 'K': (6, 9.2), 'pfpA': (0, 1), 'pfpB': (0, 1), 'hide': (5, 9), 'raid': (0, 4), 'young': (0, 4), 'army': (0, 4), 'tent': (0, 2), 'claw': (2, 4), 'slash': (0, 2), 'walk': (2, 4), 'gate': (0, 4), 'dance': (4, 8), 'bed': (0, 4), 'ridge': (0, 4), 'lost': (0, 4), 'duel': (0, 8), 'forts': (0, 4), 'sea': (0, 2), 'prow': (2, 4), 'back': (0, 4), 'front': (4, 8), 'below': (8, 12), 'slow': (12, 18)}
a = sys.argv[sys.argv.index('--') + 1:]; ARGS = a; S = a[0]; OUT = a[1]; SC = float(a[2]) if len(a) > 2 else 1; NTH = int(a[3]) if len(a) > 3 else 1; SMP = int(a[4]) if len(a) > 4 else 48
b0, b1 = SHOTS[S]; SHOT = S; S = {'H': 'E', 'I': 'F', 'K': 'D', 'hide': 'D'}.get(S, S);       # H and I are the punched-in second angles of E and F
T0 = time.time(); scn = look.setup(int(1080 * SC), int(1920 * SC), SMP)
red = stone('sandstone', '8a4a34'); marb = mat('marble', 'efe3cf', .3, bump=.1, bscale=20, var=.06); gold = mat('gold', 'f2b23c', .22, 1); dark = stone('sandstone2', '6d2718')
STAND = {'LeftUpLeg': (.10, -.02, -1), 'RightUpLeg': (-.10, -.02, -1), 'LeftLeg': (.05, .05, -1), 'RightLeg': (-.05, .05, -1)}

def courtyard():
    sky([(-1, '050a1c'), (0, '26407e'), (.18, '16285c'), (.6, '070d28'), (1, '040818')], .55)
    wall(-9, 9, 4.6, [(-4.6, 1.7, 3.0, 0), (-2.3, 1.7, 3.0, 0), (0, 2.0, 3.35, 0), (2.3, 1.7, 3.0, 0), (4.6, 1.7, 3.0, 0)], 3.0, .5, red, marb)
    for x in np.arange(-8.8, 8.9, .55): box((x, 3.0, 4.78), (.34, .5, .4), red, .05)
    box((0, 2.7, 4.45), (18, .12, .09), marb); box((0, 2.72, 3.95), (18, .06, .05), marb)
    tiles(stone('floor1', 'a8583a', 9, .3, .35), stone('floor2', 'd9b98f', 9, .3, .35), .7, 9, -4)
    # far palace, domes and moon
    pal = glow('far', '2c3f86', .55); lit = glow('win', 'ffb04a', 2.2)
    for x, r in ((-2.6, .75), (-.95, 1.25), (1.5, .8), (3.4, 1.1), (-4.6, 1.0)):
        V, F = lathe(lambda u, t: (x + math.cos(u) * r * math.sin(math.pi * (.12 + .88 * (1 - t))) ** .7 * 1.05, 14 + math.sin(u) * r, 2.9 + r * 1.9 * t ** .9), 40, 24, True); obj('dome', V, F, pal); V, F = tubes([[(x, 14, 2.9 + r * 1.9), (x, 14, 3.4 + r * 1.9)]], [.05], 8, up=[0, 1, 0]); obj('fin', V, F, gold); box((x, 14, 1.2), (r * 2.3, 2, 3.4), pal); [box((x + k * r * .55, 12.95, 2.0), (.16, .05, .42), lit) for k in (-1, 0, 1)]
    V, F = balls([(1.55, 26, 9.4)], [.95], 40); obj('moon', V, F, glow('moon', 'fff3da', 3.2))
    rng = np.random.default_rng(1); V, F = balls([(rng.uniform(-12, 12), 28, rng.uniform(4, 22)) for _ in range(260)], rng.uniform(.015, .05, 260), 6); obj('stars', V, F, glow('star', 'dfe8ff', 4))
    for x in (-3.45, -1.17, 1.17, 3.45):       # carved panels between the arches
        box((x, 2.73, 1.75), (.10, .05, 3.3), marb, .01)
        for z in (.5, 1.2, 1.9, 2.6, 3.3): V, F = lathe(lambda u, t: (x + math.cos(u) * .13 * (1 - t) * (1 + .3 * math.cos(4 * u)), 2.70 - .05 * t, z + math.sin(u) * .13 * (1 - t) * (1 + .3 * math.cos(4 * u))), 48, 5, True); obj('ros', V, F, marb)
    light('SUN', (0, 0, 9), 1.0, '8fb0ff', .05, to=(-2.5, -4, 0))
    # warm glow inside the arches
    for x in (-4.6, -2.3, 0, 2.3, 4.6): light('POINT', (x, 4.0, 1.8), 40, 'ff9a50', .3, shadow=False)

GU = {'fist': (.95, .95), 'RightArm': (-.55, -.12, -1), 'RightForeArm': (-.25, -.95, .1), 'RightHand': ('m', -.1, -1, 0, 0, 0, 1), 'face': {'brow_down': .8}}
def men(crossed=False):
    s = shivaji(); g1 = guard('G1', '1d5c4b', '8c1526', 5); g2 = guard('G2', '233f78', 'c98a1e', 9, skin='95603c'); g1.held('Right', 'spear'); g2.held('Left', 'spear'); return s, g1, g2

if S in 'AB':
    courtyard(); s, g1, g2 = men()
    torch(-1.18, 1.75, 1.95, b0, b1, 38, 1.3, 1, 'ffa860'); torch(1.18, 1.75, 1.95, b0, b1, 38, 1.3, 2, 'ffa860')
    sparks(70, (-2, -1.5, .2), (2, 2.4, 3), b0, b1, seed=3)
    light('AREA', (1.5, -3.0, 2.3), 170, 'ffdcb4', 1.0, to=(0, 0, 1.4)); light('AREA', (-.3, -2.0, 1.9), 14, 'ffe6cc', .5, to=(0, 0, 1.6)); light('AREA', (-2.4, -1.8, 1.6), 30, '6f95ff', 1.5, to=(0, 0, 1.3)); light('AREA', (0, 2.2, 3.1), 130, 'ff8c3a', 1.2, to=(0, 0, 1.4))
    X = {'RightArm': (-.25, -.35, -1), 'RightForeArm': (.55, -.75, -.18), 'RightHand': (1, -.35, -.1), 'LeftArm': (.25, -.35, -1), 'LeftForeArm': (-.55, -.72, -.12), 'LeftHand': (-1, -.35, -.15), 'fist': (.7, .7)}
    down = {**STAND, **X, 'Head': ('e', 24, 0, 0), 'Neck': ('e', 8, 0, 0), 'face': {'brow_down': .5}, 'cape': {'blow': .05}}
    up = {**STAND, **X, 'Head': ('e', -7, 0, 0), 'Spine2': ('e', -5, 0, 0), 'face': {'brow_down': .75, 'squint': .25}, 'cape': {'blow': .12}}
    smirk = {**up, 'Head': ('e', 9, 9, 4), 'eye_l': ('e', -8, -9, 0), 'eye_r': ('e', -8, -9, 0), 'face': {'brow_down': .55, 'smile': .85, 'squint': .35}}
    act(s, [(-1, down), (1, up), (2, {**down, 'Head': ('e', 17, -6, 0), 'face': {'blink': .75, 'brow_down': .4}}), (3, smirk)], b0, b1, wind=.35)
    for g, sx in ((g1, -1), (g2, 1)):
        L, Rr = ('Right', 'Left') if sx < 0 else ('Left', 'Right')
        def gp(tilt, turn, lift=0):
            d = {**STAND, 'root': (sx * .70, .34, 0, -sx * turn), 'fist': (.95, .95), L + 'Arm': (sx * .55, -.25, -.9 + lift), L + 'ForeArm': (sx * -.05, -1, .35 + lift), L + 'Hand': ('m', 0, -1, .1, -sx * tilt, -.0, 1), Rr + 'Arm': (-sx * .35, -.1, -1), Rr + 'ForeArm': (sx * .55, -.75, -.2), 'Head': ('e', 4, 0, 0), 'face': {'brow_down': .9}}
            return d
        act(g, [(-1, gp(0, 5)), (0, gp(.05, 8)), (1, gp(.62, 22, .25)), (2, gp(.66, 24, .25)), (3, {**gp(.66, 24, .25), 'Head': ('e', 2, -sx * 22, 0)})], b0, b1)
    if S == 'A': camera([(0, (.0, -5.5, 1.15), (0, 0, 1.38), 48), (2, (0, -4.6, 1.2), (0, 0, 1.42), 48)], b0, b1, focus=(0, -.1, 1.5), fstop=2.0)
    else: camera([(2, (-.28, -1.75, 1.56), (0, 0, 1.56), 52), (4, (-.10, -1.42, 1.58), (0, 0, 1.58), 55)], b0, b1, focus=(-.02, -.16, 1.64), fstop=2.4)

if S == 'C':
    sky([(-1, '1a0a10'), (0, '3a1420'), (1, '1a0a18')], .5); wall(-6, 6, 4.4, [(-2.2, 1.5, 2.7, .5), (0, 1.7, 3.0, .5), (2.2, 1.5, 2.7, .5)], 2.6, .4, stone('plaster', '8f4636', 10, .3), gold, .028)
    V, F = [(-6, 9, -1), (6, 9, -1), (6, 9, 8), (-6, 9, 8)], [(0, 1, 2, 3)]; obj('bd', V, F, glow('night', '1c3c92', .9), False); V, F = balls([(-.95, 8.6, 3.75)], [.40], 30); obj('moon', V, F, glow('moon', 'fff3da', 4))
    tiles(stone('cf1', '8b1f1f', 40, .3, .6), stone('cf2', 'a32a22', 40, .3, .6), .5, 9, -3)
    pal = glow('far', '2c3f86', .55)
    for x, r in ((1.1, .62), (-.2, .4), (2.4, .5), (-2.4, .6)): V, F = lathe(lambda u, t: (x + math.cos(u) * r * math.sin(math.pi * (.12 + .88 * (1 - t))) ** .7, 8 + math.sin(u) * r * .3, 1.7 + r * 1.9 * t ** .9), 40, 24, True); obj('dome', V, F, pal); box((x, 8, .75), (r * 1.25, .3, 2.0), pal); V, F = tubes([[(x, 8, 1.7 + r * 1.9), (x, 8, 2.0 + r * 1.9)]], [.02], 6, up=[0, 1, 0]); obj('fin', V, F, gold)
    box((0, 8.1, .45), (12, .3, 1.5), pal)
    rng = np.random.default_rng(1); V, F = balls([(rng.uniform(-5, 5), 8.8, rng.uniform(1, 7)) for _ in range(150)], rng.uniform(.006, .018, 150), 6); obj('stars', V, F, glow('star', 'dfe8ff', 4))
    for x in (-1.45, 1.45):
        drape = mat('drape', 'b0121f', .55, sheen=.3, var=.15); V = [(x * 1.25 + (q - .5) * .9 * (1 - .45 * math.sin(math.pi * min(1, t * 1.1))) , 2.25 + .06 * math.sin(q * 34), 4.4 - 4.4 * t) for t in np.linspace(0, 1, 30) for q in np.linspace(0, 1, 60)]; obj('drape', V, [(j * 60 + i, j * 60 + i + 1, (j + 1) * 60 + i + 1, (j + 1) * 60 + i) for j in range(29) for i in range(59)], drape)
    s = shivaji(cape=False); basket(); L = lid(); sweets((0, 0), .43, .57, 70, hole=.27); 
    for i, (x, y, k) in enumerate(((-.85, -.25, .62), (.88, -.15, .66), (-.95, .9, .8), (.95, 1.0, .85))):
        n0 = set(bpy.data.objects); basket(.46 * k, .5 * k); sweets((0, 0), .40 * k, .42 * k, 60, seed=i + 4)
        e = link(bpy.data.objects.new('e', None)); e.location = (x, y, 0)
        for o in set(bpy.data.objects) - n0 - {e}: o.parent = e
    for i, x in enumerate((-1.3, 1.3)): torch(x, 1.5, 1.5, b0, b1, 30, 1.1, i, 'ffa860')
    sparks(50, (-1.6, -1, .2), (1.6, 2, 2.6), b0, b1, up=.4, seed=3, c='ffd27a')
    light('AREA', (1.2, -2.8, 2.2), 150, 'ffdcb4', 1.0, to=(0, 0, 1.3)); light('AREA', (-.4, -1.8, 1.9), 14, 'ffe6cc', .5, to=(0, 0, 1.6)); light('AREA', (0, 2.0, 3.0), 120, 'ff9540', 1, to=(0, 0, 1.1)); light('AREA', (-2, -1.6, 1.3), 25, '7d9cff', 1.5, to=(0, 0, 1))
    look0 = {'root': (0, .02, .06, 0), 'RightArm': (-.6, -.3, -.75), 'RightForeArm': (-.05, -.85, .25), 'RightHand': (.1, -.7, .9), 'LeftArm': (.6, -.3, -.75), 'LeftForeArm': (.15, -.85, -.1), 'LeftHand': (.1, -1, -.2), 'Head': ('e', 4, 28, 0), 'eye_l': ('e', 0, 10, 0), 'eye_r': ('e', 0, 10, 0), 'face': {'brow_down': .4, 'open': .1}}
    shh = {**look0, 'RightReach': (-.040, -.300, 1.388, -.8, -.1, -.8), 'RightHand': (.12, .16, 1), 'RightHandIndex1': (.05, 0, 1), 'RightHandIndex2': (.05, 0, 1), 'RightHandIndex3': (.05, 0, 1), 'fist': (.3, .95), 'Head': ('e', 6, 0, -5), 'eye_l': ('e', -3, 0, 0), 'eye_r': ('e', -3, 0, 0), 'face': {'smile': .8, 'brow_up': .35}}
    duck = {**shh, 'root': (0, .02, -1.6, 0), 'RightReach': (-.1, -.3, 1.7, -1, -.3, 0), 'RightArm': (-.2, -.3, 1), 'RightForeArm': (.1, 0, 1), 'LeftArm': (.2, -.3, 1), 'LeftForeArm': (-.1, 0, 1), 'Head': ('e', 15, 0, 0)}
    act(s, [(3, look0), (4, shh), (5.0, duck)], b0, b1)
    for f in range(int(fr(4)) - 2, int(fr(6)) + 3):
        b = f / fr(1); k = ease(b - 5.32) ; L.location = (0, .48, .62 + 1.9 * (1 - min(1, k)) * (1 if b > 4.6 else 1) + .02 * abs(math.sin(9 * max(0, b - 5.32))) * math.exp(-6 * max(0, b - 5.32))); L.rotation_euler = (0, 0, math.pi); L.location.y = .48; L.keyframe_insert('location', frame=f)
    camera([(4, (.1, -3.3, 1.45), (0, 0, 1.18), 50), (5, (.05, -3.0, 1.4), (0, 0, 1.12), 50), (6, (0, -2.6, 1.15), (0, 0, .82), 50)], b0, b1, focus=(0, -.2, 1.2), fstop=2.2)

if S == 'D':
    courtyard(); s = shivaji(cape=False); n0 = set(bpy.data.objects); basket(); sweets((0, 0), .44, .585, 120, hole=.125); L = lid(.49); [setattr(m, 'hide_render', True) for m in s.meshes if any(k in m.name for k in ('skirt', 'hemtrim', 'trousers', 'shoe', 'tunic', 'edge', 'collar', 'cuff', 'neckl', 'pend', 'tail0', 'tail1', 'tailtrim', 'sash', 'knot'))]; grp = set(bpy.data.objects) - n0; E = link(bpy.data.objects.new('E', None))
    for o in grp:
        if o.parent is None: o.parent = E
    g1 = guard('G1', '1d5c4b', '8c1526', 5); g2 = guard('G2', '233f78', 'c98a1e', 9, skin='95603c'); g1.held('Right', 'spear'); g2.held('Left', 'spear')
    b1p = guard('B1', '8a5a22', 'd9d0bc', 12, full=.2, skin='8f5a38'); b2p = guard('B2', '8a5a22', 'd9d0bc', 14, full=.2, skin='7b4a2c')
    pole = mat('wood', '4b2a16', .5); V, F = tubes([[(-1.6, 0, 1.47), (1.6, 0, 1.47)]], [.03], 10); o = obj('cp', V, F, pole); o.parent = E
    V, F = tubes([[(sx * .44, sy * .1, .62), (sx * .2, 0, 1.46)] for sx in (1, -1) for sy in (1, -1)], [.012] * 4, 8); o = obj('rope', V, F, mat('rope', 'c9a36a', .8)); o.parent = E
    torch(-1.18, 1.9, 1.95, b0, b1, 40, 1.3, 1, 'ffa860'); torch(1.18, 1.9, 1.95, b0, b1, 40, 1.3, 2, 'ffa860'); sparks(60, (-2, -1.5, .2), (2, 2.4, 3), b0, b1, seed=8)
    light('AREA', (1.2, -3, 2.0), 150, 'ffdcb4', 1.0, to=(0, 0, .95)); light('AREA', (0, 2.3, 3.0), 130, 'ff8c3a', 1.2, to=(0, 0, 1)); light('AREA', (-2.4, -1.8, 1.4), 28, '6f95ff', 1.5, to=(0, 0, 1)); light('AREA', (.0, -1.4, 1.3), 16, 'ffe0b0', .3, to=(0, 0, .85))
    mv = lambda b: -.55 + .30 * (b - 6)
    LIFT = .16
    def bob(b): return LIFT + .022 * abs(math.sin(math.pi * b))
    hid = {'root': (0, .06, -1.28, 0), 'Head': ('e', 10, 0, 0), 'LeftArm': (.1, .1, -1), 'RightArm': (-.1, .1, -1), 'LeftForeArm': (-.3, -.3, .85), 'RightForeArm': (.3, -.3, .85), 'LeftHand': (-.6, -.3, .3), 'RightHand': (.6, -.3, .3)}
    peek = {**hid, 'root': (0, .02, -.915, 0), 'Head': ('e', 2, -12, 0), 'eye_l': ('e', 0, -16, 0), 'eye_r': ('e', 0, -16, 0), 'face': {'wide': .5, 'brow_up': .4}}
    peek2 = {**peek, 'Head': ('e', 3, 4, 0), 'eye_l': ('e', -2, 2, 0), 'eye_r': ('e', -2, 2, 0), 'face': {'squint': .3, 'brow_down': .4, 'smile': .6}}
    def ride(b, q): q['root'] = (mv(b), q['root'][1], q['root'][2] + bob(b), 0); return q
    act(s, [(5, hid), (6.3, peek), (7, {**peek, 'Head': ('e', 2, 22, 0), 'eye_l': ('e', 0, 18, 0), 'eye_r': ('e', 0, 18, 0)}), (8, peek2)] if SHOT == 'K' else [(5, hid), (6.75, peek), (7.3, peek2)] if SHOT == 'D' else [(5, hid), (7, peek), (8, peek2)], b0, b1, extra=ride)
    for f in range(int(min(fr(6), fr(b0))) - 2, int(fr(b1)) + 3):
        b = f / fr(1); E.location = (mv(b), 0, bob(b)); E.keyframe_insert('location', frame=f); k = ease(b - ({'K': 6.3, 'hide': 7}.get(SHOT, 6.75))); L.location = (0, .49, .63 + .02 * k); L.rotation_euler = (.0 + math.radians(48) * k, 0, math.pi); L.keyframe_insert('location', frame=f); L.keyframe_insert('rotation_euler', frame=f)
    for g, off in ((b1p, 1.28), (b2p, -1.28)):
        def walk(b, q, off=off):
            w = math.sin(math.pi * b); q['root'] = (mv(b) + off, .02, .02 * abs(math.cos(math.pi * b)), 90); return q
        base = {'LeftArm': (.3, -.5, .55), 'LeftForeArm': (-.25, -.25, 1), 'fist': (.8, .3), 'Head': ('e', 6, 0, 0)}
        ks = [(5, base)]
        for q in range(5, 11): sg = 1 if q % 2 else -1; ks.append((q, {**base, 'LeftUpLeg': (.05, -.42 * sg, -1), 'RightUpLeg': (-.05, .42 * sg, -1), 'LeftLeg': (.02, -.1 * sg + .15, -1), 'RightLeg': (-.02, .1 * sg + .25, -1)}))
        act(g, ks, b0, b1, extra=walk)
    for g, sx in ((g1, -1), (g2, 1)):
        L_ = 'Right' if sx < 0 else 'Left'; o = 'Left' if sx < 0 else 'Right'
        def gp(yaw): return {**STAND, 'root': (sx * .72, 1.25, 0, sx * 12), 'fist': (.95, .95), L_ + 'Arm': (sx * .55, -.25, -.9), L_ + 'ForeArm': (sx * .1, -1, .3), L_ + 'Hand': ('m', 0, -1, .1, 0, 0, 1), 'Head': ('e', -3, yaw, 0), 'face': {'brow_down': .5}}
        if SHOT == 'hide':       # bored
            light('AREA', (sx * .5, -.3, 2.6), 22, 'ffdcb4', .5, to=(sx * .72, 1.25, 1.6))
            #: a big yawn, then nodding off
            yw = {**gp(sx * 26), 'Head': ('e', -16, sx * 22, sx * 8), 'face': {'open': 1, 'blink': 1}}; nod = {**gp(0), 'Head': ('e', 20, sx * 10, sx * 10), 'face': {'blink': 1}}
            act(g, [(4, gp(0)), (5 if sx < 0 else 5.5, yw), (7, nod), (8, {**nod, 'Head': ('e', 26, sx * 10, sx * 12)})], b0, b1)
        else: act(g, [(5, gp(0)), (6, gp(sx * 20)), (7, gp(sx * 48))], b0, b1)
    if SHOT == 'K': camera([(6, (-.20, -2.35, 1.22), (-.30, 0, .99), 56), (9, (.28, -1.55, 1.06), (.22, 0, .97), 58)], b0, b1, focus=(0, -.15, .95), fstop=2.6)
    elif SHOT == 'hide': camera([(5, (.0, -4.6, 2.75), (-.05, .4, 1.28), 46), (7, (.05, -3.7, 2.35), (-.05, .2, 1.20), 47), (9, (.10, -2.3, 1.10), (.25, 0, .98), 52)], b0, b1, focus=(-.1, .3, 1.1), fstop=5)
    else: camera([(6, (.05, -3.6, 1.2), (-.1, 0, 1.08), 50), (8, (.02, -2.45, 1.08), (-.02, 0, .98), 52)], b0, b1, focus=(-.2, -.15, .95), fstop=2.4)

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

SUN = (.10, 1, .17)
def sunrise():
    sky([(-1, '7a3440'), (-.05, 'ffb56b'), (.06, 'ffc27a'), (.20, 'ff9c5e'), (.42, 'd9708a'), (.75, '6a62b0'), (1, '3f4d9c')], .8, SUN, 'ffd890', 7)
    mountains(); mist(22, -2.0, 'ffd9a8', 1, h=8); mist(42, 0, 'ffcf9a', 2, 90, 9, .9); mist(62, 2, 'ffd6a0', 3, 110, 10, .9); mist(16, -4, 'ffe0bd', 4, 40, 6, .8)
    light('SUN', (0, 10, 5), 5.5, 'ffb066', .03, to=(-1.0, 0, 2.6))
    light('AREA', (-1.5, -3.0, 2.0), 40 if S == 'G' else 120, 'ffeedd', 1.4, to=(0, 0, 1.5)); light('AREA', (2.8, -1.2, 2.4), 70, '9db4ff', 1.5, to=(0, 0, 1.4))

if S == 'E':
    sunrise(); s = shivaji(); s.held('Right')
    rock = stone('rock', '6b4632', 5, 1.0, .85, .25); wl = stone('wl', '8a5a3e', 7, .8, .85, .22); rng = np.random.default_rng(4)
    V, F = lathe(lambda u, t: (math.cos(u) * (1.7 + 1.6 * t ** .8) * (1 + .10 * math.sin(3 * u + 1) + .06 * math.sin(7 * u + 9 * t) + .04 * math.sin(13 * u - 17 * t)), 1.0 + math.sin(u) * (1.7 + 1.6 * t ** .8) * (1 + .10 * math.sin(3 * u + 1)), -5 * t + .10 * math.sin(5 * u + 14 * t)), 90, 40); V[:90, 2] = 0; F.append(tuple(range(90))[::-1]); obj('rock', V, F, rock)
    def fort(sx, X, Y, top):
        for k in range(7):
            x, y = sx * (X + 1.0 + k * 1.1), Y + k * .5; box((x, y, top - 2.7), (1.16, .9, 4.6), wl, .03)
            for u in (-.28, .28): box((x + u, y - .3, top - .2), (.36, .28, .55), wl, .07)
        V, F = lathe(lambda u, t: (sx * X + math.cos(u) * (1.0 + .28 * (1 - t) + .07 * (t > .86)), Y + math.sin(u) * (1.0 + .28 * (1 - t) + .07 * (t > .86)), top - 6 + 6.3 * t), 48, 30, True); obj('bast', V, F, wl)
        for u in np.linspace(0, 2 * np.pi, 13, endpoint=False): o = box((0, 0, 0), (.36, .26, .5), wl, .07); o.location = (sx * X + math.cos(u) * .95, Y + math.sin(u) * .95, top + .5); o.rotation_euler = (0, 0, u + math.pi / 2)
    fort(-1, 2.3, 6.5, 1.5); fort(1, 3.0, 9.5, 1.7)
    saf = mat('bhagwa', 'ff6a00', .55, sheen=.1, var=.08, emit=.35)
    flag(-2.2, 6.5, 5.2, 1.3, 2.2, saf, 1, 0); flag(2.6, 9.5, 6.3, 1.5, 2.6, saf, 1, 2)
    petals(130, (-3, -2.6, 0), (3, 3, 6.5), b0, b1, wind=(.5, -.3)); sparks(60, (-2.5, -2, 0), (2.5, 3, 4), b0, b1, seed=5, c='ffd27a', s=9)
    light('AREA', (.3, -2.2, 1.5), 26, 'fff0e0', .5, to=(0, 0, 1.68)); light('AREA', (-2.2, -.6, 2.8), 45, 'fff6e6', .8, to=(-.45, 0, 2.3))
    leg = {'LeftUpLeg': (.24, -.12, -1), 'RightUpLeg': (-.24, .06, -1), 'LeftLeg': (.10, .08, -1), 'RightLeg': (-.12, .10, -1)}
    low = {**leg, 'RightArm': (-.6, .05, -.8), 'RightForeArm': (-.35, -.45, -.8), 'RightHand': ('m', -.2, -.7, -.7, -.75, -.4, -.55), 'LeftArm': (.62, .12, -.75), 'LeftForeArm': (-.62, -.42, -.42), 'LeftHand': (-.7, -.1, -.6), 'fist': (.75, 1.12), 'Head': ('e', 14, 0, 0), 'face': {'brow_down': .8}, 'cape': {'blow': .35, 'side': .25}}
    rise = {**low, 'RightArm': (-.95, -.25, .15), 'RightForeArm': (-.05, -.55, .85), 'RightHand': ('m', .3, -.9, .3, .55, .05, .85), 'Head': ('e', 2, -14, 0), 'Spine2': ('e', -6, -8, 0), 'cape': {'blow': .7, 'side': .35}}
    high = {**low, 'RightArm': (-.52, -.12, .9), 'RightForeArm': (-.10, -.10, 1), 'RightHand': ('m', -.2, -.95, .35, -.22, .10, 1), 'Head': ('e', -9, 6, 0), 'Spine2': ('e', -9, 0, 3), 'hip': (0, 0, .0), 'face': {'brow_down': 1, 'open': .55}, 'cape': {'blow': .85, 'side': .4}}
    act(s, [(7, low), (8.06, rise), (9, high), (10, {**high, 'Head': ('e', -12, -5, 0), 'Spine2': ('e', -12, 0, 3), 'cape': {'blow': 1.0, 'side': .3}})], b0, b1, wind=1.1)
    if SHOT == 'H': camera([(10, (.62, -1.75, 1.30), (-.10, 0, 1.76), 42), (11, (.50, -1.50, 1.34), (-.08, 0, 1.76), 42)], b0, b1, punch=.06, focus=(0, -.12, 1.62), fstop=3)
    else: camera([(8, (.45, -2.7, .72), (0, 0, 1.45), 38), (11, (-.2, -3.95, .66), (0, 0, 1.66), 41)], b0, b1, punch=.045, focus=(0, -.1, 1.5), fstop=3.5)

if S == 'F':
    sky([(-1, '7a3440'), (-.05, 'ffb56b'), (.06, 'ffc27a'), (.20, 'ff9c5e'), (.42, 'd9708a'), (.75, '6a62b0'), (1, '3f4d9c')], .6, (.0, 1, .13), 'ffd890', 7); mountains(3, y0=30, base=-3); mist(24, 0, 'ffd9a8', 1, h=7)
    gw = mat('hall', 'f1dfc2', .4, bump=.15, bscale=12, var=.07); wall(-7, 7, 6.6, [(-3.6, 1.7, 3.6, 0), (0, 3.1, 5.3, 0), (3.6, 1.7, 3.6, 0)], 3.2, .5, gw, gold, .04)
    for sx in (-1, 1):
        for z in np.arange(.5, 5.6, .62): V, F = lathe(lambda u, t: (sx * 2.02 + math.cos(u) * .16 * (1 - t) * (1 + .35 * math.cos(5 * u)), 2.90 - .05 * t, z + math.sin(u) * .16 * (1 - t) * (1 + .35 * math.cos(5 * u))), 60, 5, True); obj('ros', V, F, mat('inlay%d' % (int(z * 10) % 2), ['0f6f6a', 'b3121d'][int(z * 10) % 2], .3))
    light('AREA', (0, 5.5, 3.4), 700, 'ffc078', 3, to=(0, 0, 1))
    tiles(mat('mf1', 'f0dcc0', .18, var=.06), mat('mf2', 'b8553a', .2, var=.1), .6, 12, -7)
    V = [(-.75, -7, .006), (.75, -7, .006), (.75, 2.4, .006), (-.75, 2.4, .006)]; obj('carpet', V, [(0, 1, 2, 3)], mat('carpet', 'a80f1c', .8, bump=.5, bscale=200, var=.12), False)
    for x in (-.70, .70): box((x, -2.3, .008), (.05, 9.4, .012), gold, 0)
    for sx in (-1, 1):
        for y in (-1.2, .9):
            x = sx * 2.15; V, F = lathe(lambda u, t: (x + math.cos(u) * (.16 + .05 * abs(math.cos(6 * u)) * .3 + .08 * math.exp(-t * 18) + .08 * math.exp(-(1 - t) * 18)), y + math.sin(u) * (.16 + .08 * math.exp(-t * 18) + .08 * math.exp(-(1 - t) * 18)), 5.4 * t), 48, 40); obj('col', V, F, mat('col', 'f3d9ae', .3, var=.08)); 
            for z in (.35, 2.6, 4.9): V, F = tubes([[(x + math.cos(u) * .20, y + math.sin(u) * .20, z) for u in np.linspace(0, 2 * np.pi, 33)]], [.035], 10); obj('r', V, F, gold)
        # marigold garlands
        P_ = []
        for k in range(4):
            for t in np.linspace(0, 1, 34): P_.append((sx * (.0 + 2.1 * (k + t) / 4 * 1.0) , 2.75, 4.75 - .5 * math.sin(math.pi * t)))
        for q in range(7):
            for t in np.linspace(0, 1, 26): P_.append((sx * (.35 + q * .42), 2.7, 4.72 - (.55 + .28 * (q % 2)) * t))
        V, F = balls(P_[::2], .05, 8); obj('gar', V, F, mat('mari1', 'ff8a00', .6, bump=.9, bscale=90, emit=.4)); V, F = balls(P_[1::2], .05, 8); obj('gar2', V, F, mat('mari2', 'ffc21a', .6, bump=.9, bscale=90, emit=.4))
    # throne
    for i, (w, h) in enumerate(((2.3, .16), (1.9, .16), (1.5, .16))): box((0, .55, h * (i + .5)), (w, w * .8, h), marb if i % 2 == 0 else gw, .02); box((0, .55 - w * .4, h * (i + 1) - .02), (w, .03, .035), gold, .005)
    Z = .48; vel = mat('velvet', 'a50e22', .6, sheen=.4, bump=.2); box((0, .55, Z + .20), (1.02, .72, .40), gold, .04); box((0, .50, Z + .43), (.92, .66, .10), vel, .045)
    for sx in (-1, 1):
        V, F = lathe(lambda u, t: (sx * .52 + math.cos(u) * (.045 + .02 * math.sin(t * 22)), .24 + math.sin(u) * (.045 + .02 * math.sin(t * 22)), Z + .8 * t), 24, 40); obj('arm', V, F, gold); V, F = balls([(sx * .52, .24, Z + .86)], [.075], 18); obj('armb', V, F, gold); V, F = tubes([[(sx * .52, .24, Z + .74), (sx * .52, .85, Z + .80)]], [.05], 12); obj('armr', V, F, gold)
    A = arch(1.16, 1.65, 7); V = [(x, .92, Z + z) for x, z in A]; n = len(V); V += [(x * .84, .79, Z + .1 + z * .88) for x, z in A]; obj('back', V, [tuple(range(n))], gold, False, solid=.08); obj('backv', V[n:], [tuple(range(n))], vel, False, solid=.03); V2, F2 = tubes([[(x, .86, Z + z) for x, z in A]], [.042], 10, up=[0, 1, 0]); obj('backr', V2, F2, gold); V2, F2 = balls([(x * .92, .78, Z + .04 + z * .945) for x, z in A[4::14]], .022, 10); obj('backp', V2, F2, mat('ruby', 'c4061d', .05, .0, coat=1, emit=.35))
    # royal umbrella
    V, F = tubes([[(0, .98, Z), (0, .98, 3.25)]], [.028], 12, up=[0, 1, 0]); obj('cp', V, F, gold); UM = mat('umb', 'd4161f', .5, sheen=.2, var=.05); V, F = lathe(lambda u, t: (math.cos(u) * 1.02 * math.cos(t * 1.55) * (1 + .02 * abs(math.sin(8 * u))), .8 + math.sin(u) * 1.02 * math.cos(t * 1.55), 2.98 + .5 * math.sin(t * 1.55)), 128, 20); um = obj('umb', V, F, UM, solid=.02); V, F = tubes([[(math.cos(u) * 1.03, .8 + math.sin(u) * 1.03, 2.98) for u in np.linspace(0, 2 * np.pi, 97)]], [.03], 10); obj('umr', V, F, gold); V, F = balls([(math.cos(u) * 1.03, .8 + math.sin(u) * 1.03, 2.93 - .045 * k) for u in np.linspace(0, 2 * np.pi, 72, endpoint=False) for k in range(3)], .017, 8); obj('umf', V, F, mat('pearl', 'f6efe2', .18, .0, coat=1, sss=.1)); V, F = balls([(0, .8, 3.55), (0, .8, 3.68)], [.09, .05], 16); obj('umt', V, F, gold)
    s = shivaji(cape=False); s.held('Right'); seat = {'LeftUpLeg': (.22, -1, -.05), 'RightUpLeg': (-.22, -1, -.05), 'LeftLeg': (.03, -.02, -1), 'RightLeg': (-.03, -.02, -1), 'root': (0, .42, .60 - .37, 0)}
    for m in s.meshes:
        if any(k in m.name for k in ('skirt', 'hemtrim', 'tail0', 'tail1', 'tailtrim')): m.hide_render = True
    HZ = s.s.joint('pelvis')[2]; zt = Z + .56 + .115; V = []; nu, nt = 150, 46
    for a_ in range(nt):
        t = a_ / (nt - 1)
        for b_ in range(nu):
            u = b_ / (nu - 1) * 2 - 1; fold = math.sin(u * 44) * (.004 + .012 * t); th = .035 * math.cos(u * math.pi * 1.05 * 2) * -1 * (t < .99)
            if t < .55: k = t / .55; y = .44 - .50 * k; z = zt + .05 * (1 - k) + .035 * math.cos((abs(u) - .5) * math.pi) * k - .10 * abs(u) ** 6 + fold * .6
            else: k = (t - .55) / .45; y = -.06 - .055 * math.sin(k * 1.6) + fold; z = zt + .035 * math.cos((abs(u) - .5) * math.pi) * (1 - k) - .10 * abs(u) ** 6 * (1 - k) - .34 * k ** 1.3
            V.append((u * (.19 + .22 * min(1, t * 1.5)), y, z))
    V = np.array(V); obj('lap', V, [(r * nu + c, r * nu + c + 1, (r + 1) * nu + c + 1, (r + 1) * nu + c) for r in range(nt - 1) for c in range(nu - 1)], mat('royal_plain', 'f4ead8', .55, bump=.25, bscale=500, var=.03), solid=.006)
    for r_, w_ in ((nt - 1, .011), (nt - 5, .005)): v2, f2 = tubes([V[r_ * nu:(r_ + 1) * nu] + [0, -.004, 0]], [w_], 8); obj('lapt', v2, f2, gold)
    pts_ = [V[r_ * nu + c_] + [0, -.004 if r_ > 24 else 0, .007 if r_ <= 24 else 0] for r_ in range(4, nt - 7, 5) for c_ in range(6 + 5 * (r_ % 2), nu - 4, 12)]; v2, f2 = balls(pts_, .0095, 8); obj('lapm', v2, f2, gold); seat['root'] = (0, .52, Z + .56 - HZ + .03, 0)
    sit = {**seat, 'RightArm': (-.42, -.25, -.85), 'RightForeArm': (-.22, -.9, -.05), 'RightHand': ('m', 0, -1, -.1, -.12, -.12, 1), 'LeftArm': (.42, -.2, -.85), 'LeftForeArm': (.1, -.95, -.12), 'LeftHand': (0, -1, -.2), 'fist': (.45, 1.12), 'Head': ('e', 10, 0, 0), 'face': {'brow_down': .5}}
    proud = {**sit, 'Head': ('e', -5, 0, 0), 'Spine2': ('e', -5, 0, 0), 'face': {'brow_down': .45, 'smile': .3}}
    bless = {**proud, 'LeftArm': (.55, -.45, -.45), 'LeftForeArm': (.12, -.30, 1), 'LeftHand': (.03, .05, 1), 'fist': (.02, 1.12)}
    act(s, [(10, sit), (12, proud), (13, bless)], b0, b1)
    crowd = [(-1.0, -1.15, '7a1c2c', 'f0a020', 21), (1.0, -1.15, '1d4a6b', 'e2500a', 22), (-1.12, -.15, 'c46a12', '8c1526', 24), (1.12, -.15, '2f6b3a', 'f0e2c4', 25), (-.84, -2.35, '20407c', 'f0a020', 26), (.86, -2.35, '8a2a10', 'f3ead6', 27)]
    for i, (x, y, r, t, sd) in enumerate(crowd):
        g = guard('c%d' % i, r, t, sd, lod=1, full=.1 * (i % 4), skin=['8a5334', '9a6240', '7a4a2e'][i % 3]); yaw = 180 - math.degrees(math.atan2(-x, .5 - y)) ; ro = (x, y, 0, 180 + math.degrees(math.atan2(-(0 - x), .5 - y)) * 1)
        dn = {**STAND, 'root': ro, 'RightArm': (-.3, -.5, -.8), 'RightForeArm': (.45, -.6, .55), 'LeftArm': (.3, -.5, -.8), 'LeftForeArm': (-.45, -.6, .55), 'Spine1': ('e', 14, 0, 0), 'Head': ('e', 12, 0, 0), 'fist': (.1, .1)}
        hi = {**STAND, 'root': ro, 'RightArm': (-.40, -.25, .9), 'RightForeArm': (-.08, -.15, 1), 'LeftArm': (.40, -.25, .9), 'LeftForeArm': (.08, -.15, 1), 'RightHand': (0, 0, 1), 'LeftHand': (0, 0, 1), 'Head': ('e', -14, 0, 0), 'fist': (.9, .9), 'face': {'open': .8, 'smile': .5}}
        mid = {**hi, 'RightArm': (-.6, -.35, .35), 'LeftArm': (.6, -.35, .35), 'RightForeArm': (0, -.2, 1), 'LeftForeArm': (0, -.2, 1)}
        act(g, [(10, dn), (12, hi), (13, mid), (14, hi), (15, mid)], b0, b1)
    petals(230, (-2.4, -4.0, .5), (2.4, 2.4, 7.5), b0, b1, fall=1.1, size=.034); sparks(70, (-2.4, -3, .3), (2.4, 2.4, 4.4), b0, b1, up=.25, seed=5, c='ffd27a', s=8)
    light('AREA', (1.2, -3.0, 2.6), 130, 'ffeedd', 1.2, to=(0, .4, 1.6)); light('AREA', (-.3, -1.6, 2.0), 22, 'fff0e0', .5, to=(0, .4, 1.6)); light('AREA', (-2.6, -2.4, 2.2), 70, 'ffb0a0', 1.6, to=(0, .4, 1.2)); l = light('SPOT', (0, -1.6, 5.2), 380, 'ffe0a0', .3, to=(0, .5, 1.2), spot=34); flash(l, 380, .5, b0, b1)
    if SHOT == 'I': camera([(13, (.42, -1.55, 1.50), (.06, .5, 1.60), 50), (15, (.22, -1.15, 1.56), (.04, .5, 1.64), 50)], b0, b1, punch=.05, focus=(0, .35, 1.75), fstop=2.8)
    else: camera([(11, (0, -6.2, 1.95), (0, .5, 1.85), 46), (15, (0, -4.5, 1.75), (0, .5, 1.68), 48)], b0, b1, punch=.04, focus=(0, .3, 1.7), fstop=3)

if S == 'G':
    sunrise(); s = shivaji(); saf = mat('bhagwa', 'ff6a00', .55, sheen=.1, var=.08, emit=.22)
    flag(-1.5, 3.4, 3.1, 1.0, 1.8, saf, -1, 0); flag(1.6, 3.8, 3.3, 1.0, 1.8, saf, 1, 2)
    petals(90, (-1.6, -1.1, .6), (1.6, 2.5, 4.4), b0, b1, fall=.7, size=.022, wind=(.25, 0)); sparks(90, (-1.6, -1.2, .8), (1.6, 2.5, 2.6), b0, b1, up=.2, seed=6, c='ffd27a', s=10, r=.006)
    ba = {**STAND, 'root': (0, 0, 0, 0), 'cape': {'blow': .7, 'side': .3}}
    a0 = {**ba, 'root': (0, 0, 0, 62), 'Head': ('e', 10, 0, 0), 'face': {'blink': .9, 'brow_down': .3}}
    a1 = {**ba, 'root': (0, 0, 0, 24), 'Head': ('e', 9, 4, 0), 'face': {'blink': .9, 'brow_down': .4}}
    a2 = {**ba, 'root': (0, 0, 0, 10), 'Head': ('e', 3, -10, 0), 'eye_l': ('e', -3, 0, 0), 'eye_r': ('e', -3, 0, 0), 'face': {'brow_down': .75, 'squint': .15}}
    a3 = {**a2, 'Head': ('e', -4, -8, 0), 'Spine2': ('e', -4, 0, 0), 'eye_l': ('e', 4, -2, 0), 'eye_r': ('e', 4, -2, 0), 'face': {'brow_down': .7, 'smile': .3, 'squint': .2}}
    act(s, [(14, a0), (15.95, a1), (19, a2), (21, a3), (23, {**a3, 'Head': ('e', -6, -9, 0)})], b0, b1, wind=1.0, slow=.55)
    light('AREA', (.8, -1.6, 2.0), 15, 'fff0e0', .5, to=(0, 0, 1.68)); light('AREA', (-1.3, .9, 2.0), 60, 'ffb060', .5, to=(0, 0, 1.6)); light('AREA', (1.3, .9, 2.0), 60, 'ffb060', .5, to=(0, 0, 1.6))
    camera([(15, (.0, -2.15, 1.48), (0, 0, 1.60), 50), (20, (0, -1.35, 1.54), (0, 0, 1.65), 50), (26, (0, -1.02, 1.57), (0, 0, 1.665), 50)], b0, b1, punch=.04, focus=(0, -.15, 1.64), fstop=3)


SAF = lambda: mat('bhagwa', 'ff6a00', .55, sheen=.1, var=.08, emit=.35)
def night(top='0a1238', hor='4a3a7a', s=.8, moon=(3, 40, 17), r=2.2):
    sky([(-1, '050a1c'), (0, hor), (.15, '2a2f72'), (.5, top), (1, '060a24')], s); V, F = balls([moon], [r], 40); obj('moon', V, F, glow('moon', 'fff3da', 3.0)); rng = np.random.default_rng(1); a, e = rng.uniform(0, 6.283, 700), rng.uniform(.05, 1.4, 700); V, F = balls(np.c_[90 * np.cos(a) * np.cos(e), 90 * np.sin(a) * np.cos(e), 90 * np.sin(e)], rng.uniform(.06, .2, 700), 5); obj('stars', V, F, glow('star', 'dfe8ff', 4))
def bigrock(y=1.0, r=1.7): 
    V, F = lathe(lambda u, t: (math.cos(u) * (r + 1.6 * t ** .8) * (1 + .10 * math.sin(3 * u + 1) + .06 * math.sin(7 * u + 9 * t) + .04 * math.sin(13 * u - 17 * t)), y + math.sin(u) * (r + 1.6 * t ** .8) * (1 + .10 * math.sin(3 * u + 1)), -5 * t + .10 * math.sin(5 * u + 14 * t)), 90, 40); V[:90, 2] = 0; F.append(tuple(range(90))[::-1]); obj('rock', V, F, stone('rock', '6b4632', 5, 1.0, .85, .25))
def bastion(x, y, top, r=1.0, wl=None, depth=6):
    wl = wl or stone('wl', '8a5a3e', 7, .8, .85, .22); V, F = lathe(lambda u, t: (x + math.cos(u) * (r + .28 * (1 - t) + .07 * (t > .86)), y + math.sin(u) * (r + .28 * (1 - t) + .07 * (t > .86)), top - depth + (depth + .3) * t), 48, 30, True); obj('bast', V, F, wl); n = int(13 * r)
    for u in np.linspace(0, 2 * np.pi, n, endpoint=False): o = box((0, 0, 0), (.36, .26, .5), wl, .07); o.location = (x + math.cos(u) * (r - .05), y + math.sin(u) * (r - .05), top + .5); o.rotation_euler = (0, 0, u + math.pi / 2)
def soldiers(n=3, spear=True, cols=(('5a2430', '2b2b3a'), ('27406b', 'c98a1e'), ('3a4a2a', '8c1526'))):
    out = []
    for i in range(n):
        g = guard('S%d' % i, *cols[i % len(cols)], seed=30 + i, lod=0, full=.5)
        if spear: g.held('Right', 'spear')
        h = {'RightArm': (-.5, -.3, -.8), 'RightForeArm': (-.1, -1, .4), 'RightHand': ('m', 0, -1, .1, 0, 0, 1), 'fist': (.9, .95)}
        out.append(bake(g, {**STAND, **h, 'LeftUpLeg': (.05, -.38, -1), 'RightUpLeg': (-.05, .30, -1), 'LeftLeg': (.02, .1, -1), 'RightLeg': (-.02, .35, -1)}, {**STAND, **h, 'hip': (0, 0, .03), 'LeftUpLeg': (.05, .30, -1), 'RightUpLeg': (-.05, -.38, -1), 'LeftLeg': (.02, .35, -1), 'RightLeg': (-.02, .1, -1)}, 6500))
    return out
def people_crowd(faces=5200):
    out = []; up = {'RightArm': (-.42, -.25, .9), 'RightForeArm': (-.05, -.15, 1), 'LeftArm': (.42, -.25, .9), 'LeftForeArm': (.05, -.15, 1), 'RightHand': (0, 0, 1), 'LeftHand': (0, 0, 1), 'hip': (0, 0, .10), 'Head': ('e', -16, 0, 0), 'face': {'open': .8}}
    mid = {'RightArm': (-.55, -.45, .15), 'RightForeArm': (.1, -.35, 1), 'LeftArm': (.55, -.45, .15), 'LeftForeArm': (-.1, -.35, 1), 'Head': ('e', -10, 0, 0), 'fist': (.5, .5)}
    one = {**mid, 'LeftArm': (.4, -.1, -.9), 'LeftForeArm': (.1, -.5, -.6)}; oneu = {**up, 'LeftArm': (.4, -.1, -.9), 'LeftForeArm': (.1, -.5, -.6), 'fist': (.3, .95)}
    for i, (r, t, k) in enumerate([('c46a12', 'f0e2c4', 0), ('f0e2c4', 'e2500a', 1), ('8c1526', 'f0a020', 0), ('2f6b3a', 'f0e2c4', 1), ('b3121d', 'f0a020', 2), ('b0288a', 'ffc21a', 2), ('1d5c8b', 'e2500a', 0)]):
        g = woman('W%d' % i, r, t, 50 + i) if k == 2 else guard('V%d' % i, r, t, 50 + i, lod=0, full=.15 * (i % 4), skin=['8a5334', '9a6240', '7a4a2e'][i % 3]); out.append(bake(g, {**STAND, **(one if k == 1 else mid)}, {**STAND, **(oneu if k == 1 else up)}, faces))
    return out

if S == 'young':
    sky([(-1, '35406e'), (-.05, 'ffc79a'), (.06, 'ffb48a'), (.22, 'e58a9a'), (.45, '8a78c8'), (.8, '3f57b0'), (1, '2a3f94')], .85, (-.12, 1, .15), 'ffe6b0', 7); mountains(5, ('3c3560', '5f4f86', '8f6b98', 'c98f9c', 'f0b898')); mist(22, -2, 'ffdcc0', 1, h=8); mist(42, 0, 'ffd0b4', 2, 90, 9, .9); mist(16, -4, 'ffe6d4', 4, 40, 6, .8)
    light('SUN', (0, 10, 5), 5, 'ffc08a', .03, to=(1.0, 0, 2.6)); light('AREA', (-1.5, -3.0, 2.0), 120, 'fff0e4', 1.4, to=(0, 0, 1.4)); light('AREA', (2.8, -1.2, 2.4), 70, '9db4ff', 1.5, to=(0, 0, 1.4))
    bigrock(); bastion(-2.6, 7.5, 1.2); bastion(3.2, 10, 1.6, 1.2)
    for k in range(6): box((-3.8 - k * 1.1, 7.9 + k * .4, -1.4), (1.16, .9, 4.4), stone('wl', '8a5a3e', 7, .8, .85, .22), .03); box((4.6 + k * 1.1, 10.4 + k * .4, -1.0), (1.16, .9, 4.4), stone('wl', '8a5a3e', 7, .8, .85, .22), .03)
    s = shivaji(young=True, capec='c93a0a'); fl = flag(-.62, .06, 3.15, .95, 1.75, SAF(), 1, 0); pl = [o for o in scn.collection.objects if o.name.startswith(('fp', 'fb'))]
    for f in range(-2, int(fr(4)) + 3):
        z = 2.2 * (1 - min(1, ease(f / fr(1) - 2.0))) + .02 * math.exp(-3 * max(0, f / fr(1) - 2)) * math.sin(f)
        for o in [fl] + pl: o.location = (0, 0, z); o.keyframe_insert('location', frame=f)
    petals(60, (-2.5, -2.2, .3), (2.5, 3, 4.5), b0, b1, wind=(.5, 0), size=.024); sparks(50, (-2, -1.5, 0), (2, 2.5, 3), b0, b1, up=.25, seed=5, c='ffd27a', s=9)
    leg = {'LeftUpLeg': (.2, -.10, -1), 'RightUpLeg': (-.2, .06, -1), 'LeftLeg': (.08, .08, -1), 'RightLeg': (-.1, .1, -1), 'cape': {'blow': .55, 'side': .35}, 'robe': {'sway': .35}}
    rd = {**leg, 'RightReach': (-.56, -.05, 2.0, -1, .2, -.2), 'RightHand': (0, 0, 1), 'LeftArm': (.35, 0, -1), 'LeftForeArm': (.2, -.3, -.9), 'fist': (.7, .9), 'Head': ('e', -14, -20, 0)}
    pl_ = {**rd, 'RightReach': (-.57, -.07, 1.36, -1, .3, -.4), 'Head': ('e', 4, 0, 0), 'fist': (1, 1), 'face': {'brow_down': .7}}
    act(s, [(-1, {**rd, 'Head': ('e', 8, -10, 0)}), (1, rd), (2, pl_), (3, {**pl_, 'Head': ('e', -6, 6, 0), 'Spine2': ('e', -5, 0, 0), 'face': {'brow_down': .6, 'smile': .5}})], b0, b1, wind=.9)
    camera([(0, (.5, -3.7, .75), (-.05, 0, 1.62), 40), (4, (.1, -2.7, .95), (-.12, 0, 1.62), 40)], b0, b1, punch=.05, focus=(0, -.1, 1.55), fstop=3)

if S == 'army':
    night(moon=(-3.2, 40, 15), hor='7a3a4a', s=.7); mountains(8, ('0d1230', '141a42', '1d2554', '2b3168', '3b3a78'), y0=30, base=-3); ground(stone('dirt', '4a3326', 3, .6, .9, .3), 80, .04)
    ms = soldiers(3); [cheer(m, b0, b1, 0, 0, 1, div=2, decay=.0) for m in ms]
    for i, m in enumerate(ms):
        kb = m.shape_keys.key_blocks['k']
        for f in range(-2, int(fr(4)) + 3): b = f / fr(1); kb.value = .5 - .5 * math.cos(math.pi * b); kb.keyframe_insert('value', frame=f)
    E = link(bpy.data.objects.new('E', None))
    for o in scatter(ms, field(-9, 9.1, 1.6, 26, 0, .98, 2, keep=lambda q: abs(q[0]) > .9 or q[1] > 3.2), 0, 5): o.parent = E
    for f in range(-2, int(fr(4)) + 3, 2): b = f / fr(1); E.location = (0, -.42 * b, .03 * abs(math.sin(math.pi * b))); E.keyframe_insert('location', frame=f)
    rng = np.random.default_rng(3)
    for k in range(26): x, y = rng.uniform(-8, 8), rng.uniform(3, 24); flame((x, y, 2.35), 1.0, b0, b1, k); 
    for x, y in ((-3, 4), (3, 5), (0, 9), (-5, 12), (5, 14), (-1.6, 1.8), (1.8, 2)): l = light('POINT', (x, y, 2.9), 90, 'ff8a35', .4, shadow=False); flash(l, 90, .8, b0, b1)
    for x in (-2.2, 2.4, -5, 5.2): flag(x, 6.5 + abs(x) * .3, 4.3, .8, 1.3, mat('bijf', '1f6b45', .6, emit=.15), 1, x)
    g = guard('KHAN', '3a1a4a', '1c1c28', 41, full=1.0, skin='8a5334', shape={'macrodetails/universal-male-young-maxmuscle-maxweight': .9, 'macrodetails/universal-male-young-averagemuscle-averageweight': 0, 'macrodetails/universal-male-young-maxmuscle-averageweight': .1}); g.cape(mat('cape_k', '2a1038', .55, var=.1), length=1.1); g.held('Right', 'sword'); g.arm.scale = (1.14,) * 3
    w = {'LeftArm': (.45, -.1, -.9), 'LeftForeArm': (.2, -.5, -.8), 'RightArm': (-.5, -.1, -.85), 'RightForeArm': (-.3, -.7, -.5), 'RightHand': ('m', -.1, -1, -.3, -.55, -.3, -.8), 'fist': (.9, 1.1), 'cape': {'blow': .35}, 'face': {'brow_down': 1}, 'Head': ('e', 6, 0, 0)}
    ks = []
    for q in range(-1, 5): sg = 1 if q % 2 else -1; ks.append((q, {**w, 'LeftUpLeg': (.08, -.40 * sg, -1), 'RightUpLeg': (-.08, .40 * sg, -1), 'LeftLeg': (.03, -.05 * sg + .18, -1), 'RightLeg': (-.03, .05 * sg + .18, -1), 'Spine1': ('e', 0, 7 * sg, 0)}))
    def adv(b, s): s['root'] = (0, .9 - .5 * b, .02 * abs(math.cos(math.pi * b)), 0); return s
    act(g, ks, b0, b1, wind=.6, extra=adv); sparks(110, (-4, -2, .2), (4, 8, 4), b0, b1, seed=8)
    light('AREA', (2.2, -4.0, 2.6), 420, 'ffb880', 1.4, to=(0, 0, 1.4)); light('AREA', (0, -1.5, 7), 900, 'ff9a50', 6, to=(0, 7, 0)); light('AREA', (-3, -2, 2), 60, '6f8cff', 1.6, to=(0, 0, 1.4)); light('AREA', (0, 3.2, 3.6), 160, 'ff7a2a', 1.4, to=(0, 0, 1.6))
    camera([(0, (.5, -3.3, .55), (0, 1, 1.75), 32), (4, (-.3, -4.4, .8), (0, 0, 1.62), 32)], b0, b1, punch=.05, focus=(0, 0, 1.6), fstop=4)

if S in ('tent', 'claw'):
    night(moon=(2.0, 40, 9.5), hor='8a4a5a', s=.6); mountains(9, ('0d1230', '141a42', '1d2554', '2b3168', '3b3a78'), y0=30, base=-3); cl = mat('drape', 'b0121f', .55, sheen=.1, var=.15); tiles(stone('cf1', '7a1f1f', 40, .3, .6), stone('cf2', '95301f', 40, .3, .6), .5, 9, -4)
    for sx in (-1, 1):
        for y in (-.4, 2.4): V, F = tubes([[(sx * 1.75, y, 0), (sx * 1.75, y, 2.9)]], [.045], 12, up=[0, 1, 0]); obj('tp', V, F, gold)
        V = [(sx * (1.75 - .32 * math.sin(math.pi * min(1, t * 1.2)) * q), 2.4 + .05 * math.sin(q * 30), 2.9 - 2.9 * t) for t in np.linspace(0, 1, 30) for q in np.linspace(0, 1, 40)]; obj('dr', V, [(j * 40 + i, j * 40 + i + 1, (j + 1) * 40 + i + 1, (j + 1) * 40 + i) for j in range(29) for i in range(39)], cl)
    V = [((q - .5) * 3.7, y, 2.9 + .55 * (1 - abs(q * 2 - 1)) - .16 * math.sin(math.pi * t) * (1 - abs(q * 2 - 1))) for t, y in zip(np.linspace(0, 1, 20), np.linspace(-.6, 2.6, 20)) for q in np.linspace(0, 1, 30)]; obj('roof', V, [(j * 30 + i, j * 30 + i + 1, (j + 1) * 30 + i + 1, (j + 1) * 30 + i) for j in range(19) for i in range(29)], cl, solid=.02)
    V, F = balls([((q - .5) * 3.7, -.6, 2.84 + .55 * (1 - abs(q * 2 - 1)) - .05 * k) for q in np.linspace(0, 1, 46) for k in range(3)], .022, 8); obj('fr', V, F, gold)
    for x in (-1.35, 1.35): torch(x, 1.6, 1.45, b0, b1, 34, 1.1, int(abs(x) * 3 + (x > 0)), 'ffa860')
    sparks(60, (-1.8, -1.4, .2), (1.8, 2.2, 2.7), b0, b1, seed=5); s = shivaji(capec='7a1322'); s.held('Left', 'claws')
    light('AREA', (0, 2.8, 2.6), 90, 'ff8c3a', 1.2, to=(0, 0, 1.3)); light('AREA', (-2.4, -1.8, 1.6), 26, '6f95ff', 1.5, to=(0, 0, 1.3))
    if S == 'tent':
        g = guard('KHAN', '3a1a4a', '1c1c28', 41, full=1.0, skin='8a5334', shape={'macrodetails/universal-male-young-maxmuscle-maxweight': .9, 'macrodetails/universal-male-young-averagemuscle-averageweight': 0, 'macrodetails/universal-male-young-maxmuscle-averageweight': .1}); g.arm.scale = (1.16,) * 3; light('AREA', (.6, -3.2, 2.2), 130, 'ffdcb4', 1.2, to=(0, 0, 1.4))
        hid = {**STAND, 'LeftReach': (.10, .24, 1.05, 1, .5, 0), 'LeftHand': (-.6, .2, -.6), 'fist': (.8, .5), 'RightArm': (-.3, -.1, -1), 'RightForeArm': (-.1, -.35, -.9), 'face': {'brow_down': .6}, 'cape': {'blow': .1}}
        def wk(sx, x0, x1): return lambda b, q: {**q, 'root': (x0 + (x1 - x0) * min(1, b / 1.6), 0, 0, sx)}
        act(s, [(-1, {**hid, 'LeftUpLeg': (.05, -.3, -1), 'RightUpLeg': (-.05, .3, -1)}), (1, {**hid, 'LeftUpLeg': (.05, .25, -1), 'RightUpLeg': (-.05, -.25, -1)}), (2, hid)], b0, b1, wind=.4, extra=wk(62, -.80, -.45)); op = {**STAND, 'LeftArm': (.85, -.45, -.1), 'LeftForeArm': (.35, -.9, .15), 'RightArm': (-.85, -.45, -.1), 'RightForeArm': (-.35, -.9, .15), 'face': {'smile': .8}, 'fist': (.1, .1)}
        act(g, [(-1, {**STAND, 'face': {'brow_down': .5}}), (1, op)], b0, b1, extra=wk(-62, .86, .50)); camera([(0, (0, -4.9, 1.25), (0, 0, 1.42), 44), (2, (0, -4.0, 1.35), (0, 0, 1.45), 44)], b0, b1, focus=(0, -.1, 1.5), fstop=2.8)
    else:
        light('AREA', (.9, -1.9, 1.9), 50, 'ffdcb4', .6, to=(0, 0, 1.6)); light('AREA', (-.7, -1.2, 1.3), 12, 'fff0d8', .3, to=(0, -.3, 1.55))
        a0 = {**STAND, 'LeftReach': (.16, .1, 1.0, 1, .5, 0), 'LeftHand': (-.2, -.2, -1), 'fist': (.75, .5), 'Head': ('e', 16, 0, 0), 'face': {'brow_down': .6}}; a1 = {**a0, 'LeftReach': (.21, -.32, 1.30, .9, .1, -.6), 'LeftHand': (-.35, -.18, 1, 0), 'Head': ('e', 12, -8, 0), 'fist': (.62, .5), 'face': {'brow_down': 1, 'squint': .3}, 'eye_l': ('e', -9, 0, 0), 'eye_r': ('e', -9, 0, 0)}
        act(s, [(1, a0), (2, {**a0, 'LeftReach': (.24, -.18, 1.12, .9, .2, -.6)}), (3, a1)], b0, b1, wind=.4); camera([(2, (.10, -1.7, 1.50), (.03, 0, 1.52), 52), (4, (.06, -1.28, 1.54), (.03, 0, 1.55), 52)], b0, b1, focus=(.08, -.25, 1.55), fstop=4, punch=.05)

if S in ('slash', 'walk'):
    sky([(-1, '1a0508'), (0, '7a1a0a'), (.3, '3a0c14'), (1, '12060e')], .8); ground(stone('dirt', '5a3020', 3, .6, .9, .3), 60, .03); rng = np.random.default_rng(3); cl = mat('drape', 'b0121f', .55, sheen=.1, var=.15)
    for k in range(34): x = rng.uniform(1.0, 5.5) * rng.choice([-1, 1]); y = rng.uniform(3.2, 9); flame((x, y, 0), rng.uniform(2.2, 4.6), b0, b1, k)
    for x, y in ((-2, 3.4), (2, 3.6), (0, 6)): l = light('POINT', (x, y, 1.4), 330, 'ff6a20', .6); flash(l, 330, .9, b0, b1)
    for sx in (-1, 1): V, F = tubes([[(sx * 1.35, 2.7, 0), (sx * 1.35, 2.7, 2.9)]], [.05], 12, up=[0, 1, 0]); obj('tp', V, F, gold); V = [(sx * (1.35 - .75 * q * (1 - .75 * math.sin(math.pi * .5 * min(1, t * 1.3)))), 2.7 + .05 * math.sin(q * 30), 2.9 - 2.8 * t) for t in np.linspace(0, 1, 30) for q in np.linspace(0, 1, 40)]; obj('dr', V, [(j * 40 + i, j * 40 + i + 1, (j + 1) * 40 + i + 1, (j + 1) * 40 + i) for j in range(29) for i in range(39)], cl)
    V = [((q - .5) * 3.0, y, 2.9 + .6 * (1 - abs(q * 2 - 1))) for y in np.linspace(2.6, 5, 8) for q in np.linspace(0, 1, 20)]; obj('roof', V, [(j * 20 + i, j * 20 + i + 1, (j + 1) * 20 + i + 1, (j + 1) * 20 + i) for j in range(7) for i in range(19)], cl, solid=.02)
    sparks(170, (-3, -1.5, 0), (3, 5, 3.4), b0, b1, up=1.4, seed=8); s = shivaji(capec='7a1322'); s.held('Left', 'claws'); light('AREA', (1.3, -2.8, 2.0), 95 if S == 'slash' else 210, 'ffd0a0', .9, to=(0, 0, 1.45)); light('AREA', (-2, -1.4, 1.8), 40, '7d8cff', 1.2, to=(0, 0, 1.4))
    if S == 'slash':
        burst((-.10, -.50, 1.22), .12, 70, 3, .75); wu = {**STAND, 'LeftReach': (.42, -.05, 1.78, .9, .3, -.2), 'LeftHand': (-.1, -.3, 1), 'fist': (.5, .9), 'RightArm': (-.5, .1, -.8), 'RightForeArm': (-.2, -.7, -.3), 'Spine2': ('e', -4, 26, 0), 'Head': ('e', 6, -10, 0), 'face': {'brow_down': 1, 'open': .6}, 'cape': {'blow': .5, 'side': .4}}
        hit = {**wu, 'LeftReach': (-.12, -.50, 1.22, .8, .2, -.3), 'LeftHand': (-.75, -.6, -.35), 'Spine2': ('e', 10, -30, 0), 'Head': ('e', 8, 14, 0), 'cape': {'blow': .8, 'side': -.5}}; up = {**wu, 'LeftReach': (.27, -.40, 1.42, .9, .1, -.6), 'LeftHand': (-.25, -.2, 1), 'Spine2': ('e', 0, 0, 0), 'Head': ('e', 10, -6, 0), 'face': {'brow_down': 1, 'squint': .25}, 'eye_l': ('e', -7, 0, 0), 'eye_r': ('e', -7, 0, 0)}
        act(s, [(-1, wu), (.12, hit), (1, up)], b0, b1, wind=1); camera([(0, (.15, -1.75, 1.38), (.02, 0, 1.46), 40), (2, (0, -1.35, 1.46), (.03, 0, 1.54), 42)], b0, b1, punch=.08, focus=(0, -.25, 1.55), fstop=4.5)
    else:
        ks = []; w = {'LeftArm': (.42, 0, -1), 'LeftForeArm': (.18, -.4, -.9), 'LeftHand': (0, -.35, -1), 'RightArm': (-.42, 0, -1), 'RightForeArm': (-.18, -.4, -.9), 'fist': (.55, .7), 'Head': ('e', 7, 0, 0), 'face': {'brow_down': 1}, 'cape': {'blow': .55, 'side': .35}, 'robe': {'sway': .3, 'back': .3}}
        for q in range(1, 6): sg = 1 if q % 2 else -1; ks.append((q, {**w, 'LeftUpLeg': (.07, -.42 * sg, -1), 'RightUpLeg': (-.07, .42 * sg, -1), 'LeftLeg': (.03, -.05 * sg + .18, -1), 'RightLeg': (-.03, .05 * sg + .18, -1), 'Spine1': ('e', 0, 8 * sg, 0)}))
        act(s, ks, b0, b1, wind=1, extra=lambda b, q: {**q, 'root': (0, 1.7 - .75 * (b - 2), .02 * abs(math.cos(math.pi * b)), 0)}); camera([(2, (0, -2.9, .55), (0, 1.2, 1.45), 36), (4, (0, -2.7, .62), (0, 0, 1.4), 36)], b0, b1, punch=.05, focus=(0, .8, 1.5), fstop=4)

if S in ('gate', 'dance'):
    courtyard(); rng = np.random.default_rng(6)
    for i in range(34):      # strings of paper lanterns
        x, y, z = (i % 9 - 4) * .75, -1.2 + (i // 9) * 1.05, 2.95 + .22 * math.sin(i * 2.1); c = ['ff8a1f', 'ffc21a', 'ff4d3a', 'ff5fa0'][i % 4]; V, F = lathe(lambda u, t: (x + math.cos(u) * .10 * math.sin(math.pi * (.12 + .76 * t)) ** .6, y + math.sin(u) * .10 * math.sin(math.pi * (.12 + .76 * t)) ** .6, z + .24 * t), 20, 10); obj('lan', V, F, glow('lan' + c, c, 2.6)); V, F = tubes([[(x, y, z + .24), (x, y, 4.4)]], [.004], 4, up=[0, 1, 0]); obj('st', V, F, gold)
    torch(-1.18, 1.75, 1.95, b0, b1, 38, 1.3, 1, 'ffa860'); torch(1.18, 1.75, 1.95, b0, b1, 38, 1.3, 2, 'ffa860'); light('AREA', (1.5, -3.6, 2.4), 170, 'ffdcb4', 1.2, to=(0, 0, 1.4)); light('AREA', (-2.4, -1.8, 1.6), 40, 'ff7ab0', 1.5, to=(0, 0, 1.3)); light('AREA', (0, 2.2, 3.1), 130, 'ff8c3a', 1.2, to=(0, 0, 1.4))
    if S == 'gate':
        cot = stone('cot', '6b3a1c', 20, .3); box((0, .4, .42), (2.1, .95, .12), cot, .03); [box((x, y, .2), (.09, .09, .42), cot, .02) for x in (-.98, .98) for y in (0, .8)]; box((0, .4, .53), (2.0, .9, .13), mat('bedw', 'efe3cf', .7, bump=.2), .06); box((-.8, .4, .67), (.36, .7, .17), mat('velvet', 'a50e22', .6, bump=.2), .08)
        k = guard('SK', '1d5c4b', 'e8e0d0', 61, full=1.0, shape={'macrodetails/universal-male-young-maxmuscle-maxweight': .7}); ar = k.arm      # asleep on the cot
        act(k, [(0, {**STAND, 'LeftArm': (.35, -.2, -.9), 'LeftForeArm': (-.55, -.6, -.4), 'RightArm': (-.35, -.2, -.9), 'RightForeArm': (.55, -.6, -.4), 'face': {'blink': 1, 'open': .25}}), (1, {**STAND, 'LeftArm': (.35, -.2, -.9), 'LeftForeArm': (-.55, -.6, -.4), 'RightArm': (-.35, -.2, -.9), 'RightForeArm': (.55, -.6, -.4), 'face': {'blink': 1, 'open': .6}})], b0, b1)
        [f_.driver_remove for f_ in []]; ar.animation_data.action and None
        P0 = link(bpy.data.objects.new('lie', None)); ar.parent = P0; P0.rotation_euler = (math.radians(-90), 0, math.radians(90)); P0.location = (.88, .4, .70)
        for i, sx in enumerate((-1, 1)):
            g = guard('G%d' % i, ['233f78', '1d5c4b'][i], ['c98a1e', '8c1526'][i], 5 + i, skin='95603c'); g.held('Right' if sx < 0 else 'Left', 'spear'); L = 'Right' if sx < 0 else 'Left'; gp = {**STAND, 'root': (sx * .98, .95, 0, -sx * 8), 'fist': (.95, .95), L + 'Arm': (sx * .55, -.25, -.9), L + 'ForeArm': (sx * -.05, -1, .35), L + 'Hand': ('m', 0, -1, .1, 0, 0, 1), 'face': {'brow_down': .9}}; act(g, [(-1, gp), (1, {**gp, 'Head': ('e', 0, 24 * sx, 0)}), (2, {**gp, 'Head': ('e', 0, -24 * sx, 0)}), (3, gp)], b0, b1)
        ms = soldiers(2); scatter(ms, [(sx * x, y, 0) for sx in (-1, 1) for x in (1.75, 2.5) for y in (.6, 1.5)], 0, 6); camera([(0, (0, -5.6, 2.3), (0, .2, 1.30), 42), (4, (-.1, -4.2, 2.3), (-.1, .3, 1.02), 42)], b0, b1, focus=(0, -.1, 1.0), fstop=3.2)
    else:
        s = shivaji(capec='7a1322'); mk = [('b3121d', 'ffc21a', 71, 0), ('d9820a', 'b0288a', 72, 0), ('b0288a', 'ffc21a', 73, 1), ('1d7a6b', 'e2500a', 74, 0), ('e2500a', '1d5c8b', 75, 1), ('f0e2c4', 'b3121d', 76, 0)]; ps = [(-1.12, .10), (1.14, .15), (-1.75, .75), (1.8, .8), (-.55, 1.15), (.6, 1.2)]
        A = {**STAND, 'RightArm': (-.6, -.2, .8), 'RightForeArm': (.35, -.25, 1), 'RightHand': (.4, 0, 1), 'LeftArm': (.75, -.3, -.2), 'LeftForeArm': (.4, -.6, .7), 'hip': (.10, 0, -.06), 'Spine1': ('e', 0, 10, 9), 'Head': ('e', -6, 8, -8), 'LeftUpLeg': (.22, -.25, -1), 'LeftLeg': (.05, .35, -1), 'face': {'smile': 1, 'open': .5}, 'robe': {'flare': .7}}
        B = {**A, 'RightArm': (-.75, -.3, -.2), 'RightForeArm': (-.4, -.6, .7), 'RightHand': (-.2, -.2, 1), 'LeftArm': (.6, -.2, .8), 'LeftForeArm': (-.35, -.25, 1), 'LeftHand': (-.4, 0, 1), 'hip': (-.10, 0, -.06), 'Spine1': ('e', 0, -10, -9), 'Head': ('e', -6, -8, 8), 'LeftUpLeg': (.1, -.02, -1), 'LeftLeg': (.05, .05, -1), 'RightUpLeg': (-.22, -.25, -1), 'RightLeg': (-.05, .35, -1), 'robe': {'flare': .2}}
        for i, ((r, t, sd, w), (x, y)) in enumerate(zip(mk, ps)):
            g = woman('D%d' % i, r, t, sd) if w else guard('D%d' % i, r, t, sd, full=.1 * i, skin=['8a5334', '9a6240'][i % 2]); w or g.windy(); act(g, [(q, {**(A if (q + i) % 2 else B), 'root': (x, y, 0, -x * 14)}) for q in range(3, 10)], b0, b1, pulse=1.5)
        n = {**STAND, 'LeftArm': (.35, -.1, -1), 'LeftForeArm': (-.3, -.85, .1), 'RightArm': (-.35, -.1, -1), 'RightForeArm': (.3, -.85, .1), 'LeftHand': (-.6, -.6, .4), 'RightHand': (.6, -.6, .4), 'fist': (.1, .1), 'cape': {'blow': .1}}
        act(s, [(3, {**n, 'Head': ('e', 16, 0, 0)}), (6, {**n, 'Head': ('e', 9, 10, 4), 'eye_l': ('e', -8, -8, 0), 'eye_r': ('e', -8, -8, 0), 'face': {'smile': 1, 'brow_down': .5, 'squint': .3}}), (7, {**n, 'Head': ('e', 7, -10, -4), 'eye_l': ('e', -7, 8, 0), 'eye_r': ('e', -7, 8, 0), 'face': {'smile': 1, 'brow_down': .5}})], b0, b1, wind=.4)
        petals(170, (-2, -2.4, .6), (2, 2.4, 5), b0, b1, seed=4, size=.03, cols=('ff8a00', 'ffb000', 'ff4f8a')); camera([(4, (-.5, -4.1, 1.3), (0, 0, 1.3), 42), (8, (.35, -2.45, 1.45), (0, 0, 1.45), 42)], b0, b1, punch=.07, focus=(0, -.15, 1.5), fstop=3)

if S in ('pfpA', 'pfpB'):      # profile pictures
    A_ = S == 'pfpA'; sky([(-1, '14040c'), (0, '5a1010'), (.12, '3a0c1c'), (.4, '160824'), (1, '080618')], .8); r = 2.25 if A_ else 2.35
    V, F = balls([(0, 24, 2.95 if A_ else 4.0)], [r], 80); obj('sun', V, F, glow('sunp', 'ff6a08', 1.25)); V, F = tubes([[(math.cos(u) * r * 1.03, 23.5, (2.95 if A_ else 4.0) + math.sin(u) * r * 1.03) for u in np.linspace(0, 2 * np.pi, 121)]], [.07], 10); obj('ring', V, F, glow('ringp', 'ffc04a', 7)); s = shivaji(capec='c93a0a'); s.held('Right'); sparks(160, (-1.6, -.9, .3), (1.6, 2.2, 3.2), b0, b1, up=.6, seed=11, c='ff9a30')
    w = {**STAND, 'cape': {'blow': .9, 'side': .5, 'wide': .6}, 'robe': {'sway': .5, 'back': .4}}
    light('AREA', (1.2, -2.2, 2.3), 75, 'ffe2c0', .7, to=(0, 0, 1.6)); light('AREA', (-1.5, .9, 2.1), 130, 'ff6a1a', .7, to=(0, 0, 1.6)); light('AREA', (1.5, .9, 2.1), 130, 'ff8a2a', .7, to=(0, 0, 1.6)); light('AREA', (-1.6, -1.6, 1.5), 16, '7d8cff', .9, to=(0, 0, 1.6))
    if A_:
        act(s, [(0, {**w, 'Head': ('e', 7, 5, 0), 'eye_l': ('e', -6, -4, 0), 'eye_r': ('e', -6, -4, 0), 'face': {'brow_down': 1, 'squint': .25}})], b0, b1, pulse=0); camera([(0, (0, -2.6, 1.62), (0, 0, 1.70), 92)], b0, b1, punch=0, hand=0, focus=(0, -.12, 1.65), fstop=4)
    else:
        act(s, [(0, {**w, 'RightArm': (-.55, -.2, .8), 'RightForeArm': (-.05, -.15, 1), 'RightHand': ('m', -.3, -.9, .2, .25, .1, 1), 'LeftArm': (.6, .1, -.75), 'LeftForeArm': (-.62, -.42, -.42), 'LeftHand': (-.7, -.1, -.6), 'fist': (.75, 1.12), 'Head': ('e', 2, -8, 0), 'face': {'brow_down': 1}})], b0, b1, pulse=0); camera([(0, (-.12, -5.2, 1.35), (-.12, 0, 1.80), 104)], b0, b1, punch=0, hand=0, focus=(0, -.1, 1.6), fstop=5.6)

if S == 'raid':
    courtyard(); torch(-1.18, 1.75, 1.95, b0, b1, 38, 1.3, 1, 'ffa860'); torch(1.18, 1.75, 1.95, b0, b1, 38, 1.3, 2, 'ffa860'); light('AREA', (1.5, -3.8, 2.4), 190, 'ffdcb4', 1.2, to=(0, 0, 1.4)); light('AREA', (-2.4, -1.8, 1.6), 45, '6f95ff', 1.5, to=(0, 0, 1.3)); light('AREA', (0, 2.2, 3.1), 150, 'ff7a2a', 1.2, to=(0, 0, 1.4))
    cot = stone('cot', '6b3a1c', 20, .3); box((0, 1.25, .42), (2.1, .95, .12), cot, .03); [box((x, y, .2), (.09, .09, .42), cot, .02) for x in (-.98, .98) for y in (.85, 1.65)]; box((0, 1.25, .53), (2.0, .9, .13), mat('bedw', 'efe3cf', .7, bump=.2), .06); box((-.8, 1.25, .67), (.36, .7, .17), mat('velvet', 'a50e22', .6, bump=.2), .08)
    s = shivaji(capec='7a1322'); s.held('Right'); g = guard('SK', '1d5c4b', 'e8e0d0', 61, full=1.0, shape={'macrodetails/universal-male-young-maxmuscle-maxweight': .7}); n0 = set(bpy.data.objects); g.held('Right'); sw = set(bpy.data.objects) - n0; g.windy(); D = 1.55; sparks(130, (-2, -1.5, .1), (2, 2.4, 3.2), b0, b1, up=.9, seed=8)
    lg = {'LeftUpLeg': (.16, -.52, -1), 'LeftLeg': (.05, .22, -1), 'RightUpLeg': (-.22, .42, -1), 'RightLeg': (-.08, .30, -1), 'hip': (0, 0, -.09), 'LeftArm': (.7, .3, -.4), 'LeftForeArm': (.6, -.4, .35), 'fist': (.5, 1.12), 'face': {'brow_down': 1, 'open': .4}, 'cape': {'blow': .6, 'side': .3}, 'robe': {'back': .4, 'flare': .3}}; sc = {**lg, 'face': {'open': 1, 'wide': 1, 'brow_up': 1}}
    hi = strike((-.12, -.42, 1.55), 1.90, D, (0, -.7, .7)); lo = strike((-.36, -.42, 1.20), 1.30, D, (.1, -1, -.1)); up = {'RightReach': (-.42, .12, 1.88, -1, .2, .1), 'RightHand': ('m', -.1, -.2, 1, -.1, .75, .65)}; X = -D / 2
    point = {**lg, 'RightArm': (-.62, -.8, -.12), 'RightForeArm': (-.30, -1, .02), 'RightHand': ('m', 0, -.6, .8, .05, -1, .10), 'face': {'brow_down': 1}, 'cape': {'blow': .4, 'side': .3}}
    act(s, [(-1, {**lg, **up, 'root': (-2.3, .1, .5, 90)}), (0, {**lg, **up, 'root': (X - .25, 0, .10, 90)}), (1, {**lg, **hi, 'root': (X, 0, 0, 90)}), (1.55, {**lg, **up, 'root': (X - .1, 0, 0, 90)}), (2, {**lg, **lo, 'root': (X, 0, 0, 90)}), (3, {**point, 'root': (X + .15, .1, 0, 38)})], b0, b1, wind=1)
    ks = [(-1, {**STAND, **up, 'root': (-X, 0, 0, -20), 'fist': (.5, 1.1), 'face': {'brow_down': .4}}), (0, {**sc, **up, 'root': (-X + .15, 0, 0, -90)}), (1, {**sc, **hi, 'root': (-X, 0, 0, -90)}), (1.55, {**sc, **up, 'root': (-X + .1, 0, 0, -90)}), (2, {**sc, **lo, 'root': (-X, 0, 0, -90)})]
    for i, q in enumerate((2.5, 3, 3.5, 4, 4.5)):
        sg = 1 if i % 2 else -1; ks.append((q, {**STAND, 'fist': (.1, 1.12), 'face': {'open': 1, 'wide': 1, 'brow_up': 1}, 'LeftUpLeg': (.08, -.75 * sg, -1), 'RightUpLeg': (-.08, .75 * sg, -1), 'LeftLeg': (.03, .5 if sg > 0 else 1.1, -1), 'RightLeg': (-.03, 1.1 if sg > 0 else .5, -1), 'LeftArm': (.55, -.5, .75), 'LeftForeArm': (.1, -.4, 1), 'RightArm': (-.6, -.3, .55), 'RightForeArm': (-.2, -.4, 1), 'RightHand': ('m', 0, -.4, 1, -.4, .2, .9), 'Head': ('e', -4, -34 if i % 2 else 10, 0), 'Spine1': ('e', 6, 10 * sg, 0), 'robe': {'back': .7, 'flare': .4}, 'root': (-X, 0, 0, 12)}))
    for o in sw:
        for f in range(int(fr(1.5)), int(fr(3))): o.hide_render = f >= fr(2.35); o.keyframe_insert('hide_render', frame=f)
    def flee(b, q):
        if b > 2: t = b - 2; q['root'] = (-X - .10 * t, -1.05 * t ** 1.3, .05 * abs(math.sin(2 * math.pi * b)), q['root'][3])
        return q
    act(g, ks, b0, b1, wind=1, extra=flee); burst((0, 0, 1.90), 1, 90, 1, 1.2); burst((0, 0, 1.30), 2, 110, 2, 1.3)
    camera([(0, (-.3, -5.0, 1.35), (-.05, 0, 1.38), 44), (2, (0, -4.6, 1.35), (0, 0, 1.36), 44), (4, (0, -5.6, 1.25), (.05, 0, 1.36), 44)], b0, b1, punch=.07, focus=(0, -.2, 1.5), fstop=5.6)

if S == 'bed':
    sky([(-1, '1a0a10'), (0, '3a1420'), (1, '1a0a18')], .5); wall(-6, 6, 4.4, [(-1.7, 1.2, 2.5, .5), (1.7, 1.2, 2.5, .5)], 2.6, .4, stone('plaster', '8f4636', 10, .3), gold, .028); V, F = [(-6, 9, -1), (6, 9, -1), (6, 9, 8), (-6, 9, 8)], [(0, 1, 2, 3)]; obj('bd', V, F, glow('dawn', 'ff9a6a', 1.1), False); tiles(stone('cf1', '8b1f1f', 40, .3, .6), stone('cf2', 'a32a22', 40, .3, .6), .5, 9, -3)
    cot = stone('cot', '6b3a1c', 20, .3); box((0, .9, .42), (2.2, 1.15, .14), cot, .03); [box((x, y, .55), (.11, .11, 1.1), gold, .03) for x in (-1.05, 1.05) for y in (.4, 1.42)]; box((0, .9, .55), (2.1, 1.08, .15), mat('bedw', 'efe3cf', .7, bump=.2), .06); box((-.82, .9, .70), (.36, .8, .18), mat('velvet', 'a50e22', .6, bump=.2), .08)
    [setattr(o, 'location', (o.location[0] + .1, o.location[1] + .9, o.location[2])) for o in sweets((0, 0), .42, .66, 90, seed=3)]; 
    V = [(-.62 + 1.62 * i / 59, .34 + 1.12 * j / 39, .80 + .22 * math.exp(-(((j / 39 - .5) / .30) ** 2)) * (1 - .35 * i / 59) + .012 * math.sin(i * .9 + j * .5) - .28 * sst(.42, .5, abs(j / 39 - .5))) for j in range(40) for i in range(60)]; bl = obj('blanket', V, [(j * 60 + i, j * 60 + i + 1, (j + 1) * 60 + i + 1, (j + 1) * 60 + i) for j in range(39) for i in range(59)], mat('blank', '1d3f7a', .7, sheen=.1, bump=.3, bscale=200, var=.1), solid=.01); bl.shape_key_add(name='B'); k = bl.shape_key_add(name='fly'); v = np.array(V); u = (v[:, 0] + .62) / 1.62; k.data.foreach_set('co', (v + np.c_[1.0 + .3 * u, -.1 + .12 * np.sin(8 * u), .75 + .55 * np.sin(2.6 * u) - .3 * u]).ravel())
    for f in range(-2, int(fr(4)) + 3): e = ease(f / fr(1) - 2); k.value = min(1, e); k.keyframe_insert('value', frame=f); bl.location = (.9 * max(0, f / fr(1) - 2) * e, 0, -.9 * max(0, f / fr(1) - 2) ** 2 * e); bl.keyframe_insert('location', frame=f)
    for i, sx in enumerate((-1, 1)):
        g = guard('G%d' % i, ['1d5c4b', '233f78'][i], ['8c1526', 'c98a1e'][i], 5 + 4 * i, skin=['8a5334', '95603c'][i]); base = {**STAND, 'root': (sx * .74, .10, 0, 180 + sx * 34)}; lean = {**base, 'Spine1': ('e', 14, 0, 0), 'Head': ('e', 10, 0, 0), 'RightArm': (0, -.8, -.5), 'RightForeArm': (.1, -1, -.2), 'LeftArm': (.1, -.7, -.6), 'LeftForeArm': (0, -1, -.1), 'face': {'brow_down': .8}}
        def rt(d, a): a = math.radians(a); return (d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2])
        sh = {**STAND, 'root': (sx * .70, .0, 0, sx * 20), 'RightReach': (-.16, -.06, 1.80, -1, 0, .1), 'LeftReach': (.16, -.06, 1.80, 1, 0, .1), 'RightHand': (.6, .1, .5), 'LeftHand': (-.6, .1, .5), 'Head': ('e', -4, -sx * 14, 0), 'face': {'open': 1, 'wide': 1, 'brow_up': 1}, 'fist': (.3, .3)}
        act(g, [(-1, base), (1, lean), (2, {**lean, 'Spine1': ('e', -8, 0, 0)}), (3, sh)], b0, b1, pulse=1.4)
    for i, x in enumerate((-1.55, 1.55)): torch(x, 1.9, 1.5, b0, b1, 30, 1.1, i, 'ffa860')
    sparks(40, (-1.6, -1, .2), (1.6, 2, 2.6), b0, b1, up=.3, seed=3, c='ffd27a'); light('AREA', (1.2, -2.8, 2.4), 170, 'ffe0c0', 1.1, to=(0, .3, 1.1)); light('AREA', (0, 4.5, 2.6), 160, 'ff9a60', 2, to=(0, 0, 1)); camera([(0, (0, -4.9, 2.0), (0, .4, 1.12), 40), (4, (0, -4.0, 1.75), (0, .4, 1.22), 40)], b0, b1, focus=(0, .2, 1.3), fstop=4, punch=.05)

if S == 'ridge':
    night(moon=(1.0, 40, 12.5), r=5.2, hor='6a5aa8', s=.95); mountains(3, ('141b46', '1d2860', '2b3a80', '40509c', '5a68b4')); mist(22, -2.0, '7d8fd8', 1, h=8); mist(42, 0, '8a9ae0', 2, 90, 9, .9); mist(16, -4, '8a9ce4', 4, 40, 6, .8); bigrock(); light('SUN', (0, 10, 5), 4.5, 'b8c8ff', .03, to=(-.4, 0, 1.5)); light('AREA', (-1.5, -3.0, 2.0), 70, 'ffd8b0', 1.4, to=(0, 0, 1.5)); light('AREA', (2.4, -1.4, 2), 60, '8fa8ff', 1.4, to=(0, 0, 1.4))
    s = shivaji(); wd = {**STAND, 'cape': {'blow': .8, 'side': .5}, 'robe': {'sway': .5, 'back': .2}, 'LeftArm': (.35, 0, -1), 'LeftForeArm': (.18, -.25, -1), 'RightArm': (-.35, 0, -1), 'RightForeArm': (-.18, -.25, -1), 'fist': (.9, .9)}
    act(s, [(-1, {**wd, 'root': (0, .3, 0, 172), 'cape': {'blow': .45, 'side': .6}, 'robe': {'sway': .5}}), (2, {**wd, 'root': (0, .1, 0, 40), 'Head': ('e', 8, -20, 0)}), (3, {**wd, 'root': (0, 0, 0, 8), 'Head': ('e', 6, -6, 0), 'face': {'brow_down': 1, 'squint': .2}, 'eye_l': ('e', -5, 0, 0), 'eye_r': ('e', -5, 0, 0)})], b0, b1, wind=1.1)
    sparks(60, (-2, -1.5, 0), (2, 2.5, 3), b0, b1, up=.3, seed=5, c='bcd0ff', s=9); camera([(0, (.2, -4.3, .8), (0, 0, 1.6), 38), (2, (.1, -3.3, 1.0), (0, 0, 1.55), 40), (4, (0, -1.7, 1.45), (0, 0, 1.6), 46)], b0, b1, focus=(0, -.1, 1.6), fstop=3)

def hillfort(x, y, z, w=5.0, seed=0, rock='3a2a3a', wallc='7a5548'):
    rng = np.random.default_rng(seed); a = rng.uniform(0, 6, 5); m = stone('hr' + rock, rock, 1.2, 1.0, .9, .3); wl = stone('hw' + wallc, wallc, 4, .6, .85, .2)
    V, F = lathe(lambda u, t: (x + math.cos(u) * w * (.62 + 1.1 * t ** 1.6 + .05 * math.sin(3 * u + a[0]) + .05 * math.sin(7 * u + 6 * t + a[1]) + .02 * math.sin(17 * u + a[2])), y + math.sin(u) * w * (.5 + 1.0 * t ** 1.6 + .05 * math.sin(4 * u + a[3])), z - 9 * t + .15 * math.sin(9 * u + 9 * t)), 110, 40); F.append(tuple(range(110))[::-1]); obj('hill', V, F, m)
    pts = [(x + math.cos(u) * w * .56, y + math.sin(u) * w * .44) for u in np.linspace(0, 2 * np.pi, 11)[:-1]]
    for i, (px, py) in enumerate(pts):
        V, F = lathe(lambda u, t: (px + math.cos(u) * (.42 - .06 * t + .05 * (t > .85)), py + math.sin(u) * (.42 - .06 * t + .05 * (t > .85)), z - .4 + 1.7 * t), 20, 12, True); obj('tw', V, F, wl); qx, qy = pts[(i + 1) % 10]; L = math.hypot(qx - px, qy - py); o = box((0, 0, 0), (L, .26, 1.2), wl, .02); o.location = ((px + qx) / 2, (py + qy) / 2, z + .3); o.rotation_euler = (0, 0, math.atan2(qy - py, qx - px))
        for k in np.linspace(.12, .88, 6): o = box((0, 0, 0), (.16, .26, .2), wl, .02); o.location = (px + (qx - px) * k, py + (qy - py) * k, z + .98); o.rotation_euler = (0, 0, math.atan2(qy - py, qx - px))
    box((x, y, z + .7), (w * .42, w * .3, 1.5), wl, .04); V, F = lathe(lambda u, t: (x + math.cos(u) * w * .15 * math.cos(t * 1.5), y + math.sin(u) * w * .15 * math.cos(t * 1.5), z + 1.45 + w * .17 * math.sin(t * 1.5)), 30, 12, True); obj('dm', V, F, wl)
FORTS = [(-2.6, 12, -.6, 4.4), (4.2, 19, .4, 5.2), (-6.0, 27, 1.6, 6.0), (3.0, 36, 3.4, 6.6), (-12, 40, 3.2, 6.5), (12.5, 34, 2.0, 6.2)]

if S in ('lost', 'forts'):
    if S == 'lost': night(moon=(5.5, 60, 21), r=3.4, hor='54508c', s=.75); cols = ('141b46', '1d2860', '2b3a80', '40509c', '5a68b4'); mc = '5a68a8'
    else: sky([(-1, '7a3440'), (-.05, 'ffb56b'), (.06, 'ffc27a'), (.20, 'ff9c5e'), (.42, 'd9708a'), (.75, '6a62b0'), (1, '3f4d9c')], .8, (.02, 1, .20), 'ffd890', 7); cols = ('5a2a3a', '8a4a50', 'c4735c', 'e59a6a', 'f3b880'); mc = 'ffd0a0'
    mountains(11, cols, y0=52, base=-8); [mist(y, z, mc, i, 60 + y, 7, .85) for i, (y, z) in enumerate(((9, -5), (16, -4.5), (24, -3.5), (32, -2), (45, -1)))]; light('SUN', (0, 10, 5), 5.2 if S == 'lost' else 5.0, 'a8bcff' if S == 'lost' else 'ffb066', .03, to=(-1, 0, 2.6)); light('SUN', (0, 0, 9), 1.7 if S == 'lost' else 1.5, '8fa8ff' if S == 'lost' else 'ffd0b0', .2, to=(1.5, 6, 5))
    for i, (x, y, z, w) in enumerate(FORTS):
        hillfort(x, y, z, w, i, *(('3a4478', '7480bc') if S == 'lost' else ('6b3a30', 'b07850')))
        n0 = set(bpy.data.objects); top = z + 1.4 + w * .17
        if S == 'lost':
            for k in range(5): a = k * 1.3; flame((x + math.cos(a) * w * .5, y - abs(math.sin(a)) * w * .4, z + 1.3), 1.3, b0, b1, k)
            fl = flag(x, y, top + 2.6, 1.3, 2.3, mat('foef', '20304a', .6, emit=.05), 1, i); bt = [.0, 1, 2, 3, 3, 2][i]      # lights go out, one fort per beat
            g_ = [o for o in set(bpy.data.objects) - n0 if o.name.startswith('flame')]
            l = light('POINT', (x, y - w * .5, z + 1.6), 0, 'ff9a50', .6)
            for f in range(-2, int(fr(4)) + 3): on = 1 - min(1, max(0, (f / fr(1) - bt - .0) * 6)); l.data.energy = 500 * on; l.data.keyframe_insert('energy', frame=f); [(setattr(o, 'hide_render', on < .5), o.keyframe_insert('hide_render', frame=f)) for o in g_ if f % 2 == 0]
        else:
            bt = [0, 1, 2, 3, 2.5, 1.5][i]; fl = flag(x, y, top + 4.2 + .02 * y, 2.0 + .03 * y, 3.6 + .05 * y, SAF(), -1 if i == 0 else 1, i); mv_ = [fl] + [o for o in set(bpy.data.objects) - n0 if o.name.startswith(('fp', 'fb'))]
            for f in range(-2, int(fr(4)) + 3):
                e = ease(f / fr(1) - bt); dz = -(6.5 + .03 * y) * (1 - e)
                for o in mv_: o.location = (0, 0, dz); o.keyframe_insert('location', frame=f)
            burst((x, y - .2, top + 1.0), bt, 60, i, 2.2 + .05 * y, life=1.1); l = light('POINT', (x, y - w * .6, top + 1.5), 0, 'ffb050', .8)
            for f in range(-2, int(fr(4)) + 3): t = f / fr(1) - bt; l.data.energy = 350 * math.exp(-1.6 * t) if t >= 0 else 0; l.data.keyframe_insert('energy', frame=f)
    if S == 'lost': camera([(0, (0, -3, 5.2), (0, 20, 1.6), 34), (4, (0, -1, 5.8), (0, 20, 1.8), 34)], b0, b1, fstop=None, punch=.05)
    else: petals(90, (-4, 0, 2), (4, 9, 9), b0, b1, size=.06, wind=(.8, 0)); camera([(0, (-1.0, -2.5, 3.6), (-1.6, 14, 2.6), 34), (4, (.3, .6, 6.4), (-.3, 26, 4.6), 30)], b0, b1, fstop=None, punch=.07)

if S == 'duel':
    night(moon=(4, 40, 17), hor='8a3a3a', s=.6); ground(stone('dirt', '6a4632', 3, .6, .9, .3), 44, .02); wl = stone('wl', '6a4636', 7, .8, .85, .22)
    for u in np.linspace(0, 2 * np.pi, 40, endpoint=False):
        x, y = 8.2 * math.sin(u), 8.2 * math.cos(u); o = box((0, 0, 0), (1.34, .7, 3.0), wl, .03); o.location = (x, y, 1.5); o.rotation_euler = (0, 0, -u)
        for k in (-.33, .33): o = box((0, 0, 0), (.4, .4, .55), wl, .06); o.location = (x + math.cos(u) * k, y - math.sin(u) * k, 3.25); o.rotation_euler = (0, 0, -u)
    for i, u in enumerate(np.linspace(0, 2 * np.pi, 9, endpoint=False)):
        x, y = 3.9 * math.sin(u + .2), 3.9 * math.cos(u + .2); br = mat('brass', 'd99a34', .28, 1); V, F = lathe(lambda a, t: (x + math.cos(a) * (.10 + .30 * t ** .6), y + math.sin(a) * (.10 + .30 * t ** .6), .15 + .45 * t), 24, 8); obj('bowl', V, F, br, solid=.02); flame((x, y, .50), 2.7, b0, b1, i)
        if i % 2 == 0: l = light('POINT', (x, y, 1.3), 170, 'ff8030', .3); flash(l, 170, .9, b0, b1)
    for u in np.linspace(0, 2 * np.pi, 8, endpoint=False): flag(7.7 * math.sin(u), 7.7 * math.cos(u), 5.2, .9, 1.5, SAF(), 1, u, f1=140)
    ms = soldiers(2, False, (('c46a12', 'f0e2c4'), ('27406b', '8c1526'))); [cheer(m, b0, b1, i * .5, 0, 1) for i, m in enumerate(ms)]
    for i, u in enumerate(np.linspace(0, 2 * np.pi, 46, endpoint=False)): o = scatter(ms, [(5.7 * math.sin(u), 5.7 * math.cos(u), 0)], -math.degrees(u), 10, i)
    s = shivaji(capec='c93a0a'); s.held('Right'); g = guard('FOE', '27315c', '1c1c28', 81, full=.7, skin='8a5334'); g.held('Right'); g.windy(); g.cape(mat('cape_k', '2a1038', .55, var=.1), length=1.05); D = 1.75
    lg = {'LeftUpLeg': (.16, -.52, -1), 'LeftLeg': (.05, .22, -1), 'RightUpLeg': (-.22, .42, -1), 'RightLeg': (-.08, .30, -1), 'hip': (0, 0, -.09), 'LeftArm': (.7, .3, -.4), 'LeftForeArm': (.6, -.4, .35), 'fist': (.5, 1.12), 'face': {'brow_down': 1, 'open': .5}, 'cape': {'blow': .5, 'side': .3}, 'robe': {'back': .4, 'flare': .3}}; lg2 = {**lg, 'LeftUpLeg': (.22, .42, -1), 'LeftLeg': (.08, .30, -1), 'RightUpLeg': (-.16, -.52, -1), 'RightLeg': (-.05, .22, -1)}
    K = [(strike((-.12, -.42, 1.62), 1.98, D, (0, -.7, .7)), 1.98, 0), (strike((-.36, -.42, 1.10), 1.12, D, (.1, -1, -.1)), 1.12, 0), (strike((.10, -.44, 1.30), 1.50, D, (-.1, -1, .1), (-.4, 0, -.9)), 1.50, 0), (strike((-.30, -.42, 1.45), 1.72, D, (0, -.8, .5)), 1.72, 0)]
    W = [{'RightReach': (-.42, .12, 1.88, -1, .2, .1), 'RightHand': ('m', -.1, -.2, 1, -.1, .75, .65), 'Spine2': ('e', -8, -24, 0)}, {'RightReach': (-.52, .05, 1.18, -1, .5, 0), 'RightHand': ('m', -.7, -.6, 0, -.6, .7, .3), 'Spine2': ('e', 0, -32, 0)}, {'RightReach': (.22, -.18, 1.62, -.5, -.2, -.8), 'RightHand': ('m', .4, -.3, .8, .8, .3, .5), 'Spine2': ('e', 0, 28, 0)}, {'RightReach': (-.34, .1, 1.95, -1, .1, .2), 'RightHand': ('m', -.2, -.1, 1, .2, .8, .5), 'Spine2': ('e', -10, -18, 0)}]
    def keys(o, yaw, sgn):
        ks = []
        for q in range(-1, 9):
            st, zc, _ = K[q % 4]; L = lg if q % 2 == 0 else lg2; rt_ = (sgn * D / 2, 0, 0, yaw); ks.append((q, {**L, **st, 'root': rt_, 'Spine2': ('e', 6, 8 if q % 2 else -6, 0), 'Head': ('e', 2, 0, 0)}))
            ks.append((q + .62, {**L, **W[(q + 1) % 4], 'root': (sgn * (D / 2 + .16), 0, 0, yaw), 'Head': ('e', 0, 0, 0)}))
        act(o, ks, b0, b1, wind=1)
    keys(s, 90, -1); keys(g, -90, 1)
    for q in range(0, 8): burst((0, 0, K[q % 4][1]), q, 70 if q % 4 else 120, q, 1.15 if q % 4 else 1.6)
    sparks(150, (-4, -4, 0), (4, 4, 3.5), b0, b1, up=1.1, seed=8); light('AREA', (0, 0, 5.2), 260, 'ffc890', 2.2, to=(0, 0, 0)); light('AREA', (-4, -4, 3), 90, '7d9cff', 2, to=(0, 0, 1.3)); light('AREA', (4, 4, 3), 90, 'ff9a50', 2, to=(0, 0, 1.3))
    orbit(b0, b1, (0, 0, 1.32), lambda b: 20 + whip(b, 100, .22), lambda b: 3.9 - .9 * sst(3.5, 7.5, b) - .5 * math.exp(-4 * (b % 1)), lambda b: 1.15 + .75 * math.sin(b * .8), lambda b: 30.5, fstop=5.6, punch=.07, roll=lambda b: 5 * math.sin(math.pi * b), tz=.0)

if S in ('sea', 'prow'):
    sky([(-1, '16324a'), (-.05, 'ffc27a'), (.06, 'ffb56b'), (.22, 'f58a6a'), (.45, 'b8609a'), (.8, '4a4fa8'), (1, '33449c')], .85, (.10, 1, .13), 'ffd890', 8); ocean(b0, b1, 46, .75, 1.2, y=0, speed=1.6, n=4); light('SUN', (0, 10, 4), 5.0, 'ffb066', .03, to=(-1.0, 0, 1.8)); light('SUN', (0, 0, 9), 2.0, 'ffd8c0', .3, to=(1.5, 6, 5))
    if S == 'sea':
        for i, (x, y, L) in enumerate(((0, 4, 8), (-6.5, 11, 8), (6.8, 13, 8), (-13, 22, 8), (13.5, 24, 8), (1.5, 24, 8), (-6, 34, 8), (9, 36, 8))): sail_on(ship('sh%d' % i, L, b0=b0, b1=b1, seed=i), x, y, b0, b1, -2.2, -.05, i, [4, -6, 7, -4, 5, 0, 3, -3][i])
        petals(20, (-3, -6, 2), (3, 0, 6), b0, b1, size=.05); camera([(0, (2.6, -10.5, 1.15), (0, 2, 3.1), 30), (2, (1.2, -8.5, .95), (0, 2, 3.2), 30)], b0, b1, fstop=None, punch=.06)
    else:
        E = ship('me', 8, b0=b0, b1=b1); [setattr(o, 'hide_render', True) for o in E.children if False]; sail_on(E, 0, 3.0, b0, b1, 0, 0, 0, 0, 1.2); s = shivaji(); s.held('Right'); s.arm.parent = E
        for i, (x, y) in enumerate(((-9, 12), (9.5, 15), (-15, 26), (16, 30))): sail_on(ship('sh%d' % i, 8, b0=b0, b1=b1, seed=i), x, y, b0, b1, -.8, -.05, i, [-6, 7, -4, 5][i])
        w = {**STAND, 'LeftUpLeg': (.18, -.35, -1), 'LeftLeg': (.05, .25, -1), 'RightUpLeg': (-.18, .18, -1), 'RightLeg': (-.06, .15, -1), 'RightArm': (-.2, -1, .12), 'RightForeArm': (-.02, -1, .18), 'RightHand': ('m', 0, -.6, .8, .05, -1, .25), 'LeftArm': (.62, .12, -.75), 'LeftForeArm': (-.62, -.42, -.42), 'LeftHand': (-.7, -.1, -.6), 'fist': (.75, 1.12), 'cape': {'blow': .95, 'side': .35}, 'robe': {'back': .6, 'sway': .4}, 'root': (0, -2.1, 1.02, 0), 'face': {'brow_down': .9, 'open': .3}}
        act(s, [(1, {**w, 'RightArm': (-.5, -.3, .8), 'RightForeArm': (-.1, -.2, 1), 'RightHand': ('m', -.6, -.6, .3, -.1, .1, 1)}), (2.06, {**w, 'RightArm': (-.5, -.3, .8), 'RightForeArm': (-.1, -.2, 1), 'RightHand': ('m', -.6, -.6, .3, -.1, .1, 1)}), (3, w)], b0, b1, wind=1.2); light('AREA', (1.8, -3.6, 3.6), 170, 'ffeedd', 1.4, to=(0, .9, 2.5)); sparks(60, (-3, -4, 0), (3, 2, 4), b0, b1, up=.6, seed=5, c='e8f4ff', s=5, drift=.6)
        camera([(2, (1.3, -2.9, 1.75), (0, .9, 2.55), 40), (4, (.8, -2.5, 1.85), (0, .9, 2.62), 40)], b0, b1, punch=.06, focus=(0, .8, 2.6), fstop=4)

if S in ('back', 'front', 'below', 'slow'):
    ZG = -3.4; me_ = people_crowd(9000 if S == 'below' else 4600); [cheer(m, b0, b1, (i % 3) * .06, .12, 1.0, decay=2.2 if S != 'slow' else 1.0, div=1 if S != 'slow' else 4) for i, m in enumerate(me_)]; dirt = stone('dirt', '8a5a3a', 3, .6, .9, .3); wl = stone('wl', '8a5a3e', 7, .8, .85, .22)
    s = shivaji(); op = {'LeftUpLeg': (.20, -.10, -1), 'RightUpLeg': (-.20, .05, -1), 'LeftLeg': (.08, .08, -1), 'RightLeg': (-.08, .08, -1), 'cape': {'blow': .75, 'side': .25, 'wide': .9}, 'robe': {'back': .55, 'sway': .45, 'flare': .35}}
    down = {**op, 'LeftArm': (.4, -.1, -1), 'LeftForeArm': (.2, -.4, -.9), 'RightArm': (-.4, -.1, -1), 'RightForeArm': (-.2, -.4, -.9), 'Head': ('e', 14, 0, 0), 'fist': (.3, .3), 'face': {'brow_down': .5}, 'cape': {'blow': .4, 'side': .2, 'wide': .3}}
    opn = {**op, 'LeftArm': (.96, -.38, .06), 'LeftForeArm': (.90, -.55, .30), 'LeftHand': (.75, -.55, .5), 'RightArm': (-.96, -.38, .06), 'RightForeArm': (-.90, -.55, .30), 'RightHand': (-.75, -.55, .5), 'fist': (.06, .06), 'Spine2': ('e', -9, 0, 0), 'Head': ('e', -8, 0, 0), 'face': {'brow_down': .3, 'smile': .35}}
    high = {**opn, 'LeftArm': (.88, -.30, .42), 'LeftForeArm': (.72, -.42, .75), 'RightArm': (-.88, -.30, .42), 'RightForeArm': (-.72, -.42, .75), 'Spine2': ('e', -13, 0, 0), 'Head': ('e', -14, 0, 0), 'cape': {'blow': 1.0, 'side': .25, 'wide': 1.2}, 'robe': {'back': .75, 'sway': .55, 'flare': .5}}
    V, F = lathe(lambda u, t: (math.cos(u) * (1.9 + .5 * t), .9 + math.sin(u) * (1.9 + .5 * t), -3.6 * t), 60, 20); F.append(tuple(range(60))[::-1]); obj('stage', V, F, wl); V, F = tubes([[(math.cos(u) * 1.92, .9 + math.sin(u) * 1.92, -.04) for u in np.linspace(0, 2 * np.pi, 61)]], [.06], 10); obj('rim', V, F, gold)
    sunk = 'bk' if S == 'back' else 'fr'
    if S == 'back':
        for q in (down, opn, high): q['robe'] = {'sway': .15, 'back': -.25}
        # he faces the sun and a sea of people
        sunrise(); [o for o in ()]; G = ground(dirt, 160, .05); G.location = (0, 30, ZG); act(s, [(-1, {**down, 'root': (0, .2, 0, 180)}), (1, {**opn, 'root': (0, .2, 0, 180)}), (3, {**high, 'root': (0, .2, 0, 180)})], b0, b1, wind=1.4)
        scatter(me_, field(-17, 17, 4.4, 30, ZG, .82, 1, keep=lambda q: abs(q[0]) < 3 + .62 * (q[1] + 4)), 0, 14, 2)
        rng = np.random.default_rng(2)
        for k in range(16): x, y = rng.uniform(-9, 9), rng.uniform(6, 24); flag(x, y, ZG + 4.0, .9, 1.6, SAF(), 1, k, f1=140)
        petals(200, (-4, -2.5, -1), (4, 9, 6), b0, b1, wind=(.6, -.2), size=.032); sparks(90, (-3, -2, -1), (3, 8, 4), b0, b1, up=.3, seed=5, c='ffd27a', s=9); light('AREA', (0, 8, 3), 700, 'ffc880', 6, to=(0, 16, ZG))
        camera([(0, (.5, -2.6, 1.75), (0, 3, 1.05), 34), (2, (.2, -3.6, 2.3), (0, 4, .75), 32), (4, (0, -5.0, 3.1), (0, 5, .55), 32)], b0, b1, punch=.06, focus=(0, .2, 1.4), fstop=6)
    else:
        sunrise(); G = ground(dirt, 160, .05); G.location = (0, -20, ZG); bastion(-3.0, 6.5, 1.0); bastion(3.2, 7.5, 1.2); flag(-3.0, 6.5, 5.6, 1.5, 2.6, SAF(), 1, 0); flag(3.2, 7.5, 6.4, 1.6, 2.8, SAF(), 1, 2)
        for k in range(8): box((-4.2 - k * 1.1, 6.9 + k * .4, -1.6), (1.16, .9, 4.6), wl, .03); box((4.4 + k * 1.1, 7.9 + k * .4, -1.4), (1.16, .9, 4.6), wl, .03)
        box((0, 7.0, -1.8), (5.2, .8, 4.0), wl, .03); light('AREA', (.3, -2.2, 1.6), 24, 'fff0e0', .5, to=(0, 0, 1.68))
        petals(300 if S != 'slow' else 220, (-4, -4.5, -1.5), (4, 4, 6.5), b0, b1, wind=(.6, -.3) if S != 'slow' else (.12, -.05), size=.032 if S != 'slow' else .026, fall=1.0 if S != 'slow' else .16); sparks(110, (-3, -3, -1), (3, 4, 4), b0, b1, up=.35 if S != 'slow' else .06, seed=5, c='ffd27a', s=9)
        if S == 'front':
            act(s, [(3, down), (4.05, opn), (5, {**opn, 'Head': ('e', -4, 14, 0)}), (6, high), (7, {**high, 'Head': ('e', -12, -12, 0)})], b0, b1, wind=1.5); scatter(me_, field(-3.0, 3.1, -3.9, -2.5, -1.62, .74, 3), 180, 14, 4, (.95, 1.05)); camera([(4, (.6, -5.6, .15), (0, 0, 1.35), 40), (8, (-.35, -4.9, .30), (0, 0, 1.38), 42)], b0, b1, punch=.08, focus=(0, -.1, 1.5), fstop=4)
        elif S == 'below':
            act(s, [(7, high), (8, opn), (9, high), (10, opn), (11, high)], b0, b1, wind=1.5); scatter(me_, field(-7, 7.1, -13.5, -2.6, ZG, .80, 3, keep=lambda q: abs(q[0]) > .45 or q[1] > -9), 180, 14, 4)
            for k, (x, y) in enumerate(((-2.4, -6), (2.7, -7.5), (-4.4, -9), (4.6, -5), (1.6, -4.4))): flag(x, y, ZG + 3.7, .8, 1.4, SAF(), 1, k, f1=220)
            light('AREA', (0, -9, 3), 500, 'ffc8a0', 5, to=(0, -8, ZG)); camera([(8, (.1, -11.6, -1.75), (0, 0, .55), 40), (12, (0, -9.2, -1.35), (0, 0, .95), 42)], b0, b1, punch=.07, focus=(0, -1, 1), fstop=5.6)
        else:
            act(s, [(11, {**high, 'face': {'blink': 1, 'smile': .3}}), (15, {**opn, 'Head': ('e', -16, 0, 0), 'face': {'blink': 1, 'smile': .5}})], b0, b1, wind=1.3, slow=.30, pulse=0); scatter(me_, field(-3.2, 3.3, -4.1, -2.6, -1.75, .74, 3), 180, 14, 4, (.95, 1.05))
            orbit(b0, b1, (0, 0, 1.40), lambda b: -34 + 11 * (b - 12), lambda b: 3.3 - .10 * (b - 12), lambda b: 1.0 + .05 * (b - 12), lambda b: 42, fstop=3, punch=0)

a = ARGS; linear(); f0, f1 = int(round(fr(b0))), int(round(fr(b1))) - 1
print('BUILT', SHOT, round(time.time() - T0, 1), flush=True); os.makedirs(OUT, exist_ok=True); t = time.time(); n = 0
only = [int(x[2:]) for x in a if x.startswith('f=')]
for f in only or range(f0, f1 + 1, NTH):
    p = '%s/f%04d.png' % (OUT, f)
    if os.path.exists(p) and '--keep' in a: continue
    scn.frame_set(f); scn.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1
print('DONE', SHOT, n, 'frames', round((time.time() - t) / max(1, n), 2), 's each', flush=True)
