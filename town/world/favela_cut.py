"""The whole favela video: which shot when, and every sound."""
import wave
from pathlib import Path
import numpy as np
DIR, SCRIPT, TAIL, VOICE = "output/town/favela/v2", "favela_town.py", 0.5, 1.5
D1, D2, C1 = (str(Path.home() / "Downloads" / f) for f in ("v12044gd0000dc1dn37og65ob56mj9v0.MP4", "v12044gd0000dcce7pnog65iun0pefpg.MP4", "v15044gf0000dburl5vog65o3bft6kug.mov"))
F1, F2 = "i from fuh/1", "i from fuh/2"
SHOTS = [("opening", 0, 0), ("line", "*line", 0), ("nebraska", "nobody", 0), ("rule", "but that", 0), ("three", "but that", "shoot"), ("noaura", "miss", 0), ("mid", "my teacher got", 0), ("teachersay", "*favela", 0), ("airball", "airball", 0),
         ("election", "the mayor lost", 0), ("mayorsay", "*favela/2", 0), ("halfcourt", "half court", 0), ("stillmayor", "half court", "#2"), ("born", "a baby", 0), ("babysay", "*favela/3", 0), ("net", "nothing but", 0),
         ("me", "but me", 0), ("please", "i only", 0), ("practice", "every night", 0), ("stutter1", F1, 0, dict(POP=.95)), ("stutter2", F2, 0, dict(POP=1.0)), ("zeroaura", "zero aura", 0),
         ("party", "so while", 0), ("joao_wait", "so while", "i"), ("huss", "*huss", 0, dict(AT=2.26)), ("shotta", "*huss", .70), ("huss", "*huss", 1.38, dict(AT=2.26)), ("shotta2", "*huss", 2.08), ("huss", "*dance", 0, dict(AT=3.28)), ("huss2", "*dance", 3.02, dict(AT=6.3)),
         ("cameout", "then one night", 0), ("finallysay", "*favela/4", 0), ("sign", "now i just", 0), ("skyred", "that tuesday", 0), ("walmart", "a giant", 0), ("demand", "he said", 0), ("laughed", "he said", "everybody"), ("demand", "he said", "#1"),
         ("monsterdance", "*monsterdance", 0), ("mayordance", "the mayor hit", 0, dict(AT=3.3)), ("verdict", "not better", 0), ("eaten", "not better", "eaten", dict(WHO="mayor")), ("teacherdance", "my teacher did", 0, dict(AT=9.6)),
         ("verdict", "mid", 0), ("eaten", "mid", "eaten", dict(WHO="teacher")), ("babynope", "the baby", 0), ("point", "then the monster", 0), ("tiny", "then the monster", "#1"), ("chopped", "then the monster", "you're"), ("finally_", "finally", 0),
         ("roll", "*roll", 0), ("pickup", "i picked", 0), ("joaosay", "*favela/5", 0), ("laugh", "the monster laughed", 0), ("actually", "i said", 0), ("grandma", "i said", "my"), ("stopped", "the monster stopped", 0), ("forreal", "...for", 0),
         ("showdown", "*disrespectshotta", 0), ("bigshot", "*disrespectshotta", 1.48), ("fly1", "from the", 0), ("fly2", "from the", "#1"), ("fly3", "from the", "#2"), ("swish", "swish", 0), ("cough", "he coughed", 0), ("silent", "the whole", 0),
         ("honest", "joão", 0), ("corneverywhere", "i said/2", 0), ("newrule", "so now", 0), ("nebr", "i from nebraska", 0), ("disrespect", "*disrespect/2", 0), ("cornyou", "i corn", 0)]
VERSION = {'sign': 4, 'born': 3, 'me': 2, 'please': 2, 'practice': 2, 'stutter1': 2, 'stutter2': 2, 'cameout': 2, 'babynope': 3, 'finally_': 2, 'pickup': 2, 'actually': 2, 'grandma': 3, 'honest': 2, 'corneverywhere': 2, 'nebr': 2, 'cornyou': 2, 'demand': 2, 'point': 2}                                                    # {"scene": 2} redraws that scene in a fresh folder
FAV = ((0, .14, "I"), (.14, .38, "FROM"), (.38, 1.1, "FAVELA"))
DIS = ((1.38, 1.5, "YOU"), (1.5, 2.02, "DISRESPECT"), (2.02, 2.6, "ME"))
SHO = ((2.92, 3.1, "I"), (3.1, 3.66, "SHOTTA"), (3.66, 3.95, "YOU"))
WORDS = [("*line", a, b, w) for a, b, w in FAV + DIS + SHO] + [(f"*favela/{n}", a, b, w) for n in range(1, 6) for a, b, w in FAV] + [("*disrespectshotta", a - 1.38, b - 1.38, w) for a, b, w in DIS + SHO] + \
        [("*disrespect/2", a - 1.38, min(b - 1.38, 1.2), w) for a, b, w in DIS] + [("*huss", r + k * .21, r + k * .21 + .2, "HUSS") for r in (0.04, 1.42) for k in range(3)] + [("*huss", r, r + .62, "SHOTTA!") for r in (.72, 2.1)]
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
    F = [at(f"*favela/{n}") for n in range(1, 6)]; E = 1.12
    for a, b in ((at("nobody"), F[0]), (F[0] + E, F[1]), (F[1] + E, F[2]), (F[2] + E, at(F1)), (at("so while"), at("*huss")), (at("now i just"), at("that tuesday")), (at("so now"), at("*disrespect/2"))): bed(a, b, .16)
    P(C1, 0, 3.98, at("*line"), .95, .05)
    for t in F: P(C1, 0, E, t, .95, .05)
    fx("whoosh", at("but that", "shoot")); fx("swish", at("but that", "shoot") + 1.0, 1.4); fx("sad", at("miss", .75), .8)
    fx("whoosh", at("airball", .1)); P(C1, 43.0, 44.6, at("airball", .15), .5, .3)
    fx("whoosh", at("half court", .1)); fx("swish", at("half court", .75), 1.8); P(C1, 31.0, 32.6, at("half court", "#2"), .4, .5)
    fx("swish", at("nothing but", .55), 2.0); P(C1, 31.0, 32.2, at("nothing but", .5), .5, .5)
    for f in ("*fail", "*fail/2"): fx("sad", at(f) - .12, 2.4)
    fx("boom", at("zero aura", .28), .5); fx("ding", F[3] - .1, 1.2); P(C1, 31.0, 32.0, F[3] + .8, .4, .5)
    for r in (0, 1.38): P(D1, 2.26, 2.98, at("*huss", r), 2.6 if r else 2.1); P(C1, 3.02, 3.72, at("*huss", r + .70), .8)
    P(D1, 3.28, 9.95, at("*dance"), 1.5, .2)
    fx("boom", at("that tuesday", "sky"), .9)
    for t in (0, .75, 1.3): fx("boom", at("a giant", t), 1.0)
    for l in ("a giant", "the baby", "i said", "the monster stopped"): fx("drone", at(l), .8)
    m = at("*monsterdance"); P(D2, 1.0, 1.0 + at("the mayor hit") - m, m, 2.6, .1)
    for a, d, e, o in (("the mayor hit", "*mayordance", "not better", 3.3), ("my teacher did", "*teacherdance", "mid", 9.6)):
        s, t, u = at(a), at(d), at(e); P(D1, o, o + t - s, s, .5, .02); P(D1, o + t - s, o + u - s, t, 1.4, .02)
        x = at(e, "eaten"); fx("sad", u + .1, .25); fx("whoosh", x + .1, .7); fx("chomp", x + .74, 1.3)
    for a in ("#1", "you're"): fx("boom", at("then the monster", a), .5)
    fx("ding", at("finally"), 1.0); fx("gasp", at("*roll", .15), 1.2); fx("roll", at("*roll", .1), .9)
    P(C1, 1.38, 3.98, at("*disrespectshotta"), 1.0, .05); fx("boom", at("*disrespectshotta", 1.8), .8)
    fx("whoosh", at("from the"), 1.4); fx("whoosh", at("from the", "#1") + .1, 1.4); fx("boink", at("from the", "#2") + .4, 1.4); fx("swish", at("swish", .5), 2.0); fx("boom", at("swish", .55), .8); P(C1, 31.0, 33.4, at("swish", .7), .55, .8)
    for t in (.05, .6, 1.25): fx("chomp", at("he coughed", t), .7); fx("whoosh", at("he coughed", t + .1), .8)
    P(C1, 1.38, 2.56, at("*disrespect/2"), .95, .05); fx("whoosh", at("i corn", .5), 1.2); fx("boom", at("i corn", .9), .9)
