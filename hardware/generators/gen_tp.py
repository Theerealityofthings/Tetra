#!/usr/bin/env python3
"""
Trackpad Rev A test board (KiCad 8).

Purpose: measure how fast and how cleanly a PCB-etched mutual-capacitance grid
can be scanned by an RP2350 (Raspberry Pi Pico 2) using PIO, before building
the full Magic-Trackpad-size pad.

Sensor: 8 x 8 "bars and stripes" grid at 8 mm pitch (64 x 64 mm).
  TX bars   (rows)    - wide 7 mm bars on the bottom copper
  RX stripes (columns) - narrow stripes on the top copper (closest to the finger)
Measurement: QTouch-style charge transfer. Each RX stripe has its own capacitor
Cs between pins YA (stripe side) and YB, so all 8 columns integrate in parallel
while one TX row is pulsed.
  YA0..7 = GP0..GP7   (contiguous: one PIO "in" read samples all columns)
  YB0..7 = GP8..GP15  (contiguous: one PIO "out" write switches all Cs)
  TX0..7 = GP16..GP22, GP26
All passives are 0805 on the top side, easy to hand-solder and to swap values.
"""
import math, os, sys, pickle, copy
import gen
from gen import Router, uid, f, fp_sexpr, LAYERS, sym_def, write_pro, write_tables, fp_pico, PCB_OFFSET
from layout import xf

NAME = 'trackpad_revA'
PITCH = 8.0
N = 8
SENSE = N * PITCH                       # 64 mm
BAR_H = 7.0                             # TX bar height (1 mm gaps)
STRIPE_W = [1.0] * 4 + [2.0] * 4        # RX stripe widths: two widths on one board, to compare signal
TAB = 3.0                               # electrode tail beyond the sensor area, where routing attaches
PICO_AT = (83.0, 19.5)                  # under the board, chip facing away (BOOTSEL reachable), USB at the top edge
OUTLINE = [(-6, -6), (94, -6), (94, 84), (-6, 84)]   # 100 x 90 mm: fits the cheapest PCB price tier
HOLES = [(-4, -4), (-4, 81.5), (90, 81.5), (70.5, -4)]   # M2 mounting holes
RING_W = 1.0                            # grounded guard ring around the sensor
TX_PINS = ['GP16', 'GP17', 'GP18', 'GP19', 'GP20', 'GP21', 'GP22', 'GP26']

def fp_sensor():
    pads = []
    for i in range(N):      # TX bars, bottom copper, run past the right edge
        y = PITCH / 2 + PITCH * i
        pads.append(dict(num=f'TX{i}', kind='smd', shape='rect', at=((SENSE + TAB) / 2, y),
                         size=(SENSE + TAB, BAR_H), layer='B', cu_only=True, pin=f'TX{i}'))
    for j in range(N):      # RX stripes, top copper, run past the bottom edge
        x = PITCH / 2 + PITCH * j
        pads.append(dict(num=f'RX{j}', kind='smd', shape='rect', at=(x, (SENSE + TAB) / 2),
                         size=(STRIPE_W[j], SENSE + TAB), layer='F', cu_only=True, pin=f'RX{j}'))
    return {'name': 'TouchGrid_8x8_P8mm', 'attr': 'smd', 'refpos': (SENSE / 2, -2.5), 'valpos': (SENSE / 2, -1),
            'reflayer': 'F.SilkS', 'pads': pads,
            'graphics': [('rect', 'F.SilkS', -0.5, -0.5, SENSE + 0.5, SENSE + 0.5, 0.12)],
            'texts': []}

def fp_ring():
    """guard ring: U of top copper (left, top, right) + a bottom-copper strip under the RX tails"""
    a, b = -2.5, -2.5 + RING_W
    P = lambda n, x0, y0, x1, y1, lay: dict(num=n, kind='smd', shape='rect', at=((x0 + x1) / 2, (y0 + y1) / 2),
                                            size=(x1 - x0, y1 - y0), layer=lay, cu_only=True, pin='GND')
    pads = [P('G1', a, a, b, 65.5, 'F'), P('G2', a, a, 66.5, b, 'F'), P('G3', 65.5, a, 66.5, 65.5, 'F'),
            P('G4', a, 65.0, 66.5, 66.0, 'B')]
    return {'name': 'GuardRing_TouchGrid', 'attr': 'smd board_only exclude_from_pos_files exclude_from_bom', 'refpos': (0, -4.5), 'valpos': (0, -5.5), 'reflayer': 'F.Fab',
            'pads': pads, 'graphics': [], 'texts': []}

def fp_hole():
    return {'name': 'MountingHole_M2', 'attr': 'board_only exclude_from_pos_files exclude_from_bom', 'refpos': (0, -2.2), 'valpos': (0, 2.2), 'reflayer': 'F.Fab',
            'pads': [dict(num='', kind='np', shape='circle', at=(0, 0), size=(2.2, 2.2), drill=2.2)],
            'graphics': [], 'texts': []}

def fp_0805(ref_layer='F.SilkS'):
    pads = [dict(num=n, kind='smd', shape='rect', at=(x, 0), size=(1.0, 1.4), layer='F', pin=n)
            for n, x in (('1', -0.95), ('2', 0.95))]
    return {'name': 'RC_0805_Hand', 'attr': 'smd', 'refpos': (0, -1.6), 'valpos': (0, 1.6), 'reflayer': 'F.Fab',
            'pads': pads, 'graphics': [('rect', 'F.SilkS', -1.9, -1.0, 1.9, 1.0, 0.1)], 'texts': []}

def fp_pico_top():
    p = copy.deepcopy(fp_pico(False))
    p['name'] = 'RPi_Pico2_TH_Top'
    p['reflayer'] = 'F.SilkS'
    p['graphics'] = [(k, l.replace('B.', 'F.'), *r) for k, l, *r in p['graphics']]
    p['texts'] = [(t, x, y, s, l.replace('B.', 'F.')) for t, x, y, s, l in p['texts'] if 'PICO HERE' not in t]
    return p

class TPBoard:
    def __init__(self):
        self.h = {'side': 'L', 'outline': OUTLINE, 'zone': None, 'joy': False}
        self.nets = ['']
        self.fps = []
        self.segs = []
        self.vias = []
        sn = {f'TX{i}': f'TX{i}_E' for i in range(N)}
        sn.update({f'RX{j}': f'RX{j}_E' for j in range(N)})
        self.fps.append(('S1', fp_sensor(), (0.0, 0.0, 0.0), sn, 'Touch grid 8x8'))
        for i in range(N):      # TX series resistors, right of the bars
            self.fps.append((f'R{i + 1}', fp_0805(), (SENSE + TAB + 2.5, PITCH / 2 + PITCH * i, 0.0),
                             {'1': f'TX{i}_E', '2': f'TX{i}'}, '100R'))
        for j in range(N):      # RX series resistors and integration caps, below the stripes
            x = PITCH / 2 + PITCH * j
            self.fps.append((f'R{j + 11}', fp_0805(), (x, SENSE + TAB + 2.5, 90.0),
                             {'2': f'RX{j}_E', '1': f'YA{j}'}, '1k'))
            self.fps.append((f'C{j + 1}', fp_0805(), (x + 3.2, SENSE + TAB + 7.0, 90.0),
                             {'2': f'YA{j}', '1': f'YB{j}'}, '4.7nF'))
        self.fps.append(('GR1', fp_ring(), (0.0, 0.0, 0.0), {f'G{k}': 'GND' for k in range(1, 5)}, 'Guard ring'))
        for k, (hx, hy) in enumerate(HOLES):
            self.fps.append((f'H{k + 1}', fp_hole(), (hx, hy, 0.0), {}, 'M2'))
        pico = copy.deepcopy(fp_pico(True))
        pn = {}
        for p in pico['pads']:
            n = p['pin']
            if n.startswith('GP'):
                k = int(n[2:])
                if k < 8: pn[p['num']] = f'YA{k}'
                elif k < 16: pn[p['num']] = f'YB{k - 8}'
                elif n in TX_PINS: pn[p['num']] = f'TX{TX_PINS.index(n)}'
            elif n == 'GND' and p['num'] in ('3', '38'):
                pn[p['num']] = 'GND'
        self.fps.append(('U1', pico, (PICO_AT[0], PICO_AT[1], 0.0), pn, 'Raspberry Pi Pico 2'))
        self.pico_name = pico['name']
        for fpe in self.fps:
            for nn in fpe[3].values():
                if nn not in self.nets: self.nets.append(nn)

    def netid(self, n): return self.nets.index(n)

    pad_prims = gen.Board.pad_prims

class TPRouter(Router):
    """keeps every trace out of the sensing area (only the electrodes' own tails are reachable)"""
    def maps(self, net):
        free, viaok = super().maps(net)
        g = self.g
        x0 = int((-1.2 - g.x0) / gen.GRID); y0 = int((-1.2 - g.y0) / gen.GRID)
        x1 = int((SENSE + 0.9 - g.x0) / gen.GRID); y1 = int((SENSE + 0.9 - g.y0) / gen.GRID)
        free[:, y0:y1, x0:x1] = False
        viaok[y0:y1, x0:x1] = False
        return free, viaok

def route(board, seed=0):
    gen.Router = TPRouter               # route_board instantiates gen.Router
    try:
        return gen.route_board(board, seed)
    finally:
        gen.Router = Router

def tp_symbols():
    defs = {}
    pins = []
    for num, x, y, n in gen.pico_pads(False):
        i = (int(num) - 1) if int(num) <= 20 else (40 - int(num))
        pins.append((num, n, -12.7 if x < 0 else 12.7, 24.13 - 2.54 * i, 0 if x < 0 else 180))
    defs['Pico'] = ('Pico', pins, 10.16, 26.67, 'U')
    sp = [(f'TX{i}', f'TX{i}', -10.16, 19.05 - 2.54 * i, 0) for i in range(N)]
    sp += [(f'RX{j}', f'RX{j}', 10.16, 19.05 - 2.54 * j, 180) for j in range(N)]
    defs['TouchGrid'] = ('TouchGrid', sp, 7.62, 21.59, 'S')
    defs['R'] = ('R', [('1', '1', -5.08, 0, 0), ('2', '2', 5.08, 0, 180)], 2.54, 1.27, 'R')
    defs['C'] = ('C', [('1', '1', -5.08, 0, 0), ('2', '2', 5.08, 0, 180)], 2.54, 1.27, 'C')
    return defs

def add_symbols_to_lib():
    p = os.path.join(gen.ROOT, 'lib', 'keeb.kicad_sym')
    s = open(p).read().rstrip()
    assert s.endswith(')')
    extra = '\n'.join(sym_def(*d).replace('"keeb:', '"') for d in tp_symbols().values())
    open(p, 'w').write(s[:-1] + extra + '\n)\n')

def write_sch(b, path, root):
    defs = tp_symbols()
    L = ['(kicad_sch', '  (version 20231120)', '  (generator "eeschema")', '  (generator_version "8.0")',
         f'  (uuid "{root}")', '  (paper "A3")', '  (lib_symbols']
    for d in defs.values(): L.append(sym_def(*d))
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
        for num, pn, px, py, rot in d[1]:
            ex, ey = X + px, Y - py
            if num not in nets:
                L.append(f'  (no_connect (at {f(ex)} {f(ey)}) (uuid "{uid(NAME, ref, "nc", num)}"))'); continue
            L.append(f'  (label "{nets[num]}" (at {f(ex)} {f(ey)} {0 if rot == 180 else 180}) (effects (font (size 1.27 1.27)) (justify {"right" if rot == 0 else "left"} bottom)) (uuid "{uid(NAME, ref, "lbl", num)}"))')
    r = c = 0
    for ref, fp, at, nets, val in b.fps:
        if ref.startswith('H') or ref == 'GR1': continue
        if ref == 'S1': place(ref, 'TouchGrid', 50.8, 76.2, val, nets, fp['name'])
        elif ref == 'U1': place(ref, 'Pico', 304.8, 76.2, val, nets, fp['name'])
        elif ref.startswith('R'):
            place(ref, 'R', 101.6 + 35.56 * (r // 8), 40.64 + 10.16 * (r % 8), val, nets, fp['name']); r += 1
        elif ref.startswith('C'):
            place(ref, 'C', 172.72, 40.64 + 10.16 * c, val, nets, fp['name']); c += 1
    note = ('Rev A trackpad test: 8x8 mutual-capacitance grid, QTouch-style charge transfer. '
            'YA = GP0-7, YB = GP8-15, TX = GP16-22 + GP26. Start with Cs = 4.7 nF, Rs = 1k, TX R = 100R.')
    L.append(f'  (text "{note}" (exclude_from_sim no) (at 30.48 180.34 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid(NAME, "note")}"))')
    L.append('  (sheet_instances (path "/" (page "1")))')
    L.append(')')
    open(path, 'w').write('\n'.join(L) + '\n')
    return su

def main():
    for seed in range(40):
        b = TPBoard()
        R, failed = route(b, seed)
        print('seed', seed, 'failed', failed, 'segs', len(b.segs), 'vias', len(b.vias), flush=True)
        if not failed: break
    else:
        sys.exit('routing failed')
    # drop the stubs the router adds from an electrode's centre: they only duplicate the electrode's own copper
    rects = {}
    for p in fp_sensor()['pads']:
        (cx, cy), (w, h) = p['at'], p['size']
        rects[(p['num'], 0 if p['layer'] == 'F' else 1)] = (b.netid(f"{p['num']}_E"), cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    def inside(x, y, r): return r[1] - 1e-6 <= x <= r[3] + 1e-6 and r[2] - 1e-6 <= y <= r[4] + 1e-6
    keep = []
    for sg in b.segs:
        x1, y1, x2, y2, l, n = sg
        if any(r[0] == n and k[1] == l and inside(x1, y1, r) and inside(x2, y2, r) for k, r in rects.items()):
            continue
        keep.append(sg)
    # shorten stubs that start at an electrode's centre and leave through its tail
    out = []
    for x1, y1, x2, y2, l, n in keep:
        for k, r in rects.items():
            if r[0] == n and k[1] == l and inside(x1, y1, r) and not inside(x2, y2, r):
                t = 0.0
                for i in range(1, 1001):
                    tt = i / 1000; px, py = x1 + (x2 - x1) * tt, y1 + (y2 - y1) * tt
                    if not inside(px, py, (0, r[1] + 0.6, r[2] + 0.6, r[3] - 0.6, r[4] - 0.6)): break
                    t = tt
                x1, y1 = round(x1 + (x2 - x1) * t, 4), round(y1 + (y2 - y1) * t, 4)
        out.append((x1, y1, x2, y2, l, n))
    keep = out
    print('dropped', len(b.segs) - len(keep), 'redundant electrode stubs')
    b.segs = keep
    d = os.path.join(gen.ROOT, NAME); os.makedirs(d, exist_ok=True)
    root = uid(NAME, 'root')
    su = write_sch(b, os.path.join(d, f'{NAME}.kicad_sch'), root)
    write_pcb_tp(b, su, os.path.join(d, f'{NAME}.kicad_pcb'))
    write_pro(NAME, os.path.join(d, f'{NAME}.kicad_pro'))
    write_tables(d)
    for fp in [fp_sensor(), fp_0805(), fp_ring(), fp_hole()]:
        s = fp_sexpr(fp, 'REF**', fp['name'], (0, 0, 0), {}, {}, None, embedded=False)
        open(os.path.join(gen.ROOT, 'lib', 'keeb.pretty', fp['name'] + '.kicad_mod'), 'w').write(s + '\n')
    write_jlc(b, d)
    add_symbols_to_lib()
    pickle.dump({'board': b}, open(os.path.join(gen.HERE, f'{NAME}.pkl'), 'wb'))

LCSC = {'100R': 'C17408', '1k': 'C17513', '4.7nF': 'C1744'}   # all JLC "Basic" parts (no extra loading fee)

def write_jlc(b, d):
    """JLCPCB assembly files: BOM and placement (CPL) for the top-side 0805 parts"""
    import csv
    ox, oy = PCB_OFFSET
    groups = {}
    rows = []
    for ref, fp, (x, y, a), nets, val in b.fps:
        if fp['name'] != 'RC_0805_Hand': continue
        groups.setdefault(val, []).append(ref)
        rows.append([ref, f'{x + ox:.3f}mm', f'{-(y + oy):.3f}mm', 'Top', f'{a % 360:.0f}'])
    with open(os.path.join(d, 'jlc_bom.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for val, refs in groups.items():
            w.writerow([val, ','.join(refs), '0805', LCSC[val]])
    with open(os.path.join(d, 'jlc_cpl.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        w.writerows(rows)

def write_pcb_tp(b, su, path):
    gen.write_pcb(b, NAME, su, path)
    t = open(path).read()
    ox, oy = PCB_OFFSET
    extra = (f'  (gr_text "TOUCHPAD REV A  8x8 @ 8mm  cols 0-3: 1mm stripes, 4-7: 2mm" (at {f(32 + ox)} {f(80.5 + oy)} 0) '
             f'(layer "F.SilkS") (uuid "{uid(NAME, "t1")}") (effects (font (size 1.2 1.2) (thickness 0.15))))\n')
    t = t.rstrip(); assert t.endswith(')'); t = t[:-1] + extra + ')\n'
    open(path, 'w').write(t)

if __name__ == '__main__':
    import gen_tp      # so the pickled board refers to gen_tp.TPBoard
    gen_tp.main()
