"""v22 (row stagger): move the hand-placed parts (MAIN_ABS / REM_ABS) that clash with the new key layout to the nearest
free spot that keeps their wiring short. Writes he_v22_place.json (read by he_board.py).
Cost of a spot = summed distance from each signal pad to the nearest pad of the same net on another part + 0.3 x move."""
import sys, math, json, os
import numpy as np
from matplotlib.path import Path
import he_board as H, he_bodies
from layout import xf, sat_overlap, rrect_poly
PLANE = {'GND', '+3V3A', '+3V3', ''}
ALLOW = {('U4', 'R3'), ('R3', 'U4')}
RMAX = 20.0
PGAP = 0.25
ATTRACT = {'C10': ('U10', '16'), 'C11': ('U11', '16'), 'C12': ('U12', '16'), 'C21': ('U20', '5'), 'C22': ('U21', '5'), 'C23': ('U22', '5')}
def pads_abs(f):
    ref, fp, at, nets = f[0], f[1], f[2], f[3]
    out = []
    for p in fp['pads']:
        n = nets.get(p['num'], '')
        if n and n not in PLANE: out.append((n, *xf(at[0], at[1], at[2], *p['at'])))
    return out
def run(name, force=()):
    D = H.MAIN_ABS if name == 'he_main' else H.REM_ABS
    b = H.HEBoard(name); moved = {}
    olp = Path(b.outline)
    def parts():
        return [(f[0], he_bodies.body(f[0], f[1], f[2])) for f in b.fps if 'Kailh' not in f[1]['name'] and not (f[0].startswith('H') and not f[0].startswith('HS'))]
    holes = []
    for r, fp, at, *_ in b.fps:
        if 'Kailh' in fp['name']:
            for p in fp['pads']:
                x, y = xf(at[0], at[1], at[2], *p['at']); rr = p['drill'] / 2 + 0.3
                holes.append((r, [(x + rr * math.cos(t * math.pi / 8), y + rr * math.sin(t * math.pi / 8)) for t in range(16)]))
    for x, y in b.holes: holes.append(('hole', rrect_poly(x, y, 2.4, 2.4, 0)))
    def clashes(ref, poly, plist):
        bad = []
        for r, p in plist:
            if r == ref or p is None or (ref, r) in ALLOW: continue
            if sat_overlap(poly, p, PGAP): bad.append(r)       # pads at least PGAP apart (copper clearance + margin)
        for r, p in holes:
            if sat_overlap(poly, p, 0.0): bad.append(r)
        if not ref.startswith('J') and not all(olp.contains_point(q) for q in poly): bad.append('edge')
        return bad
    def netpads(exclude):
        d = {}
        for f in b.fps:
            if f[0] == exclude: continue
            for n, x, y in pads_abs(f): d.setdefault(n, []).append((x, y))
        return d
    for it in range(4):
        plist = parts(); bad = {}
        for r, p in plist:
            if p is None: continue
            c = clashes(r, p, plist)
            if c: bad[r] = c
        movable = [r for r in bad if r in D] + ([r for r in force if r not in bad] if it == 0 else [])
        print(name, 'pass', it, 'clashing:', len(bad), 'movable:', movable, flush=True)
        if not movable and it > 0: break
        if not movable: continue
        movable.sort(key=lambda r: -len(next(f for f in b.fps if f[0] == r)[1]['pads']))   # big parts first
        for ref in movable:
            i = next(k for k, f in enumerate(b.fps) if f[0] == ref); f = b.fps[i]; x0, y0, a0 = f[2]
            plist = parts(); NP = netpads(ref); best = None
            for r in np.arange(0, RMAX + 0.01, 0.5):
                for t in (range(0, 360, 20) if r else [0]):
                    x, y = x0 + r * math.cos(math.radians(t)), y0 + r * math.sin(math.radians(t))
                    for a in (a0, (a0 + 90) % 360, (a0 + 180) % 360, (a0 + 270) % 360):
                        poly = he_bodies.body(ref, f[1], (x, y, a))
                        if clashes(ref, poly, plist): continue
                        trial = (ref, f[1], (x, y, a), *f[3:])
                        cost = 0.3 * r
                        if ref in ATTRACT:            # supply bypass caps: as close as possible to the supply pin they serve
                            tr, tp = ATTRACT[ref]; tf = next(q for q in b.fps if q[0] == tr)
                            pp = next(q for q in tf[1]['pads'] if q['num'] == tp); px_, py_ = xf(tf[2][0], tf[2][1], tf[2][2], *pp['at'])
                            cost += 4.0 * min(math.hypot(qx - px_, qy - py_) for qx, qy in [xf(x, y, a, *q['at']) for q in f[1]['pads']])
                        for n, px, py in pads_abs(trial):
                            if n in NP: cost += (4.0 if n.startswith('MX') else 1.0) * min(math.hypot(px - qx, py - qy) for qx, qy in NP[n])   # mux output: high impedance, keep it short
                        if best is None or cost < best[0]: best = (cost, x, y, a, r)
                if best and r > best[4] + 3 and ref not in force: break
            if best:
                _, x, y, a, r = best; b.fps[i] = (ref, f[1], (round(x, 3), round(y, 3), a), *f[3:]); moved[ref] = (round(x, 3), round(y, 3), a)
                print(f'  {ref}: moved {r:.1f} mm, turned {(a - a0) % 360:.0f}', flush=True)
            else:
                print(f'  {ref}: no free spot within {RMAX:.0f} mm', flush=True)
    return moved
if __name__ == '__main__':
    out = {'MAIN_ABS': run('he_main'), 'REM_ABS': run('he_remote')}
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'he_v22_place.json'), 'w'), indent=1)
    print('saved', {k: len(v) for k, v in out.items()})
