"""full film: puts the shots in order, then captions, glow, sun rays, colour and beat hits -> final video.  finish_film.py <frames dir with one folder per shot> <song wav> <song start of beat 0> <out.mp4>"""
import sys, os, glob, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); BEAT = .534182; FPS = 30; W, H = 1080, 1920
WHITE, GOLD, RED = (255, 255, 255), (255, 206, 92), (255, 74, 74)
# (film beat from, to, shot, beat inside the shot)
EDIT = [(0, 3, 'K', 6), (3, 7, 'young', 0), (7, 11, 'army', 0), (11, 13, 'tent', 0), (13, 15, 'claw', 2), (15, 17, 'slash', 0), (17, 19, 'walk', 2), (19, 22, 'gate', 0), (22, 25, 'dance', 4), (25, 29, 'raid', 0),
        (29, 31, 'A', 0), (31, 33, 'B', 2), (33, 35, 'C', 4), (35, 39, 'hide', 5), (39, 42, 'bed', 1), (42, 44, 'ridge', 2), (44, 47, 'lost', 1), (47, 55, 'duel', 0), (55, 59, 'forts', 0), (59, 61, 'sea', 0), (61, 63, 'prow', 2),
        (63, 65, 'F', 11), (65, 67, 'I', 13), (67, 71, 'back', 0), (71, 75, 'front', 4), (75, 79, 'below', 8), (79, 85, 'slow', 12), (85, 95, 'G', 15)]
CUTS = [e[0] for e in EDIT]; END = 95; GREY = (228, 228, 236)
QUIET = [(0, 12), (45, 47), (79, 95)]                       # no shake here
BIG = {15: 1.0, 47: 1.0, 63: .6, 71: .6}                    # the drops
NIGHT = {'K', 'army', 'tent', 'claw', 'slash', 'walk', 'gate', 'dance', 'A', 'B', 'C', 'D', 'bed', 'raid', 'hide', 'ridge', 'lost', 'duel'}
CAPS = [(0, 3, .80, [(0, 'THE STORY GOES', 46, GREY), (0, 'HE ESCAPED AN EMPEROR', 84, WHITE), (1, 'IN A BASKET OF SWEETS.', 96, GOLD)]),
        (3, 7, .80, [(3, '20 YEARS EARLIER', 60, GREY), (3, 'AT 16, HE TOOK', 92, WHITE), (5, 'HIS FIRST FORT.', 124, GOLD)]),
        (7, 11, .80, [(7, '1659', 50, GREY), (7, 'A GENERAL CAME FOR HIM', 82, WHITE), (9, 'WITH AN ARMY.', 124, RED)]),
        (11, 13, .82, [(11, 'THEY AGREED TO', 80, WHITE), (12, 'MEET.', 136, WHITE)]), (13, 15, .81, [(13, 'HE CAME', 84, WHITE), (14, 'READY.', 140, GOLD)]),
        (15, 17, .81, [(15, 'TIGER CLAWS.', 150, RED)]), (17, 19, .83, [(17, 'ONLY ONE', 92, WHITE), (18, 'WALKED OUT.', 130, GOLD)]),
        (19, 22, .80, [(19, 'PUNE · 1663', 46, GREY), (19, 'ANOTHER GENERAL', 92, WHITE), (20, 'TOOK HIS HOME.', 124, RED)]),
        (22, 25, .82, [(22, 'SO HE SNUCK IN AS', 84, WHITE), (23, 'A WEDDING GUEST.', 116, GOLD)]), (25, 27, .82, [(25, 'THAT NIGHT,', 88, WHITE), (26, 'HE ATTACKED.', 136, RED)]), (27, 29, .82, [(27, 'THE GENERAL', 92, WHITE), (28, 'RAN.', 170, GOLD)]),
        (29, 31, .775, [(29, 'AGRA · 1666', 46, GREY), (29, 'THEN THE EMPEROR', 88, WHITE), (30, 'LOCKED HIM UP.', 116, RED)]), (31, 33, .74, [(31, 'SO HE', 92, WHITE), (32, 'PLAYED SICK.', 132, GOLD)]),
        (33, 35, .77, [(33, 'AND SENT OUT SWEETS', 82, WHITE), (34, 'EVERY DAY.', 128, GOLD)]), (35, 37, .79, [(35, 'WHEN THE GUARDS', 86, WHITE), (36, 'STOPPED CHECKING,', 104, WHITE)]), (37, 39, .79, [(37, 'HE HID', 92, WHITE), (38, 'INSIDE.', 150, GOLD)]),
        (39, 42, .82, [(39, 'BY THE TIME THEY LOOKED,', 78, WHITE), (40, 'HE WAS GONE.', 140, GOLD)]), (42, 44, .81, [(42, 'HE MADE IT', 92, WHITE), (43, 'HOME.', 160, GOLD)]),
        (44, 47, .80, [(44, 'BUT THE EMPEROR STILL HAD', 76, WHITE), (45, '23 OF HIS FORTS.', 118, RED)]), (47, 55, .84, [(47, 'SO HE TOOK', 96, WHITE), (49, 'THEM BACK.', 150, GOLD)]),
        (55, 59, .80, [(55, 'FORT', 120, WHITE), (56, 'AFTER FORT', 120, WHITE), (57, 'AFTER FORT.', 132, GOLD)]), (59, 63, .82, [(59, 'THEN HE BUILT', 92, WHITE), (61, 'A NAVY.', 156, GOLD)]),
        (63, 67, .77, [(63, 'RAIGAD · 1674', 46, GREY), (63, 'HE WAS CROWNED', 92, WHITE), (64, 'KING.', 172, GOLD)]),
        (67, 71, .82, [(67, 'HE CALLED IT', 84, WHITE), (69, 'SWARAJYA.', 164, GOLD)]), (71, 75, .83, [(71, 'SELF-RULE.', 168, GOLD)]),
        (75, 79, .85, [(75, 'HIS PEOPLE CHANTED', 88, WHITE), (77, 'HIS NAME.', 144, GOLD)]), (79, 85, .83, [(79, '350 YEARS LATER,', 92, WHITE), (82, 'THEY STILL DO.', 128, GOLD)]),
        (87, 95, .79, [(87, 'HIS NAME WAS', 80, WHITE), (89, 'CHHATRAPATI', 124, GOLD), (90, 'SHIVAJI MAHARAJ', 124, GOLD)])]
RAYS = {'F': None, 'G': (.66, .46), 'back': (.60, .18), 'front': (.80, .55), 'below': (.72, .74), 'slow': (.62, .40), 'young': (.42, .60), 'sea': (.85, .55), 'forts': (.58, .25), 'ridge': (.56, .38)}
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
        hs = [s * 1.16 for _, _, s, _ in lines]; y0 = min(y, .735) * H - sum(hs) / 2
        for (bt, tx, s, c), h in zip(lines, hs):
            t = b - bt + (.3 if b < 1 and bt == 0 else .06) * 1
            if t > 0:
                k = min(1, t / .28); e = 1 - (1 - k) ** 3; sc = 1 + .35 * (1 - e) + (.035 * math.exp(-6 * (b % 1)) if c != WHITE and b < 79 else 0); f = font(max(8, int(s * sc))); w = f.getlength(tx)
                T = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(T); p = (W / 2 - w / 2, y0 + h / 2); d.text(p, tx, font=f, fill=c + (int(255 * e),), anchor='lm'); ImageDraw.Draw(SH).text(p, tx, font=f, fill=int(235 * e), anchor='lm', stroke_width=9)
                if k < 1: T = T.filter(ImageFilter.GaussianBlur((1 - e) * 10))
                L = Image.alpha_composite(L, T)
            y0 += h
    return np.asarray(L, np.float32) / 255, np.asarray(SH.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255

def one(a):
    p, f, out = a; b = f / (BEAT * FPS); e = shot(b + 1e-4); S = e[2]; x = cv2.imread(p)[:, :, ::-1].astype(np.float32) / 255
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
    if left < .16 and not quiet(e[1] - .01) and e[1] < 95: x = zoomblur(x, .16 * (1 - left / .16), .5, .45)
    # three glowing claw marks on the drop
    if 15.05 <= b < 16.3:
        t = (b - 15.05); g_ = np.zeros((H, W), np.float32); a_ = math.exp(-3.2 * t); n = min(1, t / .16)
        for i in range(4):
            u = np.linspace(0, n, 40); X = W * (.98 - .92 * u) + (i - 1.5) * 105; Y = H * (.16 + .50 * u) + (i - 1.5) * 66 + 60 * np.sin(np.pi * u)
            nrm = np.array([.69, .72]); w_ = 24 * np.sin(np.pi * np.clip(u / max(n, .01), 0, 1)) * (.35 + .65 * a_); P = np.r_[np.c_[X + nrm[0] * w_, Y + nrm[1] * w_], np.c_[X - nrm[0] * w_, Y - nrm[1] * w_][::-1]].astype(np.int32); cv2.fillPoly(g_, [P], 1.0, cv2.LINE_AA)
        x = x + (cv2.GaussianBlur(g_, (0, 0), 22)[..., None] * np.float32([1.5, .42, .08]) + cv2.GaussianBlur(g_, (0, 0), 2)[..., None] * np.float32([1.3, 1.1, .8])) * a_
    # warm light leak drifting over the bright scenes
    if S in ('back', 'front', 'below', 'forts', 'prow', 'sea'):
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
    amp = {0: 0, 15: .92, 47: .92, 63: .60, 71: .45, 55: .35, 79: .30, 85: .25}.get(last, .10 if Q else .16); k = amp * math.exp(-(4 if amp > .8 else 6) * since); x = x * (1 + 2.6 * k) + np.float32([1, .84, .58]) * .30 * k * k; x = np.where(x > .8, .8 + .2 * np.tanh((x - .8) / .2), x)
    for d0, d1 in ((14.55, 15), (45.9, 47)):                 # dark just before the drops
        if d0 < b < d1: x = x * (1 - .93 * ((b - d0) / (d1 - d0)) ** 1.5)
    x += np.random.default_rng(f).normal(0, .010, (H, W, 1)).astype(np.float32)
    T, SH = caption(b); x = x * (1 - .78 * SH[..., None]); x = x * (1 - T[..., 3:]) + T[..., :3] * T[..., 3:]
    if b > 93.4: x = x * max(0, 1 - ((b - 93.4) / 1.5)) ** 1.3
    cv2.imwrite(f'{out}/g{f:04d}.png', (x.clip(0, 1) * 255 + .5).astype(np.uint8)[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])

def frames(root):
    """film frame -> picture on disk"""
    out = []; F = BEAT * FPS
    for f in range(int(END * F)):
        a, z, S, l0 = shot((f + 1e-3) / F); g = round((f / F - a + l0) * F); d = f'{root}/{S}/f%04d.png'; out.append((next((d % (g + k) for k in (0, -1, 1, -2, 2) if os.path.exists(d % (g + k))), None), f))
    return out

if __name__ == '__main__':
    fr, wav, st, mp4 = sys.argv[1:5]; pick = [int(q) for q in sys.argv[5:]]; tmp = fr.rstrip('/') + '_graded'; os.makedirs(tmp, exist_ok=True); L = frames(fr); miss = sorted({shot(f / BEAT / FPS + 1e-4)[2] for p, f in L if not p})
    if miss: print('MISSING frames in', miss)
    if pick: L = [q for q in L if q[1] in pick]
    elif miss: sys.exit(1)
    with ProcessPoolExecutor(9) as e: list(e.map(one, [(p, f, tmp) for p, f in L if p], chunksize=4))
    if mp4 != '-':
        n = len(L); D = n / FPS
        subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-v', 'error', '-y', '-framerate', '30', '-start_number', '0', '-i', tmp + '/g%04d.png', '-ss', st, '-t', str(D), '-i', wav, '-af', f'afade=t=in:d=0.03,afade=t=out:st={D - 1}:d=1', '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', mp4], check=True)
    print('finished', len(L), 'frames')
