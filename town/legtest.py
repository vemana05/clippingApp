"""Four-legs check: AVATAR=mom python bounce/run.py bounce/scenes/legtest.py --out <dir>/x/y (legs.json in <dir>)."""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim, shots as C, walk as W  # noqa

def build():
    av = os.environ.get("AVATAR", "mom")
    S = anim.Scene("legtest_" + av, duration=2.0, set_name=os.environ.get("SET", "sunny_village"))
    a = S.actor("a", avatar=av, x=-4.0, y=0.0, yaw=-90)
    W.walk(a, 0.0, 4.0, 0.0, scene=S)
    for i, (size, h, az) in enumerate((("medium", "chest", 90), ("medium", "chest", 55), ("medium", "chest", 125))):
        C.shot(S, i * 0.66, a, size=size, height=h, az=az, move="hold")
    return S
