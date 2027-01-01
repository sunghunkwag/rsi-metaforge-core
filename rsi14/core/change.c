/* Changes: what a question is made into, and how its answer is said then. Compiled only with -DPERFECT: these are the changes that are made by hand (rsi14/byhand/), none of them is the system's own.
 *
 * A change is two programs in one small language. The *act* makes another question G out of a question F: a program over values of F. The *symbol* says what F is, out of the answer to G: a program over values of that answer.
 * What a program can name:
 *      z  the running value          s  the clock          h  the step          w  the value of the variable that is changed          v  the value of a second variable          0 1 2
 *      the old symbols                      f(e)  the given thing with the first variable at e            g(e)  with the second variable at e          ff(d, e)  with the first at d and the second at e
 *      y  the value of a program that is worked out first, if the act has one
 * and how it runs:
 *      once         its body, worked out once; if it names h, its value for ever smaller h
 *      until        z := start, then z := body, again and again, until z stays
 *      for w        z := start, then z := body n times, h = w / n, s = 0, h, 2h, ..; its value for ever smaller h
 *      from v to w  the same with h = (w - v) / n and s = v, v + h, ..
 * "For ever smaller h" is worked out with a few steps and extrapolated until it stays; "until z stays" goes by the false position of the logarithms: both only to get at the same value with fewer rounds. Every value of F that
 * is asked for on the way is paid for, and so is every round. */
enum { E_Z = -30, E_S, E_H, E_W, E_V, E_NIL, E_Y, E_F = 40, E_G, E_FF };
enum { ONCE = 0, UNTIL, FOR_W, FROM_V };
typedef struct { int n, root, op[32], a[32], b[32]; } Body;
typedef struct { int loop; Body start, body; } Prog;
typedef struct Change { Prog first, act, symbol; Tree rule; } Change;      /* first.loop < 0: none */
typedef void Given(void *who, const double *one, const double *two, double *y, double *e);      /* the given thing with its first variable at one and its second at two, where these are given */
static __thread const double *FIRST;                                   /* what the first program said */
typedef struct Last { Row lx, lw, slope; } Last;                       /* where the loop ended the last time: a better place to begin than the start, as the value at which it stays is the same */
static __thread double ENOUGH = 1e-6;                                   /* when it is near enough: one step more, and the value is off by far less than the step */
static __thread double ENOUGH_ADD = 1e-7, SMALL = 0.01; void enough_set(double a, double b, double c) { ENOUGH = a; ENOUGH_ADD = b; SMALL = c; }      /* how near is near enough; the first of the smaller and smaller steps */
static __thread const double *ROUGHLY;                                 /* a symbol that is only tried (core/price.c): what it should say; if it is not near after a few steps, it is given up */
static __thread int WANT = R;                                          /* rows that are still asked for: a value that is not wanted any more is not asked and not paid */
static Change CHANGE[8]; static int NCHANGE; static double CHANGE_AFTER = 4000, CHANGE_FRESH = 1; static long long CHANGE_USED[8][4];
void changes_set(int n, const Change *c, double after, double fresh) { NCHANGE = n < 8 ? n : 8; CHANGE_FRESH = fresh; memcpy(CHANGE, c, NCHANGE * sizeof *c); CHANGE_AFTER = after; memset(CHANGE_USED, 0, sizeof CHANGE_USED); for (int k = 0; k < NCHANGE; k++) { memset(&CHANGE[k].rule, 0, sizeof(Tree)); CHANGE[k].rule.own = 9; CHANGE[k].rule.root2 = -1; } }
static int OLD_WAY; void old_way(int k) { OLD_WAY = k; }
static long long MISSED[6]; void missed(long long *out) { memcpy(out, MISSED, sizeof MISSED); memset(MISSED, 0, sizeof MISSED); }      /* of the values of G: lists, rows, rows without a value, rows that may be off by more than 1e-12, 1e-10, 1e-8 of it */
static long long LOOPS[4];                                       /* loops over an answer and their rounds; values of G and the rounds that they took */
void changes_used(long long *out) { memcpy(out, CHANGE_USED, sizeof CHANGE_USED); }
long long change_sizeof(void) { return (long long)sizeof(Change); }

static int names(const Body *b, int op) { for (int i = 0; i < b->n; i++) if (b->op[i] == op) return 1; return 0; }
/* a body's value, and how far off it may be for what the given thing is off */
static void body_value(const Body *b, const double *z, const double *s, const double *h, const double *w, const double *v, Given *f, void *who, double *out, double *off) {
    Row y[32], e[32]; static const Row zero;
    for (int i = 0; i < b->n; i++) {
        int o = b->op[i]; const double *p = y[b->a[i]], *q = y[b->b[i]], *ep = e[b->a[i]], *eq = e[b->b[i]]; const double *leaf = o == E_Z ? z : o == E_S ? s : o == E_H ? h : o == E_W ? w : o == E_V ? v : o == E_Y ? FIRST : o == E_NIL ? zero : 0;
        if (o < 0) { if (leaf) memcpy(y[i], leaf, sizeof(Row)); else ALL y[i][r] = NAN; memset(e[i], 0, sizeof(Row)); continue; }
        if (o >= E_F) { f(who, o == E_G ? 0 : p, o == E_F ? 0 : o == E_G ? p : q, y[i], e[i]); continue; }
        ALL {
            double x = p[r], g = q[r], u = y[i][r] = apply1(o, x, g), ex = ep[r], eg = eq[r];
            switch (o) { case ONE: case TWO: case PI: e[i][r] = 0; break; case NEG: e[i][r] = ex; break; case INV: e[i][r] = ex * u * u; break; case SQ: e[i][r] = 2 * fabs(x) * ex; break; case SQRT: e[i][r] = u > 0 ? 0.5 * ex / u : 0; break;
                case EXP: e[i][r] = u * ex; break; case LOG: e[i][r] = ex / fabs(x); break; case ADD: case SUB: e[i][r] = ex + eg; break; case MUL: e[i][r] = ex * fabs(g) + eg * fabs(x); break; case DIV: e[i][r] = (ex + fabs(u) * eg) / fabs(g); break; default: e[i][r] = ex; }
            e[i][r] += 1e-16 * fabs(u);
        }
    }
    memcpy(out, y[b->root], sizeof(Row)); memcpy(off, e[b->root], sizeof(Row));
}
/* "Until z stays" for a body that adds something to z: where body(z) - z is nothing. Looked for on both sides of nothing: first to where the body says, then by the false position (through three values, if there are), and as soon as
 * the place lies between two values never outside of them, and never where there is no value. How far a step goes is measured by the logarithm of how large z is */
#define WARP(u) ((u) < 0 ? -log1p(-1e3 * (u)) : log1p(1e3 * (u)))
#define UNWARP(x) ((x) < 0 ? -1e-3 * expm1(-(x)) : 1e-3 * expm1(x))
static int until_adds(const Prog *p, const double *w, const double *v, Given *f, void *who, const double *start, double *out, double *off, Last *last_) {
    Row z, s, h, y, e, x, x1, z1, g1, z2, g2, below_, above_, slope, move, before, walla, wallb; signed char state[R], sides[R], points[R], bad[R], warm[R]; int left = 0; double rounds = 0;      /* state 0: looked for, 1: found, 2: lost; sides: 1 below seen, 2 above seen; slope: in z */
    ALL { s[r] = 0; h[r] = 0.0625; out[r] = NAN; off[r] = INFINITY; sides[r] = points[r] = bad[r] = warm[r] = 0; slope[r] = move[r] = 0; before[r] = 1e300; walla[r] = -INFINITY; wallb[r] = INFINITY; x1[r] = z1[r] = g1[r] = z2[r] = g2[r] = below_[r] = above_[r] = 0;
        z[r] = start[r]; x[r] = WARP(z[r]); state[r] = isfinite(x[r]) ? 0 : 2; left += !state[r]; if (last_ && !state[r] && isfinite(last_->lx[r])) { z[r] = last_->lx[r]; x[r] = WARP(z[r]); slope[r] = last_->slope[r]; warm[r] = 1; } }
    for (int k = 0; k < 24 && left > (k < 12 ? 0 : R / 4); k++) {
        if (ACTS_STOP && NOW->left <= 0) break;
        WANT = left; body_value(&p->body, z, s, h, w, v, f, who, y, e); WANT = R; rounds += (double)left / R;
        ALL if (!state[r]) {
            double g = y[r] - z[r], at = x[r], to;
            if (!isfinite(g)) {                                  /* no value here: from the start again, or half the way back */
                if (!points[r]) { if (warm[r]) { warm[r] = 0; slope[r] = 0; z[r] = start[r]; x[r] = WARP(z[r]); } else { state[r] = 2; left--; } continue; }
                if (++bad[r] > 12) { state[r] = 2; left--; continue; } if (at > x1[r]) wallb[r] = fmin(wallb[r], at); else walla[r] = fmax(walla[r], at); x[r] = 0.5 * (at + x1[r]); z[r] = UNWARP(x[r]); continue;
            }
            double m = points[r] && z[r] != z1[r] ? (g - g1[r]) / (z[r] - z1[r]) : 0; if (m != 0 && isfinite(m)) slope[r] = m;
            double dz = slope[r] != 0 ? -g / slope[r] : y[r] - z[r];
            if (points[r] > 1 && m != 0 && g1[r] != g2[r] && g != g2[r] && g != g1[r]) {      /* z as a square function of what is left, through three values */
                double a = g, b = g1[r], c = g2[r], q = z[r] * b * c / ((a - b) * (a - c)) + z1[r] * a * c / ((b - a) * (b - c)) + z2[r] * a * b / ((c - a) * (c - b)) - z[r]; if (isfinite(q) && fabs(q - dz) < 0.5 * fabs(dz)) dz = q; }
            if (g == 0 || (m != 0 && fabs(g / slope[r]) < ENOUGH_ADD * fmax(fabs(z[r]), 1e-6))) {
                if (g == 0) dz = 0; double sl = fmax(fabs(slope[r]), 1e-3); out[r] = z[r] + dz; off[r] = e[r] / sl + 1e-3 * fabs(dz) + 1e-13 * fabs(out[r]); state[r] = 1; left--; if (last_ && slope[r] != 0) { last_->lx[r] = out[r]; last_->slope[r] = slope[r]; } continue;
            }
            if (g < 0) { below_[r] = at; sides[r] |= 1; } else { above_[r] = at; sides[r] |= 2; }
            to = WARP(z[r] + dz); double step = to - at;
            if (sides[r] == 3) {                                 /* between two: not outside, and the steps have to shrink */
                double a = fmin(below_[r], above_[r]), b = fmax(below_[r], above_[r]); if (!(to > a && to < b) || fabs(step) > 0.5 * before[r]) step = 0.5 * (a + b) - at; }
            else {
                double most = points[r] ? fmin(8, fmax(2, 3 * fabs(move[r]))) : warm[r] ? 4 : 2.5; if (fabs(step) > most) step = step < 0 ? -most : most; if (!(fabs(step) > 1e-9)) step = step < 0 ? -0.1 : 0.1;
                if (at + step >= wallb[r]) step = 0.5 * (wallb[r] - at); if (at + step <= walla[r]) step = 0.5 * (walla[r] - at);
            }
            z2[r] = z1[r]; g2[r] = g1[r]; x1[r] = at; z1[r] = z[r]; g1[r] = g; if (points[r] < 2) points[r]++; before[r] = sides[r] == 3 && move[r] != 0 ? fabs(move[r]) : 1e300; move[r] = step; x[r] = at + step; z[r] = step == to - at ? z[r] + dz : UNWARP(x[r]);
            if (fabs(x[r]) > 60) { state[r] = 2; left--; }
        }
    }
    return (int)ceil(rounds);
}
/* "The value at which this expression is nothing", for a relation between terms with powers of Q (E(z): the sum of m sums, each times its power of z): UNTIL z stays, from 1: z + E(z). The place nearest to 1 is looked for both ways at
 * once, in steps that grow, until E changes its sign between two of them; from then on between the two. Every time that E is worked out takes 3 m operations */
static long long ROOTS[2]; void roots_used(long long *out) { memcpy(out, ROOTS, sizeof ROOTS); }
static double nothing_at(int m, const double *const *s, const int *b, int r, double z, double *slope) { double e = 0, d = 0; for (int k = 0; k < m; k++) { double t = s[k][r] * raised_to(z, b[k]); e += t; d += b[k] * t; } if (slope) *slope = d / z; return e; }
static void root_of(int m, const double *const *s, const int *b, double *out) {
    long long times = 0; int ok = 0; ALL { double t = 0; for (int k = 0; k < m; k++) t += s[k][r]; ok += isfinite(t); }
    ALL {
        out[r] = NAN; double first = nothing_at(m, s, b, r, 1, 0); times++; if (!isfinite(first)) continue; if (first == 0) { out[r] = 1; continue; }
        double a = 1, fa = first, c = 1, fc = first, lo = 0, hi = 0, fl = 0, fh = 0, step = 1.25;
        for (int k = 0; k < 14; k++) {
            double u = a * step, fu = nothing_at(m, s, b, r, u, 0); times++; if (fu * fa <= 0) { lo = a; fl = fa; hi = u; fh = fu; break; } a = u; fa = fu;
            double d = c / step, fd = nothing_at(m, s, b, r, d, 0); times++; if (fd * fc <= 0) { lo = d; fl = fd; hi = c; fh = fc; break; } c = d; fc = fd;
            step *= 1.25;
        }
        if (!hi) continue;
        int side = 0; double z = lo;
        for (int k = 0; k < 60; k++) {
            if (fl == 0) { z = lo; break; } if (fh == 0) { z = hi; break; }
            z = k > 24 ? 0.5 * (lo + hi) : (lo * fh - hi * fl) / (fh - fl); if (!(z > lo && z < hi)) z = 0.5 * (lo + hi);
            double d, f = nothing_at(m, s, b, r, z, &d), n = d != 0 ? z - f / d : z; times++; if (f == 0) break;
            if (n > lo && n < hi && fabs(n - z) < 1e-9 * z) { z = n; break; }
            if ((f > 0) == (fl > 0)) { lo = z; fl = f; if (side == 1) fh *= 0.5; side = 1; } else { hi = z; fh = f; if (side == -1) fl *= 0.5; side = -1; }
            if (hi - lo < 4e-16 * hi) break;
        }
        out[r] = z;
    }
    (void)ok; ROOTS[0]++; ROOTS[1] += times / R + 1; if (NOW) pay(NOW, 4 + 3 * m * (times / R + 1));
}
/* what a program says; returns the rounds that it took */
static int prog_value(const Prog *p, const double *w, const double *v, Given *f, void *who, double *out, double *off, Last *last_) {
    Row z, s, h, y, e; double rounds = 0; ALL s[r] = h[r] = 0;      /* a round for a row whose value stands already is not made and not paid */
    if (p->loop == ONCE) {
        if (!names(&p->body, E_H)) { body_value(&p->body, 0, 0, 0, w, v, f, who, out, off); return 1; }
        Row T[9][9], last; int done = 0; ALL { out[r] = NAN; off[r] = INFINITY; last[r] = INFINITY; }
        for (int k = 0; k < 9 && done < R; k++) {
            ALL h[r] = (w && w[r] != 0 ? fabs(w[r]) : 1) * SMALL / (1 << k); WANT = R - done; body_value(&p->body, 0, 0, h, w, v, f, who, T[k][0], e); WANT = R; rounds += (double)(R - done) / R;
            for (int l = 1; l <= k; l++) ALL T[k][l][r] = T[k][l - 1][r] + (T[k][l - 1][r] - T[k - 1][l - 1][r]) / ((1 << l) - 1);
            if (k < 2) continue;
            done = 0; ALL { double d = fabs(T[k][k][r] - T[k][k - 1][r]) + 4 * e[r]; if (!isfinite(d)) { done++; continue; } if (d < last[r]) { last[r] = d; out[r] = T[k][k][r]; off[r] = d; } if (last[r] <= 1e-8 * fabs(out[r]) || d > last[r]) done++; }
        }
        return (int)ceil(rounds);
    }
    body_value(&p->start, 0, 0, 0, w, v, f, who, z, e);
    if (p->loop == UNTIL) {                                          /* z := body(z): where the logarithm of body(z) / z is nothing */
        if (p->body.op[p->body.root] != MUL && p->body.op[p->body.root] != DIV && !OLD_WAY) return until_adds(p, w, v, f, who, z, out, off, last_);
        /* a body that is z times something is gone through by logarithms, any other as it is */
        int top = p->body.op[p->body.root], logs = top == MUL || top == DIV; Row lx, lx0, lr0, sl; signed char state[R]; int left = 0;
        #define TO(u) (logs ? log(u) : (u))
        #define FROM(u) (logs ? exp(u) : (u))
        ALL { state[r] = isfinite(z[r]) && (!logs || z[r] > 0) ? 0 : 2; left += !state[r]; lx[r] = state[r] ? 0 : TO(z[r]); out[r] = NAN; off[r] = INFINITY; sl[r] = -1; lx0[r] = lr0[r] = 0; h[r] = 0.0625; }
        if (last_) ALL if (!state[r] && isfinite(last_->lx[r])) { double d = w ? TO(w[r]) - last_->lw[r] : 0; if (isfinite(d) && fabs(d) < 90) { lx[r] = last_->lx[r] + (logs ? d : 0); sl[r] = last_->slope[r]; } }
        for (int k = 0; k < 24 && left > (k < 9 ? 0 : R / 4); k++) {
            if (ACTS_STOP && NOW->left <= 0) break;
            ALL z[r] = FROM(lx[r]); WANT = left; body_value(&p->body, z, s, h, w, v, f, who, y, e); WANT = R; rounds += (double)left / R;
            ALL if (!state[r]) {
                double g = logs ? log(y[r] / z[r]) : y[r] - z[r], size = logs ? 1 : fmax(fabs(z[r]), 1e-6);
                if (!isfinite(g)) { if (!k) { if (last_ && lx[r] != TO(1)) { lx0[r] = lx[r] = TO(1); sl[r] = -1; continue; } state[r] = 2; left--; continue; } if (lx[r] == lx0[r]) { state[r] = 2; left--; continue; } lx[r] = 0.5 * (lx[r] + lx0[r]); continue; }      /* too far: half the way */
                if (k && lx[r] != lx0[r]) { double slope = (g - lr0[r]) / (lx[r] - lx0[r]); if (slope != 0 && fabs(g) > 1e-13 * size) sl[r] = slope; } double step = -g / sl[r]; if (logs && fabs(step) > 60) step = step > 0 ? 60 : -60;
                if (!logs && fabs(z[r]) < 1e-9 && z[r] != 0) { lx0[r] = lx[r]; lr0[r] = g; lx[r] = 0; continue; }       /* is it nothing? */
                if (g == 0 || (fabs(step) < (logs ? ENOUGH : ENOUGH_ADD) * size && (k || logs))) { double u = lx[r] + step; out[r] = FROM(u); double err = e[r] / (logs ? fabs(y[r]) : 1) / fmax(fabs(sl[r]), 1e-3) + 1e-3 * fabs(step); off[r] = logs ? fabs(out[r]) * (err + 1e-13) : err + 1e-13 * fabs(out[r]); if (last_) { last_->lx[r] = u; last_->lw[r] = w ? TO(w[r]) : 0; last_->slope[r] = sl[r]; } state[r] = 1; left--; continue; }
                lx0[r] = lx[r]; lr0[r] = g; lx[r] = !logs && (z[r] + step) * z[r] < 0 ? z[r] / 16 : lx[r] + step;      /* not over to the other side of nothing at one go */
            }
        }
        return (int)ceil(rounds);
    }
    static const int STEPS[] = {2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384}; enum { SIZES = 16, WIDE_ = 9 };
    Row T[SIZES][WIDE_], from, last, z0; int done = 0, moves = names(&p->body, E_S); memcpy(z0, z, sizeof z0); ALL { from[r] = p->loop == FROM_V ? v[r] : 0; out[r] = NAN; off[r] = INFINITY; last[r] = INFINITY; }
    for (int k = 0; k < SIZES && done < R; k++) {
        int n = STEPS[k]; memcpy(z, z0, sizeof z); ALL { h[r] = (w[r] - from[r]) / n; e[r] = 0; }
        for (int i = 0; i < n; i++) { if (ACTS_STOP && NOW->left <= 0) { ALL out[r] = NAN; return (int)ceil(rounds + i); } if (moves) ALL s[r] = from[r] + i * h[r]; Row x; body_value(&p->body, z, s, h, w, v, f, who, x, y); memcpy(z, x, sizeof z); } rounds += (double)n * (R - done) / R;
        memcpy(T[k][0], z, sizeof z); int top = k < WIDE_ - 1 ? k : WIDE_ - 1;
        for (int l = 1; l <= top; l++) { double q = (double)STEPS[k] / STEPS[k - l] - 1; ALL T[k][l][r] = T[k][l - 1][r] + (T[k][l - 1][r] - T[k - 1][l - 1][r]) / q; }
        if (ROUGHLY && (k == 3 || k == 5 || k == 8)) { int near_ = 0; ALL near_ += fabs(T[k][top][r] - ROUGHLY[r]) <= (k == 3 ? 0.3 : k == 5 ? 0.03 : 0.003) * fabs(ROUGHLY[r]); if (near_ < (k == 8 ? R / 4 : 2)) { ALL out[r] = NAN; return (int)ceil(rounds); } }      /* the rows with a short way to go come near first */
        if (k < 3) continue;
        done = 0; ALL { double d = fabs(T[k][top][r] - T[k][top - 1][r]); if (isfinite(d) && d < last[r]) { last[r] = d; out[r] = T[k][top][r]; off[r] = d; } if (last[r] <= 1e-7 * fabs(out[r]) || !isfinite(w[r]) || !isfinite(from[r]) || !isfinite(z0[r])) done++; }
    }
    return (int)ceil(rounds);
}
/* ---- the answer to G as one plain formula, of which only what hangs on the running value is worked out in every round */
typedef struct Plain { int n, root, ops, turns, *op, *a, *b; double *num; char *hangs; } Plain;
static const Plain *plain_of(Inq *I, const Answer *a, int var, int var2) {
    Flat z; flat_begin(&z); int *env = malloc(I->d * sizeof(int)); for (int j = 0; j < I->d; j++) env[j] = -1;
    int root = flatten(&z, a, env, 0); Plain *p = 0; free(env);
    if (root >= 0) {
        char *need = calloc(z.len, 1); int *to = malloc(z.len * sizeof(int)), m = 0; need[root] = 1;
        for (int i = root; i >= 0; i--) if (need[i]) { if (z.op[i] >= NEG) need[z.a[i]] = 1; if (z.op[i] >= ADD) need[z.b[i]] = 1; }
        for (int i = 0; i <= root; i++) if (need[i]) to[i] = m++;
        p = take(I, sizeof *p); p->n = m; p->root = to[root]; p->ops = p->turns = 0; p->op = take(I, 3 * m * sizeof(int)); p->a = p->op + m; p->b = p->a + m; p->num = take(I, m * sizeof(double)); p->hangs = take(I, m);
        for (int i = 0; i <= root; i++) if (need[i]) { int k = to[i], o = z.op[i]; p->op[k] = o; p->a[k] = o == T_X ? z.a[i] : o >= NEG ? to[z.a[i]] : 0; p->b[k] = o >= ADD ? to[z.b[i]] : 0; p->num[k] = z.num[i];
            p->hangs[k] = o == T_X ? z.a[i] == var || z.a[i] == var2 : o >= NEG && (p->hangs[p->a[k]] || (o >= ADD && p->hangs[p->b[k]])); if (o >= NEG) { if (p->hangs[k]) p->turns++; else p->ops++; } }
        free(need); free(to);
    }
    flat_end(&z); return p;
}
static void plain_value(const Plain *p, const double *const *col, Row *v, int again, double *out) {
    for (int i = 0; i < p->n; i++) if (!again || p->hangs[i]) { int o = p->op[i]; double *z = v[i]; if (o == T_X) memcpy(z, col[p->a[i]], sizeof(Row)); else if (o == T_NUM) ALL z[r] = p->num[i]; else { const double *a = v[p->a[i]], *b = v[p->b[i]]; ALL z[r] = apply1(o, a[r], b[r]); } }
    memcpy(out, v[p->root], sizeof(Row));
}
/* ---- in an inquiry */
typedef struct { Inq *I; const Question *q; const Answer *a; const double **col; Row *v; int again; } Who;
static const double *list_of(Inq *I, const double *at, const double *was) {             /* other values: a list of their own, for what was asked is known by the list */
    int zero = 1, one = 1, as = 1; ALL { zero &= at[r] == 0; one &= at[r] == 1; as &= at[r] == was[r]; }
    if (as) return was; if (zero) return I->at[0]; if (one) return I->at[1]; double *l = take(I, sizeof(Row)); memcpy(l, at, sizeof(Row)); return l;
}
static void asked_(void *who, const double *one, const double *two, double *y, double *e) {       /* the question with a variable, or two, at other values */
    Who *u = who; Inq *I = u->I; int i = u->q->i, j = u->q->place; const double *wi = u->col[i], *wj = j >= 0 ? u->col[j] : 0, *ci = one ? list_of(I, one, wi) : wi, *cj = two ? list_of(I, two, wj) : wj;
    long long s0 = I->spent; int want = WANT; WANT = R; u->col[i] = ci; if (j >= 0) u->col[j] = cj; value_of(I, u->q->up, u->col, y, e); u->col[i] = wi; if (j >= 0) u->col[j] = wj; WANT = want; if ((ci != wi || cj != wj) && want < R) pay(I, -(I->spent - s0) * (R - want) / R);
}
static void said_(void *who, const double *one, const double *two, double *y, double *e) {
    Who *u = who; int i = u->a->i, j = u->a->j; const double *wi = u->col[i], *wj = j >= 0 ? u->col[j] : 0; if (one) u->col[i] = one; if (two) u->col[j] = two;
    if (u->v) { plain_value(u->a->plain, u->col, u->v, u->again, y); u->again = 1; } else said_value(u->a->part[0], u->col, y);
    u->col[i] = wi; if (j >= 0) u->col[j] = wj; ALL e[r] = 1e-15 * fabs(y[r]);
}
/* the values of G; the same lists are not worked out twice */
typedef struct Made { struct Made *next; uint64_t key; Row y, e; } Made;
static __thread Made *MADE[1024];                                /* emptied when an inquiry begins */
static void made_value(Inq *I, const Question *q, const double **col, double *y, double *e) {
    uint64_t key = (uint64_t)(uintptr_t)q * 0x9E3779B97F4A7C15ULL; for (int j = 0; j < I->d; j++) { key = (key ^ (uint64_t)(uintptr_t)col[j]) * 0x9E3779B97F4A7C15ULL; key ^= key >> 29; }
    for (Made *m = MADE[key >> 20 & 1023]; m; m = m->next) if (m->key == key) { memcpy(y, m->y, sizeof(Row)); memcpy(e, m->e, sizeof(Row)); pay(I, 1 + I->d / 16); return; }
    Who who = {I, q, 0, col}; const Change *H = &CHANGE[q->how]; const double *v = q->place >= 0 ? col[q->place] : 0; Row first, off; int rounds = 0;
    if (H->first.loop >= 0) { rounds = prog_value(&H->first, col[q->i], v, asked_, &who, first, off, q->last); pay(I, rounds * H->first.body.n); FIRST = first; }
    int more = prog_value(&H->act, col[q->i], v, asked_, &who, y, e, H->first.loop >= 0 ? 0 : q->last); pay(I, more * H->act.body.n); rounds += more; if (H->first.loop >= 0) ALL if (isfinite(y[r])) e[r] += 1e-12 * fabs(y[r]); LOOPS[2]++; LOOPS[3] += rounds;
    MISSED[0]++; ALL { MISSED[1]++; MISSED[2] += !isfinite(y[r]); MISSED[3] += e[r] > 1e-12 * fabs(y[r]); MISSED[4] += e[r] > 1e-10 * fabs(y[r]); MISSED[5] += e[r] > 1e-8 * fabs(y[r]); }
    Made *m = take(I, sizeof *m); m->key = key; memcpy(m->y, y, sizeof(Row)); memcpy(m->e, e, sizeof(Row)); m->next = MADE[key >> 20 & 1023]; MADE[key >> 20 & 1023] = m;
}
static int size_of(const Answer *a); void loops_used(long long *out) { memcpy(out, LOOPS, sizeof LOOPS); }
/* the second variable is the one that the program names with g; else the first one hangs on the running value */
static void loop_made(Inq *I, Answer *a) { const Body *b = &CHANGE[a->act].symbol.body; int two = names(b, E_FF); a->plain = plain_of(I, a->part[0], two || names(b, E_F) ? a->i : a->j, two || names(b, E_G) ? a->j : -1); }
static void loop_value(const Answer *a, const double **col, double *out) {
    Who who = {NOW, 0, a, col, 0, 0}; Row off; const Prog *p = &CHANGE[a->act].symbol; if (a->plain && posix_memalign((void **)&who.v, 64, a->plain->n * sizeof(Row))) abort();
    int rounds = prog_value(p, col[a->i], a->j >= 0 ? col[a->j] : 0, said_, &who, out, off, 0); free(who.v); LOOPS[0]++; LOOPS[1] += rounds;
    pay(NOW, a->plain ? a->plain->ops + (long long)rounds * (a->plain->turns + p->body.n) : (long long)rounds * (size_of(a->part[0]) + p->body.n)); ALL if (!(off[r] <= 1e-5 * fabs(out[r]))) out[r] = NAN;
}
static int made_of(const Question *q) { int n = 0; for (; q->kind; q = q->up) n += q->kind == 5; return n; }
/* one change more for a question that stays open: for one of its variables, and where the symbol names a second one, with one that fits: a loop of no rounds has to give the question */
static int try_change(Inq *I, Node *o) {
    if (!NCHANGE || made_of(o->q) >= 1 || o->n < 1 || o->a) return 0;
    for (; o->changed < NCHANGE * o->n0; ) {
        int c = (o->changed + (int)(o->key % NCHANGE)) % NCHANGE, i = o->rel0[o->ord[o->changed / NCHANGE]], j = -1; const Change *H = &CHANGE[c]; o->changed++; CHANGE_USED[c][0]++;
        if (H->symbol.loop >= FOR_W) {                               /* which variable is the second one? */
            const double *was = I->col[i]; Row y, e, z, ez; Who who = {I, o->q, 0, I->col};
            int other[MAXV], m = 0; for (int k = 0; k < o->n; k++) if (o->rel[k] != i) other[m++] = o->rel[k];
            if (H->symbol.loop == FOR_W) { I->col[i] = I->at[0]; value_of(I, o->q, I->col, y, e); I->col[i] = was; }
            for (int k = 0; k < m && j < 0; k += 4) {                /* four of them in one list of values */
                double *mixed_ = take(I, sizeof(Row)); ALL mixed_[r] = I->col[other[k + r % 4 < m ? k + r % 4 : k]][r];
                if (H->symbol.loop == FROM_V) { I->col[i] = mixed_; value_of(I, o->q, I->col, y, e); I->col[i] = was; }
                body_value(&H->symbol.start, 0, 0, 0, was, mixed_, asked_, &who, z, ez);
                for (int g = 0; g < 4 && k + g < m && j < 0; g++) { int off = 0; for (int r = g; r < R; r += 4) off += !(fabs(y[r] - z[r]) <= 1e-9 * fabs(z[r]) + 1e-12); if (!off) j = other[k + g]; }
            }
            if (j < 0) continue;
        }
        CHANGE_USED[c][1]++;
        Question *g = take(I, sizeof *g); memset(g, 0, sizeof *g); g->kind = 5; g->up = o->q; g->i = i; g->place = j; g->how = c; g->from = -1; g->order = o->q->order; g->last = take(I, sizeof(Last)); ALL g->last->lx[r] = NAN;
        Row y, e; value_of(I, g, I->col, y, e); if (!usable(y, e)) continue;
        Split s; memset(&s, 0, sizeof s); s.act = c; s.i = i; s.j = j; s.rule = &H->rule; s.q[0] = g; s.rel[0] = take(I, (o->n + 1) * sizeof(int));
        if (H->act.loop == UNTIL || H->first.loop >= 0) { memcpy(s.rel[0], o->rel, o->n * sizeof(int)); s.nrel[0] = o->n; }      /* G answers to all that the question answers to */
        else s.nrel[0] = answers_to(I, g, o->rel, o->n, y, e, s.rel[0], 0, o->n, 0);
         s.seen[0] = 1; CHANGE_USED[c][2]++; o->nchanges++;
        if (remembers(I->mind)) peek(I, o, &s); add_split(I, o, &s); return 1;
    }
    return 0;
}
