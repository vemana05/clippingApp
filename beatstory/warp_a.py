"""velocity edit for the Azad film: bursts on the beat"""
import math
#      period, slow speed (big, small)
W = {'lash': (1, .30, .45), 'grown': (1, .35, .50), 'train': (1, .25, .45), 'rail': (1, .35, .50), 'hunt': (1, .25, .45), 'trap': (1, .25, .45), 'pinned': (1, .25, .40), 'friend': (1, .30, .45), 'alone': (1, .22, .32), 'storm': (1, .22, .32), 'birds': (4, .40, .40)}
def _p(s, b, b0):
    P, *k = W[s]; A = 5.0 if P < 3 else 4.0; x = (b - b0) / P; n = math.floor(x + 1e-9); v = k[n % 2]; return P, A, n, max(0, x - n), v, (1 - v) / (1 - math.exp(-A))
def warp(s, b, b0):
    if s not in W: return b
    P, A, n, p, v, C = _p(s, b, b0); return b0 + P * (n + v * p + C * (1 - math.exp(-A * p)))
def speed(s, b, b0):
    if s not in W: return 1
    P, A, n, p, v, C = _p(s, b, b0); return v + C * A * math.exp(-A * p)
