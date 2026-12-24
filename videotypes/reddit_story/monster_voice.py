"""Monster voices: takes a clean spoken line and makes it wrong.

Each preset mixes a few layers, the way film creature voices are built:
  body     the voice itself, shifted deeper or higher without changing its speed
  under    the same words an octave or so lower, for size
  whisper  the same words with the voice removed, leaving only breath; very close to the ear
  growl    a rough flutter in the throat
  dive     the voice sagging at the end of the line, like a tape running down
  suck     the room's echo played backwards into the first word
  breath   a slow inhale before it speaks
Words stay understandable: the dry voice is always on top. numpy only.
"""
import numpy as np

RATE = 24000
VERSION = 2  # raise after changing any sound, so saved lines are made again

PRESETS = {
    # A polite man-shaped thing. Almost normal, which is the problem.
    "stranger": dict(shift=0.86, under=0.38, whisper=0.42, growl=0.22, dive=0.20, room=0.20, suck=0.30, breath=0.5, wobble=0.004),
    # The Hollow Man: hardly any voice left, two of him at once.
    "hollow": dict(shift=0.76, under=0.50, whisper=0.95, growl=0.30, dive=0.12, room=0.34, suck=0.45, breath=0.7, double=0.045, wobble=0.006),
    # The Rougarou: chest, throat and teeth.
    "rougarou": dict(shift=0.77, under=0.62, whisper=0.34, growl=0.55, drive=1.9, dive=0.10, room=0.16, suck=0.25, breath=0.8),
    # La Llorona: high, drowned, crying.
    "llorona": dict(shift=1.04, under=0.16, whisper=0.60, growl=0.05, dive=0.10, room=0.55, suck=0.55, breath=0.6, double=0.028, wobble=0.022, wet=True),
    # The Scarecrow: dry straw, no lungs.
    "scarecrow": dict(shift=0.90, under=0.25, whisper=0.85, growl=0.55, drive=1.8, dive=0.08, room=0.12, suck=0.15, breath=0.3, thin=True, crackle=0.5),
    # The copy, showing what it really sounds like.
    "double": dict(shift=0.80, under=0.70, whisper=0.60, growl=0.45, drive=1.5, dive=0.22, room=0.26, suck=0.5, breath=0.7, double=0.035, ghost=0.5),
    # The copy doing a perfect impression. Only the breathing is wrong: it breathes in while it talks.
    "copy": dict(shift=0.985, under=0.0, whisper=0.34, growl=0.0, dive=0.07, room=0.10, suck=0.12, breath=0.35, inhale=0.5),
    # Not a monster: a real person, crying, on the other side of a wall or floor.
    "buried": dict(shift=1.0, under=0.0, whisper=0.45, growl=0.0, dive=0.0, room=0.55, suck=0.0, breath=0.35, muffled=620, wobble=0.012),
    # Still learning: each word on its own, at the wrong height.
    "learning": dict(shift=0.90, under=0.26, whisper=0.62, growl=0.25, dive=0.16, room=0.30, suck=0.35, breath=0.6, broken=True, wobble=0.012),
}


def _frames(x, n, hop):
    x = np.pad(x, (n, n))
    count = 1 + (len(x) - n) // hop
    return np.lib.stride_tricks.sliding_window_view(x, n)[:: hop][:count] * np.hanning(n)


def _join(spec, n, hop, length):
    out = np.zeros(n + hop * len(spec) + n)
    norm = np.zeros_like(out)
    win = np.hanning(n)
    for i, f in enumerate(np.fft.irfft(spec, n)):
        out[i * hop : i * hop + n] += f * win
        norm[i * hop : i * hop + n] += win ** 2
    out = out / np.maximum(norm, 0.05)
    return np.pad(out, (0, max(0, n + length - len(out))))[n : n + length]


def stretch(x, ratio):
    """Make x ratio times longer without changing its pitch."""
    n, hop = 1024, 256
    spec = np.fft.rfft(_frames(x, n, hop), axis=1)
    at = np.arange(0, len(spec) - 1.001, 1 / ratio)
    lo = at.astype(int)
    frac = (at - lo)[:, None]
    mag = (1 - frac) * np.abs(spec[lo]) + frac * np.abs(spec[lo + 1])
    omega = 2 * np.pi * hop * np.arange(n // 2 + 1) / n
    step = np.angle(spec[lo + 1]) - np.angle(spec[lo]) - omega
    step = omega + step - 2 * np.pi * np.round(step / (2 * np.pi))
    phase = np.angle(spec[0]) + np.vstack([np.zeros(n // 2 + 1), np.cumsum(step[:-1], axis=0)])
    return _join(mag * np.exp(1j * phase), n, hop, int(len(x) * ratio))


def shift(x, ratio):
    """Pitch and throat size together, same length. Below 1 is bigger and deeper."""
    if abs(ratio - 1) < 0.004:
        return x.copy()
    y = stretch(x, ratio)
    return np.interp(np.linspace(0, len(y) - 1, len(x)), np.arange(len(y)), y)


def band(x, low=None, high=None):
    """Smooth filter by frequency."""
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    gain = np.ones(len(f))
    if low:
        gain *= 1 / (1 + (low / np.maximum(f, 1)) ** 4)
    if high:
        gain *= 1 / (1 + (f / high) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * gain, len(x))


def whispered(x, rng):
    """The same words with no voice in them, only air."""
    n, hop = 512, 128
    mag = np.abs(np.fft.rfft(_frames(x, n, hop), axis=1))
    pad = np.pad(mag, ((0, 0), (4, 4)), mode="edge")
    smooth = sum(pad[:, i : i + mag.shape[1]] for i in range(9)) / 9
    air = smooth * np.exp(2j * np.pi * rng.random(mag.shape))
    y = band(_join(air, n, hop, len(x)), 700, 9000)
    return y * _rms(x) / (_rms(y) + 1e-9)


def _rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) + 1e-9


def _loudness(x, ms=18):
    n = int(RATE * ms / 1000)
    return np.convolve(np.abs(x), np.ones(n) / n, "same")


def _drift(n, rng, seconds):
    """A slow random curve between about -1 and 1."""
    k = max(4, int(n / RATE / seconds) + 3)
    return np.interp(np.linspace(0, k - 1, n), np.arange(k), rng.uniform(-1, 1, k))


def _throat(n, rng, hz):
    """Uneven flutter for a growl: 0 to 1, never perfectly regular."""
    speed = hz * (1 + 0.28 * _drift(n, rng, 0.09))
    phase = np.cumsum(speed) / RATE
    return (1 - (phase % 1)) ** 1.6


def _room(x, rng, seconds, dark=2600):
    n = int(RATE * seconds)
    tail = rng.standard_normal(n) * np.exp(-np.arange(n) / n * 6.2)
    tail[: int(0.012 * RATE)] = 0
    tail = band(tail, 160, dark)
    size = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(tail, size), size)
    return y * _rms(x) / (_rms(y[: len(x)]) + 1e-9)


def _inhale(rng, seconds, amount):
    n = int(RATE * seconds)
    t = np.linspace(0, 1, n)
    raw = rng.standard_normal(n)
    low, high = band(raw, 350, 1100), band(raw, 1500, 4200)
    shape = np.sin(np.pi * t ** 1.7) ** 1.3
    flutter = 1 - 0.35 * _throat(n, rng, 19)
    y = (low * (1 - t) + high * (0.35 + 0.9 * t)) * shape * flutter
    return y / (np.max(np.abs(y)) + 1e-9) * amount


def _break_up(x, words, rng):
    """Say each word separately, at its own height, with gaps. Returns the sound and new word times."""
    # Cut where the voice is quietest near each word's start, so words stay whole.
    loud, near = _loudness(x, 30), int(0.13 * RATE)
    cuts = [0]
    for t, _ in words[1:]:
        a = max(cuts[-1] + 1200, int(t * RATE) - near)
        b = min(len(x) - 1, max(a + 1, int(t * RATE) + near))
        cuts.append(a + int(np.argmin(loud[a:b])) if a < b else a)
    cuts.append(len(x))
    out, times, at = [], [], 0
    heights = [1.0, 0.84, 1.12, 0.78, 1.05, 0.72]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        piece = x[a:b]
        if len(piece) < 1500:
            piece = np.pad(piece, (0, 1500 - len(piece)))
        piece = stretch(shift(piece, heights[i % len(heights)]), 1.0 + 0.22 * (i % 2))
        ramp = min(len(piece) // 4, 260)
        piece[:ramp] *= np.linspace(0, 1, ramp)
        piece[-ramp:] *= np.linspace(1, 0, ramp)
        times.append(at / RATE)
        gap = np.zeros(int(RATE * rng.uniform(0.16, 0.42)))
        out += [piece, gap]
        at += len(piece) + len(gap)
    return np.concatenate(out), times


def make(x, words, preset, seed=0, hard=False):
    """Turn clean speech into a monster. words: [(seconds, word)].

    hard: the last line of a story, closer and bigger. Returns (sound, words with new times).
    """
    p = dict(PRESETS.get(preset, PRESETS["stranger"]))
    rng = np.random.default_rng(seed)
    x = np.asarray(x, dtype=float)
    level = _rms(x)
    times = [t for t, _ in words]
    if hard:
        p["under"] = p["under"] * 1.25 + 0.05
        p["breath"] = max(p["breath"], 0.6) * 1.2
        p["suck"] = p["suck"] + 0.15
    if p.get("broken") and words:
        x, times = _break_up(x, words, rng)
    # Slower, sagging toward the end.
    n = len(x)
    speed = 1 - p["dive"] * np.clip((np.linspace(0, 1, n) - 0.66) / 0.34, 0, 1) ** 1.5
    speed = speed * (1 + p.get("wobble", 0) * np.sin(2 * np.pi * 5.1 * np.arange(n) / RATE) + 0.4 * p.get("wobble", 0) * _drift(n, rng, 0.2))
    clock = np.concatenate([[0], np.cumsum(1 / speed)])[:-1]
    total = int(clock[-1]) + 1
    x = np.interp(np.arange(total), clock, x)
    times = [float(np.interp(t * RATE, np.arange(n), clock)) / RATE for t in times]
    n = len(x)
    loud = _loudness(x)
    loud = loud / (loud.max() + 1e-9)

    body = shift(x, p["shift"])
    if p.get("thin"):
        body = band(body, 330, 4300)
    if p["growl"]:
        body = body * (1 - p["growl"] * 0.75 * _throat(n, rng, 41))
    if p.get("drive"):
        body = np.tanh(body / (level * 3.2) * p["drive"]) * level * 3.2 / p["drive"] ** 0.7
    y = body
    if p["under"]:
        low = band(shift(x, p["shift"] * 0.62), 45, 1500)
        low = low * (1 - 0.6 * _throat(n, rng, 27))
        y = y + p["under"] * low * 1.25
    air = whispered(shift(x, max(p["shift"], 0.88)), rng)
    y = y + p["whisper"] * 0.72 * air
    if p.get("inhale"):
        # Breath that swells where a person would be letting air out.
        noise = band(rng.standard_normal(n), 900, 5200)
        y = y + p["inhale"] * level * 0.55 * noise / _rms(noise) * loud ** 0.6 * (0.45 + 0.55 * np.linspace(0, 1, n))
    if p.get("double"):
        late = int(p["double"] * RATE)
        second = np.interp(np.arange(n) + 40 * _drift(n, rng, 0.4), np.arange(n), shift(x, p["shift"] * 0.94))
        y[late:] += 0.5 * second[: n - late]
    if p.get("ghost"):
        # The untouched human voice, faint and a moment ahead.
        early = int(0.07 * RATE)
        y[: n - early] += p["ghost"] * 0.45 * band(x[early:], 500, 3800)
    if p.get("crackle"):
        ticks = (rng.random(n) > 0.9985) * rng.uniform(0.3, 1, n)
        y = y + p["crackle"] * level * 26 * band(ticks, 1500, 8000) * (0.15 + loud)

    if p.get("muffled"):
        y = band(y, 130, p["muffled"]) + 0.10 * band(y, 900, 3200)
    wet = _room(y, rng, 1.5 if p.get("wet") else 1.1, 3400 if p.get("wet") else 2300)
    y = np.pad(y, (0, len(wet) - n)) + p["room"] * wet
    if p.get("wet"):
        y = y * (1 - 0.16 * (0.5 + 0.5 * np.sin(2 * np.pi * 6.3 * np.arange(len(y)) / RATE)))
    # Lead-in: a breath, then the room pulled backwards into the first word.
    first = max(0, int((times[0] if times else 0) * RATE))
    swell = _room(y[first : first + int(0.3 * RATE)], rng, 0.8)[: int(0.85 * RATE)][::-1]
    swell = swell / (np.max(np.abs(swell)) + 1e-9) * np.linspace(0, 1, len(swell)) ** 2.2 * p["suck"] * np.max(np.abs(y)) * 0.6
    inhale = _inhale(rng, 0.75 if hard else 0.55, p["breath"] * np.max(np.abs(y)) * 0.42)
    lead = max(len(swell), int(0.8 * len(inhale)) + int(0.12 * RATE))
    out = np.zeros(lead + len(y))
    out[lead:] += y
    out[lead - len(swell) : lead] += swell
    out[: len(inhale)] += inhale
    keep = lead + n + int(0.55 * RATE)
    out = out[:keep]
    fade = int(0.35 * RATE)
    out[-fade:] *= np.linspace(1, 0, fade) ** 1.5
    # Close to the microphone: fuller lows, and even in loudness without flattening it.
    out = out + 0.35 * band(out, 60, 240)
    env = np.maximum(_loudness(out, 40), 1e-4)
    out = out * (env / env.max() + 0.08) ** -0.28
    out = np.tanh(out / np.max(np.abs(out)) * 1.5) * 0.92
    return out.astype("float32"), [(t + lead / RATE, w) for t, (_, w) in zip(times, words)]
