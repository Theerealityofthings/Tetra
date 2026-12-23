"""
Footprints for the magnetic (Hall-effect) keyboard.

Pad dict: num, kind ('smd' | 'tht' | 'np'), shape ('rect' | 'circle' | 'oval'), at (x, y), size (w, h),
          rot (pad's own angle, degrees), drill (d or (dx, dy) for slots), side ('F' | 'B') for smd
All parts except the switches sit on the BACK. A back-side footprint is the component-side drawing mirrored in x.
"""
import re, math, os

KICAD_FP = '/tmp/ext/kicad-footprints'
HE16_PCB = '/tmp/ext/HE16/HE16/HE16.kicad_pcb'

def _pads_from_text(t):
    pads = []
    for m in re.finditer(r'\(pad\s+("[^"]*"|\S+)\s+(\w+)\s+(\w+)\s*\(at ([^)]*)\)\s*\(size ([^)]*)\)(.*?)\(layers ([^)]*)\)', t, re.S):
        num, typ, shape = m.group(1).strip('"'), m.group(2), m.group(3)
        at = [float(v) for v in m.group(4).split()]
        size = tuple(float(v) for v in m.group(5).split())
        rest, layers = m.group(6), m.group(7)
        d = re.search(r'\(drill (oval )?([\d.]+)(?: ([\d.]+))?', rest)
        drill = None
        if d:
            drill = (float(d.group(2)), float(d.group(3))) if d.group(1) else float(d.group(2))
        kind = {'smd': 'smd', 'thru_hole': 'tht', 'np_thru_hole': 'np'}[typ]
        shp = 'rect' if shape in ('rect', 'roundrect', 'trapezoid', 'custom') else ('circle' if shape == 'circle' else 'oval')
        ly = layers.replace('"', '').split()
        side = 'B' if 'B.Cu' in ly and 'F.Cu' not in ly and '*.Cu' not in ly else 'F'
        pads.append(dict(num=num, kind=kind, shape=shp, at=(at[0], at[1]), rot=at[2] if len(at) > 2 else 0.0,
                         size=size, drill=drill, side=side))
    return pads

def load_kicad_mod(lib, name):
    return _pads_from_text(open(os.path.join(KICAD_FP, lib + '.pretty', name + '.kicad_mod')).read())

def load_he16_fp(libname):
    """footprint geometry embedded in HE16's board (pad 'at' is local, but includes the footprint rotation)"""
    b = open(HE16_PCB).read()
    i = b.index(f'(footprint "{libname}"')
    j = b.index('\n\t(footprint', i + 10)
    body = b[i:j]
    fa = re.search(r'\(at [-\d.]+ [-\d.]+(?: ([-\d.]+))?\)', body).group(1)
    fa = float(fa) if fa else 0.0
    pads = _pads_from_text(body)
    for p in pads:          # KiCad stores pad angles as absolute: make them relative to the footprint
        p['rot'] = (p['rot'] - fa) % 360
    return pads

def to_back(pads):
    """component-side drawing -> as seen from the top when the part sits on the back (mirror x)"""
    out = []
    for p in pads:
        q = dict(p)
        q['at'] = (-p['at'][0], p['at'][1])
        q['rot'] = (-p['rot']) % 360
        if p['kind'] == 'smd':
            q['side'] = 'B'
        out.append(q)
    return out

def norm_rot(pads):
    """fold pad rotations of 90/270 into the size (the router handles axis-aligned pads in the footprint frame)"""
    for p in pads:
        r = round(p['rot']) % 180
        if r == 90:
            p['size'] = (p['size'][1], p['size'][0])
            if isinstance(p.get('drill'), tuple):
                p['drill'] = (p['drill'][1], p['drill'][0])
        elif r != 0:
            raise ValueError(f'pad {p["num"]} at {p["rot"]} deg')
        p['rot'] = 0.0
    return pads

def fp(name, pads, graphics=(), texts=(), side='B', attr='smd', ref=(0, 0)):
    return dict(name=name, pads=pads, graphics=list(graphics), texts=list(texts), side=side, attr=attr, refpos=ref)

# ---------------------------------------------------------------- simple generated parts
def two_pad(name, pitch, pw, ph):
    pads = [dict(num=n, kind='smd', shape='rect', at=(x, 0.0), rot=0.0, size=(pw, ph), drill=None, side='B')
            for n, x in (('1', -pitch / 2), ('2', pitch / 2))]
    return fp(name, pads, graphics=[('rect', 'B.SilkS', -pitch / 2 - pw / 2 - 0.25, -ph / 2 - 0.25, pitch / 2 + pw / 2 + 0.25, ph / 2 + 0.25)])

def c0603(): return two_pad('C_0603_1608Metric', 1.55, 0.8, 0.95)
def c0805(): return two_pad('C_0805_2012Metric', 1.9, 1.0, 1.45)

def soic16():
    pads = []
    for i in range(1, 17):
        if i <= 8: x, y = -2.475, -4.445 + 1.27 * (i - 1)
        else: x, y = 2.475, 4.445 - 1.27 * (i - 9)
        pads.append(dict(num=str(i), kind='smd', shape='rect', at=(x, y), rot=0.0, size=(1.95, 0.6), drill=None, side='B'))
    return fp('SOIC-16_3.9x9.9mm_P1.27mm', to_back_keep(pads),
              graphics=[('rect', 'B.SilkS', -0.9, -5.0, 0.9, 5.0), ('rect', 'B.SilkS', 0.35, -4.75, 0.75, -4.35)])

def tssop16():
    """TSSOP-16 4.4 x 5.0 mm, 0.65 mm pitch (KiCad TSSOP-16_4.4x5mm_P0.65mm pad layout); 74HC4051PW (LCSC C5645)"""
    pads = []
    for i in range(1, 17):
        if i <= 8: x, y = -2.8625, -2.275 + 0.65 * (i - 1)
        else: x, y = 2.8625, 2.275 - 0.65 * (i - 9)
        pads.append(dict(num=str(i), kind='smd', shape='rect', at=(x, y), rot=0.0, size=(1.475, 0.4), drill=None, side='B'))
    return fp('TSSOP-16_4.4x5mm_P0.65mm', to_back_keep(pads),
              graphics=[('line', 'B.SilkS', -1.3, -2.0, -1.3, 2.0), ('line', 'B.SilkS', 1.3, -2.0, 1.3, 2.0), ('circle', 'B.SilkS', -0.85, -1.75, 0.15)])

def tssop14():
    """TSSOP-14 4.4 x 5.0 mm, 0.65 mm pitch (KiCad TSSOP-14_4.4x5mm_P0.65mm pad layout)"""
    pads = []
    for i in range(1, 15):
        if i <= 7: x, y = -2.8625, -1.95 + 0.65 * (i - 1)
        else: x, y = 2.8625, 1.95 - 0.65 * (i - 8)
        pads.append(dict(num=str(i), kind='smd', shape='rect', at=(x, y), rot=0.0, size=(1.475, 0.4), drill=None, side='B'))
    return fp('TSSOP-14_4.4x5mm_P0.65mm', to_back_keep(pads),
              graphics=[('line', 'B.SilkS', -1.3, -1.7, -1.3, 1.7), ('line', 'B.SilkS', 1.3, -1.7, 1.3, 1.7), ('circle', 'B.SilkS', -0.85, -1.4, 0.15)])

def to_back_keep(pads):
    return to_back(pads)

def lqfp64_7x7():
    return fp('LQFP-64_7x7mm_P0.4mm', norm_rot(to_back(load_kicad_mod('Package_QFP', 'LQFP-64_7x7mm_P0.4mm'))),
              graphics=[('circle', 'B.SilkS', 2.9, -2.9, 0.3)])   # pin-1 dot only: a body outline would cross the pad ring

def sot23(n=3):
    name = {3: 'SOT-23', 5: 'SOT-23-5', 6: 'SOT-23-6'}[n]
    return fp(name, norm_rot(to_back(load_kicad_mod('Package_TO_SOT_SMD', name))))

def crystal3225():
    return fp('Crystal_SMD_3225-4Pin_3.2x2.5mm', norm_rot(to_back(load_kicad_mod('Crystal', 'Crystal_SMD_3225-4Pin_3.2x2.5mm'))))

def usbc_hro():
    return fp('USB_C_Receptacle_HRO_TYPE-C-31-M-12', norm_rot(to_back(load_kicad_mod('Connector_USB', 'USB_C_Receptacle_HRO_TYPE-C-31-M-12'))),
              attr='smd')

def usbc24():
    """Amphenol 12401610E4#2A: full 24-pin USB-C receptacle (USB 3.2), SMD with 4 shell legs; mouth at local +y"""
    pads = norm_rot(to_back(load_kicad_mod('Connector_USB', 'USB_C_Receptacle_Amphenol_12401610E4-2A')))
    for p in pads:      # the oval locating-peg hole becomes a round 0.95 mm hole (the router keeps round holes)
        if p['kind'] == 'np' and isinstance(p.get('drill'), tuple):
            d = max(p['drill']); p['drill'] = d; p['size'] = (d, d); p['shape'] = 'circle'
    return fp('USB_C_Receptacle_Amphenol_12401610E4-2A', pads, attr='smd')

def button_ts1187a():
    return fp('SW_Push_1P1T_XKB_TS-1187A', norm_rot(to_back(load_he16_fp('Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A'))))

def rj45():
    return fp('RJ45_Amphenol_RJHSE538X', norm_rot(to_back(load_kicad_mod('Connector_RJ', 'RJ45_Amphenol_RJHSE538X'))),
              attr='through_hole')

def test_pad(d=1.5):
    return fp('TestPoint_Pad_D1.5mm', [dict(num='1', kind='smd', shape='circle', at=(0.0, 0.0), rot=0.0, size=(d, d), drill=None, side='B')])

def tie_pin():
    """v10: plated 1.0 mm hole for a soldered pin that ties the switch plate to the PCB. Sits between two columns, under the
    keycap edges; no net. The plate carries the matching hole (he_write.write_plate)."""
    return fp('TiePin_D1.0mm', [dict(num='1', kind='th', shape='circle', at=(0.0, 0.0), rot=0.0, size=(1.8, 1.8), drill=1.0, side='F')],
              side='F', attr='board_only')

def mount_hole():
    return fp('MountingHole_M2', [dict(num='', kind='np', shape='circle', at=(0.0, 0.0), rot=0.0, size=(2.2, 2.2), drill=2.2, side='F', keep=2.0)],
              side='F', attr='board_only')

# ---------------------------------------------------------------- the key: switch holes on the front, sensor on the back
SENSOR_AT = (0.0, 4.5)          # Hall sensor centre = magnet centre (Kailh CPG1353C01D01-03 drawing), back copper
CAP_HALF = 7.5                  # 15.0 mm printed keycap (caps ride above the housing)
def he_switch():
    """Kailh Star Magnetic Mini (CPG1353C01D01-03): 5.0 mm centre hole, 1.8 mm pegs at (+5,-5) and (-5,+5),
    15 x 15 mm top housing, 14.0 mm lower housing (plate cutout), magnet 2.5 mm dia at (0, +4.5)"""
    pads = [dict(num='', kind='np', shape='circle', at=at, rot=0.0, size=(1.85, 1.85), drill=1.85, side='F', keep=0.925)
            for at in ((5.0, -5.0), (-5.0, 5.0))]
    pads.append(dict(num='', kind='np', shape='circle', at=(0.0, 0.0), rot=0.0, size=(5.0, 5.0), drill=5.0, side='F', keep=2.5))
    g = [('rect', 'F.SilkS', -7.0, -7.0, 7.0, 7.0),                     # 14 mm lower housing / plate cutout
         ('circle', 'F.SilkS', 0.0, 4.5, 1.25),                         # magnet
         ('rect', 'Dwgs.User', -7.5, -7.5, 7.5, 7.5),                   # 15 mm top housing
         ('rect', 'Dwgs.User', -CAP_HALF, -CAP_HALF, CAP_HALF, CAP_HALF)]   # 15.2 mm keycap
    return fp('Kailh_Star_Magnetic_Mini_CPG1353C01', pads, graphics=g, side='F', attr='board_only')
