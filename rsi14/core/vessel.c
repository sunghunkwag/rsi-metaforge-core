/* Three more questions that the world answers (rsi14/data/vessel.py), besides a formula's value and where it balances. The formula says how fast something changes.
 *
 * course: variable `solve` starts at the value it has in the question and changes at the rate that the formula gives, for the time that the last variable says. What is asked for is where it is then.
 * total:  the integral of the formula over variable `solve`, from the value it has in the question to the value of the last variable.
 * driven course: a course whose rate hangs on the clock as well: where the formula names the last variable, it stands for the time that has passed.
 * All are worked out to about thirteen places; what cannot be is no number. Time without bound (1e18) is the end: where it comes to rest. */
#define GLN 16
static double GLX[GLN], GLW[GLN];                                /* nodes and weights on 0 .. 1 */
__attribute__((constructor)) static void gauss_nodes(void) {
    for (int i = 0; i < GLN; i++) {
        double x = cos(3.14159265358979323846 * (i + 0.75) / (GLN + 0.5)), d = 1;
        for (int k = 0; k < 100; k++) { double p0 = 1, p1 = x; for (int n = 2; n <= GLN; n++) { double p = ((2 * n - 1) * x * p1 - (n - 1) * p0) / n; p0 = p1; p1 = p; } d = GLN * (x * p1 - p0) / (x * x - 1); double s = p1 / d; x -= s; if (fabs(s) < 1e-16) break; }
        GLX[i] = 0.5 * (1 + x); GLW[i] = 1 / ((1 - x * x) * d * d);
    }
}
static void total(const Law *w, const double *const *all, double *out) {
    const double *col[MAXV], *a = all[w->solve], *b = all[w->d - 1]; memcpy(col, all, w->d * sizeof *col);
    Row x __attribute__((aligned(64))), lo, wide, sign, v; double most = 0; col[w->solve] = x;
    ALL { double l = fmin(a[r], b[r]), h = fmax(a[r], b[r]); sign[r] = b[r] >= a[r] ? 1 : -1; if (!(l >= 0) || !isfinite(h)) { l = h = NAN; } if (l < 1e-18 * h) l = 1e-18 * h; lo[r] = l > 0 ? log(l) : 0; wide[r] = h > l && l > 0 ? log(h / l) : isnan(h) ? NAN : 0; out[r] = 0; if (wide[r] > most) most = wide[r]; }
    int panels = 1 + (int)(most / 0.7);
    for (int p = 0; p < panels; p++) for (int i = 0; i < GLN; i++) {
        ALL x[r] = exp(lo[r] + wide[r] * (p + GLX[i]) / panels);
        law_value(w, col, v); ALL out[r] += v[r] * x[r] * GLW[i] * wide[r] / panels;
    }
    ALL out[r] *= sign[r];
}
/* where a thing that starts at a and changes at rate f comes to rest: the next place, in the direction in which it starts, at which f changes its sign; and how fast the last of the way goes */
static void rest_from(const Law *w, const double **col, const double *a, const double *f, double *out, double *fast) {
    const double *was = col[w->solve]; Row x __attribute__((aligned(64))), g, near_, far_; signed char state[R]; int left = 0; col[w->solve] = x;
    ALL { near_[r] = a[r] > 0 ? a[r] : 1e-12; out[r] = NAN; fast[r] = 0; state[r] = isfinite(f[r]) && f[r] != 0 && (a[r] > 0 || f[r] > 0) ? 0 : 2; if (f[r] == 0) { out[r] = a[r]; fast[r] = 1e300; } left += !state[r]; }
    for (int k = 0; k < 1100 && left; k++) {
        double q = k < 60 ? 1.05 : 1.3; ALL x[r] = state[r] ? 1 : f[r] > 0 ? near_[r] * q : near_[r] / q; law_value(w, col, g);
        ALL if (!state[r]) { if (!isfinite(g[r]) || x[r] > 1e60 || x[r] < 1e-60) { state[r] = 2; left--; } else if ((g[r] > 0) != (f[r] > 0) || g[r] == 0) { far_[r] = x[r]; state[r] = 1; left--; } else near_[r] = x[r]; }
    }
    for (int k = 0; k < 70; k++) {
        ALL x[r] = state[r] == 1 ? 0.5 * (near_[r] + far_[r]) : 1; law_value(w, col, g);
        ALL if (state[r] == 1) { if ((g[r] > 0) == (f[r] > 0) && g[r] != 0) near_[r] = x[r]; else far_[r] = x[r]; }
    }
    ALL x[r] = state[r] == 1 ? 0.5 * (near_[r] + far_[r]) * 1.0001 : 1; law_value(w, col, g); ALL if (state[r] == 1) { out[r] = x[r] / 1.0001; fast[r] = fabs(g[r]) / (1e-4 * out[r]); }
    col[w->solve] = was;
}
#define COLUMNS 8
static void course(const Law *w, const double *const *all, double *out) {
    const double *col[MAXV], *a = all[w->solve], *time = all[w->d - 1]; memcpy(col, all, w->d * sizeof *col);
    Row z __attribute__((aligned(64))), clock __attribute__((aligned(64))), f; signed char done[R]; int left = 0;
    ALL clock[r] = 0; if (w->sense == 4) col[w->d - 1] = clock;
    law_value(w, col, f);
    ALL { done[r] = 1; if (time[r] == 0 || (f[r] == 0 && w->sense != 4)) out[r] = a[r]; else if (!isfinite(f[r]) || !isfinite(time[r]) || !isfinite(a[r])) out[r] = NAN; else { out[r] = NAN; done[r] = 0; left++; } }
    col[w->solve] = z;
    for (int m = 1; m <= 64 && left; m *= 2) {                       /* m big steps, each with the modified midpoint rule in 2, 4, .. 16 small ones, extrapolated */
        int try_ = 0; ALL if (!done[r] && time[r] < 1e4) try_ = 1; if (!try_) break;
        Row y, off; ALL { y[r] = done[r] ? 1 : a[r]; off[r] = 0; }
        for (int s = 0; s < m; s++) {
            Row T[COLUMNS][COLUMNS], f0, from; ALL { z[r] = y[r]; clock[r] = from[r] = done[r] ? 0 : time[r] * s / m; } law_value(w, col, f0);
            for (int k = 0; k < COLUMNS; k++) {
                int n = 2 * (k + 1); Row h, z0, z1, g; ALL { h[r] = done[r] ? 0 : time[r] / m / n; z0[r] = y[r]; z1[r] = y[r] + h[r] * f0[r]; }
                for (int i = 1; i < n; i++) { memcpy(z, z1, sizeof z); ALL clock[r] = from[r] + i * h[r]; law_value(w, col, g); ALL { double u = z0[r] + 2 * h[r] * g[r]; z0[r] = z1[r]; z1[r] = u; } }
                memcpy(z, z1, sizeof z); ALL clock[r] = from[r] + n * h[r]; law_value(w, col, g); ALL T[k][0][r] = 0.5 * (z1[r] + z0[r] + h[r] * g[r]);
                for (int l = 1; l <= k; l++) { double q = (double)(k + 1) / (k + 1 - l); q = 1 / (q * q - 1); ALL T[k][l][r] = T[k][l - 1][r] + (T[k][l - 1][r] - T[k - 1][l - 1][r]) * q; }
            }
            ALL { off[r] += fabs(T[COLUMNS - 1][COLUMNS - 1][r] - T[COLUMNS - 1][COLUMNS - 2][r]); y[r] = T[COLUMNS - 1][COLUMNS - 1][r]; if (isnan(off[r]) || !isfinite(y[r])) { y[r] = 1; off[r] = INFINITY; } }
        }
        ALL if (!done[r] && off[r] <= 2e-13 * fabs(y[r])) { out[r] = y[r]; done[r] = 1; left--; }
    }
    if (left && w->sense != 4) { Row rest, fast; col[w->solve] = a; rest_from(w, col, a, f, rest, fast); ALL if (!done[r] && time[r] * fast[r] > 60) out[r] = rest[r]; }
}
