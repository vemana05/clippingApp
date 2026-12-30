"""Words on screen for the newer films. One plain sentence at a time, one size, two lines at most, *the key words* in gold, no full stops.
FILMS[name] = [(first beat, end beat, text)]; '|' = second line shows up one beat later (question, then answer)."""
import os, numpy as np
WHITE, GOLD = (255, 255, 255), (255, 206, 92)
FILMS = {'life': [(-1, 5, 'Move your thumb|*to the beat*'), (5, 9, 'You wake up as|*Chandragupta*'), (9, 13, 'A poor boy|*who plays king*'), (13, 17, 'A teacher buys you|*for 1,000 coins*'), (17, 21, 'He wants you|*to beat this king*'), (21, 26, 'So he trains you|*for years*'), (26, 30, "You attack the king's city|*head on*"), (30, 34, 'And you lose|*everything*'), (34, 37, 'You run|*and hide*'), (37, 40, 'This boy grabs|*the hot middle*'), (40, 43, 'His mom says|*"Edges first"*'), (43, 45, 'You get|*an idea*'), (45, 50, "Take the small towns|*before the king's city*"), (50, 54, "Then you climb|*the king's wall*"), (54, 57, 'And the king|*gives up*'), (57, 61, 'The poor boy|*is now emperor*'), (61, 65, 'You rule almost|*all of India*'), (65, 69, 'Years later your son|*gets the crown*'), (69, 74, 'And you leave|*as a monk*')],
'thumb': [(-1, 5, 'Move your thumb|*to the beat*'), (5, 9, 'You wake up as|*the emperor of India*'), (9, 13, '*Chandragupta Maurya*'), (13, 16, '*Jump!*'), (16, 20, '*Again!*'), (20, 24, '*Swing!*'), (24, 28, "*Don't stop!*"), (28, 32, '*Shield up!*'), (32, 35, '*Block!*'), (35, 39, '*Lift the trunk!*'), (39, 43, '*Throw them!*'), (43, 45, 'Break the wall'), (45, 48, '*Smash!*'), (48, 51.5, 'The river!'), (51.5, 54.6, '*Hold it up!*'), (54.6, 57, '*Land!*'), (57, 60, '*Raise your sword!*'), (60, 63, '*Louder!*'), (63, 68, 'Who should you|*wake up as next?*')],
'azad': [(0, 4, "He promised they would *never catch him alive*"), (4, 7, "Arrested at 15 *for protesting*"), (7, 9, '"Your name?"|*"Free"*'), (9, 11, '"Your father\'s name?"|*"Freedom"*'), (11, 13, '"Your address?"|*"Prison"*'), (13, 15, "He got *15 lashes*"), (15, 19, "With each one, he shouted *for India*"), (19, 21.5, "So he became *Azad*"), (21.5, 24, "It means *free*"), (24, 29, "He trained fighters *in the forest*"), (29, 33, "They robbed a train *carrying British money*"), (33, 36, "It paid for *the freedom fight*"), (36, 40, "Police hunted him *for years*"), (40, 45, 'He said, "I am free, *and I will stay free"*'), (45, 49, "Then someone told police *where he was*"), (49, 53, "He and a friend were *surrounded*"), (53, 57, "He told his friend *to run*"), (57, 62, "Then he held them off *alone*"), (62, 67, "One man *against all of them*"), (67, 72, "Until he had *one bullet left*"), (72, 80, "He had promised they'd *never catch him alive*"), (80.5, 84, "*They never did*"), (84, 88, "He was born with *another name*"), (88, 92, "But he died *free*")],
'tanaji': [(0, 4, "His shield broke *mid-fight*"), (4, 7, "So he used *his arm*"), (7, 10, "It was *his son's wedding*"), (10, 13, "But King Shivaji *needed him*"), (13, 15, "So *Tanaji left*"), (15, 20, "He went *to take back a fort*"), (20, 23, "It sat *on a cliff*"), (23, 28, "So they climbed it *at night, with ropes*"), (28, 32, "About 300 men went *over the wall*"), (32, 36, "The whole fort *woke up*"), (36, 42, "So they fought *for every step*"), (42, 49, "And nothing *could stop him*"), (49, 53, "Then came Udaybhan, *the fort's commander*"), (53, 58, "They fought *face to face*"), (58, 62, "His shield broke, *so he used cloth*"), (62, 74, "And he *kept fighting*"), (74, 79, "Both men *fell*"), (79, 84, 'Shivaji said, *"We won the fort*'), (84, 90, '*but we lost the lion"*'), (90, 95, "He never came back *for the wedding*"), (95, 97, "*Tanaji*")],
'raju': [(0, 4, "He warned the police *before he attacked*"), (4, 8, "They still *couldn't stop him*"), (8, 12, "The British took *the tribes' forest*"), (12, 15, "And treated them *like slaves*"), (15, 20, "Then came Raju, *a young holy man*"), (20, 26, "He taught them *to fight back*"), (26, 31, "He sent a letter saying *when he'd attack*"), (31, 37, "And he came *that exact day*"), (37, 43, "He hit 3 police stations *in 3 days*"), (43, 48, "He took their guns *and signed for them*"), (48, 53, "So the British *sent troops*"), (53, 60, "But nobody knew the jungle *like he did*"), (60, 65, "They put a price *on his head*"), (65, 72, "For almost two years *they couldn't catch him*"), (72, 79, "In May 1924 *they finally did*"), (79, 81.5, "He got *no trial*"), (81.5, 85, "They tied him *to a tree*"), (85, 88, "And they *shot him*"), (88, 91, "They killed *one man*"), (91, 97, "But the whole forest *remembered him*")]}
REVEAL = {'life': 1, 'thumb': 1}      # beats before the second half of a sentence (after the |) appears; default 1
LABELS = {'life': [(5, 13, '~INDIA, 2,300 YEARS AGO')], 'thumb': [(9, 13, '~INDIA, 305 BC')]}      # big counters at the top: (from beat, to beat, words)
SIZE, WIDE = 104, 900      # biggest letters, widest line (picture is 1080 wide)
def make(film, font, W, H, y=.755):
    life = film == 'life' or film.endswith('_life'); kind = 'life' if life else film      # thumb films: words at the top, arrows and eyelids over them
    y = {'thumb': .20, 'life': .205}.get(kind, y)
    from PIL import Image, ImageDraw, ImageFilter
    def words(t):
        out, on = [], False
        for part in t.upper().split('*'): out += [(w, on) for w in part.split()]; on = not on
        return out
    def layout(t):
        if '|' in t: L = [words(q) for q in t.split('|')]
        else:
            w = words(t); f = font(SIZE); wid = lambda q: f.getlength(' '.join(x for x, _ in q))
            if wid(w) <= WIDE * .92 or len(w) < 3: L = [w]
            else: k = min(range(1, len(w)), key=lambda i: max(wid(w[:i]), wid(w[i:])) * (1 if w[i][1] != w[i - 1][1] else 1.22)); L = [w[:k], w[k:]]
        s = SIZE
        while max(font(s).getlength(' '.join(x for x, _ in q)) for q in L) > WIDE: s -= 2
        return L, s
    lay = [(a, z, *layout(t), '|' in t) for a, z, t in FILMS[film]]; memo = {}
    def draw(i, n):
        if (i, n) in memo: return memo[i, n]
        a, z, L, s, qa = lay[i]; f = font(s); T = Image.new('RGBA', (W, H), (0, 0, 0, 0)); SH = Image.new('L', (W, H), 0); d, e = ImageDraw.Draw(T), ImageDraw.Draw(SH); h = s * 1.2; y0 = y * H - h * len(L) / 2 + h / 2
        for q in L[:n]:
            x = W / 2 - f.getlength(' '.join(w for w, _ in q)) / 2
            for w, on in q: d.text((x, y0), w, font=f, fill=(GOLD if on else WHITE) + (255,), anchor='lm'); e.text((x, y0), w, font=f, fill=240, anchor='lm', stroke_width=9); x += f.getlength(w + ' ')
            y0 += h
        memo[i, n] = np.asarray(T, np.float32) / 255, np.asarray(SH.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255; return memo[i, n]
    def label(b):
        t = next((q for a, z, q in LABELS.get(film, []) if a <= b < z), None)
        if t is None: return None
        if t not in memo:
            T = Image.new('RGBA', (W, H), (0, 0, 0, 0)); SH = Image.new('L', (W, H), 0); ImageDraw.Draw(T).text((W / 2, ({'thumb': .15, 'life': .112}.get(kind, .17)) * H), t.lstrip('~'), font=font(66 if t[0] == '~' else 120), fill=WHITE + (255,), anchor='mm'); ImageDraw.Draw(SH).text((W / 2, ({'thumb': .15, 'life': .112}.get(kind, .17)) * H), t.lstrip('~'), font=font(66 if t[0] == '~' else 120), fill=240, anchor='mm', stroke_width=9)
            memo[t] = np.asarray(T, np.float32) / 255, np.asarray(SH.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255
        return memo[t]
    def caption(b):
        T, SH = words_at(b); q = label(b)
        return (T, SH) if q is None else (np.where(q[0][..., 3:] > T[..., 3:], q[0], T), np.maximum(SH, q[1]))
    def words_at(b):
        for i, (a, z, L, s, qa) in enumerate(lay):
            if a <= b < z: T, SH = draw(i, 1 if qa and i and b < a + REVEAL.get(film, 1) else len(L)); k = min(1, (b - a + .12) / .3) if i else 1; return np.dstack([T[..., :3], T[..., 3] * k]), SH * k
        return np.zeros((H, W, 4), np.float32), np.zeros((H, W), np.float32)
    if life: import life_over; return lambda b: life_over.over(b, *caption(b), font, W, H, FILMS[film][-1][1])
    if film == 'thumb': import thumb_over; return lambda b: thumb_over.over(b, *caption(b), font, W, H)
    return caption
def check():
    """gaps with no words, and sentences that go by too fast to read"""
    import re; new = [(n, float(re.search(r'^LOOK = .*?bpm=([\d.]+)', open('%s/%s_film.py' % (os.path.dirname(os.path.abspath(__file__)), n)).read(), re.M)[1])) for n in FILMS if n.endswith('_life')]      # new thumb films are checked by themselves
    for n, bpm in [*new, ('life', 98.25), ('azad', 98.25), ('tanaji', 112.32), ('raju', 112.32), ('thumb', 98.25)]:
        t = 0
        for a, z, q in FILMS[n]:
            sec = (z - a) * 60 / bpm; k = len(q.replace('|', ' ').split())
            if a > t + .6: print(n, 'no words', t, a)
            if k / sec > 3.5: print(n, 'too fast', q, round(sec, 1), 's', k, 'words')
            t = z
        print(n, 'checked', len(FILMS[n]), 'captions, ends at beat', t)
if __name__ == '__main__': check()
