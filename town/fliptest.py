"""Front flip check: python bounce/run.py bounce/scenes/fliptest.py --out <dir>"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim, shots as C, jump as J  # noqa

def build():
    S = anim.Scene("fliptest", duration=2.4, set_name="sunny_village")
    a = S.actor("a", avatar="red", x=0.0, y=0.0, yaw=-90)
    J.flip(a, 0.3, scene=S)
    J.flip(a, 1.3, scene=S)
    C.shot(S, 0.0, a, size="wide", height="chest", az=90, move="hold")
    return S
