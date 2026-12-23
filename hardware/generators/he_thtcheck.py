"""through-hole pins (they stick out on the front) must stay outside every switch's 14 x 14 mm bottom housing"""
import math, he_board
from layout import xf
def check(b, margin=0.5):
    bad = []
    sws = [(f[2]) for f in b.fps if f[0].startswith('SW')]
    for ref, fp, (fx, fy, fa), nets, _, _ in b.fps:
        if ref.startswith(('SW', 'H')): continue
        for p in fp['pads']:
            if p['kind'] == 'smd' or p['kind'] == 'np': continue
            x, y = xf(fx, fy, fa, *p['at']); r = max(p['size']) / 2
            for sx, sy, sa in sws:
                c, s = math.cos(math.radians(sa)), math.sin(math.radians(sa))
                dx, dy = x - sx, y - sy
                lx, ly = dx * c - dy * s, dx * s + dy * c
                if abs(lx) < 7 + r + margin and abs(ly) < 7 + r + margin:
                    bad.append((ref, p['num'], round(x, 2), round(y, 2))); break
    return bad
if __name__ == '__main__':
    for n in ['he_main', 'he_remote']:
        print(n, check(he_board.HEBoard(n)))
