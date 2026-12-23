import he_board,he_bodies,he_thtcheck
from matplotlib.path import Path
from layout import xf
def report():
    b=he_board.HEBoard('he_remote'); xs=[p[0] for p in b.outline]
    j=[f for f in b.fps if f[0]=='J2'][0]; cx,cy,a=j[2]; P=Path(b.outline)
    body=[xf(cx,cy,a,-3.56+sx*8.3,-0.125+sy*7.9) for sx in (-1,1) for sy in (-1,1)]
    mouth=xf(cx,cy,a,-3.56,7.775)
    import math
    d=min(math.hypot(mouth[0]-x,mouth[1]-y) for x,y in b.outline)
    return dict(bodies=he_bodies.check(b,gap=0.0), tht=he_thtcheck.check(b), inside=[P.contains_point(p,radius=0.01) or P.contains_point(p,radius=-0.01) for p in body], mouth_to_edge=round(d,2), mouth=[round(v,1) for v in mouth], width=round(max(xs)-min(xs),1), chans=b.chans)
if __name__=='__main__': print(report())
