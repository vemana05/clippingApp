"""Reads a story in one steady, flowing voice and saves when each line and word happens.
    python town/world/voice.py <story module> <out folder> [voice[+voice:weight]] [pace]
Whole paragraphs are read in one go (never sentence by sentence: that sounded choppy), and the sound is only ever sped up as
a whole, like the trend does. No stretching, no pitch redrawing: those made odd noises."""
import difflib, importlib, json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "town/world")]
FF, R = str(ROOT / ".bin/ffmpeg"), 24000
TARGET = 174     # Hz: the narrators in the user's reference videos
SOUND = {"*scrub": 4.0, "*silence": 2.0, "*chaching": 1.5}      # sound-only moments, in seconds


def f0(a):
    n, out = 1200, []
    e = np.array([np.sqrt((a[i:i + n] ** 2).mean()) for i in range(0, len(a) - n, n)])
    for i in np.where(e > np.percentile(e, 50))[0] * n:
        x = (a[i:i + n] - a[i:i + n].mean()) * np.hanning(n)
        c = np.fft.irfft(np.abs(np.fft.rfft(x, 4 * n)) ** 2); lo, hi = R // 330, R // 75
        j = lo + int(np.argmax(c[lo:hi]))
        if c[j] > .45 * c[0]: out.append(R / j)
    return float(np.median(out))


def paragraphs(lines):
    """Lines are read together until a sound moment or a long pause (0.45 s or more)."""
    cur = []
    for text, _, pause in lines:
        if text in SOUND:
            if cur: yield cur, .15
            yield text, 0
            cur = []
            continue
        cur.append(text)
        if pause >= .45 or sum(map(len, cur)) > 260:
            yield cur, min(.45, pause * .55)
            cur = []
    if cur: yield cur, .5


def main(mod, out, voice="am_adam", pace="1.2"):
    from kokoro_onnx import Kokoro
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    k = Kokoro(str(ROOT / ".bin/voices/kokoro.onnx"), str(ROOT / ".bin/voices/voices.bin"))
    names = [(p.split(":") + ["1"])[:2] for p in voice.split("+")]
    style = sum(k.get_voice_style(n) * float(w) for n, w in names) / sum(float(w) for _, w in names)
    lines = importlib.import_module(mod).LINES
    SOUND.update(getattr(importlib.import_module(mod), "SOUND", {}))       # the story's own sound moments
    probe = k.create("In this town, every time you take a shower, you get paid. So nobody has a job anymore.", voice=style, lang="en-us")[0]
    pitch = TARGET / f0(probe)
    chunks, marks, pos = [], [], 0                              # marks: where each spoken part or sound moment really sits
    for part, pause in paragraphs(lines):
        if isinstance(part, str):
            chunks.append(np.zeros(int(R * SOUND[part] * pitch), np.float32)); marks.append((part, pos, pos + len(chunks[-1]))); pos = marks[-1][2]; continue
        say = k.tokenizer.phonemize(" ".join(part), "en-us")       # sounds, so single words can be corrected
        if len(part) == 1 and re.fullmatch(r'"[^"]*"', part[0]): say = say.strip('"“” ')      # quote marks add a stray sound to short shouts
        for wrong, right in getattr(importlib.import_module(mod), "SAY", {}).items(): say = re.sub(wrong, right, say)
        a = k.create(say, voice=style, lang="en-us", speed=max(.5, float(pace) / pitch * getattr(importlib.import_module(mod), "SLOW", {}).get(part[0], 1)), is_phonemes=True)[0]
        i = np.where(np.abs(a) > .01)[0]
        a = a[max(0, i[0] - 900):i[-1] + 2400].copy()
        a[:300] *= np.linspace(0, 1, 300); a[-1500:] *= np.linspace(1, 0, 1500)
        chunks += [a.astype(np.float32), np.zeros(int(R * pause * pitch), np.float32)]
        marks.append((part, pos, pos + len(a))); pos += len(a) + len(chunks[-1])
    subprocess.run([FF, "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(R), "-ac", "1", "-i", "-", "-af",
                    f"asetrate={round(R * pitch)},aresample={R},highpass=f=80,acompressor=threshold=-20dB:ratio=2:attack=15:release=180:makeup=1.5,alimiter=limit=.95",
                    "-c:a", "pcm_s16le", str(out / "voice.wav")], input=np.concatenate(chunks).tobytes(), check=True)
    # when is each word said? listen to the result and match it to the script
    import whisper
    with wave.open(str(out / "voice.wav")) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    secs = len(a) / R
    W = whisper.load_model("base.en"); nz = lambda w: re.sub(r"[^a-z0-9]", "", w.lower()); info, ok, tot = [], 0, 0
    for part, p0, p1 in marks:                                  # each part on its own, so silences can't confuse the timing
        b0, b1 = p0 / pitch / R, p1 / pitch / R
        if isinstance(part, str): info.append(dict(text=part, t0=b0, t1=b1, sents=[], words=[])); continue
        c = a[int(b0 * R):int(b1 * R)]
        x16 = np.interp(np.arange(0, len(c), R / 16000), np.arange(len(c)), c).astype(np.float32)
        heard = [w for s in W.transcribe(x16, word_timestamps=True, fp16=False, initial_prompt=" ".join(part))["segments"] for w in s["words"]]
        said = [w for t in part for w in t.split()]; n = len(said)
        m = difflib.SequenceMatcher(None, [nz(w) for w in said], [nz(w["word"]) for w in heard], autojunk=False)
        k0, k1 = {-1: 0.0, n: b1 - b0}, {}
        for i, j, q in m.get_matching_blocks():
            for r in range(q): k0[i + r], k1[i + r] = float(heard[j + r]["start"]), float(heard[j + r]["end"])
        ok += len(k1); tot += n
        if n == 1: k0[0], k1[0] = .03, b1 - b0 - .08              # one word alone fills its part
        ks = sorted(k0)
        t0 = [b0 + float(np.interp(i, ks, [k0[q] for q in ks])) for i in range(n)]
        t1 = [min(b1, b0 + k1[i]) if i in k1 else min(b1, t0[i] + .25) for i in range(n)]
        i = 0
        for text in part:
            sents, words = [], []
            for s in re.split(r'(?<=[.!?])\s+(?=["A-Z])', text):
                q = len(s.split()); words += [[t0[r], t1[r], said[r]] for r in range(i, i + q)]
                sents.append(dict(text=s, t0=t0[i], t1=t1[i + q - 1])); i += q
            info.append(dict(text=text, t0=sents[0]["t0"], t1=sents[-1]["t1"], sents=sents, words=words))
    (out / "timing.json").write_text(json.dumps(dict(seconds=secs, voice=voice, lines=info), indent=1))
    print(f"{voice}: {secs:.1f}s, sped up {pitch:.2f}x, {f0(a):.0f} Hz, matched {ok}/{tot} words")


if __name__ == "__main__":
    main(*sys.argv[1:])
