"""velocity edit for the Tanaji film: bursts on the beat"""
import math
#      period, slow speed (big, small)
W = {'ride': (1, .28, .50), 'climb': (1, .35, .50), 'over': (1, .22, .45), 'gate': (1, .25, .45), 'melee': (1, .25, .30), 'powder': (1, .22, .40), 'roof': (2, .35, .35), 'uday': (2, .35, .35), 'clash': (1, .22, .32), 'clash2': (1, .20, .30), 'duel': (1, .20, .30), 'fall': (5, .50, .50)}
def _p(s, b, b0):
    P, *k = W[s]; A = 5.0 if P < 3 else 4.0; x = (b - b0) / P; n = math.floor(x + 1e-9); v = k[n % 2]; return P, A, n, max(0, x - n), v, (1 - v) / (1 - math.exp(-A))
def warp(s, b, b0):
    if s not in W: return b
    P, A, n, p, v, C = _p(s, b, b0); return b0 + P * (n + v * p + C * (1 - math.exp(-A * p)))
def speed(s, b, b0):
    if s not in W: return 1
    P, A, n, p, v, C = _p(s, b, b0); return v + C * A * math.exp(-A * p)
