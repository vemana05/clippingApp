"""finishes any film made with kit2: the look of finish_pratap.py with each film's own order, beats and words.
usage: finish_war.py <film> <frames dir> <song wav, uncut> 0.0 <out.mp4 or -> [frame numbers...]"""
import os, re, sys
_h0 = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _h0); NAME = sys.argv.pop(1) if __name__ == '__main__' else os.environ['WARFILM']; os.environ['WARFILM'] = NAME
_f = open('%s/%s_film.py' % (_h0, NAME)).read(); FILM = eval(re.search(r'^FILM = (\{.*?\})', _f, re.M | re.S)[1]); WARP = eval(re.search(r'^(?:dry\(\); )?kit2\.draw\(globals\(\), AT, (.*)\)$', _f, re.M)[1])
_L = re.search(r'^LOOK = (.*)$', _f, re.M); LOOK = eval(_L[1]) if _L else None      # newer films keep their look in LOOK and their order in EDIT, inside the film file
# hits: (from, to, on the beat, on the next beat); big: beats that land hardest; dark: moments of black before a drop
C = {}.get(NAME) or LOOK
# The song is never cut. EDIT places the scenes on the real song's beats: (from beat, to beat, scene, beat of the scene's own clock in FILM to start at).
# The settings in C are on the scenes' clock and are moved along with them. lead = seconds of song before its first beat.
SONG = {}.get(NAME) or dict(LOOK, edit=eval(re.search(r'^EDIT = (.*)$', _f, re.M)[1]))
EDIT_ = SONG['edit']; C['bpm'] = SONG.get('bpm', C['bpm']); LEAD = SONG['lead'] * C['bpm'] / 60
if LEAD: EDIT_[0] = (-LEAD, *EDIT_[0][1:3], EDIT_[0][3] + (1 - LEAD if NAME == 'velu' else 0), *EDIT_[0][4:])      # the first scene starts with the sound, before the first beat
_own = lambda s, q: s == max((t for t in FILM if FILM[t][0] <= q), key=lambda t: FILM[t][0])      # beat q belongs to scene s
def _keys(d): return {a + q - l0: v for q, v in d.items() for a, z, s, l0, *_ in EDIT_ if _own(s, q) and 0 <= q - l0 < z - a}
DIRECT = SONG.get('direct')      # direct: every setting in LOOK is on the song's own beats, so scenes can be cut up and reused in any order
if not DIRECT:
    for k in ('one', 'big', 'bolts', 'impact', 'flash'): C[k] = _keys(C[k])
C['big'].update(SONG['big']); C['flash'].update({q: .92 if q != 65 else .5 for q, d in SONG['big'].items() if any(z == q for _, z in SONG['dark'])}); C['dark'] = SONG['dark']; C['quiet'] = SONG['quiet']
C['hits'] = SONG['hits'] if DIRECT else [(int(max(a, a + lo - l0, 0)), int(min(z, a + hi - l0)), p, q) for a, z, s, l0, *_ in EDIT_ for lo, hi, p, q in C['hits'] if min(z, a + hi - l0) - max(a, a + lo - l0) >= 1 and lo < FILM[s][1] and hi > FILM[s][0]] + SONG['hits']
_s = open(_h0 + '/finish_pratap.py').read(); END_ = max(e[1] for e in EDIT_); STM = tuple(C['steady'])
def _sub(a, z, new):
    global _s
    i = _s.index(a); j = _s.index(z, i + len(a)); _s = _s[:i] + new + _s[j:]
def _rep(a, b):
    global _s
    assert _s.count(a) >= 1, a; _s = _s.replace(a, b)
_rep('import warp\n', 'import warp2\n'); _rep('warp.warp(S, b, e[0])', 'warp2.warp(WARP, S, b, e[0])'); _rep('BEAT = 60 / 98.25', "BEAT = 60 / C['bpm']")
_sub('EDIT = [', 'CUTS =', 'EDIT = EDIT_\n'); _rep('END = 92', 'END = END_')
_sub('_h(0, 8, .42', 'def beat_hit', "[_h(*q) for q in C['hits']]; HITS.update(C['one']); HITS[-9] = 0\n")
_sub('QUIET =', 'def shot(', "QUIET = C['quiet']; BIG = C['big']; NIGHT = {s for s in FILM if s not in C['day']}; CAPS = []; RAYS = C['rays']\n")
_sub('GALLOP = {', '\n', "GALLOP = C['gallop']"); _sub('STOMP = {', '\n', "STOMP = C['stomp']"); _sub('BOLTS = {', '\n', "BOLTS = C['bolts']"); _sub('IMPACT = {', '\n', "IMPACT = C['impact']")
_rep("{0: 0, 13: .92, 45: .9, 21: .35, 41: .35, 49: .3, 53: .35, 65: .3, 72: .12, 78: .15, 84: .2}", "C['flash']"); _rep('((12.6, 13), (44.4, 45))', "C['dark']"); C['dim'] = SONG.get('dim', {}); _rep('    if S in STEADY: G = np.load', "    x = x * C['dim'].get(S, 1)\n    if S in STEADY: G = np.load"); _rep('.get(last, .10 if Q else .16)', '.get(last, 0 if last <= 0 else .10 if Q else .16)'); _rep('b > 90.6', 'b > END - 1.2'); _rep('((b - 90.6) / 1.4)', '((b - END + 1.2) / 1.2)'); _rep('e[1] < 92', 'e[1] < END'); _rep('b < 78 else 0', 'b < 200 else 0'); _rep("('charge', 'finale', 'shrine', 'kneel')", "C['leak']"); _rep("STEADY = ('clash', 'whip', 'burst', 'run')", 'STEADY = STM'); _rep("or (S == 'rear' and b < 39.5)", '')
_rep('g = round((f / F - a + l0) * F)', "g = round((f / F - a + l0) * 1800 / C.get('drawn', C['bpm']))")      # scenes may be drawn for a slightly different speed than the song
_rep('f / BEAT / FPS', '(f / BEAT / FPS - LEAD)'); _rep('b = f / (BEAT * FPS)', 'b = f / (BEAT * FPS) - LEAD'); _rep('shot((f + 1e-3) / F)', 'shot((f + 1e-3) / F - LEAD)'); _rep('(f / F - a + l0)', '(f / F - LEAD - a + l0)'); _rep('range(int(END * F))', 'range(int((END + LEAD) * F))')
_sub('def caption(b):', 'def one(a):', 'import captions; caption = captions.make(NAME, font, W, H)      # the words are in captions.py\n')
# a fifth item in an EDIT line, (zoom, x, y), moves in on that point of the picture: a second camera angle from the same drawing
_rep('a, z, S, l0 = shot(', 'a, z, S, l0, *_ = shot('); _rep('    ph = b % 1; hit = math.exp(-6 * ph)', "    if len(e) > 4: zz, px, py = e[4]; zz *= 1 + .03 * (b - e[0]); x = cv2.warpAffine(x, np.float32([[zz, 0, W / 2 - zz * px * W], [0, zz, H / 2 - zz * py * H]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)\n    ph = b % 1; hit = math.exp(-6 * ph)")
exec(compile(_s, _h0 + '/finish_war_src.py', 'exec'))
