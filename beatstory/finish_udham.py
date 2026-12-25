"""Udham film: same finishing as finish_pratap.py with its own order, captions, beat map and song. usage as finish_pratap.py"""
import os, re
_h0 = os.path.dirname(os.path.abspath(__file__)); _s = open(_h0 + '/finish_pratap.py').read()
def _sub(a, z, new):
    global _s
    i = _s.index(a); j = _s.index(z, i + len(a)); _s = _s[:i] + new + _s[j:]
def _rep(a, b):
    global _s
    assert _s.count(a) >= 1, a; _s = _s.replace(a, b)
_rep('import warp\n', 'import warp_u as warp\n'); _rep('BEAT = 60 / 98.25', 'BEAT = .6')
_sub('EDIT = [', 'CUTS =', '''EDIT = [(a, b, s, a) for s, (a, b) in {'hook': (0, 6), 'orphan': (6, 10), 'garden': (10, 14), 'gate': (14, 16), 'fire': (16, 21), 'pot': (21, 26), 'after': (26, 30), 'stamp': (30, 36), 'vow': (36, 40), 'ship': (40, 44), 'jail': (44, 48), 'road': (48, 52), 'stage': (52, 58), 'rise': (58, 64), 'birds': (64, 68), 'caught': (68, 72), 'name': (72, 82), 'walk': (82, 88), 'home': (88, 94), 'water': (94, 100)}.items()]
''')
_rep('END = 92', 'END = 100')
_sub('_h(0, 8, .42', 'def beat_hit', '''_h(0, 6, .75, .55); _h(6, 14, .5, .3); _h(14, 16, 1.0, .9); _h(16, 21, 1.3, 1.0); _h(21, 26, .55, .4); _h(26, 30, .6, .4); _h(30, 36, .8, .6); _h(36, 40, .9, .6); _h(40, 52, 1.1, .85); _h(52, 58, .9, .65); _h(58, 64, 1.0, .7); _h(64, 68, 1.2, .8); _h(68, 72, 1.1, .8); _h(72, 74, .5); _h(74, 82, 1.25, .55); _h(82, 88, .45, .25); _h(88, 100, .42, .25)
HITS.update({18.5: 1.1, 24: 1.3, 32: 1.3, 46: 1.3, 60: 1.2, 64: 1.3, 39.5: .55, 43.5: .55, 51.5: .55, 94: .5, 97: .7})
''')
_sub('QUIET =', 'def shot(', '''QUIET = [(0, 13.9), (26, 30), (83, 100)]
BIG = {16: 1.0, 24: 1.0, 32: .8, 46: .8, 64: 1.0, 74: .5, 76: .5, 78: .5, 80: .8}
NIGHT = {'after', 'ship', 'jail', 'road', 'name', 'walk'}
CAPS = [(0, 6, .74, [(0, 'HE WAITED 21 YEARS', 112, WHITE), (3, 'TO FACE ONE MAN.', 124, GOLD)]), (6, 10, .75, [(6, 'PUNJAB, INDIA', 58, WHITE), (6, 'UDHAM SINGH GREW UP', 92, WHITE), (8, 'AN ORPHAN.', 140, GOLD)]), (10, 14, .77, [(10, 'AMRITSAR, 1919', 58, WHITE), (10, 'THEY SAY HE WAS GIVING OUT WATER', 66, WHITE), (12, 'TO A PEACEFUL CROWD.', 92, GOLD)]),
        (14, 16, .77, [(14, 'BRITISH ARMY SOLDIERS', 88, WHITE), (15, 'BLOCKED THEM IN.', 110, RED)]), (16, 21, .77, [(16, 'AND OPENED FIRE.', 124, RED)]), (21, 26, .77, [(21, 'HUNDREDS', 110, WHITE), (24, 'WERE KILLED.', 146, RED)]), (26, 30, .77, [(26, 'UDHAM', 100, WHITE), (28, 'SURVIVED.', 150, GOLD)]),
        (30, 36, .77, [(30, 'THE BRITISH MAN', 100, WHITE), (31, 'WHO RAN PUNJAB', 100, WHITE), (32, 'APPROVED IT.', 146, RED)]), (36, 40, .77, [(36, 'UDHAM', 100, WHITE), (38, 'NEVER FORGOT.', 132, GOLD)]), (40, 44, .77, [(40, 'HE BROUGHT GUNS HOME', 84, WHITE), (42, 'TO FREE INDIA.', 124, GOLD)]), (44, 48, .77, [(44, 'THE POLICE CAUGHT HIM.', 80, WHITE), (46, 'PRISON.', 180, RED)]), (48, 52, .77, [(48, '21 YEARS AFTER AMRITSAR', 78, WHITE), (50, 'LONDON, 1940.', 126, GOLD)]),
        (52, 58, .77, [(52, 'THE SAME MAN WHO', 92, WHITE), (53, 'APPROVED THE KILLINGS', 84, WHITE), (55, "MICHAEL O'DWYER.", 116, RED)]), (58, 64, .77, [(60, 'UDHAM STOOD UP.', 124, GOLD)]), (64, 68, .77, [(64, 'TWO BULLETS', 116, WHITE), (66, 'HIT HIM.', 140, RED)]), (68, 72, .77, [(68, 'UDHAM', 100, WHITE), (70, "DIDN'T RUN.", 146, GOLD)]),
        (72, 74, .77, [(72, 'THE NAME HE GAVE POLICE:', 84, WHITE)]), (74, 76, .77, [(74, 'RAM', 200, GOLD), (75, 'HINDU', 90, WHITE)]), (76, 78, .77, [(76, 'MOHAMMAD', 180, GOLD), (77, 'MUSLIM', 90, WHITE)]), (78, 80, .77, [(78, 'SINGH', 200, GOLD), (79, 'SIKH', 90, WHITE)]), (80, 82, .77, [(80, 'AZAD', 210, GOLD), (81, 'FREE', 100, WHITE)]),
        (82, 88, .77, [(82, 'THEY HANGED HIM', 104, WHITE), (85, 'IN 1940.', 124, RED)]), (88, 94, .80, [(88, '34 YEARS LATER', 96, WHITE), (90, 'INDIA BROUGHT HIM HOME.', 90, GOLD)]), (94, 100, .80, [(94, 'HE NEVER FORGOT INDIA.', 88, WHITE), (97, 'INDIA NEVER FORGOT HIM.', 90, GOLD)])]
RAYS = {'orphan': (.6, .4), 'garden': (.4, .4), 'vow': (.6, .5), 'home': (.5, .45), 'water': (.4, .4)}
''')
_sub('GALLOP = {', '\n', "GALLOP = {}"); _sub('STOMP = {', '\n', "STOMP = {}"); _sub('BOLTS = {', '\n', 'BOLTS = {41: 1, 43: 2}'); _sub('IMPACT = {', '\n', 'IMPACT = {24: .9, 32: .8, 46: .9, 64: .8}')
_rep("{0: 0, 13: .92, 45: .9, 21: .35, 41: .35, 49: .3, 53: .35, 65: .3, 72: .12, 78: .15, 84: .2}", "{0: 0, 16: .12, 30: .3, 46: .4, 58: .2, 64: .6, 68: .4, 88: .3, 94: .3}")
_rep('((12.6, 13), (44.4, 45))', '((15.6, 16), (63.6, 64))'); _rep('b > 90.6', 'b > 99'); _rep('((b - 90.6) / 1.4)', '((b - 99) / 1.0)'); _rep('e[1] < 92', 'e[1] < 100'); _rep('b < 78 else 0', 'b < 200 else 0'); _rep("('charge', 'finale', 'shrine', 'kneel')", "('garden', 'home', 'water', 'vow')"); _rep("STEADY = ('clash', 'whip', 'burst', 'run')", "STEADY = ('road',)")
_rep("or (S == 'rear' and b < 39.5)", '')
exec(compile(_s, _h0 + '/finish_udham_src.py', 'exec'))
