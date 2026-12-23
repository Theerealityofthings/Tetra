import he_board, he_bodies, he_thtcheck, itertools, sys
from matplotlib.path import Path
from layout import xf
def fits(b):
    j=[f for f in b.fps if f[0]=='J2'][0]; cx,cy,a=j[2]
    P=Path(b.outline); pts=[xf(cx,cy,a,-3.56+sx*8.3,-0.125+sy*7.9) for sx in (-1,1) for sy in (-1,1)]
    if not all(P.contains_point(p) for p in pts): return False
    return not he_thtcheck.check(b) and not he_bodies.check(b,gap=0.0,ignore={('U4','R3')})
def search(name, var, tilts=(0.0,)):
    x0,y0=getattr(he_board,var)
    for t in tilts:
        he_board.J2_TILT=t
        for dx,dy in sorted(itertools.product([i*0.25 for i in range(-8,25)],repeat=2),key=lambda d:abs(d[0])+abs(d[1])):
            setattr(he_board,var,(x0+dx,y0+dy))
            if fits(he_board.HEBoard(name)): return t,(x0+dx,y0+dy)
    setattr(he_board,var,(x0,y0)); return None
if __name__=='__main__':
    print('remote', search('he_remote','J2_REM'), flush=True)
    print('main', search('he_main','J2_MAIN'), flush=True)
