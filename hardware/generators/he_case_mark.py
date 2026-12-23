#!/usr/bin/env python3
"""Laser-marked text on the top faces of the case, in the flat inner strips beside the inner key columns.
Left half:  THEE REALITY / OF THINGS.  (a justified box) and under it the quote, as large as fits above the feather; each line
            as wide as the strip allows at its height (up to the box width), ragged right in natural spacing.
Right half: TETRA / RELEASE 1 in normal spacing, aligned to the keys, the same letter size as the company name.
Text is Inter Display (SIL Open Font License), as outlines. Each block starts CAP_MARGIN from the keycaps, stays EDGE_MARGIN from
the edge chamfer, and is as large as the strip allows. Writes case_v1/{half}_marking.svg/.dxf (mm, y down; DXF y up)."""
import os, pickle, numpy as np
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path
from scipy.interpolate import RegularGridInterpolator
import gen, he_case as H
from layout import rrect_poly
FONT = '/usr/share/fonts/opentype/inter/'
MED, BOLD = FontProperties(fname=FONT + 'InterDisplay-Medium.otf'), FontProperties(fname=FONT + 'InterDisplay-Bold.otf')
ITAL = FontProperties(fname=FONT + 'InterDisplay-Italic.otf')
CAP_MARGIN, EDGE_MARGIN, STEP = 0.5, 1.0, 0.05
MIN_TRACK, LEAD = 0.05, 0.32
QUOTE = "From the only decision, there\u2019s an unavoidable direction towards associating a clear reflection, which can be called forward."
QUOTE_MAX_Y = 27.9                            # stay 1 mm above the feather (its top is at y 29.1), so the feather does not move
Q_MAX = 0.95                                  # quote cap at most this x the company's (italic lowercase reads smaller)
TEXT_CAP = 1.67                               # company name and TETRA / RELEASE 1: the largest the right half's strip allows
Q_LEAD, Q_GAP = 0.30, 0.60                    # quote line gap and gap above it, both x the quote's cap height
# rows: (text or [(text, font), ...], font, cap factor, justify, gap above (x company cap))
LEFT = [('THEE REALITY', MED, 1.0, True, 0.0), ('OF THINGS.', MED, 1.0, True, LEAD)]
RIGHT_MAX_Y = 27.0
RIGHT = [('TETRA', BOLD, 1.0, False, 0.0), ('RELEASE 1', MED, 1.0, False, LEAD)]     # normal spacing, aligned to the keys

def cap_scale(fp):
    v = TextPath((0, 0), 'H', size=1, prop=fp).vertices
    return 1.0 / (v[:, 1].max() - v[:, 1].min())

def line_polys(text, fp, cap, track):
    """text: a string in one font, or a list of (string, font) runs joined by a space. Polygons start at x = 0 (ink)."""
    runs_ = [(text, fp)] if isinstance(text, str) else text
    x = 0.0; polys = []
    for n, (t, f) in enumerate(runs_):
        s = cap * cap_scale(f)
        if n: x += 0.32 * s + track * cap
        for ch in t:
            if ch == ' ':
                x += 0.30 * s; continue
            tp = TextPath((0, 0), ch, size=s, prop=f)
            polys += [p + [x, 0] for p in tp.to_polygons(closed_only=True)]
            x += tp.get_extents().x1 + track * cap
    lo = min(p[:, 0].min() for p in polys); hi = max(p[:, 0].max() for p in polys)
    return [p - [lo, 0] for p in polys], hi - lo

def width(text, fp, cap, track):
    return line_polys(text, fp, cap, track)[1]

def track_for(text, fp, cap, w):
    a = width(text, fp, cap, 0.0); b = width(text, fp, cap, 1.0)
    return (w - a) / (b - a)

def layout(rows, c):
    """per row: cap, tracking, width, top offset; box width W = widest justified row at MIN_TRACK"""
    W = max((width(t, f, c * k, MIN_TRACK) for t, f, k, j, g in rows if j), default=None)
    out = []; y = 0.0
    for t, f, k, j, g in rows:
        cap = c * k; y += g * c
        tr = track_for(t, f, cap, W) if j else MIN_TRACK
        out.append(dict(text=t, font=f, cap=cap, track=tr, w=width(t, f, cap, tr), top=y)); y += cap
    return out, y

def free_mask(name):
    b = pickle.load(open(os.path.join(gen.HERE, f'{name}.pkl'), 'rb'))['board']
    o = np.array(b.outline)
    xs = np.arange(o[:, 0].min() - 2, o[:, 0].max() + 2, STEP); ys = np.arange(o[:, 1].min() - 2, o[:, 1].max() + 2, STEP)
    e, X, Y = H.fields(b, xs, ys)
    ok = (e - (H.CLR + H.WALL)) < -(H.CH + EDGE_MARGIN)
    pts = np.c_[X.ravel(), Y.ravel()]
    for n, x, y, a in b.keys:
        hw = 7.5 if n[0] in 'PT' else 8.5
        ok &= ~Path(rrect_poly(x, y, hw + CAP_MARGIN, 7.5 + CAP_MARGIN, a)).contains_points(pts).reshape(X.shape)
    # the inner strip only: beside the inner key column
    keys = [k for k in b.keys if k[0][0] != 'T']
    inner = max(keys, key=lambda k: k[1]) if name == 'he_main' else min(keys, key=lambda k: k[1])
    edge = 8.5 + CAP_MARGIN                                             # the inner column's keycap edge (+ margin)
    ok &= (X > inner[1] + edge - 0.01) if name == 'he_main' else (X < inner[1] - edge + 0.01)
    return ok, xs, ys

def runs(colfree, xs):
    out = []; i = 0
    while i < len(xs):
        if colfree[i]:
            j = i
            while j + 1 < len(xs) and colfree[j + 1]: j += 1
            out.append((xs[i], xs[j])); i = j + 1
        else: i += 1
    return out

def fit(rows, ok, xs, ys, align, caps, top_pref=None):
    """largest company cap c (from caps, descending) and a top for which every row fits, aligned to the keys"""
    for c in caps:
        L, H_ = layout(rows, c)
        tops = ys if top_pref is None else sorted(ys, key=lambda t: abs(t - top_pref))
        for top in tops:
            bands = []
            for r in L:
                a, b = np.searchsorted(ys, top + r['top']), np.searchsorted(ys, top + r['top'] + r['cap']) + 1
                if b >= len(ys): bands = None; break
                bands.append(runs(np.all(ok[:, a:b], axis=1), xs))
            if not bands or any(not rr for rr in bands): continue
            if align == 'left':
                x0 = max(min(p for p, q in rr) for rr in bands)
                good = all(any(p <= x0 + 1e-9 and q >= x0 + r['w'] for p, q in rr) for r, rr in zip(L, bands))
                anchor = x0
            else:
                x1 = min(max(q for p, q in rr) for rr in bands)
                good = all(any(q >= x1 - 1e-9 and p <= x1 - r['w'] for p, q in rr) for r, rr in zip(L, bands))
                anchor = x1
            if good: return c, top, anchor, L
    return None

def quote_rows(ok, xs, ys, x0, W, y_start, qcap, shrink=1.0):
    """wrap the quote with each line as wide as the strip allows at its height (up to the box width W), justified except the
    last line. Returns (rows, bottom) or None if it does not fit above QUOTE_MAX_Y."""
    words = QUOTE.split(' '); rows = []; y = y_start; i = 0
    while i < len(words):
        a, b = np.searchsorted(ys, y), np.searchsorted(ys, y + qcap) + 1
        if y + qcap * 1.28 > QUOTE_MAX_Y or b >= len(ys): return None      # 1.28: room for descenders (g, comma)
        band = np.all(ok[:, a:b], axis=1)
        run = [(p, q) for p, q in runs(band, xs) if p <= x0 + 1e-9 and q > x0]
        if not run: return None
        limit = min(W, run[0][1] - x0) * shrink
        j = i + 1
        while j < len(words) and width(' '.join(words[i:j + 1]), ITAL, qcap, MIN_TRACK) <= limit: j += 1
        text = ' '.join(words[i:j])
        if width(text, ITAL, qcap, MIN_TRACK) > limit: return None
        last = j >= len(words)
        tr = MIN_TRACK                                                   # ragged right, natural spacing
        rows.append(dict(text=text, font=ITAL, cap=qcap, track=tr, w=width(text, ITAL, qcap, tr), top=y - y_start, limit=limit))
        y += qcap * (1 + Q_LEAD); i = j
    return rows, y - qcap * Q_LEAD

def vertical_block(rows, ok, xs, ys, cmax):
    """the right half's strip is a triangle, wide at the bottom: run the text up along the keys, reading bottom to top.
    Line 1 lies on the outside (edge side), the last line against the keys; lines start together at the bottom.
    Largest cap up to cmax, then as high as it fits."""
    f = RegularGridInterpolator((xs, ys), ok.astype(float), method='nearest', bounds_error=False, fill_value=0)
    cols = np.where(ok.any(axis=1))[0]
    for c in np.arange(cmax, 0.6, -0.01):
        L, H_ = layout(rows, c)
        local = []
        for r in L:
            polys, w = line_polys(r['text'], r['font'], r['cap'], r['track'])
            local.append([np.c_[p[:, 0], r['top'] + r['cap'] - p[:, 1]] for p in polys])   # u along the line, v down the block
        allv = np.vstack([p for ps in local for p in ps])
        for y_start in np.arange(RIGHT_MAX_Y - 0.05, -10, -0.05)[::-1]:   # highest first
            for x_right in np.arange(xs[cols[-1]], xs[cols[0]], -0.05):     # as close to the keys as fits
                X = x_right - (allv[:, 1].max() - allv[:, 1]); Y = y_start - allv[:, 0]
                if (f(np.c_[X, Y]) > 0.5).all():
                    rows_out = []
                    for r, ps in zip(L, local):
                        P = [np.c_[x_right - (allv[:, 1].max() - p[:, 1]), y_start - p[:, 0]] for p in ps]
                        rows_out.append(dict(text=r['text'], cap=r['cap'], w=r['w'], top=min(q[:, 1].min() for q in P),
                                             bot=max(q[:, 1].max() for q in P), polys=P))
                    print(f'right block: vertical, cap {c:.2f} mm, from y {y_start:.2f} up to {Y.min():.2f}, right edge x {x_right:.2f}')
                    return rows_out
                if (f(np.c_[X, Y]) > 0.5).mean() < 0.5: break
    return None

def place_rows(L, top, anchor, align):
    rows = []
    for r in L:
        polys, w = line_polys(r['text'], r['font'], r['cap'], r['track'])
        x0 = anchor if align == 'left' else anchor - r['w']
        base = top + r['top'] + r['cap']
        rows.append(dict(text=r['text'], cap=r['cap'], w=w, top=top + r['top'], bot=base,
                         polys=[np.c_[p[:, 0] + x0, base - p[:, 1]] for p in polys]))
    return rows

def write(name, rows, d):
    paths = ''.join('<path d="' + ' '.join(' '.join(('M' if i == 0 else 'L') + f'{px:.4f},{py:.4f}' for i, (px, py) in enumerate(p)) + ' Z'
                                             for p in r['polys']) + '"/>' for r in rows)       # even-odd keeps counters open
    open(os.path.join(d, f'{name}_marking.svg'), 'w').write(
        '<svg xmlns="http://www.w3.org/2000/svg" width="140mm" height="90mm" viewBox="5 -20 140 90">'
        f'<g fill="black" fill-rule="evenodd">{paths}</g></svg>')
    L = ['0', 'SECTION', '2', 'HEADER', '9', '$INSUNITS', '70', '4', '0', 'ENDSEC', '0', 'SECTION', '2', 'ENTITIES']
    for r in rows:
        for p in r['polys']:
            L += ['0', 'POLYLINE', '8', 'MARKING', '66', '1', '70', '1']
            for px, py in p: L += ['0', 'VERTEX', '8', 'MARKING', '10', f'{px:.4f}', '20', f'{-py:.4f}']
            L += ['0', 'SEQEND']
    L += ['0', 'ENDSEC', '0', 'EOF']
    open(os.path.join(d, f'{name}_marking.dxf'), 'w').write('\n'.join(L) + '\n')

def label(t): return t if isinstance(t, str) else ' '.join(s for s, _ in t)

def main():
    d = os.path.join(gen.ROOT, 'case_v1'); os.makedirs(d, exist_ok=True)
    okL, xsL, ysL = free_mask('he_main')
    # joint search: a smaller company name can sit higher where the strip is narrower, leaving more height for the quote;
    # the quote is kept at most Q_MAX x the company's letter height so the hierarchy stays
    best = None
    for cc in [TEXT_CAP]:                                              # one letter size for the names on both halves
        f_ = fit(LEFT, okL, xsL, ysL, 'left', [cc])
        if not f_: continue
        c_, top_, x0_, L_ = f_
        rows_ = place_rows(L_, top_, x0_, 'left')
        W_ = max(r['w'] for r in rows_); y0_ = rows_[-1]['bot']
        for qcap in np.arange(min(2.0, Q_MAX * c_), 0.8, -0.02):
            r = quote_rows(okL, xsL, ysL, x0_, 99.0, y0_ + Q_GAP * qcap, qcap)   # the quote may use the strip's full width
            if r: break
        else: continue
        print(f'  company {c_:.2f} mm at y {top_:.2f} -> quote {qcap:.2f} mm in {len(r[0])} lines')
        if best is None or qcap > best[0] + 1e-9: best = (qcap, r[0], y0_ + Q_GAP * qcap, c_, top_, x0_, L_)
    qcap, Q, qtop, c, top, x0, L = best
    # level with the right half: like TETRA / RELEASE 1, the block sits as low as it can, just above the feather
    for t in np.arange(QUOTE_MAX_Y, top, -0.1):
        f_ = fit(LEFT, okL, xsL, ysL, 'left', [c], top_pref=t)
        if not f_ or f_[1] < top - 1e-9: continue
        rows_ = place_rows(f_[3], f_[1], f_[2], 'left'); y0_ = rows_[-1]['bot']
        r = quote_rows(okL, xsL, ysL, f_[2], 99.0, y0_ + Q_GAP * qcap, qcap)
        if r and abs(f_[1] - t) < 0.06:
            top, x0, L, Q, qtop = f_[1], f_[2], f_[3], r[0], y0_ + Q_GAP * qcap; break
    # even out the ragged edge: narrower wrap widths that keep the same number of lines; keep the most even
    y0_ = place_rows(L, top, x0, 'left')[-1]['bot']; best_q, best_sd = Q, None
    for sh in np.arange(1.0, 0.70, -0.01):
        r = quote_rows(okL, xsL, ysL, x0, 99.0, y0_ + Q_GAP * qcap, qcap, sh)
        if not r or len(r[0]) != len(Q): continue
        sd = np.std([q['w'] for q in r[0][:-1]])
        if best_sd is None or sd < best_sd: best_q, best_sd = r[0], sd
    Q = best_q
    left = place_rows(L, top, x0, 'left')
    print(f'chosen: company cap {c:.2f} mm, quote cap {qcap:.2f} mm in {len(Q)} lines')
    left += place_rows(Q, qtop, x0, 'left')
    okR, xsR, ysR = free_mask('he_remote')
    okR = okR & (ysR[None, :] < RIGHT_MAX_Y)                            # stay in the strip, above the feather's pocket
    r = fit(RIGHT, okR, xsR, ysR, 'right', [TEXT_CAP], top_pref=-20)  # horizontal, as high as it fits
    right = place_rows(r[3], r[1], r[2], 'right')
    out = {}
    for name, rows, ok, xs, ys in (('he_main', left, okL, xsL, ysL), ('he_remote', right, okR, xsR, ysR)):
        allp = np.vstack([p for q in rows for p in q['polys']])
        f = RegularGridInterpolator((xs, ys), ok.astype(float), method='nearest', bounds_error=False, fill_value=0)
        bad = int((f(allp) < 0.5).sum())
        (x0_, y0_), (x1_, y1_) = allp.min(0), allp.max(0)
        print(f'{name}: block x {x0_:.2f}..{x1_:.2f} ({x1_ - x0_:.1f} mm), y {y0_:.2f}..{y1_:.2f} ({y1_ - y0_:.1f} mm); off the free face: {bad}')
        for q in rows: print(f'   {label(q["text"]):<26} cap {q["cap"]:.2f} mm, width {q["w"]:.1f} mm')
        write(name, rows, d); out[name] = rows
    pickle.dump(out, open('/tmp/marking_both.pkl', 'wb'))
    pickle.dump(left, open('/tmp/marking.pkl', 'wb'))           # the left block, as the feather layout reads it
    return out

if __name__ == '__main__':
    main()
