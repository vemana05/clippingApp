"""Reads a story line by line with one steady voice and saves when each line and word happens.
    python town/world/voice.py <story module> <out folder>"""
import importlib, json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "town/world")]
from kokoro_onnx import Kokoro  # noqa: E402
FF, R = str(ROOT / ".bin/ffmpeg"), 24000
PITCH = 1.42     # raw Adam is about 120 Hz; the narrators in the user's reference videos measure about 170 Hz
PACE = 1.13      # reading speed after the pitch change
SOUND = {"*scrub": 4.0, "*silence": 2.0, "*chaching": 1.5}      # sound-only moments, in seconds


def shape(a, pitch=PITCH, pace=PACE):
    p = subprocess.run([FF, "-loglevel", "error", "-f", "f32le", "-ar", str(R), "-ac", "1", "-i", "-", "-af",
                        f"asetrate={int(R * pitch)},aresample={R},atempo={pace / pitch:.4f},highpass=f=90,"
                        "equalizer=f=3200:t=q:w=1:g=2,acompressor=threshold=-18dB:ratio=3:makeup=1.6", "-f", "f32le", "-"],
                       input=a.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)


def trim(a):
    i = np.where(np.abs(a) > .012)[0]
    return a[max(0, i[0] - 480):i[-1] + 1200] if len(i) else a


def main(mod, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    k = Kokoro(str(ROOT / ".bin/voices/kokoro.onnx"), str(ROOT / ".bin/voices/voices.bin"))
    t, chunks, info = 0.0, [], []
    for text, tempo, pause in importlib.import_module(mod).LINES:
        if text in SOUND:
            a, sents = np.zeros(int(R * SOUND[text]), np.float32), []
        else:
            parts, sents, pos = [], [], 0
            for s in re.split(r'(?<=[.!?])\s+(?=["A-Z])', text):
                x = trim(shape(trim(k.create(s, voice="am_adam", lang="en-us", speed=tempo)[0])))
                sents.append(dict(text=s, t0=round(t + pos / R, 3), t1=round(t + (pos + len(x)) / R, 3)))
                g = np.zeros(int(R * .16), np.float32)
                parts += [x, g]; pos += len(x) + len(g)
            a = np.concatenate(parts[:-1])
        info.append(dict(text=text, t0=round(t, 3), t1=round(t + len(a) / R, 3), sents=sents))
        a = np.concatenate([a, np.zeros(int(R * pause), np.float32)])
        chunks.append(a); t += len(a) / R
    a = np.concatenate(chunks)
    with wave.open(str(out / "voice.wav"), "wb") as w:
        w.setparams((1, 2, R, 0, "NONE", "")); w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
    (out / "timing.json").write_text(json.dumps(dict(seconds=t, lines=info), indent=1))
    print(f"{t:.1f}s")


if __name__ == "__main__":
    main(*sys.argv[1:3])
