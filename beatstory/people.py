"""Stylised people for the beat videos: MakeHuman body + sculpted-strand hair, wrapped turbans, robes, jewellery."""
import bpy, math, random
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import mh
P = mh.P
YOUNG = {'macrodetails/caucasian-male-young': .62, 'macrodetails/asian-male-young': .16, 'macrodetails/african-male-young': .22}
MATS = {}


# ---------- materials ----------
def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def mat(name, color, rough=.6, metal=0, sss=0, sheen=0, bump=0, bscale=300, emit=0, coat=0, motif=None, var=.0, spec=.5, mscale=.045):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    c = srgb(color)
    b.inputs['Base Color'].default_value = c
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1, .35, .2); b.inputs['Subsurface Scale'].default_value = .012
    if sheen: b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = .4
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .1
    if emit: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'rest'
    col = None
    if var:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 4
        L.new(at.outputs['Vector'], n.inputs['Vector'])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs[6].default_value = tuple(x * (1 - var) for x in c[:3]) + (1,); mx.inputs[7].default_value = tuple(min(1, x * (1 + var)) for x in c[:3]) + (1,)
        L.new(n.outputs[0], mx.inputs[0]); col = mx.outputs[2]
    if motif:      # little woven gold flowers
        pa = N.new('ShaderNodeAttribute'); pa.attribute_name = 'pat'; sx = N.new('ShaderNodeSeparateXYZ'); L.new(pa.outputs['Vector'], sx.inputs[0])
        def M(op, a, bb=None, cc=None):
            q = N.new('ShaderNodeMath'); q.operation = op
            for i, z in enumerate((a, bb, cc)):
                if z is None: continue
                if isinstance(z, (int, float)): q.inputs[i].default_value = z
                else: L.new(z, q.inputs[i])
            return q.outputs[0]
        u = M('DIVIDE', sx.outputs[0], mscale); v = M('DIVIDE', sx.outputs[1], mscale)
        u = M('ADD', u, M('MULTIPLY', M('FLOOR', v), .5))
        fu = M('SUBTRACT', M('FRACT', u), .5); fv = M('SUBTRACT', M('FRACT', v), .5)
        r = M('SQRT', M('ADD', M('MULTIPLY', fu, fu), M('MULTIPLY', fv, fv)))
        pet = M('ADD', .15, M('MULTIPLY', M('ABSOLUTE', M('COSINE', M('MULTIPLY', M('ARCTAN2', fu, fv), 2.5))), .09))
        k = M('MULTIPLY', M('LESS_THAN', r, pet), M('GREATER_THAN', sx.outputs[2], .97))
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(k, mx.inputs[0])
        if col: L.new(col, mx.inputs[6])
        else: mx.inputs[6].default_value = c
        mx.inputs[7].default_value = srgb(motif); col = mx.outputs[2]
        L.new(M('MULTIPLY', k, .85), b.inputs['Metallic'])
        L.new(M('SUBTRACT', rough, M('MULTIPLY', k, rough - .32)), b.inputs['Roughness'])
    if name.startswith('skin'):
        ca = N.new('ShaderNodeAttribute'); ca.attribute_name = 'tint'
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        if col: L.new(col, mx.inputs[6])
        else: mx.inputs[6].default_value = c
        L.new(ca.outputs['Color'], mx.inputs[7]); col = mx.outputs[2]
    if col: L.new(col, b.inputs['Base Color'])
    if bump:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 3
        L.new(at.outputs['Vector'], n.inputs['Vector'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .002
        L.new(n.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    MATS[name] = m
    return m


def eye_mat(c):
    if 'eye' in MATS: return MATS['eye']
    m = bpy.data.materials.new('eye'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'iris'
    r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    for i, (p, h) in enumerate([(0, '050302'), (.19, '050302'), (.22, '5a2f12'), (.40, '3a1c0a'), (.46, '120803'), (.52, 'e9e2d8')]):
        q = e[i] if i < 2 else e.new(p)
        q.position = p; q.color = srgb(h)
    L.new(at.outputs['Fac'], r.inputs[0]); L.new(r.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .08; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .02
    MATS['eye'] = m
    return m


# ---------- geometry helpers ----------
def tubes(paths, radii, sides=6, flat=1.0, up=None):
    V, F = [], []
    ca = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    for p, r in zip(paths, radii):
        p = np.asarray(p, float); k = len(p); r = np.broadcast_to(r, k)
        t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        u = np.array(up if up is not None else ([0, 0, 1.] if abs(t[0][2]) < .8 else [0, 1., 0]))
        s = np.cross(t, u); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9; n = np.cross(s, t)
        o = sum(len(x) for x in V)
        V.append((p[:, None] + r[:, None, None] * (np.cos(ca)[None, :, None] * s[:, None] + flat * np.sin(ca)[None, :, None] * n[:, None])).reshape(-1, 3))
        for i in range(k - 1):
            for a in range(sides):
                b = (a + 1) % sides
                F.append((o + i * sides + a, o + i * sides + b, o + (i + 1) * sides + b, o + (i + 1) * sides + a))
        F.append(tuple(o + a for a in range(sides))[::-1]); F.append(tuple(o + (k - 1) * sides + a for a in range(sides)))
    return np.concatenate(V), F


def balls(pts, rad, n=10):
    V, F = [], []
    for c, r in zip(pts, np.broadcast_to(rad, len(pts))):
        o = len(V) and sum(len(x) for x in V)
        th = np.linspace(0, np.pi, n // 2 + 1); ph = np.linspace(0, 2 * np.pi, n, endpoint=False)
        g = np.array([[np.sin(t) * np.cos(q), np.sin(t) * np.sin(q), np.cos(t)] for t in th for q in ph]) * r + np.asarray(c)
        V.append(g)
        for i in range(n // 2):
            for a in range(n):
                b = (a + 1) % n; F.append((o + i * n + a, o + (i + 1) * n + a, o + (i + 1) * n + b, o + i * n + b))
    return np.concatenate(V), F


def lathe(fn, nu, nv, cap=False):
    V = np.array([fn(2 * np.pi * i / nu, j / (nv - 1)) for j in range(nv) for i in range(nu)], float)
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu)]
    if cap: F.append(tuple((nv - 1) * nu + i for i in range(nu)))
    return V, F


def smooth(v, faces, it, lock=None, k=.5):
    E = np.array([(f[i], f[(i + 1) % len(f)]) for f in faces for i in range(len(f))]); E = np.concatenate([E, E[:, ::-1]])
    n = np.bincount(E[:, 0], minlength=len(v)).clip(1)[:, None]
    for _ in range(it):
        a = np.zeros_like(v); np.add.at(a, E[:, 0], v[E[:, 1]]); d = (a / n - v) * k
        if lock is not None: d[lock] = 0
        v = v + d
    return v


def normals(v, faces):
    n = np.zeros_like(v)
    for f in faces:
        c = np.cross(v[f[1]] - v[f[0]], v[f[-1]] - v[f[0]])
        for i in f: n[i] += c
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def sst(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


EXPR = {'brow_down': [('eyebrows-left-down', 1), ('eyebrows-right-down', 1)], 'brow_up': [('eyebrows-left-up', 1), ('eyebrows-right-up', 1)],
        'smile': [('mouth-corner-puller', 1)], 'smirk': [('mouth-corner-puller', .6), ('mouth-compression', .3)], 'open': [('mouth-open', 1)],
        'blink': [('eye-left-closure', 1), ('eye-right-closure', 1)], 'squint': [('eye-left-slit', 1), ('eye-right-slit', 1)], 'wide': [('eye-left-opened-up', 1), ('eye-right-opened-up', 1)]}


class Person:
    def __init__(self, name, shape=None, seed=1, skin='9a5f3c', head=1.14, lod=1):
        self.name, self.lod = name, lod; self.rng = np.random.default_rng(seed); random.seed(seed)
        s = {**YOUNG, 'macrodetails/universal-male-young-averagemuscle-averageweight': 1}
        s.update(shape or {}); self.s = S = mh.Shape(s, head)
        self.b = mh.base(); self.meshes = []
        self.exp = {k: sum(a * mh.expr(n) for n, a in x) for k, x in EXPR.items()}
        self.col = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(self.col)
        self._rig()
        # skin
        self.bf = [f for f, g in zip(self.b['f'], self.b['g']) if g == 'body']
        v = S.v[:13380]; self.bvh = BVHTree.FromPolygons(v.tolist(), self.bf); self.nb = normals(v, self.bf)
        self.kd = KDTree(13380); [self.kd.insert(p, i) for i, p in enumerate(v.tolist())]; self.kd.balance()
        self.skin = mat('skin_' + skin, skin, rough=.5, sss=.25, bump=.12, bscale=420, var=.10, spec=.4)
        self.hide = np.zeros(13380, bool)
        self.mz = S.joint('mouth')[2]
        self.ez = S.joint('l-eye')[2]; self.nk = S.joint('neck')

    # -- skeleton
    def _rig(self):
        a = bpy.data.armatures.new(self.name); o = self.arm = bpy.data.objects.new(self.name, a); self.col.objects.link(o)
        bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
        rig = self.b['rig']
        for k in rig:
            e = a.edit_bones.new(k); e.head = self.s.end(k, 'head'); e.tail = self.s.end(k, 'tail'); e.roll = rig[k]['roll']
        for k in rig:
            if rig[k]['parent']: a.edit_bones[k].parent = a.edit_bones[rig[k]['parent']]
        self.eyes = {}
        for sd in 'lr':
            x, z = self.b['groups'][f'helper-{sd}-eye'][0]; q = self.s.v[x:z + 1]; c = (q.max(0) + q.min(0)) / 2; r = (q.max(0) - q.min(0))[0] / 2
            c[1] = q[:, 1].min() + r; self.eyes[sd] = (c, r)
            e = a.edit_bones.new('eye_' + sd); e.head = c; e.tail = c + np.array([0, -.03, 0]); e.parent = a.edit_bones[P + 'Head']
        bpy.ops.object.mode_set(mode='OBJECT')
        self.rest = {b.name: b.matrix_local.to_quaternion() for b in a.bones}
        self.par = {b.name: b.parent.name if b.parent else None for b in a.bones}
        self.order = [b.name for b in a.bones if not b.parent]
        for n in self.order: self.order.extend(c.name for c in a.bones[n].children)
        self.bdir = {b.name: (b.tail_local - b.head_local).normalized() for b in a.bones}
        for pb in o.pose.bones: pb.rotation_mode = 'QUATERNION'

    def near(self, pts):
        return np.array([self.kd.find(p)[1] for p in np.asarray(pts).tolist()])

    def add(self, name, v, f, material, w='Head', sub=0, solid=0, expr=False, attrs=None, shade=True, src=None):
        """w: bone name, 'near' (copy the body's weights), or an (n, bones) matrix"""
        v = np.asarray(v, float); me = bpy.data.meshes.new(self.name + '_' + name)
        me.from_pydata(v.tolist(), [], [tuple(x) for x in f]); me.update()
        o = bpy.data.objects.new(me.name, me); self.col.objects.link(o); o.parent = self.arm; me.materials.append(material)
        if shade: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        at = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', v.ravel())
        for k, x in (attrs or {}).items():
            if x.ndim == 1: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', x)
            elif k == 'pat': me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', x.ravel())
            else: me.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[x, np.ones(len(x))].ravel())
        names = self.s.bones
        if isinstance(w, str) and w != 'near':
            n = w if w.startswith('eye') else P + w
            o.vertex_groups.new(name=n).add(range(len(v)), 1, 'REPLACE')
        else:
            W = self.s.W[self.near(v)] if isinstance(w, str) else w
            for j in np.where(W.max(0) > .004)[0]:
                g = o.vertex_groups.new(name=names[j])
                for i in np.where(W[:, j] > .004)[0]: g.add([int(i)], float(W[i, j]), 'REPLACE')
        if expr:
            o.shape_key_add(name='Basis'); idx = src if src is not None else self.near(v)
            for k, d in self.exp.items():
                dd = d[idx]
                if np.abs(dd).max() < 1e-5: continue
                sk = o.shape_key_add(name=k); sk.data.foreach_set('co', (v + dd).ravel())
        m = o.modifiers.new('a', 'ARMATURE'); m.object = self.arm; m.use_deform_preserve_volume = True
        if solid: q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness = solid; q.offset = 1
        if sub: q = o.modifiers.new('u', 'SUBSURF'); q.levels = q.render_levels = sub
        self.meshes.append(o)
        return o

    # -- body
    def build_skin(self):
        v = self.s.v[:13380]; keep = [f for f in self.bf if not any(self.hide[i] for i in f)]
        used = np.unique([i for f in keep for i in f]); mp = -np.ones(13380, int); mp[used] = np.arange(len(used))
        p = v[used]; t = np.ones((len(used), 3))
        front = p[:, 1] < self.eyes['l'][0][1] + .03
        lip = np.exp(-((p[:, 2] - self.lipz) / .0085) ** 2) * sst(.034, .020, np.abs(p[:, 0])) * front
        t *= 1 - lip[:, None] * np.array([.12, .42, .38])
        ck = sum(np.exp(-(((p[:, 0] - s * .045) / .02) ** 2 + ((p[:, 2] - self.ez + .035) / .018) ** 2)) for s in (1, -1)) * front
        t *= 1 - ck[:, None] * np.array([0, .16, .16])
        lid = sum(np.exp(-(((p[:, 0] - s * self.eyes['l'][0][0]) / .022) ** 2 + ((p[:, 2] - self.ez) / .011) ** 2)) for s in (1, -1)) * front
        t *= 1 - lid[:, None] * np.array([.55, .62, .62])
        hw = self.s.W[used][:, self.s.bones.index(P + 'Head')]; hz = p[:, 2]
        sc = sst(-.062 - .022 * sst(self.ez - .01, self.ez + .02, hz), -.048 - .022 * sst(self.ez - .01, self.ez + .02, hz), p[:, 1] - self.nk[1]) * sst(self.nk[2] + .03, self.nk[2] + .05, hz) * (hw > .5) * (np.abs(p[:, 0]) < .0835)
        t *= 1 - sc[:, None] * .93
        self.add('skin', p, [[mp[i] for i in f] for f in keep], self.skin, self.s.W[used], sub=1 if self.lod else 0, expr=True, attrs={'tint': t}, src=used)
        for sd in 'lr':
            c, r = self.eyes[sd]; q, f = balls([c], [r * .985], 32); d = (q - c) / r
            self.add('eye_' + sd, q, f, eye_mat(0), 'eye_' + sd, attrs={'iris': np.arccos(np.clip(-d[:, 1], -1, 1)) / 1.15})
        # teeth
        for g in ('helper-upper-teeth', 'helper-lower-teeth'):
            a, z = self.b['groups'][g][0]
            self.add(g, self.s.v[a:z + 1], [[i - a for i in f] for f, n in zip(self.b['f'], self.b['g']) if n == g], mat('teeth', 'e8dfcf', .3), 'Head', expr=True, src=np.arange(a, z + 1))
        if self.lod:   # upper lashes
            a, z = self.b['groups']['helper-l-eyelashes-1'][0]

    def front(self, x, z, off=0.0, bvh=None):
        h = (bvh or self.bvh).ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
        if h[0] is None: return None
        return np.array(h[0]) + np.array(h[1]) * off

    @property
    def lipz(self):
        if not hasattr(self, '_lz'):
            # the mouth slit: steepest crease on the midline between nose and chin
            zs = np.linspace(self.ez - .095, self.ez - .045, 80); y = np.array([self.front(0.004, z)[1] for z in zs])
            d = y - np.convolve(np.pad(y, 6, 'edge'), np.ones(13) / 13, 'valid'); self._lz = zs[10 + d[10:-10].argmax()]
        return self._lz

    # -- hair made of sculpted strands
    def strands(self, name, roots, dirs, lens, rad, color, droop=.6, lift=.0015, k=7, curl=0):
        ps, rs = [], []
        for i, r0 in enumerate(roots):
            p = np.array(r0, float); d = np.array(dirs[i], float); d /= np.linalg.norm(d); L = lens[i]; path = [p - d * .002]
            ph = self.rng.uniform(0, 6.28)
            for q in range(1, k):
                t = q / (k - 1); dd = d + np.array([0, 0, -droop * t]) + curl * np.array([math.sin(ph + t * 5), math.cos(ph + t * 5), 0]); dd /= np.linalg.norm(dd)
                p = p + dd * L / (k - 1)
                h = self.bvh.find_nearest(p.tolist(), .02)
                if h[0] is not None:
                    n = np.array(h[1]); dist = (p - np.array(h[0])) @ n
                    if dist < lift: p = p + n * (lift - dist)
                path.append(p.copy())
            ps.append(path); t = np.linspace(0, 1, k); rs.append(rad[i] * (np.sin(np.pi * np.clip(t * .8 + .2, 0, 1)) ** .7 + .06))
        v, f = tubes(ps, rs, 5); m = mat('hair_' + color, color, rough=.38, spec=.6, sheen=.2)
        idx = np.repeat(self.near([p[0] for p in ps]), k * 5)
        return self.add(name, v, f, m, 'Head', expr=True, src=idx)

    def brows(self, color='140c08', thick=1.0, arch=.004):
        R, D, Ln, Rd = [], [], [], []
        ex = self.eyes['l'][0][0]
        for s in (1, -1):
            for t in np.linspace(0, 1, 34 if self.lod else 14):
                for row in (-1, 0, 1):
                    x = ex - .021 + t * .047; z = self.ez + .0225 + arch * math.sin(t * 2.4) - .007 * max(0, t - .6) + row * .0021 * (1 - .7 * t)
                    p = self.front(s * x, z, .0003)
                    if p is None: continue
                    R.append(p); D.append([s * 1, .15 + t * .5, .45 * (1 - t) - .25 * t - row * .2]); Ln.append(.012); Rd.append(.00125 * thick)
        self.strands('brows', R, D, Ln, Rd, color, droop=0, lift=.0006, k=5)

    def beard(self, color='140c08', full=.0, chin=.05, n=1100, side=.02, rad=.0019):
        """full 0 = trimmed to a pointed chin beard with side whiskers, 1 = big full beard"""
        v = self.s.v[:13380]; lz = self.lipz; tri = []
        for f in self.bf:
            c = v[f].mean(0)
            if c[2] < self.ez + .02 and c[2] > self.nk[2] - .005 and c[1] < self.nk[1] + .03: tri.append(f)
        A = np.array([np.linalg.norm(np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])) for f in tri]); A /= A.sum()
        R, D, Ln, Rd = [], [], [], []
        chinp = min((v[i] for f in tri for i in f if abs(v[i][0]) < .004 and v[i][2] < lz - .025), key=lambda p: p[1])
        earx = max(abs(v[i][0]) for f in tri for i in f if abs(v[i][2] - self.ez + .02) < .01) * .8
        tries = 0
        while len(R) < (n if self.lod else n // 4) and tries < 60000:
            tries += 1
            f = tri[self.rng.choice(len(tri), p=A)]; w = self.rng.dirichlet([1] * len(f)); p = w @ v[f]; q = self.nb[f].mean(0)
            ax = abs(p[0]); up = lz - .016 + max(0, ax - .024) * (1.05 + .55 * full)     # upper edge rises to the ear
            if p[2] > up + self.rng.normal(0, .0015): continue
            back = (p[1] - chinp[1])
            if back > .105: continue
            low = chinp[2] - .012 + back * .42 - .02 * full
            if p[2] < low: continue
            if q[2] < -.75 and back > .035: continue
            if not full and back < .07 and p[2] < chinp[2] - .02: continue
            near = math.exp(-((ax / .024) ** 2)) * math.exp(-(back / .03) ** 2)
            R.append(p); L = side + (chin - side) * near
            D.append([-p[0] * (6 if not full else 2.5) + q[0] * .35, q[1] * (.55 + .3 * full) - .25 * near, -1.0]); Ln.append(L * self.rng.uniform(.8, 1.15)); Rd.append(rad * self.rng.uniform(.75, 1.25))
        self.strands('beard', R, D, Ln, Rd, color, droop=.25)

    def moustache(self, color='140c08', width=.047, curl=.016, thick=.0022, n=22):
        z0 = self.lipz + .0125; ps, rs = [], []
        for s in (1, -1):
            for i in range(n):
                a = i / (n - 1); st = .0015 + .020 * a; ro = (self.rng.random() - .5) * .004; path = []
                for q in range(12):
                    t = q / 11; x = st + (width - st) * t * (1 - .12 * abs(a - .5))
                    z = z0 + .0035 * (1 - a) - .012 * math.sin(min(1, x / .036) * math.pi * .5) ** 2 + curl * max(0, (x - .030) / (width - .030)) ** 2 + ro * (1 - t)
                    p = self.front(s * min(x, .05), z, .0024 + .0022 * math.sin(math.pi * min(1, t + .15)))
                    if p is None: break
                    path.append(p)
                if len(path) > 5: ps.append(path); rs.append(thick * np.sin(np.pi * np.linspace(.22, .985, len(path))) ** .8)
        v, f = tubes(ps, rs, 5); src = np.concatenate([np.repeat(self.near(p), 5) for p in ps])
        self.add('moustache', v, f, mat('hair_' + color, color, rough=.38, spec=.6, sheen=.2), 'Head', expr=True, src=src)

    def sidelocks(self, color='140c08', n=150, length=.07, thick=.0032):
        v = self.s.v[:13380]; R, D, Ln, Rd = [], [], [], []
        top = self.ez + .035; idx = [i for i in range(13380) if self.nk[2] + .035 < v[i][2] < top and self.s.W[i, self.s.bones.index(P + 'Head')] > .6 and v[i][1] > self.nk[1] - .055 and abs(self.nb[i][2]) < .8]
        for i in self.rng.choice(idx, n):
            p = v[i]
            if p[1] < self.nk[1] - .02 and p[2] < self.ez - .02: continue
            R.append(p + self.nb[i] * .001); D.append([self.nb[i][0] * .5, self.nb[i][1] * .5 + .1, -1]); Ln.append(length * self.rng.uniform(.6, 1.1)); Rd.append(thick * self.rng.uniform(.7, 1.2))
        self.strands('locks', R, D, Ln, Rd, color, droop=.4, curl=.25, lift=.004)

    # -- headwear
    def head_ring(self, z):
        v = self.s.v[:13380]; m = (np.abs(v[:, 2] - z) < .008) & (self.s.W[:13380, self.s.bones.index(P + 'Head')] > .5)
        q = v[m]; q = q[np.abs(q[:, 0]) < .098]
        return (q[:, 0].max() - q[:, 0].min()) / 2, (q[:, 1].max() - q[:, 1].min()) / 2, (q[:, 1].max() + q[:, 1].min()) / 2

    def turban_royal(self, cloth, band):
        """Maratha style: a tilted twisted band with a peaked cap leaning back, gold edge, pearls and a plume."""
        z0 = self.ez + .058; rx, ry, cy = self.head_ring(z0); rx += .010; ry += .010
        tilt = lambda y: -(y - cy) * .22                          # higher at the front
        def cap(u, t):
            k = (1 - t ** 1.9) ** .62 if t < 1 else 0; x = math.cos(u) * rx * 1.05 * (k * .97 + .03); y = math.sin(u) * ry * 1.02 * (k * .97 + .03)
            fold = 1 + .05 * (abs(math.sin(5 * u + 5 * t)) ** .6 - .6) * (1 - t * .8) + .012 * math.sin(17 * u - 9 * t)
            return (x * fold, cy + y * fold + .055 * t ** 1.6, z0 + .012 + tilt(cy + y) * (1 - t) + .128 * t)
        v, f = lathe(cap, 96, 40, True); self.add('cap', v, f, cloth, sub=1)
        # twisted rolls
        for row, (dz, out, r) in enumerate([(.000, .006, .0165), (.021, .011, .0165), (.041, .006, .0145)]):
            def roll(u, t, dz=dz, out=out, r=r, row=row):
                a = t * 2 * math.pi; rr = r * (1 + .16 * math.sin(3 * a + 15 * u + row * 2) ** 2 + .05 * math.sin(a * 2 - 22 * u)); R = out + math.cos(a) * rr
                x = math.cos(u) * (rx + R); y = math.sin(u) * (ry + R)
                return (x, cy + y, z0 + dz + tilt(cy + y) + math.sin(a) * rr * .92 + .004 * math.sin(2 * u + row))
            v, f = lathe(roll, 220, 18); self.add(f'roll{row}', v, f, cloth if row != 1 else band)
        gold = mat('gold', 'f2b23c', .22, 1); pearl = mat('pearl', 'f6efe2', .18, .0, coat=1, sss=.1); ruby = mat('ruby', 'c4061d', .05, .0, coat=1, emit=.35)
        def rim(u, z, o): y = math.sin(u) * (ry + o); return np.array([math.cos(u) * (rx + o), cy + y, z0 + z + tilt(cy + y)])
        us = np.linspace(0, 2 * np.pi, 97)
        for z, o, r in ((.0105, .0235, .0022), (.0315, .0225, .0022)): v, f = tubes([[rim(u, z, o) for u in us]], [r], 8); self.add('rim', v, f, gold)
        # swags of pearls on both sides
        pts = []
        for s in (1, -1):
            for q, dr in ((0, .020), (1, .032)):
                for t in np.linspace(0, 1, 26):
                    u = -math.pi / 2 + s * (.16 + t * 1.25); pts.append(rim(u, .046 - dr * math.sin(math.pi * t) , .0255))
        v, f = balls(pts, .0031, 10); self.add('pearls', v, f, pearl)
        # jewel + plume at the front
        c = rim(-math.pi / 2, .030, .030); v, f = lathe(lambda u, t: (c[0] + math.cos(u) * .015 * math.sin(math.pi * t), c[1] - .004 + .007 * -math.cos(math.pi * t) * -1, c[2] + math.sin(u) * .021 * math.sin(math.pi * t)), 24, 12)
        self.add('jewelbase', v, f, gold)
        v, f = balls([c + [0, -.010, .001]], [.0075], 16); self.add('jewel', v, f, ruby)
        v, f = balls([c + [math.cos(a) * .0125, -.0085, .001 + math.sin(a) * .0175] for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)], .0025, 8); self.add('jewelp', v, f, pearl)
        ps, rs = [], []
        for i in range(90 if self.lod else 30):
            a = i / 89; sp = (self.rng.random() - .5); h = .13 * (1 - .5 * abs(sp)); b0 = c + [0, -.004, .018]
            ps.append([b0 + np.array([sp * .035 * t ** 1.2 + .010 * t * t, -.006 * math.sin(3 * t) + .070 * t ** 2.4, h * (t - .22 * t ** 3)]) for t in np.linspace(0, 1, 9)]); rs.append(.0016 * np.sin(np.pi * np.linspace(.25, .97, 9)))
        v, f = tubes(ps, rs, 4); self.add('plume', v, f, mat('plume', 'fff6e4', .6, sheen=.6))
        # tassel strings by the right ear
        pts = []
        for q in range(5):
            b0 = rim(math.pi + .12, -.006, .012)
            for t in np.linspace(0, 1, 17): pts.append(b0 + [-.004 - .004 * math.sin(t * 3), (q - 2) * .0045 * (1 + t), -.075 * t])
        v, f = balls(pts, .0029, 8); self.add('tassel', v, f, pearl)
        v, f = balls([pts[16 + 17 * q] + np.array([0, 0, -.007]) for q in range(5)], .0052, 8); self.add('tasselend', v, f, gold)
        self.hide_hair = True

    def turban_round(self, cloth, band, h=1.0):
        z0 = self.ez + .050; rx, ry, cy = self.head_ring(z0); rx += .008; ry += .008
        for row, (dz, out, r) in enumerate([(.004, .010, .021), (.030, .015, .022), (.056 * h, .004, .021)]):
            def roll(u, t, dz=dz, out=out, r=r, row=row):
                a = t * 2 * math.pi; rr = r * (1 + .14 * math.sin(2 * a + 11 * u + row * 2) ** 2); R = out + math.cos(a) * rr; s = 1 - .10 * row
                x = math.cos(u) * (rx * s + R); y = math.sin(u) * (ry * s + R)
                return (x, cy + y, z0 + dz + math.sin(a) * rr - .1 * (y) + x * .06 * (-1) ** row)
            v, f = lathe(roll, 260, 28); self.add(f'roll{row}', v, f, band if row == 1 else cloth)
        v, f = lathe(lambda u, t: (math.cos(u) * rx * .95 * math.cos(t * 1.53), cy + math.sin(u) * ry * .95 * math.cos(t * 1.53), z0 + .045 + .062 * h * math.sin(t * 1.53)), 48, 12, True); self.add('dome', v, f, cloth)

    # -- clothes
    def robe(self, cloth, trim, sash, hem=.30, flare=.33, trousers=None, sleeve=1.0, pleats=28, puff=.012):
        a, z = self.b['groups']['helper-tights'][0]; v = self.s.v[a:z + 1]; W = self.s.W[a:z + 1]
        F = [[i - a for i in f] for f, g in zip(self.b['f'], self.b['g']) if g == 'helper-tights']
        wz = self.s.joint('spine-4')[2] + .02; self.wz = wz
        B = self.s.bones; armw = W[:, [i for i, k in enumerate(B) if 'Arm' in k or 'Hand' in k]].sum(1)
        n = normals(v, F); vs = smooth(v, F, 5) + n * (puff + .010 * sst(.3, .9, armw)[:, None])
        handw = W[:, [i for i, k in enumerate(B) if 'Hand' in k]].sum(1)
        hp = np.minimum(np.linalg.norm(v - self.s.joint('l-hand'), axis=1), np.linalg.norm(v - self.s.joint('r-hand'), axis=1))
        neckz = self.nk[2] - .028
        top = [f for f in F if (v[f][:, 2].mean() > wz - .09) and hp[f].min() > .022 and handw[f].max() < .85 and self.nd(v[f].mean(0)) > .078]
        E = {}
        for f in top:
            for i in range(len(f)): k = tuple(sorted((f[i], f[(i + 1) % len(f)]))); E[k] = E.get(k, 0) + 1
        nb = {}
        for (i, j), c in E.items():
            if c == 1 and self.nd(vs[i]) < .13 and vs[i][2] > neckz - .12: nb.setdefault(i, []).append(j); nb.setdefault(j, []).append(i)
        if nb:
            st = next(iter(nb)); loop = [st]; prev = None
            while True:
                c = [q for q in nb[loop[-1]] if q != prev and (q not in loop or (q == st and len(loop) > 2))]
                if not c or c[0] == st: break
                prev = loop[-1]; loop.append(c[0])
            q = vs[loop]
            for _ in range(12): q = .5 * q + .25 * (np.roll(q, 1, 0) + np.roll(q, -1, 0))
            vs[loop] = q; self.loop = np.vstack([q, q[:2]])
        self.cloth_mesh('tunic', vs, top, W, cloth, .004)
        if nb:
            cc = self.loop.mean(0); path = [cc + (x - cc) * 1.0 + np.array([0, 0, .004]) for x in self.loop]; V, G = tubes([path], [.0075], 10); self.add('collar', V, G, trim, self.near_cloth(V, vs, W))
        low = [f for f in F if .045 < v[f][:, 2].mean() < wz + .02 and v[f][:, 1].min() > -.075]
        self.cloth_mesh('trousers', smooth(v, F, 2) + n * .006, low, W, trousers or cloth, .003)
        self.tbvh = BVHTree.FromPolygons(vs.tolist(), top)
        # hide the body under cloth
        b = self.s.v[:13380]; Wb = self.s.W[:13380]; hw = Wb[:, [i for i, k in enumerate(B) if 'Hand' in k]].sum(1)
        hb = np.minimum(np.linalg.norm(b - self.s.joint('l-hand'), axis=1), np.linalg.norm(b - self.s.joint('r-hand'), axis=1))
        hd = Wb[:, B.index(P + 'Head')] + Wb[:, B.index(P + 'Neck')]
        self.hide = (hw < .5) & (hb > .05) & ((hd < .02) & (b[:, 2] < neckz - .06)) | (b[:, 2] < .9)
        # skirt
        m = (np.abs(v[:, 2] - wz) < .03) & (np.abs(v[:, 0]) < .2) & (armw < .3); q = vs[m]
        rx = (q[:, 0].max() - q[:, 0].min()) / 2 + .006; ry = (q[:, 1].max() - q[:, 1].min()) / 2 + .006; cy = (q[:, 1].max() + q[:, 1].min()) / 2; self.w = (rx, ry, cy)
        H = wz + .01 - hem
        def sk(u, t):
            fl = sst(0, 1, t ** .7); r = 1 + .055 * t ** .8 * math.sin(pleats * u) + .02 * t * math.sin(5 * u + 1)
            x = rx + (flare - rx) * fl + .035 * math.sin(math.pi * min(1, t * 3)); y = ry + (flare * .9 - ry) * fl + .035 * math.sin(math.pi * min(1, t * 3))
            return (math.cos(u) * x * r, cy + math.sin(u) * y * r, wz + .01 - H * t)
        sv, sf = lathe(sk, pleats * 8, 26); sw = self._skirtw(sv); uu = np.tile(np.arange(pleats * 8), 26) / (pleats * 8); pt = np.c_[uu * 22 * .045, sv[:, 2], np.ones(len(sv))]; pt[(uu > .9999 - 1 / (pleats * 8)), 2] = 0; self.add('skirt', sv, sf, cloth, sw, solid=.004, attrs={'pat': pt})
        e = [[np.array(sk(u, t)) * [1.012, 1.012, 1] for u in np.linspace(0, 2 * np.pi, pleats * 8 + 1)] for t in (.93, .985)]
        V, G = tubes(e, [.0045, .010], 6, up=[0, 0, 1]); self.add('hemtrim', V, G, trim, self._skirtw(V))
        # sash
        def sh(u, t):
            a = t * math.pi; r = .012 + .013 * math.sin(a) + .0035 * math.sin(t * 26 + 2 * math.sin(u * 2)); return (math.cos(u) * (rx + r), cy + math.sin(u) * (ry + r), wz - .032 + t * .085 + .008 * math.sin(u + .6))
        sv, sf = lathe(sh, 120, 30); self.add('sash', sv, sf, sash, 'near' if 0 else self._waistw(sv))
        for i, (x, L) in enumerate(((.045, .34), (.075, .27))):
            g = []; 
            for t in np.linspace(0, 1, 16):
                for q in np.linspace(-1, 1, 9):
                    g.append((x + .016 * t + q * (.020 + .020 * t), cy - ry - .034 - .10 * t ** .8 - .006 * math.cos(q * 6 + i), wz - .005 - L * t))
            f = [(r * 9 + c, r * 9 + c + 1, r * 9 + c + 10, r * 9 + c + 9) for r in range(15) for c in range(8)]
            g = np.array(g); self.add(f'tail{i}', g, f, sash, self._skirtw(g), solid=.004)
            e = g[-27:-18]; V, G = tubes([e + [0, -.004, 0]], [.006], 6); self.add(f'tailtrim{i}', V, G, trim, self._skirtw(V))
        V, G = balls([(.055, cy - ry - .030, wz + .005)], [.026], 14); V = (V - [0, cy - ry - .03, 0]) * [1, .6, 1] + [0, cy - ry - .03, 0]; self.add('knot', V, G, sash, self._waistw(V))
        # neckline + overlapping front edge + cuffs in gold
        def strip(pts, r, nm, flat=.5):
            path = [self.front(x, zz, .003, self.tbvh) for x, zz in pts]; path = [p for p in path if p is not None]
            if len(path) > 3: V, G = tubes([path], [r], 8, flat=flat); self.add(nm, V, G, trim, self.near_cloth(V, vs, W))
        zt = neckz - .012
        strip([(-.072 + .155 * t, zt - .012 - (zt - wz - .04) * t ** 1.25) for t in np.linspace(0, 1, 30)], .0065, 'edge1')
        strip([(.072 - .075 * t, zt - .012 - .135 * t ** 1.2) for t in np.linspace(0, 1, 16)], .0065, 'edge2')
        for sd, S in (('l', 'Left'), ('r', 'Right')):
            h = self.s.joint(sd + '-hand'); el = self.s.joint(sd + '-elbow'); d = (el - h) / np.linalg.norm(el - h)
            for off, r, mt in ((.030, .0065, trim), (.050, .004, trim)):
                c = h + d * off; mm = np.abs((vs - c) @ d) < .02; mm &= np.linalg.norm(vs - c, axis=1) < .09; rr = np.linalg.norm((vs[mm] - c) - ((vs[mm] - c) @ d)[:, None] * d, axis=1).max() + .003 if mm.any() else .045
                a1 = np.cross(d, [0, 0, 1]); a1 /= np.linalg.norm(a1); a2 = np.cross(d, a1); V, G = tubes([[c + rr * (math.cos(u) * a1 + math.sin(u) * a2) for u in np.linspace(0, 2 * np.pi, 33)]], [r], 8); self.add('cuff', V, G, mt, S + 'ForeArm')
        self.vs, self.vW = vs, W

    def nd(self, q):
        "distance from the neck axis (which leans forward going up)"
        a = self.nk + np.array([0, .012, -.05]); d = np.array([0, -.35, 1.0]); d /= np.linalg.norm(d); r = q - a; return np.linalg.norm(r - (r @ d) * d) + max(0, -(r @ d)) * .9

    def near_cloth(self, p, vs, W):
        k = KDTree(len(vs)); [k.insert(q, i) for i, q in enumerate(vs.tolist())]; k.balance(); return W[[k.find(q)[1] for q in p.tolist()]]

    def cloth_mesh(self, name, v, F, W, m, solid):
        u = np.unique([i for f in F for i in f]); mp = {k: i for i, k in enumerate(u)}
        self.add(name, v[u], [[mp[i] for i in f] for f in F], m, W[u], sub=2 if self.lod else 1, solid=solid, attrs={'pat': self.pat(v, W)[u]})

    def pat(self, v, W):
        B = self.s.bones; o = np.c_[np.arctan2(v[:, 0], -v[:, 1] + .0) * .15, v[:, 2], np.ones(len(v))]; wa = {}
        for sd, S in (('l', 'Left'), ('r', 'Right')):
            w = W[:, [i for i, k in enumerate(B) if S + 'Arm' in k or S + 'Fore' in k or S + 'Hand' in k]].sum(1); a, e, h = (self.s.joint(sd + q) for q in ('-shoulder', '-elbow', '-hand'))
            for m, c, d in ((w > .5, a, e - a), ((w > .5) & ((v - e) @ (h - e) > 0), e, h - e)):
                L = np.linalg.norm(d); d = d / L; x1 = np.cross(d, [0, 1, 0]); x1 /= np.linalg.norm(x1); x2 = np.cross(d, x1); q = v[m] - c
                o[m] = np.c_[np.arctan2(q @ x1, q @ x2) * .05, q @ d + (0 if c is a else np.linalg.norm(e - a)), np.ones(m.sum())]
            o[(w > .2) & (w < .8), 2] = 0
            dd = np.linalg.norm(v - e, axis=1); o[(dd < .06), 2] = 0
        return o

    def _skirtw(self, v):
        B = self.s.bones; W = np.zeros((len(v), len(B))); h = self.s.joint('pelvis')[2]
        k = .8 * sst(h + .02, h - .32, v[:, 2]); s = sst(-.11, .11, v[:, 0]); W[:, B.index(P + 'LeftUpLeg')] = k * s; W[:, B.index(P + 'RightUpLeg')] = k * (1 - s); W[:, B.index(P + 'Hips')] = 1 - k
        return W

    def _waistw(self, v):
        B = self.s.bones; W = np.zeros((len(v), len(B))); W[:, B.index(P + 'Hips')] = .6; W[:, B.index(P + 'Spine')] = .4; return W

    def necklaces(self, rows=((.075, .10, .0042), (.085, .16, .005), (.092, .235, .0055)), pendant=True):
        zt = self.nk[2] - .045; pearl = mat('pearl', 'f6efe2', .18, .0, coat=1, sss=.1); gold = mat('gold', 'f2b23c', .22, 1); pts, rr = [], []
        for w, d, r in rows:
            N = int((2 * w + 2 * d) / (r * 1.9)); last = None
            for t in np.linspace(-1, 1, 400):
                x = w * math.sin(t * math.pi / 2) if 0 else w * (1 - abs(t) ** 2.2 * 0) * t; z = zt - d * (1 - abs(t) ** 2.3)
                p = self.front(x, z, r * .9, self.tbvh); 
                if p is None: p = self.front(x, z, r * .9)
                if p is None: continue
                if last is None or np.linalg.norm(p - last) >= r * 1.95: pts.append(p); rr.append(r); last = p
        v, f = balls(pts, np.array(rr), 10); self.add('necklace', v, f, pearl, self.near_cloth(v, self.vs, self.vW))
        if pendant:
            c = self.front(0, zt - rows[-1][1] - .018, .006, self.tbvh); v, f = balls([c], [.019], 20); v = (v - c) * [1, .4, 1.25] + c; w = self.near_cloth(v, self.vs, self.vW); self.add('pendant', v, f, gold, w)
            v, f = balls([c + [0, -.007, 0]], [.0085], 14); self.add('pendruby', v, f, mat('ruby', 'c4061d', .05, .0, coat=1, emit=.35), self.near_cloth(v, self.vs, self.vW))

    def earrings(self):
        b = self.s.v[:13380]; pearl = mat('pearl', 'f6efe2', .18); gold = mat('gold', 'f2b23c', .22, 1)
        m = (b[:, 2] > self.ez - .055) & (b[:, 2] < self.ez + .02) & (b[:, 1] > self.nk[1] - .09)
        for s in (1, -1):
            q = b[m & (b[:, 0] * s > .055)]; q = q[(q[:, 0] * s) > (q[:, 0] * s).max() - .02]; c = q[q[:, 2].argmin()] + [s * .002, 0, -.010]
            v, f = tubes([[c + [0, .013 * math.cos(u), .013 * math.sin(u)] for u in np.linspace(0, 2 * np.pi, 25)]], [.0018], 8); self.add('ear', v, f, gold)
            v, f = balls([c + [0, 0, -.017], c + [0, -.010, -.012], c + [0, .010, -.012]], [.0052, .0038, .0038], 10); self.add('earp', v, f, pearl)

    def tilak(self, color='e8480c'):
        z = self.ez + .043; m = mat('tilak', color, .6, emit=.25); ps = []
        ps.append([self.front(x, z - .006 + 20 * x * x, .0006) for x in np.linspace(-.021, .021, 15)])
        v, f = tubes(ps, [.0031 * np.sin(np.pi * np.linspace(.12, .88, 15))], 6, flat=.5); self.add('tilak', v, f, m, expr=True)
        v, f = balls([self.front(0, z + .0025, .0002)], [.0046], 12); self.add('tilakdot', v, f, mat('tilakdot', 'c20a12', .5, emit=.2), expr=True)

    def shoes(self, color='7a2412'):
        gold = mat('gold', 'f2b23c', .22, 1); b = self.s.v[:13380]; m = mat('shoe' + color, color, .5, bump=.2)
        for sd, S, s in (('l', 'Left', 1), ('r', 'Right', -1)):
            q = b[(b[:, 0] * s > 0) & (b[:, 2] < .075)]; an = self.s.joint(sd + '-ankle'); toe = q[q[:, 1].argmin()]; heel = q[q[:, 1].argmax()]; ax = toe - heel; ax[2] = 0; L = np.linalg.norm(ax); ax /= L; sx = np.array([-ax[1], ax[0], 0])
            def sho(u, t):
                r = math.sin(math.pi * min(1, (t * .93 + .035))) ** .45; w = .047 * r * (1 - .25 * max(0, .5 - t)) ; h = (.092 - .045 * sst(.3, .75, t)) * r
                p = heel - ax * .012 + ax * (L + .035) * t; up = .045 * max(0, (t - .82) / .18) ** 2
                cu, su = math.cos(u), math.sin(u); return tuple(np.array([p[0], p[1], 0]) + sx * w * cu + np.array([0, 0, max(0, .5 * h * (1 + su)) + up]))
            v, f = lathe(sho, 28, 26, True); self.add('shoe' + sd, v, f, m, S + 'Foot', sub=1)

    def cape(self, m, trim=None, length=1.15, width=.21, nx=36, ny=46, spread=1.1):
        """long cloak from the shoulders; shape keys w0..w3 make a travelling ripple, 'blow' lifts it in the wind"""
        z0 = self.s.joint('l-shoulder')[2] + .055; y0 = .115; V, idx = [], []
        for j in range(ny):
            t = j / (ny - 1)
            for i in range(nx):
                u = i / (nx - 1) * 2 - 1; w = width + (spread * .32) * t; a = u * (1.25 - .55 * t)
                V.append((math.sin(a) * w * 1.05, y0 + .27 * t ** .8 - (1 - math.cos(a)) * -.0 - (abs(u) ** 2.5) * .10 * (1 - t) + .014 * t * math.cos(u * 20), z0 - (abs(u) ** 2.2) * .045 * (1 - t) - length * t)); idx.append((u, t))
        V = np.array(V); idx = np.array(idx); F = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
        W = np.zeros((len(V), len(self.s.bones))); B = self.s.bones; W[:, B.index(P + 'Spine2')] = 1
        o = self.add('cape', V, F, m, W, solid=.004, sub=1); o.shape_key_add(name='Basis'); u, t = idx.T
        def key(nm, d): sk = o.shape_key_add(name=nm); sk.slider_min = -3; sk.slider_max = 3; sk.data.foreach_set('co', (V + d).ravel())
        ph = 7.5 * t + 1.6 * u; ph2 = 13 * t - 3 * u; A = t ** 1.1
        for nm, g, am in (('w0', np.cos(ph), .085), ('w1', np.sin(ph), .085), ('w2', np.cos(ph2), .035), ('w3', np.sin(ph2), .035)): key(nm, np.c_[A * am * .5 * g, A * am * g, A * am * .3 * g])
        L = length * t; an = 1.12 * sst(0, .55, t); cl = np.cumsum(np.cos(1.12 * sst(0, .55, np.linspace(0, 1, ny)))) * length / ny; sl = np.cumsum(np.sin(1.12 * sst(0, .55, np.linspace(0, 1, ny)))) * length / ny
        jj = np.round(t * (ny - 1)).astype(int); key('blow', np.c_[0 * t, sl[jj], L - cl[jj]]); key('side', np.c_[sl[jj] * .9, 0 * t, (L - cl[jj]) * .6]); key('wide', np.c_[V[:, 0] * 1.5 * t ** .8, 0 * t, (.30 * np.abs(u) ** 1.5) * t]); self.capeo = o
        return o

    # ---------- posing ----------
    def windy(self):
        "shape keys that let the lower robe and sash fly"
        h0 = .30
        for m in self.meshes:
            nm = m.name.split('_', 1)[1]
            if not nm.startswith(('skirt', 'hemtrim', 'tail0', 'tail1', 'tailtrim')) or m.data.shape_keys: continue
            n = len(m.data.vertices); v = np.empty(n * 3); m.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); t = np.clip((self.wz - v[:, 2]) / (self.wz - h0), 0, 1.1); u = np.arctan2(v[:, 0], -v[:, 1]); r = v[:, :2] - [0, self.w[2]]; rn = r / (np.linalg.norm(r, axis=1, keepdims=True) + 1e-6)
            m.shape_key_add(name='Basis')
            def key(k, d): q = m.shape_key_add(name=k); q.slider_min = -2; q.slider_max = 2; q.data.foreach_set('co', (v + d).ravel())
            A = .055 * t ** 1.3; bk = sst(-.25, .2, v[:, 1])
            for k, g in (('r0', np.cos), ('r1', np.sin)): w = A * g(6.5 * t + 3 * u); key(k, np.c_[rn * w[:, None], .5 * w])
            key('back', np.c_[0 * t, (.10 + .55 * bk) * t ** 1.6, (.04 + .34 * bk) * t ** 2.2]); key('sway', np.c_[.42 * t ** 1.5 * (.6 + .4 * sst(-.3, .3, v[:, 0])), 0 * t, .22 * t ** 2.2 * sst(-.3, .3, v[:, 0])]); key('flare', np.c_[rn * (.24 * t ** 1.5)[:, None], .17 * t ** 2.2])

    def reach(self, spec):
        spec = dict(spec)
        for S in ('Left', 'Right'):
            t = spec.pop(S + 'Reach', None)
            if t is None: continue
            s = S[0].lower(); A, E, H = (Vector(self.s.joint(s + k)) for k in ('-shoulder', '-elbow', '-hand')); l1, l2 = (E - A).length, (H - E).length; d = Vector(t[:3]) - A; L = min(d.length, (l1 + l2) * .995); d.normalize()
            ca = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); h = Vector(t[3:6]); h = (h - d * h.dot(d)).normalized(); u = d * ca + h * math.sqrt(max(0, 1 - ca * ca)); spec[S + 'Arm'] = tuple(u); spec[S + 'ForeArm'] = tuple((d * L - u * l1).normalized())
        return spec

    def pose(self, spec):
        """spec: {'LeftArm': (x,y,z) direction, ..., 'Spine': ('e', pitch, yaw, roll) degrees added on top of the parent, 'fist': (l, r), 'root': (x,y,z), 'lift'...}
        Directions live in the character's own space (faces -Y)."""
        D, out = {}, {}
        for n in self.order:
            p = self.par[n]; k = n[len(P):] if n.startswith(P) else n
            pd = D[p] if p else Quaternion()
            x = spec.get(k)
            if x is None: d = pd
            elif x[0] == 'e':
                rx, ry, rz = (math.radians(a) for a in x[1:]); d = pd @ (Quaternion((0, 0, 1), ry) @ Quaternion((1, 0, 0), rx) @ Quaternion((0, 1, 0), rz))
            elif x[0] == 'm':      # full hand frame: where the hand points, where the held thing points
                S = 'Left' if k.startswith('Left') else 'Right'; ax, _, _ = self.finger_axis(S); bl = self.blade(S); h0 = self.bdir[n]
                def fr(b, h): z = Vector(b).normalized(); y = (Vector(h) - z * Vector(h).dot(z)).normalized(); return Matrix((y.cross(z), y, z)).transposed()
                d = (fr(x[4:7], x[1:4]) @ fr(bl, h0).transposed()).to_quaternion()
            else:
                tgt = Vector(x[:3]).normalized(); d = (pd @ self.bdir[n]).rotation_difference(tgt) @ pd
                if len(x) > 3: d = Quaternion(tgt, math.radians(x[3])) @ d
            if 'Hand' in k and k not in ('LeftHand', 'RightHand') and x is None:
                S = 'Left' if k.startswith('Left') else 'Right'; c = spec.get('fist', (.25, .25))[S == 'Right']
                a1, a2, ax = self.finger_axis(S)
                if 'Thumb' in k: d = pd @ Quaternion(a2, math.radians(22 * c) * (1 if S == 'Left' else 1)) @ Quaternion(ax, math.radians(28 * c))
                else: d = pd @ Quaternion(ax, math.radians(82 * c))
            D[n] = d
            lr = (self.rest[p].inverted() @ self.rest[n]) if p else self.rest[n]
            pr = ((D[p] @ self.rest[p]).inverted() @ (d @ self.rest[n])) if p else d @ self.rest[n]
            out[n] = lr.inverted() @ pr
        return out

    def blade(self, S):
        s = S[0].lower(); return (Vector(self.s.joint(s + '-finger-2-1')) - Vector(self.s.joint(s + '-finger-5-1'))).normalized()

    def palm(self, S):
        s = S[0].lower(); a = (self.s.joint(s + '-finger-3-1') + self.s.joint(s + '-hand')) / 2; _, side, _ = self.finger_axis(S); q = self.s.joint(s + '-finger-3-1')
        return a * .35 + q * .65 + np.array(side) * .028

    def held(self, S, kind='sword', roll=80):
        c = self.palm(S); z = np.array(self.blade(S)); y = np.array(self.bdir[P + S + 'Hand']); y -= z * (y @ z); y /= np.linalg.norm(y); x = np.cross(y, z); H = S + 'Hand'
        if kind == 'sword': r = math.radians(roll); x, y = x * math.cos(r) + y * math.sin(r), y * math.cos(r) - x * math.sin(r)
        M = lambda q: c + np.asarray(q)[:, :1] * x + np.asarray(q)[:, 1:2] * y + np.asarray(q)[:, 2:3] * z
        gold = mat('gold', 'f2b23c', .22, 1); steel = mat('steel', 'f2f4f8', .28, .75, emit=.12); grip = mat('grip', '4a1410', .6)
        if kind == 'claws':
            ps = [[(-.012 + .055 * t ** 2 * 1.0, .045 + .115 * t - .02 * t * t, zz * (1 + .25 * t)) for t in np.linspace(0, 1, 12)] for zz in (-.036, -.012, .012, .036)]
            v, f = tubes(ps, [.0062 * (1 - np.linspace(0, 1, 12) ** 1.6) + .0004] * 4, 8, up=[0, 0, 1]); self.add('claws', M(v), f, steel, H); v, f = tubes([[(-.012, .045, q) for q in np.linspace(-.055, .055, 9)]], [.0085], 10, up=[0, 1, 0]); self.add('clawbar', M(v), f, gold, H)
            v, f = tubes([[(.004 * math.cos(a), .045 + .016 * math.cos(a), sg * .056 + .016 * math.sin(a)) for a in np.linspace(0, 6.283, 20)] for sg in (1, -1)], [.004] * 2, 8); self.add('clawring', M(v), f, gold, H)
        elif kind == 'sword':
            n = 40; V = []
            for i in range(n):
                t = i / (n - 1); zz = .06 + .82 * t; cu = .13 * t * t - .03 * t; w = .023 * (1 - .25 * t) * (1 if t < .82 else math.sqrt(max(0, 1 - ((t - .82) / .18) ** 2)) + .02)
                V += [(0, -cu - w, zz), (.0032, -cu + w * .3, zz), (0, -cu + w, zz), (-.0032, -cu + w * .3, zz)]
            F = [(i * 4 + a, i * 4 + (a + 1) % 4, i * 4 + 4 + (a + 1) % 4, i * 4 + 4 + a) for i in range(n - 1) for a in range(4)]
            self.add('blade', M(V), F, steel, H, shade=False)
            v, f = tubes([[(0, 0, q) for q in np.linspace(-.055, .05, 9)]], [.0125 + .003 * np.sin(np.linspace(0, np.pi, 9))], 12, up=[0, 1, 0]); self.add('grip', M(v), f, grip, H)
            v, f = tubes([[(0, q, .055) for q in np.linspace(-.062, .062, 15)]], [.0075 + .004 * np.abs(np.linspace(-1, 1, 15)) ** 2], 10); self.add('guard', M(v), f, gold, H)
            v, f = lathe(lambda u, t: (math.cos(u) * .034 * math.sin(math.pi * t), math.sin(u) * .034 * math.sin(math.pi * t), -.062 - .012 * math.cos(math.pi * t)), 24, 9); self.add('pommel', M(v), f, gold, H)
            v, f = tubes([[(0, .055 * math.sin(a), -.006 + .062 * math.cos(a)) for a in np.linspace(0.1, math.pi - .1, 15)]], [.0042], 8, up=[1, 0, 0]); self.add('knuckle', M(v), f, gold, H)
        else:
            v, f = tubes([[(0, 0, q) for q in np.linspace(-1.15, 1.0, 12)]], [.0145], 10, up=[0, 1, 0]); self.add('shaft', M(v), f, mat('wood', '4b2a16', .5), H)
            v, f = lathe(lambda u, t: (math.cos(u) * .009 * (1 - t) ** .5 * 1.2, math.sin(u) * .042 * math.sin(math.pi * min(1, t * .86 + .14)) ** .9, 1.0 + .27 * t), 16, 16, True); self.add('tip', M(v), f, steel, H)
            v, f = balls([(0, 0, .985)], [.027], 14); self.add('collarb', M(v), f, gold, H)
            ps = [[(math.cos(a) * (.02 + .03 * t), math.sin(a) * (.02 + .03 * t), .97 - .11 * t) for t in np.linspace(0, 1, 5)] for a in np.linspace(0, 6.28, 30, endpoint=False)]; v, f = tubes(ps, [.006], 5); self.add('tuft', M(v), f, mat('tuft', 'b3121d', .7), H)

    def finger_axis(self, S):
        if not hasattr(self, '_fa'): self._fa = {}
        if S not in self._fa:
            s = S[0].lower(); w = Vector(self.s.joint(s + '-hand')); i = Vector(self.s.joint(s + '-finger-2-1')); p = Vector(self.s.joint(s + '-finger-5-1')); tip = Vector(self.s.joint(s + '-finger-3-2'))
            ax = (p - i).normalized(); f = (tip - w).normalized(); nrm = f.cross(ax).normalized()
            # curl toward the palm: the palm side is where the thumb tip sits
            th = Vector(self.s.joint(s + '-finger-1-4')) - w; side = nrm if nrm.dot(th) > 0 else -nrm
            axis = f.cross(side).normalized(); self._fa[S] = (axis, side, axis)
        return self._fa[S]

    def apply(self, spec, frame=None):
        q = self.pose(spec); o = self.arm
        for n, r in q.items():
            pb = o.pose.bones[n]
            if frame is not None and pb.get('_q') is not None:
                l = Quaternion(pb['_q']); 
                if l.dot(r) < 0: r = -r
            pb['_q'] = list(r); pb.rotation_quaternion = r
            if frame is not None: pb.keyframe_insert('rotation_quaternion', frame=frame)
        pb = o.pose.bones[P + 'Hips']; h = spec.get('hip', (0, 0, 0)); pb.location = self.rest[P + 'Hips'].inverted() @ Vector(h)
        if frame is not None: pb.keyframe_insert('location', frame=frame)
        ro = spec.get('root', (0, 0, 0, 0)); o.location = ro[:3]; o.rotation_euler = (0, 0, math.radians(ro[3]))
        if frame is not None: o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_euler', frame=frame)
        ex = {**spec.get('face', {}), **spec.get('robe', {})}
        for m in self.meshes:
            if not m.data.shape_keys: continue
            for kb in m.data.shape_keys.key_blocks[1:]:
                val = (spec.get('cape', {}) if m is getattr(self, 'capeo', None) else ex).get(kb.name, 0)
                kb.value = val
                if frame is not None: kb.keyframe_insert('value', frame=frame)


REST = {'LeftArm': (.32, -.02, -1), 'LeftForeArm': (.12, -.22, -1), 'RightArm': (-.32, -.02, -1), 'RightForeArm': (-.12, -.22, -1), 'LeftHand': (.05, -.2, -1), 'RightHand': (-.05, -.2, -1)}


def shivaji(name='Shivaji', cape=True, lod=1, cloth='f4ead8', capec='e2500a', young=False):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .3, 'macrodetails/universal-male-young-maxmuscle-averageweight': .7, 'nose/nose-hump-incr': .55, 'nose/nose-point-down': .35, 'nose/nose-scale-depth-incr': .35,
        'chin/chin-prominent-incr': .3, 'chin/chin-jaw-drop-decr': .2, 'eyes/l-eye-scale-incr': .75, 'eyes/r-eye-scale-incr': .75, 'cheek/l-cheek-bones-incr': .35, 'cheek/r-cheek-bones-incr': .35, 'head/head-oval': .3}, seed=3, skin='bb7a4c', lod=lod)
    gold = mat('gold', 'f2b23c', .22, 1)
    p.robe(mat('royal_' + cloth, cloth, .55, sheen=.08, bump=.25, bscale=500, motif='e3a02c', var=.03), gold, mat('sash_saffron', 'c93a0a', .5, sheen=.08, bump=.3, bscale=260, var=.15), trousers=mat('trouser', 'b8290c', .6, sheen=.3))
    if young: p.necklaces(rows=((.075, .10, .0042),), pendant=False); p.earrings(); p.brows(thick=1.0)
    else: p.necklaces(); p.earrings(); p.brows(thick=1.2); p.beard(n=2300, rad=.00145); p.moustache()
    p.sidelocks(n=340, length=.06, thick=.0021); p.tilak(); p.shoes()
    p.turban_royal(mat('turban_saffron', 'e2500a', .5, sheen=.08, bump=.3, bscale=260, var=.16), mat('turban_gold', 'f0b030', .35, .25, bump=.3, bscale=300))
    p.windy()
    if cape: p.cape(mat('cape_' + capec, capec, .55, sheen=.1, bump=.2, bscale=220, var=.10), length=1.12)
    p.build_skin()
    return p


def woman(name, robe='b3121d', veil='f0a020', seed=5, skin='9a6240'):
    p = Person(name, {'macrodetails/caucasian-male-young': 0, 'macrodetails/asian-male-young': 0, 'macrodetails/african-male-young': 0, 'macrodetails/universal-male-young-averagemuscle-averageweight': 0, 'macrodetails/caucasian-female-young': .6, 'macrodetails/asian-female-young': .2, 'macrodetails/african-female-young': .2, 'macrodetails/universal-female-young-averagemuscle-averageweight': 1, 'eyes/l-eye-scale-incr': .8, 'eyes/r-eye-scale-incr': .8}, seed=seed, skin=skin, lod=0)
    gold = mat('gold', 'f2b23c', .22, 1); p.robe(mat('g_' + robe, robe, .6, sheen=.08, bump=.3, bscale=400, var=.08), gold, mat('sash_' + veil, veil, .55), hem=.10, flare=.34, pleats=24); p.brows(thick=.8)
    z0 = p.ez - .02; rx, ry, cy = p.head_ring(p.ez + .05)
    def veilf(u, t):      # drape: over the crown, open at the face, down to the shoulders
        a = (u / (2 * math.pi) - .5) * 2 * 2.25; k = 1 + .55 * max(0, t - .45) ** 1.2; zz = p.ez + .125 * math.cos(min(1, t / .45) * 1.571) - .42 * max(0, t - .45); q = math.sin(min(1, t / .45) * 1.571) ** .7
        return (math.sin(a) * (rx + .018) * q * k, cy + math.cos(a) * (ry + .018) * q * k - .01, zz)
    v, f = lathe(veilf, 48, 18); f = [x for x in f if abs(x[0] % 48 - x[1] % 48) < 2]; p.add('veil', v, f, mat('veil_' + veil, veil, .55, sheen=.1, var=.1), solid=.004); p.build_skin()
    return p


def guard(name, robe='1d5c4b', turb='7a1322', seed=5, lod=1, full=.8, skin='8a5334', shape=None):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .2, 'macrodetails/universal-male-young-maxmuscle-maxweight': .5, 'macrodetails/universal-male-young-maxmuscle-averageweight': .3, 'nose/nose-scale-horiz-incr': .4, 'eyes/l-eye-scale-incr': .6, 'eyes/r-eye-scale-incr': .6, **(shape or {})}, seed=seed, skin=skin, lod=lod)
    gold = mat('gold', 'f2b23c', .22, 1)
    p.robe(mat('g_' + robe, robe, .6, sheen=.08, bump=.3, bscale=400, var=.08, motif='c98f2c' if lod else None, mscale=.07), gold, mat('sash_' + turb, turb, .55, sheen=.08, bump=.3, bscale=260), trousers=mat('gtrouser', 'c9b48c', .7), flare=.30, pleats=22)
    p.brows(thick=1.4, arch=.002); p.beard(full=full, chin=.05 + .05 * full, side=.03, n=900, rad=.0023); p.moustache(curl=.006, width=.05, thick=.0026); p.sidelocks(n=90, length=.04); p.shoes('3a2418')
    p.turban_round(mat('turb_' + turb, turb, .55, sheen=.08, bump=.3, bscale=260, var=.15), gold if 0 else mat('turbband_' + robe, robe, .55, sheen=.08, bump=.3))
    p.build_skin()
    return p
