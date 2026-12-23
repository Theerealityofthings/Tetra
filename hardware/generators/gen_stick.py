#!/usr/bin/env python3
"""
Plug-in thumbstick module (stick_module/): a small board carrying the TMR stick (ALPS RKJXV / PS4 footprint),
its four supply jumpers and a 6-pin cable header. It plugs into J2 on typing_left with a straight 6-wire cable
(1-1 ... 6-6) and mounts on a tilted pad of the typing_left arm plate, Azeron-style, beyond the thumb row.

    python3 -c "import gen_stick; gen_stick.main()"
"""
import os, sys, pickle
import gen
from gen import (fp_stick, fp_jumper, fp_header, fp_hole, JUMPERS, write_pcb, write_sch, write_pro, write_tables, uid)
from layout import rrect_poly, MODULE_RECT, MODULE_HOLES

NAME = 'stick_module'
X0, X1, Y0, Y1 = MODULE_RECT       # outline 27 x 35.5 mm, stick at the origin; the narrow side (-x) faces the thumb keys
HOLES = MODULE_HOLES
JUMPER_ROW = 14.5
HEADER_AT = (13.5, 5.5, 90.0)
CABLE = ['+3V3', 'GND', 'JOY_X', 'JOY_Y', 'JOY_SW', 'GND']      # pin 6 = DET, grounded here
LABELS = ['3V3', 'GND', 'X', 'Y', 'SW', 'DET']

def outline():
    r = 2.0
    import math
    pts = []
    for cx, cy, a0 in ((X1 - r, Y0 + r, -90), (X1 - r, Y1 - r, 0), (X0 + r, Y1 - r, 90), (X0 + r, Y0 + r, 180)):
        for k in range(7):
            a = math.radians(a0 + 15 * k); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

class StickBoard:
    def __init__(self):
        self.h = {'side': 'L', 'outline': outline(), 'joy': True, 'title_at': (3.0, 21.6, 0, 'F.SilkS')}
        self.nets = ['']; self.fps = []; self.segs = []; self.vias = []
        sn = {'X2': 'JOY_X', 'Y2': 'JOY_Y', 'A': 'JOY_SW', 'D': 'GND'}
        for ref, pin, lx in JUMPERS: sn[pin] = f'STICK_{pin}'
        self.fps.append(('U2', fp_stick(), (0.0, 0.0, 0.0), sn, 'TMR stick (PS4-style)'))
        for ref, pin, lx in JUMPERS:
            self.fps.append((ref, fp_jumper(pin), (lx * 1.0, JUMPER_ROW, 0.0), {'1': '+3V3', '2': f'STICK_{pin}', '3': 'GND'}, f'{pin} supply select'))
        self.fps.append(('J2', fp_header('Stick_Cable_1x06_P2.54', LABELS, 'F.SilkS'), HEADER_AT,
                         {str(i + 1): n for i, n in enumerate(CABLE)}, 'Cable to typing_left J2'))
        for k, (hx, hy) in enumerate(HOLES):
            self.fps.append((f'H{k + 1}', fp_hole(), (hx, hy, 0.0), {}, 'M2'))
        for fpe in self.fps:
            for nn in fpe[3].values():
                if nn not in self.nets: self.nets.append(nn)
    def netid(self, n): return self.nets.index(n)
    pad_prims = gen.Board.pad_prims

def main():
    for seed in range(40):
        b = StickBoard()
        R, failed = gen.route_board(b, seed)
        print('seed', seed, 'failed', failed, 'segs', len(b.segs), 'vias', len(b.vias), flush=True)
        if not failed: break
    else:
        sys.exit('routing failed')
    d = os.path.join(gen.ROOT, NAME); os.makedirs(d, exist_ok=True)
    root = uid(NAME, 'root')
    sch = os.path.join(d, f'{NAME}.kicad_sch')
    su = write_sch(b, NAME, sch, root)
    s = open(sch).read()
    import re
    s = re.sub(r'\(text "stick_module:[^"]*"', '(text "stick_module: plug-in thumbstick for typing_left. J2 = 6-pin cable, wired 1-1 to typing_left J2: '
               '3V3, GND, X (GP26), Y (GP27), click (GP28), DET (grounded here, read on GP19). JP1-JP4 choose which end of each '
               'sensor gets 3V3 or GND: bridge them before first power-up."', s)
    open(sch, 'w').write(s)
    write_pcb(b, NAME, su, os.path.join(d, f'{NAME}.kicad_pcb'))
    write_pro(NAME, os.path.join(d, f'{NAME}.kicad_pro'))
    write_tables(d)
    pickle.dump({'board': b}, open(os.path.join(gen.HERE, f'{NAME}.pkl'), 'wb'))

if __name__ == '__main__':
    import gen_stick; gen_stick.main()
