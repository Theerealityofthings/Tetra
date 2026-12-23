"""KiCad 8 files for the magnetic keyboard boards (4 layers, parts on the back) + JLC BOM/CPL + switch plates."""
import os, sys, csv, json, pickle, math
import gen, he_route, he_board
from gen import uid, f, PCB_OFFSET
from layout import xf, rrect_poly

LAYERS4 = '''  (layers
    (0 "F.Cu" signal)
    (1 "In1.Cu" power)
    (2 "In2.Cu" power)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings")
    (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1")
    (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user)
    (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user)
    (49 "F.Fab" user)
  )'''

STACKUP = '''  (setup
    (stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
      (layer "In1.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 2" (type "core") (thickness 0.8808) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
      (layer "In2.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 3" (type "prepreg") (thickness 0.0994) (material "FR4") (epsilon_r 4.1) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "ENIG")
      (dielectric_constraints no)
    )
    (pad_to_mask_clearance 0)
    (allow_soldermask_bridges_in_footprints no)
  )'''

def brand_lines(side, s_brand, s_model):
    """split wordmark: company name on the left half, model name on the right half, one line each.
    (text, size, half-width, stroke, dy)"""
    if side == 'L':
        # stacked, read top to bottom: company / model / drop (dy in mm, KiCad y down, from the old single-line spot)
        rows = [('THEE REALITY OF THINGS', s_brand, -2.76), ('TETRA', 1.2 * s_brand, -1.16), ('RELEASE 1', 0.8 * s_brand, 0.34)]
        return [(t, sz, 0.5 * 0.92 * sz * len(t), round(s_brand * 0.13, 3), dy) for t, sz, dy in rows]
    m = 'Tetra'
    return [(m, s_model, 0.5 * 0.92 * s_model * len(m), round(s_model * 0.2, 3), 0.0)]

def label_spot(b, text, size=1.0, plate=False, hw=None, hh=None):
    """first clear spot for a back-silk label: inside the outline (1 mm margin), no back pads or holes under it"""
    import he_route as R, math
    ol = b.outline
    def inside(px, py):
        c = False
        for i in range(len(ol)):
            (x1, y1), (x2, y2) = ol[i], ol[(i + 1) % len(ol)]
            if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1): c = not c
        return c
    def edge_d(px, py):
        best = 1e9
        for i in range(len(ol)):
            (x1, y1), (x2, y2) = ol[i], ol[(i + 1) % len(ol)]
            vx, vy = x2 - x1, y2 - y1; L2 = vx * vx + vy * vy or 1e-12
            t = max(0, min(1, ((px - x1) * vx + (py - y1) * vy) / L2))
            best = min(best, math.hypot(px - x1 - t * vx, py - y1 - t * vy))
        return best
    if hw is None: hw = 0.5 * 0.92 * size * len(text) + 0.3
    if hh is None: hh = 0.5 * size + 0.4
    obst = []
    if plate:   # switch cutouts and screw holes are the only obstacles on a plate
        obst = [(k[1] - 8.0, k[2] - 8.0, k[1] + 8.0, k[2] + 8.0) for k in b.keys] + [(x - 2.0, y - 2.0, x + 2.0, y + 2.0) for x, y in b.holes]
    for layers, net, kind, g, ref, key in ([] if plate else R.pad_prims(b)):
        if 1 in layers:
            if kind == 'rrect': x, y, p, q, _ = g; r = math.hypot(p, q)
            else: x, y, r = (g[0] + g[2]) / 2, (g[1] + g[3]) / 2, g[4] + math.hypot(g[2] - g[0], g[3] - g[1]) / 2
            obst.append((x - r, y - r, x + r, y + r))
    for ref, fp, (fx, fy, fa), *_ in ([] if plate else b.fps):     # whole part outlines (silkscreen), not just pads
        if fp.get('side', 'B') != 'B' or 'Kailh' in fp['name']: continue
        pp = [R.xf(fx, fy, fa, p['at'][0] + sx * p['size'][0] / 2, p['at'][1] + sy * p['size'][1] / 2)
              for p in fp['pads'] if p['kind'] != 'np' for sx in (-1, 1) for sy in (-1, 1)]
        if pp:
            obst.append((min(q[0] for q in pp) - 0.8, min(q[1] for q in pp) - 0.8, max(q[0] for q in pp) + 0.8, max(q[1] for q in pp) + 0.8))
    cx = 114.0 if b.main else b.X(114.0)
    cands = sorted(((x * 0.5, y * 0.5) for x in range(0, 260) for y in range(-34, 134)),
                   key=lambda p: abs(p[0] - cx) + abs(p[1] - 47.0))
    for x, y in cands:
        x0, y0, x1, y1 = x - hw, y - hh, x + hw, y + hh
        if any(o[0] < x1 and o[2] > x0 and o[1] < y1 and o[3] > y0 for o in obst): continue
        pts = [(x0 + (x1 - x0) * k / 8, yy) for k in range(9) for yy in (y0, y1)] + [(x0, y), (x1, y)]
        if all(inside(*p) and edge_d(*p) >= 1.0 for p in pts):
            return x, y
    raise RuntimeError('no label spot')

def fp_text(fp, ref, val, at, nets, netids, name):
    side = fp['side']
    fx, fy, fa = at
    L = [f'  (footprint "keeb:{fp["name"]}"', f'    (layer "{side}.Cu")', f'    (uuid "{uid(name, ref, "fp")}")',
         f'    (at {f(fx)} {f(fy)}{(" " + f(fa)) if fa else ""})']
    fab = f'{side}.Fab'
    mir = ' (justify mirror)' if side == 'B' else ''
    for pn, pv, dy, hide in (('Reference', ref, -1.6, False), ('Value', val, 1.6, True)):
        L.append(f'    (property "{pn}" "{pv}" (at 0 {f(dy)} {f(fa)}) (layer "{fab}") {"(hide yes) " if hide else ""}'
                 f'(uuid "{uid(name, ref, pn)}") (effects (font (size 0.8 0.8) (thickness 0.12)){mir}))')
    L.append(f'    (attr {fp["attr"]})')
    for i, g in enumerate(fp['graphics']):
        if g[0] == 'rect':
            _, layer, x1, y1, x2, y2 = g[:6]
            L.append(f'    (fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.12) (type solid)) (fill none) (layer "{layer}") (uuid "{uid(name, ref, "g", i)}"))')
        elif g[0] == 'line':
            _, layer, x1, y1, x2, y2 = g[:6]
            L.append(f'    (fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.12) (type solid)) (layer "{layer}") (uuid "{uid(name, ref, "g", i)}"))')
        elif g[0] == 'circle':
            _, layer, cx, cy, r = g[:5]
            L.append(f'    (fp_circle (center {f(cx)} {f(cy)}) (end {f(cx + r)} {f(cy)}) (stroke (width 0.12) (type solid)) (fill none) (layer "{layer}") (uuid "{uid(name, ref, "g", i)}"))')
    for i, p in enumerate(fp['pads']):
        x, y = p['at']
        ang = (fa + p.get('rot', 0)) % 360
        A = f' {f(ang)}' if ang else ''
        sx, sy = p['size']
        u = f' (uuid "{uid(name, ref, "p", i)}")'
        net = ''
        if p['num'] and nets.get(p['num']):
            nn = nets[p['num']]; net = f' (net {netids[nn]} "{nn}")'
        if p['kind'] == 'np':
            L.append(f'    (pad "" np_thru_hole circle (at {f(x)} {f(y)}{A}) (size {f(sx)} {f(sy)}) (drill {f(p["drill"])}) (layers "*.Cu" "*.Mask"){u})')
        elif p['kind'] == 'smd':
            s = p['side']
            shape = 'circle' if p['shape'] == 'circle' else 'roundrect'
            rr = ' (roundrect_rratio 0.25)' if shape == 'roundrect' else ''
            L.append(f'    (pad "{p["num"]}" smd {shape} (at {f(x)} {f(y)}{A}) (size {f(sx)} {f(sy)}) (layers "{s}.Cu" "{s}.Paste" "{s}.Mask"){rr}{net}{u})')
        else:
            d = p['drill']
            drill = f'(drill oval {f(d[0])} {f(d[1])})' if isinstance(d, tuple) else f'(drill {f(d)})'
            shape = {'rect': 'rect', 'circle': 'circle', 'oval': 'oval'}[p['shape']]
            L.append(f'    (pad "{p["num"]}" thru_hole {shape} (at {f(x)} {f(y)}{A}) (size {f(sx)} {f(sy)}) {drill} (layers "*.Cu" "*.Mask") (remove_unused_layers no){net}{u})')
    L.append('  )')
    return '\n'.join(L)

def write_pcb(b, name, path):
    ox, oy = PCB_OFFSET
    netids = {n: i for i, n in enumerate(b.nets)}
    L = ['(kicad_pcb', '  (version 20240108)', '  (generator "pcbnew")', '  (generator_version "8.0")',
         '  (general (thickness 1.2) (legacy_teardrops no))', '  (paper "A3")', LAYERS4, STACKUP]
    for i, n in enumerate(b.nets):
        L.append(f'  (net {i} "{n}")')
    for ref, fp, (x, y, a), nets, val, lc in b.fps:
        L.append(fp_text(fp, ref, val, (x + ox, y + oy, a), nets, netids, name))
    ol = b.outline
    for i in range(len(ol)):
        p, q = ol[i], ol[(i + 1) % len(ol)]
        L.append(f'  (gr_line (start {f(p[0] + ox)} {f(p[1] + oy)}) (end {f(q[0] + ox)} {f(q[1] + oy)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(name, "edge", i)}"))')
    # labels on the back (where the electronics are)
    side = 'L' if b.main else 'R'
    lines = brand_lines(side, 1.0, 2.0)
    hw = max(l[2] for l in lines) + 0.4; hh = 0.5 * max(l[1] for l in lines) + 0.5
    try:
        tx, ty = label_spot(b, '', hw=hw, hh=hh); rot = 0
    except RuntimeError:            # no horizontal room: run the logo vertically (reads bottom to top)
        tx, ty = label_spot(b, '', hw=hh, hh=hw); rot = 90
    for k, (txt, sz, _, th, dy) in enumerate(lines):
        px, py = (tx, ty + dy) if rot == 0 else (tx + dy, ty)
        L.append(f'  (gr_text "{txt}" (at {f(px + ox)} {f(py + oy)} {rot}) (layer "B.SilkS") (uuid "{uid(name, "title", k)}") (effects (font (size {sz} {sz}) (thickness {th})) (justify mirror)))')
    if b.main:      # v6: mark the two first-flash pads (TP4 +3V3, TP5 BOOT0): a box around the pair and the word BOOT with a leader line
        tp = {r: at for r, fp_, at, *_ in b.fps if r in ('TP1', 'TP4', 'TP5')}
        x4, y4, _ = tp['TP4']; x5, y5, _ = tp['TP5']; x1_, y1_, _ = tp['TP1']
        bx0, bx1, by0, by1 = x4 - 1.05, x4 + 1.05, y4 - 1.0, y5 + 1.0
        marks = [(bx0, by0, bx1, by0), (bx1, by0, bx1, by1), (bx1, by1, bx0, by1), (bx0, by1, bx0, by0), (bx0, by0, bx0, y1_ - 2.0)]
        for k, (u1, v1, u2, v2) in enumerate(marks):
            L.append(f'  (gr_line (start {f(u1 + ox)} {f(v1 + oy)}) (end {f(u2 + ox)} {f(v2 + oy)}) (stroke (width 0.15) (type default)) (layer "B.SilkS") (uuid "{uid(name, "bootmark", k)}"))')
        L.append(f'  (gr_text "BOOT" (at {f(x1_ - 0.55 + ox)} {f(y1_ - 2.7 + oy)} 0) (layer "B.SilkS") (uuid "{uid(name, "boottxt", 0)}") (effects (font (size 0.8 0.8) (thickness 0.15)) (justify mirror)))')
    for i, (x1, y1, x2, y2, l, n) in enumerate(b.segs):
        L.append(f'  (segment (start {f(x1 + ox)} {f(y1 + oy)}) (end {f(x2 + ox)} {f(y2 + oy)}) (width {gen.TRACE_W}) (layer "{"F.Cu" if l == 0 else "B.Cu"}") (net {n}) (uuid "{uid(name, "seg", i)}"))')
    for i, (x, y, n) in enumerate(b.vias):
        L.append(f'  (via (at {f(x + ox)} {f(y + oy)}) (size {gen.VIA_D}) (drill {gen.VIA_DRILL}) (layers "F.Cu" "B.Cu") (net {n}) (uuid "{uid(name, "via", i)}"))')
    # inner planes: whole board
    pts = ' '.join(f'(xy {f(p[0] + ox)} {f(p[1] + oy)})' for p in ol)
    for k, (net, layer) in enumerate(he_board.PLANES.items()):
        L.append(f'  (zone (net {netids[net]}) (net_name "{net}") (layer "{layer}") (uuid "{uid(name, "zone", k)}") (hatch edge 0.5)'
                 f' (connect_pads (clearance 0.25)) (min_thickness 0.25) (filled_areas_thickness no)'
                 f' (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4)) (polygon (pts {pts})))')
    L.append(')')
    open(path, 'w').write('\n'.join(L) + '\n')

def write_jlc(b, d, name):
    ox, oy = PCB_OFFSET
    groups, rows = {}, []
    for ref, fp, (x, y, a), nets, val, lc in b.fps:
        if not lc: continue
        key = (val, fp['name'], lc)
        groups.setdefault(key, []).append(ref)
        # JLC bottom-side CPL: board coordinates seen from the top; check the rotations in JLC's preview
        rows.append([ref, f'{x + ox:.3f}mm', f'{-(y + oy):.3f}mm', 'Bottom' if fp['side'] == 'B' else 'Top', f'{a % 360:.0f}'])
    with open(os.path.join(d, f'{name}_bom.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for (val, fpn, lc), refs in sorted(groups.items(), key=lambda kv: kv[0][0]):
            w.writerow([val, ','.join(refs), fpn, lc])
    with open(os.path.join(d, f'{name}_cpl.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']); w.writerows(rows)

def write_footprint_lib(b):
    seen = set()
    for ref, fp, at, nets, val, lc in b.fps:
        if fp['name'] in seen: continue
        seen.add(fp['name'])
        s = fp_text(fp, 'REF**', fp['name'], (0, 0, 0), {}, {}, 'lib').replace('  (footprint "keeb:', '(footprint "', 1)
        s = '\n'.join(l[2:] if l.startswith('  ') else l for l in s.split('\n'))
        open(os.path.join(gen.ROOT, 'lib', 'keeb.pretty', fp['name'] + '.kicad_mod'), 'w').write(s + '\n')

# ---------------------------------------------------------------- switch plate (1.2 mm FR-4, ordered like a PCB)
def write_plate(b, name, path):
    """outline = the keyboard's outline; 14 x 14 mm cutouts; M2 holes match the PCB"""
    ox, oy = PCB_OFFSET
    L = ['(kicad_pcb', '  (version 20240108)', '  (generator "pcbnew")', '  (generator_version "8.0")',
         '  (general (thickness 1.2) (legacy_teardrops no))', '  (paper "A3")', LAYERS4.replace('(1 "In1.Cu" power)\n    (2 "In2.Cu" power)\n    ', ''),
         '  (setup (pad_to_mask_clearance 0))', '  (net 0 "")']
    import he_lip                                           # v9 had the plate reach 0.8 mm past the PCB for the back plate's hook; v10 has no hook
    ol = he_lip.plate_outline(b) if he_lip.HOOK else list(b.outline)
    for i in range(len(ol)):
        p, q = ol[i], ol[(i + 1) % len(ol)]
        L.append(f'  (gr_line (start {f(p[0] + ox)} {f(p[1] + oy)}) (end {f(q[0] + ox)} {f(q[1] + oy)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(name, "edge", i)}"))')
    k = 0
    for n, x, y, a in b.keys:
        poly = rrect_poly(x, y, 7.0, 7.0, a)
        for i in range(4):
            p, q = poly[i], poly[(i + 1) % 4]
            L.append(f'  (gr_line (start {f(p[0] + ox)} {f(p[1] + oy)}) (end {f(q[0] + ox)} {f(q[1] + oy)}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{uid(name, "cut", k)}"))'); k += 1
    for i, (x, y) in enumerate(b.holes):
        L.append(f'  (footprint "keeb:MountingHole_M2" (layer "F.Cu") (uuid "{uid(name, "h", i)}") (at {f(x + ox)} {f(y + oy)})'
                 f' (property "Reference" "H{i + 1}" (at 0 -2.6 0) (layer "F.Fab") (uuid "{uid(name, "hr", i)}") (effects (font (size 1 1) (thickness 0.15))))'
                 f' (attr board_only) (pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers "*.Cu" "*.Mask") (uuid "{uid(name, "hp", i)}")))')
    for i, (x, y) in enumerate(getattr(b, 'ties', [])):       # v10: plated 1.0 mm holes for the pins that tie the plate to the PCB
        L.append(f'  (footprint "keeb:TiePin_D1.0mm" (layer "F.Cu") (uuid "{uid(name, "tie", i)}") (at {f(x + ox)} {f(y + oy)})'
                 f' (property "Reference" "HT{i + 1}" (at 0 -2.0 0) (layer "F.Fab") (uuid "{uid(name, "tier", i)}") (effects (font (size 1 1) (thickness 0.15))))'
                 f' (attr board_only) (pad "1" thru_hole circle (at 0 0) (size 1.8 1.8) (drill 1.0) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{uid(name, "tiep", i)}")))')
    plines = brand_lines('L' if b.main else 'R', 1.0, 2.0)
    hw_, hh_ = max(l[2] for l in plines) + 0.4, 0.5 * max(l[1] for l in plines) + 0.5
    try:
        if not b.main: raise RuntimeError('v16: the model name runs the same way as the company name on the left plate')
        tx, ty = label_spot(b, '', plate=True, hw=hw_, hh=hh_); rot = 0
    except RuntimeError:            # v2: the narrower block takes the name running up its length
        tx, ty = label_spot(b, '', plate=True, hw=hh_, hh=hw_); rot = 90
    for k, (txt, sz, _, th, dy) in enumerate(plines):
        L.append(f'  (gr_text "{txt}" (at {f(tx + ox)} {f(ty + dy * 0.85 + oy)} {rot}) (layer "F.SilkS") (uuid "{uid(name, "t", k)}") (effects (font (size {sz} {sz}) (thickness {th}))))')
    L.append(')')
    open(path, 'w').write('\n'.join(L) + '\n')

def main(names=('he_main', 'he_remote')):
    he_route.set_rules()
    for name in names:
        b = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['board']
        d = os.path.join(gen.ROOT, name); os.makedirs(d, exist_ok=True)
        write_pcb(b, name, os.path.join(d, f'{name}.kicad_pcb'))
        gen.write_pro(name, os.path.join(d, f'{name}.kicad_pro'))
        gen.write_tables(d)
        write_jlc(b, d, name)
        write_footprint_lib(b)
        pn = name + '_plate'
        pd = os.path.join(gen.ROOT, pn); os.makedirs(pd, exist_ok=True)
        write_plate(b, pn, os.path.join(pd, f'{pn}.kicad_pcb'))
        gen.write_pro(pn, os.path.join(pd, f'{pn}.kicad_pro'))
        gen.write_tables(pd)
        print(name, 'written:', len(b.fps), 'footprints', len(b.segs), 'segments', len(b.vias), 'vias')

if __name__ == '__main__':
    main(tuple(sys.argv[1:]) or ('he_main', 'he_remote'))
