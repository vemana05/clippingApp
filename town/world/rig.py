"""People who can really dance and talk: bending elbows and knees, a mouth that follows a sound file.
Loaded after shower_town.py, which brings person(), box(), M() ..."""
import wave
import numpy as np
from mathutils import Matrix, Quaternion
R3 = lambda ax, a: Matrix.Rotation(a, 3, ax)
DANCE = os.path.join(HERE, "huss_dance.npz")


def dancer(loc, yaw=PI, shirt="#1f9d55", pants="#2a4fc4", skin="#c68a5c", hair="#24140e", style=0, mood="ok", scale=1.0, sleeve=None):
    p = person(loc, yaw, shirt, pants, skin, hair, style, mood, None)
    PEOPLE.remove(p)
    e = lambda c, par: _empty(c, par)
    hip = e((0, 0, 2.1), p.root)
    for o in list(p.root.children):
        if o is hip or o in p.legs or o in p.arms: continue
        o.parent = hip; o.location.z -= 2.1
    for o in p.arms + p.legs:
        for ch in list(o.children): bpy.data.objects.remove(ch)
        bpy.data.objects.remove(o)
    cl = lambda c: M(c, .85, kind="noise", scale=14, color2=c, bump=.18)
    p.hip, p.J, sk = hip, {}, M(skin, .55)
    for i, s in ((0, 1), (1, -1)):
        a = e((s * 1.5, 0, 1.75), hip); b = e((0, 0, -.82), a)
        box((0, 0, -.36), (.94, .94, 1.12), cl(sleeve or shirt), bevel=.1, parent=a); box((0, 0, -.12), (.92, .92, .7), cl(sleeve or shirt), bevel=.1, parent=b)
        box((0, 0, -.78), (.97, .97, .74), sk, bevel=.12, parent=b)
        l = e((s * .5, 0, .05), hip); k = e((0, 0, -1.0), l)
        box((0, 0, -.5), (.97, .97, 1.12), cl(pants), bevel=.08, parent=l); box((0, 0, -.42), (.96, .96, .95), cl(pants), bevel=.08, parent=k)
        box((0, .08, -.95), (1.0, 1.2, .4), M("#f4f4f4", .5), bevel=.1, parent=k)
        p.J[f"a{i}"], p.J[f"e{i}"], p.J[f"l{i}"], p.J[f"k{i}"] = a, b, l, k
    for o in [hip, p.head, *p.J.values()]: o.rotation_mode = "QUATERNION"
    p.root.scale = (scale,) * 3
    pose(p, {})
    return p


def _empty(c, par):
    o = bpy.data.objects.new("e", None); o.location, o.parent = c, par; CUR[0].objects.link(o); return o


REST = dict(ao0=.12, af0=0, at0=0, el0=.12, ao1=.12, af1=0, at1=0, el1=.12, lo0=.02, lo1=.02)
def pose(p, d, sway=1.0):
    """Joint names as in mocap.py."""
    q = dict.fromkeys("x z yaw lean pitch hyaw hroll hpitch ao0 af0 at0 el0 ao1 af1 at1 el1 lf0 lo0 kn0 lf1 lo1 kn1".split(), 0.0); q.update(REST); q.update(d)
    B = R3("Z", q["yaw"]) @ R3("Y", q["lean"]) @ R3("X", q["pitch"])
    p.hip.location = (q["x"] * sway, 0, 2.1 + q["z"]); p.hip.rotation_quaternion = B.to_quaternion()
    p.head.rotation_quaternion = (R3("Z", q["hyaw"]) @ R3("Y", q["hroll"]) @ R3("X", q["hpitch"])).to_quaternion()
    for i, s in ((0, 1), (1, -1)):
        p.J[f"a{i}"].rotation_quaternion = (R3("Y", -s * q[f"ao{i}"]) @ R3("X", q[f"af{i}"]) @ R3("Z", s * q[f"at{i}"])).to_quaternion()
        p.J[f"e{i}"].rotation_quaternion = R3("X", q[f"el{i}"]).to_quaternion()
        L = R3("Z", q["yaw"]) @ R3("Y", q["lean"] * .5) @ R3("Y", -s * q[f"lo{i}"]) @ R3("X", q[f"lf{i}"])
        p.J[f"l{i}"].rotation_quaternion = (B.inverted() @ L).to_quaternion()
        p.J[f"k{i}"].rotation_quaternion = R3("X", -q[f"kn{i}"]).to_quaternion()


NAMES = "x z yaw lean pitch hyaw hroll ao0 af0 at0 el0 ao1 af1 at1 el1 lf0 lo0 kn0 lf1 lo1 kn1".split()
def dance(p, start, sway=.5, mirror=False):
    """Does the tracked dance; `start` = second of the original video, so it stays locked to the song."""
    z = np.load(DANCE); T, P = z["t"], z["p"].copy(); P[:, 0] -= np.median(P[:, 0])
    def fn(t, u):
        s = min(start + t, 16.2)
        pose(p, {n: float(np.interp(s, T, P[:, i])) for i, n in enumerate(NAMES)}, sway)
    ANIM.append(fn)


def keys(p, ks):
    """Hand-made acting: [(second, {joint: angle})...], eased."""
    names = {n for _, d in ks for n in d}
    def fn(t, u):
        d = {}
        for n in names:
            v = [(a, x[n]) for a, x in ks if n in x]
            for (a, x), (b, y) in zip(v, v[1:] + [(1e9, v[-1][1])]):
                if t < a: d[n] = x; break
                if a <= t < b: e_ = min(1, (t - a) / max(b - a, .01)); d[n] = x + (y - x) * e_ * e_ * (3 - 2 * e_); break
        d["z"] = d.get("z", 0) + .025 * math.sin(t * 5); d["hyaw"] = d.get("hyaw", 0) + .05 * math.sin(t * 2.3)
        pose(p, d)
    ANIM.append(fn)


def mouth(p, wav, start, end=1e6):
    """A mouth that opens as loud as the voice is, wide for bright sounds and round for dark ones."""
    for o in list(p.head.children):                             # take the drawn smile off
        if abs(o.location.y - .61) < .03 and o.location.z < -.2: bpy.data.objects.remove(o)
    with wave.open(wav) as f:
        R = f.getframerate(); a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(float) / 32768
    hop_ = R // 60; n = R // 25; lv, br = [], []
    for i in range(int(start * R), min(len(a) - n, int((min(end, start + 20)) * R)), hop_):
        F = np.abs(np.fft.rfft(a[i:i + n] * np.hanning(n))); fr = np.fft.rfftfreq(n, 1 / R); v = (fr > 250) & (fr < 3500)
        lv.append(F[v].sum()); br.append((F[v] * fr[v]).sum() / max(F[v].sum(), 1e-9))      # total silence must not divide by zero
    lv, br = np.array(lv), np.array(br); lo, hi = np.percentile(lv, 25), np.percentile(lv, 93)
    lv = np.convolve(np.clip((lv - lo) / (hi - lo), 0, 1), np.ones(3) / 3, "same"); br = np.clip((br - np.percentile(br, 15)) / np.ptp(np.percentile(br, [15, 85])), 0, 1)
    g = _empty((0, .612, -.3), p.head)
    part = lambda c, r, col: (lambda o: (setattr(o, "parent", g), o)[1])(cyl(c, r, .04, M(col, .4), 24, rot=(-PI / 2, 0, 0)))
    part((0, 0, 0), .2, "#4a0f1a"); tg = part((0, .008, -.09), .11, "#e8606a"); te = box((0, .012, .115), (.25, .05, .07), M("#ffffff", .3), bevel=.01, parent=g)
    def fn(t, u):
        i = min(len(lv) - 1, int(t * 60)); o = float(lv[i]) if start + t < end else 0; w = float(br[i])
        g.scale = (.75 + .55 * w * (o > .1) - .2 * o * (1 - w), 1, .13 + 1.05 * o)
        te.scale.z = 1 if o > .25 else .01
    ANIM.append(fn)
    return g


def attach(o, par):
    o.parent = par; return o
