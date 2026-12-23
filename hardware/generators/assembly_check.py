#!/usr/bin/env python3
"""Stick module on typing_left (default pose): 3D clearance check of the module, stick and cradle against the main
PCB and keycaps, the reach of the mini magic arm, plus a picture of the assembly."""
import math, pickle, os
import numpy as np
from matplotlib.path import Path
import plate_kb as P, gen
from layout import rrect_poly, CAP, MODULE_RECT, EAR_AT

h = pickle.load(open(os.path.join(gen.HERE, 'typing_left.pkl'), 'rb'))['half']
OL = Path(h['outline']); PCB_BACK, PCB_FRONT = P.PCB_Z, P.PCB_Z + 1.6
KEYTOP = P.KEYTOP
caps = [(n, Path(rrect_poly(x, y, CAP, CAP, a))) for n, x, y, a in h['keys']]
ARM_LEN = 72.5                                # SmallRig 2157: 72.5 mm, a ball head at each end

def samples(O, U, V, N):
    out = []
    x0, x1, y0, y1 = MODULE_RECT
    for u in np.linspace(x0, x1, 28):
        for v in np.linspace(y0, y1, 36):
            for w in (0, 1.6): out.append(('module PCB', O + u * U + v * V + w * N))
            out.append(('cradle', O + u * U + v * V - (P.CRADLE_POST + P.CRADLE_T) * N))
    for u in np.linspace(-7.5, 7.5, 9):
        for v in np.linspace(-7.5, 7.5, 9):
            for w in np.linspace(1.6, 12.6, 6): out.append(('stick body', O + u * U + v * V + w * N))
    for r in np.linspace(0, 10, 6):
        for a in np.linspace(0, 2 * math.pi, 24, endpoint=False):
            for w in np.linspace(14.6, P.STICK_H, 4): out.append(('stick cap', O + r * math.cos(a) * U + r * math.sin(a) * V + w * N))
            out.append(('cradle boss', O - (P.CRADLE_POST + P.CRADLE_T + 11.0) * N + r * 0.9 * math.cos(a) * U + r * 0.9 * math.sin(a) * V))
    return out

def check():
    O, U, V, N = P.module_pose()
    hits = set(); topz = 0; over = {}
    for what, p in samples(O, U, V, N):
        x, y, z = p
        if what == 'stick cap': topz = max(topz, z)
        if OL.contains_point((x, y)) and PCB_BACK - 0.5 <= z <= PCB_FRONT + 0.5: hits.add(f'{what} hits the PCB')
        for n, cp in caps:
            if cp.contains_point((x, y)):
                if z <= KEYTOP + 3: hits.add(f'{what} hits key {n}')
                elif what == 'stick cap': over[n] = min(over.get(n, 99), z - KEYTOP)
    stud, axis = P.cradle_stud()
    ear_top = np.array([EAR_AT[0], EAR_AT[1], P.EAR_Z[1]])
    reach = np.linalg.norm(stud - ear_top)
    ear_edge = min(gen.edge_dist(EAR_AT[0], EAR_AT[1], h['outline']), 99) * (-1 if OL.contains_point(EAR_AT) else 1)
    print(f'stick cap top {topz:.1f} mm ({topz - KEYTOP:.1f} above the keycaps); cap hangs over keys '
          f'{ {k: round(v, 1) for k, v in over.items()} } (mm above them)')
    print(f'mini arm: ear -> cradle stud {reach:.0f} mm (arm {ARM_LEN} mm), ear centre {ear_edge:.1f} mm outside the board; '
          f'problems: {sorted(hits) or "none"}')
    return O, U, V, N

def render(out=None):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    def stl(path, M=None, T=None):
        d = np.fromfile(path, dtype=np.uint8)[84:]
        rec = np.frombuffer(d.tobytes(), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        v = rec['v'].mean(1).astype(float); n = rec['n'].astype(float)
        v[:, 1] *= -1; n[:, 1] *= -1           # back to the writer's own coordinates (y down)
        if M is not None: v = v @ M.T + T; n = n @ M.T
        return v, n
    O, U, V, N = P.module_pose()
    layers = []
    v, n = stl(os.path.join(gen.ROOT, 'typing_left', 'typing_left_arm_plate.stl')); layers.append((v, n, (0.55, 0.55, 0.6)))
    M = np.c_[U, V, N]                                               # cradle is written in module coordinates
    v, n = stl(os.path.join(gen.ROOT, 'stick_module', 'stick_cradle.stl'), M, O); layers.append((v, n, (0.85, 0.5, 0.2)))
    from layout import xf
    xs = [p[0] for p in h['outline']]; ys = [p[1] for p in h['outline']]
    pts = [(x, y, PCB_FRONT) for x in np.arange(min(xs), max(xs), 0.35) for y in np.arange(min(ys), max(ys), 0.35) if OL.contains_point((x, y))]
    layers.append((np.array(pts), np.tile([0, 0, 1.0], (len(pts), 1)), (0.16, 0.38, 0.24)))
    for n_, x, y, a in h['keys']:
        col = {'P': (0.88, 0.34, 0.35), 'R': (0.95, 0.56, 0.17), 'M': (0.35, 0.63, 0.31), 'I': (0.31, 0.47, 0.65),
               'A': (0.46, 0.72, 0.84), 'T': (0.69, 0.48, 0.63)}[n_[0]]
        p = [xf(x, y, a, u, w) + (KEYTOP,) for u in np.arange(-CAP, CAP, 0.35) for w in np.arange(-CAP, CAP, 0.35)]
        layers.append((np.array(p), np.tile([0, 0, 1.0], (len(p), 1)), col))
    for (x0, x1, y0, y1, w, col, step) in ((*MODULE_RECT, 1.6, (0.2, 0.45, 0.75), 0.3), (-7.5, 7.5, -7.5, 7.5, 12.6, (0.3, 0.3, 0.3), 0.3)):
        p = [O + u * U + v_ * V + w * N for u in np.arange(x0, x1, step) for v_ in np.arange(y0, y1, step)]
        layers.append((np.array(p), np.tile(N, (len(p), 1)), col))
    p = [O + r * math.cos(a) * U + r * math.sin(a) * V + P.STICK_H * N for r in np.arange(0, 10, 0.25) for a in np.linspace(0, 2 * math.pi, 160)]
    layers.append((np.array(p), np.tile(N, (len(p), 1)), (0.15, 0.15, 0.15)))
    stud, _ = P.cradle_stud(); ear_top = np.array([EAR_AT[0], EAR_AT[1], P.EAR_Z[1]])
    p = [ear_top + t * (stud - ear_top) + 4 * np.array([math.cos(a), math.sin(a), 0]) * 0 for t in np.linspace(0, 1, 400)]
    arm = np.array([ear_top + t * (stud - ear_top) for t in np.linspace(0, 1, 400)])
    fig, axs = plt.subplots(1, 2, figsize=(16, 8))
    for ax, (el, az) in zip(axs, ((38, -125), (18, 20))):
        e, a = math.radians(el), math.radians(az)
        view = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        right = np.array([-math.sin(a), math.cos(a), 0]); up = np.cross(view, right)
        L = np.array([0.3, -0.4, 0.85]); L /= np.linalg.norm(L)
        allp, allc, alld = [], [], []
        for v, n, col in layers:
            vv = v * np.array([1, -1, 1]); nn = n * np.array([1, -1, 1])
            facing = nn @ view > -0.05
            sh = np.clip(np.abs(nn @ L), 0, 1) * 0.7 + 0.3
            allp.append(np.c_[vv[facing] @ right, vv[facing] @ up]); alld.append(vv[facing] @ view)
            allc.append(np.outer(sh[facing], col))
        P2 = np.vstack(allp); D = np.concatenate(alld); Cc = np.clip(np.vstack(allc), 0, 1)
        o = np.argsort(D)
        ax.scatter(P2[o, 0], P2[o, 1], c=Cc[o], s=2.5, marker='s', linewidths=0)
        aa = arm * np.array([1, -1, 1])
        ax.plot(aa @ right, aa @ up, color='#222', lw=6, alpha=0.6, solid_capstyle='round')
        ax.set_aspect('equal'); ax.axis('off')
    fig.suptitle('typing_left + stick module on a mini magic arm (dark bar; plate grey, cradle orange) - default pose: '
                 f'leaning {P.STICK_LEAN:.0f} deg toward the fingers, rolled {P.STICK_ROLL:.0f} deg toward T0')
    fig.tight_layout()
    out = out or os.path.join(gen.ROOT, 'assembly_typing_left_stick.png')
    fig.savefig(out, dpi=75); plt.close(fig); print(out)

if __name__ == '__main__':
    check(); render()
