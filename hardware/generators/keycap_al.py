#!/usr/bin/env python3
"""Aluminium keycaps for Tetra (Kailh Star Magnetic Mini, MX-cross stem), machined 6061.

Five shapes, 36 caps per keyboard:
  OUTER17 / OUTER15  top and bottom rows (the same part, turned 180 deg): the top rises away from the home row in a
                     curve, 6 deg at the home-row edge growing to 23.3 deg at the far edge (15 deg on average, as the
                     KLP Lame tilted caps most split-keyboard sets copy), so
                     the gap between it and the home cap is a shallow valley one fingertip can press both keys in.
                     Hollow underneath (1.2 mm wall, 1.0 mm skirt) so it weighs about the same as a flat cap.
  The outer thumb keys use OUTER15 turned 90 deg, rising away from the middle thumb key the same way, so one thumb
  can press the middle key and either neighbour together.
  HOME17 / HOME15    home row and the middle thumb key: flat 1.5 mm top with a 0.4 mm spherical dish that centres the fingertip.
  HOME17_BUMP        index home keys: HOME17 with a 0.4 mm homing bar near the edge toward the thumbs.
Underneath every cap: a 5.4 mm boss, 2.5 mm tall, with the cross socket (as the printed caps in keycap.py).
Cap frame: x across the row, y along the column with the home-row (near) edge at y = -7.5, z up, plate bottom z = 0."""
import json, math, os
import numpy as np
# Size and clearance (v20). Key pitch 17 x 15 mm (15 x 15 on the pinky column and thumbs); caps sit 0.25 mm apart at the
# base, so 16.75 x 14.75 and 14.75 x 14.75. Every side wall leans in 2.5 deg, so the gap grows with height. Checked
# against Kailh's maximum stem tilt of 1.0 deg (pivot at the housing top, 3.5 mm under the cap) plus 0.05 mm of side play
# on both neighbours, both leaning toward each other, with either key pressed or both.
GAP = 0.25
PITCH_W, PITCH = 17.0, 15.0
DRAFT = math.radians(2.5)
WOBBLE, PLAY, PIVOT = math.radians(1.0), 0.05, 3.5
H_LEN = PITCH - GAP
# gap test caps: square home caps that, beside an ordinary 14.75 cap, leave these gaps (the 0.25 one is the ordinary cap)
GAP_TESTS = (0.15, 0.20, 0.30)
T = 1.5                              # home plate thickness
A0 = math.radians(6.0); A1 = math.atan(2 * math.tan(math.radians(15.0)) - math.tan(A0))   # outer caps: slope at the near and far edge
WALL, SKIRT = 1.2, 1.0
DISH_D, DISH_RC = 0.4, 6.5           # dish depth and the radius of the circle it cuts in the top face
R_BOSS, BOSS_H = 2.7, 2.5
SOCK_L, SOCK_R = 4.6, 0.3            # cross socket arm length, corner radius (0.6 mm end mill)
SOCK_W = 1.30                        # nominal arm width; the fit test picks the real one
FIT_W = (1.26, 1.30, 1.34, 1.38)
EDGE_R = 0.6                         # top edge round
CORNER_R = 1.0                       # plan corner radius
BUMP = dict(w=5.0, d=0.8, h=0.4, y=-5.6)

def top_z(v):
    """outer caps: top height at distance v (0..15) from the home-row edge"""
    a, b = math.tan(A0), (math.tan(A1) - math.tan(A0)) / (2 * H_LEN)
    return T + a * v + b * v * v

def designs():
    D = {}
    for pitch in (PITCH_W, PITCH):
        n = 17 if pitch > 16 else 15; w = pitch - GAP
        D[f'OUTER{n}'] = dict(w=w, kind='outer')
        D[f'HOME{n}'] = dict(w=w, kind='home')
    D['HOME17_BUMP'] = dict(w=PITCH_W - GAP, kind='home', bump=True)
    return D

def gap_tests():
    """square home caps sized so that, next to an ordinary cap, the gap between them is g"""
    return {f'GAPTEST_{g:.2f}'.replace('.', 'p'): dict(w=round(2 * (PITCH - g) - H_LEN, 3), h=round(2 * (PITCH - g) - H_LEN, 3),
            kind='home', gap=g) for g in GAP_TESTS}

COUNT = {'OUTER17': 16, 'OUTER15': 8, 'HOME17': 6, 'HOME17_BUMP': 2, 'HOME15': 4}   # OUTER15: pinky top/bottom + outer thumbs

def mass(d):
    """grams of 6061 (2.70 g/cm3), numeric"""
    w = d['w']; nx, ny = 170, 150; vol = 0.0
    for i in range(nx):
        x = -w / 2 + (i + 0.5) * w / nx
        for j in range(ny):
            y = -H_LEN / 2 + (j + 0.5) * H_LEN / ny
            if d['kind'] == 'outer':
                zt = top_z(y + H_LEN / 2)
                inner = abs(x) < w / 2 - SKIRT and abs(y) < H_LEN / 2 - SKIRT
                zb = max(0.0, zt - WALL) if inner else 0.0
                h = zt - zb
            else:
                r = math.hypot(x, y); h = T
                if r < DISH_RC:
                    R = (DISH_RC ** 2 + DISH_D ** 2) / (2 * DISH_D); h -= max(0.0, R - math.sqrt(R * R - r * r) - (R - DISH_D)) if False else 0
                    sag = DISH_D - (R - math.sqrt(R * R - r * r))
                    h -= max(0.0, sag)
            vol += h * (w / nx) * (H_LEN / ny)
    vol += math.pi * R_BOSS ** 2 * BOSS_H - 2 * SOCK_L * SOCK_W * BOSS_H + SOCK_W ** 2 * BOSS_H
    return vol * 2.70e-3

if __name__ == '__main__':
    D = designs()
    out = dict(params=dict(H_LEN=H_LEN, GAP=GAP, DRAFT=DRAFT, T=T, A0=A0, A1=A1, WALL=WALL, SKIRT=SKIRT, DISH_D=DISH_D, DISH_RC=DISH_RC,
                           R_BOSS=R_BOSS, BOSS_H=BOSS_H, SOCK_L=SOCK_L, SOCK_R=SOCK_R, SOCK_W=SOCK_W, FIT_W=FIT_W,
                           EDGE_R=EDGE_R, CORNER_R=CORNER_R, BUMP=BUMP, PITCH=PITCH, PITCH_W=PITCH_W),
               designs=D, count=COUNT, gap_tests=gap_tests())
    json.dump(out, open(os.path.join(os.path.dirname(__file__), '..', 'keycaps_al', 'keycap_data.json'), 'w'), indent=1)
    tot = 0
    for k, d in D.items():
        m = mass(d); tot += m * COUNT[k]
        print(f'{k:12s} x{COUNT[k]:2d}  {m:.2f} g each')
    print(f'set of 36: {tot:.0f} g; far-edge height of the outer caps {top_z(H_LEN):.2f} mm (home {T} mm), far-edge slope {math.degrees(A1):.1f} deg')
    # worst gap between two neighbours, both leaning toward each other, at any pair of heights within the key travel
    worst = 1e9
    for za in np.linspace(0, top_z(H_LEN), 60):
        for zb in np.linspace(0, top_z(H_LEN), 60):
            if abs(za - zb) > 2.8: continue
            g = GAP + (za + zb) * math.tan(DRAFT) - 2 * PLAY - math.sin(WOBBLE) * (za + PIVOT + zb + PIVOT)
            worst = min(worst, g)
    for k, d in gap_tests().items(): print(f'{k}: {d["w"]:.2f} x {d["h"]:.2f} mm, {d["gap"]:.2f} mm from an ordinary cap')
    print(f'closest two neighbouring caps can get, wobble {math.degrees(WOBBLE):.1f} deg + {PLAY} mm play each: {worst:.2f} mm')
