/* Wholes: what was found out once is known for good, whatever its variables are called.
 *
 * A *form* is an expression over n places (the variables of a question that was found out, in some order). A question with n variables is looked up like this:
 *   the print    the question's values where all of its variables are alike, at four numbers, less the first and over the second difference. They do not depend on the order of the variables, nor on a factor
 *                and a term in front of the whole. They are the key of a table, so that to look up costs the same with ten forms and with a hundred thousand;
 *   the places   which variable stands where: the values with one variable changed and all others alike say it for every variable that is unlike the others. Those that are alike are told apart in
 *                rounds: some of them are given places by lot and a number each, and the others are found by what these do to them. The rounds are worked out when a form is learnt;
 *   the proof    the form has to give the question's values at the 16 points with which every question begins, where all variables differ.
 */
#define ALIKE 1.37                             /* what all variables are when they are alike */
static const double DIAG[4] = {0.77, 1.91, 2.53, 1.37}, OTHER[2] = {2.71, 0.61};
#define MAXROUND 30
#define BAD(v) (!isfinite(v) || fabs(v) > 1e12)      /* where the quantity is without bound, or no number: one is as good as the other, since which of them it is depends on how it was written */
#define MAXFORM 6000                           /* operations in a form */

typedef struct {                               /* laid out in one block of memory: see form_make */
    int n, len, root, rounds, flat, used; long long size;
    uint64_t key; double diag[4], top, cost;
    int off_op, off_a, off_b, off_num, off_prof, off_class, off_turn, off_told;       /* from the beginning of the block, in bytes */
} Form;
typedef struct { int n; const char *mem; const long long *at; int bits; const int *table, *next; } Store;      /* forms one after the other, where they begin, and a table from their keys to them; next: another one with the same key */
#define F_INT(f, o) ((int *)((char *)(f) + (f)->o))
#define F_NUM(f, o) ((double *)((char *)(f) + (f)->o))
static double at_place(int r) { double z = 0.6180339887498949 * (r + 1); return 0.7 + 1.9 * (z - floor(z)); }        /* a number of its own for every place */

/* the form's values on 16 rows; col[r]: values of place r */
static void form_value(const Form *f, const double *const *col, double *out, Row *v) {
    const int *op = F_INT(f, off_op), *a = F_INT(f, off_a), *b = F_INT(f, off_b); const double *num = F_NUM(f, off_num);
    for (int i = 0; i < f->len; i++) {
        double *z = v[i];
        if (op[i] == T_X) memcpy(z, col[a[i]], sizeof(Row));
        else if (op[i] == T_NUM) { double w = num[i]; ALL z[r] = w; }
        else { const double *x = v[a[i]], *y = v[b[i]]; int o = op[i];
            switch (o) { case ADD: ALL z[r] = x[r] + y[r]; break; case SUB: ALL z[r] = x[r] - y[r]; break; case MUL: ALL z[r] = x[r] * y[r]; break; case DIV: ALL z[r] = x[r] / y[r]; break; default: ALL z[r] = apply1(o, x[r], y[r]); } }
    }
    memcpy(out, v[f->root], sizeof(Row));
}
static uint64_t rounded(double x, int side) {        /* to about six digits; side 1: the neighbour that is nearer */
    if (!isfinite(x)) return 7; if (fabs(x) < 1e-9) return 3;
    int e; double m = frexp(x, &e) * 1048576.0; long long k = (long long)floor(m); if (side) k += m - (double)k > 0.5 ? 1 : -1;
    return ((uint64_t)(k + (1LL << 40)) << 12) ^ (uint64_t)(e + 2048);
}
static uint64_t mixed(uint64_t h, uint64_t v) { h = (h ^ v) * 0x9E3779B97F4A7C15ULL; return h ^ h >> 29; }
/* the key of a print: two numbers, each with two ways to round it (a form is filed under the first; a question is looked for under all four) */
static uint64_t key_of_print(int n, int flat, double u, double w, int ru, int rw) { uint64_t h = 1469598103934665603ULL; h = mixed(h, (uint64_t)n * 2 + flat); h = mixed(h, rounded(u, ru)); h = mixed(h, rounded(w, rw)); return h | 1; }
/* what a form is where all are alike, if that is always the same number; 0 if it is none */
static double level_of(const double *diag) { for (int k = 0; k < 4; k++) if (BAD(diag[k])) return 0; return diag[3]; }
/* the two numbers of a print. diag: values where all are alike; prof: [n][2]; flat: the first differ too little or are no numbers */
static int print_of(const double *diag, const double *prof, int n, double *u, double *w, double *top) {
    double s = 0; int bad = 0; for (int k = 0; k < 4; k++) { if (BAD(diag[k])) bad = 1; else s = fmax(s, fabs(diag[k])); }
    if (!bad && fabs(diag[1] - diag[0]) > 1e-6 * s && s > 1e-60) { *u = (diag[2] - diag[0]) / (diag[1] - diag[0]); *w = (diag[3] - diag[0]) / (diag[1] - diag[0]); *top = 0; return 0; }
    if (!prof) return -1;
    double c = level_of(diag), t = 0, a = 0, b = 0;                  /* then the values with one changed are taken, less that level and over the one that is farthest from it (of two as far, the higher) */
    for (int k = 0; k < 2 * n; k++) if (!BAD(prof[k])) { double z = prof[k] - c; if (fabs(z) > fabs(t) * (1 + 1e-9) || (z > 0 && t < 0 && z > -t * (1 - 1e-9))) t = z; }
    if (!(fabs(t) > 1e-9 * fabs(c))) return -1;
    int m = 0; for (int k = 0; k < 2 * n; k++) { if (BAD(prof[k])) { m++; continue; } double z = (prof[k] - c) / t; a += z; b += z * z * z; }
    *u = a + m; *w = b; *top = t; return 1;
}
static int close_to(double a, double b, double fine) { if (BAD(a) || BAD(b)) return BAD(a) == BAD(b); return fabs(a - b) <= fine * fmax(fabs(a), fabs(b)) + 1e-13; }

/* values with place r changed to `to`, for a list of places, all others as `set` says */
static void form_probe(const Form *f, const double *set, const int *who, int m, double to, double *out, Row *v, Row *c, const double **col) {
    int n = f->n;
    for (int b = 0; b < m; b += R) {
        for (int k = 0; k < n; k++) { ALL c[k][r] = set[k]; col[k] = c[k]; }
        for (int k = b; k < m && k < b + R; k++) c[who[k]][k - b] = to;
        Row y; form_value(f, col, y, v); for (int k = b; k < m && k < b + R; k++) out[k] = y[k - b];
    }
}

/* A form out of an expression: works out its print and the rounds in which places that are alike are told apart. `seen`: the print as it was when the question was asked (4 + 2 n numbers; 0: it is taken from the expression).
 * Returns the bytes that it takes (0: of no use); `block` may be 0 to ask for them */
long long form_make(int n, int len, int root, const int *op, const int *a, const int *b, const double *num, const double *seen, void *block, long long most) {
    if (n < 1 || n > MAXV || len > MAXFORM) return 0;
    long long at = (sizeof(Form) + 63) & ~63LL; Form h; memset(&h, 0, sizeof h); h.n = n; h.len = len; h.root = root;
    h.off_op = (int)at; at += 4LL * len; h.off_a = (int)at; at += 4LL * len; h.off_b = (int)at; at += 4LL * len; at = (at + 63) & ~63LL; h.off_num = (int)at; at += 8LL * len;
    h.off_prof = (int)at; at += 16LL * n; h.off_class = (int)at; at += 4LL * n; h.off_turn = (int)at; at += 4LL * n; at = (at + 63) & ~63LL; h.off_told = (int)at; at += 8LL * n * MAXROUND; at = (at + 63) & ~63LL; h.size = at;
    if (!block || most < at) return at;
    Form *f = block; memset(f, 0, at); *f = h; memcpy(F_INT(f, off_op), op, 4LL * len); memcpy(F_INT(f, off_a), a, 4LL * len); memcpy(F_INT(f, off_b), b, 4LL * len); memcpy(F_NUM(f, off_num), num, 8LL * len);
    for (int i = 0; i < len; i++) f->cost += op[i] >= NEG;
    Row *v, *c; if (posix_memalign((void **)&v, 64, len * sizeof(Row)) || posix_memalign((void **)&c, 64, n * sizeof(Row))) return 0;
    const double **col = malloc(n * sizeof *col); double *set = malloc(n * sizeof(double)), *got = malloc(2 * n * sizeof(double)); int *who = malloc(n * sizeof(int)), *mine = malloc(n * sizeof(int)); long long ret = at;
    for (int k = 0; k < n; k++) { ALL c[k][r] = DIAG[r % 4]; col[k] = c[k]; }
    Row y; form_value(f, col, y, v); memcpy(f->diag, y, sizeof f->diag); if (seen) memcpy(f->diag, seen, sizeof f->diag);
    double *prof = F_NUM(f, off_prof), *told = F_NUM(f, off_told), u, w; int *cls = F_INT(f, off_class), *turn = F_INT(f, off_turn);
    for (int k = 0; k < n; k++) { set[k] = ALIKE; who[k] = k; }
    for (int z = 0; z < 2; z++) { form_probe(f, set, who, n, OTHER[z], got, v, c, col); for (int k = 0; k < n; k++) prof[2 * k + z] = got[k]; }
    if (seen) memcpy(prof, seen + 4, 16LL * n);
    f->flat = print_of(f->diag, prof, n, &u, &w, &f->top); if (f->flat < 0) { ret = 0; goto out; }
    f->key = key_of_print(n, f->flat, u, w, 0, 0);
    /* places with the same values are of one class; class: the first of them */
    #define FINE 1e-8
    for (int k = 0; k < n; k++) { cls[k] = k; for (int j = 0; j < k; j++) if (cls[j] == j && close_to(prof[2 * j], prof[2 * k], FINE) && close_to(prof[2 * j + 1], prof[2 * k + 1], FINE)) { cls[k] = j; break; } }
    for (int k = 0; k < n; k++) { int m = 0; for (int j = 0; j < n; j++) m += cls[j] == cls[k]; mine[k] = m == 1; turn[k] = 0; }        /* mine: its place is known */
    int *now = malloc(n * sizeof(int)); memcpy(now, cls, n * sizeof(int));
    for (int t = 1; t <= MAXROUND; t++) {
        int left = 0; for (int k = 0; k < n; k++) left += !mine[k]; if (!left) break;
        f->rounds = t; char *lot = calloc(n, 1);
        for (int k = 0; k < n; k++) set[k] = mine[k] ? at_place(k) : ALIKE;
        for (int g = 0; g < n; g++) if (!mine[g] && now[g] == g) {   /* a class: do the places that have a number already tell its members apart? if not, one of them gets its number by lot, and so on */
            int m = 0; for (int k = 0; k < n; k++) if (now[k] == g && !mine[k]) who[m++] = k;
            for (int k = 0; k < m; k++) {
                form_probe(f, set, who + k, m - k, OTHER[0], got, v, c, col); int same_ = 1; for (int j = 1; j < m - k; j++) same_ &= close_to(got[0], got[j], FINE);
                if (!same_) break;
                lot[who[k]] = 1; set[who[k]] = at_place(who[k]);
            }
        }
        int m = 0; for (int k = 0; k < n; k++) if (!mine[k] && !lot[k]) who[m++] = k;
        double *say = told + (size_t)(t - 1) * n; for (int k = 0; k < n; k++) say[k] = NAN;
        form_probe(f, set, who, m, OTHER[0], got, v, c, col); for (int k = 0; k < m; k++) say[who[k]] = got[k];
        for (int k = 0; k < n; k++) if (lot[k]) { turn[k] = -t; mine[k] = 1; }
        for (int k = 0; k < m; k++) { int i = who[k], twin = 0, first = i; for (int j = 0; j < m; j++) if (who[j] != i && now[who[j]] == now[i] && close_to(say[who[j]], say[i], FINE)) { twin = 1; if (who[j] < first) first = who[j]; } if (!twin) { turn[i] = t; mine[i] = 2; } else got[k] = first; }
        for (int k = 0; k < m; k++) { int i = who[k]; if (mine[i] == 2) mine[i] = 1; else now[i] = (int)got[k]; }
        free(lot);
    }
    for (int k = 0; k < n; k++) if (!mine[k]) ret = 0;
    if (ret) ret = f->size = (f->off_told + 8LL * n * f->rounds + 63) & ~63LL;       /* the table of the rounds is the last thing, and mostly short */
    free(now);
  out:
    free(v); free(c); free(col); free(set); free(got); free(who); free(mine); return ret;
}

/* The same two numbers for two forms that are the same up to the names of their places, a factor and a term: made of their print, and of the values with two of them changed (up to 40 places) and with three (up to 12) */
static uint64_t nearest(double x) { if (BAD(x)) return 7; if (fabs(x) < 1e-9) return 3; int e; double m = frexp(x, &e) * 262144.0; long long k = llround(m); if (llabs(k) == 262144) { k /= 2; e++; } return ((uint64_t)(k + (1LL << 40)) << 12) ^ (uint64_t)(e + 2048); }
void form_alike(const Form *f, uint64_t *out) {
    int n = f->n; double less = f->flat ? level_of(f->diag) : f->diag[0], over = f->flat ? f->top : f->diag[1] - f->diag[0]; const double *prof = F_NUM(f, off_prof);
    #define PLAIN(v) (BAD(v) ? 1e300 : ((v) - less) / over)
    uint64_t s = 0, t = 0; for (int r = 0; r < n; r++) { uint64_t h = mixed(mixed(77, nearest(PLAIN(prof[2 * r]))), nearest(PLAIN(prof[2 * r + 1]))); s += mixed(h, 5) ^ mixed(h, 9) << 1; }
    if (n >= 2 && n <= 40) {
        Row *v, *c; if (posix_memalign((void **)&v, 64, f->len * sizeof(Row)) || posix_memalign((void **)&c, 64, n * sizeof(Row))) return;
        const double *col[40]; int i = 0, j = 1, m = n * (n - 1);
        for (int b = 0; b < m; b += R) {
            for (int k = 0; k < n; k++) { ALL c[k][r] = ALIKE; col[k] = c[k]; }
            int in = 0; for (; in < R && i < n; in++) { c[i][in] = OTHER[0]; c[j][in] = OTHER[1]; do { if (++j == n) { j = 0; i++; } } while (j == i && i < n); }
            Row y; form_value(f, col, y, v); for (int k = 0; k < in; k++) { uint64_t h = nearest(PLAIN(y[k])); t += mixed(mixed(78, h), 11); }
        }
        if (n >= 3 && n <= 12) {
            int at[3] = {0, 1, 2}, more = 1; while (more) {
                for (int k = 0; k < n; k++) { ALL c[k][r] = ALIKE; col[k] = c[k]; }
                int in = 0; for (; in < R && more; in++) { c[at[0]][in] = c[at[1]][in] = c[at[2]][in] = OTHER[0]; int z = 2; while (z >= 0 && at[z] == n - 3 + z) z--; if (z < 0) more = 0; else { at[z]++; for (int y = z + 1; y < 3; y++) at[y] = at[y - 1] + 1; } }
                Row y; form_value(f, col, y, v); for (int k = 0; k < in; k++) t += mixed(mixed(79, nearest(PLAIN(y[k]))), 19);
            }
        }
        free(v); free(c);
    }
    out[0] = mixed(mixed((uint64_t)n * 2 + (uint64_t)f->flat, s), 13); out[1] = mixed(t, 17);
}
