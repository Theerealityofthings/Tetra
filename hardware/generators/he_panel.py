"""Tetra v12/v13: both boards in one frame, joined by break-off tabs (one PCB order, one assembly order).

Nothing inside either board changes: footprints, tracks, vias and plane outlines come straight from he_main.pkl / he_remote.pkl.
New here: the frame, the 2 mm routed slot around each board, the tabs with their perforation holes, tooling holes and
fiducials, right-half net names prefixed R_ and right-half part labels suffixed _R (so one file, one BOM, one CPL).
"""
import os, sys, csv, math, pickle
import numpy as np, cv2
import gen, he_route, he_board, he_write, he_fp
from gen import uid, f, PCB_OFFSET
from he_write import fp_text, label_spot, brand_lines, LAYERS4, STACKUP

NAME = 'tetra_panel'
GAP = 2.0            # routed slot between a board and the frame
WEB = 3.0            # frame left standing between the two slots
RAIL = 5.0           # frame beyond the slot on every side
TAB_W = 5.0          # tab width along the board edge (JLC: 5 mm minimum with perforations)
BITE_D, BITE_PITCH, BITE_N = 0.6, 1.0, 5      # 5 holes of 0.6 mm, 0.4 mm apart edge to edge
BITE_OUT = 0.30      # hole centre this far outside the board edge: the hole touches the outline, never cuts into the board
PLANE_INSET = 0.32   # plane outline pulled in (KiCad pulls 0.30 back from a cut edge; at a tab there is no cut edge)
RNET, RREF = 'R_', '_R'
# tab centres (nearest outline point is used); chosen from /tmp/panel/feas.py:
# >= 1 mm from any copper, >= 3 mm from any soldered part, >= 1.5 mm from any hole, on straight or nearly straight edge
TABS = {'he_main':   [(54.1, -14.85), (91.3, -8.35), (98.9, 54.2), (12.5, 36.8), (9.2, 13.1), (34.3, -10.35)],
        'he_remote': [(77.8, -14.85), (97.7, -10.35), (121.0, 25.5), (108.5, 46.9), (49.8, 57.3), (42.9, -8.35)]}   # board coordinates (v13)

# ---------------------------------------------------------------- geometry
def arclen(ol):
    P = np.array(ol, float); d = np.hypot(*(np.roll(P, -1, axis=0) - P).T)
    return np.concatenate([[0], np.cumsum(d)])

def point_at(ol, S, s):
    n = len(ol); s %= S[-1]
    i = min(int(np.searchsorted(S, s, side='right') - 1), n - 1)
    a, b = ol[i], ol[(i + 1) % n]; L = S[i + 1] - S[i]; t = (s - S[i]) / L if L > 0 else 0
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

def seg_dist(pts, a, b):
    pts = np.asarray(pts, float); a = np.asarray(a, float); b = np.asarray(b, float)
    v = b - a; L2 = float(v @ v) or 1e-12
    t = np.clip(((pts - a) @ v) / L2, 0, 1)
    return np.hypot(*(pts - (a + t[:, None] * v)).T)

def poly_dist(pts, ol):
    pts = np.atleast_2d(np.asarray(pts, float)); best = np.full(len(pts), 1e9)
    for i in range(len(ol)):
        best = np.minimum(best, seg_dist(pts, ol[i], ol[(i + 1) % len(ol)]))
    return best

def inside(ol, pts):
    pts = np.atleast_2d(np.asarray(pts, float)); c = np.zeros(len(pts), bool)
    for i in range(len(ol)):
        (x1, y1), (x2, y2) = ol[i], ol[(i + 1) % len(ol)]
        if y1 == y2: continue
        c ^= ((y1 > pts[:, 1]) != (y2 > pts[:, 1])) & (pts[:, 0] < x1 + (pts[:, 1] - y1) * (x2 - x1) / (y2 - y1))
    return c

def area(ol):
    P = np.array(ol, float); x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))

def offset_curve(ol, dist, res=0.02, eps=0.012):
    """closed curve at `dist` outside (+) or inside (-) the polygon, by distance transform; same winding as ol"""
    P = np.array(ol, float); m = abs(dist) + 1.0
    x0, y0 = P[:, 0].min() - m, P[:, 1].min() - m
    W = int(math.ceil((P[:, 0].max() + m - x0) / res)) + 1; H = int(math.ceil((P[:, 1].max() + m - y0) / res)) + 1
    img = np.zeros((H, W), np.uint8)
    cv2.fillPoly(img, [np.round((P - [x0, y0]) / res).astype(np.int32)], 255)
    if dist > 0:
        d = cv2.distanceTransform(255 - img, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        reg = ((img > 0) | (d <= dist / res)).astype(np.uint8)
    else:
        d = cv2.distanceTransform(img, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        reg = (d > -dist / res).astype(np.uint8)
    cs, _ = cv2.findContours(reg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    c = cv2.approxPolyDP(c, eps / res, True)[:, 0, :].astype(float)
    out = [(float(x * res + x0), float(y * res + y0)) for x, y in c]
    if (area(out) > 0) != (area(ol) > 0): out = out[::-1]
    return out

def project(ol, p):
    """nearest point on the closed polyline: (segment index, t, point)"""
    best = (1e9, 0, 0.0, None)
    px, py = p
    for i in range(len(ol)):
        (x1, y1), (x2, y2) = ol[i], ol[(i + 1) % len(ol)]
        vx, vy = x2 - x1, y2 - y1; L2 = vx * vx + vy * vy or 1e-12
        t = max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / L2))
        q = (x1 + t * vx, y1 + t * vy); d = math.hypot(px - q[0], py - q[1])
        if d < best[0]: best = (d, i, t, q)
    return best[1], best[2], best[3]

def chord_end(ol, S, s0, r, sign):
    """arc position where the outline, walking from s0 in direction sign, first reaches distance r from the point at s0"""
    c = point_at(ol, S, s0); lo, hi = 0.0, r
    while math.dist(point_at(ol, S, s0 + sign * hi), c) < r: hi += 0.25
    for _ in range(50):
        mid = (lo + hi) / 2
        if math.dist(point_at(ol, S, s0 + sign * mid), c) < r: lo = mid
        else: hi = mid
    return (s0 + sign * hi) % S[-1]

def path_between(ol, S, sa, sb):
    """points of the outline from arc position sa forward to sb (both ends included)"""
    per = S[-1]; sa %= per; sb %= per
    pts = [point_at(ol, S, sa)]
    n = len(ol)
    i = int(np.searchsorted(S[:-1], sa, side='right')) % n      # first vertex after sa
    span = (sb - sa) % per
    k = 0
    while k < n:
        d = (S[i] - sa) % per
        if d >= span - 1e-9 or d < 1e-9 and k > 0: break
        if d > 1e-9: pts.append(ol[i])
        i = (i + 1) % n; k += 1
    pts.append(point_at(ol, S, sb))
    return pts

# ---------------------------------------------------------------- panel model
class Half:
    def __init__(self, name, off, npre, rsuf):
        self.name, self.off, self.npre, self.rsuf = name, off, npre, rsuf
        self.b = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['board']
        ol = self.b.outline
        self.ol = ol; self.S = arclen(ol)
        self.cav = offset_curve(ol, GAP); self.Sc = arclen(self.cav)
        self.plane = offset_curve(ol, -PLANE_INSET, res=0.01, eps=0.006)
        self.tabs = []
        sgn = 1.0 if area(ol) > 0 else -1.0
        arcs = []
        for p in TABS[name]:
            i, t, q = project(ol, p); arcs.append(self.S[i] + t * (self.S[i + 1] - self.S[i]))
        for s0 in sorted(arcs):
            sa, sb = chord_end(ol, self.S, s0, TAB_W / 2, -1), chord_end(ol, self.S, s0, TAB_W / 2, +1)
            pa, pb = point_at(ol, self.S, sa), point_at(ol, self.S, sb)
            L = math.dist(pa, pb); tx, ty = (pb[0] - pa[0]) / L, (pb[1] - pa[1]) / L
            nx, ny = ty * sgn, -tx * sgn                           # outward normal of the chord
            if inside(ol, [(0.5 * (pa[0] + pb[0]) + nx * 0.5, 0.5 * (pa[1] + pb[1]) + ny * 0.5)])[0]: nx, ny = -nx, -ny
            # where each tab wall meets the frame side of the slot
            ia, ta, qa = project(self.cav, (pa[0] + nx * GAP, pa[1] + ny * GAP))
            ib, tb, qb = project(self.cav, (pb[0] + nx * GAP, pb[1] + ny * GAP))
            ca = self.Sc[ia] + ta * (self.Sc[ia + 1] - self.Sc[ia]); cb = self.Sc[ib] + tb * (self.Sc[ib + 1] - self.Sc[ib])
            holes = []
            mx, my = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
            for k in range(BITE_N):
                u = (k - (BITE_N - 1) / 2) * BITE_PITCH
                o = BITE_OUT
                for _ in range(30):                                  # slide out until the hole just touches the outline from outside
                    h = (mx + tx * u + nx * o, my + ty * u + ny * o)
                    d = float(poly_dist([h], ol)[0]) * (-1 if inside(ol, [h])[0] else 1)
                    if abs(d - BITE_OUT) < 1e-4: break
                    o += BITE_OUT - d
                holes.append(h)
            self.tabs.append(dict(s0=s0, sa=sa, sb=sb, pa=pa, pb=pb, qa=qa, qb=qb, ca=ca, cb=cb, n=(nx, ny), holes=holes))
        # slot loops: board edge from the end of one tab to the start of the next, across, back along the frame side, across
        self.loops = []
        T = self.tabs
        for i in range(len(T)):
            t0, t1 = T[i], T[(i + 1) % len(T)]
            edge = path_between(ol, self.S, t0['sb'], t1['sa'])
            wall = path_between(self.cav, self.Sc, t0['cb'], t1['ca'])
            self.loops.append(edge + wall[::-1])

    def sh(self, p): return (p[0] + self.off[0], p[1] + self.off[1])

def build():
    he_route.set_rules()
    L = Half('he_main', (0.0, 0.0), '', '')
    R0 = pickle.load(open(os.path.join(gen.HERE, 'he_remote.pkl'), 'rb'))['board']
    # right half to the right of the left half, slots WEB apart
    from scipy.spatial import cKDTree
    def dens(ol):
        S = arclen(ol); return np.array([point_at(ol, S, s) for s in np.arange(0, S[-1], 0.1)])
    tl = cKDTree(dens(L.ol)); pr = dens(R0.outline)
    lo, hi = 60.0, 160.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if tl.query(pr + [mid, 0.0])[0].min() >= 2 * GAP + WEB: hi = mid
        else: lo = mid
    dx = math.ceil(hi * 20) / 20                                   # 0.05 mm grid
    R = Half('he_remote', (dx, 0.0), RNET, RREF)
    xs = [p[0] for p in L.ol] + [p[0] + dx for p in R.ol]; ys = [p[1] for p in L.ol] + [p[1] for p in R.ol]
    m = GAP + RAIL
    frame = (math.floor((min(xs) - m) * 10) / 10, math.floor((min(ys) - m) * 10) / 10,
             math.ceil((max(xs) + m) * 10) / 10, math.ceil((max(ys) + m) * 10) / 10)
    x0, y0, x1, y1 = frame
    tooling = [(x0 + 5.0, y0 + 2.5), (x1 - 5.0, y0 + 2.5), (x0 + 5.0, y1 - 2.5), (x1 - 5.0, y1 - 2.5)]
    fid = [(x0 + 10.0, y0 + 3.85), (x1 - 10.0, y0 + 3.85), (x0 + 10.0, y1 - 3.85)]
    return dict(halves=[L, R], frame=frame, tooling=tooling, fid=fid, dx=dx)

# ---------------------------------------------------------------- footprints for the frame
def fp_bite():
    return he_fp.fp('MouseBite_D0.6mm', [dict(num='', kind='np', shape='circle', at=(0.0, 0.0), rot=0.0, size=(BITE_D, BITE_D), drill=BITE_D)],
                    side='F', attr='board_only exclude_from_pos_files exclude_from_bom')
def fp_tool():
    return he_fp.fp('ToolingHole_D2.0mm', [dict(num='', kind='np', shape='circle', at=(0.0, 0.0), rot=0.0, size=(2.0, 2.0), drill=2.0)],
                    side='F', attr='board_only exclude_from_pos_files exclude_from_bom')
def fid_text(ref, at, name, lib=False):
    x, y = at
    head = '(footprint "Fiducial_1mm_Mask2mm"' if lib else '  (footprint "keeb:Fiducial_1mm_Mask2mm"'
    ind = '' if lib else '  '
    L = [head, f'{ind}  (layer "F.Cu")', f'{ind}  (uuid "{uid(name, ref, "fp")}")', f'{ind}  (at {f(x)} {f(y)})',
         f'{ind}  (property "Reference" "{ref}" (at 0 -2 0) (layer "F.Fab") (uuid "{uid(name, ref, "Reference")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         f'{ind}  (property "Value" "Fiducial" (at 0 2 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, ref, "Value")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         f'{ind}  (attr board_only exclude_from_pos_files exclude_from_bom)']
    for k, s in enumerate('FB'):
        L.append(f'{ind}  (pad "" smd circle (at 0 0) (size 1 1) (layers "{s}.Cu" "{s}.Mask") (solder_mask_margin 0.5) (clearance 0.5) (uuid "{uid(name, ref, "p", k)}"))')
    L.append(f'{ind})')
    return '\n'.join(L)

# ---------------------------------------------------------------- writers
def write_panel(P, path):
    ox0, oy0 = PCB_OFFSET
    L = ['(kicad_pcb', '  (version 20240108)', '  (generator "pcbnew")', '  (generator_version "8.0")',
         '  (general (thickness 1.2) (legacy_teardrops no))', '  (paper "A3")', LAYERS4, STACKUP]
    # nets: left as in he_main, right prefixed
    names = ['']
    maps = []
    for h in P['halves']:
        mp = {'': 0}
        for n in h.b.nets:
            if n == '': continue
            names.append(h.npre + n); mp[n] = len(names) - 1
        maps.append(mp)
    for i, n in enumerate(names): L.append(f'  (net {i} "{n}")')
    netid = {n: i for i, n in enumerate(names)}
    for h, mp in zip(P['halves'], maps):
        b, name = h.b, h.name
        ox, oy = ox0 + h.off[0], oy0 + h.off[1]
        for ref, fp, (x, y, a), nets, val, lc in b.fps:
            nn = {k: (h.npre + v if v else v) for k, v in nets.items()}
            L.append(fp_text(fp, ref + h.rsuf, val, (x + ox, y + oy, a), nn, netid, name))
        # the v11 outline, for reference only (the cut is the slot loops below)
        ol = b.outline
        for i in range(len(ol)):
            p, q = ol[i], ol[(i + 1) % len(ol)]
            L.append(f'  (gr_line (start {f(p[0] + ox)} {f(p[1] + oy)}) (end {f(q[0] + ox)} {f(q[1] + oy)}) (stroke (width 0.05) (type default)) (layer "Cmts.User") (uuid "{uid(NAME, name, "ref_outline", i)}"))')
        # back-side labels exactly as on the single boards
        side = 'L' if b.main else 'R'
        lines = brand_lines(side, 1.0, 2.0)
        hw = max(l[2] for l in lines) + 0.4; hh = 0.5 * max(l[1] for l in lines) + 0.5
        try:
            tx, ty = label_spot(b, '', hw=hw, hh=hh); rot = 0
        except RuntimeError:
            tx, ty = label_spot(b, '', hw=hh, hh=hw); rot = 90
        for k, (txt, sz, _, th, dy) in enumerate(lines):
            px, py = (tx, ty + dy) if rot == 0 else (tx + dy, ty)
            L.append(f'  (gr_text "{txt}" (at {f(px + ox)} {f(py + oy)} {rot}) (layer "B.SilkS") (uuid "{uid(name, "title", k)}") (effects (font (size {sz} {sz}) (thickness {th})) (justify mirror)))')
        if b.main:
            tp = {r: at for r, fp_, at, *_ in b.fps if r in ('TP1', 'TP4', 'TP5')}
            x4, y4, _ = tp['TP4']; x5, y5, _ = tp['TP5']; x1_, y1_, _ = tp['TP1']
            bx0, bx1, by0, by1 = x4 - 1.05, x4 + 1.05, y4 - 1.0, y5 + 1.0
            marks = [(bx0, by0, bx1, by0), (bx1, by0, bx1, by1), (bx1, by1, bx0, by1), (bx0, by1, bx0, by0), (bx0, by0, bx0, y1_ - 2.0)]
            for k, (u1, v1, u2, v2) in enumerate(marks):
                L.append(f'  (gr_line (start {f(u1 + ox)} {f(v1 + oy)}) (end {f(u2 + ox)} {f(v2 + oy)}) (stroke (width 0.15) (type default)) (layer "B.SilkS") (uuid "{uid(name, "bootmark", k)}"))')
            L.append(f'  (gr_text "BOOT" (at {f(x1_ - 0.55 + ox)} {f(y1_ - 2.7 + oy)} 0) (layer "B.SilkS") (uuid "{uid(name, "boottxt", 0)}") (effects (font (size 0.8 0.8) (thickness 0.15)) (justify mirror)))')
        gid = [mp[n] for n in b.nets]
        for i, (x1, y1, x2, y2, l, n) in enumerate(b.segs):
            L.append(f'  (segment (start {f(x1 + ox)} {f(y1 + oy)}) (end {f(x2 + ox)} {f(y2 + oy)}) (width {gen.TRACE_W}) (layer "{"F.Cu" if l == 0 else "B.Cu"}") (net {gid[n]}) (uuid "{uid(name, "seg", i)}"))')
        for i, (x, y, n) in enumerate(b.vias):
            L.append(f'  (via (at {f(x + ox)} {f(y + oy)}) (size {gen.VIA_D}) (drill {gen.VIA_DRILL}) (layers "F.Cu" "B.Cu") (net {gid[n]}) (uuid "{uid(name, "via", i)}"))')
        pts = ' '.join(f'(xy {f(p[0] + ox)} {f(p[1] + oy)})' for p in h.plane)
        for k, (net, layer) in enumerate(he_board.PLANES.items()):
            L.append(f'  (zone (net {mp[net]}) (net_name "{h.npre + net}") (layer "{layer}") (uuid "{uid(name, "zone", k)}") (hatch edge 0.5)'
                     f' (connect_pads (clearance 0.25)) (min_thickness 0.25) (filled_areas_thickness no)'
                     f' (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4)) (polygon (pts {pts})))')
        # the routed slot around this board, interrupted by the tabs
        for j, loop in enumerate(h.loops):
            for i in range(len(loop)):
                p, q = loop[i], loop[(i + 1) % len(loop)]
                if math.dist(p, q) < 1e-6: continue
                L.append(f'  (gr_line (start {f(p[0] + ox)} {f(p[1] + oy)}) (end {f(q[0] + ox)} {f(q[1] + oy)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(NAME, name, "slot", j, i)}"))')
        k = 0
        for t in h.tabs:
            for hx, hy in t['holes']:
                k += 1
                L.append(fp_text(fp_bite(), f'MB{k}{h.rsuf or "_L"}', 'MouseBite', (hx + ox, hy + oy, 0), {}, netid, NAME))
    # frame
    x0, y0, x1, y1 = P['frame']
    rect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = rect[i], rect[(i + 1) % 4]
        L.append(f'  (gr_line (start {f(p[0] + ox0)} {f(p[1] + oy0)}) (end {f(q[0] + ox0)} {f(q[1] + oy0)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(NAME, "frame", i)}"))')
    for i, (x, y) in enumerate(P['tooling']):
        L.append(fp_text(fp_tool(), f'TH{i + 1}', 'ToolingHole', (x + ox0, y + oy0, 0), {}, netid, NAME))
    for i, (x, y) in enumerate(P['fid']):
        L.append(fid_text(f'FID{i + 1}', (x + ox0, y + oy0), NAME))
    # frame text: where JLC may print its order number, and what the frame is
    L.append(f'  (gr_text "JLCJLCJLCJLC" (at {f(x0 + 30.0 + ox0)} {f(y1 - 2.5 + oy0)} 0) (layer "F.SilkS") (uuid "{uid(NAME, "jlc")}") (effects (font (size 1 1) (thickness 0.15))))')
    L.append(f'  (gr_text "TETRA v16 panel - frame, break off" (at {f(x0 + 70.0 + ox0)} {f(y1 - 2.5 + oy0)} 0) (layer "F.SilkS") (uuid "{uid(NAME, "note")}") (effects (font (size 1 1) (thickness 0.15))))')
    L.append(')')
    open(path, 'w').write('\n'.join(L) + '\n')

def write_jlc(P, d):
    ox0, oy0 = PCB_OFFSET
    groups, rows = {}, []
    for h in P['halves']:
        ox, oy = ox0 + h.off[0], oy0 + h.off[1]
        for ref, fp, (x, y, a), nets, val, lc in h.b.fps:
            if not lc: continue
            groups.setdefault((val, fp['name'], lc), []).append(ref + h.rsuf)
            rows.append([ref + h.rsuf, f'{x + ox:.3f}mm', f'{-(y + oy):.3f}mm', 'Bottom' if fp['side'] == 'B' else 'Top', f'{a % 360:.0f}'])
    with open(os.path.join(d, f'{NAME}_bom.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for (val, fpn, lc), refs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][2])):
            w.writerow([val, ','.join(refs), fpn, lc])
    with open(os.path.join(d, f'{NAME}_cpl.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']); w.writerows(rows)
    return len(groups), len(rows)

def write_lib():
    d = os.path.join(gen.ROOT, 'lib', 'keeb.pretty')
    for fp in (fp_bite(), fp_tool()):
        s = fp_text(fp, 'REF**', fp['name'], (0, 0, 0), {}, {}, 'lib').replace('  (footprint "keeb:', '(footprint "', 1)
        s = '\n'.join(l[2:] if l.startswith('  ') else l for l in s.split('\n'))
        open(os.path.join(d, fp['name'] + '.kicad_mod'), 'w').write(s + '\n')
    open(os.path.join(d, 'Fiducial_1mm_Mask2mm.kicad_mod'), 'w').write(fid_text('REF**', (0, 0), 'lib', lib=True) + '\n')

def main():
    P = build()
    d = os.path.join(gen.ROOT, NAME); os.makedirs(d, exist_ok=True)
    write_panel(P, os.path.join(d, f'{NAME}.kicad_pcb'))
    gen.write_pro(NAME, os.path.join(d, f'{NAME}.kicad_pro'))
    gen.write_tables(d)
    nb, nr = write_jlc(P, d)
    write_lib()
    pickle.dump(dict(frame=P['frame'], dx=P['dx'], tooling=P['tooling'], fid=P['fid'],
                     halves=[dict(name=h.name, off=h.off, tabs=h.tabs, loops=h.loops, cav=h.cav, plane=h.plane) for h in P['halves']]),
                open('/tmp/panel/panel.pkl', 'wb'))
    x0, y0, x1, y1 = P['frame']
    print(f'panel {x1 - x0:.1f} x {y1 - y0:.1f} mm, right half shifted {P["dx"]:.2f} mm, BOM lines {nb}, placed parts {nr}')
    return P

if __name__ == '__main__':
    main()
