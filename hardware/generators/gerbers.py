#!/usr/bin/env python3
"""Write JLCPCB-ready Gerber (RS-274X) + Excellon drill files for every board, straight from the board
models (same geometry the KiCad files are written from), silkscreen text included, zipped per board.

    python3 gerbers.py            # all boards
"""
import os, sys, math, pickle, re, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import gen
from layout import xf, rrect_poly

ox, oy = gen.PCB_OFFSET
T = lambda x, y: (x + ox, -(y + oy))          # board coords -> Gerber/CPL coords (same as the placement files)
MASK_EXP = 0.05
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
PX = 0.03                                     # silkscreen text raster pitch (mm)

def fmt(v): return str(int(round(v * 1e6)))

class Layer:
    def __init__(self, name, func):
        self.name, self.func = name, func
        self.aps = {}
        self.ops = []           # ('flash', key, x, y) | ('line', key, x1, y1, x2, y2) | ('region', pts)
    def ap(self, kind, size):
        k = (kind, round(size, 4))
        if k not in self.aps: self.aps[k] = 10 + len(self.aps)
        return k
    def write(self, path, gen_name):
        L = [f'%TF.GenerationSoftware,{gen_name}*%', f'%TF.FileFunction,{self.func}*%',
             '%FSLAX46Y46*%', '%MOMM*%', '%LPD*%']
        for (kind, size), d in self.aps.items():
            L.append(f'%ADD{d}C,{size}*%')
        L.append('G01*')
        cur = None
        for op in self.ops:
            if op[0] == 'region':
                L.append('G36*')
                (x0, y0), rest = op[1][0], op[1][1:]
                L.append(f'X{fmt(x0)}Y{fmt(y0)}D02*')
                for x, y in rest + [op[1][0]]:
                    L.append(f'X{fmt(x)}Y{fmt(y)}D01*')
                L.append('G37*')
                continue
            d = self.aps[op[1]]
            if d != cur: L.append(f'D{d}*'); cur = d
            if op[0] == 'flash':
                L.append(f'X{fmt(op[2])}Y{fmt(op[3])}D03*')
            else:
                L.append(f'X{fmt(op[2])}Y{fmt(op[3])}D02*')
                L.append(f'X{fmt(op[4])}Y{fmt(op[5])}D01*')
        L.append('M02*')
        open(path, 'w').write('\n'.join(L) + '\n')

_fonts = {}
def text_lines(txt, x, y, size, angle, mirror):
    """text centred at board point (x, y), cap height `size` mm, rotated `angle` deg (KiCad sense),
    mirrored for the back side -> list of scan-line segments in board coords"""
    px_per_mm = 1 / PX
    fsz = int(round(size * px_per_mm / 0.73))          # DejaVu cap height is ~0.73 em
    font = _fonts.setdefault(fsz, ImageFont.truetype(FONT, fsz))
    l, t, r, b = font.getbbox(txt)
    img = Image.new('1', (r - l + 4, b - t + 4), 0)
    ImageDraw.Draw(img).text((2 - l, 2 - t), txt, font=font, fill=1)
    a = np.array(img)
    H, W = a.shape
    # vertical centre on the cap height of 'H'
    hl, ht, hr, hb = font.getbbox('H')
    cy0 = (ht + hb) / 2 - t + 2
    out = []
    for row in range(H):
        cols = np.flatnonzero(np.diff(np.concatenate(([0], a[row].astype(np.int8), [0]))))
        for s, e in zip(cols[::2], cols[1::2]):
            u0, u1 = (s - W / 2) * PX, (e - 1 - W / 2) * PX
            v = (row - cy0) * PX
            if mirror: u0, u1 = -u0, -u1
            out.append((xf(x, y, angle, u0, v), xf(x, y, angle, u1, v)))
    return out

def board_texts(pcb_path):
    """gr_text items on silkscreen layers, read back from the written .kicad_pcb (absolute coordinates)"""
    s = open(pcb_path).read()
    out = []
    for m in re.finditer(r'\(gr_text "([^"]*)" \(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\) \(layer "([FB]\.SilkS)"\).*?\(size ([\d.]+)', s):
        txt, x, y, a, layer, size = m.groups()
        out.append((txt, float(x) - ox, float(y) - oy, float(size), float(a or 0), layer))
    return out

def write(name, b, pcb_path):
    outdir = os.path.join(gen.ROOT, name, 'gerbers'); os.makedirs(outdir, exist_ok=True)
    L = {k: Layer(*v) for k, v in {
        'F.Cu': ('F_Cu', 'Copper,L1,Top'), 'B.Cu': ('B_Cu', 'Copper,L2,Bot'),
        'F.Mask': ('F_Mask', 'Soldermask,Top'), 'B.Mask': ('B_Mask', 'Soldermask,Bot'),
        'F.Paste': ('F_Paste', 'Paste,Top'), 'B.Paste': ('B_Paste', 'Paste,Bot'),
        'F.SilkS': ('F_Silkscreen', 'Legend,Top'), 'B.SilkS': ('B_Silkscreen', 'Legend,Bot'),
        'Edge.Cuts': ('Edge_Cuts', 'Profile,NP')}.items()}
    pth, npth = [], []
    def rect_region(layer, x, y, hw, hh, a, exp=0.0):
        L[layer].ops.append(('region', [T(*p) for p in rrect_poly(x, y, hw + exp, hh + exp, a)]))
    def circ(layer, x, y, d):
        L[layer].ops.append(('flash', L[layer].ap('C', d), *T(x, y)))
    texts = []
    for ref, fp, (fx, fy, fa), nets, val in b.fps:
        for p in fp['pads']:
            x, y = xf(fx, fy, fa, *p['at'])
            sx, sy = p['size']
            if p['kind'] == 'np':
                npth.append((x, y, p['drill']))
                for m in ('F.Mask', 'B.Mask'): circ(m, x, y, sx + 2 * MASK_EXP)
                continue
            layers = ['F', 'B'] if p['kind'] == 'tht' else [p.get('layer', 'B')]
            for s in layers:
                if p['shape'] == 'rect':
                    rect_region(f'{s}.Cu', x, y, sx / 2, sy / 2, fa)
                    if not p.get('cu_only'):
                        rect_region(f'{s}.Mask', x, y, sx / 2, sy / 2, fa, MASK_EXP)
                        if p['kind'] == 'smd': rect_region(f'{s}.Paste', x, y, sx / 2, sy / 2, fa)
                else:
                    circ(f'{s}.Cu', x, y, sx)
                    if not p.get('cu_only'): circ(f'{s}.Mask', x, y, sx + 2 * MASK_EXP)
            if p['kind'] == 'tht':
                pth.append((x, y, p['drill']))
        for kind, layer, x1, y1, x2, y2, w in fp['graphics']:
            if layer not in ('F.SilkS', 'B.SilkS'): continue
            c = [xf(fx, fy, fa, px, py) for px, py in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]]
            k = L[layer].ap('C', max(w, 0.15))
            for i in range(4):
                L[layer].ops.append(('line', k, *T(*c[i]), *T(*c[(i + 1) % 4])))
        for txt, tx, ty, sz, tl in fp['texts']:
            if tl in ('F.SilkS', 'B.SilkS'):
                texts.append((txt, *xf(fx, fy, fa, tx, ty), sz, fa, tl))
        if fp['reflayer'] in ('F.SilkS', 'B.SilkS'):
            texts.append((ref, *xf(fx, fy, fa, *fp['refpos']), 1.0, fa, fp['reflayer']))
    texts += board_texts(pcb_path)
    for txt, x, y, sz, a, layer in texts:
        k = L[layer].ap('C', PX * 1.25)
        for (x1, y1), (x2, y2) in text_lines(txt, x, y, sz, a, layer.startswith('B')):
            L[layer].ops.append(('line', k, *T(x1, y1), *T(x2, y2)))
    for x1, y1, x2, y2, l, n in b.segs:
        lay = 'F.Cu' if l == 0 else 'B.Cu'
        L[lay].ops.append(('line', L[lay].ap('C', gen.TRACE_W), *T(x1, y1), *T(x2, y2)))
    for x, y, n in b.vias:
        circ('F.Cu', x, y, gen.VIA_D); circ('B.Cu', x, y, gen.VIA_D)
        pth.append((x, y, gen.VIA_DRILL))
    ol = b.h['outline'] if hasattr(b, 'h') and b.h else b.outline
    k = L['Edge.Cuts'].ap('C', 0.1)
    for i in range(len(ol)):
        L['Edge.Cuts'].ops.append(('line', k, *T(*ol[i]), *T(*ol[(i + 1) % len(ol)])))
    ext = {'F.Cu': 'gtl', 'B.Cu': 'gbl', 'F.Mask': 'gts', 'B.Mask': 'gbs', 'F.Paste': 'gtp', 'B.Paste': 'gbp',
           'F.SilkS': 'gto', 'B.SilkS': 'gbo', 'Edge.Cuts': 'gm1'}
    files = []
    for key, lay in L.items():
        if key.endswith('Paste') and not lay.ops: continue
        fn = os.path.join(outdir, f'{name}-{lay.name}.{ext[key]}'); lay.write(fn, name); files.append(fn)
    for tag, holes, plated in (('PTH', pth, True), ('NPTH', npth, False)):
        tools = sorted({round(d, 3) for _, _, d in holes})
        D = ['M48', f'; DRILL file {name}', '; FORMAT={-:-/ absolute / metric / decimal}',
             f'; #@! TF.FileFunction,{"Plated" if plated else "NonPlated"},1,2,{"PTH" if plated else "NPTH"}', 'FMAT,2', 'METRIC']
        for i, d in enumerate(tools): D.append(f'T{i + 1}C{d:.3f}')
        D += ['%', 'G90', 'G05']
        for i, d in enumerate(tools):
            D.append(f'T{i + 1}')
            for x, y, dd in holes:
                if round(dd, 3) == d:
                    gx, gy = T(x, y); D.append(f'X{gx:.3f}Y{gy:.3f}')
        D += ['M30']
        fn = os.path.join(outdir, f'{name}-{tag}.drl'); open(fn, 'w').write('\n'.join(D) + '\n'); files.append(fn)
    zp = os.path.join(gen.ROOT, name, f'{name}_gerbers_JLCPCB.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in files: z.write(fn, os.path.basename(fn))
    xs = [p[0] for p in ol]; ys = [p[1] for p in ol]
    print(f'{name}: {len(pth)} plated / {len(npth)} non-plated holes, {len(texts)} silk texts, '
          f'{max(xs) - min(xs):.1f} x {max(ys) - min(ys):.1f} mm -> {zp}')
    return zp

def load_board(name):
    d = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))
    if 'board' in d: return d['board']
    b = gen.Board(d['half']); b.segs = d['segs']; b.vias = d['vias']; return b

def main(names=None):
    import gen_tp
    names = names or [p[0] for p in gen.PROJECTS] + [gen_tp.NAME, 'stick_module']
    for n in names:
        write(n, load_board(n), os.path.join(gen.ROOT, n, f'{n}.kicad_pcb'))

if __name__ == '__main__':
    main(sys.argv[1:] or None)
