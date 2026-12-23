# Tetra aluminium keycaps -> STEP files.  Run:  freecadcmd ~/Downloads/Tetra_v20_keycaps/make_keycaps.py
# Reads keycap_data.json next to it; writes one STEP per shape, the 4 socket fit-test caps, the 3 gap-test caps,
# a mesh copy of each, and a report.
import os, json, math, traceback
import FreeCAD as App, Part, Mesh
from FreeCAD import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__))
try: HERE = os.path.dirname(os.path.abspath(__file__))
except NameError: pass
D = json.load(open(os.path.join(HERE, 'keycap_data.json'))); P = D['params']
REPORT = os.path.join(HERE, 'make_keycaps_report.txt'); open(REPORT, 'w').close()
def log(*a):
    s = ' '.join(str(x) for x in a); print(s)
    with open(REPORT, 'a') as f: f.write(s + '\n')

H = P['H_LEN']; T = P['T']
def top_z(v):
    a = math.tan(P['A0']); b = (math.tan(P['A1']) - math.tan(P['A0'])) / (2 * H)
    return T + a * v + b * v * v

def rrect(w, h, r, z):
    w2, h2 = w / 2, h / 2
    E = []
    seq = [((-w2 + r, -h2), (w2 - r, -h2)), ((w2, -h2 + r), (w2, h2 - r)), ((w2 - r, h2), (-w2 + r, h2)), ((-w2, h2 - r), (-w2, -h2 + r))]
    arcs = [((w2 - r, -h2 + r), -90, 0), ((w2 - r, h2 - r), 0, 90), ((-w2 + r, h2 - r), 90, 180), ((-w2 + r, -h2 + r), 180, 270)]
    for (p0, p1), (c, a0, a1) in zip(seq, arcs):
        E.append(Part.LineSegment(V(p0[0], p0[1], z), V(p1[0], p1[1], z)).toShape())
        circ = Part.Circle(V(c[0], c[1], z), V(0, 0, 1), r)
        E.append(Part.ArcOfCircle(circ, math.radians(a0), math.radians(a1)).toShape())
    return Part.Wire(Part.__sortEdges__(E))

def envelope(w, h=None):
    """the cap's outline at the base, every wall leaning in by the draft angle, 9 mm tall"""
    h = h or H
    top = 9.0; inset = top * math.tan(P['DRAFT'])
    r0 = P['CORNER_R']
    return Part.makeLoft([rrect(w, h, r0, 0.0), rrect(w - 2 * inset, h - 2 * inset, max(0.2, r0 - inset), top)], True, True)

def above(dz, w):
    """solid above the outer cap's top surface (lowered by dz), across the whole cap width"""
    pts = [V(0, y, top_z(y + H / 2) - dz) for y in [-H / 2 - 1 + k * (H + 2) / 120 for k in range(121)]]
    pts = pts + [V(0, H / 2 + 1, 30), V(0, -H / 2 - 1, 30), pts[0]]
    f = Part.Face(Part.makePolygon(pts)); s = f.extrude(V(w + 4, 0, 0)); s.translate(V(-w / 2 - 2, 0, 0)); return s

def sphere_cut(dz):
    R = (P['DISH_RC'] ** 2 + P['DISH_D'] ** 2) / (2 * P['DISH_D'])
    return Part.makeSphere(R, V(0, 0, T - P['DISH_D'] + R + dz))

def socket(width):
    L, r = P['SOCK_L'], P['SOCK_R']
    a = Part.Face(rrect(L, width, r, -3.0)).extrude(V(0, 0, 3.0))
    b = Part.Face(rrect(width, L, r, -3.0)).extrude(V(0, 0, 3.0))
    return a.fuse(b)

def cap(d, sock_w, marks=0):
    w = d['w']; env = envelope(w, d.get('h'))
    if d['kind'] == 'outer':
        solid = env.cut(above(0.0, w))
        inner = Part.makeBox(w - 2 * P['SKIRT'], H - 2 * P['SKIRT'], 40, V(-w / 2 + P['SKIRT'], -H / 2 + P['SKIRT'], -1.0))
        pocket = inner.cut(above(P['WALL'], w))           # hollow under the curve, 1.2 mm wall, 1.0 mm skirt
        body = solid.cut(pocket)
    else:
        solid = env.common(Part.makeBox(40, 40, T, V(-20, -20, 0))).cut(sphere_cut(0.0))
        body = solid
        if d.get('bump'):
            B = P['BUMP']
            bar = Part.makeBox(B['w'], B['d'], T + B['h'], V(-B['w'] / 2, B['y'] - B['d'] / 2, 0))
            bar = bar.common(Part.makeBox(40, 40, T + B['h'], V(-20, -20, 0)).cut(sphere_cut(B['h'])))
            body = body.fuse(bar)
    boss = Part.makeCylinder(P['R_BOSS'], P['BOSS_H'], V(0, 0, -P['BOSS_H']))
    boss = boss.fuse(Part.makeCylinder(P['R_BOSS'], 9.0, V(0, 0, 0)).common(solid))
    body = body.fuse(boss).cut(socket(sock_w))
    for k in range(marks):                                 # fit-test caps: 1-4 small dimples under the cap
        body = body.cut(Part.makeCylinder(0.3, 0.4, V(-1.5 + k * 1.0, -H / 2 + 1.2, -0.2)))
    body = body.removeSplitter()
    try:                                                   # round the top edges
        tops = [f for f in body.Faces if f.normalAt(0.5, 0.5).z > 0.3 and f.CenterOfMass.z > 0.5]
        edges = [e for f in tops for e in f.Edges if e.BoundBox.ZMin > 0.4]
        if edges:
            r = body.makeFillet(P['EDGE_R'], edges)
            if r.isValid(): body = r; log('   edges rounded')
    except Exception as ex:
        log('   edge rounding skipped:', str(ex)[:80])
    return body

def save(name, s):
    out = os.path.join(HERE, name + '.step'); s.exportStep(out)
    Mesh.Mesh(s.tessellate(0.005)).write(os.path.join(HERE, name + '_from_step.stl'))
    log(f"{'OK  ' if s.isValid() and len(s.Solids) == 1 else 'FAIL'} {name}: {s.Volume:.0f} mm3 = {s.Volume * 2.7e-3:.2f} g, {len(s.Solids)} solid")

ok = True
for name, d in D['designs'].items():
    try:
        log('--', name); save(f'keycap_{name}', cap(d, P['SOCK_W']))
    except Exception:
        ok = False; log(traceback.format_exc())
for k, wv in enumerate(P['FIT_W']):
    try:
        log('-- fit test', wv); save(f'fit_test_{k + 1}_socket_{wv:.2f}mm', cap(D['designs']['HOME15'], wv, k + 1))
    except Exception:
        ok = False; log(traceback.format_exc())
for k, (name, d) in enumerate(D.get('gap_tests', {}).items()):     # gap test caps: 5-7 dimples under the cap
    try:
        log('-- gap test', d['gap']); save(f"gap_test_{d['gap']:.2f}mm_cap_{d['w']:.2f}mm", cap(d, P['SOCK_W'], 5 + k))
    except Exception:
        ok = False; log(traceback.format_exc())
log('ALL KEYCAPS OK' if ok else 'SOMETHING FAILED')
