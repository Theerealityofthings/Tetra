#!/usr/bin/env python3
"""Arm back plates for the magnetic halves (SmallRig 3/8"-16 + ARRI pins), same mount as the earlier plates.
The PCB has only two M2 holes, so besides the two screwed standoffs the plate carries flat-topped rest posts
that touch the PCB back at clear spots behind the keys: typing pushes the board onto them, so key presses go
straight into the plate. Cut-outs: the USB-C link plug's path out of the inner edge, and on
the main half the USB-C plug path off the top edge."""
import os, sys, math, pickle
import numpy as np
from scipy.spatial import ConvexHull
from matplotlib.path import Path
import gen, he_route as R
from plate_kb import write_stl, area_centroid, rect_dist, RES, PLATE_T, GAP, PCB_Z, BOSS_R, BOSS_H, NUT_AF, SKIN, SCREW_R, PIN_R, PIN_OFF, PIN_DEPTH, POST_R, PILOT_R, MARGIN
import plate_kb
REST_R = 1.6          # rest post radius
REST_CLEAR = 0.9      # copper/parts keep-out around a rest post (post touches only solder mask)
WRAP_R = 14.0         # shrink-wrap closing radius for the arm plate outline (0 = convex hull)
WRAP_SMOOTH = 3.0     # mm, smoothing of that outline
# v13: metal M2 standoffs (female-female, 4 mm long, up to 4 mm across) instead of printed posts. The top screw ends in the
# standoff, so plate + PCB stay together without the back plate; the back plate is held by its own screw from underneath.
STANDOFF = True
GAP = 4.0             # PCB back face to plate floor = standoff length (tallest part: USB-C socket body 3.3 mm)
PCB_Z = PLATE_T + GAP
CLR_R = 1.2           # 2.4 mm clearance hole for the bottom M2 screw
CBORE_R, CBORE_LEFT = 2.3, 2.0     # 4.6 mm counterbore from underneath; 2.0 mm of floor stays under the screw head
# v17: flat underside. The 10 mm arm boss is gone; a separate round puck (he_puck.py) sits in a recess in the underside and
# carries the 1/4"-20 nut and the locking-pin holes. Two M2 screws from underneath go through the puck's flange into a ring
# of pilot holes in the plate; plate holes are 36 deg apart, puck holes 30 deg, so each next pair turns the puck 6 deg.
PUCK = True
MOUNT = {'he_main': (62.0, 18.64), 'he_remote': (70.0, 18.64)}     # mirror images; clear of switch posts, tie pins, back screws
HAND = {'he_main': 1, 'he_remote': -1}    # angles run clockwise seen from underneath on the left half, the other way on the right
RECESS_R, RECESS_D = 17.7, 1.6            # recess in the underside for the puck's flange (17.5 mm radius, 1.5 mm thick)
OPEN_R = 12.2                             # through opening for the puck's body (12.0 mm radius)
RING_R, RING_TOP = 16.6, 5.0              # raised ring around the opening that takes the screws (switch posts reach 5.9)
PCD_R, PLATE_PILOT_R = 14.5, 0.85         # screw circle; 1.7 mm pilot for an M2 screw
N_PLATE, PLATE_PHI = 10, 15.0             # 10 pilot holes, first one 15 deg from the reference direction
NOTCH_ANG, NOTCH = 357.0, (17.7, 20.9, 0.6, 0.8)   # index groove in the underside: from r, to r, half width, depth
TIE_RELIEF = 1.9                          # the ring steps aside around a tie pin (pins are trimmed to 3 mm below the PCB)
FOOT_R, FOOT_D, N_FEET = 4.3, 0.6, 4      # shallow recesses for 8 mm stick-on rubber feet

def ang_xy(c, h, deg, r):
    """board coordinates of the point at angle deg (0 = towards the top edge, clockwise seen from underneath when h = 1)"""
    t = math.radians(deg); return (c[0] - h * r * math.sin(t), c[1] - r * math.cos(t))

def seg_dist(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1; L = vx * vx + vy * vy or 1e-12
    t = max(0, min(1, ((px - x1) * vx + (py - y1) * vy) / L))
    return math.hypot(px - x1 - t * vx, py - y1 - t * vy)

def rest_spots(b, avoid=None):
    """one rest post per key, at the clear back-side spot nearest the key centre (no pads, tracks, vias, holes)"""
    pads = R.pad_prims(b)
    obst = []
    for layers, net, kind, g, ref, key in pads:
        if 1 not in layers: continue
        if kind == 'rrect': x, y, hw, hh, _ = g; obst.append(('c', x, y, math.hypot(hw, hh)))
        else: obst.append(('s', g[0], g[1], g[2], g[3], g[4]))
    for x1, y1, x2, y2, l, n in b.segs:
        if l == 1: obst.append(('s', x1, y1, x2, y2, gen.TRACE_W / 2))
    for x, y, n in b.vias: obst.append(('c', x, y, gen.VIA_D / 2))
    for x, y in b.holes: obst.append(('c', x, y, 2.5))
    ol = Path(b.outline)
    def clear(px, py):
        if not ol.contains_point((px, py)): return False
        if avoid and math.hypot(px - avoid[0], py - avoid[1]) < avoid[2]: return False   # arm nut pocket
        if min(seg_dist(px, py, *b.outline[i], *b.outline[(i + 1) % len(b.outline)]) for i in range(len(b.outline))) < REST_R + 1.0:
            return False
        for o in obst:
            d = math.hypot(px - o[1], py - o[2]) - o[3] if o[0] == 'c' else seg_dist(px, py, *o[1:5]) - o[5]
            if d < REST_R + REST_CLEAR: return False
        return True
    spots = []
    for n, x, y, a in b.keys:
        best = None
        for r in np.arange(0, 12.0, 0.25):
            for t in np.linspace(0, 2 * math.pi, max(8, int(r * 12)), endpoint=False):
                px, py = x + r * math.cos(t), y + r * math.sin(t)
                if clear(px, py) and all(math.hypot(px - sx, py - sy) > 2 * REST_R + 1 for sx, sy in spots):
                    best = (px, py); break
            if best: break
        if best: spots.append(best)
        else: print('  no rest spot near', n)
    return spots

def build(name):
    SUP_R = (RECESS_R + 2.0) if PUCK else BOSS_R          # the plate reaches this far around the mount
    b = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['board']
    fps = {f[0]: f for f in b.fps}
    holes = list(b.holes)
    # through cut-outs (board coords): RJ45 body + cable path out of the bottom edge; USB-C plug path out of the top
    jx, jy, ja = fps['J2'][2]
    from layout import xf as _xf                            # USB-C link socket: its 3.3 mm body fits in the 4.5 mm gap;
    cxj, cyj = _xf(jx, jy, ja, 0.0, 10.0)                   # cut a path for the plug's overmold out of its mouth
    turned = abs(math.sin(math.radians(ja))) > 0.7
    cuts = [(cxj, cyj, 8.0, 7.0) if turned else (cxj, cyj, 7.0, 8.0)]       # half sizes: 16 mm along x 14 mm across
    if 'J1' in fps:
        ux, uy, _ = fps['J1'][2]; cuts.append((ux, uy - 6.0, 7.5, 10.0))
    # arm mount under the centre of all key presses (mean of the key centres): typing loads sit evenly around it
    gx, gy = float(np.mean([k[1] for k in b.keys])), float(np.mean([k[2] for k in b.keys]))
    ol = Path(b.outline)
    best = None
    for bx in np.arange(gx - 40, gx + 40, 0.5):
        for by in np.arange(gy - 40, gy + 40, 0.5):
            if not ol.contains_point((bx, by)): continue
            if any(rect_dist(bx, by, *c) < SUP_R + 1 for c in cuts): continue
            c = math.hypot(bx - gx, by - gy)
            if best is None or c < best[0]: best = (c, bx, by)
    C = (best[1], best[2])
    if PUCK: C = MOUNT[name]
    # rest posts: none over the nut pocket (it opens toward the PCB); keys there get a post just outside it instead
    rest = rest_spots(b, avoid=(C[0], C[1], (RING_R if PUCK else NUT_AF / math.sqrt(3)) + REST_R + 0.6))
    dropped = []
    pts = [(x + (POST_R + MARGIN) * math.cos(t), y + (POST_R + MARGIN) * math.sin(t))
           for x, y in holes for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    pts += [(x + (REST_R + 2.5) * math.cos(t), y + (REST_R + 2.5) * math.sin(t))
            for x, y in rest for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    pts += [(C[0] + (SUP_R + 1) * math.cos(t), C[1] + (SUP_R + 1) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
    pts = np.array(pts); hull = pts[ConvexHull(pts).vertices]
    x0, y0 = hull.min(0) - 2; x1, y1 = hull.max(0) + 2
    import he_lip                                            # v9: wall + lip that hook over the switch plate's top edge
    Z_SP1 = PCB_Z + 1.2 + 1.0 + 1.2                          # top face of the switch plate (PCB 1.2, gap 1.0, plate 1.2)
    Z_LIP0, Z_LIP1 = Z_SP1 + he_lip.LIP_PLAY, Z_SP1 + he_lip.LIP_PLAY + he_lip.LIP_T
    if he_lip.HOOK:
        y0 = min(y0, min(p[1] for p in b.outline) - he_lip.PLATE_EXT - he_lip.WALL_GAP - he_lip.WALL_T - 1.5)
        x0 = min(x0, min(p[0] for p in b.outline) - 1.0); x1 = max(x1, max(p[0] for p in b.outline) + 1.0)
    xs = np.arange(x0, x1, RES); ys = np.arange(y0, y1, RES); zs = np.arange((-1.07 if PUCK else -BOSS_H - 1), (Z_LIP1 if he_lip.HOOK else PCB_Z) + 1, RES)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    hd = np.full(X.shape, -1e9); n = len(hull)
    for i in range(n):
        ax, ay = hull[i]; bx_, by_ = hull[(i + 1) % n]
        ex, ey = bx_ - ax, by_ - ay; L = math.hypot(ex, ey); nx, ny = ey / L, -ex / L
        if (C[0] - ax) * nx + (C[1] - ay) * ny > 0: nx, ny = -nx, -ny
        hd = np.maximum(hd, (X - ax) * nx + (Y - ay) * ny)
    # shrink-wrap: instead of the full convex hull, a smooth closing of the support discs (posts, rest posts, mount).
    # Fills the gaps between neighbouring supports (radius WRAP_R) but drops material where nothing needs support.
    if WRAP_R:
        from scipy.ndimage import distance_transform_edt as edt
        sup = np.zeros(X.shape, bool)
        for x, y in holes: sup |= np.hypot(X - x, Y - y) <= POST_R + MARGIN
        for x, y in rest: sup |= np.hypot(X - x, Y - y) <= REST_R + 2.5
        sup |= np.hypot(X - C[0], Y - C[1]) <= SUP_R + 1
        pad = int(WRAP_R / RES) + 4
        supp = np.pad(sup, pad)
        dil = edt(~supp) * RES <= WRAP_R
        closed = (edt(dil) * RES > WRAP_R)[pad:-pad, pad:-pad]
        from scipy.ndimage import gaussian_filter          # round off the bumps so the outline stays a simple shape
        closed = gaussian_filter(closed.astype(float), WRAP_SMOOTH / RES) > 0.5
        for x, y in holes: closed |= np.hypot(X - x, Y - y) <= POST_R + 1.5
        for x, y in rest: closed |= np.hypot(X - x, Y - y) <= REST_R + 1.5
        hd = np.where(closed, -edt(closed) * RES, edt(~closed) * RES)
    # keep the plate inside the board outline (grown 1 mm) so nothing sticks out past the PCB edge
    # v17: real distance to the board edge (the radius argument used before did not shrink the outline, so the plate
    # under the edge screws reached 0.2-0.4 mm past the board)
    from scipy.ndimage import distance_transform_edt as _edt0
    _fr = 0.1; _fx = np.arange(xs[0], xs[-1] + _fr, _fr); _fy = np.arange(ys[0], ys[-1] + _fr, _fr); _FX, _FY = np.meshgrid(_fx, _fy, indexing='ij')
    _in = ol.contains_points(np.c_[_FX.ravel(), _FY.ravel()]).reshape(_FX.shape)
    _d = np.where(_in, -_edt0(_in) * _fr, _edt0(~_in) * _fr)
    edge_sd = _d[np.clip(np.round((X - _fx[0]) / _fr).astype(int), 0, len(_fx) - 1), np.clip(np.round((Y - _fy[0]) / _fr).astype(int), 0, len(_fy) - 1)]
    # the plate stays 2 mm inside the board edge, except around the screw standoffs, which stay whole to 0.3 mm from it.
    # v17: clipped with distances, not a yes/no mask, so the plate's edge is smooth instead of stepped
    post_d = np.min([np.hypot(X - hx, Y - hy) for hx, hy in holes], axis=0) - (POST_R + 0.3)
    hd = np.maximum(hd, np.minimum(edge_sd + 2.0, np.maximum(post_d, edge_sd + 0.3)))
    def circ(cx, cy, r): return np.hypot(X - cx, Y - cy) - r
    def rect(cx, cy, hw, hh):
        qx, qy = np.abs(X - cx) - hw, np.abs(Y - cy) - hh
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
    def hexa(cx, cy, af):
        ux, uy = X - cx, Y - cy; dd = np.abs(ux)
        for a in (60, 120):
            t = math.radians(a); dd = np.maximum(dd, np.abs(ux * math.cos(t) + uy * math.sin(t)))
        return dd - af / 2
    through = np.min([rect(*c) for c in cuts], axis=0)
    # hook geometry from a fine raster, turned into signed distances and sampled on this grid
    from scipy.ndimage import distance_transform_edt as _edt
    fr = 0.1; fx = np.arange(xs[0], xs[-1] + fr, fr); fy = np.arange(ys[0], ys[-1] + fr, fr); FX, FY = np.meshgrid(fx, fy, indexing='ij')
    def sd(mask):
        d = np.where(mask, -_edt(mask) * fr, _edt(~mask) * fr)
        return d[np.clip(np.round((X - fx[0]) / fr).astype(int), 0, len(fx) - 1), np.clip(np.round((Y - fy[0]) / fr).astype(int), 0, len(fy) - 1)]
    _ext, _wall, _lip, _apron = he_lip.masks(b, FX, FY)
    wall2, lip2, apron2 = sd(_wall), sd(_lip | _wall), sd(_apron)
    pads_under = np.min([circ(x, y, POST_R + 1.5) for x, y in holes] + [circ(x, y, REST_R + 1.5) for x, y in rest], axis=0)
    pads_under = np.maximum(pads_under, edge_sd + 0.3)        # v17: ...but never past the board edge
    hd = np.minimum(hd, pads_under)          # plate always continues under every post, even near the board edge
    h = HAND[name]
    if PUCK:
        mount_pad = np.maximum(circ(*C, RECESS_R + 2.0), edge_sd + 2.0)
        hd = np.minimum(hd, mount_pad)
        opening = circ(*C, OPEN_R); recess = circ(*C, RECESS_R)
        ring = np.maximum(circ(*C, RING_R), -circ(*C, OPEN_R))
        ties = getattr(b, 'ties', [])
        if ties: ring = np.maximum(ring, -np.min([circ(x, y, TIE_RELIEF) for x, y in ties], axis=0))
        ppil = np.min([circ(*ang_xy(C, h, PLATE_PHI + 360.0 / N_PLATE * i, PCD_R), PLATE_PILOT_R) for i in range(N_PLATE)], axis=0)
        # index groove: a short radial slot in the underside just outside the recess
        t = math.radians(NOTCH_ANG); ex, ey = -h * math.sin(t), -math.cos(t)
        ur = (X - C[0]) * ex + (Y - C[1]) * ey; ut = -(X - C[0]) * ey + (Y - C[1]) * ex
        notch = np.maximum(np.maximum(NOTCH[0] - 0.5 - ur, ur - NOTCH[1]), np.abs(ut) - NOTCH[2])
        # feet: spread over the plate, clear of the recess, the screw counterbores and the plate's own edge
        cand = [(x, y) for x in np.arange(xs[0], xs[-1], 1.0) for y in np.arange(ys[0], ys[-1], 1.0)]
        def ok(p):
            i = int(round((p[0] - xs[0]) / RES)); j = int(round((p[1] - ys[0]) / RES))
            if not (0 <= i < len(xs) and 0 <= j < len(ys)): return False
            if hd[i, j] > -(FOOT_R + 1.5) or through[i, j] < FOOT_R + 1.5: return False
            if math.hypot(p[0] - C[0], p[1] - C[1]) < RECESS_R + NOTCH[1] - NOTCH[0] + FOOT_R + 1.5: return False
            return all(math.hypot(p[0] - x, p[1] - y) > CBORE_R + FOOT_R + 1.5 for x, y in holes)
        cand = [p for p in cand if ok(p)]
        feet = [max(cand, key=lambda p: math.hypot(p[0] - C[0], p[1] - C[1]))]
        while len(feet) < N_FEET: feet.append(max(cand, key=lambda p: min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in feet)))
        footc = np.min([circ(x, y, FOOT_R) for x, y in feet], axis=0)
    boss = circ(*C, BOSS_R); nut = hexa(*C, NUT_AF); screw = circ(*C, SCREW_R)
    pins = np.minimum(circ(C[0] - PIN_OFF, C[1], PIN_R), circ(C[0] + PIN_OFF, C[1], PIN_R))
    posts = np.min([circ(x, y, POST_R) for x, y in holes], axis=0)
    pilots = np.min([circ(x, y, PILOT_R) for x, y in holes], axis=0)
    rposts = np.min([circ(x, y, REST_R) for x, y in rest], axis=0)
    clr = np.min([circ(x, y, CLR_R) for x, y in holes], axis=0); cbore = np.min([circ(x, y, CBORE_R) for x, y in holes], axis=0)
    print('   screw holes to arm mount centre:', [round(math.hypot(x - C[0], y - C[1]), 1) for x, y in holes], '(boss radius %.1f)' % BOSS_R)
    sdf = np.empty((len(xs), len(ys), len(zs)), np.float32)
    for k, z in enumerate(zs):
        def slab(d2, z0, z1): return np.maximum(d2, abs(z - (z0 + z1) / 2) - (z1 - z0) / 2)
        solid = slab(np.maximum(hd, -through), 0, PLATE_T)
        if not PUCK: solid = np.minimum(solid, slab(boss, -BOSS_H, PLATE_T))
        if PUCK: solid = np.minimum(solid, slab(ring, PLATE_T - 0.5, RING_TOP))
        if not STANDOFF: solid = np.minimum(solid, slab(posts, 0, PCB_Z))
        solid = np.minimum(solid, slab(np.maximum(rposts, -hd - 0.0) if False else rposts, 0, PCB_Z))
        if he_lip.HOOK: solid = np.minimum(solid, slab(np.maximum(apron2, -through), 0, PLATE_T))      # floor under the hook, tied into the plate
        if he_lip.HOOK: solid = np.minimum(solid, slab(wall2, 0, Z_LIP1))                               # wall behind the top edge
        if he_lip.HOOK: solid = np.minimum(solid, slab(lip2, Z_LIP0, Z_LIP1))                           # lip over the switch plate's edge
        if PUCK:
            cut = slab(opening, -2, PCB_Z + 2)
            cut = np.minimum(cut, slab(recess, -2, RECESS_D))
            cut = np.minimum(cut, slab(ppil, RECESS_D - 0.5, PCB_Z + 2))
            cut = np.minimum(cut, slab(notch, -2, NOTCH[3]))
            cut = np.minimum(cut, slab(footc, -2, FOOT_D))
        else:
            cut = slab(screw, -BOSS_H - 1, -BOSS_H + SKIN + 0.01)
            cut = np.minimum(cut, slab(nut, -BOSS_H + SKIN, PLATE_T + 1))
            cut = np.minimum(cut, slab(pins, -BOSS_H - 1, -BOSS_H + PIN_DEPTH))
        if STANDOFF:
            cut = np.minimum(cut, slab(clr, -BOSS_H - 1, PCB_Z + 1))
            cut = np.minimum(cut, slab(cbore, -BOSS_H - 1, PLATE_T - CBORE_LEFT))
        else:
            cut = np.minimum(cut, slab(pilots, PLATE_T - 1.5, PCB_Z + 1))
        sdf[:, :, k] = np.maximum(solid, -cut)
    out = os.path.join(gen.ROOT, name, f'{name}_back_plate.stl' if PUCK else f'{name}_arm_plate.stl')
    vol, ncomp = write_stl(sdf, xs, ys, zs, out, f'{name} back plate' if PUCK else f'{name} arm plate')
    ext = hull.max(0) - hull.min(0)
    print(f'{name}: {len(rest)} rest posts ({len(dropped)} over the nut pocket dropped), mount at ({C[0]:.1f}, {C[1]:.1f}); plate {ext[0]:.0f} x {ext[1]:.0f} mm, '
          f'{vol / 1000:.1f} cm3, {os.path.getsize(out) / 1e6:.1f} MB')
    return dict(name=name, mount=C, hull=hull.tolist(), rest=rest, holes=holes, cuts=cuts, feet=feet if PUCK else [], hand=h,
                pilots=[ang_xy(C, h, PLATE_PHI + 360.0 / N_PLATE * i, PCD_R) for i in range(N_PLATE)] if PUCK else [],
                grid=(xs, ys, zs), sdf=sdf)

if __name__ == '__main__':
    res = [build(n) for n in (sys.argv[1:] or ['he_main', 'he_remote'])]
    pickle.dump(res, open(os.path.join(gen.HERE, 'he_plates.pkl'), 'wb'))
