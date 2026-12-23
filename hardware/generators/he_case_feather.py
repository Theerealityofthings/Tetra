#!/usr/bin/env python3
"""Peacock-eye laser marking on both case halves, in the funnel-shaped pocket under the inner key column, between the thumb
keys and the edge by the link USB-C. Modelled on a close-up of a real eye: no outlines or rings, only fine parallel barbs in a
herringbone off a central rachis. Three zones (heart-shaped pupil, the band around it, the outer band) are told apart by the
barbs' angle and spacing, with a thin unmarked gap between them (the dark edge around the pupil in the photo).
Egg-shaped overall, narrow end and rachis pointing down into the funnel. Same drawing on both halves, mirrored, at the
largest size that fits both pockets (keycaps +0.5 mm, chamfer +1 mm). Writes case_v1/{half}_feather.svg/.dxf (mm, y down)."""
import os, pickle, math, numpy as np
from matplotlib.path import Path
import gen, he_case as H
from layout import rrect_poly
LINE = 0.08                                   # engraved line width (mm)
CAP_MARGIN, EDGE_MARGIN, TEXT_GAP = 0.5, 1.0, 1.0
EGG_B, EGG_A, EGG_K = 1.0, 1.22, -0.20        # egg: half-width, half-height, top-heaviness (negative: fuller at the bottom, like a real eye)
HEART_K = -0.10                               # the same for the heart-shaped centre
# zone: (slope of the barbs in degrees above horizontal, spacing between barbs in mm, perpendicular)
ZONES = {'band': (50, 0.15), 'outer': (38, 0.22)}            # the pupil is left unmarked: a dark heart
V2 = True                                     # ragged tips, quill tail, bronze ring, curved barbs (the chosen design)
RAGGED, CURVE = 0.10, 0.12
RACHIS_CLEAR = 0.18                           # barbs start this far from the shaft line                    # max tip shortening (share of the barb), barb bow (share of length)
BRONZE_SP = 0.42                              # bronze ring: barbs twice as far apart, so it reads mid-tone
V3 = False                                    # fan: the vane widens below the eye, as in a real feather
FAN_SPREAD = 1.1                              # how fast the allowed half-width grows below the eye centre (mm per mm)
FAN_SP_GROW = 0.45                            # barb spacing grows by this share per eye-height below the eye
FAN_DEG_LOW = 22                              # barb angle at the base (degrees above horizontal); 38 at the eye
GAP = 0.30                                    # unmarked gap between zones (mm)

def egg(n=400, c=(0.0, 0.0), sc=1.0):
    t = np.linspace(0, 2 * np.pi, n)
    return np.c_[c[0] + sc * EGG_B * np.sin(t) * (1 + EGG_K * np.cos(t)), c[1] + sc * EGG_A * np.cos(t)]

def heart(n=600, c=(0.0, 0.0), rx=1.0, ry=1.0, depth=0.32, half_angle=21):
    """classic peacock pupil: rounded top, two lobes at the bottom, a deep V notch cut up its middle where the rachis
    enters (the band's colour pushes up into it). depth = notch depth as a share of the full height."""
    t = np.linspace(0, 2 * np.pi, n)
    P = np.c_[rx * np.sin(t) * (1 + HEART_K * np.cos(t)), ry * np.cos(t)]
    # cut the V: apex at (0, -ry + depth*2*ry), opening downward
    apex = -ry + depth * 2 * ry; k = math.tan(math.radians(half_angle))
    inside_v = (P[:, 1] < apex) & (np.abs(P[:, 0]) < (apex - P[:, 1]) * k)
    out = []
    for i in range(n):
        if not inside_v[i]: out.append(P[i])
        elif out and not np.array_equal(out[-1], [0, apex]):
            # replace the cut part by the two sides of the V
            x0 = (apex - P[i, 1]) * k * np.sign(P[i, 0])
            if len(out) and abs(out[-1][1] - apex) > 1e-9 and (len(out) < 2 or not np.allclose(out[-2], [0, apex])):
                out.append(np.array([x0, P[i, 1]])); out.append(np.array([0.0, apex]))
    Q = np.array(out)
    # rebuild cleanly: walk the outline, insert the V where the bottom was removed
    keep = ~inside_v
    idx = np.where(keep)[0]
    cut = np.where(np.diff(idx) > 1)[0]
    if len(cut):
        a_end, b_start = idx[cut[0]], idx[cut[0] + 1]
        Q = np.vstack([P[:a_end + 1], [[0.0, apex]], P[b_start:]])
    else:
        Q = P[keep]
    return Q + np.array(c)

FAN_W, FAN_LEN, TIP_LEN = 0.22, 1.0, 0.75    # fan: half-width growth per unit below the eye centre, its length, the rounded tip

def silhouette(n=500, sc=1.0):
    """the whole feather's outline: the egg's upper half (the eye end), then a vane that widens downward like a real
    feather (wider below the eye than at it), rounding off into the quill. Local frame, rachis along -y."""
    t = np.linspace(0, np.pi / 2, n // 4)
    top = np.c_[EGG_B * np.sin(t) * (1 + EGG_K * np.cos(t)), EGG_A * np.cos(t)][::-1]      # from the top (0, A) to (1, 0)
    y = np.linspace(0, -FAN_LEN, n // 4); w = 1.0 + FAN_W * (-y)
    wmax = w[-1]; u = np.linspace(0, 1, n // 4)[1:]
    yt = -FAN_LEN - TIP_LEN * u; wt = wmax * np.sqrt(np.clip(1 - u ** 2, 0, 1))           # rounded bottom
    right = np.vstack([top, np.c_[w, y], np.c_[wt, yt]])
    left = right[::-1] * [-1, 1]
    return np.vstack([right, left[1:]]) * sc

def free_mask(name, text_rows=None):
    b = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['board']
    o = np.array(b.outline)
    xs = np.arange(o[:, 0].min() - 2, o[:, 0].max() + 2, 0.1); ys = np.arange(o[:, 1].min() - 2, o[:, 1].max() + 2, 0.1)
    e, X, Y = H.fields(b, xs, ys)
    ok = (e - (H.CLR + H.WALL)) < -(H.CH + EDGE_MARGIN)
    pts = np.c_[X.ravel(), Y.ravel()]
    for n, x, y, a in b.keys:
        hw = 7.5 if n[0] in 'PT' else 8.5
        ok &= ~Path(rrect_poly(x, y, hw + CAP_MARGIN, 7.5 + CAP_MARGIN, a)).contains_points(pts).reshape(X.shape)
    text_rows = pickle.load(open('/tmp/marking_both.pkl', 'rb')).get(name)
    if text_rows:
        allp = np.vstack([p for r in text_rows for p in r['polys']]); (x0, y0), (x1, y1) = allp.min(0), allp.max(0)
        ok &= ~((X > x0 - TEXT_GAP) & (X < x1 + TEXT_GAP) & (Y > y0 - TEXT_GAP) & (Y < y1 + TEXT_GAP))
    # the pocket: from a little above the inner column's lowest key down into the funnel, on the link-socket side
    keys = [k for k in b.keys if k[0][0] != 'T']
    inner = max(keys, key=lambda k: k[1]) if name == 'he_main' else min(keys, key=lambda k: k[1])
    low = max((k for k in keys if abs(k[1] - inner[1]) < 3), key=lambda k: k[2])
    ok &= Y > low[2] + 7.5 - 9.0
    ok &= (X > low[1] - 9) if name == 'he_main' else (X < low[1] + 9)
    return ok, xs, ys, b

def place(P, s, ang, cx, cy):
    a = math.radians(ang); c, si = math.cos(a), math.sin(a)
    x, y = P[:, 0] * s, P[:, 1] * s
    return np.c_[cx + x * c + y * si, cy - (-x * si + y * c)]          # local +y = up on the board (y down)

def fit_egg(ok, xs, ys, angles=range(-40, 41, 5)):
    rim = np.vstack([silhouette(240, sc=r) for r in (1.0, 0.7, 0.4)]) if V3 else \
          np.vstack([egg(160, sc=r) for r in (1.0, 0.7, 0.4)] + [[[0, -EGG_A - 0.06]]])
    X, Y = np.meshgrid(xs, ys, indexing='ij'); P = np.c_[X[ok], Y[ok]]
    def fits(cx, cy, s, ang):
        q = place(rim, s, ang, cx, cy)
        i = np.round((q[:, 0] - xs[0]) / 0.1).astype(int); j = np.round((q[:, 1] - ys[0]) / 0.1).astype(int)
        if (i < 0).any() or (j < 0).any() or (i >= ok.shape[0]).any() or (j >= ok.shape[1]).any(): return False
        return bool(ok[i, j].all())
    best = (0,)
    for cx, cy in P[::4]:
        for ang in angles:
            lo = best[0]
            if not fits(cx, cy, lo + 0.02 if lo else 1.5, ang): continue
            hi = 15.0
            while hi - lo > 0.02:
                m = (lo + hi) / 2
                if fits(cx, cy, m, ang): lo = m
                else: hi = m
            best = (lo, cx, cy, ang)
    return best, fits

# the eye as Darwin describes it, from the centre out: an indented dark centre, a rich green zone, a broad coppery-brown
# zone, narrow zones of slightly different shades, an almost transparent zone round part of the disc, then the barbs.
# Zones are measured as a share r of the way from the centre's edge (r = 0) to the outer edge (r = 1) at every point, so each
# band keeps its proportion all round the eye, every gap is the same width, and the centre's notch fades outward band by band
# ('the surrounding zones likewise shew traces' of the indentation).
PUPIL_LIFT = 0.08                             # how high the dark centre sits (x A): lower = more even bands round the eye
ZONE_GAP = 0.22                               # every gap between zones, mm
# zone: (r from, r to, barb angle deg, spacing mm, ragged tips)
ZONE_STACK = [('green',   0.00, 0.28, 50, 0.15, False),
              ('copper',  0.28, 0.54, 46, 0.30, False),
              ('narrow1', 0.54, 0.63, 44, 0.15, False),
              ('narrow2', 0.63, 0.72, 42, 0.30, False),
              ('outer',   0.72, 1.00, 38, 0.22, True)]
CLEAR_ZONE = 0.36                             # the almost transparent zone: a wider gap before the outer barbs, upper part only

def drawing(s, room=None):
    """the eye in mm, local frame (rachis along -y). s = egg half-width in mm."""
    from scipy.spatial import cKDTree
    A = EGG_A * s
    outer = egg(1600, sc=s); pupil = heart(1600, c=(0, PUPIL_LIFT * A), rx=0.46 * s, ry=0.50 * s)
    P_out, P_pup = Path(outer), Path(pupil); T_out, T_pup = cKDTree(outer), cKDTree(pupil)
    def coord(q):
        """r (0 at the centre's edge, 1 at the outer edge), local thickness T (mm), and whether q is in the disc"""
        di = T_pup.query(q)[0]; do = T_out.query(q)[0]
        ok = P_out.contains_points(q) & ~P_pup.contains_points(q)
        T = di + do; return di / np.maximum(T, 1e-9), T, ok
    def zone(q, z):
        _, r0, r1, *_ = next(Z for Z in ZONE_STACK if Z[0] == z)
        r, T, ok = coord(q)
        g_in = LINE if r0 == 0 else ZONE_GAP / 2
        if z == 'outer': g_in = np.where(q[:, 1] > 0.10 * A, CLEAR_ZONE - ZONE_GAP / 2, ZONE_GAP / 2)
        g_out = LINE / 2 if r1 == 1 else ZONE_GAP / 2
        g = ok & ((r - r0) * T > g_in) & ((r1 - r) * T > g_out)
        if z == 'outer' and room is not None: g &= room(q)
        return g
    rng = np.random.default_rng(7); lines = []
    ymin, ymax = -A * 1.1, A * 1.1
    for z, r0, r1, deg, sp, ragged in ZONE_STACK:
        k = math.tan(math.radians(deg)); dy = sp / math.cos(math.radians(deg))
        for side in (-1, 1):
            for y0 in np.arange(ymin - 2 * s * k, ymax, dy):
                x = np.linspace(0, 1.4 * s, int(1.4 * s / 0.01)) * side
                q = np.c_[x, y0 + np.abs(x) * k + CURVE * x * x / s]         # same curve for every barb in a zone: no crossings
                m = zone(q, z) & (np.abs(x) > RACHIS_CLEAR)
                idx = np.where(m)[0]
                if not len(idx): continue
                for run in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1):
                    if len(run) * 0.01 < 0.12: continue
                    if ragged: run = run[:max(12, int(len(run) * (1 - RAGGED * rng.random() ** 1.5)))]
                    pts = q[run][::max(1, len(run) // 12)]
                    if not np.array_equal(pts[-1], q[run[-1]]): pts = np.vstack([pts, q[run[-1]]])
                    lines.append(pts)
    apex_y = pupil[np.argmin(np.abs(pupil[:, 0]) + 10 * (pupil[:, 1] > PUPIL_LIFT * A))][1]
    lines.append(np.array([[0, -A], [0, apex_y]]))                       # rachis, ending at the V's apex
    return lines

def quill_tail(s, fits_, masks):
    """shaft continued past the egg into the funnel's tip, thinning to a point, with short loose barbs along it.
    Grown only as far as every point stays on the allowed face on both halves."""
    A = EGG_A * s
    def ok_all(P):
        for name, (best, f) in fits_.items():
            ok, xs, ys, b = masks[name]; _, cx, cy, ang = best
            Q = place(np.c_[(-P[:, 0] if name == 'he_remote' else P[:, 0]), P[:, 1]], 1.0, ang, cx, cy)
            i = np.round((Q[:, 0] - xs[0]) / 0.1).astype(int); j = np.round((Q[:, 1] - ys[0]) / 0.1).astype(int)
            if (i < 0).any() or (j < 0).any() or (i >= ok.shape[0]).any() or (j >= ok.shape[1]).any() or not ok[i, j].all():
                return False
        return True
    lines = []; L = 0.0
    while L < 8.0 and ok_all(np.array([[0, -A - L - 0.1]])): L += 0.1
    if L < 0.4: return lines
    lines.append(np.array([[0, -A], [0, -A - L]]))
    k = math.tan(math.radians(ZONES['outer'][0]))
    egg_path = Path(egg(400, sc=s * 1.0)); egg_far = egg(400, sc=s)
    from scipy.spatial import cKDTree
    eggtree = cKDTree(egg_far)
    for v in np.arange(0.30, L - 0.3, 0.30):                          # loose barbs, shorter toward the tip
        ln = 0.85 * (1 - v / L) + 0.15
        for side in (-1, 1):
            x = side * np.linspace(RACHIS_CLEAR, RACHIS_CLEAR + ln, 10)
            P = np.c_[x, -A - v + np.abs(x - side * RACHIS_CLEAR) * k + CURVE * x * x / s]
            good = ~egg_path.contains_points(P) & (eggtree.query(P)[0] > GAP)
            P = P[:np.argmin(good) if not good.all() else len(P)]
            while len(P) >= 3 and not ok_all(P): P = P[:-1]
            if len(P) >= 3 and np.hypot(*(P[-1] - P[0])) > 0.15: lines.append(P)
    print(f'quill tail {L:.1f} mm past the egg, {len(lines) - 1} loose barbs')
    return lines

MIN_SEP = 0.12                                # centre-to-centre: lines closer than this count as overlapping (band barbs are 0.15 apart)

def declutter(lines, keep_first=()):
    """remove lines that come closer than MIN_SEP to another line; the shorter of each pair goes"""
    from scipy.spatial import cKDTree
    def dense(l):
        cl = np.r_[0, np.cumsum(np.hypot(*np.diff(l, axis=0).T))]; t = np.linspace(0, cl[-1], max(int(cl[-1] / 0.02), 2))
        return np.c_[np.interp(t, cl, l[:, 0]), np.interp(t, cl, l[:, 1])], cl[-1]
    D = [dense(l) for l in lines]
    alive = np.ones(len(lines), bool); removed = 0
    pts = np.vstack([d for d, _ in D]); lab = np.concatenate([[i] * len(d) for i, (d, _) in enumerate(D)])
    tr = cKDTree(pts); pairs = tr.query_pairs(MIN_SEP, output_type='ndarray')
    pairs = pairs[lab[pairs[:, 0]] != lab[pairs[:, 1]]]
    for a, b in sorted({(min(lab[i], lab[j]), max(lab[i], lab[j])) for i, j in pairs}):
        if not (alive[a] and alive[b]): continue
        if a in keep_first or b in keep_first:                         # the shaft stays; the barb goes
            loser = b if a in keep_first else a
        else:
            loser = a if D[a][1] < D[b][1] else b
        alive[loser] = False; removed += 1
    return [l for l, k_ in zip(lines, alive) if k_], removed

def write(name, lines, d):
    sv = ''.join('<polyline points="' + ' '.join(f'{x:.4f},{y:.4f}' for x, y in l) + '"/>' for l in lines)
    open(os.path.join(d, f'{name}_feather.svg'), 'w').write(
        '<svg xmlns="http://www.w3.org/2000/svg" width="140mm" height="90mm" viewBox="5 -20 140 90">'
        f'<g fill="none" stroke="black" stroke-width="{LINE}" stroke-linecap="round">{sv}</g></svg>')
    L = ['0', 'SECTION', '2', 'HEADER', '9', '$INSUNITS', '70', '4', '0', 'ENDSEC', '0', 'SECTION', '2', 'ENTITIES']
    for l in lines:
        for (x1, y1), (x2, y2) in zip(l[:-1], l[1:]):
            L += ['0', 'LINE', '8', 'FEATHER_LINES', '10', f'{x1:.4f}', '20', f'{-y1:.4f}', '11', f'{x2:.4f}', '21', f'{-y2:.4f}']
    L += ['0', 'ENDSEC', '0', 'EOF']
    open(os.path.join(d, f'{name}_feather.dxf'), 'w').write('\n'.join(L) + '\n')

def main():
    text = pickle.load(open('/tmp/marking.pkl', 'rb'))
    masks = {name: free_mask(name, tx) for name, tx in (('he_main', text), ('he_remote', None))}
    best = None
    for ang in range(-60, 61, 5):                  # one tilt for both halves, mirrored on the right
        r = {}
        for name, (ok, xs, ys, b) in masks.items():
            r[name] = fit_egg(ok, xs, ys, [-ang if name == 'he_remote' else ang])
        sm = min(v[0][0] for v in r.values())
        if best is None or sm > best[0]: best = (sm, ang, r)
    fits_ = best[2]
    for name, (bst, _) in fits_.items():
        print(f'{name}: largest egg at mirrored tilt {bst[3]}: {2 * bst[0] * EGG_A:.2f} tall, centre ({bst[1]:.1f}, {bst[2]:.1f})')
    s = 0.99 * min(v[0][0] for v in fits_.values())
    def room(q):
        """local points that are on the allowed face on BOTH halves (the drawing is identical, mirrored)"""
        good = np.ones(len(q), bool)
        for name, (best, f) in fits_.items():
            ok, xs, ys, b = masks[name]; _, cx, cy, ang = best
            Q = place(np.c_[(-q[:, 0] if name == 'he_remote' else q[:, 0]), q[:, 1]], 1.0, ang, cx, cy)
            i = np.round((Q[:, 0] - xs[0]) / 0.1).astype(int); j = np.round((Q[:, 1] - ys[0]) / 0.1).astype(int)
            inb = (i >= 0) & (j >= 0) & (i < ok.shape[0]) & (j < ok.shape[1])
            g = np.zeros(len(q), bool); g[inb] = ok[i[inb], j[inb]]; good &= g
        return good
    local = drawing(s, room)
    shaft = local.pop()                                                # [[0, base], [0, apex]]
    if V2 and not V3:
        tail = quill_tail(s, fits_, masks)
        if tail:
            shaft = np.array([tail[0][-1], shaft[-1]])                 # one shaft from the tail's tip to the V's apex
            local += tail[1:]
    local = [shaft] + local
    local, nrm = declutter(local, keep_first=(0,))
    print(f'removed {nrm} lines that came closer than {MIN_SEP} mm to another')
    d = os.path.join(gen.ROOT, 'case_v1'); out = {}
    for name, (best, f) in fits_.items():
        _, cx, cy, ang = best
        assert f(cx, cy, s, ang)
        mir = name == 'he_remote'
        L = [place(np.c_[(-l[:, 0] if mir else l[:, 0]), l[:, 1]], 1.0, ang, cx, cy) for l in local]
        write(name, L, d); out[name] = dict(lines=L, fills=[])
        allp = np.vstack(L)
        print(f'{name}: eye {np.ptp(allp[:, 0]):.1f} x {np.ptp(allp[:, 1]):.1f} mm, tilt {ang}, x {allp[:, 0].min():.1f}..{allp[:, 0].max():.1f}, '
              f'y {allp[:, 1].min():.1f}..{allp[:, 1].max():.1f}; {len(L)} barbs')
    pickle.dump(dict(scale=s, halves=out), open('/tmp/feather_v2.pkl' if V2 else '/tmp/feather.pkl', 'wb'))

if __name__ == '__main__':
    main()
