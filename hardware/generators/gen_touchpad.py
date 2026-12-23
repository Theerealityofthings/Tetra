#!/usr/bin/env python3
"""
Touchpad (final): 280 x 140 mm mutual-capacitance pad for gaming, high-speed USB (Teensy 4.1).

Sizing: aim coaches' rule = a 180 deg turn in one swipe at the recommended 50 cm/360, with no acceleration:
25 cm of travel = 90 % of 280 mm. (Optional acceleration in firmware adds full 360s on top.)

Sensor ("bars and stripes", PCB-etched, under 1-2 mm glass or a matte film):
  TX: 40 vertical bars on the BOTTOM copper, 7.0 mm pitch, 6.4 mm wide (x = 0..280)
  RX: 16 horizontal stripes on the TOP copper, 8.75 mm pitch, 2.0 mm wide (y = 0..140)
Measurement: QTouch-style charge transfer, all 16 RX lines integrated in parallel while one TX bar is pulsed.
  RX j: stripe -> 1k -> YAj ; Cs (330 pF C0G) between YAj and YBj ; YAj, YBj on Teensy GPIOs
  TX: 5 x 74LVC138 (8 bars each) + a 74LVC138 chip selector: TXA0-2 pick the bar, SELA0-2 pick the chip,
      PULSE_N strobes the selected bar (all bars are always driven: idle high, pulsed low)
Front: copper only (flat, for the glass).  Back: all SMD parts in the band below the sensor and the strip to
its right (factory assembled, top-side SMD is on the FRONT band/strip, outside the glass), Teensy 4.1 on the back.

    python3 -c "import gen_touchpad; gen_touchpad.main()"
"""
import math, os, sys, pickle, copy, csv
import gen
from gen import Router, uid, f, fp_sexpr, sym_def, write_pro, write_tables, PCB_OFFSET
from layout import xf

NAME = 'touchpad'
W_S, H_S = 280.0, 140.0
N_TX, P_TX, BAR_W = 40, 7.0, 6.4
N_RX, P_RX, STRIPE_W = 16, 8.75, 2.0
TX_TAIL = 4.5                                   # bars run past the sensor's bottom edge to y = 144.5 (vias there)
RX_TAIL = 3.0                                   # stripes run past the right edge to x = 283
OUTLINE = [(-8, -8), (323, -8), (323, 171), (-8, 171)]       # 331 x 179 mm
TEENSY_AT = (310.0, 23.5)                       # on the back, chip facing out, USB at the top edge
R_TX_Y, DEC_Y = 147.5, 160.0
GND_BUS_Y, V33_BUS_Y = DEC_Y + 0.7, DEC_Y - 0.7   # back copper, under the driver chips' bodies
SEL_AT = (296.0, 160.0)
RX_R_X, RX_C_X = 288.0, 292.5
HOLES = [(-5.5, 30), (-5.5, 110), (70, -5.5), (210, -5.5), (56, 167.5), (168, 167.5), (310, 100), (310, 140)]
LCSC = {'100R': 'C17408', '1k': 'C17513', '330pF C0G': 'C1815', '100nF': 'C49678', '74LVC138': 'C6061'}

def bar_x(k): return P_TX / 2 + P_TX * k
def stripe_y(j): return P_RX / 2 + P_RX * j

# ------------------------------------------------------------------ footprints
def fp_sensor():
    pads = []
    for k in range(N_TX):
        pads.append(dict(num=f'TX{k}', kind='smd', shape='rect', at=(bar_x(k), (H_S + TX_TAIL) / 2),
                         size=(BAR_W, H_S + TX_TAIL), layer='B', cu_only=True, pin=f'TX{k}'))
    for j in range(N_RX):
        pads.append(dict(num=f'RX{j}', kind='smd', shape='rect', at=((W_S + RX_TAIL) / 2, stripe_y(j)),
                         size=(W_S + RX_TAIL, STRIPE_W), layer='F', cu_only=True, pin=f'RX{j}'))
    return {'name': 'TouchGrid_40x16', 'attr': 'smd board_only exclude_from_pos_files exclude_from_bom',
            'refpos': (W_S / 2, -6.0), 'valpos': (W_S / 2, -4.6), 'reflayer': 'F.Fab', 'pads': pads,
            'graphics': [], 'texts': []}

def fp_ring():
    """grounded guard ring on the top copper: left, top and bottom of the sensor (the RX tails leave on the right)"""
    P = lambda n, x0, y0, x1, y1: dict(num=n, kind='smd', shape='rect', at=((x0 + x1) / 2, (y0 + y1) / 2),
                                       size=(x1 - x0, y1 - y0), layer='F', cu_only=True, pin='GND')
    pads = [P('G1', -3.0, -3.0, -2.0, 142.5), P('G2', -3.0, -3.0, 282.0, -2.0), P('G3', -3.0, 141.5, 282.0, 142.5)]
    return {'name': 'GuardRing_Touchpad', 'attr': 'smd board_only exclude_from_pos_files exclude_from_bom',
            'refpos': (0, -6.5), 'valpos': (0, -7.5), 'reflayer': 'F.Fab', 'pads': pads, 'graphics': [], 'texts': []}

def fp_hole():
    return {'name': 'MountingHole_M2', 'attr': 'board_only exclude_from_pos_files exclude_from_bom', 'refpos': (0, -2.6),
            'valpos': (0, 2.6), 'reflayer': 'F.Fab',
            'pads': [dict(num='', kind='np', shape='circle', at=(0, 0), size=(2.2, 2.2), drill=2.2, keep=2.0)],
            'graphics': [], 'texts': []}

def fp_0805():
    pads = [dict(num=n, kind='smd', shape='rect', at=(x, 0), size=(1.0, 1.4), layer='F', pin=n)
            for n, x in (('1', -0.95), ('2', 0.95))]
    return {'name': 'RC_0805_Hand', 'attr': 'smd', 'refpos': (0, -1.6), 'valpos': (0, 1.6), 'reflayer': 'F.Fab',
            'pads': pads, 'graphics': [('rect', 'F.SilkS', -1.9, -1.0, 1.9, 1.0, 0.1)], 'texts': []}

PINS_138 = {1: 'A0', 2: 'A1', 3: 'A2', 4: 'E1', 5: 'E2', 6: 'E3', 7: 'Y7', 8: 'GND',
            9: 'Y6', 10: 'Y5', 11: 'Y4', 12: 'Y3', 13: 'Y2', 14: 'Y1', 15: 'Y0', 16: 'VCC'}

def fp_soic16():
    """SOIC-16 3.9 x 9.9 mm, 1.27 mm pitch (74LVC138AD,118, LCSC C6061)"""
    pads = []
    for i in range(1, 17):
        if i <= 8: x, y = -2.475, -4.445 + 1.27 * (i - 1)
        else: x, y = 2.475, 4.445 - 1.27 * (i - 9)
        pads.append(dict(num=str(i), kind='smd', shape='rect', at=(x, y), size=(1.95, 0.6), layer='F', pin=PINS_138[i]))
    return {'name': 'SOIC-16_3.9x9.9mm_P1.27mm', 'attr': 'smd', 'refpos': (0, -6.0), 'valpos': (0, 6.0), 'reflayer': 'F.Fab',
            'pads': pads, 'graphics': [('rect', 'F.SilkS', -0.9, -5.0, 0.9, 5.0, 0.12), ('rect', 'F.SilkS', -0.75, -4.75, -0.35, -4.35, 0.12)],
            'texts': []}

# Teensy 4.1 edge pins (pinout card, USB at the top, seen from its component side):
#   left  column, top to bottom: GND, 0..12, 3.3V, 24..32           (footprint pads 1..24)
#   right column, bottom to top: 33..41, GND, 13..23, 3.3V, GND, VIN  (footprint pads 25..48)
TEENSY_PADS = ['GND'] + [str(i) for i in range(13)] + ['3V3'] + [str(i) for i in range(24, 33)] + \
              [str(i) for i in range(33, 42)] + ['GND'] + [str(i) for i in range(13, 24)] + ['3V3', 'GND', 'VIN']

def fp_teensy_back():
    """Teensy 4.1 on the BACK of the board, its chip facing away (so seen from the front its columns swap)"""
    pads = []
    for k in range(1, 49):
        if k <= 24: x, y = 7.62, -29.21 + 2.54 * (k - 1)
        else: x, y = -7.62, 29.21 - 2.54 * (k - 25)
        pads.append(dict(num=str(k), kind='tht', shape='rect' if k == 1 else 'circle', at=(x, y), size=(1.6, 1.6),
                         drill=1.02, pin=TEENSY_PADS[k - 1]))
    tx = []
    for k in range(1, 49):
        x, y = pads[k - 1]['at']
        tx.append((TEENSY_PADS[k - 1], x + (-2.4 if x > 0 else 2.4), y, 0.8, 'B.SilkS'))
    tx += [('TEENSY 4.1 HERE', 0, -6.0, 1.2, 'B.SilkS'), ('CHIP FACES OUT', 0, -4.3, 1.0, 'B.SilkS'),
           ('USB', 0, -27.6, 1.0, 'B.SilkS')]
    return {'name': 'Teensy41_Back', 'attr': 'through_hole exclude_from_pos_files exclude_from_bom', 'refpos': (0, 2.0),
            'valpos': (0, 3.6), 'reflayer': 'B.SilkS', 'pads': pads,
            'graphics': [('rect', 'B.SilkS', -9.0, -30.6, 9.0, 30.6, 0.15)], 'texts': tx}

# ------------------------------------------------------------------ board
class TouchpadBoard:
    def __init__(self):
        self.h = {'side': 'L', 'outline': OUTLINE, 'joy': False, 'title_at': (140.0, -5.6, 0, 'F.SilkS')}
        self.nets = ['']; self.fps = []; self.segs = []; self.vias = []
        sn = {f'TX{k}': f'TX{k}_E' for k in range(N_TX)}
        sn.update({f'RX{j}': f'RX{j}_E' for j in range(N_RX)})
        self.fps.append(('S1', fp_sensor(), (0.0, 0.0, 0.0), sn, 'Touch grid 40 x 16'))
        self.fps.append(('GR1', fp_ring(), (0.0, 0.0, 0.0), {f'G{k}': 'GND' for k in range(1, 4)}, 'Guard ring'))
        # TX: series resistor at each bar's tail, decoders below
        for k in range(N_TX):
            self.fps.append((f'R{k + 1}', fp_0805(), (bar_x(k), R_TX_Y, 270.0), {'1': f'TX{k}_E', '2': f'TX{k}_D'}, '100R'))
        for c in range(N_TX // 8):
            cx = (bar_x(8 * c) + bar_x(8 * c + 7)) / 2
            nets = {'1': 'TXA0', '2': 'TXA1', '3': 'TXA2', '4': f'SEL{c}', '5': 'PULSE_N', '6': '+3V3', '8': 'GND', '16': '+3V3'}
            for m in range(8):
                pin = [p for p, n in PINS_138.items() if n == f'Y{m}'][0]
                nets[str(pin)] = f'TX{8 * c + m}_D'
            self.fps.append((f'U{c + 1}', fp_soic16(), (cx, DEC_Y, 90.0), nets, '74LVC138'))   # outputs face the resistors
            self.fps.append((f'C{c + 31}', fp_0805(), (cx - 7.6, DEC_Y, 270.0), {'1': '+3V3', '2': 'GND'}, '100nF'))
        nets = {'1': 'SELA0', '2': 'SELA1', '3': 'SELA2', '4': 'GND', '5': 'GND', '6': '+3V3', '8': 'GND', '16': '+3V3'}
        for m in range(N_TX // 8):
            pin = [p for p, n in PINS_138.items() if n == f'Y{m}'][0]
            nets[str(pin)] = f'SEL{m}'
        self.fps.append(('U6', fp_soic16(), (SEL_AT[0], SEL_AT[1], 90.0), nets, '74LVC138'))
        self.fps.append(('C36', fp_0805(), (SEL_AT[0] - 7.6, SEL_AT[1], 270.0), {'1': '+3V3', '2': 'GND'}, '100nF'))
        # RX: series resistor + integration capacitor at each stripe's tail
        for j in range(N_RX):
            y = stripe_y(j)
            self.fps.append((f'R{j + 51}', fp_0805(), (RX_R_X, y, 0.0), {'1': f'RX{j}_E', '2': f'YA{j}'}, '1k'))
            self.fps.append((f'C{j + 1}', fp_0805(), (RX_C_X, y, 0.0), {'1': f'YA{j}', '2': f'YB{j}'}, '330pF C0G'))
        for k, (hx, hy) in enumerate(HOLES):
            self.fps.append((f'H{k + 1}', fp_hole(), (hx, hy, 0.0), {}, 'M2'))
        # Teensy pins: RX pairs on the near (left) column top to bottom, then the far column; TX control last
        t = fp_teensy_back()
        gp = [(p['num'], p['pin'], TEENSY_AT[0] + p['at'][0], TEENSY_AT[1] + p['at'][1]) for p in t['pads']]
        usable = [g for g in gp if g[1].isdigit() and g[1] != '13']
        left = sorted([g for g in usable if g[2] < TEENSY_AT[0]], key=lambda g: g[3])
        right = sorted([g for g in usable if g[2] > TEENSY_AT[0]], key=lambda g: g[3])
        rx_nets = [n for j in range(N_RX) for n in (f'YA{j}', f'YB{j}')]
        ctrl = ['SELA2', 'SELA1', 'SELA0', 'PULSE_N', 'TXA2', 'TXA1', 'TXA0']
        pn = {}
        order = left + right
        for g, n in zip(order, rx_nets): pn[g[0]] = n
        rest = [g for g in order if g[0] not in pn]
        for g, n in zip(rest[-len(ctrl):], ctrl): pn[g[0]] = n
        for g in gp:
            if g[1] == 'GND': pn[g[0]] = 'GND'
        pn[[g[0] for g in gp if g[1] == '3V3'][0]] = '+3V3'
        self.teensy_map = {pn[g[0]]: g[1] for g in gp if g[0] in pn and g[1].isdigit()}
        self.fps.append(('U7', t, (TEENSY_AT[0], TEENSY_AT[1], 0.0), pn, 'Teensy 4.1'))
        for fpe in self.fps:
            for nn in fpe[3].values():
                if nn not in self.nets: self.nets.append(nn)
        # power: two buses on the back copper running under the driver chips' bodies; every power pin drops into
        # them through its own via (laid by hand, so the router never has to fight the signal fan-out for them)
        G, V = self.netid('GND'), self.netid('+3V3')
        self.segs.append((0.5, GND_BUS_Y, 300.8, GND_BUS_Y, 1, G))
        self.segs.append((0.5, V33_BUS_Y, 300.8, V33_BUS_Y, 1, V))
        def pad_at(ref, num):
            for r, fp, (fx, fy, a), nets, val in self.fps:
                if r == ref:
                    pd = [q for q in fp['pads'] if q['num'] == num][0]
                    return xf(fx, fy, a, *pd['at'])
        def drop(ref, num, net, bus_y):
            x, y = pad_at(ref, num)
            self.segs.append((round(x, 4), round(y, 4), round(x, 4), bus_y, 0, net))
            self.vias.append((round(x, 4), bus_y, net))
        for u in [f'U{c + 1}' for c in range(N_TX // 8)] + ['U6']:
            drop(u, '16', V, V33_BUS_Y); drop(u, '6', V, V33_BUS_Y); drop(u, '8', G, GND_BUS_Y)
        drop('U6', '4', G, GND_BUS_Y); drop('U6', '5', G, GND_BUS_Y)
        for cref in [f'C{31 + c}' for c in range(N_TX // 8 + 1)]:
            for num, net, by in (('1', V, V33_BUS_Y), ('2', G, GND_BUS_Y)):
                x, y = pad_at(cref, num)
                self.segs.append((round(x, 4), round(y, 4), round(x - 1.8, 4), by, 0, net))
                self.vias.append((round(x - 1.8, 4), by, net))

    def netid(self, n): return self.nets.index(n)
    pad_prims = gen.Board.pad_prims

class TouchpadRouter(Router):
    """no traces or vias inside the sensing area: only the electrodes' own tails are reachable"""
    def maps(self, net):
        free, viaok = super().maps(net)
        g = self.g
        x0 = int((-1.4 - g.x0) / gen.GRID); y0 = int((-1.4 - g.y0) / gen.GRID)
        x1 = int((W_S + 1.0 - g.x0) / gen.GRID); y1 = int((H_S + 1.0 - g.y0) / gen.GRID)
        free[:, y0:y1, x0:x1] = False
        viaok[y0:y1, x0:x1] = False
        return free, viaok

def route(board, seed=0):
    gen.Router = TouchpadRouter
    try:
        return gen.route_board(board, seed)
    finally:
        gen.Router = Router

def trim_stubs(b):
    """the router starts each electrode's trace at the electrode's centre: drop the part that runs over the
    electrode's own copper (it only duplicates it)"""
    rects = {}
    for p in fp_sensor()['pads']:
        (cx, cy), (w, h) = p['at'], p['size']
        rects[(p['num'], 0 if p['layer'] == 'F' else 1)] = (b.netid(f"{p['num']}_E"), cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    def inside(x, y, r, m=0.0): return r[1] + m - 1e-6 <= x <= r[3] - m + 1e-6 and r[2] + m - 1e-6 <= y <= r[4] - m + 1e-6
    out = []
    for x1, y1, x2, y2, l, n in b.segs:
        rr = [r for k, r in rects.items() if r[0] == n and k[1] == l]
        if rr and inside(x1, y1, rr[0]) and inside(x2, y2, rr[0]): continue
        for r in rr:
            for (ax, ay, bx, by, sw) in ((x1, y1, x2, y2, False), (x2, y2, x1, y1, True)):
                if inside(ax, ay, r) and not inside(bx, by, r):
                    t = 0.0
                    for i in range(1, 2001):
                        tt = i / 2000; px, py = ax + (bx - ax) * tt, ay + (by - ay) * tt
                        if not inside(px, py, r, 0.6): break
                        t = tt
                    nx, ny = round(ax + (bx - ax) * t, 4), round(ay + (by - ay) * t, 4)
                    if sw: x2, y2 = nx, ny
                    else: x1, y1 = nx, ny
        out.append((x1, y1, x2, y2, l, n))
    print('trimmed electrode stubs:', len(b.segs) - len(out), 'removed')
    b.segs = out

# ------------------------------------------------------------------ schematic
def symbols():
    d = {}
    sp = [(f'TX{k}', f'TX{k}', -12.7, 48.26 - 2.54 * k, 0) for k in range(N_TX)]
    sp += [(f'RX{j}', f'RX{j}', 12.7, 48.26 - 2.54 * j, 180) for j in range(N_RX)]
    d['TouchGrid40x16'] = ('TouchGrid40x16', sp, 10.16, 50.8, 'S')
    tp = []
    for k in range(1, 49):
        i = k - 1 if k <= 24 else 48 - k
        tp.append((str(k), TEENSY_PADS[k - 1], -15.24 if k <= 24 else 15.24, 29.21 - 2.54 * i, 0 if k <= 24 else 180))
    d['Teensy41'] = ('Teensy41', tp, 12.7, 31.75, 'U')
    dp = [(str(i), PINS_138[i], -10.16 if i <= 8 else 10.16, 8.89 - 2.54 * ((i - 1) if i <= 8 else (16 - i)), 0 if i <= 8 else 180) for i in range(1, 17)]
    d['74LVC138'] = ('74LVC138', dp, 7.62, 11.43, 'U')
    d['R'] = ('R', [('1', '1', -5.08, 0, 0), ('2', '2', 5.08, 0, 180)], 2.54, 1.27, 'R')
    d['C'] = ('C', [('1', '1', -5.08, 0, 0), ('2', '2', 5.08, 0, 180)], 2.54, 1.27, 'C')
    return d

def write_sch(b, path, root):
    defs = symbols()
    L = ['(kicad_sch', '  (version 20231120)', '  (generator "eeschema")', '  (generator_version "8.0")',
         f'  (uuid "{root}")', '  (paper "A2")', '  (lib_symbols']
    for dd in defs.values(): L.append(sym_def(*dd))
    L.append('  )')
    su = {}
    def place(ref, sname, X, Y, value, nets, fpname):
        u = uid(NAME, ref, 'sym'); su[ref] = u; d = defs[sname]
        L.append(f'  (symbol (lib_id "keeb:{sname}") (at {f(X)} {f(Y)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{u}")')
        L.append(f'    (property "Reference" "{ref}" (at {f(X)} {f(Y - d[3] - 2.54)} 0) (effects (font (size 1.27 1.27))))')
        L.append(f'    (property "Value" "{value}" (at {f(X)} {f(Y + d[3] + 2.54)} 0) (effects (font (size 1.27 1.27))))')
        L.append(f'    (property "Footprint" "keeb:{fpname}" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        L.append(f'    (property "Datasheet" "" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        L.append(f'    (property "Description" "" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        for p in d[1]: L.append(f'    (pin "{p[0]}" (uuid "{uid(NAME, ref, "pin", p[0])}"))')
        L.append(f'    (instances (project "{NAME}" (path "/{root}" (reference "{ref}") (unit 1))))')
        L.append('  )')
        for num, pn_, px, py, rot in d[1]:
            ex, ey = X + px, Y - py
            if num not in nets:
                L.append(f'  (no_connect (at {f(ex)} {f(ey)}) (uuid "{uid(NAME, ref, "nc", num)}"))'); continue
            L.append(f'  (label "{nets[num]}" (at {f(ex)} {f(ey)} {0 if rot == 180 else 180}) (effects (font (size 1.27 1.27)) (justify {"right" if rot == 0 else "left"} bottom)) (uuid "{uid(NAME, ref, "lbl", num)}"))')
    r = c = u = 0
    for ref, fp, at, nets, val in b.fps:
        if ref.startswith('H') or ref == 'GR1': continue
        if ref == 'S1': place(ref, 'TouchGrid40x16', 50.8, 101.6, val, nets, fp['name'])
        elif ref == 'U7': place(ref, 'Teensy41', 444.5, 101.6, val, nets, fp['name'])
        elif ref.startswith('U'):
            place(ref, '74LVC138', 127.0 + 45.72 * (u % 3), 60.96 + 38.1 * (u // 3), val, nets, fp['name']); u += 1
        elif ref.startswith('R'):
            place(ref, 'R', 266.7 + 30.48 * (r // 20), 25.4 + 7.62 * (r % 20), val, nets, fp['name']); r += 1
        elif ref.startswith('C'):
            place(ref, 'C', 386.08 - 30.48 * (c // 20) + 0 * c, 190.5 + 7.62 * (c % 20), val, nets, fp['name']); c += 1
    note = ('Touchpad 280 x 140 mm: 40 TX bars (bottom copper, 7 mm) x 16 RX stripes (top copper, 8.75 mm). '
            'Charge transfer: RX stripe -> 1k -> YA, Cs 330 pF C0G YA-YB, all 16 RX in parallel. '
            'TX: 5x 74LVC138 (TXA0-2 bar, chip via selector SELA0-2, PULSE_N strobe). Teensy 4.1 (480 Mbit USB) on the back.')
    L.append(f'  (text "{note}" (exclude_from_sim no) (at 30.48 400.05 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid(NAME, "note")}"))')
    L.append('  (sheet_instances (path "/" (page "1")))')
    L.append(')')
    open(path, 'w').write('\n'.join(L) + '\n')
    return su

def add_symbols_to_lib():
    p = os.path.join(gen.ROOT, 'lib', 'keeb.kicad_sym')
    s = open(p).read().rstrip()
    names = [n for n in symbols() if f'(symbol "{n}"' not in s]
    if not names: return
    extra = '\n'.join(sym_def(*symbols()[n]).replace('"keeb:', '"') for n in names)
    open(p, 'w').write(s[:-1] + extra + '\n)\n')

def write_jlc(b, d):
    ox, oy = PCB_OFFSET
    groups, rows, fpn = {}, [], {}
    for ref, fp, (x, y, a), nets, val in b.fps:
        if fp['name'] not in ('RC_0805_Hand', 'SOIC-16_3.9x9.9mm_P1.27mm'): continue
        groups.setdefault(val, []).append(ref); fpn[val] = '0805' if fp['name'] == 'RC_0805_Hand' else 'SOIC-16'
        rows.append([ref, f'{x + ox:.3f}mm', f'{-(y + oy):.3f}mm', 'Top', f'{a % 360:.0f}'])
    with open(os.path.join(d, 'jlc_bom.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for val, refs in groups.items(): w.writerow([val, ','.join(refs), fpn[val], LCSC[val]])
    with open(os.path.join(d, 'jlc_cpl.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']); w.writerows(rows)

def main():
    for seed in range(40):
        b = TouchpadBoard()
        R, failed = route(b, seed)
        print('seed', seed, 'failed', failed, len(failed), 'segs', len(b.segs), 'vias', len(b.vias), flush=True)
        if not failed: break
    else:
        sys.exit('routing failed')
    trim_stubs(b)
    join_bus(b)
    write_all(b)

def join_bus(b):
    """the hand-laid GND bus counts as 'already connected' while routing: tie it to the Teensy's GND explicitly"""
    gen.Router = TouchpadRouter
    try:
        R = TouchpadRouter(b)
    finally:
        gen.Router = Router
    net = b.netid('GND')
    start = [R.pad_items(r, n) + (0.05,) for r, n in (('GR1', 'G3'), ('GR1', 'G1'), ('U7', '1'), ('U7', '34'), ('U7', '47'))]
    goal = [((1,), 'cap', (x1, y1, x2, y2, 0.01), 0) for x1, y1, x2, y2, l_, n in b.segs[:1]]
    goal += [R.pad_items(f'U{c}', '8') + (0.05,) for c in range(1, 7)] + [R.pad_items(f'C{c}', '2') + (0.05,) for c in range(31, 37)]
    path = R.route(net, start, goal, l0=1.0, l1=1.0)
    assert path is not None, 'GND bus join failed'
    R.commit(net, path, None, None)
    print('GND bus joined:', len(path), 'steps')

def write_all(b):
    d = os.path.join(gen.ROOT, NAME); os.makedirs(d, exist_ok=True)
    root = uid(NAME, 'root')
    su = write_sch(b, os.path.join(d, f'{NAME}.kicad_sch'), root)
    gen.write_pcb(b, NAME, su, os.path.join(d, f'{NAME}.kicad_pcb'))
    write_pro(NAME, os.path.join(d, f'{NAME}.kicad_pro'))
    write_tables(d)
    for fp in [fp_sensor(), fp_ring(), fp_0805(), fp_soic16(), fp_teensy_back()]:
        s = fp_sexpr(fp, 'REF**', fp['name'], (0, 0, 0), {}, {}, None, embedded=False)
        open(os.path.join(gen.ROOT, 'lib', 'keeb.pretty', fp['name'] + '.kicad_mod'), 'w').write(s + '\n')
    write_jlc(b, d)
    add_symbols_to_lib()
    with open(os.path.join(d, 'teensy_pins.txt'), 'w') as fh:
        fh.write('net -> Teensy 4.1 pin\n' + '\n'.join(f'{n} -> {p}' for n, p in sorted(b.teensy_map.items())) + '\n')
    pickle.dump({'board': b}, open(os.path.join(gen.HERE, f'{NAME}.pkl'), 'wb'))
    print('teensy map:', b.teensy_map)

if __name__ == '__main__':
    import gen_touchpad; gen_touchpad.main()
