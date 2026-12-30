"""more shared scene helpers: kit.py plus the helper functions of tanaji_film.py and rani_film.py (not their scenes), and the drawing loop at the end of every film"""
import ast, os, math, time
_H = os.path.dirname(os.path.abspath(__file__))
def _defs(G, file, skip=()):
    body = []
    for n in ast.parse(open(os.path.join(_H, file)).read()).body:
        if isinstance(n, ast.FunctionDef) and n.name not in skip: body.append(n)
        elif isinstance(n, ast.Assign):
            t = ast.unparse(n.targets[0]); v = ast.unparse(n.value)
            if t.isupper() and t not in ('SHOTS', 'AT', 'NEW', 'SH') or t in ('K_', 'WHITE_H') or (t == 'RUNA' or t == 'RUNB'): body.append(n)
    exec(compile(ast.Module(body, []), 'kit2:' + file, 'exec'), G)
def load(G):
    import kit, sets
    kit.load(G); import rani, tanaji, people
    for m in (rani, tanaji): G.update({k: v for k, v in vars(m).items() if not k.startswith('_')})
    G.update(shivaji=people.shivaji); G['strike'] = sets.strike
    _defs(G, 'rani_film.py'); _defs(G, 'tanaji_film.py'); G['strike'] = sets.strike
    exec(compile(open(os.path.join(_H, 'war.py')).read(), 'war.py', 'exec'), G)
def draw(G, AT, W):
    """draws the frames of one shot; W is the film's beat movement {shot: (period, slow speed big, small)}"""
    import bpy, sys, warp2
    S, b0, b1, fr, OUT, ARGS, NTH, scn = (G[k] for k in ('S', 'b0', 'b1', 'fr', 'OUT', 'ARGS', 'NTH', 'scn')); G['linear'](); SH = b0 - AT[S]; f0, f1 = int(round(fr(AT[S]))), int(round(fr(b1 - SH))) - 1
    print('BUILT', S, round(time.time() - G['T0'], 1), flush=True); os.makedirs(OUT, exist_ok=True); t = time.time(); n = 0; only = [int(x[2:]) for x in ARGS if x.startswith('f=')]
    if 'mid' in ARGS: only = [f0 + int((f1 - f0) * k) for k in (.12, .5, .88)]
    for f in only or range(f0, f1 + 1, NTH):
        p = '%s/f%04d.png' % (OUT, f)
        if os.path.exists(p) and '--keep' in ARGS: continue
        fb = max(b0, f / fr(1) + SH); fw = fr(warp2.warp(W, S, fb, b0)); i_ = math.floor(fw); scn.render.motion_blur_shutter = .45 * max(.15, min(1.6, warp2.speed(W, S, fb, b0))); scn.frame_set(i_, subframe=fw - i_); scn.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1
    print('DONE', S, n, 'frames', round((time.time() - t) / max(1, n), 2), 's each', flush=True)
def water(G): exec(compile(open(os.path.join(_H, 'water.py')).read(), 'water.py', 'exec'), G)

def steam(G): exec(compile(open(os.path.join(_H, 'steam.py')).read(), 'steam.py', 'exec'), G)

def arctic(G): exec(compile(open(os.path.join(_H, 'arctic.py')).read(), 'arctic.py', 'exec'), G)

def spy(G): exec(compile(open(os.path.join(_H, 'spy.py')).read(), 'spy.py', 'exec'), G)
