"""Makes the app's extra creature sounds into the kit (growl, stomp, transform). Run with the kit's python:
   .bin/town_kit/.venv/bin/python town/kit_assets/make_sfx.py"""
import os
import wave

import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "..", ".bin", "town_kit", "assets", "sfx")
SR = 44100
rs = np.random.RandomState(7)


def save(name, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", ""))
        w.writeframes((x * 32767).astype("<i2").tobytes())


def lp(x, n):
    return np.convolve(x, np.ones(n) / n, "same")


for i in range(3):                                   # a low, throaty, wobbling growl
    d = 1.6 + 0.3 * i
    t = np.arange(int(d * SR)) / SR
    ph = 2 * np.pi * np.cumsum(62 + 8 * i + 6 * np.sin(2 * np.pi * 5.5 * t)) / SR
    saw = sum(np.sin(k * ph) / k for k in range(1, 14))
    rasp = lp(rs.randn(len(t)), 40) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t))
    save(f"growl_{i}.wav", (saw * 0.8 + rasp * 1.2) * np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.5))
for i in range(3):                                   # a heavy footstep
    t = np.arange(int(0.7 * SR)) / SR
    save(f"stomp_{i}.wav", np.sin(2 * np.pi * (48 - 20 * t) * t) * np.exp(-t * 7) + lp(rs.randn(len(t)), 120) * np.exp(-t * 12) * 0.8)
d = 2.2                                              # a rising rumble for the transformation
t = np.arange(int(d * SR)) / SR
ph = 2 * np.pi * np.cumsum(40 + 90 * (t / d) ** 2) / SR
save("transform_0.wav", (np.sin(ph) + 0.5 * np.sin(2 * ph) + lp(rs.randn(len(t)), 60) * 0.9)
     * np.minimum(1, t / 0.3) * np.minimum(1, (d - t) / 0.25))
print("creature sounds made")
