/* RSI-12: the search, for a law or for what stays the same. It is rsi11/core/seek.c with one addition, the search in pairs.
 *
 * Given a table (variables and one quantity) and a *tongue* (symbols, and what it costs to name each of them in each place), find an
 * expression that gives the quantity from the variables. A symbol is a variable, a number, an operation, or a *concept*: an
 * operation that the system put together itself out of others. The tongue is what the system improves; this
 * file does not change while it lives, and it is the same for every arm of the experiment.
 *
 * The search grows from both ends, cheapest first.
 *   From inside: expressions are made out of variables and numbers, each kept as the list of its values on P rows.
 *   From outside: the quantity is taken apart. If the law is x1 * (...), then what stands in the brackets is the quantity divided by x1,
 *   and that is a list of values too. An operation with one place left open and the others filled is a *shell*.
 * The two ends meet when what is left inside a shell is a straight line in some expression: a * e + b, the two numbers free. Lists that are
 * straight lines in each other are found by a key that does not change under a and b, so a meeting costs one look, however
 * many there are on the other side. What looks like a law on P rows is checked in double precision on all rows.
 *
 * In pairs (`pairs`). Row k and row k + P / 2 of every block of P rows differ in one variable that was changed. Now no law is looked for, but a shell
 * in which the same is left in both rows of every pair: something made of the quantity (once), of the variable and of the other columns that stays the same when the
 * variable changes. The other columns (`words`) hold the quantity itself with the variable held at a place.
 *
 * What is counted. One unit is one elementary operation applied to one list of values, or one look for a meeting. A concept made of
 * four operations costs four units each time it is used, so nothing is gained by hiding work in concepts.
 *
 * Only correctly rounded operations are used on the lists, without contraction, and the order of everything is fixed: the count at
 * which a law is found is the same on every machine.
 */
#include <malloc.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef float f16 __attribute__((vector_size(64), aligned(64)));
typedef int i16 __attribute__((vector_size(64), aligned(64)));
#define NV 2
#define P (16 * NV)                            /* rows used while searching */
typedef struct { f16 v[NV]; } List;

#define MAXS 256                               /* symbols */
#define MAXA 4                                 /* places of a symbol */
#define MAXC 160                               /* largest cost, in half bits */
#define MAXI 14                                /* elementary operations in a concept */
#define MAXD 16                                /* variables and words */

enum { VAR = 0, ONE, TWO, PI, NEG, INV, SQ, SQRT, EXP, LOG, SIN, COS, TANH, ASIN, ADD, SUB, MUL, DIV, WORD, NPRIM };

typedef struct {
    int nsym;                                  /* symbol k < NPRIM is elementary, the others are concepts */
    int arity[MAXS];
    int ni[MAXS];                              /* a concept's operations, in order */
    int op[MAXS][MAXI], a[MAXS][MAXI], b[MAXS][MAXI];   /* arguments: 0..arity-1 the places, then the results so far */
    int cost[MAXS + 1][MAXA][MAXS];            /* cost of naming symbol k in place s of symbol p; row nsym: at the top. 0: never */
    int var_cost;                              /* added for naming a variable */
    int word_cost;                             /* added for naming a word */
    int again;                                 /* added when a variable or a word comes back */
} Tongue;

/* ------------------------------------------------------------------ elementary functions on lists */

static inline f16 vs(float a) { return (f16){a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a}; }
static inline i16 vi(int a) { return (i16){a,a,a,a,a,a,a,a,a,a,a,a,a,a,a,a}; }
static inline f16 sel(i16 m, f16 a, f16 b) { return (f16)((m & (i16)a) | (~m & (i16)b)); }
static inline f16 vabs(f16 a) { return (f16)((i16)a & 0x7fffffff); }
static inline f16 vsqrtf(f16 a) { f16 r; for (int i = 0; i < 16; i++) r[i] = __builtin_sqrtf(a[i]); return r; }
static inline f16 tof(i16 a) { return __builtin_convertvector(a, f16); }
static inline i16 toi(f16 a) { return __builtin_convertvector(a, i16); }
static inline f16 nan16(void) { return (f16)vi(0x7fc00000); }

static f16 vexp(f16 x) {
    i16 big = x > vs(87.0f), low = x < vs(-87.0f);
    f16 y = sel(big | low, vs(0.0f), x), t = y * 1.44269504f;
    i16 n = toi(t + sel(t < vs(0.0f), vs(-0.5f), vs(0.5f))); f16 k = tof(n);
    y = (y - k * 0.693359375f) + k * 2.12194440e-4f;
    f16 p = vs(1.9875691500e-4f);
    p = p * y + 1.3981999507e-3f; p = p * y + 8.3334519073e-3f; p = p * y + 4.1665795894e-2f; p = p * y + 1.6666665459e-1f; p = p * y + 5.0000001201e-1f;
    p = p * y * y + y + 1.0f;
    f16 r = p * (f16)((n + 127) << 23);
    return sel(big, (f16)vi(0x7f800000), sel(low, vs(0.0f), r));
}
static f16 vlog(f16 x) {                       /* not a number for x <= 0 */
    i16 bad = x <= vs(1e-37f);
    f16 y = sel(bad, vs(1.0f), x);
    i16 e = (((i16)y >> 23) & 0xff) - 126; f16 m = (f16)(((i16)y & 0x007fffff) | 0x3f000000);
    i16 small = m < vs(0.707106781186547524f);
    e = e + small; m = sel(small, m + m, m) - 1.0f; f16 k = tof(e), z = m * m;
    f16 q = vs(7.0376836292e-2f);
    q = q * m - 1.1514610310e-1f; q = q * m + 1.1676998740e-1f; q = q * m - 1.2420140846e-1f; q = q * m + 1.4249322787e-1f;
    q = q * m - 1.6668057665e-1f; q = q * m + 2.0000714765e-1f; q = q * m - 2.4999993993e-1f; q = q * m + 3.3333331174e-1f;
    q = q * m * z; q = q + k * -2.12194440e-4f; q = q - 0.5f * z;
    return sel(bad, nan16(), m + q + k * 0.693359375f);
}
static f16 vsincos(f16 x, int cosine) {
    f16 a = vabs(x); i16 far = a > vs(8000.0f); a = sel(far, vs(0.0f), a);
    i16 j = (toi(a * 1.27323954473516f) + 1) & ~1; f16 y = tof(j);
    a = ((a - y * 0.78515625f) - y * 2.4187564849853515625e-4f) - y * 3.77489497744594108e-8f;
    f16 z = a * a;
    f16 c = ((vs(2.443315711809948e-5f) * z - 1.388731625493765e-3f) * z + 4.166664568298827e-2f) * z * z - 0.5f * z + 1.0f;
    f16 s = ((vs(-1.9515295891e-4f) * z + 8.3321608736e-3f) * z - 1.6666654611e-1f) * z * a + a;
    i16 q = (j >> 1) & 3, odd = (q & 1) != 0; f16 r; i16 neg;
    if (cosine) { r = sel(odd, s, c); neg = (q == 1) | (q == 2); }
    else { r = sel(odd, c, s); neg = ((q >= 2) ^ (x < vs(0.0f))); }
    return sel(far, nan16(), sel(neg, -r, r));
}
static f16 vtanhf(f16 x) {
    f16 a = vabs(x), z = x * x;
    f16 p = ((((vs(-5.70498872745e-3f) * z + 2.06390887954e-2f) * z - 5.37397155531e-2f) * z + 1.33314422036e-1f) * z - 3.33332819422e-1f) * z * x + x;
    f16 e = vexp(sel(a > vs(9.0f), vs(9.0f), a) * 2.0f), r = 1.0f - 2.0f / (e + 1.0f);
    return sel(a < vs(0.625f), p, sel(x < vs(0.0f), -r, r));
}
static f16 vasinf(f16 x) {                     /* not a number outside [-1, 1] */
    f16 a = vabs(x); i16 bad = a > vs(1.0f); a = sel(bad, vs(0.0f), a); i16 big = a > vs(0.5f);
    f16 z = sel(big, 0.5f * (1.0f - a), a * a), y = sel(big, vsqrtf(z), a);
    f16 p = ((((vs(4.2163199048e-2f) * z + 2.4181311049e-2f) * z + 4.5470025998e-2f) * z + 7.4953002686e-2f) * z + 1.6666752422e-1f) * z * y + y;
    p = sel(big, 1.5707963267948966192f - (p + p), p);
    return sel(bad, nan16(), sel(x < vs(0.0f), -p, p));
}

static inline void apply(int op, const List *a, const List *b, List *r) {
    #define EACH(e) for (int i = 0; i < NV; i++) { f16 x = a->v[i]; (void)x; r->v[i] = (e); }
    #define EACH2(e) for (int i = 0; i < NV; i++) { f16 x = a->v[i], y = b->v[i]; r->v[i] = (e); }
    switch (op) {
        case ONE: for (int i = 0; i < NV; i++) r->v[i] = vs(1.0f); break;
        case TWO: for (int i = 0; i < NV; i++) r->v[i] = vs(2.0f); break;
        case PI: for (int i = 0; i < NV; i++) r->v[i] = vs(3.14159265358979f); break;
        case NEG: EACH(-x); break;
        case INV: EACH(1.0f / x); break;
        case SQ: EACH(x * x); break;
        case SQRT: EACH(vsqrtf(x)); break;
        case EXP: EACH(vexp(x)); break;
        case LOG: EACH(vlog(x)); break;
        case SIN: EACH(vsincos(x, 0)); break;
        case COS: EACH(vsincos(x, 1)); break;
        case TANH: EACH(vtanhf(x)); break;
        case ASIN: EACH(vasinf(x)); break;
        case ADD: EACH2(x + y); break;
        case SUB: EACH2(x - y); break;
        case MUL: EACH2(x * y); break;
        case DIV: EACH2(x / y); break;
    }
}
static double apply1(int op, double x, double y) {
    switch (op) {
        case ONE: return 1.0; case TWO: return 2.0; case PI: return 3.141592653589793;
        case NEG: return -x; case INV: return 1.0 / x; case SQ: return x * x; case SQRT: return sqrt(x); case EXP: return exp(x); case LOG: return log(x);
        case SIN: return sin(x); case COS: return cos(x); case TANH: return tanh(x); case ASIN: return asin(x);
        case ADD: return x + y; case SUB: return x - y; case MUL: return x * y; case DIV: return x / y;
    }
    return 0.0 / 0.0;
}

/* what stands in the open place of an operation, when the whole is z and the other place holds g */
static inline void undo(int op, int open, const List *z, const List *g, List *r) {
    #define BACK(e) for (int i = 0; i < NV; i++) { f16 x = z->v[i]; r->v[i] = (e); }
    #define BACK2(e) for (int i = 0; i < NV; i++) { f16 x = z->v[i], y = g->v[i]; r->v[i] = (e); }
    switch (op) {
        case NEG: BACK(-x); break;
        case INV: BACK(1.0f / x); break;
        case SQ: BACK(sel(x < vs(0.0f), nan16(), vsqrtf(x))); break;
        case SQRT: BACK(sel(x < vs(0.0f), nan16(), x * x)); break;
        case EXP: BACK(vlog(x)); break;
        case LOG: BACK(vexp(x)); break;
        case SIN: BACK(vasinf(x)); break;
        case COS: BACK(1.5707963267948966f - vasinf(x)); break;
        case TANH: BACK(0.5f * vlog((1.0f + x) / (1.0f - x))); break;
        case ASIN: BACK(sel(vabs(x) > vs(1.5707964f), nan16(), vsincos(x, 0))); break;
        case ADD: BACK2(x - y); break;
        case SUB: if (open == 0) { BACK2(x + y); } else { BACK2(y - x); } break;
        case MUL: BACK2(x / y); break;
        case DIV: if (open == 0) { BACK2(x * y); } else { BACK2(y / x); } break;
    }
}
static double undo1(int op, int open, double z, double g) {
    switch (op) {
        case NEG: return -z; case INV: return 1.0 / z; case SQ: return sqrt(z); case SQRT: return z < 0 ? 0.0 / 0.0 : z * z; case EXP: return log(z); case LOG: return exp(z);
        case SIN: return asin(z); case COS: return acos(z); case TANH: return atanh(z); case ASIN: return fabs(z) > 1.5707963267948966 ? 0.0 / 0.0 : sin(z);
        case ADD: return z - g; case SUB: return open == 0 ? z + g : g - z; case MUL: return z / g; case DIV: return open == 0 ? z * g : g / z;
    }
    return 0.0 / 0.0;
}

typedef float f8 __attribute__((vector_size(32))); typedef float f4 __attribute__((vector_size(16)));
static inline float sum16(f16 a) {             /* halves added to halves: a fixed order, the same everywhere */
    f8 b = __builtin_shufflevector(a, a, 0, 1, 2, 3, 4, 5, 6, 7) + __builtin_shufflevector(a, a, 8, 9, 10, 11, 12, 13, 14, 15);
    f4 c = __builtin_shufflevector(b, b, 0, 1, 2, 3) + __builtin_shufflevector(b, b, 4, 5, 6, 7);
    return (c[0] + c[2]) + (c[1] + c[3]);
}


/* ------------------------------------------------------------------ the search */

typedef struct { uint16_t mask, sym; int kid[MAXA]; } Said;        /* an expression: its symbol and what stands in its places */
typedef struct { uint16_t mask, sym; int open, up; int kid[MAXA]; } Shell;   /* what is left inside: of the shell `up`, by symbol `sym`, place `open` left open */
typedef struct { int from, to; } Group;
typedef struct { int n, room; Group *g; } Groups;
typedef struct { int p, s, c, from, to; } Open;                    /* shells whose open place is place s of p, for c */
typedef struct { uint32_t tag; int at; } Slot;
typedef struct { uint64_t mask; Slot *s; } Book;                   /* keys that do not change under a straight line, to where the list is */

typedef struct {
    const Tongue *L; int rows, d, own, groups; const double *x, *y; const int *group; unsigned full;       /* d columns, the first `own` of them variables */
    uint16_t *covers;                                               /* which variables a set of columns speaks of */
    List var[MAXD];
    List *val; Said *said; int n, cap;                              /* from inside */
    uint64_t *seen; uint64_t hmask;
    Groups (*at)[MAXA][MAXC + 1];                                   /* at[p][s][t]: groups that stand in place s of p for t */
    List *left; Shell *shell; int m, mcap;                          /* from outside; shell 0 is the quantity itself */
    uint64_t *tseen; uint64_t tmask;
    Open *sh; int ns, sroom;
    Book in, out;
    long long used, budget, keep, uin, uout, tried;
    int off[MAXS], dep[MAXS][MAXA];                                 /* dep: which results of a concept hang on its open place */
    double fine;                                                    /* how closely every row has to be met */
    int pairs;                                                      /* look for what stays the same, not for a law */
    int found, answer[400], len; double alpha, beta; long long when; int shell_, inner_;
    List reg[MAXA + MAXI];
} Seek;

static uint64_t scramble(uint64_t k) { k ^= k >> 31; k *= 0x9E3779B97F4A7C15ULL; k ^= k >> 29; k *= 0xBF58476D1CE4E5B9ULL; return k ^ (k >> 32); }

static uint64_t key_of(const List *e) {        /* equal lists give equal keys; lists that differ by rounding mostly do; 0: not usable */
    static const float A[16] = {.71f,-.33f,.92f,.15f,-.84f,.47f,.28f,-.61f,.39f,.77f,-.12f,.55f,-.96f,.21f,.68f,-.44f}, B[16] = {-.27f,.83f,.41f,-.72f,.19f,.64f,-.53f,.88f,.36f,-.91f,.58f,.13f,.74f,-.22f,-.49f,.97f};
    f16 a, b, s = vs(0), t = vs(0), n = vs(0); memcpy(&a, A, 64); memcpy(&b, B, 64);
    for (int i = 0; i < NV; i++) { s += e->v[i] * a; t += e->v[i] * b; n += vabs(e->v[i]); a = a * 0.83f + 0.11f; b = b * 1.09f - 0.07f; }
    float S = sum16(s), Q = sum16(t), N = sum16(n);
    if (!(N < 1e30f)) return 0;
    if (!(N > 1e-30f)) return 1;
    float u = S / N, w = Q / N; union { float f; uint32_t u; } c; c.f = N;
    return scramble(((uint64_t)((c.u + 32) >> 6) << 38) ^ ((uint64_t)(int64_t)(int)floorf(u * 131072.0f + 0.5f) << 19) ^ (uint64_t)(int64_t)(int)floorf(w * 131072.0f + 0.5f)) | 2;
}

/* the direction of a list once its mean is taken off, up to sign, as four numbers. 0: it is constant; -1: not usable */
typedef struct { float q[4]; } Way;
static const float WAY[4][P] = {
 {.31f,-.12f,.22f,.05f,-.28f,.17f,-.09f,.14f,-.21f,.26f,-.03f,.11f,.19f,-.25f,.08f,-.16f,.13f,-.29f,.24f,.02f,-.18f,.07f,.27f,-.11f,-.06f,.20f,-.23f,.09f,.15f,-.04f,-.13f,.10f},
 {-.15f,.27f,.04f,-.19f,.12f,.30f,-.22f,-.08f,.17f,.01f,-.26f,.21f,-.05f,.14f,.24f,-.10f,-.28f,.06f,.18f,-.13f,.23f,-.17f,.03f,.29f,-.20f,-.02f,.11f,.25f,-.07f,.16f,-.24f,.09f},
 {.08f,.19f,-.27f,.13f,.21f,-.06f,.25f,-.16f,-.11f,-.23f,.29f,.02f,.15f,.10f,-.18f,-.26f,.05f,.22f,-.09f,.28f,-.14f,-.20f,.12f,.07f,.24f,-.30f,.17f,-.03f,-.19f,.26f,.01f,-.13f},
 {-.24f,-.07f,.16f,.28f,.03f,-.20f,.11f,.23f,.09f,-.14f,.18f,-.29f,.26f,-.02f,-.17f,.21f,-.10f,.13f,-.25f,-.05f,.30f,.15f,-.22f,.06f,.19f,.12f,-.08f,-.27f,.04f,-.16f,.25f,-.11f}};
static inline f4 sum4(f16 a) {                 /* the sums of the four groups: places 0, 4, 8, 12; 1, 5, ... */
    f8 b = __builtin_shufflevector(a, a, 0, 1, 2, 3, 4, 5, 6, 7) + __builtin_shufflevector(a, a, 8, 9, 10, 11, 12, 13, 14, 15);
    return __builtin_shufflevector(b, b, 0, 1, 2, 3) + __builtin_shufflevector(b, b, 4, 5, 6, 7);
}
static inline f16 four(f4 a) { return __builtin_shufflevector(a, a, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3); }
static int way_of_groups(const List *e, Way *w) {                    /* the same, with every group's mean and size taken off for itself */
    f16 s = vs(0); for (int i = 0; i < NV; i++) s += e->v[i];
    f4 m = sum4(s) * (4.0f / P); for (int g = 0; g < 4; g++) if (!(fabsf(m[g]) < 1e30f)) return -1;
    f16 mm = four(m), q = vs(0), r[4] = {vs(0), vs(0), vs(0), vs(0)};
    for (int i = 0; i < NV; i++) { f16 z = e->v[i] - mm, c; q += z * z; for (int k = 0; k < 4; k++) { memcpy(&c, &WAY[k][16 * i], 64); r[k] += z * c; } }
    f4 n = sum4(q), t[4]; int still = 0;
    for (int g = 0; g < 4; g++) { if (!(n[g] < 1e36f)) return -1; if (!(n[g] > (double)(P / 4) * 1e-11 * m[g] * m[g]) || !(n[g] > 1e-36f)) still++; }
    if (still) return still == 4 ? 0 : -1;
    for (int k = 0; k < 4; k++) t[k] = sum4(r[k]);
    f4 a; for (int g = 0; g < 4; g++) { a[g] = 1.0f / __builtin_sqrtf(n[g]); if (t[0][g] < 0) a[g] = -a[g]; }
    for (int k = 0; k < 4; k++) { f4 z = t[k] * a; w->q[k] = 0.5f * ((z[0] + z[2] * 0.7f) + (z[1] * 1.3f - z[3] * 0.9f)); }
    return 1;
}
static int way_of(const List *e, Way *w) {
    f16 s = vs(0); for (int i = 0; i < NV; i++) s += e->v[i];
    float m = sum16(s) * (1.0f / P); if (!(fabsf(m) < 1e30f)) return -1;
    f16 mm = vs(m), q = vs(0), r[4] = {vs(0), vs(0), vs(0), vs(0)};
    for (int i = 0; i < NV; i++) {
        f16 z = e->v[i] - mm, c; q += z * z;
        for (int k = 0; k < 4; k++) { memcpy(&c, &WAY[k][16 * i], 64); r[k] += z * c; }
    }
    float n = sum16(q);
    if (!(n < 1e36f)) return -1;
    if (!(n > (double)P * 1e-11 * m * m) || !(n > 1e-36f)) return 0;
    n = 1.0f / __builtin_sqrtf(n);
    for (int k = 0; k < 4; k++) w->q[k] = sum16(r[k]) * n;
    if (w->q[0] < 0) for (int k = 0; k < 4; k++) w->q[k] = -w->q[k];
    return 1;
}
#define CELLS 400.0f
static uint64_t cell(const int *c) { return scramble(((uint64_t)(c[0] + 2048) << 48) ^ ((uint64_t)(c[1] + 2048) << 32) ^ ((uint64_t)(c[2] + 2048) << 16) ^ (uint64_t)(c[3] + 2048)); }
static void book(Book *B, const Way *w, int at, unsigned mask) {   /* one of a kind is enough: x, x + 1 and 2 * x go the same way */
    int c[4]; for (int k = 0; k < 4; k++) c[k] = (int)floorf(w->q[k] * CELLS);
    uint64_t h = cell(c), i = h & B->mask; uint32_t tag = (uint32_t)(h >> 32) ^ mask;
    for (; B->s[i].at >= 0; i = (i + 1) & B->mask) if (B->s[i].tag == tag) return;
    B->s[i] = (Slot){tag, at};
}

/* ---- values in double precision, for the proof */

static double worth(const Seek *S, int sym, const int *kid, const double *row);
static double said1(const Seek *S, int e, const double *row) { return worth(S, S->said[e].sym, S->said[e].kid, row); }
static double combine1(const Tongue *L, int sym, double *r) {      /* r: the places; room for the results behind them */
    int k = L->arity[sym];
    if (sym < NPRIM) return apply1(sym, k > 0 ? r[0] : 0, k > 1 ? r[1] : 0);
    for (int i = 0; i < L->ni[sym]; i++) r[k + i] = apply1(L->op[sym][i], r[L->a[sym][i]], r[L->b[sym][i]]);
    return r[k + L->ni[sym] - 1];
}
static double worth(const Seek *S, int sym, const int *kid, const double *row) {
    if (sym == VAR || sym == WORD) return row[kid[0]];
    double r[MAXA + MAXI]; for (int s = 0; s < S->L->arity[sym]; s++) r[s] = said1(S, kid[s], row);
    return combine1(S->L, sym, r);
}
static double undo_all1(const Seek *S, int sym, int open, double z, double *r) {     /* r: the places, the open one ignored */
    const Tongue *L = S->L; int k = L->arity[sym];
    if (sym < NPRIM) return undo1(sym, open, z, k > 1 ? r[1 - open] : 0);
    int dep = S->dep[sym][open], n = L->ni[sym];
    for (int i = 0; i < n; i++) if (!(dep >> (k + i) & 1)) r[k + i] = apply1(L->op[sym][i], r[L->a[sym][i]], r[L->b[sym][i]]);
    int at = k + n - 1;
    while (at >= k) { int o = L->op[sym][at - k], a = L->a[sym][at - k], b = L->b[sym][at - k], two = o >= ADD, side = !two || (dep >> a & 1) ? 0 : 1;
        z = undo1(o, side, z, two ? r[side ? a : b] : 0); at = side ? b : a; }
    return z;
}
static double left1(const Seek *S, int t, const double *row, double y) {             /* what is left inside shell t */
    if (t == 0) return y;
    const Shell *q = &S->shell[t]; double z = left1(S, q->up, row, y), r[MAXA + MAXI];
    for (int s = 0; s < S->L->arity[q->sym]; s++) r[s] = s == q->open ? 0 : said1(S, q->kid[s], row);
    return undo_all1(S, q->sym, q->open, z, r);
}
static double wrap1(const Seek *S, int t, const double *row, double e) {             /* the quantity, when e stands inside shell t */
    while (t) { const Shell *q = &S->shell[t]; double r[MAXA + MAXI]; for (int s = 0; s < S->L->arity[q->sym]; s++) r[s] = s == q->open ? e : said1(S, q->kid[s], row); e = combine1(S->L, q->sym, r); t = q->up; }
    return e;
}

static int spell(const Seek *S, int e, int *out, int n) {          /* symbols in reading order; a column is -1 - its number */
    if (n > 380) return n;
    const Said *q = &S->said[e];
    if (q->sym == VAR || q->sym == WORD) { out[n++] = -1 - q->kid[0]; return n; }
    out[n++] = q->sym; for (int s = 0; s < S->L->arity[q->sym]; s++) n = spell(S, q->kid[s], out, n);
    return n;
}
#define A_LINE (-100)                          /* a * (what follows) + b */
#define A_NUMBER (-101)                        /* b */
static void spell_law(Seek *S, int t, int sym, const int *kid) {
    int way[64], n = 0; for (int u = t; u && n < 64; u = S->shell[u].up) way[n++] = u;
    int *out = S->answer, len = 0;
    /* walk inwards; what stands to the right of the open place is written when the inside is done */
    int stack[256], sp = 0;                    /* >= 0: an expression to spell; -1: go one shell further in */
    stack[sp++] = -1;
    while (sp) {
        int e = stack[--sp];
        if (e >= 0) { len = spell(S, e, out, len); continue; }
        if (n > 0) {
            const Shell *q = &S->shell[way[--n]]; out[len++] = q->sym;
            for (int s = S->L->arity[q->sym] - 1; s >= 0; s--) stack[sp++] = s == q->open ? -1 : q->kid[s];
        } else if (sym < 0) out[len++] = A_NUMBER;
        else { out[len++] = A_LINE; if (sym == VAR || sym == WORD) out[len++] = -1 - kid[0]; else { out[len++] = sym; for (int s = 0; s < S->L->arity[sym]; s++) len = spell(S, kid[s], out, len); } }
    }
    S->len = len;
}

/* the full check: does the law, with this inside this shell, give the quantity on every row? sym < 0: a number stands inside */
static int proven(Seek *S, int t, int sym, const int *kid) {
    int n = S->rows, ok = 1; double *e = malloc(2 * n * sizeof(double)), *z = e + n, size = 0;
    for (int i = 0; i < n && ok; i++) {
        const double *row = S->x + i * S->d;
        e[i] = sym < 0 ? 0 : worth(S, sym, kid, row); z[i] = left1(S, t, row, S->y[i]); size += fabs(S->y[i]);
        if (!isfinite(e[i]) || !isfinite(z[i])) ok = 0;
    }
    size /= n;
    for (int g = 0; g < (S->groups ? S->groups : 1) && ok; g++) {
        double me = 0, mz = 0, see = 0, sez = 0, al = 0, be; int m = 0;
        #define MINE(i) (!S->groups || S->group[i] == g)
        for (int i = 0; i < n; i++) if (MINE(i)) { me += e[i]; mz += z[i]; m++; }
        if (m < 3) { ok = 0; break; }
        me /= m; mz /= m; be = mz;
        if (sym >= 0) { for (int i = 0; i < n; i++) if (MINE(i)) { see += (e[i] - me) * (e[i] - me); sez += (e[i] - me) * (z[i] - mz); } al = see > 0 ? sez / see : 0; be = mz - al * me; if (!(see > 0) || al == 0) ok = 0; }
        for (int i = 0; i < n && ok; i++) if (MINE(i)) if (!(fabs(wrap1(S, t, S->x + i * S->d, al * e[i] + be) - S->y[i]) <= S->fine * fabs(S->y[i]) + S->fine * 1e-3 * size)) ok = 0;
        S->alpha = al; S->beta = be;
    }
    free(e);
    if (ok) { S->found = 1; S->when = S->used; S->shell_ = t; spell_law(S, t, sym, kid); }
    return ok;
}

static int parallel_groups(const List *a, const List *b) {
    f16 s = vs(0), t = vs(0), u = vs(0), v = vs(0), w = vs(0);
    for (int i = 0; i < NV; i++) { s += a->v[i]; t += b->v[i]; }
    f16 ma = four(sum4(s) * (4.0f / P)), mb = four(sum4(t) * (4.0f / P));
    for (int i = 0; i < NV; i++) { f16 p = a->v[i] - ma, q = b->v[i] - mb; u += p * p; v += q * q; w += p * q; }
    f4 p = sum4(u), q = sum4(v), r = sum4(w);
    for (int g = 0; g < 4; g++) if (!((double)r[g] * r[g] > (1.0 - 1e-6) * (double)p[g] * q[g])) return 0;
    return 1;
}
static inline int parallel(const List *a, const List *b) {         /* one list a straight line in the other, to single precision? */
    f16 s = vs(0), t = vs(0), u = vs(0), v = vs(0), w = vs(0);
    for (int i = 0; i < NV; i++) { s += a->v[i]; t += b->v[i]; }
    f16 ma = vs(sum16(s) * (1.0f / P)), mb = vs(sum16(t) * (1.0f / P));
    for (int i = 0; i < NV; i++) { f16 p = a->v[i] - ma, q = b->v[i] - mb; u += p * p; v += q * q; w += p * q; }
    double p = sum16(u), q = sum16(v), r = sum16(w);
    return r * r > (1.0 - 1e-6) * p * q;
}
/* who on the other side goes the same way? `inside`: the list is an expression and meets shells, or the other way round */
static int meet(Seek *S, const Way *w, const List *me, unsigned mask, int inside, int sym, const int *kid, int t) {
    const Book *B = inside ? &S->out : &S->in;
    int c[4], alt[4], na = 0; for (int k = 0; k < 4; k++) { float q = w->q[k] * CELLS, f = floorf(q); c[k] = (int)f; f = q - f; if (f < 0.02f || f > 0.98f) alt[na++] = f < 0.5f ? k : k + 8; }
    if (na > 2) na = 2;
    for (int z = 0; z < 1 << na; z++) {
        int e[4]; memcpy(e, c, sizeof e); for (int j = 0; j < na; j++) if (z >> j & 1) e[alt[j] & 7] += alt[j] & 8 ? 1 : -1;
        uint64_t h = cell(e), i = h & B->mask; uint32_t tag = (uint32_t)(h >> 32);
        for (; B->s[i].at >= 0; i = (i + 1) & B->mask) {
            int o = B->s[i].at; unsigned m = inside ? S->shell[o].mask : S->said[o].mask;
            if (B->s[i].tag != (tag ^ m) || S->covers[m | mask] != S->full) continue;
            if (!(S->groups ? parallel_groups(me, inside ? &S->left[o] : &S->val[o]) : parallel(me, inside ? &S->left[o] : &S->val[o]))) continue;
            if (inside ? proven(S, o, sym, kid) : proven(S, t, S->said[o].sym, S->said[o].kid)) return 1;
        }
    }
    return 0;
}

static void file_group(Seek *S, int r, int c, int from, int to) {
    if (to <= from) return;
    const Tongue *L = S->L;
    for (int p = 0; p < L->nsym; p++) for (int s = 0; s < L->arity[p]; s++) {
        int w = L->cost[p][s][r]; if (w <= 0 || w + c > MAXC) continue;
        Groups *G = &S->at[p][s][w + c];
        if (G->n == G->room) { G->room = G->room ? 2 * G->room : 4; G->g = realloc(G->g, G->room * sizeof(Group)); }
        G->g[G->n++] = (Group){from, to};
    }
}

/* the two rows of every pair hold the same (to single precision) */
static inline int still(const List *r) {
    f16 a = r->v[0], b = r->v[1], d = vabs(a - b) - (vabs(a) + vabs(b)) * 2e-4f; i16 no = ~(d <= vs(0.0f));
    for (int i = 0; i < 16; i++) if (no[i]) return 0;
    return 1;
}
/* what is left inside the shell in one row of a pair gives the quantity in the other, on every pair, both ways: rows come in blocks of P, and row k of a block goes
   with row k + P / 2 */
static int unchanged(Seek *S, int t) {
    for (int b = 0; b + P <= S->rows; b += P) for (int k = 0; k < P; k++) {
        const double *me = S->x + (b + k) * S->d, *it = S->x + (b + (k + P / 2) % P) * S->d; double y = S->y[b + k], u = S->y[b + (k + P / 2) % P];
        double v = wrap1(S, t, it, left1(S, t, me, y));
        if (!(fabs(v - u) <= S->fine * (fabs(u) + 1e-3 * fabs(y)))) return 0;
    }
    S->found = 1; S->when = S->used; S->shell_ = t; spell_law(S, t, -1, 0);
    return 1;
}

/* one more expression from inside */
static int say(Seek *S, int sym, int k, const int *kid, unsigned mask) {
    const Tongue *L = S->L; List one; const List *r;
    if (sym == VAR || sym == WORD) { r = &S->var[kid[0]]; S->used++; }
    else if (sym < NPRIM) { apply(sym, k > 0 ? &S->val[kid[0]] : 0, k > 1 ? &S->val[kid[1]] : 0, &one); r = &one; S->used++; }
    else {
        const List *arg[MAXA + MAXI]; int ni = L->ni[sym];
        for (int s = 0; s < k; s++) arg[s] = &S->val[kid[s]];
        for (int i = 0; i < ni; i++) { apply(L->op[sym][i], arg[L->a[sym][i]], arg[L->b[sym][i]], &S->reg[i]); arg[k + i] = &S->reg[i]; }
        r = arg[k + ni - 1]; S->used += ni;
    }
    S->tried++;
    uint64_t h = 0, i = 0; int store = S->n < S->cap && S->used < S->keep;
    if (store) {
        if (!(h = key_of(r))) return S->used >= S->budget;
        i = h & S->hmask; while (S->seen[i]) { if (S->seen[i] == h) return S->used >= S->budget; i = (i + 1) & S->hmask; }
    }
    Way w; int ok = 0;
    if (!S->pairs) { ok = S->groups ? way_of_groups(r, &w) : way_of(r, &w); if (ok < 0) return S->used >= S->budget; }
    if (ok) { S->used++; if (meet(S, &w, r, mask, 1, sym, kid, 0)) return 1; }
    if (store) {
        S->seen[i] = h; S->val[S->n] = *r;
        Said *q = &S->said[S->n]; q->mask = (uint16_t)mask; q->sym = (uint16_t)sym; for (int s = 0; s < MAXA; s++) q->kid[s] = s < k || sym == VAR || sym == WORD ? kid[s] : 0;
        if (ok) book(&S->in, &w, S->n, mask);
        S->n++;
    }
    return S->used >= S->budget;
}

/* one more shell: symbol `sym` around what is left inside shell `up`, place `open` left open, the others filled with `kid` */
static int peel(Seek *S, int up, int sym, int open, const int *kid, unsigned mask) {
    const Tongue *L = S->L; int k = L->arity[sym]; List r, z = S->left[up];
    if (sym < NPRIM) { undo(sym, open, &z, k > 1 ? &S->val[kid[1 - open]] : 0, &r); S->used++; }
    else {
        const List *arg[MAXA + MAXI]; int n = L->ni[sym], dep = S->dep[sym][open];
        for (int s = 0; s < k; s++) arg[s] = s == open ? 0 : &S->val[kid[s]];
        for (int i = 0; i < n; i++) if (!(dep >> (k + i) & 1)) { apply(L->op[sym][i], arg[L->a[sym][i]], arg[L->b[sym][i]], &S->reg[i]); arg[k + i] = &S->reg[i]; }
        int at = k + n - 1;
        while (at >= k) { int o = L->op[sym][at - k], a = L->a[sym][at - k], b = L->b[sym][at - k], two = o >= ADD, side = !two || (dep >> a & 1) ? 0 : 1;
            undo(o, side, &z, two ? arg[side ? a : b] : 0, &r); z = r; at = side ? b : a; }
        S->used += n;
    }
    S->tried++;
    uint64_t h = key_of(&r), i; if (!h) return S->used >= S->budget;
    i = h & S->tmask; while (S->tseen[i]) { if (S->tseen[i] == h) return S->used >= S->budget; i = (i + 1) & S->tmask; }
    Way w; int ok = 1;
    if (!S->pairs) { ok = S->groups ? way_of_groups(&r, &w) : way_of(&r, &w); if (ok < 0) return S->used >= S->budget; }
    int t = S->m;                                                   /* written first, since a proof reads it */
    S->left[t] = r; Shell *q = &S->shell[t]; q->mask = (uint16_t)mask; q->sym = (uint16_t)sym; q->open = open; q->up = up; for (int s = 0; s < MAXA; s++) q->kid[s] = s < k && s != open ? kid[s] : 0;
    if (S->pairs) {
        if (still(&r) && unchanged(S, t)) return 1;
        if (S->m < S->mcap) { S->tseen[i] = h; S->m++; }
        return S->used >= S->budget;
    }
    if (ok == 0) { if (S->covers[mask] == S->full && proven(S, t, -1, 0)) return 1; return S->used >= S->budget; }
    S->used++; if (meet(S, &w, &r, mask, 0, 0, 0, t)) return 1;
    if (S->m < S->mcap) { S->tseen[i] = h; book(&S->out, &w, t, mask); S->m++; }
    return S->used >= S->budget;
}

static int bits(unsigned m) { return __builtin_popcount(m); }

/* every way to fill the places of p from place `s` on, for `rest` in all; `skip`: a place left open (-1: none). Calls say or peel. */
static int fill(Seek *S, int p, int s, int skip, int rest, int zs, unsigned mask, int *kid, int up, int first) {
    const Tongue *L = S->L; int k = L->arity[p], ag = L->again;
    if (s == skip) s++;
    if (s >= k) return rest == 0 && zs == 0 ? (skip < 0 ? say(S, p, k, kid, mask) : peel(S, up, p, skip, kid, mask)) : 0;
    int last = s + 1 >= k || (s + 1 == skip && s + 2 >= k), twin = skip < 0 && (p == ADD || p == MUL);
    for (int t = last ? rest : 1; t <= rest; t++) {
        if (t < 1 || (twin && s == 0 && t > rest - t)) break;
        Groups *G = &S->at[p][s][t];
        for (int i = 0; i < G->n; i++) for (int a = G->g[i].from; a < G->g[i].to; a++) {
            unsigned m = S->said[a].mask; int z = ag ? bits(mask & m) : 0;
            if (z > zs || (last && ag && z != zs)) continue;
            if (twin && s == 1 && rest == first && a < kid[0]) continue;      /* a + b and b + a are one expression */
            kid[s] = a;
            if (last ? (skip < 0 ? say(S, p, k, kid, mask | m) : peel(S, up, p, skip, kid, mask | m)) : fill(S, p, s + 1, skip, rest - t, zs - z, mask | m, kid, up, t)) return 1;
        }
    }
    return 0;
}

/* from inside: every expression with root p whose places cost c together */
static int make(Seek *S, int p, int c) {
    int kid[MAXA] = {0}, from = S->n, ag = S->L->again, most = ag ? (S->L->arity[p] - 1) * S->d : 0;
    int stop = 0;
    for (int z = 0; z <= most && c - z * ag >= S->L->arity[p] && !stop; z++) stop = fill(S, p, 0, -1, c - z * ag, z, 0, kid, 0, 0);
    file_group(S, p, c, from, S->n);
    return stop;
}
/* from outside: every shell that costs t */
static int shells(Seek *S, int t) {
    const Tongue *L = S->L; int ag = L->again, kid[MAXA] = {0}, before = S->ns;
    for (int r = 0; r < L->nsym; r++) for (int i = 0; i < L->arity[r]; i++) {
        if (i == 1 && (r == ADD || r == MUL)) continue;             /* the same shell as with place 0 open */
        int from = S->m, stop = 0;
        for (int l = 0; l < before && !stop; l++) {                 /* inside of which shells: those whose open place is place s of p, for c */
            Open g = S->sh[l]; int w = L->cost[g.p][g.s][r], rest = t - g.c - w;
            if (w <= 0 || rest < 0) continue;
            if (L->arity[r] == 1) { if (rest == 0) for (int u = g.from; u < g.to && !stop; u++) stop = peel(S, u, r, 0, kid, S->shell[u].mask); continue; }
            int most = ag ? (L->arity[r] - 1) * S->d : 0;
            for (int z = 0; z <= most && rest - z * ag >= L->arity[r] - 1 && !stop; z++) {
                if (L->arity[r] == 2 && !S->at[r][1 - i][rest - z * ag].n) continue;
                for (int u = g.from; u < g.to && !stop; u++) stop = fill(S, r, 0, i, rest - z * ag, z, S->shell[u].mask, kid, u, 0);
            }
        }
        if (S->m > from) {
            if (S->ns == S->sroom) { S->sroom *= 2; S->sh = realloc(S->sh, S->sroom * sizeof(Open)); }
            S->sh[S->ns++] = (Open){r, i, t, from, S->m};
        }
        if (stop) return 1;
    }
    return 0;
}

/* the first `own` columns are variables, the others words; `about[j]`: the set of variables that word j speaks of. `groups`: 0, or how many groups
   the rows are in; `group[i]`: which one row i is in, with group[i] = i % 4 on the first P rows */
int seek(const Tongue *L, int rows, int own, int words, const int *about, const double *x, const double *y, int groups, const int *group, int pairs, double fine, long long budget, int cap, int mcap, double share,
         long long *when, int *answer, int *len, double *line, int *level, long long *stats) {
    int d = own + words;
    if (rows < P || d > MAXD || own < 1 || words < 0) return -1;
    Seek *S; if (posix_memalign((void **)&S, 64, sizeof(Seek))) return -1;
    memset(S, 0, sizeof(Seek)); S->L = L; S->rows = rows; S->d = d; S->x = x; S->y = y; S->full = (1u << own) - 1; S->own = own; S->groups = groups; S->group = group; S->pairs = pairs; S->fine = fine;
    S->covers = malloc(sizeof(uint16_t) << d); S->covers[0] = 0;
    for (int j = 0; j < d; j++) for (unsigned m = 0; m < 1u << j; m++) S->covers[m | 1u << j] = (uint16_t)(S->covers[m] | (j < own ? 1u << j : (unsigned)about[j - own]));
    S->budget = budget; S->cap = cap; S->mcap = mcap; S->keep = (long long)((double)budget * share);
    for (int j = 0; j < d; j++) for (int i = 0; i < P; i++) S->var[j].v[i / 16][i % 16] = (float)x[i * d + j];
    uint64_t h = 1; while (h < (uint64_t)cap * 2) h <<= 1; S->hmask = S->in.mask = h - 1; S->seen = calloc(h, 8); S->in.s = malloc(h * sizeof(Slot));
    for (uint64_t i = 0; i < h; i++) S->in.s[i].at = -1;
    h = 1; while (h < (uint64_t)mcap * 2) h <<= 1; S->tmask = S->out.mask = h - 1; S->tseen = calloc(h, 8); S->out.s = malloc(h * sizeof(Slot));
    for (uint64_t i = 0; i < h; i++) S->out.s[i].at = -1;
    S->said = malloc((size_t)cap * sizeof(Said)); S->shell = malloc(((size_t)mcap + 1) * sizeof(Shell));
    if (posix_memalign((void **)&S->val, 64, (size_t)cap * sizeof(List)) || posix_memalign((void **)&S->left, 64, ((size_t)mcap + 1) * sizeof(List))) return -1;
    S->at = calloc(L->nsym, sizeof *S->at); S->sroom = 256; S->sh = malloc(S->sroom * sizeof(Open));
    int stop = 0;

    for (int r = NPRIM; r < L->nsym; r++) for (int i = 0; i < L->arity[r]; i++) {
        int k = L->arity[r], m = 1 << i; for (int j = 0; j < L->ni[r]; j++) if ((L->op[r][j] >= NEG && (m >> L->a[r][j] & 1)) || (L->op[r][j] >= ADD && (m >> L->b[r][j] & 1))) m |= 1 << (k + j);
        S->dep[r][i] = m;
    }
    /* off[r]: the cheapest place there is for an expression with root r */
    for (int r = 0; r < L->nsym; r++) { S->off[r] = 100000; for (int p = 0; p <= L->nsym; p++) for (int s = 0; s < (p == L->nsym ? 1 : L->arity[p]); s++) if (L->cost[p][s][r] > 0 && L->cost[p][s][r] < S->off[r]) S->off[r] = L->cost[p][s][r]; }

    /* shell 0: nothing taken off yet */
    for (int i = 0; i < P; i++) S->left[0].v[i / 16][i % 16] = (float)y[i];
    S->shell[0] = (Shell){0, 0, 0, 0, {0}}; S->m = 1; S->ns = 1; S->sh[0] = (Open){L->nsym, 0, 0, 0, 1};
    Way w; if (!pairs && (S->groups ? way_of_groups(&S->left[0], &w) : way_of(&S->left[0], &w)) == 1) book(&S->out, &w, 0, 0);

    int ti = 0, to = 0;                                              /* how far each end has come */
    while (!stop && ti < MAXC) {
        if (to < ti && S->uout <= S->uin) {
            long long u = S->used; to++; stop = shells(S, to); S->uout += S->used - u; continue;
        }
        ti++; long long u = S->used;
        for (int c = 0; c <= ti && !stop; c++) for (int r = 0; r < L->nsym && !stop; r++) if (ti - S->off[r] == c) {
            if (L->arity[r]) { stop = make(S, r, c); continue; }
            if (c != (r == VAR ? L->var_cost : r == WORD ? L->word_cost : 0)) continue;
            int from = S->n, kid[MAXA] = {0};
            if (r == VAR || r == WORD) for (int j = r == VAR ? 0 : own; j < (r == VAR ? own : d) && !stop; j++) { kid[0] = j; stop = say(S, r, 0, kid, 1u << j); }
            else stop = say(S, r, 0, kid, 0);
            file_group(S, r, c, from, S->n);
        }
        S->uin += S->used - u;
    }
    *when = S->found ? S->when : S->used; *len = S->len; memcpy(answer, S->answer, S->len * sizeof(int)); line[0] = S->alpha; line[1] = S->beta; level[0] = ti; level[1] = to;
    if (stats) { stats[0] = S->used; stats[1] = S->tried; stats[2] = S->n; stats[3] = S->m; stats[4] = S->uin; stats[5] = S->uout; }
    int found = S->found;
    for (int p = 0; p < L->nsym; p++) for (int s = 0; s < MAXA; s++) for (int t = 0; t <= MAXC; t++) free(S->at[p][s][t].g);
    free(S->covers); free(S->at); free(S->sh); free(S->seen); free(S->tseen); free(S->in.s); free(S->out.s); free(S->said); free(S->shell); free(S->val); free(S->left); free(S);
    return found;
}

/* memory that was given back is kept for the next search: most searches are short, and fetching fresh pages would take longer than they do */
__attribute__((constructor)) static void keep(void) { mallopt(M_MMAP_THRESHOLD, 1 << 30); mallopt(M_TRIM_THRESHOLD, 1 << 30); }

long long seek_sizeof(int k) { return k == 0 ? (long long)sizeof(Tongue) : k == 1 ? MAXS : k == 2 ? MAXA : k == 3 ? MAXC : k == 4 ? MAXI : k == 5 ? NPRIM : k == 6 ? MAXD : k == 7 ? P : -1; }
/* for the tests: one operation on one list, and its undoing */
void seek_apply(int op, const float *a, const float *b, float *r) { List A, B, R; memcpy(&A, a, sizeof A); memcpy(&B, b, sizeof B); apply(op, &A, &B, &R); memcpy(r, &R, sizeof R); }
void seek_undo(int op, int open, const float *z, const float *g, float *r) { List A, B, R; memcpy(&A, z, sizeof A); memcpy(&B, g, sizeof B); undo(op, open, &A, &B, &R); memcpy(r, &R, sizeof R); }
