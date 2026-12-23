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
    refs = ['U30', 'U31', 'U32', 'U33'] + (['Q1', 'R5'] if b.main else ['R5'])
    for i, r in enumerate(refs): setp(r, 200 + 6 * i, 200, 0)          # park far away
    def place(ref, targets, rng):
        best = None
        x0, y0 = rng
        for i in range(-30, 31):
            for j in range(-30, 31):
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
    j2c = [f for f in b.fps if f[0] == 'J2'][0][2]
    jx, jy = (j2c[0] - he_board.EOFF, j2c[1]) if b.main else (he_board.MIRROR_X - j2c[0] - he_board.EOFF, j2c[1])
    out = []
    pins = {'SEL0': 'A6', 'SEL1': 'A7', 'SEL2': 'A8', 'LCC': 'A5',
            'REM0': 'B11' if b.main else 'A2', 'REM1': 'B10' if b.main else 'A3', 'REM2': 'A2' if b.main else 'B11'}
    for k, (la, lb) in enumerate((('SEL0', 'SEL1'), ('REM0', 'REM1'), ('SEL2', 'REM2'), ('LCC', None))):
        t = [('1', pad('J2', pins[la]), 1.0)] + ([('3', pad('J2', pins[lb]), 1.0)] if lb else [])
        out.append(place(f'U3{k}', t, (jx, jy)))
        print(name, k, out[-1], flush=True)
    lnk = {}
    if b.main:
        lnk['Q1'] = place('Q1', [('3', pad('J2', 'A4'), 1.0), ('1', pad('J2', 'A5'), 0.5)], (jx, jy))
        lnk['R5'] = place('R5', [('1', pad('Q1', '1'), 1.0)], lnk['Q1'][:2])
    else:
        lnk['R5'] = place('R5', [('1', pad('J2', 'A5'), 1.0)], (jx, jy))
    print(name, lnk, flush=True)
    return (out, lnk)
if __name__ == '__main__':
    res = {n: run(n) for n in ('he_main', 'he_remote')}
    s = open('he_board.py').read()
    fmt = lambda v: '[' + ', '.join(f'({x:.1f}, {y:.1f}, {a:.1f})' for x, y, a in v) + ']'
    fl = lambda d: '{' + ', '.join(f"'{k}': ({x:.1f}, {y:.1f}, {a:.1f})" for k, (x, y, a) in d.items()) + '}'
    s = re.sub(r"^ESD_MAIN = .*$", f"ESD_MAIN = {fmt(res['he_main'][0])}   # set by he_esdplace.py (block coords)", s, flags=re.M)
    s = re.sub(r"^ESD_REM = .*$", f"ESD_REM = {fmt(res['he_remote'][0])}", s, flags=re.M)
    s = re.sub(r"^LNK_MAIN = .*$", f"LNK_MAIN = {fl(res['he_main'][1])}   # link power switch, set by he_esdplace.py", s, flags=re.M)
    s = re.sub(r"^LNK_REM = .*$", f"LNK_REM = {fl(res['he_remote'][1])}", s, flags=re.M)
    open('he_board.py', 'w').write(s)
