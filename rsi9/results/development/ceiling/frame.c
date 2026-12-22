/* What other ways of keeping statistics and of mixing would give the same lines: a measurement of the frame, development only. */
#include "../../../core/ulm.c"

typedef struct { int raw, fast, hist, layer2, apm, c0sel, inherit; float lr, lr2; int apm_rate; float decay; int trustlimit; int run; } Opt;

static inline float stf(float p) { p = p < 1e-6f ? 1e-6f : p > 1 - 1e-6f ? 1 - 1e-6f : p; return logf(p / (1 - p)); }
static inline float sqf(float x) { x = x > 11.99f ? 11.99f : x < -11.99f ? -11.99f : x; return 1.0f / (1.0f + expf(-x)); }

/* bits of the second half */
void frame_eval(const char *const *slots, int S, const char *const *sels, int R, const uint8_t *d, int n, int half, const Opt *o, double *first, double *second) {
    ulm_init();
    Slot *s = aligned_alloc(64, sizeof(Slot) * (size_t)S);
    uint8_t (**H)[16] = malloc(sizeof(*H) * (size_t)S);                       /* the last bits seen in an entry */
    uint16_t (**F)[16] = malloc(sizeof(*F) * (size_t)S);                      /* a fast counter */
    static const uint32_t dummy = 0; (void)dummy;
    uint32_t (*trust)[8][8][33] = malloc(sizeof(*trust) * (size_t)S);
    for (int i = 0; i < S; i++) {
        memset(&s[i], 0, sizeof(Slot));
        compile(slots[i], &s[i].P);
        s[i].T = aligned_alloc(64, sizeof(Bucket) << BUCKET_BITS); memset(s[i].T, 0, sizeof(Bucket) << BUCKET_BITS);
        s[i].last = calloc((size_t)1 << LAST_BITS, sizeof(Last));
        slot_reset(&s[i], 0x9E3779B2u, 1);
        H[i] = calloc((size_t)1 << BUCKET_BITS, 16); F[i] = malloc(((size_t)1 << BUCKET_BITS) * 32);
        for (size_t q = 0; q < (size_t)1 << BUCKET_BITS; q++) for (int j = 0; j < 16; j++) F[i][q][j] = 32768;
        for (int a = 0; a < 8; a++) for (int h = 0; h < 8; h++) for (int j = 0; j < 33; j++) { double x = (j - 16) / 2.0; trust[i][a][h][j] = ((uint32_t)(4194303.0 / (1.0 + exp(-x))) << 10) | 6; }
    }
    Prog P[9]; PState PS[9]; Last *pl[9];
    memset(PS, 0, sizeof PS);
    for (int r = 0; r < R; r++) { compile(sels[r], &P[r]); pl[r] = calloc((size_t)1 << LAST_BITS, sizeof(Last)); }
    int RR = R + (o->c0sel ? 1 : 0);
    int per = 1 + (o->raw ? 1 : 0) + (o->fast ? 1 : 0) + (o->run ? 1 : 0), N = S * per;
    int W = (N + 15) & ~15;
    float *w = aligned_alloc(64, sizeof(float) * (size_t)RR * 256 * 8 * (size_t)W), *x = aligned_alloc(64, sizeof(float) * (size_t)W), *g = aligned_alloc(64, sizeof(float) * (size_t)RR * 8 * (size_t)W);
    uint8_t *used = calloc((size_t)RR * 256 * 8, 1);
    float w0 = 1.5f / (S + 1);
    for (size_t q = 0; q < (size_t)RR * 256 * 8; q++) for (int i = 0; i < W; i++) w[q * W + i] = i < S ? w0 : 0;
    for (size_t q = 0; q < (size_t)RR * 8; q++) for (int i = 0; i < W; i++) g[q * W + i] = i < S ? w0 : 0;
    memset(x, 0, sizeof(float) * (size_t)W);
    float w2[256][16]; for (int c = 0; c < 256; c++) for (int r = 0; r < 16; r++) w2[c][r] = 1.0f / RR;
    static uint16_t apm0[256][33], apm1[65536][33];
    for (int j = 0; j < 33; j++) { uint16_t v = (uint16_t)(65535.0 / (1.0 + exp(-(j - 16) / 2.0))); for (int c = 0; c < 256; c++) apm0[c][j] = v; for (int c = 0; c < 65536; c++) apm1[c][j] = v; }
    double cost = 0; *first = 0;
    long t = 0;
    for (int pos = 0; pos < n; pos++) {
        if (pos == half) { *first = cost; cost = 0; }
        for (int i = 0; i < S; i++) slot_byte(&s[i], d, (uint32_t)pos);
        int set[9]; float eta[9];
        float lr = o->lr * (1.0f + o->decay / (1.0f + (float)pos / 256.0f));
        for (int r = 0; r < R; r++) {
            uint32_t h = P[r].n ? run(&P[r], &PS[r], d, (uint32_t)pos, pl[r], 1) : 0; int c = P[r].n ? PS[r].rate : -1;
            set[r] = (int)(h >> 24); eta[r] = lr * (c < 0 ? 1.0f : RATES[c]);
        }
        int byte = d[pos], node = 1, c0 = 1;
        for (int b = 0; b < 8; b++, t++) {
            uint32_t *e[64], *tr[64]; uint8_t *hh[64]; uint16_t *ff[64];
            if (o->c0sel) { set[R] = c0; eta[R] = lr; }
            for (int i = 0; i < S; i++) {
                size_t q = (size_t)(s[i].cur - s[i].T);
                e[i] = &s[i].cur->e[node]; hh[i] = &H[i][q][node]; ff[i] = &F[i][q][node];
                if (b == 0 || b == 4) { /* a bucket taken over: its side tables start anew */ if (s[i].cur->e[node] == HALF && node == 1) { memset(H[i][q], 0, 16); for (int j = 0; j < 16; j++) F[i][q][j] = 32768; } }
                int xx = STRETCH[*e[i] >> 20], j = (xx + 2048 + 64) >> 7;
                tr[i] = &trust[i][count_class(*e[i] & 1023)][o->hist ? *hh[i] & (o->hist == 1 ? 3 : 7) : 0][j];
                int k = S;
                x[i] = (float)STRETCH[*tr[i] >> 20] / 256;
                if (o->raw) { x[k + i] = (*e[i] & 1023) ? (float)xx / 256 : 0; k += S; }
                if (o->fast) { x[k + i] = (float)STRETCH[*ff[i] >> 4] / 256; k += S; }
                if (o->run) { uint32_t nn = *e[i] & 1023; float pp = (float)(*e[i] >> 10) / 4194304.0f; x[k + i] = nn ? (pp - 0.5f) * 4.0f : 0; }
            }
            int bit = byte >> (7 - b) & 1;
            float y[9], *ww[9], yy = 0;
            for (int r = 0; r < RR; r++) {
                size_t q = ((size_t)r * 256 + (size_t)set[r]) * 8 + (size_t)b; ww[r] = w + q * (size_t)W;
                if (!used[q]) { used[q] = 1; if (o->inherit) memcpy(ww[r], g + ((size_t)r * 8 + (size_t)b) * (size_t)W, sizeof(float) * (size_t)W); }
                float a = 0; const float *wr = ww[r];
                #pragma GCC ivdep
                for (int i = 0; i < W; i++) a += wr[i] * x[i];
                y[r] = a > 11.99f ? 11.99f : a < -11.99f ? -11.99f : a;
            }
            int c2 = o->layer2 == 2 ? c0 : 0;
            if (o->layer2) for (int r = 0; r < RR; r++) yy += w2[c2][r] * y[r]; else { for (int r = 0; r < RR; r++) yy += y[r]; yy /= RR; }
            float p = sqf(yy), pf = p;
            uint16_t *a0 = 0, *a1 = 0; float fr = 0; 
            if (o->apm) {
                float z = (yy > 7.99f ? 7.99f : yy < -7.99f ? -7.99f : yy) * 2 + 16; int j = (int)z; fr = z - j; if (j > 31) { j = 31; fr = 1; }
                a0 = &apm0[c0][j]; a1 = &apm1[(uint32_t)(c0 | (pos ? d[pos - 1] : 0) << 8)][j];
                float q0 = (a0[0] * (1 - fr) + a0[1] * fr) / 65536.0f, q1 = (a1[0] * (1 - fr) + a1[1] * fr) / 65536.0f;
                pf = o->apm == 1 ? 0.5f * p + 0.25f * q0 + 0.25f * q1 : 0.5f * p + 0.5f * q0;
            }
            pf = pf < 1.0f / 65536 ? 1.0f / 65536 : pf > 1 - 1.0f / 65536 ? 1 - 1.0f / 65536 : pf;
            cost += -log2f(bit ? pf : 1 - pf);
            /* learn */
            for (int r = 0; r < RR; r++) {
                float err = ((float)bit - sqf(y[r])) * eta[r]; float *wr = ww[r];
                #pragma GCC ivdep
                for (int i = 0; i < W; i++) wr[i] += err * x[i];
                if (o->inherit) {
                    float *gg = g + ((size_t)r * 8 + (size_t)b) * (size_t)W, ag = 0;
                    #pragma GCC ivdep
                    for (int i = 0; i < W; i++) ag += gg[i] * x[i];
                    float eg = ((float)bit - sqf(ag)) * lr;
                    #pragma GCC ivdep
                    for (int i = 0; i < W; i++) gg[i] += eg * x[i];
                }
            }
            if (o->layer2) { float err = ((float)bit - p) * o->lr2; for (int r = 0; r < RR; r++) w2[c2][r] += err * y[r]; }
            if (o->apm) { int tgt = bit ? 65535 : 0; int sh = o->apm_rate; a0[0] += (tgt - a0[0]) >> sh; a0[1] += (tgt - a0[1]) >> sh; a1[0] += (tgt - a1[0]) >> sh; a1[1] += (tgt - a1[1]) >> sh; }
            for (int i = 0; i < S; i++) {
                learn_bit(e[i], bit, s[i].limit); learn_bit(tr[i], bit, (uint32_t)o->trustlimit);
                *hh[i] = (uint8_t)(*hh[i] << 1 | bit);
                int v = *ff[i]; v += bit ? (65535 - v) >> 2 : -(v >> 2); *ff[i] = (uint16_t)v;
            }
            node = node * 2 + bit; c0 = c0 * 2 + bit;
            if (b == 3) { for (int i = 0; i < S; i++) s[i].cur = find(&s[i], mix32(s[i].ctx, 0x100u + (uint32_t)node)); node = 1; }
        }
    }
    *second = cost;
    for (int i = 0; i < S; i++) { free(s[i].T); free(s[i].last); free(H[i]); free(F[i]); }
    for (int r = 0; r < R; r++) free(pl[r]);
    free(s); free(H); free(F); free(trust); free(w); free(x); free(g); free(used);
}
