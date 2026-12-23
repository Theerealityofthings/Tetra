"""structural check of every M2 screw: PCB / switch-plate ligaments, screw-head bearing, printed standoff integrity"""
import he_board, math, numpy as np
from matplotlib.path import Path
from layout import rrect_poly
from plate_kb import POST_R, PILOT_R
HOLE_R, HEAD_R = 1.1, 1.9          # 2.2 mm drill, M2 pan head 3.8 mm
TAU = 40.0                          # MPa, conservative in-plane shear strength of FR4 (datasheets ~ 70-100)
def seg_d(px, py, poly):
    best = 9e9
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1; t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(px - x1 - t * dx, py - y1 - t * dy))
    return best
def disc_cover(cx, cy, r, keep, n=40):
    pts = [(cx + rr * math.cos(t), cy + rr * math.sin(t)) for rr in np.linspace(0.05, r, 8) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    return sum(keep(p) for p in pts) / len(pts)
def report(name):
    b = he_board.HEBoard(name)
    ol = b.outline; P = Path(ol)
    cut_polys = [rrect_poly(x, y, 7.0, 7.0, a) for _, x, y, a in b.keys]          # switch-plate cutouts
    cuts = [Path(p) for p in cut_polys]
    npth = [(f[2][0], f[2][1]) for f in b.fps if f[0].startswith('SW')]          # switch centre holes (5 mm)
    rows = []
    for i, (x, y) in enumerate(b.holes):
        e_pcb = seg_d(x, y, ol) - HOLE_R
        e_sw = min(math.hypot(x - sx, y - sy) - 2.5 - HOLE_R for sx, sy in npth)
        e_cut = min(seg_d(x, y, p) - HOLE_R for p in cut_polys)
        e_plate = min(e_pcb, e_cut)
        head = disc_cover(x, y, HEAD_R, lambda p: P.contains_point(p) and not any(c.contains_point(p) for c in cuts))
        post = disc_cover(x, y, POST_R, lambda p: P.contains_point(p, radius=-2.0) or P.contains_point(p, radius=2.0) and seg_d(*p, ol) >= 2.0)
        f_pcb = 2 * max(min(e_pcb, e_sw), 0) * 1.2 * TAU
        f_plate = 2 * max(e_plate, 0) * 1.2 * TAU
        rows.append(dict(hole=f'H{i + 1}', at=(round(x, 1), round(y, 1)), pcb_lig=round(min(e_pcb, e_sw), 2), plate_lig=round(e_plate, 2),
                         head_support=round(head * 100), standoff=round(post * 100), F_pcb=round(f_pcb), F_plate=round(f_plate)))
    return rows
if __name__ == '__main__':
    for n in ['he_main', 'he_remote']:
        print(n)
        for r in report(n): print('  ', r)
