"""back-side part bodies vs each other, vs switch holes/pegs (their posts stick out of the back), vs board edge"""
import math, sys
from layout import xf, sat_overlap, rrect_poly
BODY = {'J2': (0.0, -1.7, 5.6, 7.0)}                # USB-C body + fan-out via field + 1 mm routing room
def body(ref, fp, at):
    xs = [p['at'][0] + s * p['size'][0] / 2 for p in fp['pads'] if p['kind'] != 'np' for s in (-1, 1)]
    ys = [p['at'][1] + s * p['size'][1] / 2 for p in fp['pads'] if p['kind'] != 'np' for s in (-1, 1)]
    if not xs: return None
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    hw, hh = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
    if ref.startswith('U1') and ref != 'U1' and fp['name'].startswith('SOIC'): hw, hh = max(hw, 2.0), max(hh, 5.0)   # SOIC-16 body 3.9 x 9.9 inside pads
    if ref in BODY: cx, cy, hw, hh = BODY[ref]
    x, y = xf(at[0], at[1], at[2], cx, cy)
    return rrect_poly(x, y, hw, hh, at[2])
def check(b, gap=0.0, ignore=()):
    bad = []
    parts = [(r, body(r, fp, at)) for r, fp, at, *_ in b.fps if 'Kailh' not in fp['name'] and not (r.startswith('H') and not r.startswith('HS'))]
    parts = [(r, p) for r, p in parts if p]
    holes = []
    for r, fp, at, *_ in b.fps:
        if 'Kailh' in fp['name']:
            for p in fp['pads']:
                x, y = xf(at[0], at[1], at[2], *p['at']); rr = p['drill'] / 2 + 0.3
                holes.append((r, [(x + rr * math.cos(t * math.pi / 8), y + rr * math.sin(t * math.pi / 8)) for t in range(16)]))
    for x, y in b.holes: holes.append(('hole', rrect_poly(x, y, 2.4, 2.4, 0)))
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            g = gap if (parts[i][0][:2] in ('HS', 'CB', 'CF', 'RK')) != (parts[j][0][:2] in ('HS', 'CB', 'CF', 'RK')) else 0.0
            if sat_overlap(parts[i][1], parts[j][1], g) and (parts[i][0], parts[j][0]) not in ignore: bad.append((parts[i][0], parts[j][0]))
        for h in holes:
            if sat_overlap(parts[i][1], h[1], gap if (parts[i][0][:2] not in ('HS', 'CB', 'CF', 'RK') and h[0] != 'hole') else 0.0): bad.append((parts[i][0], h[0]))
    return bad
if __name__ == '__main__':
    import he_board
    for n in sys.argv[1:] or ['he_main', 'he_remote']:
        b = he_board.HEBoard(n); print(n, check(b))
