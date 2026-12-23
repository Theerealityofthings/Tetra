"""Tetra v15, left board: the link socket gets its own three select lines (SELL0-2, controller pins 8-10 = PC0-PC2); the left
muxes keep SEL0-2 (pins 2-4 = PC13-PC15). Only the select nets are ripped up and routed again; nothing else moves."""
import sys, math, pickle, itertools, copy, time
sys.path.insert(0, '.'); sys.path.insert(0, '/tmp/v15')
import gen, he_route, he_board
from he_route import HERouter, center
import prox
he_route.set_rules()
VICT = prox.VICT; AGG = prox.AGG
_maps = gen.Router.maps
def maps(self, net):
    free, viaok = _maps(self, net); extra = getattr(self, 'guard', 0.0)
    if extra > 0 and net > 0:
        nm = self.b.nets[net]; other = AGG if nm.startswith(VICT) else VICT if nm.startswith(AGG) else None
        if other:
            g = self.g; rt = gen.R_T_CU + extra; rv = gen.R_V_CU + extra
            for x1, y1, x2, y2, l, n in self.b.segs:
                if n > 0 and n != net and self.b.nets[n].startswith(other):
                    sy, sx, d = gen.prim_dist_raster(g, 'cap', (x1, y1, x2, y2, gen.TRACE_W / 2), max(rt, rv)); free[l][sy, sx] &= d >= rt; viaok[sy, sx] &= d >= rv
            for x, y, n in self.b.vias:
                if n > 0 and n != net and self.b.nets[n].startswith(other):
                    sy, sx, d = gen.prim_dist_raster(g, 'cap', (x, y, x, y, gen.VIA_D / 2), max(rt, rv))
                    for l in (0, 1): free[l][sy, sx] &= d >= rt
                    viaok[sy, sx] &= d >= rv
            for layers, n, kind, geom, ref, key in self.pads:          # analog pads too
                if n > 0 and n != net and self.b.nets[n].startswith(other):
                    sy, sx, d = gen.prim_dist_raster(g, kind, geom, max(rt, rv))
                    for l in layers: free[l][sy, sx] &= d >= rt
                    viaok[sy, sx] &= d >= rv
    return free, viaok
HERouter.maps = maps
TIERS = (0.5, 0.4, 0.25, 0.0)
def guarded(R, net, *a, **k):
    for t in TIERS:
        R.guard = t; p = R.window_route(net, *a, **k)
        if p is not None: R.guard = 0.0; return p, t
    R.guard = 0.0; return None, None

PINS = ('8', '9', '10')
def prepare(perm):
    b = pickle.load(open('/tmp/he_main_v14final.pkl', 'rb'))['board']
    old = [b.nets.index(n) for n in ('SEL0', 'SEL1', 'SEL2')]
    for n in ('SELL0', 'SELL1', 'SELL2'): b.nets.append(n)
    new = [b.nets.index(n) for n in ('SELL0', 'SELL1', 'SELL2')]
    ren = {f'SEL{i}': f'SELL{i}' for i in range(3)}
    fps = []
    for ref, fp, at, nets, val, lcsc in b.fps:
        nets = dict(nets)
        if ref in ('J2', 'U30', 'U32'): nets = {k: ren.get(v, v) for k, v in nets.items()}
        if ref == 'U4':
            for pin, i in zip(PINS, perm): nets[pin] = f'SELL{i}'
        fps.append((ref, fp, at, nets, val, lcsc))
    b.fps = fps
    keep_s, keep_v = {}, {}
    for pad, (sg, vi) in list(b.jstubs.items()):
        if sg[5] in old:
            nid = new[old.index(sg[5])]; s2 = (*sg[:5], nid); v2 = (*vi[:2], nid); keep_s[sg] = s2; keep_v[vi] = v2; b.jstubs[pad] = (s2, v2)
    b.segs = [keep_s.get(s, s) for s in b.segs if s[5] not in old or s in keep_s]
    b.vias = [keep_v.get(v, v) for v in b.vias if v[2] not in old or v in keep_v]
    return b, old, new

def route(b, nets_in_order):
    R = HERouter(b); terms = {}; tiers = {}; failed = []
    for layers, net, kind, geom, ref, key in R.pads:
        if net in nets_in_order: terms.setdefault(net, []).append((ref, key))
    def item(t):
        l, k, gm = R.pad_items(*t); return (l, k, gm, 0.05)
    def dist(a, c):
        p, q = center(*R.pad_items(*a)[1:]), center(*R.pad_items(*c)[1:]); return math.hypot(p[0] - q[0], p[1] - q[1])
    for net in nets_in_order:
        rest = sorted(terms[net], key=lambda t: t[0] != 'U4'); tree = [rest.pop(0)]          # grow from the controller pin
        while rest:
            rest.sort(key=lambda t: min(dist(t, u) for u in tree)); t = rest.pop(0)
            js = b.jstubs; intree = {u[1].split('@')[0] for u in tree if u[0] == 'J2'}
            skip_s = {st[0] for k, st in js.items() if k not in intree}; skip_v = {st[1] for k, st in js.items() if k not in intree}
            items = [item(u) for u in tree]
            items += [((l,), 'cap', (x1, y1, x2, y2, 0.08), 0) for x1, y1, x2, y2, l, nn in b.segs if nn == net and (x1, y1, x2, y2, l, nn) not in skip_s]
            items += [((0, 1), 'cap', (x, y, x, y, 0.12), 0) for x, y, nn in b.vias if nn == net and (x, y, nn) not in skip_v]
            start = [item(t)]; jstub = t[0] == 'J2' and t[1].split('@')[0] in js
            if jstub:
                sg, sv = js[t[1].split('@')[0]]
                start += [((1,), 'cap', (*sg[:4], 0.08), 0), ((0, 1), 'cap', (sv[0], sv[1], sv[0], sv[1], 0.12), 0)]
            path, tier = guarded(R, net, start, goal_items=items, margin=8.0)
            if path is None: path, tier = guarded(R, net, start, goal_items=items, margin=30.0)
            if path is None: failed.append(f'{b.nets[net]}:{t}'); continue
            R.commit(net, path, None if jstub else center(*R.pad_items(*t)[1:]), None); tree.append(t)
            tiers[tier] = tiers.get(tier, 0) + 1
    return failed, tiers

if __name__ == '__main__':
    import resel as RS
    best = None
    trip = [tuple(t.split('-')) for t in sys.argv[1].split(',')]
    orders = sys.argv[2].split(',')
    for pins in trip:
        for perm in ((0, 1, 2), (2, 1, 0), (1, 0, 2)):
            for order in orders:
                t0 = time.time(); RS.PINS = pins; b, old, new = RS.prepare(perm)
                nets = {'link_first': new + old, 'mux_first': old + new, 'sel2_first': [old[2]] + new + old[:2], 'interleave': [old[2], new[2], old[1], new[1], old[0], new[0]]}[order]
                failed, tiers = RS.route(b, nets)
                L = prox.lengths(b); p5, by = prox.prox(b, 0.5); p25, _ = prox.prox(b, 0.25)
                print('pins', pins, perm, order, 'failed', len(failed), 'select %.0f' % L['select'], 'vias', len(b.vias), 'near 0.5: %.1f  0.25: %.1f' % (p5, p25), {k: round(float(v), 1) for k, v in by.items()}, 'tiers', tiers, round(time.time() - t0), 's', flush=True)
                if not failed:
                    score = (round(float(p25), 1), round(float(p5), 1), L['select'])
                    if best is None or score < best[0]:
                        best = (score, pins, perm, order); pickle.dump({'board': b}, open('/tmp/v15/he_main_resel_%s.pkl' % sys.argv[3], 'wb'))
    print('best', best, flush=True)
