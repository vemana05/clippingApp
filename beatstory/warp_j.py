"""velocity edit for the Raju film: bursts on the beat"""
import math
#      period, slow speed (big, small)
W = {'labour': (1, .35, .50), 'raju': (1, .30, .45), 'teach': (1, .30, .40), 'letter': (1, .35, .50), 'charge': (1, .25, .45), 'raid': (1, .25, .35), 'guns': (1, .40, .55), 'army': (1, .30, .50), 'ambush': (1, .25, .40), 'reward': (1, .35, .50), 'years': (1, .28, .45), 'caught': (1, .35, .50)}
def _p(s, b, b0):
    P, *k = W[s]; A = 5.0 if P < 3 else 4.0; x = (b - b0) / P; n = math.floor(x + 1e-9); v = k[n % 2]; return P, A, n, max(0, x - n), v, (1 - v) / (1 - math.exp(-A))
def warp(s, b, b0):
    if s not in W: return b
    P, A, n, p, v, C = _p(s, b, b0); return b0 + P * (n + v * p + C * (1 - math.exp(-A * p)))
def speed(s, b, b0):
    if s not in W: return 1
    P, A, n, p, v, C = _p(s, b, b0); return v + C * A * math.exp(-A * p)
