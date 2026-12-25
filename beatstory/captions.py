"""Words on screen for the newer films. One plain sentence at a time, one size, two lines at most, *the key words* in gold, no full stops.
FILMS[name] = [(first beat, end beat, text)]; '|' = second line shows up one beat later (question, then answer)."""
import os, numpy as np
WHITE, GOLD = (255, 255, 255), (255, 206, 92)
FILMS = {
'azad': [(0, 4, "He promised they would *never catch him alive*"), (4, 7, "Arrested at 15 for *protesting the British*"), (7, 9, '"What is your name?"|*"Free"*'), (9, 11, '"Your father\'s name?"|*"Freedom"*'), (11, 13, '"Where do you live?"|*"Prison"*'), (13, 15, "They gave him *15 lashes*"), (15, 19, "With each one, he shouted *for India*"), (19, 21.5, "From then on, he was *Azad*"), (21.5, 24, "It means *free*"), (24, 29, "He trained fighters *in the forest*"), (29, 33, "They robbed a train *carrying British money*"), (33, 36, "It paid for *the freedom fight*"), (36, 40, "Police hunted him *for years*"), (40, 45, 'He said, "I am free, *and I will stay free"*'), (45, 49, "Then someone told police *where he was*"), (49, 53, "He and a friend were *surrounded*"), (53, 57, "He told his friend *to run*"), (57, 62, "Then he held them off *alone*"), (62, 67, "One man *against all of them*"), (67, 72, "Until he had *one bullet left*"), (72, 80, "He had promised they'd *never catch him alive*"), (80.5, 84, "*They never did*"), (84, 88, "He was born with *another name*"), (88, 92, "But he died *free*")],
'tanaji': [(0, 4, "His shield broke *mid-fight*"), (4, 7, "So he used *his arm*"), (7, 9.5, "It started at *his son's wedding*"), (9.5, 13, "But King Shivaji *needed a fort back*"), (13, 15, "So *Tanaji left*"), (15, 20, "He went straight *to war*"), (20, 23, "The fort sat *on a cliff*"), (23, 28, "So they climbed it *at night, with ropes*"), (28, 32, "About 300 men went *over the wall*"), (32, 36, "The whole fort *woke up*"), (36, 42, "So they fought *for every step*"), (42, 49, "And nothing *could stop him*"), (49, 53, "Then came Udaybhan, *the fort's commander*"), (53, 58, "They fought *face to face*"), (58, 59.5, "His *shield broke*"), (59.5, 62, "So *cloth became his shield*"), (62, 74, "And he *kept fighting*"), (74, 79, "Both men *fell*"), (79, 84, 'Shivaji said, *"We won the fort*'), (84, 90, '*but we lost the lion"*'), (90, 95, "He never came back *for the wedding*"), (95, 97, "*Tanaji*")],
'raju': [(0, 4, "He told the police *exactly when he'd attack*"), (4, 8, "They still *couldn't stop him*"), (8, 12, "The British banned tribes *from farming the forest*"), (12, 15, "Then forced them *to build roads*"), (15, 20, "Then came Raju, *a young holy man*"), (20, 26, "He taught them *to fight back*"), (26, 31, "He sent the police *the day and the time*"), (31, 37, "Then he *showed up*"), (37, 43, "He hit 3 police stations *in 3 days*"), (43, 48, "He took their guns *and signed for them*"), (48, 53, "So the British *sent troops*"), (53, 60, "But nobody knew the jungle *like he did*"), (60, 65, "They put a price *on his head*"), (65, 72, "For almost two years *they couldn't catch him*"), (72, 79, "In May 1924 *they finally did*"), (79, 82, "He got *no trial*"), (82, 85, "They tied him *to a tree*"), (85, 88, "And they *shot him*"), (88, 91, "They killed *one man*"), (91, 97, "But the whole forest *remembered him*")]}
SIZE, WIDE = 104, 900      # biggest letters, widest line (picture is 1080 wide)
def make(film, font, W, H, y=.755):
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
    def caption(b):
        for i, (a, z, L, s, qa) in enumerate(lay):
            if a <= b < z: T, SH = draw(i, 1 if qa and b < a + 1 else len(L)); k = min(1, (b - a + .12) / .3) if a else 1; return np.dstack([T[..., :3], T[..., 3] * k]), SH * k
        return np.zeros((H, W, 4), np.float32), np.zeros((H, W), np.float32)
    return caption
def check():
    """gaps with no words, and sentences that go by too fast to read"""
    for n, bpm in (('azad', 98.25), ('tanaji', 112.32), ('raju', 112.32)):
        t = 0
        for a, z, q in FILMS[n]:
            sec = (z - a) * 60 / bpm; k = len(q.replace('|', ' ').split())
            if a > t + .6: print(n, 'no words', t, a)
            if k / sec > 4.6: print(n, 'too fast', q, round(sec, 1), 's', k, 'words')
            t = z
        print(n, 'checked', len(FILMS[n]), 'captions, ends at beat', t)
if __name__ == '__main__': check()
