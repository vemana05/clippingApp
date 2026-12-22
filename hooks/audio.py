"""
Audio excitement: where in a video does the sound jump - yelling, big
reactions, laughter, sudden loud moments? A transcript can't hear any of
that, so this runs first and is cheap (a 25-minute video takes ~15 seconds).

Everything is measured RELATIVE to the previous ~2 minutes, so a loud
streamer who's always loud only scores when they get louder than their own
normal, and a quiet podcast still shows its peaks.

Features (per 0.1s frame):
  loud_jump   - loudness (dB) above the median of the previous 2 minutes
  voice_raise - energy in the 2-4 kHz band (where a raised/strained voice
                gets its edge) above its own 2-minute median
  rise        - quiet-to-loud transition: loudness of the next 1s minus the
                previous 2s
  burst       - spectral flux: lots of sudden broadband change (laughter,
                shouting, crowd noise, crashes). A heuristic, not a
                laughter detector.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

SR = 16000
HOP_S = 0.1
BASELINE_S = 120.0


def _ffmpeg() -> str:
    try:
        import clip
        return clip.FFMPEG_BIN
    except Exception:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()


def load_audio(path: Path, sr: int = SR) -> np.ndarray:
    cmd = [_ffmpeg(), "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    out = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32)


def _rolling_past_median(x: np.ndarray, win: int, step: int = 10) -> np.ndarray:
    """Median of the previous `win` frames for each frame (computed every
    `step` frames and held, which is plenty for a 2-minute baseline)."""
    out = np.empty_like(x)
    first = np.median(x[:win]) if len(x) else 0.0
    for i in range(0, len(x), step):
        lo = max(0, i - win)
        out[i:i + step] = np.median(x[lo:i]) if i - lo >= 20 else first
    return out


def _z(x: np.ndarray) -> np.ndarray:
    """Robust 0..1 scale: 0 at the median, 1 at the 99th percentile."""
    lo, hi = np.percentile(x, 50), np.percentile(x, 99)
    return np.clip((x - lo) / (hi - lo + 1e-9), 0, 1)


def _smooth(x: np.ndarray, frames: int) -> np.ndarray:
    if frames <= 1:
        return x
    k = np.ones(frames) / frames
    return np.convolve(x, k, mode="same")


def excitement_curve(path: Path, cache: bool = True) -> dict:
    """Returns {"hop": 0.1, "score": array (0..1 per 0.1s frame), and each
    feature array}. Cached next to the video as <video>.excite.npz."""
    path = Path(path)
    cache_path = path.with_name(path.stem + ".excite.npz")
    if cache and cache_path.exists() and cache_path.stat().st_mtime >= path.stat().st_mtime:
        d = np.load(cache_path)
        return {k: d[k] for k in d.files} | {"hop": HOP_S}

    import librosa

    y = load_audio(path)
    hop = int(SR * HOP_S)
    n_fft = 2048
    S = np.abs(librosa.stft(y, n_fft=n_fft, hop_length=hop, center=True)) ** 2
    freqs = librosa.fft_frequencies(sr=SR, n_fft=n_fft)
    total = S.sum(axis=0) + 1e-10
    band = S[(freqs >= 2000) & (freqs <= 4000)].sum(axis=0) + 1e-10
    loud_db = 10 * np.log10(total)
    band_db = 10 * np.log10(band)
    win = int(BASELINE_S / HOP_S)

    loud_jump = loud_db - _rolling_past_median(loud_db, win)
    voice_raise = band_db - _rolling_past_median(band_db, win)
    # quiet -> loud: next 1s vs previous 2s
    k1, k2 = int(1 / HOP_S), int(2 / HOP_S)
    c = np.concatenate([[0.0], np.cumsum(loud_db)])
    idx = np.arange(len(loud_db))
    nxt = (c[np.minimum(idx + k1, len(loud_db))] - c[idx]) / np.maximum(1, np.minimum(idx + k1, len(loud_db)) - idx)
    prv = (c[idx] - c[np.maximum(idx - k2, 0)]) / np.maximum(1, idx - np.maximum(idx - k2, 0))
    rise = nxt - prv
    flux = np.r_[0.0, np.sqrt(np.maximum(0, np.diff(np.log1p(S), axis=1)).sum(axis=0))[:]]
    flux = flux[:len(loud_db)]
    burst = flux - _rolling_past_median(flux, win)

    feats = {"loud_jump": _z(_smooth(loud_jump, 5)), "voice_raise": _z(_smooth(voice_raise, 5)),
             "rise": _z(_smooth(rise, 3)), "burst": _z(_smooth(burst, 5))}
    score = (0.35 * feats["loud_jump"] + 0.30 * feats["voice_raise"] + 0.15 * feats["rise"]
             + 0.20 * feats["burst"])
    # silence can't be exciting however it compares to its baseline
    score[loud_db < np.percentile(loud_db, 10)] = 0
    score = _smooth(score, 7)
    lo, hi = np.percentile(score, 50), np.percentile(score, 99.9)
    score = np.clip((score - lo) / (hi - lo + 1e-9), 0, 1)   # only the very top touches 1.0
    out = {"score": score.astype(np.float32), **{k: v.astype(np.float32) for k, v in feats.items()}}
    if cache:
        try:
            np.savez_compressed(cache_path, **out)
        except OSError:
            pass
    return out | {"hop": HOP_S}


def per_second(curve: dict, key: str = "score", n_seconds: int | None = None) -> np.ndarray:
    """Mean of the 0.1s curve over each second (a 1-second burst, not a click)."""
    x = curve[key]
    per = int(round(1 / curve["hop"]))
    n = len(x) // per
    sec = x[:n * per].reshape(n, per).mean(axis=1)
    if n_seconds is not None:
        sec = np.pad(sec, (0, max(0, n_seconds - len(sec))))[:n_seconds]
    return sec


def value_at(curve: dict, t: float, radius: float = 0.0, key: str = "score") -> float:
    x = curve[key]
    a = max(0, int((t - radius) / curve["hop"]))
    b = min(len(x), int((t + radius) / curve["hop"]) + 1)
    return float(x[a:b].max()) if b > a else 0.0


def loudest_near(curve: dict, t: float, before: float = 1.5, after: float = 2.5) -> float:
    """Time of the strongest audio frame near t (to pin a peak to the actual
    scream rather than the first word of the sentence)."""
    x = curve["score"]
    a = max(0, int((t - before) / curve["hop"]))
    b = min(len(x), int((t + after) / curve["hop"]) + 1)
    if b <= a:
        return t
    return (a + int(np.argmax(x[a:b]))) * curve["hop"]


def peaks(curve: dict, n: int = 20, min_gap_s: float = 25.0, exclude=None) -> list:
    """Top-n moments of the per-second curve at least min_gap_s apart:
    [(t_seconds, score)]. `exclude(t) -> bool` skips intro/ads/outro."""
    sec = per_second(curve)
    order = np.argsort(-sec)
    out = []
    for t in order:
        if len(out) >= n or sec[t] <= 0:
            break
        if exclude and exclude(float(t)):
            continue
        if any(abs(t - o) < min_gap_s for o, _ in out):
            continue
        out.append((float(t), float(sec[t])))
    return out
