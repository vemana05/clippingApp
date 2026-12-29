"""The tiny test video: (scene, how the line begins, seconds after it starts). Sounds and music come from mom_cut."""
import mom_cut as MC
DIR, SCRIPT, TAIL, VOICE = "output/town/example", "mom_town.py", 0, 1.5
SHOTS = [("opening", "in this", 0), ("literally", "literally", 0)]


def make_sounds(W): MC.make_sounds(W)


def sounds(P, at):
    P(MC.FX.replace(MC.DIR, DIR) + "town.wav", 0, at("literally") + 1, 0, .5, .25)
    P(MC.FX.replace(MC.DIR, DIR) + "splat.wav", 0, 9, at("literally", .55), .5)
