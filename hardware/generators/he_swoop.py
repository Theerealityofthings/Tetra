import sys, math, numpy as np; sys.path.insert(0,'.')
import he_board as HB, he_bodies
from layout import xf, rrect_poly
from matplotlib.path import Path
NOH1 = '--noh1' in sys.argv
b = HB.HEBoard('he_remote')
items = []
for ref, fp, at, *_ in b.fps:
    if ref.startswith(('SW','HS','RK','CB','CF')) or (ref.startswith('H') and not ref.startswith('HS')): continue
    if HB.REM_V2 and ref not in HB.REM_TAB: continue
    poly = he_bodies.body(ref, fp, at)
    if not poly: continue
    if ref == 'J2':
        jx, jy, ja = at; items.append([xf(jx, jy, ja, sx, sy) for sx, sy in ((-5.6,-8.7),(5.6,-8.7),(5.6,4.6),(-5.6,4.6))]); continue
    m = HB.BLOCK_MARGIN; cx = sum(p[0] for p in poly)/4; cy = sum(p[1] for p in poly)/4
    items.append([(x+(m if x>cx else -m), y+(m if y>cy else -m)) for x,y in poly])
if not NOH1:
    hx, hy = b.screws()[0]; items.append([(hx + HB.TAB_R*math.cos(t*math.pi/24), hy + HB.TAB_R*math.sin(t*math.pi/24)) for t in range(48)])
P = []
for poly in items + HB.BLOCK_KEEP:
    for i in range(len(poly)):
        (x1,y1),(x2,y2) = poly[i], poly[(i+1)%len(poly)]
        k = max(1, int(math.hypot(x2-x1,y2-y1)/0.4)); P += [(x1+(x2-x1)*t/k, y1+(y2-y1)*t/k) for t in range(k)]
P = np.array(P)
face = xf(jx, jy, ja, 0, 5.35)
res = 0.25; gx, gy = np.meshgrid(np.arange(0, 70, res) + res/2, np.arange(-12, 70, res) + res/2)
kmask = np.zeros(gx.shape, bool); inkey = np.zeros(len(P), bool)
for k in b.keys:
    kp = Path(rrect_poly(k[1], k[2], 8.1, 8.1, k[3]))
    kmask |= kp.contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(gx.shape); inkey |= kp.contains_points(P)
PL = P[~inkey]; top = -8.3; XR = 45.0
A0 = [k for k in b.keys if k[0] == 'A0'][0]; ac = rrect_poly(A0[1], A0[2], 8.1, 8.1, A0[3])
anchor = (min(p[0] for p in ac) + 0.6, top)   # the swoop runs into the alt column's top corner
PL = np.vstack([PL, [anchor]])
mp = [xf(jx, jy, ja, sx, 4.0) for sx in (-4.6, 4.6)]
def half(sign, cy, a, cx):
    """best (area, n, b) for the half above (sign=-1) or below (sign=+1) the vertex row"""
    sel = (PL[:,1] - cy) * sign >= 0; Ph = PL[sel]
    band = (gy - cy) * sign >= 0
    best = None
    for n in (2.0, 2.5, 3.0, 3.5, 4.0, 5.0):
        for bb in np.arange(4, 70, 0.5):
            if (np.abs(Ph[:,1] - cy) > bb).any(): continue
            fy = cx - a * np.clip(1 - (np.abs(Ph[:,1] - cy)/bb)**n, 0, 1)**(1/n)
            if (Ph[:,0] < fy - 1e-9).any(): continue
            if any((p[1]-cy)*sign >= 0 and p[0] < cx - a * max(0, 1 - (abs(p[1]-cy)/bb)**n)**(1/n) for p in mp): continue
            fg = cx - a * np.clip(1 - (np.abs(gy - cy)/bb)**n, 0, 1)**(1/n)
            sh = band & (np.abs(gy - cy) <= bb) & (gx >= fg) & (gx <= XR) & (gy >= top)
            ar = ((sh | kmask) & band).sum() * res * res
            if best is None or ar < best[0]: best = (ar, n, bb)
            break
    return best
best = None
for cy in np.arange(jy - 3, jy + 3.01, 0.5):
    for a in np.arange(8, 40, 0.5):
        cx = face[0] + a
        t = half(-1, cy, a, cx); u = half(1, cy, a, cx)
        if t is None or u is None: continue
        tot = t[0] + u[0]
        if best is None or tot < best[0]: best = (tot, cy, a, cx, t, u); print(best, flush=True)
print('BEST', best)
