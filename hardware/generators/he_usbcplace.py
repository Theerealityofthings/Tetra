"""place the USB-C link socket (J2) on each half: mouth at the board edge, body on the board, no clash with the
fixed parts, as close as possible to where its signals go (left: the MCU; right: the muxes' line drivers).
Drivers, ESD clamps and the link parts are parked off-board and re-placed afterwards. Writes J2_* into he_board.py."""
import sys, re, math
import he_board as HB, he_bodies, he_thtcheck
from matplotlib.path import Path
from layout import xf
FAR = (300.0, 300.0, 0.0)
HB.ESD_MAIN = [FAR] * 4; HB.ESD_REM = [FAR] * 4
HB.LNK_MAIN = {'Q1': FAR, 'R5': FAR}; HB.LNK_REM = {'R5': FAR}
HB.BUF_MAIN = {'u': [FAR] * 3, 'c': [FAR] * 3}; HB.BUF_REM = {'u': [FAR] * 3, 'c': [FAR] * 3, 'r': [FAR] * 3}
def build(name):
    b = HB.HEBoard(name)
    for i, f in enumerate(b.fps):
        if f[2][0] > 250: b.fps[i] = (f[0], f[1], (400 + 7 * i, 400, 0.0), *f[3:])
    return b
def ok(b):
    j = [f for f in b.fps if f[0] == 'J2'][0]; cx, cy, a = j[2]
    P = Path(b.outline)
    rear = [xf(cx, cy, a, sx * 4.6, -5.22) for sx in (-1, 1)]
    if not all(P.contains_point(p) for p in rear): return False
    if not P.contains_point(xf(cx, cy, a, 0, 4.4)) or P.contains_point(xf(cx, cy, a, 0, 6.0)): return False
    if any(not P.contains_point(xf(cx, cy, a, sx * 4.6, 4.0)) for sx in (-1, 1)): return False
    bad = [t for t in he_bodies.check(b, gap=0.3, ignore={('U4', 'R3')}) if 'J2' in t]
    return not bad and not he_thtcheck.check(b)
def run(name):
    main = name == 'he_main'
    b = build(name)
    ji = [i for i, f in enumerate(b.fps) if f[0] == 'J2'][0]
    tgt_refs = ['U4'] if main else ['U10', 'U11', 'U12']
    T = [f[2][:2] for f in b.fps if f[0] in tgt_refs]
    tx, ty = sum(p[0] for p in T) / len(T), sum(p[1] for p in T) / len(T)
    xs = [p[0] for p in b.outline]; ys = [p[1] for p in b.outline]
    best = None
    for rot in (0.0, 90.0, 180.0, 270.0):
        for x in [min(xs) + 0.5 * i for i in range(int((max(xs) - min(xs)) / 0.5) + 1)]:
            for y in [min(ys) + 0.5 * j for j in range(int((max(ys) - min(ys)) / 0.5) + 1)]:
                if best is not None and math.hypot(x - tx, y - ty) >= best[0]: continue
                f = b.fps[ji]; b.fps[ji] = (f[0], f[1], (x, y, rot), *f[3:])      # board coords, no block transform
                if ok(b): best = (math.hypot(x - tx, y - ty), x, y, rot)
        print(name, rot, best, flush=True)
    # board coords -> the block coords he_board expects
    d, x, y, rot = best
    if main:
        bx, by = x - HB.EOFF, y; brot = rot - HB.EANG
    else:
        bx, by = HB.MIRROR_X - x - HB.EOFF, y; brot = (rot - HB.EANG) % 360
    return (d, bx, by, brot)
if __name__ == '__main__':
    names = sys.argv[1:] or ['he_main', 'he_remote']
    res = {n: run(n) for n in names}
    s = open('he_board.py').read()
    if 'he_main' in res:
        d, x, y, r = res['he_main']
        s = re.sub(r"^J2_MAIN = .*$", f"J2_MAIN = ({x:.2f}, {y:.2f})            # USB-C link socket (left-half block coords), set by he_usbcplace.py", s, flags=re.M)
        s = re.sub(r"^J2_TILT = .*$", f"J2_TILT = {r:.1f}", s, flags=re.M)
    if 'he_remote' in res:
        d, x, y, r = res['he_remote']
        s = re.sub(r"^J2_REM = .*$", f"J2_REM = ({x:.2f}, {y:.2f})", s, flags=re.M)
        s = re.sub(r"^J2_REM_ROT = .*$", f"J2_REM_ROT = {r:.1f}", s, flags=re.M)
    open('he_board.py', 'w').write(s); print(res)
