#!/usr/bin/env python3
"""
Touchpad back plate (one piece, 331 x 176 mm: order it from JLC3DP in MJF nylon PA12, max 370 x 276 mm).

The plate supports the whole sensor from behind, so pressing on the glass never flexes the board:
  z = -BOSS_H .. 0      mount boss (SmallRig 3/8"-16 screw + ARRI pins), under the board's centre
  z = 0 .. SKIN         skin
  z = SKIN .. PCB_Z     rib grid + perimeter wall + M2 posts; the PCB's back rests on all of them
The Teensy 4.1 hangs through an opening at the top right (USB cable exits upward).
"""
import os, math, pickle
import numpy as np
import gen, gen_touchpad as T
from plate_kb import write_stl, RES as _R, NUT_AF, SCREW_R, PIN_R, PIN_OFF, PIN_DEPTH, POST_R, PILOT_R

RES = 0.5
SKIN, PCB_Z = 1.8, 5.0
BOSS_R, BOSS_H, NUT_SKIN = 14.0, 10.0, 4.0
RIB_W, WALL_W, PITCH = 2.0, 3.0, 36.0
TEENSY_CUT = (T.TEENSY_AT[0] - 11.0, 330.0, -20.0, T.TEENSY_AT[1] + 32.0)   # x0, x1, y0, y1 (open to the top and right edges)

def main():
    import plate_kb; plate_kb.RES = RES
    b = pickle.load(open(os.path.join(gen.HERE, 'touchpad.pkl'), 'rb'))['board']
    holes = [(at[0], at[1]) for ref, fp, at, nets, val in b.fps if ref.startswith('H')]
    (ox0, oy0), (ox1, oy1) = b.h['outline'][0], b.h['outline'][2]
    C = ((ox0 + ox1) / 2, (oy0 + oy1) / 2)
    xs = np.arange(ox0 - 1, ox1 + 1, RES); ys = np.arange(oy0 - 1, oy1 + 1, RES); zs = np.arange(-BOSS_H - 1, PCB_Z + 1, RES)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    def rect(x0, x1, y0, y1):
        qx = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2; qy = np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
    def circ(cx, cy, r): return np.hypot(X - cx, Y - cy) - r
    def hexa(cx, cy, af):
        ux, uy = X - cx, Y - cy; dd = np.abs(ux)
        for a in (60, 120):
            t = math.radians(a); dd = np.maximum(dd, np.abs(ux * math.cos(t) + uy * math.sin(t)))
        return dd - af / 2
    body = rect(ox0 + 0.3, ox1 - 0.3, oy0 + 0.3, oy1 - 0.3)
    teensy = rect(*TEENSY_CUT)
    inner = rect(ox0 + 0.3 + WALL_W, ox1 - 0.3 - WALL_W, oy0 + 0.3 + WALL_W, oy1 - 0.3 - WALL_W)
    wall = np.maximum(body, -inner)
    ribs = np.full(X.shape, 1e9)
    for k in range(-6, 7):
        ribs = np.minimum(ribs, np.abs(X - (C[0] + PITCH * k)) - RIB_W / 2)
        ribs = np.minimum(ribs, np.abs(Y - (C[1] + PITCH * k)) - RIB_W / 2)
    for sx in (-1, 1):                                       # diagonals from the boss to the corners carry the arm's torque
        for sy in (-1, 1):
            dx, dy = (ox1 - ox0) / 2 * sx, (oy1 - oy0) / 2 * sy; L = math.hypot(dx, dy)
            ribs = np.minimum(ribs, np.abs((X - C[0]) * dy - (Y - C[1]) * dx) / L - RIB_W / 2)
    ribs = np.maximum(ribs, body)
    support = np.maximum(np.minimum(np.minimum(ribs, wall), circ(*C, BOSS_R)), -(teensy - WALL_W))   # ribs, wall and hub
    support = np.minimum(support, np.maximum(rect(TEENSY_CUT[0] - WALL_W, ox1 - 0.3, oy0 + 0.3, TEENSY_CUT[3] + WALL_W), body))
    posts = np.min([circ(x, y, POST_R + 0.6) for x, y in holes], axis=0)
    pilots = np.min([circ(x, y, PILOT_R) for x, y in holes], axis=0)
    boss = circ(*C, BOSS_R); nut = hexa(*C, NUT_AF); screw = circ(*C, SCREW_R)
    pins = np.minimum(circ(C[0] - PIN_OFF, C[1], PIN_R), circ(C[0] + PIN_OFF, C[1], PIN_R))
    sdf = np.empty((len(xs), len(ys), len(zs)), np.float32)
    for k, z in enumerate(zs):
        def slab(d2, z0, z1): return np.maximum(d2, abs(z - (z0 + z1) / 2) - (z1 - z0) / 2)
        solid = slab(body, 0, SKIN)
        solid = np.minimum(solid, slab(support, 0, PCB_Z))
        solid = np.minimum(solid, slab(posts, 0, PCB_Z))
        solid = np.minimum(solid, slab(boss, -BOSS_H, SKIN))
        cut = slab(teensy, -BOSS_H - 2, PCB_Z + 2)
        cut = np.minimum(cut, slab(screw, -BOSS_H - 1, -BOSS_H + NUT_SKIN + 0.01))
        cut = np.minimum(cut, slab(nut, -BOSS_H + NUT_SKIN, PCB_Z + 1))
        cut = np.minimum(cut, slab(pins, -BOSS_H - 1, -BOSS_H + PIN_DEPTH))
        cut = np.minimum(cut, slab(pilots, SKIN - 1.0, PCB_Z + 1))
        sdf[:, :, k] = np.maximum(solid, -cut)
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    top = np.where((sdf < 0).any(2), zs[np.argmax(np.cumsum(sdf < 0, axis=2) == (sdf < 0).sum(2, keepdims=True), axis=2)], np.nan)
    bot = np.where((sdf < 0).any(2), zs[np.argmax(sdf < 0, axis=2)], np.nan)
    fig, axs = plt.subplots(1, 2, figsize=(16, 5))
    for ax, img, t in ((axs[0], top, 'PCB side: top of solid (mm)'), (axs[1], bot, 'arm side: bottom of solid (mm)')):
        im = ax.imshow(img.T, extent=(xs[0], xs[-1], ys[-1], ys[0]), cmap='viridis'); ax.set_title(t); fig.colorbar(im, ax=ax, shrink=.7)
    fig.savefig(os.path.join(gen.ROOT, 'touchpad', 'arm_plate_preview.png'), dpi=90, bbox_inches='tight'); plt.close(fig)
    out = os.path.join(gen.ROOT, 'touchpad', 'touchpad_arm_plate.stl')
    vol, n = write_stl(sdf, xs, ys, zs, out, 'touchpad arm plate')
    print(f'touchpad plate: {ox1 - ox0:.0f} x {oy1 - oy0:.0f} mm, depth {PCB_Z + BOSS_H:.0f} mm, mount at {C}, '
          f'{vol / 1000:.0f} cm3 (~{vol / 1000 * 1.01:.0f} g in PA12), {os.path.getsize(out) / 1e6:.1f} MB')

if __name__ == '__main__':
    main()
