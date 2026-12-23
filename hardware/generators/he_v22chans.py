"""v22: best key -> mux channel assignment for the row-stagger layout (each key's filtered output K_x goes to one mux input).
Cost = straight distance from the key's nearest K_x pad (its 220R or 4.7 nF) to the mux input pin. Solved exactly
(Hungarian method) over all 3 muxes x 8 inputs. Saved into he_v22_place.json as MAIN_CHANS / REM_CHANS."""
import json, os, math
import numpy as np
from scipy.optimize import linear_sum_assignment
import he_board as H
from layout import xf
def solve(name):
    b = H.HEBoard(name)
    keys = [k[0] for k in b.keys]
    kp = {}
    for f in b.fps:
        for p in f[1]['pads']:
            n = f[3].get(p['num'], '')
            if n.startswith('K_') and f[0][:2] in ('RK', 'CF'):
                kp.setdefault(n[2:], []).append(xf(f[2][0], f[2][1], f[2][2], *p['at']))
    slots = []
    for k in range(3):
        f = next(q for q in b.fps if q[0] == f'U{10 + k}')
        for ch, pin in H.MUX_Y.items():
            p = next(q for q in f[1]['pads'] if q['num'] == pin)
            slots.append((k, ch, xf(f[2][0], f[2][1], f[2][2], *p['at'])))
    C = np.array([[min(math.hypot(x - sx, y - sy) for x, y in kp[n]) for (_, _, (sx, sy)) in slots] for n in keys])
    r, c = linear_sum_assignment(C)
    chans = {0: {}, 1: {}, 2: {}}
    for i, j in zip(r, c):
        k, ch, _ = slots[j]; chans[k][ch] = keys[i]
    print(name, 'total straight distance %.1f mm' % C[r, c].sum(), {k: len(v) for k, v in chans.items()})
    return chans
if __name__ == '__main__':
    P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'he_v22_place.json')
    d = json.load(open(P))
    d['MAIN_CHANS'] = solve('he_main'); d['REM_CHANS'] = solve('he_remote')
    json.dump(d, open(P, 'w'), indent=1)
