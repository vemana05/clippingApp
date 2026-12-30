"""what lies over the life film: thumb arrows and the 3-2-1 only while it explains itself, and eyelids that blink with the thumb"""
import math, numpy as np
GOLD = (255, 206, 92)
def U(b):
    """the thumb, the same curve as in the film: 1 = up (even beats), 0 = down (odd beats)"""
    n = math.floor(b + 1e-6); x = b - n; a = 1 - n % 2; q = min(1, max(0, (x - .46) / .54)) ** 2.0; return a + (1 - 2 * a) * q
def _lids(b, end=74):
    """how far the eyes are open: they blink WITH the thumb. Up = open, down = shut"""
    if b < 4 or 8 <= b < end - 2: return 1
    if b < 8: return U(b) * (1 if b < 5 or b >= 7 else .42)
    return U(b) if b < end - 1 else 0
def over(b, T, SH, font, W, H, end=74):
    from PIL import Image, ImageDraw, ImageFilter
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o = _lids(b, end)
    if o < .995:
        x = np.linspace(-1, 1, W, dtype=np.float32); y = np.arange(H, dtype=np.float32)[:, None]; c = (1 - x * x * .55); top = H * .5 - H * .74 * o * c; bot = H * .5 + H * .74 * o * c; s = 40 + 90 * o; A = np.clip(1 - np.minimum(y - top, bot - y) / s, 0, 1); A = A * A * (3 - 2 * A)
        a = 1 - (1 - T[..., 3]) * (1 - A) if 0 else A; T = np.dstack([T[..., :3] * (T[..., 3:] ) / np.maximum(T[..., 3:] + a[..., None] * (1 - T[..., 3:]), 1e-4), T[..., 3] + a * (1 - T[..., 3])])
    d = ImageDraw.Draw(L); n = math.floor(b + 1e-6); ph = b - n; hit = math.exp(-4.5 * ph); up = n % 2 == 0
    if -1 < b < 8.96:
        guide = True; X, Y0, g, s = (640, 1150, 262, 62) if guide else (985, 1090, 88, 34); base = .35 if guide else .22
        for k in (1, 0):
            on = (k == 1) == up; a = base + (1 - base) * hit * on; z = s * (1 + .35 * hit * on); y = Y0 - g if k else Y0 + g; q = -1 if k else 1
            pts = [(X - z, y - q * z * .45), (X, y + q * z * .45), (X + z, y - q * z * .45)]; d.line(pts, fill=GOLD + (int(255 * a),), width=int(z * .36), joint='curve'); [d.ellipse((px - z * .18, py - z * .18, px + z * .18, py + z * .18), fill=GOLD + (int(255 * a),)) for px, py in pts]
    if 2 <= b < 5: t = str(5 - n); f = font(int(250 * (1 + .30 * hit))); d.text((W / 2, H * .385), t, font=f, fill=GOLD + (int(255 * min(1, 1.25 - ph * .9)),), anchor='mm', stroke_width=10, stroke_fill=(20, 6, 8, int(200 * min(1, 1.25 - ph * .9))))
    A = np.asarray(L, np.float32) / 255; a = A[..., 3:]; b_ = T[..., 3:]; o_ = a + b_ * (1 - a); T = np.dstack([(A[..., :3] * a + T[..., :3] * b_ * (1 - a)) / np.maximum(o_, 1e-4), o_[..., 0]]); return T, SH
