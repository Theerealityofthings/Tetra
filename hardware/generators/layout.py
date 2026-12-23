"""Key layout + geometry helpers (KiCad convention: y down, positive angle = counter-clockwise on screen)."""
import math

def xf(fx, fy, ang, lx, ly):
    """local footprint point -> board point"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return fx + lx * c + ly * s, fy - lx * s + ly * c

def rrect_poly(cx, cy, hw, hh, ang, x0=None, x1=None):
    x0 = -hw if x0 is None else x0; x1 = hw if x1 is None else x1
    return [xf(cx, cy, ang, x, y) for x, y in [(x0, -hh), (x1, -hh), (x1, hh), (x0, hh)]]

def sat_overlap(p, q, gap=0.0):
    """True if convex polygons p, q are closer than gap (approx: separating axis with margin)"""
    for poly in (p, q):
        for i in range(len(poly)):
            ax, ay = poly[i]; bx, by = poly[(i + 1) % len(poly)]
            nx, ny = by - ay, ax - bx; L = math.hypot(nx, ny); nx /= L; ny /= L
            pa = [x * nx + y * ny for x, y in p]; qa = [x * nx + y * ny for x, y in q]
            if max(pa) + gap <= min(qa) or max(qa) + gap <= min(pa):
                return False
    return True

# ----------------------------------------------------------------- PARAMETERS (left half)
# Each finger column: home (middle-row) key centre and splay angle (deg, + tilts the top outward/left)
COLUMNS = {                                 # Ben Vallack / Ergogen style: pinky dropped, middle highest
    'P': ((19.0, 24.0), 8.0),
    'R': ((36.45, 13.0), 4.0),
    'M': ((55.0, 8.5), 0.0),
    'I': ((73.6, 12.0), -4.0),
}
SY = 17.0                                   # key pitch along a column (17 x 17 mm: tightest pitch for off-the-shelf
                                            # Choc v1 caps -- CFX 16.5 x 16.5 mm, 0.5 mm gaps)
CAP = 8.25                                  # keycap half-size
SX = 17.0                                   # pitch from the index column to the inner alt column
THUMB_ANGLE = -15.0                        # straight thumb row, tilted down toward the inside of the hand
_T1 = (79.6, 52.0)                          # middle thumb key; the row runs along THUMB_ANGLE at 17 mm pitch
_D = (math.cos(math.radians(-THUMB_ANGLE)), math.sin(math.radians(-THUMB_ANGLE)))
THUMBS = [((round(_T1[0] + k * 17 * _D[0], 3), round(_T1[1] + k * 17 * _D[1], 3)), THUMB_ANGLE) for k in (-1, 0, 1)]
PICO = (113.0, 13.5)                        # Pico centre (mounted underneath, USB at top edge)
LINK = (113.0, 43.0)                        # split-link header (underneath)
PORT = (96.0, 44.0, -15.0)                  # typing_left: 6-pin stick-module port (underneath, in the gap above the thumb row)
STICK = ((79.6, 54.0), -15.0)               # gaming: TMR thumbstick (ALPS RKJXV footprint) at the middle thumb key, on the thumb row
                                            # key was, rotated with the thumb arc
# gaming: Azeron-style thumb -- the stick sits where the thumb rests (the middle thumb key's spot) and two thumb
# keys flank it on the same row, far enough out (21.5 mm) that the stick cap never covers them; the thumb
# hops off the stick to press them, as on the Azeron thumb module
GAME_THUMB_OFF = 21.5
GAMING_THUMBS = [(f'T{i}', round(STICK[0][0] + k * GAME_THUMB_OFF * _D[0], 3), round(STICK[0][1] + k * GAME_THUMB_OFF * _D[1], 3), STICK[1])
                 for i, k in ((0, -1), (2, 1))]
MIRROR_X = 132.0                            # right half: x' = MIRROR_X - x, angle' = -angle

def keys_left():
    keys = []
    (ix, iy), ia = COLUMNS['I']
    for i, dy in enumerate((-SY / 2, SY / 2)):          # alt column: inward of index, centred on home row
        x, y = xf(ix, iy, ia, SX, dy)
        keys.append((f'A{i}', x, y, ia))
    for c in 'PRMI':
        (hx, hy), a = COLUMNS[c]
        for r in range(3):
            x, y = xf(hx, hy, a, 0, (r - 1) * SY)
            keys.append((f'{c}{r}', x, y, a))
    for i, ((x, y), a) in enumerate(THUMBS):
        keys.append((f'T{i}', x, y, a))
    return keys

def stick_area(stick):
    (x, y), a = stick
    return [xf(x, y, a, px, py) for px, py in [(-11, -11), (11, -11), (11, 17.5), (-11, 17.5)]]

# underside of a key: switch posts/pegs/pins (+-6.35) and the hot-swap socket (pads out to x = +9.6)
KEY_BACK = (-6.6, 10.0, -7.6, 7.6)          # local x0, x1, y0, y1

def key_back(k):
    x0, x1, y0, y1 = KEY_BACK
    return [xf(k[1], k[2], k[3], x, y) for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]

def bodies(keys, pico, link, stick=None, port=None):
    """named convex outlines with the side they occupy: 'F' front, 'B' back, 'FB' both"""
    out = [(k[0], 'F', rrect_poly(k[1], k[2], CAP, CAP, k[3])) for k in keys]
    out += [(k[0] + '.back', 'Bk', key_back(k)) for k in keys]
    out.append(('PICO', 'B', rrect_poly(pico[0], pico[1], 10.5, 25.5, 0)))
    out.append(('LINK', 'B', rrect_poly(link[0], link[1], 5.4, 1.6, 0)))
    if stick:
        out.append(('STICK', 'FB', stick_area(stick)))
    if port:
        out.append(('PORT', 'B', rrect_poly(port[0], port[1], 7.9, 1.6, port[2])))
    return out

def overlaps(bs, gap=0.3):
    """front parts vs front parts, back parts vs back parts (key undersides vs each other are left to the
    copper/hole clearance check, which knows the real pad and hole shapes)"""
    bad = []
    for i in range(len(bs)):
        for j in range(i + 1, len(bs)):
            si, sj = bs[i][1], bs[j][1]
            if si == 'Bk' and sj == 'Bk': continue
            if not (set(si.replace('k', '')) & set(sj.replace('k', ''))): continue
            if sat_overlap(bs[i][2], bs[j][2], gap):
                bad.append((bs[i][0], bs[j][0]))
    return bad

if __name__ == '__main__':
    k = keys_left()
    for kk in k: print(kk[0], round(kk[1], 2), round(kk[2], 2), kk[3])
    print('typing overlaps:', overlaps(bodies(k, PICO, LINK)))
    print('gaming overlaps:', overlaps(bodies([q for q in k if q[0][0] != 'T'] + GAMING_THUMBS, PICO, LINK, STICK)))

# ---------------------------------------------------------------- plug-in stick module (typing_left + 3 thumb keys)
# Azeron-style: the stick hovers raised just past the outer (wrist-side) edge of the thumb row, over the thumb keys'
# outer half, and leans toward the thumb. The thumb is internally rotated (its pad faces partly toward the
# fingers), so the stick leans toward the finger side of the row (LEAN) and rolls toward the outer thumb key
# (ROLL); its X axis runs along the thumb row, the direction the thumb sweeps best.
# It is held by a SmallRig 2157 mini magic arm (72.5 mm, 1/4"-20 at both ends) between a printed cradle on the
# module and an accessory point on the typing_left arm plate, so position and angle stay fully adjustable.
_TR = (79.6, 52.0)                   # T1 (the thumb's resting key)
_dd = (math.cos(math.radians(15)), math.sin(math.radians(15))); _nn = (-_dd[1], _dd[0])   # along the row / toward the wrist
MODULE_ALONG, MODULE_OUT = 0.0, 27.0 # default stick position: level with T1, 27 mm past the row's centre line (cap just clears the keycaps)
MODULE_AT = (round(_TR[0] + MODULE_ALONG * _dd[0] + MODULE_OUT * _nn[0], 2), round(_TR[1] + MODULE_ALONG * _dd[1] + MODULE_OUT * _nn[1], 2))
MODULE_ANGLE = -15.0                 # module x axis along the thumb row
MODULE_RECT = (-10.5, 16.5, -12.5, 23.0)   # module outline in its own coords (stick at the origin)
MODULE_HOLES = [(13.5, -9.5), (13.5, 20.5), (-7.5, 20.5)]
STICK_LEAN, STICK_ROLL = 35.0, 25.0  # deg: lean toward the fingers' side of the row, rolled toward T0
CAP_ABOVE_KEYS = 10.0                # stick-cap centre height above the keycap tops (its edge rises a few mm more)
EAR_AT = (118.0, 66.0)               # 1/4"-20 accessory point on the typing_left arm plate (past T2, off the board)

# ----------------------------------------------------------------- MAGNETIC BOARD (Kailh Star Magnetic Mini)
# 15 x 15 mm housings -> 15.5 mm pitch, 15.2 mm printed caps (0.3 mm gap). Columns are pushed together until
# neighbouring caps are 0.3 mm apart at their closest point, so the only wider gaps are the wedges the splay makes.
# v20: 17 x 15 mm pitch. Each key owns a 17 x 15 (or 15 x 15) cell; cells touch (HE_GAP 0), so 15 x 15 housings sit
# exactly 15.00 apart (sand any oversize housing to 15.00 with the gauge). Keycaps are 16.75 x 14.75 / 14.75 x 14.75
# (0.25 mm gap, keycap_al.py).
HE_PITCH = 15.0                      # across (15-wide cells)
HE_PITCH_W = 17.0                    # across, for the 17-wide cells (ring/middle/index/alt)
HE_CAP = 7.5                         # half-cell sizes used for packing the columns
HE_CAP_W = 8.5
HE_GAP = 0.0
HE_ANCHOR = (88.52, 15.0)            # v20: A1 (alt column middle key) stays at its v19 spot; the pinky side moves in
SMALL_CAP_COLS = ('P', 'T')            # pinky column and thumb row keep 15 x 15 caps (15.2 pitch)
def _pitch_y(c): return HE_PITCH                       # all caps are 15 tall
def _col_keys(c, hx, hy, a, rows=(0, 1, 2)):
    return [(f'{c}{r}', *xf(hx, hy, a, 0, (r - 1) * _pitch_y(c)), a) for r in rows]

def _cap(k):
    return rrect_poly(k[1], k[2], HE_CAP if k[0][0] in SMALL_CAP_COLS else HE_CAP_W, HE_CAP, k[3])

def _clear(ks1, ks2):
    return all(not sat_overlap(_cap(p), _cap(q), HE_GAP - 1e-3) for p in ks1 for q in ks2)

# magnetic board columns: splay on the pinky only (8 deg; ring, middle, index, alt straight), stagger from average-hand proportions:
# ring 4.5 mm and index 4.5 mm below the middle finger's home key, pinky 15.5 mm below; alt column 2 mm below the index
HE_COLUMNS = {'P': ((19.0, 24.0), 8.0), 'R': ((36.45, 13.0), 0.0), 'M': ((55.0, 8.5), 0.0), 'I': ((73.6, 13.0), 0.0)}
# v21: the keycap keywell raises some columns (middle 0, ring/index/inner +0.5 mm, pinky +2.5 mm); a raised key is met with
# less stretch, so the fingertip lands closer to the hand by raise / tan(50 deg) (the finger's approach angle at the home row).
# Each column's home key moves toward the user (+y) by that much: ring/index (and the inner column with the index) 0.42 mm,
# pinky 2.10 mm. The middle finger is the reference.
KEYWELL_RAISE = {'P': 2.5, 'R': 0.5, 'M': 0.0, 'I': 0.5}
KEYWELL_SHIFT = {c: round(r / math.tan(math.radians(50.0)), 2) for c, r in KEYWELL_RAISE.items()}
HE_COLUMNS = {c: ((p[0], round(p[1] + KEYWELL_SHIFT[c], 2)), a) for c, (p, a) in HE_COLUMNS.items()}
HE_ALT_DROP = 2.0
def _keys_left_he_col():
    keys, prev = [], None
    x = HE_COLUMNS['P'][0][0]
    for c in 'PRMI':
        (_, hy), a = HE_COLUMNS[c]
        if prev is not None:
            lo, hi = prev[0][1], prev[0][1] + 25.0      # bisection: smallest x that keeps the 0.3 mm gap
            for _ in range(40):
                mid = (lo + hi) / 2
                if _clear(prev, _col_keys(c, mid, hy, a)): hi = mid
                else: lo = mid
            x = hi
        ks = _col_keys(c, x, hy, a)
        keys += ks; prev = ks
    (ix, iy), ia = (keys[-2][1], keys[-2][2]), keys[-2][3]          # index home
    for r in range(3):                                              # alt column: 3 keys beside the index rows
        ax, ay = xf(ix, iy, ia, HE_PITCH_W, (r - 1) * HE_PITCH + HE_ALT_DROP)
        keys.append((f'A{r}', ax, ay, ia))
    # thumb row: hinged off the bottom of the index column -- same angle as before, slid toward the index column's
    # bottom key until the nearest caps are HE_GAP apart (like the finger columns against each other)
    d_ix = ix - HE_COLUMNS['I'][0][0]
    t1 = (_T1[0] + d_ix, _T1[1] - (SY - HE_PITCH))
    def thumbs(c):
        return [(f'T{i}', round(c[0] + k * HE_PITCH * _D[0], 3), round(c[1] + k * HE_PITCH * _D[1], 3), THUMB_ANGLE)
                for i, k in enumerate((-1, 0, 1))]
    i2 = keys[-4]                                                  # index bottom key
    ux, uy = i2[1] - t1[0], i2[2] - t1[1]; L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
    lo, hi = 0.0, 20.0                                             # slide distance: hi clear? start far
    if not _clear(keys, thumbs(t1)): lo, hi = -20.0, 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if _clear(keys, thumbs((t1[0] + ux * mid, t1[1] + uy * mid))): lo = mid
        else: hi = mid
    keys += thumbs((t1[0] + ux * lo, t1[1] + uy * lo))
    if HE_ANCHOR:      # v20: slide the whole layout so the alt column sits where it did at the v19 pitch (next to the electronics)
        dx = HE_ANCHOR[0] - [k for k in keys if k[0] == 'A1'][0][1]
        keys = [(n, x + dx, y, a) for n, x, y, a in keys]
    return keys

def he_layout_check(keys):
    bad = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if sat_overlap(_cap(keys[i]), _cap(keys[j]), HE_GAP - 1e-3): bad.append((keys[i][0], keys[j][0]))
    return bad

HE_COLUMNS_V19 = {'P': ((19.0, 24.0), 8.0), 'R': ((36.45, 13.0), 0.0), 'M': ((55.0, 8.5), 0.0), 'I': ((73.6, 13.0), 0.0)}
def keys_left_he_at(pitch, pitch_w, gap, columns=None):
    """the magnetic layout at another pitch (used to carry hand-placed parts along when the pitch changes)"""
    global HE_PITCH, HE_PITCH_W, HE_GAP
    saved = HE_PITCH, HE_PITCH_W, HE_GAP
    global HE_ANCHOR, HE_COLUMNS
    cols = HE_COLUMNS
    HE_PITCH, HE_PITCH_W, HE_GAP = pitch, pitch_w, gap; anc = HE_ANCHOR; HE_ANCHOR = None
    if columns: HE_COLUMNS = columns
    try: return _keys_left_he_col()
    finally: HE_PITCH, HE_PITCH_W, HE_GAP = saved; HE_ANCHOR = anc; HE_COLUMNS = cols

V19_KEYS = None
def v19_shift(x, y, right=False, reach=None, fade=(9.0, 16.0)):
    """v20: how far a hand-placed point under the keys moves going from the v19 pitch (17.2 x 15.2, 0.2 gap) to
    17 x 15: inverse-distance blend of the nearby keys' moves, faded out smoothly between fade[0] and fade[1] mm from the
    nearest key centre so parts in the electronics block stay put and nothing jumps relative to its neighbour"""
    global V19_KEYS
    if V19_KEYS is None: V19_KEYS = (keys_left_he_at(15.2, 17.2, 0.2, HE_COLUMNS_V19), keys_left_he())
    old, new = V19_KEYS
    if right:
        old = [(n, MIRROR_X - a, b, -c) for n, a, b, c in old]; new = [(n, MIRROR_X - a, b, -c) for n, a, b, c in new]
    if reach: fade = (reach, reach + 7.0)
    w = sx = sy = 0.0; dmin = 1e9
    for o, n in zip(old, new):
        d = math.hypot(x - o[1], y - o[2]); dmin = min(dmin, d)
        if d > 25.0: continue
        k = 1.0 / max(d, 0.5) ** 2
        w += k; sx += k * (n[1] - o[1]); sy += k * (n[2] - o[2])
    f = min(1.0, max(0.0, (fade[1] - dmin) / (fade[1] - fade[0])))
    return (f * sx / w, f * sy / w) if w else (0.0, 0.0)


# ----------------------------------------------------------------- v22: ROW-STAGGER Tetra
# Home row flat (every fingertip on one line, the longer fingers curl to meet the pinky), pinky straight (no splay).
# Top and bottom rows shifted half a key so each key sits between two fingers (alt fingering):
#   both rows half a key toward the pinky, so the 5th key of each row sits just outside the pinky (half a key out).
# Key names keep the old scheme so the wiring (mux channels) still applies:
#   top    P0 = outside the pinky, R0 = pinky/ring, M0 = ring/middle, I0 = middle/index, A0 = index/inner
#   home   P1 R1 M1 I1 A1
#   bottom the same as the top row: P2 outside the pinky, R2 pinky/ring, M2 ring/middle, I2 middle/index, A2 index/inner
HE_LAYOUT = 'row'
ROW_HOME_Y = 13.0
ROW_A_X = 88.52                       # inner column stays beside the electronics, as in v20
def _keys_left_he_row():
    A = ROW_A_X; I = A - 17.0; M = I - 17.0; R = M - 17.0; P = R - 16.0      # 17-wide cells, the pinky's 15-wide
    y = ROW_HOME_Y; ty, by = y - HE_PITCH, y + HE_PITCH
    keys = [('P1', P, y, 0.0), ('R1', R, y, 0.0), ('M1', M, y, 0.0), ('I1', I, y, 0.0), ('A1', A, y, 0.0)]
    top = [('A0', (I + A) / 2), ('I0', (M + I) / 2), ('M0', (R + M) / 2)]
    top += [('R0', top[-1][1] - 17.0), ('P0', top[-1][1] - 17.0 - 16.0)]          # pinky/ring key, then the outer pinky key
    # bottom row: the same positions as the top row (the extra key goes beside the pinky, half a key out, rather than
    # past the inner column, where it would be a 1.5-key stretch for the index)
    bot = [(n[0] + '2', x) for n, x in top]
    keys += [(n, x, ty, 0.0) for n, x in top] + [(n, x, by, 0.0) for n, x in bot]
    # thumb row: same angle as before, slid toward the index/inner bottom key until the nearest caps touch
    d_ix = I - HE_COLUMNS['I'][0][0]
    t1 = (_T1[0] + d_ix, _T1[1] - (SY - HE_PITCH))
    def thumbs(c):
        return [(f'T{i}', round(c[0] + k * HE_PITCH * _D[0], 3), round(c[1] + k * HE_PITCH * _D[1], 3), THUMB_ANGLE)
                for i, k in enumerate((-1, 0, 1))]
    i2 = [k for k in keys if k[0] == 'I2'][0]
    ux, uy = i2[1] - t1[0], i2[2] - t1[1]; L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
    lo, hi = 0.0, 25.0
    if not _clear(keys, thumbs(t1)): lo, hi = -25.0, 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if _clear(keys, thumbs((t1[0] + ux * mid, t1[1] + uy * mid))): lo = mid
        else: hi = mid
    keys += thumbs((t1[0] + ux * lo, t1[1] + uy * lo))
    return keys
SMALL_ROW = ('P1', 'P0', 'T0', 'T1', 'T2')     # 15-wide cells in the row layout
def keys_left_he():
    return _keys_left_he_row() if HE_LAYOUT == 'row' else _keys_left_he_col()
