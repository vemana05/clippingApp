"""Tanaji film: same finishing as finish_pratap.py with its own order, captions, beat map and song. usage as finish_pratap.py (song shivaji_film_sound.wav, first beat 0.05)"""
import os
_h0 = os.path.dirname(os.path.abspath(__file__)); _s = open(_h0 + '/finish_pratap.py').read()
def _sub(a, z, new):
    global _s
    i = _s.index(a); j = _s.index(z, i + len(a)); _s = _s[:i] + new + _s[j:]
def _rep(a, b):
    global _s
    assert _s.count(a) >= 1, a; _s = _s.replace(a, b)
_rep('import warp\n', 'import warp_t as warp\n'); _rep('BEAT = 60 / 98.25', 'BEAT = .534182')
_sub('EDIT = [', 'CUTS =', """EDIT = [(a, b, s, a) for s, (a, b) in {'break': (0, 4), 'arm': (4, 7), 'wedding': (7, 11), 'summon': (11, 13), 'vow': (13, 15), 'ride': (15, 20), 'cliff': (20, 23), 'climb': (23, 28), 'over': (28, 32), 'gate': (32, 36), 'melee': (36, 42), 'powder': (42, 45), 'roof': (45, 49), 'uday': (49, 53), 'clash': (53, 59), 'cloth': (59, 62), 'clash2': (62, 67), 'duel': (67, 74), 'fall': (74, 79), 'lion': (79, 90), 'taken': (90, 97)}.items()]
""")
_rep('END = 92', 'END = 97')
_sub('_h(0, 8, .42', 'def beat_hit', """_h(0, 4, .6, .6); _h(4, 7, .42, .24); _h(7, 15, .40, .22); _h(15, 20, 1.2, .9); _h(20, 28, 1.0, .75); _h(28, 36, 1.2, .95); _h(36, 45, 1.2, .95); _h(45, 49, 1.0, .6); _h(49, 53, 1.0, .7); _h(53, 59, 1.1, .95); _h(59, 62, .8, .6); _h(62, 74, 1.25, 1.05); _h(74, 79, .7, .4); _h(79, 97, .30, .18)
HITS.update({0: .9, 1: .7, 2: 1.3, 14: .8, 15: 1.3, 28: 1.3, 32: 1.3, 42: 1.3, 47: 1.2, 49: 1.2, 58: 1.3, 62: 1.3, 75: 1.3, 95: 1.3})
""")
_sub('QUIET =', 'def shot(', """QUIET = [(2.8, 14.99), (79, 94.9)]
BIG = {2: .8, 15: 1.0, 28: .7, 32: .8, 42: .9, 53: .6, 62: .9, 75: .8, 95: 1.0}
NIGHT = {s for a, b, s, c in EDIT if s != 'lion'}
CAPS = []
RAYS = {'lion': (.45, .5), 'taken': (.5, .5)}
""")
_sub('GALLOP = {', '\n', "GALLOP = {'ride': 1.0}"); _sub('STOMP = {', '\n', "STOMP = {'powder': .5}"); _sub('BOLTS = {', '\n', 'BOLTS = {20: 1, 21: 2, 22: 4, 45: 5, 47: 6, 48: 9}'); _sub('IMPACT = {', '\n', 'IMPACT = {2: .9, 15: .9, 28: .6, 32: .9, 42: 1, 58: 1, 75: 1, 95: 1}')
_rep("{0: 0, 13: .92, 45: .9, 21: .35, 41: .35, 49: .3, 53: .35, 65: .3, 72: .12, 78: .15, 84: .2}", "{0: .3, 7: .15, 15: .92, 20: .4, 28: .8, 32: .8, 42: .8, 49: .5, 62: .92, 74: .3, 79: .12, 90: .2}")
_rep('((12.6, 13), (44.4, 45))', '((14.6, 15), (61.6, 62), (94.6, 95))'); _rep('b > 90.6', 'b > 96'); _rep('((b - 90.6) / 1.4)', '((b - 96) / 1.0)'); _rep('e[1] < 92', 'e[1] < 97'); _rep('b < 78 else 0', 'b < 200 else 0'); _rep("('charge', 'finale', 'shrine', 'kneel')", "('wedding', 'lion')"); _rep("STEADY = ('clash', 'whip', 'burst', 'run')", "STEADY = ('melee', 'clash', 'clash2', 'over')")
_rep("or (S == 'rear' and b < 39.5)", '')
_sub('def caption(b):', 'def one(a):', "import captions; caption = captions.make('tanaji', font, W, H)      # the words are in captions.py\n")
exec(compile(_s, _h0 + '/finish_tanaji_src.py', 'exec'))
