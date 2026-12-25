"""shared scene helpers: loads the helper functions of pratap_film.py (not its scenes) into another film"""
import ast, os
def load(G):
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pratap_film.py')).read(); body = []
    for n in ast.parse(src).body:
        if isinstance(n, (ast.If, ast.For, ast.Expr)): continue
        if isinstance(n, ast.Assign):
            t = ast.unparse(n.targets[0])
            if t == 'a' and ast.unparse(n.value) == 'ARGS': break
            if t in ('SHOTS', 'sets.BEAT'): continue
        body.append(n)
    exec(compile(ast.Module(body, []), 'kit', 'exec'), G)
