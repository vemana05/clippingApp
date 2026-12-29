"""Shots + voice + real clips -> finished video.   python town/world/film.py <cut module> <out.mp4> <WxH> <samples> [--list]
A cut module says: DIR (work folder), SCRIPT (scene file), SHOTS [(scene, line, seconds after the line starts, {settings})], and
sounds(P): P(file, from, to, at, volume, fade) places a piece of a real sound. PANELS {scene: folder of clip pictures shown on top}."""
import importlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "town/world"))
FF, FPS, R = str(ROOT / ".bin/ffmpeg"), 30, 48000
FONT = ROOT / "town/world/fonts/Montserrat-900.ttf"
os.environ["PATH"] += ":/Applications/Blender.app/Contents/MacOS"      # Blender from blender.org, when it is not a command yet
C = importlib.import_module(sys.argv[1]); out, res, samples = sys.argv[2], sys.argv[3], sys.argv[4]
W = ROOT / C.DIR; T = json.loads((W / "timing.json").read_text()); L = T["lines"]; total = T["seconds"] + getattr(C, "TAIL", 0)
def row(l):
    """A line by number, or by how it begins ("*favela/2" = the second one)."""
    if not isinstance(l, str): return l
    t, n = (l.split("/") + ["1"])[:2]
    return [i for i, x in enumerate(L) if x["text"].strip('"').lower().startswith(t.lower())][int(n) - 1]


def at(l, add=0.0):
    """A moment in line l: seconds after it starts, "#2" = its third sentence, or a word in it."""
    l = row(l)
    if not isinstance(add, str): return L[l]["t0"] + add
    if add[0] == "#": return L[l]["sents"][int(add[1:])]["t0"]
    return next(w[0] for w in L[l]["words"] if w[2].lower().strip('".,').startswith(add))
S = sorted((at(l, a), n, (o[0] if o else {})) for n, l, a, *o in C.SHOTS)
shots = [(n, round(a * FPS), round(b * FPS), o) for (a, n, o), b in zip(S, [x[0] for x in S[1:]] + [total])]
if "--list" in sys.argv: print(*[(n, round((b - a) / FPS, 2)) for n, a, b, _ in shots]); sys.exit()


V = getattr(C, "VERSION", {})
def draw(s):
    n, a, b, o = s
    d = W / f"frames_{res}" / ("_".join([n, *map(str, o.values())]) + f"_{a:05d}" + (f"_v{V[n]}" if n in V else "")); d.mkdir(parents=True, exist_ok=True)
    if len(list(d.glob("f*.jpg"))) < b - a:
        p = subprocess.run(["blender", "-b", "--python", str(ROOT / "town/world" / C.SCRIPT), "--", n, str(d), "--res", res, "--samples", samples, "--day",
                            "--anim", "0", str((b - a) / FPS), str(FPS), str((b - a) / FPS)], capture_output=True, text=True,
                           env=dict(os.environ, TOWN_FONT=FONT.name, VOICE_WAV=str(W / "voice.wav"), TS=str(a / FPS), **{k: str(v) for k, v in o.items()}))
        got = [x for x in p.stdout.splitlines() if x.startswith("RENDERED")]
        print(got[0] if got else (p.stdout + p.stderr)[-1500:], flush=True)
    return d


t = time.time()
with ThreadPoolExecutor(3) as ex: dirs = list(ex.map(draw, shots))
print(f"drawing took {time.time() - t:.0f}s")
words = [(w[0], w[1], w[2].strip('.,!?"')) for ln in L for w in ln.get("words", [])]
words = [(a, b + .25, w) for a, b, w in words] + [(at(l, a), at(l, b), w) for l, a, b, w in getattr(C, "WORDS", [])]
words.sort(); words = [(a, max(a + .08, min(b, n[0])), w) for (a, b, w), n in zip(words, words[1:] + [(1e9,)])]
w, h = map(int, res.split("x"))
enc = subprocess.Popen([FF, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", res, "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17",
                        "-pix_fmt", "yuv420p", str(W / "silent.mp4")], stdin=subprocess.PIPE)
for (n, a, b, o), d in zip(shots, dirs):
    for k in range(b - a):
        im = Image.open(d / f"f{k:05d}.jpg").convert("RGB"); now = (a + k) / FPS; pan = getattr(C, "PANELS", {}).get(n)
        if pan:                                                   # the real clip on top, the characters below
            q = Image.open(ROOT / pan[0] / f"line_{round(pan[1] * FPS) + k + 1:03d}.jpg"); ph = round(w * q.height / q.width)
            im.paste(q.resize((w, ph), Image.LANCZOS), (0, 0)); ImageDraw.Draw(im).rectangle((0, ph - w // 180, w, ph + w // 180), fill="#ffffff")
        cur = next((x for x in words if x[0] <= now < x[1]), None)
        if cur:
            pop = min(1, .72 + (now - cur[0]) * 3.5); f = ImageFont.truetype(str(FONT), int(w * .098 * pop))
            ImageDraw.Draw(im).text((w / 2, h * .72), cur[2], font=f, fill="#e6ff1f", anchor="mm", stroke_width=max(2, int(w * .011)), stroke_fill="#0c0c10")
        enc.stdin.write(im.tobytes())
enc.stdin.close(); enc.wait()
N = round(shots[-1][2] / FPS * R); mix = np.zeros((N + 9 * R, 2), np.float32); CACHE = {}


def load(f):
    f = str(ROOT / f)
    if f not in CACHE:
        CACHE[f] = np.frombuffer(subprocess.run([FF, "-loglevel", "error", "-i", f, "-f", "f32le", "-ar", str(R), "-ac", "2", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
    return CACHE[f]


def place(f, a, b, when, vol=1.0, fade=.012, duck=False):
    x = load(f)[round(a * R):round(b * R)].copy(); n = max(1, int(fade * R)); k = int(.008 * R)
    x[:k] *= np.linspace(0, 1, k)[:, None]; x[-n:] *= np.linspace(1, 0, n)[:, None]
    i = round(when * R); mix[i:i + len(x)] += x[:max(0, len(mix) - i)] * vol


place(str((W / "voice.wav").relative_to(ROOT)), 0, 9999, 0, getattr(C, "VOICE", 1.0))
if hasattr(C, "make_sounds"): C.make_sounds(W)
C.sounds(place, at)
mix = np.tanh(mix[:N] * 1.05)
subprocess.run([FF, "-loglevel", "error", "-y", "-i", str(W / "silent.mp4"), "-f", "f32le", "-ar", str(R), "-ac", "2", "-i", "-", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-shortest", out], input=mix.astype(np.float32).tobytes(), check=True)
print("done", out, f"{N / R:.1f}s")
