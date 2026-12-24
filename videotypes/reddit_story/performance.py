"""The voice track for drawn shorts: narrator and characters, paced like the references.

Each spoken part (narrator text, or a quoted line) is voiced on its own, trimmed,
evened out in loudness and slowed to a steady horror pace. Captions are timed
against each part separately, so they stay on the words even when the voice
changes. Sections are separated by pauses that grow toward the scary moments.
"""
import hashlib
import json
import re
import wave

import numpy as np

RATE = 24000

# Silence after each section's line, in seconds.
PAUSE = {
    "hook": 0.6, "rule": 0.55, "first_sign": 0.75, "asleep": 0.4, "wake": 0.5,
    "step1": 0.8, "mimic": 0.7, "step2": 0.8, "knob": 0.95, "grab": 0.35,
    "whisper": 0.5, "hush": 0.8, "enters": 0.9, "close": 1.0, "twist": 1.1,
    "last": 2.45,
}
# Words per minute: the narrator is held back so lines land.
PACE = {"narrator": 150, "character": 160, "creature": 120}


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty"}


def clock_words(h, m):
    """12:01 -> 'twelve oh one', 2:40 -> 'two forty', 3:00 -> "three o'clock"."""
    hour = ONES[h] if h < 20 else str(h)
    if m == 0:
        return f"{hour} o'clock"
    if m < 10:
        return f"{hour} oh {ONES[m]}"
    if m < 20:
        return f"{hour} {ONES[m]}"
    return f"{hour} {TENS[m // 10]}" + (f" {ONES[m % 10]}" if m % 10 else "")


TIME_WORD = re.compile(r"^(\W*)(1[0-2]|0?[1-9]):([0-5]\d)(\W*)$")


def spoken(text, say=None):
    """(what the voice reads, caption word for each spoken word). Times and pronunciation fixes are read
    out in words while the caption keeps the written form."""
    tokens = text.split()
    bare = [re.sub(r"[^\w']", "", t).lower() for t in tokens]
    swaps = {}
    for written, sp in (say or {}).items():
        want = [re.sub(r"[^\w']", "", w).lower() for w in written.split()]
        for i in range(len(tokens) - len(want) + 1):
            if want and bare[i:i + len(want)] == want:
                swaps[i] = (len(want), sp.split())
    words, shown, i = [], [], 0
    while i < len(tokens):
        if i in swaps:
            n, parts = swaps[i]
            first, last = tokens[i], tokens[i + n - 1]
            pre = re.match(r"^\W*", first).group(0)
            post = re.search(r"\W*$", last).group(0)
            parts = list(parts)
            parts[0], parts[-1] = pre + parts[0], parts[-1] + post
            words += parts
            shown += [" ".join(tokens[i:i + n])] + [None] * (len(parts) - 1)
            i += n
            continue
        m = TIME_WORD.match(tokens[i])
        if m:
            parts = clock_words(int(m.group(2)), int(m.group(3))).split()
            parts[0], parts[-1] = m.group(1) + parts[0], parts[-1] + m.group(4)
            words += parts
            shown += [tokens[i]] + [None] * (len(parts) - 1)
        else:
            words.append(tokens[i])
            shown.append(tokens[i])
        i += 1
    return " ".join(words), shown


def _wpm(text, samples):
    return len(text.split()) / max(0.3, len(samples) / RATE) * 60


def _trim(x, floor=0.012):
    loud = np.flatnonzero(np.abs(x) > floor)
    if not len(loud):
        return x
    a = max(0, loud[0] - int(0.03 * RATE))
    b = min(len(x), loud[-1] + int(0.06 * RATE))
    return x[a:b]


def _level(x, db):
    rms = float(np.sqrt(np.mean(x ** 2))) or 1e-6
    y = x * (10 ** (db / 20) / rms)
    peak = float(np.max(np.abs(y))) or 1
    if peak > 0.97:
        y = y * (0.97 / peak)
    f = min(len(y) // 4, int(0.012 * RATE))
    if f:
        ramp = np.linspace(0, 1, f)
        y[:f] *= ramp
        y[-f:] *= ramp[::-1]
    return y


def _stretch(x, tempo, folder):
    from . import ffmpeg

    raw = folder / "pace_in.raw"
    raw.write_bytes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    ffmpeg("-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", raw,
           "-af", f"atempo={tempo:.3f}", "-f", "s16le", folder / "pace_out.raw")
    return np.frombuffer((folder / "pace_out.raw").read_bytes(), dtype="<i2").astype("float32") / 32768


def _effects(x, pitch, echo, folder):
    """Pitch (by resampling, so it also slows) and echo, like a voice that isn't quite right."""
    from . import ffmpeg

    if pitch == 1 and not echo:
        return x
    raw = folder / "fx_in.raw"
    raw.write_bytes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    chain = []
    if pitch != 1:
        chain.append(f"asetrate={round(RATE * pitch)},aresample={RATE}")
    if echo:
        chain.append(f"aecho=0.9:0.9:70|140:{echo}|{echo * 0.6:.3f}")
    # Leave room for the echo tail.
    chain.append("apad=pad_dur=0.25")
    ffmpeg("-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", raw, "-af", ",".join(chain),
           "-f", "s16le", folder / "fx_out.raw")
    return _trim(np.frombuffer((folder / "fx_out.raw").read_bytes(), dtype="<i2").astype("float32") / 32768, 0.006)


def _align(text, x):
    """(start seconds, word) for each word of text spoken in x."""
    import whisper
    from whisper.timing import find_alignment, merge_punctuations
    from whisper.tokenizer import get_tokenizer
    from . import model

    tok = get_tokenizer(True, language="en", task="transcribe")
    audio = np.interp(np.arange(0, len(x), RATE / 16000), np.arange(len(x)), x).astype("float32")
    try:
        mel = whisper.log_mel_spectrogram(whisper.pad_or_trim(audio))
        words = find_alignment(model(), tok, tok.encode(" " + text, allowed_special=set(), disallowed_special=()),
                               mel, min(3000, len(audio) // 160))
        merge_punctuations(words, "“([{", ".,!?;:…’”)]}")
        got = [(w.start, w.word.strip()) for w in words if w.word.strip()]
        if got:
            return got
    except Exception:
        pass
    # Fall back to spreading words by their length.
    words = text.split()
    total = sum(len(w) + 2 for w in words)
    out, t = [], 0.0
    for w in words:
        out.append((t * len(x) / RATE / total, w))
        t += len(w) + 2
    return out


def cache_dir():
    from . import ROOT

    d = ROOT / ".bin" / "voicecache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def part(text, speaker, folder):
    """One spoken part as float samples plus caption times; cached by text and voice."""
    from .voices import perform, BACKEND

    from . import monster_voice

    monster = speaker.get("monster")
    marks = [BACKEND(), text, speaker] + ([monster_voice.VERSION] if monster else [])
    key = hashlib.sha1(json.dumps(marks, sort_keys=True).encode()).hexdigest()[:20]
    hit = cache_dir() / f"{key}.npz"
    if hit.exists():
        data = np.load(hit, allow_pickle=False)
        return data["x"], [(float(t), w) for t, w in zip(data["t"], data["w"])]
    dry = _trim(perform(spoken(text, speaker.get("say"))[0], speaker, folder))
    kind = "creature" if speaker.get("creature") else "narrator" if speaker.get("narrator") else "character"
    target = PACE[kind] * speaker.get("pace", 1.0)
    tempo = max(0.78, min(1.3, target / _wpm(text, dry)))
    if tempo < 0.97 or (tempo > 1.03 and speaker.get("pace", 1.0) > 1):
        dry = _stretch(dry, tempo, folder)
    said, shown = spoken(text, speaker.get("say"))
    words = _align(said, dry)
    if len(words) == len(shown):
        words = [(t, c) for (t, _), c in zip(words, shown) if c is not None]
    if monster:
        wet, words = monster_voice.make(dry, words, monster, seed=len(text), hard=bool(speaker.get("hard")))
        x = _level(wet, -17)
    else:
        wet = _effects(dry, speaker.get("pitch", 1.0), speaker.get("echo", 0.0), folder)
        scale = len(wet) / max(1, len(dry)) if speaker.get("pitch", 1.0) != 1 else 1.0
        words = [(t * scale, w) for t, w in words]
        x = _level(wet.astype("float32"), -21 if speaker.get("whisper") else -18)
    np.savez(hit, x=x, t=np.array([t for t, _ in words]), w=np.array([w for _, w in words]))
    return x, words


def track(beats, story, folder, speakers, log=print):
    """Write folder/voice.wav and beats.json; return (caption cues, duration, section starts)."""
    edits = story.get("edits") or {}
    out, cues, starts, parts = [], [], [], []
    at = 0
    for n, (art, line) in enumerate(beats):
        role = art[4:]
        starts.append(at / RATE)
        if n % 4 == 0:
            log(f"Recording voices · line {n + 1} of {len(beats)}")
        prev = None
        for text, speaker in speakers(role, line, story):
            if prev is not None:
                gap = 0.16 if prev == speaker else 0.3
                out.append(np.zeros(int(gap * RATE), "float32"))
                at += int(gap * RATE)
            x, words = part(text, speaker, folder)
            cues += [(at / RATE + t, w) for t, w in words]
            parts.append(dict(start=at / RATE, end=(at + len(x)) / RATE, speaker=speaker.get("id", "narrator")))
            out.append(x)
            at += len(x)
            prev = speaker
        # Free-form stories (tales.py) bring their own pauses.
        pause = PAUSE.get(role, (story.get("pauses") or {}).get(role, 0.4)) +  float((edits.get(role) or {}).get("pause", 0))
        pause = max(0.15, min(4.0, pause))
        out.append(np.zeros(int(pause * RATE), "float32"))
        at += int(pause * RATE)
    pcm = (np.clip(np.concatenate(out), -1, 1) * 32767).astype("<i2").tobytes()
    with wave.open(str(folder / "voice.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(pcm)
    (folder / "beats.json").write_text(json.dumps(starts))
    (folder / "parts.json").write_text(json.dumps(parts))
    cues = [(t, w) for t, w in cues if re.search(r"[A-Za-z0-9]", w)]
    return cues, at / RATE, starts
