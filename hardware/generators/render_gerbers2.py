#!/usr/bin/env python3
"""Independent read-back of the Gerber/drill zips (parses the files, not the board model) -> PNG per board."""
import re, sys, os, zipfile
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
from matplotlib.collections import LineCollection, PatchCollection
import gen

def parse(txt):
    aps, cur, x, y, lines, flashes, regions, reg = {}, None, 0, 0, [], [], [], None
    for m in re.finditer(r'%ADD(\d+)C,([\d.]+)\*%', txt): aps[int(m.group(1))] = float(m.group(2))
    for cmd in re.findall(r'(?m)^([^%].*?)\*$', txt):
        if cmd == 'G36': reg = []; continue
        if cmd == 'G37': regions.append(reg); reg = None; continue
        m = re.match(r'^D(\d+)$', cmd)
        if m and int(m.group(1)) >= 10: cur = int(m.group(1)); continue
        m = re.match(r'^X(-?\d+)Y(-?\d+)D0([123])$', cmd)
        if not m: continue
        nx, ny, d = int(m.group(1)) / 1e6, int(m.group(2)) / 1e6, m.group(3)
        if reg is not None:
            reg.append((nx, ny))
        elif d == '1': lines.append(((x, y), (nx, ny), aps.get(cur, 0.6)))
        elif d == '3': flashes.append((nx, ny, aps.get(cur, 0.6)))
        x, y = nx, ny
    return lines, flashes, regions

def drills(txt):
    tools, cur, out = {}, None, []
    for line in txt.splitlines():
        m = re.match(r'^T(\d+)C([\d.]+)$', line)
        if m: tools[m.group(1)] = float(m.group(2)); continue
        m = re.match(r'^T(\d+)$', line)
        if m: cur = tools[m.group(1)]; continue
        m = re.match(r'^X([-\d.]+)Y([-\d.]+)$', line)
        if m: out.append((float(m.group(1)), float(m.group(2)), cur))
    return out

def render(name):
    z = zipfile.ZipFile(os.path.join(gen.ROOT, name, f'{name}_gerbers_JLCPCB.zip'))
    files = {n.split('-')[-1]: z.read(n).decode() for n in z.namelist()}
    fig, axs = plt.subplots(1, 2, figsize=(20, 9))
    for ax, side in zip(axs, ('F', 'B')):
        ax.set_facecolor('#1d3b26')
        for key, col, z_ in ((f'{side}_Cu', '#d4a017' if side == 'F' else '#5b9bd5', 1), (f'{side}_Silkscreen', 'white', 3)):
            fn = [k for k in files if k.startswith(key)]
            if not fn: continue
            lines, flashes, regions = parse(files[fn[0]])
            ax.add_collection(LineCollection([[a, b] for a, b, w in lines], linewidths=[w * 72 / 25.4 * 0.62 for a, b, w in lines], colors=col, zorder=z_, capstyle='round'))
            ax.add_collection(PatchCollection([Circle((x, y), d / 2) for x, y, d in flashes], color=col, zorder=z_))
            ax.add_collection(PatchCollection([Polygon(r) for r in regions], color=col, zorder=z_))
        lines, _, _ = parse(files[[k for k in files if k.startswith('Edge')][0]])
        ax.add_collection(LineCollection([[a, b] for a, b, w in lines], colors='yellow', linewidths=1, zorder=4))
        for tag, col in (('PTH.drl', 'black'), ('NPTH.drl', '#333')):
            ax.add_collection(PatchCollection([Circle((x, y), d / 2) for x, y, d in drills(files[tag])], color=col, zorder=5))
        ax.autoscale(); ax.set_aspect('equal'); ax.set_title(f'{name} {"front" if side == "F" else "back (seen from the front)"}')
        ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout(); out = os.path.join(gen.ROOT, name, 'gerber_check.png'); fig.savefig(out, dpi=90); print(out)

if __name__ == '__main__':
    for n in sys.argv[1:] or ['typing_left', 'typing_right', 'gaming_left', 'trackpad_revA']: render(n)
