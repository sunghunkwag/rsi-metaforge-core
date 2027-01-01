/* The system's own search for a change, run for real, to measure what it has to pay (rsi14/byhand/price.py). Only in a core that was compiled with -DPERFECT; the changes are those of core/change.c, the programs come from byhand/programs.c.
 *
 * A try of an act: 16 values of what it makes out of a question that is stuck. It goes on only if there are such values, if they are not the question again, one of its variables or always the same, and if what was made still answers to
 * every variable that the act does not name itself: a symbol can name only the value of the variable that was changed, that of a second one and the answer to what was made, so nothing else can come back. Then an inquiry into it.
 * A try of a symbol: it is worked out on the answer to what was made, at the same 16 rows, and has to give the values of the question. */
typedef int (*Spell)(const void *bag, int node, int *op, int *a, int *b, int most, int *root);
static const int SAYS[] = {E_Z, E_S, E_H, E_W, E_V, E_NIL, ONE, TWO, PI, NEG, INV, SQ, SQRT, EXP, LOG, SIN, COS, TANH, ASIN, E_F, ADD, SUB, MUL, DIV};
static int body_of(Spell sp, const void *bag, int node, Body *o) {
    memset(o, 0, sizeof *o); if (node < 0) { o->n = 1; o->op[0] = E_NIL; return 1; }
    int n = sp(bag, node, o->op, o->a, o->b, 32, &o->root); if (n < 1) return 0;
    o->n = n; for (int k = 0; k < n; k++) { o->op[k] = SAYS[o->op[k]]; if (o->a[k] < 0) o->a[k] = 0; if (o->b[k] < 0) o->b[k] = 0; } return 1;
}
static int prog_of(Spell sp, const void *bag, const int *p, Prog *o) { static const int HOW[] = {ONCE, ONCE, UNTIL, FOR_W, FROM_V}; o->loop = HOW[p[0]]; return body_of(sp, bag, p[0] > 1 ? p[1] : -1, &o->start) && body_of(sp, bag, p[2], &o->body); }
int prog_from(Spell sp, const void *bag, const int *p, Prog *o) { return prog_of(sp, bag, p, o); }
int prog_names_v(const Prog *p) { return p->loop == FROM_V || names(&p->start, E_V) || names(&p->body, E_V); }

/* what the world said once it need not work out again: saves time, not units */
typedef struct { uint64_t key; Row y; } Seen; static __thread Seen *WORLD; enum { SEEN = 1 << 19 };
static void world_kept(const Law *w, const double *const *col, double *out) {
    if (!WORLD) { if (posix_memalign((void **)&WORLD, 64, SEEN * sizeof(Seen))) abort(); memset(WORLD, 0, SEEN * sizeof(Seen)); }
    uint64_t h = (uint64_t)(uintptr_t)w->code * 0x9E3779B97F4A7C15ULL; for (int j = 0; j < w->d; j++) ALL { uint64_t u; memcpy(&u, &col[j][r], 8); h = (h ^ u) * 0x9E3779B97F4A7C15ULL; h ^= h >> 31; } h |= 1;
    Seen *s = &WORLD[h >> 20 & (SEEN - 1)]; if (s->key == h) { memcpy(out, s->y, sizeof(Row)); return; } world_value(w, col, out); s->key = h; memcpy(s->y, out, sizeof(Row));
}
enum { NOTASKED = -2, NOVALUES = 0, NOTNEW, LOSES, STAYS, ANSWERED };                   /* how a try of an act ends */
typedef struct { int n, root, op[600], a[600], b[600]; double num[600]; } Spoken;    /* the answer as one plain formula */
/* out: units of the values and tests, units of the inquiry, variables that it answers to, units to work it out once */
int act_try(const Law *law, const Mind *mind, const double *lo, const double *hi, long long purse, uint64_t seed, const Prog *act, int i, int j, long long *out, Spoken *said) {
    make_relations(); Inq *I = begin(law, 1LL << 40); if (!I) return -1; I->lo = lo; I->hi = hi; I->mind = mind; int d = law->d, end_ = NOVALUES; NOW = I; FREE = 0; WANT = R; memset(MADE, 0, sizeof MADE); out[0] = out[1] = out[2] = out[3] = 0;
    uint64_t z = seed; for (int k = 0; k < 4; k++) { z += 0x9E3779B97F4A7C15ULL; uint64_t v = z; v = (v ^ (v >> 30)) * 0xBF58476D1CE4E5B9ULL; v = (v ^ (v >> 27)) * 0x94D049BB133111EBULL; I->rng[k] = v ^ (v >> 31); }
    for (int b = 0; b <= BLOCKS; b++) { Row *t = take(I, d * sizeof(Row)); for (int k = 0; k < d; k++) ALL t[k][r] = lo[k] + (hi[k] - lo[k]) * unit(I); if (b < BLOCKS) I->X[b] = t; else I->Y = t; }
    for (int k = 0; k < d; k++) I->col[k] = I->X[0][k];
    Question root = {0, 0, 0, 0, 0, -1}, *g = take(I, sizeof *g); Row y0, e0, y, e; value_of(I, &root, I->col, y0, e0);
    int *c = take(I, d * sizeof(int)), *rel0 = take(I, d * sizeof(int)), *rel = take(I, d * sizeof(int)); for (int k = 0; k < d; k++) c[k] = k;
    int n0 = answers_to(I, &root, c, d, y0, e0, rel0, 0, d, 0), in = 0; for (int k = 0; k < n0; k++) in |= rel0[k] == i ? 1 : rel0[k] == j ? 2 : 0; if (!(in & 1) || (j >= 0 && !(in & 2))) { end(I); NOW = 0; return NOTASKED; }      /* all this is known already: the question was worked on before */
    NCHANGE = 1; CHANGE[0].act = *act; CHANGE[0].first.loop = -1; CHANGE_AFTER = 1e300;
    memset(g, 0, sizeof *g); g->kind = 5; g->up = &root; g->i = i; g->place = j; g->how = 0; g->from = -1; g->last = take(I, sizeof(Last)); ALL g->last->lx[r] = NAN;
    I->spent = 0; I->left = purse; ACTS_STOP = 1; value_of(I, g, I->col, y, e); out[3] = I->spent;
    if (!usable(y, e)) goto done;
    end_ = NOTNEW; if (same(y, e, y0, e0)) goto done; { int flat = 1; ALL if (isfinite(y[r]) && isfinite(y[0])) flat &= fabs(y[r] - y[0]) <= 1e-9 * fabs(y[0]) + 10 * (e[r] + e[0]); if (flat) goto done; for (int k = 0; k < d; k++) { int as = 1; ALL if (isfinite(y[r])) as &= fabs(y[r] - I->col[k][r]) <= 1e-9 * fabs(y[r]) + 10 * e[r]; if (as) goto done; } }
    end_ = LOSES;
    int n = answers_to(I, g, rel0, n0, y, e, rel, 0, n0, 0), has = 0; for (int k = 0; k < n; k++) has += rel[k] != i && rel[k] != j; out[2] = n; if (has < n0 - 1 - (j >= 0)) goto done;
    end_ = STAYS; out[0] = I->spent; Node *top = node_of(I, g, rel, n, y, e, 1); Answer *a = 0;
    for (int round = 0; round < 50 && !a; round++) {
        while (!top->a && !top->dead && I->left > 0) work_on(I, top);
        if (!(a = top->a)) break;
        for (int k = (int)fmin(4, 1 + I->spent / 4000); k > 0 && a; k--) { Row *t = take(I, d * sizeof(Row)); for (int u = 0; u < d; u++) { ALL t[u][r] = lo[u] + (hi[u] - lo[u]) * unit(I); I->col[u] = t[u]; } if (wrong_at(I, g, a)) { a = 0; faults(I); top->a = 0; } }
        for (int k = 0; k < d; k++) I->col[k] = I->X[0][k];
    }
    out[1] = I->spent - out[0]; if (a && out[1] + out[0] <= 1.1 * purse) end_ = ANSWERED;
    if (end_ == ANSWERED && said) { ACTS_STOP = 0; const Plain *p = plain_of(I, a, i, j); said->n = 0; if (p && p->n <= 600) { said->n = p->n; said->root = p->root; memcpy(said->op, p->op, p->n * sizeof(int)); memcpy(said->a, p->a, p->n * sizeof(int)); memcpy(said->b, p->b, p->n * sizeof(int)); memcpy(said->num, p->num, p->n * sizeof(double)); } }
done:
    ACTS_STOP = 0; if (!out[0]) out[0] = I->spent; end(I); NOW = 0; return end_;
}
/* what an act says at the 16 rows of an inquiry with this seed: x [variable][16] the rows, y the question's values there, g those of what is made out of it (to look at where a loop ends, and where not) */
int act_values(const Law *law, const Mind *mind, const double *lo, const double *hi, uint64_t seed, const Prog *act, int i, int j, double *x, double *y, double *g_) {
    make_relations(); Inq *I = begin(law, 1LL << 40); if (!I) return -1; I->lo = lo; I->hi = hi; I->mind = mind; int d = law->d; NOW = I; FREE = 0; WANT = R; memset(MADE, 0, sizeof MADE);
    uint64_t z = seed; for (int k = 0; k < 4; k++) { z += 0x9E3779B97F4A7C15ULL; uint64_t v = z; v = (v ^ (v >> 30)) * 0xBF58476D1CE4E5B9ULL; v = (v ^ (v >> 27)) * 0x94D049BB133111EBULL; I->rng[k] = v ^ (v >> 31); }
    for (int b = 0; b <= BLOCKS; b++) { Row *t = take(I, d * sizeof(Row)); for (int k = 0; k < d; k++) ALL t[k][r] = lo[k] + (hi[k] - lo[k]) * unit(I); if (b < BLOCKS) I->X[b] = t; else I->Y = t; }
    for (int k = 0; k < d; k++) I->col[k] = I->X[0][k];
    Question root = {0, 0, 0, 0, 0, -1}, *g = take(I, sizeof *g); Row e; value_of(I, &root, I->col, y, e);
    NCHANGE = 1; CHANGE[0].act = *act; CHANGE[0].first.loop = -1; memset(g, 0, sizeof *g); g->kind = 5; g->up = &root; g->i = i; g->place = j; g->how = 0; g->from = -1; g->last = take(I, sizeof(Last)); ALL g->last->lx[r] = NAN;
    I->spent = 0; I->left = 1LL << 40; value_of(I, g, I->col, g_, e); int spent = (int)I->spent; for (int k = 0; k < d; k++) memcpy(x + R * k, I->col[k], sizeof(Row)); end(I); NOW = 0; return spent;
}
/* which terms belong together along variable i of a question (the number of them, then their codes), with the limits as they stand */
int terms_on(const Law *law, const Mind *mind, const double *lo, const double *hi, uint64_t seed, int i, int *out) {
    Inq *I = begin(law, 1LL << 40); if (!I) return -1; I->lo = lo; I->hi = hi; I->mind = mind; int d = law->d; NOW = I; FREE = 0; WANT = R;
    uint64_t z = seed; for (int k = 0; k < 4; k++) { z += 0x9E3779B97F4A7C15ULL; uint64_t v = z; v = (v ^ (v >> 30)) * 0xBF58476D1CE4E5B9ULL; v = (v ^ (v >> 27)) * 0x94D049BB133111EBULL; I->rng[k] = v ^ (v >> 31); }
    for (int b = 0; b <= BLOCKS; b++) { Row *t = take(I, d * sizeof(Row)); for (int k = 0; k < d; k++) ALL t[k][r] = lo[k] + (hi[k] - lo[k]) * unit(I); if (b < BLOCKS) I->X[b] = t; else I->Y = t; }
    for (int k = 0; k < d; k++) I->col[k] = I->X[0][k];
    Question root = {0, 0, 0, 0, 0, -1}; int *rel = take(I, d * sizeof(int)); for (int k = 0; k < d; k++) rel[k] = k; I->left = 1LL << 40; I->spent = 0; look_terms(I, &root, rel, d, i, 1); for (int k = 0; k < 12; k++) out[k] = CLOSED[k]; int n = CLOSED[0]; end(I); NOW = 0; return n;
}
long long said_sizeof(void) { return (long long)sizeof(Spoken); } long long prog_sizeof(void) { return (long long)sizeof(Prog); }
/* many acts on one question: program k (way, start, body) for the variables i, j of `pair`; ends and units of each. Returns how many were tried */
long acts_try(const Law *law, const Mind *mind, const double *lo, const double *hi, long long purse, uint64_t seed, Spell sp, const void *bag, const int *prog, const int *pair, long m, signed char *ends, int *units) {
    for (long k = 0; k < m; k++) { Prog p; long long o[4]; ends[k] = -1; units[k] = 0; if (!prog_of(sp, bag, prog + 3 * k, &p) || (pair[2 * k + 1] < 0 && prog_names_v(&p))) continue; ends[k] = (signed char)act_try(law, mind, lo, hi, purse, seed, &p, pair[2 * k], pair[2 * k + 1], o, 0); units[k] = (int)(o[0] + o[1]); }
    return m;
}
/* Symbols on an answer: x [variable][16] the rows, want the question's values there. The variable of the answer that stands where the program names F: at; w, v: values of variables i and j. right[k]: rows that are right less rows that are wrong */
long symbols_try(const Spoken *s, int d, const double *x, const double *want, int at, int i, int j, Spell sp, const void *bag, const int *prog, long m, double near_, signed char *right, int *units) {
    Row *col, *v; if (posix_memalign((void **)&col, 64, d * sizeof(Row)) || posix_memalign((void **)&v, 64, s->n * sizeof(Row))) return -1; memcpy(col, x, d * sizeof(Row));
    const double *c[MAXV]; for (int k = 0; k < d; k++) c[k] = col[k]; char *hangs = malloc(s->n); int ops = 0, turns = 0;
    for (int k = 0; k < s->n; k++) { int o = s->op[k]; hangs[k] = o == T_X ? s->a[k] == at : o >= NEG && (hangs[s->a[k]] || (o >= ADD && hangs[s->b[k]])); if (o >= NEG) { if (hangs[k]) turns++; else ops++; } }
    Plain p = {s->n, s->root, ops, turns, (int *)s->op, (int *)s->a, (int *)s->b, (double *)s->num, hangs}; Answer a; memset(&a, 0, sizeof a); a.plain = &p; a.i = at; a.j = -1;
    Law none; memset(&none, 0, sizeof none); none.d = d; Inq *I = begin(&none, 1LL << 40); if (!I) return -1; NOW = I; for (int k = 0; k < d; k++) I->col[k] = c[k];
    for (long k = 0; k < m; k++) {
        Prog q; right[k] = -128; units[k] = 0; if (!prog_of(sp, bag, prog + 3 * k, &q) || (j < 0 && prog_names_v(&q))) continue;
        Who who = {I, 0, &a, c, v, 0}; Row y, off; ROUGHLY = want; int rounds = prog_value(&q, c[i], j >= 0 ? c[j] : 0, said_, &who, y, off, 0), good = 0, bad = 0;
        ALL if (isfinite(want[r])) { if (isfinite(y[r]) && fabs(y[r] - want[r]) <= near_ * fabs(want[r])) good++; else bad++; } right[k] = (signed char)(good - bad); units[k] = ops + rounds * (turns + q.body.n);
    }
    ROUGHLY = 0; end(I); NOW = 0; free(col); free(v); free(hangs); return m;
}
/* Symbols on a relation that a look found along variable i of a question, with the limits as they stand: F(z) is what the relation says with z in the place of the quantity (nothing, if z is the quantity), w the variable along which was
 * looked; v stands for nothing, and programs that name it are not tried. out: terms of the relation (0: none closes), the highest power, the units of the look. right[k]: rows of the line on which program k says the quantity, less the others */
typedef struct { int m; const double *x; } Related;
static void relation_(void *who, const double *one, const double *two, double *y, double *e) {
    (void)two; const Related *p = who; ALL { double v = 0, size = 0; for (int k = 0; k < p->m; k++) { double t = LINE_C[k] * term_f(F_OF(LINE_S[k]), p->x[r]) * raised_to(one[r], B_OF(LINE_S[k])); v += t; size += fabs(t); } y[r] = v; e[r] = 2e-16 * size; }
}
long relation_try(const Law *law, const Mind *mind, const double *lo, const double *hi, uint64_t seed, int i, Spell sp, const void *bag, const int *prog, long m, double near_, long long *out, signed char *right, int *units) {
    Inq *I = begin(law, 1LL << 40); if (!I) return -1; I->lo = lo; I->hi = hi; I->mind = mind; int d = law->d; NOW = I; FREE = 0; WANT = R;
    uint64_t z = seed; for (int k = 0; k < 4; k++) { z += 0x9E3779B97F4A7C15ULL; uint64_t v = z; v = (v ^ (v >> 30)) * 0xBF58476D1CE4E5B9ULL; v = (v ^ (v >> 27)) * 0x94D049BB133111EBULL; I->rng[k] = v ^ (v >> 31); }
    for (int b = 0; b <= BLOCKS; b++) { Row *t = take(I, d * sizeof(Row)); for (int k = 0; k < d; k++) ALL t[k][r] = lo[k] + (hi[k] - lo[k]) * unit(I); if (b < BLOCKS) I->X[b] = t; else I->Y = t; }
    for (int k = 0; k < d; k++) I->col[k] = I->X[0][k];
    Question root = {0, 0, 0, 0, 0, -1}; int *rel = take(I, d * sizeof(int)); for (int k = 0; k < d; k++) rel[k] = k; I->left = 1LL << 40; I->spent = 0; look_terms(I, &root, rel, d, i, 1);
    int high = 0; for (int k = 0; k < ON_LINE; k++) high = high > B_OF(LINE_S[k]) ? high : B_OF(LINE_S[k]); out[0] = ON_LINE; out[1] = high; out[2] = I->spent; Row x, want; memcpy(x, LINE_X, sizeof x); memcpy(want, LINE_Y, sizeof want); Related who = {ON_LINE, x};
    if (ON_LINE) for (long k = 0; k < m; k++) {
        Prog q; right[k] = -128; units[k] = 0; if (!prog_of(sp, bag, prog + 3 * k, &q) || prog_names_v(&q)) continue;
        Row y, off; int rounds = prog_value(&q, x, 0, relation_, &who, y, off, 0), good = 0, bad = 0; ALL { if (isfinite(y[r]) && fabs(y[r] - want[r]) <= near_ * fabs(want[r])) good++; else bad++; } right[k] = (signed char)(good - bad); units[k] = rounds * (3 * ON_LINE + q.body.n);
    }
    end(I); NOW = 0; return ON_LINE ? m : 0;
}
