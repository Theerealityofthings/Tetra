#!/usr/bin/env python3
"""Independent checks on the generated boards: clearances, connectivity, s-expr balance; renders a preview PNG."""
import math, os, pickle, sys, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
from layout import xf, rrect_poly
from matplotlib.patches import Polygon as MPoly
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon

def segseg(a, b, c, d):
    def pd(p, a, b):
        vx, vy = b[0]-a[0], b[1]-a[1]; L = vx*vx+vy*vy
        t = 0 if L == 0 else max(0, min(1, ((p[0]-a[0])*vx+(p[1]-a[1])*vy)/L))
        return math.hypot(p[0]-a[0]-t*vx, p[1]-a[1]-t*vy)
    def inter(a, b, c, d):
        def o(p, q, r): return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
        o1, o2, o3, o4 = o(a,b,c), o(a,b,d), o(c,d,a), o(c,d,b)
        return (o1*o2 < 0) and (o3*o4 < 0)
    if inter(a, b, c, d): return 0.0
    return min(pd(a, c, d), pd(b, c, d), pd(c, a, b), pd(d, a, b))

def shape_dist(s1, s2):
    """shapes: ('cap', ax,ay,bx,by,r) or ('rect', cx,cy,hw,hh,ang). edge-to-edge distance (<=0 overlap)"""
    def edges(s):
        if s[0] == 'cap': return [((s[1], s[2]), (s[3], s[4]))], s[5]
        p = rrect_poly(*s[1:6])
        return [(p[i], p[(i+1) % 4]) for i in range(4)], 0
    def inside(pt, s):
        if s[0] != 'rect': return False
        _, cx, cy, hw, hh, a = s
        c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
        bx, by = pt[0]-cx, pt[1]-cy
        return abs(bx*c - by*sn) <= hw + 1e-9 and abs(bx*sn + by*c) <= hh + 1e-9
    e1, r1 = edges(s1); e2, r2 = edges(s2)
    for a, b in e1:
        if inside(a, s2): return -1
    for a, b in e2:
        if inside(a, s1): return -1
    if s1[0] == 'cap' and inside((s1[1], s1[2]), s2): return -1
    if s2[0] == 'cap' and inside((s2[1], s2[2]), s1): return -1
    d = min(segseg(a, b, c, e) for a, b in e1 for c, e in e2)
    return d - r1 - r2

def load(name):
    return pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))

def items(data):
    if 'board' in data:
        b = data['board']
    else:
        b = gen.Board(data['half']); b.segs = data['segs']; b.vias = data['vias']
    out = []
    for layers, net, kind, geom, ref, num in b.pad_prims():
        s = ('cap',) + tuple(geom) if kind == 'cap' else ('rect',) + tuple(geom) + ((0,) if len(geom) == 4 else ())
        out.append(dict(layers=layers, net=net, s=s, what=f'{ref}.{num}', hole=net < 0, drill=None))
    for x1, y1, x2, y2, l, n in b.segs:
        out.append(dict(layers=(l,), net=n, s=('cap', x1, y1, x2, y2, gen.TRACE_W/2), what='seg', hole=False))
    for x, y, n in b.vias:
        out.append(dict(layers=(0, 1), net=n, s=('cap', x, y, x, y, gen.VIA_D/2), what='via', hole=False))
    return b, out

def check(name):
    data = load(name); b, its = items(data)
    errs = []
    # clearance
    for i in range(len(its)):
        a = its[i]
        for j in range(i+1, len(its)):
            c = its[j]
            if a['hole'] and c['hole']: continue
            if a['net'] == c['net'] and not (a['hole'] or c['hole']): continue
            if not set(a['layers']) & set(c['layers']): continue
            need = gen.HOLE_CLEAR if (a['hole'] or c['hole']) else gen.CLEAR
            # quick bbox reject
            sa, sc = a['s'], c['s']
            d = shape_dist(sa, sc)
            if d < need - 1e-3:
                errs.append(f'clearance {d:.3f} < {need}: {a["what"]}(net {a["net"]}) vs {c["what"]}(net {c["net"]})')
    # via drill spacing (hole to hole, any net)
    vs = b.vias
    for i in range(len(vs)):
        for j in range(i+1, len(vs)):
            if math.hypot(vs[i][0]-vs[j][0], vs[i][1]-vs[j][1]) - gen.VIA_DRILL < 0.25:
                errs.append(f'via hole spacing {vs[i]} {vs[j]}')
    # edge clearance
    ol = b.h['outline']
    for it in its:
        if it['hole']: continue
        for k in range(len(ol)):
            e = ('cap', ol[k][0], ol[k][1], ol[(k+1) % len(ol)][0], ol[(k+1) % len(ol)][1], 0)
            if shape_dist(it['s'], e) < gen.EDGE_CLEAR - 1e-3:
                errs.append(f'edge clearance {it["what"]}')
    # connectivity per net
    from collections import defaultdict
    bynet = defaultdict(list)
    for k, it in enumerate(its):
        if it['net'] > 0: bynet[it['net']].append(k)
    par = list(range(len(its)))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for net, ks in bynet.items():
        for i in range(len(ks)):
            for j in range(i+1, len(ks)):
                a, c = its[ks[i]], its[ks[j]]
                if set(a['layers']) & set(c['layers']) and shape_dist(a['s'], c['s']) <= 1e-6:
                    par[find(ks[i])] = find(ks[j])
    for net, ks in bynet.items():
        pads = [k for k in ks if its[k]['what'] not in ('seg', 'via')]
        roots = {find(k) for k in pads}
        if len(roots) > 1:
            errs.append(f'net {b.nets[net]} split into {len(roots)} groups: ' + str([[its[k]["what"] for k in pads if find(k) == r] for r in roots]))
        dangling = [k for k in ks if its[k]['what'] in ('seg', 'via') and find(k) not in roots]
        if dangling: errs.append(f'net {b.nets[net]}: {len(dangling)} dangling items')
    # s-expression balance
    d = os.path.join(gen.ROOT, name)
    for fn in [f'{name}.kicad_pcb', f'{name}.kicad_sch']:
        t = open(os.path.join(d, fn)).read()
        t2 = re.sub(r'"(?:[^"\\]|\\.)*"', '""', t)
        depth = 0; mn = 0
        for ch in t2:
            if ch == '(': depth += 1
            elif ch == ')': depth -= 1; mn = min(mn, depth)
        if depth != 0 or mn < 0: errs.append(f'{fn}: paren imbalance {depth} {mn}')
    return b, errs

def render(b, path, name):
    fig, ax = plt.subplots(figsize=(14, 9), dpi=110)
    ol = b.h['outline']
    ax.add_patch(Polygon(ol, closed=True, fc='#1f3d2b', ec='#d8c36a', lw=1.2))
    for ref, fp, (fx, fy, fa), nets, val in b.fps:
        if ref.startswith('SW'):
            ax.add_patch(MPoly(rrect_poly(fx, fy, 8.75, 8.25, fa), closed=True, fc='#ffffff10', ec='#ffffff66', lw=0.8, ls='--'))
            ax.text(*xf(fx, fy, fa, 0, 4.8), val.split()[-1], color='w', ha='center', va='center', fontsize=8, alpha=.7, rotation=fa)
        for p in fp['pads']:
            x, y = xf(fx, fy, fa, *p['at'])
            if p['kind'] == 'np':
                ax.add_patch(Circle((x, y), p['size'][0]/2, fc='black', ec='#888', lw=.3))
            elif p['kind'] == 'smd':
                ax.add_patch(MPoly(rrect_poly(x, y, p['size'][0]/2, p['size'][1]/2, fa), closed=True, fc='#e5533d' if p.get('layer') == 'F' else '#4a7fd6', ec='none', alpha=.9, zorder=3 if p.get('layer') == 'F' else 2))
            else:
                ax.add_patch(Circle((x, y), p['size'][0]/2, fc='#d4a73a', ec='none')); ax.add_patch(Circle((x, y), p['drill']/2, fc='black'))
        if ref == 'U2' and fp['name'].startswith(('ALPS', 'TMR', 'Stick', 'RKJ')):
            ax.add_patch(MPoly(rrect_poly(fx, fy, 6.5, 6.5, fa), closed=True, fc='none', ec='#ffffff', lw=1))
            ax.add_patch(Circle((fx, fy), 4.5, fc='none', ec='#ffffff', lw=1))
            ax.text(*xf(fx, fy, fa, 0, 3), 'TMR stick', color='w', ha='center', fontsize=7, rotation=fa)
        if ref == 'U1' and 'Pico' in fp['name']:
            ax.add_patch(Rectangle((fx-10.5, fy-25.5), 21, 51, fc='none', ec='#ffaa00', lw=1, ls='--'))
            ax.text(fx, fy-23.5, 'USB', color='#ffaa00', ha='center', fontsize=7)
            ax.text(fx, fy, 'Pico\n(underneath)' if 'Top' not in fp['name'] else 'Pico 2', color='#ffaa00', ha='center', va='center', fontsize=8)
    z = b.h.get('zone')
    if z:
        ax.add_patch(Rectangle((z[0], z[1]), z[2]-z[0], z[3]-z[1], fc='none', ec='#ffffff', lw=1, ls=':'))
        ax.text((z[0]+z[2])/2, (z[1]+z[3])/2, 'thumbstick\nmount area', color='w', ha='center', va='center', fontsize=9)
    for x1, y1, x2, y2, l, n in b.segs:
        ax.plot([x1, x2], [y1, y2], color='#e5533d' if l == 0 else '#4aa3ff', lw=1.1, solid_capstyle='round', alpha=.9)
    for x, y, n in b.vias:
        ax.add_patch(Circle((x, y), .3, fc='#cccccc', ec='none'))
    xs = [p[0] for p in ol]; ys = [p[1] for p in ol]
    ax.set_xlim(min(xs)-3, max(xs)+3); ax.set_ylim(max(ys)+3, min(ys)-3)
    ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(f'{name}: red = top copper, blue = bottom copper', color='k')
    fig.savefig(path, bbox_inches='tight'); plt.close(fig)

if __name__ == '__main__':
    ok = True
    names = [n for n, _, _ in gen.PROJECTS] + [n for n in ('stick_module',) if os.path.exists(os.path.join(gen.HERE, f'{n}.pkl'))]
    for name in names:
        b, errs = check(name)
        print(name, 'errors:', len(errs))
        for e in errs[:30]: print('  ', e)
        ok &= not errs
        render(b, os.path.join(gen.ROOT, f'preview_{name}.png'), name)
    sys.exit(0 if ok else 1)
