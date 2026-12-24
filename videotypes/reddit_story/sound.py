"""Local synthesis of restrained ambience and scene-specific Foley."""

import wave
from pathlib import Path

import numpy as np


SFX = Path(__file__).with_name("sfx")


def _bank(rate):
    """Recorded effects by name, resampled to the voice's rate."""
    out = {}
    for f in SFX.glob("*.wav"):
        with wave.open(str(f), "rb") as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float) / 32767
            if w.getframerate() != rate:
                x = np.interp(np.arange(0, len(x), w.getframerate() / rate), np.arange(len(x)), x)
        out[f.stem] = x
    return out


def _loop(clip, n):
    """Repeat a clip with short crossfades to fill n samples."""
    fade = min(len(clip) // 4, 4800)
    ramp = np.linspace(0, 1, fade)
    out = np.zeros(n + len(clip))
    at = 0
    while at < n:
        piece = clip.copy()
        piece[:fade] *= ramp
        piece[-fade:] *= ramp[::-1]
        out[at : at + len(piece)] += piece
        at += len(clip) - fade
    return out[:n]


def soundtrack(path, beats, starts, picks=None):
    with wave.open(str(path), "rb") as source:
        rate = source.getframerate()
        voice = np.frombuffer(
            source.readframes(source.getnframes()), dtype="<i2"
        ).astype(float)
    rng = np.random.default_rng(int(len(voice)))
    t = np.arange(len(voice)) / rate
    tau = 2 * np.pi
    rms = np.sqrt(np.mean(voice**2))
    bed = np.zeros(len(t))
    root = rng.choice([49.0, 55.0, 61.74, 65.41])
    for ratio, level in [(1, 0.6), (1.501, 0.32), (2.006, 0.19), (3.002, 0.12)]:
        bed += level * np.sin(tau * root * ratio * t + 0.4 * np.sin(0.45 * t))
    bed *= 0.105 + 0.045 * np.sin(t * 0.61)
    fx = np.zeros(len(t))
    events = []
    # Drawn horror shorts use recorded effects (sfx/); everything else keeps the synthesised ones.
    recorded = _bank(rate) if beats and beats[0][0].startswith("lib_") else None

    def cue(at, kind, gain=1):
        start = int(max(at, 0) * rate)
        if recorded and kind in recorded:
            clip = recorded[kind]
            dest = fx[start : start + len(clip)]
            dest += clip[: len(dest)] * gain
            events.append(dict(time=round(at, 3), effect=kind))
            return
        dest = fx[start : start + int(rate * 2.25)]
        x = np.arange(len(dest)) / rate
        noise = rng.standard_normal(len(x))

        def ring(freq, decay):
            return np.sin(tau * freq * x) * np.exp(-x * decay)

        if kind == "engine":
            sound = (
                ring(68, 1.3) + 0.55 * ring(137, 1.8) + 0.22 * ring(212, 1.9)
            ) * 0.48
        elif kind == "water":
            sound = (
                np.convolve(noise, np.ones(32) / 32, mode="same")[: len(x)]
                * 1.3
                * np.exp(-x * 1.5)
                * np.minimum(x * 9, 1)
            )
        elif kind == "metal":
            sound = 0.36 * ring(935, 6) + 0.18 * ring(1502, 7) + 0.17 * ring(2314, 10)
        elif kind == "door":
            sound = (
                0.96 * ring(102, 12)
                + 0.4 * ring(239, 18)
                + noise * 0.31 * np.exp(-42 * x)
            )
        elif kind == "paper":
            sound = np.diff(noise, prepend=0) * 0.076 * np.exp(-6 * x) * np.sin(36 * x)
        elif kind == "breath":
            sound = (
                np.convolve(noise, np.ones(17) / 17, mode="same")[: len(x)]
                * 0.51
                * np.exp(-(((x - 0.61) / 0.38) ** 2))
            )
        elif kind == "rumble":
            low = np.convolve(noise, np.ones(220) / 220, mode="same")[: len(x)]
            sound = (low * 9 + 0.5 * ring(41, 0.6)) * np.minimum(x * 2.5, 1) * np.exp(-x * 0.9)
        elif kind == "step":
            thud = 0.9 * ring(74, 26) + 0.45 * ring(131, 30)
            scuff = np.convolve(noise, np.ones(6) / 6, mode="same")[: len(x)] * 0.35 * np.exp(-x * 38)
            sound = thud + scuff
        elif kind == "whoosh":
            sweep = np.exp(-(((x - 0.45) / 0.22) ** 2))
            band = np.convolve(noise, np.ones(9) / 9, mode="same")[: len(x)]
            sound = band * 1.4 * sweep + 0.2 * np.sin(tau * (180 + 420 * x) * x) * sweep
        elif kind == "sting":
            hit = 1.1 * ring(46, 1.6) + 0.5 * ring(92.5, 2.2)
            screech = sum(np.sin(tau * f * x) for f in (1244, 1318, 1397)) * 0.11 * np.exp(-x * 2.4)
            crack = noise * 0.6 * np.exp(-x * 30)
            sound = hit + screech + crack
        elif kind == "heart":
            beat = lambda at: np.exp(-(((x - at) / 0.035) ** 2)) * np.sin(tau * 52 * x)
            sound = 1.1 * (beat(0.1) + 0.7 * beat(0.32) + beat(0.95) + 0.7 * beat(1.17))
        elif kind == "phone":
            sound = 0.16 * (ring(440, 3) + ring(480, 3))
        elif kind == "wood":
            sound = (
                0.48 * ring(218, 21)
                + 0.31 * ring(393, 23)
                + noise * 0.12 * np.exp(-45 * x)
            )
        elif kind == "creak":
            phase = tau * (310 * x + 160 / 9 * (1 - np.cos(9 * x)))
            body = 0.55 * np.sin(phase) + 0.3 * np.sign(np.sin(phase)) + 0.25 * np.sin(2 * phase)
            sound = body * np.exp(-(((x - 0.28) / 0.16) ** 2)) * 0.8 + 0.6 * ring(90, 20)
        elif kind == "knock":
            crack = np.diff(noise, prepend=0) * 0.45 * np.exp(-x * 70)
            sound = 1.1 * ring(170, 28) + 0.6 * ring(540, 45) + crack
        elif kind == "tap":
            sound = 0.5 * ring(2350, 50) + 0.3 * ring(3550, 70) + 0.35 * np.diff(noise, prepend=0) * np.exp(-x * 260)
        elif kind == "tick":
            sound = 0.35 * ring(2900, 140) + 0.3 * np.diff(noise, prepend=0) * np.exp(-x * 320)
        elif kind == "rattle":
            sound = sum(
                (0.4 * np.sin(tau * 1850 * (x - d)) + 0.4 * np.diff(noise, prepend=0)) * np.exp(-np.clip(x - d, 0, None) * 90) * (x >= d)
                for d in (0.0, 0.07, 0.16, 0.22, 0.36)
            ) + 0.25 * np.convolve(noise, np.ones(5) / 5, mode="same")[: len(x)] * np.exp(-(((x - 0.25) / 0.2) ** 2))
        elif kind == "thump":
            sound = 1.2 * ring(95, 11) + 0.6 * ring(260, 30) + 0.5 * np.diff(noise, prepend=0) * np.exp(-x * 35)
        elif kind == "hiss":
            sound = np.diff(noise, prepend=0) * 0.35 * np.exp(-(((x - 0.7) / 0.45) ** 2))
        else:
            sound = np.sin(tau * (52 * x + 15 * (1 - np.exp(-5 * x)))) * np.exp(
                -1.8 * x
            ) * 0.79 + 0.28 * ring(107, 1.7)
        dest += sound * gain * np.minimum(1, x * 340)
        events.append(dict(time=round(at, 3), effect=kind))

    mapping = {
        "letter": "paper",
        "poster": "paper",
        "note": "paper",
        "logbook": "paper",
        "signature": "paper",
        "earring": "metal",
        "bell": "metal",
        "key": "metal",
        "chain": "metal",
        "lock": "metal",
        "lift": "metal",
        "locker": "door",
        "stamp": "wood",
        "mirror": "breath",
        "handprint": "wood",
        "phone": "phone",
        "receiver": "phone",
        "rescue": "door",
        "stairs": "wood",
        "glove": "wood",
        "shadow": "bass",
        "close": "door",
    }
    if beats[0][0]=="booth00":
        mapping.update(booth01="paper",booth03="engine",booth06="bass",booth08="door",booth10="paper")
        for idx in (1,5):
            cue(starts[idx],"wood")
            cue(starts[idx]+.16,"wood",.7)
        for n in range(4):cue(starts[7]+.18+.34*n,"wood",.68)
        cue(starts[8]+.45,"door",.55)
    if beats[0][0] in ("cross","booth00"):
        mapping.update(
            tape="wood",
            pickup="engine",
            lamp="metal",
            walk="door",
            river="water",
            emptycar="water",
            glass="metal",
            drain="bass",
            radio="phone",
            search="bass",
        )
        shower = rng.standard_normal(len(t))
        bed += (
            0.063
            * np.convolve(shower, np.ones(4) / 2, "same")
            * np.clip((starts[-2] - t) / 4, 0, 1)
        )
        events.append(dict(time=0, effect="rain"))
    animated = beats[0][0] not in ("cross", "booth00")
    if animated:
        from .animate import sound_cues

        bounds = list(starts) + [t[-1]]
        for at, kind, gain in sound_cues(beats, bounds, picks):
            cue(at, kind, gain)
        if recorded:
            # Library shorts lean on their effects: louder, soft-limited so they never clip the voice.
            fx[:] = 1.9 * np.tanh(fx * 1.6)
            # A dark room tone and a slow tension drone under the whole story.
            bed[:] = 0.9 * _loop(recorded["ambience"], len(t)) + 0.7 * _loop(recorded["drone"], len(t))
        # A constant low drone and room tone, so the video is never silent.
        if not recorded:
            room = np.convolve(rng.standard_normal(len(t)), np.ones(400) / 400, mode="same")
            bed = bed * 1.35 + room * 2.2 + 0.05 * np.sin(tau * 36.7 * t) * (0.6 + 0.4 * np.sin(t * 0.21))
    for i, ((name, line), start) in enumerate(zip(beats, starts)):
        if name in mapping:
            cue(start + 0.08, mapping[name])
            if name in ("bell", "earring", "stairs", "handprint"):
                cue(start + 0.29, mapping[name], 0.57)
    cue(0.02, "rumble" if recorded else "bass", 0.6)
    cue(t[-1] - 2.32, "sting" if recorded else "bass", 0.86)
    # Follow 25ms dialogue levels with a smoothed ducking envelope.
    n = max(1, rate // 40)
    env = np.maximum.reduceat(np.abs(voice), np.arange(0, len(t), n))
    env = np.convolve(np.clip(env / (rms + 1), 0, 1), np.ones(11) / 11, "same")
    duck = 1 - 0.58 * np.interp(t, np.arange(len(env)) * n / rate, env)
    fade = np.clip(np.minimum(t * 8, (t[-1] - t) / 1.6), 0, 1)
    mix = voice + (bed * duck + fx * (0.62 + 0.38 * duck)) * rms * fade
    mix *= min(1, 31000 / max(1, np.max(np.abs(mix))))
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes(mix.astype("<i2").tobytes())
    return events


def verify(path, duration):
    import cv2, imageio_ffmpeg, subprocess
    from .storyboard import SceneError

    video = cv2.VideoCapture(str(path))
    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        seconds = video.get(cv2.CAP_PROP_FRAME_COUNT) / (fps or 1)
        if abs(seconds - duration) > 0.09 or (video.get(3), video.get(4)) != (
            1080,
            1920,
        ):
            raise SceneError("Video length or resolution did not match. Please retry.")
    finally:
        video.release()
    pcm = subprocess.check_output(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "s16le",
            "-",
        ]
    )
    audio = np.frombuffer(pcm, dtype="<i2").astype(float)
    if (
        abs(len(audio) / 16000 - duration) > 0.12
        or np.max(np.abs(audio[-96000:-38400])) < 400
    ):
        raise SceneError("Final audio check failed. Please retry.")
