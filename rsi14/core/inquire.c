/* RSI-14: an inquiry into one quantity, from its values alone, by a mind that remembers. See rsi14/README.md.
 *
 * The system may ask for the quantity at any values of the variables. A *question* is the quantity itself, or a question with one variable held at a place, or something made of these. What can be done
 * with a question:
 *   know   it may be something that was found out before, under whatever names (recall.c, wholes.c): a *form*. Everything that is found out becomes one, so the acts of the mind have no end;
 *   say    look for a sentence that gives it (seek.c);
 *   look   change one variable, and look for something made of the quantity (once), of one variable and of the quantity with that variable held at places, that stays the same (seek.c, rows in pairs).
 *          What was found is a *rule*: quantity = h(G, x, parts), with G what stays the same. Or let the variable take 16 values on each of 4 lines and leave two numbers open on every line. Or look for a
 *          rule without a G. Or change two variables together so that the quantity stays the same, or the same up to something made of the two: put x at a place and y at e(x, y), an expression that the
 *          tongue proposes. If that is so at all values, the two matter only together: a rule as well, a *join*;
 *   rule   try whether a rule that is known already holds here for one of the variables.
 * A rule that holds leaves questions with fewer variables: G and the parts that it names. A question without variables is a number, and so the quantity is found out when all that is left are sentences,
 * numbers and forms that are known. Which of these is done first is up to the *mind*: what it expects every act to save, for a question of that size that came about in that way, over what the act takes.
 * It always works where the cheapest way to the end leads, as far as it knows; what was tried in vain makes a question dearer. Before it gives an answer it tries it at new points, and if it is wrong there
 * it finds the part that is wrong, gives that up and goes on.
 *
 * What is counted. One unit is one elementary operation on one list of values (seek.c). 16 values of the quantity cost ASK units; what was asked before is written down, and to look it up costs one unit
 * for 16 variables. To begin a search costs SEARCH units, and to work a rule or a form out one unit for every operation. The checks at the very end are not counted: they are the examiner's.
 *
 * Nothing in this file changes while the system lives, and it is the same for every arm of the experiment. What changes is the Mind.
 */
#include "../../rsi12/core/seek.c"
#include <time.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>

#define R 16                                   /* values that are asked for at a time */
#define ASK 64                                 /* units for them */
#define SEARCH 2048                            /* units to begin a search */
#define MAXN 96                                /* symbols in a rule or a sentence */
#define MAXP 6                                 /* what a rule leaves next to a G */
#define LOOKP 3                                /* places that a rule names that a look found */
#define WIDE (MAXP + 2)                        /* numbers that a study has for a rule */
#define NPLACE 4
#define NSAY 9                                 /* say, with 2^8, 2^10 .. 2^24 units */
#define NLOOK 7                                /* look, with 2^8, 2^10 .. 2^20 units */
#define NMENU 46                               /* what a look changes and holds: the variable itself (0), another one (1) or two together (2), and which places; 3: nothing need be left over */
#define SAYMOST 8                              /* variables of a question that can be said at once */
#define NCLASS 10                              /* questions by the number of their variables */
#define BLOCKS 6
#define MAXV 400
#define FEW 12                                 /* with no more variables than this it is always found out which of them matter */
#define NSTEP 6                                /* steps of "how much was tried here before" */
#define NALT 10                                /* splits of a question that are kept in mind */
#define MOSTSOLVED 400
#define ROWS 4                                 /* values by which it is judged whether a variable matters */
#define DOGGED 4.0                             /* units that a question is expected to take beyond what was expected, for every unit that was spent on it in vain */
#define SHARP 1e-5                             /* a value that may be off by more than this, relative to itself, is no value */
#define ALL for (int r = 0; r < R; r++)
static const double PLACE[NPLACE] = {0.0, 1.0, 2.0, 1e18};
static const signed char MENU[NMENU][3] = {     /* what changes; two places, -1: none */
    {0,-1,-1}, {0,0,-1}, {0,1,-1}, {0,2,-1}, {0,3,-1}, {0,0,1}, {0,0,2}, {0,0,3}, {0,1,2}, {0,1,3}, {0,2,3},
    {1,0,-1}, {1,1,-1}, {1,2,-1}, {1,3,-1}, {1,0,1}, {1,0,2}, {1,0,3}, {1,1,2}, {1,1,3}, {1,2,3}, {2,0,-1}, {2,1,-1}, {2,2,-1},
    {3,0,-1}, {3,1,-1}, {3,2,-1}, {3,3,-1}, {3,0,1}, {3,0,2}, {3,0,3}, {3,1,2}, {3,1,3}, {3,2,3},
    {4,-1,-1}, {4,0,-1}, {4,1,-1}, {4,2,-1}, {4,3,-1}, {4,0,1}, {4,0,2}, {4,0,3}, {4,1,2}, {4,1,3}, {4,2,3}, {5,-1,-1}};    /* 4: the variable takes 16 values on each of 4 lines, and two numbers are left over on every line */

typedef double Row[R];

/* ---------------------------------------------------------------- the world: a quantity as a list of operations, each on what came before it */
#define NUMBERS 1000000                        /* what an operation is done with: a >= 0 the result of operation a, -1 - a a variable, -NUMBERS - a a number */
typedef struct { int n, d, root, solve, sense; const int *code; const double *num; } Law;      /* code: rows of operation and two arguments; num: every number 16 times. solve >= 0: what is asked for is the value of this
                                                                  * variable at which the formula is nothing (sense 1: it is positive below that, -1: negative); sense 2, 3: see vessel.c */
enum { L_ADD = 2, L_SUB, L_MUL, L_DIV, L_POW, L_NEG, L_EXP, L_LN, L_SQRT, L_SIN, L_COS, L_TAN, L_TANH, L_ABS, L_ASIN, L_ACOS };
static __thread Row *LV; static __thread int LVROOM;
static void law_value(const Law *w, const double *const *col, double *out) {
    if (w->n > LVROOM) { free(LV); if (posix_memalign((void **)&LV, 64, (size_t)w->n * sizeof(Row))) abort(); LVROOM = w->n; }
    #define ARG(a) ((a) >= 0 ? (const double *)LV[a] : (a) > -NUMBERS ? col[-1 - (a)] : w->num + R * (-NUMBERS - (a)))
    for (int i = 0; i < w->n; i++) {
        const int *c = w->code + 3 * i; const double *x = ARG(c[1]), *y = c[0] <= L_POW ? ARG(c[2]) : x; double *z = LV[i];
        switch (c[0]) {
            case L_ADD: ALL z[r] = x[r] + y[r]; break; case L_SUB: ALL z[r] = x[r] - y[r]; break; case L_MUL: ALL z[r] = x[r] * y[r]; break; case L_DIV: ALL z[r] = x[r] / y[r]; break;
            case L_POW: {                                            /* powers with a number are mostly squares and cubes */
                double p = c[2] <= -NUMBERS ? y[0] : 0;
                if (p == 2) ALL z[r] = x[r] * x[r]; else if (p == 3) ALL z[r] = x[r] * x[r] * x[r]; else if (p == 4) ALL { double s = x[r] * x[r]; z[r] = s * s; } else if (p == 0.5) ALL z[r] = sqrt(x[r]); else ALL z[r] = pow(x[r], y[r]);
            } break;
            case L_NEG: ALL z[r] = -x[r]; break; case L_EXP: ALL z[r] = exp(x[r]); break; case L_LN: ALL z[r] = log(x[r]); break; case L_SQRT: ALL z[r] = sqrt(x[r]); break;
            case L_SIN: ALL z[r] = sin(x[r]); break; case L_COS: ALL z[r] = cos(x[r]); break; case L_TAN: ALL z[r] = tan(x[r]); break;
            case L_TANH: ALL z[r] = tanh(x[r]); break; case L_ASIN: ALL z[r] = asin(x[r]); break; case L_ACOS: ALL z[r] = acos(x[r]); break; default: ALL z[r] = fabs(x[r]);
        }
    }
    memcpy(out, ARG(w->root), sizeof(Row));
}

/* Where does it balance? For every row the value of variable w->solve between 1e-80 and 1e80 at which the formula changes its sign: 0 or without bound if it does not. Brackets first, then the false position, and halves of
 * the logarithm when that is slow */
static void balance(const Law *w, const double *const *all, double *out) {
    static const double FAR_[] = {1e1, 1e3, 1e8, 1e20, 1e40, 1e80}; const double *col[MAXV]; int j = w->solve; memcpy(col, all, w->d * sizeof *col);
    Row x __attribute__((aligned(64))), f, lo, hi, a, b, was; signed char side[R], state[R]; double s = w->sense; col[j] = x; int left = 0;
    ALL x[r] = 1; law_value(w, col, f);
    ALL { f[r] *= s; state[r] = 0; side[r] = 0; if (isnan(f[r])) { out[r] = NAN; state[r] = 2; } else { lo[r] = hi[r] = 1; a[r] = b[r] = f[r]; left++; } }
    for (int k = 0; k < 6 && left; k++) {
        ALL x[r] = state[r] ? 1 : f[r] > 0 ? FAR_[k] : 1 / FAR_[k]; Row g; law_value(w, col, g);
        ALL if (!state[r]) { double v = g[r] * s; if (isnan(v)) { out[r] = NAN; state[r] = 2; left--; }
            else if (f[r] > 0) { if (v > 0) { lo[r] = x[r]; a[r] = v; } else { hi[r] = x[r]; b[r] = v; state[r] = 1; left--; } } else { if (v < 0) { hi[r] = x[r]; b[r] = v; } else { lo[r] = x[r]; a[r] = v; state[r] = 1; left--; } } }
    }
    int n = 0; ALL { if (!state[r]) { out[r] = f[r] > 0 ? INFINITY : f[r] < 0 ? 0 : NAN; state[r] = 2; } n += state[r] == 1; was[r] = 1e300; }
    for (int k = 0; k < 120 && n; k++) {
        ALL {
            if (state[r] != 1) { x[r] = 1; continue; }
            double wide = hi[r] / lo[r], c = !isfinite(a[r]) || !isfinite(b[r]) ? 0 : lo[r] + a[r] * (hi[r] - lo[r]) / (a[r] - b[r]);
            if (k % 3 == 2) { if (wide > 1.5 && log(wide) > 0.5 * was[r]) c = 0; was[r] = log(wide); }
            if (!(c > lo[r] && c < hi[r])) c = wide > 1.001 ? sqrt(lo[r]) * sqrt(hi[r]) : 0.5 * (lo[r] + hi[r]);
            x[r] = c;
        }
        Row g; law_value(w, col, g);
        ALL if (state[r] == 1) {
            double v = g[r] * s, c = x[r]; if (isnan(v)) { out[r] = NAN; state[r] = 2; n--; continue; }
            if (v == 0 || c <= lo[r] || c >= hi[r] || hi[r] - lo[r] <= 2.3e-16 * hi[r]) { out[r] = c; state[r] = 2; n--; continue; }
            if (v > 0) { if (fabs(c - lo[r]) <= 1e-16 * c) { out[r] = c; state[r] = 2; n--; continue; } lo[r] = c; a[r] = v; if (side[r] == 1) b[r] *= 0.5; side[r] = 1; }
            else { if (fabs(hi[r] - c) <= 1e-16 * c) { out[r] = c; state[r] = 2; n--; continue; } hi[r] = c; b[r] = v; if (side[r] == -1) a[r] *= 0.5; side[r] = -1; }
        }
    }
    ALL if (state[r] == 1) out[r] = hi[r] - lo[r] <= 1e-13 * hi[r] ? 0.5 * (lo[r] + hi[r]) : NAN;
}
#include "vessel.c"
static void world_value(const Law *w, const double *const *col, double *out) { if (w->solve < 0) law_value(w, col, out); else if (w->sense == 2 || w->sense == 4) course(w, col, out); else if (w->sense == 3) total(w, col, out); else balance(w, col, out); }
int world_values(const Law *w, const double *x, double *y) { const double *col[MAXV]; Row *c; if (posix_memalign((void **)&c, 64, w->d * sizeof(Row))) return -1; memcpy(c, x, w->d * sizeof(Row)); for (int j = 0; j < w->d; j++) col[j] = c[j]; world_value(w, col, y); free(c); return 0; }
/* Has the formula one balance in variable j at every one of m rows (x: [variable][m], m a multiple of 16), between 1e-4 and 1e4, and always the same way round? 1 or -1: the sense; 0: no */
int one_balance(const Law *w, int j, const double *x, int m) {
    Row *c; if (posix_memalign((void **)&c, 64, (w->d + 1) * sizeof(Row))) return 0; const double *col[MAXV]; int sense = 0;
    for (int b = 0; b < m; b += R) {
        for (int k = 0; k < w->d; k++) { memcpy(c[k], x + (size_t)k * m + b, sizeof(Row)); col[k] = c[k]; } col[j] = c[w->d]; Row last, y; int turns[R] = {0};
        for (int g = 0; g <= 60; g++) {                              /* 1e-6 .. 1e6 */
            double v = pow(10, -6 + g * 0.2); ALL c[w->d][r] = v; law_value(w, col, y);
            ALL { if (!isfinite(y[r]) || y[r] == 0) { free(c); return 0; } int up = y[r] > 0 ? 1 : -1; if (!g) { if (!sense) sense = up; if (up != sense) { free(c); return 0; } } else if ((last[r] > 0) != (y[r] > 0)) { turns[r]++; if (g <= 10 || g > 50) { free(c); return 0; } } last[r] = y[r]; }
        }
        ALL if (turns[r] != 1) { free(c); return 0; }
    }
    free(c); return sense;
}

/* ---------------------------------------------------------------- sentences and rules, in elementary symbols */
#define T_X (-1)                               /* a[i]: which variable (sentences); the variable of the rule; in a join 0: the one that is put at a place, 1: the one that takes both over */
#define T_G (-2)                               /* what stays the same */
#define T_P (-3)                               /* a[i]: which of the rule's places */
#define T_LINE (-4)                            /* num[2i] * a + num[2i+1] */
#define T_NUM (-5)
#ifdef PERFECT
#define T_HOLD (-6)                             /* a sum of a relation (a) and the power of the quantity that it goes with (b) */
#define T_ROOT (-7)                             /* where the a sums that stand before it, each times its power of z, come to nothing together (core/change.c) */
static void root_of(int m, const double *const *s, const int *b, double *out);
static double EXACT; void exact_set(double x) { EXACT = x; }      /* how far off the value of a level is taken to be, in 1e-15; 0: 1e-12, as it was written */
static int RAISED; void raised_set(int k) { RAISED = k; }      /* the highest power of the quantity that a relation may hold: a limit raised by hand; 0: as it was, two */
#endif
typedef struct { int n, root, root2, np, own, place[MAXP], op[MAXN], a[MAXN], b[MAXN], on[MAXN]; double num[2 * MAXN]; } Tree;
/* own 1: the variable that changed is the rule's; 0: another; 2: a join, and the tree is e(x, y), with root2 >= 0 the quantity made of the joined value (T_P 0), x and y; 3: a rule without a G: the quantity from x and the
 * parts alone. on[i]: hangs on G */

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

static int place_in(Tree *o, int p) { for (int k = 0; k < o->np; k++) if (o->place[k] == p) return k; if (o->np == LOOKP) return -1; o->place[o->np] = p; return o->np++; }
/* the quantity from G, x and the parts; or a sentence's value from the variables */
static void forward(const Tree *t, const double *const *col, const double *x, const double *G, const Row *part, double *out, Row *v) {
    for (int i = 0; i < t->n; i++) {
        int o = t->op[i]; double *z = v[i]; const double *a = v[t->a[i] < MAXN ? t->a[i] : 0], *b = v[t->b[i]];
        if (o == T_X) memcpy(z, col ? col[t->a[i]] : x, sizeof(Row));
        else if (o == T_G) { if (G) memcpy(z, G, sizeof(Row)); }
        else if (o == T_P) memcpy(z, part[t->a[i]], sizeof(Row));
        else if (o == T_NUM) ALL z[r] = t->num[2 * i];
        else if (o == T_LINE) ALL z[r] = t->num[2 * i] * a[r] + t->num[2 * i + 1];
#ifdef PERFECT
        else if (o == T_HOLD) ALL z[r] = 0;
        else if (o == T_ROOT) { const double *part_[16]; int power[16], m = t->a[i]; for (int k = 0; k < m; k++) { part_[k] = v[t->a[i - m + k]]; power[k] = t->b[i - m + k]; } root_of(m, part_, power, z); }
#endif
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

#include "wholes.c"

/* ---------------------------------------------------------------- the mind, the inquiry */

/* Acts are numbered: the rules, then say with every size, then look with every size. `origin` of a question: 0 for the quantity itself and for what a rule left
 * that is not in the library, 1 + rule * (MAXP + 1) + part for part `part` (0: G) of a rule of the library. `kind`: 0 the quantity itself, 1 a G, 2 a part held. */
typedef struct {
    int nrules; const Tree *rule;
    const Tongue *say[SAYMOST + 1], *look[LOOKP + 1];
    int npair; const Tree *pair;                /* what the tongue says first about two variables: proposals for joins */
    int nmore; const Tree *more;                /* and what it says about a joined value and two variables: proposals for joins up to something made of the variables */
    const double *rate;                         /* [origin][class][act]: logarithm of the share of the question's toil that the act is expected to save; below -1e8: never */
    const double *doing;                        /* [kind][class][act][step]: added to it, for what doing it has shown, by how much was tried here before */
    const double *patience;                     /* [step]: added to it, by how often the act has failed here */
    const double *dear;                         /* [class][act]: what a rule takes next to the probes, in times that the question has to be worked out; units of search for the others */
    const double *menu;                         /* [kind][class][menu]: how often a look takes this one */
    const double *toil;                         /* [n]: units that a question of n variables is expected to take */
    const double *enough;                       /* [class]: a split that saves this share of the toil is taken at once */
    Store whole[2];                             /* what was found out once: before, and since the last pause */
    double curious;                             /* chance to study an act out of its turn */
    int nitem; const signed char *item; const double *itemw; double invent;     /* sets of terms that the system made: [nitem][12] how many, then their codes; how often each is taken; chance to try a new one */
    long long relates;                          /* are questions of one inquiry held against one another? */
    const double *shake;                        /* [class][act]: added to rate, so that the order of acts is not always the same; or 0 */
} Mind;
static int remembers(const Mind *M) { return M->whole[0].n + M->whole[1].n > 0; }
struct Answer; struct Order;
typedef struct Question { int kind; struct Question *up; int i, place; const Tree *rule; int from; const struct Answer *known[MAXP]; double sure[MAXP]; int size[MAXP]; struct Order *order; struct Question *other; int how; struct Last *last; } Question;    /* 0: the quantity; 1: held; 2: made. from: origin - 1. known: parts that were found out already, how far off they may be, and the operations in them */
enum { A_NUM = 0, A_SAID, A_RULE, A_JOIN, A_WHOLE, A_TRUE, A_LOOP };      /* A_TRUE, A_LOOP: only in a core that was compiled with -DPERFECT (core/perfect.c, core/change.c) */
typedef struct Answer { int kind; double num, shift; Tree *said; const Tree *rule; int act, i, j; struct Answer *G, *part[MAXP]; const Form *form; const int *who; char wrong; const struct Question *told; const struct Plain *plain; } Answer;      /* a whole: num * form + shift, with variable who[r] in place r */
typedef struct { double tried, won; } Done;     /* won: the share of the toil that the act saved, summed over its tries */
typedef struct Block { struct Block *next; size_t used; char room[]; } Block;
typedef struct { uint64_t key; double *y; uint64_t when, payer; } Told;     /* when: the how manieth question to the world it was; payer: the rule in a study that was last charged for it */
struct Node; typedef struct { uint64_t key; struct Node *node; } Known;      /* a question that was met before */
typedef struct { int act, i, j, size; double saves; int nrel[MAXP + 1]; int *rel[MAXP + 1]; char seen[MAXP + 1]; Question *q[MAXP + 1]; const Tree *rule; struct Node *kid[MAXP + 1]; char bad; double paid; } Split;     /* seen: every variable of the part was tried */
typedef struct { Row held[NPLACE], off[NPLACE], own, eown; signed char has[NPLACE], hasown, spots;
} Probe;

typedef struct {                                /* what an inquiry leaves for the archive; any of the pointers may be 0 */
    Done *done, *menus;                         /* [kind][class][act][step], [kind][class][menu] */
    double *toll, *origin;                      /* [class][4]: questions, answers, units, units of those answered; [rule][part][class][3]: questions, answers, units */
    Tree *found; int *left; int mostfound, nfound;   /* rules that were found, and variables that they left less those that there were */
    Tree *sent; int *sent_d; int mostsent, nsent;    /* sentences that were found, and of how many variables */
    float *study; int moststudy, nstudy;        /* rows: class, variables, origin - 1, share of the probes that had to be asked; for every rule how many variables each of its parts has left (-1: did not hold), and what it took */
    int *recalled; int mostrecalled, nrecalled;      /* forms that were known again */
    double *wholes; long long mostwholes, nwholes;      /* what was found out, as expressions over places (write_whole) */
    float *items; int mostitems, nitems;        /* rows of 26: the set of terms that was tried (12), the terms of the relation that closed (12: how many, codes), did it hold, share of the toil saved */
    double *open; long long mostopen, nopen;    /* questions that were left open, with their print and the way to them (write_open) */
    double *trial; int mosttrial, ntrial;       /* rows of 8: class, variables, say 0 or look 1, units allowed, units taken, share of the toil saved, units to work the question out once, origin - 1 */
} Record;

typedef struct {
    const Law *law; const Mind *mind; Record *rec; int d; long long left, spent, asked, again, world; uint64_t rng[4];
    const double *lo, *hi; double *spot[MAXP][MAXV]; Row *X[BLOCKS], *Y; Row at[NPLACE];         /* tables: X[b][j]: values of variable j; Y: others to change to */
    const double *col[MAXV]; Block *mem; int depth, nodes;
    Told *told; uint64_t tmask, ntold; uint64_t since, payer, studies; long long borrowed;     /* in a study: the rule that is tried now, and what it took from what the rules before it had asked (questions from `since` on) */
    struct Node *solved[MOSTSOLVED]; int nsolved; long long nrelated, frelated;
    Known *known; int kmask, nknown; struct Node *all; int plain;       /* plain: nothing that was found out is used instead of asking */
} Inq;

static void *take(Inq *I, size_t n) {
    n = (n + 63) & ~(size_t)63;
    if (!I->mem || I->mem->used + n > (1u << 20)) { size_t want = n > (1u << 20) ? n : (1u << 20); Block *b = malloc(sizeof(Block) + want + 64); b->next = I->mem; b->used = 0; I->mem = b; }
    void *p = (void *)(((uintptr_t)I->mem->room + 63) & ~(uintptr_t)63); p = (char *)p + I->mem->used; I->mem->used += n; return p;
}
static uint64_t next64(Inq *I) { uint64_t *s = I->rng, r = ((s[1] * 5) << 7 | (s[1] * 5) >> 57) * 9, t = s[1] << 17; s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = s[3] << 45 | s[3] >> 19; return r; }
static double unit(Inq *I) { return (double)(next64(I) >> 11) * 0x1p-53; }
static int below(Inq *I, int n) { return (int)(unit(I) * n); }
#ifdef PERFECT
static __thread Inq *NOW; static __thread int FREE;                   /* the oracle (core/perfect.c) asks without paying, and nobody hears what it is told */
static void pay(Inq *I, long long u) { if (FREE) return; I->left -= u; I->spent += u; }
#else
static void pay(Inq *I, long long u) { I->left -= u; I->spent += u; }
#endif
static int class_of(int n) { return n <= 1 ? 0 : n == 2 ? 1 : n == 3 ? 2 : n == 4 ? 3 : n <= 6 ? 4 : n <= 9 ? 5 : n <= 14 ? 6 : n <= 24 ? 7 : n <= 49 ? 8 : 9; }
static int step_of(int n) { int k = 0; for (; n > 0 && k < NSTEP - 1; n = (n - 1) / 2) k++; return k; }       /* 0; 1, 2; 3 .. 6; 7 .. 14; 15 .. 30; more */
static int fails_(int n) { return n < 2 ? n : n < 4 ? 2 : n < 8 ? 3 : n < 16 ? 4 : 5; }

static void grow_told(Inq *I) {
    uint64_t m = 2 * I->tmask + 1; Told *t = calloc(m + 1, sizeof *t);
    for (uint64_t u = 0; u <= I->tmask; u++) if (I->told[u].key) { uint64_t v = I->told[u].key & m; while (t[v].key) v = (v + 1) & m; t[v] = I->told[u]; }
    free(I->told); I->told = t; I->tmask = m;
}
#ifdef PERFECT
static __thread int ACTS_STOP;                                       /* an act that is only tried (core/price.c) stops when the purse is empty */
static void world_kept(const Law *w, const double *const *col, double *out);
#endif
/* 16 values of the quantity: asked for, or looked up when the very same were asked before */
static void ask(Inq *I, const double **col, double *y) {
#ifdef PERFECT
    if (FREE) { world_value(I->law, col, y); return; }
#endif
    uint64_t h = 1469598103934665603ULL; for (int j = 0; j < I->d; j++) { h = (h ^ (uint64_t)(uintptr_t)col[j]) * 0x9E3779B97F4A7C15ULL; h ^= h >> 29; }
    h |= 1; uint64_t at = h & I->tmask; while (I->told[at].key && I->told[at].key != h) at = (at + 1) & I->tmask;
    if (I->told[at].key) {
        memcpy(y, I->told[at].y, sizeof(Row)); pay(I, 1 + I->d / 16); I->again++;
        if (I->payer && I->told[at].when >= I->since && I->told[at].payer != I->payer) { I->borrowed += ASK - 1 - I->d / 16; I->told[at].payer = I->payer; }
        return;
    }
#ifdef PERFECT
    if (ACTS_STOP) { world_kept(I->law, col, y); pay(I, ASK); I->asked += R; double *k = take(I, sizeof(Row)); memcpy(k, y, sizeof(Row)); I->told[at] = (Told){h, k, I->ntold, I->payer}; if (++I->ntold * 2 > I->tmask) grow_told(I); return; }
#endif
    struct timespec t0, t1; clock_gettime(CLOCK_MONOTONIC, &t0); world_value(I->law, col, y); clock_gettime(CLOCK_MONOTONIC, &t1);
    I->world += (t1.tv_sec - t0.tv_sec) * 1000000000LL + (t1.tv_nsec - t0.tv_nsec); pay(I, ASK); I->asked += R;
    double *k = take(I, sizeof(Row)); memcpy(k, y, sizeof(Row)); I->told[at] = (Told){h, k, I->ntold, I->payer};
    if (++I->ntold * 2 > I->tmask) grow_told(I);
}
static void said_value(const Answer *a, const double **col, double *out);
#ifdef PERFECT
static void made_value(Inq *I, const Question *q, const double **col, double *y, double *e);
#endif
/* units to work the question out once */
static double cost_of(const Question *q) {
    if (q->kind == 0) return ASK;
    double c = cost_of(q->up); if (q->kind == 1) return c;
    if (q->kind == 5) return 7 * c;                                  /* made by a change (core/change.c) */
    if (q->kind == 4) return c * q->rule->np + q->rule->np * q->rule->np;
    if (q->kind == 3) return c + (q->known[0] && !q->known[0]->wrong ? q->size[0] : cost_of(q->other));
    double z = c; for (int k = 0; k < q->rule->np; k++) z += q->known[k] && !q->known[k]->wrong ? q->size[k] : c;
    return z;
}
/* a question made of two, u and k: 0: u / k, 1: u * k, 2: u - k, 3: u + k */
static void related(int how, double u, double eu, double k, double ek, double *y, double *e) {
    if (how == 0) { *y = u / k; *e = (eu + fabs(*y) * ek) / fabs(k); } else if (how == 1) { *y = u * k; *e = eu * fabs(k) + ek * fabs(u); }
    else { *y = how == 2 ? u - k : u + k; *e = eu + ek; }
}
/* ---- a relation between terms f(x) * Q^b that holds whatever x is: its numbers are questions about the other variables */
#define NF 8
static double term_f(int f, double x) { switch (f) { case 0: return 1; case 1: return x; case 2: return x * x; case 3: return x * x * x; case 4: return x * x * x * x; case 5: return log(x); case 6: return 1 / x; default: return exp(x); } }
static double term_q(int b, double y) { return b == 0 ? 1 : b == 1 ? y : y * y; }
static double term_dq(int b, double y) { return b == 0 ? 0 : b == 1 ? 1 : 2 * y; }
#ifdef PERFECT                                                       /* codes from 64 on: powers of the quantity up to the fifteenth */
#define F_OF(c) ((c) < 64 ? (c) >> 2 : ((c) - 64) >> 4)
#define B_OF(c) ((c) < 64 ? (c) & 3 : ((c) - 64) & 15)
static double raised_to(double y, int b) { double z = 1; for (; b; b >>= 1, y *= y) if (b & 1) z *= y; return z; }
#define term_q(b, y) ((b) < 3 ? term_q(b, y) : raised_to(y, b))
#define term_dq(b, y) ((b) < 3 ? term_dq(b, y) : (b) * raised_to(y, (b) - 1))
#else
#define F_OF(c) ((c) >> 2)
#define B_OF(c) ((c) & 3)
#endif
static const double *spot(Inq *I, int i, int j) {                    /* a few values of every variable that are always the same */
    static const double AT_[MAXP] = {0.06, 0.94, 0.43, 0.71, 0.22, 0.58};
    if (!I->spot[j][i]) { double *w = take(I, sizeof(Row)), v = I->lo[i] + (I->hi[i] - I->lo[i]) * AT_[j]; ALL w[r] = v; I->spot[j][i] = w; } return I->spot[j][i];
}
static void value_of(Inq *I, const Question *q, const double **col, double *y, double *e);
/* the numbers of the relation (rule t: place[p] says which term number p goes with, root2 the term that has the number one), from the question's values with the variable at as many spots as there are numbers */
static void numbers_of(Inq *I, const Question *up, const Tree *t, int i, const double **col, Row *num, Row *enum_) {
    int m = t->np; Row Y[MAXP], eY[MAXP]; const double *was = col[i]; double xs[MAXP];
    for (int j = 0; j < m; j++) { const double *s = spot(I, i, j); xs[j] = s[0]; col[i] = s; value_of(I, up, col, Y[j], eY[j]); } col[i] = was; pay(I, m * m);
    ALL {
        double A[MAXP][2 * MAXP], c[MAXP], b[MAXP], size[MAXP]; int bad = 0;
        for (int j = 0; j < m; j++) {
            double top = 0; for (int p = 0; p < m; p++) { A[j][p] = term_f(F_OF(t->place[p]), xs[j]) * term_q(B_OF(t->place[p]), Y[j][r]); top = fmax(top, fabs(A[j][p])); } b[j] = -term_f(F_OF(t->root2), xs[j]) * term_q(B_OF(t->root2), Y[j][r]);
            if (!isfinite(top) || !isfinite(b[j]) || top == 0) { bad = 1; break; } for (int p = 0; p < m; p++) { A[j][p] /= top; A[j][m + p] = j == p; } b[j] /= top; size[j] = top;
        }
        double keep[MAXP][MAXP]; if (!bad) for (int j = 0; j < m; j++) for (int p = 0; p < m; p++) keep[j][p] = A[j][p];
        for (int k = 0; k < m && !bad; k++) {
            int w = k; for (int j = k + 1; j < m; j++) if (fabs(A[j][k]) > fabs(A[w][k])) w = j; if (fabs(A[w][k]) < 1e-13) { bad = 1; break; }
            if (w != k) for (int p = 0; p < 2 * m; p++) { double z = A[k][p]; A[k][p] = A[w][p]; A[w][p] = z; }
            double d = 1 / A[k][k]; for (int p = 0; p < 2 * m; p++) A[k][p] *= d;
            for (int j = 0; j < m; j++) if (j != k && A[j][k] != 0) { double f = A[j][k]; for (int p = 0; p < 2 * m; p++) A[j][p] -= f * A[k][p]; }
        }
        if (bad) { for (int p = 0; p < m; p++) { num[p][r] = NAN; enum_[p][r] = 0; } continue; }
        for (int p = 0; p < m; p++) { c[p] = 0; for (int j = 0; j < m; j++) c[p] += A[p][m + j] * b[j]; }
        double off[MAXP]; for (int j = 0; j < m; j++) {
            double slope = term_f(F_OF(t->root2), xs[j]) * term_dq(B_OF(t->root2), Y[j][r]), sum = fabs(b[j]); for (int p = 0; p < m; p++) { slope += c[p] * term_f(F_OF(t->place[p]), xs[j]) * term_dq(B_OF(t->place[p]), Y[j][r]); sum += fabs(keep[j][p] * c[p]); }
            off[j] = fabs(slope) * eY[j][r] / size[j] + 4e-16 * sum; }
        for (int p = 0; p < m; p++) { double z = 0; for (int j = 0; j < m; j++) z += fabs(A[p][m + j]) * off[j]; num[p][r] = c[p]; enum_[p][r] = z; }
    }
}
/* the question's values, and how far off they may be */
static void value_of(Inq *I, const Question *q, const double **col, double *y, double *e) {
    if (q->kind == 0) {
        ask(I, col, y); double s[R], m; int n = 0; ALL if (isfinite(y[r])) s[n++] = fabs(y[r]);
        for (int i = 1; i < n; i++) { double v = s[i]; int k = i; while (k && s[k - 1] > v) { s[k] = s[k - 1]; k--; } s[k] = v; }
        m = n ? s[n / 2] : 0; 
#ifdef PERFECT
        if (I->law->solve >= 0 && EXACT && I->law->sense * I->law->sense == 1) { ALL e[r] = EXACT * 1e-15 * fabs(y[r]); return; }      /* a level is worked out to 2.5e-16, and not to 1e-12 as the session had written */
#endif
        if (I->law->solve >= 0) { ALL e[r] = 1e-12 * fabs(y[r]); return; } ALL e[r] = 1e-14 * fmax(fabs(y[r]), m); return;
    }
    if (q->kind == 1) { const double *was = col[q->i]; col[q->i] = I->at[q->place]; value_of(I, q->up, col, y, e); col[q->i] = was; return; }
#ifdef PERFECT
    if (q->kind == 5) { made_value(I, q, col, y, e); return; }
#endif
    if (q->kind == 4) { Row num[MAXP], off[MAXP]; numbers_of(I, q->up, q->rule, q->i, col, num, off); memcpy(y, num[q->place], sizeof(Row)); memcpy(e, off[q->place], sizeof(Row)); return; }
    if (q->kind == 3) {                                              /* made of two questions */
        Row u, eu, k, ek; value_of(I, q->up, col, u, eu);
        if (q->known[0] && !q->known[0]->wrong && !I->plain) { said_value(q->known[0], col, k); pay(I, q->size[0]); ALL ek[r] = q->sure[0] * fabs(k[r]); } else value_of(I, q->other, col, k, ek);
        ALL related(q->how, u[r], eu[r], k[r], ek[r], &y[r], &e[r]); return;
    }
    Row Q, eQ, part[MAXP], ep[MAXP], t; const double *x = col[q->i];
    value_of(I, q->up, col, Q, eQ);
    for (int k = 0; k < q->rule->np; k++) {
        if (q->known[k] && !q->known[k]->wrong && !I->plain) { col[q->i] = x; said_value(q->known[k], col, part[k]); pay(I, q->size[k]); ALL ep[k][r] = q->sure[k] * fabs(part[k][r]); continue; }
        col[q->i] = I->at[q->rule->place[k]]; value_of(I, q->up, col, part[k], ep[k]);
    }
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

/* The variables in an order, in batches of as many as one list of values can speak of (16 / m of them, each with m rows of its own): for every variable a list in which it changes in its own rows, and one in which
 * it changes together with its batch, in rows that the batch has in a list about 16 / m batches. Questions that come from one another have the same order, so that much of what one asks for was asked for by another */
typedef struct Order { int n, at, *pos, *var; const double **one, **many; } Order;
static Order *order_of(Inq *I, Question *q, const int *c, int n) {
    int at = R / ROWS; Order *o = q->order;
    if (o) { char met[MAXV] = {0}; int in = 1, met_ = 0; for (int k = 0; k < n && in; k++) { int p = o->pos[c[k]]; if (p < 0) in = 0; else if (!met[p / at]) { met[p / at] = 1; met_++; } } if (in && met_ * at <= 1.5 * n + at) return o; }
    o = take(I, sizeof *o); o->n = n; o->at = at; o->pos = take(I, I->d * sizeof(int)); o->var = take(I, (n + 1) * sizeof(int)); o->one = take(I, (n + 1) * sizeof(double *)); o->many = take(I, (n + 1) * sizeof(double *));
    for (int j = 0; j < I->d; j++) o->pos[j] = -1;
    for (int k = 0; k < n; k++) { o->pos[c[k]] = k; o->var[k] = c[k]; o->one[k] = o->many[k] = 0; }
    return q->order = o;
}
static const double *changed(Inq *I, const double **keep, int j, int slot, int at) { if (!*keep) { double *w = take(I, sizeof(Row)); memcpy(w, I->X[0][j], sizeof(Row)); for (int r = slot; r < R; r += at) w[r] = I->Y[j][r]; *keep = w; } return *keep; }
static int differs(const double *y, const double *e, const double *z, const double *ez, int slot, int at) {
    for (int r = slot; r < R; r += at) if (!(isfinite(y[r]) && isfinite(z[r]) ? ez[r] <= SHARP * fabs(z[r]) && fabs(y[r] - z[r]) <= 1e-9 * fmax(fabs(y[r]), fabs(z[r])) + 10 * (e[r] + ez[r]) : isfinite(y[r]) == isfinite(z[r]))) return 1;
    return 0;
}
/* Which of the variables c[0..n) does it answer to? With most < n it stops as soon as there are more. few: it is expected to answer to few of them, and whole batches are tried first */
static int answers_to(Inq *I, Question *q, const int *c, int n, const double *y, const double *e, int *out, int found, int most, int few) {
    if (n <= 0) return found;
    Order *o = order_of(I, q, c, n); int at = o->at, nb = (o->n + at - 1) / at; const double *was[R * R]; Row z, ez; char in[MAXV] = {0}, mine[MAXV] = {0}; for (int k = 0; k < n; k++) { int p = o->pos[c[k]]; mine[p] = 1; in[p / at] = 1; }
    int met = 0, much = 0; for (int b = 0; b < nb; b++) met += in[b];
    if (few && met > at) {
        for (int g = 0; g < nb && I->left > 0; g += at) {
            int any = 0, k0 = g * at, k1 = (g + at) * at < o->n ? (g + at) * at : o->n; for (int b = g; b < nb && b < g + at; b++) any |= in[b]; if (!any) continue;
            for (int k = k0; k < k1; k++) { was[k - k0] = I->col[o->var[k]]; I->col[o->var[k]] = changed(I, &o->many[k], o->var[k], k / at % at, at); }
            value_of(I, q, I->col, z, ez); for (int k = k0; k < k1; k++) I->col[o->var[k]] = was[k - k0];
            for (int b = g; b < nb && b < g + at; b++) if (in[b]) { if (differs(y, e, z, ez, b % at, at)) much++; else in[b] = 0; }
        }
        if (most < n && met >= 2 * at && much > 0.9 * met) return found + n + 1;       /* it answers to most of them */
    }
    for (int b = 0; b < nb && found <= most; b++) if (in[b]) {
        int k0 = b * at, k1 = k0 + at < o->n ? k0 + at : o->n;
        if (I->left <= 0) { for (int k = k0; k < o->n; k++) if (mine[k] && in[k / at]) out[found++] = o->var[k]; return found; }
        for (int k = k0; k < k1; k++) { was[k - k0] = I->col[o->var[k]]; I->col[o->var[k]] = changed(I, &o->one[k], o->var[k], k - k0, at); }
        value_of(I, q, I->col, z, ez); for (int k = k0; k < k1; k++) I->col[o->var[k]] = was[k - k0];
        for (int k = k0; k < k1; k++) if (mine[k] && differs(y, e, z, ez, k - k0, at)) out[found++] = o->var[k];
    }
    return found;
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

static int worth_it(Inq *I, Split *out, int n) {       /* the share of the toil that it saves */
    const Mind *M = I->mind; double rest = 0; out->size = 0;
    for (int s = 0; s <= out->rule->np; s++) { if (!out->q[s]) continue; out->size += out->nrel[s]; rest += M->toil[out->nrel[s]]; if (out->nrel[s] >= n) return 0; }
    out->saves = 1 - rest / M->toil[n];
    return I->left > 0;
}
/* the quantity from the joined value J and the two variables, and how far off it may be */
static void lifted(const Tree *t, const double *const *two, const double *J, const double *eJ, double *out, double *eout) {
    Row v[MAXN], z[1]; memcpy(z[0], J, sizeof(Row)); forward(t, two, 0, 0, (const Row *)z, 0, v); memcpy(out, v[t->root2], sizeof(Row));
    ALL z[0][r] = J[r] + eJ[r]; forward(t, two, 0, 0, (const Row *)z, 0, v); ALL eout[r] = fabs(v[t->root2][r] - out[r]);
}
/* do variables i and j matter only together: is the quantity the same with i at the rule's place and j at e(i, j)? */
static int join(Inq *I, Question *q, const Tree *t, int act, const int *rel, int n, int i, int j, Probe *pi, const double *y, const double *e, Split *out) {
    pay(I, t->n); Row u, z, ez, v[MAXN]; const double *xi = I->col[i], *xj = I->col[j], *two[2] = {xi, xj};
    Row none[1] = {{0}}; forward(t, two, 0, 0, (const Row *)none, u, v); ALL if (!isfinite(u[r])) return 0;
    double *w = take(I, 2 * sizeof(Row)); memcpy(w, u, sizeof u);
    I->col[i] = I->at[t->place[0]]; I->col[j] = w; value_of(I, q, I->col, z, ez); I->col[i] = xi; I->col[j] = xj;
    if (t->root2 >= 0) { Row o, eo; lifted(t, two, z, ez, o, eo); memcpy(z, o, sizeof z); memcpy(ez, eo, sizeof ez); }
    if (!same(y, e, z, ez)) return 0;
    probe_own(I, q, pi, i); two[0] = I->Y[i]; forward(t, two, 0, 0, (const Row *)none, u, v); ALL if (!isfinite(u[r])) return 0;     /* and once more, with another value of i */
    memcpy(w + R, u, sizeof u); I->col[i] = I->at[t->place[0]]; I->col[j] = w + R; value_of(I, q, I->col, z, ez); I->col[i] = xi; I->col[j] = xj;
    if (t->root2 >= 0) { Row o, eo; lifted(t, two, z, ez, o, eo); memcpy(z, o, sizeof z); memcpy(ez, eo, sizeof ez); }
    if (!same(pi->own, pi->eown, z, ez)) return 0;
    int known = act < I->mind->nrules, others[MAXV], m = 0; for (int k = 0; k < n; k++) if (rel[k] != i) others[m++] = rel[k];
    order_of(I, q, rel, n); Question *g = take(I, sizeof *g); *g = (Question){1, q, i, t->place[0], 0, known ? act * (MAXP + 1) + 1 : -1}; g->order = q->order;
    out->bad = 0; out->act = act; out->i = i; out->j = j; out->rule = t; out->q[0] = 0; out->q[1] = g; out->nrel[0] = 0; out->rel[0] = 0;
    probe(I, q, pi, i, t->place[0]); int *o = out->rel[1] = take(I, (m + 1) * sizeof(int));
    out->kid[0] = out->kid[1] = 0; out->seen[1] = n <= FEW;
    if (n <= FEW) out->nrel[1] = answers_to(I, g, others, m, pi->held[t->place[0]], pi->off[t->place[0]], o, 0, n, 0); else { memcpy(o, others, m * sizeof(int)); out->nrel[1] = m; }
    return worth_it(I, out, n);
}
/* does the rule hold for variable i of the question, and what does it leave? */
static int split(Inq *I, Question *q, const Tree *t, int act, const int *rel, int n, int i, Probe *p, const double *y, const double *e, Split *out) {
    if (t->own == 2) { if (n < 2) return 0; int j; do j = rel[below(I, n)]; while (j == i); return join(I, q, t, act, rel, n, i, j, p, y, e, out); }
    pay(I, (3 + 2 * t->np) * t->n);                                  /* to work the rule out, with how far off it may be */
    Row part[MAXP], ep[MAXP], G, eG, z, ez, w, ew, v[MAXN], Q; const double *x = I->col[i]; int bad;
    if (t->own == 4) { numbers_of(I, q, t, i, I->col, part, ep); p->spots = 1; for (int k = 0; k < t->np; k++) if (!usable(part[k], ep[k])) return 0; }
    else for (int k = 0; k < t->np; k++) { probe(I, q, p, i, t->place[k]); memcpy(part[k], p->held[t->place[k]], sizeof(Row)); memcpy(ep[k], p->off[t->place[k]], sizeof(Row)); bad = 0; ALL bad += !isfinite(part[k][r]); if (bad > R / 4) return 0; }
    if (t->own >= 3) {
        memset(G, 0, sizeof G); memset(eG, 0, sizeof eG); forward(t, 0, x, G, (const Row *)part, w, v); off_by(t, x, G, eG, part, ep, w, ew);
        if (!same(y, e, w, ew)) return 0;
    } else {
    backward(t, y, x, (const Row *)part, G); bad = 0; ALL bad += !isfinite(G[r]); if (bad > R / 4) return 0;
    ALL Q[r] = y[r] + e[r]; backward(t, Q, x, (const Row *)part, eG); ALL eG[r] = fabs(eG[r] - G[r]);
    for (int k = 0; k < t->np; k++) { ALL part[k][r] += ep[k][r]; backward(t, y, x, (const Row *)part, Q);  ALL { eG[r] += fabs(Q[r] - G[r]); part[k][r] = p->held[t->place[k]][r]; } }
    }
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
    int known = act < I->mind->nrules, np = t->np; out->bad = 0; out->act = act; out->i = i; out->j = -1; out->rule = t;
    order_of(I, q, rel, n); Question *g = take(I, (1 + np) * sizeof *g); g[0] = (Question){2, q, i, 0, t, known ? act * (MAXP + 1) : -1};
    for (int s = 0; s < np; s++) { g[1 + s] = (Question){1, q, i, t->place[s], 0, known ? act * (MAXP + 1) + 1 + s : -1}; if (t->own == 4) { g[1 + s].kind = 4; g[1 + s].place = s; g[1 + s].rule = t; } }
    for (int s = 0; s <= np; s++) { g[s].order = q->order; out->q[s] = &g[s]; out->nrel[s] = 0; out->rel[s] = 0; out->kid[s] = 0; out->seen[s] = 1; }
    int first = t->own >= 3; Row yg, eg; if (first) out->q[0] = 0; else { value_of(I, g, I->col, yg, eg); if (!usable(yg, eg)) return 0; }
    for (int k = 0; k < np; k++) if (!usable(part[k], ep[k])) ALL if (part[k][r] != 0) return 0;
    int others[MAXV], mo = 0, every[MAXV], me = 0; for (int k = 0; k < n; k++) { if (rel[k] != i) others[mo++] = rel[k]; if (rel[k] != i || !t->own) every[me++] = rel[k]; }
    #define LIST(s) (s ? others : every)
    #define LONG(s) (s ? mo : me)
    #define VALS(s) (s ? (t->own == 4 ? part[s - 1] : p->held[t->place[s - 1]]) : yg)
    #define OFFS(s) (s ? (t->own == 4 ? ep[s - 1] : p->off[t->place[s - 1]]) : eg)
    int thin = -1;
    for (int s = first; s <= np; s++) {
        int *o = out->rel[s] = take(I, (LONG(s) + 1) * sizeof(int));
        if (n <= FEW) { out->nrel[s] = answers_to(I, &g[s], LIST(s), LONG(s), VALS(s), OFFS(s), o, 0, n, 0); continue; }
        if (np == 0) { memcpy(o, LIST(s), LONG(s) * sizeof(int)); out->nrel[s] = LONG(s); out->seen[s] = 0; continue; }
        if (thin >= 0) {                                             /* one part is about few variables: does this one still speak of them? */
            int k = without(o, LIST(s), LONG(s), out->rel[thin], out->nrel[thin]); out->nrel[s] = answers_to(I, &g[s], out->rel[thin], out->nrel[thin], VALS(s), OFFS(s), o, k, n, 0); continue; }
        int k = answers_to(I, &g[s], LIST(s), LONG(s), VALS(s), OFFS(s), o, 0, n / 2, 1);
        if (k > n / 2) { memcpy(o, LIST(s), LONG(s) * sizeof(int)); out->nrel[s] = LONG(s); out->seen[s] = 0; continue; }
        out->nrel[s] = k; thin = s;
        for (int u = first; u < s; u++) { out->seen[u] = 0; int m = without(out->rel[u], LIST(u), LONG(u), o, k); out->nrel[u] = answers_to(I, &g[u], o, k, VALS(u), OFFS(u), out->rel[u], m, n, 0); }     /* and those that were seen as full before */
    }
   
    return worth_it(I, out, n);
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
    for (int k = 0; k < 2; k++) { char w[40]; snprintf(w, sizeof w, "%.10g", line[k]); double v = strtod(w, 0); if (fabs(v - line[k]) <= 1e-11 * fabs(line[k])) line[k] = v; }
    Tree *t = take(I, sizeof *t); memset(t, 0, sizeof *t); t->root2 = -1; t->root = read_node(I->mind->say[n], ans, len, &at, n, rel, 0, line, t);
    if (t->root < 0) return 0;
    if (line[0] != 0 && line[1] != 0) {                              /* a second number that is nothing but the first one's error: is the sentence as good without it? */
        double with = 0, less = 0;
        for (int z = 0; z < 2; z++) {
            for (int k = 0; k < t->n; k++) if (t->op[k] == T_LINE) t->num[2 * k + 1] = z ? 0 : line[1];
            for (int b = 0; b < BLOCKS; b++) { Row u, v[MAXN]; const double *col[MAXV]; for (int k = 0; k < n; k++) col[rel[k]] = I->X[b][rel[k]]; forward(t, col, 0, 0, 0, u, v);
                ALL { double w = y[b * R + r], f = isfinite(u[r]) ? fabs(u[r] - w) / fmax(fabs(w), 1e-300) : 1e9; if (z) less = fmax(less, f); else with = fmax(with, f); } }
        }
        if (less <= fmax(1e-10, 2 * with)) line[1] = 0;
        for (int k = 0; k < t->n; k++) if (t->op[k] == T_LINE) t->num[2 * k + 1] = line[1];
    }
    Record *A = I->rec;
    if (A && A->nsent < A->mostsent) { Tree *s = &A->sent[A->nsent]; memset(s, 0, sizeof *s); at = 0; s->root = read_node(I->mind->say[n], ans, len, &at, n, 0, 0, line, s); A->sent_d[A->nsent++] = n; }
    return t;
}

/* a copy of what an expression says, with the variable at a place (held >= 0) or as it is, and the quantity's occurrence replaced by node g */
static int copy_into(Tree *o, const Tree *t, int root, int g, int held) {
    int op = t->op[root], k;
    if (op == T_G) return g;
    if (op == T_X) { if (held < 0) return put_node(o, T_X, 0, 0); if ((k = put_node(o, T_NUM, 0, 0)) < 0) return -1; o->num[2 * k] = PLACE[held]; o->num[2 * k + 1] = 0; return k; }
    if (op == T_P) { int z = place_in(o, t->place[t->a[root]]); return z < 0 ? -1 : put_node(o, T_P, z, 0); }
    if (op == T_NUM) { if ((k = put_node(o, T_NUM, 0, 0)) >= 0) { o->num[2 * k] = t->num[2 * root]; o->num[2 * k + 1] = 0; } return k; }
    int a = 0, b = 0; if (op >= NEG || op == T_LINE) { if ((a = copy_into(o, t, t->a[root], g, held)) < 0) return -1; } else a = t->a[root];
    if (op >= ADD && (b = copy_into(o, t, t->b[root], g, held)) < 0) return -1;
    k = put_node(o, op, a, b); if (k >= 0) { o->num[2 * k] = t->num[2 * root]; o->num[2 * k + 1] = t->num[2 * root + 1]; } return k;
}
/* phi undone, as a tree over the quantity (node y of o), with the variable at a place or as it is */
static int undone_into(Tree *o, const Tree *t, int y, int held) {
    int z = y;
    for (int i = t->root; t->op[i] != T_G;) {
        int op = t->op[i], left = op >= NEG && t->on[t->a[i]], g = -1; if (op >= ADD && (g = copy_into(o, t, left ? t->b[i] : t->a[i], -1, held)) < 0) return -1;
        static const int TWIN[] = {NEG, INV, SQRT, SQ, LOG, EXP, ASIN, -1, -1, SIN};
        if (op < ADD) { int w = TWIN[op - NEG]; if (w < 0) return -1; z = put_node(o, w, z, 0); }
        else if (op == ADD) z = put_node(o, SUB, z, g); else if (op == MUL) z = put_node(o, DIV, z, g);
        else if (op == SUB) z = left ? put_node(o, ADD, z, g) : put_node(o, SUB, g, z); else z = left ? put_node(o, MUL, z, g) : put_node(o, DIV, g, z);
        if (z < 0) return -1; i = left ? t->a[i] : t->b[i];
    }
    return z;
}
/* Along lines. The variable takes 16 values on each of 4 lines (the others stay the same on a line), and the search leaves two numbers of every line open: quantity = phi(a * e(x) + b).
 * a and b are functions of the others. Which rule is made of it is found out by trying: phi^-1(quantity) = V + G * (e(x) - e(p)), or V * (1 + G * (e(x) - e(p))), with V = phi^-1(quantity at place p), or without V */
static Tree *LINE_FOUND[12]; static int NLINE;
static Tree *look_along(Inq *I, Question *q, const int *rel, int n, long long units, int i, const int *pl, int np) {
    int rows = 4 * R, d = 1 + np, group[4 * R]; double x[4 * R * (1 + MAXP)], y[4 * R], off = 0; NLINE = 0;
    const double *was[MAXV]; Row held[2]; double *base = take(I, n * sizeof(Row));
    for (int k = 0; k < n; k++) { was[k] = I->col[rel[k]]; double *w = base + k * R; ALL w[r] = I->X[0][rel[k]][r % 4]; I->col[rel[k]] = w; }     /* row r is on line r % 4 */
    int bad = 0;
    for (int k = 0; k < np && !bad; k++) { const double *xi = I->col[i]; Row e; I->col[i] = I->at[pl[k]]; value_of(I, q, I->col, held[k], e); I->col[i] = xi; off = fmax(off, noise(held[k], e)); ALL if (!isfinite(held[k][r]) || fabs(held[k][r]) > 1e30) bad = 1; }
    for (int b = 0; b < 4 && !bad; b++) {
        Row v, e; I->col[i] = I->X[1 + b][i]; value_of(I, q, I->col, v, e); off = fmax(off, noise(v, e));
        ALL { if (!isfinite(v[r]) || fabs(v[r]) > 1e30) bad = 1; y[b * R + r] = v[r]; group[b * R + r] = r % 4; x[(b * R + r) * d] = I->X[1 + b][i][r]; for (int k = 0; k < np; k++) x[(b * R + r) * d + 1 + k] = held[k][r]; }
    }
    for (int k = 0; k < n; k++) I->col[rel[k]] = was[k];
    if (bad || off > 1e-7) return 0;
    if (units > I->left - SEARCH) units = I->left - SEARCH;
    if (units < 64) return 0;
    long long when = 0, st[6]; int ans[400], len = 0, lev[2], about[MAXP + 1] = {0}, at = 0; double line[2] = {0, 0}, share = 0.15; int room = (int)fmin(1500000, fmax(1000, units * share));
    int f = seek(I->mind->look[np], rows, 1, np, about, x, y, 4, group, 0, fmin(1e-5, fmax(1e-8, 100 * off)), units, room, room, share, &when, ans, &len, line, lev, st);
    pay(I, SEARCH + when);
    if (f != 1) return 0;
    /* phi with the line in it as T_LINE: phi goes to a tree with a G there, e to its own */
    Tree w, phi, e; memset(&w, 0, sizeof w); w.root = read_node(I->mind->look[np], ans, len, &at, 1, 0, 0, line, &w); if (w.root < 0) return 0;
    int z = -1; for (int k = 0; k < w.n; k++) if (w.op[k] == T_LINE || w.op[k] == T_NUM) z = k;
    if (z < 0 || w.op[z] == T_NUM) return 0;                         /* it does not depend on the variable at all */
    w.np = np; for (int k = 0; k < np; k++) w.place[k] = pl[k];
    phi = w; phi.op[z] = T_G; hang(&phi);
    /* the rules that it may be */
    for (int p = -1; p < NPLACE && NLINE < 12; p++) for (int how = 0; how < (p < 0 ? 1 : 2) && NLINE < 12; how++) {
        Tree o; memset(&o, 0, offsetof(Tree, op)); o.root2 = -1; o.own = 1; int G = put_node(&o, T_G, 0, 0), ex, ep, in;
        if ((ex = copy_into(&o, &w, w.a[z], -1, -1)) < 0) continue;
        if (p < 0) in = put_node(&o, MUL, G, ex);
        else {
            int y0 = place_in(&o, p); if (y0 < 0) continue; int Y = put_node(&o, T_P, y0, 0), V = Y < 0 ? -1 : undone_into(&o, &phi, Y, p); if (V < 0) continue;
            if ((ep = copy_into(&o, &w, w.a[z], -1, p)) < 0) continue;
            int u = put_node(&o, SUB, ex, ep), g = u < 0 ? -1 : put_node(&o, MUL, G, u); if (g < 0) continue;
            if (how == 0) in = put_node(&o, ADD, V, g); else { int one = put_node(&o, ONE, 0, 0), s = one < 0 ? -1 : put_node(&o, ADD, one, g); in = s < 0 ? -1 : put_node(&o, MUL, V, s); }
        }
        if (in < 0 || (o.root = copy_into(&o, &phi, phi.root, in, -1)) < 0) continue;
        hang(&o); Tree *t = take(I, sizeof *t); *t = o; LINE_FOUND[NLINE++] = t;
    }
    (void)e; return NLINE ? LINE_FOUND[0] : 0;
}

/* Which terms f(x) * Q^b belong together? 16 values on one line; the terms are taken one after the other, and the first that is made of those before it closes the relation (Gram and Schmidt, twice). Every term of it may be
 * the one that has the number one, so there are as many rules as terms; which of them is any good is seen by what it leaves */
static int formula(Tree *o, const int *S, int k, int t, int sign) {
    memset(o, 0, offsetof(Tree, op)); o->root2 = S[t]; o->own = 4; int x = put_node(o, T_X, 0, 0), two = -1, sum[16], sq = -1; for (int b = 0; b < 16; b++) sum[b] = -1;
    for (int z = 0; z < k; z++) {
        int f = F_OF(S[z]), b = B_OF(S[z]), u = -1;
        if (f == 1) u = x; else if (f >= 2 && f <= 4) { if (sq < 0) sq = put_node(o, SQ, x, 0); u = f == 2 ? sq : f == 3 ? put_node(o, MUL, sq, x) : put_node(o, SQ, sq, 0); } else if (f >= 5) u = put_node(o, f == 5 ? LOG : f == 6 ? INV : EXP, x, 0);
        if (z != t) { o->place[o->np] = S[z]; int p = put_node(o, T_P, o->np++, 0); u = u < 0 ? p : put_node(o, MUL, p, u); } else if (u < 0) u = put_node(o, ONE, 0, 0);
        sum[b] = sum[b] < 0 ? u : put_node(o, ADD, sum[b], u);
    }
#ifdef PERFECT
    int high = 0, held = 0; for (int b = 3; b < 16; b++) high |= sum[b] >= 0; if (high) { for (int b = 0; b < 16; b++) if (sum[b] >= 0) { put_node(o, T_HOLD, sum[b], b); held++; } o->root = held > 1 ? put_node(o, T_ROOT, held, 0) : -1; hang(o); return o->root >= 0; }
#endif
    if (sum[2] < 0) { if (sum[1] < 0) return 0; if (sum[0] < 0) return 0; o->root = put_node(o, DIV, put_node(o, NEG, sum[0], 0), sum[1]); }
    else if (sum[0] < 0) return 0;
    else if (sum[1] < 0) { o->root = put_node(o, SQRT, put_node(o, DIV, put_node(o, NEG, sum[0], 0), sum[2]), 0); if (sign < 0) o->root = put_node(o, NEG, o->root, 0); }
    else {
        two = put_node(o, TWO, 0, 0); int d = put_node(o, SUB, put_node(o, SQ, sum[1], 0), put_node(o, MUL, put_node(o, SQ, two, 0), put_node(o, MUL, sum[2], sum[0]))), w = put_node(o, SQRT, d, 0), n = put_node(o, NEG, sum[1], 0);
        o->root = put_node(o, DIV, put_node(o, sign > 0 ? ADD : SUB, n, w), put_node(o, MUL, two, sum[2]));
    }
    hang(o); return o->root >= 0;
}
static signed char ITEM[12], CLOSED[12];
#ifdef PERFECT
static int ON_LINE, LINE_S[16]; static double LINE_C[16]; static Row LINE_X, LINE_Y; static long long LINE_UNITS;
#endif
static double term_costs(int code) { static const double F_[NF] = {0, 1, 2, 3, 4, 1.5, 1.6, 2.1}; return F_[code >> 2] + 1.2 * (code & 3); }
/* a set of terms: one of those that the mind has, or a new one: by lot, or out of one that it has */
static void draw_item(Inq *I) {
    const Mind *M = I->mind; memset(ITEM, 0, sizeof ITEM); int old = M->nitem > 0 && unit(I) >= 0.5 * M->invent, take_ = -1;
    if (old) { double sum = 0; for (int k = 0; k < M->nitem; k++) sum += M->itemw[k]; double u = unit(I) * sum; take_ = 0; for (int k = 0; k < M->nitem; k++) { take_ = k; u -= M->itemw[k]; if (u <= 0) break; } memcpy(ITEM, M->item + 12 * take_, 12); if (unit(I) >= 0.5 * M->invent) return; }
    int n = ITEM[0], want = old ? n + 1 + below(I, 3) : 3 + below(I, 5); if (old && n > 3 && unit(I) < 0.5) { int k = 1 + below(I, n); ITEM[k] = ITEM[n]; n--; } if (want > 10) want = 10;
    for (int tries = 0; n < want && tries < 60; tries++) { int c = 4 * below(I, NF) + below(I, 3), in = 0; if (unit(I) > exp(-0.35 * term_costs(c))) continue; for (int k = 1; k <= n; k++) in |= ITEM[k] == c; if (!in) ITEM[++n] = (signed char)c; }
    ITEM[0] = (signed char)n; for (int a = 2; a <= n; a++) for (int b = a; b > 1 && term_costs(ITEM[b]) < term_costs(ITEM[b - 1]); b--) { signed char z = ITEM[b]; ITEM[b] = ITEM[b - 1]; ITEM[b - 1] = z; }
}
static Tree *look_terms(Inq *I, Question *q, const int *rel, int n, int i, int every) {        /* every: all sets that the mind has, one after the other */
    static const signed char HAND[][12] = {{9, 0, 4, 1, 5, 8, 9, 2, 6, 10}, {6, 0, 4, 1, 5, 12, 13}, {4, 0, 16, 1, 17}, {4, 0, 20, 1, 21}}; NLINE = 0; int own = (int)(I->mind->relates & 8); memset(CLOSED, 0, sizeof CLOSED); if (own && every && !I->mind->nitem) return 0; if (own && !every) draw_item(I);
    const signed char (*LADDER)[12] = !own ? HAND : every ? (const signed char (*)[12])I->mind->item : (const signed char (*)[12])ITEM; int sets = !own ? 4 : every ? I->mind->nitem : 1;
#ifdef PERFECT
    /* a limit raised by hand: the power of the quantity that a relation may hold. Before the sets that there are, one function of x and one, each with Q^0, Q, Q^b and Q^(b+1), for b = 2 .. RAISED - 1; of all relations that close the one
     * with the fewest terms is taken. Only for the question itself and for what an act made of it, not for the numbers of a relation */
    static const signed char WITH[] = {1, 6, 2, 3}; int up = RAISED > 2 && (q->kind == 0 || q->kind == 2 || q->kind == 5) ? 4 + RAISED - 3 : 0, best_k = 99, best_S[16]; double size_[16], now_[16], best_c[16]; sets += up; ON_LINE = 0; memcpy(LINE_X, I->X[1][i], sizeof(Row));
#endif
    const double *was[MAXV]; for (int k = 0; k < n; k++) { was[k] = I->col[rel[k]]; double *w = take(I, sizeof(Row)); ALL w[r] = I->X[0][rel[k]][3]; I->col[rel[k]] = w; }
    const double *x = I->X[1][i]; Row y, e; I->col[i] = x; value_of(I, q, I->col, y, e); for (int k = 0; k < n; k++) I->col[rel[k]] = was[k];
    double off = noise(y, e); ALL if (!isfinite(y[r]) || fabs(y[r]) > 1e30 || y[r] == 0) return 0; if (off > 1e-10) return 0;
    double fine = fmax(3e-13, 100 * off); int S[16], k = 0;
    for (int l = 0; l < sets && !k; l++) {
        Row O[16]; double C[16][16] = {{0}}; int set[17] = {0};
#ifdef PERFECT
        if (l < up) { int f = l < 4 ? WITH[l] : 1, b = l < 4 ? 2 : l - 1, to[4] = {0, 1, b, b + 1}; for (int z = 0; z < 4; z++) { set[1 + 2 * z] = 64 + to[z]; set[2 + 2 * z] = 64 + (f << 4 | to[z]); } set[0] = 8; }
        else for (int z = 0; z < 12; z++) set[z] = LADDER[l - up][z];
#else
        for (int z = 0; z < 12; z++) set[z] = LADDER[l][z];
#endif
        int m = set[0]; pay(I, 2 * m * m);
        for (int j = 0; j < m && !k; j++) {
            int f = F_OF(set[1 + j]), b = B_OF(set[1 + j]); Row w; double s = 0; ALL { w[r] = term_f(f, x[r]) * term_q(b, y[r]); s += w[r] * w[r]; } s = sqrt(s); if (!(s > 0)) return 0; ALL w[r] /= s;
#ifdef PERFECT
            size_[j] = s;
#endif
            double c[16] = {0}; for (int twice = 0; twice < 2; twice++) for (int p = 0; p < j; p++) { double h = 0; ALL h += O[p][r] * w[r]; ALL w[r] -= h * O[p][r]; c[p] += h; }
            double left = 0; ALL left += w[r] * w[r]; left = sqrt(left);
            if (left < fine) {                                       /* back to the terms themselves */
                double z[16]; for (int p = 0; p < j; p++) z[p] = c[p]; for (int p = j - 1; p >= 0; p--) { z[p] /= C[p][p]; for (int u = 0; u < p; u++) z[u] -= C[u][p] * z[p]; }
                double top = 1; for (int p = 0; p < j; p++) top = fmax(top, fabs(z[p])); if (top > 1e6) return 0;
                
#ifdef PERFECT
                double nums[16]; int n_ = 0; for (int p = 0; p < j; p++) if (fabs(z[p]) > 1e-7 * top) nums[n_++] = -z[p] / size_[p]; nums[n_] = 1 / s; for (int p = 0; p < n_; p++) nums[p] /= nums[n_]; nums[n_] = 1;
#endif
                for (int p = 0; p < j; p++) if (fabs(z[p]) > 1e-7 * top) S[k++] = set[1 + p]; S[k++] = set[1 + j];
#ifdef PERFECT
                memcpy(now_, nums, k * sizeof(double));
#endif
                break;
            }
            if (left < 1e3 * fine) break;                            /* neither this nor that */
            ALL O[j][r] = w[r] / left; for (int p = 0; p < j; p++) C[p][j] = c[p]; C[j][j] = left;
        }
#ifdef PERFECT
        if (up && k) { if (k < best_k) { best_k = k; memcpy(best_S, S, sizeof best_S); memcpy(best_c, now_, sizeof best_c); } k = 0; }
#endif
    }
#ifdef PERFECT
    if (up && best_k < 99) { k = best_k; memcpy(S, best_S, sizeof best_S); memcpy(now_, best_c, sizeof now_); }
    if (k > 1) { ON_LINE = k; memcpy(LINE_S, S, k * sizeof(int)); memcpy(LINE_C, now_, k * sizeof(double)); memcpy(LINE_Y, y, sizeof(Row)); }
#endif
    if (k < 2 || k > MAXP + 1) return 0;
    CLOSED[0] = (signed char)k; for (int z = 0; z < k; z++) CLOSED[1 + z] = (signed char)S[z];
    int withx = 0, most = 0; for (int z = 0; z < k; z++) { withx |= F_OF(S[z]); most = most > B_OF(S[z]) ? most : B_OF(S[z]); } if (!withx || !most) return 0;
    for (int t = 0; t < k; t++) for (int s = 1; s >= (most == 2 ? -1 : 1); s -= 2) if (NLINE < 12) { Tree *o = take(I, sizeof *o); if (formula(o, S, k, t, s)) LINE_FOUND[NLINE++] = o; }
    return NLINE ? LINE_FOUND[0] : 0;
}

/* look for something that stays the same when one variable changes */
static Tree *look_for(Inq *I, Question *q, const int *rel, int n, long long units, const double *menu, const double *y0, const double *e0, int *which, int *with, int *item) {
    #define FITS(m) (n > 1 || MENU[m][0] == 0 || MENU[m][0] == 3 || MENU[m][0] == 5)
    double sum = 0; for (int m = 0; m < NMENU; m++) if (FITS(m)) sum += menu[m];
    double u = unit(I) * sum; int m = 0; for (int k = 0; k < NMENU; k++) if (FITS(k)) { m = k; u -= menu[k]; if (u <= 0) break; }
    int i = rel[below(I, n)], j = i, np = 0, pl[MAXP];
    if (MENU[m][0] == 1 || MENU[m][0] == 2) do j = rel[below(I, n)]; while (j == i);
    *which = i; *with = j; *item = m;
    if (MENU[m][0] == 2) {                                           /* two together: the tongue's proposals, one after the other */
        const double *xi = I->col[i], *xj = I->col[j], *two[2] = {xi, xj}; long long until = I->spent + units; pay(I, SEARCH / 8);
        for (int k = 0; k < I->mind->npair && I->spent < until && I->left > 0; k++) {
            const Tree *t = &I->mind->pair[k]; Row u, z, ez, v[MAXN]; pay(I, t->n); forward(t, two, 0, 0, 0, u, v);
            int bad = 0; ALL bad |= !isfinite(u[r]); if (bad) continue;
            double *w = take(I, sizeof(Row)); memcpy(w, u, sizeof u); I->col[i] = I->at[MENU[m][1]]; I->col[j] = w; value_of(I, q, I->col, z, ez); I->col[i] = xi; I->col[j] = xj;
            if (same(y0, e0, z, ez)) { Tree *f = take(I, sizeof *f); *f = *t; f->own = 2; f->root2 = -1; f->np = 1; f->place[0] = MENU[m][1]; return f; }
            for (int g = 0; g < I->mind->nmore; g++) {
                const Tree *t2 = &I->mind->more[g]; Row o, eo; pay(I, t2->n); lifted(t2, two, z, ez, o, eo); if (!same(y0, e0, o, eo)) continue;
                Tree *f = take(I, sizeof *f); *f = *t; int at[MAXN]; for (int a = 0; a < t2->n; a++) at[a] = put_node(f, t2->op[a], t2->op[a] >= NEG ? at[t2->a[a]] : t2->a[a], t2->op[a] >= ADD ? at[t2->b[a]] : 0);
                f->own = 2; f->root2 = at[t2->root2]; f->np = 1; f->place[0] = MENU[m][1]; return f; }
        }
        return 0;
    }
    for (int k = 1; k < 3; k++) if (MENU[m][k] >= 0) pl[np++] = MENU[m][k];
    if (MENU[m][0] == 4) return look_along(I, q, rel, n, units, i, pl, np);
    if (MENU[m][0] == 5) return look_terms(I, q, rel, n, i, 0);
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
    int alone = MENU[m][0] == 3;                                     /* the quantity from the variable and the parts, and no G */
    int f = seek(I->mind->look[np], rows, 1, np, about, x, y, 0, 0, !alone, fmin(1e-5, fmax(1e-8, 100 * off)), units, room, room, share, &when, ans, &len, line, lev, st);
    pay(I, SEARCH + when);
    if (f != 1) return 0;
    Tree *t = take(I, sizeof *t); memset(t, 0, sizeof *t); for (int k = 0; k < 2; k++) { char w[40]; snprintf(w, sizeof w, "%.10g", line[k]); double v = strtod(w, 0); if (fabs(v - line[k]) <= 1e-11 * fabs(line[k]) || fabs(line[k]) < 1e-11) line[k] = fabs(line[k]) < 1e-11 ? 0 : v; }
    t->root = read_node(I->mind->look[np], ans, len, &at, 1, 0, alone ? 0 : pl, line, t); t->root2 = -1;
    if (t->root < 0) return 0;
    int used[MAXP] = {0}, to[MAXP] = {0};                            /* only the places that it names */
    for (int k = 0; k < t->n; k++) if (t->op[k] == T_P) used[t->a[k]] = 1;
    for (int k = 0; k < np; k++) if (used[k]) { to[k] = t->np; t->place[t->np++] = pl[k]; }
    for (int k = 0; k < t->n; k++) if (t->op[k] == T_P) t->a[k] = to[t->a[k]];
    t->own = alone ? 3 : i == j; hang(t);
    return t;
}

/* ---------------------------------------------------------------- the search for the cheapest way to the end */
/* A question that was met. It is found out by a sentence, or by a split all of whose parts are found out. V: units that this is expected to take from now on, by the cheapest way that is known */
typedef struct Node {
    struct Node *next; Question *q; int n0, n, c, kind, tries, have, open, dead, said; long long again; int *rel0, *rel, *ord, *turn, *fails; unsigned char *gone; Probe *pr;
    Row y, e; double diag[4], *prof, off; int seen;                  /* its print, as far as it was asked for */
    double once, own, T, V, total; const double *rate, *dear, *doing, *menu; size_t cell; Split alt[NALT]; Answer *a; char tested, busy, listed; int looked, lined, changed, nchanges; int no[4], nno; uint64_t key;      /* busy: it is being worked on, so a way that leads back to it leads nowhere; no: forms that it turned out not to be */
} Node;

static double toil_of(const Mind *M, int n) { return n <= 0 ? 0 : M->toil[n]; }
static Node *node_of(Inq *I, Question *q, int *rel, int n, const double *y, const double *e, int tested) {      /* the same values, the same question */
    uint64_t h = 1469598103934665603ULL; ALL { float f = (float)y[r]; uint32_t u; memcpy(&u, &f, 4); h = (h ^ u) * 0x9E3779B97F4A7C15ULL; h ^= h >> 31; }
    h |= 1; int at = (int)(h & (uint64_t)I->kmask), room = I->nknown * 2 <= I->kmask; while (I->known[at].key && I->known[at].key != h) at = (at + 1) & I->kmask;
    if (I->known[at].key) return I->known[at].node;
    Node *o = take(I, sizeof *o); memset(o, 0, sizeof *o); o->q = q; o->rel0 = rel; o->n0 = o->n = n; memcpy(o->y, y, sizeof(Row)); memcpy(o->e, e, sizeof(Row)); o->tested = (char)tested;
    o->T = o->V = toil_of(I->mind, n); o->next = I->all; I->all = o; o->key = h;
    if (room) { I->known[at] = (Known){h, o}; I->nknown++; }
    return o;
}
static double part_costs(const Inq *I, const Split *s, int k) {
    if (!s->q[k]) return 0;
    if (s->kid[k]) return s->kid[k]->a ? 0 : s->kid[k]->V;
    return toil_of(I->mind, s->nrel[k]);
}
static double split_costs(const Inq *I, const Split *s) {
    double z = 0; if (s->bad) return 1e300; if (s->rule->own == 9) return s->kid[0] && (s->kid[0]->dead || s->kid[0]->busy) ? 1e300 : s->kid[0] && s->kid[0]->a ? 0 : fmax(part_costs(I, s, 0), s->kid[0] ? s->kid[0]->total : 0);      /* made by a change: it is expected to take as much again as it took */ for (int k = 0; k <= s->rule->np; k++) { if (s->kid[k] && (s->kid[k]->dead || s->kid[k]->busy)) return 1e300; z += part_costs(I, s, k); } return z;
}
static int size_of(const Answer *a) {
    if (a->kind == A_NUM) return 1;
    if (a->kind == A_WHOLE) return (int)a->form->cost + 2;
    if (a->kind == A_TRUE) return 3 * a->act + 3;
    if (a->kind == A_LOOP) return 30 * size_of(a->part[0]);
    if (a->kind == A_SAID) return a->said->n;
    int n = a->rule->n + (a->G ? size_of(a->G) : 0); for (int k = 0; k < a->rule->np; k++) n += size_of(a->part[k]);
    return n;
}
static Answer *say_as_answer(Inq *I, Tree *u, int act) { Answer *a = take(I, sizeof *a); memset(a, 0, sizeof *a); a->kind = A_SAID; a->said = u; a->act = act; return a; }
static void note_rule(Record *A, const Tree *u, int left) { if (A && A->nfound < A->mostfound) { A->found[A->nfound] = *u; A->left[A->nfound++] = left; } }
static void add_split(Inq *I, Node *o, const Split *s) {
    for (int k = 0; k < o->have; k++) if (o->alt[k].rule == s->rule && o->alt[k].i == s->i && o->alt[k].j == s->j) return;
    if (o->have < NALT) { o->alt[o->have++] = *s; return; }
    int w = 0; double top = -1; for (int k = 0; k < NALT; k++) { double c = split_costs(I, &o->alt[k]); if (c > top) { top = c; w = k; } }
    if (split_costs(I, s) < top) o->alt[w] = *s;
}
/* of the rules that a look may mean, the one that saves most */
static int split_found(Inq *I, Node *o, Tree *u, int act, int it, int k, int with, Split *s) {
    int got = 0;
    if (MENU[it][0] >= 4) { int m = NLINE; Tree *all[12]; memcpy(all, LINE_FOUND, sizeof all); for (int z = 0; z < m; z++) { Split t; if (split(I, o->q, all[z], act, o->rel, o->n, o->rel0[k], &o->pr[k], o->y, o->e, &t) && (!got || t.saves > s->saves)) { *s = t; got = 1; } } if (got) note_rule(I->rec, s->rule, s->size - o->n); return got; }
    got = u->own == 2 ? join(I, o->q, u, act, o->rel, o->n, o->rel0[k], with, &o->pr[k], o->y, o->e, s) : split(I, o->q, u, act, o->rel, o->n, o->rel0[k], &o->pr[k], o->y, o->e, s);
    note_rule(I->rec, u, got ? s->size - o->n : 1000); return got;
}
static int at_of(const Node *o, int var) { int k = 0; while (o->rel0[k] != var) k++; return k; }

#include "recall.c"
#ifdef PERFECT
#include "perfect.c"
#include "change.c"
#endif

static void open_node(Inq *I, Node *o);
static Node *kid_of(Inq *I, Split *s, int k) {
    if (!s->kid[k]) { Row y, e; value_of(I, s->q[k], I->col, y, e); s->kid[k] = node_of(I, s->q[k], s->rel[k], s->nrel[k], y, e, s->seen[k]); }
    return s->kid[k];
}
/* Is the question simply related to one that was found out before in this inquiry? If one over the other, times it, less it or with it answers to fewer variables than the question does, that is a split: what is left is this,
 * and the other one is known */
static Tree RELATION[4]; static int RELATIONS_MADE;
static void make_relations(void) {
    static const int OP_[4] = {MUL, DIV, ADD, SUB}; if (RELATIONS_MADE) return;       /* u = g * k, g / k, g + k, g - k */
    for (int h = 0; h < 4; h++) { Tree *t = &RELATION[h]; memset(t, 0, sizeof *t); t->root2 = -1; t->own = 1; t->np = 1; put_node(t, T_G, 0, 0); put_node(t, T_P, 0, 0); t->root = put_node(t, OP_[h], 0, 1); hang(t); }
    RELATIONS_MADE = 1;
}
static void peek(Inq *I, Node *o, Split *s);
static void solved_now(Inq *I, Node *o) { if (o->a && !o->listed && o->n >= 2 && o->a->kind != A_NUM && I->nsolved < MOSTSOLVED) { o->listed = 1; I->solved[I->nsolved++] = o; } }
static void relate(Inq *I, Node *o) {
    int n = o->n; const int *rel = o->rel; if (n < 3) { o->looked = I->nsolved; return; }
    char in[MAXV] = {0}; for (int k = 0; k < n; k++) in[rel[k]] = 1;
    Order *w = order_of(I, o->q, rel, n); int at = w->at, nb = (w->n + at - 1) / at; double top = 0; Split best; int got = 0;
    for (int z = o->looked; z < I->nsolved && I->left > 0; z++) {
        Node *b = I->solved[z]; if (!b->a || b->a->wrong || b == o) continue;
        int both = 0, extra = 0; for (int k = 0; k < b->n; k++) if (in[b->rel[k]]) both++; else extra++;
        if (both < 2 || extra >= n || both * 4 < n) continue;
        int size = size_of(b->a); Row k0; said_value(b->a, I->col, k0); pay(I, size); double off = 0; int bad = 0; ALL { if (isfinite(k0[r]) != isfinite(b->y[r])) bad = 1; else if (isfinite(k0[r]) && k0[r] != 0) off = fmax(off, fabs(k0[r] - b->y[r]) / fabs(k0[r])); } if (bad || off > 1e-6) continue;
        double sure = fmax(1e-14, 2 * off); Row g0[4], e0[4]; for (int h = 0; h < 4; h++) ALL related(h, o->y[r], o->e[r], k0[r], sure * fabs(k0[r]), &g0[h][r], &e0[h][r]);
        int left[4] = {extra, extra, extra, extra}, alive = 15, *keep[4]; for (int h = 0; h < 4; h++) { keep[h] = take(I, (n + extra + 1) * sizeof(int)); int m = 0; for (int k = 0; k < b->n; k++) if (!in[b->rel[k]]) keep[h][m++] = b->rel[k]; }
        char shared[MAXV] = {0}; for (int k = 0; k < b->n; k++) shared[b->rel[k]] = 1; I->nrelated++;
        /* what only the question has stays; first the batches with shared variables */
        for (int pass = 0; pass < 1 && alive; pass++) for (int c = 0; c < nb && alive && I->left > 0; c++) {
            int k0_ = c * at, k1_ = k0_ + at < w->n ? k0_ + at : w->n, any = 0; for (int k = k0_; k < k1_; k++) any |= in[w->var[k]] && shared[w->var[k]];
            if (!any) { for (int k = k0_; k < k1_; k++) if (in[w->var[k]]) for (int h = 0; h < 4; h++) keep[h][left[h]++] = w->var[k]; }
            else {
                const double *was[R]; Row u, eu, v; for (int k = k0_; k < k1_; k++) { was[k - k0_] = I->col[w->var[k]]; I->col[w->var[k]] = changed(I, &w->one[k], w->var[k], k - k0_, at); }
                value_of(I, o->q, I->col, u, eu); said_value(b->a, I->col, v); pay(I, size); for (int k = k0_; k < k1_; k++) I->col[w->var[k]] = was[k - k0_];
                for (int h = 0; h < 4; h++) if (alive >> h & 1) { Row g, e; ALL related(h, u[r], eu[r], v[r], sure * fabs(v[r]), &g[r], &e[r]);
                    for (int k = k0_; k < k1_; k++) if (in[w->var[k]] && (!shared[w->var[k]] || differs(g0[h], e0[h], g, e, k - k0_, at))) keep[h][left[h]++] = w->var[k]; }
            }
            for (int h = 0; h < 4; h++) if (left[h] >= n) alive &= ~(1 << h);
        }
        for (int h = 0; h < 4; h++) if ((alive >> h & 1) && left[h] < n && usable(g0[h], e0[h])) {
            double saves = 1 - toil_of(I->mind, left[h]) / fmax(1, toil_of(I->mind, n)); if (saves <= top) continue; top = saves; got = 1;
            Question *g = take(I, sizeof *g); memset(g, 0, sizeof *g); g->kind = 3; g->up = o->q; g->other = b->q; g->how = h; g->from = -1; g->i = rel[0]; g->known[0] = b->a; g->sure[0] = sure; g->size[0] = size;
            memset(&best, 0, sizeof best); best.act = -1; best.i = b->rel[0]; best.j = z; best.rule = &RELATION[h]; best.q[0] = g; best.q[1] = b->q; best.nrel[0] = left[h]; best.rel[0] = keep[h]; best.seen[0] = best.seen[1] = 1; best.nrel[1] = b->n; best.rel[1] = b->rel; best.kid[1] = b; best.size = left[h]; best.saves = saves;
        }
    }
    o->looked = I->nsolved;
    if (got) { I->frelated++; peek(I, o, &best); add_split(I, o, &best); }
}
/* what a split leaves: is it known? */
static void peek(Inq *I, Node *o, Split *s) {
    for (int k = s->rule->np; k >= 0 && I->left > 0; k--) if (s->q[k]) { Node *b = kid_of(I, s, k); if (b != o && !b->open) { long long u0 = I->spent; open_node(I, b); b->total += (double)(I->spent - u0); } }
    double c = split_costs(I, s); s->saves = c > 1e299 ? 0 : 1 - c / fmax(1, o->T);
}

static void note_item(Record *A, int held, double saves) {
    if (!A || !A->items || A->nitems >= A->mostitems) return; float *z = A->items + 26 * (size_t)A->nitems++; for (int k = 0; k < 12; k++) { z[k] = ITEM[k]; z[12 + k] = CLOSED[k]; } z[24] = (float)held; z[25] = (float)saves;
}
static void open_node(Inq *I, Node *o) {
    o->open = 1; const Mind *M = I->mind; Record *A = I->rec; Question *q = o->q; const double *y = o->y, *e = o->e; int n = o->n0;
    if (n && (n <= FEW || remembers(M)) && !o->tested) { int *z = take(I, n * sizeof(int)); n = answers_to(I, q, o->rel0, n, y, e, z, 0, n, 0); o->rel0 = z; }
    o->n0 = o->n = n;
    if (n == 0) {                                                    /* a number */
        double v[R]; int m = 0; ALL if (isfinite(y[r])) v[m++] = y[r];
        o->dead = 1; if (!m) return;
        if (!usable(y, e)) ALL if (y[r] != 0) return;
        for (int i = 1; i < m; i++) { double z = v[i]; int k = i; while (k && v[k - 1] > z) { v[k] = v[k - 1]; k--; } v[k] = z; }
        Answer *a = take(I, sizeof *a); memset(a, 0, sizeof *a); a->num = v[m / 2]; o->a = a; o->dead = 0; return;
    }
    if (!usable(y, e)) { o->dead = 1; return; }
    int acts = M->nrules + NSAY + NLOOK, c = class_of(n), kind = q->kind == 0 ? 0 : q->kind == 2 ? 1 : 2; size_t cell = (size_t)kind * NCLASS + c; I->nodes++;
    o->c = c; o->kind = kind; o->cell = cell; o->T = toil_of(M, n); o->once = cost_of(q);
    o->rate = M->rate + ((size_t)(q->from + 1) * NCLASS + c) * acts; o->dear = M->dear + c * acts; o->doing = M->doing + cell * acts * NSTEP; o->menu = M->menu + cell * NMENU;
    o->pr = take(I, n * sizeof(Probe)); memset(o->pr, 0, n * sizeof(Probe)); o->turn = take(I, acts * sizeof(int)); o->fails = take(I, acts * sizeof(int)); memset(o->turn, 0, acts * sizeof(int)); memset(o->fails, 0, acts * sizeof(int));
    int *ord = o->ord = take(I, n * sizeof(int)); for (int k = 0; k < n; k++) ord[k] = k;
    for (int k = n - 1; k > 0; k--) { int s = below(I, k + 1), t = ord[k]; ord[k] = ord[s]; ord[s] = t; }
    o->rel = take(I, n * sizeof(int)); memcpy(o->rel, o->rel0, n * sizeof(int)); o->gone = take(I, n); memset(o->gone, 0, n);
    if (remembers(M)) { o->a = recall(I, o); if (o->a) { if (M->relates & 1) solved_now(I, o); return; } }
    if (M->relates & 1) relate(I, o);
#ifdef PERFECT
    if (o->have == 0 && perfect_key(I, o)) return;
#endif

    if (A && A->study && unit(I) < M->curious) {                     /* now and then, before anything else is tried: what would an act do here, whatever its turn? */
        long long u0 = I->spent; const int *rel = o->rel, *rel0 = o->rel0; Probe *pr = o->pr; double once = o->once;
        if ((M->relates & 8) && A->items && unit(I) < 0.5) {         /* new sets of terms */
            for (int t = 0; t < 4 && I->left > 0; t++) {
                int k = below(I, n); Split s; Tree *u = look_terms(I, q, rel, n, rel0[k], 0); signed char it_[12], cl_[12]; memcpy(it_, ITEM, 12); memcpy(cl_, CLOSED, 12);
                int held = u && split_found(I, o, u, M->nrules + NSAY, NMENU - 1, k, rel0[k], &s); memcpy(ITEM, it_, 12); memcpy(CLOSED, cl_, 12); note_item(A, held, held ? s.saves : 0); if (held) { peek(I, o, &s); add_split(I, o, &s); }
            }
        } else
        if (A->nstudy < A->moststudy && M->nrules && unit(I) < 0.6) {                        /* every rule that is known, for one variable */
            int k = below(I, n), u = 0; probe_own(I, q, &pr[k], rel0[k]);
            if (n == 1 || !same(y, e, pr[k].own, pr[k].eown)) {
                for (int v = 0; v < NPLACE; v++) probe(I, q, &pr[k], rel0[k], v);
                size_t wide = 4 + WIDE * M->nrules; float *row = take(I, wide * sizeof(float)); row[0] = (float)c; row[1] = (float)n; row[2] = (float)q->from; row[3] = (float)((double)(I->spent - u0) / (once * (NPLACE + 1)));
                uint64_t since = I->since, mine = ++I->studies * 1000;       /* a part of a question that is studied may be studied too (peek): each has a row, a number and a beginning of its own */
                I->since = I->ntold;                                 /* a rule is charged for what the rules before it had asked for as if it were the only one */
                for (; u < M->nrules && I->left > 0; u++) {
                    I->payer = mine + u + 1; I->borrowed = 0; Split s; long long v0 = I->spent; int got = split(I, q, &M->rule[u], u, rel, n, rel0[k], &pr[k], y, e, &s); float *z = row + 4 + WIDE * u;
                    z[MAXP + 1] = (float)((double)(I->spent - v0 + I->borrowed) / once); long long lent = I->payer; I->payer = 0;
                    if (got && remembers(M)) { peek(I, o, &s); add_split(I, o, &s); }
                    for (int v = 0; v <= MAXP; v++) z[v] = got && v <= M->rule[u].np ? (s.q[v] && s.kid[v] && s.kid[v]->a ? 0.0f : (float)s.nrel[v]) : -1;
                    I->payer = (uint64_t)lent;
                }
                I->payer = 0; I->since = since;
                if (u == M->nrules && A->nstudy < A->moststudy) memcpy(A->study + (size_t)A->nstudy++ * wide, row, wide * sizeof(float));
            }
        } else if (A->ntrial < A->mosttrial) {                       /* or one search of a size drawn by lot */
            double row[8], lot = unit(I); int look = n > SAYMOST || lot < 0.5, most = 0; while (most + 1 < (look ? NLOOK : NSAY) && (4LL << (8 + 2 * (most + 1))) <= I->left) most++;
            long long size = 1LL << (8 + 2 * below(I, most + 1)); row[0] = c; row[1] = n; row[2] = look; row[3] = (double)size; row[5] = 0; row[6] = once; row[7] = q->from; Split s;
            if (!look) { Tree *u = say_it(I, q, rel, n, size); if (u) { o->a = say_as_answer(I, u, M->nrules); row[5] = 1; } }
            else {
                int wh = 0, wi = 0, it = 0; Tree *u = look_for(I, q, rel, n, size, o->menu, y, e, &wh, &wi, &it); Done *D = A->menus ? &A->menus[cell * NMENU + it] : 0; if (D) D->tried++;
                int held = u && split_found(I, o, u, M->nrules + NSAY, it, at_of(o, wh), wi, &s); if (held) { if (remembers(M)) peek(I, o, &s); row[5] = fmax(0, s.saves); add_split(I, o, &s); if (D && s.saves > 0) D->won += s.saves; } if (MENU[it][0] == 5) note_item(A, held, held ? s.saves : 0);
            }
            row[4] = (double)(I->spent - u0); if (I->left > 0 && A->ntrial < A->mosttrial) memcpy(A->trial + 8 * A->ntrial++, row, sizeof row);
        }
    }
}

/* one more act on the question itself. Returns 0 when there is none left */
static int own_act(Inq *I, Node *o) {
    const Mind *M = I->mind; Record *A = I->rec; Question *q = o->q; const double *y = o->y, *e = o->e, *rate = o->rate, *shake = M->shake ? M->shake + (size_t)o->c * (M->nrules + NSAY + NLOOK) : 0; Probe *pr = o->pr; int *ord = o->ord, *rel0 = o->rel0, *rel = o->rel, n0 = o->n0, acts = M->nrules + NSAY + NLOOK;
    int act = -1, step = step_of(o->tries / o->n); double top = -1e9;  /* what saves most for what it takes, as far as the mind knows */
    for (int k = 0; k < acts; k++) {
        if (o->turn[k] < 0 || rate[k] < -1e8) continue;
        double takes = o->dear[k];
        if (k < M->nrules) { const Tree *t = &M->rule[k]; if (t->own == 2) takes += 1; else { const Probe *p = &pr[ord[o->turn[k]]]; if (t->own == 4) takes += !p->hasown + (p->spots ? 0.2 : t->np); else { takes += t->own ? !p->hasown : 1 + t->np; for (int v = 0; v < t->np; v++) takes += !p->has[t->place[v]]; } } }
        else takes = BLOCKS + o->dear[k] / o->once;
        double s = (shake ? rate[k] + shake[k] : rate[k]) + M->patience[fails_(o->fails[k])] + o->doing[(size_t)k * NSTEP + step] - log(takes + 0.02); if (s > top) { top = s; act = k; }
    }
    if (act < 0) return 0;
    if ((M->relates & 2) && act >= M->nrules && o->lined < o->n0) {   /* before any search: is there a relation between plain terms along one of the variables? */
        int k = ord[o->lined++]; Split s; if (o->gone[k]) return 1; look_terms(I, q, rel, o->n, rel0[k], 1); if (!NLINE) return 1;
        if (split_found(I, o, LINE_FOUND[0], M->nrules + NSAY, NMENU - 1, k, rel0[k], &s)) { if (remembers(M)) peek(I, o, &s); add_split(I, o, &s); } return 1;
    }
    long long before = I->spent; Split s; int got = 0, wh = 0; Done *D = A && A->done ? &A->done[(o->cell * acts + act) * NSTEP + step] : 0; o->tries++;
    if (act < M->nrules) {
        const Tree *t = &M->rule[act]; int two = t->own == 2, at = o->turn[act], k = ord[at % n0]; if (two && n0 < 2) { o->turn[act] = -1; return 1; }
        int k2 = two ? ord[(at % n0 + 1 + at / n0) % n0] : k; if (++o->turn[act] >= (two ? n0 * (n0 - 1) : n0)) o->turn[act] = -1;
        if (o->gone[k] || o->gone[k2]) return 1;
        if (!pr[k].hasown) { probe_own(I, q, &pr[k], rel0[k]);
            if (o->n > 1 && same(y, e, pr[k].own, pr[k].eown)) { o->gone[k] = 1; int z = 0; for (int u = 0; u < o->n; u++) if (rel[u] != rel0[k]) rel[z++] = rel[u]; o->n = z; return 1; } }     /* it does not matter here */
        if (D) D->tried++;
        got = two ? join(I, q, t, act, rel, o->n, rel0[k], rel0[k2], &pr[k], y, e, &s) : split(I, q, t, act, rel, o->n, rel0[k], &pr[k], y, e, &s); if (!got) o->fails[act]++;
    } else if (act < M->nrules + NSAY) {
        int b = act - M->nrules; o->turn[act] = -1; if (o->n > SAYMOST || b < o->said) return 1;
        if (D) D->tried++;
        Tree *u = say_it(I, q, rel, o->n, 1LL << (8 + 2 * b));
        if (u) { o->a = say_as_answer(I, u, act); if (D) D->won++; } else o->said = b + 1;
        return 1;
    } else {
        if (++o->turn[act] >= 3 * o->n + 3) o->turn[act] = -1;
        o->fails[act]++; if (D) D->tried++;
        int it = 0, wi = 0; Tree *u = look_for(I, q, rel, o->n, 1LL << (8 + 2 * (act - M->nrules - NSAY)), o->menu, y, e, &wh, &wi, &it); Done *E = A && A->menus ? &A->menus[o->cell * NMENU + it] : 0; if (E) E->tried++;
        if (u && (got = split_found(I, o, u, act, it, at_of(o, wh), wi, &s)) && E && s.saves > 0) E->won += s.saves;
        if (MENU[it][0] == 5) note_item(A, got, got ? s.saves : 0);
    }
    if (got) { s.paid = (double)(I->spent - before); if (remembers(M)) peek(I, o, &s); if (D && s.saves > 0) D->won += s.saves; add_split(I, o, &s); }
    return 1;
}

static void work_on(Inq *I, Node *o);
/* go on with a split: the part that is expected to take least; when all of them are found out, so is the question */
static void go_on(Inq *I, Node *o, Split *s) {
    int k = -1; double least = 1e301; for (int z = s->rule->np; z >= 0; z--) if (s->q[z] && !(s->kid[z] && s->kid[z]->a)) { double c = part_costs(I, s, z); if (c < least) { least = c; k = z; } }     /* what is held before G when they are alike */
    if (k >= 0) {
        Node *b = kid_of(I, s, k); if (b->busy) return;
        if (!b->a && !b->dead) work_on(I, b);
        if (!b->a) return;
        if (k && s->q[0] && s->rule->own != 2 && !(s->q[0]->known[k - 1] && !s->q[0]->known[k - 1]->wrong)) {      /* what was found out is not asked for any more, if that takes less */
            int size = size_of(b->a); if (size <= cost_of(s->q[0]->up)) {
                Row w, y, e; double off = 0; value_of(I, s->q[k], I->col, y, e); said_value(b->a, I->col, w); ALL if (isfinite(y[r]) != isfinite(w[r])) off = 1; else if (isfinite(y[r]) && y[r] != 0) off = fmax(off, fabs(w[r] - y[r]) / fabs(y[r]));
                if (off < 1e-6) { s->q[0]->known[k - 1] = b->a; s->q[0]->sure[k - 1] = fmax(1e-14, 2 * off); s->q[0]->size[k - 1] = size; } }
        }
        for (int z = 0; z <= s->rule->np; z++) if (s->q[z] && !(s->kid[z] && s->kid[z]->a)) return;
    }
    Answer *a = take(I, sizeof *a); memset(a, 0, sizeof *a); a->kind = s->rule->own == 2 ? A_JOIN : s->rule->own == 9 ? A_LOOP : A_RULE; a->rule = s->rule; a->act = s->act; a->i = s->i; a->j = s->j;
    if (s->q[0]) a->G = s->kid[0]->a;
#ifdef PERFECT
    if (a->kind == A_LOOP) { a->part[0] = a->G; loop_made(I, a); }
#endif
    for (int z = 1; z <= s->rule->np; z++) if (s->q[z]) a->part[z - 1] = s->kid[z]->a;
    o->a = a;
}
/* one step on the cheapest way to the end */
static void work_on(Inq *I, Node *o) {
    long long u0 = I->spent; I->depth++; o->busy = 1; const Mind *M = I->mind;
    if (!o->open) {
        open_node(I, o);
    } else for (;;) {
        int b = -1; double C = 1e300; for (int k = 0; k < o->have; k++) { double c = split_costs(I, &o->alt[k]); if (c < C) { C = c; b = k; } }
        double mine = (b >= 0 ? o->T * (1 - M->enough[o->c]) : o->T) + DOGGED * o->own;       /* to find another way: the longer it was looked for in vain, the more */
        if ((M->relates & 1) && o->pr && o->looked < I->nsolved) { int had_ = o->have; relate(I, o); if (o->have != had_) continue; }
#ifdef PERFECT
        if (perfect_key(I, o) || replayed(I, o)) break;
        if (NCHANGE && (o->own >= CHANGE_AFTER * (1 + o->nchanges) || (b >= 0 && o->alt[b].rule->own == 9 && C > CHANGE_FRESH * toil_of(M, o->n)))) { long long w0 = I->spent; int got = try_change(I, o); o->own += I->spent - w0; if (got) continue; }
#endif
        if (b >= 0 && C <= mine && I->depth < 380) { go_on(I, o, &o->alt[b]); break; }
        long long v0 = I->spent; int had = o->have;
        if (!own_act(I, o)) {
            if (b >= 0 && I->depth < 380) { go_on(I, o, &o->alt[b]); break; }
            if (o->again && I->spent - o->again < 100) { o->dead = 1; break; }      /* when all has been tried: again, looks go other ways */
            o->again = I->spent + 1; for (int k = M->nrules + NSAY; k < M->nrules + NSAY + NLOOK; k++) o->turn[k] = 0;
            break;
        }
        o->own += I->spent - v0;
        if (o->a || I->left <= 0 || o->have != had || I->spent - u0 > fmax(512, 0.05 * o->T)) break;
    }
    if (!o->a && !o->dead) { double C = 1e300; for (int k = 0; k < o->have; k++) C = fmin(C, split_costs(I, &o->alt[k])); double mine = (o->have && C < 1e299 ? o->T * (1 - M->enough[o->c]) : o->T) + DOGGED * o->own; o->V = o->open == 1 && !o->pr ? o->T : fmin(C, mine); }
    if (M->relates & 1) solved_now(I, o);
    o->busy = 0; I->depth--; o->total += (double)(I->spent - u0);
}

/* ---------------------------------------------------------------- the answer as a formula */
static void said_value(const Answer *a, const double **col, double *out) {
    if (a->kind == A_NUM) { ALL out[r] = a->num; return; }
    Row v[MAXN], G, part[MAXP];
    if (a->kind == A_SAID) { forward(a->said, col, 0, 0, 0, out, v); return; }
    if (a->kind == A_WHOLE) { whole_value(a->form, a->who, a->num, a->shift, col, out); return; }
#ifdef PERFECT
    if (a->kind == A_TRUE) { Row off; int was = NOW->plain; FREE++; NOW->plain = 1; value_of(NOW, a->told, col, out, off); NOW->plain = was; FREE--; return; }
    if (a->kind == A_LOOP) { loop_value(a, col, out); return; }
#endif
    if (a->kind == A_JOIN) {
        const double *two[2] = {col[a->i], col[a->j]}, *was = col[a->j]; Row z[1] = {{0}}; forward(a->rule, two, 0, 0, (const Row *)z, G, v); col[a->j] = G; said_value(a->part[0], col, out); col[a->j] = was;
        if (a->rule->root2 >= 0) { memcpy(z[0], out, sizeof(Row)); forward(a->rule, two, 0, 0, (const Row *)z, 0, v); memcpy(out, v[a->rule->root2], sizeof(Row)); }
        return;
    }
    if (a->G) said_value(a->G, col, G); else memset(G, 0, sizeof G);
    for (int k = 0; k < a->rule->np; k++) said_value(a->part[k], col, part[k]);
    forward(a->rule, 0, col[a->i], G, (const Row *)part, out, v);
}
static int write_answer(const Answer *a, double *out, int n, int most) {        /* reading order: kind, then what belongs to it */
    if (n + 5 * MAXN + 12 > most) return n;
    if (!a) { out[n++] = A_NUM; out[n++] = 0; return n; }
    out[n++] = a->kind;
    if (a->kind == A_NUM) { out[n++] = a->num; return n; }
    if (a->kind == A_WHOLE) {
        const Form *f = a->form; if (n + 6 + f->n + 4LL * f->len > most) return n;
        out[n++] = f->n; out[n++] = f->len; out[n++] = f->root; out[n++] = a->num; out[n++] = a->shift; for (int r = 0; r < f->n; r++) out[n++] = a->who[r];
        for (int i = 0; i < f->len; i++) { out[n++] = F_INT(f, off_op)[i]; out[n++] = F_INT(f, off_a)[i]; out[n++] = F_INT(f, off_b)[i]; out[n++] = F_NUM(f, off_num)[i]; }
        return n;
    }
    const Tree *t = a->kind == A_SAID ? a->said : a->rule; out[n++] = a->i; out[n++] = t->np; out[n++] = t->n; out[n++] = t->root; out[n++] = a->kind == A_JOIN ? t->root2 : -1;
    for (int i = 0; i < t->n; i++) { out[n++] = t->op[i]; out[n++] = t->a[i]; out[n++] = t->b[i]; out[n++] = t->num[2 * i]; out[n++] = t->num[2 * i + 1]; }
    if (a->kind == A_JOIN) { out[n++] = a->j; n = write_answer(a->part[0], out, n, most); }
    if (a->kind == A_RULE) { n = write_answer(a->G, out, n, most); for (int k = 0; k < t->np; k++) n = write_answer(a->part[k], out, n, most); }
    return n;
}

/* A question that was left open: how many numbers this takes, variables, units that it took in all and by itself, is it dead, its variables, its print, and the way to it from the quantity: steps of (kind, variable, place) and
 * the rule for what is made of others. */
#ifndef OPENMOST
#define OPENMOST 8
#endif
static int steps_to(const Question *q) { int n = 0; for (; q->kind; q = q->up) n += q->kind >= 3 ? 1000 : 1; return n; }
static long long write_open(const Node *o, double *out, long long most) {
    int n = o->n, L = steps_to(o->q); if (L > 390) return 0;
    const Question *way[400]; int k = L; for (const Question *q = o->q; q->kind; q = q->up) way[--k] = q;
    long long w = 10 + 3LL * n; if (w > most) return 0;
    out[1] = n; out[2] = o->total; out[3] = o->own; out[4] = o->dead; out[5] = L; for (int r = 0; r < n; r++) out[6 + r] = o->rel[r];
    memcpy(out + 6 + n, o->diag, 4 * sizeof(double)); memcpy(out + 10 + n, o->prof, 2 * n * sizeof(double));
    for (k = 0; k < L; k++) {
        const Question *q = way[k]; const Tree *t = q->kind == 2 ? q->rule : 0; if (w + 3 + (t ? 6 + MAXP + 5LL * t->n : 0) > most) return 0;
        out[w++] = q->kind; out[w++] = q->i; out[w++] = q->place;
        if (t) { out[w++] = t->n; out[w++] = t->root; out[w++] = t->root2; out[w++] = t->np; out[w++] = t->own; for (int p = 0; p < MAXP; p++) out[w++] = t->place[p];
            for (int i = 0; i < t->n; i++) { out[w++] = t->op[i]; out[w++] = t->a[i]; out[w++] = t->b[i]; out[w++] = t->num[2 * i]; out[w++] = t->num[2 * i + 1]; } }
    }
    out[0] = (double)w; return w;
}

/* at how many of the points where the variables stand now the answer is wrong */
static int wrong_at(Inq *I, const Question *q, const Answer *a) {
    Row u, v, e; value_of(I, q, I->col, u, e); said_value(a, I->col, v); int off = 0;
    ALL off += isfinite(u[r]) && !(isfinite(v[r]) && fabs(u[r] - v[r]) <= 1e-6 * fmax(fabs(u[r]), fabs(v[r])) + 10 * e[r]);
    return off;
}
/* An answer turned out to be wrong at the points where the variables stand now: of all that was taken for found out, what is wrong here? It is given up, and with it the way on which it was found; what is right stays */
static int faults(Inq *I) {
    Node *w[400]; int m = 0, plain = I->plain; I->plain = 1;
    for (Node *o = I->all; o && m < 400; o = o->next) if (o->a && wrong_at(I, o->q, o->a)) w[m++] = o;
    I->plain = plain;
    for (int k = 0; k < m; k++) w[k]->a->wrong = 1;
    for (int k = 0; k < m; k++) {
        Node *o = w[k]; const Answer *a = o->a;
        if (a->kind == A_NUM) o->dead = 1;
        else if (a->kind == A_WHOLE) { if (o->nno < 4) o->no[o->nno++] = a->act; }
        else if (a->kind != A_SAID) for (int z = 0; z < o->have; z++) { Split *s = &o->alt[z]; if (s->rule != a->rule || s->i != a->i || s->j != a->j) continue; int by = 0; for (int p = 0; p <= s->rule->np; p++) by |= s->q[p] && s->kid[p] && s->kid[p]->a && s->kid[p]->a->wrong; if (!by) s->bad = 1; }
    }
    for (int k = 0; k < m; k++) w[k]->a = 0;
    return m;
}
/* the question to which a way leads (write_open); q0: the quantity */
static Question *way_to(Inq *I, Question *q0, const double *way, int L) {
    Question *q = q0;
    for (int k = 0; k < L; k++) {
        Question *u = take(I, sizeof *u); *u = (Question){(int)way[0], q, (int)way[1], (int)way[2], 0, -1}; way += 3;
        if (u->kind == 2) {
            Tree *t = take(I, sizeof *t); memset(t, 0, sizeof *t); t->n = (int)way[0]; t->root = (int)way[1]; t->root2 = (int)way[2]; t->np = (int)way[3]; t->own = (int)way[4]; for (int p = 0; p < MAXP; p++) t->place[p] = (int)way[5 + p]; way += 5 + MAXP;
            for (int i = 0; i < t->n; i++, way += 5) { t->op[i] = (int)way[0]; t->a[i] = (int)way[1]; t->b[i] = (int)way[2]; t->num[2 * i] = way[3]; t->num[2 * i + 1] = way[4]; }
            hang(t); u->rule = t;
        }
        q = u;
    }
    return q;
}
static Inq *begin(const Law *law, long long purse) {
    Inq *I; if (posix_memalign((void **)&I, 64, sizeof *I)) return 0;
    memset(I, 0, sizeof *I); I->law = law; I->d = law->d; I->left = purse; I->tmask = 1023; I->told = calloc(1024, sizeof(Told)); I->kmask = 4095; I->known = calloc(4096, sizeof(Known));
    for (int p = 0; p < NPLACE; p++) ALL I->at[p][r] = PLACE[p];
    return I;
}
static void end(Inq *I) { for (Block *b = I->mem; b;) { Block *x = b->next; free(b); b = x; } free(I->told); free(I->known); free(I); }
/* the values of a question at 16 rows of values of all variables (x: [variable][16]) and how far off they may be */
int question_values(const Law *law, const double *way, int L, const double *x, double *y, double *e) {
    Inq *I = begin(law, 1LL << 40); if (!I) return -2;
    Question root = {0, 0, 0, 0, 0, -1}; for (int j = 0; j < I->d; j++) { Row *c = take(I, sizeof(Row)); memcpy(c, x + (size_t)j * R, sizeof(Row)); I->col[j] = *c; }
    Row u, v; value_of(I, way_to(I, &root, way, L), I->col, u, v); memcpy(y, u, sizeof u); memcpy(e, v, sizeof v); end(I); return 0;
}
#ifdef PERFECT
/* for tests: the values of the question that change c makes, for variable i (and j), at 16 rows (x: [variable][16]), how far off they may be; returns the units that it took */
long long change_values(const Law *law, int c, int i, int j, const double *x, double *y, double *e) {
    Inq *I = begin(law, 1LL << 40); if (!I) return -1;
    NOW = I; FREE = 0; WANT = R; memset(MADE, 0, sizeof MADE); Question root = {0, 0, 0, 0, 0, -1}, *g = take(I, sizeof *g); memset(g, 0, sizeof *g); g->kind = 5; g->up = &root; g->i = i; g->place = j; g->how = c; g->from = -1; g->last = take(I, sizeof(Last)); ALL g->last->lx[r] = NAN;
    for (int k = 0; k < I->d; k++) { Row *l = take(I, sizeof(Row)); memcpy(l, x + (size_t)k * R, sizeof(Row)); I->col[k] = *l; }
    Row u, v; value_of(I, g, I->col, u, v); memcpy(y, u, sizeof u); memcpy(e, v, sizeof v); long long s = I->spent; end(I); return s;
}
#endif
/* Returns 1: answered, and right at 128 fresh points; 0: no answer; -1: answered and wrong.
 * result: units, values asked, questions, length of the answer, variables that matter, looked up, nanoseconds of the world, nanoseconds in all */
int inquire(const Law *law, const Mind *mind, const double *lo, const double *hi, long long purse, uint64_t seed, Record *rec, double *text, int mosttext, long long *result) {
    if (law->d > MAXV) return -2;
    struct timespec t0, t1; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t0);
    make_relations(); Inq *I; if (posix_memalign((void **)&I, 64, sizeof *I)) return -2;
#ifdef PERFECT
    NOW = I; FREE = 0; memset(MADE, 0, sizeof MADE);
#endif
    memset(I, 0, sizeof *I); I->lo = lo; I->hi = hi; I->law = law; I->mind = mind; I->rec = rec; I->d = law->d; I->left = purse;
    I->tmask = 1023; I->told = calloc(1024, sizeof(Told)); I->kmask = 4095; I->known = calloc(4096, sizeof(Known));
    uint64_t z = seed; for (int i = 0; i < 4; i++) { z += 0x9E3779B97F4A7C15ULL; uint64_t v = z; v = (v ^ (v >> 30)) * 0xBF58476D1CE4E5B9ULL; v = (v ^ (v >> 27)) * 0x94D049BB133111EBULL; I->rng[i] = v ^ (v >> 31); }
    int d = law->d, ret = 0;
    for (int b = 0; b <= BLOCKS; b++) { Row *t = take(I, d * sizeof(Row)); for (int j = 0; j < d; j++) ALL t[j][r] = lo[j] + (hi[j] - lo[j]) * unit(I); if (b < BLOCKS) I->X[b] = t; else I->Y = t; }
    for (int p = 0; p < NPLACE; p++) ALL I->at[p][r] = PLACE[p];
    for (int j = 0; j < d; j++) I->col[j] = I->X[0][j];
    Question root = {0, 0, 0, 0, 0, -1}; Row y, e; value_of(I, &root, I->col, y, e);
    int *c = take(I, d * sizeof(int)), *rel = take(I, d * sizeof(int)); for (int j = 0; j < d; j++) c[j] = j;
    int n = answers_to(I, &root, c, d, y, e, rel, 0, d, 0); Answer *a = 0;
    Node *top = node_of(I, &root, rel, n, y, e, 1);
    for (int round = 0; round < 50 && !a; round++) {
        while (!top->a && !top->dead && I->left > 0) work_on(I, top);
        if (!(a = top->a)) break;
        for (int k = (int)fmin(4, 1 + I->spent / 4000); k > 0 && a; k--) {      /* before the system says so, it tries its answer at 16 new points, and at up to 64 if it took long to find */
            Row *t = take(I, d * sizeof(Row)); for (int j = 0; j < d; j++) { ALL t[j][r] = lo[j] + (hi[j] - lo[j]) * unit(I); I->col[j] = t[j]; }
            if (wrong_at(I, &root, a)) { a = 0; faults(I); top->a = 0; }
        }
        for (int j = 0; j < d; j++) I->col[j] = I->X[0][j];
    }
#ifdef PERFECT
    perfect_end(I);
#endif
    if (rec && rec->wholes) for (Node *o = I->all; o; o = o->next) if (o->pr && o->a && o->a->kind != A_WHOLE && o->n > 0 && rec->nwholes < rec->mostwholes) {       /* what was found out, with its print: to be known from now on */
        long long was = I->left; I->left = 1 << 30; ask_print(I, o, 1); I->left = was - ((1 << 30) - I->left);
        if (o->off <= 1e-7) rec->nwholes += write_whole(o->a, o->rel, o->n, d, o->total, o->diag, o->prof, rec->wholes + rec->nwholes, rec->mostwholes - rec->nwholes); }
    if (rec && rec->open) for (Node *o = I->all; o; o = o->next) if (o->pr && !o->a && o->n > 0 && o->n <= OPENMOST) {     /* what was not found out, and is small enough to be thought about again */
        long long was = I->left; I->left = 1 << 30; ask_print(I, o, 1); I->left = was - ((1 << 30) - I->left);
        if (o->off <= 1e-7) rec->nopen += write_open(o, rec->open + rec->nopen, rec->mostopen - rec->nopen); }
    if (rec) for (const Node *o = I->all; o; o = o->next) if (o->pr && !(o->a && o->a->kind == A_WHOLE)) {       /* what questions took that were not known */
        const Question *q = o->q; if (rec->origin && q->from >= 0) { double *z = rec->origin + 3 * ((size_t)q->from * NCLASS + o->c); z[0]++; z[1] += o->a != 0; z[2] += o->total; }
        if (rec->toll) { double *z = rec->toll + 4 * o->c; z[0]++; z[1] += o->a != 0; z[2] += o->total; if (o->a) z[3] += o->total; } }
    clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t1);
    result[0] = I->spent; result[1] = I->asked; result[2] = I->nodes; result[3] = 0; result[4] = n; result[5] = mind->relates ? I->nrelated * 1000000 + I->frelated : I->again; result[6] = I->world; result[7] = (t1.tv_sec - t0.tv_sec) * 1000000000LL + (t1.tv_nsec - t0.tv_nsec);
    if (a) {                                                         /* the examiner */
        int off = 0, m = 0; double size = 0; ret = 1;
        for (int k = 0; k < 8; k++) {
            Row *t = take(I, d * sizeof(Row)), u, v; for (int j = 0; j < d; j++) { ALL t[j][r] = lo[j] + (hi[j] - lo[j]) * unit(I); I->col[j] = t[j]; }
            world_value(law, I->col, u); said_value(a, I->col, v);
            ALL if (isfinite(u[r])) { size += fabs(u[r]); m++; if (!(fabs(u[r] - v[r]) <= 1e-5 * fmax(fabs(u[r]), 1e-2 * size / m))) off++; }
        }
        if (off > 2) ret = -1;
        if (text) result[3] = write_answer(a, text, 0, mosttext);
    }
    for (Block *b = I->mem; b;) { Block *x = b->next; free(b); b = x; }
    free(I->told); free(I->known); free(I);
    return ret;
}
#ifdef PERFECT
#include "price.c"
#endif
long long inquire_sizeof(int k) {
    const long long s[] = {sizeof(Tree), sizeof(Mind), sizeof(Record), MAXN, MAXP, NPLACE, NSAY, NLOOK, NMENU, SAYMOST, NCLASS, NSTEP, MAXV, R, ASK, SEARCH, sizeof(Form), LOOKP};
    return k < (int)(sizeof s / sizeof *s) ? s[k] : -1;
}
