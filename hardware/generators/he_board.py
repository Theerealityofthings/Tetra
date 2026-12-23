"""
Magnetic keyboard boards: 'he_main' (left half, the brain) and 'he_remote' (right half, passive).

Both: 18 Kailh Star Magnetic Mini switches (front), one DRV5055A4 + 100 nF + 4.7 nF per key (back), 3 x 74HC4051 (back).
Main also: AT32F405RCT7-7, USB-C, ESD, fuse, 2 LDOs, 12 MHz crystal, BOOT/RESET buttons, SWD pads, RJ45 link.
Remote: RJ45 link, bulk capacitor.
4 layers: F (switch holes), In1 = GND plane, In2 = +3V3A plane, B (parts). Signals route on F and B.
"""
import math
import he_fp as F
from layout import keys_left_he as keys_left, xf, rrect_poly, MIRROR_X
import gen

PLANES = {'GND': 'In1.Cu', '+3V3A': 'In2.Cu'}
EOFF = -7.0                     # electronics block shifted toward the key columns (v2: the muxes moved under the keys, so it slides 9 mm in)
from layout import COLUMNS
EANG = 0.0                      # block tilted to the index/alt column angle; routed in its own frame (he_route.build)
EPIV = (101.0, -14.0)
J2_MAIN = (117.59, 40.00)            # USB-C link socket (left-half block coords), set by he_usbcplace.py
J2_REM = (114.05, 14.00)
J2_REM_ROT = 270.0
# passive half: a tall, narrow column beside the alt column (muxes stacked, RJ45 at the bottom)
REM_ZONE = (97.0, 118.5, -8.3, 46.5)       # right half: top flush with the alt column; bottom just below the lowest part (above the thumb bottom)
REM_MUX = [(100.0, 26.0, 90.0), (100.0, 14.0, 90.0), (98.0, 38.0, 90.0)]   # mux search with the right switches turned 270 deg
REM_CAP = [(100.0, 20.0, 0.0), (100.0, 8.0, 0.0), (98.0, 32.0, 0.0)]
REM_C20 = (109.5, 7.5, 0.0)
# key-side M2 screws (board coords, picked with he_deadspace.py): one in the free pocket under the middle/ring columns
# by the thumb row, one in the strip between the pinky and ring tops (that strip is 0.15 mm short for the screw head,
# so it gets a small bump in the outline there; the pocket needs nothing)
# M2 screws, left-half board coords; the right half uses the exact mirror image (same spots on both boards):
# beside the electronics (left of the controller), under the alt column's bottom corner, the pocket under the middle/ring columns by the thumb
# row, and between the pinky and ring tops (that one sits on a small bump in the outline)
WEDGE = (50.6, 36.3)            # v9: screw in the gap under the middle column, above the first thumb key (3.3 mm from any switch top)
SCREWS = [(110.5, 3.5), (92.0, 40.6), (33.0, 39.0), (25.5, -2.0), WEDGE]
REM_BLOCK_SCREW = True          # v10: back again (v9 dropped it because the hook made it redundant; without the hook it holds the alt column's corner)
REM_MATCH_TAB = False           # v10: v8's bump around the link socket and its screw
TIES = [(45.5, 5.5), (62.7, 0.75), (79.9, 19.75), (28.4, 12.0)]   # v11: plate-to-PCB tie pins between columns, mirror images of the right half's (best mirrored set found)
TIES_REM = [(86.5, 5.5), (69.3, 0.75), (52.1, 19.75), (103.6, 12.0)]   # right half: same channels, each at the spot furthest from any capacitor (2.4 mm or more)
TAB_IDX = (2, 3)
REM_H1 = (32.0, 14.0)          # right half only: its own spot for the block screw (board coords); None = mirror of the left
SW_ROT_REM = 270.0    # right-half switches turned so each sensor (under the off-centre magnet) faces the electronics block
ZONE_Y0 = -8.3                  # top of the left block: flush with the alt column (PC USB-C mouth on this edge)
PWR_DY = 5.7                    # left half: USB-C, power and MCU lowered so the block top is flush with the alt column
ZONE_Y1 = 47.5                  # bottom of the left electronics block (block coords): just below the lowest part (USB-C link socket replaced the RJ45)
TIGHT_BLOCK = True              # block outline = convex hull of its parts (+ margin) instead of a rectangle: no dead board
SWOOP = (38.0, 39.0, 60.15, 2.0, 59.0, 2.5, 9.5)   # v2 right tab edge: (cy, a, cx, n_top, b_top, n_bottom, b_bottom), fitted by he_swoop.py
BLOCK_BLEND_R = 8.0             # mm: rounding where the flat socket face meets the curve
BLOCK_MAX_SAG = 8.0             # mm: deepest an arc may bow inward
BLOCK_HARMONICS = 6             # right block outline: Fourier harmonics kept (fewer = smoother, more even curve)
BLOCK_SMOOTH = 4.0              # mm: Gaussian relaxation of the curved block outline (bigger = smoother, slightly bigger board)
BLOCK_CLOSE_R = 20.0            # block outline: parts + margin, gaps bridged by gentle concave curves of this radius (0 = straight hull)
BLOCK_KEEP = []                 # extra polygons the block must cover (routed copper, set when finalizing)
try:                            # right half: its routed copper (+0.35 mm edge clearance), written after routing
    import json as _json, os as _os
    BLOCK_KEEP = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'he_remote_keep.json')))
except Exception:
    BLOCK_KEEP = []
BLOCK_MARGIN = 1.0              # board beyond each part body
TAB_R = 3.5                     # 2.4 mm of board between hole and edge, like the other screws
# v16 right half: the edge past the block screw is one straight run (tangent to the screw's TAB_R ring) carried up into a single
# arc that runs into the alt column's edge - no bump around the screw. line = (slope, offset) of x = slope*y + offset,
# xv = the alt column's edge, r = arc radius, p_from / p_to = outline points between which the edge is replaced
REM_EDGE_V16 = dict(line=(-0.4554, 34.5433), xv=35.55, r=16.0, p_from=(22.75, 25.8), p_to=(35.55, -5.7), step=0.25)   # v21: alt column 0.42 mm lower
TAB_ARC_R = 10.0                # v8: radius of the arc that blends each pinky-side screw tab into the key edge beside it (0 = plain round tab)
TAB_ARC = {2: ('P2', 1), 3: ('R0', -1)}   # screw index -> (key whose edge the arc leaves, -1 top edge / +1 bottom edge)
LNK_MAIN = {'Q1': (110.6, 32.5, 180.0), 'R5': (107.1, 33.0, 180.0)}   # link power switch, set by he_esdplace.py
LNK_REM = {'R5': (112.5, 7.0, 270.0)}
ESD_MAIN = [(107.1, 40.0, 0.0), (114.1, 32.5, 270.0), (107.6, 36.0, 270.0), (107.1, 44.0, 0.0)]   # set by he_esdplace.py (block coords)
ESD_REM = [(109.0, 21.5, 270.0), (104.0, 20.0, 270.0), (113.0, 21.5, 270.0), (105.0, 7.0, 180.0)]
GAIN = True            # v4: each line driver is a x3.14 amplifier with offset (Rf from output, Ra to +3V3A, Rb to GND)
GAIN_R = (('1k', 'C21190'), ('680R', 'C23228'), ('1.5k', 'C22843'))   # v6: same ratios as 10k/6.8k/15k, 10x lower for the 50 MHz amplifier
AMP = ('OPA365AIDBVR', 'C96626')   # v6: 50 MHz, zero-crossover RRIO, same SOT-23-5 pinout as the TLV9061 (10 MHz) it replaces
QUAD_ON_MAIN = False   # True: one quad driver on the left half; False: one TLV9061 per mux (like the right half)
QUAD_MAIN = (103.0, 18.0, 90.0); QUADC_MAIN = (100.0, 18.0, 90.0)   # left-half quad driver (block coords)
MUX_MAIN = [(96.0, 15.5, 90.0), (95.5, 30.5, 90.0), (97.5, 39.8, 90.0)]   # wire-length search (17x15 caps)
MUXC_MAIN = [(96.0, 10.5, 0.0), (95.5, 24.5, 0.0), (104.0, 40.0, 90.0)]
BUF_MAIN = {'u': [(95.5, 7.5, 270.0), (98.5, 24.5, 270.0), (103.0, 33.8, 270.0)], 'c': [(98.5, 8.5, 270.0), (101.5, 24.5, 270.0), (103.5, 30.8, 180.0)]}     # set by he_bufplace.py (block coords)
BUF_REM = {'u': [(101.0, 32.0, 270.0), (97.0, 20.0, 270.0), (95.5, 43.5, 180.0)], 'c': [(104.0, 32.0, 270.0), (94.0, 21.0, 270.0), (98.5, 44.0, 270.0)], 'r': [(105.5, 26.0, 270.0), (101.0, 9.5, 180.0), (101.0, 42.5, 180.0)]}     # set by he_bufplace.py (block coords)
J2_TILT = 90.0
# v2 (right half): muxes and line drivers under the keys, only the link socket and its protection left in a small tab.
# REM_ABS = {ref: (x, y, angle)} in right-board coords overrides the block placement; REM_TAB = parts the tab must hold.
REM_V2 = True
REM_ABS = {'C10': (49.651, 39.982, 262.0), 'C11': (65.768, 9.651, 82.0), 'C12': (99.707, 15.896, 15.0), 'C20': (34.500, 42.500, 270.0), 'C21': (45.194, 50.565, 15.0), 'C22': (54.536, 2.718, 352.0), 'C23': (100.778, 27.636, 195.0), 'J2': (26.500, 35.000, 270.0), 'R20': (41.605, 47.117, 195.0), 'R21': (57.539, 2.535, 15.0), 'R22': (98.580, 29.475, 262.0), 'R30': (47.317, 50.720, 285.0), 'R31': (52.030, 4.567, 82.0), 'R32': (102.683, 25.013, 285.0), 'R33': (45.317, 51.970, 195.0), 'R34': (52.780, 7.067, 172.0), 'R35': (101.433, 22.763, 15.0), 'R36': (50.067, 46.220, 15.0), 'R37': (50.530, 7.317, 262.0), 'R38': (101.183, 21.263, 15.0), 'R5': (36.250, 38.750, 270.0), 'U10': (45.500, 41.000, 262.0), 'U11': (61.000, 7.000, 172.0), 'U12': (96.000, 20.500, 285.0), 'U20': (44.817, 47.720, 105.0), 'U21': (54.780, 5.067, 352.0), 'U22': (99.933, 25.513, 195.0), 'U30': (37.500, 35.750, 180.0), 'U31': (31.500, 42.250, 180.0), 'U32': (31.500, 27.750, 180.0), 'U33': (27.250, 27.750, 180.0)}
REM_CHANS = {0: {1: 'A1', 2: 'I2', 3: 'A2', 4: 'T0', 5: 'T2', 6: 'T1'}, 1: {1: 'M1', 2: 'M2', 3: 'M0', 4: 'I1', 5: 'I0', 6: 'A0'}, 2: {1: 'R0', 2: 'P0', 3: 'R1', 4: 'P1', 5: 'R2', 6: 'P2'}}
REM_BUMP = True                 # v5: right block = one smooth bump around the link socket cluster (socket mirrors the left's)
MAIN_TAB = ('J2', 'U30', 'U31', 'U32', 'U33', 'Q1', 'R5')   # v5: link socket + clamps at the mirror image of the right's (block outline)
REM_TAB = ('J2', 'U30', 'U31', 'U32', 'U33', 'R5', 'C20')
# v2 (left half): muxes and line drivers under the keys too; the block keeps the controller, power and both sockets
MAIN_V2 = True
# v3: the right half's muxes are 74HC4051PW (TSSOP-16, LCSC C5645): smaller, so each sits closer to its keys.
# The left half keeps the SOIC-16 74HC4051D (C9386): there the smaller package gave no shorter wiring.
MAIN_ABS = {'C10': (79.195, 36.275, 180.0), 'C11': (31.570, 30.557, 188.0), 'C12': (68.725, 16.445, 270.0), 'C21': (82.042, 48.925, 188.0), 'C22': (22.782, 32.240, 188.0), 'C23': (60.825, 16.792, 0.0), 'J2': (105.500, 35.000, 90.0), 'Q1': (98.500, 42.500, 0.0), 'R30': (84.655, 46.725, 270.0), 'R31': (27.814, 31.731, 8.0), 'R32': (59.525, 10.655, 90.0), 'R33': (85.405, 44.475, 0.0), 'R34': (28.064, 33.231, 8.0), 'R35': (62.025, 18.155, 0.0), 'R36': (86.155, 46.725, 270.0), 'R37': (24.814, 25.731, 98.0), 'R38': (56.525, 17.655, 180.0), 'R5': (95.750, 38.500, 270.0), 'U10': (76.000, 40.500, 270.0), 'U11': (29.500, 25.000, 188.0), 'U12': (64.500, 11.000, 180.0), 'U20': (81.655, 46.725, 180.0), 'U21': (25.064, 29.231, 98.0), 'U22': (59.525, 14.155, 90.0), 'U30': (95.000, 35.000, 90.0), 'U31': (101.500, 27.750, 0.0), 'U32': (94.500, 31.500, 180.0), 'U33': (102.250, 42.250, 0.0)}
MAIN_CHANS = {0: {1: 'A1', 2: 'A2', 3: 'I2', 4: 'T2', 5: 'T0', 6: 'T1'}, 1: {1: 'R1', 2: 'R2', 3: 'R0', 4: 'P2', 5: 'P0', 6: 'P1'}, 2: {1: 'A0', 2: 'I1', 3: 'I0', 4: 'M2', 5: 'M0', 6: 'M1'}}

# 74HC4051 pins: 13 Y0, 14 Y1, 15 Y2, 12 Y3, 1 Y4, 5 Y5, 2 Y6, 4 Y7, 3 Z, 6 /E, 7 VEE, 8 GND, 11 S0, 10 S1, 9 S2, 16 VCC
MUX_Y = {0: '13', 1: '14', 2: '15', 3: '12', 4: '1', 5: '5', 6: '2', 7: '4'}
def mux_nets(k, chans, sel=('SEL0', 'SEL1', 'SEL2')):
    n = {'3': f'MUX{k}', '6': 'GND', '7': 'GND', '8': 'GND', '16': '+3V3A', '11': sel[0], '10': sel[1], '9': sel[2]}
    for ch, key in chans.items():
        n[MUX_Y[ch]] = f'K_{key}'
    return n

# RJ45 link (T568B twisted pairs 1-2, 3-6, 4-5, 7-8). Analog signals are never twisted with a switching select line:
#   1-2 SEL0/SEL1, 3-6 SEL2/+3V3A, 4-5 REM2/GND, 7-8 REM0/REM1; the cable shield is a second ground (SH)
# Link between the halves: full-featured USB-C cable (USB 3.x, 10 Gbps class). Every signal sits on wires that a flipped
# plug at either end maps onto the same signal, so the cable works either way round with no firmware help:
#   D+ pair -> SEL0, D- -> SEL1 (A6/B6 and A7/B7 are tied on the board, as in any USB-C socket), both SBU wires -> SEL2,
#   SuperSpeed pairs: both "+" wires of one pair group carry one analog line and both "-" wires the next, so a flip that
#   swaps TX1<->TX2 / RX1<->RX2 changes nothing; the cable's TX->RX crossover is fixed and accounted for below.
#   CC (A5/B5 tied): right half has 5.1k to GND; on the left it pulls the gate of the P-FET that powers the link (VLINK).
#   A PC (pull-up on CC, no 5.1k) or a charger never switches it on.
_G = 'GND'
LINK_MAIN = {'A1': _G, 'A12': _G, 'B1': _G, 'B12': _G, 'S1': _G, 'A3': _G,
             'A4': 'VLINK', 'A9': 'VLINK',              # a USB-C plug joins all four VBUS pins (and all GND pins) itself
             'A5': 'LCC', 'B5': 'LCC',                  # the cable has one CC wire: it lands on A5 or B5
             'A6': 'SELL0', 'B6': 'SELL0', 'A7': 'SELL1', 'B7': 'SELL1',   # the plug has one D+/D- pair: lands on row A or B
             'A8': 'SELL2', 'B8': 'SELL2',              # driven here on both SBU wires, so the far end needs only one
             # v15: SELL0-2 are the link's own select lines (controller PB0, PC5, PC4); the left muxes keep SEL0-2 (PC13-15),
             # so the firmware can switch the two halves' muxes at different moments
             'B11': 'REM0', 'B10': 'REM1',              # the right half drives both of its TX pairs alike: one RX pair is enough
             'A2': 'REM2'}                              # ... and both "+" wires of its RX pairs: one TX "+" is enough here
LINK_REM = {'A1': _G, 'A12': _G, 'B1': _G, 'B12': _G, 'S1': _G, 'A10': _G, 'B10': _G,
            'A4': '+3V3A', 'A9': '+3V3A', 'A5': 'LCC', 'B5': 'LCC',
            'A6': 'SEL0', 'B6': 'SEL0', 'A7': 'SEL1', 'B7': 'SEL1',
            'A8': 'SEL2',                               # the left half drives SEL2 onto both SBU wires
            'A2': 'REM0', 'B2': 'REM0', 'A3': 'REM1', 'B3': 'REM1',   # both TX pairs driven alike (+ = REM0, - = REM1)
            'B11': 'REM2', 'A11': 'REM2'}               # both RX "+" wires carry REM2, both "-" wires are ground


# v20 (17 x 15 pitch): parts and screws placed by hand under the keys ride along with the keys above them
# (layout.v19_shift); the electronics block, link tab and their parts stay where they were
from layout import v19_shift as _vs
def _mv(d, right):
    out = {}
    for r, (x, y, a) in d.items():
        dx, dy = _vs(x, y, right); out[r] = (round(x + dx, 3), round(y + dy, 3), a)
    return out
import layout as _L
if getattr(_L, 'HE_LAYOUT', 'col') == 'row':
    # v22 row-stagger: start every hand-placed part at its v20 (golden) spot; parts that clash with the new key layout are
    # moved by he_v22place.py to the nearest free spot that keeps their wiring short (saved in he_v22_place.json)
    _V20 = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'v20_abs.json')))
    MAIN_ABS = {k: tuple(v) for k, v in _V20['MAIN_ABS'].items()}
    REM_ABS = {k: tuple(v) for k, v in _V20['REM_ABS'].items()}
    try:
        _P = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'he_v22_place.json')))
        MAIN_ABS.update({k: tuple(v) for k, v in _P.get('MAIN_ABS', {}).items()})
        _V22_CHANS = {k: _P[k] for k in ('MAIN_CHANS', 'REM_CHANS') if k in _P}
        REM_ABS.update({k: tuple(v) for k, v in _P.get('REM_ABS', {}).items()})
    except Exception:
        _V22_CHANS = {}
    # screws: block, under the inner column's bottom corner (v20 spot), the pocket left of the pinky home key, the pocket
    # beside the inner column's top key, and the wedge between the bottom row and the thumbs (each 4.5+ mm from any switch)
    WEDGE = (48.0, 42.0)
    SCREWS = [(110.5, 3.511), (92.019, 40.257), (7.5, 13.0), (96.0, -1.0), WEDGE]
    TAB_IDX = (2, 3, 4)      # round board tabs around the edge screws (the top-left one sits at a notch on the right half)
    # electronics block slid toward the keys by BLOCK_DX (mm, negative = toward the keys on both halves): the block's own
    # parts (block coordinates) follow EOFF; the link-socket cluster and the block screw are moved by the same amount
    BLOCK_DX = _P.get('BLOCK_DX', 0.0) if isinstance(globals().get('_P'), dict) else 0.0
    EOFF = EOFF + BLOCK_DX
    _TABL = ('J2', 'U30', 'U31', 'U32', 'U33', 'Q1', 'R5')
    _TABR = ('J2', 'U30', 'U31', 'U32', 'U33', 'R5', 'C20')
    for _r in _TABL:
        if _r in MAIN_ABS: _x, _y, _a = MAIN_ABS[_r]; MAIN_ABS[_r] = (round(_x + BLOCK_DX, 3), _y, _a)
    for _r in _TABR:
        if _r in REM_ABS: _x, _y, _a = REM_ABS[_r]; REM_ABS[_r] = (round(_x - BLOCK_DX, 3), _y, _a)
    SCREWS[0] = (round(SCREWS[0][0] + BLOCK_DX, 3), SCREWS[0][1])
    SCREWS[3] = (round(max(91.7, SCREWS[3][0] + BLOCK_DX), 3), SCREWS[3][1])   # the top-right pocket screw moves with the block (4.2 mm from any switch at most)
    REM_H1 = (REM_H1[0] - BLOCK_DX, REM_H1[1])
    TAB_ARC = {}
    REM_EDGE_V16 = None      # the v16 hand-fitted right-half edge was shaped around the column layout
else:
    MAIN_ABS = _mv(MAIN_ABS, False)
    REM_ABS = _mv(REM_ABS, True)
    MAIN_ABS.update({'U11': (30.191, 25.949, 188.0), 'C23': (61.23, 16.902, 0.0)})   # v21: nudged clear after the keywell stagger shift
    def _ms(p):
        dx, dy = _vs(p[0], p[1], False, reach=16.0); return (round(p[0] + dx, 3), round(p[1] + dy, 3))
    WEDGE = _ms(WEDGE)
    SCREWS = [_ms(p) for p in SCREWS]

_MAIN_TAB_POLY = None
_MAIN_YMAX = None

class HEBoard:
    def __init__(self, name):
        self.name = name
        self.main = name == 'he_main'
        self.fps = []                       # (ref, fp, (x, y, angle), {pad: net}, value, lcsc)
        self.segs, self.vias = [], []
        keys = keys_left()
        if not self.main:
            keys = [(n, MIRROR_X - x, y, -a) for n, x, y, a in keys]
        self.keys = keys
        self.zone = self.zone_rect()
        p2 = [k for k in keys if k[0] == 'P2'][0]
        self.key_hole = xf(p2[1], p2[2], p2[3], 0.0, 10.6)
        p0 = [k for k in keys if k[0] == 'P0'][0]
        self.key_hole_top = xf(p0[1], p0[2], p0[3], 0.0, -10.6)   # 4th screw: tab above the top pinky key
        self.place_keys()
        self.place_electronics()
        self._abs()
        self.mux_at = [f[2] for f in self.fps if f[0] in ('U10', 'U11', 'U12')]
        self.assign_mux_channels()
        self._abs()
        self.outline = self.make_outline()
        self.place_holes()
        self.nets = ['']
        for f in self.fps:
            for n in f[3].values():
                if n and n not in self.nets: self.nets.append(n)
        self.h = {'outline': self.outline}

    def _abs(self):
        if self.main and not MAIN_V2 or not self.main and not REM_V2: return
        D = MAIN_ABS if self.main else REM_ABS
        for i, f in enumerate(self.fps):
            if f[0] in D: self.fps[i] = (f[0], f[1], tuple(D[f[0]]), *f[3:])

    def X(self, x):                         # electronics coordinates are written for the left half
        return x + EOFF if self.main else MIRROR_X - x - EOFF
    def E(self, x, y):                      # left-half block coords -> board: tilt about EPIV, shift, mirror for the right half
        tx, ty = xf(EPIV[0], EPIV[1], EANG, x - EPIV[0], y - EPIV[1])
        return self.X(tx), ty
    def A(self, a):
        return a if self.main else (-a) % 360

    def zone_rect(self):
        x0, x1, y0, y1 = (101.0, 123.5, ZONE_Y0, ZONE_Y1) if self.main else REM_ZONE
        z = [self.E(x0, y0), self.E(x1, y0), self.E(x1, y1), self.E(x0, y1)]
        if self.main:       # outer edge kept straight down from the top corner (the tilt would pull it in and
            z[2] = (z[1][0], z[2][1])   # leave no room for the RJ45); the board gets no wider
        return z

    def add(self, ref, fp, x, y, a, nets, value, lcsc=''):
        self.fps.append((ref, fp, (x, y, a), nets, value, lcsc))

    # ------------------------------------------------------------------ keys
    def place_keys(self):
        sw = F.he_switch()
        for i, (n, x, y, a) in enumerate(self.keys):
            a = a if self.main else (a + SW_ROT_REM) % 360      # right half: switch turned so its posts mirror the left's
            self.add(f'SW{i + 1}', sw, x, y, a, {}, n)
            sx, sy = xf(x, y, a, *F.SENSOR_AT)
            self.add(f'HS{i + 1}', F.sot23(3), sx, sy, a, {'1': '+3V3A', '2': f'KS_{n}', '3': 'GND'}, 'DRV5055A4QDBZR', 'C266123')
            # 220 R between the sensor output and its 4.7 nF: TI says never load the DRV5055 output with a bare
            # capacitor; the RC (154 kHz) stays far above the sensor's 20 kHz bandwidth and the C is the mux charge bucket
            rx, ry = xf(x, y, a, 2.85, 4.75)
            self.add(f'RK{i + 1}', F.c0603(), rx, ry, (a + 90) % 360, {'1': f'KS_{n}', '2': f'K_{n}'}, '220R', 'C22962')
            bx, by = xf(x, y, a, -2.4, 7.2)
            self.add(f'CB{i + 1}', F.c0603(), bx, by, a % 360, {'1': '+3V3A', '2': 'GND'}, '100nF', 'C1591')
            fx_, fy_ = xf(x, y, a, 2.4, 7.2)
            self.add(f'CF{i + 1}', F.c0603(), fx_, fy_, a % 360, {'1': f'K_{n}', '2': 'GND'}, '4.7nF C0G', 'C85980')

    # ------------------------------------------------------------------ electronics
    def place_electronics(self):
        X, A = self.X, self.A
        def add(ref, f, x, y, a, nets, val, lc=''):
            px, py = self.E(x, y)
            self.add(ref, f, px, py, A(a + EANG), nets, val, lc)
        if self.main:
            mux_at, cap_at = MUX_MAIN, MUXC_MAIN
        else:       # the passive half has room: spread the muxes so every channel pin can be reached
            mux_at, cap_at = REM_MUX, REM_CAP
        self.mux_at = [(*self.E(x, y), A(a + EANG)) for x, y, a in mux_at]
        for k, ((x, y, a), (cx, cy, ca)) in enumerate(zip(mux_at, cap_at)):
            _soic = self.main and getattr(__import__('layout'), 'HE_LAYOUT', 'col') != 'row'   # v22: TSSOP on both halves (no SOIC-sized gap between row-stagger keys)
            add(f'U{10 + k}', F.soic16() if _soic else F.tssop16(), x, y, a, {}, '74HC4051D' if _soic else '74HC4051PW', 'C9386' if _soic else 'C5645')     # nets filled in later
            add(f'C{10 + k}', F.c0603(), cx, cy, ca, {'1': '+3V3A', '2': 'GND'}, '100nF', 'C1591')
        # RJ45 link at the bottom edge, cable straight down
        if self.main:
            add('J2', F.usbc24(), *J2_MAIN, J2_TILT, dict(LINK_MAIN), '12401610E4#2A', 'C9900018430')
            add('Q1', F.sot23(3), *LNK_MAIN['Q1'], {'1': 'LCC', '2': '+3V3A', '3': 'VLINK'}, 'AO3401A', 'C15127')   # 1 G, 2 S, 3 D
            add('R5', F.c0603(), *LNK_MAIN['R5'], {'1': 'LCC', '2': '+3V3A'}, '22k', 'C31850')
        else:       # a connector cannot be mirrored: placed in the right half's own frame
            self.add('J2', F.usbc24(), *self.E(*J2_REM), (A(EANG) + J2_REM_ROT) % 360, dict(LINK_REM), '12401610E4#2A', 'C9900018430')
            add('R5', F.c0603(), *LNK_REM['R5'], {'1': 'LCC', '2': 'GND'}, '5.1k', 'C23186')
        if not self.main:
            add('C20', F.c0805(), *REM_C20, {'1': '+3V3A', '2': 'GND'}, '10uF', 'C15850')
            return
        _add = add
        def add(ref, f, x, y, a, nets, val, lc=''):
            _add(ref, f, x, y + PWR_DY, a, nets, val, lc)
        # USB-C at the top edge, socket facing up
        usb = {p: 'GND' for p in ('A1', 'B1', 'A12', 'B12', 'S1')}
        usb.update({'A4': 'VBUS', 'B4': 'VBUS', 'A9': 'VBUS', 'B9': 'VBUS', 'A5': 'CC1', 'B5': 'CC2',
                    'A6': 'DP_C', 'B6': 'DP_C', 'A7': 'DM_C', 'B7': 'DM_C'})
        add('J1', F.usbc_hro(), 113.0, -10.4, 180.0, usb, 'TYPE-C-31-M-12', 'C165948')
        add('R1', F.c0603(), 106.5, -8.0, 90.0, {'1': 'CC1', '2': 'GND'}, '5.1k', 'C23186')
        add('R2', F.c0603(), 119.5, -8.0, 90.0, {'1': 'CC2', '2': 'GND'}, '5.1k', 'C23186')
        # USBLC6-2SC6: 1 IO1, 2 GND, 3 IO2, 4 IO2, 5 VBUS, 6 IO1  (D lines pass straight through)
        add('U1', F.sot23(6), 113.0, -1.2, 90.0, {'1': 'DM_C', '6': 'DM', '2': 'GND', '5': 'VBUS', '3': 'DP_C', '4': 'DP'},
            'USBLC6-2SC6', 'C7519')
        add('F1', F.c0805(), 106.0, -2.0, 90.0, {'1': 'VBUS', '2': '+5V'}, 'BSMD0805-050-24V', 'C910822')
        # TLV75733 (SOT-23-5): 1 IN, 2 GND, 3 EN, 4 NC, 5 OUT  -> +3V3A (sensors, muxes, VDDA)
        add('U2', F.sot23(5), 106.0, 3.0, 0.0, {'1': '+5V', '2': 'GND', '3': '+5V', '5': '+3V3A'}, 'TLV75733PDBVR', 'C485517')
        add('C1', F.c0603(), 102.8, 3.0, 90.0, {'1': '+5V', '2': 'GND'}, '2.2uF', 'C23630')
        add('C2', F.c0603(), 109.2, 3.0, 90.0, {'1': '+3V3A', '2': 'GND'}, '2.2uF', 'C23630')
        # XC6206 (SOT-23): 1 VSS, 2 VOUT, 3 VIN -> +3V3 (MCU digital)
        add('U3', F.sot23(3), 117.2, 2.4, 0.0, {'1': 'GND', '2': '+3V3', '3': '+5V'}, 'XC6206P332MR-G', 'C5446')
        add('C3', F.c0603(), 120.2, 2.4, 90.0, {'1': '+5V', '2': 'GND'}, '1uF', 'C15849')
        add('C4', F.c0603(), 122.2, 2.4, 90.0, {'1': '+3V3', '2': 'GND'}, '1uF', 'C15849')
        add('C9', F.c0805(), 121.2, -2.4, 90.0, {'1': '+3V3', '2': 'GND'}, '10uF', 'C15850')
        # MCU (on the back, rotated so the USB pins face the USB-C)
        m = {'1': '+3V3', '36': '+3V3', '64': '+3V3', '31': 'GND', '63': 'GND', '12': 'GND', '13': '+3V3A',
             '2': 'SEL0', '3': 'SEL1', '4': 'SEL2', '5': 'HEXT_IN', '6': 'HEXT_OUT', '7': 'NRST',
             '26': 'SELL0', '25': 'SELL1', '24': 'SELL2',                 # v15: link select lines on PB0, PC5, PC4
             '14': 'REM0', '15': 'REM1', '16': 'REM2', '17': 'MUX0', '20': 'MUX1', '21': 'MUX2',   # link lines enter the side facing the socket, mux lines the side facing the muxes
             '33': 'OTG_R', '34': 'DM', '35': 'DP', '46': 'SWDIO', '49': 'SWCLK', '55': 'SYNC', '60': 'BOOT0'}
        add('U4', F.lqfp64_7x7(), 113.0, 12.5, 270.0, m, 'AT32F405RCT7-7', 'C19674180')
        add('R3', F.c0603(), 108.0, 6.6, 90.0, {'1': 'OTG_R', '2': 'GND'}, '12k', 'C22790')
        add('C5', F.c0603(), 113.4, 6.2, 0.0, {'1': '+3V3', '2': 'GND'}, '100nF', 'C1591')
        add('C6', F.c0603(), 119.4, 15.6, 90.0, {'1': '+3V3', '2': 'GND'}, '100nF', 'C1591')
        add('C7', F.c0603(), 119.4, 19.2, 90.0, {'1': '+3V3', '2': 'GND'}, '100nF', 'C1591')
        add('C8', F.c0603(), 108.4, 19.0, 90.0, {'1': '+3V3A', '2': 'GND'}, '1uF', 'C15849')    # VDDA
        # v8: the controller datasheet asks for 100 nF + 1 uF on VDDA; this one sits right under the VDDA/VSSA pins (13/12) and is
        # joined to them by direct tracks (he_route.vdda_breakout), since VDDA is also the converter's reference
        add('C18', F.c0603(), 111.725, 19.05, 0.0, {'1': '+3V3A', '2': 'GND'}, '100nF', 'C1591')
        # crystal + load caps (12 MHz, CL 20 pF -> 2 x 30 pF)
        add('Y1', F.crystal3225(), 114.4, 21.6, 0.0, {'1': 'HEXT_IN', '2': 'GND', '3': 'HEXT_OUT', '4': 'GND'}, '12MHz', 'C9002')
        add('C15', F.c0603(), 117.6, 22.0, 90.0, {'1': 'HEXT_IN', '2': 'GND'}, '30pF', 'C1658')
        add('C16', F.c0603(), 111.2, 22.0, 90.0, {'1': 'HEXT_OUT', '2': 'GND'}, '30pF', 'C1658')
        # reset / boot
        add('C17', F.c0603(), 106.4, 19.0, 90.0, {'1': 'NRST', '2': 'GND'}, '100nF', 'C1591')
        add('R4', F.c0603(), 120.6, 12.4, 90.0, {'1': 'BOOT0', '2': 'GND'}, '10k', 'C25804')
        # no buttons: first flash = bridge TP5 (BOOT0) to TP4 (+3V3) while plugging in USB; NRST has its own pull-up + C17
        for i, (n, x, y) in enumerate([('SWDIO', 122.4, 8.0), ('SWCLK', 122.4, 10.0), ('GND', 122.4, 12.0),
                                       ('+3V3', 122.4, 14.0), ('BOOT0', 122.4, 16.0),
                                       ('SYNC', 122.4, 18.0)]):     # PB3 (SWO): scope sync / timing trace for latency tests
            add(f'TP{i + 1}', F.test_pad(1.2), x, y, 0.0, {'1': n}, n)

    def assign_mux_channels(self):
        """each key to the nearest mux with a free channel (greedy, nearest pairs first)"""
        free = {k: list(range(8)) for k in range(3)}
        pairs = sorted((math.hypot(kx - mx, ky - my), n, k) for n, kx, ky, _ in self.keys for k, (mx, my, _) in enumerate(self.mux_at))
        done, chans = set(), {0: {}, 1: {}, 2: {}}
        for d, n, k in pairs:
            if n in done or not free[k]: continue
            ch = free[k].pop(0); chans[k][ch] = n; done.add(n)
        CH = (MAIN_CHANS if MAIN_V2 else {}) if self.main else (REM_CHANS if REM_V2 else {})
        if getattr(__import__('layout'), 'HE_LAYOUT', 'col') == 'row':      # v22: channels solved by he_v22chans.py
            CH = (_V22_CHANS.get('MAIN_CHANS') if self.main else _V22_CHANS.get('REM_CHANS')) or CH
        if CH:     # v2: channel order picked per pin geometry (shortest sensor wires)
            chans = {int(k): {int(c): n for c, n in v.items()} for k, v in CH.items()}; done = {n for v in chans.values() for n in v.values()}
        assert len(done) == len(self.keys)
        self.chans = chans
        out = ['MUX0', 'MUX1', 'MUX2'] if self.main else ['REM0', 'REM1', 'REM2']
        for k in range(3):
            ref = f'U{10 + k}'
            i = [j for j, f in enumerate(self.fps) if f[0] == ref][0]
            r, fp_, at, _, v, l = self.fps[i]
            nets = mux_nets(k, chans[k]); nets['3'] = f'MX{k}'      # mux output -> line-driver input
            self.fps[i] = (r, fp_, at, nets, v, l)
        self.place_buffers(out)
        self.place_esd()

    def place_buffers(self, out):
        """One TLV9061 unity-gain line driver per mux, right at the mux output: the ADC sample capacitor (left half) and
        the Cat6 cable (right half) no longer share charge with the 4.7 nF sensor capacitors, so each mux step settles
        in about 1 us instead of ~4 us and no reading carries part of the previous key's voltage.
        TLV9061 SOT-23-5: 1 OUT, 2 V-, 3 IN+, 4 IN-, 5 V+."""
        A = self.A
        def add(ref, f, x, y, a, nets, val, lc=''):
            px, py = self.E(x, y)
            self.add(ref, f, px, py, A(a + EANG), nets, val, lc)
        if self.main and QUAD_ON_MAIN:   # left half option: one TLV9064 quad between the three muxes and the MCU's ADC pins
            n = {'4': '+3V3A', '11': 'GND', '12': 'GND', '13': 'OA4', '14': 'OA4'}
            for k, (pin_in, pin_neg, pin_out) in enumerate((('3', '2', '1'), ('5', '6', '7'), ('10', '9', '8'))):
                n[pin_in] = f'MX{k}'; n[pin_neg] = out[k]; n[pin_out] = out[k]
            add('U20', F.tssop14(), *QUAD_MAIN, n, 'TLV9064IPWR', 'C779410')
            add('C21', F.c0603(), *QUADC_MAIN, {'1': '+3V3A', '2': 'GND'}, '100nF', 'C1591')
            return
        P = BUF_MAIN if self.main else BUF_REM
        for k in range(3):
            drv = out[k] if self.main else f'RB{k}'
            add(f'U2{k}', F.sot23(5), *P['u'][k], {'1': drv, '4': f'FB{k}' if GAIN else drv, '3': f'MX{k}', '2': 'GND', '5': '+3V3A'}, *(AMP if GAIN else ('TLV9061IDBVR', 'C398358')))
            if GAIN:   # Vout = 3.14 Vin - 2.14 x 0.688 VCC: the unused half of the bipolar sensor's range is removed
                for j, other in enumerate((drv, '+3V3A', 'GND')):
                    add(f'R3{k + 3 * j}', F.c0603(), *P['u'][k], {'1': f'FB{k}', '2': other}, *GAIN_R[j])
            add(f'C2{k + 1}', F.c0603(), *P['c'][k], {'1': '+3V3A', '2': 'GND'}, '100nF', 'C1591')
            if not self.main:   # 100 ohm isolation: keeps the driver stable into ~150 pF of cable
                add(f'R2{k}', F.c0603(), *P['r'][k], {'1': drv, '2': out[k]}, '100R', 'C22775')

    def place_esd(self):
        """USBLC6-2SC6 ESD clamps on every Cat6 signal line, right at the RJ45 (both halves): a spark from plugging the
        cable in with USB connected goes to the clamp, not the MCU / muxes / drivers. ~3 pF per line on lines that are
        driven (select outputs, line-driver outputs), so no effect on settling or noise. Lines pass straight through
        (pins 1-6 and 3-4 are the same line). 1 IO1, 2 GND, 3 IO2, 4 IO2, 5 VBUS, 6 IO1."""
        A = self.A
        P = ESD_MAIN if self.main else ESD_REM
        S = 'SELL' if self.main else 'SEL'                        # v15: on the left board the link has its own select nets
        for k, (a, b) in enumerate(((S + '0', S + '1'), ('REM0', 'REM1'), (S + '2', 'REM2'), ('LCC', None))):
            x, y, ang = P[k]
            px, py = self.E(x, y)
            n = {'1': a, '6': a, '2': 'GND', '5': '+3V3A'}
            if b: n.update({'3': b, '4': b})
            self.add(f'U3{k}', F.sot23(6), px, py, A(ang + EANG), n,
                     'USBLC6-2SC6', 'C7519')

    # ------------------------------------------------------------------ outline / holes
    def make_outline(self):
        polys = [rrect_poly(x, y, 8.1, 8.1, a) for _, x, y, a in self.keys]
        z = self.block_hull() if TIGHT_BLOCK else self.zone
        polys.append(z if self.main else z[::-1])
        if self.main and MAIN_TAB: polys.append(self.tab_hull())     # v5: link socket cluster, joined to the block by a smooth inside corner
        if not self.main and REM_MATCH_TAB:
            global _MAIN_TAB_POLY
            if _MAIN_TAB_POLY is None: _MAIN_TAB_POLY = HEBoard('he_main').tab_hull()
            polys.append([(MIRROR_X - x, y) for x, y in _MAIN_TAB_POLY][::-1])
        for i in TAB_IDX:
            hx, hy = SCREWS[i] if self.main else (MIRROR_X - SCREWS[i][0], SCREWS[i][1])
            tab = [(hx + TAB_R * math.cos(t * math.pi / 24), hy + TAB_R * math.sin(t * math.pi / 24)) for t in range(48)]
            if TAB_ARC_R and i in TAB_ARC:        # v8: the tab flows out of the neighbouring key edge as one arc (no separate bump)
                from scipy.spatial import ConvexHull
                tab += self.tab_arc(*TAB_ARC[i], (hx, hy))
                tab = [tab[j] for j in ConvexHull(tab).vertices]
            polys.append(tab)
        ol = gen.smooth_outline(polys)
        if not self.main and REM_EDGE_V16: ol = self.swoop_edge(ol)
        if not self.main:      # v20: the outline grid can leave the right half 0.1 mm lower than the left at the thumb corner;
            global _MAIN_YMAX   # the right half is never bigger than the left, so clip it to the left's bottom edge
            if _MAIN_YMAX is None: _MAIN_YMAX = max(p[1] for p in HEBoard('he_main').outline)
            ol = [(x, min(y, _MAIN_YMAX)) for x, y in ol]
        return ol

    def swoop_edge(self, ol):
        """v16: replace the stretch of outline between p_from and p_to by a straight line and one arc (see REM_EDGE_V16)"""
        c = REM_EDGE_V16; a1, a0 = c['line']; xv, R = c['xv'], c['r']
        near = lambda p: min(range(len(ol)), key=lambda i: math.hypot(ol[i][0] - p[0], ol[i][1] - p[1]))
        i0, i1 = near(c['p_from']), near(c['p_to'])
        assert math.hypot(ol[i0][0] - c['p_from'][0], ol[i0][1] - c['p_from'][1]) < 1e-6 and math.hypot(ol[i1][0] - c['p_to'][0], ol[i1][1] - c['p_to'][1]) < 1e-6 and i0 < i1
        diag = lambda y: (a1 * y + a0, y)
        n = math.hypot(a1, 1.0); ux, uy = a1 / n, 1.0 / n            # along the line, downwards
        yi = (xv - a0) / a1                                           # where the line meets the column edge
        T = R * math.tan(math.atan(-a1) / 2)
        pv = (xv, yi - T); pd = (xv + ux * T, yi + uy * T); cx, cy = xv - R, yi - T
        assert abs(math.hypot(pd[0] - cx, pd[1] - cy) - R) < 1e-6 and pv[1] >= ol[i1][1] - 1e-9
        aa = math.atan2(pd[1] - cy, pd[0] - cx); ab = math.atan2(pv[1] - cy, pv[0] - cx); da = (ab - aa + math.pi) % (2 * math.pi) - math.pi
        m = max(8, int(abs(da) * R / c['step']))
        arc = [(cx + R * math.cos(aa + da * t / m), cy + R * math.sin(aa + da * t / m)) for t in range(m + 1)]
        new = [diag(ol[i0][1])] + arc
        return list(ol[:i0]) + [(round(x, 4), round(y, 4)) for x, y in new] + list(ol[i1:])

    def tab_arc(self, key, vsign, screw, n=40):
        """points of a convex arc (radius TAB_ARC_R) that leaves the key's top (vsign -1) or bottom (+1) edge tangentially
        and wraps the screw's TAB_R circle; only adds board, the full TAB_R of material around the hole stays"""
        k = [q for q in self.keys if q[0] == key][0]
        t = math.radians(k[3]); dx, dy = screw[0] - k[1], screw[1] - k[2]
        best = None
        for sg in (1, -1):                                  # key-local coordinates of the screw (inverse of xf)
            us = dx * math.cos(sg * t) + dy * math.sin(sg * t); vs = -dx * math.sin(sg * t) + dy * math.cos(sg * t)
            bx, by = xf(k[1], k[2], k[3], us, vs)
            e = math.hypot(bx - screw[0], by - screw[1])
            if best is None or e < best[0]: best = (e, us, vs)
        e, us, vs = best
        assert e < 1e-6
        R = TAB_ARC_R; vc = vsign * (8.1 - R); d = R - TAB_R
        uc = us - math.copysign(math.sqrt(max(0.0, d * d - (vc - vs) ** 2)), us)      # arc centre, towards the key
        a0 = math.atan2(vsign * R, 0.0)                     # where the arc leaves the key edge
        a1 = math.atan2(vs - vc, us - uc)                   # where it meets the screw circle
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        return [xf(k[1], k[2], k[3], uc + R * math.cos(a0 + da * j / n), vc + R * math.sin(a0 + da * j / n)) for j in range(n + 1)]

    def tab_hull(self):
        """v5 left: convex hull of the link socket cluster (MAIN_TAB) + margin; the socket mouth keeps its exact edge"""
        import he_bodies
        from scipy.spatial import ConvexHull
        pts = []
        for ref, fp, at, *_ in self.fps:
            if ref not in MAIN_TAB: continue
            poly = he_bodies.body(ref, fp, at)
            m = 0.0 if ref == 'J2' else BLOCK_MARGIN
            pts += [(x + dx * m, y + dy * m) for x, y in poly for dx in (-1, 1) for dy in (-1, 1)]
        h = ConvexHull(pts)
        return [tuple(pts[i]) for i in h.vertices]

    def block_hull(self):
        """convex hull of every electronics part body (+ BLOCK_MARGIN), the alt column's keys and the block screw's
        head ring; the socket mouths keep their exact edge position"""
        import he_bodies
        from scipy.spatial import ConvexHull
        pts = []
        for ref, fp, at, *_ in self.fps:
            if ref.startswith(('SW', 'HS', 'RK', 'CB', 'CF')) or (ref.startswith('H') and not ref.startswith('HS')): continue
            if not self.main and REM_V2 and ref not in REM_TAB: continue
            if self.main and MAIN_V2 and ref in MAIN_ABS and ref not in MAIN_TAB: continue      # parts moved under the keys stay out of the block
            if self.main and MAIN_TAB and ref in MAIN_TAB: continue     # v5: the link cluster gets its own outline piece (tab_hull)
            poly = he_bodies.body(ref, fp, at)
            if not poly: continue
            m = 0.0 if ref in ('J1', 'J2') else BLOCK_MARGIN
            pts += [(x + dx * m, y + dy * m) for x, y in poly for dx in (-1, 1) for dy in (-1, 1)]
        if self.main:       # PC USB-C: its mouth stays on the top edge
            j1 = [f for f in self.fps if f[0] == 'J1'][0][2]
            pts += [(j1[0] + dx, self.zone[0][1]) for dx in (-5.0, 5.0)]
        if not (not self.main and REM_BUMP):     # v5 right: the bump wraps only the socket cluster, not the alt column
            for n, x, y, a in self.keys:
                if n[0] == 'A': pts += rrect_poly(x, y, 8.1, 8.1, a)
        if self.main or REM_BLOCK_SCREW:
            hx, hy = self.screws()[0]
            pts += [(hx + TAB_R * math.cos(t * math.pi / 12), hy + TAB_R * math.sin(t * math.pi / 12)) for t in range(24)]
        h = ConvexHull(pts)
        hull = [tuple(pts[i]) for i in h.vertices]
        if not BLOCK_CLOSE_R or self.main or REM_BUMP: return hull
        return self._curved_block(hull)

    def _curved_block(self, hull):
        """right block edge = one swoop: x = cx - a*(1 - |(y - cy)/b|^n)^(1/n), a superellipse side fitted (he_swoop.py)
        as tight as possible around every part, its routed copper and the screw ring, with its flattest point on the
        link socket's face. No straight runs or bumps along it; it ends in the alt column's top edge and the thumbs."""
        cy, a, cx, nt, bt, nb, bb = SWOOP
        top = min(p[1] for n_, x_, y_, a_ in self.keys if n_[0] == 'A' for p in rrect_poly(x_, y_, 8.1, 8.1, a_))
        y0 = max(top, cy - bt); y1 = cy + bb
        def fx(y):
            n, b = (nt, bt) if y < cy else (nb, bb)
            return cx - a * max(0.0, 1 - (abs(y - cy) / b) ** n) ** (1 / n)
        ys = [y0 + (y1 - y0) * i / 600 for i in range(601)]
        pts = [(fx(y), y) for y in ys]
        xr = max(p[0] for p in hull) + 2
        return pts + [(xr, y1), (xr, y0)]

    def screws(self):
        if self.main: return list(SCREWS)
        sc = [(MIRROR_X - x, y) for x, y in SCREWS]
        if not REM_BLOCK_SCREW: return sc[1:]
        if REM_H1: sc[0] = tuple(REM_H1)
        return sc

    def place_holes(self):
        self.holes = []
        for i, (x, y) in enumerate(self.screws()):
            self.add(f'H{i + 1}', F.mount_hole(), x, y, 0.0, {}, 'M2')
            self.holes.append((x, y))
        self.ties = []      # 2026-12-18: the aluminium case clamps the board; the plate tie pins (TIES / TIES_REM) are gone
        for i, (x, y) in enumerate(self.ties):
            self.add(f'HT{i + 1}', F.tie_pin(), x, y, 0.0, {}, 'tie pin')

    def netid(self, n): return self.nets.index(n)
