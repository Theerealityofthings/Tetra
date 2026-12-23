"""Write the libhmk mux table (keyboard.json analog.mux.matrix) from the boards' real mux channel wiring.
Rows: left muxes U10-U12 (ADC A3/A4/A5 via MUX0-2), then the right half's U10-U12 (REM0-2 on A0/A1/A2).
Entries are 1-based key numbers in the layout's order (0 = channel not wired)."""
import json, os, sys
import he_board as HB
COL = {'P': 0, 'R': 1, 'M': 2, 'I': 3, 'A': 4}
def idx(name, main):
    if name[0] == 'T': return (15 if main else 33) + int(name[1])
    r = int(name[1]); return (5 * r + COL[name[0]]) if main else (18 + 5 * r + COL[name[0]])
def table():
    rows = []
    for n in ('he_main', 'he_remote'):
        b = HB.HEBoard(n)
        for k in range(3):
            rows.append([idx(b.chans[k][ch], b.main) + 1 if ch in b.chans[k] else 0 for ch in range(8)])
    return rows
if __name__ == '__main__':
    p = sys.argv[1]
    d = json.load(open(p)); d['analog']['mux']['matrix'] = table()
    assert sorted(v for r in d['analog']['mux']['matrix'] for v in r if v) == list(range(1, 37))
    json.dump(d, open(p, 'w'), indent=4); print(d['analog']['mux']['matrix'])
