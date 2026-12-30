"""small things the thumb films use: a mud hut, a clay pot, a gold crown on its own. Do not import it: _take() in life_film.py runs it inside the film."""
IDLE = {**STAND, **ARMS, 'fist': (.35, .35), 'face': {'brow_down': .8}}
def hutm(x, y, yaw=0, s=1.0):
    n0 = set(bpy.data.objects); hm = stone('mudh', '8a5c40', 3, .8, .9, .25); box((0, 0, 1.1), (2.6, 2.2, 2.2), hm, .06); obj('rfh', [(-1.6, -1.4, 2.1), (1.6, -1.4, 2.1), (1.6, 1.4, 2.1), (-1.6, 1.4, 2.1), (-1.3, 0, 3.2), (1.3, 0, 3.2)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], mat('thr', '8a6a34', .95, bump=.9, bscale=60, var=.35), False); box((-.4, -1.11, .85), (.8, .05, 1.7), glow('hdr2', 'ffb050', 1.6), 0); E = holder(n0, 'HUTM'); E.location = (x, y, 0); E.rotation_euler = (0, 0, math.radians(yaw)); E.scale = (s,) * 3; return E
def pot(s=1.0): n0 = set(bpy.data.objects); R = [(0, .02), (.08, .11), (.3, .17), (.55, .16), (.78, .075), (.88, .07), (1, .10)]; obj('pt', *lathe(lambda u, t: (math.cos(u) * float(np.interp(t, *zip(*R))), math.sin(u) * float(np.interp(t, *zip(*R))), .30 * t), 36, 26), mat('claypt', 'c8622e', .7, bump=.3, var=.15), solid=.008); E = holder(n0, 'POT'); E.scale = (s,) * 3; return E
def kirita(p, h=.20, jewel='c00818'):
    """tall tiered gold crown"""
    z0 = p.ez + .055; rx, ry, cy = p.head_ring(z0); g = mat('gold', 'f2b23c', .22, 1); ks = [(0, 1.10), (.10, 1.14), (.12, 1.02), (.34, .98), (.36, 1.04), (.40, .92), (.60, .80), (.62, .86), (.66, .72), (.84, .52), (.86, .58), (.90, .40), (1, .10)]; T, R = zip(*ks)
    v, f = lathe(lambda u, t: (math.cos(u) * (rx + .012) * float(np.interp(t, T, R)), cy + math.sin(u) * (ry + .012) * float(np.interp(t, T, R)), z0 + h * t), 56, 70); p.add('kir', v, f, g, 'Head', solid=.004); q = [(0, cy + .0, z0 + h + .012)]; v, f = balls(q, [.020], 14); p.add('kirt', v, f, g, 'Head')
    v, f = balls([(math.sin(a) * (rx + .012) * r, cy - math.cos(a) * (ry + .012) * r, z0 + h * t) for t, r in ((.23, 1.02), (.50, .90)) for a in np.linspace(0, 6.2832, 12, endpoint=False)], [.010] * 24, 10); p.add('kirj', v, f, mat('ruby' + jewel, jewel, .08, coat=1, emit=.3), 'Head'); v, f = balls([(0, cy - ry * 1.10 - .010, z0 + h * .23)], [.017], 14); p.add('kirk', v, f, mat('emer', '08a060', .08, coat=1, emit=.3), 'Head')
def uttama(name='Uttama', robe='e0d4bc'):
    p = Person(name, {'macrodetails/universal-male-young-averagemuscle-averageweight': .9, 'cheek/l-cheek-bones-incr': .4, 'cheek/r-cheek-bones-incr': .4, 'head/head-round': .5}, seed=415, skin='95603a', lod=1); gold = mat('gold', 'f2b23c', .22, 1); p.robe(mat('utt' + robe, robe, .5, sheen=.1, bump=.3, bscale=400, motif='1a6a5a', var=.03), gold, mat('uts', '0e5a4a', .5, bump=.3, bscale=260), hem=.40, flare=.26, pleats=22, trousers=mat('uttr', '0e5a4a', .7)); p.brows('070403', thick=1.5); p.moustache('070403', curl=.012, width=.055, thick=.0034, n=48); p.sidelocks('070403', n=420, length=.10); p.necklaces(); p.earrings(); kirita(p); p.shoes(); p.build_skin(); return p
def prop_crown(x, y, z, s=1.0, tilt=0):
    """the gold crown on its own"""
    n0 = set(bpy.data.objects); p = uttama('KC%d' % len(n0)); p.apply({**STAND, 'root': (0, 0, 0, 0)}); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); E = link(bpy.data.objects.new('CRE', None)); ms = []
    for o in [o for o in set(bpy.data.objects) - n0 if o.type == 'MESH' and '_kir' in o.name.lower()]: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); ms.append(me)
    for o in set(bpy.data.objects) - n0 - {E}: o.hide_render = True
    co = np.concatenate([np.array([v.co for v in m.vertices]) for m in ms]); c = (co.min(0) + co.max(0)) / 2
    for me in ms: o = link(bpy.data.objects.new('cr', me)); o.parent = E; o.location = (-c[0], -c[1], -co[:, 2].min())
    E.location = (x, y, z); E.scale = (s,) * 3; E.rotation_euler = (0, math.radians(tilt), 0); return E
