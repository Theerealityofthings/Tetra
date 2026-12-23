#!/usr/bin/env python3
"""Flash (BOOT) button on the main board, added to the routed board in he_main.pkl.

A 3.9 x 3.0 x 2.0 mm SMD tact switch (XUNPU TS-1088-AR02016, LCSC C720477, a JLC basic part) on the bottom side, under the
top-right corner of the controller, facing the bottom plate. It joins BOOT0 to +3V3, so holding it while plugging in USB
starts the controller's built-in USB bootloader (the job the bridged test pads TP4/TP5 did; they stay as a fallback).
It is pressed through a 2 mm hole in the case's bottom plate with a toothpick or paper clip.

  +3V3 pad  -> short track into the +3V3 track that runs above it
  BOOT0 pad -> via -> top-layer track down the board's edge, past the test pads -> via on BOOT0's existing track by TP5

Land pattern: EasyEDA's SW-SMD_L3.9-W3.0-P4.45 (2 tabs, 4.45 mm apart, 4.8 mm across the tabs), pads 1.2 x 1.6 mm.
Run once after routing (it refuses to add the button twice): python3 he_bootbtn.py"""
import os, pickle
import gen

REF, AT = 'S1', (113.1, 11.6, 0.0)             # centre of the switch (board coordinates), pads along x
PITCH, PAD = 4.45, (1.2, 1.6)
BODY = (3.9, 3.0)
LCSC, VALUE = 'C720477', 'TS-1088-AR02016'

def footprint():
    pads = [dict(num=str(i + 1), kind='smd', shape='rect', at=(sx * PITCH / 2, 0.0), rot=0.0, size=PAD, drill=None, side='B')
            for i, sx in enumerate((-1, 1))]
    w, h = BODY[0] / 2, BODY[1] / 2
    return dict(name='SW_SMD_TS-1088_3.9x3.0mm', pads=pads,
                graphics=[('rect', 'B.SilkS', -w + 0.75, -h, w - 0.75, h)], texts=[], side='B', attr='smd', refpos=(0, 0))

def main():
    path = os.path.join(gen.HERE, 'he_main.pkl')
    d = pickle.load(open(path, 'rb')); b = d['board']
    if any(f[0] == REF for f in b.fps): raise SystemExit(f'{REF} is already on the board')
    nid = {n: i for i, n in enumerate(b.nets)}
    cx, cy, _ = AT
    lx, rx = cx - PITCH / 2, cx + PITCH / 2
    b.fps.append((REF, footprint(), AT, {'1': '+3V3', '2': 'BOOT0'}, VALUE, LCSC))
    v3, bt = nid['+3V3'], nid['BOOT0']
    B, F = 1, 0
    # +3V3: up into the +3V3 track's end at (111.8, 9.6)
    b.segs += [(lx, cy, lx, 10.525, B, v3), (lx, 10.525, 111.8, 9.6, B, v3)]
    # BOOT0: pad -> via -> top layer down the board edge -> via on the BOOT0 track that runs round TP4 to TP5
    v1, v2, ex = (rx, 10.2), (115.95, 20.85), 116.3
    b.segs += [(rx, cy, *v1, B, bt), (*v1, ex, v1[1] + (ex - v1[0]), F, bt), (ex, v1[1] + (ex - v1[0]), ex, 20.5, F, bt),
               (ex, 20.5, *v2, F, bt)]
    b.vias += [(*v1, bt), (*v2, bt)]
    pickle.dump(d, open(path, 'wb'))
    print(f'{REF} ({VALUE}, {LCSC}) added at {AT[:2]}: 6 track pieces, 2 vias')

if __name__ == '__main__':
    main()
