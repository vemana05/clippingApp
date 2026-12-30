"""beat movement for any film: burst exactly on the beat, then a slow wind-up. W = {shot: (period in beats, slow speed on big beats, on small beats)}"""
import math
def _p(W, s, b, b0):
    P, *k = W[s]; A = 5.0 if P < 3 else 4.0; x = (b - b0) / P; n = math.floor(x + 1e-9); v = k[n % 2]; return P, A, n, max(0, x - n), v, (1 - v) / (1 - math.exp(-A))
def warp(W, s, b, b0):
    if s not in W: return b
    P, A, n, p, v, C = _p(W, s, b, b0); return b0 + P * (n + v * p + C * (1 - math.exp(-A * p)))
def speed(W, s, b, b0):
    if s not in W: return 1
    P, A, n, p, v, C = _p(W, s, b, b0); return v + C * A * math.exp(-A * p)
