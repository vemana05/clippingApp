"""Narration for an "In this town" video: free Kokoro "Adam" voice, sped up 1.1x the way the trend does it
(speed and pitch both rise). Measured as the closest free match to the trend's narrator.

    .bin/town_kit/.venv/bin/python town/make_voice.py <clip folder>      -> <clip>/audio/vo_raw.mp3 (from script.txt)
"""
import os, subprocess, sys, wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEED = 1.1


def main(clip):
    from kokoro_onnx import Kokoro
    text = open(os.path.join(clip, "script.txt"), encoding="utf8").read()
    k = Kokoro(os.path.join(ROOT, ".bin", "voices", "kokoro.onnx"), os.path.join(ROOT, ".bin", "voices", "voices.bin"))
    samples, rate = k.create(text, voice="am_adam", lang="en-us", speed=1.0)
    os.makedirs(os.path.join(clip, "audio"), exist_ok=True)
    wav = os.path.join(clip, "audio", "vo_adam.wav")
    with wave.open(wav, "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes((samples.clip(-1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run([os.path.join(ROOT, ".bin", "ffmpeg"), "-loglevel", "error", "-y", "-i", wav,
                    "-af", "asetrate=%d,aresample=44100" % int(rate * SPEED), "-b:a", "192k",
                    os.path.join(clip, "audio", "vo_raw.mp3")], check=True)
    os.remove(wav)


if __name__ == "__main__":
    main(sys.argv[1])
