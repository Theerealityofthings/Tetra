import sys, math
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
from layout import xf, rrect_poly
import he_board

def pad_poly(fx, fy, fa, p):
    x, y = xf(fx, fy, fa, *p['at']); w, h = p['size']
    return x, y, rrect_poly(x, y, w / 2, h / 2, fa)

def render(b, path, zoom=None):
    fig, ax = plt.subplots(figsize=(14, 11) if not zoom else (12, 12))
    ax.add_patch(Polygon(b.outline, closed=True, fc='#1d3b2a', ec='y', lw=1))
    for ref, fp, (fx, fy, fa), nets, val, lc in b.fps:
        for g in fp['graphics']:
            if g[0] == 'rect' and g[1] in ('F.SilkS', 'B.SilkS'):
                _, layer, x0, y0, x1, y1 = g[:6]
                poly = [xf(fx, fy, fa, x, y) for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
                ax.add_patch(Polygon(poly, closed=True, fc='none', ec='#ffffff' if layer == 'F.SilkS' else '#ffcc66', lw=.5))
        for p in fp['pads']:
            x, y, poly = pad_poly(fx, fy, fa, p)
            if p['kind'] == 'np':
                ax.add_patch(Circle((x, y), p['drill'] / 2, fc='black', ec='#888', lw=.3)); continue
            c = '#d4a73a' if p['kind'] == 'tht' else ('#e5533d' if p['side'] == 'F' else '#4a7fd6')
            if p['shape'] == 'circle' or p['kind'] == 'tht':
                ax.add_patch(Circle((x, y), max(p['size']) / 2, fc=c, ec='none'))
            else:
                ax.add_patch(Polygon(poly, closed=True, fc=c, ec='none'))
        if not ref.startswith(('SW', 'CB', 'CF')):
            ax.text(fx, fy, ref, color='w', fontsize=5 if not zoom else 8, ha='center', va='center')
    xs = [p[0] for p in b.outline]; ys = [p[1] for p in b.outline]
    if zoom: ax.set_xlim(zoom[0], zoom[1]); ax.set_ylim(zoom[3], zoom[2])
    else: ax.set_xlim(min(xs) - 3, max(xs) + 3); ax.set_ylim(max(ys) + 3, min(ys) - 3)
    ax.set_aspect('equal'); ax.set_facecolor('#222')
    fig.savefig(path, dpi=110, bbox_inches='tight'); plt.close(fig)

if __name__ == '__main__':
    for n in sys.argv[1:] or ['he_main', 'he_remote']:
        b = he_board.HEBoard(n)
        render(b, f'/tmp/{n}.png')
        if n == 'he_main': render(b, f'/tmp/{n}_zone.png', zoom=(97, 130, -16, 50))
        print(n, 'fps', len(b.fps), 'nets', len(b.nets))

def render_routed(name, path, zoom=None):
    import pickle, gen
    b = pickle.load(open(f'{gen.HERE}/{name}.pkl', 'rb'))['board']
    import matplotlib.pyplot as plt
    render(b, path, zoom)
    fig = plt.figure()
    import matplotlib.image as mpimg
    # redraw with tracks
    fig, ax = plt.subplots(figsize=(14, 11) if not zoom else (12, 12))
    ax.add_patch(Polygon(b.outline, closed=True, fc='#1d3b2a', ec='y', lw=1))
    for ref, fp, (fx, fy, fa), nets, val, lc in b.fps:
        for p in fp['pads']:
            x, y, poly = pad_poly(fx, fy, fa, p)
            if p['kind'] == 'np':
                ax.add_patch(Circle((x, y), p['drill'] / 2, fc='black', ec='#888', lw=.3)); continue
            c = '#d4a73a' if p['kind'] == 'tht' else ('#e5533d' if p['side'] == 'F' else '#4a7fd6')
            if p['shape'] == 'circle' or p['kind'] == 'tht':
                ax.add_patch(Circle((x, y), max(p['size']) / 2, fc=c, ec='none'))
            else:
                ax.add_patch(Polygon(poly, closed=True, fc=c, ec='none'))
        if zoom and not ref.startswith(('SW',)):
            ax.text(fx, fy, ref, color='w', fontsize=7, ha='center', va='center')
    for x1, y1, x2, y2, l, n in b.segs:
        ax.plot([x1, x2], [y1, y2], color='#ff7060' if l == 0 else '#80b0ff', lw=0.6 if not zoom else 1.2)
    for x, y, n in b.vias:
        ax.add_patch(Circle((x, y), 0.3, fc='#cccccc', ec='none'))
    xs = [p[0] for p in b.outline]; ys = [p[1] for p in b.outline]
    if zoom: ax.set_xlim(zoom[0], zoom[1]); ax.set_ylim(zoom[3], zoom[2])
    else: ax.set_xlim(min(xs) - 3, max(xs) + 3); ax.set_ylim(max(ys) + 3, min(ys) - 3)
    ax.set_aspect('equal'); ax.set_facecolor('#222')
    fig.savefig(path, dpi=110, bbox_inches='tight'); plt.close('all')
