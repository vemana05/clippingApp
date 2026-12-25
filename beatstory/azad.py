"""Azad film: Azad grown up and at 15, the judge, his friend, fighters, police. Our own designs, not portraits."""
import math, numpy as np
import modern
from modern import suit, slick
from people import *
from people import P
from udham import soldier, kid, governor
FACEA = {'macrodetails/universal-male-young-averagemuscle-averageweight': .1, 'macrodetails/universal-male-young-maxmuscle-averageweight': .9, 'nose/nose-hump-incr': .25, 'chin/chin-prominent-incr': .55, 'head/head-square': .45, 'eyes/l-eye-scale-incr': .55, 'eyes/r-eye-scale-incr': .55, 'cheek/l-cheek-bones-incr': .55, 'cheek/r-cheek-bones-incr': .55}
def azad(name='Azad', coat='20242e', shirt='f0e6d2'):
    p = Person(name, FACEA, seed=52, skin='a2683e'); suit(p, mat('as' + shirt, shirt, .75, sheen=.08, bump=.35, bscale=300, var=.06), mat('at', 'c8b48c', .75, bump=.3), mat('ac' + coat, coat, .7, sheen=.15, bump=.4, bscale=220, var=.12) if coat else None)
    p.brows('070403', thick=1.7, arch=.001); p.moustache('070403', curl=.030, width=.054, thick=.0042, n=60); slick(p, '070403', n=1900, length=.09, volume=.018); modern.sideburns(p); p.shoes('2a160c'); p.windy(); return p
def done(p): p.build_skin(); return p
def boy15(name='Boy15', robe='f2ead8', s=.92):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .5, 'macrodetails/universal-male-child-averagemuscle-averageweight': .5, 'head/head-round': .35, 'eyes/l-eye-scale-incr': 1.0, 'eyes/r-eye-scale-incr': 1.0, 'cheek/l-cheek-bones-incr': .2, 'cheek/r-cheek-bones-incr': .2}, seed=52, skin='a86c42', head=1.18)
    p.robe(mat('b15' + robe, robe, .75, sheen=.1, bump=.35, bscale=400, var=.07), mat('b15t', 'c8a878', .7), mat('b15s', 'a88a5a', .7, bump=.3), hem=.44, flare=.20, trousers=mat('yt', 'd8c8a8', .75)); p.brows('0a0604', thick=1.2, arch=.002); slick(p, '0a0604', n=1900, length=.075, volume=.018); p.shoes('5a3018'); p.build_skin(); p.arm.scale = (s,) * 3; return p
def judge(name='Judge'):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .3, 'macrodetails/universal-male-young-maxmuscle-maxweight': .7, 'head/head-square': .4}, seed=45, skin='b88860'); suit(p, mat('gs', 'f0ece4', .6), mat('gt', '15151c', .6), mat('gc', '15151c', .55, sheen=.1, bump=.2)); p.brows('a8a298', thick=1.6); p.moustache('a8a298', curl=-.006, width=.050, thick=.004, n=50); slick(p, 'a09a90', n=1500, length=.07, volume=.008); p.shoes('0a0808'); p.build_skin(); return p
def friend(name='Friend'):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .8, 'macrodetails/universal-male-young-maxmuscle-averageweight': .2, 'head/head-oval': .5}, seed=71, skin='9a6440'); suit(p, mat('fs', 'c8d0d8', .75, bump=.3), mat('ft', '3a3630', .75), mat('fc', '2a3a4a', .7, bump=.3)); p.brows(thick=1.3); slick(p, '0a0604', n=1500, length=.08, volume=.014); p.shoes('1a100a'); p.windy(); p.build_skin(); return p
def rebel(name, i=0):
    c = ('b0a080', '8a9a7a', 'a87858')[i % 3]; p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .7, 'macrodetails/universal-male-young-maxmuscle-averageweight': .3}, seed=80 + i, skin=('8f5a38', '7a4a2e', 'a06a44')[i % 3], lod=0); suit(p, mat('rs' + c, c, .8, bump=.4, bscale=240, var=.15), mat('rt', '4a4236', .8)); p.brows(thick=1.3); slick(p, '0a0604', n=800, length=.08, volume=.014); i % 2 == 0 and p.moustache(n=24); p.shoes('1a100a'); p.windy(); return p
