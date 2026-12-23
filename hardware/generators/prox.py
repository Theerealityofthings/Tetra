"""length of analog track within D mm (copper edge to copper edge) of a switching track or via on the same layer"""
import sys, math, pickle, numpy as np
sys.path.insert(0, '.')
VICT = ('K_', 'KS_', 'MX', 'FB', 'REM', 'RB', 'MUX'); AGG = ('SEL', 'HEXT', 'DP', 'DM', 'SWD', 'SWC', 'NRST', 'BOOT0', 'SYNC', 'OTG')
def prox(b, D=0.5, mode='edge'):
    an = [s for s in b.segs if s[5] > 0 and b.nets[s[5]].startswith(VICT)]
    ag = [s for s in b.segs if s[5] > 0 and b.nets[s[5]].startswith(AGG)]
    agv = [v for v in b.vias if v[2] > 0 and b.nets[v[2]].startswith(AGG)]
    tot = 0.0; by = {}
    for x1, y1, x2, y2, l, n in an:
        L = math.hypot(x2 - x1, y2 - y1); k = max(1, int(L / 0.05))
        ts = (np.arange(k) + 0.5) / k; px = x1 + ts * (x2 - x1); py = y1 + ts * (y2 - y1); near = np.zeros(k, bool)
        for a1, b1, a2, b2, l2, n2 in ag:
            if l2 != l: continue
            if min(a1, a2) > max(x1, x2) + 1 or max(a1, a2) < min(x1, x2) - 1 or min(b1, b2) > max(y1, y2) + 1 or max(b1, b2) < min(y1, y2) - 1: continue
            vx, vy = a2 - a1, b2 - b1; LL = vx * vx + vy * vy
            t = np.clip(((px - a1) * vx + (py - b1) * vy) / LL, 0, 1) if LL > 0 else 0
            d = np.hypot(px - a1 - t * vx, py - b1 - t * vy) - (0.12 if mode == 'edge' else 0)
            near |= d < D
        for vx_, vy_, n2 in agv:
            d = np.hypot(px - vx_, py - vy_) - ((0.06 + 0.3) if mode == 'edge' else 0); near |= d < D
        c = near.sum() * L / k; tot += c
        if c > 0: by[b.nets[n]] = by.get(b.nets[n], 0) + c
    return tot, by
def lengths(b):
    c = {}
    for s in b.segs:
        n = b.nets[s[5]]; L = math.hypot(s[2] - s[0], s[3] - s[1])
        k = 'sensor' if n.startswith(('K_', 'KS_', 'MX')) else 'amp-in' if n.startswith('FB') else 'select' if n.startswith('SEL') else 'link analog' if n.startswith(('REM', 'RB', 'MUX')) else 'other'
        c[k] = round(c.get(k, 0) + L, 1)
    return c
if __name__ == '__main__':
    for p in sys.argv[1:]:
        b = pickle.load(open(p, 'rb'))['board']
        for D in (0.5, 0.25):
            t, by = prox(b, D); print(p.split('/')[-1], 'analog within %.2f mm of switching: %.1f mm' % (D, t), {k: round(v, 1) for k, v in by.items()})
        print('   lengths', lengths(b), 'vias', len(b.vias), 'segs', len(b.segs))
