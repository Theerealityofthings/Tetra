#!/usr/bin/env python3
"""Tetra v17: the mount puck. A round insert that sits in the back plate's underside recess (he_plate.py, PUCK = True).

Seen from underneath (u to the right, v up, z towards the PCB; z = 0 is the puck's flat underside):
  centre      6.6 mm hole into a hex pocket for a thin 1/4"-20 nut (7/16" across flats, 5/32" thick), dropped in from the PCB side
  r = 9       12 locking-pin holes, 3.2 mm, 3 mm deep, 30 deg apart: the hours. 12, 3, 6 and 9 are engraved inside the ring
  r = 14.5    10 countersunk M2 holes in the flange at 15 + 30k deg (k = 0..4) and opposite; each has its number 1..5 inside it.
              The back plate's pilot holes are 36 deg apart, so only one opposite pair lines up at a time and each next pair
              turns the puck 6 deg
  rim         five marks; the mark for the pair in use meets the groove in the back plate (the long mark is position 1)
Angles run clockwise seen from underneath on the left puck (hand = 1) and the other way on the right puck (hand = -1), so the
same two numbers give mirror-image angles on the two halves.
"""
import os, sys, math, struct
import numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import distance_transform_edt as edt
from PIL import Image, ImageDraw, ImageFont
import gen

RES = 0.15
RF, FLANGE_T = 17.5, 1.5
RB, BODY_T = 12.0, 4.9            # body top = 5.0 above the plate's underside (puck sits 0.1 mm up in its 1.6 mm recess)
HOLE_R = 3.3                      # 1/4" screw clearance
FLOOR_T = 1.4                     # plastic under the nut
NUT_AF = 11.11 + 0.35             # thin 1/4"-20 hex nut + print clearance
NUT_CORNER0 = 15.0                # hex corners sit between the pin holes
PIN_N, PIN_PCD, PIN_R, PIN_DEPTH = 12, 9.0, 1.6, 3.0
PCD_R, SCREW_R, CSK_R, CSK_D = 14.5, 1.15, 2.0, 0.85      # M2 countersunk: 2.3 mm hole, 4.0 mm x 90 deg countersink
SCREW_ANG = [15.0 + 30.0 * k for k in range(5)]           # and the opposite five
ENGRAVE = 0.4
HOUR_R, HOUR_H = 5.35, 2.4
FINE_R, FINE_H = 11.4, 2.0
TICK_ANG0, TICK_STEP, TICK_W = 357.0, 6.0, 0.5
TICK_R = (14.4, RF + 1.0); TICK_R_LONG = (12.8, RF + 1.0)
HAND_R, HAND_H, HAND_ANG = 14.6, 2.8, 165.0
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
PX = 0.025                        # mm per pixel of the engraving artwork

def pol(h, deg, r):
    t = math.radians(deg); return (h * r * math.sin(t), r * math.cos(t))

def art(hand):
    """engraving mask on the underside, as seen from underneath (u right, v up)"""
    half = RF + 1.5; n = int(2 * half / PX)
    img = Image.new('L', (n, n), 0)
    def P(u, v): return ((u + half) / PX, (half - v) / PX)
    def label(txt, u, v, height, rot=0.0):
        size = int(round(height / PX / 0.729))                 # DejaVu Bold digits are 0.729 em tall
        f = ImageFont.truetype(FONT, size)
        x0, y0, x1, y1 = f.getbbox(txt)
        t = Image.new('L', (x1 - x0 + 8, y1 - y0 + 8), 0)
        ImageDraw.Draw(t).text((4 - x0, 4 - y0), txt, font=f, fill=255)
        if rot: t = t.rotate(rot, expand=True, resample=Image.BICUBIC)
        cx, cy = P(u, v)
        img.paste(255, (int(round(cx - t.width / 2)), int(round(cy - t.height / 2))), t)
    for hr in (12, 3, 6, 9):
        label(str(hr), *pol(hand, 30.0 * hr, HOUR_R), HOUR_H)
    for k, a in enumerate(SCREW_ANG):
        for aa in (a, a + 180.0):
            u, v = pol(hand, aa, FINE_R)
            label(str(k + 1), u, v, FINE_H, rot=math.degrees(math.atan2(v, u)) - 90.0)      # top of the digit towards the rim
    label('L' if hand == 1 else 'R', *pol(hand, HAND_ANG, HAND_R), HAND_H)
    d = ImageDraw.Draw(img)
    for k in range(5):
        r0, r1 = TICK_R_LONG if k == 0 else TICK_R
        a = TICK_ANG0 - TICK_STEP * k
        d.line([P(*pol(hand, a, r0)), P(*pol(hand, a, r1))], fill=255, width=int(round(TICK_W / PX)))
    m = np.array(img) > 127
    sd = np.where(m, -edt(m) * PX, edt(~m) * PX)
    return sd, half, m

def build(hand, out, title):
    half = RF + 1.0
    us = np.arange(-half, half + RES / 2, RES); vs = us.copy(); zs = np.arange(-0.5, BODY_T + 0.5 + RES / 2, RES)
    U, V = np.meshgrid(us, vs, indexing='ij'); RR = np.hypot(U, V)
    def circ(c, r): return np.hypot(U - c[0], V - c[1]) - r
    hexd = np.full(U.shape, -1e9)
    for k in range(3):
        t = math.radians(NUT_CORNER0 + 30.0 + 60.0 * k); nx, ny = hand * math.sin(t), math.cos(t)
        hexd = np.maximum(hexd, np.abs(U * nx + V * ny))
    hexd -= NUT_AF / 2
    pins = np.min([circ(pol(hand, 360.0 / PIN_N * i, PIN_PCD), PIN_R) for i in range(PIN_N)], axis=0)
    sc = [pol(hand, a + o, PCD_R) for a in SCREW_ANG for o in (0.0, 180.0)]
    sdist = np.min([np.hypot(U - c[0], V - c[1]) for c in sc], axis=0)
    asd, ahalf, _ = art(hand)
    iu = np.clip(np.round((U + ahalf) / PX).astype(int), 0, asd.shape[1] - 1); iv = np.clip(np.round((ahalf - V) / PX).astype(int), 0, asd.shape[0] - 1)
    eng = asd[iv, iu]
    sdf = np.empty((len(us), len(vs), len(zs)), np.float32)
    for k, z in enumerate(zs):
        def slab(d2, z0, z1): return np.maximum(d2, abs(z - (z0 + z1) / 2) - (z1 - z0) / 2)
        solid = np.minimum(slab(RR - RF, 0, FLANGE_T), slab(RR - RB, 0, BODY_T))
        cut = slab(RR - HOLE_R, -2, FLOOR_T + 0.01)
        cut = np.minimum(cut, slab(hexd, FLOOR_T, BODY_T + 2))
        cut = np.minimum(cut, slab(pins, -2, PIN_DEPTH))
        cut = np.minimum(cut, slab(sdist - SCREW_R, -2, BODY_T + 2))
        cut = np.minimum(cut, slab(sdist - (CSK_R - min(max(z, 0.0), CSK_D)), -2, CSK_D))
        cut = np.minimum(cut, slab(eng, -2, ENGRAVE))
        sdf[:, :, k] = np.maximum(solid, -cut)
    from scipy import ndimage
    lab, ncomp = ndimage.label(sdf < 0); assert ncomp == 1, f'{title}: {ncomp} pieces'
    verts, faces, _, _ = marching_cubes(sdf, level=0.0, spacing=(RES, RES, RES))
    verts += np.array([us[0], vs[0], zs[0]])
    verts[:, 0] *= -1                                         # underside view -> model seen from above (x = -u)
    tri = verts[faces]
    keep = (np.abs(tri[:, 0] - tri[:, 1]).max(1) > 0) & (np.abs(tri[:, 1] - tri[:, 2]).max(1) > 0) & (np.abs(tri[:, 0] - tri[:, 2]).max(1) > 0)
    faces = faces[keep]; tri = tri[keep]                      # drop zero-size triangles (the mesh stays closed)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    vol = np.einsum('ij,ij->i', tri[:, 0], nrm).sum() / 6
    if vol < 0: faces = faces[:, ::-1]; tri = verts[faces]; nrm = -nrm; vol = -vol
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    with open(out, 'wb') as fh:
        fh.write(title.encode()[:80].ljust(80, b' ')); fh.write(struct.pack('<I', len(faces)))
        rec = np.zeros(len(faces), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        rec['n'] = nrm; rec['v'] = tri; fh.write(rec.tobytes())
    print(f'{title}: {vol / 1000:.2f} cm3, {len(faces)} triangles, {os.path.getsize(out) / 1e6:.1f} MB')
    return dict(us=us, vs=vs, zs=zs, sdf=sdf, hand=hand, screws=sc)

if __name__ == '__main__':
    import pickle
    res = {}
    for name, hand, side in (('he_main', 1, 'left'), ('he_remote', -1, 'right')):
        out = os.path.join(gen.ROOT, name, f'{name}_puck.stl')
        res[name] = build(hand, out, f'Tetra {side} mount puck')
    pickle.dump(res, open(os.path.join(gen.HERE, 'he_pucks.pkl'), 'wb'))
