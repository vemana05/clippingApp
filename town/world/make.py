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
FONT = ROOT / ".bin/town_kit/assets/fonts/Montserrat-900.ttf"
out, limit, res, samples = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
T = json.loads((W / "timing.json").read_text())
L = T["lines"]
# (scene, line where it starts, sentence of that line)
SHOTS = [("hook", 0, 0), ("hook2", 1, 0), ("hook3", 2, 0), ("classroom", 3, 0), ("classroom2", 3, 1), ("mayor", 4, 0)]
starts = [L[l]["sents"][s]["t0"] if L[l]["sents"] else L[l]["t0"] for _, l, s in SHOTS]
total = limit or T["seconds"]
shots = [(n, round(a * FPS), round(min(b, total) * FPS)) for (n, _, _), a, b in zip(SHOTS, starts, starts[1:] + [T["seconds"]]) if a < total]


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
words = []
for ln in L:
    for s in ln["sents"]:
        ws = s["text"].split(); wt = np.cumsum([0] + [len(w) + 2 + 3 * (w[-1] in ",.!?") for w in ws]); wt = wt / wt[-1]
        words += [(s["t0"] + (s["t1"] - s["t0"]) * wt[i], s["t0"] + (s["t1"] - s["t0"]) * wt[i + 1], w.strip('.,!?"')) for i, w in enumerate(ws)]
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
# sound: voice, a soft shower, a cash-register ring on money moments
with wave.open(str(W / "voice.wav")) as f:
    voice = np.frombuffer(f.readframes(f.getnframes()), np.int16) / 32768
N = int(shots[-1][2] / FPS * R)
mix = np.zeros(N + 2 * R); v = voice[:N]; mix[:len(v)] += v
g = np.random.default_rng(1)
hiss = np.convolve(g.normal(0, 1, N), np.ones(5) / 5, "same"); mix[:N] += hiss * .022
def ching():
    x = np.arange(int(R * .9)) / R
    y = sum(np.sin(2 * np.pi * q * x) * np.exp(-x * e) for q, e in ((2093, 7), (2637, 6), (3136, 8), (4186, 10)))
    y2 = np.zeros_like(y); k = int(.09 * R); y2[k:] = y[:-k]
    return (y * .5 + y2) * .05 + g.normal(0, 1, len(x)) * np.exp(-x * 60) * .1
for l, s in ((0, 0), (1, 0), (3, 1)):
    i = int((L[l]["sents"][s]["t1"] - .1) * R); c = ching()
    if i < N: mix[i:i + len(c)] += c
with wave.open(str(W / "mix.wav"), "wb") as f:
    f.setparams((1, 2, R, 0, "NONE", "")); f.writeframes((np.clip(mix[:N], -1, 1) * 32767).astype("<i2").tobytes())
subprocess.run([FF, "-loglevel", "error", "-y", "-i", str(W / "silent.mp4"), "-i", str(W / "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-shortest", out], check=True)
print("done", out, f"{N / R:.1f}s")
