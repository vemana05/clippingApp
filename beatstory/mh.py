"""MakeHuman base body (CC0 data, in .bin/mh_data) -> shaped vertices, joints, bone weights. Blender units: metres, z up,
character faces -Y, its left is +X."""
import gzip, json, os
import numpy as np
DATA = os.environ.get("MH_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.bin/mh_data/src/mpfb/data"))
P = "mixamorig:"
_c = {}


def base():
    if not _c:
        v, uv, f, g, cur = [], [], [], [], ""
        for l in open(DATA + "/3dobjs/base.obj"):
            s = l.split()
            if not s: continue
            if s[0] == "v": v.append([float(x) for x in s[1:4]])
            elif s[0] == "g": cur = s[1]
            elif s[0] == "f":
                f.append([int(x.split("/")[0]) - 1 for x in s[1:]]); g.append(cur)
        _c.update(v=np.array(v), f=f, g=g,
                  groups=json.load(open(DATA + "/mesh_metadata/basemesh_vertex_groups.json")),
                  rig=json.load(open(DATA + "/rigs/standard/rig.mixamo.json"))["bones"],
                  w=json.load(open(DATA + "/rigs/standard/weights.mixamo.json"))["weights"])
    return _c


def target(name):
    d = np.zeros_like(base()["v"])
    for l in gzip.open(f"{DATA}/targets/{name}.target.gz", "rt"):
        s = l.split()
        if len(s) == 4 and s[0][0] != "#": d[int(s[0])] = [float(x) for x in s[1:]]
    return d


def conv(a):
    return np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1) * 0.1


class Shape:
    def __init__(self, mix, head=1.12, hands=1.08):
        b = base(); v = b["v"].copy()
        for k, a in mix.items(): v += a * target(k)
        v = conv(v)
        n = len(v)
        self.bones = [k for k in b["rig"]]
        W = np.zeros((n, len(self.bones)))
        for j, k in enumerate(self.bones):
            for i, w in b["w"].get(k, []): W[int(i), j] = w
        hd = self.bones.index(P + "Head")
        for k in ("helper-l-eye", "helper-r-eye", "helper-upper-teeth", "helper-lower-teeth", "helper-tongue", "helper-l-eyelashes-1", "helper-r-eyelashes-1", "helper-l-eyelashes-2", "helper-r-eyelashes-2"):
            for x in b["groups"][k]: W[x[0]:x[1] + 1] = 0; W[x[0]:x[1] + 1, hd] = 1
        self.cubes = {k[6:]: (r[0][0], r[0][1]) for k, r in b["groups"].items() if k.startswith("joint-")}
        # bigger head/hands, stylised
        def grow(v, names, piv, s):
            m = W[:, [self.bones.index(P + x) for x in names]].sum(1, keepdims=True)
            for c, (a, z) in self.cubes.items():
                q = v[a:z + 1].mean(0)
                if names == ["Head"]: m[a:z + 1] = 1.0 if (c.startswith(("head", "jaw", "mouth", "tongue")) or "eye" in c or "lid" in c) else 0
                else:
                    side = "l-" if names[0].startswith("Left") else "r-"
                    m[a:z + 1] = 1.0 if c.startswith((side + "finger", side + "hand-2", side + "hand-3")) else 0
            return v + m * (v - piv) * (s - 1)
        v = grow(v, ["Head"], self.j(v, "neck"), head)
        for S, l in (("Left", "l"), ("Right", "r")):
            v = grow(v, [k[len(P):] for k in self.bones if k.startswith(P + S + "Hand")], self.j(v, l + "-hand"), hands)
        v[:, 2] -= v[:13380, 2].min()
        self.v, self.W = v, W / np.maximum(W.sum(1, keepdims=True), 1e-9)
        self.unw = W.sum(1) < 1e-6

    def j(self, v, name):
        a, z = self.cubes[name]
        return v[a:z + 1].mean(0)

    def joint(self, name): return self.j(self.v, name)

    def end(self, bone, which):
        e = base()["rig"][bone][which]
        if "cube_name" in e: return self.joint(e["cube_name"][6:])
        if "vertex_indices" in e: return self.v[e["vertex_indices"]].mean(0)
        if "vertex_index" in e: return self.v[e["vertex_index"]]
        return conv(np.array([[e["default_position"][0] * 10, e["default_position"][2] * 10, -e["default_position"][1] * 10]]))[0]


def expr(name, k=.1):
    """expression shape as blender-space offsets"""
    return conv(target("expression/units/caucasian/" + name))
