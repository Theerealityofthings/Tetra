"""place the left half's RJ45 facing the inner edge (mouth flush-ish with the board edge)"""
import he_board, he_bodies, he_thtcheck, itertools, math
from matplotlib.path import Path
from layout import xf
def mouth_ok(b):
    j=[f for f in b.fps if f[0]=='J2'][0]; cx,cy,a=j[2]
    P=Path(b.outline)
    body=[xf(cx,cy,a,-3.56+sx*8.3,-0.125+sy*7.9) for sx in (-1,1) for sy in (-1,1)]
    back=[xf(cx,cy,a,-3.56+sx*8.3,-8.0) for sx in (-1,1)]          # rear corners must be on the board
    m=xf(cx,cy,a,-3.56,7.775); m_in=xf(cx,cy,a,-3.56,6.8); m_out=xf(cx,cy,a,-3.56,8.8)
    return all(P.contains_point(p) for p in back) and P.contains_point(m_in) and not P.contains_point(m_out)
def fits(b):
    return mouth_ok(b) and not he_thtcheck.check(b) and not he_bodies.check(b,gap=0.0,ignore={('U4','R3')})
if __name__=='__main__':
    x0,y0=120.0,30.0; best=None
    ok=[]
    for dx in [i*0.25 for i in range(-6,7)]:
        for dy in [i*1.0 for i in range(-20,26)]:
            he_board.J2_MAIN=(x0+dx,y0+dy); b=he_board.HEBoard('he_main')
            if fits(b):
                u4=[f for f in b.fps if f[0]=='U4'][0][2]; j=[f for f in b.fps if f[0]=='J2'][0][2]
                ok.append((round(math.hypot(u4[0]-j[0],u4[1]-j[1]),1),x0+dx,y0+dy))
    ok.sort(); print('fits:',len(ok),'closest to MCU:',ok[:5])
