"""v8 routing: same router, plus a guard distance between analog nets and switching nets.
Each connection is tried with a 0.5 mm gap first, then 0.3 mm, then the normal 0.1 mm rule, so nothing becomes unroutable.
usage: BNAME=he_remote python3 /tmp/v8routeg.py 7,24   -> /tmp/v8{m|r}_{seed}.pkl"""
import sys, math, pickle, time, os
sys.path.insert(0, '.')
import gen, he_route
NAME = os.environ.get('BNAME', 'he_remote')
TIERS = [float(x) for x in os.environ.get('TIERS', '0.4,0.2,0').split(',')]
VICT = ('K_', 'KS_', 'MX', 'FB', 'REM', 'RB', 'MUX')
AGG = ('SEL', 'HEXT', 'DP', 'DM', 'SWD', 'SWC', 'NRST', 'BOOT0', 'SYNC', 'OTG')
STAT = {t: 0 for t in TIERS}

_maps = gen.Router.maps
def maps(self, net):
    free, viaok = _maps(self, net)
    extra = getattr(self, 'guard', 0.0)
    if extra > 0 and net > 0:
        nm = self.b.nets[net]
        other = AGG if nm.startswith(VICT) else VICT if nm.startswith(AGG) else None
        if other:
            g = self.g; rt = gen.R_T_CU + extra; rv = gen.R_V_CU + extra
            for x1, y1, x2, y2, l, n in self.b.segs:
                if n > 0 and n != net and self.b.nets[n].startswith(other):
                    sy, sx, d = gen.prim_dist_raster(g, 'cap', (x1, y1, x2, y2, gen.TRACE_W / 2), max(rt, rv))
                    free[l][sy, sx] &= d >= rt
                    viaok[sy, sx] &= d >= rv
            for x, y, n in self.b.vias:
                if n > 0 and n != net and self.b.nets[n].startswith(other):
                    sy, sx, d = gen.prim_dist_raster(g, 'cap', (x, y, x, y, gen.VIA_D / 2), max(rt, rv))
                    for l in (0, 1): free[l][sy, sx] &= d >= rt
                    viaok[sy, sx] &= d >= rv
    return free, viaok
he_route.HERouter.maps = maps

_wr = he_route.HERouter.window_route
ALLOW = float(os.environ.get('ALLOW', '1e9'))      # a guarded path may be at most this much longer (mm) than the unguarded one
OUT = os.environ.get('OUT', 'v8')
def plen(p):
    L = 0.0
    for a, c in zip(p, p[1:]):
        L += math.hypot(c[1] - a[1], c[2] - a[2]) * gen.GRID
    return L
def window_route(self, net, *a, **k):
    nm = self.b.nets[net] if net > 0 else ''
    if not nm.startswith(VICT + AGG):
        self.guard = 0.0
        return _wr(self, net, *a, **k)
    base = None
    if ALLOW < 1e8:
        self.guard = 0.0; base = _wr(self, net, *a, **k)
        if base is None: return None
    for t in TIERS:
        if t == 0.0 and base is not None:
            STAT[t] += 1; return base
        self.guard = t
        p = _wr(self, net, *a, **k)
        if p is not None and (base is None or plen(p) <= plen(base) + ALLOW):
            STAT[t] += 1; self.guard = 0.0
            return p
    self.guard = 0.0
    return base
he_route.HERouter.window_route = window_route

def cat(b):
    c = {}
    for s in b.segs:
        n = b.nets[s[5]]; L = math.hypot(s[2]-s[0], s[3]-s[1])
        k = 'sens' if n.startswith(('K_', 'KS_', 'MX')) else 'FB' if n.startswith('FB') else 'link' if n.startswith(('MUX', 'RB', 'REM', 'SEL')) else None
        if k: c[k] = round(c.get(k, 0) + L, 1)
    return c
for seed in [int(x) for x in sys.argv[1].split(',')]:
    t = time.time(); STAT.update({k: 0 for k in STAT})
    b, f = he_route.build(NAME, seed)
    print('seed', seed, 'failed', f, cat(b), 'vias', len(b.vias), 'tiers', STAT, round(time.time()-t), 's', flush=True)
    if not f: pickle.dump({'board': b}, open(f'/tmp/{OUT}{NAME[3]}_{seed}.pkl', 'wb'))
