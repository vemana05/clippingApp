"""velocity edit for the Rani film: bursts on the beat; after beat 80 the song only hits every second beat, so the bursts do too"""
import math
#      period, slow speed (big, small)
W = {'hook': (4, .45, .45), 'take': (2, .45, .45), 'siege': (1, .30, .50), 'wall': (1, .30, .50), 'duel': (1, .25, .30), 'breach': (1, .22, .45), 'ride': (1, .28, .50), 'edge': (2, .30, .30), 'leap': (4, .30, .30), 'escape': (1, .30, .45), 'last': (2, .16, .16)}
def _p(s, b, b0):
    P, *k = W[s]; A = 5.0 if P < 3 else 4.0; x = (b - b0) / P; n = math.floor(x + 1e-9); v = k[n % 2]; return P, A, n, max(0, x - n), v, (1 - v) / (1 - math.exp(-A))
def warp(s, b, b0):
    if s not in W: return b
    P, A, n, p, v, C = _p(s, b, b0); return b0 + P * (n + v * p + C * (1 - math.exp(-A * p)))
def speed(s, b, b0):
    if s not in W: return 1
    P, A, n, p, v, C = _p(s, b, b0); return v + C * A * math.exp(-A * p)
