"""v9: geometry of the back plate's top-edge hook. The switch plate reaches PLATE_EXT past the PCB along the tops of the columns;
the back plate has a wall behind that edge and a lip over it. Everything is defined per x position from the board's top edge."""
import math, numpy as np
from matplotlib.path import Path
from scipy import ndimage
HOOK = False                  # v10: no hook on the back plate (the plate is tied to the PCB by pins instead)
PLATE_EXT = 0.8          # switch plate past the PCB edge along the column tops (mm)
WALL_GAP, WALL_T = 0.3, 1.2
LIP_T, LIP_PLAY = 1.0, 0.25
TOP_Y_MAX = 4.0          # only the tops of the finger columns (not the thumb row)
END_MARGIN = 0.8         # stop this far before a step between columns or the end of the edge
MIN_RUN = 5.0
CAP_CLEAR = 0.6          # wall and lip stay this far from every keycap and switch top
SOCKET_HALF = 7.5        # opening left at the PC USB-C socket
APRON_IN = 12.0          # floor under the hook reaches this far in from the edge, so it always meets the back plate
RES = 0.05

def top_profile(b):
    """x positions (RES grid) and the board's top-edge y there, NaN where there is no hook"""
    o = b.outline; xs = np.arange(min(p[0] for p in o) - 1, max(p[0] for p in o) + 1, RES); ys = np.arange(min(p[1] for p in o) - 1, TOP_Y_MAX + 12, RES)
    X, Y = np.meshgrid(xs, ys); m = Path(o).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)
    has = m.any(axis=0); first = np.argmax(m, axis=0); yt = np.where(has, ys[first], np.nan)
    ok = has & (yt < TOP_Y_MAX)
    n = int(END_MARGIN / RES)
    slope = np.abs(np.gradient(np.nan_to_num(yt, nan=1e3), RES))
    bad = ~ok | (slope > 1.0)                                   # steps between columns (steeper than 45 degrees)
    bad = ndimage.binary_dilation(bad, iterations=n)
    for f in b.fps:
        if f[0] == 'J1': bad |= np.abs(xs - f[2][0]) <= SOCKET_HALF
    good = ~bad
    lab, k = ndimage.label(good)
    for i in range(1, k + 1):
        if (lab == i).sum() * RES < MIN_RUN: good[lab == i] = False
    return xs, np.where(good, yt, np.nan)

def masks(b, X, Y):
    """boolean fields on any grid: plate extension, wall, lip, apron (floor that ties the wall to the back plate)"""
    xs, yt = top_profile(b)
    i = np.clip(np.round((X - xs[0]) / RES).astype(int), 0, len(xs) - 1); t = yt[i]; d = t - Y          # d = how far above the PCB top edge
    v = ~np.isnan(t)
    ext = v & (d > 0) & (d <= PLATE_EXT)
    w0 = PLATE_EXT + WALL_GAP; w1 = w0 + WALL_T
    wall = v & (d >= w0) & (d <= w1)
    lip = v & (d >= 0.0) & (d <= w0 + 0.01)
    apron = v & (d >= -APRON_IN) & (d <= w1)
    import layout as L
    from scipy.ndimage import distance_transform_edt as edt
    P = np.c_[X.ravel(), Y.ravel()]; cap = np.zeros(X.shape, bool)
    for k in b.keys: cap |= Path(L._cap(k)).contains_points(P).reshape(X.shape) | Path(L.rrect_poly(k[1], k[2], 7.5, 7.5, k[3])).contains_points(P).reshape(X.shape)
    step = abs(float(X[0, 1] - X[0, 0])) or abs(float(X[1, 0] - X[0, 0]))
    far = edt(~cap) * step >= CAP_CLEAR
    return ext, wall & far, lip & far, apron

def plate_outline(b):
    """switch plate outline = PCB outline plus the extension strips, as one polygon"""
    import contourpy
    o = b.outline; xs = np.arange(min(p[0] for p in o) - 2, max(p[0] for p in o) + 2, RES); ys = np.arange(min(p[1] for p in o) - 3, max(p[1] for p in o) + 2, RES)
    X, Y = np.meshgrid(xs, ys); m = Path(o).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)
    ext = masks(b, X, Y)[0]
    f = ndimage.gaussian_filter((m | ext).astype(float), 3)      # soften the 0.8 mm steps at the strip ends (radius about 0.3 mm)
    line = max(contourpy.contour_generator(x=xs, y=ys, z=f).lines(0.5), key=len)[:-1]
    out = [tuple(line[0])]                                        # thin the polygon: keep a point when the direction changes or every 1.5 mm
    for p, q in zip(line[1:], list(line[2:]) + [line[0]]):
        a = out[-1]; cross = abs((p[0] - a[0]) * (q[1] - p[1]) - (p[1] - a[1]) * (q[0] - p[0])); dist = math.hypot(p[0] - a[0], p[1] - a[1])
        if dist > 1.5 or (cross > 1e-4 and dist > 0.12): out.append((round(float(p[0]), 4), round(float(p[1]), 4)))
    return out
if __name__ == '__main__':
    import he_board as HB
    for n in ('he_main', 'he_remote'):
        b = HB.HEBoard(n); xs, yt = top_profile(b); v = ~np.isnan(yt); lab, k = ndimage.label(v)
        runs = [(round(float(xs[lab == i][0]), 1), round(float(xs[lab == i][-1]), 1), round(float(np.nanmean(yt[lab == i])), 1)) for i in range(1, k + 1)]
        po = plate_outline(b)
        def area(p): return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2
        print(n, 'hook runs (x from, x to, edge y):', runs, '| total %.0f mm' % (v.sum() * RES), '| plate outline points', len(po), 'area %.2f vs PCB %.2f cm2' % (area(po) / 100, area(b.outline) / 100))
