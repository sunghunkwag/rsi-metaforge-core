/* One step in the life of every plastic connection, forwards and backwards. The same arithmetic as `Mind.law` in mind.py, in one sweep through memory instead of thirty.

   z  [K][n][I][J]   the state of a connection        x [n][J]   what came in
   c  [H][n][I]      what the whole post cell is told  a_h = sum_k lz[h][k] z_k + lx[h] x + c_h,   t = tanh(a),   g, q = lo t + lb,   z' = z + sigmoid(g) (tanh(q) - z)        */
#include <string.h>
#define K 4
#define H 8
#define V 16
typedef float v __attribute__((vector_size(4 * V)));
typedef float u __attribute__((vector_size(4 * V), aligned(4)));
typedef int vi __attribute__((vector_size(4 * V)));
#define all(s) ((v){} + (s))

static inline v ex(v x) {                                       /* e to the x */
    vi high = x > 80.f, low = x < -80.f;
    x = (v)(((vi)all(80.f) & high) | ((vi)all(-80.f) & low) | ((vi)x & ~(high | low)));
    v m = x * 1.44269504f + 12582912.f;
    vi i = ((vi)m - 0x4B400000 + 127) << 23;
    v n = m - 12582912.f;
    v r = x - n * 0.693359375f + n * 2.12194440e-4f;
    v p = r * 1.9875691500e-4f + 1.3981999507e-3f;
    p = p * r + 8.3334519073e-3f;
    p = p * r + 4.1665795894e-2f;
    p = p * r + 1.6666665459e-1f;
    p = p * r + 5.0000001201e-1f;
    p = p * r * r + r + 1.f;
    return p * (v)i;
}
static inline v th(v x) { return 1.f - 2.f / (1.f + ex(2.f * x)); }
static inline v si(v x) { return 1.f / (1.f + ex(-x)); }
static inline float sum(v x) { float s = 0; for (int i = 0; i < V; i++) s += x[i]; return s; }

static inline void run(const v *z, v x, const v *c, const float *lz, const float *lx, const float *lo, const float *lb, v *t, v *g, v *q) {
    for (int h = 0; h < H; h++) {
        v a = c[h] + lx[h] * x;
        for (int k = 0; k < K; k++) a += lz[h * K + k] * z[k];
        t[h] = th(a);
    }
    for (int k = 0; k < K; k++) {
        v a = all(lb[k]), b = all(lb[K + k]);
        for (int h = 0; h < H; h++) a += lo[k * H + h] * t[h], b += lo[(K + k) * H + h] * t[h];
        g[k] = si(a), q[k] = th(b);
    }
}

void forward(const float *z, const float *x, const float *c, const float *lz, const float *lx, const float *lo, const float *lb, float *out, long n, long I, long J, long from, long to) {
    long N = n * I * J;
    for (long b = from; b < to; b++)
        for (long i = 0; i < I; i++) {
            v ch[H];
            for (int h = 0; h < H; h++) ch[h] = all(c[(h * n + b) * I + i]);
            for (long j = 0; j < J; j += V) {
                long at = (b * I + i) * J + j;
                v s[K], t[H], g[K], q[K];
                for (int k = 0; k < K; k++) s[k] = *(const u *)(z + k * N + at);
                run(s, *(const u *)(x + b * J + j), ch, lz, lx, lo, lb, t, g, q);
                for (int k = 0; k < K; k++) *(u *)(out + k * N + at) = s[k] + g[k] * (q[k] - s[k]);
            }
        }
}

/* G is owed to z'; everything else gets what it is owed. The grids gx, gc are added to body by body, the weights' shares through w: lz, lx, lo, lb one after the other. */
void backward(const float *z, const float *x, const float *c, const float *lz, const float *lx, const float *lo, const float *lb, const float *G, float *gz, float *gx, float *gc, float *w, long n, long I, long J, long from, long to) {
    long N = n * I * J;
    v wz[H * K], wx[H], wo[2 * K * H], wb[2 * K];
    memset(wz, 0, sizeof wz), memset(wx, 0, sizeof wx), memset(wo, 0, sizeof wo), memset(wb, 0, sizeof wb);
    for (long b = from; b < to; b++) {
        for (long i = 0; i < I; i++) {
            v ch[H], sc[H];
            for (int h = 0; h < H; h++) ch[h] = all(c[(h * n + b) * I + i]), sc[h] = all(0.f);
            for (long j = 0; j < J; j += V) {
                long at = (b * I + i) * J + j;
                v s[K], t[H], g[K], q[K], dg[K], dq[K], da[H], xx = *(const u *)(x + b * J + j), back = all(0.f);
                for (int k = 0; k < K; k++) s[k] = *(const u *)(z + k * N + at);
                run(s, xx, ch, lz, lx, lo, lb, t, g, q);
                for (int k = 0; k < K; k++) {
                    v d = *(const u *)(G + k * N + at);
                    dg[k] = d * (q[k] - s[k]) * g[k] * (1.f - g[k]), dq[k] = d * g[k] * (1.f - q[k] * q[k]);
                    wb[k] += dg[k], wb[K + k] += dq[k];
                }
                for (int h = 0; h < H; h++) {
                    v d = all(0.f);
                    for (int k = 0; k < K; k++) {
                        d += lo[k * H + h] * dg[k] + lo[(K + k) * H + h] * dq[k];
                        wo[k * H + h] += dg[k] * t[h], wo[(K + k) * H + h] += dq[k] * t[h];
                    }
                    da[h] = d * (1.f - t[h] * t[h]);
                    sc[h] += da[h], wx[h] += da[h] * xx, back += lx[h] * da[h];
                    for (int k = 0; k < K; k++) wz[h * K + k] += da[h] * s[k];
                }
                *(u *)(gx + b * J + j) += back;
                for (int k = 0; k < K; k++) {
                    v d = *(const u *)(G + k * N + at) * (1.f - g[k]);
                    for (int h = 0; h < H; h++) d += lz[h * K + k] * da[h];
                    *(u *)(gz + k * N + at) = d;
                }
            }
            for (int h = 0; h < H; h++) gc[(h * n + b) * I + i] = sum(sc[h]);
        }
    }
    for (int i = 0; i < H * K; i++) *w++ = sum(wz[i]);
    for (int i = 0; i < H; i++) *w++ = sum(wx[i]);
    for (int i = 0; i < 2 * K * H; i++) *w++ = sum(wo[i]);
    for (int i = 0; i < 2 * K; i++) *w++ = sum(wb[i]);
}
