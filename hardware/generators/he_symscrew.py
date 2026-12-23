"""find screw spots that work on BOTH halves at once (right half = exact mirror of the left)"""
import he_board, he_bodies, he_deadspace as D, numpy as np, math
from matplotlib.path import Path
from layout import MIRROR_X
def score(i, p):
    """min clearance over both boards for screw i at left-half point p, or None if it fails anywhere"""
    old = he_board.SCREWS[i]; he_board.SCREWS[i] = p
    try:
        worst = 9e9
        for name in ('he_main', 'he_remote'):
            b = he_board.HEBoard(name); pt = b.holes[i]
            cc = D.cap_dist(*pt, b.keys) - 1.9
            ec = D.edge_dist(*pt, b.outline) - 1.9
            if cc < 0.3 or not Path(b.outline).contains_point(pt): return None
            if i not in he_board.TAB_IDX and ec < 0.4: return None
            if he_bodies.check(b, gap=0.3, ignore={('U4', 'R3')}): return None
            worst = min(worst, cc, ec if i not in he_board.TAB_IDX else 9e9)
        return worst
    finally:
        he_board.SCREWS[i] = old
def prefilter(i, p0, rad, step):
    bm = he_board.HEBoard('he_main'); br = he_board.HEBoard('he_remote')
    out = []
    for x in np.arange(p0[0] - rad, p0[0] + rad + 1e-9, step):
        for y in np.arange(p0[1] - rad, p0[1] + rad + 1e-9, step):
            q = (MIRROR_X - x, y)
            c1 = D.cap_dist(x, y, bm.keys) - 1.9; c2 = D.cap_dist(*q, br.keys) - 1.9
            if min(c1, c2) < 0.3: continue
            if not (Path(bm.outline).contains_point((x, y)) and Path(br.outline).contains_point(q)): continue
            out.append((math.hypot(x - p0[0], y - p0[1]), round(x, 2), round(y, 2)))
    return sorted(out)
if __name__ == '__main__':
    import sys
    i = int(sys.argv[1]); rad = float(sys.argv[2]) if len(sys.argv) > 2 else 6
    p0 = he_board.SCREWS[i]
    s0 = score(i, p0); print('current', p0, 'score', s0)
    cands = prefilter(i, p0, rad, 0.5); print('prefiltered', len(cands))
    found = []
    for d, x, y in cands[:160]:
        s = score(i, (x, y))
        if s is not None: found.append((d, x, y, round(s, 2)))
        if len(found) >= 6: break
    print(found)
