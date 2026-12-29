"""A starter scene file: copy it for a new video. One function per shot; everyone and every place from the earlier videos can be used."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); __file__ = os.path.join(HERE, "mom_town.py")
_m = open(__file__).read(); exec(_m[:_m.rindex("\nglobals()[SHOT]()")])      # everyone and everything from the earlier videos


def hello():
    kitchen(); l = leo((-1.2, 0, 0)); talk(l); mama((1.4, .6, 0)); camera((0, -11, 4.2), (0, 0, 3.4), 26)


def hello2():
    kitchen(); l = leo((0, 0, 0)); talk(l); camera((-1, -7, 4), (0, 0, 3.6), 26)


globals()[SHOT]()
render_still()
