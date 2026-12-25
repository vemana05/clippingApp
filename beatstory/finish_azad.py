"""Azad film: same finishing as finish_pratap.py with its own order, captions, beat map and song. usage as finish_pratap.py (montagem_polychrome_super_slowed.wav, first beat .131)"""
import os
_h0 = os.path.dirname(os.path.abspath(__file__)); _s = open(_h0 + '/finish_pratap.py').read()
def _sub(a, z, new):
    global _s
    i = _s.index(a); j = _s.index(z, i + len(a)); _s = _s[:i] + new + _s[j:]
def _rep(a, b):
    global _s
    assert _s.count(a) >= 1, a; _s = _s.replace(a, b)
_rep('import warp\n', 'import warp_a as warp\n')
_sub('EDIT = [', 'CUTS =', '''EDIT = [(a, b, s, a) for s, (a, b) in {'hook': (0, 4), 'court': (4, 7), 'answer': (7, 13), 'lash': (13, 19), 'grown': (19, 24), 'train': (24, 29), 'rail': (29, 36), 'hunt': (36, 40), 'vow': (40, 45), 'trap': (45, 49), 'pinned': (49, 53), 'friend': (53, 57), 'alone': (57, 62), 'storm': (62, 67), 'count': (67, 72), 'last': (72, 80), 'birds': (80, 84), 'finale': (84, 92)}.items()]
''')
_sub('_h(0, 8, .42', 'def beat_hit', '''_h(0, 7, .42, .22); _h(7, 13, .55, .70); _h(13, 19, 1.3, 1.0); _h(19, 24, 1.1, .7); _h(24, 29, 1.2, .95); _h(29, 36, 1.1, .8); _h(36, 40, 1.1, .85); _h(40, 44, .6, .4); _h(44, 45, .25); _h(45, 49, 1.3, .9); _h(49, 57, 1.1, .8); _h(57, 62, 1.2, 1.0); _h(62, 67, 1.1, .9); _h(67, 80, .32, .18); _h(80, 92, .30, .18)
HITS.update({33: 1.3, 70: .8, 80: 1.1, 88: .7}); HITS.update({q + .5: .45 for q in (49, 50, 51, 52, 63, 65)})
''')
_sub('QUIET =', 'def shot(', '''QUIET = [(0, 12.99), (43.5, 45), (67, 80), (80.5, 92)]
BIG = {13: 1.0, 24: .5, 33: .6, 45: 1.0, 57: .5, 80: .5}
NIGHT = {'rail', 'hunt', 'vow'}
CAPS = []
RAYS = {'hook': (.4, .35), 'grown': (.6, .35), 'last': (.4, .3), 'finale': (.42, .45), 'birds': (.4, .4)}
''')
_sub('GALLOP = {', '\n', 'GALLOP = {}'); _sub('STOMP = {', '\n', "STOMP = {'hunt': .4}"); _sub('BOLTS = {', '\n', 'BOLTS = {}'); _sub('IMPACT = {', '\n', 'IMPACT = {13: 1, 33: .7, 45: 1}')
_rep("{0: 0, 13: .92, 45: .9, 21: .35, 41: .35, 49: .3, 53: .35, 65: .3, 72: .12, 78: .15, 84: .2}", "{0: 0, 13: .92, 24: .3, 45: .92, 57: .3, 72: .10, 80: .5, 84: .35}")
_rep('((12.6, 13), (44.4, 45))', '((12.6, 13), (44.4, 45), (79.0, 80))'); _rep('b < 78 else 0', 'b < 200 else 0'); _rep("('charge', 'finale', 'shrine', 'kneel')", "('finale', 'last')"); _rep("STEADY = ('clash', 'whip', 'burst', 'run')", "STEADY = ('alone', 'storm')"); _rep("or (S == 'rear' and b < 39.5)", '')
_sub('def caption(b):', 'def one(a):', "import captions; caption = captions.make('azad', font, W, H)      # the words are in captions.py\n")
exec(compile(_s, _h0 + '/finish_azad_src.py', 'exec'))
