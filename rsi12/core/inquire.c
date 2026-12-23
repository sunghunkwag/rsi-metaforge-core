/* RSI-12: an inquiry into one quantity, from its values alone. See rsi12/README.md.
 *
 * The system may ask for the quantity at any values of the variables. A *question* is the quantity itself, or a question with one variable held at a place, or
 * something made of these. What can be done with a question:
 *   say    look for a sentence that gives it (seek.c);
 *   look   change one variable, and look for something made of the quantity (once), of one variable and of the quantity with that variable held at places, that
 *          stays the same (seek.c, rows in pairs). What was found is a *rule*: quantity = h(G, x, parts), with G what stays the same.
 *          Or change two variables together so that the quantity stays the same: put x at a place and y at e(x, y), an expression that the tongue proposes. If that is so at
 *          all values, the two matter only together: a rule as well, a *join*;
 *   rule   try whether a rule that is known already holds here for one of the variables.
 * A rule that holds leaves questions with fewer variables: G and the parts that it names. A question without variables is a number, and so the quantity is found out
 * when all that is left are sentences and numbers. Which of these is done first is up to the *mind*: what it expects every act to save, for a question of that size
 * that came about in that way, over what the act takes.
 *
 * What is counted. One unit is one elementary operation on one list of values (seek.c). 16 values of the quantity cost ASK units; what was asked before is written down,
 * and to look it up costs one unit for 16 variables. To begin a search costs SEARCH units, and to work a rule out one unit for every operation. The checks at the
 * end are not counted: they are the examiner's.
 *
 * Nothing in this file changes while the system lives, and it is the same for every arm of the experiment. What changes is the Mind.
 */
#include "seek.c"
#include <time.h>

#define R 16                                   /* values that are asked for at a time */
#define ASK 64                                 /* units for them */
#define SEARCH 2048                            /* units to begin a search */
#define MAXN 96                                /* symbols in a rule or a sentence */
#define MAXP 3                                 /* places that a rule names */
#define NPLACE 4
#define NSAY 9                                 /* say, with 2^8, 2^10 .. 2^24 units */
#define NLOOK 7                                /* look, with 2^8, 2^10 .. 2^20 units */
#define NMENU 24                               /* what a look changes and holds: the variable itself (0), another one (1) or two together (2), and which places */
#define SAYMOST 8                              /* variables of a question that can be said at once */
#define NCLASS 10                              /* questions by the number of their variables */
#define BLOCKS 6
#define MAXV 400
#define FEW 12                                 /* with no more variables than this it is always found out which of them matter */
#define NSTEP 6                                /* steps of "how much was tried here before" */
#define NBEST 6                                /* splits of a question that are kept in mind */
#define SHARP 1e-5                             /* a value that may be off by more than this, relative to itself, is no value */
#define ALL for (int r = 0; r < R; r++)
static const double PLACE[NPLACE] = {0.0, 1.0, 2.0, 1e18};
static const signed char MENU[NMENU][3] = {     /* what changes; two places, -1: none */
    {0,-1,-1}, {0,0,-1}, {0,1,-1}, {0,2,-1}, {0,3,-1}, {0,0,1}, {0,0,2}, {0,0,3}, {0,1,2}, {0,1,3}, {0,2,3},
    {1,0,-1}, {1,1,-1}, {1,2,-1}, {1,3,-1}, {1,0,1}, {1,0,2}, {1,0,3}, {1,1,2}, {1,1,3}, {1,2,3}, {2,0,-1}, {2,1,-1}, {2,2,-1}};

typedef double Row[R];

/* ---------------------------------------------------------------- the world: a quantity as a list of operations on a stack */
typedef struct { int n, d; const int *code; const double *num; } Law;
enum { L_VAR = 0, L_NUM, L_ADD, L_SUB, L_MUL, L_DIV, L_POW, L_NEG, L_EXP, L_LN, L_SQRT, L_SIN, L_COS, L_TAN, L_TANH, L_ABS, L_ASIN, L_ACOS };
static void law_value(const Law *w, const double *const *col, double *out) {
    static __thread Row st[600]; int sp = 0;
    for (int i = 0; i < w->n; i++) {
        int op = w->code[2 * i], a = w->code[2 * i + 1];
        if (op == L_VAR) { memcpy(st[sp++], col[a], sizeof(Row)); continue; }
        if (op == L_NUM) { ALL st[sp][r] = w->num[a]; sp++; continue; }
        if (op <= L_POW) {
            sp--; double *x = st[sp - 1], *y = st[sp];
            switch (op) {
                case L_ADD: ALL x[r] += y[r]; break; case L_SUB: ALL x[r] -= y[r]; break; case L_MUL: ALL x[r] *= y[r]; break;
                case L_DIV: ALL x[r] /= y[r]; break; default: ALL x[r] = pow(x[r], y[r]);
            }
            continue;
        }
        double *x = st[sp - 1];
        switch (op) {
            case L_NEG: ALL x[r] = -x[r]; break; case L_EXP: ALL x[r] = exp(x[r]); break; case L_LN: ALL x[r] = log(x[r]); break; case L_SQRT: ALL x[r] = sqrt(x[r]); break;
            case L_SIN: ALL x[r] = sin(x[r]); break; case L_COS: ALL x[r] = cos(x[r]); break; case L_TAN: ALL x[r] = tan(x[r]); break;
            case L_TANH: ALL x[r] = tanh(x[r]); break; case L_ASIN: ALL x[r] = asin(x[r]); break; case L_ACOS: ALL x[r] = acos(x[r]); break; default: ALL x[r] = fabs(x[r]);
        }
    }
    memcpy(out, st[0], sizeof(Row));
}
static int law_room(const Law *w) {            /* the deepest the stack gets */
    int sp = 0, top = 0; for (int i = 0; i < w->n; i++) { int op = w->code[2 * i]; if (op <= L_NUM) sp++; else if (op <= L_POW) sp--; if (sp > top) top = sp; }
    return top;
}

/* ---------------------------------------------------------------- sentences and rules, in elementary symbols */
#define T_X (-1)                               /* a[i]: which variable (sentences); the variable of the rule; in a join 0: the one that is put at a place, 1: the one that takes both over */
#define T_G (-2)                               /* what stays the same */
#define T_P (-3)                               /* a[i]: which of the rule's places */
#define T_LINE (-4)                            /* num[2i] * a + num[2i+1] */
#define T_NUM (-5)
typedef struct { int n, root, np, own, place[MAXP], op[MAXN], a[MAXN], b[MAXN], on[MAXN]; double num[2 * MAXN]; } Tree;   /* own 1: the variable that changed is the rule's; 0: another; 2: a join, and the tree is e(x, y); on[i]: hangs on G */

static int put_node(Tree *t, int op, int a, int b) { if (t->n >= MAXN) return -1; t->op[t->n] = op; t->a[t->n] = a; t->b[t->n] = b; return t->n++; }
/* from the search's way of writing (reading order, with the system's own operations) to a tree of elementary symbols; columns below `own` are variables */
static int read_node(const Tongue *L, const int *s, int len, int *at, int own, const int *vars, const int *places, const double *line, Tree *t) {
    if (*at >= len) return -1;
    int k = s[(*at)++];
    if (k == A_LINE) {
        int a = read_node(L, s, len, at, own, vars, places, line, t); if (a < 0) return -1;
        int i = put_node(t, T_LINE, a, 0); if (i >= 0) { t->num[2 * i] = line[0]; t->num[2 * i + 1] = line[1]; } return i;
    }
    if (k == A_NUMBER) { int i = put_node(t, places ? T_G : T_NUM, 0, 0); if (i >= 0) t->num[2 * i] = line[1]; return i; }
    if (k < 0) { int c = -1 - k; return c < own ? put_node(t, T_X, vars ? vars[c] : c, 0) : put_node(t, T_P, c - own, 0); }
    int arg[MAXA + MAXI], n = L->arity[k];
    for (int i = 0; i < n; i++) if ((arg[i] = read_node(L, s, len, at, own, vars, places, line, t)) < 0) return -1;
    if (k < NPRIM) return put_node(t, k, n > 0 ? arg[0] : 0, n > 1 ? arg[1] : 0);
    for (int i = 0; i < L->ni[k]; i++) { int o = L->op[k][i]; if ((arg[n + i] = put_node(t, o, o >= NEG ? arg[L->a[k][i]] : 0, o >= ADD ? arg[L->b[k][i]] : 0)) < 0) return -1; }
    return arg[n + L->ni[k] - 1];
}
static void hang(Tree *t) { for (int i = 0; i < t->n; i++) t->on[i] = t->op[i] == T_G || (t->op[i] >= NEG && t->on[t->a[i]]) || (t->op[i] >= ADD && t->on[t->b[i]]); }

/* the quantity from G, x and the parts; or a sentence's value from the variables */
static void forward(const Tree *t, const double *const *col, const double *x, const double *G, const Row *part, double *out, Row *v) {
    for (int i = 0; i < t->n; i++) {
        int o = t->op[i]; double *z = v[i]; const double *a = v[t->a[i] < MAXN ? t->a[i] : 0], *b = v[t->b[i]];
        if (o == T_X) memcpy(z, col ? col[t->a[i]] : x, sizeof(Row));
        else if (o == T_G) { if (G) memcpy(z, G, sizeof(Row)); }
        else if (o == T_P) memcpy(z, part[t->a[i]], sizeof(Row));
        else if (o == T_NUM) ALL z[r] = t->num[2 * i];
        else if (o == T_LINE) ALL z[r] = t->num[2 * i] * a[r] + t->num[2 * i + 1];
        else if (G || !t->on[i]) ALL z[r] = apply1(o, a[r], b[r]);
    }
    if (out) memcpy(out, v[t->root], sizeof(Row));
}
/* what stays the same, from the quantity */
static void backward(const Tree *t, const double *y, const double *x, const Row *part, double *out) {
    Row v[MAXN], z; forward(t, 0, x, 0, part, 0, v); memcpy(z, y, sizeof z);
    for (int i = t->root; t->op[i] != T_G;) {
        int o = t->op[i], side = !(t->op[i] >= NEG && t->on[t->a[i]]); const double *g = o >= ADD ? v[side ? t->a[i] : t->b[i]] : 0;
        ALL z[r] = undo1(o, side, z[r], g ? g[r] : 0);
        i = side ? t->b[i] : t->a[i];
    }
    memcpy(out, z, sizeof z);
}

/* ---------------------------------------------------------------- the mind, the inquiry */

/* Acts are numbered: the rules, then say with every size, then look with every size. `origin` of a question: 0 for the quantity itself and for what a rule left
 * that is not in the library, 1 + rule * (MAXP + 1) + part for part `part` (0: G) of a rule of the library. `kind`: 0 the quantity itself, 1 a G, 2 a part held. */
typedef struct {
    int nrules; const Tree *rule;
    const Tongue *say[SAYMOST + 1], *look[MAXP + 1];
    int npair; const Tree *pair;                /* what the tongue says first about two variables: proposals for joins */
    const double *rate;                         /* [origin][class][act]: logarithm of the share of the question's toil that the act is expected to save; below -1e8: never */
    const double *doing;                        /* [kind][class][act][step]: added to it, for what doing it has shown, by how much was tried here before */
    const double *patience;                     /* [step]: added to it, by how often the act has failed here */
    const double *dear;                         /* [class][act]: what a rule takes next to the probes, in times that the question has to be worked out; units of search for the others */
    const double *menu;                         /* [kind][class][menu]: how often a look takes this one */
    const double *toil;                         /* [n]: units that a question of n variables is expected to take */
    const double *heavy;                        /* [rule][part]: how many times that, for a question that came about in this way */
    const double *enough;                       /* [class]: a split that saves this share of the toil is taken at once */
    double curious; int wait;                   /* chance to study an act out of its turn; how many more acts are tried when a split was seen that is not enough */
} Mind;
typedef struct Question { int kind; struct Question *up; int i, place; const Tree *rule; int from; } Question;    /* 0: the quantity; 1: held; 2: made. from: origin - 1 */
enum { A_NUM = 0, A_SAID, A_RULE, A_JOIN };
typedef struct Answer { int kind; double num; Tree *said; const Tree *rule; int act, i, j; struct Answer *G, *part[MAXP]; } Answer;
typedef struct { double tried, won; } Done;     /* won: the share of the toil that the act saved, summed over its tries */
typedef struct Block { struct Block *next; size_t used; char room[]; } Block;
typedef struct { uint64_t key; double *y; uint64_t when, payer; } Told;     /* when: the how manieth question to the world it was; payer: the rule in a study that was last charged for it */
typedef struct { uint64_t key; Answer *a; int said; } Known;                /* a question that was met before: its answer; which sizes of say were tried in vain */
typedef struct { int act, i, j, size; double saves; int nrel[MAXP + 1]; int *rel[MAXP + 1]; Question *q[MAXP + 1]; const Tree *rule; } Split;
typedef struct { Row held[NPLACE], off[NPLACE], own, eown; signed char has[NPLACE], hasown; } Probe;

typedef struct {                                /* what an inquiry leaves for the archive; any of the pointers may be 0 */
    Done *done, *menus;                         /* [kind][class][act][step], [kind][class][menu] */
    double *toll, *origin;                      /* [class][4]: questions, answers, units, units of those answered; [rule][part][class][3]: questions, answers, units */
    Tree *found; int *left; int mostfound, nfound;   /* rules that were found, and variables that they left less those that there were */
    Tree *sent; int *sent_d; int mostsent, nsent;    /* sentences that were found, and of how many variables */
    float *study; int moststudy, nstudy;        /* rows: class, variables, origin - 1, share of the probes that had to be asked; for every rule how many variables each of its parts has left (-1: did not hold), and what it took */
    double *trial; int mosttrial, ntrial;       /* rows of 8: class, variables, say 0 or look 1, units allowed, units taken, share of the toil saved, units to work the question out once, origin - 1 */
} Record;

typedef struct {
    const Law *law; const Mind *mind; Record *rec; int d; long long left, spent, asked, again, world; uint64_t rng[4];
    Row *X[BLOCKS], *Y; Row at[NPLACE];         /* tables: X[b][j]: values of variable j; Y: others to change to */
    const double *col[MAXV]; Block *mem; int depth, nodes;
    Told *told; uint64_t tmask, ntold; uint64_t since, payer; long long borrowed;     /* in a study: the rule that is tried now, and what it took from what the rules before it had asked (questions from `since` on) */
    Known *known; int kmask, nknown;
} Inq;

static void *take(Inq *I, size_t n) {
    n = (n + 63) & ~(size_t)63;
    if (!I->mem || I->mem->used + n > (1u << 20)) { size_t want = n > (1u << 20) ? n : (1u << 20); Block *b = malloc(sizeof(Block) + want + 64); b->next = I->mem; b->used = 0; I->mem = b; }
    void *p = (void *)(((uintptr_t)I->mem->room + 63) & ~(uintptr_t)63); p = (char *)p + I->mem->used; I->mem->used += n; return p;
}
static uint64_t next64(Inq *I) { uint64_t *s = I->rng, r = ((s[1] * 5) << 7 | (s[1] * 5) >> 57) * 9, t = s[1] << 17; s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = s[3] << 45 | s[3] >> 19; return r; }
static double unit(Inq *I) { return (double)(next64(I) >> 11) * 0x1p-53; }
static int below(Inq *I, int n) { return (int)(unit(I) * n); }
static void pay(Inq *I, long long u) { I->left -= u; I->spent += u; }
static int class_of(int n) { return n <= 1 ? 0 : n == 2 ? 1 : n == 3 ? 2 : n == 4 ? 3 : n <= 6 ? 4 : n <= 9 ? 5 : n <= 14 ? 6 : n <= 24 ? 7 : n <= 49 ? 8 : 9; }
static int step_of(int n) { int k = 0; for (; n > 0 && k < NSTEP - 1; n = (n - 1) / 2) k++; return k; }       /* 0; 1, 2; 3 .. 6; 7 .. 14; 15 .. 30; more */
static int fails_(int n) { return n < 2 ? n : n < 4 ? 2 : n < 8 ? 3 : n < 16 ? 4 : 5; }

/* 16 values of the quantity: asked for, or looked up when the very same were asked before */
static void ask(Inq *I, const double **col, double *y) {
    uint64_t h = 1469598103934665603ULL; for (int j = 0; j < I->d; j++) { h = (h ^ (uint64_t)(uintptr_t)col[j]) * 0x9E3779B97F4A7C15ULL; h ^= h >> 29; }
    h |= 1; uint64_t at = h & I->tmask; while (I->told[at].key && I->told[at].key != h) at = (at + 1) & I->tmask;
    if (I->told[at].key) {
        memcpy(y, I->told[at].y, sizeof(Row)); pay(I, 1 + I->d / 16); I->again++;
        if (I->payer && I->told[at].when >= I->since && I->told[at].payer != I->payer) { I->borrowed += ASK - 1 - I->d / 16; I->told[at].payer = I->payer; }
        return;
    }
    struct timespec t0, t1; clock_gettime(CLOCK_MONOTONIC, &t0); law_value(I->law, col, y); clock_gettime(CLOCK_MONOTONIC, &t1);
    I->world += (t1.tv_sec - t0.tv_sec) * 1000000000LL + (t1.tv_nsec - t0.tv_nsec); pay(I, ASK); I->asked += R;
    double *k = take(I, sizeof(Row)); memcpy(k, y, sizeof(Row)); I->told[at] = (Told){h, k, I->ntold, I->payer};
    if (++I->ntold * 2 > I->tmask) {
        uint64_t m = 2 * I->tmask + 1; Told *t = calloc(m + 1, sizeof *t);
        for (uint64_t u = 0; u <= I->tmask; u++) if (I->told[u].key) { uint64_t v = I->told[u].key & m; while (t[v].key) v = (v + 1) & m; t[v] = I->told[u]; }
        free(I->told); I->told = t; I->tmask = m;
    }
}
/* the question's values, and how far off they may be */
static void value_of(Inq *I, const Question *q, const double **col, double *y, double *e) {
    if (q->kind == 0) {
        ask(I, col, y); double s[R], m; int n = 0; ALL if (isfinite(y[r])) s[n++] = fabs(y[r]);
        for (int i = 1; i < n; i++) { double v = s[i]; int k = i; while (k && s[k - 1] > v) { s[k] = s[k - 1]; k--; } s[k] = v; }
        m = n ? s[n / 2] : 0; ALL e[r] = 1e-14 * fmax(fabs(y[r]), m); return;
    }
    if (q->kind == 1) { const double *was = col[q->i]; col[q->i] = I->at[q->place]; value_of(I, q->up, col, y, e); col[q->i] = was; return; }
    Row Q, eQ, part[MAXP], ep[MAXP], t; const double *x = col[q->i];
    value_of(I, q->up, col, Q, eQ);
    for (int k = 0; k < q->rule->np; k++) { col[q->i] = I->at[q->rule->place[k]]; value_of(I, q->up, col, part[k], ep[k]); }
    col[q->i] = x;
    backward(q->rule, Q, x, (const Row *)part, y);
    ALL Q[r] += eQ[r]; backward(q->rule, Q, x, (const Row *)part, t); ALL { e[r] = fabs(t[r] - y[r]); Q[r] -= eQ[r]; }
    for (int k = 0; k < q->rule->np; k++) { ALL part[k][r] += ep[k][r]; backward(q->rule, Q, x, (const Row *)part, t); ALL { e[r] += fabs(t[r] - y[r]); part[k][r] -= ep[k][r]; } }
}
static int same(const double *a, const double *ea, const double *b, const double *eb) {
    int n = 0;
    ALL if (isfinite(a[r]) && isfinite(b[r])) { n++; if (!(eb[r] <= SHARP * fabs(b[r])) || !(fabs(a[r] - b[r]) <= 1e-9 * fmax(fabs(a[r]), fabs(b[r])) + 10 * (ea[r] + eb[r]))) return 0; }
        else if (isfinite(a[r]) != isfinite(b[r])) return 0;
    return n >= R / 2;
}
static int usable(const double *y, const double *e) { int n = 0; ALL if (isfinite(y[r]) && isfinite(e[r]) && fabs(y[r]) < 1e200 && e[r] <= SHARP * fabs(y[r])) n++; return n >= R * 3 / 4; }
static double noise(const double *y, const double *e) { double m = 0, s = 0; ALL if (isfinite(y[r])) { m = fmax(m, e[r]); s = fmax(s, fabs(y[r])); } return s > 0 ? m / s : 0; }

/* which of the variables c[0..n) does it answer to? Whole sets are changed at once, and halved */
static int answers_to(Inq *I, const Question *q, const int *c, int n, const double *y, const double *e, int *out, int m, int most, int known) {
    if (!n || m > most || I->left <= 0) return m;
    if (!known) {
        Row z, ez; const double *was[MAXV]; for (int k = 0; k < n; k++) { was[k] = I->col[c[k]]; I->col[c[k]] = I->Y[c[k]]; }
        value_of(I, q, I->col, z, ez); for (int k = 0; k < n; k++) I->col[c[k]] = was[k];
        if (same(y, e, z, ez)) return m;
    }
    if (n == 1) { out[m] = c[0]; return m + 1; }
    int h = n / 2, k = answers_to(I, q, c, h, y, e, out, m, most, 0);
    return answers_to(I, q, c + h, n - h, y, e, out, k, most, k == m);
}

static const double *probe(Inq *I, Question *q, Probe *p, int i, int place) {
    if (!p->has[place]) { const double *was = I->col[i]; I->col[i] = I->at[place]; value_of(I, q, I->col, p->held[place], p->off[place]); I->col[i] = was; p->has[place] = 1; }
    return p->held[place];
}
static void probe_own(Inq *I, Question *q, Probe *p, int i) {
    if (p->hasown) return;
    const double *was = I->col[i]; I->col[i] = I->Y[i]; value_of(I, q, I->col, p->own, p->eown); I->col[i] = was; p->hasown = 1;
}
/* how far off the quantity may be when it is worked out from G and the parts */
static void off_by(const Tree *t, const double *x, const double *G, const double *eG, Row *part, Row *ep, const double *w, double *ew) {
    Row v[MAXN], u, z; ALL u[r] = G[r] + eG[r]; forward(t, 0, x, u, (const Row *)part, z, v); ALL ew[r] = fabs(z[r] - w[r]);
    for (int k = 0; k < t->np; k++) { Row was; memcpy(was, part[k], sizeof was); ALL part[k][r] += ep[k][r]; forward(t, 0, x, G, (const Row *)part, z, v); ALL ew[r] += fabs(z[r] - w[r]); memcpy(part[k], was, sizeof was); }
}
static int without(int *out, const int *a, int n, const int *b, int m) { int z = 0; for (int k = 0; k < n; k++) { int in = 0; for (int u = 0; u < m; u++) in |= b[u] == a[k]; if (!in) out[z++] = a[k]; } return z; }

static int worth_it(Inq *I, const Question *q, Split *out, int n, int known) {       /* the share of the toil that it saves */
    const Mind *M = I->mind; double rest = 0; out->size = 0;
    for (int s = 0; s <= out->rule->np; s++) { if (!out->q[s]) continue; out->size += out->nrel[s]; rest += M->toil[out->nrel[s]] * (known ? M->heavy[out->act * (MAXP + 1) + s] : 1); if (out->nrel[s] >= n) return 0; }
    out->saves = 1 - rest / (M->toil[n] * (q->from >= 0 ? M->heavy[q->from] : 1));
    return I->left > 0;
}
/* do variables i and j matter only together: is the quantity the same with i at the rule's place and j at e(i, j)? */
static int join(Inq *I, Question *q, const Tree *t, int act, const int *rel, int n, int i, int j, Probe *pi, const double *y, const double *e, Split *out) {
    pay(I, t->n); Row u, z, ez, v[MAXN]; const double *xi = I->col[i], *xj = I->col[j], *two[2] = {xi, xj};
    forward(t, two, 0, 0, 0, u, v); ALL if (!isfinite(u[r])) return 0;
    double *w = take(I, 2 * sizeof(Row)); memcpy(w, u, sizeof u);
    I->col[i] = I->at[t->place[0]]; I->col[j] = w; value_of(I, q, I->col, z, ez); I->col[i] = xi; I->col[j] = xj;
    if (!same(y, e, z, ez)) return 0;
    probe_own(I, q, pi, i); two[0] = I->Y[i]; forward(t, two, 0, 0, 0, u, v); ALL if (!isfinite(u[r])) return 0;     /* and once more, with another value of i */
    memcpy(w + R, u, sizeof u); I->col[i] = I->at[t->place[0]]; I->col[j] = w + R; value_of(I, q, I->col, z, ez); I->col[i] = xi; I->col[j] = xj;
    if (!same(pi->own, pi->eown, z, ez)) return 0;
    int known = act < I->mind->nrules, others[MAXV], m = 0; for (int k = 0; k < n; k++) if (rel[k] != i) others[m++] = rel[k];
    Question *g = take(I, sizeof *g); *g = (Question){1, q, i, t->place[0], 0, known ? act * (MAXP + 1) + 1 : -1};
    out->act = act; out->i = i; out->j = j; out->rule = t; out->q[0] = 0; out->q[1] = g; out->nrel[0] = 0; out->rel[0] = 0;
    probe(I, q, pi, i, t->place[0]); int *o = out->rel[1] = take(I, (m + 1) * sizeof(int));
    if (n <= FEW) out->nrel[1] = answers_to(I, g, others, m, pi->held[t->place[0]], pi->off[t->place[0]], o, 0, n, 0); else { memcpy(o, others, m * sizeof(int)); out->nrel[1] = m; }
    return worth_it(I, q, out, n, known);
}
/* does the rule hold for variable i of the question, and what does it leave? */
static int split(Inq *I, Question *q, const Tree *t, int act, const int *rel, int n, int i, Probe *p, const double *y, const double *e, Split *out) {
    if (t->own == 2) { if (n < 2) return 0; int j; do j = rel[below(I, n)]; while (j == i); return join(I, q, t, act, rel, n, i, j, p, y, e, out); }
    pay(I, (3 + 2 * t->np) * t->n);                                  /* to work the rule out, with how far off it may be */
    Row part[MAXP], ep[MAXP], G, eG, z, ez, w, ew, v[MAXN], Q; const double *x = I->col[i]; int bad;
    for (int k = 0; k < t->np; k++) { probe(I, q, p, i, t->place[k]); memcpy(part[k], p->held[t->place[k]], sizeof(Row)); memcpy(ep[k], p->off[t->place[k]], sizeof(Row)); bad = 0; ALL bad += !isfinite(part[k][r]); if (bad > R / 4) return 0; }
    backward(t, y, x, (const Row *)part, G); bad = 0; ALL bad += !isfinite(G[r]); if (bad > R / 4) return 0;
    ALL Q[r] = y[r] + e[r]; backward(t, Q, x, (const Row *)part, eG); ALL eG[r] = fabs(eG[r] - G[r]);
    for (int k = 0; k < t->np; k++) { ALL part[k][r] += ep[k][r]; backward(t, y, x, (const Row *)part, Q); ALL { eG[r] += fabs(Q[r] - G[r]); part[k][r] = p->held[t->place[k]][r]; } }
    if (t->own) {                                                    /* change the variable itself */
        probe_own(I, q, p, i); forward(t, 0, I->Y[i], G, (const Row *)part, w, v); memcpy(z, p->own, sizeof z); memcpy(ez, p->eown, sizeof ez);
        off_by(t, I->Y[i], G, eG, part, ep, w, ew);
    } else {                                                         /* change another one */
        if (n < 2) return 0;
        int j; do j = rel[below(I, n)]; while (j == i);
        const double *was = I->col[j]; I->col[j] = I->Y[j]; value_of(I, q, I->col, z, ez);
        Row pj[MAXP], ej[MAXP]; for (int k = 0; k < t->np; k++) { I->col[i] = I->at[t->place[k]]; value_of(I, q, I->col, pj[k], ej[k]); }
        I->col[i] = x; I->col[j] = was;
        forward(t, 0, x, G, (const Row *)pj, w, v); off_by(t, x, G, eG, pj, ej, w, ew);
    }
    /* what stayed the same has to give the quantity after the change, and sharply */
    int ok = 0; ALL if (isfinite(z[r]) && isfinite(w[r])) { ok++; if (!(ew[r] <= 1e-6 * fabs(z[r])) || !(fabs(z[r] - w[r]) <= 1e-9 * fabs(z[r]) + 10 * (ez[r] + ew[r]))) return 0; }
    if (ok < R * 3 / 4) return 0;
    /* what it leaves. With many variables the lists may name too many: one that does not matter is dropped when it is met */
    int known = act < I->mind->nrules, np = t->np; out->act = act; out->i = i; out->j = -1; out->rule = t;
    Question *g = take(I, (1 + np) * sizeof *g); g[0] = (Question){2, q, i, 0, t, known ? act * (MAXP + 1) : -1};
    for (int s = 0; s < np; s++) g[1 + s] = (Question){1, q, i, t->place[s], 0, known ? act * (MAXP + 1) + 1 + s : -1};
    for (int s = 0; s <= np; s++) out->q[s] = &g[s];
    Row yg, eg; value_of(I, g, I->col, yg, eg); if (!usable(yg, eg)) return 0;
    for (int k = 0; k < np; k++) if (!usable(part[k], ep[k])) ALL if (part[k][r] != 0) return 0;
    int others[MAXV], mo = 0, every[MAXV], me = 0; for (int k = 0; k < n; k++) { if (rel[k] != i) others[mo++] = rel[k]; if (rel[k] != i || !t->own) every[me++] = rel[k]; }
    #define LIST(s) (s ? others : every)
    #define LONG(s) (s ? mo : me)
    #define VALS(s) (s ? p->held[t->place[s - 1]] : yg)
    #define OFFS(s) (s ? p->off[t->place[s - 1]] : eg)
    int thin = -1;
    for (int s = 0; s <= np; s++) {
        int *o = out->rel[s] = take(I, (LONG(s) + 1) * sizeof(int));
        if (n <= FEW) { out->nrel[s] = answers_to(I, &g[s], LIST(s), LONG(s), VALS(s), OFFS(s), o, 0, n, 0); continue; }
        if (np == 0) { memcpy(o, LIST(s), LONG(s) * sizeof(int)); out->nrel[s] = LONG(s); continue; }
        if (thin >= 0) {                                             /* one part is about few variables: does this one still speak of them? */
            int k = without(o, LIST(s), LONG(s), out->rel[thin], out->nrel[thin]); out->nrel[s] = answers_to(I, &g[s], out->rel[thin], out->nrel[thin], VALS(s), OFFS(s), o, k, n, 0); continue; }
        int k = answers_to(I, &g[s], LIST(s), LONG(s), VALS(s), OFFS(s), o, 0, n / 2, 0);
        if (k > n / 2) { memcpy(o, LIST(s), LONG(s) * sizeof(int)); out->nrel[s] = LONG(s); continue; }
        out->nrel[s] = k; thin = s;
        for (int u = 0; u < s; u++) { int m = without(out->rel[u], LIST(u), LONG(u), o, k); out->nrel[u] = answers_to(I, &g[u], o, k, VALS(u), OFFS(u), out->rel[u], m, n, 0); }     /* and those that were seen as full before */
    }
    return worth_it(I, q, out, n, known);
}

/* a sentence for a question of few variables */
static Tree *say_it(Inq *I, Question *q, const int *rel, int n, long long units) {
    int rows = BLOCKS * R, ok = 1; double *x = take(I, rows * n * sizeof(double)), *y = take(I, rows * sizeof(double)), off = 0; const double *was[SAYMOST];
    for (int k = 0; k < n; k++) was[k] = I->col[rel[k]];
    for (int b = 0; b < BLOCKS && ok; b++) {
        Row v, e; for (int k = 0; k < n; k++) I->col[rel[k]] = I->X[b][rel[k]];
        value_of(I, q, I->col, v, e); off = fmax(off, noise(v, e));
        ALL { if (!isfinite(v[r]) || fabs(v[r]) > 1e30) ok = 0; y[b * R + r] = v[r]; for (int k = 0; k < n; k++) x[(b * R + r) * n + k] = I->X[b][rel[k]][r]; }
    }
    for (int k = 0; k < n; k++) I->col[rel[k]] = was[k];
    if (!ok || off > 1e-6) return 0;
    if (units > I->left - SEARCH) units = I->left - SEARCH;
    if (units < 64) return 0;
    long long when = 0, st[6]; int ans[400], len = 0, lev[2], about[1] = {0}, at = 0; double line[2] = {0, 0}, share = 0.15; int room = (int)fmin(1500000, fmax(1000, units * share));
    int f = seek(I->mind->say[n], rows, n, 0, about, x, y, 0, 0, 0, fmin(1e-5, fmax(1e-7, 100 * off)), units, room, room, share, &when, ans, &len, line, lev, st);
    pay(I, SEARCH + when);
    if (f != 1) return 0;
    Tree *t = take(I, sizeof *t); memset(t, 0, sizeof *t); t->root = read_node(I->mind->say[n], ans, len, &at, n, rel, 0, line, t);
    if (t->root < 0) return 0;
    Record *A = I->rec;
    if (A && A->nsent < A->mostsent) { Tree *s = &A->sent[A->nsent]; memset(s, 0, sizeof *s); at = 0; s->root = read_node(I->mind->say[n], ans, len, &at, n, 0, 0, line, s); A->sent_d[A->nsent++] = n; }
    return t;
}

/* look for something that stays the same when one variable changes */
static Tree *look_for(Inq *I, Question *q, const int *rel, int n, long long units, const double *menu, const double *y0, const double *e0, int *which, int *with, int *item) {
    double sum = 0; for (int m = 0; m < NMENU; m++) if (n > 1 || !MENU[m][0]) sum += menu[m];
    double u = unit(I) * sum; int m = 0; for (;; m++) { if (n == 1 && MENU[m][0]) { m = 0; break; } u -= menu[m]; if (u <= 0 || m == NMENU - 1) break; }
    int i = rel[below(I, n)], j = i, np = 0, pl[MAXP];
    if (MENU[m][0]) do j = rel[below(I, n)]; while (j == i);
    *which = i; *with = j; *item = m;
    if (MENU[m][0] == 2) {                                           /* two together: the tongue's proposals, one after the other */
        const double *xi = I->col[i], *xj = I->col[j], *two[2] = {xi, xj}; long long until = I->spent + units; pay(I, SEARCH / 8);
        for (int k = 0; k < I->mind->npair && I->spent < until && I->left > 0; k++) {
            const Tree *t = &I->mind->pair[k]; Row u, z, ez, v[MAXN]; pay(I, t->n); forward(t, two, 0, 0, 0, u, v);
            int bad = 0; ALL bad |= !isfinite(u[r]); if (bad) continue;
            double *w = take(I, sizeof(Row)); memcpy(w, u, sizeof u); I->col[i] = I->at[MENU[m][1]]; I->col[j] = w; value_of(I, q, I->col, z, ez); I->col[i] = xi; I->col[j] = xj;
            if (!same(y0, e0, z, ez)) continue;
            Tree *f = take(I, sizeof *f); *f = *t; f->own = 2; f->np = 1; f->place[0] = MENU[m][1]; return f;
        }
        return 0;
    }
    for (int k = 1; k < 3; k++) if (MENU[m][k] >= 0) pl[np++] = MENU[m][k];
    int rows = 4 * R, d = 1 + np; double x[4 * R * (1 + MAXP)], y[4 * R], off = 0;
    for (int b = 0; b < 4; b++) {                                    /* blocks 0 and 1, 2 and 3 are pairs */
        const double *was[MAXV]; int bad = 0;
        for (int k = 0; k < n; k++) { was[k] = I->col[rel[k]]; if (b >= 2) I->col[rel[k]] = I->X[1][rel[k]]; }
        if (b & 1) I->col[j] = b >= 2 ? I->X[2][j] : I->Y[j];
        const double *xi = I->col[i]; Row v, e; value_of(I, q, I->col, v, e); off = fmax(off, noise(v, e));
        ALL { if (!isfinite(v[r]) || fabs(v[r]) > 1e30) bad = 1; y[b * R + r] = v[r]; x[(b * R + r) * d] = xi[r]; }
        for (int k = 0; k < np && !bad; k++) {
            I->col[i] = I->at[pl[k]]; value_of(I, q, I->col, v, e); off = fmax(off, noise(v, e)); I->col[i] = xi;
            ALL { if (!isfinite(v[r]) || fabs(v[r]) > 1e30) bad = 1; x[(b * R + r) * d + 1 + k] = v[r]; } }
        for (int k = 0; k < n; k++) I->col[rel[k]] = was[k];
        if (bad) return 0;
    }
    if (off > 1e-7) return 0;
    if (units > I->left - SEARCH) units = I->left - SEARCH;
    if (units < 64) return 0;
    long long when = 0, st[6]; int ans[400], len = 0, lev[2], about[MAXP + 1] = {0}, at = 0; double line[2] = {0, 0}, share = 0.3; int room = (int)fmin(1500000, fmax(1000, units * share));
    int f = seek(I->mind->look[np], rows, 1, np, about, x, y, 0, 0, 1, fmin(1e-5, fmax(1e-8, 100 * off)), units, room, room, share, &when, ans, &len, line, lev, st);
    pay(I, SEARCH + when);
    if (f != 1) return 0;
    Tree *t = take(I, sizeof *t); memset(t, 0, sizeof *t); t->root = read_node(I->mind->look[np], ans, len, &at, 1, 0, pl, line, t);
    if (t->root < 0) return 0;
    int used[MAXP] = {0}, to[MAXP] = {0};                            /* only the places that it names */
    for (int k = 0; k < t->n; k++) if (t->op[k] == T_P) used[t->a[k]] = 1;
    for (int k = 0; k < np; k++) if (used[k]) { to[k] = t->np; t->place[t->np++] = pl[k]; }
    for (int k = 0; k < t->n; k++) if (t->op[k] == T_P) t->a[k] = to[t->a[k]];
    t->own = i == j; hang(t);
    return t;
}

static void rank_in(Split *best, int *have, const Split *s) {        /* the best first; the worst is dropped when there are too many */
    if (*have == NBEST && best[NBEST - 1].saves >= s->saves) return;
    int z = *have < NBEST ? (*have)++ : NBEST - 1; while (z > 0 && best[z - 1].saves < s->saves) { best[z] = best[z - 1]; z--; } best[z] = *s;
}
static Known *met(Inq *I, const double *y) {                         /* the same values, the same question */
    uint64_t h = 1469598103934665603ULL; ALL { float f = (float)y[r]; uint32_t u; memcpy(&u, &f, 4); h = (h ^ u) * 0x9E3779B97F4A7C15ULL; h ^= h >> 31; }
    h |= 1; int at = (int)(h & (uint64_t)I->kmask); while (I->known[at].key && I->known[at].key != h) at = (at + 1) & I->kmask;
    if (!I->known[at].key) { if (++I->nknown * 2 > I->kmask) return 0; I->known[at] = (Known){h, 0, 0}; }
    return &I->known[at];
}

static Answer *answer(Inq *I, Question *q, int *rel, int n, const double *y, const double *e);

/* take the split: find out what it leaves, the easier part first */
static Answer *settle(Inq *I, const Split *s) {
    Answer *a = take(I, sizeof *a); memset(a, 0, sizeof *a); a->kind = s->rule->own == 2 ? A_JOIN : A_RULE; a->rule = s->rule; a->act = s->act; a->i = s->i; a->j = s->j;
    int order[MAXP + 1], m = 1 + s->rule->np; for (int k = 0; k < m; k++) order[k] = k;
    for (int k = 1; k < m; k++) for (int z = k; z && s->nrel[order[z]] < s->nrel[order[z - 1]]; z--) { int t = order[z]; order[z] = order[z - 1]; order[z - 1] = t; }
    for (int k = 0; k < m; k++) {
        Row y, e; int o = order[k]; if (!s->q[o]) continue;
        value_of(I, s->q[o], I->col, y, e);
        Answer *b = answer(I, s->q[o], s->rel[o], s->nrel[o], y, e); if (!b) return 0;
        if (o) a->part[o - 1] = b; else a->G = b;
    }
    return a;
}
static Answer *say_as_answer(Inq *I, Tree *u, int act) { Answer *a = take(I, sizeof *a); memset(a, 0, sizeof *a); a->kind = A_SAID; a->said = u; a->act = act; return a; }
static void note_rule(Record *A, const Tree *u, int left) { if (A && A->nfound < A->mostfound) { A->found[A->nfound] = *u; A->left[A->nfound++] = left; } }

static Answer *answer(Inq *I, Question *q, int *rel, int n, const double *y, const double *e) {
    if (n && n <= FEW) { int *o = take(I, n * sizeof(int)); n = answers_to(I, q, rel, n, y, e, o, 0, n, 0); rel = o; }
    if (n == 0) {                                                    /* a number */
        double v[R]; int m = 0; ALL if (isfinite(y[r])) v[m++] = y[r];
        if (!m) return 0;
        if (!usable(y, e)) ALL if (y[r] != 0) return 0;
        for (int i = 1; i < m; i++) { double z = v[i]; int k = i; while (k && v[k - 1] > z) { v[k] = v[k - 1]; k--; } v[k] = z; }
        Answer *a = take(I, sizeof *a); memset(a, 0, sizeof *a); a->num = v[m / 2]; return a;
    }
    if (I->depth > 380 || !usable(y, e)) return 0;
    Known *kn = met(I, y); if (kn && kn->a) return kn->a;
    const Mind *M = I->mind; Record *A = I->rec; I->depth++; I->nodes++; long long start = I->spent;
    int acts = M->nrules + NSAY + NLOOK, c = class_of(n), n0 = n, tries = 0, have = 0, since = 0, kind = q->kind == 0 ? 0 : q->kind == 2 ? 1 : 2; size_t cell = (size_t)kind * NCLASS + c;
    const double *rate = M->rate + ((size_t)(q->from + 1) * NCLASS + c) * acts, *dear = M->dear + c * acts, *doing = M->doing + cell * acts * NSTEP, *menu = M->menu + cell * NMENU;
    double once = ASK; for (const Question *u = q; u->kind; u = u->up) if (u->kind == 2) once *= 1 + u->rule->np;          /* units to work the question out once, if nothing of it was asked before */
    Probe *pr = take(I, n * sizeof(Probe)); memset(pr, 0, n * sizeof(Probe));
    int *ord = take(I, n * sizeof(int)), *next = take(I, acts * sizeof(int)), *fails = take(I, acts * sizeof(int)); memset(next, 0, acts * sizeof(int)); memset(fails, 0, acts * sizeof(int));
    for (int k = 0; k < n; k++) ord[k] = k;
    for (int k = n - 1; k > 0; k--) { int s = below(I, k + 1), t = ord[k]; ord[k] = ord[s]; ord[s] = t; }
    int *rel0 = take(I, n * sizeof(int)), *all = rel; rel = take(I, n * sizeof(int)); memcpy(rel0, all, n * sizeof(int)); memcpy(rel, all, n * sizeof(int));
    unsigned char *gone = take(I, n); memset(gone, 0, n); Split best[NBEST]; Answer *a = 0;

    if (A && A->study && unit(I) < M->curious) {                     /* now and then, before anything else is tried: what would an act do here, whatever its turn? */
        long long u0 = I->spent;
        if (A->nstudy < A->moststudy && M->nrules && unit(I) < 0.6) {                        /* every rule that is known, for one variable */
            int k = below(I, n0), u = 0; probe_own(I, q, &pr[k], rel0[k]);
            if (n == 1 || !same(y, e, pr[k].own, pr[k].eown)) {
                for (int v = 0; v < NPLACE; v++) probe(I, q, &pr[k], rel0[k], v);
                float *row = A->study + (size_t)A->nstudy * (4 + 5 * M->nrules); row[0] = (float)c; row[1] = (float)n; row[2] = (float)q->from; row[3] = (float)((double)(I->spent - u0) / (once * (NPLACE + 1)));
                I->since = I->ntold;                                 /* a rule is charged for what the rules before it had asked for as if it were the only one */
                for (; u < M->nrules && I->left > 0; u++) {
                    I->payer = (uint64_t)A->nstudy * 1000 + u + 1; I->borrowed = 0; Split s; long long v0 = I->spent; int got = split(I, q, &M->rule[u], u, rel, n, rel0[k], &pr[k], y, e, &s); float *z = row + 4 + 5 * u;
                    for (int v = 0; v <= MAXP; v++) z[v] = got && v <= M->rule[u].np ? (float)s.nrel[v] : -1;
                    z[4] = (float)((double)(I->spent - v0 + I->borrowed) / once);
                }
                I->payer = 0;
                if (u == M->nrules) A->nstudy++;
            }
        } else if (A->ntrial < A->mosttrial) {                       /* or one search of a size drawn by lot */
            double *row = A->trial + 8 * A->ntrial; int look = n > SAYMOST || unit(I) < 0.5, most = 0; while (most + 1 < (look ? NLOOK : NSAY) && (4LL << (8 + 2 * (most + 1))) <= I->left) most++;
            long long size = 1LL << (8 + 2 * below(I, most + 1)); row[0] = c; row[1] = n; row[2] = look; row[3] = (double)size; row[5] = 0; row[6] = once; row[7] = q->from;
            if (!look) { Tree *u = say_it(I, q, rel, n, size); if (u) { a = say_as_answer(I, u, M->nrules); row[5] = 1; } }
            else {
                int wh = 0, wi = 0, it = 0; Tree *u = look_for(I, q, rel, n, size, menu, y, e, &wh, &wi, &it); Done *D = A->menus ? &A->menus[cell * NMENU + it] : 0; if (D) D->tried++;
                if (u) { int k = 0; while (rel0[k] != wh) k++; Split s; int got = u->own == 2 ? join(I, q, u, M->nrules + NSAY, rel, n, wh, wi, &pr[k], y, e, &s) : split(I, q, u, M->nrules + NSAY, rel, n, wh, &pr[k], y, e, &s);
                    if (got) { row[5] = fmax(0, s.saves); rank_in(best, &have, &s); if (D && s.saves > 0) D->won += s.saves; }
                    note_rule(A, u, got ? s.size - n : 1000); }
            }
            row[4] = (double)(I->spent - u0); if (I->left > 0) A->ntrial++;
        }
    }
    while (I->left > 0 && !a) {
        int act = -1, step = step_of(tries / n); double top = -1e9;   /* what saves most for what it takes, as far as the mind knows */
        for (int k = 0; k < acts; k++) {
            if (next[k] < 0 || rate[k] < -1e8) continue;
            double takes = dear[k];
            if (k < M->nrules) { const Tree *t = &M->rule[k]; if (t->own == 2) takes += 1; else { const Probe *p = &pr[ord[next[k]]]; takes += t->own ? !p->hasown : 1 + t->np; for (int v = 0; v < t->np; v++) takes += !p->has[t->place[v]]; } }
            else takes = BLOCKS + dear[k] / once;
            double s = rate[k] + M->patience[fails_(fails[k])] + doing[(size_t)k * NSTEP + step] - log(takes + 0.02); if (s > top) { top = s; act = k; }
        }
        if (have && (act < 0 || since >= M->wait)) {                  /* the best split that was seen; if one of its parts is not found out, the next best */
            Split s = best[0]; for (int k = 1; k < have; k++) best[k - 1] = best[k];
            have--; since = 0; a = settle(I, &s); continue; }
        if (act < 0) break;
        Split s; int got = 0, wh = 0; Done *D = A && A->done ? &A->done[(cell * acts + act) * NSTEP + step] : 0; tries++;
        if (act < M->nrules) {
            const Tree *t = &M->rule[act]; int two = t->own == 2, at = next[act], k = ord[at % n0]; if (two && n0 < 2) { next[act] = -1; continue; }
            int k2 = two ? ord[(at % n0 + 1 + at / n0) % n0] : k; if (++next[act] >= (two ? n0 * (n0 - 1) : n0)) next[act] = -1;
            if (gone[k] || gone[k2]) continue;
            if (!pr[k].hasown) { probe_own(I, q, &pr[k], rel0[k]);
                if (n > 1 && same(y, e, pr[k].own, pr[k].eown)) { gone[k] = 1; int z = 0; for (int u = 0; u < n; u++) if (rel[u] != rel0[k]) rel[z++] = rel[u]; n = z; continue; } }     /* it does not matter here */
            if (D) D->tried++;
            got = two ? join(I, q, t, act, rel, n, rel0[k], rel0[k2], &pr[k], y, e, &s) : split(I, q, t, act, rel, n, rel0[k], &pr[k], y, e, &s); if (!got) fails[act]++;
        } else if (act < M->nrules + NSAY) {
            int b = act - M->nrules; next[act] = -1; if (n > SAYMOST || (kn && b < kn->said)) continue;
            if (D) D->tried++;
            Tree *u = say_it(I, q, rel, n, 1LL << (8 + 2 * b));
            if (u) { a = say_as_answer(I, u, act); if (D) D->won++; } else if (kn) kn->said = b + 1;
        } else {
            if (++next[act] >= 3 * n + 3) next[act] = -1;
            fails[act]++; if (D) D->tried++;
            int it = 0, wi = 0; Tree *u = look_for(I, q, rel, n, 1LL << (8 + 2 * (act - M->nrules - NSAY)), menu, y, e, &wh, &wi, &it); Done *E = A && A->menus ? &A->menus[cell * NMENU + it] : 0; if (E) E->tried++;
            if (u) { int k = 0; while (rel0[k] != wh) k++; got = u->own == 2 ? join(I, q, u, act, rel, n, wh, wi, &pr[k], y, e, &s) : split(I, q, u, act, rel, n, wh, &pr[k], y, e, &s); note_rule(A, u, got ? s.size - n : 1000); if (got && E && s.saves > 0) E->won += s.saves; }
        }
        since += have;
        if (!got) continue;
        if (D && s.saves > 0) D->won += s.saves;
        if (s.saves >= M->enough[c]) { a = settle(I, &s); since = 0; } else rank_in(best, &have, &s);
    }
    if (kn && a) kn->a = a;
    I->depth--; double took = (double)(I->spent - start);
    if (A && A->origin && q->from >= 0) { double *z = A->origin + 3 * ((size_t)q->from * NCLASS + c); z[0]++; z[1] += a != 0; z[2] += took; }
    if (A && A->toll) { double *z = A->toll + 4 * c; z[0]++; z[1] += a != 0; z[2] += took; if (a) z[3] += took; }
    return a;
}

/* ---------------------------------------------------------------- the answer as a formula */
static void said_value(const Answer *a, const double **col, double *out) {
    if (a->kind == A_NUM) { ALL out[r] = a->num; return; }
    Row v[MAXN], G, part[MAXP];
    if (a->kind == A_SAID) { forward(a->said, col, 0, 0, 0, out, v); return; }
    if (a->kind == A_JOIN) { const double *two[2] = {col[a->i], col[a->j]}, *was = col[a->j]; forward(a->rule, two, 0, 0, 0, G, v); col[a->j] = G; said_value(a->part[0], col, out); col[a->j] = was; return; }
    said_value(a->G, col, G); for (int k = 0; k < a->rule->np; k++) said_value(a->part[k], col, part[k]);
    forward(a->rule, 0, col[a->i], G, (const Row *)part, out, v);
}
static int write_answer(const Answer *a, double *out, int n, int most) {        /* reading order: kind, then what belongs to it */
    if (n + 5 * MAXN + 9 > most) return n;
    out[n++] = a->kind;
    if (a->kind == A_NUM) { out[n++] = a->num; return n; }
    const Tree *t = a->kind == A_SAID ? a->said : a->rule; out[n++] = a->i; out[n++] = t->np; out[n++] = t->n; out[n++] = t->root;
    for (int i = 0; i < t->n; i++) { out[n++] = t->op[i]; out[n++] = t->a[i]; out[n++] = t->b[i]; out[n++] = t->num[2 * i]; out[n++] = t->num[2 * i + 1]; }
    if (a->kind == A_JOIN) { out[n++] = a->j; n = write_answer(a->part[0], out, n, most); }
    if (a->kind == A_RULE) { n = write_answer(a->G, out, n, most); for (int k = 0; k < t->np; k++) n = write_answer(a->part[k], out, n, most); }
    return n;
}

/* Returns 1: answered, and right at 128 fresh points; 0: no answer; -1: answered and wrong.
 * result: units, values asked, questions, length of the answer, variables that matter, looked up, nanoseconds of the world, nanoseconds in all */
int inquire(const Law *law, const Mind *mind, const double *lo, const double *hi, long long purse, uint64_t seed, Record *rec, double *text, int mosttext, long long *result) {
    if (law->d > MAXV || law_room(law) > 590) return -2;
    struct timespec t0, t1; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t0);
    Inq *I; if (posix_memalign((void **)&I, 64, sizeof *I)) return -2;
    memset(I, 0, sizeof *I); I->law = law; I->mind = mind; I->rec = rec; I->d = law->d; I->left = purse;
    I->tmask = 1023; I->told = calloc(1024, sizeof(Told)); I->kmask = 4095; I->known = calloc(4096, sizeof(Known));
    uint64_t z = seed; for (int i = 0; i < 4; i++) { z += 0x9E3779B97F4A7C15ULL; uint64_t v = z; v = (v ^ (v >> 30)) * 0xBF58476D1CE4E5B9ULL; v = (v ^ (v >> 27)) * 0x94D049BB133111EBULL; I->rng[i] = v ^ (v >> 31); }
    int d = law->d, ret = 0;
    for (int b = 0; b <= BLOCKS; b++) { Row *t = take(I, d * sizeof(Row)); for (int j = 0; j < d; j++) ALL t[j][r] = lo[j] + (hi[j] - lo[j]) * unit(I); if (b < BLOCKS) I->X[b] = t; else I->Y = t; }
    for (int p = 0; p < NPLACE; p++) ALL I->at[p][r] = PLACE[p];
    for (int j = 0; j < d; j++) I->col[j] = I->X[0][j];
    Question root = {0, 0, 0, 0, 0, -1}; Row y, e; value_of(I, &root, I->col, y, e);
    int *c = take(I, d * sizeof(int)), *rel = take(I, d * sizeof(int)); for (int j = 0; j < d; j++) c[j] = j;
    int n = answers_to(I, &root, c, d, y, e, rel, 0, d, 0); Answer *a = 0;
    while (!a && I->left > 0) { long long was = I->spent; a = answer(I, &root, rel, n, y, e); if (I->spent - was < 100) break; }      /* when all has been tried: again, looks go other ways */
    clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t1);
    result[0] = I->spent; result[1] = I->asked; result[2] = I->nodes; result[3] = 0; result[4] = n; result[5] = I->again; result[6] = I->world; result[7] = (t1.tv_sec - t0.tv_sec) * 1000000000LL + (t1.tv_nsec - t0.tv_nsec);
    if (a) {                                                         /* the examiner */
        int off = 0, m = 0; double size = 0; ret = 1;
        for (int k = 0; k < 8; k++) {
            Row *t = take(I, d * sizeof(Row)), u, v; for (int j = 0; j < d; j++) { ALL t[j][r] = lo[j] + (hi[j] - lo[j]) * unit(I); I->col[j] = t[j]; }
            law_value(law, I->col, u); said_value(a, I->col, v);
            ALL if (isfinite(u[r])) { size += fabs(u[r]); m++; if (!(fabs(u[r] - v[r]) <= 1e-5 * fmax(fabs(u[r]), 1e-2 * size / m))) off++; }
        }
        if (off > 2) ret = -1;
        if (text) result[3] = write_answer(a, text, 0, mosttext);
    }
    for (Block *b = I->mem; b;) { Block *x = b->next; free(b); b = x; }
    free(I->told); free(I->known); free(I);
    return ret;
}
long long inquire_sizeof(int k) {
    const long long s[] = {sizeof(Tree), sizeof(Mind), sizeof(Record), MAXN, MAXP, NPLACE, NSAY, NLOOK, NMENU, SAYMOST, NCLASS, NSTEP, MAXV, R, ASK, SEARCH};
    return k < (int)(sizeof s / sizeof *s) ? s[k] : -1;
}
