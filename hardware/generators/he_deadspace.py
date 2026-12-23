"""free spots for an M2 screw: inside the board, the screw head (dia 3.8) clear of every keycap, clear of parts"""
import he_board, math, numpy as np
from matplotlib.path import Path
from layout import xf, rrect_poly, SMALL_CAP_COLS, HE_CAP, HE_CAP_W
HEAD_R = 1.9
def cap_dist(px, py, keys, half=7.5):
    best = 9e9
    for n, x, y, a in keys:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        dx, dy = px - x, py - y
        lx, ly = dx * c - dy * s, dx * s + dy * c
        hx = half if n[0] in SMALL_CAP_COLS else half + (HE_CAP_W - HE_CAP)    # 17-wide caps on R/M/I/A
        qx, qy = max(abs(lx) - hx, 0), max(abs(ly) - half, 0)
        d = math.hypot(qx, qy) if (qx or qy) else -min(hx - abs(lx), half - abs(ly))
        best = min(best, d)
    return best
def edge_dist(px, py, ol):
    best = 9e9
    for (x1, y1), (x2, y2) in zip(ol, ol[1:] + ol[:1]):
        dx, dy = x2 - x1, y2 - y1; t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(px - x1 - t * dx, py - y1 - t * dy))
    return best
def candidates(b, step=0.5):
    P = Path(b.outline); xs = [p[0] for p in b.outline]; ys = [p[1] for p in b.outline]
    parts = [f[2][:2] for f in b.fps if not f[0].startswith(('SW', 'H'))]
    out = []
    for x in np.arange(min(xs), max(xs), step):
        for y in np.arange(min(ys), max(ys), step):
            if not P.contains_point((x, y)): continue
            cd = cap_dist(x, y, b.keys)
            if cd < HEAD_R + 0.2: continue
            ed = edge_dist(x, y, b.outline)
            if ed < HEAD_R + 0.4: continue
            out.append((round(x, 1), round(y, 1), round(cd, 2), round(ed, 2)))
    return out
