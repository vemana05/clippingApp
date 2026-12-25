"""velocity edit: film beat -> scene beat. Everything bursts exactly on the beat, then hangs slow (the wind-up) until the next one.
Whole beats always map to whole beats, so anything that lands on a beat in the scene lands on the music."""
import math
#      slow speed after (big beat, small beat); beats counted from the start of the shot; lower = harder burst on the beat
W = {'army': (.35, .60), 'charge': (.25, .50), 'clash': (.22, .30), 'whip': (.25, .35), 'tusk': (.30, .65), 'run': (.22, .32), 'rear': (.35, .60), 'rear2': (.25, .60), 'hit': (.18, .45), 'ring': (.35, .60), 'burst': (.22, .30), 'flee': (.25, .50)}
A = 5.0
def _p(shot, b, b0):
    x = b - b0; n = math.floor(x + 1e-9); s = W[shot][n % 2]; return n, max(0, x - n), s, (1 - s) / (1 - math.exp(-A))
def warp(shot, b, b0):
    if shot == 'leap':
        x = (b - b0) / 3; n = math.floor(x); p = x - n; k, c = .72, .50; return b0 + 3 * (n + p - k / (2 * math.pi) * (math.sin(2 * math.pi * (p - c)) + math.sin(2 * math.pi * c)))
    if shot not in W: return b
    n, p, s, C = _p(shot, b, b0); return b0 + n + s * p + C * (1 - math.exp(-A * p))
def speed(shot, b, b0):
    if shot == 'leap': return 1 - .72 * math.cos(2 * math.pi * ((b - b0) / 3 - .50))
    if shot not in W: return 1
    n, p, s, C = _p(shot, b, b0); return s + C * A * math.exp(-A * p)
if __name__ == '__main__':
    for S in W: assert all(abs(warp(S, k, 0) - k) < 1e-6 for k in range(5)) and all(warp(S, (i + 1) / 50, 0) > warp(S, i / 50, 0) for i in range(250)), S
    print('ok, peak speed', round(speed('clash', 0, 0), 2))
