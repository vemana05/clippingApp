"""Rani film: same finishing as finish_pratap.py with its own order, captions, beat map and song. usage as finish_pratap.py"""
import os, re
_h0 = os.path.dirname(os.path.abspath(__file__)); _s = open(_h0 + '/finish_pratap.py').read()
def _sub(a, z, new):
    global _s
    i = _s.index(a); j = _s.index(z, i + len(a)); _s = _s[:i] + new + _s[j:]
def _rep(a, b):
    global _s
    assert _s.count(a) >= 1, a; _s = _s.replace(a, b)
_rep('import warp\n', 'import warp_r as warp\n'); _rep('BEAT = 60 / 98.25', 'BEAT = 60 / 118.84')
_sub('EDIT = [', 'CUTS =', '''EDIT = [(a, b, s, a) for s, (a, b) in {'hook': (0, 11), 'cradle': (11, 17), 'adopt': (17, 22), 'king': (22, 26), 'claim': (26, 34), 'take': (34, 39), 'turn': (39, 44), 'siege': (44, 50), 'duel': (50, 58), 'breach': (58, 63), 'tie': (63, 70), 'ride': (70, 76), 'edge': (76, 80), 'leap': (80, 88), 'escape': (88, 94), 'last': (94, 102), 'fallen': (102, 107), 'lived': (107, 112), 'statue': (112, 117)}.items()]
''')
_rep('END = 92', 'END = 117')
_sub('_h(0, 8, .42', 'def beat_hit', '''_h(0, 1, 1.0); _h(1, 7, .16); _h(7, 11, 1.2, 1.0, .35, .4); _h(11, 17, .55, .35); _h(17, 22, .7, .4); _h(22, 26, .6, .4); _h(26, 34, .75, .5); _h(34, 39, .95, .6); _h(39, 44, .8); _h(44, 50, 1.05, .75); _h(50, 58, 1.1, .95); _h(58, 63, 1.0, .8); _h(63, 70, .75, .5); _h(70, 76, 1.1, .95); _h(76, 80, .95, .45); _h(80, 88, .45, .08); _h(88, 94, 1.0, .9); _h(94, 102, 1.3, .10); _h(102, 107, .5, .12); _h(107, 117, .45, .30)
HITS.update({22: .9, 31: 1.1, 41: 1.25, 43: 1.1, 58: 1.3, 67: 1.2, 80: 1.3, 86.5: .5, 88: 1.3, 102: 1.3, 107: .8, 109: .7, 112: .8, 115: .7, 53.5: .55, 57.5: .55, 75.5: .55})
''')
_sub('QUIET =', 'def shot(', '''QUIET = [(1, 6.9), (11, 17), (22.5, 25.9), (80.5, 87.9), (102.5, 117)]
BIG = {7: .8, 41: .8, 50: .5, 58: 1.0, 67: .5, 80: 1.0, 88: .8, 94: .7, 98: .6, 102: .8}
NIGHT = {'hook', 'cradle', 'king', 'claim', 'duel', 'breach', 'tie', 'ride', 'edge', 'leap', 'escape'}
CAPS = [(0, 11, .74, [(0, 'SHE FOUGHT AN EMPIRE', 100, WHITE), (4, 'WITH HER SON', 104, WHITE), (7, 'TIED TO HER BACK.', 126, GOLD)]), (11, 17, .75, [(11, "THE QUEEN'S ONLY BABY DIED.", 76, WHITE), (14, 'NO HEIR TO THE THRONE.', 90, RED)]), (17, 22, .76, [(17, 'SO SHE AND THE KING', 90, WHITE), (19, 'ADOPTED A SON.', 128, GOLD)]), (22, 26, .77, [(22, 'THEN HER HUSBAND,', 92, WHITE), (23, 'THE KING, DIED.', 122, RED)]),
        (26, 30, .75, [(26, 'THE BRITISH SAID THE BOY', 80, WHITE), (28, "WASN'T HER REAL SON.", 98, RED)]), (30, 34, .75, [(30, 'NO KING. NO "REAL" HEIR.', 80, WHITE), (32, "SO IT'S OURS NOW.", 110, RED)]), (34, 39, .77, [(34, 'THEY TRIED TO TAKE', 92, WHITE), (36, 'HER KINGDOM.', 138, RED)]), (39, 44, .77, [(39, 'BUT RANI LAKSHMIBAI', 92, WHITE), (41, "DIDN'T BACK DOWN.", 116, GOLD)]),
        (44, 50, .77, [(44, '1858. THEY CAME WITH', 88, WHITE), (46, 'AN ARMY.', 170, RED)]), (50, 58, .79, [(50, 'FOR NEARLY 2 WEEKS', 92, WHITE), (53, 'SHE HELD THEM OFF.', 116, GOLD)]), (58, 63, .77, [(58, 'THEN THE WALLS', 94, WHITE), (59, 'BROKE.', 180, RED)]), (63, 70, .77, [(63, 'SO SHE TIED HER SON', 92, WHITE), (67, 'TO HER BACK.', 140, GOLD)]),
        (70, 76, .77, [(70, 'SURROUNDED.', 130, RED), (73, 'NO WAY OUT.', 116, WHITE)]), (76, 80, .77, [(76, 'SO WITH HER SON', 96, WHITE), (78, 'ON HER BACK,', 120, GOLD)]), (80, 88, .77, [(80, 'SHE JUMPED', 150, GOLD), (84, 'OFF THE FORT WALL.', 100, WHITE)]), (88, 94, .77, [(88, 'SHE GOT HIM OUT', 100, WHITE), (90, 'ALIVE.', 180, GOLD)]),
        (94, 102, .77, [(94, 'WEEKS LATER, SHE RODE OUT', 78, WHITE), (98, 'ONE LAST TIME.', 126, GOLD)]), (102, 107, .77, [(102, 'SHE DIED FIGHTING.', 116, WHITE)]), (107, 112, .77, [(107, 'BUT HER SON', 100, WHITE), (109, 'LIVED.', 190, GOLD)]), (112, 117, .77, [(112, 'EVEN THE GENERAL SHE FOUGHT', 74, WHITE), (113, 'CALLED HER THE', 88, WHITE), (114, 'BEST AND BRAVEST.', 118, GOLD)])]
RAYS = {'take': (.4, .45), 'turn': (.6, .45), 'king': (.4, .4), 'adopt': (.4, .4), 'last': (.4, .45), 'fallen': (.5, .5), 'lived': (.5, .45), 'statue': (.5, .5)}
''')
_sub('GALLOP = {', '\n', "GALLOP = {'hook': .8, 'ride': 1.1, 'escape': 1.0, 'last': .7}"); _sub('STOMP = {', '\n', 'STOMP = {}'); _sub('BOLTS = {', '\n', 'BOLTS = {7: 1, 10: 2, 52: 3, 55: 4, 60: 5, 72: 6, 74: 7, 78: 8}'); _sub('IMPACT = {', '\n', 'IMPACT = {41: .7, 58: 1, 88: .7, 102: .9}')
_rep("{0: 0, 13: .92, 45: .9, 21: .35, 41: .35, 49: .3, 53: .35, 65: .3, 72: .12, 78: .15, 84: .2}", "{0: 0, 11: .10, 17: .45, 26: .2, 39: .3, 50: .4, 58: .9, 80: .5, 88: .7, 94: .4, 102: .35, 107: .5, 112: .35}")
_rep('((12.6, 13), (44.4, 45))', '((57.6, 58), (79.6, 80))'); _rep('b > 90.6', 'b > 116'); _rep('((b - 90.6) / 1.4)', '((b - 116) / 1.0)'); _rep('e[1] < 92', 'e[1] < 117'); _rep('b < 78 else 0', 'b < 200 else 0'); _rep("('charge', 'finale', 'shrine', 'kneel')", "('adopt', 'lived', 'statue', 'fallen')"); _rep("STEADY = ('clash', 'whip', 'burst', 'run')", "STEADY = ('duel', 'ride', 'last', 'siege')")
_rep("or (S == 'rear' and b < 39.5)", '')
exec(compile(_s, _h0 + '/finish_rani_src.py', 'exec'))
