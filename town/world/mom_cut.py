"""The whole mom video: which shot when, every sound, and our own background music (made here, nothing borrowed)."""
import wave
import numpy as np
import favela_cut as FC
DIR, SCRIPT, TAIL, VOICE = "output/town/mom/v1", "mom_town.py", 0.6, 1.5
SHOTS = [("opening", "in this", 0), ("literally", "literally", 0), ("tylerface", "tyler made", 0), ("tylerstuck", "tyler made", "was"), ("grounded", "marcus's", 0), ("watering", "marcus's", "we"), ("moneytalk", "my teacher's", 0), ("treesad", "my teacher's", "we"),
         ("mcd", "and one", 0), ("foodhome", "and one", "#1"), ("turned", "boom", 0), ("me", "but me", 0), ("power", "but me", "#3"), ("losehead", "she said i'd", 0), ("careful", "i've been", 0),
         ("mystery", "but there's", 0), ("count", "one...", 0), ("runaway", "nobody", 0), ("lab", "scientists", 0), ("cleaning", "scientists", "#1"),
         ("climb", "then one", 0), ("eatbus", "he ate", 0), ("eatgym", "he ate", "#1"), ("army", "the army", 0), ("nothing", "the army", "#1"), ("offer", "the mayor", 0), ("thatsit", "the mayor", "#1"),
         ("stepin", "then he", 0), ("shoeson", "with shoes", 0), ("mopped", "mom had", 0), ("mopdrop", "*mopdrop", 0), ("earring", "she didn't", 0), ("one", "one!", 0), ("birds", "the birds", 0), ("two", "two!", 0), ("sunhide", "the sun", 0),
         ("mlaugh", "the monster laughed", 0), ("half", "two and", 0), ("unstuck", "tyler's", 0), ("sweat", "the monster started", 0), ("shoesoff", "the monster started", "#1"), ("mmops", "the monster started", "#2"), ("parked", "the monster started", "#3"),
         ("sorry1", "he said,", 0), ("sorrywhat", "she said, ", 0), ("sorry2", "sorry,", 0), ("cheer", "the whole", 0), ("hug", "the whole", "#1"), ("saved", "i said", 0), ("loveyou", "she smiled", 0), ("wide", "*wide", 0), ("waitmom", "mom, wait", 0),
         ("launch", "*boom", 0), ("flypast", "*boom", 1.0), ("space", "*boom", 2.2), ("moonsit", "*moon", 0), ("moonlive", "so now", 0), ("thursday", "she said i come", 0), ("lunchopen", "*lunch", 0), ("brocc", "broccoli", 0)]
VERSION = {'loveyou': 4, 'one': 4, 'two': 4, 'half': 4, 'parked': 2, 'opening': 3, 'tylerface': 3, 'grounded': 3, 'moneytalk': 3, 'foodhome': 3, 'me': 2, 'losehead': 3, 'careful': 2, 'count': 3, 'sorrywhat': 3, 'saved': 2, 'waitmom': 2, 'moonlive': 2, 'thursday': 2, 'brocc': 2, 'literally': 2, 'watering': 2, 'mcd': 2, 'thatsit': 2, 'mlaugh': 2, 'sorry1': 2, 'sorry2': 2}                                                    # {"scene": 2} redraws that scene in a fresh folder
FX = f"{DIR}/sfx/"
HZ = lambda n: 440 * 2 ** ((n - 69) / 12)


def make_sounds(W):
    FC.make_sounds(W); R, g = 48000, np.random.default_rng(5); x = lambda d: np.arange(int(R * d)) / R; sm = lambda n, k: np.convolve(n, np.ones(k) / k, "same"); nz = lambda d: g.normal(0, 1, int(R * d))
    def save(n, y):
        with wave.open(str(W / f"sfx/{n}.wav"), "wb") as w: w.setparams((1, 2, R, 0, "NONE", "")); w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    a = x(.7); save("clack", (np.sin(6.283 * 820 * a) * np.exp(-a * 60) + .7 * np.sin(6.283 * 410 * a) * np.exp(-a * 35) + sm(nz(.7), 4) * np.exp(-a * 90)) * .8 + np.roll(np.sin(6.283 * 700 * a) * np.exp(-a * 70) * .35, int(.13 * R)) * (a > .13))
    a = x(.5); save("pop", np.sin(6.283 * (300 * a + 900 * a ** 2)) * np.exp(-a * 22) * .7)
    a = x(.5); save("splat", (sm(nz(.5), 25) * 3 * np.exp(-a * 16) + np.sin(6.283 * (180 * a - 120 * a ** 2)) * np.exp(-a * 14) * .5) * .8)
    a = x(.8); save("ting", (np.sin(6.283 * 2637 * a) + .5 * np.sin(6.283 * 3951 * a)) * np.exp(-a * 9) * .2)
    a = x(1.2); save("poof", sm(nz(1.2), 14) * np.exp(-a * 7) * np.minimum(1, a * 60) * 1.3 + sum(np.sin(6.283 * HZ(n) * a) * np.exp(-np.maximum(0, a - k * .06) * 9) * (a > k * .06) for k, n in enumerate((84, 88, 91, 96))) * .07)
    a = x(3.4); save("rocket", sm(nz(3.4), 30) * 2.2 * np.minimum(1, a * 20) * np.clip((3.4 - a) / 1.6, 0, 1) ** 1.3)
    a = x(1.3); save("flap", sm(nz(1.3), 10) * np.abs(np.sin(6.283 * 7 * a)) ** 3 * np.clip(1.3 - a, 0, 1) * .8)
    a = x(1.4); save("crowd", sum(np.sin(6.283 * np.cumsum(f * (1 + .25 * np.sin(6.283 * g.uniform(1, 3) * a + g.uniform(0, 6)))) / R) * g.uniform(.4, 1) for f in g.uniform(380, 900, 16)) * .035 * np.sin(3.1416 * a / 1.4) + sm(nz(1.4), 6) * np.sin(3.1416 * a / 1.4) * .16)
    for name, bpm, roots, minor, lead, amp in (("town", 126, (60, 57, 53, 55), (0, 1, 0, 0), 12, 1.0), ("fight", 138, (45, 45, 41, 43), (1, 1, 0, 0), 12, 1.0), ("win", 138, (60, 65, 67, 60), (0, 0, 0, 0), 12, 1.0), ("moon", 72, (60, 57, 65, 55), (0, 1, 0, 0), 24, 1.0)):
        q = 30 / bpm; D = 42; y = np.zeros(R * (D + 2)); N = int(D / q)
        def note(t, n, d, v, bell=0):
            a = x(d); s = np.sin(6.283 * HZ(n) * a) + (.35 if bell else .22) * np.sin(6.283 * HZ(n) * (3 if bell else 4) * a) * np.exp(-a * 14); i = int(t * R); y[i:i + len(a)] += s * np.exp(-a * (3 if bell else 9)) * np.minimum(1, a * 400) * v
        for k in range(N):
            c = (k // 8) % 4; r, th = roots[c], 3 if minor[c] else 4; t = k * q; b = k % 8
            if name != "moon" or b % 2 == 0: note(t, r + lead + (0, th, 7, 12, 7, th, 7, th)[b], .7 if name != "moon" else 1.6, .10, name == "moon")
            if b in (0, 3, 4, 6) and name != "moon": note(t, r - (24 if r > 50 else 12), .5, .22)
            if name == "moon": continue
            if b % 4 == 0: a = x(.25); y[int(t * R):int(t * R) + len(a)] += np.sin(6.283 * (50 * a + 60 * (1 - np.exp(-a * 30)) / 30)) * np.exp(-a * 14) * (.45 if name == "fight" else .28)
            if b % 4 == 2: a = x(.16); y[int(t * R):int(t * R) + len(a)] += (lambda n: n - sm(n, 9))(nz(.16)) * np.exp(-a * 32) * .11
        save(name, y * .55 * amp)


def sounds(P, at):
    fx = lambda n, t, v=1.0: P(FX + n + ".wav", 0, 9, t, v)
    bed = lambda n, t0, t1, v, f=.25: P(FX + n + ".wav", 0, t1 - t0, t0, v, f)
    cut = at("*mopdrop", .02)
    bed("town", 0, at("one..."), .5, .1); bed("town", at("nobody"), at("then one"), .5); bed("fight", at("then one"), cut, .55, .03)
    bed("fight", at("tyler's"), at("he said,"), .4); bed("win", at("the whole"), at("*wide"), .5, .03); bed("moon", at("*moon"), at("broccoli"), 3.6, .05)
    fx("splat", at("literally", .55), .5); fx("boink", at("tyler made", .3), .9); fx("sad", at("tyler made", "was"), .6)
    fx("whoosh", at("marcus's", .95), 1.1); fx("boom", at("marcus's", 1.2), .7); fx("whoosh", at("my teacher's", 1.5), 1.0); fx("sad", at("my teacher's", "we"), .6)
    fx("drone", at("and one", "#1"), .9); fx("boom", at("boom", 0), .7); fx("poof", at("boom", .28), 1.2)
    fx("ding", at("but me", "#3"), .9); fx("gasp", at("she said i'd", .7), .8); fx("drone", at("but there's"), 1.0)
    for l in ("one...", "two..."): fx("boom", at(l), .5)
    fx("gasp", at("scientists", .6), .9); fx("whoosh", at("scientists", "#1"), .8)
    for t in (.6, 1.5): fx("boom", at("then one", t), 1.0)
    for s in (0, "#1"): t = at("he ate", s); fx("whoosh", t + .1, .8); fx("chomp", t + .52, 1.4)
    for k in range(7): fx("boom", at("the army", .28 + k * .15), .38)
    fx("sad", at("the army", "#1"), .7); fx("ding", at("the mayor", .3), 1.0); fx("sad", at("the mayor", "#1") + .7, .6)
    fx("boom", at("then he", .45), 1.3); fx("splat", at("with shoes", .1), 1.1); fx("drone", at("mom had"), 1.0)
    fx("clack", at("*mopdrop", .85), 1.5)
    fx("ting", at("she didn't", 1.7), 1.3); fx("drone", at("one!"), .8); fx("boom", at("one!"), .55); fx("flap", at("the birds"), 1.3); fx("boom", at("two!"), .6); fx("drone", at("two!"), 1.0); fx("whoosh", at("the sun", .55), 1.2); fx("boink", at("the sun", .95), .6)
    fx("boom", at("two and"), .5); fx("boom", at("two and", "half"), .8); fx("pop", at("tyler's", .5), 1.5)
    fx("splat", at("the monster started", .2), .5); fx("whoosh", at("the monster started", "#1") + .15, .9); fx("whoosh", at("the monster started", "#2") + .1, .8); fx("splat", at("the monster started", "#3"), 1.1); fx("boom", at("the monster started", "#3") + .46, .7); fx("ding", at("the monster started", "#3") + .55, 1.2)
    fx("crowd", at("the whole"), 1.4); fx("ding", at("she smiled"), .7); fx("gasp", at("*wide", .3), .9)
    b = at("*boom", .1); fx("boom", b, 1.6); fx("splat", b, .8); fx("rocket", b, 1.3); fx("flap", b + 1.0, .7); fx("whoosh", b + 1.5, 1.3); fx("ting", b + 2.4, .8)
    fx("pop", at("*lunch", .5), .9); fx("sad", at("broccoli", .55), 1.0)
