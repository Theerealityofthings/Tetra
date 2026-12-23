#!/usr/bin/env python3
"""
Minimal split keyboard PCB generator (KiCad 8 format).

Per half: 17 Kailh Choc v1 hot-swap keys on splayed, column-staggered columns
(4 finger columns x 3, a 2-key inner alt column beside the index, and a 3-key
thumb arc). Every key has its own GPIO on a Raspberry Pi Pico mounted
underneath (direct pins, no matrix, no diodes). The halves link over
full-duplex serial through a 4-pin header (VSYS, GND, TX, RX).

Variants:  typing_left, typing_right, gaming_left (= typing_left plus an
analog thumbstick in place of the 3 thumb keys).

Layout parameters live in layout.py.  Run:  python3 gen.py  then  python3 check.py
"""
import ctypes, json, math, os, uuid, sys
import numpy as np
from layout import (xf, rrect_poly, keys_left, bodies, overlaps, stick_area, key_back, PICO, LINK, STICK, PORT, MIRROR_X, GAMING_THUMBS)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

TRACE_W, CLEAR, HOLE_CLEAR, EDGE_CLEAR = 0.25, 0.2, 0.25, 0.3
VIA_D, VIA_DRILL = 0.6, 0.3
GRID = 0.25
CONCAVE_R, CONVEX_R = 9.0, 3.0           # outline smoothing radii (mm)

def uid(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'kb3/' + '/'.join(map(str, parts))))

# ---- Raspberry Pi Pico pinout (component side, USB up)
PICO_LEFT = ['GP0', 'GP1', 'GND', 'GP2', 'GP3', 'GP4', 'GP5', 'GND', 'GP6', 'GP7', 'GP8', 'GP9',
             'GND', 'GP10', 'GP11', 'GP12', 'GP13', 'GND', 'GP14', 'GP15']          # pins 1..20
PICO_RIGHT = ['VBUS', 'VSYS', 'GND', '3V3_EN', '3V3', 'ADC_VREF', 'GP28', 'AGND', 'GP27', 'GP26',
              'RUN', 'GP22', 'GND', 'GP21', 'GP20', 'GP19', 'GP18', 'GND', 'GP17', 'GP16']  # pins 40..21
GND_USED = {'3', '38'}        # the Pico ties all its GND pins together; two are enough
def pico_pads(underside=False):
    """underside=True: Pico under the keyboard, component side facing away -> seen mirrored from the top"""
    m = -1 if underside else 1
    pads = []
    for i, n in enumerate(PICO_LEFT):
        pads.append((str(i + 1), -8.89 * m, -24.13 + 2.54 * i, n))
    for i, n in enumerate(PICO_RIGHT):
        pads.append((str(40 - i), 8.89 * m, -24.13 + 2.54 * i, n))
    return pads

def fp_choc():
    return {
        'name': 'Choc_V1_Hotswap', 'attr': 'smd', 'refpos': (0, 3.5), 'valpos': (0, 5.5), 'reflayer': 'F.Fab',
        'pads': [
            dict(num='', kind='np', shape='circle', at=(0, 0), size=(3.429, 3.429), drill=3.429),
            dict(num='', kind='np', shape='circle', at=(5.5, 0), size=(1.7018, 1.7018), drill=1.7018),
            dict(num='', kind='np', shape='circle', at=(-5.5, 0), size=(1.7018, 1.7018), drill=1.7018),
            dict(num='', kind='np', shape='circle', at=(0, -5.95), size=(3.0, 3.0), drill=3.0),
            dict(num='', kind='np', shape='circle', at=(5, -3.75), size=(3.0, 3.0), drill=3.0),
            dict(num='1', kind='smd', shape='rect', at=(8.275, -3.75), size=(2.6, 2.6)),
            dict(num='2', kind='smd', shape='rect', at=(-3.275, -5.95), size=(2.6, 2.6)),
        ],
        'graphics': [('rect', 'Dwgs.User', -8.25, -8.25, 8.25, 8.25, 0.1),     # CFX 16.5 x 16.5 mm keycap
                     ('rect', 'F.CrtYd', -7.5, -7.5, 7.5, 7.5, 0.05)],
        'texts': [],
    }

def fp_hole():
    """M2 mounting hole (non-plated); 'keep' widens the router keep-out to the screw head / standoff"""
    return {'name': 'MountingHole_M2', 'attr': 'board_only exclude_from_pos_files exclude_from_bom', 'refpos': (0, -2.6), 'valpos': (0, 2.6), 'reflayer': 'F.Fab',
            'pads': [dict(num='', kind='np', shape='circle', at=(0, 0), size=(2.2, 2.2), drill=2.2, keep=2.0)],
            'graphics': [], 'texts': []}

def fp_pico(mirror):
    pads = [dict(num=num, kind='tht', shape='rect' if num == '1' else 'circle', at=(x, y), size=(1.7, 1.7),
                 drill=1.0, pin=n) for num, x, y, n in pico_pads(mirror)]
    msg = 'CHIP FACES OUT' if mirror else 'CHIP FACES PCB'
    texts = [('USB', 0, -23.3, 1.0, 'B.SilkS'), (msg, 0, 0, 1.0, 'B.SilkS')]
    for num, x, y, n in pico_pads(mirror):
        texts.append((n, x + (4.7 if x < 0 else -4.7), y, 0.8, 'B.SilkS'))
    return {'name': 'RPi_Pico_TH_Under_' + ('ChipDown' if mirror else 'ChipUp'), 'attr': 'through_hole', 'refpos': (0, 3), 'valpos': (0, 27),
            'reflayer': 'B.SilkS', 'pads': pads,
            'graphics': [('rect', 'B.SilkS', -10.5, -24.7, 10.5, 25.5, 0.12),
                         ('rect', 'B.CrtYd', -10.75, -25.75, 10.75, 25.75, 0.05),
                         ('rect', 'B.SilkS', -4, -24.7, 4, -22.5, 0.12)],
            'texts': texts}

def fp_header(name, labels, silk):
    n = len(labels); x0 = -(n - 1) * 1.27
    pads = [dict(num=str(i + 1), kind='tht', shape='rect' if i == 0 else 'circle',
                 at=(x0 + 2.54 * i, 0), size=(1.7, 1.7), drill=1.0, pin=labels[i]) for i in range(n)]
    texts = [(labels[i], x0 + 2.54 * i, 2.3 + 1.1 * (i % 2), 0.8, silk) for i in range(n)]
    hw = n * 1.27 + 0.03
    crt = 'B.CrtYd' if silk.startswith('B') else 'F.CrtYd'
    return {'name': name, 'attr': 'through_hole', 'refpos': (0, -2.4), 'valpos': (0, 3.6), 'reflayer': silk,
            'pads': pads,
            'graphics': [('rect', silk, -hw, -1.3, hw, 1.3, 0.12),
                         ('rect', crt, -hw - 0.25, -1.55, hw + 0.25, 1.55, 0.05)],
            'texts': texts}

LINK_LABELS = {'L': ['VSYS', 'GND', 'TX', 'RX'], 'R': ['VSYS', 'GND', 'RX', 'TX']}
PORT_LABELS = ['3V3', 'GND', 'X', 'Y', 'SW', 'DET']      # stick module port (DET is grounded on the module)

def fp_stick():
    """ALPS RKJXV1224005 analog stick footprint (same pin layout as PS4-style Hall/TMR replacement sticks).
    X1-X3 / Y1-Y3: the two axis sensors (X2, Y2 = outputs). A-D: centre-press switch (A and D are diagonal,
    so they are never an internally joined pair). Unnamed pads: metal frame legs."""
    P = lambda num, x, y, s, d: dict(num=num, kind='tht', shape='circle', at=(x, y), size=(s, s), drill=d, pin=num)
    pads = [P('', -4.3, 0, 2.35, 1.6), P('', 4.3, 0, 2.35, 1.6)]
    pads += [P('', sx * 6.325, sy * 5, 2.25, 1.5) for sx in (-1, 1) for sy in (-1, 1)]
    pads += [P('X1', 2.5, -8.73, 1.6, 1.0), P('X2', 0, -8.73, 1.6, 1.0), P('X3', -2.5, -8.73, 1.6, 1.0),
             P('Y1', 8.73, 2.5, 1.6, 1.0), P('Y2', 8.73, 0, 1.6, 1.0), P('Y3', 8.73, -2.5, 1.6, 1.0),
             P('A', -3.25, 5.75, 1.8, 1.2), P('B', -3.25, 10.25, 1.8, 1.2),
             P('C', 3.25, 5.75, 1.8, 1.2), P('D', 3.25, 10.25, 1.8, 1.2)]
    return {'name': 'ALPS_RKJXV1224005_TMR_Stick', 'attr': 'through_hole', 'refpos': (-9.5, -9.5), 'valpos': (0, 13),
            'reflayer': 'F.Fab', 'pads': pads,
            'graphics': [('rect', 'F.SilkS', -7.8, -6.8, 7.8, 6.8, 0.12),
                         ('rect', 'F.CrtYd', -7.9, -9.8, 9.8, 11.4, 0.05)],
            'texts': [('X', 0, -10.4, 0.8, 'F.SilkS'), ('Y', 10.4, 0, 0.8, 'F.SilkS')]}

def fp_jumper(label):
    """3-pad solder jumper on the back: bridge the centre to 3V3 or to GND"""
    pads = [dict(num=n, kind='smd', shape='rect', at=(x, 0), size=(1.0, 1.5), pin=n)
            for n, x in (('1', -1.3), ('2', 0), ('3', 1.3))]
    return {'name': 'SolderJumper_3_Back', 'attr': 'smd', 'refpos': (0, -1.9), 'valpos': (0, 2.5),
            'reflayer': 'B.Fab', 'pads': pads, 'graphics': [],
            'texts': [('V', -1.3, 1.9, 0.8, 'B.SilkS'), ('G', 1.3, 1.9, 0.8, 'B.SilkS'),     # V = 3V3, G = GND
                      (label, 0, -1.9, 0.8, 'B.SilkS')]}

JUMPERS = [('JP1', 'X1', -6.0), ('JP2', 'X3', -2.0), ('JP3', 'Y1', 2.0), ('JP4', 'Y3', 6.0)]
JUMPER_Y = 14.6   # local y below the stick (inside the stick area)

def smooth_outline(polys, res=0.1):
    """union of convex polygons -> closing (concave fillets) -> opening (convex rounding) -> polygon"""
    import cv2
    from scipy import ndimage
    import contourpy
    xs = [p[0] for poly in polys for p in poly]; ys = [p[1] for poly in polys for p in poly]
    pad = CONCAVE_R + 3
    x0, y0 = min(xs) - pad, min(ys) - pad
    W = int((max(xs) + pad - x0) / res) + 1; H = int((max(ys) + pad - y0) / res) + 1
    m = np.zeros((H, W), np.uint8)
    for poly in polys:
        pts = np.array([[(x - x0) / res, (y - y0) / res] for x, y in poly]) * 16
        cv2.fillPoly(m, [np.round(pts).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
    m = m.astype(bool)
    R, r = CONCAVE_R / res, CONVEX_R / res
    m = ndimage.distance_transform_edt(~m) <= R            # dilate
    m = ndimage.distance_transform_edt(m) > R              # erode  -> closing
    m = ndimage.distance_transform_edt(m) > r              # erode
    m = ndimage.distance_transform_edt(~m) <= r            # dilate -> opening
    m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m)
    if n > 1:
        sizes = ndimage.sum(m, lab, range(1, n + 1)); m = lab == (1 + int(np.argmax(sizes)))
    gen = contourpy.contour_generator(z=m.astype(float))
    lines = gen.lines(0.5)
    line = max(lines, key=len)
    pts = [(x0 + p[0] * res, y0 + p[1] * res) for p in line]
    if pts[0] == pts[-1]: pts = pts[:-1]
    pts = rdp(pts, 0.04)
    # clockwise/ccw does not matter for KiCad
    return pts

def rdp(pts, eps):
    def rec(a, b):
        ax, ay = pts[a]; bx, by = pts[b]; L = math.hypot(bx - ax, by - ay) or 1e-9
        best, bi = 0, None
        for i in range(a + 1, b):
            d = abs((bx - ax) * (ay - pts[i][1]) - (ax - pts[i][0]) * (by - ay)) / L
            if d > best: best, bi = d, i
        if best > eps: return rec(a, bi)[:-1] + rec(bi, b)
        return [pts[a], pts[b]]
    n = len(pts); mid = n // 2
    return rec(0, mid)[:-1] + rec(mid, n - 1)[:-1]

def _rect_dist(px, py, poly):
    """distance from a point to a convex polygon (0 inside)"""
    from matplotlib.path import Path
    if Path(poly).contains_point((px, py)): return 0.0
    d = 1e9
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        vx, vy = bx - ax, by - ay; t = max(0, min(1, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)))
        d = min(d, math.hypot(px - ax - t * vx, py - ay - t * vy))
    return d

HOLE_EDGE = 3.0      # hole centre to board edge (M2 head / standoff radius 1.9 + 1.1 mm)
HOLE_BACK = 2.7      # standoff (r 1.9) to anything on the back: sockets, switch pins, Pico, link header
HOLE_FRONT = 2.3     # M2 screw head (r 1.9) to a switch housing (15 x 15 mm)

def find_mount_holes(outline, keys, pico, link, stick, port=None, n=3):
    """M2 mounting holes inside the existing outline (no extra board area): the n spots, clear of everything,
    that span the largest area so the board sits stiffly on its arm plate"""
    from matplotlib.path import Path
    import itertools
    ol = Path(outline)
    backs = [key_back(k) for k in keys] + [rrect_poly(pico[0], pico[1], 10.5, 25.5, 0), rrect_poly(link[0], link[1], 5.4, 1.6, 0)]
    fronts = [rrect_poly(k[1], k[2], 7.5, 7.5, k[3]) for k in keys]
    if stick: backs.append(stick_area(stick))
    if port: backs.append(rrect_poly(port[0], port[1], 7.9, 1.6, port[2]))
    xs = [p[0] for p in outline]; ys = [p[1] for p in outline]
    cand = []
    for gx in np.arange(min(xs), max(xs), 0.5):
        for gy in np.arange(min(ys), max(ys), 0.5):
            if not ol.contains_point((gx, gy)): continue
            if edge_dist(gx, gy, outline) < HOLE_EDGE: continue
            if any(_rect_dist(gx, gy, b) < HOLE_BACK for b in backs): continue
            if any(_rect_dist(gx, gy, b) < HOLE_FRONT for b in fronts): continue
            cand.append((float(gx), float(gy)))
    if len(cand) < n: sys.exit(f'only {len(cand)} mounting-hole spots')
    # thin the candidates to a 2 mm lattice, then pick the largest-area triangle
    thin = {}
    for c in cand: thin.setdefault((round(c[0] / 2), round(c[1] / 2)), c)
    pts = list(thin.values())
    def area(t):
        (a, b), (c, d), (e, f2) = t
        return abs((c - a) * (f2 - b) - (e - a) * (d - b)) / 2
    best = max(itertools.combinations(pts, 3), key=area)
    return [tuple(round(v, 2) for v in p) for p in best]

def edge_dist(px, py, poly):
    d = 1e9
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy or 1e-12
        t = max(0, min(1, ((px - ax) * vx + (py - ay) * vy) / L2))
        d = min(d, math.hypot(px - ax - t * vx, py - ay - t * vy))
    return d

def build_half(side, variant):
    joy = variant == 'gaming'
    keys = keys_left()
    if joy:                                   # Azeron-style: stick at the thumb's rest, T0/T2 flank it
        keys = [k for k in keys if not k[0].startswith('T')] + list(GAMING_THUMBS)
    pico, link, stick = PICO, LINK, STICK
    if side == 'R':
        keys = [(n, MIRROR_X - x, y, -a) for n, x, y, a in keys]
        pico, link = (MIRROR_X - pico[0], pico[1]), (MIRROR_X - link[0], link[1])
        stick = ((MIRROR_X - stick[0][0], stick[0][1]), -stick[1])
    port = PORT if (side == 'L' and not joy) else None      # typing_left: plug-in stick module
    bad = overlaps(bodies(keys, pico, link, stick if joy else None, port))
    if bad: sys.exit(f'layout overlap: {bad}')
    # outline: key areas (incl. hot-swap pad overhang), Pico, link header, joystick area
    # (as small as possible: the board only has to carry each switch and socket; keycaps may overhang)
    polys = [rrect_poly(x, y, 0, 8.1, a, x0=-8.1, x1=10.1) for _, x, y, a in keys]
    polys.append(rrect_poly(pico[0], pico[1], 11.0, 26.6, 0))     # Pico pin rows (+-9.74) + edge clearance past the corner rounding
    polys.append(rrect_poly(link[0], link[1], 6.5, 2.6, 0))
    if joy:
        polys.append(stick_area(stick))
    if port:
        polys.append(rrect_poly(port[0], port[1], 8.9, 2.6, port[2]))
    outline = smooth_outline(polys)
    holes = find_mount_holes(outline, keys, pico, link, stick if joy else None, port)
    # GPIOs for keys: walk the Pico pins, column facing the keys first
    reserved = {'GP0', 'GP1'} | ({'GP26', 'GP27', 'GP28'} if joy else set()) | ({'GP19', 'GP26', 'GP27', 'GP28'} if port else set())
    pp = pico_pads(side == 'R')     # GPIO-rich row (GP2..GP15) always faces the keys
    face = [p for p in pp if (p[1] < 0) == (side == 'L')]
    other = [p for p in pp if (p[1] < 0) != (side == 'L')]
    face.sort(key=lambda p: p[2]); other.sort(key=lambda p: -p[2])
    ring = [p[3] for p in face + other if p[3].startswith('GP') and p[3] not in reserved]
    def ang(k):
        dx, dy = k[1] - pico[0], k[2] - pico[1]
        if side == 'R': dx = -dx
        return -(math.degrees(math.atan2(dy, dx)) % 360)
    order = sorted(keys, key=ang)
    pinmap = {k[0]: ring[i] for i, k in enumerate(order)}
    return dict(side=side, variant=variant, keys=keys, mcu=pico, link=link, joy=joy, stick=stick,
                outline=outline, holes=holes, pinmap=pinmap, link_labels=LINK_LABELS[side], port=port)

class Board:
    def __init__(self, half):
        self.h = half
        self.nets = ['']
        self.fps = []      # (ref, fpdef, (x, y, angle), {padnum: netname}, value)
        self.segs = []
        self.vias = []
        for i, (n, x, y, a) in enumerate(half['keys']):
            self.fps.append((f'SW{i+1}', fp_choc(), (x, y, a), {'1': f'KEY_{n}', '2': 'GND'}, f'Key {n}'))
        pico = fp_pico(half['side'] == 'R'); key_of_pin = {v: k for k, v in half['pinmap'].items()}
        special = {'GP0': 'SER_TX', 'GP1': 'SER_RX', 'VSYS': 'VSYS'}
        if half['joy'] or half.get('port'):
            special.update({'3V3': '+3V3', 'GP26': 'JOY_X', 'GP27': 'JOY_Y', 'GP28': 'JOY_SW'})
        if half.get('port'):
            special['GP19'] = 'STICK_DET'
        pn = {}
        for p in pico['pads']:
            n = p['pin']
            if n in key_of_pin: pn[p['num']] = f'KEY_{key_of_pin[n]}'
            elif n in special: pn[p['num']] = special[n]
            elif n == 'GND' and p['num'] in GND_USED: pn[p['num']] = 'GND'
        self.fps.append(('U1', pico, (half['mcu'][0], half['mcu'][1], 0), pn, 'Raspberry Pi Pico'))
        ln = {'VSYS': 'VSYS', 'GND': 'GND', 'TX': 'SER_TX', 'RX': 'SER_RX'}
        ll = half['link_labels']
        self.fps.append(('J1', fp_header('Split_Link_1x04_P2.54', ll, 'B.SilkS'), (half['link'][0], half['link'][1], 0),
                         {str(i + 1): ln[ll[i]] for i in range(4)}, 'Split link'))
        if half.get('port'):
            self.fps.append(('J2', fp_header('Stick_Port_1x06_P2.54', PORT_LABELS, 'B.SilkS'), (half['port'][0], half['port'][1], half['port'][2]),
                             {str(i + 1): n for i, n in enumerate(['+3V3', 'GND', 'JOY_X', 'JOY_Y', 'JOY_SW', 'STICK_DET'])}, 'Stick module'))
        if half['joy']:
            (sx, sy), sa = half['stick']
            sn = {'X2': 'JOY_X', 'Y2': 'JOY_Y', 'A': 'JOY_SW', 'D': 'GND'}
            for ref, pin, lx in JUMPERS:
                sn[pin] = f'STICK_{pin}'
            self.fps.append(('U2', fp_stick(), (sx, sy, sa), sn, 'TMR stick (PS4-style)'))
            for ref, pin, lx in JUMPERS:
                jx, jy = xf(sx, sy, sa, lx, JUMPER_Y)
                self.fps.append((ref, fp_jumper(pin), (jx, jy, sa),
                                 {'1': '+3V3', '2': f'STICK_{pin}', '3': 'GND'}, f'{pin} supply select'))
        for i, (hx, hy) in enumerate(half.get('holes', [])):
            self.fps.append((f'H{i + 1}', fp_hole(), (hx, hy, 0.0), {}, 'M2'))
        for f in self.fps:
            for nn in f[3].values():
                if nn not in self.nets: self.nets.append(nn)

    def netid(self, n): return self.nets.index(n)

    def pad_prims(self):
        """(layers, net, kind, geom, ref, padnum); net -1 = hole / keep-out"""
        out = []
        for ref, fp, (fx, fy, fa), nets, _ in self.fps:
            for p in fp['pads']:
                x, y = xf(fx, fy, fa, *p['at'])
                if p['kind'] == 'np':
                    out.append(((0, 1), -1, 'cap', (x, y, x, y, p.get('keep', p['size'][0] / 2)), ref, 'hole'))
                    continue
                net = self.netid(nets[p['num']]) if nets.get(p['num']) else 0
                layers = ((0,) if p.get('layer') == 'F' else (1,)) if p['kind'] == 'smd' else (0, 1)
                if p['shape'] == 'rect':
                    out.append((layers, net, 'rrect', (x, y, p['size'][0] / 2, p['size'][1] / 2, fa), ref, p['num']))
                else:
                    out.append((layers, net, 'cap', (x, y, x, y, p['size'][0] / 2), ref, p['num']))
        return out

class Grid:
    def __init__(self, outline):
        xs = [p[0] for p in outline]; ys = [p[1] for p in outline]
        self.x0, self.y0 = math.floor(min(xs)) - 1, math.floor(min(ys)) - 1
        self.W = int((max(xs) + 1 - self.x0) / GRID) + 1
        self.H = int((max(ys) + 1 - self.y0) / GRID) + 1
        self.X = self.x0 + np.arange(self.W) * GRID
        self.Y = self.y0 + np.arange(self.H) * GRID
        from matplotlib.path import Path
        XX, YY = np.meshgrid(self.X, self.Y)
        inside = Path(outline).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(self.H, self.W)
        d = np.full((self.H, self.W), 1e9)
        n = len(outline)
        for i in range(n):
            ax, ay = outline[i]; bx, by = outline[(i + 1) % n]
            d = np.minimum(d, seg_dist(XX, YY, ax, ay, bx, by))
        self.edge_d = np.where(inside, d, -1.0)

    def cell(self, x, y):
        return int(round((x - self.x0) / GRID)), int(round((y - self.y0) / GRID))

def seg_dist(X, Y, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    L = vx * vx + vy * vy
    if L == 0:
        return np.hypot(X - ax, Y - ay)
    t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L, 0, 1)
    return np.hypot(X - ax - t * vx, Y - ay - t * vy)

def prim_dist_raster(grid, kind, geom, pad):
    """returns (slice_y, slice_x, dist array) over bbox expanded by pad"""
    if kind == 'cap':
        ax, ay, bx, by, r = geom
        x0, x1 = min(ax, bx) - r - pad, max(ax, bx) + r + pad
        y0, y1 = min(ay, by) - r - pad, max(ay, by) + r + pad
    else:
        cx, cy, hw, hh = geom[:4]
        ang = geom[4] if len(geom) > 4 else 0
        rr = math.hypot(hw, hh)
        x0, x1, y0, y1 = cx - rr - pad, cx + rr + pad, cy - rr - pad, cy + rr + pad
    i0 = max(0, int((x0 - grid.x0) / GRID)); i1 = min(grid.W, int((x1 - grid.x0) / GRID) + 2)
    j0 = max(0, int((y0 - grid.y0) / GRID)); j1 = min(grid.H, int((y1 - grid.y0) / GRID) + 2)
    XX, YY = np.meshgrid(grid.X[i0:i1], grid.Y[j0:j1])
    if kind == 'cap':
        d = seg_dist(XX, YY, ax, ay, bx, by) - r
    else:
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        bx, by = XX - cx, YY - cy
        lx, ly = bx * c - by * s, bx * s + by * c
        dx = np.maximum(np.abs(lx) - hw, 0); dy = np.maximum(np.abs(ly) - hh, 0)
        d = np.hypot(dx, dy)
        d = np.where((np.abs(lx) <= hw) & (np.abs(ly) <= hh), -1, d)
    return slice(j0, j1), slice(i0, i1), d

_so = os.path.join(HERE, 'libastar.so')
if not os.path.exists(_so) or os.path.getmtime(_so) < os.path.getmtime(os.path.join(HERE, 'astar.c')):
    import subprocess
    subprocess.check_call(['gcc', '-O3', '-shared', '-fPIC', '-o', _so, os.path.join(HERE, 'astar.c'), '-lm'])
lib = ctypes.CDLL(_so)
lib.astar.restype = ctypes.c_int
_vp, _i, _f = ctypes.c_void_p, ctypes.c_int, ctypes.c_float
lib.astar.argtypes = [_i, _i, _vp, _vp, _vp, _vp, _f, _f, _f, _f, _f, _i, _i, _i, _i,
                      ctypes.POINTER(ctypes.c_int), _i]

SAFE = GRID * 0.75   # discretisation margin
R_T_CU = TRACE_W / 2 + CLEAR + SAFE
R_T_HOLE = TRACE_W / 2 + HOLE_CLEAR + SAFE
R_V_CU = VIA_D / 2 + CLEAR + 0.03
R_V_HOLE = VIA_D / 2 + HOLE_CLEAR + 0.03

class Router:
    def __init__(self, board):
        self.b = board
        self.g = Grid(board.h['outline'])
        self.pads = board.pad_prims()

    def copper(self):
        """all copper primitives incl. routed: (layers, net, kind, geom)"""
        out = [(p[0], p[1], p[2], p[3]) for p in self.pads]
        for x1, y1, x2, y2, l, n in self.b.segs:
            out.append(((l,), n, 'cap', (x1, y1, x2, y2, TRACE_W / 2)))
        for x, y, n in self.b.vias:
            out.append(((0, 1), n, 'cap', (x, y, x, y, VIA_D / 2)))
        return out

    def maps(self, net):
        g = self.g
        free = np.ones((2, g.H, g.W), bool)
        viaok = np.ones((g.H, g.W), bool)
        free &= (g.edge_d >= TRACE_W / 2 + EDGE_CLEAR + SAFE)[None]
        viaok &= g.edge_d >= VIA_D / 2 + EDGE_CLEAR + 0.03
        for layers, n, kind, geom in self.copper():
            if n == net: continue
            hole = n < 0
            rt = R_T_HOLE if hole else R_T_CU
            rv = R_V_HOLE if hole else R_V_CU
            sy, sx, d = prim_dist_raster(g, kind, geom, max(rt, rv))
            for l in layers:
                free[l][sy, sx] &= d >= rt
            viaok[sy, sx] &= d >= rv
            if hole or len(layers) == 2:
                pass
        # vias may not sit on any hole or THT pad even of own net (drill-in-drill)
        for layers, n, kind, geom in self.copper():
            if n < 0:
                sy, sx, d = prim_dist_raster(g, kind, geom, R_V_HOLE)
                viaok[sy, sx] &= d >= R_V_HOLE
        # no via on/near any THT pad (own net included) or own-net via (hole-to-hole)
        for layers, n, kind, geom in self.copper():
            if layers == (0, 1) and n >= 0:
                sy, sx, d = prim_dist_raster(g, kind, geom, R_V_CU)
                viaok[sy, sx] &= d >= R_V_CU
        # own-net SMD pads: no via inside pad (keeps hot-swap pads flat)
        for layers, n, kind, geom in self.copper():
            if n == net and layers == (1,) and kind in ('rect', 'rrect'):
                sy, sx, d = prim_dist_raster(g, kind, geom, 0.4)
                viaok[sy, sx] &= d >= 0.35
        return free, viaok

    def mask_from(self, items):
        g = self.g
        m = np.zeros((2, g.H, g.W), bool)
        for layers, kind, geom, shrink in items:
            sy, sx, d = prim_dist_raster(g, kind, geom, 0)
            for l in layers:
                m[l][sy, sx] |= d <= -shrink if kind == 'rect' else d <= -shrink
        return m

    def pad_items(self, ref, num):
        for p in self.pads:
            if p[4] == ref and p[5] == num:
                kind, geom = p[2], p[3]
                return p[0], kind, geom
        raise KeyError((ref, num))

    def route(self, net, start_items, goal_items, l0=1.0, l1=1.0, viacost=12.0):
        g = self.g
        free, viaok = self.maps(net)
        sm = self.mask_from(start_items) & free
        gm = self.mask_from(goal_items) & free
        if not sm.any() or not gm.any():
            return None
        ys, xs = np.nonzero(gm.any(0))
        out = np.zeros(200000, np.int32)
        f8 = np.ascontiguousarray(free.astype(np.uint8)); v8 = np.ascontiguousarray(viaok.astype(np.uint8))
        s8 = np.ascontiguousarray(sm.astype(np.uint8)); g8 = np.ascontiguousarray(gm.astype(np.uint8))
        P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        n = lib.astar(g.W, g.H, P(f8), P(v8), P(s8), P(g8), ctypes.c_float(viacost / GRID),
                      ctypes.c_float(l0), ctypes.c_float(l1), ctypes.c_float(6.0), ctypes.c_float(16.0),
                      int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()),
                      out.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), 200000)
        if n < 0: return None
        N = g.W * g.H
        path = [(int(s // N), int(s % N) % g.W, int(s % N) // g.W) for s in out[:n][::-1]]
        return path

    def commit(self, net, path, start_center=None, goal_center=None):
        g = self.g
        pts = [(l, g.x0 + x * GRID, g.y0 + y * GRID) for l, x, y in path]
        # vias at layer changes
        runs = [[pts[0]]]
        for p in pts[1:]:
            if p[0] != runs[-1][-1][0]:
                self.b.vias.append((round(p[1], 4), round(p[2], 4), net))
                runs.append([p])
            else:
                runs[-1].append(p)
        if start_center:
            runs[0].insert(0, (runs[0][0][0], start_center[0], start_center[1]))
        if goal_center:
            runs[-1].append((runs[-1][-1][0], goal_center[0], goal_center[1]))
        for run in runs:
            simp = simplify([(x, y) for _, x, y in run])
            l = run[0][0]
            for (x1, y1), (x2, y2) in zip(simp, simp[1:]):
                if abs(x1 - x2) > 1e-6 or abs(y1 - y2) > 1e-6:
                    self.b.segs.append((round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4), l, net))

def simplify(pts):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        ax, ay = out[-1]; bx, by = pts[i]; cx, cy = pts[i + 1]
        if abs((bx - ax) * (cy - by) - (by - ay) * (cx - bx)) < 1e-9 and \
           (bx - ax) * (cx - bx) + (by - ay) * (cy - by) >= 0:
            continue
        out.append(pts[i])
    out.append(pts[-1])
    return out

def center_of(kind, geom):
    return (geom[0], geom[1])

def f(v): return ('%.4f' % v).rstrip('0').rstrip('.') if abs(v) > 1e-9 else '0'

def fp_sexpr(fpdef, ref, value, at, nets, netids, path, layer_lib='keeb', embedded=True):
    L = []
    head = f'(footprint "{layer_lib}:{fpdef["name"]}"' if embedded else f'(footprint "{fpdef["name"]}"'
    L.append(head)
    L.append('  (version 20240108) (generator "pcbnew") (generator_version "8.0")' if not embedded else '')
    L.append('  (layer "F.Cu")')
    if embedded:
        L.append(f'  (uuid "{uid(ref, "fp")}")')
        L.append(f'  (at {f(at[0])} {f(at[1])}' + (f' {f(at[2])})' if at[2] else ')'))
    rp, reflayer = fpdef['refpos'], fpdef['reflayer']
    A = f(at[2]) if embedded else '0'
    mir = lambda layer: ' (justify mirror)' if layer.startswith('B.') else ''
    for pname, pval, pat, player, hide in [('Reference', ref, rp, reflayer, False),
                                           ('Value', value, fpdef['valpos'], 'F.Fab', False),
                                           ('Footprint', f'keeb:{fpdef["name"]}', (0, 0), 'F.Fab', True),
                                           ('Datasheet', '', (0, 0), 'F.Fab', True),
                                           ('Description', '', (0, 0), 'F.Fab', True)]:
        L.append(f'  (property "{pname}" "{pval}" (at {f(pat[0])} {f(pat[1])} {A}) (layer "{player}")' +
                 (' (hide yes)' if hide else '') +
                 f' (uuid "{uid(ref, fpdef["name"], pname)}") (effects (font (size 1 1) (thickness 0.15)){mir(player)}))')
    if embedded and path:
        L.append(f'  (path "/{path}")')
    L.append(f'  (attr {fpdef["attr"]})')
    for i, gr in enumerate(fpdef['graphics']):
        _, layer, x1, y1, x2, y2, w = gr
        L.append(f'  (fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width {w}) (type solid)) (fill none) (layer "{layer}") (uuid "{uid(ref, fpdef["name"], "g", i)}"))')
    for i, (txt, x, y, sz, tl) in enumerate(fpdef['texts']):
        L.append(f'  (fp_text user "{txt}" (at {f(x)} {f(y)} {A}) (layer "{tl}") (uuid "{uid(ref, fpdef["name"], "t", i)}") (effects (font (size {sz} {sz}) (thickness 0.12)){mir(tl)}))')
    for i, p in enumerate(fpdef['pads']):
        x, y = p['at']
        sx, sy = p['size']
        net = ''
        if embedded and p['num'] and nets.get(p['num']):
            nn = nets[p['num']]
            net = f' (net {netids[nn]} "{nn}")'
        u = f' (uuid "{uid(ref, fpdef["name"], "p", i)}")'
        pa = f' {A}' if A != '0' else ''
        if p['kind'] == 'np':
            L.append(f'  (pad "" np_thru_hole circle (at {f(x)} {f(y)}{pa}) (size {f(sx)} {f(sy)}) (drill {f(p["drill"])}) (layers "*.Cu" "*.Mask"){u})')
        elif p['kind'] == 'smd':
            side = p.get('layer', 'B')
            lay = f'"{side}.Cu"' if p.get('cu_only') else f'"{side}.Cu" "{side}.Paste" "{side}.Mask"'
            L.append(f'  (pad "{p["num"]}" smd rect (at {f(x)} {f(y)}{pa}) (size {f(sx)} {f(sy)}) (layers {lay}){net}{u})')
        else:
            L.append(f'  (pad "{p["num"]}" thru_hole {p["shape"]} (at {f(x)} {f(y)}{pa}) (size {f(sx)} {f(sy)}) (drill {f(p["drill"])}) (layers "*.Cu" "*.Mask"){net}{u})')
    L.append(')')
    return '\n'.join(x for x in L if x)

LAYERS = '''  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings")
    (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1")
    (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user)
    (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user)
    (49 "F.Fab" user)
  )'''

PCB_OFFSET = (40.0, 50.0)   # keeps the board on the drawing sheet

def write_pcb(board, name, sym_uuids, path):
    b = board
    ox, oy = PCB_OFFSET
    netids = {n: i for i, n in enumerate(b.nets)}
    L = ['(kicad_pcb', '  (version 20240108)', '  (generator "pcbnew")', '  (generator_version "8.0")',
         '  (general (thickness 1.6) (legacy_teardrops no))', '  (paper "A4")', LAYERS,
         '  (setup (pad_to_mask_clearance 0) (allow_soldermask_bridges_in_footprints no))']
    for i, n in enumerate(b.nets):
        L.append(f'  (net {i} "{n}")')
    for ref, fp, at, nets, val in b.fps:
        L.append(fp_sexpr(fp, ref, val, (at[0] + ox, at[1] + oy, at[2]), nets, netids, sym_uuids.get(ref)))
    ol = b.h['outline']
    for i in range(len(ol)):
        a, c = ol[i], ol[(i + 1) % len(ol)]
        L.append(f'  (gr_line (start {f(a[0] + ox)} {f(a[1] + oy)}) (end {f(c[0] + ox)} {f(c[1] + oy)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(name, "edge", i)}"))')
    if 'title_at' in b.h:
        tx, ty, ta, tl = b.h['title_at']
        L.append(f'  (gr_text "{name.upper().replace('_', ' ')}" (at {f(tx + ox)} {f(ty + oy)} {ta}) (layer "{tl}") (uuid "{uid(name, "titleb")}") (effects (font (size 1.2 1.2) (thickness 0.18)){" (justify mirror)" if tl.startswith("B") else ""}))')
    elif 'mcu' in b.h:             # keyboards: board name on the front, between the Pico's pin rows (nothing else is there)
        px, py = b.h['mcu']
        L.append(f'  (gr_text "{name.upper().replace('_', ' ')}" (at {f(px + ox)} {f(py + 4 + oy)} 90) (layer "F.SilkS") (uuid "{uid(name, "titleb")}") (effects (font (size 1.5 1.5) (thickness 0.2))))')
    else:
        tx = 48.0
        L.append(f'  (gr_text "{name.upper().replace('_', ' ')}" (at {f(tx + ox)} {f(44 + oy)} 0) (layer "B.SilkS") (uuid "{uid(name, "titleb")}") (effects (font (size 1.2 1.2) (thickness 0.15)) (justify mirror)))')
    for i, (x1, y1, x2, y2, l, n) in enumerate(b.segs):
        L.append(f'  (segment (start {f(x1 + ox)} {f(y1 + oy)}) (end {f(x2 + ox)} {f(y2 + oy)}) (width {TRACE_W}) (layer "{"F.Cu" if l == 0 else "B.Cu"}") (net {n}) (uuid "{uid(name, "seg", i)}"))')
    for i, (x, y, n) in enumerate(b.vias):
        L.append(f'  (via (at {f(x + ox)} {f(y + oy)}) (size {VIA_D}) (drill {VIA_DRILL}) (layers "F.Cu" "B.Cu") (net {n}) (uuid "{uid(name, "via", i)}"))')
    L.append(')')
    open(path, 'w').write('\n'.join(L) + '\n')

# ---- schematic
def sym_def(name, pins, w, h, ref):
    """pins: list of (num, name, x, y, rot) in symbol coords (y up). Box from (-w,h) to (w,-h)."""
    L = [f'    (symbol "keeb:{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
         f'      (property "Reference" "{ref}" (at 0 {f(h + 1.27)} 0) (effects (font (size 1.27 1.27))))',
         f'      (property "Value" "{name}" (at 0 {f(-h - 1.27)} 0) (effects (font (size 1.27 1.27))))',
         f'      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
         f'      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
         f'      (property "Description" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
         f'      (symbol "{name}_0_1" (rectangle (start {f(-w)} {f(h)}) (end {f(w)} {f(-h)}) (stroke (width 0.254) (type default)) (fill (type background))))',
         f'      (symbol "{name}_1_1"']
    for num, pn, x, y, rot in pins:
        L.append(f'        (pin passive line (at {f(x)} {f(y)} {rot}) (length 2.54) (name "{pn}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
    L.append('      )')
    L.append('    )')
    return '\n'.join(L)

def write_pro(name, path):
    pro = {
        "board": {"design_settings": {
            "defaults": {"board_outline_line_width": 0.1},
            "rules": {"min_clearance": CLEAR, "min_track_width": TRACE_W - 0.05, "min_via_diameter": 0.5,
                      "min_through_hole_diameter": 0.3, "min_hole_clearance": HOLE_CLEAR,
                      "min_copper_edge_clearance": EDGE_CLEAR},
            "track_widths": [0.0, TRACE_W], "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": VIA_D, "drill": VIA_DRILL}]}},
        "meta": {"filename": f"{name}.kicad_pro", "version": 1},
        "net_settings": {"classes": [{"name": "Default", "clearance": CLEAR, "track_width": TRACE_W,
                                      "via_diameter": VIA_D, "via_drill": VIA_DRILL,
                                      "diff_pair_gap": 0.25, "diff_pair_width": 0.2, "microvia_diameter": 0.3,
                                      "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12,
                                      "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
                                      "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647}],
                         "meta": {"version": 3}},
        "sheets": [], "text_variables": {}
    }
    json.dump(pro, open(path, 'w'), indent=2)

def write_tables(d):
    open(os.path.join(d, 'fp-lib-table'), 'w').write(
        '(fp_lib_table\n  (version 7)\n  (lib (name "keeb")(type "KiCad")(uri "${KIPRJMOD}/../lib/keeb.pretty")(options "")(descr "keyboard footprints"))\n)\n')
    open(os.path.join(d, 'sym-lib-table'), 'w').write(
        '(sym_lib_table\n  (version 7)\n  (lib (name "keeb")(type "KiCad")(uri "${KIPRJMOD}/../lib/keeb.kicad_sym")(options "")(descr "keyboard symbols"))\n)\n')


def route_board(board, order_seed=0):
    R = Router(board)
    b = board
    terms = {}
    for p in R.pads:
        if p[1] > 0: terms.setdefault(p[1], []).append((p[4], p[5]))
    jobs = [(n, t[0], t[1]) for n, t in terms.items() if len(t) == 2]
    def dist(j):
        a = R.pad_items(*j[1])[2]; c = R.pad_items(*j[2])[2]
        return math.hypot(a[0] - c[0], a[1] - c[1])
    jobs.sort(key=lambda j: -dist(j))
    if order_seed:
        import random; random.Random(order_seed).shuffle(jobs)
    failed = []
    for net, s, t in jobs:
        sl, sk, sg = R.pad_items(*s); tl, tk, tg = R.pad_items(*t)
        path = R.route(net, [(sl, sk, sg, 0.05)], [(tl, tk, tg, 0.05)], l0=1.0, l1=1.6)
        if path is None:
            failed.append(b.nets[net]); continue
        R.commit(net, path, center_of(sk, sg), center_of(tk, tg))
    multi = sorted([n for n, t in terms.items() if len(t) > 2], key=lambda n: b.nets[n] == 'GND')   # GND last
    for net in multi:
        gnd = b.nets[net] == 'GND'
        rest = list(terms[net])
        tree = [rest.pop(0)]
        while rest:
            items = []
            for ref, num in tree:
                l, k, gm = R.pad_items(ref, num); items.append((l, k, gm, 0.05))
            for x1, y1, x2, y2, l, nn in b.segs:
                if nn == net: items.append(((l,), 'cap', (x1, y1, x2, y2, 0.01), 0))
            for x, y, nn in b.vias:
                if nn == net: items.append(((0, 1), 'cap', (x, y, x, y, 0.05), 0))
            tpts = [R.pad_items(*t)[2][:2] for t in tree]
            tpts += [(s[0], s[1]) for s in b.segs if s[5] == net] + [(s[2], s[3]) for s in b.segs if s[5] == net]
            def dmin(t):
                p = R.pad_items(*t)[2]
                return min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in tpts)
            rest.sort(key=dmin)
            t = rest.pop(0)
            l, k, gm = R.pad_items(*t)
            path = R.route(net, [(l, k, gm, 0.05)], items, l0=1.6 if gnd else 1.0, l1=1.0 if gnd else 1.6)
            if path is None:
                failed.append(f'{b.nets[net]}:{t}'); continue
            R.commit(net, path, center_of(k, gm), None)
            tree.append(t)
    return R, failed

def sym_libs():
    sw = ('SW', [('1', '1', -5.08, 0, 0), ('2', '2', 5.08, 0, 180)], 2.54, 1.27, 'SW')
    pins = []
    for num, x, y, n in pico_pads():
        i = (int(num) - 1) if int(num) <= 20 else (40 - int(num))
        yy = 24.13 - 2.54 * i
        pins.append((num, n, -12.7 if x < 0 else 12.7, yy, 0 if x < 0 else 180))
    pico = ('RPi_Pico', pins, 10.16, 26.67, 'U')
    def conn(n):
        return (f'Conn_1x0{n}', [(str(i + 1), f'P{i+1}', -7.62, (n - 1) * 1.27 - 2.54 * i, 0) for i in range(n)],
                5.08, n * 1.27 + 1.27, 'J')
    stick = ('TMR_Stick', [('X1', 'X1', -10.16, 5.08, 0), ('X2', 'X_OUT', -10.16, 2.54, 0), ('X3', 'X3', -10.16, 0, 0),
                           ('Y1', 'Y1', -10.16, -2.54, 0), ('Y2', 'Y_OUT', -10.16, -5.08, 0), ('Y3', 'Y3', -10.16, -7.62, 0),
                           ('A', 'SW_A', 10.16, 2.54, 180), ('B', 'SW_B', 10.16, 0, 180), ('C', 'SW_C', 10.16, -2.54, 180),
                           ('D', 'SW_D', 10.16, -5.08, 180)], 7.62, 10.16, 'U')
    jp = ('SolderJumper_3', [('1', '3V3', -5.08, 0, 0), ('2', 'C', 0, -3.81, 90), ('3', 'GND', 5.08, 0, 180)], 2.54, 1.27, 'JP')
    return [sw, pico, conn(4), conn(6), stick, jp]

def write_sch(board, name, path, root_uuid):
    b = board
    defs = {d[0]: d for d in sym_libs()}
    L = ['(kicad_sch', '  (version 20231120)', '  (generator "eeschema")', '  (generator_version "8.0")',
         f'  (uuid "{root_uuid}")', '  (paper "A3")', '  (lib_symbols']
    for d in defs.values():
        L.append(sym_def(*d))
    L.append('  )')
    sym_uuids = {}
    def place(ref, sname, X, Y, value, nets, fpname, nc=False):
        su = uid(name, ref, 'sym'); sym_uuids[ref] = su
        d = defs[sname]
        L.append(f'  (symbol (lib_id "keeb:{sname}") (at {f(X)} {f(Y)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{su}")')
        L.append(f'    (property "Reference" "{ref}" (at {f(X)} {f(Y - d[3] - 2.54)} 0) (effects (font (size 1.27 1.27))))')
        L.append(f'    (property "Value" "{value}" (at {f(X)} {f(Y + d[3] + 2.54)} 0) (effects (font (size 1.27 1.27))))')
        L.append(f'    (property "Footprint" "keeb:{fpname}" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        L.append(f'    (property "Datasheet" "" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        L.append(f'    (property "Description" "" (at {f(X)} {f(Y)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        for p in d[1]:
            L.append(f'    (pin "{p[0]}" (uuid "{uid(name, ref, "pin", p[0])}"))')
        L.append(f'    (instances (project "{name}" (path "/{root_uuid}" (reference "{ref}") (unit 1))))')
        L.append('  )')
        for num, pn, px, py, rot in d[1]:
            ex, ey = X + px, Y - py
            if num not in nets:
                if nc: L.append(f'  (no_connect (at {f(ex)} {f(ey)}) (uuid "{uid(name, ref, "nc", num)}"))')
                continue
            just = 'right' if rot == 0 else 'left'
            L.append(f'  (label "{nets[num]}" (at {f(ex)} {f(ey)} {0 if rot == 180 else 180}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{uid(name, ref, "lbl", num)}"))')
    x0, y0 = 30.48, 30.48
    sws = [q for q in b.fps if q[0].startswith('SW')]
    for i, (ref, fp, at, nets, val) in enumerate(sws):
        place(ref, 'SW', x0 + (i % 4) * 40.64, y0 + (i // 4) * 20.32, val, nets, fp['name'])
    for ref, fp, at, nets, val in b.fps:
        if ref == 'U1': place(ref, 'RPi_Pico', 254.0, 60.96, val, nets, fp['name'], nc=True)
        if ref == 'J1': place(ref, 'Conn_1x04', 254.0, 119.38, val, nets, fp['name'])
        if ref == 'J2': place(ref, 'Conn_1x06', 203.2, 119.38, val, nets, fp['name'])
        if ref == 'U2': place(ref, 'TMR_Stick', 254.0, 152.4, val, nets, fp['name'], nc=True)
        if ref.startswith('JP'):
            k = int(ref[2:]) - 1
            place(ref, 'SolderJumper_3', 203.2 + 25.4 * (k % 2), 139.7 + 20.32 * (k // 2), val, nets, fp['name'])
    note = (f'{name}: {len(sws)} keys, each on its own Pico GPIO (direct pins). Pico mounted under the board. J1 = split link, full-duplex serial, '
            'cable wired 1-1, 2-2, 3-3, 4-4.')
    if b.h['joy']: note += ('\\nU2 = TMR stick: X out to GP26 (ADC0), Y out to GP27 (ADC1), click to GP28. '
                          'JP1-JP4 choose which end of each sensor gets 3V3 or GND: bridge them before first power-up.')
    if b.h.get('port'): note += ('\\nJ2 = port for the plug-in stick module (stick_module board): 3V3, GND, X to GP26 (ADC0), '
                               'Y to GP27 (ADC1), click to GP28, DET to GP19 (the module grounds DET so the firmware knows it is there).')
    L.append(f'  (text "{note}" (exclude_from_sim no) (at 30.48 160.02 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid(name, "note")}"))')
    L.append('  (sheet_instances (path "/" (page "1")))')
    L.append(')')
    open(path, 'w').write('\n'.join(L) + '\n')
    return sym_uuids

def write_libs(outdir):
    os.makedirs(os.path.join(outdir, 'keeb.pretty'), exist_ok=True)
    for fp in [fp_choc(), fp_hole(), fp_pico(False), fp_pico(True), fp_header('Split_Link_1x04_P2.54', LINK_LABELS['L'], 'B.SilkS'),
               fp_header('Stick_Port_1x06_P2.54', PORT_LABELS, 'B.SilkS'),
               fp_stick(), fp_jumper('X1')]:
        s = fp_sexpr(fp, 'REF**', fp['name'], (0, 0, 0), {}, {}, None, embedded=False)
        open(os.path.join(outdir, 'keeb.pretty', fp['name'] + '.kicad_mod'), 'w').write(s + '\n')
    L = ['(kicad_symbol_lib', '  (version 20231120)', '  (generator "kicad_symbol_editor")', '  (generator_version "8.0")']
    for d in sym_libs():
        L.append(sym_def(*d).replace('"keeb:', '"'))
    L.append(')')
    open(os.path.join(outdir, 'keeb.kicad_sym'), 'w').write('\n'.join(L) + '\n')

PROJECTS = [('typing_left', 'L', 'typing'), ('typing_right', 'R', 'typing'), ('gaming_left', 'L', 'gaming')]

def main():
    import pickle
    write_libs(os.path.join(ROOT, 'lib'))
    for name, side, variant in PROJECTS:
        half = build_half(side, variant)
        for seed in range(0, 40):
            board = Board(half)
            R, failed = route_board(board, seed)
            print(name, 'seed', seed, 'failed:', failed, 'segs', len(board.segs), 'vias', len(board.vias), flush=True)
            if not failed: break
        else:
            sys.exit(f'{name}: routing failed')
        d = os.path.join(ROOT, name); os.makedirs(d, exist_ok=True)
        root = uid(name, 'root')
        sym_uuids = write_sch(board, name, os.path.join(d, f'{name}.kicad_sch'), root)
        write_pcb(board, name, sym_uuids, os.path.join(d, f'{name}.kicad_pcb'))
        write_pro(name, os.path.join(d, f'{name}.kicad_pro'))
        write_tables(d)
        pickle.dump({'half': half, 'segs': board.segs, 'vias': board.vias},
                    open(os.path.join(HERE, f'{name}.pkl'), 'wb'))

if __name__ == '__main__':
    main()
