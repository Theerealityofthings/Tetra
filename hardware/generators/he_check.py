"""Independent clearance / connectivity check for the magnetic keyboard boards (plane-aware)."""
import sys, os, math, pickle
from collections import defaultdict
import gen, check, he_route, he_board

def run(name):
    he_route.set_rules()
    b = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['board']
    its = []
    for layers, net, kind, geom, ref, key in he_route.pad_prims(b):
        s = ('cap',) + tuple(geom) if kind == 'cap' else ('rect',) + tuple(geom)
        its.append(dict(layers=layers, net=net, s=s, what=f'{ref}.{key}', hole=net < 0, tht=layers == (0, 1) and net >= 0))
    for x1, y1, x2, y2, l, n in b.segs:
        its.append(dict(layers=(l,), net=n, s=('cap', x1, y1, x2, y2, gen.TRACE_W / 2), what='seg', hole=False, tht=False))
    for x, y, n in b.vias:
        its.append(dict(layers=(0, 1), net=n, s=('cap', x, y, x, y, gen.VIA_D / 2), what='via', hole=False, tht=True))
    errs = []
    # clearance (bounding-box prefilter)
    def bbox(it):
        s = it['s']
        if s[0] == 'cap':
            _, x1, y1, x2, y2, r = s; return min(x1, x2) - r, min(y1, y2) - r, max(x1, x2) + r, max(y1, y2) + r
        _, x, y, hw, hh, a = s; R = math.hypot(hw, hh); return x - R, y - R, x + R, y + R
    bbs = [bbox(i) for i in its]
    order = sorted(range(len(its)), key=lambda i: bbs[i][0])
    for ii, i in enumerate(order):
        a = its[i]; ba = bbs[i]
        for j in order[ii + 1:]:
            bc = bbs[j]
            if bc[0] > ba[2] + 0.3: break
            if bc[1] > ba[3] + 0.3 or bc[3] < ba[1] - 0.3: continue
            c = its[j]
            if a['hole'] and c['hole']: continue
            if a['net'] == c['net'] and not (a['hole'] or c['hole']): continue
            if not set(a['layers']) & set(c['layers']): continue
            need = gen.HOLE_CLEAR if (a['hole'] or c['hole']) else gen.CLEAR
            d = check.shape_dist(a['s'] if a['s'][0] == 'cap' else a['s'], c['s'])
            if d < need - 1e-3:
                errs.append(f'clearance {d:.3f} < {need}: {a["what"]}({b.nets[a["net"]] if a["net"] > 0 else a["net"]}) vs {c["what"]}({b.nets[c["net"]] if c["net"] > 0 else c["net"]})')
    # drill-to-drill (vias and other holes)
    vs = b.vias
    for i in range(len(vs)):
        for j in range(i + 1, len(vs)):
            if math.hypot(vs[i][0] - vs[j][0], vs[i][1] - vs[j][1]) - gen.VIA_DRILL < 0.25:
                errs.append(f'via hole spacing {vs[i]} {vs[j]}')
    # edge clearance
    ol = b.outline
    for it in its:
        if it['hole']: continue
        bb = bbox(it)
        for k in range(len(ol)):
            (ax, ay), (bx, by) = ol[k], ol[(k + 1) % len(ol)]
            if max(ax, bx) < bb[0] - 1 or min(ax, bx) > bb[2] + 1 or max(ay, by) < bb[1] - 1 or min(ay, by) > bb[3] + 1: continue
            if check.shape_dist(it['s'], ('cap', ax, ay, bx, by, 0)) < gen.EDGE_CLEAR - 1e-3:
                errs.append(f'edge clearance {it["what"]}'); break
    # connectivity: through-hole copper of a plane net joins that plane
    planes = {b.netid(n) for n in he_board.PLANES if n in b.nets}
    par = list(range(len(its) + len(b.nets)))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    bynet = defaultdict(list)
    for k, it in enumerate(its):
        if it['net'] > 0: bynet[it['net']].append(k)
    for net, ks in bynet.items():
        for i in range(len(ks)):
            a = its[ks[i]]
            if net in planes and a['tht']:
                par[find(ks[i])] = find(len(its) + net)
            for j in range(i + 1, len(ks)):
                c = its[ks[j]]
                if set(a['layers']) & set(c['layers']) and check.shape_dist(a['s'], c['s']) <= 1e-6:
                    par[find(ks[i])] = find(ks[j])
    for net, ks in bynet.items():
        pads = [k for k in ks if its[k]['what'] not in ('seg', 'via')]
        roots = {find(k) for k in pads}
        if len(roots) > 1:
            groups = [[its[k]['what'] for k in pads if find(k) == r][:6] for r in roots]
            errs.append(f'net {b.nets[net]} split into {len(roots)} groups: {groups[:4]}')
    return b, errs

if __name__ == '__main__':
    ok = True
    for n in sys.argv[1:] or ['he_main', 'he_remote']:
        b, errs = run(n)
        print(n, 'errors:', len(errs))
        for e in errs[:40]: print('  ', e)
        ok &= not errs
    sys.exit(0 if ok else 1)
