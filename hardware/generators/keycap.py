"""15.0 mm flat keycap for Kailh Star Magnetic Mini (Choc v2 MX-cross stem), as a printable binary STL.
The cap sits on top of the stem (stem top is 3.5 mm above the housing, travel 2.8 mm), so its plate never
reaches the housing; the hollow post with the cross socket drops into the 5.7 mm ring around the cross."""
import math, struct, numpy as np, sys
W = 15.0; T = 1.5; R_POST = 2.7; POST_H = 2.5
CX, CY = 4.15 / 2, 1.40 / 2          # cross socket half-sizes (stem cross 4.00 x 1.30 + print allowance)

def prism(poly, z0, z1):
    """closed triangle shell of a convex polygon (CCW) extruded z0..z1"""
    n = len(poly); tris = []
    bot = [(x, y, z0) for x, y in poly]; top = [(x, y, z1) for x, y in poly]
    for i in range(1, n - 1):
        tris.append((bot[0], bot[i + 1], bot[i])); tris.append((top[0], top[i], top[i + 1]))
    for i in range(n):
        j = (i + 1) % n
        tris.append((bot[i], bot[j], top[j])); tris.append((bot[i], top[j], top[i]))
    return tris

def arc(a0, a1, n=12):
    return [(R_POST * math.cos(a0 + (a1 - a0) * k / n), R_POST * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]

def cap(bump=False, w=None):
    tris = []
    hx = (w or W) / 2; h = W / 2; tris += prism([(-hx, -h), (hx, -h), (hx, h), (-hx, h)], 0, T)   # w = width across (17 for R/M/I/A)       # plate, top face at z = T
    zb = -POST_H
    # post = disc minus cross, as 8 convex pieces
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        a0 = math.asin(CY / R_POST); a1 = math.pi / 2 - a0
        pts = [(CY, CY)] + [(x, y) for x, y in arc(a0, a1)] if False else None
        # corner piece: x >= CY, y >= CY inside the circle (first quadrant, then mirrored)
        a_start = math.acos(CY / R_POST)                 # where x = CY ... angle from +x axis measured to y
        p = [(CY, CY), (math.sqrt(R_POST**2 - CY**2), CY)] + arc(math.asin(CY / R_POST), math.acos(CY / R_POST))[1:-1] + [(CY, math.sqrt(R_POST**2 - CY**2))]
        p = [(sx * x, sy * y) for x, y in p]
        if sx * sy < 0: p = p[::-1]
        tris += prism(p, zb, 0)
    for ang in (0, 90, 180, 270):                        # beyond each arm tip
        xa = math.sqrt(R_POST**2 - CY**2)
        p = [(CX, -CY), (xa, -CY)] + arc(-math.asin(CY / R_POST), math.asin(CY / R_POST), 4)[1:-1] + [(xa, CY), (CX, CY)]
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        tris += prism([(c * x - s * y, s * x + c * y) for x, y in p], zb, 0)
    # tip piece is only the part outside the arm: arm reaches CX; add the strips between arm side and corner piece? none:
    # corner pieces start at |x|,|y| >= CY, tips cover |y| < CY beyond CX, the cross occupies the rest.
    if bump:                                             # homing bump: 0.4 mm high bar near the bottom edge
        tris += prism([(-2.5, -5.2), (2.5, -5.2), (2.5, -4.4), (-2.5, -4.4)], T, T + 0.4)
    return tris

def write_stl(path, tris):
    with open(path, 'wb') as f:
        f.write(b'keycap'.ljust(80, b' ')); f.write(struct.pack('<I', len(tris)))
        for a, b, c in tris:
            a, b, c = map(np.array, (a, b, c)); nrm = np.cross(b - a, c - a); l = np.linalg.norm(nrm) or 1
            f.write(struct.pack('<12fH', *(nrm / l), *a, *b, *c, 0))

def flip(tris):  # print orientation: plate down, post up
    return [tuple((x, -y, -z) for x, y, z in t) for t in tris]

if __name__ == '__main__':
    out = sys.argv[1]
    write_stl(f'{out}/keycap_15.0mm.stl', flip(cap()))
    write_stl(f'{out}/keycap_15.0mm_homing.stl', flip(cap(True)))
    write_stl(f'{out}/keycap_17x15mm.stl', flip(cap(w=17.0)))               # ring/middle/index/alt: 17 wide, 15 tall
    write_stl(f'{out}/keycap_17x15mm_homing.stl', flip(cap(True, w=17.0)))
    print('ok')
