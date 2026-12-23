"""Extend any track end that only touches a same-net pad by copper overlap, so the endpoint lands inside the pad (KiCad connectivity)."""
import pickle, math, sys, gen
import he_route as R
TW = 0.12
def inside_rrect(px, py, g, tol=0.0):
    x, y, hw, hh, a = g
    t = math.radians(a); dx, dy = px - x, py - y
    # KiCad rotation is clockwise-positive in screen coords; test both senses and take the stricter
    res = []
    for s in (1, -1):
        u = dx*math.cos(s*t) + dy*math.sin(s*t); v = -dx*math.sin(s*t) + dy*math.cos(s*t)
        res.append(abs(u) <= hw - tol and abs(v) <= hh - tol)
    return all(res)
def dist_cap(px, py, g):
    x1,y1,x2,y2,r = g
    vx,vy = x2-x1,y2-y1; L = vx*vx+vy*vy
    t = 0 if L==0 else max(0,min(1,((px-x1)*vx+(py-y1)*vy)/L))
    return math.hypot(px-x1-t*vx, py-y1-t*vy) - r
for name in sys.argv[1:]:
    p = f'{gen.HERE}/{name}.pkl'; d = pickle.load(open(p,'rb')); b = d['board']
    pads = R.pad_prims(b); added = 0
    ends = {}
    for s in b.segs:
        for e in ((s[0],s[1]),(s[2],s[3])): ends.setdefault((round(e[0],4),round(e[1],4),s[4],s[5]),0); ends[(round(e[0],4),round(e[1],4),s[4],s[5])]+=1
    via_at = {(round(v[0],4),round(v[1],4)) for v in b.vias}
    for (ex,ey,L,net),cnt in ends.items():
        if (ex,ey) in via_at: continue
        for layers,pn,kind,g,ref,key in pads:
            if pn != net or L not in layers: continue
            if kind == 'rrect':
                if inside_rrect(ex,ey,g,0.01): break
                x,y,hw,hh,a = g
                if math.hypot(ex-x,ey-y) < math.hypot(hw,hh)+TW:
                    # overlaps but endpoint not safely inside -> stub to pad centre
                    b.segs.append((ex,ey,x,y,L,net)); added += 1; print(name, ref, key, (ex,ey),'->',(round(x,3),round(y,3))); break
            else:
                dd = dist_cap(ex,ey,g)
                if dd <= -0.01: break
                if dd < TW:
                    x1,y1,x2,y2,r = g
                    b.segs.append((ex,ey,(x1+x2)/2,(y1+y2)/2,L,net)); added += 1; print(name, ref, key, 'cap'); break
    pickle.dump(d, open(p,'wb')); print(name, 'stubs added:', added)
