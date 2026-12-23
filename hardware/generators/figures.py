#!/usr/bin/env python3
"""Layout pictures (finger-coloured) and a true 1:1 US Letter printout for a hand test."""
import os, pickle
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon, Circle, Rectangle
import gen
from layout import rrect_poly, CAP, MODULE_AT, MODULE_ANGLE, MODULE_RECT, xf

SHOW_STICK = False
FINGER = {'P': ('#e15759', 'pinky'), 'R': ('#f28e2b', 'ring'), 'M': ('#59a14f', 'middle'),
          'I': ('#4e79a7', 'index'), 'A': ('#76b7d6', 'index (inner)'), 'T': ('#b07aa1', 'thumb')}

def half(name):
    return pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['half']

def draw(ax, h, dx=0.0, label=True, lw=0.6):
    ol = [(x + dx, y) for x, y in h['outline']]
    ax.add_patch(Polygon(ol, closed=True, fc='#f4f4f4', ec='black', lw=lw))
    for n, x, y, a in h['keys']:
        col = FINGER[n[0]][0]
        ax.add_patch(Polygon(rrect_poly(x + dx, y, CAP, CAP, a), closed=True, fc=col, ec='black', lw=lw * 0.6, alpha=0.85))
        if label: ax.text(x + dx, y, n, ha='center', va='center', fontsize=7, color='white', weight='bold')
    px, py = h['mcu']
    ax.add_patch(Rectangle((px - 10.5 + dx, py - 25.5), 21, 51, fill=False, ls='--', lw=lw, ec='#666'))
    ax.text(px + dx, py, 'Pico\n(behind)', ha='center', va='center', fontsize=6, color='#666')
    for hx, hy in h['holes']:
        ax.add_patch(Circle((hx + dx, hy), 1.1, fc='white', ec='black', lw=lw))
    if h.get('port') and SHOW_STICK:  # plug-in stick module (joystick version: later)
        x0, x1, y0, y1 = MODULE_RECT
        mp = [xf(MODULE_AT[0] + dx, MODULE_AT[1], MODULE_ANGLE, u, v) for u, v in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
        ax.add_patch(Polygon(mp, closed=True, fill=False, ls='--', lw=lw, ec='#666'))
        ax.add_patch(Circle((MODULE_AT[0] + dx, MODULE_AT[1]), 9.0, fc='#b07aa1', ec='black', lw=lw, alpha=0.85))
        ax.add_patch(Circle((MODULE_AT[0] + dx, MODULE_AT[1]), 5.0, fc='#8a5a7f', ec='black', lw=lw * 0.6))
        if label: ax.text(MODULE_AT[0] + dx, MODULE_AT[1] + 15, 'stick (default spot,\non mini arm)', ha='center', va='center', fontsize=6, color='#666')
    if h['joy']:
        (sx, sy), sa = h['stick']
        ax.add_patch(Circle((sx + dx, sy), 9.0, fc='#b07aa1', ec='black', lw=lw, alpha=0.85))
        ax.add_patch(Circle((sx + dx, sy), 5.0, fc='#8a5a7f', ec='black', lw=lw * 0.6))
        if label: ax.text(sx + dx, sy, 'stick', ha='center', va='center', fontsize=7, color='white', weight='bold')

def pictures():
    L, R, G = half('typing_left'), half('typing_right'), half('gaming_left')
    for fname, parts in (('layout_typing.png', [(L, 0), (R, 150)]), ('layout_gaming_left.png', [(G, 0)])):
        fig, ax = plt.subplots(figsize=(14 if len(parts) > 1 else 8, 6))
        for h, dx in parts: draw(ax, h, dx)
        for k, (c, t) in FINGER.items():
            ax.plot([], [], 's', color=c, label=t, ms=10)
        ax.legend(loc='lower center', ncol=6, frameon=False, bbox_to_anchor=(0.5, -0.12))
        ax.set_aspect('equal'); ax.autoscale(); ax.invert_yaxis(); ax.axis('off')
        ax.set_title('17 x 17 mm key pitch (Choc v1 + CFX keycaps), as seen from the front')
        fig.tight_layout(); fig.savefig(os.path.join(gen.ROOT, fname), dpi=110); plt.close(fig)

def printout():
    """US Letter landscape, 1 unit = 1 mm exactly"""
    W, H = 279.4, 215.9
    path = os.path.join(gen.ROOT, 'layout_1to1_letter.pdf')
    with PdfPages(path) as pdf:
        for title, parts in (('TYPING halves, 1:1 (print at 100% / "actual size", no scaling)',
                              [(half('typing_left'), 0.0), (half('typing_right'), None)]),
                             ('GAMING left half, 1:1 (print at 100% / "actual size", no scaling)', [(half('gaming_left'), 0.0)])):
            fig = plt.figure(figsize=(W / 25.4, H / 25.4))
            ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
            # place the halves: left half at x0, right half after a 12 mm gap
            xs0 = 12.0
            hs = []
            for h, _ in parts:
                mnx = min(p[0] for p in h['outline']); mxx = max(p[0] for p in h['outline'])
                hs.append((h, mnx, mxx))
            total = sum(m2 - m1 for _, m1, m2 in hs) + 12 * (len(hs) - 1)
            x = (W - total) / 2
            for h, m1, m2 in hs:
                mny = min(p[1] for p in h['outline']); mxy = max(p[1] for p in h['outline'])
                dy = (H - (mxy - mny)) / 2 - mny + 6
                ax2 = ax
                import matplotlib.transforms as mt
                tr = mt.Affine2D().translate(x - m1, dy) + ax.transData
                for art_before in [len(ax.patches), len(ax.texts)]: pass
                n0p, n0t = len(ax.patches), len(ax.texts)
                draw(ax, h, 0.0, lw=0.5)
                for p in ax.patches[n0p:]: p.set_transform(tr)
                for t in ax.texts[n0t:]: t.set_transform(tr)
                x += (m2 - m1) + 12
            ax.text(W / 2, 10, title, ha='center', fontsize=10, weight='bold')
            ax.text(W / 2, 15, 'Check: the bar below must measure exactly 50 mm. Rest your hands on the keys; '
                    'the thumb should fall naturally on the middle thumb key (or the stick).', ha='center', fontsize=7)
            ax.plot([20, 70], [H - 12, H - 12], 'k', lw=2)
            for xx in (20, 70): ax.plot([xx, xx], [H - 14, H - 10], 'k', lw=1)
            ax.text(45, H - 15, '50 mm', ha='center', fontsize=8)
            pdf.savefig(fig); plt.close(fig)
    return path

if __name__ == '__main__':
    pictures(); print(printout())
