"""Horse and elephant: one smooth sculpted body (signed distance blend), own bones, hair, harness, gaits."""
import bpy, bmesh, math, os, tempfile
import numpy as np, openvdb
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from people import mat, tubes, balls, lathe, MATS
A3 = lambda *v: np.array(v, float)

def cone(P, a, b, ra, rb, sx=1.0):
    a, b = A3(*a), A3(*b); ba = b - a; pa = P - a; h = np.clip((pa @ ba) / max(1e-9, ba @ ba), 0, 1)[..., None]; q = pa - h * ba; q[..., 0] /= sx
    return (np.sqrt((q * q).sum(-1)) - (ra + (rb - ra) * h[..., 0])) * min(1, sx)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)

def sculpt(prims, lo, hi, vox):
    """prims: (a, b, ra, rb, sx, blend[, 'cut']) ; legs etc. are given for +x and mirrored"""
    ax = [np.arange(l, h, vox, dtype=np.float32) for l, h in zip(lo, hi)]; D = None; X = np.stack(np.meshgrid(*ax, indexing='ij'), -1); X[..., 0] = np.abs(X[..., 0])
    for a, b, ra, rb, sx, k, *c in prims: d = cone(X, a, b, ra, rb, sx); D = d if D is None else (-smin(-D, d, k) if c else smin(D, d, k))
    g = openvdb.FloatGrid(1.0); g.copyFromArray(D.astype(np.float32)); v, t, q = g.convertToPolygons(0.0, 0.0); v = np.array(v) * vox + np.array(lo); return v, [tuple(f) for f in t] + [tuple(f) for f in q]

class Beast:
    def __init__(s, name, bones, prims, lo, hi, vox, material, tint, scale=1.0):
        s.name = name; s.B = {}; s.meshes = []; s.order = []
        for n, par, h, t, r in bones:
            for S in ((1, 'L'), (-1, 'R')) if n[0] == '*' else ((1, ''),): nm = n.strip('*') + S[1]; pr = par.strip('*') + S[1] if par and par[0] == '*' else par; s.B[nm] = (pr, A3(h[0] * S[0], *h[1:]), A3(t[0] * S[0], *t[1:]), r, S[0] if S[1] else 0); s.order.append(nm)
        arm = bpy.data.armatures.new(name); s.arm = bpy.data.objects.new(name, arm); bpy.context.scene.collection.objects.link(s.arm); bpy.context.view_layer.objects.active = s.arm; bpy.ops.object.mode_set(mode='EDIT')
        for n in s.order:
            pr, h, t, r, side = s.B[n]; e = arm.edit_bones.new(n); e.head = h; e.tail = t; e.parent = arm.edit_bones[pr] if pr else None; y = Vector(t - h).normalized(); e.align_roll(Vector((1, 0, 0)).cross(y))
        bpy.ops.object.mode_set(mode='OBJECT'); s.arm.scale = (scale,) * 3; s.scale = scale
        for b in s.arm.pose.bones: b.rotation_mode = 'XYZ'
        cache = os.path.join(tempfile.gettempdir(), 'beast_%s_%08x.npz' % (name.split('.')[0], abs(hash((str(prims), vox))) % 2 ** 32))
        v, f = sculpt(prims, lo, hi, vox); s.v, s.f = v, f; o = s.add('body', v, f, material, None, tint=tint); s.body = o; s.bvh = BVHTree.FromPolygons([tuple(q) for q in v], f)
    def weights(s, v, only=None, power=6):
        W = np.zeros((len(v), len(s.order)))
        for i, n in enumerate(s.order):
            if only and n not in only: continue
            pr, h, t, r, side = s.B[n]; ba = t - h; k = np.clip((v - h) @ ba / (ba @ ba), 0, 1)[:, None]; d = np.linalg.norm(v - h - k * ba, axis=1) / r; w = np.maximum(d, .15) ** -power; W[:, i] = np.where(v[:, 0] * side < -.004, 0, w) if side else w
        W /= W.sum(1, keepdims=True); return W
    def add(s, nm, v, f, m, bone=None, tint=None, shade=True, solid=0, W=None):
        v = np.asarray(v, float); me = bpy.data.meshes.new(s.name + nm); me.from_pydata(v.tolist(), [], [tuple(int(i) for i in q) for q in f]); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(m); me.polygons.foreach_set('use_smooth', [shade] * len(me.polygons))
        a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', v.astype(np.float32).ravel())
        if tint is not None: c = np.ones((len(v), 4), np.float32); c[:, :3] = tint(v); q = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', c.ravel())
        o = bpy.data.objects.new(s.name + nm, me); bpy.context.scene.collection.objects.link(o); o.parent = s.arm
        if W is None:
            if bone: W = np.zeros((len(v), len(s.order))); W[:, s.order.index(bone)] = 1
            else:
                W = s.weights(v)
                if len(f) > 5000:
                    E = np.array([(q[i], q[(i + 1) % len(q)]) for q in f for i in range(len(q))])
                    for _ in range(10): N = np.zeros_like(W); C = np.zeros(len(v)); np.add.at(N, E[:, 0], W[E[:, 1]]); np.add.at(C, E[:, 0], 1); W = .4 * W + .6 * N / np.maximum(C, 1)[:, None]
        for i, n in enumerate(s.order):
            q = W[:, i]
            if q.max() < .01: continue
            g = o.vertex_groups.new(name=n); lv = np.round(q * 40).astype(int)
            for l in np.unique(lv):
                if l: g.add(np.nonzero(lv == l)[0].tolist(), l / 40, 'REPLACE')
        md = o.modifiers.new('a', 'ARMATURE'); md.object = s.arm
        if solid: z = o.modifiers.new('s', 'SOLIDIFY'); z.thickness = solid; z.offset = 1
        s.meshes.append(o); return o
    def hit(s, c, d, off=0):
        """body surface seen from inside point c along d"""
        d = Vector(d).normalized(); p = Vector(c) + d * 2.5; r = s.bvh.ray_cast(p, -d); return np.array(r[0] + d * off) if r[0] else np.array(c)
    def out(s, c, d, off=0):
        """first way out of the body from inside point c"""
        d = Vector(d).normalized(); r = s.bvh.ray_cast(Vector(c), d); return np.array(r[0] + d * off) if r[0] else np.array(c)
    def ring(s, c, n, off=.008, k=48, a0=0, a1=2 * math.pi):
        n = Vector(n).normalized(); u = Vector((1, 0, 0)); w = n.cross(u).normalized(); return [s.out(c, u * math.cos(a) + w * math.sin(a), off) for a in np.linspace(a0, a1, k)]
    def strap(s, pts, r, m, bone=None, flat=.35, nm='strap'):
        v, f = tubes([pts], [r], 8, flat=flat); return s.add(nm, v, f, m, bone)
    def strands(s, nm, paths, r, m, W=None, sides=4, wave=.05):
        """hair with wind waves (shape keys w0, w1)"""
        n = len(paths[0]); pr = r * np.array([.8, 1, 1, .95, .85, .7, .5, .1]) if n == 8 else r * np.linspace(1, .1, n); v, f = tubes(paths, [pr] * len(paths), sides); v = np.array(v); o = s.add(nm, v, f, m, None, W=s.weights(v, W[0], 4) if W else None); per = len(v) // len(paths); t = np.tile(np.repeat(np.linspace(0, 1, n), per // n)[:per], len(paths)) if per % n == 0 else np.linspace(0, 1, per).repeat(1); t = np.resize(t, len(v)); ph = np.repeat(np.random.default_rng(1).uniform(-.5, .5, len(paths)), per); o.shape_key_add(name='Basis')
        for k, fn in (('w0', np.sin), ('w1', np.cos)): q = o.shape_key_add(name=k); q.slider_min = -2; q.slider_max = 2; w = wave * t ** 1.3 * fn(5 * t + ph); q.data.foreach_set('co', (v + np.c_[w, .5 * w * 0, .9 * w]).ravel())
        s.hair = getattr(s, 'hair', []) + [o]; return o
    def sheet(s, nm, y0, y1, a, off, m, trim, zc, nu=60, nv=30, r=.011):
        """cloth laid over the back: -a..a around the body, y0..y1 along it"""
        V = []; pt = []
        for j in range(nv):
            y = y0 + (y1 - y0) * j / (nv - 1)
            for i in range(nu): th = -a + 2 * a * i / (nu - 1); V.append(s.hit((0, y, zc), (math.sin(th), 0, math.cos(th)), off)); pt.append((th * .33, y, 1))
        o = s.add(nm, V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], m, None, solid=.008); q = o.data.attributes.new('pat', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', np.array(pt, np.float32).ravel())
        V = np.array(V).reshape(nv, nu, 3); s.strap([*V[0], *V[1:, -1], *V[-1][::-1][1:], *V[::-1][1:, 0]], r, trim, nm=nm + 'e', flat=.8); return V
    def seat(s, bone='Body'):
        """empty that rides on a bone; at rest it equals the animal's own space (so riders use body coordinates)"""
        e = bpy.data.objects.new(s.name + 'seat', None); bpy.context.scene.collection.objects.link(e); b = s.arm.data.bones[bone]; e.parent = s.arm; e.parent_type = 'BONE'; e.parent_bone = bone; e.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); return e
    # ---------- posing ----------
    def pose(s, ang, loc=(0, 0, 0), yaw=0, pitch=0, frame=None, wind=0, t=0, stand=None, roll=0):
        """ang: bone -> degrees about the side axis (or (x, y, z)).  stand: bones whose tail must touch the ground"""
        for n in s.order:
            a = ang.get(n, 0); a = a if isinstance(a, (tuple, list)) else (a, 0, 0); s.arm.pose.bones[n].rotation_euler = [math.radians(q) for q in a]
        R = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(pitch), 3, 'X') @ Matrix.Rotation(math.radians(roll), 3, 'Y'); s.arm.rotation_euler = R.to_euler(); L = Vector(loc)
        if stand: bpy.context.view_layer.update(); q = [R @ (s.arm.pose.bones[n].tail * s.scale) for n in stand]; k = min(q, key=lambda z: z[2]); L = L + Vector((-k[0], -k[1], -k[2])) if stand and pitch else L + Vector((0, 0, -k[2]))
        s.arm.location = L
        for o in getattr(s, 'hair', []): kb = o.data.shape_keys.key_blocks; kb['w0'].value = wind * math.cos(t * 7); kb['w1'].value = wind * math.sin(t * 7); frame is not None and [kb[k].keyframe_insert('value', frame=frame) for k in ('w0', 'w1')]
        if frame is not None:
            s.arm.keyframe_insert('location', frame=frame); s.arm.keyframe_insert('rotation_euler', frame=frame); [b.keyframe_insert('rotation_euler', frame=frame) for b in s.arm.pose.bones]

def sm(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def gallop(t, k=1.0):
    """bone angles for stride position t (1.0 = one stride)"""
    A = {}
    for leg, off in (('HL', 0), ('HR', .11), ('FL', .40), ('FR', .53)):
        u = (t - off) % 1; f = leg[0] == 'F'; S = leg[1]; st = .30; a, b = (-36, 40) if f else (-42, 34)
        if u < st: x = u / st; th = a + (b - a) * x; q = 0; e = math.sin(math.pi * x)
        else: x = (u - st) / (1 - st); th = b + (a - b) * sm(x * 1.05); q = math.sin(math.pi * min(1, x * 1.08)) ** 1.2 if x < .926 else 0; e = 0
        if f: A.update({'Sh' + S: .55 * k * th, 'Fo' + S: .55 * k * th - 22 * q * k, 'Ca' + S: 98 * q * k, 'Fe' + S: 55 * q * k - 24 * e * k})
        else: A.update({'Th' + S: k * th - 12 * q * k, 'Ga' + S: 52 * q * k - 6 * e, 'Ho' + S: -62 * q * k + 8 * e, 'Hf' + S: 60 * q * k - 24 * e * k})
    c = math.cos(2 * math.pi * (t - .25)); A.update({'Rump': 7 * k * c, 'Neck1': -10 + 7 * k * c + 20 * 1, 'Neck2': 6 + 3 * k * c, 'Head': -16 - 6 * k * c, 'T1': 52 + 9 * math.sin(2 * math.pi * t), 'T2': 12 + 9 * math.sin(2 * math.pi * t - 1), 'T3': -10 + 9 * math.sin(2 * math.pi * t - 2), 'T4': -12 + 9 * math.sin(2 * math.pi * t - 3)}); return A
def bounce(t): return .10 * (.5 + .5 * math.cos(2 * math.pi * (t - .80)))

def horse(name='Chetak', coat='3a4a6c', dark='0a0c12', cloth='6a0a16', scale=1.14, tack=True, vox=.011, armour=True, seed=1, hair_k=1.0, plume='8a0c14', eye=None):
    k1, k2, k3, k4 = (.165, -.43, .545), (.165, -.435, .215), (.165, -.50, .055), (.17, -.415, .93); h1, h2, h3, h4 = (.185, .37, .93), (.165, .70, .585), (.165, .655, .215), (.165, .585, .055)
    prims = [((0, -.42, 1.20), (0, .10, 1.17), .285, .325, .86, .1), ((0, .10, 1.17), (0, .50, 1.27), .315, .285, .90, .12), ((0, -.48, 1.12), (0, -.52, 1.22), .22, .22, .95, .12), ((0, -.30, 1.45), (0, .05, 1.42), .085, .06, .9, .16), ((.08, .52, 1.32), (.09, .62, 1.22), .205, .20, .85, .10),
        ((0, -.46, 1.33), (0, -.80, 1.60), .235, .150, .64, .14), ((0, -.80, 1.60), (0, -.99, 1.88), .150, .105, .66, .08), ((0, -.42, 1.52), (0, -1.00, 1.96), .075, .055, .62, .10),
        ((0, -1.02, 1.905), (0, -1.12, 1.83), .100, .098, .74, .05), ((.030, -1.09, 1.78), (.028, -1.14, 1.74), .085, .078, .62, .04), ((0, -1.08, 1.89), (0, -1.36, 1.565), .078, .052, .76, .05), ((0, -1.17, 1.72), (0, -1.35, 1.535), .060, .044, .74, .05), ((0, -1.355, 1.555), (0, -1.40, 1.51), .060, .054, .86, .03), ((0, -1.345, 1.49), (0, -1.36, 1.485), .032, .030, 1.0, .025), ((.052, -1.120, 1.865), (.050, -1.15, 1.84), .026, .022, 1, .03),
        ((.13, -.44, 1.32), (.17, -.46, 1.08), .135, .125, .70, .08), ((.165, -.42, 1.05), k4, .118, .092, .80, .07), (k4, k1, .080, .050, .85, .05), ((.165, -.44, .56), (.165, -.438, .53), .053, .050, .9, .025), (k1, k2, .040, .031, .9, .03), ((.165, -.43, .225), k2, .043, .041, .95, .025), (k2, k3, .034, .040, 1, .02),
        ((.13, .50, 1.16), h1, .215, .130, .72, .09), (h1, h2, .118, .050, .74, .07), ((.165, .70, .61), (.165, .69, .555), .056, .050, .85, .03), (h2, h3, .044, .033, .9, .03), ((.165, .655, .225), h3, .045, .043, .95, .025), (h3, h4, .035, .041, 1, .02),
        ((.105, -1.375, 1.545), (.10, -1.39, 1.53), .052, .045, 1, .02, 'cut') if 0 else ((.040, -1.398, 1.535), (.038, -1.405, 1.52), .020, .018, 1, .015)]
    bones = [('Body', None, (0, .15, 1.25), (0, -.40, 1.28), .32), ('Rump', 'Body', (0, .15, 1.25), (0, .66, 1.28), .30), ('Neck1', 'Body', (0, -.46, 1.36), (0, -.80, 1.62), .19), ('Neck2', 'Neck1', (0, -.80, 1.62), (0, -1.01, 1.91), .12), ('Head', 'Neck2', (0, -1.01, 1.91), (0, -1.40, 1.50), .10),
        ('*Sh', 'Body', (.13, -.38, 1.32), (.165, -.42, .98), .15), ('*Fo', '*Sh', (.165, -.42, .98), k1, .075), ('*Ca', '*Fo', k1, k2, .045), ('*Fe', '*Ca', k2, (.165, -.51, .01), .045), ('*Th', 'Rump', (.13, .50, 1.22), h1, .20), ('*Ga', '*Th', h1, h2, .085), ('*Ho', '*Ga', h2, h3, .048), ('*Hf', '*Ho', h3, (.165, .575, .01), .048),
        ('T1', 'Rump', (0, .78, 1.36), (0, .90, 1.26), .05), ('T2', 'T1', (0, .90, 1.26), (0, .96, 1.02), .05), ('T3', 'T2', (0, .96, 1.02), (0, .97, .74), .06), ('T4', 'T3', (0, .97, .74), (0, .96, .42), .08)]
    def tint(v):
        z, y = v[:, 2], v[:, 1]; leg = 1 - np.clip((z - .42) / .42, 0, 1); muz = np.clip((-y - 1.22) / .16, 0, 1); d = np.maximum(leg, muz * .85); rng = np.random.default_rng(2); dap = np.zeros(len(v)); C = rng.uniform((-.35, -.6, .85), (.35, .8, 1.5), (260, 3))
        for c in C: dap = np.maximum(dap, np.exp(-((v - c) ** 2).sum(1) / .0011))
        dap *= np.clip((z - .85) / .2, 0, 1) * np.clip((y + .7) / .2, 0, 1); base = .86 + .55 * dap; lo = np.array([.13, .14, .17]); return np.clip(base[:, None] * (1 - d[:, None]) + lo * d[:, None], 0, 1.5)
    s = Beast(name, bones, prims, (-.46, -1.52, .02), (.46, .92, 2.10), vox, mat('skin_h' + coat, coat, .56, sheen=.18, spec=.35, bump=.25, bscale=140, var=.10), tint, scale); hoof = mat('hoof', '1a1512', .35); hair = mat('mane' + dark, dark, .38, sheen=.2, spec=.6); gold = mat('gold', 'f2b23c', .22, 1); lea = mat('tack' + cloth, '5a0f14', .5, bump=.2)
    for S, sg in (('L', 1), ('R', -1)):
        for c, b, y in ((k2, 'Fe', -.515), (h3, 'Hf', .572)): v, f = lathe(lambda u, t: (sg * .165 + math.cos(u) * (.062 - .016 * t), y + math.sin(u) * (.072 - .018 * t) + .035 * t, .002 + .078 * t), 28, 5, cap=True); s.add('hoof', v, f, hoof, b + S)
        v, f = balls([(sg * .068, -1.138, 1.853)], [.0255], 14); s.add('eye', v, f, mat('heye', '0a0604', .04, coat=1) if not eye else mat('heye' + eye, eye, .1, emit=9), 'Head'); v, f = balls([(sg * .0862, -1.150, 1.862)], [.0042], 8); s.add('glint', v, f, mat('glint', 'ffffff', .2, emit=2.5), 'Head'); v, f = balls([(sg * .0525, -1.408, 1.524)], [.0125], 10); s.add('nos', v, f, mat('nostril', '0a0708', .8), 'Head')
        # curved-in ears of the breed
        T = np.linspace(0, 1, 12); base = A3(sg * .048, -1.005, 1.985); path = [base + [sg * (.030 * math.sin(math.pi * .75 * q) - .040 * q ** 3), -.020 * q, .165 * q] for q in T]; rr = .031 * np.sin(np.pi * np.clip(.18 + .80 * T, 0, 1)) ** .8 + .002; v, f = tubes([path], [rr], 12, flat=.55, up=[0, 1, 0]); s.add('ear', v, f, MATS['skin_h' + coat], 'Head', tint=lambda q: np.clip(1 - 1.0 * (q[:, 2:] - 2.02) / .14, .2, 1) * np.ones(3)); v, f = tubes([[p + [0, -.013, 0] for p in path[1:-2]]], [rr[1:-2] * .62], 8, flat=.4, up=[0, 1, 0]); s.add('earin', v, f, mat('earin', '2a1c20', .8), 'Head')
    rng = np.random.default_rng(seed); ps = []                                    # mane, forelock, tail
    for i in range(int(900 * hair_k)): t = rng.random(); y = -.40 - .60 * t; r0 = s.hit((0, y, 1.55 + .28 * t), (0, .45, 1), -.006); sd = 1 if rng.random() < .8 else -1; ln = rng.uniform(.24, .44) * (1 - .25 * t); out = rng.normal(0, .018); ps.append([r0 + [sd * (.085 * math.sin(1.45 * q) * (1.15 - .35 * t)) + out * q, .10 * q * q + .05 * q + rng.normal(0, .004), .035 * math.sin(math.pi * q) - ln * q ** 1.5] for q in np.linspace(0, 1, 8)])
    s.strands('mane', ps, .0062, hair, (('Neck1', 'Neck2'),), wave=.075); ps = []
    for i in range(170): r0 = A3(rng.normal(0, .020), -1.0 + rng.normal(0, .012), 1.995); ln = rng.uniform(.13, .24); sx = rng.normal(0, .035); ps.append([r0 + [sx * q, -.115 * math.sin(1.3 * q) - .06 * q, .03 * math.sin(math.pi * q) - ln * q ** 1.4] for q in np.linspace(0, 1, 8)])
    s.strands('forelock', ps, .0034, hair, (('Head',),), wave=.02); ps = []; tb = [A3(0, .76, 1.37), A3(0, .90, 1.27), A3(0, .96, 1.02), A3(0, .97, .74), A3(0, .96, .40)]
    for i in range(int(420 * hair_k)):
        a = rng.uniform(0, 6.28); r = math.sqrt(rng.random()); st = rng.uniform(0, .9); e = rng.uniform(3.0, 4.0); p = []
        for q in np.linspace(st, e, 8): j = min(3, int(q)); c = tb[j] + (tb[j + 1] - tb[j]) * (q - j); w = .028 + .075 * math.sin(math.pi * min(1, q / 4.6)); p.append(c + [math.cos(a) * r * w, math.sin(a) * r * w, 0])
        ps.append(p)
    s.strands('tail', ps, .0068, hair, (('T1', 'T2', 'T3', 'T4'),), wave=.07)
    if tack:
        red = mat('hcloth' + cloth, cloth, .55, sheen=.15, bump=.3, bscale=300, motif='f0b63a', mscale=.075, var=.06)
        E = s.sheet('cloth', -.30, .62, 1.95, .012, red, gold, 1.20); n = E.shape[1]
        ps = [];                                                                # gold fringe along the lower edges
        for sd in (0, -1):
            for q in np.linspace(0, len(E) - 1.01, 70): j = int(q); c = E[j, sd] * (1 - q + j) + E[j + 1, sd] * (q - j); ps.append([c + [0, 0, -.055 * w] for w in np.linspace(0, 1, 5)])
        v, f = tubes(ps, [.0045] * len(ps), 5); s.add('fringe', v, f, gold)
        # saddle: seat with raised front and back
        V = [];
        for j in range(26):
            y = -.27 + .50 * j / 25; q = j / 25; rise = .030 + .115 * max(0, 1 - q / .22) ** 1.5 + .135 * max(0, (q - .74) / .26) ** 1.4; wd = .62 + .18 * math.sin(math.pi * q)
            for i in range(30): th = -wd + 2 * wd * i / 29; edge = 1 - abs(2 * i / 29 - 1) ** 5; V.append(s.hit((0, y, 1.20), (math.sin(th), 0, math.cos(th)), .018 + rise * edge))
        s.add('saddle', V, [(j * 30 + i, j * 30 + i + 1, (j + 1) * 30 + i + 1, (j + 1) * 30 + i) for j in range(25) for i in range(29)], mat('sleather', '6a2a14', .38, bump=.25, bscale=120, coat=.2), None, solid=.012); G = np.array(V).reshape(26, 30, 3)
        for e in (G[0], G[-1]): s.strap(list(e), .014, gold, flat=.9)
        s.strap(s.ring((0, -.12, 1.15), (0, 1, .02), .022), .022, lea, flat=.3); c = s.ring((0, -.50, 1.17), (0, -.80, .60), .014); s.strap(c, .020, lea, flat=.35); v, f = balls([q + [0, 0, -.022] for q in c[::2]], [.014] * len(c[::2]), 8); s.add('beads', v, f, gold)
        s.strap(s.ring((0, .52, 1.20), (0, 1, .55), .014, a0=.15, a1=math.pi - .15), .016, lea, flat=.35)
        for c, nn, r in (((0, -1.315, 1.60), (0, .75, .9), .0085), ((0, -1.055, 1.885), (0, .95, .15), .0095), ((0, -1.075, 1.855), (0, .35, .95), .0085)): s.strap(s.ring(c, nn, .006), r, lea, 'Head', flat=.45)
        for sg in (1, -1): a = s.hit((0, -1.10, 1.80), (sg, 0, 0), .006); b = s.hit((0, -1.315, 1.60), (sg, 0, 0), .006); s.strap([s.hit((0, *(a[1:] + (b - a)[1:] * q)), (sg, 0, 0), .006) for q in np.linspace(0, 1, 10)], .0085, lea, 'Head', flat=.45); v, f = balls([b], [.017], 10); s.add('ringg', v, f, gold, 'Head')
        v, f = lathe(lambda u, t: (math.cos(u) * .030 * (1 - t * t), -1.150 - .012 * (1 - t), 1.905 + math.sin(u) * .042 * (1 - t * t)), 24, 6); s.add('brow', v, f, gold, 'Head'); v, f = balls([(0, -1.172, 1.905)], [.014], 10); s.add('ruby', v, f, mat('ruby', 'c00818', .08, coat=1, emit=.3), 'Head')
        ps = [[A3(math.sin(a) * .15 * q ** 1.5, -1.015 + .06 * q * q, 2.0 + .34 * q - .12 * q * q * abs(math.sin(a) * 2)) for q in np.linspace(0, 1, 8)] for a in np.linspace(-.9, .9, 34)]; s.strands('plume', ps, .0095, mat('plume' + plume, plume, .7), (('Head',),), wave=.02)
        for sg in (1, -1):
            b = s.out((0, -1.315, 1.60), (sg, 0, 0), .012); e = A3(sg * .05, -.40, 1.70); T = np.linspace(0, 1, 18); v, f = tubes([[b + (e - b) * q + [sg * .125 * math.sin(math.pi * q) ** .8, 0, -.06 * math.sin(math.pi * q)] for q in T]], [.0085], 8); W = np.zeros((len(v), len(s.order))); w = np.repeat(T, 8); W[:, s.order.index('Head')] = 1 - w; W[:, s.order.index('Body')] = w; s.add('rein', v, f, lea, W=W)
    if armour:      # steel face plate, neck plates and chest plate with gold edges
        st = mat('hplate', '7c869c', .28, .92, bump=.15, bscale=30)
        def front(x, y, z, off, d=(0, .80, -.60)): h = s.bvh.ray_cast(Vector((x, y, z)) - Vector(d).normalized() * .6, Vector(d).normalized()); return np.array(h[0]) + np.array(h[1]) * off if h[0] else A3(x, y, z)
        V = []; nu, nv = 17, 26; a0, a1 = A3(0, -1.06, 1.97), A3(0, -1.375, 1.60)
        for j in range(nv):
            t = j / (nv - 1); w = .066 * (1 - .42 * t) * (1 - .35 * math.exp(-((t - .28) / .09) ** 2)) * min(1, (1 - t) * 6 + .15); c = a0 + (a1 - a0) * t
            for i in range(nu): x = -w + 2 * w * i / (nu - 1); V.append(front(x, c[1], c[2], .010 + .010 * (1 - abs(x) / w)))
        s.add('chanf', V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], st, 'Head', solid=.006); G = np.array(V).reshape(nv, nu, 3); s.strap([*G[0], *G[1:, -1], *G[-1][::-1][1:], *G[::-1][1:, 0]], .0055, gold, 'Head', flat=.9); v, f = lathe(lambda u, t: tuple(G[7, 8] + A3(math.cos(u) * .020 * (1 - t), 0, 0) + A3(0, .60, .80) * math.sin(u) * .020 * (1 - t) + A3(0, -.80, .60) * .13 * t), 12, 6, cap=True); s.add('spike', v, f, gold, 'Head')
        for k in range(6):
            t = k / 5; y = -.52 - .40 * t; z = 1.44 + .36 * t; e = [s.hit((0, y, z - .10), (math.sin(a), -.45 * abs(math.cos(a)) * 0, math.cos(a)), .020 - .001 * k) for a in np.linspace(-1.15, 1.15, 22)]; e2 = [q + A3(0, .085, -.050) + (q - A3(0, y, z - .10)) * .12 for q in e]; s.add('crin', e + e2, [(q, q + 1, q + 23, q + 22) for q in range(21)], st, None, solid=.005, W=s.weights(np.array(e + e2), ('Neck1', 'Neck2', 'Body'), 5)); s.strap(e2, .0055, gold, None, flat=.8)
        V = []; nu, nv = 40, 12
        for j in range(nv):
            for i in range(nu): a = -1.25 + 2.5 * i / (nu - 1); t = j / (nv - 1); q = s.hit((0, -.34, 1.42 - .36 * t), (math.sin(a), -math.cos(a), -.05), .022 + .012 * t); V.append(q)
        s.add('peyt', V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], st, None, solid=.007); G = np.array(V).reshape(nv, nu, 3); s.strap([*G[0], *G[1:, -1], *G[-1][::-1][1:], *G[::-1][1:, 0]], .010, gold, flat=.8); c = G[5, nu // 2]; v, f = lathe(lambda u, t: (c[0] + math.cos(u) * .085 * (1 - t), c[1] - .010 - .040 * math.sin(t * 1.57), c[2] + math.sin(u) * .085 * (1 - t)), 32, 8); s.add('psun', v, f, gold, 'Body')
        ps = []
        for q in range(16): a = 6.2832 * q / 16; L = .155 if q % 2 == 0 else .125; ps.append([c + [math.cos(a + .1 * math.sin(6 * w)) * (.085 + (L - .085) * w), -.014 + .02 * w * abs(math.cos(a)), math.sin(a + .1 * math.sin(6 * w)) * (.085 + (L - .085) * w)] for w in np.linspace(0, 1, 6)])
        v, f = tubes(ps, [np.linspace(.013, .001, 6)] * 16, 6, up=[0, 1, 0]); s.add('prays', v, f, gold, 'Body')
    return s

def ewalk(t, k=1.0):
    A = {}
    for leg, off in (('HL', 0), ('FL', .25), ('HR', .5), ('FR', .75)):
        u = (t - off) % 1; S = leg[1]; st = .62
        if u < st: x = u / st; th = -17 + 34 * x; q = 0
        else: x = (u - st) / (1 - st); th = 17 - 34 * sm(x); q = math.sin(math.pi * x)
        if leg[0] == 'F': A.update({'Sh' + S: k * th - 8 * q, 'Fo' + S: 34 * q * k})
        else: A.update({'Th' + S: k * th - 14 * q * k, 'Ga' + S: 30 * q * k})
    w = 2 * math.pi * t; A.update({'Head': (3 * math.sin(2 * w), 0, 3 * math.sin(w)), 'P1': 5 * math.sin(w), 'P2': 8 * math.sin(w - .8), 'P3': 12 * math.sin(w - 1.6), 'P4': 14 * math.sin(w - 2.4), 'P5': 14 * math.sin(w - 3), 'ErL': (0, 0, 12 + 10 * math.sin(w)), 'ErR': (0, 0, -12 - 10 * math.sin(w)), 'Tl': 8 * math.sin(w)}); return A

def elephant(name='Hathi', cloth='0a2a20', scale=1.0, vox=.022, howdah=True):
    P_ = [(0, -1.95, 2.02), (0, -2.24, 1.58), (0, -2.30, 1.12), (0, -2.30, .72), (0, -2.42, .40), (0, -2.62, .27)]; R_ = [.225, .165, .130, .100, .080, .062]
    prims = [((0, -.62, 1.92), (0, .62, 1.92), .72, .77, .84, .2), ((0, -.30, 2.28), (0, .60, 2.32), .42, .40, .9, .3), ((0, .75, 1.88), (0, 1.0, 1.72), .66, .55, .86, .25), ((0, -.75, 1.95), (0, -1.25, 2.18), .62, .50, .82, .25), ((0, -1.45, 2.30), (0, -1.62, 2.20), .47, .42, .88, .18), ((.17, -1.42, 2.66), (.16, -1.52, 2.56), .20, .22, 1, .14), ((.24, -1.62, 2.02), (.16, -1.80, 1.90), .20, .16, .9, .12), ((0, -1.62, 1.86), (0, -1.88, 1.60), .17, .08, .9, .10),
        ((0, -1.72, 2.30), P_[0], .33, R_[0], .95, .16), *[(P_[i], P_[i + 1], R_[i], R_[i + 1], 1, .05) for i in range(5)], ((.17, -1.86, 1.93), (.20, -2.02, 1.72), .115, .085, 1, .06),
        ((.36, -.72, 1.80), (.40, -.74, 1.05), .33, .215, .85, .15), ((.40, -.74, 1.05), (.40, -.74, .16), .205, .185, 1, .08), ((.40, -.75, .12), (.40, -.76, .10), .215, .22, 1, .05), ((.36, .82, 1.62), (.39, .68, .98), .37, .215, .82, .16), ((.39, .68, .98), (.39, .86, .40), .205, .170, 1, .08), ((.39, .86, .40), (.39, .84, .12), .170, .195, 1, .06)]
    bones = [('Body', None, (0, .3, 1.95), (0, -.9, 1.95), .75), ('Rump', 'Body', (0, .3, 1.95), (0, 1.2, 1.8), .70), ('Head', 'Body', (0, -1.12, 2.15), (0, -1.75, 2.30), .48), ('P1', 'Head', P_[0], P_[1], .20), ('P2', 'P1', P_[1], P_[2], .15), ('P3', 'P2', P_[2], P_[3], .12), ('P4', 'P3', P_[3], P_[4], .10), ('P5', 'P4', P_[4], P_[5], .09), ('*Er', 'Head', (.36, -1.30, 2.30), (.80, -1.05, 2.05), .2), ('*Sh', 'Body', (.36, -.70, 1.80), (.40, -.74, 1.02), .27), ('*Fo', '*Sh', (.40, -.74, 1.02), (.40, -.76, .02), .21), ('*Th', 'Rump', (.36, .82, 1.62), (.39, .68, .98), .28), ('*Ga', '*Th', (.39, .68, .98), (.39, .86, .02), .21), ('Tl', 'Rump', (0, 1.50, 1.95), (0, 1.62, 1.10), .05)]
    def tint(v):
        y, z = v[:, 1], v[:, 2]; k = np.clip((-y - 1.75) / .4, 0, 1); n = .5 + .5 * np.sin(19 * v[:, 0] + 3 * np.sin(9 * z)) * np.sin(17 * z + 2 * np.sin(8 * y)); k = k * np.clip(n * 1.6 - .5, 0, 1) * .55; return np.stack([1 + .75 * k, 1 + .12 * k, 1 + .10 * k], 1) * (1 - .25 * np.clip((.5 - z) / .5, 0, 1))[:, None]
    s = Beast(name, bones, prims, (-1.0, -2.80, .0), (1.0, 1.72, 3.05), vox, mat('skin_el', '3c3a42', .72, bump=.9, bscale=22, var=.12), tint, scale); m = MATS['skin_el']; gold = mat('gold', 'f2b23c', .22, 1); iv = mat('ivory', 'f0e2c4', .3, coat=.3); nail = mat('nail', 'b8a68c', .5); red = mat('hcloth' + cloth, cloth, .55, sheen=.15, bump=.3, bscale=300, motif='f0b63a', mscale=.17, var=.06)
    for S, g in (('L', 1), ('R', -1)):
        o_ = A3(g * .36, -1.38, 2.30); V = []; nu, nv = 26, 16                                  # ears: leaf-shaped, slightly cupped
        for j in range(nv):
            q = j / (nv - 1)
            for i in range(nu): a = -1.95 + 2.75 * i / (nu - 1); r = q * (.66 + .16 * math.sin(a * 1.4 - .4) + .10 * max(0, -math.sin(a)) ** 2 + .015 * math.sin(9 * a)); V.append(o_ + [g * r * math.cos(a) * .92, .20 * r + .10 * math.sin(3 * q) * math.cos(a) + .012 * math.sin(14 * q + 2 * a), r * math.sin(a) * 1.05])
        s.add('ear', V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], m, 'Er' + S, tint=lambda v: np.stack([1 + .5 * np.clip((np.abs(v[:, 0]) - .75) / .3, 0, 1), np.ones(len(v)), np.ones(len(v))], 1), solid=.022)
        T = np.linspace(0, 1, 20); path = [A3(g * (.20 + .13 * math.sin(1.9 * q)), -2.0 - .78 * q, 1.74 - .30 * q + .42 * q * q) for q in T]; v, f = tubes([path], [.068 * (1 - T ** 2.4) + .006], 16); s.add('tusk', v, f, iv, 'Head')
        B = A3(g * .335, -2.72, 1.80); v = [B + [0, 0, 0], B + [g * .012, -.02, .055], B + [g * .10, -.62, .20], B + [0, -.02, -.055]]; v, f = tubes([[path[16] + (A3(g * .30, -3.42, 2.10) - path[16]) * w + [0, 0, -.10 * math.sin(math.pi * w)] for w in np.linspace(0, 1, 14)]], [np.array([.055, .06, .062, .064, .066, .066, .064, .06, .055, .047, .037, .026, .013, .001])], 8, flat=.22, up=[1, 0, 0]); s.add('tblade', v, f, mat('steel', 'f2f4f8', .28, .75, emit=.12), 'Head')
        for q in (.20, .52, .80): c = path[int(q * 19)]; d = path[int(q * 19) + 1] - path[int(q * 19) - 1]; d /= np.linalg.norm(d); a1 = np.cross(d, [0, 0, 1]); a1 /= np.linalg.norm(a1); a2 = np.cross(d, a1); r = .068 * (1 - q ** 2.4) + .012; v, f = tubes([[c + r * (a1 * math.cos(u) + a2 * math.sin(u)) for u in np.linspace(0, 6.284, 28)]], [.014], 8); s.add('tring', v, f, gold, 'Head')
        e = s.out((0, -1.74, 2.20), (g, -.18, 0), -.012); v, f = balls([e], [.040], 14); s.add('eye', v, f, mat('heye', '0a0604', .04, coat=1), 'Head'); v, f = balls([e + [g * .032, -.018, .016]], [.007], 8); s.add('glint', v, f, mat('glint', 'ffffff', .2, emit=2.5), 'Head')
        for bn, y in (('Fo', -.76), ('Ga', .84)): v, f = balls([(g * .40 + .205 * math.sin(a), y - .205 * math.cos(a), .065) for a in (-.95, -.48, 0, .48, .95)], [.047] * 5, 10); s.add('nails', v, f, nail, bn + S)
    v, f = tubes([[(0, 1.50, 1.98), (0, 1.60, 1.80), (0, 1.63, 1.40), (0, 1.62, 1.05)]], [[.05, .035, .025, .02]], 8); s.add('tail', v, f, m, 'Tl', tint=lambda v: np.ones((len(v), 3))); rng = np.random.default_rng(1); ps = [[A3(0, 1.62, 1.08) + [rng.normal(0, .02) * w * 2, rng.normal(0, .02) * w * 2, -.26 * w] for w in np.linspace(0, 1, 5)] for _ in range(50)]; v, f = tubes(ps, [.006] * 50, 4); s.add('tuft', v, f, mat('mane141820', '141820', .5), 'Tl')
    E = s.sheet('cloth', -.95, 1.05, 1.85, .030, red, gold, 1.90, 72, 40, .022); ps = []
    for sd in (0, -1):
        for q in np.linspace(0, len(E) - 1.01, 90): j = int(q); c = E[j, sd] * (1 - q + j) + E[j + 1, sd] * (q - j); ps.append([c + [0, 0, -.11 * w] for w in np.linspace(0, 1, 4)])
    v, f = tubes(ps, [.009] * len(ps), 5); s.add('fringe', v, f, gold)
    # forehead cloth with a gold sun-less diamond and bells
    V = []; nu, nv = 22, 26
    for j in range(nv):
        q = j / (nv - 1); w = .30 * (1 - q) ** .7 + .015
        for i in range(nu): x = -w + 2 * w * i / (nu - 1); z = 2.70 - .86 * q; h = s.bvh.ray_cast(Vector((x, -3.2, z)), Vector((0, 1, 0))); V.append(np.array(h[0]) + np.array(h[1]) * .016 if h[0] else A3(x, -1.9, z))
    o = s.add('brow', V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], red, 'Head', solid=.012); o.data.attributes.new('pat', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array([(q[0], q[2], 1) for q in V], np.float32).ravel()); G = np.array(V).reshape(nv, nu, 3); s.strap([*G[0], *G[1:, -1], *G[-1][::-1][1:], *G[::-1][1:, 0]], .018, gold, 'Head', flat=.8); v, f = balls([G[int(q), sd] + [0, -.01, -.03] for sd in (0, -1) for q in np.linspace(1, nv - 2, 9)], [.028] * 18, 8); s.add('bells', v, f, gold, 'Head')
    v, f = lathe(lambda u, t: (math.cos(u) * .085 * (1 - t * t), G[8, nu // 2][1] - .035 * t - .012, 2.42 + math.sin(u) * .12 * (1 - t * t)), 32, 8); s.add('boss', v, f, gold, 'Head')
    for c in ((0, .02, 1.8),): s.strap(s.ring(c, (0, 1, 0), .040), .035, mat('tackg', '5a0f14', .5, bump=.2), flat=.3)
    if howdah:
        wd = mat('hwood', '7a1a14', .4, bump=.2, bscale=60, coat=.3); z0 = 2.80
        def bx(c, z): x, y, zz = (q / 2 for q in z); V = [(c[0] + a * x, c[1] + b * y, c[2] + d * zz) for d in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; return V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        for c, z in (((0, .05, z0), (1.10, 1.30, .10)), ((.53, .05, z0 + .22), (.05, 1.30, .42)), ((-.53, .05, z0 + .22), (.05, 1.30, .42)), ((0, .68, z0 + .30), (1.10, .05, .60)), ((0, -.58, z0 + .15), (1.10, .05, .28))): v, f = bx(c, z); s.add('how', v, f, wd, 'Body', shade=False)
        for c, z in (((0, -.61, z0 + .29), (1.16, .03, .035)), ((.56, .05, z0 + .43), (.035, 1.36, .035)), ((-.56, .05, z0 + .43), (.035, 1.36, .035)), ((0, .71, z0 + .60), (1.16, .03, .035)), ((0, -.61, z0 + .02), (1.16, .03, .05))): v, f = bx(c, z); s.add('howg', v, f, gold, 'Body', shade=False)
        v, f = tubes([[(x, y, z0), (x, y, z0 + 1.42)] for x in (-.50, .50) for y in (-.53, .63)], [.024] * 4, 10, up=[0, 1, 0]); s.add('posts', v, f, gold, 'Body')
        v, f = lathe(lambda u, t: ((abs(math.cos(u)) ** .6 * math.copysign(1, math.cos(u))) * .72 * (1 - t ** 2.2) ** .8, .05 + (abs(math.sin(u)) ** .6 * math.copysign(1, math.sin(u))) * .80 * (1 - t ** 2.2) ** .8, z0 + 1.40 + .44 * t ** .8), 64, 16); o = s.add('canopy', v, f, red, 'Body', solid=.02); o.data.attributes.new('pat', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array([(math.atan2(q[1], q[0]) * .8, q[2], 1) for q in v], np.float32).ravel()); v, f = balls([(0, .05, z0 + 1.88), (0, .05, z0 + 1.96)], [.06, .035], 12); s.add('fin', v, f, gold, 'Body'); ps = [[A3((abs(math.cos(u)) ** .6 * math.copysign(1, math.cos(u))) * .72, .05 + (abs(math.sin(u)) ** .6 * math.copysign(1, math.sin(u))) * .80, z0 + 1.41 - .13 * w) for w in np.linspace(0, 1, 4)] for u in np.linspace(0, 6.283, 110)]; v, f = tubes(ps, [.010] * 110, 5); s.add('cfr', v, f, gold, 'Body')
    return s

def chariot(name='Rath', c1='4a0a12', armour=True, two=True):
    """war chariot: spiked wheels, gold-edged shield front, standard; parts hang on one empty, wheels turn with roll(dist)"""
    from sets import obj, link; E = link(bpy.data.objects.new(name, None)); gold = mat('gold', 'f2b23c', .22, 1); wd = mat('rwood', '3a1a10', .5, bump=.4, bscale=30, var=.2); pn = mat('rpanel' + c1, c1, .4, bump=.2, bscale=60, coat=.2); st = mat('hplate', '7c869c', .28, .92, bump=.15, bscale=30); P = []
    def a(n, v, f, m, par=E, **k): o = obj(n, v, f, m, **k); o.parent = par; P.append(o); return o
    v, f = lathe(lambda u, t: (math.cos(u) * .60 * t, math.sin(u) * .72 * t, .66), 40, 3); a('floor', v, f, wd, solid=.05)
    nu, nv = 48, 14; V = []
    for j in range(nv):
        t = j / (nv - 1)
        for i in range(nu): u = -2.2 + 4.4 * i / (nu - 1); h = (.92 - .34 * (abs(u) / 2.2) ** 2 + .05 * math.cos(6 * u)) * t; k = 1 + .10 * math.sin(t * 2.4); V.append((math.sin(u) * .62 * k, -math.cos(u) * .74 * k, .66 + h))
    a('front', V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], pn, solid=.03); G = np.array(V).reshape(nv, nu, 3)
    for r_, m_ in (([*G[0], *G[1:, -1], *G[-1][::-1][1:], *G[::-1][1:, 0]], .026), (list(G[7] * [1.03, 1.03, 1]), .014)): v, f = tubes([r_], [m_], 8); a('trim', v, f, gold)
    v, f = lathe(lambda u, t: (math.cos(u) * .17 * (1 - t), -.80 - .06 * math.sin(t * 1.57), 1.16 + math.sin(u) * .17 * (1 - t)), 32, 8); a('rsun', v, f, gold); ps = [[(math.cos(q) * (.17 + .15 * w), -.80 + .05 * w * abs(math.cos(q)) * 2, 1.16 + math.sin(q) * (.17 + .15 * w)) for w in np.linspace(0, 1, 5)] for q in np.linspace(0, 6.283, 18, endpoint=False)]; v, f = tubes(ps, [np.linspace(.026, .002, 5)] * 18, 6, up=[0, 1, 0]); a('rrays', v, f, gold)
    v, f = tubes([[(0, -.6, .64), (0, -1.6, .72), (0, -2.6, 1.05), (0, -3.5, 1.16)], [(-.62, -3.35, 1.18), (-.3, -3.4, 1.26), (0, -3.4, 1.20), (.3, -3.4, 1.26), (.62, -3.35, 1.18)]], [.05, .045], 10); a('pole', v, f, wd); v, f = tubes([[(-.95, .08, .62), (.95, .08, .62)]], [.05], 10); a('axle', v, f, st)
    W = []
    for sg in (1, -1):
        w = link(bpy.data.objects.new('wh', None)); w.parent = E; w.location = (sg * .84, .08, .62); W.append(w); v, f = tubes([[(0, .60 * math.cos(u), .60 * math.sin(u)) for u in np.linspace(0, 6.2832, 56)]], [.045], 10); a('rim', v, f, wd, w); v, f = tubes([[(sg * .03, .60 * math.cos(u), .60 * math.sin(u)) for u in np.linspace(0, 6.2832, 56)]], [.026], 8); a('rimg', v, f, gold, w)
        v, f = tubes([[(0, r * math.cos(u), r * math.sin(u)) for r in (.08, .3, .58)] for u in np.linspace(0, 6.2832, 12, endpoint=False)], [.024] * 12, 8, up=[1, 0, 0]); a('spk', v, f, wd, w); v, f = balls([(0, 0, 0)], [.12], 14); a('hub', v, f, gold, w); v, f = tubes([[(sg * q, .0, 0) for q in np.linspace(.08, .62, 6)]], [np.array([.05, .045, .035, .025, .014, .001])], 8); a('blade', v, f, st, w); v, f = tubes([[(sg * (.16 + .02), 0, 0), (sg * .24, .30 * math.cos(u), .30 * math.sin(u))] for u in np.linspace(0, 6.283, 5, endpoint=False)], [np.array([.03, .002])] * 5, 6, up=[1, 0, 0]); a('blades', v, f, st, w)
    def move(loc, yaw, dist, frame=None):
        E.location = loc; E.rotation_euler = (0, 0, math.radians(yaw)); frame is not None and [E.keyframe_insert(q, frame=frame) for q in ('location', 'rotation_euler')]
        for w in W: w.rotation_euler = (dist / .64, 0, 0); frame is not None and w.keyframe_insert('rotation_euler', frame=frame)
    E['parts'] = len(P); return E, move
