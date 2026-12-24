"""The whole favela video: which shot when, and every sound."""
import wave
import numpy as np
DIR, SCRIPT, TAIL, VOICE = "output/town/favela/full", "favela_town.py", 0.5, 1.5
D1, D2, C1 = ("/Users/vemana/Downloads/" + f for f in ("v12044gd0000dc1dn37og65ob56mj9v0.MP4", "v12044gd0000dcce7pnog65iun0pefpg.MP4", "v15044gf0000dburl5vog65o3bft6kug.mov"))
SHOTS = [("opening", 0, 0), ("line", 1, 0), ("nebraska", 2, 0), ("rule", 4, 0), ("three", 4, "shoot"), ("noaura", 5, 0), ("mid", 6, 0), ("teachersay", 7, 0), ("airball", 8, 0),
         ("dentist", 9, 0), ("seven", 9, "#1"), ("evac", 9, "whole"), ("born", 10, 0), ("babysay", 11, 0), ("net", 12, 0), ("cortisol", 13, 0), ("me", 14, 0), ("please", 15, 0), ("zero", 15, "everyone"),
         ("party", 16, 0), ("joao_wait", 16, "i"), ("huss", 17, 0, dict(AT=2.26)), ("shotta", 17, .70), ("huss", 17, 1.38, dict(AT=2.26)), ("shotta2", 17, 2.08), ("huss", 18, 0, dict(AT=3.28)), ("huss2", 18, 3.02, dict(AT=6.3)),
         ("skyred", 19, 0), ("walmart", 20, 0), ("demand", 21, 0), ("monsterdance", 22, 0), ("mayordance", 23, 0, dict(AT=3.3)), ("eaten", 25, 0, dict(WHO="mayor")), ("teacherdance", 27, 0, dict(AT=9.6)),
         ("eaten", 29, 0, dict(WHO="teacher")), ("babynope", 31, 0), ("point", 32, 0), ("tiny", 32, "#1"), ("chopped", 32, "you're"), ("roll", 33, 0), ("pickup", 34, 0), ("joaosay", 35, 0),
         ("laugh", 36, 0), ("actually", 37, 0), ("grandma", 37, "my"), ("stopped", 38, 0), ("forreal", 39, 0), ("showdown", 40, 0), ("bigshot", 40, 1.48), ("fly1", 41, 0), ("fly2", 41, "#1"), ("fly3", 41, "#2"),
         ("swish", 42, 0), ("cough", 43, 0), ("silent", 44, 0), ("honest", 45, 0), ("corneverywhere", 46, 0), ("newrule", 47, 0), ("nebr", 48, 0), ("disrespect", 49, 0), ("cornyou", 50, 0)]
VERSION = dict(bigshot=2, fly1=2, eaten=2, cough=2, born=2, chopped=2)    # raise a number to redraw that shot in a fresh folder
FAV = ((0, .14, "I"), (.14, .38, "FROM"), (.38, 1.1, "FAVELA"))
DIS = ((1.38, 1.5, "YOU"), (1.5, 2.02, "DISRESPECT"), (2.02, 2.6, "ME"))
SHO = ((2.92, 3.1, "I"), (3.1, 3.66, "SHOTTA"), (3.66, 3.95, "YOU"))
WORDS = [(1, a, b, w) for a, b, w in FAV + DIS + SHO] + [(l, a, b, w) for l in (7, 11, 35) for a, b, w in FAV] + [(40, a - 1.38, b - 1.38, w) for a, b, w in DIS + SHO] + [(49, a - 1.38, min(b - 1.38, 1.2), w) for a, b, w in DIS] + \
        [(17, r + k * .21, r + k * .21 + .2, "HUSS") for r in (0.04, 1.42) for k in range(3)] + [(17, r, r + .62, "SHOTTA!") for r in (.72, 2.1)]
SFX, FX = {}, ""


def make_sounds(W):
    global FX
    R, g = 48000, np.random.default_rng(2); FX = f"{DIR}/sfx/"; (W / "sfx").mkdir(exist_ok=True)
    x = lambda d: np.arange(int(R * d)) / R
    sm = lambda n, k: np.convolve(n, np.ones(k) / k, "same")
    nz = lambda d: g.normal(0, 1, int(R * d))
    a = x(1.6); boom = np.sin(6.283 * (62 * a - 11 * a ** 2)) * np.exp(-a * 3) * .7 + sm(nz(1.6), 40) * np.exp(-a * 4) * 1.6
    a = x(.32); swish = (lambda n: n - sm(n, 12))(nz(.32)) * np.sin(3.1416 * a / .32) ** 2 * .3
    a = x(.45); whoosh = sm(nz(.45), 10) * np.sin(3.1416 * a / .45) ** 2 * .8
    a = x(.5); chomp = (sm(nz(.5), 12) * (np.exp(-a * 45) + (a > .19) * np.exp(-np.maximum(0, a - .19) * 45)) * 2.2 + np.sin(6.283 * 95 * a) * np.exp(-a * 14) * .5)
    a = x(.5); boink = np.sin(6.283 * (260 * a + 340 * a ** 2 + 5 * np.sin(6.283 * 11 * a) / 11)) * np.exp(-a * 7) * .5
    a = x(.9); f = nz(.9); gasp = sum((sm(f, k) - sm(f, k * 3)) for k in (14, 22, 34)) * np.abs(np.sin(3.1416 * np.minimum(1, a / .55))) ** 1.5 * (a < .55) * .8
    a = x(2.0); rollb = sm(nz(2), 50) * (.6 + .4 * np.sin(6.283 * 5 * a)) * np.minimum(1, a * 5) * np.clip((2 - a) * 2, 0, 1) * 1.8
    a = x(3.0); drone = (np.sin(6.283 * 49 * a) + .6 * np.sin(6.283 * 73.4 * a) + .35 * np.sin(6.283 * 98.7 * a)) * np.minimum(1, a * 3) * np.clip((3 - a) * 2, 0, 1) * .16
    a = x(.8); ding = (np.sin(6.283 * 1318 * a) + .5 * np.sin(6.283 * 1976 * a)) * np.exp(-a * 6) * .16
    a = x(1.0); sad = sum(np.where((a >= k * .16) & (a < k * .16 + (.15 if k < 3 else .5)), np.sign(np.sin(6.283 * q * a)) * .08, 0) for k, q in enumerate((311, 294, 277, 247)))
    for n, y in dict(boom=boom, swish=swish, whoosh=whoosh, chomp=chomp, boink=boink, gasp=gasp, roll=rollb, drone=drone, ding=ding, sad=sm(sad, 20)).items():
        with wave.open(str(W / f"sfx/{n}.wav"), "wb") as w: w.setparams((1, 2, R, 0, "NONE", "")); w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())


def sounds(P, at):
    fx = lambda n, t, v=1.0: P(FX + n + ".wav", 0, 9, t, v)
    def bed(t0, t1, v):                                         # the real song, quietly under the story
        while t0 < t1 - .1: d = min(9.5, t1 - t0); P(D1, 6.9, 6.9 + d, t0, v, .12); t0 += d
    bed(at(2), at(7), .16); bed(at(8), at(11), .16); bed(at(12), at(17), .16); bed(at(47), at(49), .2)
    P(C1, 0, 3.98, at(1), .95, .05)
    for l in (7, 11, 35): P(C1, 0, 1.12, at(l), .95, .05)
    fx("whoosh", at(4, "shoot")); fx("swish", at(4, "shoot") + 1.0, 1.4); fx("sad", at(5, .85), .9)
    fx("whoosh", at(8, .1)); P(C1, 43.0, 44.6, at(8, .15), .5, .3); fx("ding", at(9, "or")); fx("whoosh", at(9, "whole"), .8)
    fx("swish", at(12, .55), 2.0); P(C1, 31.0, 32.4, at(12, .5), .5, .5); fx("sad", at(15, "everyone") + .5, .7)
    for r in (0, 1.38): P(D1, 2.26, 2.98, at(17, r), 2.6 if r else 2.1); P(C1, 3.02, 3.72, at(17, r + .70), .8)
    P(D1, 3.28, 9.95, at(18), 1.5, .2)
    fx("boom", at(19, "sky"), .9)
    for t in (0, .75, 1.3): fx("boom", at(20, t), 1.0)
    fx("drone", at(20)); fx("drone", at(31)); fx("drone", at(37), .8); fx("drone", at(38), .8)
    P(D2, 1.0, 1.0 + at(23) - at(22), at(22), 2.6, .1)
    P(D1, 3.3, 3.3 + at(24) - at(23), at(23), .5, .02); P(D1, 3.3 + at(24) - at(23), 3.3 + at(25) - at(23), at(24), 1.4, .02)
    s = at(27); P(D1, 9.6, 9.6 + at(28) - s, s, .5, .02); P(D1, 9.6 + at(28) - s, 9.6 + at(29) - s, at(28), 1.4, .02)
    for l in (25, 29): fx("whoosh", at(l, .1), .7); fx("chomp", at(l, .74), 1.3)
    for a in ("#1", "tiny", "you're"): fx("boom", at(32, a), .5)
    fx("gasp", at(33, .15), 1.2); fx("roll", at(33, .1), .9)
    P(C1, 1.38, 3.98, at(40), 1.0, .05); fx("boom", at(40, 1.8), .8)
    fx("whoosh", at(41), 1.4); fx("whoosh", at(41, "#1") + .1, 1.4); fx("boink", at(41, "#2") + .4, 1.4); fx("swish", at(42, .5), 2.0); fx("boom", at(42, .55), .8); P(C1, 31.0, 33.4, at(42, .7), .55, .8)
    for t in (.05, .6, 1.25): fx("chomp", at(43, t), .7); fx("whoosh", at(43, t + .1), .8)
    P(C1, 1.38, 2.56, at(49), .95, .05); fx("whoosh", at(50, .5), 1.2); fx("boom", at(50, .9), .9)
