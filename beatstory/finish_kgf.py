"""full film: puts the shots in order, then captions, glow, sun rays, colour and beat hits -> final video.  finish_film.py <frames dir with one folder per shot> <song wav> <song start of beat 0> <out.mp4>"""
import sys, os, glob, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); BEAT = 60 / 98.25; FPS = 30; W, H = 1080, 1920
WHITE, GOLD, RED = (255, 255, 255), (255, 206, 92), (255, 74, 74)
# (film beat from, to, shot, beat inside the shot)
EDIT = [(a, z, n, a) for a, z, n in ((0, 4, 'mom'), (4, 8, 'boy'), (8, 13, 'street'), (13, 17, 'dock'), (17, 21, 'offer'), (21, 25, 'garuda'), (25, 29, 'dig'), (29, 33, 'chain'), (33, 35, 'mother'), (35, 37, 'snap'), (37, 42, 'fight'), (42, 45, 'ritual'), (45, 49, 'kill'), (49, 53, 'king'), (53, 57, 'gold'),
        (57, 59, 'bar'), (59, 62, 'gun'), (62, 65, 'station'), (65, 68, 'adheera'), (68, 74, 'duel'), (74, 78, 'navy'), (78, 84, 'ship'), (84, 92, 'sink'))]
CUTS = [e[0] for e in EDIT]; END = 92; GREY = (228, 228, 236)
QUIET = [(0, 12.99), (33, 36), (44, 45), (78, 92)]
BIG = {13: 1.0, 45: 1.0, 37: .5, 62: .5, 74: .5, 75: .5, 76: .5, 77: .5}
NIGHT = {e[2] for e in EDIT} - {'dock', 'ship', 'navy', 'sink'}
CAPS = [(0, 4, .74, [(0, 'HIS DYING MOTHER', 92, WHITE), (2, 'ASKED FOR ONE PROMISE.', 92, GOLD)]), (4, 8, .74, [(4, 'BECOME RICH.', 116, WHITE), (6, 'BECOME POWERFUL.', 116, GOLD)]),
        (8, 13, .74, [(8, 'SO AT 10, HE STARTED', 86, WHITE), (10, 'SMUGGLING GOLD.', 124, GOLD)]), (13, 17, .74, [(13, 'HE GREW UP AND RAN', 88, WHITE), (14, 'ALL THE GOLD IN BOMBAY.', 96, GOLD)]),
        (17, 21, .74, [(17, 'HIS BOSSES MADE AN OFFER:', 74, WHITE), (18, 'KILL ONE MAN,', 116, RED), (19, 'GET THE WHOLE CITY.', 100, GOLD)]), (21, 25, .74, [(21, 'THE MAN WAS', 80, WHITE), (22, 'GARUDA.', 176, RED)]),
        (25, 29, .74, [(25, 'HE RAN A SECRET GOLD MINE', 78, WHITE), (27, 'BUILT ON SLAVES.', 120, RED)]), (29, 33, .74, [(29, 'NOBODY COULD GET CLOSE.', 78, WHITE), (31, 'SO ROCKY GOT CAUGHT', 90, WHITE), (32, 'ON PURPOSE.', 136, GOLD)]),
        (33, 35, .74, [(33, 'THEN GUARDS KILLED', 84, WHITE), (34, 'A MOTHER AND CHILD.', 100, RED)]), (35, 37, .76, [(35, 'AND ROCKY', 88, WHITE), (36, 'SNAPPED.', 160, RED)]), (37, 42, .77, [(37, '1 MAN.', 150, GOLD), (39, '23 GUARDS.', 150, RED)]),
        (42, 45, .76, [(42, "AT GARUDA'S CEREMONY,", 80, WHITE), (43, 'ROCKY WAS WAITING.', 100, GOLD)]), (45, 49, .77, [(45, 'HE KILLED GARUDA', 96, RED), (47, 'IN FRONT OF EVERYONE.', 90, WHITE)]),
        (49, 53, .77, [(49, 'THE SLAVES MADE HIM', 84, WHITE), (50, 'THEIR LEADER.', 134, GOLD)]), (53, 57, .77, [(53, 'AND THE GOLD', 90, WHITE), (54, 'WAS HIS.', 160, GOLD)]), (57, 59, .76, [(57, 'WHEN POLICE TOOK', 86, WHITE), (58, 'ONE GOLD BAR,', 120, GOLD)]),
        (59, 62, .77, [(59, 'HE BROUGHT', 90, WHITE), (60, 'A MACHINE GUN.', 124, RED)]), (62, 65, .77, [(62, 'NO MORE', 100, WHITE), (63, 'POLICE STATION.', 122, RED)]),
        (65, 68, .77, [(65, "GARUDA'S UNCLE CAME", 84, WHITE), (66, 'FOR REVENGE.', 138, RED)]), (68, 74, .77, [(68, 'HE LOST', 110, WHITE), (70, 'TOO.', 180, GOLD)]), (74, 78, .75, [(74, 'SO THE GOVERNMENT SENT', 80, WHITE), (76, 'THE NAVY.', 156, RED)]),
        (78, 84, .76, [(78, "ROCKY DIDN'T", 92, WHITE), (80, 'SURRENDER.', 150, GOLD)]), (84, 92, .77, [(84, 'HE SANK WITH ALL HIS GOLD.', 78, WHITE), (87.5, 'BUT HE KEPT', 100, WHITE), (89, 'HIS PROMISE.', 144, GOLD)])]
RAYS = {'dock': (.62, .60), 'garuda': (.5, .5), 'king': (.55, .42), 'gold': (.5, .42), 'navy': (.60, .55), 'ship': (.35, .5), 'sink': (.5, .0), 'chain': (.55, .45)}
def shot(b): return next(e for e in EDIT if e[0] <= b < e[1])
def quiet(b): return any(p <= b < q for p, q in QUIET)
def zoomblur(x, k, cx=.5, cy=.5):
    for i in range(4): z = 1 + k / 2 ** (i + 1); x = (x + cv2.warpAffine(x, np.float32([[z, 0, W * cx * (1 - z)], [0, z, H * cy * (1 - z)]]), (W, H), borderMode=cv2.BORDER_REFLECT)) * .5
    return x
_f = {}
def font(s):
    if s not in _f: _f[s] = ImageFont.truetype(HERE + '/fonts/Anton-Regular.ttf', s)
    return _f[s]

def caption(b):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); SH = Image.new('L', (W, H), 0)
    for a, z, y, lines in CAPS:
        if not a <= b < z: continue
        hs = [s * 1.16 for _, _, s, _ in lines]; y0 = min(y, .765 - .02 * (len(lines) > 2)) * H - sum(hs) / 2
        for (bt, tx, s, c), h in zip(lines, hs):
            t = b - bt + (.3 if b < 1 and bt == 0 else .06) * 1
            if t > 0:
                k = min(1, t / .28); e = 1 - (1 - k) ** 3; sc = 1 + .35 * (1 - e) + (.035 * math.exp(-6 * (b % 1)) if c != WHITE and b < 78 else 0); f = font(max(8, int(s * sc))); w = f.getlength(tx)
                T = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(T); p = (W / 2 - w / 2, y0 + h / 2); d.text(p, tx, font=f, fill=c + (int(255 * e),), anchor='lm'); ImageDraw.Draw(SH).text(p, tx, font=f, fill=int(235 * e), anchor='lm', stroke_width=9)
                if k < 1: T = T.filter(ImageFilter.GaussianBlur((1 - e) * 10))
                L = Image.alpha_composite(L, T)
            y0 += h
    return np.asarray(L, np.float32) / 255, np.asarray(SH.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255

def one(a):
    p, f, out = a; b = f / (BEAT * FPS); e = shot(b + 1e-4); S = e[2]; x = cv2.imread(p)[:, :, ::-1].astype(np.float32) / 255
    if S == 'dig': G = np.load(out + '/gain.npy'); x = x * float(G[G[:, 0] == f, 1][0])
    if x.shape[:2] != (H, W): x = cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC)
    ph = b % 1; hit = math.exp(-6 * ph); since = max(0, b - e[0]); Q = quiet(b); last = e[0]; dr = max([v * math.exp(-1.5 * (b - k)) for k, v in BIG.items() if b >= k] + [0])
    # beat hits: shake + zoom, colour split, blur rushing outward
    amp = 0 if Q else (.45 + .75 * dr) * (1.25 if int(b) % 4 == 3 else 1); h2 = math.exp(-5 * ph)
    if amp:
        q = 17 * amp * h2; z = 1.022 + .040 * amp * h2; r = math.radians(.75 * amp * h2 * math.sin(f * 2.3)); c, s_ = z * math.cos(r), z * math.sin(r); tx, ty = q * math.sin(f * 2.9), q * math.cos(f * 3.7)
        x = cv2.warpAffine(x, np.float32([[c, s_, W / 2 - c * W / 2 - s_ * H / 2 + tx], [-s_, c, H / 2 + s_ * W / 2 - c * H / 2 + ty]]), (W, H), borderMode=cv2.BORDER_REFLECT)
        if ph < .5: x = zoomblur(x, .075 * amp * math.exp(-9 * ph), .5, .42)
        k = 9 * amp * math.exp(-7 * ph)
        if k > .5: x = np.dstack([cv2.warpAffine(x[:, :, 0].copy(), np.float32([[1, 0, k], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT), x[:, :, 1], cv2.warpAffine(x[:, :, 2].copy(), np.float32([[1, 0, -k], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT)])
    # rush into the next shot in the last moments before a cut
    left = e[1] - b
    if left < .16 and not quiet(e[1] - .01) and e[1] < 92: x = zoomblur(x, .16 * (1 - left / .16), .5, .45)
    # warm light leak drifting over the bright scenes
    if S in ('dock', 'ship', 'king', 'gold'):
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
    # flash on the cuts: strong only on the drops, soft elsewhere
    amp = {0: 0, 13: .92, 45: .95, 37: .4, 49: .4, 62: .4, 74: .45, 78: .25, 84: .3}.get(last, .10 if Q else .16); k = amp * math.exp(-(4 if amp > .8 else 6) * since); x = x * (1 + 2.6 * k) + np.float32([1, .84, .58]) * .30 * k * k; x = np.where(x > .8, .8 + .2 * np.tanh((x - .8) / .2), x)
    for d0, d1 in ((12.6, 13), (43.95, 45)):                 # dark just before the drops
        if d0 < b < d1: x = x * (1 - .93 * ((b - d0) / (d1 - d0)) ** 1.5)
    x += np.random.default_rng(f).normal(0, .010, (H, W, 1)).astype(np.float32)
    T, SH = caption(b); x = x * (1 - .78 * SH[..., None]); x = x * (1 - T[..., 3:]) + T[..., :3] * T[..., 3:]
    if b > 90.6: x = x * max(0, 1 - ((b - 90.6) / 1.4)) ** 1.3
    cv2.imwrite(f'{out}/g{f:04d}.png', (x.clip(0, 1) * 255 + .5).astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])

def mean(p): return float(cv2.resize(cv2.imread(p), (54, 96), interpolation=cv2.INTER_AREA).mean())
def steady(L, tmp):
    """the mine sparks light the whole picture twice a beat: hold the overall brightness steady there"""
    q = [(p, f) for p, f in L if p and shot(f / BEAT / FPS + 1e-4)[2] == 'dig']; m = np.array([mean(p) for p, f in q]); n = len(m); K = np.exp(-((np.arange(n)[:, None] - np.arange(n)) / 12.) ** 2); sm = K @ m / K.sum(1); g = np.clip((sm / m) ** .75, .6, 1.4); np.save(tmp + '/gain.npy', np.array([[f, k] for (p, f), k in zip(q, g)]))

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
        subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-v', 'error', '-y', '-framerate', '30', '-start_number', '0', '-i', tmp + '/g%04d.png', '-ss', st, '-t', str(D), '-i', wav, '-af', f'afade=t=in:d=0.03,afade=t=out:st={D - 1}:d=1', '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', mp4], check=True)
    print('finished', len(L), 'frames')
