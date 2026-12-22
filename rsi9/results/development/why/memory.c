/* Development only: does knowledge kept from earlier streams help on a kind never met? A learner's slots run twice:
 * a fresh bank that starts empty at the stream (as in RSI-9), and a memory bank of the same programs that has first read a
 * primer and goes on learning (mode 1) or stays as it was (mode 2). One mixer weighs both banks. Mode 0: fresh bank only. */
#include "../../../core/ulm.c"

static inline float sqf(float x) { x = x > 11.99f ? 11.99f : x < -11.99f ? -11.99f : x; return 1.0f / (1.0f + expf(-x)); }

static Slot *bank(const char *const *slots, int S) {
    Slot *s = aligned_alloc(64, sizeof(Slot) * (size_t)S);
    for (int i = 0; i < S; i++) {
        memset(&s[i], 0, sizeof(Slot)); compile(slots[i], &s[i].P);
        s[i].T = aligned_alloc(64, sizeof(Bucket) << BUCKET_BITS); memset(s[i].T, 0, sizeof(Bucket) << BUCKET_BITS);
        s[i].last = calloc((size_t)1 << LAST_BITS, sizeof(Last)); slot_reset(&s[i], 0x9E3779B2u, 1);
    }
    return s;
}
static void unbank(Slot *s, int S) { for (int i = 0; i < S; i++) { free(s[i].T); free(s[i].last); } free(s); }

/* buf: primer (plen bytes) then the stream (n bytes). Returns the bits of the stream's second half. */
double mem_eval(const char *const *slots, int S, const char *const *sels, int R, const uint8_t *buf, int plen, int n, int half, int mode, float wmem) {
    ulm_init();
    Slot *f = bank(slots, S), *m = mode ? bank(slots, S) : NULL;
    if (m) for (int pos = 0; pos < plen; pos++) {                         /* the memory bank reads the primer */
        for (int i = 0; i < S; i++) slot_byte(&m[i], buf, (uint32_t)pos);
        int byte = buf[pos], node = 1;
        for (int b = 0; b < 8; b++) {
            for (int i = 0; i < S; i++) { uint32_t *e, *t; slot_out(&m[i], node, &e, &t); int bit = byte >> (7 - b) & 1; learn_bit(e, bit, m[i].limit); learn_bit(t, bit, 255); }
            node = node * 2 + (byte >> (7 - b) & 1);
            if (b == 3) { for (int i = 0; i < S; i++) m[i].cur = find(&m[i], mix32(m[i].ctx, 0x100u + (uint32_t)node)); node = 1; }
        }
    }
    const uint8_t *d = buf + plen;
    Prog P[8]; PState PS[8]; Last *pl[8];
    memset(PS, 0, sizeof PS);
    for (int r = 0; r < R; r++) { compile(sels[r], &P[r]); pl[r] = calloc((size_t)1 << LAST_BITS, sizeof(Last)); }
    int N = S * (m ? 2 : 1), W = (N + 15) & ~15;
    float *w = aligned_alloc(64, sizeof(float) * (size_t)R * 256 * 8 * (size_t)W), x[128] __attribute__((aligned(64)));
    uint8_t *used = calloc((size_t)R * 256 * 8, 1);
    float w0 = 1.5f / (S + 1);
    for (size_t q = 0; q < (size_t)R * 256 * 8; q++) for (int i = 0; i < W; i++) w[q * W + i] = i < S ? w0 : i < N ? w0 * wmem : 0;
    memset(x, 0, sizeof x);
    double cost = 0;
    for (int pos = 0; pos < n; pos++) {
        if (pos == half) cost = 0;
        for (int i = 0; i < S; i++) { slot_byte(&f[i], d, (uint32_t)pos); if (m) slot_byte(&m[i], buf, (uint32_t)(plen + pos)); }
        int set[8]; float eta[8];
        for (int r = 0; r < R; r++) { uint32_t h = P[r].n ? run(&P[r], &PS[r], d, (uint32_t)pos, pl[r], 1) : 0; int c = P[r].n ? PS[r].rate : -1; set[r] = (int)(h >> 24); eta[r] = 0.01f * (c < 0 ? 1.0f : RATES[c]); }
        int byte = d[pos], node = 1;
        for (int b = 0; b < 8; b++) {
            uint32_t *e[64], *t[64];
            for (int i = 0; i < S; i++) { x[i] = (float)slot_out(&f[i], node, &e[i], &t[i]) / 256; if (m) x[S + i] = (float)slot_out(&m[i], node, &e[S + i], &t[S + i]) / 256; }
            int bit = byte >> (7 - b) & 1; float y[8], *ww[8], yy = 0;
            for (int r = 0; r < R; r++) {
                size_t q = ((size_t)r * 256 + (size_t)set[r]) * 8 + (size_t)b; ww[r] = w + q * (size_t)W; float a = 0;
                for (int i = 0; i < W; i++) a += ww[r][i] * x[i];
                y[r] = a > 11.99f ? 11.99f : a < -11.99f ? -11.99f : a; yy += y[r];
            }
            yy /= R; float p = sqf(yy); p = p < 1.0f / 65536 ? 1.0f / 65536 : p > 1 - 1.0f / 65536 ? 1 - 1.0f / 65536 : p;
            cost += -log2f(bit ? p : 1 - p);
            for (int r = 0; r < R; r++) { float err = ((float)bit - sqf(y[r])) * eta[r]; for (int i = 0; i < W; i++) ww[r][i] += err * x[i]; }
            for (int i = 0; i < N; i++) { Slot *s = i < S ? &f[i] : &m[i - S]; if (i >= S && mode == 2) continue; learn_bit(e[i], bit, s->limit); learn_bit(t[i], bit, 255); }
            node = node * 2 + bit;
            if (b == 3) { for (int i = 0; i < S; i++) { f[i].cur = find(&f[i], mix32(f[i].ctx, 0x100u + (uint32_t)node)); if (m) m[i].cur = find(&m[i], mix32(m[i].ctx, 0x100u + (uint32_t)node)); } node = 1; }
        }
    }
    unbank(f, S); if (m) unbank(m, S);
    for (int r = 0; r < R; r++) free(pl[r]);
    free(w); free(used);
    return cost;
}
