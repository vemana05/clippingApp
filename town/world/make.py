"""Turns shots + voice into a finished video.   python town/world/make.py <out.mp4> <seconds or 0> <WxH> <samples>
Draws several shots at once; frames already drawn are kept, so a changed shot is the only one redrawn (delete its folder)."""
import json, os, subprocess, sys, time, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
W = ROOT / "output/town/shower"
FF, FPS, R = str(ROOT / ".bin/ffmpeg"), 30, 24000
FONT = ROOT / "town/world/fonts/Montserrat-900.ttf"
os.environ["PATH"] += ":/Applications/Blender.app/Contents/MacOS"      # Blender from blender.org, when it is not a command yet
out, limit, res, samples = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
T = json.loads((W / "timing.json").read_text())
L = T["lines"]
# (scene, line where it starts, sentence of that line or a word in it, seconds to add)
SHOTS = [("hook", 0, 0), ("hook2", 1, 0), ("hook3", 2, 0), ("classroom", 3, 0), ("classroom2", 3, 1), ("mayor", 4, 0), ("mayor2", 4, 1), ("office", 5, 0),
         ("office2", 5, 1), ("babymud", 6, 0), ("babyshower", 6, "took"), ("baby", 6, "bought"), ("baby2", 6, 1), ("cents", 7, 0), ("benny2", 7, 3),
         ("centsclose", 8, 0), ("mushclose", 8, 1), ("hook", 9, 0), ("hook2", 9, 0, 1.0), ("classroom", 9, 0, 2.0), ("mayor", 9, 0, 3.0), ("bed", 10, 0), ("birds", 11, 0),
         ("skunks", 11, 1), ("dry", 12, 0), ("mayordry", 13, 0), ("nickel", 13, 1), ("coupon", 14, 0), ("panic", 15, 0), ("teach", 15, 1), ("babylook", 16, 0),
         ("idea", 17, 0), ("dry2", 18, 0), ("dirt", 19, 0), ("clean", 20, 0), ("stare", 21, 0), ("carry", 22, 0), ("carry2", 22, 1), ("handle", 23, 0), ("drop", 23, 1),
         ("rumble", 24, 0), ("burst", 25, 0), ("boom", 26, 0), ("rain", 26, 1), ("school", 27, 0), ("moon", 27, 1), ("mansion", 27, 2), ("hug", 28, 0), ("hug2", 28, 1),
         ("waterbill", 29, 0), ("final", 30, 0, -.45), ("final2", 30, "eleven")]


def when(l, s, add=0):
    ln = L[l]
    if isinstance(s, str): return next(w[0] for w in ln["words"] if w[2].startswith(s)) + add
    return (ln["sents"][s]["t0"] if ln["sents"] else ln["t0"]) + add


T["seconds"] += .8                                               # hold the last picture
starts = [when(*x[1:]) for x in SHOTS]
total = limit or T["seconds"]
shots = [(n, round(a * FPS), round(min(b, total) * FPS)) for (n, *_), a, b in zip(SHOTS, starts, starts[1:] + [T["seconds"]]) if a < total]
if "--list" in sys.argv:
    print(*[(n, round((b - a) / FPS, 2)) for n, a, b in shots]); sys.exit()


def draw(s):
    n, a, b = s
    d = W / f"frames_{res}" / f"{a:05d}_{n}"
    d.mkdir(parents=True, exist_ok=True)
    if len(list(d.glob("f*.jpg"))) < b - a:
        p = subprocess.run(["blender", "-b", "--python", str(ROOT / "town/world/shower_town.py"), "--", n, str(d), "--res", res, "--samples", samples,
                            "--day", "--anim", "0", str((b - a) / FPS), str(FPS), str((b - a) / FPS)], capture_output=True, text=True,
                           env=dict(os.environ, TOWN_FONT=FONT.name))
        got = [x for x in p.stdout.splitlines() if x.startswith("RENDERED")]
        print(got[0] if got else (p.stdout + p.stderr)[-1500:], flush=True)
    return d


t = time.time()
with ThreadPoolExecutor(3) as ex:
    dirs = list(ex.map(draw, shots))
print(f"drawing took {time.time() - t:.0f}s")
# one word at a time; long words get more time
words = [(w[0], w[1], w[2].strip('.,!?"')) for ln in L for w in ln.get("words", [])]
words = [(a, max(a + .08, min(b + .25, n[0])), w) for (a, b, w), n in zip(words, words[1:] + [(1e9,)])]
q0, c0 = L[9]["t0"], L[25]["t0"]
for r_ in (0, 2):
    words += [(q0 + r_ + k * .33, q0 + r_ + k * .33 + .31, "SCRUB") for k in range(3)] + [(q0 + r_ + 1.0, q0 + r_ + 1.95, "CHA-CHING!")]
words.append((c0, c0 + 1.4, "CHA-CHING!"))
w, h = map(int, res.split("x"))
enc = subprocess.Popen([FF, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", res, "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17",
                        "-pix_fmt", "yuv420p", str(W / "silent.mp4")], stdin=subprocess.PIPE)
for (n, a, b), d in zip(shots, dirs):
    for k in range(b - a):
        im = Image.open(d / f"f{k:05d}.jpg").convert("RGB")
        now = (a + k) / FPS
        cur = next((x for x in words if x[0] <= now < x[1]), None)
        if cur:
            pop = min(1, .72 + (now - cur[0]) * 3.5)
            f = ImageFont.truetype(str(FONT), int(w * .098 * pop))
            ImageDraw.Draw(im).text((w / 2, h * .72), cur[2], font=f, fill="#e6ff1f", anchor="mm", stroke_width=max(2, int(w * .011)), stroke_fill="#0c0c10")
        enc.stdin.write(im.tobytes())
enc.stdin.close(); enc.wait()
# sound
g, N = np.random.default_rng(1), int(shots[-1][2] / FPS * R)
def tone(d): return np.arange(int(R * d)) / R
mix, music = np.zeros(N + 4 * R), np.zeros(N + 4 * R)
def put(x, t, vol=1.0, to=None):
    i = int(t * R); to = mix if to is None else to
    if 0 <= i < N: x = x[:len(to) - i]; to[i:i + len(x)] += x * vol
def smooth(x, k): return np.convolve(x, np.ones(k) / k, "same")
def ching():
    x = tone(1.1); y = sum(np.sin(2 * np.pi * q * x) * np.exp(-x * e) for q, e in ((2093, 7), (2637, 6), (3136, 8), (4186, 10)))
    y2 = np.zeros_like(y); k = int(.09 * R); y2[k:] = y[:-k]
    return (y * .5 + y2) * .06 + g.normal(0, 1, len(x)) * np.exp(-x * 60) * .1
def scrub():
    x = tone(.28); return (lambda n: n - smooth(n, 9))(g.normal(0, 1, len(x))) * np.sin(np.pi * x / .28) ** 2 * (1 + .6 * np.sin(2 * np.pi * 34 * x)) * .11
def pop(q=1450):
    x = tone(.16); return (np.sin(2 * np.pi * q * x) + .6 * np.sin(2 * np.pi * q * 2.76 * x)) * np.exp(-x * 32) * .035
def boomsfx():
    x = tone(1.6); return np.sin(2 * np.pi * (70 * x - 14 * x ** 2)) * np.exp(-x * 2.6) * .5 + smooth(g.normal(0, 1, len(x)), 14) * np.exp(-x * 3.2) * .7
def whoosh(d=.35):
    x = tone(d); return smooth(g.normal(0, 1, len(x)), 6) * np.sin(np.pi * x / d) ** 2 * .13
def pluck(f, d=.42, v=.05):
    x = tone(d); return (np.sin(2 * np.pi * f * x) + .45 * np.sin(4 * np.pi * f * x) + .2 * np.sin(6 * np.pi * f * x)) * np.exp(-x * 8) * v * np.minimum(1, x * 400)
with wave.open(str(W / "voice.wav")) as f:
    voice = np.frombuffer(f.readframes(f.getnframes()), np.int16) / 32768
put(voice, 0)
at = lambda l, s=0, add=0: when(l, s, add)
WET = ("hook", "hook2", "hook3", "classroom", "classroom2", "mayor", "mayor2", "office", "office2", "babyshower")
for n, a, b in shots:
    if n in WET + ("dry", "dry2", "mayordry", "nickel", "coupon"):
        x = smooth(g.normal(0, 1, int((b - a) / FPS * R)), 5); put(x * np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / 900), a / FPS, .035)
    if n in WET + ("dirt",):
        for k in range(int((b - a) / FPS / .21)): put(pop(1450 * 2 ** (g.integers(0, 8) / 12)), a / FPS + k * .21)
if limit == 0:
    for t_ in (at(0, 0, 1.9), at(3, 1, .8), at(6, "bought", .2)): put(ching(), t_, .8)
    for r_ in (0, 2):
        for k in range(3): put(scrub(), q0 + r_ + k * .33)
        put(ching(), q0 + r_ + 1.0, 1.5)
    put(whoosh(), at(6)); put(smooth(g.normal(0, 1, int(.4 * R)), 20) * np.exp(-tone(.4) * 9), at(6, 0, .15), .9)       # splat
    for k in range(7): put(pluck(2300 + 500 * (k % 2), .09, .05), at(11, 0, .1 + k * .17))                               # birds
    put(pluck(3000, 1.0, .09), at(13, 1, .33)); put(pluck(3000, .5, .05), at(13, 1, .62))                                # nickel
    for k in range(5): put(whoosh(.25), at(15, 0, k * .22), .7)
    put(pluck(1760, .8, .08), at(17, 0, .25)); put(pluck(2217, .9, .08), at(17, 0, .33))                                # idea
    for k in range(5): put(pluck(2637 * 2 ** (k * 2 / 12), .5, .025), at(20, 0, .1 + k * .13))                           # sparkle
    x = tone(1.8); put(np.sin(2 * np.pi * 55 * x) * np.minimum(1, x * 2) * np.exp(-np.maximum(0, x - 1.3) * 6), at(21), .16)
    for k in range(6): put(boomsfx()[:int(.2 * R)], at(22, 0, k * .36), .35)                                             # marching
    x = tone(.6); put(np.sin(2 * np.pi * (300 + 160 * np.sin(2 * np.pi * 5 * x)) * x) * .03 + smooth(g.normal(0, 1, len(x)), 3) * .02, at(23, 0, .1))
    x = tone(.18); put(np.sin(2 * np.pi * (900 * x + 3800 * x ** 2)) * np.exp(-x * 22) * .3, at(23, 1, (at(24) - at(23, 1)) * .62))   # drip
    d = L[24]["t1"] - L[24]["t0"]; x = tone(d); u = np.clip((x / d - .3) / .7, 0, 1)                                      # nothing... then the pipes shake
    put((np.sin(2 * np.pi * 48 * x) * .3 + smooth(g.normal(0, 1, len(x)), 10) * .5 * (np.sin(2 * np.pi * 15 * x) > 0)) * u ** 2, L[24]["t0"])
    put(ching(), c0, 2.6); put(ching(), c0 + .12, 1.8); put(boomsfx(), at(26), .75)
    for k in range(18): put(pop(1300 * 2 ** (g.integers(0, 10) / 12)), c0 + .2 + k * .07, 1.3)
    for s_ in range(3): put(ching(), at(27, s_, .45), .8)
    for k, f_ in enumerate((311, 294, 277, 262)): put(pluck(f_, .7 if k < 3 else 1.3, .12), at(29, 0, .85 + k * .17))   # wah wah wah
    # music: a bouncy plucked loop; it cuts out when the drop lands and comes back with the money
    beat = 60 / 124; ch = ((262, 330, 392, 131), (220, 262, 330, 110), (175, 220, 262, 87.3), (196, 247, 294, 98))
    def play(t0_, t1_, vol):
        k = 0
        while t0_ + k * beat / 2 < t1_:
            c, t_ = ch[k // 8 % 4], t0_ + k * beat / 2
            if k % 4 == 0: put(pluck(c[3], .5, .16), t_, vol, music)
            put(pluck(c[(0, 2, 1, 2, 0, 1, 2, 1)[k % 8]] * 2, .3, .055), t_, vol, music)
            if k % 2: put(g.normal(0, 1, int(.03 * R)) * np.exp(-tone(.03) * 120) * .035, t_, vol, music)
            k += 1
    play(0, at(12), .8); play(at(12), at(23), .5); play(at(26), at(29), 1.0)
    cut = int(at(23, 1, (at(24) - at(23, 1)) * .62) * R); music[int(at(23) * R):int(at(26) * R)] = 0
e = np.convolve(np.abs(mix[:N]), np.ones(2400) / 2400, "same"); mix[:N] += music[:N] * (1 - .35 * np.clip(e / .08, 0, 1))
mix = np.tanh(mix * 1.05)
with wave.open(str(W / "mix.wav"), "wb") as f:
    f.setparams((1, 2, R, 0, "NONE", "")); f.writeframes((np.clip(mix[:N], -1, 1) * 32767).astype("<i2").tobytes())
subprocess.run([FF, "-loglevel", "error", "-y", "-i", str(W / "silent.mp4"), "-i", str(W / "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-shortest", out], check=True)
print("done", out, f"{N / R:.1f}s")
