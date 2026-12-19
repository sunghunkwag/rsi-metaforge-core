/* srs.c: the core of RSI-7, a search rule that searches for its own successor.
 *
 * One interface for every problem: a black box f: R^d -> R (lower is better), an initial guess x0
 * and a typical scale sigma0. A search rule proposes N points per generation (ask), is told their
 * values (tell) and keeps a mean it would recommend.
 *
 * Kinds of rule
 *   0 LEARNED  a rule whose recombination weights and per-coordinate step sizes are computed by two
 *              small networks from scale-free features (ranks and z-scores of the values, paths of
 *              the mean and of the spread at three time scales, a clock, the success rate, the
 *              problem's size and the budget); its parameter vector theta (SRS_P numbers)
 *              is the modifiable surface, and the rule can be run on the problem "find a better
 *              theta", which is how it searches for its successor
 *   1 SEPCMA   separable CMA-ES (Ros and Hansen 2008)
 *   2 SNES     separable natural evolution strategy (Schaul et al. 2011)
 *   3 OPENAI   OpenAI-ES (Salimans et al. 2017): antithetic pairs, centred ranks, Adam, fixed sigma
 *   4 HILL     (1+lambda) hill climber with the one-fifth rule
 *   5 LEARNED2 the learned rule in an extended frame (SRS_P + SRS_PX numbers): beside every
 *              coordinate's own step size it samples along one more direction, the direction its
 *              mean has been moving in (the slow path), with a gain exp(u0 + u1 log s), where s is
 *              the squared length of that path over what it would be if the moves were unrelated.
 *              A structural proposal (rsi7/PLAN_S1.md); the idea is the rank-one update of CMA-ES.
 *
 * Analytic problem families live here too, so that a rule can be scored on thousands of problems a
 * second. Every family has its optimum value 0 at a location drawn from the problem's seed; a run
 * is scored by log10( f(recommended mean) / f(x0) ) with the noise-free f.
 *
 * Built without -march=native and without contraction of floating-point expressions, so that a
 * run depends on its arguments only, not on the number of threads.
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#include <omp.h>
#endif

#define SRS_NH 8                 /* hidden units of each network */
#define SRS_NFW 3                /* features of a population member */
#define SRS_NFL 13               /* features of a coordinate: 6 paths; shared: 3 clock, 1 success, 3 size and budget */
#define SRS_PW (SRS_NFW * SRS_NH + SRS_NH + SRS_NH + 1)
#define SRS_PL (SRS_NFL * SRS_NH + SRS_NH + SRS_NH * 2 + 2)
#define SRS_P (SRS_PW + SRS_PL)
#define SRS_PX 2                 /* numbers the extended frame adds (the gain of the path direction) */

enum { K_LEARNED = 0, K_SEPCMA = 1, K_SNES = 2, K_OPENAI = 3, K_HILL = 4, K_LEARNED2 = 5 };
#define IS_LEARNED(k) ((k) == K_LEARNED || (k) == K_LEARNED2)

/* ------------------------------------------------------------------ random numbers */

#define NOISE_BITS 22
#define NOISE_SIZE ((size_t)1 << NOISE_BITS)
static double *NOISE = NULL;

static inline uint64_t splitmix64(uint64_t *x) {
    uint64_t z = (*x += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}
static inline double u01(uint64_t *s) { return (double)(splitmix64(s) >> 11) * (1.0 / 9007199254740992.0); }
static inline double gauss(uint64_t *s) {
    double u1 = u01(s), u2 = u01(s);
    if (u1 < 1e-300) u1 = 1e-300;
    return sqrt(-2.0 * log(u1)) * cos(6.283185307179586 * u2);
}

/* A fixed table of standard normal numbers; every generation of every run reads one block of it. */
void srs_init_noise(void) {
    if (NOISE) return;
    double *t = (double *)malloc(sizeof(double) * NOISE_SIZE);
    uint64_t s = 20261219ULL;
    for (size_t i = 0; i < NOISE_SIZE; i++) t[i] = gauss(&s);
    NOISE = t;
}

int srs_num_params(void) { return SRS_P; }
int srs_num_params_ext(void) { return SRS_P + SRS_PX; }

static inline double softsign(double x) { return x / (1.0 + fabs(x)); }
static inline double sigm(double x) {
    if (x > 30.0) return 1.0;
    if (x < -30.0) return 0.0;
    return 1.0 / (1.0 + exp(-x));
}

/* ------------------------------------------------------------------ analytic problem families */

typedef struct {
    int fam, d, rot, npk;
    double *xs, *lam, *u1, *u2, *y, *pk_c, *pk_w, *pk_l;
    double beta, f0;
} Task;

static void householder(double *y, const double *u, int d) {
    double s = 0.0;
    for (int i = 0; i < d; i++) s += u[i] * y[i];
    s *= 2.0;
    for (int i = 0; i < d; i++) y[i] -= s * u[i];
}

static double task_true(Task *T, const double *x) {
    int d = T->d;
    double *y = T->y;
    const double *lam = T->lam;
    for (int i = 0; i < d; i++) y[i] = x[i] - T->xs[i];
    if (T->rot) { householder(y, T->u1, d); householder(y, T->u2, d); }
    double s = 0.0, a, b, p;
    switch (T->fam) {
    case 0: /* sphere */
        for (int i = 0; i < d; i++) s += y[i] * y[i];
        return s;
    case 1: case 2: case 8: /* ellipsoid; rotated ellipsoid; ellipsoid seen through noise */
        for (int i = 0; i < d; i++) { a = lam[i] * y[i]; s += a * a; }
        return s;
    case 3: /* Rosenbrock, optimum moved to y = 0 */
        if (d < 2) return y[0] * y[0];
        for (int i = 0; i + 1 < d; i++) {
            a = y[i] + 1.0; b = y[i + 1] + 1.0;
            s += 100.0 * (a * a - b) * (a * a - b) + (a - 1.0) * (a - 1.0);
        }
        return s;
    case 4: /* Rastrigin */
        for (int i = 0; i < d; i++) s += y[i] * y[i] - 10.0 * cos(6.283185307179586 * y[i]) + 10.0;
        return s;
    case 5: /* Ackley */
        a = 0.0; b = 0.0;
        for (int i = 0; i < d; i++) { a += y[i] * y[i]; b += cos(6.283185307179586 * y[i]); }
        s = -20.0 * exp(-0.2 * sqrt(a / d)) - exp(b / d) + 20.0 + 2.718281828459045;
        return s < 0.0 ? 0.0 : s;
    case 6: /* Griewank */
        a = 0.0; p = 1.0;
        for (int i = 0; i < d; i++) { b = 20.0 * y[i]; a += b * b; p *= cos(b / sqrt((double)(i + 1))); }
        s = a / 4000.0 - p + 1.0;
        return s < 0.0 ? 0.0 : s;
    case 7: /* step ellipsoid: plateaus */
        for (int i = 0; i < d; i++) {
            a = lam[i] * y[i];
            b = fabs(a) > 0.5 ? floor(a + 0.5) : floor(10.0 * a + 0.5) / 10.0;
            s += b * b;
        }
        a = fabs(y[0]) * 1e-4;
        return 0.1 * (s > a ? s : a);
    case 9: /* different powers */
        for (int i = 0; i < d; i++) s += pow(fabs(y[i]), 2.0 + 4.0 * lam[i]);
        return s;
    case 10: /* sharp ridge */
        for (int i = 1; i < d; i++) s += y[i] * y[i];
        return y[0] * y[0] + 100.0 * sqrt(s);
    case 20: /* bent cigar */
        for (int i = 1; i < d; i++) s += y[i] * y[i];
        return y[0] * y[0] + 1e6 * s;
    case 21: /* discus */
        for (int i = 1; i < d; i++) s += y[i] * y[i];
        return 1e6 * y[0] * y[0] + s;
    case 22: /* Schaffer F7 */
        if (d < 2) return y[0] * y[0];
        for (int i = 0; i + 1 < d; i++) {
            a = lam[i] * y[i]; b = lam[i + 1] * y[i + 1];
            p = sqrt(a * a + b * b);
            b = sin(50.0 * pow(p, 0.2));
            s += sqrt(p) * (1.0 + b * b);
        }
        s /= (double)(d - 1);
        return s * s;
    case 23: /* Weierstrass */
        for (int i = 0; i < d; i++) {
            double ak = 1.0, bk = 1.0;
            for (int k = 0; k < 12; k++) {
                s += ak * (cos(6.283185307179586 * bk * (0.1 * y[i] + 0.5)) - cos(3.141592653589793 * bk));
                ak *= 0.5; bk *= 3.0;
            }
        }
        return s < 0.0 ? 0.0 : s;
    case 24: /* Levy, optimum moved to y = 0 */
        a = 1.0 + 0.75 * y[0];
        b = sin(3.141592653589793 * a);
        s = b * b;
        for (int i = 0; i + 1 < d; i++) {
            a = 1.0 + 0.75 * y[i];
            b = sin(3.141592653589793 * a + 1.0);
            s += (a - 1.0) * (a - 1.0) * (1.0 + 10.0 * b * b);
        }
        a = 1.0 + 0.75 * y[d - 1];
        b = sin(6.283185307179586 * a);
        s += (a - 1.0) * (a - 1.0) * (1.0 + b * b);
        return s;
    case 25: /* attractive sector */
        for (int i = 0; i < d; i++) {
            a = lam[i] * y[i];
            if (a * T->xs[i] > 0.0) a *= 100.0;
            s += a * a;
        }
        return pow(s, 0.9);
    case 26: /* Gallagher: 21 Gaussian peaks, the highest at xs (not rotated: y = x - xs) */
        a = 0.0;
        for (int k = 0; k < T->npk; k++) {
            const double *c = T->pk_c + (size_t)k * d, *l = T->pk_l + (size_t)k * d;
            b = 0.0;
            for (int i = 0; i < d; i++) { p = x[i] - c[i]; b += l[i] * p * p; }
            b = T->pk_w[k] * exp(-0.5 * b / d);
            if (b > a) a = b;
        }
        return (10.0 - a) * (10.0 - a);
    case 27: /* Zakharov */
        a = 0.0;
        for (int i = 0; i < d; i++) { s += y[i] * y[i]; a += 0.5 * (i + 1) * y[i]; }
        a /= (double)d;
        return s + a * a + a * a * a * a;
    default:
        for (int i = 0; i < d; i++) s += y[i] * y[i];
        return s;
    }
}

static inline double task_obs(Task *T, const double *x, uint64_t *ns) {
    double f = task_true(T, x);
    if (T->fam == 8) f *= exp(T->beta * gauss(ns));
    return f;
}

static void task_free(Task *T) {
    if (!T) return;
    free(T->xs); free(T->lam); free(T->u1); free(T->u2); free(T->y);
    free(T->pk_c); free(T->pk_w); free(T->pk_l);
    free(T);
}

static Task *task_new(int fam, int d, uint64_t tseed) {
    Task *T = (Task *)calloc(1, sizeof(Task));
    uint64_t s = tseed * 0x9E3779B97F4A7C15ULL + (uint64_t)fam * 1000003ULL + (uint64_t)d * 7919ULL;
    T->fam = fam; T->d = d;
    T->xs = (double *)malloc(sizeof(double) * d);
    T->lam = (double *)malloc(sizeof(double) * d);
    T->u1 = (double *)malloc(sizeof(double) * d);
    T->u2 = (double *)malloc(sizeof(double) * d);
    T->y = (double *)malloc(sizeof(double) * d);
    for (int i = 0; i < d; i++) T->xs[i] = 4.0 * u01(&s) - 2.0;
    double n1 = 0.0, n2 = 0.0;
    for (int i = 0; i < d; i++) { T->u1[i] = gauss(&s); n1 += T->u1[i] * T->u1[i]; }
    for (int i = 0; i < d; i++) { T->u2[i] = gauss(&s); n2 += T->u2[i] * T->u2[i]; }
    n1 = sqrt(n1); n2 = sqrt(n2);
    for (int i = 0; i < d; i++) { T->u1[i] /= n1; T->u2[i] /= n2; }
    /* a random order of the exponents i/(d-1) */
    for (int i = 0; i < d; i++) T->lam[i] = d > 1 ? (double)i / (double)(d - 1) : 0.0;
    for (int i = d - 1; i > 0; i--) {
        int j = (int)(u01(&s) * (i + 1));
        if (j > i) j = i;
        double t = T->lam[i]; T->lam[i] = T->lam[j]; T->lam[j] = t;
    }
    double logc = 0.0;
    switch (fam) {
    case 1: logc = 1.0 + 3.0 * u01(&s); break;
    case 2: logc = 1.0 + 2.0 * u01(&s); T->rot = 1; break;
    case 7: logc = 2.0 * u01(&s); break;
    case 8: logc = 2.0 * u01(&s); T->beta = 0.2 + 0.8 * u01(&s); break;
    case 5: case 9: case 10: case 20: case 21: case 27: T->rot = 1; break;
    case 22: logc = 1.0; T->rot = 1; break;
    case 25: logc = 1.0; T->rot = 1; break;
    default: break;
    }
    if (fam != 9) /* family 9 keeps the exponents themselves */
        for (int i = 0; i < d; i++) T->lam[i] = pow(10.0, 0.5 * logc * T->lam[i]);
    if (fam == 26) {
        T->npk = 21;
        T->pk_c = (double *)malloc(sizeof(double) * T->npk * d);
        T->pk_l = (double *)malloc(sizeof(double) * T->npk * d);
        T->pk_w = (double *)malloc(sizeof(double) * T->npk);
        for (int k = 0; k < T->npk; k++) {
            double lc = k == 0 ? 1.5 : 3.0 * u01(&s);
            T->pk_w[k] = k == 0 ? 10.0 : 1.1 + 8.0 * (double)(k - 1) / 19.0;
            for (int i = 0; i < d; i++) {
                T->pk_c[(size_t)k * d + i] = k == 0 ? T->xs[i] : 5.0 * u01(&s) - 2.5;
                T->pk_l[(size_t)k * d + i] = pow(10.0, lc * (u01(&s) - 0.5));
            }
        }
    }
    for (int i = 0; i < d; i++) T->y[i] = 0.0;
    double *zero = (double *)calloc(d, sizeof(double));
    T->f0 = task_true(T, zero);
    free(zero);
    if (!(T->f0 > 1e-300)) T->f0 = 1e-300;
    return T;
}

/* ------------------------------------------------------------------ search rules */

typedef struct {
    int kind, d, N, T, t, mu;
    double s0, sr, best, gs;
    double *m, *sig, *Z, *pc, *ps;      /* learned and shared */
    double *C, *pcc, *pss, *w;          /* sep-CMA */
    double *am, *av;                    /* OpenAI-ES (Adam) */
    double *v, *r;                      /* extended frame: the path direction, one draw per member */
    double a, sw2;                      /* its gain this generation; the last sum of squared weights */
    double *fz, *wt, *tmp;
    int *idx;
    const double *theta;
    double hp[8];
    double mueff, cs, ds, cc, c1, cmu, chiN;
    uint64_t seed;
} State;

void srs_free(State *S) {
    if (!S) return;
    free(S->m); free(S->sig); free(S->Z); free(S->pc); free(S->ps);
    free(S->C); free(S->pcc); free(S->pss); free(S->w);
    free(S->am); free(S->av); free(S->fz); free(S->wt); free(S->tmp); free(S->idx);
    free(S->v); free(S->r);
    free(S);
}

/* hp (8 numbers; 0 means "the rule's standard value"):
 *   SEPCMA: hp[0] multiplies the learning rates c1 and cmu
 *   SNES:   hp[0] multiplies eta_mu, hp[1] multiplies eta_sigma
 *   OPENAI: hp[0] is the Adam step in units of sigma0 (standard 0.1), hp[1] multiplies sigma
 *           (standard 1), hp[2] is sigma's decay per generation (standard 1)
 *   HILL:   none
 */
State *srs_new(int kind, const double *theta, const double *hp, int d, int N, int T,
               const double *x0, double sigma0, uint64_t seed) {
    State *S = (State *)calloc(1, sizeof(State));
    S->kind = kind; S->d = d; S->N = N; S->T = T; S->t = 0; S->s0 = sigma0;
    S->seed = seed; S->theta = theta; S->best = INFINITY; S->sr = 0.0;
    if (hp) memcpy(S->hp, hp, sizeof(double) * 8);
    S->m = (double *)malloc(sizeof(double) * d);
    S->sig = (double *)malloc(sizeof(double) * d);
    S->Z = (double *)malloc(sizeof(double) * (size_t)N * d);
    S->fz = (double *)malloc(sizeof(double) * 3 * N);
    S->wt = (double *)malloc(sizeof(double) * N);
    S->tmp = (double *)malloc(sizeof(double) * 2 * d);
    S->idx = (int *)malloc(sizeof(int) * N);
    for (int j = 0; j < d; j++) { S->m[j] = x0 ? x0[j] : 0.0; S->sig[j] = sigma0; }
    if (IS_LEARNED(kind)) {
        S->pc = (double *)calloc((size_t)3 * d, sizeof(double));
        S->ps = (double *)calloc((size_t)3 * d, sizeof(double));
        if (kind == K_LEARNED2) {
            S->v = (double *)calloc(d, sizeof(double));
            S->r = (double *)malloc(sizeof(double) * N);
            S->sw2 = 1.0 / N;
        }
    } else if (kind == K_SEPCMA) {
        int mu = N / 2; if (mu < 1) mu = 1;
        S->mu = mu;
        S->w = (double *)malloc(sizeof(double) * mu);
        double sw = 0.0, sw2 = 0.0;
        for (int i = 0; i < mu; i++) { S->w[i] = log(mu + 0.5) - log(i + 1.0); sw += S->w[i]; }
        for (int i = 0; i < mu; i++) { S->w[i] /= sw; sw2 += S->w[i] * S->w[i]; }
        double n = (double)d, me = 1.0 / sw2;
        S->mueff = me;
        S->cs = (me + 2.0) / (n + me + 5.0);
        double t0 = sqrt((me - 1.0) / (n + 1.0)) - 1.0;
        S->ds = 1.0 + 2.0 * (t0 > 0.0 ? t0 : 0.0) + S->cs;
        S->cc = (4.0 + me / n) / (n + 4.0 + 2.0 * me / n);
        double c1 = 2.0 / ((n + 1.3) * (n + 1.3) + me);
        double cmu = 2.0 * (me - 2.0 + 1.0 / me) / ((n + 2.0) * (n + 2.0) + me);
        double boost = (n + 2.0) / 3.0 * (S->hp[0] > 0.0 ? S->hp[0] : 1.0);
        c1 *= boost; cmu *= boost;
        if (c1 > 0.5) c1 = 0.5;
        if (cmu > 1.0 - c1) cmu = 1.0 - c1;
        if (cmu < 0.0) cmu = 0.0;
        S->c1 = c1; S->cmu = cmu;
        S->chiN = sqrt(n) * (1.0 - 1.0 / (4.0 * n) + 1.0 / (21.0 * n * n));
        S->C = (double *)malloc(sizeof(double) * d);
        S->pcc = (double *)calloc(d, sizeof(double));
        S->pss = (double *)calloc(d, sizeof(double));
        for (int j = 0; j < d; j++) S->C[j] = 1.0;
        S->gs = sigma0;
    } else if (kind == K_OPENAI) {
        S->am = (double *)calloc(d, sizeof(double));
        S->av = (double *)calloc(d, sizeof(double));
        S->gs = sigma0 * (S->hp[1] > 0.0 ? S->hp[1] : 1.0);
    } else if (kind == K_HILL) {
        S->gs = sigma0;
    }
    return S;
}

void srs_ask(State *S, double *X) {
    int N = S->N, d = S->d;
    uint64_t s = S->seed + 0x632BE59BD9B4E019ULL * (uint64_t)(S->t + 1);
    size_t need = (size_t)N * d + (S->kind == K_LEARNED2 ? (size_t)N : 0);
    size_t off = (size_t)(splitmix64(&s) % (uint64_t)(NOISE_SIZE - need));
    const double *src = NOISE + off;
    double *Z = S->Z;
    if (S->kind == K_OPENAI) {
        int h = N / 2;
        for (int i = 0; i < h; i++)
            for (int j = 0; j < d; j++) {
                double z = src[(size_t)i * d + j];
                Z[(size_t)i * d + j] = z;
                Z[(size_t)(i + h) * d + j] = -z;
            }
        for (int i = 2 * h; i < N; i++)
            for (int j = 0; j < d; j++) Z[(size_t)i * d + j] = src[(size_t)i * d + j];
    } else {
        memcpy(Z, src, sizeof(double) * (size_t)N * d);
    }
    if (S->kind == K_LEARNED2) {
        /* one more direction: where the mean has been going (the path at the slowest time scale) */
        const double *pc0 = S->pc;
        double n2 = 0.0;
        for (int j = 0; j < d; j++) n2 += pc0[j] * pc0[j];
        S->a = 0.0;
        if (S->t > 0 && n2 > 1e-300) {
            double inv = 1.0 / sqrt(n2);
            for (int j = 0; j < d; j++) S->v[j] = pc0[j] * inv;
            double expect = (double)d * (0.1 / 1.9) * S->sw2;   /* its squared length if moves were unrelated */
            double e = S->theta[SRS_P] + S->theta[SRS_P + 1] * log(n2 / expect);
            if (e < -10.0) e = -10.0;
            if (e > 3.0) e = 3.0;
            S->a = exp(e);
            const double *r = src + (size_t)N * d;
            for (int i = 0; i < N; i++) {
                double ar = S->a * r[i];
                double *z = Z + (size_t)i * d;
                for (int j = 0; j < d; j++) z[j] += ar * S->v[j];
            }
        }
    }
    for (int i = 0; i < N; i++) {
        double *x = X + (size_t)i * d;
        const double *z = Z + (size_t)i * d;
        switch (S->kind) {
        case K_SEPCMA:
            for (int j = 0; j < d; j++) x[j] = S->m[j] + S->gs * sqrt(S->C[j]) * z[j];
            break;
        case K_OPENAI: case K_HILL:
            for (int j = 0; j < d; j++) x[j] = S->m[j] + S->gs * z[j];
            break;
        default:
            for (int j = 0; j < d; j++) x[j] = S->m[j] + S->sig[j] * z[j];
        }
    }
}

/* idx[k] = the member with the k-th lowest value; values that are not finite come last */
static void rank_members(const double *f, int N, int *idx) {
    for (int i = 0; i < N; i++) idx[i] = i;
    for (int i = 1; i < N; i++) {
        int v = idx[i];
        double fv = isfinite(f[v]) ? f[v] : INFINITY;
        int j = i - 1;
        while (j >= 0) {
            double fj = isfinite(f[idx[j]]) ? f[idx[j]] : INFINITY;
            if (fj <= fv) break;
            idx[j + 1] = idx[j];
            j--;
        }
        idx[j + 1] = v;
    }
}

static void tell_learned(State *S, const double *f) {
    int N = S->N, d = S->d;
    const double *th = S->theta;
    const double *W1 = th, *b1 = W1 + SRS_NFW * SRS_NH, *W2 = b1 + SRS_NH, *b2 = W2 + SRS_NH;
    const double *V1 = b2 + 1, *c1 = V1 + SRS_NFL * SRS_NH, *V2 = c1 + SRS_NH, *c2 = V2 + 2 * SRS_NH;
    double *zf = S->fz, *cr = S->fz + N, *bt = S->fz + 2 * N, *w = S->wt;
    /* features of the members: z-score, centred rank, better than the best seen before */
    double mean = 0.0, var = 0.0, fmaxfin = -INFINITY;
    int nfin = 0;
    for (int i = 0; i < N; i++) if (isfinite(f[i])) { mean += f[i]; nfin++; if (f[i] > fmaxfin) fmaxfin = f[i]; }
    if (nfin == 0) { S->t++; return; }
    mean /= nfin;
    for (int i = 0; i < N; i++) if (isfinite(f[i])) var += (f[i] - mean) * (f[i] - mean);
    double sd = sqrt(var / nfin) + 1e-300;
    rank_members(f, N, S->idx);
    int nb = 0;
    double fmin = INFINITY;
    for (int k = 0; k < N; k++) {
        int i = S->idx[k];
        double fi = isfinite(f[i]) ? f[i] : fmaxfin;
        double z = (fi - mean) / sd;
        zf[i] = z > 3.0 ? 3.0 : (z < -3.0 ? -3.0 : z);
        cr[i] = N > 1 ? (double)k / (double)(N - 1) - 0.5 : 0.0;
        bt[i] = (isfinite(f[i]) && f[i] < S->best) ? 1.0 : 0.0;
        nb += bt[i] > 0.5;
        if (isfinite(f[i]) && f[i] < fmin) fmin = f[i];
    }
    /* recombination weights */
    double lmax = -INFINITY;
    for (int i = 0; i < N; i++) {
        double o = b2[0];
        for (int k = 0; k < SRS_NH; k++) {
            double a = b1[k] + W1[k * SRS_NFW] * zf[i] + W1[k * SRS_NFW + 1] * cr[i] + W1[k * SRS_NFW + 2] * bt[i];
            o += W2[k] * softsign(a);
        }
        if (!isfinite(f[i])) o = -1e30;
        w[i] = o;
        if (o > lmax) lmax = o;
    }
    double sw = 0.0, sw2 = 0.0;
    for (int i = 0; i < N; i++) { w[i] = exp(w[i] - lmax); sw += w[i]; }
    for (int i = 0; i < N; i++) { w[i] /= sw; sw2 += w[i] * w[i]; }
    S->sw2 = sw2;
    const int ext = S->kind == K_LEARNED2 && S->a > 0.0;
    double *mw = S->tmp, *vw = S->tmp + d;
    for (int j = 0; j < d; j++) { mw[j] = 0.0; vw[j] = 0.0; }
    for (int i = 0; i < N; i++) {
        const double *z = S->Z + (size_t)i * d;
        double wi = w[i];
        if (wi == 0.0) continue;
        for (int j = 0; j < d; j++) { mw[j] += wi * z[j]; vw[j] += wi * z[j] * z[j]; }
    }
    /* what every coordinate shares: the clock and the success rate */
    S->sr = 0.5 * S->sr + 0.5 * ((double)nb / (double)N - 0.2);
    double g[7];
    double tt = (double)(S->t + 1);
    g[0] = tanh(tt / 2.0 - 1.0); g[1] = tanh(tt / 8.0 - 1.0); g[2] = tanh(tt / 32.0 - 1.0); g[3] = S->sr;
    g[4] = tanh(0.5 * (log10((double)d) - 1.0));          /* how many coordinates the problem has */
    g[5] = tanh(0.5 * (log2((double)N) - 4.0));           /* how many points a generation gets */
    g[6] = 2.0 * tt / (double)(S->T > 0 ? S->T : 1) - 1.0;  /* how much of the budget is spent */
    double base[SRS_NH];
    for (int k = 0; k < SRS_NH; k++) {
        base[k] = c1[k];
        for (int q = 0; q < 7; q++) base[k] += V1[k * SRS_NFL + 6 + q] * g[q];
    }
    static const double beta[3] = {0.1, 0.5, 0.9};
    double smin = 1e-14 * S->s0, smax = 1e8 * S->s0;
    for (int j = 0; j < d; j++) {
        /* the spread of the weighted samples against the spread they were drawn with */
        double sv = ext ? sqrt(vw[j] / (1.0 + S->a * S->a * S->v[j] * S->v[j])) - 1.0 : sqrt(vw[j]) - 1.0;
        double in[6];
        for (int q = 0; q < 3; q++) {
            double *pc = S->pc + (size_t)q * d + j, *ps = S->ps + (size_t)q * d + j;
            *pc = (1.0 - beta[q]) * (*pc) + beta[q] * mw[j];
            *ps = (1.0 - beta[q]) * (*ps) + beta[q] * sv;
            in[q] = *pc; in[3 + q] = *ps;
        }
        double o0 = c2[0], o1 = c2[1];
        for (int k = 0; k < SRS_NH; k++) {
            double a = base[k];
            for (int q = 0; q < 6; q++) a += V1[k * SRS_NFL + q] * in[q];
            double h = softsign(a);
            o0 += V2[k] * h; o1 += V2[SRS_NH + k] * h;
        }
        double am = sigm(o0), as = sigm(o1);
        S->m[j] += am * S->sig[j] * mw[j];
        double ns = S->sig[j] * (1.0 + as * sv);
        if (!(ns > smin)) ns = smin;
        if (ns > smax) ns = smax;
        S->sig[j] = ns;
    }
    if (fmin < S->best) S->best = fmin;
    S->t++;
}

static void tell_sepcma(State *S, const double *f) {
    int N = S->N, d = S->d, mu = S->mu;
    rank_members(f, N, S->idx);
    double *zw = S->tmp, *yw = S->tmp + d;
    for (int j = 0; j < d; j++) { zw[j] = 0.0; yw[j] = 0.0; }
    for (int k = 0; k < mu; k++) {
        const double *z = S->Z + (size_t)S->idx[k] * d;
        double wk = S->w[k];
        for (int j = 0; j < d; j++) zw[j] += wk * z[j];
    }
    double psn = 0.0;
    double a = sqrt(S->cs * (2.0 - S->cs) * S->mueff);
    for (int j = 0; j < d; j++) {
        yw[j] = sqrt(S->C[j]) * zw[j];
        S->m[j] += S->gs * yw[j];
        S->pss[j] = (1.0 - S->cs) * S->pss[j] + a * zw[j];
        psn += S->pss[j] * S->pss[j];
    }
    psn = sqrt(psn);
    double hs = psn / sqrt(1.0 - pow(1.0 - S->cs, 2.0 * (S->t + 1))) < (1.4 + 2.0 / (d + 1.0)) * S->chiN ? 1.0 : 0.0;
    double b = hs * sqrt(S->cc * (2.0 - S->cc) * S->mueff);
    for (int j = 0; j < d; j++) {
        S->pcc[j] = (1.0 - S->cc) * S->pcc[j] + b * yw[j];
        double rmu = 0.0;
        for (int k = 0; k < mu; k++) {
            double z = S->Z[(size_t)S->idx[k] * d + j];
            rmu += S->w[k] * z * z;
        }
        rmu *= S->C[j];
        double c = (1.0 - S->c1 - S->cmu) * S->C[j]
                 + S->c1 * (S->pcc[j] * S->pcc[j] + (1.0 - hs) * S->cc * (2.0 - S->cc) * S->C[j])
                 + S->cmu * rmu;
        if (!(c > 1e-30)) c = 1e-30;
        if (c > 1e30) c = 1e30;
        S->C[j] = c;
    }
    S->gs *= exp((S->cs / S->ds) * (psn / S->chiN - 1.0));
    if (!(S->gs > 1e-14 * S->s0)) S->gs = 1e-14 * S->s0;
    if (S->gs > 1e8 * S->s0) S->gs = 1e8 * S->s0;
    S->t++;
}

static void tell_snes(State *S, const double *f) {
    int N = S->N, d = S->d;
    rank_members(f, N, S->idx);
    double su = 0.0;
    for (int k = 0; k < N; k++) {
        double u = log(N / 2.0 + 1.0) - log(k + 1.0);
        S->wt[k] = u > 0.0 ? u : 0.0;
        su += S->wt[k];
    }
    for (int k = 0; k < N; k++) S->wt[k] = S->wt[k] / su - 1.0 / N;
    double em = S->hp[0] > 0.0 ? S->hp[0] : 1.0;
    double es = (3.0 + log((double)d)) / (5.0 * sqrt((double)d)) * (S->hp[1] > 0.0 ? S->hp[1] : 1.0);
    double *gm = S->tmp, *gsg = S->tmp + d;
    for (int j = 0; j < d; j++) { gm[j] = 0.0; gsg[j] = 0.0; }
    for (int k = 0; k < N; k++) {
        const double *z = S->Z + (size_t)S->idx[k] * d;
        double u = S->wt[k];
        for (int j = 0; j < d; j++) { gm[j] += u * z[j]; gsg[j] += u * (z[j] * z[j] - 1.0); }
    }
    for (int j = 0; j < d; j++) {
        S->m[j] += em * S->sig[j] * gm[j];
        double ns = S->sig[j] * exp(0.5 * es * gsg[j]);
        if (!(ns > 1e-14 * S->s0)) ns = 1e-14 * S->s0;
        if (ns > 1e8 * S->s0) ns = 1e8 * S->s0;
        S->sig[j] = ns;
    }
    S->t++;
}

static void tell_openai(State *S, const double *f) {
    int N = S->N, d = S->d;
    rank_members(f, N, S->idx);
    double lr = (S->hp[0] > 0.0 ? S->hp[0] : 0.1) * S->s0;
    double dec = S->hp[2] > 0.0 ? S->hp[2] : 1.0;
    double *g = S->tmp;
    for (int j = 0; j < d; j++) g[j] = 0.0;
    for (int k = 0; k < N; k++) {
        const double *z = S->Z + (size_t)S->idx[k] * d;
        double u = N > 1 ? 0.5 - (double)k / (double)(N - 1) : 0.0;   /* the best member gets +0.5 */
        for (int j = 0; j < d; j++) g[j] += u * z[j];
    }
    double b1 = 0.9, b2 = 0.999, tt = (double)(S->t + 1);
    for (int j = 0; j < d; j++) {
        double gj = g[j] / (double)N;
        S->am[j] = b1 * S->am[j] + (1.0 - b1) * gj;
        S->av[j] = b2 * S->av[j] + (1.0 - b2) * gj * gj;
        double mh = S->am[j] / (1.0 - pow(b1, tt)), vh = S->av[j] / (1.0 - pow(b2, tt));
        S->m[j] += lr * mh / (sqrt(vh) + 1e-8);
    }
    S->gs *= dec;
    S->t++;
}

static void tell_hill(State *S, const double *f) {
    int N = S->N, d = S->d, bi = -1;
    double fb = S->best;
    for (int i = 0; i < N; i++) if (isfinite(f[i]) && f[i] < fb) { fb = f[i]; bi = i; }
    if (bi >= 0) {
        const double *z = S->Z + (size_t)bi * d;
        for (int j = 0; j < d; j++) S->m[j] += S->gs * z[j];
        S->best = fb;
        S->gs *= 1.5;
    } else {
        S->gs *= 0.9036020036;          /* 1.5^(-1/4) */
    }
    if (!(S->gs > 1e-14 * S->s0)) S->gs = 1e-14 * S->s0;
    S->t++;
}

void srs_tell(State *S, const double *f) {
    switch (S->kind) {
    case K_LEARNED: case K_LEARNED2: tell_learned(S, f); break;
    case K_SEPCMA: tell_sepcma(S, f); break;
    case K_SNES: tell_snes(S, f); break;
    case K_OPENAI: tell_openai(S, f); break;
    default: tell_hill(S, f);
    }
}

void srs_mean(const State *S, double *out) { memcpy(out, S->m, sizeof(double) * S->d); }

/* the per-coordinate step sizes a rule samples with, read and set: a search can be started with
 * the scales an earlier search ended with */
void srs_get_sigma(const State *S, double *out) {
    for (int j = 0; j < S->d; j++) {
        if (S->kind == K_SEPCMA) out[j] = S->gs * sqrt(S->C[j]);
        else if (S->kind == K_OPENAI || S->kind == K_HILL) out[j] = S->gs;
        else out[j] = S->sig[j];
    }
}

void srs_set_sigma(State *S, const double *sig) {
    double a = 0.0;
    for (int j = 0; j < S->d; j++) a += log(sig[j]);
    a = exp(a / S->d);                                  /* geometric mean */
    for (int j = 0; j < S->d; j++) {
        if (S->kind == K_SEPCMA) S->C[j] = (sig[j] / a) * (sig[j] / a);
        else S->sig[j] = sig[j];
    }
    if (S->kind == K_SEPCMA || S->kind == K_OPENAI || S->kind == K_HILL) S->gs = a;
}

/* forget the best value seen: the values told from now on are on a new scale */
void srs_reset_best(State *S) { S->best = INFINITY; }

/* the mean per-coordinate step size the rule currently samples with */
double srs_step(const State *S) {
    double a = 0.0;
    for (int j = 0; j < S->d; j++) {
        if (S->kind == K_SEPCMA) a += S->gs * sqrt(S->C[j]);
        else if (S->kind == K_OPENAI || S->kind == K_HILL) a += S->gs;
        else a += S->sig[j];
    }
    return a / S->d;
}

/* ------------------------------------------------------------------ runs on analytic problems */

/* values of n points of a problem; noise (family 8 only) from noise_seed, 0 for the true value */
void srs_task_eval(int fam, int d, uint64_t tseed, const double *X, int n, double *out, uint64_t noise_seed) {
    Task *K = task_new(fam, d, tseed);
    uint64_t ns = noise_seed;
    for (int i = 0; i < n; i++)
        out[i] = noise_seed ? task_obs(K, X + (size_t)i * d, &ns) : task_true(K, X + (size_t)i * d);
    task_free(K);
}

/* where a problem's optimum lies (value 0), for tests */
void srs_task_optimum(int fam, int d, uint64_t tseed, double *out) {
    Task *K = task_new(fam, d, tseed);
    memcpy(out, K->xs, sizeof(double) * d);
    task_free(K);
}

double srs_task_f0(int fam, int d, uint64_t tseed) {
    Task *K = task_new(fam, d, tseed);
    double f0 = K->f0;
    task_free(K);
    return f0;
}

static inline double score_of(double fm, double f0) {
    if (!isfinite(fm)) return 2.0;
    double r = fm / f0;
    if (r < 1e-12) r = 1e-12;
    double s = log10(r);
    return s > 2.0 ? 2.0 : s;
}

/* One rule on one problem. Returns log10(f(mean after T generations) / f(x0)), noise-free, in
 * [-12, 2]; curve, when given, receives that score after every generation. */
double srs_run(int kind, const double *theta, const double *hp, int fam, int d, uint64_t tseed,
               int N, int T, double sigma0, uint64_t rseed, double *curve) {
    Task *K = task_new(fam, d, tseed);
    State *S = srs_new(kind, theta, hp, d, N, T, NULL, sigma0, rseed);
    double *X = (double *)malloc(sizeof(double) * (size_t)N * d);
    double *f = (double *)malloc(sizeof(double) * N);
    uint64_t ns = rseed ^ 0xD1B54A32D192ED03ULL;
    if (ns == 0) ns = 1;
    for (int t = 0; t < T; t++) {
        srs_ask(S, X);
        for (int i = 0; i < N; i++) f[i] = task_obs(K, X + (size_t)i * d, &ns);
        srs_tell(S, f);
        if (curve) curve[t] = score_of(task_true(K, S->m), K->f0);
    }
    double sc = score_of(task_true(K, S->m), K->f0);
    free(X); free(f);
    srs_free(S);
    task_free(K);
    return sc;
}

/* K parameter vectors (rows of params: theta for a learned rule, 8 numbers of hp otherwise) on B
 * problems; out[k * B + b]. Every run depends on its own arguments only. */
void srs_eval_batch(int kind, const double *params, int K, int P, const int *fam, const int *dim,
                    const uint64_t *tseed, const int *Ns, const int *Ts, const double *s0,
                    const uint64_t *rseed, int B, double *out, int nthreads) {
#ifdef _OPENMP
    if (nthreads > 0) omp_set_num_threads(nthreads);
#endif
    long total = (long)K * B;
#pragma omp parallel for schedule(dynamic, 8)
    for (long q = 0; q < total; q++) {
        int k = (int)(q / B), b = (int)(q % B);
        const double *p = params + (size_t)k * P;
        out[q] = srs_run(kind, IS_LEARNED(kind) ? p : NULL, IS_LEARNED(kind) ? NULL : p,
                         fam[b], dim[b], tseed[b], Ns[b], Ts[b], s0[b], rseed[b], NULL);
    }
}
