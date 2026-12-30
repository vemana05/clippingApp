"""Move your thumb to the beat: you wake up as Chandragupta Maurya, 305 BC. First person; what you do sits where the viewer's thumb is: UP on even beats, DOWN on odd beats.
blender -b -P thumb_film.py -- <shot> <outdir> [scale] [every nth] [samples] [f=N ...] [mid] [--keep]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, sets, kit2
bpy.ops.wm.read_factory_settings(use_empty=True); sets.BEAT = 60 / 98.25
FILM = {'guide': (1, 7), 'wake': (5, 9), 'mirror': (9, 13), 'ride': (13, 20), 'swing': (20, 28), 'shield': (28, 35), 'rear': (35, 44), 'throw': (43, 48), 'leap': (48, 57), 'crown': (57, 68), 'test': (90, 92)}
LOOK = dict(direct=True, bpm=98.25, lead=.131, dark=[(12.5, 13), (44.4, 45)], big={13: 1.0, 20: .6, 28: .6, 35: .6, 45: 1.0, 55: .9, 57: .6}, quiet=[(-1, 12.99)], day={'guide', 'crown', 'ride'}, steady=(), leak=('guide', 'crown'), rays={'guide': (.5, .42), 'crown': (.5, .42)}, gallop={}, stomp={}, bolts={35: 4, 39: 5, 45: 6, 48: 8, 52: 9}, impact={13: .8, 45: 1.0, 55: .8}, flash={5: .2, 9: .3, 13: .92, 20: .4, 28: .4, 35: .4, 45: .92, 48: .12, 57: .15, 60: .1, 63: .1}, one={13: 1.3, 45: 1.4, 55: 1.4}, hits=[(0, 1, .0, .0), (1, 5, .4, .4), (5, 9, .25, .25), (9, 13, .6, .5), (13, 20, .8, 1.1), (20, 28, 1.0, 1.2), (28, 35, 1.1, .9), (35, 44, 1.1, .7), (45, 48, 1.1, .9), (48, 57, .7, .7), (57, 63, 1.0, .5), (63, 68, .6, .35)])
EDIT = [(-1, 5, 'guide', 1.7855), (5, 9, 'wake', 5), (9, 13, 'mirror', 9), (13, 20, 'ride', 13), (20, 28, 'swing', 20), (28, 35, 'shield', 28), (35, 43, 'rear', 35), (43, 48, 'throw', 43), (48, 57, 'leap', 48), (57, 60, 'crown', 57), (60, 63, 'crown', 60, (1.35, .42, .55)), (63, 68, 'crown', 63)]
SHOTS = FILM; AT = {k: a for k, (a, z) in FILM.items()}
kit2.load(globals()); from wild import *
def U(b):
    """the thumb: 1 = up, 0 = down. Lands exactly on the beat, waits, then snaps to the other side"""
    n = math.floor(b + 1e-6); x = b - n; a = 1 - n % 2; t = min(1, max(0, (x - .46) / .54)) ** 2.0; s = 1 if a else -1
    return a + (1 - 2 * a) * t + .10 * s * math.exp(-9 * x) * math.sin(14 * x)
def only(p, bones):
    """keep just these limbs of a person (first-person view)"""
    for o in p.meshes:
        ix = {g.index for g in o.vertex_groups if any(k in g.name for k in bones)}; ok = [v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in ix) > .5]
        if len(ok) < 3: o.hide_render = True; continue
        o.vertex_groups.new(name='keep').add(ok, 1, 'REPLACE'); m = o.modifiers.new('mask', 'MASK'); m.vertex_group = 'keep'; m.threshold = .5
        while o.modifiers[0] != m: k = [q.name for q in o.modifiers].index('mask'); o.modifiers.move(k, k - 1)
def eyes(p, at=(0, 0, 0), rot=(0, 0, 0), eye=None):
    """hang a person on the camera so that we look out of their eyes (eye: the point of the person that sits at the camera)"""
    from mathutils import Matrix, Euler; E = link(bpy.data.objects.new('eyes', None)); E.parent = scn.camera; R = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4(); e = Vector(eye if eye is not None else (0, -.10, p.ez)) * p.arm.scale[0]
    E.matrix_local = Matrix.Translation(at) @ Euler([math.radians(q) for q in rot]).to_matrix().to_4x4() @ R @ Matrix.Translation(-e); p.arm.parent = E; return E
def drive(p, down, up, u=U, extra=None):
    A, B = sets.full(p, down), sets.full(p, up); names = set(A) | set(B)
    for f in range(F0, F1 + 1):
        b = Bt(f); s = {n: mixv(A[n] if n in A else dflt(p, n, B[n]), B[n] if n in B else dflt(p, n, A[n]), u(b)) for n in names}; p.apply(extra(b, s) if extra else s, f)
def thumb(p, at=(.05, 0, -.45), tilt=0, up=.35):
    """a giant right thumb reaching in from the right; returns its holder (turn it to move the thumb)"""
    only(p, ('RightForeArm', 'RightHand')); p.apply(sets.full(p, {'RightArm': (-1, 0, 0), 'RightForeArm': (1, 0, up), 'RightHand': ('m', 1, 0, up, -up, -.45, 1), 'fist': (1.45, 1.45), 'RightHandThumb1': (1, -.10, .75), 'RightHandThumb2': (1, 0, .42), 'RightHandThumb3': (1, 0, .36), 'RightHandThumb4': (1, 0, .36)})); bpy.context.view_layer.update()
    [setattr(p.arm.pose.bones[people.P + 'RightHandThumb%d' % i], 'scale', (1.22, 1.30, 1.22) if i == 1 else (1.0, 1.12, 1.0)) for i in (1, 2)]; bpy.context.view_layer.update()
    return eyes(p, at, (0, 0, tilt), p.arm.pose.bones[people.P + 'RightHandThumb2'].head)
RIGHT = ('RightForeArm', 'RightHand'); LEFT = ('LeftForeArm', 'LeftHand')
if S == 'test':        # the arms alone
    sky(DAWN, 1.0, (0, 1, .1), 'ffe0a0', 9); A_((2, -2, 3), 0, 300, 'fff0dc', 1.5, (0, 1, 1)); A_((-2, -1, 2), 0, 120, 'ff9a50', 1.5, (0, 1, 1)); k = ARGS[-1]
    cine(lambda b: ((0, 0, 1.6), (0, 5, 1.6), 22), 0, 0, 0); p = warrior(cape=False, sword=(k != 'thumb'))
    if k == 'thumb': thumb(p, at=(.02, 0, -.45), tilt=float(ARGS[-2]))
    else: only(p, RIGHT); eyes(p, (-.19, .10, -.10)); drive(p, {'RightReach': (-.22, -.62, 1.28, -1, .2, -.5), 'RightHand': ('m', 0, -1, -.1, .1, -1, .1), 'fist': (.8, 1.1)}, {'RightReach': (-.30, -.52, 1.66, -1, .1, -.4), 'RightHand': ('m', -.1, -1, .4, .1, -.25, 1), 'fist': (.8, 1.1)})

SWORD = ({'RightReach': (-.22, -.62, 1.28, -1, .2, -.5), 'RightHand': ('m', 0, -1, -.1, .1, -1, .1)}, {'RightReach': (-.30, -.52, 1.60, -1, .1, -.4), 'RightHand': ('m', -.1, -1, .4, .1, -.25, 1)})
REINS = {'LeftReach': (.12, -.50, 1.24, 1, .2, -.5), 'LeftHand': ('m', -.3, -1, .1, .1, -.1, 1), 'RightReach': (-.12, -.50, 1.24, -1, .2, -.5), 'RightHand': ('m', .3, -1, .1, -.1, -.1, 1), 'fist': (1.1, 1.1)}
FC = {'nose/nose-hump-incr': .30, 'nose/nose-scale-depth-incr': .30, 'cheek/l-cheek-bones-incr': .6, 'cheek/r-cheek-bones-incr': .6, 'head/head-square': .35, 'chin/chin-prominent-incr': .6, 'eyes/l-eye-scale-incr': .55, 'eyes/r-eye-scale-incr': .55}
def chandra(name='Me', sword=False, cape=False, **k):
    """the young emperor: gold plate, white and gold cloth, white crown-turban (our own design)"""
    import people as PP; old = PP.Person.turban_royal; PP.Person.turban_royal = lambda p, a, b: old(p, mat('turbC', 'f4ecd8', .5, sheen=.1, bump=.3, bscale=260, var=.06), mat('turban_goldC', 'f0b030', .3, .4, bump=.3, bscale=300))
    try: return warrior(name, **{'cloth': 'efe4cc', 'motif': 'e09a20', 'capec': '14506a', 'cape': cape, 'head': 'turban', 'sword': sword, 'beard': 0, 'sun': True, 'metal': 'd09a34', 'skin': '8f5a36', 'seed': 412, 'scale': 1.06, 'face': FC, **k})
    finally: PP.Person.turban_royal = old
def me_(bones, **k): return chandra(**k)
def fighter(i, side='foe', kind='spear', lod=0):
    """foe: the soldiers of Seleucus, bronze, white linen, tall red crests, round shields; ally: turbaned men of the empire"""
    if side == 'ally': p = guard('M%d' % i, ('e8dcc0', '14506a', 'c86a14')[i % 3], ('c86a14', 'f0b030', 'f4ecd8')[i % 3], 50 + i, lod, .5, ('8a5334', '7a4a2e', '965a34')[i % 3]); kind and p.held('Right', kind); return p
    import tanaji as TJ; p = warrior('F%d' % i, ('e6ddc8', 'd8ccb4', 'efe8d8')[i % 3], None, 'a01818', 'a01818', cape=False, lod=lod, seed=70 + i, skin=('d8a888', 'c89878', 'e0b494')[i % 3], beard=0, sun=False, metal='b87a34', hem=.50); n = len(p.meshes)
    z0 = p.ez + .048; rx, ry, cy = p.head_ring(z0); T = np.linspace(-.35, 2.9, 26); ps = [[(x * .6 * w + x, cy - math.cos(t) * (ry + .02 + .15 * w), z0 + math.sin(t) * (.17 + .15 * w) + .02) for w in (0, .5, 1)] for t in T for x in (-.016, 0, .016)]; p.add('crest', *tubes(ps, [np.array([.016, .017, .010])] * len(ps), 5), mat('crest', 'c01818', .7, var=.2), 'Head')
    for o in p.meshes:
        if any(k in o.name for k in ('hspike', 'hplume')): o.hide_render = True
    TJ.shield(p); [o.data.materials.__setitem__(0, mat('hoplon', 'c08038', .3, .85, bump=.2, bscale=60)) for o in p.meshes if o.name.endswith('_shd')]; kind and p.held('Right', kind); return p
def finish_me(p, bones, down, up, at=(-.05, .02, -.05), u=U, extra=None): only(p, bones); E = eyes(p, at); drive(p, down, up, u, extra); return E
def world(sk='gold', dirt='7a5238', sun=(.0, 1, .13), mt=None, y0=70):
    sky(SK[sk] if isinstance(sk, str) else sk, 1.05, sun, 'ffe2a8', 9); ground(stone('dirt' + dirt, dirt, 3, .7, .95, .3), 260, .05, 170); mt is not None and mountains(8, mt, y0=y0, base=-3)
def lamps(Y, k=1.0, key='fff0dc'):
    """soft light on the hands and the horse, warm edges from the front, travelling with the rider"""
    rig(lambda b: (0, Y(b), 0), [A_((1.6, -2.2, 4.2), 0, 330 * k, key, 1.6, (0, 1, 2)), A_((-3.0, 4.6, 4.0), 0, 620 * k, 'ff9a40', 1.6, (0, .6, 2)), A_((3.0, 4.6, 4.0), 0, 620 * k, 'ffc070', 1.6, (0, .6, 2)), A_((-2.5, -1.5, 2.5), 0, 90 * k, '8fa8ff', 1.6, (0, 1, 2))])
def horse_run(Y, Z=lambda b: 0, pit=lambda b: 0, k=1.0):
    h = beast.horse(coat='b4a894', dark='5a4a3c', cloth='14506a', plume='e8a020')
    for f in range(F0, F1): b = Bt(f); h.pose(beast.gallop(b), loc=(0, Y(b), Z(b) + beast.bounce(b) * k), yaw=180, pitch=pit(b), frame=f, wind=1.2, t=b)
    return h
def ropes():
    """reins from the fists down past the horse's neck"""
    m = mat('rein', '3a1408', .5, bump=.4, bscale=200); V, F = tubes([[(sx * .12, -.36, -.52), (sx * .15, -.42, -.80), (sx * .16, -.46, -1.15), (sx * .13, -.44, -1.55)] for sx in (-1, 1)], [.011] * 2, 8); o = obj('reins', V, F, m); o.parent = scn.camera; return o
def pov(Y, Z=lambda b: 0, tilt=lambda b: 0, x=lambda b: 0, lens=21, eye=2.74, down=.23, k=1.0, roll=lambda b: 0):
    """the rider's eyes; tilt = how far we look up (metres at 6 m)"""
    return cine(lambda b: ((x(b), Y(b) - .02, eye + Z(b) + k * (beast.bounce(b) * .5)), (x(b) * 1.0, Y(b) + 6, eye + Z(b) - 6 * down + tilt(b) + k * .12 * math.sin(2 * math.pi * b)), lens, roll(b) + k * .8 * math.sin(math.pi * b)), 0, .02, .006)
FOE = lambda n=3, hi=FLY: [bake(fighter(i, 'foe', ('spear', 'sword', 'spear')[i % 3], 1), ATT, hi, 11000) for i in range(n)]
def camarc(b, sd):
    """the sword's glowing trail, hanging in front of the eyes"""
    n0 = set(bpy.data.objects); th = np.linspace(0, 1, 26); pts = [(.42 - .95 * t if sd > 0 else -.45 + .9 * t, (.42 - .85 * t if sd > 0 else -.40 + .80 * t) + .17 * sd * math.sin(math.pi * t), -1.15 - .25 * math.sin(math.pi * t)) for t in th]; arcglow(pts, b, .032, 'ffd890', .30, 9)
    for o in set(bpy.data.objects) - n0: o.parent = scn.camera

if S in ('guide', 'crown'):      # on a cliff above your own army, at sunrise
    G_ = S == 'guide'; world('dawn' if G_ else 'gold', '8a5a3c', (.0, 1, .12), ('6a3c44', '8a4c4c', 'b0685a', 'd08a68', 'e8aa80')); h = beast.horse(coat='b4a894', dark='5a4a3c', cloth='14506a', plume='e8a020'); q0 = 1 if G_ else 57
    for f in range(F0, F1): b = Bt(f); h.pose({'Neck1': (4 + 2 * math.sin(b * .8), 0, 0), 'Neck2': (3, 0, 5 * math.sin(b * .5)), 'Head': (4 - 6 * math.exp(-4 * (b % 2)), 0, 7 * math.sin(b * .5))}, loc=(0, 0, 0), yaw=180, frame=f, wind=.8, t=b * .35)
    rk = stone('cliff', '7a5444', 1.6, 1.0, .9, .3); box((0, -1, -1.0), (9, 9.4, 2.0), rk, .2)
    for o in list(bpy.data.objects):
        if o.name.startswith('ground') or (o.data and o.name.startswith('gr')): o.location.z = -7
    ms = [bake(fighter(i, 'ally', ('spear', 'sword')[i % 2]), GUARDP, {**ATT, 'RightReach': (-.36, -.05, 2.05, -1, .2, .1)}, 5000) for i in range(4)]
    for i, me in enumerate(ms):
        kb = me.shape_keys.key_blocks['k']
        for f in range(F0, F1): kb.value = .05 + 1.0 * U(Bt(f) - .02 * i); kb.keyframe_insert('value', frame=f)
    scatter(ms, [(x, y, -7 if 0 else z) for x, y, z in field(-26, 26, 13, 62, -7, 1.75, 3)], 180 if not G_ else 0 if 0 else 180, 8, 2)
    rng = np.random.default_rng(2)
    for i in range(22): x, y = rng.uniform(-20, 20), rng.uniform(15, 55); c = ('ff6a10', 'c8101c', 'ffb020')[i % 3]; flag(x, y, -.6 + rng.uniform(-.6, 1), 1.3, 2.6, mat('fl_' + c, c, .6, emit=.2), 1, i, f0=F0, f1=F1)
    sparks(170, (-5, 1, 0), (5, 14, 8), b0, b1, up=.25, seed=4, c='ffd890'); petals(130, (-5, 2, 1), (5, 12, 9), b0, b1, seed=3, cols=('ff8a00', 'ffb000', 'e5261f')) if not G_ else None
    lamps(lambda b: 0, .35 if G_ else .45); A_((0, 30, 18), 0, 26000, 'ffc080', 14, (0, 30, -7)); pov(lambda b: .02 * b, tilt=(lambda b: .15) if G_ else (lambda b: .25 * U(b)), k=.12, down=.17)
    if G_:
        p = chandra('Thumb'); E = thumb(p, (.095, -.075, -.40), 8); E.rotation_mode = 'XYZ'; r0 = E.rotation_euler.copy(); z0 = E.location.copy()
        for f in range(F0, F1 + 1): u = U(Bt(f)); E.location = z0 + Vector((0, .060 * (2 * u - 1), 0)); E.keyframe_insert('location', frame=f)
        l = A_((0, 0, 0), 0, .95, 'ffe2c4', .3, (0, 0, -1)); l.parent = scn.camera; l.location = (-.25, .30, .05); l.rotation_euler = (Vector((.1, -.1, -.3)) - Vector(l.location)).to_track_quat('-Z', 'Y').to_euler(); l = A_((0, 0, 0), 0, 3.2, 'ffc050', .2, (0, 0, -1)); l.parent = scn.camera; l.location = (.10, .32, -.62); l.rotation_euler = (Vector((.1, -.08, -.40)) - Vector(l.location)).to_track_quat('-Z', 'Y').to_euler()
    else: finish_me(me_(0, sword=True), RIGHT, {**SWORD[0], 'fist': (.8, 1.1)}, {**SWORD[1], 'fist': (.8, 1.1)}, (-.10, .06, -.06))
if S == 'wake':        # lying in the camp tent, two of your men lean over you
    cl = mat('tentc', 'c8a878', .85, bump=.4, bscale=90, var=.12); rd = mat('tentr', '7a1420', .8, bump=.3, bscale=90, var=.1); RF = lambda x: 3.05 - .95 * abs(x)
    for i, x in enumerate(np.arange(-3.2, 3.2, .4)): x2 = x + .4; obj('roof', [(x, -3, RF(x)), (x2, -3, RF(x2)), (x2, 6, RF(x2)), (x, 6, RF(x))], [(0, 1, 2, 3)], (cl, rd)[i % 2], False)
    obj('pole', *tubes([[(0, -3, 3.02), (0, 6, 3.02)], [(0, 3.4, 0), (0, 3.4, 3.0)]], [.05, .05], 12, up=[1, 0, 0]), mat('wood', '4a2a18', .8, bump=.6, bscale=30, var=.3)); obj('back', [(-3.2, 4.6, 0), (3.2, 4.6, 0), (3.2, 4.6, 3), (-3.2, 4.6, 3)], [(0, 1, 2, 3)], rd, False); sky([(-1, '14060a'), (0, '3a1a1c'), (1, '1a0c18')], .4); ground(mat('carpet', '5a1016', .8, sheen=.3, bump=.3, bscale=160, motif='d8942a', var=.1, mscale=.1), 14, 0)
    for i, (x, y, yw) in enumerate(((.36, .62, -16), (-.42, .80, 20))):
        q = guard('W%d' % i, ('b8541c', '2a4a6a')[i], ('c8202c', 'e8a020')[i], 60 + 7 * i, 1, .5 * i, ('8f5a38', '7a4a2e')[i]); pz = {**STAND, **ARMS, 'root': (x, y, -.18, yw), 'Spine': ('e', 16, 0, 0), 'Spine1': ('e', 22, 0, 0), 'Head': ('e', 26, 0, 0), 'face': {'wide': .8, 'brow_up': .6}}
        if i == 0: pz = {**pz, 'RightReach': (-.12, -.66, 1.0, -1, .2, -.4), 'RightHand': (-.1, -1, -.2), 'fist': (.3, .1)}
        act(q, [(4, pz), (6, {**pz, 'Head': ('e', 20, 12 * (1 - 2 * i), 6), 'face': {'open': .7, 'brow_up': 1}}), (7, {**pz, 'face': {'wide': 1, 'brow_up': 1}}), (8, {**pz, 'Head': ('e', 22, 0, 0), 'face': {'open': .8, 'brow_up': 1}})], b0, b1, pulse=.8)
    torch(1.7, 3.4, 1.5, b0, b1, 40, 1.2, 1); torch(-1.8, 3.4, 1.5, b0, b1, 40, 1.2, 2); sparks(90, (-1.5, 0, .5), (1.5, 2.5, 2.8), b0, b1, up=.3, seed=3); A_((.1, -.9, 1.1), 0, 26, 'ffe6cc', .7, (0, .6, 1.5)); A_((-1.5, 1.9, 2.3), 0, 90, 'ff8a40', .6, (-.2, .6, 1.5)); A_((1.5, 1.9, 2.3), 0, 90, 'ffc070', .6, (.2, .6, 1.5))
    cine(lambda b: path([(5, (0, -.62, .55), (0, .42, 1.46), 24, 7), (9, (0, -.50, .85), (0, .5, 1.44), 24, -3)], b), 0, .03, .012)
if S == 'mirror':      # the tall mirror: this is you
    sky([(-1, '0a0408'), (0, '3a1016'), (.4, '180a14'), (1, '08040a')], .6); ground(mat('carpet', '5a1016', .8, sheen=.3, bump=.3, bscale=160, motif='d8942a', var=.1, mscale=.1), 14, 0); g = gold; R = lambda u: (.66 * math.copysign(abs(math.cos(u)) ** .8, math.cos(u)), 1.32 + (1.16 * math.copysign(abs(math.sin(u)) ** .8, math.sin(u))))
    fr_ = [R(u) for u in np.linspace(0, 6.2832, 90)]; obj('mf', *tubes([[(x, 0, z) for x, z in fr_]], [.055], 12), g); obj('mf2', *tubes([[(x * 1.13, .02, 1.32 + (z - 1.32) * 1.075) for x, z in fr_]], [.022], 8), g); ps = [[(x * k, .02, 1.32 + (z - 1.32) * (1 + (k - 1) * .6)) for k in np.linspace(1.12, 1.36 if i % 2 else 1.26, 5)] for i, (x, z) in enumerate([R(u) for u in np.linspace(0, 6.2832, 44, endpoint=False)])]; obj('mray', *tubes(ps, [np.linspace(.03, .003, 5)] * len(ps), 8, up=[0, 1, 0]), g)
    wl = mat('wallc', '3a0a10', .8, sheen=.2, bump=.3, bscale=120, motif='8a5a20', var=.1, mscale=.2); inn = [(x * 1.02, .06, 1.32 + (z - 1.32) * 1.02) for x, z in fr_[:-1]]; out = [(x * 9, .06, 1.32 + (z - 1.32) * 6) for x, z in fr_[:-1]]; n = len(inn); obj('wall', inn + out, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], wl)
    p = chandra('Mir', sword=True, cape=True); H = link(bpy.data.objects.new('H', None)); p.arm.parent = H; H.scale = (-1, 1, 1); H.location = (0, 1.25, 0); base = {**STAND, 'LeftReach': (.24, -.18, 1.02, 1, .3, -.3), 'LeftHand': (0, -.6, -1), 'fist': (.8, 1.1), 'cape': {'blow': .4}, 'face': TUFF}
    dn = {**base, 'RightReach': (-.40, -.34, 1.16, -1, .2, -.3), 'RightHand': ('m', -.1, -1, 0, .15, -.55, .8), 'Head': ('e', 6, 0, 0)}; up = {**base, 'RightReach': (-.34, -.22, 1.66, -1, .1, -.2), 'RightHand': ('m', -.1, -.7, .6, .20, -.1, 1), 'Head': ('e', -4, 0, 0), 'face': {'brow_down': 1.2, 'open': .5}}
    act(p, [(q, up if q % 2 == 0 else dn) for q in range(8, 14)], b0, b1, wind=.6, pulse=.5); torch(1.15, 1.9, 1.1, b0, b1, 120, 1.5, 1); torch(-1.15, 1.9, 1.1, b0, b1, 120, 1.5, 2); fires([(sx * 1.7, 4 + k) for sx in (-1, 1) for k in range(2)], (1.6, 2.4)); sparks(160, (-1.6, -.5, .2), (1.6, 3, 3), b0, b1, up=.5, seed=3)
    A_((.9, -1.5, 2.2), 0, 150, 'ffe6cc', .9, (0, 1.2, 1.45)); A_((-1.6, 3.0, 2.8), 0, 520, 'ff7a30', 1.1, (0, 1.2, 1.5)); A_((1.6, 3.0, 2.8), 0, 520, 'ffa850', 1.1, (0, 1.2, 1.5)); A_((-1.5, -1.2, .8), 0, 26, '8fa8ff', 1, (0, 1.2, 1.3)); cine(lambda b: path([(9, (0, -2.05, 1.46), (0, 1, 1.40), 27), (13, (0, -.95, 1.60), (0, 1, 1.56), 29)], b), 0, .05, .010)
if S == 'ride':        # thumb up = the horse jumps a burning barricade, thumb down = it lands
    V_ = 7.0; Y = lambda b: V_ * (b - 13); air = lambda b: 1.75 * max(0, U(b)); world('fire', '4e362c', (.0, 1, .10), MT['war'], 90); h = horse_run(Y, air, lambda b: -16 * math.sin(math.pi * min(1, max(0, (b % 2 - 1.4) / .7))) if b % 2 > 1.4 else 7 * math.exp(-4 * (b % 2)), .4)
    wd, ir = mat('wood', '4a2a18', .8, bump=.6, bscale=30, var=.3), mat('iron', '4a4e58', .4, .8)
    for q in range(14, 21, 2):
        y = Y(q) + 2.1; [obj('stake', *tubes([[(x, y + .5, 0), (x + rng_, y - .45, 1.05)]], [np.array([.06, .012])], 8, up=[1, 0, 0]), wd) for x, rng_ in zip(np.arange(-5, 5.1, .42), np.random.default_rng(q).normal(0, .10, 30))]; obj('beam', *tubes([[(-5.4, y, .55), (5.4, y, .55)]], [.09], 10, up=[0, 0, 1]), wd); fires([(x, y + .15) for x in np.arange(-4.6, 5, .95)], (1.8, 3.0), q)
    for q in range(15, 21, 2): clods([(q, (sx * .3, Y(q) + 1.2)) for sx in (-1, 1)], q, (0, -1, 0)); [blast((sx * 3.4, Y(q) + 7.0, .4), q, 2.2, q + sx, 14) for sx in (-1, 1)]
    ms = troop('foe', ['spear', 'sword', 'spear'], ATT, {**ATT, 'RightReach': (-.36, -.4, 1.5, -1, .2, .1)}, 7000); swing(ms, lambda b, i: U(b)); scatter(ms, [q for q in field(-13, 13, 8, 62, 0, 1.7, 5, keep=lambda q: abs(q[0]) > 2.3)], 0, 16, 4); rig(lambda b: (0, Y(b), 0), [A_((0, 1, 6), 0, 700, 'ffd0a0', 3, (0, 8, 0))])
    [flag(sx * (3.2 + i % 3), 9 + 6.5 * i, 4.6, 1.0, 2.0, mat('ef', 'a01818', .6, emit=.15), 1, i, f0=F0, f1=F1) for i, sx in enumerate((1, -1) * 4)]; [smoke(sx * 14, 30 + 14 * i, 16, 2.2, i) for i, sx in enumerate((-1, 1, -1, 1))]; sparks(320, (-6, 0, 0), (6, 62, 6), b0, b1, up=.7, seed=8); arrows(60, (-10, 70, 8), (10, 84, 12), (-6, 8, 0), (6, 50, 0), 12.6, 19, 1.4, 5, 6)
    lamps(Y, .45); pov(Y, air, lambda b: -2.6 * U(b), k=.5); finish_me(me_(0), RIGHT + LEFT, REINS, {**REINS, 'LeftReach': (.12, -.46, 1.36, 1, .2, -.5), 'RightReach': (-.12, -.46, 1.36, -1, .2, -.5)}); ropes()
if S == 'swing':       # every beat a cut, down then up, and one more enemy flies
    V_ = 4.2; Y = lambda b: V_ * (b - 20); world('fire', '4e362c', (.05, 1, .10), MT['war'], 90); horse_run(Y); fs = FOE(3); rng = np.random.default_rng(4)
    for q in range(20, 29):
        sd = -1 if q % 2 else 1; me = fs[q % 3].copy(); o = link(bpy.data.objects.new('hit', me)); o.location = (sd * .62, Y(q) + 2.25, 0); o.rotation_euler = (0, 0, math.radians(sd * 12)); kb = me.shape_keys.key_blocks['k']
        for f in range(F0, F1): b = Bt(f); kb.value = sm((b - q) * 7); kb.keyframe_insert('value', frame=f)
        spin(o, q, (sd * .75, .8), 3.0, 7.5, 1.0); burst((sd * .45, Y(q) + 2.0, 1.9), q, 54, q, .6)
        if q % 2: blast((-sd * 3.6, Y(q) + 7, .4), q, 2.0, q, 14)
    ms = troop('foe', ['spear', 'sword', 'spear'], GUARDP, ATT, 7000); swing(ms, lambda b, i: U(b + i)); scatter(ms, [q for q in field(-12, 12, 5, 46, 0, 1.55, 6, keep=lambda q: abs(q[0]) > 1.9)], 0, 16, 4); wk = scatter(ms, field(-9, 9, 44, 54, 0, 1.6, 7), 0, 12, 5)
    fires([(sx * rng.uniform(3, 6), y) for y in range(6, 46, 5) for sx in (-1, 1)], (2, 3.6)); [smoke(sx * 13, 26 + 12 * i, 16, 2.2, i) for i, sx in enumerate((-1, 1, -1, 1))]; sparks(300, (-5, 0, 0), (5, 44, 6), b0, b1, up=.7, seed=8)
    lamps(Y, .55); rig(lambda b: (0, Y(b), 0), [A_((-1.2, -.6, 3.6), 0, 130, 'ffe6cc', 1.0, (0, 3, 1.3))]); pov(Y, tilt=lambda b: .15 * U(b), x=lambda b: 0, k=.8, roll=lambda b: 3.5 * (U(b) - .5))
    D = {'RightReach': (.06, -.60, 1.30, -1, .3, -.5), 'RightHand': ('m', .5, -1, -.1, .75, -.8, .05), 'fist': (.8, 1.1)}; finish_me(me_(0, sword=True), RIGHT, D, {**SWORD[1], 'RightReach': (-.36, -.46, 1.62, -1, .1, -.4), 'RightHand': ('m', -.1, -1, .4, -.35, -.15, 1), 'fist': (.8, 1.1)}, (-.08, .06, -.05)); [camarc(q, 1 if q % 2 else -1) for q in range(20, 28)]
if S == 'shield':      # thumb up = shield up, and the arrows hit it
    import tanaji as TJ; V_ = 2.6; Y = lambda b: V_ * (b - 28); world('violet', '46323a', (.0, 1, .12), MT['war'], 90); horse_run(Y, k=.6); p = me_(0); sh_ = TJ.shield(p)
    wall_ = [bake(fighter(i, 'foe', 'spear'), GUARDP, ATT, 7000) for i in range(3)]; swing(wall_, lambda b, i: 1 - U(b)); scatter(wall_, field(-12, 12, 30, 44, 0, 1.4, 6), 0, 8, 4); [flag(x, 34, 5.5, 1.1, 2.2, mat('ef', 'a01818', .6, emit=.15), 1, i, f0=F0, f1=F1) for i, x in enumerate((-7, -3, 3, 7))]
    for q in range(28, 36, 2): arrows(16, (-7, 34, 5), (7, 42, 8), (-1.3, Y(q) + 1.3, 1.9), (1.3, Y(q) + 1.7, 3.0), q - 1.5, q - 1.25, 1.35, q, 4.2); arrows(40, (-12, 34, 5), (12, 44, 8), (-7, Y(q) + 2, 0), (7, Y(q) + 12, 0), q - 1.5, q - .9, 1.4, q + 50, 5)
    [blast((sx * 3.0, Y(q) + 6.5, .4), q, 2.4, q + i, 18) for q in range(29, 36, 2) for i, sx in enumerate((-1, 1))]; fires([(sx * (3.2 + .3 * i), 5 + 3.4 * i) for i in range(8) for sx in (-1, 1)], (1.8, 3.2)); [smoke(sx * 13, 26 + 10 * i, 16, 2.2, i) for i, sx in enumerate((-1, 1, -1, 1))]; sparks(260, (-5, 0, 0), (5, 26, 6), b0, b1, up=.7, seed=8)
    lamps(Y, .6); pov(Y, tilt=lambda b: .1, k=.5); SH0 = {'LeftReach': (.10, -.46, 1.02, 1, .3, -.5), 'LeftHand': (-1, -.3, .1), 'LeftForeArm': (-1, -.35, .1), 'fist': (1, 1)}; SH1 = {'LeftReach': (-.16, -.50, 1.52, 1, .3, -.6), 'LeftHand': (-1, -.2, .2), 'fist': (1, 1)}; E = finish_me(p, LEFT, {'LeftReach': (-.16, -.44, 1.06, 1, .3, -.6), 'LeftHand': (-1, -.2, .1), 'fist': (1, 1)}, SH1, (.03, -.13, -.42))
    for q in range(28, 36, 2):
        rng = np.random.default_rng(q)
        for i in range(5): n0 = set(bpy.data.objects); burst((rng.uniform(-.22, .30), rng.uniform(-.18, .22), -.95), q + .04 * i, 12, q * 9 + i, .45); [setattr(o, 'parent', scn.camera) for o in set(bpy.data.objects) - n0]
if S in ('rear', 'throw'):      # on the neck of your own war elephant: thumb up = the trunk throws them, thumb down = it stamps
    V_ = 2.3; Y = lambda b: V_ * (b - 35) if b < 45 else V_ * 10 + 1.2 * V_ * (b - 45); world([(-1, '0a0c10'), (-.02, 'ff7a30'), (.07, 'a8403a'), (.22, '40304e'), (.6, '161a38'), (1, '080c1e')], '5a4236', (0, 1, .12), MT['war'], 90); sd_ = lambda b: math.sin(math.pi * (b - 35) / 2 + .0) if 0 else (1 if (math.floor(b + .5) // 2) % 2 else -1) * (.35 + .65 * max(0, U(b))) * min(1, abs(((b + .5) % 2) - 0) * 5, abs(2 - ((b + .5) % 2)) * 5); E = beast.elephant(cloth='14506a', howdah=False); [E.strap(E.ring((0, y_, z_), n_, .030), r_, gold, 'Head', flat=.4) for y_, z_, n_, r_ in ((-1.30, 2.35, (0, 1, .15), .045), (-1.44, 2.35, (0, 1, .10), .022), (-1.58, 2.3, (0, 1, .05), .030))]; [E.add('stud', *balls([E.out((0, -1.44, 2.35), (math.sin(q_), 0, math.cos(q_)), .045) for q_ in np.linspace(-1.3, 1.3, 9)], [.045] * 9, 12), mat('ruby', 'c01020', .15, coat=1, emit=.3), 'Head')]; rng = np.random.default_rng(3)
    for f in range(F0, F1):
        b = Bt(f); u = max(0, min(1.05, U(b))); E.pose(mix(beast.ewalk(b / 2, .8), {'P1': (-50 * u - 4, 0, 34 * sd_(b)), 'P2': (-40 * u, 0, 30 * sd_(b)), 'P3': (-22 * u - 6, 0, -34 * sd_(b)), 'P4': (34 * u - 10, 0, -52 * sd_(b)), 'P5': (58 * u - 14, 0, -58 * sd_(b)), 'Head': (-9 * u + 3, 0, 11 * sd_(b)), 'ErL': (0, 0, 30 * u - 6), 'ErR': (0, 0, 6 - 30 * u)}, .92), loc=(0, Y(b), .10 * u), yaw=180, pitch=-5 * u, frame=f)
    fs = FOE(3)
    for q in range(36, 48):
        if q == 45: continue
        for j, x in enumerate((0.15 * (1 if q % 4 else -1),) if q % 2 == 0 else (-.95, .95)):
            me = fs[(q + j) % 3].copy(); o = link(bpy.data.objects.new('hit', me)); o.location = (x, Y(q) + 3.3, 0); kb = me.shape_keys.key_blocks['k']
            for f in range(F0, F1): kb.value = sm((Bt(f) - q) * 7); kb.keyframe_insert('value', frame=f)
            spin(o, q, (.35 * (1 if q % 4 else -1), 1) if q % 2 == 0 else (x * 1.1, .6), 9.0 if q % 2 == 0 else 3.0, 7.0, 1.3); burst((x, Y(q) + 3.1, 2.0 if q % 2 == 0 else .7), q, 40, q * 3 + j, .5)
        if q % 2: junk((0, Y(q) + 2.6, .1), q, 14, q, .8, .6); [clods([(q, (sx * .45, Y(q) + 1.9))], q, (0, -1, 0)) for sx in (-1, 1)]
    ms = troop('foe', ['spear', 'sword', 'spear'], GUARDP, ATT, 8000); swing(ms, lambda b, i: U(b + i)); LY = Y(45) + 3.6; scatter(ms, field(-13, 13, 4, LY - 1, 0, 1.5, 2, keep=lambda q: abs(q[0]) > 2.2), 0, 10, 3); scatter(ms, field(-13, 13, LY + 3, LY + 24, 0, 1.5, 4), 0, 8, 3)
    # the shield wall that breaks on the second drop
    wd = mat('wood', '4a2a18', .8, bump=.6, bscale=30, var=.3); W_ = []
    for x in np.arange(-6.5, 6.6, .55): W_.append((obj('stake', *tubes([[(0, .5, 0), (0, -.45, 1.7)]], [np.array([.10, .015])], 8, up=[1, 0, 0]), wd), x, 0))
    for z in (.6, 1.0): W_ += [(obj('beam', *tubes([[(-1.6, 0, z), (1.6, 0, z)]], [.11], 10, up=[0, 0, 1]), wd), x, 0) for x in (-4.8, -1.6, 1.6, 4.8)]
    for o, x, _ in W_:
        v = np.array([x * .7 + rng.normal(0, 1.2), rng.uniform(5, 11), rng.uniform(3, 8)]); w = rng.uniform(-7, 7, 3)
        for f in range(F0, F1): t = max(0, (f - fr(45)) / 30) if abs(x) < 4 else 0; o.location = (x + v[0] * t, LY + v[1] * t, max(0, v[2] * t - 4.9 * t * t)); o.rotation_euler = w * min(t, 1.2); [o.keyframe_insert(z_, frame=f) for z_ in ('location', 'rotation_euler')]
    for i, x in enumerate((-2.6, -1.5, -.5, .5, 1.5, 2.6)):
        me = fs[i % 3].copy(); o = link(bpy.data.objects.new('hit', me)); o.location = (x, LY + .9, 0); kb = me.shape_keys.key_blocks['k']
        for f in range(F0, F1): kb.value = sm((Bt(f) - 45) * 7); kb.keyframe_insert('value', frame=f)
        spin(o, 45 + .04 * i, (x * .35, 1), 6 + i % 3 * 2, 8.0, 1.4)
    if S == 'throw': [blast((x, LY + 1.2, 1.0), 45 + .05 * i, 1.8, i, 34) for i, x in enumerate((-2.4, 2.4))]; burst((0, LY - .2, 1.6), 45, 110, 5, 2.2); [blast((sx * 4.2, LY + 6, .5), q, 2.6, q, 18) for q, sx in ((46, 1), (47, -1))]; lightning([45, 47], 5)
    else: [blast((sx * 4.8, Y(q) + 9, .4), q, 2.4, q, 16) for q, sx in ((37, 1), (39, -1), (41, 1), (43, -1))]
    [flag(sx * (3.4 + i % 3), 6 + 5 * i, 5.0, 1.0, 2.0, mat('ef', 'a01818', .6, emit=.15), 1, i, f0=F0, f1=F1) for i, sx in enumerate((1, -1) * 4)]; fires([(sx * rng.uniform(3, 7), y) for y in range(5, 40, 5) for sx in (-1, 1)], (2, 4)); [smoke(sx * 13, 26 + 11 * i, 16, 2.2, i) for i, sx in enumerate((-1, 1, -1, 1))]; sparks(300, (-5, 0, 0), (5, 40, 7), b0, b1, up=.8, seed=4)
    rig(lambda b: (0, Y(b), 0), [A_((1.8, -1.6, 5.6), 0, 190, 'fff0dc', 1.6, (0, 2, 2.6)), A_((-4, 6, 6), 0, 700, 'ff8a40', 2, (0, 2, 2.6)), A_((4, 6, 6), 0, 700, 'ffb060', 2, (0, 2, 2.6)), A_((0, 1.5, 6.5), 0, 380, 'ffd8b0', 2.5, (0, 5.5, 1.2))])
    st = lambda b: .07 * math.exp(-6 * (b % 1)) * math.cos(20 * (b % 1)) * (b % 2 >= 1)
    cine(lambda b: ((.05 * math.sin(math.pi * b), Y(b) + .12, 3.92 + .12 * U(b) - st(b)), (0, Y(b) + 6, 1.55 + .5 * U(b) - st(b)), 18, 1.8 * math.sin(math.pi * b / 2)), 0, .03, .010); finish_me(me_(0, sword=True), RIGHT, {**SWORD[0], 'fist': (.8, 1.1)}, {**SWORD[1], 'fist': (.8, 1.1)}, (-.02, .0, -.10))
if S == 'leap':        # up and hold: over the river; down: land
    V_ = 5.4; Y = lambda b: V_ * (b - 52); JU = lambda b: U(b) if b < 51.4 else (sm((b - 51.4) / .6) if b < 54.45 else 1 - min(1, max(0, (b - 54.45) / .55)) ** 2 + .10 * -math.exp(-9 * max(0, b - 55)) * math.sin(14 * max(0, b - 55)) if b < 55.46 else U(b)); Zf = lambda b: 1.9 * max(0, 4 * ((b - 51.6) / 3.4) * (1 - (b - 51.6) / 3.4)) if 51.6 < b < 55 else 0; GY0, GY1 = Y(51.9), Y(54.7)
    sky(NIGHT_, 1.1, (.0, 1, .30), 'dfe8ff', 7); V, F = balls([(4, 150, 46)], [11], 48); obj('moon', V, F, glow('moon', 'e8f0ff', 4)); mountains(6, MT['night'], y0=80, base=-8); rk = stone('cliff', '4a5068', 1.2, 1.0, .9, .3); dn_ = stone('dirtn', '2a3048', 3, .7, .9, .3); rng = np.random.default_rng(4)
    for ya, yb in ((-60, GY0), (GY1, 90)): nx, ny = 60, 60; obj('top', [(x, y, .05 * math.sin(x * 1.3 + y * .7)) for y in np.linspace(ya, yb, ny) for x in np.linspace(-40, 40, nx)], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)], dn_)
    for ye in (GY0, GY1):
        nx, nz = 110, 24; V = np.array([(x, ye + .35 * math.sin(x * .7) + .2 * math.sin(x * 1.9), -.42 * a) for a in range(nz) for x in np.linspace(-40, 40, nx)]); V = V + rng.normal(0, .10, V.shape) * (V[:, 2:] < -.1); obj('wall', V, [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)], rk)
    o = ocean(b0, b1, 60, .5, 1.2, y=0, speed=2.2, n=3); o.location[2] = -7.5; rocks(60, (-9, Y(48)), (9, GY0 - 1), 3, (.08, .4), keep=lambda x, y: abs(x) > 1.4); rocks(90, (-12, GY1 + 1), (12, GY1 + 40), 5, (.1, .6), keep=lambda x, y: abs(x) > 1.6); grass(900, (-9, Y(48)), (9, GY0), 2, c='2a4a5a', keep=lambda x, y: abs(x) > 1.1)
    LP = {**beast.gallop(.62), 'ShL': -46, 'ShR': -34, 'FoL': -26, 'FoR': -20, 'CaL': 34, 'CaR': 62, 'Neck1': 16, 'Neck2': 6, 'Head': -14}; h = beast.horse(coat='b4a894', dark='5a4a3c', cloth='14506a', plume='e8a020'); pt_ = lambda b: (-22 * (1 - 2 * (b - 51.6) / 3.4) if 51.6 < b < 55 else 0)
    for f in range(F0, F1): b = Bt(f); k = sm(min(1, Zf(b) * 1.6)); h.pose(mix(beast.gallop(b), LP, k), loc=(0, Y(b), Zf(b) + beast.bounce(b) * (1 - k)), yaw=180, pitch=pt_(b), frame=f, wind=1.3, t=b)
    fires([(sx * rng.uniform(2, 7), GY1 + rng.uniform(3, 26)) for sx in (-1, 1) for _ in range(7)], (1.4, 2.6)); arrows(150, (-9, -46, 5), (9, -34, 8), (-5, GY0 - 3, -4), (5, GY1 + 12, 0), 49.4, 53.6, 1.5, 3, 5); sparks(260, (-6, Y(48), -2), (6, GY1 + 20, 5), b0, b1, up=.4, seed=3, c='9ac8ff', s=6); clods([(55, (sx * .3, Y(55) + .9)) for sx in (-1, 0, 1)] + [(51.5, (sx * .25, Y(51.5) + .6)) for sx in (-1, 1)], 5, (0, 1, 0), '4a5068'); lightning([48, 52, 55], 5); [blast((sx * 3.2, Y(55) + 5, .3), 55, 2.4, sx + 3, 20) for sx in (-1, 1)]
    ms = troop('ally', ['spear', 'sword'], GUARDP, {**ATT, 'RightReach': (-.36, -.05, 2.05, -1, .2, .1)}, 6000); swing(ms, lambda b, i: U(b)); scatter(ms, [q for q in field(-10, 10, GY1 + 14, GY1 + 26, 0, 1.6, 5)], 0, 10, 4)
    lamps(Y, .28, 'dfe8ff'); A_((0, (GY0 + GY1) / 2, 6), 0, 5200, '8fb4ff', 8, (0, (GY0 + GY1) / 2, -7)); A_((-14, (GY0 + GY1) / 2, 2), 0, 5000, 'bcd4ff', 5, (4, (GY0 + GY1) / 2, -8)); pov(Y, Zf, lambda b: (-3.4 * math.sin(math.pi * min(1, max(0, (b - 51.6) / 3.4)) ** .9) if b < 55 else 0) + .5 * (JU(b) if b < 52 else 0), k=.6, roll=lambda b: 2 * math.sin(b * 2) * (Zf(b) > 0)); finish_me(me_(0), RIGHT + LEFT, REINS, {**REINS, 'LeftReach': (.13, -.50, 1.42, 1, .2, -.5), 'RightReach': (-.13, -.50, 1.42, -1, .2, -.5)}, u=JU); ropes()
for _o in bpy.data.objects:
    if _o.data and any(_o.data == _J.get(k) for k in ('wh', 'he')): _o.hide_render = True
kit2.draw(globals(), AT, {})
