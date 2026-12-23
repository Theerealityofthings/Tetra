"""v9 post-pass: sensor-to-resistor and mux-to-amplifier nets that the router sent on a long one-layer loop are re-routed with
cheap vias; the shorter path is kept only if it saves at least MIN_GAIN mm and keeps the same spacing rule as the main router.
usage: python3 he_shorten.py in.pkl out.pkl"""
import sys, math, pickle, numpy as np
import gen, he_route, he_board
from he_route import HERouter, center
VICT = ('K_', 'KS_', 'MX', 'FB', 'REM', 'RB', 'MUX'); AGG = ('SEL', 'HEXT', 'DP', 'DM', 'SWD', 'SWC', 'NRST', 'BOOT0', 'SYNC', 'OTG')
TIERS = (0.4, 0.2, 0.0); ALLOW = 6.0; MIN_GAIN = 2.0; VIA_MM = 1.0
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
    return free, viaok
def plen(p): return sum(math.hypot(c[1] - a[1], c[2] - a[2]) * gen.GRID for a, c in zip(p, p[1:]))
def nvia(p): return sum(1 for a, c in zip(p, p[1:]) if a[0] != c[0])
def shorten(b):
    he_route.set_rules(); HERouter.maps = maps; R = HERouter(b)
    plane_ids = {b.netid(n) for n in he_board.PLANES if n in b.nets}; terms = {}
    for layers, net, kind, geom, ref, key in R.pads:
        if net > 0 and net not in plane_ids: terms.setdefault(net, []).append((ref, key))
    def item(t):
        l, k, gm = R.pad_items(*t); return (l, k, gm, 0.05)
    L = {}
    for s in b.segs: L[s[5]] = L.get(s[5], 0) + math.hypot(s[2] - s[0], s[3] - s[1])
    jobs = []
    for net, t in terms.items():
        nm = b.nets[net]
        if len(t) != 2 or not nm.startswith(('KS_', 'MX')): continue
        p, q = center(*R.pad_items(*t[0])[1:]), center(*R.pad_items(*t[1])[1:]); ex = L.get(net, 0) - math.hypot(p[0] - q[0], p[1] - q[1])
        if ex > MIN_GAIN + 1: jobs.append((ex, net, t))
    log = []
    for ex, net, t in sorted(jobs, reverse=True):
        old_s = [s for s in b.segs if s[5] == net]; old_v = [v for v in b.vias if v[2] == net]; oldc = L[net] + VIA_MM * len(old_v)
        b.segs = [s for s in b.segs if s[5] != net]; b.vias = [v for v in b.vias if v[2] != net]
        cand = []
        for vc in (12.0, 4.0, 1.5):
            free = None
            for tier in TIERS:
                R.guard = tier; p = R.window_route(net, [item(t[0])], goal_items=[item(t[1])], margin=8.0, viacost=vc)
                if p is None: continue
                if tier == 0.0: free = p
                cand.append((tier, plen(p) + VIA_MM * nvia(p), p))
        R.guard = 0.0
        best = None
        if cand:
            floor = min(c[1] for c in cand)
            for tier in TIERS:                                 # widest spacing whose path is within ALLOW of the shortest
                ok = [c for c in cand if c[0] == tier and c[1] <= floor + ALLOW]
                if ok: best = min(ok, key=lambda c: c[1]); break
        if best and best[1] < oldc - MIN_GAIN:
            R.commit(net, best[2], center(*R.pad_items(*t[0])[1:]), center(*R.pad_items(*t[1])[1:]))
            log.append((b.nets[net], round(L[net], 1), round(plen(best[2]), 1), nvia(best[2]), best[0]))
        else:
            b.segs += old_s; b.vias += old_v
    return log
if __name__ == '__main__':
    d = pickle.load(open(sys.argv[1], 'rb')); b = d['board']; log = shorten(b)
    for l in log: print('  %s: %.1f -> %.1f mm (%d vias, spacing tier %.1f)' % l)
    print(sys.argv[1], 'shortened', len(log), 'nets, saved %.1f mm' % sum(l[1] - l[2] for l in log)); pickle.dump(d, open(sys.argv[2], 'wb'))

def regroup(b, names, weights=None):
    """rip up the named nets and route them again in the given order (first = gets the free choice); keep only if the first net
    gets shorter and the weighted total does not get longer. Returns a log line or None."""
    he_route.set_rules(); HERouter.maps = maps; R = HERouter(b); ids = [b.netid(n) for n in names]
    terms = {}
    for layers, net, kind, geom, ref, key in R.pads:
        if net in ids: terms.setdefault(net, []).append((ref, key))
    def item(t):
        l, k, gm = R.pad_items(*t); return (l, k, gm, 0.05)
    def ctr(t): return center(*R.pad_items(*t)[1:])
    def length(): return {n: sum(math.hypot(s[2] - s[0], s[3] - s[1]) for s in b.segs if s[5] == n) for n in ids}
    before = length(); vb = sum(1 for v in b.vias if v[2] in ids); S, V = list(b.segs), list(b.vias)
    b.segs = [s for s in b.segs if s[5] not in ids]; b.vias = [v for v in b.vias if v[2] not in ids]; ok = True
    for net in ids:
        rest = list(terms[net]); tree = [rest.pop(0)]
        while rest and ok:
            rest.sort(key=lambda t: min(math.hypot(ctr(t)[0] - ctr(u)[0], ctr(t)[1] - ctr(u)[1]) for u in tree)); t = rest.pop(0)
            items = [item(u) for u in tree] + [((l,), 'cap', (x1, y1, x2, y2, 0.08), 0) for x1, y1, x2, y2, l, nn in b.segs if nn == net]
            items += [((0, 1), 'cap', (x, y, x, y, 0.12), 0) for x, y, nn in b.vias if nn == net]
            cand = []
            for tier in TIERS:
                R.guard = tier; p = R.window_route(net, [item(t)], goal_items=items, margin=8.0)
                if p is not None: cand.append((tier, plen(p) + VIA_MM * nvia(p), p))
            R.guard = 0.0
            if not cand: ok = False; break
            floor = min(c[1] for c in cand); best = next(c for c in cand if c[1] <= floor + ALLOW)
            R.commit(net, best[2], ctr(t), None); tree.append(t)
    after = length(); va = sum(1 for v in b.vias if v[2] in ids); w = weights or [1.0] * len(ids)
    cost = lambda L, nv: sum(wi * L[n] for wi, n in zip(w, ids)) + VIA_MM * nv
    if not ok or after[ids[0]] > before[ids[0]] - 1.0 or cost(after, va) > cost(before, vb):
        b.segs, b.vias = S, V; return None
    return ', '.join('%s %.1f -> %.1f' % (nm, before[n], after[n]) for nm, n in zip(names, ids)) + ' mm; vias %d -> %d' % (vb, va)
