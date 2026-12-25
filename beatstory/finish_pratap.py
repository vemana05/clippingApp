"""full film: puts the shots in order, then captions, glow, sun rays, colour and beat hits -> final video.  finish_film.py <frames dir with one folder per shot> <song wav> <song start of beat 0> <out.mp4>"""
import sys, os, glob, math, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import warp
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); BEAT = 60 / 98.25; FPS = 30; W, H = 1080, 1920
WHITE, GOLD, RED = (255, 255, 255), (255, 206, 92), (255, 74, 74)
# (film beat from, to, shot, beat inside the shot)
EDIT = [(0, 4, 'hook', 0), (4, 8, 'court', 0), (8, 10, 'burn', 10), (10, 13, 'bond', 10), (13, 17, 'army', 13), (17, 21, 'charge', 17), (21, 25, 'clash', 21), (25, 29, 'whip', 25), (29, 33, 'tusk', 29), (33, 37, 'run', 33), (37, 41, 'rear', 37), (41, 45, 'rear2', 41), (45, 49, 'hit', 45), (49, 53, 'ring', 49),
        (53, 57, 'burst', 53), (57, 62, 'flee', 57), (62, 65, 'limp', 62), (65, 68, 'leap', 65), (68, 72, 'sink', 68), (72, 78, 'kneel', 72), (78, 84, 'shrine', 78), (84, 92, 'finale', 84)]
CUTS = [e[0] for e in EDIT]; END = 92; GREY = (228, 228, 236)
# how hard each beat lands (0..1.3): every beat in the fights, every other beat in the big slow shots, soft pulses in the quiet parts
HITS = {}
def _h(a, z, *v):
    for q in range(a, z): HITS[q] = v[(q - a) % len(v)]
_h(0, 8, .42, .22); _h(8, 13, .55, .70); _h(13, 17, 1.2, .8); _h(17, 21, 1.1, .6); _h(21, 29, 1.1, .95); _h(29, 33, 1.2, .55); _h(33, 37, 1.1, .95); _h(37, 45, 1.1, .5); _h(45, 49, 1.3, .7); _h(49, 53, 1.0, .7); _h(53, 57, 1.1, .95); _h(57, 62, 1.1, .65)
_h(62, 65, .6, .45); _h(65, 68, 1.0, .5, .6); _h(68, 72, .5, .35); _h(72, 78, .45, .30); _h(78, 92, .36, .20); HITS.update({9: .9, 44: .25, 70: .85, 75: .7, 88: 1.0})
for q in (16.5, 24.5, 28.5, 36.5, 56.5, 61.5): HITS[q] = .6          # quick doubles at the end of a phrase
def beat_hit(b):
    """(strength, beats since it, which one) of the hit we are in"""
    q = max([h for h in HITS if h <= b + 1e-6], default=0); return HITS[q], b - q, q
QUIET = [(0, 12.99), (44, 45), (62, 65), (68, 92)]
BIG = {13: 1.0, 45: 1.0, 21: .5, 41: .5, 53: .5, 57: .4, 65: .5}
NIGHT = {'hook', 'court', 'burn', 'ring', 'leap', 'limp', 'sink', 'tusk', 'burst', 'flee'}
CAPS = [(0, 4, .74, [(0, 'THIS KING BOWED TO NO ONE.', 82, WHITE), (2, 'EXCEPT HIS HORSE.', 112, GOLD)]), (4, 8, .74, [(4, 'INDIA, 1576', 58, WHITE), (4, 'EMPEROR AKBAR WANTED', 84, WHITE), (6, 'EVERY KING TO BOW.', 104, RED)]), (8, 10, .76, [(8, 'ONE KING SAID', 90, WHITE), (9, 'NO.', 200, GOLD)]),
        (10, 13, .76, [(10, 'MAHARANA PRATAP', 104, GOLD), (11, 'AND HIS HORSE, CHETAK.', 86, WHITE)]), (13, 17, .76, [(13, 'SO AKBAR SENT', 92, WHITE), (14, 'AN ARMY.', 176, RED)]), (17, 21, .77, [(17, 'PRATAP AND CHETAK THE HORSE', 72, WHITE), (19, 'RODE STRAIGHT AT IT.', 100, GOLD)]),
        (33, 37, .77, [(33, 'ALL THE WAY TO', 88, WHITE), (35, "AKBAR'S COMMANDER.", 104, RED)]), (37, 41, .77, [(37, 'CHETAK THE HORSE', 100, WHITE), (39, 'ROSE UP', 150, GOLD)]), (41, 45, .77, [(41, 'AGAINST', 96, WHITE), (43, 'A WAR ELEPHANT.', 120, GOLD)]),
        (49, 53, .77, [(49, 'BUT NOW THEY WERE BOTH', 80, WHITE), (51, 'BADLY WOUNDED.', 124, RED)]), (53, 57, .77, [(53, 'PRATAP COULD BARELY RIDE.', 82, WHITE), (55, 'SO CHETAK RAN.', 128, GOLD)]), (57, 62, .77, [(57, 'CHETAK WAS DYING TOO.', 92, RED), (60, 'BUT HE KEPT RUNNING.', 96, GOLD)]), (62, 65, .77, [(62, 'HE WOULD NOT STOP', 92, WHITE), (63, 'FOR ANYTHING.', 126, GOLD)]),
        (65, 68, .77, [(65, 'NOT EVEN FOR', 88, WHITE), (66, 'A RIVER.', 150, GOLD)]), (68, 72, .77, [(68, 'ONLY WHEN HIS KING WAS SAFE', 78, WHITE), (70, 'DID HE LIE DOWN.', 112, GOLD)]), (72, 78, .77, [(72, 'AND THE KING WHO BOWED', 82, WHITE), (73, 'TO NO ONE', 104, WHITE), (75, 'BOWED TO HIM.', 132, GOLD)]),
        (78, 84, .77, [(78, '450 YEARS LATER,', 84, WHITE), (80, "CHETAK'S SHRINE", 112, GOLD), (81, 'STILL STANDS.', 104, WHITE)]), (84, 92, .77, [(84, 'AKBAR NEVER CAUGHT PRATAP.', 80, WHITE), (87, 'BECAUSE OF', 100, WHITE), (88, "A HORSE'S LOYALTY.", 108, GOLD)])]
RAYS = {'army': (.5, .42), 'run': (.5, .42), 'rear': (.7, .55), 'kneel': (.5, .42), 'finale': (.45, .48), 'shrine': (.5, .4), 'bond': (.6, .5)}
def shot(b): return next(e for e in EDIT if e[0] <= b < e[1])
def quiet(b): return any(p <= b < q for p, q in QUIET)
def zoomblur(x, k, cx=.5, cy=.5):
    for i in range(4): z = 1 + k / 2 ** (i + 1); x = (x + cv2.warpAffine(x, np.float32([[z, 0, W * cx * (1 - z)], [0, z, H * cy * (1 - z)]]), (W, H), borderMode=cv2.BORDER_REFLECT)) * .5
    return x
_f = {}
def font(s):
    if s not in _f: _f[s] = ImageFont.truetype(HERE + '/fonts/Anton-Regular.ttf', s)
    return _f[s]

GALLOP = {'charge': 1.0, 'clash': 1.1, 'run': 1.1, 'burst': 1.1, 'flee': 1.1}
STOMP = {'tusk': 1.0, 'army': .45}
BOLTS = {15: 1, 23: 2, 27: 3, 29: 4, 31: 5, 43: 6, 55: 7, 59: 8, 61: 9, 65: 11}
IMPACT = {13: 1, 21: .7, 41: .8, 45: 1, 53: .7}
def ride(b, S):
    """camera movement of a gallop: four hoof hits per stride, the frame drops on each, rocks forward and back"""
    A = GALLOP.get(S, 0)
    if S == 'rear' and b < 39.5: A = .8
    if not A: return 0, 0, 0, 1
    ph = b % 1; hit = 0
    for o, w in ((.02, 1.0), (.13, .7), (.42, .85), (.55, .6)): t = (ph - o) % 1; hit += w * math.exp(-13 * t) * math.cos(26 * t)
    return A * (7 * math.sin(2 * math.pi * b + .6) + 3 * math.sin(4 * math.pi * b)), A * (24 * hit + 15 * math.sin(2 * math.pi * b - .5)), A * .95 * math.sin(2 * math.pi * b + 1.1), 1 + .062 * A
def edgeblur(x, k):
    """speed blur that only touches the outer part of the picture"""
    yy, xx = np.mgrid[-1:1:H * 1j, -1:1:W * 1j].astype(np.float32); m = np.clip((np.sqrt((xx * .95) ** 2 + ((yy + .1) * .95) ** 2) - .52) / .55, 0, 1)[..., None]; return x * (1 - m) + zoomblur(x, k, .5, .45) * m
def bolt(seed):
    """jagged lightning with branches, drawn at quarter size, returned with its glow"""
    r = np.random.default_rng(seed * 31 + 5); im = np.zeros((480, 270), np.float32)
    def run(p, ang, n, w):
        for i in range(n):
            a = ang + r.normal(0, .55); q = p + np.array([math.sin(a), math.cos(a)]) * r.uniform(9, 19); cv2.line(im, tuple(int(v * 8) for v in p), tuple(int(v * 8) for v in q), 1.0, max(1, int(round(w * (1 - .6 * i / n)))), cv2.LINE_AA, 3); p = q
            if w > 1.6 and r.random() < .30: run(p, ang + r.choice([-1, 1]) * r.uniform(.5, 1.0), int(r.integers(4, 9)), 1)
    run(np.array([r.uniform(50, 220), -8.]), r.uniform(-.25, .25), 24, 3); return im
def skymask(x):
    """smooth sky reached from the top edge, so bolts stay behind people, smoke and elephants"""
    s = cv2.GaussianBlur((cv2.resize(x, (270, 480), interpolation=cv2.INTER_AREA).clip(0, 1) * 255).astype(np.uint8), (0, 0), 1.0); m = np.zeros((482, 272), np.uint8)
    for cx in range(4, 270, 14):
        if m[2, cx + 1] == 0: cv2.floodFill(s.copy(), m, (cx, 1), 0, (4,) * 3, (4,) * 3, 4 | cv2.FLOODFILL_MASK_ONLY | (255 << 8))
    m = cv2.morphologyEx(m[1:-1, 1:-1], cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .8)

def caption(b):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); SH = Image.new('L', (W, H), 0)
    for a, z, y, lines in CAPS:
        if not a <= b < z: continue
        hs = [s * 1.16 for _, _, s, _ in lines]; y0 = min(y, .765 - .02 * (len(lines) > 2)) * H - sum(hs) / 2
        for (bt, tx, s, c), h in zip(lines, hs):
            t = b - bt + (.3 if b < 1 and bt == 0 else .06) * 1
            if t > 0:
                k = min(1, t / .28); e = 1 - (1 - k) ** 3; sc = 1 + .35 * (1 - e) + (.085 * beat_hit(b)[0] * math.exp(-6 * beat_hit(b)[1]) if c != WHITE and b < 78 else 0); f = font(max(8, int(s * sc))); w = f.getlength(tx)
                T = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(T); p = (W / 2 - w / 2, y0 + h / 2); d.text(p, tx, font=f, fill=c + (int(255 * e),), anchor='lm'); ImageDraw.Draw(SH).text(p, tx, font=f, fill=int(235 * e), anchor='lm', stroke_width=9)
                if k < 1: T = T.filter(ImageFilter.GaussianBlur((1 - e) * 10))
                L = Image.alpha_composite(L, T)
            y0 += h
    return np.asarray(L, np.float32) / 255, np.asarray(SH.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255

def one(a):
    p, f, out = a; b = f / (BEAT * FPS); e = shot(b + 1e-4); S = e[2]; x = cv2.imread(p)[:, :, ::-1].astype(np.float32) / 255
    if S in STEADY: G = np.load(out + '/gain.npy'); x = x * float(G[G[:, 0] == f, 1][0])
    if x.shape[:2] != (H, W): x = cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC)
    ph = b % 1; hit = math.exp(-6 * ph); since = max(0, b - e[0]); Q = quiet(b); last = e[0]; dr = max([v * math.exp(-1.5 * (b - k)) for k, v in BIG.items() if b >= k] + [0])
    # lightning: bolt in the sky, cold light over everything, then a rumble
    thunder = 0
    for lb, sd in BOLTS.items():
        t = (b - lb) * BEAT * FPS
        if e[0] <= lb < e[1] and -.5 <= t < 12:
            v = math.exp(-max(0, t) / 3.0); thunder = math.exp(-max(0, t) / 5.5); m = skymask(x); L = bolt(sd); core = cv2.GaussianBlur(L, (0, 0), .55) * 1.5; gl = cv2.GaussianBlur(L, (0, 0), 5) * 2.4 + cv2.GaussianBlur(L, (0, 0), 18) * 3.0; x = x * (1 + .10 * v) + np.float32([.07, .09, .19]) * v
            up = lambda a_: cv2.resize(a_, (W, H), interpolation=cv2.INTER_CUBIC)[..., None].clip(0, 2); x = x + up(core * m) * min(1, v * 1.5) * np.float32([.95, .97, 1.1]) + up(gl * (.25 + .75 * m)) * v * np.float32([.30, .38, .85])
    # gallop, elephant steps and thunder move the camera
    gx, gy, gr, gz = ride(warp.warp(S, b, e[0]), S)
    calm = .30; gx, gy, gr = gx * calm, gy * calm, gr * calm; gz = 1 + (gz - 1) * .5
    if S in STOMP: t = ph; A = STOMP[S]; gy += A * 34 * math.exp(-7 * t) * math.cos(20 * t); gx += A * 8 * math.exp(-6 * t) * math.sin(33 * t); gz = max(gz, 1 + .045 * A)
    if thunder: gx += 13 * thunder * math.sin(f * 2.7); gy += 13 * thunder * math.cos(f * 3.3); gz = max(gz, 1.03)
    if gz > 1:
        r = math.radians(gr); c, s_ = gz * math.cos(r), gz * math.sin(r); x = cv2.warpAffine(x, np.float32([[c, s_, W / 2 - c * W / 2 - s_ * H / 2 + gx], [-s_, c, H / 2 + s_ * W / 2 - c * H / 2 + gy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    if S in GALLOP or (S == 'rear' and b < 39.5): x = edgeblur(x, .05 + .04 * hit)
    # beat hits: shake + zoom, colour split, blur rushing outward
    amp, t, q = beat_hit(b); n = int(2 * q); env = math.exp(-5.5 * t); s1 = 1 if int(q) % 2 else -1; kind = int(q) % 4
    # every hit jolts in one frame and settles; the direction changes so it never feels like one repeated shake
    dx, dy, dr_ = ((0, 34, .5), (46, 6, 1.5), (0, -34, -.5), (-46, 6, -1.5))[kind]; wob = math.cos(15 * t)
    z = 1.026 + .105 * amp * env; r = math.radians(dr_ * amp * env * wob); c, s_ = z * math.cos(r), z * math.sin(r); tx, ty = dx * amp * env * wob, dy * amp * env * wob
    x = cv2.warpAffine(x, np.float32([[c, s_, W / 2 - c * W / 2 - s_ * H / 2 + tx], [-s_, c, H / 2 + s_ * W / 2 - c * H / 2 + ty]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    if t < .45 and amp > .5: x = zoomblur(x, .085 * amp * math.exp(-10 * t), .5, .42)
    k = 11 * amp * math.exp(-7 * t)
    if k > .8 and amp > .5: x = np.dstack([cv2.warpAffine(x[:, :, 0].copy(), np.float32([[1, 0, k], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT), x[:, :, 1], cv2.warpAffine(x[:, :, 2].copy(), np.float32([[1, 0, -k], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT)])
    if q % 1 == 0: x = x * (1 + .13 * min(1, amp) * math.exp(-7 * t))
    # rush into the next shot in the last moments before a cut
    left = e[1] - b
    if left < .16 and not quiet(e[1] - .01) and e[1] < 92: x = zoomblur(x, .16 * (1 - left / .16), .5, .45)
    # warm light leak drifting over the bright scenes
    if S in ('charge', 'finale', 'shrine', 'kneel'):
        yy, xx = np.mgrid[0:1:48j, 0:1:27j].astype(np.float32); lk = np.exp(-((xx - (1.05 - .25 * math.sin(b * .7))) ** 2 * 9 + (yy - .25 - .2 * math.sin(b * .45)) ** 2 * 5)); x = x + cv2.resize(lk, (W, H), interpolation=cv2.INTER_CUBIC)[..., None] * np.float32([.30, .12, .02]) * (.6 + .6 * hit)
    s = cv2.resize(x, (270, 480), interpolation=cv2.INTER_AREA); lum = s.max(2, keepdims=True); day = S not in NIGHT
    hi = s * np.clip((lum - (.80 if day else .62)) / .3, 0, 1); g = sum(cv2.GaussianBlur(hi, (0, 0), r) * w for r, w in ((3, .5), (10, .45), (28, .45)))
    if RAYS.get(S):
        cx, cy = RAYS[S][0] * 270, RAYS[S][1] * 480; r = hi.copy(); k = .985
        for i in range(5): z = k ** (2 ** i); r = (r + cv2.warpAffine(r, np.float32([[1 / z, 0, cx - cx / z], [0, 1 / z, cy - cy / z]]), (270, 480))) / 2
        g += cv2.GaussianBlur(r, (0, 0), 1.5) * .55
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC).clip(0); x = 1 - (1 - x.clip(0, 1)) * (1 - (g * ((.34 if day else .42) + .22 * hit * (not Q))).clip(0, .95))
    # colour: gentle S curve, richer colour, warm lights / cool darks
    x = x * .90 + .10 * x * x * (3 - 2 * x) if 0 else x + (.30 if day else .22) * (x * x * (3 - 2 * x) - x); l = (x @ np.float32([.3, .59, .11]))[..., None]; x = l + (x - l) * 1.12; x = x + (1 - l) ** 3 * np.float32([-.012, -.004, .022]) + l * l * np.float32([.012, .004, -.012])
    yy, xx = np.mgrid[-1:1:H * 1j, -1:1:W * 1j].astype(np.float32); x = x * (1 - .34 * np.clip((xx * xx * .55 + yy * yy * .75) - .25, 0, 1) ** 1.3)[..., None]
    x0 = x.copy()
    # flash on the cuts: strong only on the drops, soft elsewhere
    amp = {0: 0, 13: .92, 45: .9, 21: .35, 41: .35, 49: .3, 53: .35, 65: .3, 72: .12, 78: .15, 84: .2}.get(last, .10 if Q else .16); k = amp * math.exp(-(4 if amp > .8 else 6) * since); x = x * (1 + 2.6 * k) + np.float32([1, .84, .58]) * .30 * k * k; x = np.where(x > .8, .8 + .2 * np.tanh((x - .8) / .2), x)
    for d0, d1 in ((12.6, 13), (44.4, 45)):                 # dark just before the drops
        if d0 < b < d1: x = x * (1 - .93 * ((b - d0) / (d1 - d0)) ** 1.5)
    # impact look: three frames of black, crimson and gold on the biggest hits
    for ib, w in IMPACT.items():
        t = (b - ib) * BEAT * FPS
        if 1.5 <= t < 5.5:
            w = w * (1 if t < 3.5 else .5); l = (x0.clip(0, 1) @ np.float32([.4, .5, .1])); l = l * min(1, .74 / float(np.percentile(l[::8, ::8], 88))); l = np.clip((l - .30) * 1.9, 0, 1)[..., None]; D = np.float32([.03, .0, .02]) * (1 - l) + l * (np.float32([.95, .08, .05]) * (1 - l) + np.float32([1, .86, .45]) * l) * 1.15; x = x * (1 - .85 * w) + D * .85 * w
    x += np.random.default_rng(f).normal(0, .010, (H, W, 1)).astype(np.float32)
    T, SH = caption(b); x = x * (1 - .78 * SH[..., None]); x = x * (1 - T[..., 3:]) + T[..., :3] * T[..., 3:]
    if b > 90.6: x = x * max(0, 1 - ((b - 90.6) / 1.4)) ** 1.3
    cv2.imwrite(f'{out}/g{f:04d}.png', (x.clip(0, 1) * 255 + .5).astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])

def mean(p): return float(cv2.resize(cv2.imread(p), (54, 96), interpolation=cv2.INTER_AREA).mean())
STEADY = ('clash', 'whip', 'burst', 'run')
def steady(L, tmp):
    """explosions light the whole picture several times a second: hold the overall brightness steadier in those shots"""
    from concurrent.futures import ThreadPoolExecutor
    out = []
    for S in STEADY:
        q = [(p, f) for p, f in L if p and shot(f / BEAT / FPS + 1e-4)[2] == S]
        if not q: continue
        with ThreadPoolExecutor(8) as ex: m = np.array(list(ex.map(lambda t: mean(t[0]), q)))
        n = len(m); K = np.exp(-((np.arange(n)[:, None] - np.arange(n)) / 12.) ** 2); sm = K @ m / K.sum(1); g = np.clip((sm / m) ** .7, .6, 1.4); out += [[f, v] for (p, f), v in zip(q, g)]
    np.save(tmp + '/gain.npy', np.array(out))

def frames(root):
    """film frame -> picture on disk"""
    out = []; F = BEAT * FPS
    for f in range(int(END * F)):
        a, z, S, l0 = shot((f + 1e-3) / F); g = round((f / F - a + l0) * F); d = f'{root}/{S}/f%04d.png'; out.append((next((d % (g + k) for k in (0, -1, 1, -2, 2) if os.path.exists(d % (g + k))), None), f))
    return out

if __name__ == '__main__':
    fr, wav, st, mp4 = sys.argv[1:5]; pick = [int(q) for q in sys.argv[5:]]; tmp = fr.rstrip('/') + '_graded'; os.makedirs(tmp, exist_ok=True); L = frames(fr); miss = sorted({shot(f / BEAT / FPS + 1e-4)[2] for p, f in L if not p})
    if miss: print('MISSING frames in', miss)
    steady(L, tmp)
    if pick: L = [q for q in L if q[1] in pick]
    elif miss: sys.exit(1)
    with ProcessPoolExecutor(9) as e: list(e.map(one, [(p, f, tmp) for p, f in L if p], chunksize=4))
    if mp4 != '-':
        n = len(L); D = n / FPS
        subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-v', 'error', '-y', '-framerate', '30', '-start_number', '0', '-i', tmp + '/g%04d.png', '-ss', st, '-t', str(D), '-i', wav, '-af', f'afade=t=in:d=0.03,afade=t=out:st={D - 1}:d=1', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv', '-c:v', 'libx264', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', mp4], check=True)
    print('finished', len(L), 'frames')
