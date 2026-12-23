#!/usr/bin/env python3
"""
Arm back plates for the keyboard halves (SmallRig 3/8"-16 screw + ARRI locating pins).

Kept as small as possible: the plate is only the hull of the three M2 standoffs and the mount boss,
it sits 4.5 mm behind the PCB (enough for the hot-swap sockets, switch pins and stick pins), and it
is cut away around the Pico (which hangs deeper) and the split-link header (cable goes straight out the back).

Geometry (z up = toward the PCB):
  z = -BOSS_H .. 0   mount boss, on the arm side; ARRI pin holes in its bottom face, arm screw enters there
  z = 0 .. PLATE_T   plate
  z = PLATE_T .. PCB_Z  M2 standoffs (self-tapping pilots); PCB back face rests on them
The 3/8"-16 nut drops into the boss from the PCB side before the board goes on.
"""
import os, sys, struct, pickle, math
import numpy as np
from skimage.measure import marching_cubes
from matplotlib.path import Path
from scipy.spatial import ConvexHull
import gen
from layout import (MODULE_AT, MODULE_ANGLE, MODULE_RECT, MODULE_HOLES, STICK_LEAN, STICK_ROLL, CAP_ABOVE_KEYS, EAR_AT)

RES = 0.4
PLATE_T = 4.0
GAP = 4.5                 # PCB back face to plate: sockets 1.85 mm, switch/stick pins and solder < 3.5 mm
PCB_Z = PLATE_T + GAP
BOSS_R, BOSS_H = 13.0, 10.0
NUT_AF = 14.29 + 0.4      # 3/8"-16 hex nut (9/16" across flats) + print clearance; flats face the pins
SKIN = 4.0                # plastic under the nut (above the 3 mm pin holes); arm screw passes through it
SCREW_R = 5.0
PIN_R, PIN_OFF, PIN_DEPTH = 3.15 / 2, 9.0, 3.0
POST_R, PILOT_R = 2.4, 0.85
MARGIN = 4.0              # plate edge beyond the standoffs / boss
PICO_CUT = (10.5 + 0.6, 25.5 + 0.6)   # half-size of the opening around the Pico (+ USB plug channel)
LINK_CUT = (5.4 + 3.0, 1.6 + 3.0)
PORT_CUT = (7.9 + 2.5, 1.6 + 2.5)     # stick-module cable plugs into J2 from the back
# stick module (typing_left): a 1/4"-20 accessory point (ear) on the plate, a SmallRig 2157 mini magic arm, and a
# printed cradle with a 1/4"-20 nut screwed to the back of the module
STICK_EAR = False                     # accessory point for the stick module's mini arm (joystick version: later)
EAR_R, EAR_Z = 10.0, (-4.0, PLATE_T)  # ear boss: r 10, z -4 .. 4 (8 mm thick)
QNUT_AF = 11.11 + 0.4                 # 1/4"-20 hex nut, 7/16" across flats (+ print clearance)
QNUT_T = 5.6 + 0.4
QSCREW_R = 3.3                        # 1/4" clearance
CRADLE_POST, CRADLE_T, CRADLE_BOSS_R, CRADLE_SKIN = 4.0, 3.0, 9.0, 3.0
POST_RM = 2.6
KEYTOP = PCB_Z + 1.6 + 8.4            # Choc v1 + CFX keycap top above the plate's z = 0 (approx.)
STICK_H = 1.6 + 18.0                  # module back face to stick-cap top (TMR PS4 stick + cap, approx.)

_ma = math.radians(MODULE_ANGLE); _c, _s = math.cos(_ma), math.sin(_ma)
def to_board(lx, ly):
    return MODULE_AT[0] + lx * _c + ly * _s, MODULE_AT[1] - lx * _s + ly * _c
def to_local(X, Y):
    dx, dy = X - MODULE_AT[0], Y - MODULE_AT[1]
    return dx * _c - dy * _s, dx * _s + dy * _c
def lrect(LX, LY, r):
    x0, x1, y0, y1 = r
    qx = np.abs(LX - (x0 + x1) / 2) - (x1 - x0) / 2; qy = np.abs(LY - (y0 + y1) / 2) - (y1 - y0) / 2
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)

def write_stl(sdf, xs, ys, zs, out, title):
    from scipy import ndimage
    lab, ncomp = ndimage.label(sdf < 0)
    assert ncomp == 1, f'{title}: {ncomp} separate pieces'
    verts, faces, _, _ = marching_cubes(sdf, level=0.0, spacing=(RES, RES, RES))
    verts += np.array([xs[0], ys[0], zs[0]])
    verts[:, 1] *= -1; faces = faces[:, ::-1]
    tri = verts[faces]
    keep = (np.abs(tri[:, 0] - tri[:, 1]).max(1) > 0) & (np.abs(tri[:, 1] - tri[:, 2]).max(1) > 0) & (np.abs(tri[:, 0] - tri[:, 2]).max(1) > 0)
    faces = faces[keep]; tri = tri[keep]                      # drop zero-size triangles (the mesh stays closed)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    vol = np.einsum('ij,ij->i', tri[:, 0], nrm).sum() / 6
    if vol < 0:
        faces = faces[:, ::-1]; tri = verts[faces]; nrm = -nrm; vol = -vol
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    with open(out, 'wb') as fh:
        fh.write(title.encode()[:80].ljust(80, b' '))
        fh.write(struct.pack('<I', len(faces)))
        rec = np.zeros(len(faces), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        rec['n'] = nrm; rec['v'] = tri; fh.write(rec.tobytes())
    return vol, ncomp

def area_centroid(poly):
    a = cx = cy = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % len(poly)]
        c = x0 * y1 - x1 * y0; a += c; cx += (x0 + x1) * c; cy += (y0 + y1) * c
    return cx / (3 * a), cy / (3 * a)

def rect_dist(px, py, cx, cy, hw, hh):
    qx, qy = abs(px - cx) - hw, abs(py - cy) - hh
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0)

def build(name):
    d = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))
    h = d['half']
    holes, (px, py), (lx, ly) = h['holes'], h['mcu'], h['link']
    port = h.get('port')
    ol = Path(h['outline'])
    # mount under the board's centre of area (balanced on the arm), moved just far enough to clear the Pico/link openings
    gx, gy = area_centroid(h['outline'])
    best = None
    for bx in np.arange(gx - 40, gx + 40, 0.5):
        for by in np.arange(gy - 40, gy + 40, 0.5):
            if not ol.contains_point((bx, by)): continue
            if rect_dist(bx, by, px, py - 10, PICO_CUT[0], PICO_CUT[1] + 10) < BOSS_R + 1: continue
            if rect_dist(bx, by, lx, ly, *LINK_CUT) < BOSS_R + 1: continue
            c = math.hypot(bx - gx, by - gy)
            if best is None or c < best[0]: best = (c, bx, by)
    C = (best[1], best[2])
    # plate outline = hull of standoffs and boss (+ the module wall on typing_left), grown by MARGIN
    pts = [(x + (POST_R + MARGIN) * math.cos(t), y + (POST_R + MARGIN) * math.sin(t))
           for x, y in holes for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    pts += [(C[0] + (BOSS_R + 1) * math.cos(t), C[1] + (BOSS_R + 1) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 96, endpoint=False)]
    if port and STICK_EAR:            # typing_left: reach out to the stick module's accessory point
        pts += [(EAR_AT[0] + (EAR_R + 0.5) * math.cos(t), EAR_AT[1] + (EAR_R + 0.5) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    pts = np.array(pts); hull = pts[ConvexHull(pts).vertices]
    x0, y0 = hull.min(0) - 2; x1, y1 = hull.max(0) + 2
    xs = np.arange(x0, x1, RES); ys = np.arange(y0, y1, RES); zs = np.arange(-BOSS_H - 1, PCB_Z + 1, RES)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    hd = np.full(X.shape, -1e9)
    n = len(hull)
    for i in range(n):
        ax, ay = hull[i]; bx, by = hull[(i + 1) % n]
        ex, ey = bx - ax, by - ay; L = math.hypot(ex, ey)
        nx, ny = ey / L, -ex / L
        if (C[0] - ax) * nx + (C[1] - ay) * ny > 0: nx, ny = -nx, -ny     # outward normal
        hd = np.maximum(hd, (X - ax) * nx + (Y - ay) * ny)
    def circ(cx, cy, r): return np.hypot(X - cx, Y - cy) - r
    def rect(cx, cy, hw, hh):
        qx, qy = np.abs(X - cx) - hw, np.abs(Y - cy) - hh
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
    def rrot(cx, cy, hw, hh, ang):
        a = math.radians(ang); c, s = math.cos(a), math.sin(a)
        dx, dy = X - cx, Y - cy
        u, v = dx * c - dy * s, dx * s + dy * c
        qx, qy = np.abs(u) - hw, np.abs(v) - hh
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
    def hexa(cx, cy, af):
        ux, uy = X - cx, Y - cy; dd = np.abs(ux)
        for a in (60, 120):
            t = math.radians(a); dd = np.maximum(dd, np.abs(ux * math.cos(t) + uy * math.sin(t)))
        return dd - af / 2
    through = np.minimum(rect(px, py - 10, PICO_CUT[0], PICO_CUT[1] + 10), rect(lx, ly, *LINK_CUT))
    if port:
        through = np.minimum(through, rrot(port[0], port[1], PORT_CUT[0], PORT_CUT[1], port[2]))
    boss = circ(*C, BOSS_R); nut = hexa(*C, NUT_AF); screw = circ(*C, SCREW_R)
    pins = np.minimum(circ(C[0] - PIN_OFF, C[1], PIN_R), circ(C[0] + PIN_OFF, C[1], PIN_R))
    posts = np.min([circ(x, y, POST_R) for x, y in holes], axis=0)
    pilots = np.min([circ(x, y, PILOT_R) for x, y in holes], axis=0)
    if port and STICK_EAR:
        ear = circ(*EAR_AT, EAR_R); ear_nut = hexa(*EAR_AT, QNUT_AF); ear_hole = circ(*EAR_AT, QSCREW_R)
    sdf = np.empty((len(xs), len(ys), len(zs)), np.float32)
    for k, z in enumerate(zs):
        def slab(d2, z0, z1): return np.maximum(d2, abs(z - (z0 + z1) / 2) - (z1 - z0) / 2)
        solid = slab(np.maximum(hd, -through), 0, PLATE_T)
        solid = np.minimum(solid, slab(boss, -BOSS_H, PLATE_T))
        solid = np.minimum(solid, slab(posts, 0, PCB_Z))
        if port and STICK_EAR:
            solid = np.minimum(solid, slab(ear, *EAR_Z))
        cut = slab(screw, -BOSS_H - 1, -BOSS_H + SKIN + 0.01)
        cut = np.minimum(cut, slab(nut, -BOSS_H + SKIN, PLATE_T + 1))
        cut = np.minimum(cut, slab(pins, -BOSS_H - 1, -BOSS_H + PIN_DEPTH))
        cut = np.minimum(cut, slab(pilots, PLATE_T - 1.5, PCB_Z + 1))
        if port and STICK_EAR:        # nut drops in from the arm side; the mini arm's stud comes in from the front
            cut = np.minimum(cut, slab(ear_nut, EAR_Z[0] - 1, EAR_Z[0] + QNUT_T))
            cut = np.minimum(cut, slab(ear_hole, EAR_Z[0] - 1, EAR_Z[1] + 1))
        sdf[:, :, k] = np.maximum(solid, -cut)
    out = os.path.join(gen.ROOT, name, f'{name}_arm_plate.stl')
    vol, ncomp = write_stl(sdf, xs, ys, zs, out, f'{name} arm plate')
    ext = hull.max(0) - hull.min(0)
    print(f'{name}: mount at ({C[0]:.1f}, {C[1]:.1f}), centroid ({gx:.1f}, {gy:.1f}); plate {ext[0]:.0f} x {ext[1]:.0f} mm, '
          f'depth {PCB_Z + BOSS_H:.1f} mm, {vol / 1000:.1f} cm3, {os.path.getsize(out) / 1e6:.1f} MB')
    return dict(name=name, mount=C, hull=hull.tolist(), holes=holes, pieces=ncomp)

def module_pose(lean=STICK_LEAN, roll=STICK_ROLL, at=MODULE_AT, cap_above=CAP_ABOVE_KEYS):
    """default pose of the stick module: origin O (stick centre on the module's back face) and unit axes U, V
    (module x, y) and N (module normal, i.e. the stick's axis)"""
    d = np.array([_c, -_s]); n = np.array([_s, _c])                   # along the row / toward the wrist
    lean_dir = -n * math.cos(math.radians(roll)) - d * math.sin(math.radians(roll))
    th = math.radians(lean)
    N = np.array([lean_dir[0] * math.sin(th), lean_dir[1] * math.sin(th), math.cos(th)])
    k = np.cross([0, 0, 1.0], N); k /= np.linalg.norm(k)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
    U = R @ np.array([_c, -_s, 0.0]); V = R @ np.array([_s, _c, 0.0])
    O = np.array([at[0], at[1], KEYTOP + cap_above - STICK_H * N[2]])
    return O, U, V, N

def cradle_stud(pose=None):
    """where the mini arm's stud enters the cradle (bottom of the nut boss) and its axis"""
    O, U, V, N = pose or module_pose()
    return O - (CRADLE_POST + CRADLE_T + 11.0) * N, -N

def build_cradle():
    """printed cradle, in the module's own coordinates (print it boss-down): three M2 posts the module screws onto,
    a 3 mm plate, and a boss with a captive 1/4"-20 nut for the mini magic arm"""
    x0, x1, y0, y1 = MODULE_RECT
    xs = np.arange(x0 - 2, x1 + 2, RES); ys = np.arange(y0 - 2, y1 + 2, RES)
    w_top = 0.0; w_plate = -CRADLE_POST; w_bot = w_plate - CRADLE_T; w_boss = w_bot - 11.0
    zs = np.arange(w_boss - 1, w_top + 1, RES)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    plate = lrect(X, Y, (x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5))
    posts = np.min([np.hypot(X - hx, Y - hy) - POST_RM for hx, hy in MODULE_HOLES], axis=0)
    pilots = np.min([np.hypot(X - hx, Y - hy) - PILOT_R for hx, hy in MODULE_HOLES], axis=0)
    boss = np.hypot(X, Y) - CRADLE_BOSS_R
    ux, uy = X, Y; dd = np.abs(ux)
    for a in (60, 120):
        t = math.radians(a); dd = np.maximum(dd, np.abs(ux * math.cos(t) + uy * math.sin(t)))
    nut = dd - QNUT_AF / 2; hole = np.hypot(X, Y) - QSCREW_R
    sdf = np.empty((len(xs), len(ys), len(zs)), np.float32)
    for k, z in enumerate(zs):
        def slab(d2, z0, z1): return np.maximum(d2, abs(z - (z0 + z1) / 2) - (z1 - z0) / 2)
        solid = np.minimum(slab(plate, w_bot, w_plate), slab(posts, w_plate - 0.5, w_top))
        solid = np.minimum(solid, slab(boss, w_boss, w_plate))
        cut = slab(pilots, w_plate - 2, w_top + 1)
        cut = np.minimum(cut, slab(nut, w_boss + CRADLE_SKIN, w_plate + 1))     # nut drops in from the module side
        cut = np.minimum(cut, slab(hole, w_boss - 1, w_boss + CRADLE_SKIN + 0.01))
        sdf[:, :, k] = np.maximum(solid, -cut)
    out = os.path.join(gen.ROOT, 'stick_module', 'stick_cradle.stl')
    vol, _ = write_stl(sdf, xs, ys, zs, out, 'stick module cradle')
    print(f'cradle: {vol / 1000:.1f} cm3 -> {out}')

if __name__ == '__main__':
    res = [build(n) for n, _, _ in gen.PROJECTS]
    if STICK_EAR: build_cradle()
    pickle.dump(res, open(os.path.join(gen.HERE, 'plates.pkl'), 'wb'))
