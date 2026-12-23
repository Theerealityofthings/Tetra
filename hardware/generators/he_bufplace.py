"""place the line drivers (U20-U22), their decouplers (C21-C23) and the right half's isolation resistors (R20-R22):
each driver as close to its mux output as the parts around it allow. Writes BUF_MAIN / BUF_REM into he_board.py."""
import sys, math, re
import he_board, he_bodies, he_route as R
from matplotlib.path import Path
def run(name):
    b = he_board.HEBoard(name)
    idx = {f[0]: i for i, f in enumerate(b.fps)}
    ol = Path(b.outline)
    def pad(ref, num):
        r, fp, (x, y, a), *_ = b.fps[idx[ref]]; p = [q for q in fp['pads'] if q['num'] == num][0]; return R.xf(x, y, a, *p['at'])
    def setp(ref, x, y, a):
        px, py = b.E(x, y); r, fp, _, n, v, l = b.fps[idx[ref]]; b.fps[idx[ref]] = (r, fp, (px, py, b.A(a + he_board.EANG)), n, v, l)
    def padboxes(ref):
        r, fp, (x, y, a), *_ = b.fps[idx[ref]]
        out = []
        for p in fp['pads']:
            if p['kind'] == 'np': continue
            cx, cy = R.xf(x, y, a, *p['at']); out.append((cx, cy, math.hypot(*p['size']) / 2))
        return out
    def edge_d(px, py):
        best = 1e9
        for i in range(len(b.outline)):
            (x1, y1), (x2, y2) = b.outline[i], b.outline[(i + 1) % len(b.outline)]
            vx, vy = x2 - x1, y2 - y1; L2 = vx * vx + vy * vy or 1e-12
            t = max(0, min(1, ((px - x1) * vx + (py - y1) * vy) / L2)); best = min(best, math.hypot(px - x1 - t * vx, py - y1 - t * vy))
        return best
    def clash(ref):
        if any(ref in t for t in he_bodies.check(b, gap=0.3, ignore={('U4', 'R3')})): return True
        mine = padboxes(ref)
        if any(edge_d(cx, cy) < r + 0.8 for cx, cy, r in mine): return True
        for f in b.fps:
            if f[0] == ref or f[0].startswith('SW'): continue
            for p in f[1]['pads']:
                if p['kind'] == 'np': continue
                ox, oy = R.xf(f[2][0], f[2][1], f[2][2], *p['at']); orr = math.hypot(*p['size']) / 2
                for cx, cy, r in mine:
                    if math.hypot(cx - ox, cy - oy) < r + orr + 0.35: return True
        return False
    refs = [f'U2{k}' for k in range(3)] + [f'C2{k+1}' for k in range(3)] + ([f'R2{k}' for k in range(3)] if not b.main else [])
    for i, r in enumerate(refs): setp(r, 200 + 6 * i, 200, 0)          # park far away
    def place(ref, targets, rng):
        best = None
        x0, y0 = rng
        for i in range(-24, 25):
            for j in range(-24, 25):
                x, y = x0 + 0.5 * i, y0 + 0.5 * j
                for a in (0.0, 90.0, 180.0, 270.0):
                    setp(ref, x, y, a)
                    px, py = b.fps[idx[ref]][2][:2]
                    if not ol.contains_point((px, py)): continue
                    d = sum(w * math.hypot(pad(ref, pn)[0] - t[0], pad(ref, pn)[1] - t[1]) for pn, t, w in targets)
                    if best is not None and d >= best[0]: continue
                    if clash(ref): continue
                    best = (d, x, y, a)
        setp(ref, *best[1:]); return best[1:]
    mux = he_board.REM_MUX if not b.main else he_board.MUX_MAIN
    out = {'u': [], 'c': [], 'r': []}
    for k in range(3):
        mx = pad(f'U1{k}', '3')
        dest = pad('U4', ('17', '20', '21')[k]) if b.main else pad('J2', ('A2', 'A3', 'B11')[k])
        u = place(f'U2{k}', [('3', mx, 3.0), ('1', dest, 0.3)], mux[k][:2]); out['u'].append(u)
        c = place(f'C2{k+1}', [('1', pad(f'U2{k}', '5'), 1.0), ('2', pad(f'U2{k}', '2'), 1.0)], u[:2]); out['c'].append(c)
        if not b.main:
            r = place(f'R2{k}', [('1', pad(f'U2{k}', '1'), 1.0), ('2', dest, 0.5)], u[:2]); out['r'].append(r)
        print(name, k, out['u'][-1], out['c'][-1], out['r'][-1] if out['r'] else '', flush=True)
    if b.main: out.pop('r')
    return out
if __name__ == '__main__':
    import sys
    names = sys.argv[1:] or ['he_main']
    res = {n: run(n) for n in names}
    s = open('he_board.py').read()
    fmt = lambda d: '{' + ', '.join(f"'{k}': [" + ', '.join(f'({x:.1f}, {y:.1f}, {a:.1f})' for x, y, a in v) + ']' for k, v in d.items()) + '}'
    for n, key in (('he_main', 'BUF_MAIN'), ('he_remote', 'BUF_REM')):
        if n in res: s = re.sub(rf"^{key} = .*$", f"{key} = {fmt(res[n])}     # set by he_bufplace.py (block coords)", s, flags=re.M)
    open('he_board.py', 'w').write(s)
