"""
Routing for the magnetic keyboard boards (4 layers: F and B carry signals, In1 = GND plane, In2 = +3V3A plane).

Rules (inside JLCPCB's 4-layer capability): 0.1 mm grid, 0.12 mm tracks, 0.1 mm clearance, vias 0.6 / 0.3 mm.
1. plane drops: every SMD pad on GND or +3V3A gets a short stub to its own via (the via lands on the plane)
2. signal nets: 2-pin nets first (longest first), then multi-pin nets grown as trees; each search runs in a window
   around its terminals so the 0.1 mm grid stays cheap.
"""
import math, sys, pickle, os, ctypes, random
import numpy as np
import gen
from layout import xf
import he_board

# ---------------------------------------------------------------- rules
def set_rules():
    gen.GRID = 0.1
    gen.TRACE_W, gen.CLEAR, gen.HOLE_CLEAR, gen.EDGE_CLEAR = 0.12, 0.1, 0.2, 0.3
    gen.VIA_D, gen.VIA_DRILL = 0.6, 0.3
    gen.SAFE = gen.GRID * 0.75
    gen.R_T_CU = gen.TRACE_W / 2 + gen.CLEAR + gen.SAFE
    gen.R_T_HOLE = gen.TRACE_W / 2 + gen.HOLE_CLEAR + gen.SAFE
    gen.R_V_CU = gen.VIA_D / 2 + gen.CLEAR + 0.03
    gen.R_V_HOLE = gen.VIA_D / 2 + gen.HOLE_CLEAR + 0.03

# ---------------------------------------------------------------- pad primitives
def pad_prims(b):
    """(layers, net, kind, geom, ref, padkey); padkey = 'num@index' (pads that share a number are separate copper)"""
    out = []
    for ref, fp, (fx, fy, fa), nets, _, _ in b.fps:
        for i, p in enumerate(fp['pads']):
            x, y = xf(fx, fy, fa, *p['at'])
            if p['kind'] == 'np':
                out.append(((0, 1), -1, 'cap', (x, y, x, y, p.get('keep', p['drill'] / 2)), ref, f'hole@{i}'))
                continue
            nn = nets.get(p['num'])
            net = b.netid(nn) if nn else 0
            layers = ((0,) if p['side'] == 'F' else (1,)) if p['kind'] == 'smd' else (0, 1)
            w, h = p['size']
            key = f'{p["num"]}@{i}'
            if p['shape'] == 'rect':
                out.append((layers, net, 'rrect', (x, y, w / 2, h / 2, fa), ref, key))
            elif p['shape'] == 'circle' or abs(w - h) < 1e-6:
                out.append((layers, net, 'cap', (x, y, x, y, w / 2), ref, key))
            else:                                   # oval -> capsule along its long axis
                if w > h: a1, a2, r = (-(w - h) / 2, 0), ((w - h) / 2, 0), h / 2
                else:     a1, a2, r = (0, -(h - w) / 2), (0, (h - w) / 2), w / 2
                p1 = xf(fx, fy, fa, p['at'][0] + a1[0], p['at'][1] + a1[1])
                p2 = xf(fx, fy, fa, p['at'][0] + a2[0], p['at'][1] + a2[1])
                out.append((layers, net, 'cap', (p1[0], p1[1], p2[0], p2[1], r), ref, key))
    return out

# ---------------------------------------------------------------- router
class HERouter(gen.Router):
    def __init__(self, board):
        self.b = board
        self.g = gen.Grid(board.outline)
        self.pads = pad_prims(board)

    def window_route(self, net, start_items, goal_items=None, goal_mask=None, margin=10.0, l0=1.0, l1=1.0, viacost=12.0):
        g = self.g
        free, viaok = self.maps(net)
        sm = self.mask_from(start_items) & free
        gm = (self.mask_from(goal_items) if goal_items is not None else goal_mask) & free
        if not sm.any() or not gm.any():
            return None
        both = (sm | gm).any(0)
        ys, xs = np.nonzero(both)
        mc = int(margin / gen.GRID)
        x0, x1 = max(0, xs.min() - mc), min(g.W, xs.max() + mc + 1)
        y0, y1 = max(0, ys.min() - mc), min(g.H, ys.max() + mc + 1)
        W, H = x1 - x0, y1 - y0
        c = lambda a: np.ascontiguousarray(a[..., y0:y1, x0:x1].astype(np.uint8))
        f8, v8, s8, g8 = c(free), c(viaok), c(sm), c(gm)
        gys, gxs = np.nonzero(g8.any(0))
        out = np.zeros(400000, np.int32)
        P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        n = gen.lib.astar(W, H, P(f8), P(v8), P(s8), P(g8), ctypes.c_float(viacost / gen.GRID),
                          ctypes.c_float(l0), ctypes.c_float(l1), ctypes.c_float(6.0), ctypes.c_float(16.0),
                          int(gxs.min()), int(gys.min()), int(gxs.max()), int(gys.max()),
                          out.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), 400000)
        if n < 0:
            return None
        N = W * H
        return [(int(s // N), int(s % N) % W + x0, int(s % N) // W + y0) for s in out[:n][::-1]]

def center(kind, geom):
    return gen.center_of(kind, geom)

# ---------------------------------------------------------------- plane drops
def plane_drops(b, R):
    failed = []
    plane_ids = {b.netid(n) for n in he_board.PLANES if n in b.nets}
    g = R.g
    XX, YY = np.meshgrid(g.X, g.Y)
    for layers, net, kind, geom, ref, key in list(R.pads):
        if net not in plane_ids or layers == (0, 1):          # through-hole pads reach the planes on their own
            continue
        cx, cy = center(kind, geom)[:2]
        disk = np.hypot(XX - cx, YY - cy) <= 2.5
        free, viaok = R.maps(net)
        l = layers[0]
        gm = np.zeros_like(free)
        gm[l] = viaok & disk
        path = R.window_route(net, [(layers, kind, geom, 0.05)], goal_mask=gm, margin=3.0)
        if path is None:
            failed.append(f'{b.nets[net]}:{ref}.{key}'); continue
        R.commit(net, path, center(kind, geom), None)
        _, ex, ey = path[-1]
        b.vias.append((round(g.x0 + ex * gen.GRID, 4), round(g.y0 + ey * gen.GRID, 4), net))
    return failed

# ---------------------------------------------------------------- signal nets
def route_signals(b, R, seed=0):
    plane_ids = {b.netid(n) for n in he_board.PLANES if n in b.nets}
    terms = {}
    for layers, net, kind, geom, ref, key in R.pads:
        if net > 0 and net not in plane_ids:
            terms.setdefault(net, []).append((ref, key))
    def item(t):
        l, k, gm = R.pad_items(*t)
        return (l, k, gm, 0.05)
    def dist(a, c):
        p, q = center(*R.pad_items(*a)[1:]), center(*R.pad_items(*c)[1:])
        return math.hypot(p[0] - q[0], p[1] - q[1])
    two = [(n, t[0], t[1]) for n, t in terms.items() if len(t) == 2]
    multi = [n for n, t in terms.items() if len(t) > 2]
    order = sorted(two, key=lambda j: dist(j[1], j[2]))           # short nets first: they have the least choice
    if seed:
        random.Random(seed).shuffle(order)
    failed = []
    # multi-pin nets first in the dense area (select lines, power), trees grown nearest-first
    morder = sorted(multi, key=lambda n: -len(terms[n]))
    if seed:
        random.Random(seed + 100).shuffle(morder)
    # nets on the USB-C link socket first: its doubled pins need the room right around the socket
    jnets = {b.netid(n) for f in b.fps if f[0] == 'J2' for n in f[3].values()}
    morder = [n for n in morder if n in jnets] + [n for n in morder if n not in jnets]
    # USB and CC lines first: they have one narrow way from the PC socket to the controller
    PRI = {b.netid(n) for n in ('DP', 'DM', 'DP_C', 'DM_C', 'CC1', 'CC2') if n in b.nets}
    for net, s, t in [j for j in order if j[0] in PRI]:
        path = R.window_route(net, [item(s)], goal_items=[item(t)], margin=8.0) or R.window_route(net, [item(s)], goal_items=[item(t)], margin=30.0)
        if path is None:
            failed.append(b.nets[net]); continue
        R.commit(net, path, center(*R.pad_items(*s)[1:]), center(*R.pad_items(*t)[1:]))
    order = [j for j in order if j[0] not in PRI]
    for net in morder:
        rest = list(terms[net]); tree = [rest.pop(0)]
        while rest:
            def dmin(t): return min(dist(t, u) for u in tree)
            rest.sort(key=dmin); t = rest.pop(0)
            js = getattr(b, 'jstubs', {})
            intree = {u[1].split('@')[0] for u in tree if u[0] == 'J2'}
            skip_s = {st[0] for k, st in js.items() if k not in intree}; skip_v = {st[1] for k, st in js.items() if k not in intree}
            items = [item(u) for u in tree]
            items += [((l,), 'cap', (x1, y1, x2, y2, 0.08), 0) for x1, y1, x2, y2, l, nn in b.segs if nn == net and (x1, y1, x2, y2, l, nn) not in skip_s]
            items += [((0, 1), 'cap', (x, y, x, y, 0.12), 0) for x, y, nn in b.vias if nn == net and (x, y, nn) not in skip_v]
            start = [item(t)]
            if t[0] == 'J2' and t[1].split('@')[0] in js:      # a link-socket pad may leave through its own stub and via
                sg, sv = js[t[1].split('@')[0]]
                start += [((1,), 'cap', (*sg[:4], 0.08), 0), ((0, 1), 'cap', (sv[0], sv[1], sv[0], sv[1], 0.12), 0)]
            path = R.window_route(net, start, goal_items=items, margin=8.0)
            if path is None:
                path = R.window_route(net, start, goal_items=items, margin=30.0)
            if path is None:
                failed.append(f'{b.nets[net]}:{t}'); continue
            jstub = t[0] == 'J2' and t[1].split('@')[0] in js
            R.commit(net, path, None if jstub else center(*R.pad_items(*t)[1:]), None)   # a socket pad's path may start at its via
            tree.append(t)
    for net, s, t in order:
        path = R.window_route(net, [item(s)], goal_items=[item(t)], margin=8.0)
        if path is None:
            path = R.window_route(net, [item(s)], goal_items=[item(t)], margin=30.0)
        if path is None:
            failed.append(b.nets[net]); continue
        R.commit(net, path, center(*R.pad_items(*s)[1:]), center(*R.pad_items(*t)[1:]))
    return failed

def usb_breakout(b):
    """USB-C data pads alternate D-, D+, D-, D+ (0.5 mm): stub each to a staggered via, join each pair on F"""
    from layout import xf as _xf
    pads = {}
    for ref, fp, (fx, fy, fa), nets, _, _ in b.fps:
        if ref == 'J1':
            J = (fx, fy); t = fa - 180.0                 # work in the connector's own (tilted) frame
            for p in fp['pads']:
                n = nets.get(p['num'])
                if n in ('DP_C', 'DM_C'):
                    x, y = _xf(fx, fy, fa, *p['at'])
                    c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
                    dx, dy = x - fx, y - fy
                    pads.setdefault(n, []).append((dx * c - dy * s, dx * s + dy * c))
    T = lambda lx, ly: tuple(round(v, 3) for v in _xf(J[0], J[1], t, lx, ly))
    edge = max(y for v in pads.values() for _, y in v) + 0.725          # bottom edge of the pad row
    depth = {'DM_C': edge + 0.65, 'DP_C': edge + 1.65}
    for n, pts in pads.items():
        nid = b.netid(n); y = depth[n]
        for x, py in pts:
            b.segs.append((*T(x, py), *T(x, y), 1, nid))
            b.vias.append((*T(x, y), nid))
        xs = sorted(x for x, _ in pts)
        b.segs.append((*T(xs[0], y), *T(xs[-1], y), 0, nid))

def vdda_breakout(b):
    """v8: direct back-layer tracks from the controller's VDDA / VSSA pins (13 / 12) to the 100 nF capacitor C18 right below them,
    so the converter's supply and reference loop is a few mm of track instead of two vias and the planes"""
    P = {(ref, key.split('@')[0]): (center(kind, geom)[:2], net) for layers, net, kind, geom, ref, key in pad_prims(b) if ref in ('U4', 'C18')}
    if ('C18', '1') not in P: return
    (ax, ay), na = P[('U4', '13')]; (gx, gy), ng = P[('U4', '12')]
    (c1x, c1y), n1 = P[('C18', '1')]; (c2x, c2y), n2 = P[('C18', '2')]
    assert na == n1 and ng == n2 and abs(ax - c1x) < 0.35
    r = lambda v: round(v, 4)
    b.segs.append((r(ax), r(ay), r(ax), r(c1y - 0.15), 1, na))                 # pin 13 straight down into pad 1
    ky = c1y - 1.0                                                             # pin 12: down past the pin row, then 45 degrees into pad 2
    b.segs.append((r(gx), r(gy), r(gx), r(ky), 1, ng))
    d = min(c2x - 0.2 - gx, c2y - 0.3 - ky)
    b.segs.append((r(gx), r(ky), r(gx + d), r(ky + d), 1, ng))

def link_breakout(b):
    """USB-C link socket (J2): two staggered rows of 0.5 mm pads. Every signal pad gets a straight stub away from the
    other row to its own via, vias alternating between two depths (1 mm apart within a depth) so the router can then
    join the duplicated pins (A6/B6 etc.) on F and B without having to squeeze out between the pads itself."""
    from layout import xf as _xf
    plane_ids = {b.netid(n) for n in he_board.PLANES if n in b.nets}
    j = [f for f in b.fps if f[0] == 'J2'][0]
    ref, fp, (fx, fy, fa), nets, _, _ = j
    rows = {}; p_num = {}
    for p in fp['pads']:
        n = nets.get(p['num'])
        if p['kind'] != 'smd' or n is None or b.netid(n) in plane_ids: continue
        x, y = p['at']; rows.setdefault(round(y, 2), []).append((x, y, p['size'][1], b.netid(n)))
        p_num[(round(x, 4), round(y, 4))] = p['num']
    ys = sorted(rows)                      # outer row (further from the mouth) first
    for ri, ry in enumerate(ys):
        sgn = -1.0 if ri == 0 else 1.0     # outer row escapes backwards, inner row toward the mouth
        for k, (x, y, h, nid) in enumerate(sorted(rows[ry])):
            vy = y + sgn * (h / 2 + (0.55, 1.2, 1.85)[k % 3])      # three depths: 1.5 mm between vias at the same depth
            a = tuple(round(v, 4) for v in _xf(fx, fy, fa, x, y)); v = list(_xf(fx, fy, fa, x, vy))
            ux, uy = _xf(0, 0, fa, 0, 1)                       # snap only along the stub (across the row the pad pitch is tight)
            k_ = 0 if abs(ux) > abs(uy) else 1; v[k_] = round(v[k_] * 10) / 10; v = tuple(round(q, 4) for q in v)
            b.segs.append((*a, *v, 1, nid)); b.vias.append((*v, nid))
            b.jstubs = getattr(b, 'jstubs', {}); b.jstubs[p_num[(round(x, 4), round(y, 4))]] = ((*a, *v, 1, nid), (*v, nid))

def _rot_board(b, piv, r):
    """rotate every footprint and the outline by -r about piv (so a block tilted by r sits square on the grid)"""
    R = lambda x, y: xf(piv[0], piv[1], -r, x - piv[0], y - piv[1])
    b.fps = [(ref, fp, (*R(x, y), (a - r) % 360), n, v, l) for ref, fp, (x, y, a), n, v, l in b.fps]
    b.outline = [R(x, y) for x, y in b.outline]
    b.segs = [(*R(x1, y1), *R(x2, y2), l, n) for x1, y1, x2, y2, l, n in b.segs]
    b.vias = [(*R(x, y), n) for x, y, n in b.vias]

def build(name, seed=0):
    set_rules()
    b = he_board.HEBoard(name)
    # route in the electronics block's own frame: the 0.4 mm MCU pins then land on the 0.1 mm grid
    r = he_board.EANG if b.main else -he_board.EANG
    anchor = 'U4' if b.main else 'U10'
    fx, fy = [f[2][:2] for f in b.fps if f[0] == anchor][0]
    piv = (fx, fy)
    fps0, ol0 = list(b.fps), list(b.outline)
    if r:
        _rot_board(b, piv, r)
        # snap the anchor exactly onto the grid (rotation leaves float noise)
        b.fps = [(ref, fp, (round(x, 4), round(y, 4), round(a, 6)), n, v, l) for ref, fp, (x, y, a), n, v, l in b.fps]
    if b.main:
        usb_breakout(b)
        vdda_breakout(b)
    link_breakout(b)
    R = HERouter(b)
    f1 = plane_drops(b, R)
    print(name, 'plane drops failed:', f1, 'vias', len(b.vias), flush=True)
    f2 = route_signals(b, R, seed)
    print(name, 'signals failed:', f2, 'segs', len(b.segs), 'vias', len(b.vias), flush=True)
    if r:
        Rb = lambda x, y: tuple(round(v, 4) for v in xf(piv[0], piv[1], r, x - piv[0], y - piv[1]))
        b.segs = [(*Rb(x1, y1), *Rb(x2, y2), l, n) for x1, y1, x2, y2, l, n in b.segs]
        b.vias = [(*Rb(x, y), n) for x, y, n in b.vias]
        b.fps, b.outline = fps0, ol0
        b.h['outline'] = ol0
    return b, f1 + f2

if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv) > 1 else 'he_main'
    for seed in range(16):
        b, failed = build(name, seed)
        if not failed: break
    pickle.dump({'board': b}, open(os.path.join(gen.HERE, f'{name}.pkl'), 'wb'))
    print('done', name, 'failed', failed)
