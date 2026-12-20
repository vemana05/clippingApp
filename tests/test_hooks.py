"""
Deterministic checks for hooks/ (no LLM, no network).
Run: ./venv/bin/python tests/test_hooks.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import hooks  # noqa: E402
from hooks import audio, picker  # noqa: E402

TMP = Path(tempfile.mkdtemp())


def make_words():
    """Sentences of 6 words, 2 words/second, 0.5s pause between sentences."""
    words, t = [], 0.0
    for s in range(40):
        for k in range(6):
            tok = f"w{s}_{k}" + ("." if k == 5 else "")
            words.append({"word": tok.capitalize() if k == 0 else tok, "start": t, "end": t + 0.4})
            t += 0.5
        t += 0.5
    return words


def test_validate():
    words = make_words()
    sents = picker._sentences(words)
    assert len(sents) == 40, len(sents)
    exc = [False] * len(sents)
    # start mid-sentence (word 63 = sentence 10, word 3) snaps back to the sentence start (word 60)
    m = picker._validate({"start_word": 63, "peak_word": 70, "end_word": 95}, words, sents, 0, 239, exc)
    assert m and m["w0"] == 60 and words[m["w0"]]["word"].startswith("W10"), m
    assert m["w1"] >= 95 and words[m["w1"]]["word"].endswith(".") and m["start"] < m["peak"] < m["end"]
    assert picker.finished_length(words, m["start"], m["end"]) >= picker.MIN_CLIP_S
    # numbers outside the passage are rejected
    assert picker._validate({"start_word": 5, "peak_word": 6, "end_word": 400}, words, sents, 0, 239, exc) is None
    # a peak far after the start pulls the start forward (max lead)
    m = picker._validate({"start_word": 0, "peak_word": 90, "end_word": 100}, words, sents, 0, 239, exc)
    assert m["peak"] - words[m["w0"]]["start"] <= picker.MAX_LEAD_S, m
    # too short grows by whole sentences
    m = picker._validate({"start_word": 60, "peak_word": 61, "end_word": 62}, words, sents, 0, 239, exc)
    assert picker.finished_length(words, m["start"], m["end"]) >= picker.MIN_CLIP_S, m
    assert words[m["w1"]]["word"].endswith(".") and m["peak"] - m["start"] <= picker.MAX_LEAD_S + 0.5, m
    # excluded zone (sponsor read) rejected
    exc2 = [i == 11 for i in range(len(sents))]
    assert picker._validate({"start_word": 60, "peak_word": 70, "end_word": 80}, words, sents, 0, 239, exc2) is None
    print("1. word-number validation + sentence snapping: ok")


def test_hook_cleaning_and_cues():
    assert picker._clean_hook('"He did NOT expect this"') == "He did NOT expect this"
    assert picker._clean_hook("#fyp crazy") is None
    assert picker._clean_hook("wow") is None
    w = [{"word": "Oh", "start": 3.0, "end": 3.2}, {"word": "my", "start": 3.2, "end": 3.4},
         {"word": "god!", "start": 3.4, "end": 3.6}, {"word": "okay", "start": 20.0, "end": 20.2}]
    cue = picker.transcript_cues(w, 30)
    assert cue[3] > cue[20], cue
    print("2. hook cleaning + transcript cues: ok")


def test_audio_peak():
    """60s of quiet talk-level noise with a loud 2-second burst at 40s."""
    sr = 16000
    rng = np.random.default_rng(0)
    y = 0.02 * rng.standard_normal(sr * 60).astype(np.float32)
    y[40 * sr:42 * sr] += 0.5 * np.sin(2 * np.pi * 3000 * np.arange(2 * sr) / sr).astype(np.float32)
    wav = TMP / "burst.f32"
    y.tofile(wav)
    out = TMP / "burst.wav"
    subprocess.run([audio._ffmpeg(), "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", str(wav),
                    str(out)], check=True)
    c = hooks.excitement_curve(out, cache=False)
    pk = audio.peaks(c, n=3)
    assert pk and 38 <= pk[0][0] <= 43, pk
    t = audio.loudest_near(c, 39.0)
    assert 39.5 <= t <= 42.5, t
    print(f"3. audio excitement finds the burst at {pk[0][0]:.0f}s: ok")


def test_metadata():
    v = TMP / "clip.mp4"
    v.write_bytes(b"")
    p = hooks.write_metadata(v, video_type="streamer_clip", hook_text="He did NOT expect this", hook_version="B",
                             start=1.0, end=30.0, hashtags=["#a"])
    d = hooks.read_metadata(v)
    assert p.name == "clip.meta.json" and d["schema"] == "clip-meta/1" and d["hook_version"] == "B"
    assert d["ai_generated"] is False and d["extra"] == {} and "caption" in d
    try:
        hooks.write_metadata(v, hookversion="A")
        raise AssertionError("typo accepted")
    except ValueError:
        pass
    print("4. metadata file format: ok")


def test_replay_curve():
    info = {"heatmap": [{"start_time": i * 10, "end_time": i * 10 + 10, "value": 0.2 + (0.8 if i == 30 else 0)}
                        for i in range(60)]}
    rc = picker.replay_curve(info, 600)
    assert int(np.argmax(rc)) // 10 == 30 and rc.max() > 0.99, (np.argmax(rc), rc.max())
    assert picker.replay_curve({}, 600) is None
    print("5. Most Replayed curve: ok")


if __name__ == "__main__":
    test_validate()
    test_hook_cleaning_and_cues()
    test_audio_peak()
    test_metadata()
    test_replay_curve()
    print("\nALL HOOKS TESTS PASSED")
