"""Profile pictures with our own characters: rich, muddy, night.  (same options as the other scenes)"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
__file__ = os.path.join(HERE, "shower_town.py")
exec(open(__file__).read().split("\nglobals()[SHOT]()")[0])


def burst_bg(c1, c2, n=14, y=13, cz=4.2):
    for k in range(n * 2):
        a, b = k * PI / n, (k + 1) * PI / n
        mesh([(0, y, cz), (40 * math.cos(a), y, cz + 40 * math.sin(a)), (40 * math.cos(b), y, cz + 40 * math.sin(b))], [(0, 2, 1)], M((c1, c2)[k % 2], .9, .28))


def lights(key="#fff0d8", rim="#ffffff", k=.62):
    K.DAY = False
    light((-5, -7, 8.5), key, 2300 * k, 1.6); light((6, -4, 4), "#cfe0ff", 700 * k, 2); light((-4.5, 5, 7.5), rim, 2600 * k, .8); light((4.5, 5, 7.5), rim, 2600 * k, .8)


def ring(n, r0, r1, bills=0, front=5):
    """Coins flying out around the head, never over the face."""
    for k in range(n):
        a = k * math.tau / n + rng.uniform(-.12, .12); r_ = rng.uniform(r0, r1); f = k % front == 0
        c = (math.cos(a) * r_, -1.4 if f else rng.uniform(.8, 2.4), 4.45 + math.sin(a) * r_)
        rot = [PI / 2 + rng.uniform(-.7, .7), rng.uniform(-.5, .5), rng.uniform(-.8, .8)]
        bill(c, rot, .8) if bills and k % bills == 1 else coin(c, rot, .95 if f else .85)


world("#6a5acd", "#ffffff", .5, False)
if SHOT == "rich":
    burst_bg("#7a2ff0", "#a45cff"); lights(rim="#ffd9ff")
    p = rich((0, 0, 0), PI - .16, arms=(.1, .1)); p.head.rotation_euler = (.04, .07, .05); mushroom(p.head, (.5, .1, 1.05), .7)
    ring(17, 1.75, 2.15, 4); camera((0, -9, 4.35), (0, 0, 4.42), 62)
elif SHOT == "muddy":
    burst_bg("#1590f5", "#43b4ff"); lights(rim="#fff2b8")
    p = benny((0, 0, 0), PI - .2, arms=(.1, .1)); p.head.rotation_euler = (.04, .08, .05)
    ring(17, 1.75, 2.15); camera((0, -9, 4.4), (0, 0, 4.5), 61)
else:
    K.DAY = False
    world("#0a1452", "#7a3fc0", .7, True)
    hs, lp, ts = protos()
    for s_ in (-1, 1):
        for k in range(4): inst(hs[(k * 2 + (s_ > 0)) % 6], (s_ * 13, 12 + k * 14, -6), s_ * PI / 2)
    disc = cyl((0, 60, 6), 11.5, .5, M("#ffc766", .8, .75), 64, rot=(PI / 2, 0, 0))
    lights("#ffcf9a", "#ff9a3c", .75)
    p = benny((0, 0, 0), PI - .16, arms=(.1, .1), mood="scared"); p.head.rotation_euler = (.04, .06, .05)
    for a in (.6, 1.2, 2.2, 3.2, 6.1):
        lantern((math.cos(a) * 2.1, 2.2, 4.6 + math.sin(a) * 1.75), GLOW, True, .55)
    camera((0, -9, 4.3), (0, 0, 4.48), 61)
PEOPLE.clear()
render_still()
