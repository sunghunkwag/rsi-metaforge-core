
/* ---------------------------------------------------------------- an answer as one expression */
typedef struct { int len, room; int *op, *a, *b; double *num; uint32_t mask; int *seen; } Flat;
static int flat_put(Flat *z, int op, int a, int b, double num) {
    #define NUMBER(i) (z->op[i] == T_NUM)
    #define IS(i, v) (z->op[i] == T_NUM && z->num[i] == (v))
    if (a < 0 && op >= NEG) return -1;
    if (op == ONE || op == TWO || op == PI) { num = op == ONE ? 1 : op == TWO ? 2 : 3.14159265358979323846; op = T_NUM; a = b = 0; }
    if (op >= ADD) {
        if (b < 0) return -1;
        if (NUMBER(a) && NUMBER(b)) return flat_put(z, T_NUM, 0, 0, apply1(op, z->num[a], z->num[b]));
        if ((op == ADD || op == SUB) && IS(b, 0)) return a;
        if (op == ADD && IS(a, 0)) return b;
        if (op == SUB && IS(a, 0)) return flat_put(z, NEG, b, 0, 0);
        if ((op == MUL || op == DIV) && IS(b, 1)) return a;
        if (op == MUL && IS(a, 1)) return b;
        if (op == MUL && (IS(a, 0) || IS(b, 0))) return flat_put(z, T_NUM, 0, 0, 0);
        if (op == DIV && IS(a, 1)) return flat_put(z, INV, b, 0, 0);
        if (op == DIV && IS(a, 0)) return a;
        if (op == SUB && a == b) return flat_put(z, T_NUM, 0, 0, 0);
        if (op == DIV && a == b) return flat_put(z, T_NUM, 0, 0, 1);
        if (op == ADD && z->op[b] == NEG) return flat_put(z, SUB, a, z->a[b], 0);
        if (op == ADD && z->op[a] == NEG) return flat_put(z, SUB, b, z->a[a], 0);
        if (op == SUB && z->op[b] == NEG) return flat_put(z, ADD, a, z->a[b], 0);
        if (op == MUL && z->op[b] == INV) return flat_put(z, DIV, a, z->a[b], 0);
        if (op == MUL && z->op[a] == INV) return flat_put(z, DIV, b, z->a[a], 0);
        if (op == DIV && z->op[b] == INV) return flat_put(z, MUL, a, z->a[b], 0);
        if (op == DIV && z->op[b] == DIV) return flat_put(z, DIV, flat_put(z, MUL, a, z->b[b], 0), z->a[b], 0);
        if (op == DIV && z->op[a] == MUL && (z->a[a] == b || z->b[a] == b)) return z->a[a] == b ? z->b[a] : z->a[a];
        if (op == MUL && z->op[a] == DIV && z->b[a] == b) return z->a[a];
        if (op == MUL && z->op[b] == DIV && z->b[b] == a) return z->a[b];
        if (op == SUB && z->op[a] == ADD && (z->a[a] == b || z->b[a] == b)) return z->a[a] == b ? z->b[a] : z->a[a];
        if (op == ADD && z->op[a] == SUB && z->b[a] == b) return z->a[a];
        if (op == ADD && z->op[b] == SUB && z->b[b] == a) return z->a[b];
        if ((op == ADD || op == MUL) && a > b) { int t = a; a = b; b = t; }
    } else if (op >= NEG) {
        if (NUMBER(a)) return flat_put(z, T_NUM, 0, 0, apply1(op, z->num[a], 0));
        if ((op == NEG || op == INV) && z->op[a] == op) return z->a[a];
        if ((op == LOG && z->op[a] == EXP) || (op == EXP && z->op[a] == LOG) || (op == SQ && z->op[a] == SQRT)) return z->a[a];
        if (op == INV && z->op[a] == DIV) return flat_put(z, DIV, z->b[a], z->a[a], 0);
        if (op == NEG && z->op[a] == SUB) return flat_put(z, SUB, z->b[a], z->a[a], 0);
        b = 0;
    }
    uint64_t bits; memcpy(&bits, &num, 8); uint64_t h = mixed(mixed(mixed((uint64_t)(op + 99), (uint64_t)a), (uint64_t)b), op == T_NUM ? bits : 0);
    uint32_t at = (uint32_t)(h >> 20) & z->mask;
    for (; z->seen[at] >= 0; at = (at + 1) & z->mask) { int i = z->seen[at]; if (z->op[i] == op && z->a[i] == a && z->b[i] == b && (op != T_NUM || z->num[i] == num)) return i; }
    if (z->len >= z->room) return -1;
    z->op[z->len] = op; z->a[z->len] = a; z->b[z->len] = b; z->num[z->len] = num; z->seen[at] = z->len; return z->len++;
}
/* env[j]: the node that stands for variable j (-1: the variable itself) */
static int flat_var(Flat *z, const int *env, int j) { return env[j] >= 0 ? env[j] : flat_put(z, T_X, j, 0, 0); }
static int flatten(Flat *z, const Answer *a, int *env, int depth);
static int flat_tree(Flat *z, const Tree *t, int root, const int *env, int x, int y, int G, const int *part) {      /* x, y: nodes that stand for places 0 and 1 (-1: T_X says which variable) */
    int at[MAXN];
    for (int i = 0; i < t->n; i++) {
        int o = t->op[i];
        if (o == T_X) at[i] = x >= 0 ? (t->a[i] ? y : x) : flat_var(z, env, t->a[i]);
        else if (o == T_G) at[i] = G; else if (o == T_P) at[i] = part ? part[t->a[i]] : -1;
        else if (o == T_NUM) at[i] = flat_put(z, T_NUM, 0, 0, t->num[2 * i]);
#ifdef PERFECT
        else if (o == T_HOLD || o == T_ROOT) at[i] = -1;             /* no formula in the old symbols */
#endif
        else if (o == T_LINE) at[i] = flat_put(z, ADD, flat_put(z, MUL, flat_put(z, T_NUM, 0, 0, t->num[2 * i]), at[t->a[i]], 0), flat_put(z, T_NUM, 0, 0, t->num[2 * i + 1]), 0);
        else { int p = o >= NEG ? at[t->a[i]] : 0, q = o >= ADD ? at[t->b[i]] : 0; at[i] = p < 0 || q < 0 ? -1 : flat_put(z, o, p, q, 0); }
    }
    return at[root];
}
static int flatten(Flat *z, const Answer *a, int *env, int depth) {
    if (!a) return flat_put(z, T_NUM, 0, 0, 0);
    if (depth > 380) return -1;
    if (a->kind == A_NUM) return flat_put(z, T_NUM, 0, 0, a->num);
    if (a->kind == A_TRUE || a->kind == A_LOOP) return -1;          /* nobody knows its formula; or it is none */
    if (a->kind == A_SAID) return flat_tree(z, a->said, a->said->root, env, -1, -1, -1, 0);
    if (a->kind == A_WHOLE) {
        const Form *f = a->form; const int *op = F_INT(f, off_op), *l = F_INT(f, off_a), *m = F_INT(f, off_b); const double *num = F_NUM(f, off_num); int *at = malloc(f->len * sizeof(int));
        for (int i = 0; i < f->len; i++) at[i] = op[i] == T_X ? flat_var(z, env, a->who[l[i]]) : op[i] == T_NUM ? flat_put(z, T_NUM, 0, 0, num[i]) : at[l[i]] < 0 || (op[i] >= ADD && at[m[i]] < 0) ? -1 : flat_put(z, op[i], at[l[i]], op[i] >= ADD ? at[m[i]] : 0, 0);
        int r = at[f->root]; free(at); return r < 0 ? -1 : flat_put(z, ADD, flat_put(z, MUL, flat_put(z, T_NUM, 0, 0, a->num), r, 0), flat_put(z, T_NUM, 0, 0, a->shift), 0);
    }
    if (a->kind == A_JOIN) {
        int x = flat_var(z, env, a->i), y = flat_var(z, env, a->j), none[MAXP] = {-1, -1, -1}, e = flat_tree(z, a->rule, a->rule->root, env, x, y, -1, none); if (e < 0) return -1;
        int was = env[a->j]; env[a->j] = e; int J = flatten(z, a->part[0], env, depth + 1); env[a->j] = was; if (J < 0 || a->rule->root2 < 0) return J;
        int part[MAXP] = {J, -1, -1}; return flat_tree(z, a->rule, a->rule->root2, env, x, y, -1, part);
    }
    int G = a->G ? flatten(z, a->G, env, depth + 1) : 0, part[MAXP] = {-1, -1, -1}; if (G < 0) return -1;
    for (int k = 0; k < a->rule->np; k++) if ((part[k] = flatten(z, a->part[k], env, depth + 1)) < 0) return -1;
    int x = flat_var(z, env, a->i); return flat_tree(z, a->rule, a->rule->root, env, x, x, G, part);
}
static void flat_begin(Flat *z) { z->len = 0; z->room = MAXFORM; z->mask = 32767; z->op = malloc(MAXFORM * 3 * sizeof(int)); z->a = z->op + MAXFORM; z->b = z->a + MAXFORM; z->num = malloc(MAXFORM * sizeof(double)); z->seen = malloc(32768 * sizeof(int)); memset(z->seen, -1, 32768 * sizeof(int)); }
static void flat_end(Flat *z) { free(z->op); free(z->num); free(z->seen); }
/* writes the answer to a question of the variables rel[0..n) down as an expression over places: five numbers (n, length, root, units that it took, cost of the expression), its print (4 + 2 n), then the operations. Returns how many doubles it wrote */
static long long write_whole(const Answer *a, const int *rel, int n, int d, double units, const double *diag, const double *prof, double *out, long long most) {
    Flat z; flat_begin(&z);
    int *env = malloc(d * sizeof(int)), *place = malloc(d * sizeof(int)); long long w = 0; for (int j = 0; j < d; j++) env[j] = place[j] = -1;
    for (int k = 0; k < n; k++) place[rel[k]] = k;
    int root = flatten(&z, a, env, 0);
    if (root >= 0) {                                                 /* only what the root rests on */
        char *need = calloc(z.len, 1); int *to = malloc(z.len * sizeof(int)), m = 0, ok = 1; need[root] = 1; double cost = 0;
        for (int i = root; i >= 0; i--) if (need[i]) { if (z.op[i] >= NEG) need[z.a[i]] = 1; if (z.op[i] >= ADD) need[z.b[i]] = 1; }
        for (int i = 0; i <= root; i++) if (need[i]) to[i] = m++;
        if (9 + 2LL * n + 4LL * m <= most) {
            memcpy(out + 5, diag, 4 * sizeof(double)); memcpy(out + 9, prof, 2 * n * sizeof(double)); double *q = out + 9 + 2 * n;
            for (int i = 0; i <= root && ok; i++) if (need[i]) { int o = z.op[i]; cost += o >= NEG; if (o == T_X && place[z.a[i]] < 0) ok = 0; q[0] = o; q[1] = o == T_X ? place[z.a[i]] : o >= NEG ? to[z.a[i]] : 0; q[2] = o >= ADD ? to[z.b[i]] : 0; q[3] = o == T_NUM ? z.num[i] : 0; q += 4; }
            if (ok) { out[0] = n; out[1] = m; out[2] = to[root]; out[3] = units; out[4] = cost; w = 9 + 2LL * n + 4LL * m; }
        }
        free(need); free(to);
    }
    flat_end(&z); free(env); free(place); return w;
}

/* ---------------------------------------------------------------- recall */
static const Form *form_at(const Store *S, int k) { return (const Form *)(S->mem + S->at[k]); }
static int find_form(const Store *S, int n, int flat, double u, double w, int side) {
    if (!S->n) return -1;
    uint64_t h = key_of_print(n, flat, u, w, side & 1, side >> 1); uint64_t m = ((uint64_t)1 << S->bits) - 1, i = (h >> 7) & m;
    for (; S->table[i] >= 0; i = (i + 1) & m) if (form_at(S, S->table[i])->key == h) return S->table[i];
    return -1;
}
/* 16 values with one of the variables changed in each row, the others as `set` says */
static void probe_list(Inq *I, const Question *q, const int *rel, int n, const double *set, const int *who, int m, double to, double *out, double *off) {
    const double *was[MAXV]; for (int k = 0; k < n; k++) was[k] = I->col[rel[k]];
    for (int b = 0; b < m; b += R) {
        Row *c = take(I, n * sizeof(Row)), y, e; for (int k = 0; k < n; k++) { ALL c[k][r] = set[k]; I->col[rel[k]] = c[k]; }
        for (int k = b; k < m && k < b + R; k++) c[who[k]][k - b] = to;
        value_of(I, q, I->col, y, e); for (int k = b; k < m && k < b + R; k++) { out[k] = y[k - b]; if (isfinite(y[k - b]) && y[k - b] != 0) *off = fmax(*off, e[k - b] / fabs(y[k - b])); }
    }
    for (int k = 0; k < n; k++) I->col[rel[k]] = was[k];
}
static __thread Row *FV; static __thread int FVROOM;
static Row *form_room(int len) { if (len > FVROOM) { free(FV); if (posix_memalign((void **)&FV, 64, (size_t)len * sizeof(Row))) abort(); FVROOM = len; } return FV; }
static void whole_value(const Form *f, const int *who, double a, double b, const double **col, double *out) { const double *c[MAXV]; for (int r = 0; r < f->n; r++) c[r] = col[who[r]]; form_value(f, c, out, form_room(f->len)); ALL out[r] = a * out[r] + b; }

static int fits(Inq *I, Node *o, const Form *f, const double *diag, const double *prof, double top, double off, int *who, double *A, double *B) {
    int n = o->n, now[MAXV], role[MAXV], left = n; const int *cls = F_INT(f, off_class), *turn = F_INT(f, off_turn), *rel = o->rel; const double *fp = F_NUM(f, off_prof), *told = F_NUM(f, off_told);
    double a = f->flat ? top / f->top : (diag[1] - diag[0]) / (f->diag[1] - f->diag[0]), b = f->flat ? level_of(diag) - a * level_of(f->diag) : diag[0] - a * f->diag[0], fine = fmax(1e-7, 300 * off); if (!isfinite(a) || a == 0 || !isfinite(b)) return 0;
    int size[MAXV] = {0}, lab[MAXV]; for (int r = 0; r < n; r++) { size[cls[r]]++; lab[r] = cls[r]; } pay(I, 2 + n / 2);
    double scale = 0; for (int r = 0; r < 2 * n; r++) if (!BAD(fp[r])) scale = fmax(scale, fabs(fp[r]));
    #define NEAR(u, v) (!BAD((u) * a + b) && !BAD((v) * a + b) ? fabs((u) - (v)) <= fine * fmax(fmax(fabs(u), fabs(v)), 1e-3 * scale) + 1e-12 * fabs(b / a) : BAD((u) * a + b) == BAD((v) * a + b))
    for (int k = 0; k < n; k++) {                                    /* of which class is every variable? */
        double u = (prof[2 * k] - b) / a, v = (prof[2 * k + 1] - b) / a; int g = -1; for (int r = 0; r < n && g < 0; r++) if (cls[r] == r && size[r] > 0 && NEAR(u, fp[2 * r]) && NEAR(v, fp[2 * r + 1])) g = r;
        if (g < 0) return 0; size[g]--; now[k] = g; role[k] = -1;
    }
    for (int r = 0; r < n; r++) who[r] = -1;
    for (int r = 0; r < n; r++) if (turn[r] == 0) for (int k = 0; k < n; k++) if (now[k] == r) { role[k] = r; who[r] = k; left--; break; }
    for (int t = 1; t <= f->rounds && left > 0; t++) {
        for (int r = 0; r < n; r++) if (turn[r] == -t) { for (int k = 0; k < n; k++) if (role[k] < 0 && now[k] == lab[r]) { role[k] = r; who[r] = k; left--; break; } if (who[r] < 0) return 0; }
        double set[MAXV], got[MAXV]; int todo[MAXV], m = 0; for (int k = 0; k < n; k++) { set[k] = role[k] >= 0 ? at_place(role[k]) : ALIKE; if (role[k] < 0) todo[m++] = k; }
        if (!m) break;
        probe_list(I, o->q, rel, n, set, todo, m, OTHER[0], got, &off); fine = fmax(fine, 300 * off); const double *say = told + (size_t)(t - 1) * n; pay(I, 1 + m / 4);
        int next[MAXV]; for (int k = 0; k < m; k++) next[k] = -1;
        for (int k = 0; k < m; k++) { double u = (got[k] - b) / a; for (int r = 0; r < n && next[k] < 0; r++) if (who[r] < 0 && lab[r] == now[todo[k]] && NEAR(u, say[r])) next[k] = r; if (next[k] < 0) return 0; }
        int was[MAXV]; memcpy(was, lab, sizeof was);
        for (int r = 0; r < n; r++) if (who[r] < 0) for (int j = 0; j <= r; j++) if (who[j] < 0 && was[j] == was[r] && close_to(say[j], say[r], 1e-8)) { lab[r] = j; break; }
        for (int k = 0; k < m; k++) { int r = next[k]; now[todo[k]] = lab[r]; }
        for (int k = 0; k < m; k++) { int r = now[todo[k]]; if (turn[r] == t) { if (who[r] >= 0) return 0; role[todo[k]] = r; who[r] = todo[k]; left--; } }
    }
    if (left > 0) return 0;
    for (int r = 0; r < n; r++) who[r] = rel[who[r]];
    /* the proof, where all variables differ */
    Row w; whole_value(f, who, 1, 0, I->col, w); pay(I, (long long)f->cost + 2);
    double sx = 0, sy = 0, sxx = 0, sxy = 0; int m = 0; ALL if (isfinite(w[r]) && isfinite(o->y[r])) { sx += w[r]; sy += o->y[r]; m++; } if (m < R * 3 / 4) return 0;
    sx /= m; sy /= m; ALL if (isfinite(w[r]) && isfinite(o->y[r])) { sxx += (w[r] - sx) * (w[r] - sx); sxy += (w[r] - sx) * (o->y[r] - sy); } if (!(sxx > 0)) return 0;
    double al = sxy / sxx, be = sy - al * sx, z[2] = {al, be}; if (fabs(be) < 1e-9 * (fabs(sy) + fabs(al * sx))) z[1] = 0;
    for (int k = 0; k < 2; k++) { char s[40]; snprintf(s, sizeof s, "%.9g", z[k]); double v = strtod(s, 0); if (fabs(v - z[k]) <= 1e-10 * fabs(z[k])) z[k] = v; }
    Row u, eu; ALL { u[r] = z[0] * w[r] + z[1]; eu[r] = 1e-12 * (fabs(z[0] * w[r]) + fabs(z[1])); }
    if (!same(o->y, o->e, u, eu)) return 0;
    *A = z[0]; *B = z[1]; return 1;
}
/* the print of a question: its values where all of its variables are alike, and with one of them changed. all: every one of them, else only as far as one list goes */
static void ask_print(Inq *I, Node *o, int all) {
    int n = o->n, lead = n < 6 ? n : 6; const int *rel = o->rel; Question *q = o->q; const double *was[MAXV]; Row y, e;
    if (!o->prof) {
        o->prof = take(I, 2 * n * sizeof(double)); Row *c = take(I, n * sizeof(Row)); for (int k = 0; k < n; k++) { was[k] = I->col[rel[k]]; ALL c[k][r] = r < 4 ? DIAG[r] : ALIKE; if (k < lead) { c[k][4 + 2 * k] = OTHER[0]; c[k][5 + 2 * k] = OTHER[1]; } I->col[rel[k]] = c[k]; }
        value_of(I, q, I->col, y, e); for (int k = 0; k < n; k++) I->col[rel[k]] = was[k];
        memcpy(o->diag, y, sizeof o->diag); for (int k = 0; k < 2 * lead; k++) o->prof[k] = y[4 + k]; o->seen = lead;
        ALL if (!BAD(y[r]) && y[r] != 0) o->off = fmax(o->off, e[r] / fabs(y[r]));
    }
    for (int b = o->seen; all && b < n; b += 8) {
        Row *c = take(I, n * sizeof(Row)); for (int k = 0; k < n; k++) { was[k] = I->col[rel[k]]; ALL c[k][r] = ALIKE; if (k >= b && k < b + 8) { c[k][2 * (k - b)] = OTHER[0]; c[k][2 * (k - b) + 1] = OTHER[1]; } I->col[rel[k]] = c[k]; }
        value_of(I, q, I->col, y, e); for (int k = 0; k < n; k++) I->col[rel[k]] = was[k];
        for (int k = b; k < n && k < b + 8; k++) { o->prof[2 * k] = y[2 * (k - b)]; o->prof[2 * k + 1] = y[2 * (k - b) + 1]; } o->seen = b + 8 < n ? b + 8 : n;
        ALL if (!BAD(y[r]) && y[r] != 0) o->off = fmax(o->off, e[r] / fabs(y[r]));
    }
}
/* is the question one that is known? */
static Answer *recall(Inq *I, Node *o) {
    const Mind *M = I->mind; int n = o->n; if (n < 1) return 0;
    double u = 0, w = 0, top = 0; ask_print(I, o, 0); int flat = print_of(o->diag, 0, n, &u, &w, &top); pay(I, 2);
    if (o->off > 1e-7) return 0;
    if (flat == 0) { int any = 0; for (int b = 0; b < 2; b++) for (int s = 0; s < 4; s++) any |= find_form(&M->whole[b], n, 0, u, w, s) >= 0; if (!any) return 0; }
    ask_print(I, o, 1); if (o->off > 1e-7) return 0;
    if (flat < 0) { flat = print_of(o->diag, o->prof, n, &u, &w, &top); if (flat != 1) return 0; }
    int tried[8], nt = 0;
    for (int b = 0, k0 = 0; b < 2; k0 += M->whole[b++].n) for (int s = 0; s < 4; s++) for (int k = find_form(&M->whole[b], n, flat, u, w, s); k >= 0 && I->left > 0; k = M->whole[b].next[k]) {
        const Form *f = form_at(&M->whole[b], k); if (f->n != n || f->flat != flat) continue;
        int met = 0, no = 0; for (int z = 0; z < nt; z++) met |= tried[z] == k0 + k; for (int z = 0; z < o->nno; z++) no |= o->no[z] == k0 + k;
        if (met) break; if (no) continue; if (nt < 8) tried[nt++] = k0 + k;
        int *who = take(I, n * sizeof(int)); double a, c; if (!fits(I, o, f, o->diag, o->prof, top, o->off, who, &a, &c)) continue;
        Answer *z = take(I, sizeof *z); memset(z, 0, sizeof *z); z->kind = A_WHOLE; z->form = f; z->who = who; z->num = a; z->shift = c; z->act = k0 + k;
        Record *A = I->rec; if (A && A->recalled && A->nrecalled < A->mostrecalled) A->recalled[A->nrecalled++] = k0 + k; return z;
    }
    return 0;
}
