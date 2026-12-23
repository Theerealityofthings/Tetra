// Two-layer grid A* router with turn penalties and vias.
// State = (layer, cell, incoming direction). Returns path length or -1.
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <string.h>

static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1};
static const int DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};

typedef struct { float f; int s; } HN;
static HN *heap; static int hn, hcap;
static void hpush(float f, int s) {
    if (hn >= hcap) { hcap = hcap * 2 + 1024; heap = realloc(heap, sizeof(HN) * (size_t)hcap); }
    int i = hn++; heap[i].f = f; heap[i].s = s;
    while (i > 0) { int p = (i - 1) / 2; if (heap[p].f <= heap[i].f) break;
        HN t = heap[p]; heap[p] = heap[i]; heap[i] = t; i = p; }
}
static HN hpop(void) {
    HN r = heap[0]; heap[0] = heap[--hn]; int i = 0;
    for (;;) { int l = 2 * i + 1, rr = l + 1, m = i;
        if (l < hn && heap[l].f < heap[m].f) m = l;
        if (rr < hn && heap[rr].f < heap[m].f) m = rr;
        if (m == i) break; HN t = heap[m]; heap[m] = heap[i]; heap[i] = t; i = m; }
    return r;
}

// free: 2*N (layer-major), 1 = trace centerline allowed
// viaok: N, start/goal: 2*N masks. layer_cost: per-layer step multiplier
int astar(int W, int H, const uint8_t *freem, const uint8_t *viaok,
          const uint8_t *start, const uint8_t *goal, float viacost,
          float l0cost, float l1cost, float t45, float t90, int gx0, int gy0, int gx1, int gy1,
          int *out, int maxout)
{
    int N = W * H;
    int S = 2 * N * 9;
    float *g = malloc(sizeof(float) * S);
    int *par = malloc(sizeof(int) * S);
    uint8_t *closed = calloc(S, 1);
    hcap = 1 << 16; heap = malloc(sizeof(HN) * (size_t)hcap); hn = 0;
    for (int i = 0; i < S; i++) g[i] = 1e30f;
    float lc[2] = {l0cost, l1cost};
    #define HEUR(x, y) ({ int ddx = (x) < gx0 ? gx0 - (x) : ((x) > gx1 ? (x) - gx1 : 0); \
        int ddy = (y) < gy0 ? gy0 - (y) : ((y) > gy1 ? (y) - gy1 : 0); \
        int mn = ddx < ddy ? ddx : ddy, mx = ddx < ddy ? ddy : ddx; \
        (float)(mx - mn) + 1.41421356f * mn; })
    for (int l = 0; l < 2; l++) for (int c = 0; c < N; c++) if (start[l * N + c] && freem[l * N + c]) {
        int s = (l * N + c) * 9 + 8; g[s] = 0; par[s] = -1;
        hpush(HEUR(c % W, c / W), s);
    }
    int found = -1;
    while (hn > 0) {
        HN h = hpop(); int s = h.s;
        if (closed[s]) continue; closed[s] = 1;
        int d = s % 9, lc_ = s / 9, l = lc_ / N, c = lc_ % N;
        if (goal[l * N + c]) { found = s; break; }
        int x = c % W, y = c / W;
        for (int nd = 0; nd < 8; nd++) {
            float tp = 0;
            if (d != 8) { int diff = abs(nd - d); if (diff > 4) diff = 8 - diff;
                if (diff == 0) tp = 0; else if (diff == 1) tp = t45; else if (diff == 2) tp = t90; else continue; }
            int nx = x + DX[nd], ny = y + DY[nd];
            if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
            int nc = ny * W + nx;
            if (!freem[l * N + nc]) continue;
            if (nd & 1) { // diagonal: forbid corner cutting
                if (!freem[l * N + y * W + nx] || !freem[l * N + ny * W + x]) continue; }
            float step = ((nd & 1) ? 1.41421356f : 1.0f) * lc[l] + tp;
            int ns = (l * N + nc) * 9 + nd;
            float ng = g[s] + step;
            if (ng < g[ns]) { g[ns] = ng; par[ns] = s; hpush(ng + HEUR(nx, ny), ns); }
        }
        if (viaok[c]) { int ol = 1 - l;
            if (freem[ol * N + c]) { int ns = (ol * N + c) * 9 + 8; float ng = g[s] + viacost;
                if (ng < g[ns]) { g[ns] = ng; par[ns] = s; hpush(ng + HEUR(x, y), ns); } } }
    }
    int n = 0;
    if (found >= 0) {
        for (int s = found; s >= 0 && n < maxout; s = par[s]) out[n++] = s / 9; // layer*N + cell
    } else n = -1;
    free(g); free(par); free(closed); free(heap);
    return n;
}
