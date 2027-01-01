/* All programs of the language of changes (rsi14/core/change.c), from cheap to dear, each function once.
 *
 * A program is a tree of symbols. The cost of a tree is the sum of the costs of its symbols, and what a symbol costs hangs on the symbol above it and on the place in which it stands there (rsi11/tongue.py). Costs are whole numbers.
 * Two trees are the same function when they have the same values at 16 places that were drawn by lot, 8 of them with one and 8 with another function in the place of the given thing F. Of trees that are the same function and have the
 * same symbol on top, the cheapest is kept (another symbol on top may be cheaper in another place).
 *
 * Symbols: the leaves z s h w v 0 1 2 pi, ten functions, F, + - * /, four ways of running (only on top), and then symbols that were kept from programs found before: trees with open places. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { PZ, PS, PH, PW, PV, P0, P1, P2, PPI, PNEG, PINV, PSQ, PSQRT, PEXP, PLOG, PSIN, PCOS, PTANH, PASIN, PF, PADD, PSUB, PMUL, PDIV, PLIM, PUNTIL, PFOR, PFROM, NBASE };
enum { N = 16, MOSTSYM = 64, PLACES = 1 + 3 * MOSTSYM };
enum { HAS_Z = 1, HAS_S = 2, HAS_H = 4, HAS_W = 8, HAS_V = 16, HAS_F = 32 };
typedef struct { int sym, kid[3], inner, has; } Node;
typedef struct { int n, root, op[24], a[24], b[24]; int open; } Kept;       /* op: a base symbol, or -1 - place for an open place */
typedef struct {
    int nsym; int cost[PLACES][MOSTSYM]; int arity[MOSTSYM]; Kept kept[MOSTSYM];
    Node *node; double *val; long n, cap; uint64_t *seen; long mask;
    long *from[MOSTSYM], *to[MOSTSYM]; int top;                  /* nodes with this symbol on top and this inner cost */
    int full, done;                                              /* done: up to this inner cost nothing is missing */
} Bag;
static double LEAF[9][N];
static double given(int k, double x) { return k ? 0.7 * log(fabs(x) + 1.3) + 0.21 * x + 0.13 * sin(1.1 * x) + 0.9 : 1.9 * atan(0.8 * x + 0.35) + 0.05 * x * fabs(x) + 1.234; }
static double one(int o, double x) {
    switch (o) { case PNEG: return -x; case PINV: return 1 / x; case PSQ: return x * x; case PSQRT: return sqrt(x); case PEXP: return exp(x); case PLOG: return log(x); case PSIN: return sin(x); case PCOS: return cos(x); case PTANH: return tanh(x); case PASIN: return asin(x); }
    return NAN;
}
static void apply(int o, const double *x, const double *y, double *out) {
    if (o == PF) { for (int r = 0; r < N; r++) out[r] = given(r >= N / 2, x[r]); return; }
    if (o < PF) { for (int r = 0; r < N; r++) out[r] = one(o, x[r]); return; }
    for (int r = 0; r < N; r++) out[r] = o == PADD ? x[r] + y[r] : o == PSUB ? x[r] - y[r] : o == PMUL ? x[r] * y[r] : x[r] / y[r];
}
static uint64_t print_of(const double *v, int salt) {
    uint64_t h = 1469598103934665603ULL ^ (uint64_t)salt * 0x9E3779B97F4A7C15ULL;
    for (int r = 0; r < N; r++) { double x = fabs(v[r]) < 1e-12 ? 0 : v[r]; int e = 0; double m = isfinite(x) ? frexp(x, &e) : 0; if (!isfinite(x)) e = 9999; h = (h ^ (uint64_t)(llround(m * (1LL << 30)) * 16384 + e)) * 1099511628211ULL; h ^= h >> 29; }
    return h ? h : 1;
}
static int fine(const double *v) { int k = 0; for (int r = 0; r < N; r++) k += isfinite(v[r]) && fabs(v[r]) < 1e12; return k >= N * 3 / 4; }
static int put(Bag *B, int sym, int a, int b, int c, int inner, int has, const double *v) {
    if (!fine(v)) return 0;
    uint64_t h = print_of(v, sym + 1); long i = h & B->mask; while (B->seen[i]) { if (B->seen[i] == h) return 0; i = (i + 1) & B->mask; }
    if (B->n == B->cap) { B->full = 1; return 0; }
    B->seen[i] = h; memcpy(B->val + B->n * N, v, N * sizeof(double)); B->node[B->n++] = (Node){sym, {a, b, c}, inner, has}; return 1;
}
static int leaf_has(int s) { return s <= PV ? 1 << s : 0; }
static void kept_value(const Kept *K, const double *const *kid, double *out, int *has) {
    double v[24][N];
    for (int i = 0; i < K->n; i++) { int o = K->op[i]; if (o < 0) memcpy(v[i], kid[-1 - o], sizeof v[i]); else if (o <= PPI) { memcpy(v[i], LEAF[o], sizeof v[i]); *has |= leaf_has(o); } else { apply(o, v[K->a[i]], v[K->b[i]], v[i]); if (o == PF) *has |= HAS_F; } }
    memcpy(out, v[K->root], sizeof v[0]);
}
static int place(int sym, int k) { return 1 + 3 * sym + k; }
/* everything with an inner cost of at most `most` */
Bag *bag_new(int nsym, const int *cost, const int *arity, const Kept *kept, long cap, int most) {
    Bag *B = calloc(1, sizeof *B); B->nsym = nsym; for (int p = 0; p < 1 + 3 * nsym; p++) for (int s = 0; s < nsym; s++) B->cost[p][s] = cost[p * nsym + s];
    for (int s = 0; s < nsym; s++) { B->arity[s] = arity[s]; if (s >= NBASE) B->kept[s] = kept[s - NBASE]; }
    B->cap = cap; B->mask = 1; while (B->mask < 2 * cap) B->mask <<= 1; B->seen = calloc(B->mask, 8); B->mask--; B->node = malloc(cap * sizeof(Node)); B->val = malloc(cap * N * sizeof(double));
    uint64_t x = 88172645463325252ULL;
    for (int k = 0; k < 9; k++) for (int r = 0; r < N; r++) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; double u = (x >> 11) * 0x1p-53; LEAF[k][r] = k == P0 ? 0 : k == P1 ? 1 : k == P2 ? 2 : k == PPI ? M_PI : k == PH ? 0.1 + 0.8 * u : 0.5 + 2.5 * u; }
    for (int s = 0; s < nsym; s++) { B->from[s] = calloc(most + 2, sizeof(long)); B->to[s] = calloc(most + 2, sizeof(long)); } B->top = most;
    double out[N];
    for (int C = 0; C <= most && !B->full; C++) for (int s = 0; s < nsym; s++) {
        if (s >= PLIM && s <= PFROM) continue;
        B->from[s][C] = B->n; int ar = arity[s]; const int *c0 = B->cost[place(s, 0)], *c1 = B->cost[place(s, 1)], *c2 = B->cost[place(s, 2)]; const Kept *K = s >= NBASE ? &B->kept[s] : 0;
        if (ar == 0) { if (C == 0) { int has = 0; if (K) kept_value(K, 0, out, &has); else { memcpy(out, LEAF[s], sizeof out); has = leaf_has(s); } put(B, s, -1, -1, -1, 0, has, out); } }
        else if (ar == 1) { for (int r = 0; r < nsym; r++) { int k = C - c0[r]; if (k < 0) continue; for (long i = B->from[r][k]; i < B->to[r][k]; i++) { int has = B->node[i].has; if (K) { const double *kid[1] = {B->val + i * N}; kept_value(K, kid, out, &has); } else { apply(s, B->val + i * N, 0, out); if (s == PF) has |= HAS_F; } put(B, s, (int)i, -1, -1, C, has, out); } } }
        else if (ar == 2) {
            int twin = s == PADD || s == PMUL;
            for (int r = 0; r < nsym; r++) for (int k = 0; k + c0[r] <= C; k++) { if (B->from[r][k] == B->to[r][k]) continue;
                for (int q = 0; q < nsym; q++) { int l = C - c0[r] - k - c1[q]; if (l < 0) continue;
                    for (long i = B->from[r][k]; i < B->to[r][k] && !B->full; i++) for (long j = B->from[q][l]; j < B->to[q][l]; j++) { if (twin && j > i) break; int has = B->node[i].has | B->node[j].has; const double *kid[2] = {B->val + i * N, B->val + j * N}; if (K) kept_value(K, kid, out, &has); else apply(s, kid[0], kid[1], out); put(B, s, (int)i, (int)j, -1, C, has, out); } } }
        } else {
            for (int r = 0; r < nsym; r++) for (int k = 0; k + c0[r] <= C; k++) { if (B->from[r][k] == B->to[r][k]) continue;
                for (int q = 0; q < nsym; q++) for (int l = 0; l + c1[q] + k + c0[r] <= C; l++) { if (B->from[q][l] == B->to[q][l]) continue;
                    for (int t = 0; t < nsym; t++) { int m = C - c0[r] - k - c1[q] - l - c2[t]; if (m < 0) continue;
                        for (long i = B->from[r][k]; i < B->to[r][k] && !B->full; i++) for (long j = B->from[q][l]; j < B->to[q][l]; j++) for (long g = B->from[t][m]; g < B->to[t][m]; g++) { int has = B->node[i].has | B->node[j].has | B->node[g].has; const double *kid[3] = {B->val + i * N, B->val + j * N, B->val + g * N}; kept_value(K, kid, out, &has); put(B, s, (int)i, (int)j, (int)g, C, has, out); } } } }
        }
        B->to[s][C] = B->n; if (!B->full && s == nsym - 1) B->done = C;
    }
    return B;
}
void bag_free(Bag *B) { for (int s = 0; s < B->nsym; s++) { free(B->from[s]); free(B->to[s]); } free(B->node); free(B->val); free(B->seen); free(B); }
long bag_size(const Bag *B) { return B->full ? -B->n : B->n; }
int bag_done(const Bag *B) { return B->done; }
const Node *bag_nodes(const Bag *B) { return B->node; }
const double *bag_values(const Bag *B) { return B->val; }

/* a node's value where h is nothing, for the same F: a body that has one there is no limit but what it says without h */
static void at_nothing(const Bag *B, int i, double *out) {
    const Node *q = &B->node[i]; if (!(q->has & HAS_H)) { memcpy(out, B->val + (long)i * N, N * sizeof(double)); return; }
    double v[3][N]; const double *kid[3] = {v[0], v[1], v[2]}; for (int k = 0; k < B->arity[q->sym]; k++) at_nothing(B, q->kid[k], v[k]);
    if (q->sym == PH) { memset(out, 0, N * sizeof(double)); return; }
    if (q->sym < NBASE) { apply(q->sym, v[0], v[1], out); return; }
    const Kept *K = &B->kept[q->sym]; double u[24][N]; for (int z = 0; z < K->n; z++) { int o = K->op[z]; if (o < 0) memcpy(u[z], kid[-1 - o], sizeof u[z]); else if (o == PH) memset(u[z], 0, sizeof u[z]); else if (o <= PPI) memcpy(u[z], LEAF[o], sizeof u[z]); else apply(o, u[K->a[z]], u[K->b[z]], u[z]); } memcpy(out, u[K->root], N * sizeof(double));
}
static int a_limit(const Bag *B, int i) { double v[N]; at_nothing(B, i, v); int k = 0; for (int r = 0; r < N; r++) k += isfinite(v[r]) && fabs(v[r]) < 1e15; return k < N / 2; }
/* ---- programs. way: 0 the body as it is, 1 for ever smaller h, 2 until it stays, 3 for w, 4 from v to w */
typedef struct { int total, way, start, body; uint64_t print; } Program;
typedef struct { Program *p; long n, cap; uint64_t *seen; long mask; } List;
static int fits(int way, int has) {                              /* what a body has to name, and what it cannot */
    if (!(has & HAS_F)) return 0;
    switch (way) { case 0: return !(has & (HAS_Z | HAS_S | HAS_H)); case 1: return (has & HAS_H) && !(has & (HAS_Z | HAS_S)); case 2: return (has & HAS_Z) && !(has & HAS_S); default: return (has & HAS_Z) && (has & HAS_H); }
}
static int by_cost(const void *a, const void *b) { const Program *x = a, *y = b; return x->total != y->total ? (x->total > y->total) - (x->total < y->total) : (x->print > y->print) - (x->print < y->print); }
/* all programs that cost at most `most`, each function once, from cheap to dear; those of equal cost in an order that has nothing to do with them. with_v: may they name a second variable? ways: which ways of running (bits) */
long programs_of(const Bag *B, int most, int with_v, int ways, Program *out, long cap, long *unkept) {
    const int *T = B->cost[0]; long n = 0; int lack = 0;
    long m = 1; while (m < 2 * cap) m <<= 1; uint64_t *seen = calloc(m, 8); m--;
    /* in the order of the total, so that the cheapest way to say a function is met first */
    for (int C = 0; C <= most && !lack; C++) for (int way = 0; way < 5 && !lack; way++) if (ways >> way & 1) {
        int top = way ? PLIM + way - 1 : -1, own = way ? T[top] : 0; const int *cb = way == 0 ? T : way == 1 ? B->cost[place(top, 0)] : B->cost[place(top, 1)], *cs = way > 1 ? B->cost[place(top, 0)] : 0;
        for (int s = 0; s < B->nsym && !lack; s++) {
            int room = C - own - cb[s]; if (room < 0) continue;
            if (way < 2) { if (room > B->top) { lack = 1; break; } for (long i = B->from[s][room]; i < B->to[s][room]; i++) { int has = B->node[i].has; if (!fits(way, has) || (!with_v && (has & HAS_V))) continue; if (way == 1 && !a_limit(B, (int)i)) continue;
                uint64_t h = print_of(B->val + i * N, 1000 + way); long k = h & m; while (seen[k] && seen[k] != h) k = (k + 1) & m; if (seen[k]) continue; if (n == cap) { lack = 1; break; } seen[k] = h; out[n++] = (Program){C, way, -1, (int)i, h}; } continue; }
            for (int t = 0; t < B->nsym && !lack; t++) for (int a = 0; a + cs[t] <= room && !lack; a++) { int b = room - cs[t] - a; if (B->from[t][a] == B->to[t][a]) continue; if (b > B->top) { lack = 1; break; }
                for (long g = B->from[t][a]; g < B->to[t][a] && !lack; g++) { int hs = B->node[g].has; if ((hs & (HAS_Z | HAS_S | HAS_H)) || (!with_v && (hs & HAS_V))) continue; uint64_t hg = print_of(B->val + g * N, 7);
                    for (long i = B->from[s][b]; i < B->to[s][b]; i++) { int has = B->node[i].has; if (!fits(way, has) || (!with_v && (has & HAS_V))) continue;
                        uint64_t h = print_of(B->val + i * N, 1000 + way) ^ hg * 0x9E3779B97F4A7C15ULL; h ^= h >> 31; h |= 1; long k = h & m; while (seen[k] && seen[k] != h) k = (k + 1) & m; if (seen[k]) continue; if (n == cap) { lack = 1; break; } seen[k] = h; out[n++] = (Program){C, way, (int)g, (int)i, h}; } } }
        }
    }
    free(seen); qsort(out, n, sizeof *out, by_cost); *unkept = lack; return n;
}
/* how many functions more there are with an inner cost of C, one step above what the bag holds (C <= top + the cheapest symbol): nothing is kept but their prints. Only bodies for the way `way` are counted, and how many of them name a second variable */
long count_next(const Bag *B, int C, int way, long cap, long *with_v) {
    long m = 1, n = 0; while (m < 2 * (cap + B->n)) m <<= 1; uint64_t *seen = calloc(m, 8); m--; double out[N]; *with_v = 0; int nsym = B->nsym;
    for (long i = 0; i < B->n; i++) if (fits(way, B->node[i].has)) { uint64_t h = print_of(B->val + i * N, 1000 + way); long k = h & m; while (seen[k] && seen[k] != h) k = (k + 1) & m; seen[k] = h; }
    for (int s = 0; s < nsym; s++) {
        if ((s >= PLIM && s <= PFROM) || B->arity[s] == 0) continue;
        int ar = B->arity[s]; const int *c0 = B->cost[place(s, 0)], *c1 = B->cost[place(s, 1)]; const Kept *K = s >= NBASE ? &B->kept[s] : 0; if (ar > 2) continue;
        #define MEET(has_) { uint64_t h = print_of(out, 1000 + way); long i_ = h & m; while (seen[i_] && seen[i_] != h) i_ = (i_ + 1) & m; if (!seen[i_]) { seen[i_] = h; n++; *with_v += (has_ & HAS_V) != 0; if (n >= cap) { free(seen); return -n; } } }
        if (ar == 1) { for (int r = 0; r < nsym; r++) { int k = C - c0[r]; if (k < 0 || k > B->top) continue; for (long i = B->from[r][k]; i < B->to[r][k]; i++) { int has = B->node[i].has; if (K) { const double *kid[1] = {B->val + i * N}; kept_value(K, kid, out, &has); } else { apply(s, B->val + i * N, 0, out); if (s == PF) has |= HAS_F; } if (!fits(way, has) || !fine(out)) continue; MEET(has) } } continue; }
        int twin = s == PADD || s == PMUL;
        for (int r = 0; r < nsym; r++) for (int k = 0; k + c0[r] <= C && k <= B->top; k++) { if (B->from[r][k] == B->to[r][k]) continue;
            for (int q = 0; q < nsym; q++) { int l = C - c0[r] - k - c1[q]; if (l < 0 || l > B->top) continue;
                for (long i = B->from[r][k]; i < B->to[r][k]; i++) for (long j = B->from[q][l]; j < B->to[q][l]; j++) { if (twin && j > i) break; int has = B->node[i].has | B->node[j].has; if (!K && !fits(way, has)) continue; const double *kid[2] = {B->val + i * N, B->val + j * N}; if (K) { kept_value(K, kid, out, &has); if (!fits(way, has)) continue; } else apply(s, kid[0], kid[1], out); if (!fine(out)) continue; MEET(has) } } }
    }
    free(seen); return n;
}
/* the print of a program that is written down: to find it in the list */
static int written(const int *w, int *at, const Bag *B, double *out) {
    int s = w[(*at)++], has = 0; double a[N], b[N], c[N]; const double *kid[3] = {a, b, c}; int ar = B->arity[s];
    if (ar > 0) has |= written(w, at, B, a); if (ar > 1) has |= written(w, at, B, b); if (ar > 2) has |= written(w, at, B, c);
    if (s >= NBASE) kept_value(&B->kept[s], kid, out, &has); else if (s <= PPI) { memcpy(out, LEAF[s], sizeof a); has |= leaf_has(s); } else { apply(s, a, b, out); if (s == PF) has |= HAS_F; }
    return has;
}
uint64_t print_of_written(const Bag *B, int way, const int *start, const int *body) {
    double v[N], u[N]; int at = 0; written(body, &at, B, v); uint64_t h = print_of(v, 1000 + way); if (way < 2) return h;
    at = 0; written(start, &at, B, u); h ^= print_of(u, 7) * 0x9E3779B97F4A7C15ULL; h ^= h >> 31; return h | 1;
}
/* a tree in base symbols, children first: op (base symbol), a, b; returns how many */
static int spell_(const Bag *B, int i, int *op, int *a, int *b, int most, int *n) {
    const Node *q = &B->node[i]; int kid[3] = {-1, -1, -1}; for (int k = 0; k < B->arity[q->sym]; k++) if ((kid[k] = spell_(B, q->kid[k], op, a, b, most, n)) < 0) return -1;
    if (q->sym < NBASE) { if (*n >= most) return -1; op[*n] = q->sym; a[*n] = kid[0]; b[*n] = kid[1]; return (*n)++; }
    const Kept *K = &B->kept[q->sym]; int at[24]; for (int z = 0; z < K->n; z++) { if (K->op[z] < 0) { at[z] = kid[-1 - K->op[z]]; continue; } if (*n >= most) return -1; op[*n] = K->op[z]; a[*n] = K->op[z] > PPI ? at[K->a[z]] : -1; b[*n] = K->op[z] >= PADD ? at[K->b[z]] : -1; at[z] = (*n)++; }
    return at[K->root];
}
int spell(const Bag *B, int i, int *op, int *a, int *b, int most, int *root) { int n = 0; *root = spell_(B, i, op, a, b, most, &n); return *root < 0 ? -1 : n; }

/* a node's value with other leaves */
static void with_leaves(const Bag *B, int i, const double leaf[9][N], double *out) {
    const Node *q = &B->node[i]; double v[3][N]; const double *kid[3] = {v[0], v[1], v[2]}; for (int k = 0; k < B->arity[q->sym]; k++) with_leaves(B, q->kid[k], leaf, v[k]);
    if (q->sym <= PPI) { memcpy(out, leaf[q->sym], N * sizeof(double)); return; }
    if (q->sym < NBASE) { apply(q->sym, v[0], v[1], out); return; }
    const Kept *K = &B->kept[q->sym]; double u[24][N]; for (int z = 0; z < K->n; z++) { int o = K->op[z]; if (o < 0) memcpy(u[z], kid[-1 - o], sizeof u[z]); else if (o <= PPI) memcpy(u[z], leaf[o], sizeof u[z]); else apply(o, u[K->a[z]], u[K->b[z]], u[z]); } memcpy(out, u[K->root], N * sizeof(double));
}
/* which programs that run until z stays, stay where F(z) = w and not elsewhere? They are the ones that turn a question round (the level of a balance, and back), whatever way they are written */
void turns_round(const Bag *B, const Program *p, long n, signed char *right) {
    double leaf[9][N]; memcpy(leaf, LEAF, sizeof leaf); for (int r = 0; r < N; r++) leaf[PW][r] = given(r >= N / 2, leaf[PZ][r]);
    for (long k = 0; k < n; k++) { right[k] = 0; if (p[k].way != 2) continue; double a[N]; with_leaves(B, p[k].body, leaf, a); int at = 0, else_ = 0; const double *b = B->val + (long)p[k].body * N;
        for (int r = 0; r < N; r++) { at += fabs(a[r] - leaf[PZ][r]) <= 1e-9 * fabs(leaf[PZ][r]); else_ += fabs(b[r] - LEAF[PZ][r]) <= 1e-9 * fabs(LEAF[PZ][r]); } right[k] = at >= N - 2 && else_ <= 2; }
}
