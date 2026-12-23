#!/usr/bin/env python3
"""Aluminium mount puck for the Tetra case: one part for both halves, bolted flat onto the outside of the bottom plate.

A plain 6061 disc, 35 mm across and 8 mm tall. Underneath: a blind 3/8"-16 UNC thread (ARRI pin-lock standard; a 3/8 to 1/4 reducer bushing takes 1/4"-20 screws) for the arm's screw (it stops 1 mm
short of the top, and the case is solid under the puck) and 4 ARRI-style locating holes, 3.1 mm, 9 mm from the centre: two
opposite pairs, 30 deg apart, numbered 1 and 2 inside the ring. Three M2.5 low-head socket screws (DIN 7984), 120 deg apart,
bolt it to the case, which has two sets of three threads 45 deg apart. The puck goes on 6 ways (3 turns on each set); each
brings a different one of the six names round its rim (A1 A2 A3 B1 B2 B3) to the single line engraved on the case. A setting
is that name plus the pin pair, e.g. A1-2: 12 pin lines every 15 deg, 24 angles with the arm either way round, no repeats.
Unbolt the puck to use the keyboard flat on a desk.
Writes case_v1/puck.stl."""
import os, math, numpy as np
import gen, he_case as H, he_plate, plate_kb, pickle
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from plate_kb import write_stl

RES = 0.08
R_PUCK, H_PUCK = 17.5, 8.0                     # disc radius and height
TAP_R, TAP_DEPTH = 7.94 / 2, 7.0               # 3/8"-16 UNC (ARRI pin-lock standard), tap drill 7.94 x 7 mm, 6.5 mm full thread, 1 mm roof
CSK_R = 5.0                                    # 10 mm x 90 deg countersink at the thread mouth (as SmallRig's ARRI holes)
BOLT_CLR_R, CBORE_R, CBORE_D = 1.4, 2.45, 3.0  # M2.5 DIN 7984: 2.8 mm hole, 4.9 x 3.0 mm counterbore (head 4.5 x 1.6), 5 mm under the head
CH = 0.4                                       # edge chamfers
FONT = FontProperties(fname='/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf')
# labels: a setting reads like "A1-2" = the rim name at the case's line, then the pin pair the arm is on
PAIR_R, PAIR_CAP = 6.25, 0.9                   # pin-pair numbers 1 and 2, between the countersink and the pin holes
NAME_R, NAME_CAP = 16.2, 0.95                  # the six setting names round the puck's rim
LINE_ANG, LINE_R0, LINE_R1, LINE_W = 337.5, 17.75, 19.4, 0.45   # the one line on each case half, just outside the puck
PUCK_BOLT_ANG = (15.0, 135.0, 255.0)            # the puck's 3 bolt holes
PIN_ANG = (0.0, 180.0, 30.0, 210.0)             # pair 1, pair 2
PIN_R, PIN_HOLE_R, PIN_DEPTH = 9.0, 1.55, 3.0   # ARRI-style locating holes: 3.1 mm, 9 mm out, 3 mm deep
NAMES = ('A1', 'A2', 'A3', 'B1', 'B2', 'B3')    # in H.BOLT_ANG order: the case hole the puck's first bolt sits in

def polys_text(t, cap):
    v = TextPath((0, 0), 'H', size=1, prop=FONT).vertices; sc = cap / (v[:, 1].max() - v[:, 1].min())
    P = TextPath((0, 0), t, size=sc, prop=FONT).to_polygons(closed_only=True)
    lo = min(p[:, 0].min() for p in P); hi = max(p[:, 0].max() for p in P)
    return [p - [(lo + hi) / 2, cap / 2] for p in P]

def label(t, cx, cy, deg, hand, cap):
    """text centred at (cx, cy), top pointing away from the centre, readable from underneath (board coordinates, y down)"""
    rot = -hand * math.radians(deg); c, s_ = math.cos(rot), math.sin(rot)
    return [np.c_[cx + (-p[:, 0]) * c - (-p[:, 1]) * s_, cy + (-p[:, 0]) * s_ + (-p[:, 1]) * c] for p in polys_text(t, cap)]

def disc(cx, cy, r, n=40):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.c_[cx + r * np.cos(t), cy + r * np.sin(t)]

def upright(deg): return deg + (180.0 if 95.0 < deg % 360 < 265.0 else 0.0)

def _view_ang(C, h, a, r):
    """CW angle (deg) seen from underneath of a case point at case angle a"""
    x, y = he_plate.ang_xy(C, h, a, r); return math.degrees(math.atan2(-(x - C[0]), -(y - C[1])))

def puck_turn(C, h, hole_ang):
    """how far the puck (its own frame, seen from underneath) is turned when its first bolt sits in this case hole"""
    return _view_ang(C, h, hole_ang, H.BOLT_PCD) - PUCK_BOLT_ANG[0]

def name_angles(C=None, h=1):
    """puck-frame angle of each setting name: the one at the case line when the puck is bolted that way (left half)"""
    if C is None: C = (0.0, 0.0)
    lam = _view_ang(C, h, LINE_ANG, 10.0)
    return {n: (lam - puck_turn(C, h, a)) % 360 for n, a in zip(NAMES, H.BOLT_ANG)}

def puck_marks():
    """puck frame (centre 0,0, seen from underneath): pair numbers inside the pin ring, setting names round the rim"""
    out = [label(t, *he_plate.ang_xy((0.0, 0.0), 1, a, PAIR_R), upright(a), 1, PAIR_CAP)
           for t, a in zip('1122', PIN_ANG)]
    out += [label(n, *he_plate.ang_xy((0.0, 0.0), 1, a, NAME_R), upright(a), 1, NAME_CAP) for n, a in name_angles().items()]
    return out

def case_marks(C, hand):
    """the single line on the case, just outside the puck (board coordinates)"""
    (x0, y0), (x1, y1) = he_plate.ang_xy(C, hand, LINE_ANG, LINE_R0), he_plate.ang_xy(C, hand, LINE_ANG, LINE_R1)
    L = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / L * LINE_W / 2, (x1 - x0) / L * LINE_W / 2
    return [[np.array([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])]]

def write_marks(path, shapes, layer):
    paths = ''.join('<path d="' + ' '.join(' '.join(('M' if i == 0 else 'L') + f'{x:.4f},{y:.4f}' for i, (x, y) in enumerate(p)) + ' Z'
                                            for p in grp) + '"/>' for grp in shapes)
    open(path + '.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="140mm" height="90mm" viewBox="5 -20 140 90">'
                                    f'<g fill="black" fill-rule="evenodd">{paths}</g></svg>')
    L = ['0', 'SECTION', '2', 'HEADER', '9', '$INSUNITS', '70', '4', '0', 'ENDSEC', '0', 'SECTION', '2', 'ENTITIES']
    for grp in shapes:
        for p in grp:
            L += ['0', 'POLYLINE', '8', layer, '66', '1', '70', '1']
            for x, y in p: L += ['0', 'VERTEX', '8', layer, '10', f'{x:.4f}', '20', f'{-y:.4f}']
            L += ['0', 'SEQEND']
    L += ['0', 'ENDSEC', '0', 'EOF']
    open(path + '.dxf', 'w').write('\n'.join(L) + '\n')

def build_puck():
    """puck frame: z = 0 at its underside (towards the arm), z = H_PUCK against the case"""
    pad = 1.0
    xs = np.arange(-R_PUCK - pad, R_PUCK + pad, RES); ys = xs.copy(); zs = np.arange(-0.4, H_PUCK + 0.4, RES)
    X, Y = np.meshgrid(xs, ys, indexing='ij'); R = np.hypot(X, Y)
    bolts = [he_plate.ang_xy((0.0, 0.0), 1, a, H.BOLT_PCD) for a in PUCK_BOLT_ANG]
    sdf = np.empty((len(xs), len(ys), len(zs)), np.float32)
    for k, z in enumerate(zs):
        s = np.maximum(R - R_PUCK, np.maximum(-z, z - H_PUCK))
        s = np.maximum(s, (CH + R - R_PUCK - z) / math.sqrt(2))                    # bottom edge chamfer
        s = np.maximum(s, (CH + R - R_PUCK - (H_PUCK - z)) / math.sqrt(2))          # top edge chamfer
        hole = np.where(z < TAP_DEPTH, R - TAP_R, 1e3)                              # blind thread
        hole = np.minimum(hole, (R - CSK_R) + z)                                     # 90 deg countersink
        if z < PIN_DEPTH:
            for a_ in PIN_ANG:
                px, py = he_plate.ang_xy((0.0, 0.0), 1, a_, PIN_R)
                hole = np.minimum(hole, np.hypot(X - px, Y - py) - PIN_HOLE_R)
        for bx, by in bolts:
            d = np.hypot(X - bx, Y - by)
            hole = np.minimum(hole, np.where(z < CBORE_D, d - CBORE_R, d - BOLT_CLR_R))
        sdf[:, :, k] = np.maximum(s, -hole)
    return sdf, xs, ys, zs

def main():
    d = os.path.join(gen.ROOT, 'case_v1')
    plate_kb.RES = RES
    sdf, xs, ys, zs = build_puck()
    vol, _ = write_stl(sdf, xs, ys, zs, os.path.join(d, 'puck.stl'), 'puck')
    print(f'puck: {2 * R_PUCK:.0f} mm across, {H_PUCK:.1f} mm tall, {vol / 1000:.2f} cm3 = {vol / 1000 * 2.70:.1f} g; '
          f'3/8"-16 thread {TAP_DEPTH:.0f} mm deep with a {H_PUCK - TAP_DEPTH:.0f} mm roof; '
          f'stands {H_PUCK - H.Z_BP0:.1f} mm below the case feet')
    # puck labels: clear of every hole and of the edge chamfer
    from matplotlib.path import Path as MPath
    M = puck_marks(); pts = np.vstack([p for g in M for p in g])
    holes = [(he_plate.ang_xy((0, 0), 1, a, PIN_R), PIN_HOLE_R) for a in PIN_ANG] + \
            [(he_plate.ang_xy((0, 0), 1, a, H.BOLT_PCD), CBORE_R) for a in PUCK_BOLT_ANG] + [((0.0, 0.0), CSK_R)]
    gap = min(np.hypot(pts[:, 0] - c[0], pts[:, 1] - c[1]).min() - r for c, r in holes)
    rim = R_PUCK - CH - np.hypot(pts[:, 0], pts[:, 1]).max()
    print(f'puck labels: {gap:.2f} mm clear of the nearest hole, {rim:.2f} mm inside the edge chamfer')
    write_marks(os.path.join(d, 'puck_marks'), M, 'PUCK_MARKS')
    R = {r['name']: r for r in pickle.load(open('/tmp/he_case.pkl', 'rb'))}
    saved = {p['name']: p for p in pickle.load(open(os.path.join(gen.HERE, 'he_plates.pkl'), 'rb'))}
    for n, r in R.items():
        CM = case_marks(r['mount'], saved[n]['hand']); pts = np.vstack([p for g in CM for p in g])
        rr = np.hypot(pts[:, 0] - r['mount'][0], pts[:, 1] - r['mount'][1])
        cb = min(np.hypot(pts[:, 0] - hx, pts[:, 1] - hy).min() - H.CBORE_R for hx, hy in r['holes'])
        fd = min([np.hypot(pts[:, 0] - fx, pts[:, 1] - fy).min() - H.FOOT_R for fx, fy in r['feet']] or [99.0])
        print(f'{n}: case line from r {rr.min():.2f} (puck edge {R_PUCK}) to {rr.max():.2f}; {cb:.2f} mm clear of the case screws, {fd:.2f} mm of the feet')
        write_marks(os.path.join(d, f'{n}_puck_marks'), CM, 'PUCK_MARKS')
    bolt_len = (H_PUCK - CBORE_D) + (H.RING_TOP - 0.5 - H.Z_BP0) - 0.3
    # every way the puck can go on: which name is at the line, and where each pin pair points (seen from underneath)
    seen = {}
    for n in ('he_main', 'he_remote'):
        r = R[n]; C = r['mount']; h = saved[n]['hand']; lam = _view_ang(C, h, LINE_ANG, 10.0)
        nm_at = {round(v, 3): k for k, v in name_angles().items()}
        for a in H.BOLT_ANG:
            t = puck_turn(C, h, a); name = nm_at[round((lam - t) % 360, 3)]
            for pair, pa in ((1, PIN_ANG[0]), (2, PIN_ANG[2])):
                seen.setdefault(n, {})[f'{name}-{pair}'] = round((pa + t) % 180, 3)
    for n, v in seen.items():
        lines = sorted(v.values())
        print(f'{n}: {len(v)} settings -> {len(set(lines))} different pin lines, every {180 / len(set(lines)):.0f} deg '
              f'({2 * len(set(lines))} angles with the arm either way round)')
    mirror = {k: [k2 for k2, v2 in seen['he_remote'].items() if abs((v2 + v) % 180) < 1e-3 or abs((v2 + v) % 180 - 180) < 1e-3]
              for k, v in seen['he_main'].items()}
    print('mirror (left -> right):', ', '.join(f'{k}->{v[0]}' for k, v in sorted(mirror.items())))
    # web between a pin hole and a bolt counterbore
    import itertools
    web = min(math.hypot(*np.subtract(he_plate.ang_xy((0, 0), 1, p, PIN_R), he_plate.ang_xy((0, 0), 1, a, H.BOLT_PCD)))
              - PIN_HOLE_R - CBORE_R for p in PIN_ANG for a in PUCK_BOLT_ANG)
    print(f'thinnest metal between a pin hole and a bolt counterbore: {web:.2f} mm; counterbore to rim: {R_PUCK - H.BOLT_PCD - CBORE_R:.2f} mm')
    print(f'bolts: 3 x M2.5 DIN 7984; longest that fits = {bolt_len:.1f} mm -> use M2.5 x 8 '
          f'({8 - (H_PUCK - CBORE_D):.1f} mm of thread in the case)')

if __name__ == '__main__':
    main()
