"""slide the tilted electronics block toward the keys until a back-side part would come within 1 mm of a key's parts"""
import sys, he_board, he_bodies
from layout import sat_overlap
def ok(n):
    b = he_board.HEBoard(n)
    if he_bodies.check(b, gap=1.0, ignore={('U4', 'R3')}): return False
    return True
best = None
for e in [x / 4 for x in range(-60, 1)]:
    he_board.EOFF = e
    if ok('he_main') and ok('he_remote'): best = e; break
print('EOFF', best)
