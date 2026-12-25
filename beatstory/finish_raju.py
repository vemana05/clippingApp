"""Raju film: same finishing as finish_pratap.py with its own order, captions, beat map and song. usage as finish_pratap.py (shivaji_film_sound.wav, first beat .05)"""
import os
_h0 = os.path.dirname(os.path.abspath(__file__)); _s = open(_h0 + '/finish_pratap.py').read()
def _sub(a, z, new):
    global _s
    i = _s.index(a); j = _s.index(z, i + len(a)); _s = _s[:i] + new + _s[j:]
def _rep(a, b):
    global _s
    assert _s.count(a) >= 1, a; _s = _s.replace(a, b)
_rep('import warp\n', 'import warp_j as warp\n'); _rep('BEAT = 60 / 98.25', 'BEAT = .534182')
_sub('EDIT = [', 'CUTS =', '''EDIT = [(a, b, s, a) for s, (a, b) in {'flight': (0, 4), 'eyes': (4, 8), 'ban': (8, 12), 'labour': (12, 15), 'raju': (15, 20), 'teach': (20, 26), 'letter': (26, 31), 'charge': (31, 37), 'raid': (37, 43), 'guns': (43, 48), 'army': (48, 53), 'ambush': (53, 60), 'reward': (60, 65), 'years': (65, 72), 'caught': (72, 79), 'tree': (79, 85), 'fallen': (85, 88), 'forest': (88, 97)}.items()]
''')
_rep('END = 92', 'END = 97')
_sub('_h(0, 8, .42', 'def beat_hit', '''_h(0, 8, .42, .24); _h(8, 12, .45, .28); _h(12, 15, .8); _h(15, 20, 1.2, .8); _h(20, 31, 1.05, .8); _h(31, 37, 1.2, .9); _h(37, 43, 1.1, .95); _h(43, 48, .8, .6); _h(48, 53, 1.1, .75); _h(53, 60, 1.2, .95); _h(60, 65, .9, .65); _h(65, 72, 1.1, .85); _h(72, 79, 1.0, .7); _h(79, 97, .30, .18)
HITS.update({4: .7, 27: 1.3, 63: 1.2, 86: .7, 95: 1.3}); HITS.update({q + .5: .45 for q in (33, 53, 55, 57)})
''')
_sub('QUIET =', 'def shot(', '''QUIET = [(0, 14.99), (79, 94.9)]
BIG = {15: 1.0, 31: .7, 37: .5, 53: .6, 95: 1.0}
NIGHT = {'flight', 'eyes', 'years', 'letter', 'charge', 'raid', 'guns', 'reward', 'forest', 'fallen'}
CAPS = []
RAYS = {'raju': (.4, .3), 'teach': (.4, .3), 'forest': (.5, .42), 'tree': (.35, .42), 'caught': (.4, .4), 'army': (.5, .35)}
''')
_sub('GALLOP = {', '\n', 'GALLOP = {}'); _sub('STOMP = {', '\n', "STOMP = {'army': .4}"); _sub('BOLTS = {', '\n', 'BOLTS = {66: 1, 68: 2, 70: 3}'); _sub('IMPACT = {', '\n', 'IMPACT = {15: .8, 31: .7, 53: .7, 95: .8}')
_rep("{0: 0, 13: .92, 45: .9, 21: .35, 41: .35, 49: .3, 53: .35, 65: .3, 72: .12, 78: .15, 84: .2}", "{0: 0, 15: .92, 31: .6, 37: .3, 53: .5, 65: .3, 79: .12, 88: .2}")
_rep('((12.6, 13), (44.4, 45))', '((14.6, 15), (87.6, 88))'); _rep('b > 90.6', 'b > 96'); _rep('((b - 90.6) / 1.4)', '((b - 96) / 1.0)'); _rep('e[1] < 92', 'e[1] < 97'); _rep('b < 78 else 0', 'b < 200 else 0'); _rep("('charge', 'finale', 'shrine', 'kneel')", "('tree', 'raju')"); _rep("STEADY = ('clash', 'whip', 'burst', 'run')", "STEADY = ('raid',)"); _rep("or (S == 'rear' and b < 39.5)", '')
_sub('def caption(b):', 'def one(a):', "import captions; caption = captions.make('raju', font, W, H)      # the words are in captions.py\n")
exec(compile(_s, _h0 + '/finish_raju_src.py', 'exec'))
