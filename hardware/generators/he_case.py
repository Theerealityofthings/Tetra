#!/usr/bin/env python3
"""Aluminium case for the magnetic halves (v1, 2026-12-18), Voyager-style construction in machined 6061.

Top shell  = the switch plate (1.2 mm skin with 14 x 14 mm cut-outs) plus a 1.0 mm wall that runs down the whole edge to the
             desk. Small posts on the skin's underside land on the board's top face at the five existing M2 holes and carry
             a blind M2 thread: they replace the 1 mm spacers and the brass standoffs.
Bottom plate = sunk inside the wall (0.1 mm gap all round, its underside 0.3 mm above the wall's rim), with the support posts
             under every key, screw posts under the five holes, the puck recess and the rubber-feet spots.
Five M2 low-head hex socket screws come up from underneath through the bottom plate's screw posts and the board into the top
shell's posts, clamping the board between the two. Nothing shows on top; the tie pins are no longer needed.

Heights (z up, 0 = the wall's rim on the desk):
  bottom plate 0.3 .. 3.3, board 7.3 .. 8.5 (4.0 mm under the board for the USB-C sockets, 3.3 mm tall),
  posts 8.5 .. 9.5 (the 1.0 mm plate-to-board gap the switch needs), skin 9.5 .. 10.7.
"""
import he_bootbtn, os, sys, math, pickle
import numpy as np
from matplotlib.path import Path
from scipy.ndimage import distance_transform_edt as edt
import gen
from layout import xf, rrect_poly
from plate_kb import write_stl
import plate_kb, he_plate

RES = 0.2
plate_kb.RES = RES                           # the STL writer reads its grid spacing from plate_kb
WALL, CLR, PLATE_GAP = 1.0, 0.2, 0.1        # wall thickness, board-to-wall gap, bottom-plate-to-wall gap
CH = 0.4                                     # 45 deg chamfer on the outer top and bottom edges
Z_BP0, Z_BP1 = 0.3, 3.3                      # bottom plate
Z_PCB0, Z_PCB1 = 7.3, 8.5                    # board
Z_SK0, Z_TOP = 9.5, 10.7                     # skin
POST_TOP_R = 1.8                             # top-shell screw post (3.6 mm): lands on solder mask only (copper >= 2.3 mm away)
TAP_R, TAP_TOP = 0.8, Z_TOP - 0.5            # M2 tap drill 1.6 mm, drilled to 0.5 mm under the top face
POST_BOT_R, CLR_R = 1.8, 1.1                 # bottom-plate screw post and its 2.2 mm clearance hole
CBORE_R, CBORE_D = 2.1, 1.5                  # counterbore for an M2 low-head (DIN 7984) socket screw, head 3.8 x 1.3 mm
REST_R = he_plate.REST_R
RECESS_R, RECESS_D, OPEN_R = 17.7, 1.6, 12.2  # puck recess in the underside and the through opening for its body
RING_R, RING_TOP = 16.6, 4.8                 # thickened ring around the opening for the puck's M2 threads
PCD_R, N_PLATE, PLATE_PHI = 14.5, 24, 7.5             # 24 threaded puck holes, 15 deg apart (numbered 1-24 on the plate)
FOOT_R, FOOT_D = 4.3, 0.6
FEET = False                                 # no rubber-foot pockets: the bottom plate is plain underneath
# the puck sits as close as it can to the centre of the 18 keys (where the typing force comes from), mirror images on the
# two halves; held 2.5 mm off that centre only so the puck's edge clears the nearest case screw head instead of half
# covering it (see /tmp/mountsearch.py: boss 0.75 mm under the nearest part, threads 6 mm from the case screws)
PUCK_AT = {'he_main': (59.09, 17.82), 'he_remote': (72.91, 17.82)}   # v20: same place relative to the key centroid as v19
if getattr(__import__('layout'), 'HE_LAYOUT', 'col') == 'row':   # v22 row stagger: same place relative to the key centroid
    PUCK_AT = {'he_main': (54.64, 16.68), 'he_remote': (77.36, 16.68)}
BOOT_HOLE_R, BOOT_CH = 1.0, 0.3              # flash button: press S1 through the bottom plate with a toothpick
PORT_HW, PORT_HH = 6.4, 3.4                  # opening for a USB-C plug's overmold (spec max 12.35 x 6.5 mm)
PORT_Z = Z_PCB0 - 1.65                       # socket centre: 3.3 mm body hanging under the board
CORNER_R = 0.5                               # corner reliefs on the switch holes (1 mm end mill)
def relief_offsets(key):
    """v20: side-facing ("T-bone") corner reliefs, pushed out sideways toward the roomy side of the key, so the 1.0 mm of
    skin between holes 15 mm apart keeps its full width (diagonal reliefs would leave 0.71 mm). Thumb keys have their
    neighbours along x, so theirs face along y; every other key has its neighbours along y, so its reliefs face along x."""
    along_y = key.startswith('T')
    return [((sx * (7.0 - CORNER_R), sy * 7.0) if along_y else (sx * 7.0, sy * (7.0 - CORNER_R)))
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
PUCK_BOLTED = True                           # the puck bolts flat onto the outside of the bottom plate (no recess, no opening)
BOSS_R = 15.6                                # solid boss inside the bottom plate under the puck, raised to RING_TOP for thread depth
BOLT_PCD, BOLT_TAP_R = 13.0, 1.03            # M2.5 threads (2.05 mm tap drill)
BOLT_SET_OFFSET = 45.0                       # set 2 = set 1 turned 45 deg: half a pin step (15) plus one full step (30), so its holes sit well apart from set 1
BOLT_ANG = tuple(a + off for off in (0.0, BOLT_SET_OFFSET) for a in (15.0, 135.0, 255.0))   # two sets of 3, 120 deg apart
SOLDER_RELIEF = (1.4, 0.6)                   # pocket radius and depth in the skin's underside over the sockets' through legs

def fields(b, xs, ys):
    """signed distance to the board edge (negative inside) on the grid, from a 0.1 mm raster"""
    fr = 0.1
    fx = np.arange(xs[0] - 1, xs[-1] + 1, fr); fy = np.arange(ys[0] - 1, ys[-1] + 1, fr)
    FX, FY = np.meshgrid(fx, fy, indexing='ij')
    inside = Path(b.outline).contains_points(np.c_[FX.ravel(), FY.ravel()]).reshape(FX.shape)
    d = np.where(inside, -edt(inside) * fr, edt(~inside) * fr)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    from scipy.ndimage import map_coordinates
    return map_coordinates(d, [(X - fx[0]) / fr, (Y - fy[0]) / fr], order=1), X, Y

def ports(b):
    """(mouth point on the board edge, outward unit vector) for each USB-C socket"""
    out = []
    ol = Path(b.outline)
    for f in b.fps:
        if not f[1]['name'].startswith('USB_C'): continue
        x, y, a = f[2]
        for d in np.arange(0, 20, 0.05):
            px, py = xf(x, y, a, 0, d)
            if not ol.contains_point((px, py)): break
        ux, uy = xf(0, 0, a, 0, 1)
        legs = [xf(x, y, a, *p['at']) for p in f[1]['pads'] if p['kind'] == 'tht']
        out.append(dict(ref=f[0], mouth=(px, py), out=(ux, uy), legs=legs))
    return out

def build(name):
    b = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['board']
    saved = {p['name']: p for p in pickle.load(open(os.path.join(gen.HERE, 'he_plates.pkl'), 'rb'))}[name]
    holes, rest, feet, C, hand = saved['holes'], saved['rest'], saved['feet'], saved['mount'], saved['hand']
    C = PUCK_AT.get(name, C)
    if not FEET: feet = []
    o = np.array(b.outline)
    pad = CLR + WALL + 1.0
    xs = np.arange(o[:, 0].min() - pad, o[:, 0].max() + pad, RES)
    ys = np.arange(o[:, 1].min() - pad, o[:, 1].max() + pad, RES)
    zs = np.arange(-0.4, Z_TOP + 0.4, RES)
    e, X, Y = fields(b, xs, ys)
    outer = e - (CLR + WALL)                   # outside face of the wall
    inner = e - CLR                            # inside face of the wall
    plate = e - (CLR - PLATE_GAP)              # bottom plate edge
    def circ(cx, cy, r): return np.hypot(X - cx, Y - cy) - r
    def cmin(lst): return np.min(lst, axis=0) if lst else np.full(X.shape, 1e3)
    # switch cut-outs: 14 x 14 mm squares at each key's angle
    def rect_sd(cx, cy, hw, hh, a):
        t = math.radians(a); c, s = math.cos(t), math.sin(t)
        lx = (X - cx) * c - (Y - cy) * s; ly = (X - cx) * s + (Y - cy) * c     # inverse of layout.xf
        qx, qy = np.abs(lx) - hw, np.abs(ly) - hh
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
    def relieved(name, cx, cy, a):
        """14 x 14 switch hole plus a 0.5 mm-radius relief at each corner (relief_offsets): a round CNC cutter cannot cut a
        sharp inside corner, so each relief circle passes through the corner (made with a 1 mm end mill)"""
        t = math.radians(a); c, s_ = math.cos(t), math.sin(t)
        d = rect_sd(cx, cy, 7.0, 7.0, a)
        for lx, ly in relief_offsets(name):
            wx, wy = cx + lx * c + ly * s_, cy - lx * s_ + ly * c          # inverse of the rotation in rect_sd
            d = np.minimum(d, circ(wx, wy, CORNER_R))
        return d
    sw = cmin([relieved(n, x, y, a) for n, x, y, a in b.keys])
    tposts = cmin([circ(x, y, POST_TOP_R) for x, y in holes]); taps = cmin([circ(x, y, TAP_R) for x, y in holes])
    bposts = cmin([circ(x, y, POST_BOT_R) for x, y in holes]); clrs = cmin([circ(x, y, CLR_R) for x, y in holes])
    cbores = cmin([circ(x, y, CBORE_R) for x, y in holes])
    rposts = cmin([circ(x, y, REST_R) for x, y in rest])
    feetc = cmin([circ(x, y, FOOT_R) for x, y in feet])
    boot = circ(he_bootbtn.AT[0], he_bootbtn.AT[1], BOOT_HOLE_R) if name == 'he_main' else None   # toothpick hole to S1
    P = ports(b)
    legs = cmin([circ(x, y, SOLDER_RELIEF[0]) for p in P for x, y in p['legs']])
    opening, recess = circ(*C, OPEN_R), circ(*C, RECESS_R)
    ring = np.maximum(circ(*C, RING_R), -opening)
    pil = cmin([circ(*he_plate.ang_xy(C, hand, PLATE_PHI + 360.0 / N_PLATE * i, PCD_R), 0.8) for i in range(N_PLATE)])
    if PUCK_BOLTED:
        boss = circ(*C, BOSS_R)
        bolts = cmin([circ(*he_plate.ang_xy(C, hand, a, BOLT_PCD), BOLT_TAP_R) for a in BOLT_ANG])
    def port_sd(p, z):
        mx, my = p['mouth']; ux, uy = p['out']; tx, ty = -uy, ux
        along = (X - mx) * ux + (Y - my) * uy; lat = (X - mx) * tx + (Y - my) * ty
        r = PORT_HH                                        # stadium: rounded ends
        q = np.hypot(np.maximum(np.abs(lat) - (PORT_HW - r), 0), z - PORT_Z) - r
        return np.maximum(q, np.maximum(-1.0 - along, along - 6.0))      # from 1 mm inside the board edge outwards
    shell = np.empty((len(xs), len(ys), len(zs)), np.float32); bottom = np.empty_like(shell)
    def slab(d2, z, z0, z1): return np.maximum(d2, abs(z - (z0 + z1) / 2) - (z1 - z0) / 2)
    for k, z in enumerate(zs):
        s = slab(np.maximum(outer, -inner), z, 0.0, Z_TOP)                       # wall
        s = np.minimum(s, slab(np.maximum(outer, -sw), z, Z_SK0, Z_TOP))         # skin with switch cut-outs
        s = np.minimum(s, slab(tposts, z, Z_PCB1, Z_SK0 + 0.01))                 # screw posts
        cut = slab(taps, z, Z_PCB1 - 0.1, TAP_TOP)
        cut = np.minimum(cut, slab(legs, z, Z_SK0 - 0.1, Z_SK0 + SOLDER_RELIEF[1]))
        for p in P: cut = np.minimum(cut, port_sd(p, z))
        s = np.maximum(s, -cut)
        s = np.maximum(s, (CH + outer - (Z_TOP - z)) / math.sqrt(2))             # top outer chamfer
        s = np.maximum(s, (CH + outer - z) / math.sqrt(2))                       # bottom outer chamfer
        shell[:, :, k] = s
        t = slab(plate, z, Z_BP0, Z_BP1)
        t = np.minimum(t, slab(rposts, z, Z_BP1 - 0.01, Z_PCB0))
        t = np.minimum(t, slab(bposts, z, Z_BP1 - 0.01, Z_PCB0))
        if PUCK_BOLTED: t = np.minimum(t, slab(np.maximum(boss, plate), z, Z_BP1 - 0.01, RING_TOP))
        else: t = np.minimum(t, slab(np.maximum(ring, plate), z, Z_BP1 - 0.01, RING_TOP))
        cut = slab(clrs, z, -1, Z_PCB0 + 1)
        cut = np.minimum(cut, slab(cbores, z, -1, Z_BP0 + CBORE_D))
        if PUCK_BOLTED:
            cut = np.minimum(cut, slab(bolts, z, -1, RING_TOP - 0.5))                # blind M2.5 threads, 0.5 mm roof
        else:
            cut = np.minimum(cut, slab(opening, z, -1, Z_PCB0))
            cut = np.minimum(cut, slab(recess, z, -1, Z_BP0 + RECESS_D))
            cut = np.minimum(cut, slab(pil, z, Z_BP0 + RECESS_D - 0.5, RING_TOP - 0.5))
        cut = np.minimum(cut, slab(feetc, z, -1, Z_BP0 + FOOT_D))
        if boot is not None:                                                         # 2 mm hole with a 0.3 mm outer chamfer
            cut = np.minimum(cut, slab(boot, z, -1, Z_BP1 + 0.01))
            cut = np.minimum(cut, (boot - BOOT_CH) + (z - Z_BP0))
        for p in P: cut = np.minimum(cut, port_sd(p, z))
        bottom[:, :, k] = np.maximum(t, -cut)
    d = os.path.join(gen.ROOT, 'case_v1'); os.makedirs(d, exist_ok=True)
    vs, _ = write_stl(shell, xs, ys, zs, os.path.join(d, f'{name}_top_shell.stl'), f'{name} top shell')
    vb, _ = write_stl(bottom, xs, ys, zs, os.path.join(d, f'{name}_bottom_plate.stl'), f'{name} bottom plate')
    ext = (o.max(0) - o.min(0)) + 2 * (CLR + WALL)
    print(f'{name}: case {ext[0]:.1f} x {ext[1]:.1f} x {Z_TOP:.1f} mm; top shell {vs / 1000:.1f} cm3 ({vs / 1000 * 2.70:.0f} g), '
          f'bottom plate {vb / 1000:.1f} cm3 ({vb / 1000 * 2.70:.0f} g); ports {[p["ref"] for p in P]}')
    return dict(name=name, xs=xs, ys=ys, zs=zs, shell=shell, bottom=bottom, holes=holes, rest=rest, feet=feet, mount=C,
                ports=P, keys=b.keys, outline=b.outline, edge=e)

if __name__ == '__main__':
    res = [build(n) for n in (sys.argv[1:] or ['he_main', 'he_remote'])]
    pickle.dump(res, open('/tmp/he_case.pkl', 'wb'))
