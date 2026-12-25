"""velocity edit for the Udham film: the song hits hardest on the first two beats of every bar"""
import math
W = {'garden': (1, .55, .75), 'gate': (1, .25, .35), 'fire': (1, .25, .35), 'after': (2, .5, .5), 'stamp': (1, .45, .6), 'ship': (1, .40, .60), 'jail': (1, .40, .60), 'road': (1, .45, .60), 'stage': (1, .45, .60), 'birds': (1, .30, .45), 'home': (2, .5, .5)}
def _p(s, b, b0):
    P, *k = W[s]; A = 5.0; x = (b - b0) / P; n = math.floor(x + 1e-9); v = k[n % 2]; return P, A, n, max(0, x - n), v, (1 - v) / (1 - math.exp(-A))
def warp(s, b, b0):
    if s not in W: return b
    P, A, n, p, v, C = _p(s, b, b0); return b0 + P * (n + v * p + C * (1 - math.exp(-A * p)))
def speed(s, b, b0):
    if s not in W: return 1
    P, A, n, p, v, C = _p(s, b, b0); return v + C * A * math.exp(-A * p)
