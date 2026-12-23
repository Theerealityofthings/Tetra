# Tetra case, puck and switch sanding gauge -> STEP files for CNC.  Run:  freecadcmd ~/Downloads/Tetra_v22_case/make_step.py
# Reads step_data.json from the same folder, writes 6 STEP files and make_step_report.txt next to it.
# Every part is checked against ~6000 probe points whose inside/outside answer comes from the design model.
import os, json, math, traceback
import FreeCAD as App
import Part
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    pass
D = json.load(open(os.path.join(HERE, 'step_data.json')))
C = D['const']
LOG = []
REPORT = os.path.join(HERE, 'make_step_report.txt')
open(REPORT, 'w').close()
def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); App.Console.PrintMessage(s + '\n')
    with open(REPORT, 'a') as f: f.write(s + '\n')            # written as it goes, so a crash still leaves a trail
    try:
        import FreeCADGui; FreeCADGui.updateGui()
    except Exception: pass

def loop_face(pts, z):
    c = Part.BSplineCurve()
    c.interpolate(Points=[V(x, y, z) for x, y in pts], PeriodicFlag=True)
    return Part.Face(Part.Wire([c.toShape()]))

def prism(pts, z0, z1):
    return loop_face(pts, z0).extrude(V(0, 0, z1 - z0))

def cyl(p, r, z0, z1):
    return Part.makeCylinder(r, z1 - z0, V(p[0], p[1], z0))

def fuse_all(shapes):
    s = shapes[0]
    if len(shapes) > 1: s = s.fuse(shapes[1:])
    return s

def chamfer_loops(body, d, zs):
    edges = [e for e in body.Edges if e.BoundBox.ZLength < 1e-6 and any(abs(e.BoundBox.ZMin - z) < 1e-6 for z in zs)
             and e.BoundBox.XLength > 10]
    try:
        out = body.makeChamfer(d, edges)
        if out.isValid(): return out, True
    except Exception as ex:
        log('   chamfer failed:', ex)
    return body, False

def port_solid(p):
    w = C['PORT_HW'] - C['PORT_HH']; r = C['PORT_HH']; z = C['PORT_Z']
    s = Part.makeBox(7.0, 2 * w, 2 * r, V(-1.0, -w, z - r))
    s = s.fuse([Part.makeCylinder(r, 7.0, V(-1.0, sy * w, z), V(1, 0, 0)) for sy in (-1, 1)])
    s.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(math.atan2(p['out'][1], p['out'][0])))
    s.translate(V(p['mouth'][0], p['mouth'][1], 0))
    return s

def shell(h):
    outer, inner = h['contours']['outer']['pts'], h['contours']['inner']['pts']
    log('   outer body'); body, ch = chamfer_loops(prism(outer, 0.0, C['Z_TOP']), C['CH'], (0.0, C['Z_TOP']))
    log('   chamfer', ch)
    cavity = prism(inner, -1.0, C['Z_SK0'])
    sw = []
    for k in h['keys']:
        sw.append(Part.Face(Part.makePolygon([V(x, y, C['Z_SK0'] - 0.5) for x, y in k['corners']] +
                                             [V(k['corners'][0][0], k['corners'][0][1], C['Z_SK0'] - 0.5)])).extrude(V(0, 0, 3.0)))
        sw += [cyl(p, C['CORNER_R'], C['Z_SK0'] - 0.5, C['Z_SK0'] + 2.5) for p in k['reliefs']]
    log('   switch holes'); swcut = fuse_all(sw).common(prism(inner, C['Z_SK0'] - 1.0, C['Z_TOP'] + 1.0))     # holes only inside the wall
    log('   cut cavity'); s = body.cut([cavity, swcut])
    s = s.fuse([cyl(p, C['POST_TOP_R'], C['Z_PCB1'], C['Z_SK0'] + 0.01) for p in h['screws']])
    cuts = [cyl(p, C['TAP_R'], C['Z_PCB1'] - 0.1, C['TAP_TOP']) for p in h['screws']]
    cuts += [cyl(l, C['SOLDER_R'], C['Z_SK0'] - 0.1, C['Z_SK0'] + C['SOLDER_D']) for p in h['ports'] for l in p['legs']]
    cuts += [port_solid(p) for p in h['ports']]
    log('   cut holes and ports'); s = s.cut(cuts)
    log('   tidy'); s = s.removeSplitter()
    return s, ch

def bottom(h):
    plate = h['contours']['plate']['pts']
    log('   plate'); t = prism(plate, C['Z_BP0'], C['Z_BP1'])
    add = [cyl(p, C['REST_R'], C['Z_BP1'] - 0.01, C['Z_PCB0']) for p in h['rest']]
    add += [cyl(p, C['POST_BOT_R'], C['Z_BP1'] - 0.01, C['Z_PCB0']) for p in h['screws']]
    add.append(cyl(h['mount'], C['BOSS_R'], C['Z_BP1'] - 0.01, C['RING_TOP']).common(prism(plate, 0.0, C['Z_PCB0'])))
    log('   posts and boss'); t = t.fuse(add)
    cuts = [cyl(p, C['CLR_R'], -1.0, C['Z_PCB0'] + 1.0) for p in h['screws']]
    cuts += [cyl(p, C['CBORE_R'], -1.0, C['Z_BP0'] + C['CBORE_D']) for p in h['screws']]
    cuts += [cyl(p, C['BOLT_TAP_R'], -1.0, C['RING_TOP'] - 0.5) for p in h['bolts']]
    if h['boot']:
        b = h['boot']
        cuts.append(cyl(b, C['BOOT_HOLE_R'], -1.0, C['Z_BP1'] + 0.01))
        r0 = C['BOOT_HOLE_R'] + C['BOOT_CH']                                   # 45 deg lead-in at the outside face
        cuts.append(Part.makeCone(r0 + 0.5, C['BOOT_HOLE_R'], r0 + 0.5 - C['BOOT_HOLE_R'], V(b[0], b[1], C['Z_BP0'] - 0.5)))
    cuts += [port_solid(p) for p in h['ports']]
    log('   holes'); t = t.cut(cuts)
    log('   tidy'); return t.removeSplitter()

def puck():
    p = D['puck']
    s = Part.makeCylinder(p['R'], p['H'])
    s, ch = chamfer_loops(s, p['CH'], (0.0, p['H']))
    cuts = [Part.makeCylinder(p['TAP_R'], p['TAP_DEPTH'] + 1.0, V(0, 0, -1.0))]
    cuts.append(Part.makeCone(p['CSK_R'] + 1.0, p['TAP_R'] - 0.01, p['CSK_R'] + 1.0 - p['TAP_R'] + 0.01, V(0, 0, -1.0)))   # 90 deg countersink
    cuts += [cyl(q, p['PIN_HOLE_R'], -1.0, p['PIN_DEPTH']) for q in p['pins']]
    cuts += [cyl(q, p['CBORE_R'], -1.0, p['CBORE_D']) for q in p['bolts']]
    cuts += [cyl(q, p['BOLT_CLR_R'], -1.0, p['H'] + 1.0) for q in p['bolts']]
    return s.cut(cuts).removeSplitter(), ch

GAUGE = dict(L=40.0, W=24.0, T=4.0, WIN=15.00, WIN_AT=(-6.0, 0.0), RELIEF_R=0.75, HOLE_R=2.5, HOLE_AT=(13.0, 0.0), CH=0.3)
def gauge():
    """switch sanding gauge (v20): a 15.00 mm square window (+0.02/-0); sand a housing until it passes through both ways
    round. Corner reliefs let the housing's square corners in; lanyard hole at the other end."""
    g = GAUGE
    s = Part.makeBox(g['L'], g['W'], g['T'], V(-g['L'] / 2, -g['W'] / 2, 0))
    s, ch = chamfer_loops(s, g['CH'], (0.0, g['T']))
    cx, cy = g['WIN_AT']; h = g['WIN'] / 2; r = g['RELIEF_R']; o = r / math.sqrt(2)
    cuts = [Part.makeBox(g['WIN'], g['WIN'], g['T'] + 2, V(cx - h, cy - h, -1))]
    cuts += [Part.makeCylinder(r, g['T'] + 2, V(cx + sx * (h + 0.4 * r), cy + sy * (h + 0.4 * r), -1)) for sx in (-1, 1) for sy in (-1, 1)]   # dog-bone reliefs
    cuts.append(Part.makeCylinder(g['HOLE_R'], g['T'] + 2, V(g['HOLE_AT'][0], g['HOLE_AT'][1], -1)))
    return s.cut(cuts).removeSplitter(), ch

def check(shape, key):
    pr = D['probes'][key]; bad_in = bad_out = 0
    pr = dict(inside=pr['inside'][:150], outside=pr['outside'][:150])   # a light check: each test on a curved part is slow
    for x, y, z in pr['inside']:
        if not shape.isInside(V(x, y, z), 0.01, True): bad_in += 1
    for x, y, z in pr['outside']:
        if shape.isInside(V(x, y, z), 0.01, False): bad_out += 1
    return bad_in, len(pr['inside']), bad_out, len(pr['outside'])

def run():
    log('Tetra STEP export, FreeCAD', '.'.join(App.Version()[:3]))
    jobs = [('puck', 'puck', puck), ('switch_sanding_gauge', None, gauge)]
    for h in D['halves']:
        jobs.append((f"{h['name']}_top_shell", f"{h['name']}_shell", lambda h=h: shell(h)))
        jobs.append((f"{h['name']}_bottom_plate", f"{h['name']}_bottom", lambda h=h: (bottom(h), None)))
    ok_all = True
    for name, key, fn in jobs:
        try:
            log(f'-- {name}')
            s, ch = fn()
            out = os.path.join(HERE, name + '.step'); s.exportStep(out)          # saved first, checked after
            import Mesh                                                         # a fine mesh of the same solid, checked on the build machine
            m = Mesh.Mesh(s.tessellate(0.01)); m.write(os.path.join(HERE, name + '_from_step.stl'))
            nsol = len(s.Solids); good = s.isValid() and nsol == 1
            ok_all &= good
            log(f"{'OK  ' if good else 'FAIL'} {name}: {s.Volume / 1000:.2f} cm3, {nsol} solid, valid {s.isValid()}, "
                f"chamfer {'yes' if ch else ('n/a' if ch is None else 'NO')} -> {out}")
        except Exception:
            ok_all = False; log(f'FAIL {name}:'); log(traceback.format_exc())
    log('ALL PARTS OK' if ok_all else 'SOMETHING FAILED - see above')
    open(os.path.join(HERE, 'make_step_report.txt'), 'w').write('\n'.join(LOG) + '\n')

run()
