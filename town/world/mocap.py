"""Copies a dance from a video of a blocky character: poses a 3D block person to match every frame.
    python town/world/mocap.py <frames folder> <first frame> <last frame> <step> <out.npz> [yaw keys json]
Frames are 576x480 crops of a blue-dressed character (70 px per stud). Output: joint angles per frame, same skeleton as worldkit."""
import json, math, sys
import numpy as np, torch
from numba import njit
from PIL import Image
torch.set_num_threads(1)
PX, W, H = 8, 72, 60                                              # one test pixel = 8 video pixels
SC, CX, FLOOR = 70.0, 288.0, 444.0
# x z yaw lean pitch | head yaw, roll | arm(+x): out, fwd, twist, elbow | arm(-x) same | leg(+x): fwd, out, knee | leg(-x)
NAMES = "x z yaw lean pitch hyaw hroll ao0 af0 at0 el0 ao1 af1 at1 el1 lf0 lo0 kn0 lf1 lo1 kn1".split()
REST = torch.tensor([0, 0, 0, 0, 0, 0, 0, .25, .3, 0, .6, .25, .3, 0, .6, 0, .03, .1, 0, .03, .1])
SIG = torch.tensor([.12, .06, .22, .08, .08, .15, .08, .25, .3, .25, .3, .25, .3, .25, .3, .2, .08, .2, .2, .08, .2])
LO = torch.tensor([-4, -.5, -99, -.5, -.35, -.7, -.35, -.35, -1.2, -1.3, 0, -.35, -1.2, -1.3, 0, -.9, -.15, 0, -.9, -.15, 0.])
HI = torch.tensor([4, .5, 99, .5, .35, .7, .35, 2.2, 2.9, 1.3, 2.4, 2.2, 2.9, 1.3, 2.4, 1.3, .5, 1.6, 1.3, .5, 1.6])


def rot(ax, a):
    c, s, o, i = a.cos(), a.sin(), torch.zeros_like(a), torch.ones_like(a)
    m = dict(x=(i, o, o, o, c, -s, o, s, c), y=(c, o, s, o, i, o, -s, o, c), z=(c, -s, o, s, c, o, o, o, i))[ax]
    return torch.stack(m, -1).reshape(*a.shape, 3, 3)


V = lambda *v: torch.tensor(v, dtype=torch.float32)
def boxes(p):
    """Every body box as (rotation, centre, half size, is skin) for a batch of poses."""
    q = {n: p[:, i] for i, n in enumerate(NAMES)}
    n = len(p); out = []
    Rt = rot("z", q["yaw"]) @ rot("y", q["lean"]) @ rot("x", q["pitch"])
    root = torch.stack([q["x"], torch.zeros(n), 2.1 + q["z"]], -1)            # hips
    put = lambda R, o, c, h, k: out.append((R, o + R @ V(*c), V(*h) / 2, k))
    put(Rt, root, (0, 0, 1), (2, 1, 2), 0)
    Rh = Rt @ rot("z", q["hyaw"]) @ rot("y", q["hroll"]); neck = root + Rt @ V(0, 0, 2.03)
    put(Rh, neck, (0, 0, .55), (1.25, 1.2, 1.05), 1); put(Rh, neck, (0, 0, 1.25), (1.55, 1.5, .62), 0)
    for i, s in ((0, 1), (1, -1)):
        A = Rt @ rot("y", -s * q[f"ao{i}"]) @ rot("x", q[f"af{i}"]) @ rot("z", s * q[f"at{i}"]); sh = root + Rt @ V(s * 1.45, 0, 1.75)
        put(A, sh, (0, 0, -.35), (.95, .95, 1.1), 0)
        B = A @ rot("x", q[f"el{i}"]); e = sh + A @ V(0, 0, -.8)
        put(B, e, (0, 0, -.2), (.95, .95, .55), 0); put(B, e, (0, 0, -.8), (.95, .95, .75), 1)
        Rl = rot("z", q["yaw"]) @ rot("y", q["lean"] * .5) @ rot("y", -s * q[f"lo{i}"]) @ rot("x", q[f"lf{i}"]); hp = root + Rt @ V(s * .5, 0, .05)
        put(Rl, hp, (0, 0, -.5), (.98, .98, 1.1), 0)
        K = Rl @ rot("x", -q[f"kn{i}"]); kn = hp + Rl @ V(0, 0, -1.0)
        put(K, kn, (0, 0, -.55), (.98, .98, 1.1), 0)
    return out


TILT = .06                                                         # the video's camera looks down a little


@njit(fastmath=True, cache=True)
def cast(R, C, Hf, K, lab):
    """Which box does each pixel see first? lab: 0 nothing, 1 blue, 2 skin."""
    n, m = R.shape[0], R.shape[1]
    for q in range(n):
        best = np.full((H, W), 1e9, np.float32)
        for j in range(m):
            r, c, h = R[q, j], C[q, j], Hf[j]
            ex = abs(r[0, 0]) * h[0] + abs(r[0, 1]) * h[1] + abs(r[0, 2]) * h[2]           # only look near the box
            ez = sum([(abs(r[2, i]) + TILT * abs(r[1, i])) * h[i] for i in range(3)])
            px, pz = CX - c[0] * SC, FLOOR - (c[2] - TILT * c[1]) * SC
            x0, x1 = max(0, int((px - ex * SC) / PX)), min(W, int((px + ex * SC) / PX) + 2)
            y0, y1 = max(0, int((pz - ez * SC) / PX) - 1), min(H, int((pz + ez * SC) / PX) + 2)
            d = [-r[1, i] - TILT * r[2, i] for i in range(3)]
            d = [v if abs(v) > 1e-5 else 1e-5 for v in d]
            for y in range(y0, y1):
                oz = (FLOOR - (y + .5) * PX) / SC + 20 * TILT - c[2]
                for x in range(x0, x1):
                    ox = -((x + .5) * PX - CX) / SC - c[0]; oy = 20 - c[1]
                    t0, t1 = -1e9, 1e9
                    for i in range(3):
                        o = ox * r[0, i] + oy * r[1, i] + oz * r[2, i]
                        u, v = (-h[i] - o) / d[i], (h[i] - o) / d[i]
                        if u > v: u, v = v, u
                        if u > t0: t0 = u
                        if v < t1: t1 = v
                    if t0 < t1 and t0 < best[y, x]:
                        best[y, x] = t0; lab[q, y, x] = 1 + K[j]


def draw(p):
    bx = boxes(p); n = len(p)
    lab = np.zeros((n, H, W), np.float32)
    cast(np.stack([b[0].numpy() for b in bx], 1), np.stack([b[1].numpy() for b in bx], 1), np.stack([b[2].numpy() for b in bx]), np.array([b[3] for b in bx]), lab)
    return torch.from_numpy(lab.reshape(n, -1))


def target(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    blue = ((b > r + 35) & (b > g + 15)).astype(np.float32)
    skin = np.exp(-(((r - 226) / 30) ** 2 + ((r - g - 38) / 13) ** 2 + ((g - b - 34) / 13) ** 2) / 2) * (1 - blue)
    pool = lambda m: torch.tensor(m[:H * PX, :W * PX].reshape(H, PX, W, PX).mean((1, 3))).reshape(-1)
    return pool(blue), pool(skin)


def fit(tg, prev, vel, yaw, n=192, rounds=16, wide=1.0):
    blue, skin = tg
    mu = prev + vel * .7
    if yaw is not None: mu[2] = yaw
    guess, sd = mu.clone(), SIG * wide
    keep = (1e9, guess)
    for it in range(rounds):
        p = guess + sd * torch.randn(n, len(REST)); p[0] = guess; p[1] = prev; p[2] = mu
        p = torch.maximum(torch.minimum(p, HI), LO)
        lab = draw(p)
        e = torch.where(lab == 1, 1 - blue, torch.where(lab == 2, .45 + .8 * blue - 1.1 * skin, 1.25 * blue)).sum(-1) / blue.sum()
        c = e + .006 * (((p - prev) / SIG) ** 2 / (wide ** 2)).mean(-1) + .004 * (((p - REST) / (SIG * 4)) ** 2)[:, 3:].mean(-1)
        if yaw is not None: c = c + .15 * (p[:, 2] - yaw) ** 2
        i = c.argsort()[:20]; el = p[i]
        if c[i[0]] < keep[0]: keep = (float(c[i[0]]), p[i[0]].clone())
        guess = .8 * el.mean(0) + .2 * guess; sd = (.7 * el.std(0) + .3 * sd).clamp(min=SIG * .04)
    return keep[1], keep[0]


if __name__ == "__main__":
    d, a, b, st, out = sys.argv[1], *map(int, sys.argv[2:5]), sys.argv[5]
    ky = json.load(open(sys.argv[6])) if len(sys.argv) > 6 else None
    yw = (lambda f: math.radians(float(np.interp(f, ky["f"], ky["deg"])))) if ky else (lambda f: None)
    torch.manual_seed(0)
    prev, vel, P, E = REST.clone(), torch.zeros(len(REST)), [], []
    for j, f in enumerate(range(a, b + 1, st)):
        tg = target(f"{d}/{f:04d}.jpg")
        if j == 0:
            xs = (tg[0].reshape(H, W).sum(0) * torch.tensor(-((np.arange(W) + .5) * PX - CX) / SC, dtype=torch.float32)).sum() / tg[0].sum(); prev[0] = xs
            if ky: prev[2] = yw(f)
            for _ in range(3): prev, e = fit(tg, prev, vel * 0, yw(f), 384, 24, 2.0)
        new, e = fit(tg, prev, vel, yw(f), 384, 22)
        vel, prev = (new - prev) if j else vel, new
        P.append(new.numpy()); E.append(e)
    np.savez(out, p=np.array(P), f=np.arange(a, b + 1, st), e=np.array(E))
    print(out, "mean miss", round(float(np.mean(E)), 3), "worst", round(float(np.max(E)), 3))
