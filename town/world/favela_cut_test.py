"""First test: the real line with the clip on top, and the real huss song with the tracked dance."""
DIR, SCRIPT, TAIL = "output/town/favela/test", "favela_town.py", 0
VOICE = 1.5
D1, C1 = "/Users/vemana/Downloads/v12044gd0000dc1dn37og65ob56mj9v0.MP4", "/Users/vemana/Downloads/v15044gf0000dburl5vog65o3bft6kug.mov"
SHOTS = [("opening", 0, 0), ("line", 1, 0), ("nebraska", 2, 0), ("party", 4, 0), ("joao_wait", 4, "i"), ("huss", 5, 0, dict(AT=2.26)), ("shotta", 5, .70), ("huss", 5, 1.38, dict(AT=2.26)),
         ("shotta2", 5, 2.08), ("huss", 6, 0, dict(AT=3.28)), ("huss2", 6, 3.02, dict(AT=6.3))]
PANELS = {"line": ("output/town/favela/clips", 0)}
WORDS = [(1, a, b, w) for a, b, w in ((0, .14, "I"), (.14, .38, "FROM"), (.38, 1.1, "FAVELA"), (1.38, 1.5, "YOU"), (1.5, 2.02, "DISRESPECT"), (2.02, 2.5, "ME"), (2.92, 3.1, "I"),
         (3.1, 3.66, "SHOTTA"), (3.66, 3.95, "YOU"))] + [(5, r + k * .21, r + k * .21 + .2, "HUSS") for r in (0.04, 1.42) for k in range(3)] + [(5, r, r + .62, "SHOTTA!") for r in (.72, 2.1)]


def sounds(P, at):
    P(C1, 0, 3.98, at(1), .95, .05)
    for r in (0, 1.38): P(D1, 2.26, 2.98, at(5, r), 2.6 if r else 2.1); P(C1, 3.02, 3.72, at(5, r + .70), .8)
    P(D1, 3.28, 9.9, at(6), 1.5, .35)
