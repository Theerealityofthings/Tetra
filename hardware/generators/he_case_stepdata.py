#!/usr/bin/env python3
"""Exact geometry of the Tetra case and puck for the STEP export (FreeCAD script case_v1/make_step.py reads it).

Writes case_v1/step_data.json: every primitive the voxel model in he_case.py / he_case_puck.py is built from, in
physical coordinates (x right, y towards the top edge = -KiCad y, z up from the bottom of the case, mm):
  outline offsets (outer wall face, inner wall face, bottom plate edge) as smoothed closed point loops,
  switch cut-outs (corners + relief circles), posts, holes, threads, ports, solder-leg pockets, puck boss, boot hole;
and the puck. Also writes probe points with their expected inside/outside label, taken from this file's own analytic
model, which is first checked against the voxel models, so the STEP solids can be checked point by point."""
import os, sys, json, math, pickle
import numpy as np
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter1d
from matplotlib.path import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import gen, he_case as H, he_case_puck as PK, he_plate, he_bootbtn
from layout import xf

FR = 0.025                                         # distance-field raster for the offsets

def P(x, y): return [round(float(x), 5), round(-float(y), 5)]

def offsets(outline, levels):
    o = np.array(outline); lo = o.min(0) - 3; hi = o.max(0) + 3
    fx = np.arange(lo[0], hi[0], FR); fy = np.arange(lo[1], hi[1], FR)
    FX, FY = np.meshgrid(fx, fy, indexing='ij')
    inside = Path(outline).contains_points(np.c_[FX.ravel(), FY.ravel()]).reshape(FX.shape)
    d = np.where(inside, -edt(inside) * FR, edt(~inside) * FR)
    out = {}
    for name, lev in levels.items():
        cs = plt.contour(fx, fy, d.T, levels=[lev]); plt.close('all')
        segs = cs.allsegs[0]; seg = max(segs, key=len)              # the one closed loop
        seg = np.array(seg)
        if np.hypot(*(seg[0] - seg[-1])) < 1e-6: seg = seg[:-1]
        # even spacing, light smoothing (the board edge itself is a 0.1 mm stepped line)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([seg, seg[:1]]), axis=0).T))]
        n = int(L[-1] / 0.1); t = np.linspace(0, L[-1], n, endpoint=False)
        ext = np.vstack([seg, seg[:1]])
        rs = np.c_[np.interp(t, L, ext[:, 0]), np.interp(t, L, ext[:, 1])]
        rs = np.c_[gaussian_filter1d(rs[:, 0], 1.5, mode='wrap'), gaussian_filter1d(rs[:, 1], 1.5, mode='wrap')]
        rs = rs[::4]                                                   # 0.4 mm apart for the spline
        a = 0.5 * np.sum(rs[:, 0] * np.roll(rs[:, 1], -1) - np.roll(rs[:, 0], -1) * rs[:, 1])
        if a < 0: rs = rs[::-1]
        out[name] = (rs, lev)
    return out

def half(name):
    b = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['board']
    saved = {p['name']: p for p in pickle.load(open(os.path.join(gen.HERE, 'he_plates.pkl'), 'rb'))}[name]
    holes, rest, hand = saved['holes'], saved['rest'], saved['hand']
    C = H.PUCK_AT.get(name, saved['mount'])
    off = offsets(b.outline, {'outer': H.CLR + H.WALL, 'inner': H.CLR, 'plate': H.CLR - H.PLATE_GAP})
    keys = []
    for n, x, y, a in b.keys:
        t = math.radians(a); c, s = math.cos(t), math.sin(t)
        def w(lx, ly): return (x + lx * c + ly * s, y - lx * s + ly * c)
        keys.append(dict(corners=[P(*w(sx * 7.0, sy * 7.0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                         reliefs=[P(*w(lx, ly)) for lx, ly in H.relief_offsets(n)]))
    ports = []
    for p in H.ports(b):
        mx, my = p['mouth']; ux, uy = p['out']
        ports.append(dict(mouth=P(mx, my), out=[ux, -uy], legs=[P(*q) for q in p['legs']]))
    bolts = [P(*he_plate.ang_xy(C, hand, a, H.BOLT_PCD)) for a in H.BOLT_ANG]
    return dict(name=name, contours={k: dict(level=v[1], pts=[P(*q) for q in v[0]]) for k, v in off.items()},
                keys=keys, screws=[P(*q) for q in holes], rest=[P(*q) for q in rest], ports=ports,
                mount=P(*C), bolts=bolts, boot=P(*he_bootbtn.AT[:2]) if name == 'he_main' else None,
                outline=[P(*q) for q in b.outline])

CONST = dict(WALL=H.WALL, CLR=H.CLR, CH=H.CH, Z_BP0=H.Z_BP0, Z_BP1=H.Z_BP1, Z_PCB0=H.Z_PCB0, Z_PCB1=H.Z_PCB1,
             Z_SK0=H.Z_SK0, Z_TOP=H.Z_TOP, POST_TOP_R=H.POST_TOP_R, TAP_R=H.TAP_R, TAP_TOP=H.TAP_TOP,
             POST_BOT_R=H.POST_BOT_R, CLR_R=H.CLR_R, CBORE_R=H.CBORE_R, CBORE_D=H.CBORE_D, REST_R=H.REST_R,
             RING_TOP=H.RING_TOP, BOSS_R=H.BOSS_R, BOLT_TAP_R=H.BOLT_TAP_R, BOOT_HOLE_R=H.BOOT_HOLE_R, BOOT_CH=H.BOOT_CH,
             PORT_HW=H.PORT_HW, PORT_HH=H.PORT_HH, PORT_Z=H.PORT_Z, CORNER_R=H.CORNER_R,
             SOLDER_R=H.SOLDER_RELIEF[0], SOLDER_D=H.SOLDER_RELIEF[1])
PUCK = dict(R=PK.R_PUCK, H=PK.H_PUCK, TAP_R=PK.TAP_R, TAP_DEPTH=PK.TAP_DEPTH, CSK_R=PK.CSK_R, BOLT_CLR_R=PK.BOLT_CLR_R,
            CBORE_R=PK.CBORE_R, CBORE_D=PK.CBORE_D, CH=PK.CH, PIN_HOLE_R=PK.PIN_HOLE_R, PIN_DEPTH=PK.PIN_DEPTH,
            pins=[P(*he_plate.ang_xy((0, 0), 1, a, PK.PIN_R)) for a in PK.PIN_ANG],
            bolts=[P(*he_plate.ang_xy((0, 0), 1, a, H.BOLT_PCD)) for a in PK.PUCK_BOLT_ANG])

# ---------- analytic model of the same parts (numpy), to check this data against the voxel models ----------
def poly_sd(pts, q):
    """signed distance of points q (N,2) to the closed polygon pts (negative inside)"""
    pts = np.asarray(pts); a = pts; b_ = np.roll(pts, -1, 0)
    d = np.full(len(q), np.inf)
    for i in range(0, len(a), 200):
        A = a[i:i + 200][None]; B = b_[i:i + 200][None]; Q = q[:, None]
        AB = B - A; t = np.clip(((Q - A) * AB).sum(-1) / ((AB * AB).sum(-1) + 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(*(Q - A - t[..., None] * AB).transpose(2, 0, 1)).min(1))
    inside = Path(pts).contains_points(q)
    return np.where(inside, -d, d)

def model(h, part, q):
    """signed distance (approx, exact sign) of 3-D points q (N,3) to the part, built from the data above"""
    c = CONST; x, y, z = q[:, 0], q[:, 1], q[:, 2]; xy = q[:, :2]
    def slab(d2, z0, z1): return np.maximum(d2, np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2)
    def circs(pts, r): return np.min([np.hypot(x - p[0], y - p[1]) - r for p in pts], axis=0) if pts else np.full(len(q), 1e3)
    outer = poly_sd(h['contours']['outer']['pts'], xy); inner = poly_sd(h['contours']['inner']['pts'], xy)
    plate = poly_sd(h['contours']['plate']['pts'], xy)
    def port_sd(p):
        mx, my = p['mouth']; ux, uy = p['out']; tx, ty = -uy, ux
        along = (x - mx) * ux + (y - my) * uy; lat = (x - mx) * tx + (y - my) * ty; r = c['PORT_HH']
        qd = np.hypot(np.maximum(np.abs(lat) - (c['PORT_HW'] - r), 0), z - c['PORT_Z']) - r
        return np.maximum(qd, np.maximum(-1.0 - along, along - 6.0))
    if part == 'shell':
        sw = np.full(len(q), 1e3)
        for k in h['keys']:
            sw = np.minimum(sw, poly_sd(k['corners'], xy)); sw = np.minimum(sw, circs(k['reliefs'], c['CORNER_R']))
        s = slab(np.maximum(outer, -inner), 0.0, c['Z_TOP'])
        s = np.minimum(s, slab(np.maximum(outer, -sw), c['Z_SK0'], c['Z_TOP']))
        s = np.minimum(s, slab(circs(h['screws'], c['POST_TOP_R']), c['Z_PCB1'], c['Z_SK0'] + 0.01))
        cut = slab(circs(h['screws'], c['TAP_R']), c['Z_PCB1'] - 0.1, c['TAP_TOP'])
        legs = [l for p in h['ports'] for l in p['legs']]
        cut = np.minimum(cut, slab(circs(legs, c['SOLDER_R']), c['Z_SK0'] - 0.1, c['Z_SK0'] + c['SOLDER_D']))
        for p in h['ports']: cut = np.minimum(cut, port_sd(p))
        s = np.maximum(s, -cut)
        s = np.maximum(s, (c['CH'] + outer - (c['Z_TOP'] - z)) / math.sqrt(2))
        s = np.maximum(s, (c['CH'] + outer - z) / math.sqrt(2))
        return s
    if part == 'bottom':
        t = slab(plate, c['Z_BP0'], c['Z_BP1'])
        t = np.minimum(t, slab(circs(h['rest'], c['REST_R']), c['Z_BP1'] - 0.01, c['Z_PCB0']))
        t = np.minimum(t, slab(circs(h['screws'], c['POST_BOT_R']), c['Z_BP1'] - 0.01, c['Z_PCB0']))
        boss = np.hypot(x - h['mount'][0], y - h['mount'][1]) - c['BOSS_R']
        t = np.minimum(t, slab(np.maximum(boss, plate), c['Z_BP1'] - 0.01, c['RING_TOP']))
        cut = slab(circs(h['screws'], c['CLR_R']), -1, c['Z_PCB0'] + 1)
        cut = np.minimum(cut, slab(circs(h['screws'], c['CBORE_R']), -1, c['Z_BP0'] + c['CBORE_D']))
        cut = np.minimum(cut, slab(circs(h['bolts'], c['BOLT_TAP_R']), -1, c['RING_TOP'] - 0.5))
        if h['boot']:
            bd = np.hypot(x - h['boot'][0], y - h['boot'][1]) - c['BOOT_HOLE_R']
            cut = np.minimum(cut, slab(bd, -1, c['Z_BP1'] + 0.01)); cut = np.minimum(cut, (bd - c['BOOT_CH']) + (z - c['Z_BP0']))
        for p in h['ports']: cut = np.minimum(cut, port_sd(p))
        return np.maximum(t, -cut)

def puck_model(q):
    p = PUCK; x, y, z = q[:, 0], q[:, 1], q[:, 2]; R = np.hypot(x, y)
    s = np.maximum(R - p['R'], np.maximum(-z, z - p['H']))
    s = np.maximum(s, (p['CH'] + R - p['R'] - z) / math.sqrt(2))
    s = np.maximum(s, (p['CH'] + R - p['R'] - (p['H'] - z)) / math.sqrt(2))
    hole = np.where(z < p['TAP_DEPTH'], R - p['TAP_R'], 1e3)
    hole = np.minimum(hole, (R - p['CSK_R']) + z)
    pin = np.min([np.hypot(x - a, y - b) - p['PIN_HOLE_R'] for a, b in p['pins']], axis=0)
    hole = np.minimum(hole, np.where(z < p['PIN_DEPTH'], pin, 1e3))
    for a, b in p['bolts']:
        d = np.hypot(x - a, y - b); hole = np.minimum(hole, np.where(z < p['CBORE_D'], d - p['CBORE_R'], d - p['BOLT_CLR_R']))
    return np.maximum(s, -hole)

def main():
    rng = np.random.default_rng(1)
    data = dict(const=CONST, puck=PUCK, halves=[half(n) for n in ('he_main', 'he_remote')], probes={})
    V = {r['name']: r for r in pickle.load(open('/tmp/he_case.pkl', 'rb'))}
    for h in data['halves']:
        v = V[h['name']]
        for part in ('shell', 'bottom'):
            grid = v[part]
            # 1) this data vs the voxel model: compare at voxel centres away from the surface
            ii = rng.integers(0, grid.shape[0], 60000); jj = rng.integers(0, grid.shape[1], 60000); kk = rng.integers(0, grid.shape[2], 60000)
            g = grid[ii, jj, kk]; m = np.abs(g) > 0.3; ii, jj, kk, g = ii[m], jj[m], kk[m], g[m]
            q = np.c_[v['xs'][ii], -v['ys'][jj], v['zs'][kk]]
            s = model(h, part, q)
            bad = np.sign(s) != np.sign(g)
            print(f"{h['name']} {part}: data vs voxel model, {bad.sum()} of {len(g)} points disagree")
            # 2) probes for the STEP check: inside/outside, at least 0.12 mm from the surface
            qq = np.c_[rng.uniform(v['xs'][0], v['xs'][-1], 120000), -rng.uniform(v['ys'][0], v['ys'][-1], 120000),
                       rng.uniform(-0.3, H.Z_TOP + 0.3, 120000)]
            s = model(h, part, qq); keep = np.abs(s) > 0.12
            qq, s = qq[keep], s[keep]
            ins = np.where(s < 0)[0][:3000]; outs = np.where(s > 0)[0]; outs = outs[np.argsort(s[outs])][:3000]   # outside points nearest the part
            data['probes'][f"{h['name']}_{part}"] = dict(inside=qq[ins].round(4).tolist(), outside=qq[outs].round(4).tolist())
    qq = np.c_[rng.uniform(-18, 18, 80000), rng.uniform(-18, 18, 80000), rng.uniform(-0.3, PUCK['H'] + 0.3, 80000)]
    s = puck_model(qq); keep = np.abs(s) > 0.1; qq, s = qq[keep], s[keep]
    ins = np.where(s < 0)[0][:3000]; outs = np.where(s > 0)[0]; outs = outs[np.argsort(s[outs])][:3000]
    data['probes']['puck'] = dict(inside=qq[ins].round(4).tolist(), outside=qq[outs].round(4).tolist())
    out = os.path.join(gen.ROOT, 'case_v1', 'step_data.json')
    json.dump(data, open(out, 'w'))
    print('wrote', out, f'{os.path.getsize(out) / 1e6:.1f} MB')

if __name__ == '__main__':
    main()
