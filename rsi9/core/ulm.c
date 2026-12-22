/* RSI-9: a learner for any stream of bytes, whose parts are small programs.
 *
 * The learner predicts the next bit of a stream and learns from it, one bit after another, from
 * nothing. It has *slots* and *selectors*, both given as programs in one language (below):
 *
 *   a slot      computes, before every byte, a context from the past bytes and from its own state;
 *               under that context it keeps adaptive bit probabilities (a table), and a small map,
 *               learned as well, from a table entry's state to how far it can be trusted;
 *   a selector  computes, before every byte, which set of mixing weights is used. Each selector has
 *               a mixer of its own: a logistic unit over the slots' outputs, trained on line. The
 *               prediction is the mean of the mixers' outputs in the logistic domain.
 *
 * No part sees anything but the past of the stream. Everything is reset at the start of a stream.
 *
 * The language: one character is one instruction of a stack machine on 32-bit unsigned numbers.
 *   0-9  push the digit                 b  pop k, push the byte k places before the last one
 *   p    push the position              s  push the program's own previous result (0 at the start)
 *   A    copy the top to the register   a  push the register (kept from byte to byte)
 *   + - * / % & | ^   arithmetic on two numbers (division by 0 gives 0)
 *   <    less than   =  equal           >  shift right (by the top, modulo 32)
 *   ~    absolute difference            m  minimum        x  maximum
 *   ?    pop c, y, x: push x if c is 0, else y
 *   :    duplicate the top
 *   h    replace the whole stack by its hash
 *   l    recall: replace the whole stack by the byte that followed the last time the stack was the same
 *   d    replace the whole stack by how long ago it was the same (0: never)
 *   r    pop k: set how fast this slot forgets (a slot) or how fast its mixer learns (a selector)
 * An instruction that finds too few numbers reads zeros; anything else is no instruction. The
 * program's result is the hash of the numbers left on the stack; its state "s" is the top one.
 * So every string is a program. The empty one gives one context for everything.
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef float v16 __attribute__((vector_size(64), aligned(64)));
typedef float v16u __attribute__((vector_size(64), aligned(4)));

#define MAXTOK 64
#define STACK 16
#define BUCKET_BITS 15                    /* 2^15 buckets of 64 bytes: one bucket a nibble of a slot */
#define LAST_BITS 15
#define SETS 256                          /* weight sets of a selector (times 8 bit positions) */
#define ST_MAX 2047

static int16_t STRETCH[4096];             /* ln(p / (1 - p)) * 256 */
#define SQN 4096
static float SQUASH[SQN + 1];             /* 1 / (1 + exp(-x)), x in [-12, 12] */
static float COST[SQN + 1];               /* log2(1 + exp(-x)): the cost of a 1 */
static uint32_t RECIP[1024];              /* 65536 / (n + 1.6) */
static int ready = 0;

void ulm_init(void) {
    if (ready) return;
    for (int i = 0; i < 4096; i++) {
        double p = (i + 0.5) / 4096.0, s = log(p / (1.0 - p)) * 256.0;
        long r = lround(s);
        STRETCH[i] = (int16_t)(r > ST_MAX ? ST_MAX : r < -ST_MAX ? -ST_MAX : r);
    }
    for (int i = 0; i <= SQN; i++) {
        double x = -12.0 + 24.0 * i / SQN;
        SQUASH[i] = (float)(1.0 / (1.0 + exp(-x)));
        COST[i] = (float)(log1p(exp(-x)) / log(2.0));
    }
    for (int n = 0; n < 1024; n++) RECIP[n] = (uint32_t)(65536.0 / (n + 1.6));
    ready = 1;
}

static inline uint32_t mix32(uint32_t a, uint32_t b) {
    uint32_t h = a * 0x9E3779B1u ^ (b + 0x7F4A7C15u) * 0x85EBCA6Bu;
    h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 13;
    return h;
}

/* ------------------------------------------------------------------ programs */

enum { NOP, D0, D1, D2, D3, D4, D5, D6, D7, D8, D9, BYTE, POS, SELF, REGW, REGR, ADD, SUB, MUL, DIV, MOD, AND, OR, XOR,
       LT, EQ, SHR, ADIFF, MIN, MAX, SEL, DUP, HASH, RECALL, DIST, RATE, NOPS };
static const char CODE[] = " 0123456789bpsAa+-*/%&|^<=>~mx?:hldr";

typedef struct { int n; uint8_t t[MAXTOK]; int mem; } Prog;       /* mem: uses the associative memory */

static void compile(const char *src, Prog *P) {
    P->n = 0; P->mem = 0;
    for (; *src && P->n < MAXTOK; src++) {
        const char *q = strchr(CODE + 1, *src);
        if (!q) continue;
        int op = (int)(q - CODE);
        if (op == RECALL || op == DIST) P->mem = 1;
        P->t[P->n++] = (uint8_t)op;
    }
}

typedef struct { uint32_t self, reg; int rate; } PState;
typedef struct { uint32_t key, when; } Last;

/* One run of a program before byte `pos` of a stream. `last` is the program's associative memory;
 * entries written before `base` belong to earlier streams. */
static inline uint32_t run(const Prog *P, PState *S, const uint8_t *buf, uint32_t pos, Last *last, uint32_t base) {
    uint32_t st[STACK + 1], v, w;
    int n = 0;
    S->rate = -1;
#define POP(x) do { x = n ? st[--n] : 0; } while (0)
#define PUSH(x) do { if (n < STACK) st[n++] = (x); } while (0)
#define BIN(e) do { POP(w); POP(v); PUSH(e); } while (0)
    for (int i = 0; i < P->n; i++) {
        int op = P->t[i];
        switch (op) {
        case D0: case D1: case D2: case D3: case D4: case D5: case D6: case D7: case D8: case D9: PUSH((uint32_t)(op - D0)); break;
        case BYTE: POP(v); PUSH(v < pos ? buf[pos - 1 - v] : 0); break;
        case POS: PUSH(pos); break;
        case SELF: PUSH(S->self); break;
        case REGW: S->reg = n ? st[n - 1] : 0; break;
        case REGR: PUSH(S->reg); break;
        case ADD: BIN(v + w); break;
        case SUB: BIN(v - w); break;
        case MUL: BIN(v * w); break;
        case DIV: BIN(w ? v / w : 0); break;
        case MOD: BIN(w ? v % w : 0); break;
        case AND: BIN(v & w); break;
        case OR: BIN(v | w); break;
        case XOR: BIN(v ^ w); break;
        case LT: BIN(v < w); break;
        case EQ: BIN(v == w); break;
        case SHR: BIN(v >> (w & 31)); break;
        case ADIFF: BIN(v > w ? v - w : w - v); break;
        case MIN: BIN(v < w ? v : w); break;
        case MAX: BIN(v > w ? v : w); break;
        case SEL: { uint32_t c; POP(c); POP(w); POP(v); PUSH(c ? w : v); break; }
        case DUP: v = n ? st[n - 1] : 0; PUSH(v); break;
        case HASH: case RECALL: case DIST: {
            uint32_t h = 0x3C6EF372u + (uint32_t)n;
            for (int j = 0; j < n; j++) h = mix32(h, st[j]);
            n = 0;
            if (op == HASH) { st[n++] = h; break; }
            h = mix32(h, (uint32_t)i);
            Last *e = &last[h >> (32 - LAST_BITS)];
            uint32_t seen = (e->key == h && e->when > base) ? e->when - base : 0;   /* 1 + the position it was seen at */
            e->key = h; e->when = base + pos + 1;
            if (op == RECALL) st[n++] = seen ? buf[seen - 1] : 0;
            else st[n++] = seen ? pos + 1 - seen : 0;
            break; }
        case RATE: POP(v); S->rate = (int)(v > 15 ? 15 : v); break;
        default: break;
        }
    }
    S->self = n ? st[n - 1] : 0;
    uint32_t h = 0x1B873593u + (uint32_t)n;
    for (int j = 0; j < n; j++) h = mix32(h, st[j]);
    return h;
}

/* ------------------------------------------------------------------ a slot */

/* A bucket holds the 15 bit contexts of one nibble; entry 0 holds the check of its context. An
 * entry: probability of a 1 in the high 22 bits, number of times seen in the low 10. */
typedef struct { uint32_t e[16]; } Bucket;
#define HALF (1u << 31)

static inline void learn_bit(uint32_t *e, int bit, uint32_t limit) {
    uint32_t v = *e, n = v & 1023, p = v >> 10;
    if (bit) p += (uint32_t)(((uint64_t)((1u << 22) - 1 - p) * RECIP[n]) >> 16);
    else p -= (uint32_t)(((uint64_t)p * RECIP[n]) >> 16);
    if (n < limit) n++;
    *e = p << 10 | n;
}

static inline int count_class(uint32_t n) {     /* 0, 1, 2, 3, 4-5, 6-9, 10-24, 25- */
    return n < 4 ? (int)n : n < 6 ? 4 : n < 10 ? 5 : n < 25 ? 6 : 7;
}

typedef struct {
    Prog P;
    PState S;
    Last *last;
    Bucket *T;
    uint32_t trust[8][33];                /* state of an entry -> probability (p22 n10) */
    uint32_t base, stamp;
    uint32_t limit, ctx;
    Bucket *cur;
} Slot;

static void slot_reset(Slot *s, uint32_t stamp, uint32_t base) {
    s->S.self = s->S.reg = 0;
    s->stamp = stamp; s->base = base;
    for (int i = 0; i < 8; i++)
        for (int j = 0; j < 33; j++) {
            double x = (j - 16) / 2.0;                    /* starts as the entry's own probability */
            s->trust[i][j] = ((uint32_t)(4194303.0 / (1.0 + exp(-x))) << 10) | 6;
        }
}

static inline Bucket *find(Slot *s, uint32_t h) {
    uint32_t chk = (h ^ s->stamp) | 1u;
    uint32_t i = (h * 0x9E3779B1u) >> (32 - BUCKET_BITS);
    Bucket *b = &s->T[i];
    if (b->e[0] == chk) return b;
    Bucket *c = &s->T[i ^ 1];
    if (c->e[0] == chk) return c;
    /* take the emptier or older of the two */
    Bucket *r = b;
    r->e[0] = chk;
    for (int k = 1; k < 16; k++) r->e[k] = HALF;
    return r;
}

static const uint16_t LIMIT[16] = {2, 4, 8, 16, 30, 60, 127, 255, 400, 600, 800, 1000, 1023, 1023, 1023, 1023};

static inline void slot_byte(Slot *s, const uint8_t *buf, uint32_t pos) {
    s->ctx = run(&s->P, &s->S, buf, pos, s->last, s->base);
    s->limit = LIMIT[s->S.rate < 0 ? 7 : s->S.rate];
    s->cur = find(s, mix32(s->ctx, 1));
}

/* the slot's output for the coming bit; node: 1..15 within the nibble */
static inline int slot_out(Slot *s, int node, uint32_t **entry, uint32_t **trust) {
    uint32_t *e = &s->cur->e[node];
    int x = STRETCH[*e >> 20];
    int j = (x + 2048 + 64) >> 7;                        /* 0..32 */
    uint32_t *t = &s->trust[count_class(*e & 1023)][j];
    *entry = e; *trust = t;
    return STRETCH[*t >> 20];
}

/* ------------------------------------------------------------------ columns: what a program outputs on a batch of streams */

typedef struct { Bucket *T; Last *last; uint32_t stamp, base; } Scratch;

Scratch *ulm_scratch_new(void) {
    ulm_init();
    Scratch *c = malloc(sizeof *c);
    c->T = aligned_alloc(64, sizeof(Bucket) << BUCKET_BITS);
    memset(c->T, 0, sizeof(Bucket) << BUCKET_BITS);
    c->last = calloc((size_t)1 << LAST_BITS, sizeof(Last));
    c->stamp = 0; c->base = 1;
    return c;
}
void ulm_scratch_free(Scratch *c) { free(c->T); free(c->last); free(c); }

static inline uint32_t next_stamp(Scratch *c) {
    c->stamp += 0x9E3779B2u;
    return c->stamp & ~1u;
}

/* out: one number a bit (eight a byte), the slot's opinion ln(p/(1-p))*256 */
void ulm_slot(Scratch *c, const char *src, const uint8_t *data, const int *len, int streams, int16_t *out) {
    Slot s;
    compile(src, &s.P);
    s.T = c->T; s.last = c->last;
    for (int k = 0; k < streams; k++) {
        slot_reset(&s, next_stamp(c), c->base);
        for (int pos = 0; pos < len[k]; pos++) {
            slot_byte(&s, data, (uint32_t)pos);
            int byte = data[pos], node = 1;
            for (int b = 7; b >= 0; b--) {
                uint32_t *e, *t;
                *out++ = (int16_t)slot_out(&s, node, &e, &t);
                int bit = byte >> b & 1;
                learn_bit(e, bit, s.limit);
                learn_bit(t, bit, 255);
                node = node * 2 + bit;
                if (b == 4) { s.cur = find(&s, mix32(s.ctx, 0x100u + (uint32_t)node)); node = 1; }
            }
        }
        c->base += (uint32_t)len[k] + 2;
        if (c->base > 0xF0000000u) { memset(c->last, 0, sizeof(Last) << LAST_BITS); c->base = 1; }
        data += len[k];
    }
}

/* out: one weight-set number and one learning-rate class a byte */
void ulm_selector(Scratch *c, const char *src, const uint8_t *data, const int *len, int streams, uint8_t *set, int8_t *rate) {
    Prog P; PState S;
    compile(src, &P);
    for (int k = 0; k < streams; k++) {
        S.self = S.reg = 0;
        for (int pos = 0; pos < len[k]; pos++) {
            uint32_t h = P.n ? run(&P, &S, data, (uint32_t)pos, c->last, c->base) : 0;
            *set++ = (uint8_t)(h >> 24);
            *rate++ = (int8_t)(P.n ? S.rate : -1);
        }
        c->base += (uint32_t)len[k] + 2;
        if (c->base > 0xF0000000u) { memset(c->last, 0, sizeof(Last) << LAST_BITS); c->base = 1; }
        data += len[k];
    }
}

/* ------------------------------------------------------------------ what a program means */

typedef struct { uint32_t key, stamp, label; } Seen;
#define SEEN_BITS 16

/* A number that is the same for two programs that divide the sample into contexts in the same way
 * (whatever the contexts are called) and forget at the same rates: contexts are numbered in the
 * order of their first appearance in a stream. Two such programs are the same slot. */
uint64_t ulm_meaning(Scratch *c, const char *src, const uint8_t *data, const int *len, int streams) {
    static __thread Seen *T = NULL;
    static __thread uint32_t stamp = 0;
    if (!T) T = calloc((size_t)1 << SEEN_BITS, sizeof(Seen));
    Prog P; PState S;
    compile(src, &P);
    uint64_t f = 0xCBF29CE484222325ull;
    for (int k = 0; k < streams; k++) {
        uint32_t next = 0;
        S.self = S.reg = 0;
        stamp++;
        for (int pos = 0; pos < len[k]; pos++) {
            uint32_t h = run(&P, &S, data, (uint32_t)pos, c->last, c->base), i = (h * 0x9E3779B1u) >> (32 - SEEN_BITS);
            while (T[i].stamp == stamp && T[i].key != h) i = (i + 1) & ((1u << SEEN_BITS) - 1);
            if (T[i].stamp != stamp) { T[i].stamp = stamp; T[i].key = h; T[i].label = next++; }
            f = (f ^ (T[i].label * 17u + (uint32_t)(S.rate + 1))) * 0x100000001B3ull;
            f ^= f >> 29;
        }
        c->base += (uint32_t)len[k] + 2;
        if (c->base > 0xF0000000u) { memset(c->last, 0, sizeof(Last) << LAST_BITS); c->base = 1; }
        data += len[k];
    }
    return f;
}

/* The shortest program found by deleting instructions that means the same on the sample. */
void ulm_shorten(Scratch *c, const char *src, const uint8_t *data, const int *len, int streams, char *out) {
    char q[MAXTOK + 1], t[MAXTOK + 1];
    int n = 0;
    for (; *src && n < MAXTOK; src++) if (strchr(CODE + 1, *src)) q[n++] = *src;
    q[n] = 0;
    uint64_t want = ulm_meaning(c, q, data, len, streams);
    for (int again = 1; again;) {
        again = 0;
        for (int w = 4; w; w >>= 1)
            for (int i = 0; i + w <= n;) {
                memcpy(t, q, (size_t)i); memcpy(t + i, q + i + w, (size_t)(n - i - w)); t[n - w] = 0;
                if (ulm_meaning(c, t, data, len, streams) == want) { memcpy(q, t, (size_t)(n - w + 1)); n -= w; again = 1; }
                else i++;
            }
    }
    memcpy(out, q, (size_t)n + 1);
}

/* ------------------------------------------------------------------ mixing */

static inline float hsum(v16 a) {
    float s0 = (a[0] + a[8]) + (a[4] + a[12]), s1 = (a[1] + a[9]) + (a[5] + a[13]);
    float s2 = (a[2] + a[10]) + (a[6] + a[14]), s3 = (a[3] + a[11]) + (a[7] + a[15]);
    return (s0 + s2) + (s1 + s3);
}
static inline int sqi(float x) {
    x = x > 11.99f ? 11.99f : x < -11.99f ? -11.99f : x;
    return (int)((x + 12.0f) * (SQN / 24.0f) + 0.5f);
}

typedef struct { v16 w[SETS * 8]; uint32_t used[SETS]; uint32_t now; } Weights;

typedef struct { Weights *W; int n; } Mixers;

void *ulm_mixers_new(int n) {
    ulm_init();
    Mixers *m = malloc(sizeof *m);
    m->n = n;
    m->W = aligned_alloc(64, sizeof(Weights) * (size_t)n);
    memset(m->W, 0, sizeof(Weights) * (size_t)n);
    return m;
}
void ulm_mixers_free(void *p) { Mixers *m = p; free(m->W); free(m); }

/* X: 16 numbers a bit, the outputs of up to 16 slots (columns not in `mask` are ignored); `extra`, if
 * given, is a further column put at place `at`. set[r], rate[r]: a selector's outputs, one a byte.
 * bits: the code length of each stream, in bits. error, room (or NULL): for every bit, the bit minus
 * the prediction q, and q (1 - q): what ulm_resonance listens to. */
void ulm_mix(void *mix, const int16_t *X, uint32_t mask, const int16_t *extra, int at, const uint8_t *const *set,
             const int8_t *const *rate, int R, const uint8_t *data, const int *len, int streams, float w0, float lr,
             double *bits, float *error, float *room) {
    Mixers *M = mix;
    v16 use, init;
    int inputs = 0;
    for (int i = 0; i < 16; i++) { use[i] = (mask >> i & 1) ? 1.0f / 256 : 0.0f; inputs += mask >> i & 1; }
    if (extra) { if (use[at] == 0.0f) inputs++; use[at] = 1.0f / 256; }
    for (int i = 0; i < 16; i++) init[i] = w0;
    const float each = 1.0f / R;
    size_t t = 0, B = 0;
    static const float RATE_OF[16] = {0.0f, .0625f, .125f, .25f, .5f, 1.f, 1.5f, 2.f, 3.f, 4.f, 6.f, 8.f, 12.f, 16.f, 24.f, 32.f};
    for (int k = 0; k < streams; k++) {
        double total = 0;
        for (int r = 0; r < R; r++) M->W[r].now++;
        for (int pos = 0; pos < len[k]; pos++, B++) {
            v16 *w[8];
            float eta[8];
            for (int r = 0; r < R; r++) {
                Weights *W = &M->W[r];
                int q = set[r][B];
                w[r] = &W->w[q * 8];
                if (W->used[q] != W->now) { W->used[q] = W->now; for (int j = 0; j < 8; j++) w[r][j] = init; }
                int c = rate[r][B];
                eta[r] = lr * (c < 0 ? 1.0f : RATE_OF[c]);
            }
            int byte = data[B];
            for (int b = 0; b < 8; b++, t++) {
                typedef int16_t s16 __attribute__((vector_size(32), aligned(2)));
                typedef int32_t s32 __attribute__((vector_size(64)));
                v16 x = __builtin_convertvector(__builtin_convertvector(*(const s16 *)(X + 16 * t), s32), v16);
                if (extra) x[at] = (float)extra[t];
                x *= use;
                float bit = (float)(byte >> (7 - b) & 1), y = 0;
                for (int r = 0; r < R; r++) {
                    float d = hsum(w[r][b] * x);
                    float err = (bit - SQUASH[sqi(d)]) * eta[r];
                    y += d;
                    w[r][b] += err * x;
                }
                y *= each;
                total += COST[bit > 0 ? sqi(y) : SQN - sqi(y)];
                if (error) { float q = SQUASH[sqi(y)]; error[t] = bit - q; room[t] = q * (1.0f - q); }
            }
        }
        bits[k] = total;
    }
    (void)inputs;
}

/* ------------------------------------------------------------------ a whole learner, run symbol by symbol */

/* The same computation as ulm_slot + ulm_selector + ulm_mix on one stream, with all parts in
 * memory at once, so that after reading a text the learner can be asked how likely a continuation
 * is, or to write one. While it is asked nothing is learned: every write is undone. */
typedef struct {
    int S, R;
    Slot slot[16];
    Prog sel[8]; PState selS[8]; Last *selLast[8];
    Weights *W;
    v16 use, init;
    float lr;
    uint8_t *buf; uint32_t pos, cap;
} Learner;

void *ulm_learner_new(const char *const *slots, int S, const char *const *sels, int R, float w0, float lr, int cap) {
    ulm_init();
    Learner *L = aligned_alloc(64, (sizeof(Learner) + 63) / 64 * 64);
    memset(L, 0, sizeof *L);
    L->S = S; L->R = R; L->lr = lr; L->cap = (uint32_t)cap;
    for (int i = 0; i < 16; i++) { L->use[i] = i < S ? 1.0f / 256 : 0.0f; L->init[i] = w0; }
    for (int i = 0; i < S; i++) {
        compile(slots[i], &L->slot[i].P);
        L->slot[i].T = aligned_alloc(64, sizeof(Bucket) << BUCKET_BITS);
        memset(L->slot[i].T, 0, sizeof(Bucket) << BUCKET_BITS);
        L->slot[i].last = L->slot[i].P.mem ? calloc((size_t)1 << LAST_BITS, sizeof(Last)) : NULL;
        slot_reset(&L->slot[i], 0x9E3779B2u, 1);
    }
    for (int r = 0; r < R; r++) {
        compile(sels[r], &L->sel[r]);
        L->selLast[r] = L->sel[r].mem ? calloc((size_t)1 << LAST_BITS, sizeof(Last)) : NULL;
    }
    L->W = aligned_alloc(64, sizeof(Weights) * (size_t)R);
    memset(L->W, 0, sizeof(Weights) * (size_t)R);
    for (int r = 0; r < R; r++) L->W[r].now = 1;
    L->buf = malloc((size_t)cap + 64);
    return L;
}
/* A second learner in the same state. */
void *ulm_learner_copy(const void *p) {
    const Learner *L = p;
    Learner *C = aligned_alloc(64, (sizeof(Learner) + 63) / 64 * 64);
    memcpy(C, L, sizeof *C);
    const size_t last = sizeof(Last) << LAST_BITS;
    for (int i = 0; i < L->S; i++) {
        C->slot[i].T = aligned_alloc(64, sizeof(Bucket) << BUCKET_BITS);
        memcpy(C->slot[i].T, L->slot[i].T, sizeof(Bucket) << BUCKET_BITS);
        if (L->slot[i].last) { C->slot[i].last = malloc(last); memcpy(C->slot[i].last, L->slot[i].last, last); }
    }
    for (int r = 0; r < L->R; r++)
        if (L->selLast[r]) { C->selLast[r] = malloc(last); memcpy(C->selLast[r], L->selLast[r], last); }
    C->W = aligned_alloc(64, sizeof(Weights) * (size_t)L->R);
    memcpy(C->W, L->W, sizeof(Weights) * (size_t)L->R);
    C->buf = malloc((size_t)L->cap + 64);
    memcpy(C->buf, L->buf, L->pos);
    return C;
}
void ulm_learner_free(void *p) {
    Learner *L = p;
    for (int i = 0; i < L->S; i++) { free(L->slot[i].T); free(L->slot[i].last); }
    for (int r = 0; r < L->R; r++) free(L->selLast[r]);
    free(L->W); free(L->buf); free(L);
}

static const float RATES[16] = {0.0f, .0625f, .125f, .25f, .5f, 1.f, 1.5f, 2.f, 3.f, 4.f, 6.f, 8.f, 12.f, 16.f, 24.f, 32.f};
static const Bucket EMPTY = {{0, HALF, HALF, HALF, HALF, HALF, HALF, HALF, HALF, HALF, HALF, HALF, HALF, HALF, HALF, HALF}};

static const Bucket *look(const Slot *s, uint32_t h) {            /* find() without writing */
    uint32_t chk = (h ^ s->stamp) | 1u, i = (h * 0x9E3779B1u) >> (32 - BUCKET_BITS);
    if (s->T[i].e[0] == chk) return &s->T[i];
    if (s->T[i ^ 1].e[0] == chk) return &s->T[i ^ 1];
    return &EMPTY;
}

/* Read `n` bytes, learning. Returns the code length in bits. */
double ulm_read(void *p, const uint8_t *text, int n) {
    Learner *L = p;
    double total = 0;
    for (int q = 0; q < n && L->pos < L->cap; q++) {
        for (int i = 0; i < L->S; i++) slot_byte(&L->slot[i], L->buf, L->pos);
        v16 *w[8]; float eta[8];
        for (int r = 0; r < L->R; r++) {
            uint32_t h = L->sel[r].n ? run(&L->sel[r], &L->selS[r], L->buf, L->pos, L->selLast[r], 1) : 0;
            int c = L->sel[r].n ? L->selS[r].rate : -1, set = (int)(h >> 24);
            Weights *W = &L->W[r];
            w[r] = &W->w[set * 8];
            if (W->used[set] != 1) { W->used[set] = 1; for (int j = 0; j < 8; j++) w[r][j] = L->init; }
            eta[r] = L->lr * (c < 0 ? 1.0f : RATES[c]);
        }
        int byte = text[q], node = 1;
        for (int b = 0; b < 8; b++) {
            uint32_t *e[16], *t[16];
            v16 x = {0};
            for (int i = 0; i < L->S; i++) x[i] = (float)slot_out(&L->slot[i], node, &e[i], &t[i]);
            x *= L->use;
            int bit = byte >> (7 - b) & 1;
            float y = 0;
            for (int r = 0; r < L->R; r++) {
                float d = hsum(w[r][b] * x), err = ((float)bit - SQUASH[sqi(d)]) * eta[r];
                y += d;
                w[r][b] += err * x;
            }
            y *= 1.0f / L->R;
            total += COST[bit ? sqi(y) : SQN - sqi(y)];
            for (int i = 0; i < L->S; i++) { learn_bit(e[i], bit, L->slot[i].limit); learn_bit(t[i], bit, 255); }
            node = node * 2 + bit;
            if (b == 3) {
                for (int i = 0; i < L->S; i++) L->slot[i].cur = find(&L->slot[i], mix32(L->slot[i].ctx, 0x100u + (uint32_t)node));
                node = 1;
            }
        }
        L->buf[L->pos++] = (uint8_t)byte;
    }
    return total;
}

typedef struct { Last *at; Last old; } Undo;
typedef struct { PState s[24]; uint32_t pos; Undo log[4096]; int n; } Hold;

/* the associative memories write inside run(); their old contents are noted before every run */
static void note(Hold *H, const Prog *P, const PState *S, const uint8_t *buf, uint32_t pos, Last *last, uint32_t base) {
    if (!P->mem) return;
    /* a dry run that finds which entries the program will touch */
    PState t = *S;
    uint32_t st[STACK + 1], v, w; int n = 0;
    (void)base;
    for (int i = 0; i < P->n; i++) {
        int op = P->t[i];
        if (op == RECALL || op == DIST) {
            uint32_t h = 0x3C6EF372u + (uint32_t)n;
            for (int j = 0; j < n; j++) h = mix32(h, st[j]);
            h = mix32(h, (uint32_t)i);
            Last *e = &last[h >> (32 - LAST_BITS)];
            if (H->n < 4096) { H->log[H->n].at = e; H->log[H->n++].old = *e; }
        }
        /* replay the instruction with the real interpreter on a one-instruction program */
        switch (op) {
        case D0: case D1: case D2: case D3: case D4: case D5: case D6: case D7: case D8: case D9: PUSH((uint32_t)(op - D0)); break;
        case BYTE: POP(v); PUSH(v < pos ? buf[pos - 1 - v] : 0); break;
        case POS: PUSH(pos); break;
        case SELF: PUSH(t.self); break;
        case REGW: t.reg = n ? st[n - 1] : 0; break;
        case REGR: PUSH(t.reg); break;
        case ADD: BIN(v + w); break;
        case SUB: BIN(v - w); break;
        case MUL: BIN(v * w); break;
        case DIV: BIN(w ? v / w : 0); break;
        case MOD: BIN(w ? v % w : 0); break;
        case AND: BIN(v & w); break;
        case OR: BIN(v | w); break;
        case XOR: BIN(v ^ w); break;
        case LT: BIN(v < w); break;
        case EQ: BIN(v == w); break;
        case SHR: BIN(v >> (w & 31)); break;
        case ADIFF: BIN(v > w ? v - w : w - v); break;
        case MIN: BIN(v < w ? v : w); break;
        case MAX: BIN(v > w ? v : w); break;
        case SEL: { uint32_t c; POP(c); POP(w); POP(v); PUSH(c ? w : v); break; }
        case DUP: v = n ? st[n - 1] : 0; PUSH(v); break;
        case HASH: case RECALL: case DIST: {
            uint32_t h = 0x3C6EF372u + (uint32_t)n;
            for (int j = 0; j < n; j++) h = mix32(h, st[j]);
            n = 0;
            if (op == HASH) { st[n++] = h; break; }
            h = mix32(h, (uint32_t)i);
            Last *e = &last[h >> (32 - LAST_BITS)];
            uint32_t seen = (e->key == h && e->when > base) ? e->when - base : 0;
            if (op == RECALL) st[n++] = seen ? buf[seen - 1] : 0;
            else st[n++] = seen ? pos + 1 - seen : 0;
            break; }
        case RATE: POP(v); break;
        default: break;
        }
    }
}

static void hold(Learner *L, Hold *H) {
    H->n = 0; H->pos = L->pos;
    for (int i = 0; i < L->S; i++) H->s[i] = L->slot[i].S;
    for (int r = 0; r < L->R; r++) H->s[16 + r] = L->selS[r];
}
static void back(Learner *L, Hold *H) {
    while (H->n) { H->n--; *H->log[H->n].at = H->log[H->n].old; }
    L->pos = H->pos;
    for (int i = 0; i < L->S; i++) L->slot[i].S = H->s[i];
    for (int r = 0; r < L->R; r++) L->selS[r] = H->s[16 + r];
}

typedef struct { uint32_t ctx[16]; v16 *w[8]; uint32_t *trust[16]; } Ahead;

static void ahead_byte(Learner *L, Hold *H, Ahead *A) {
    for (int i = 0; i < L->S; i++) {
        Slot *s = &L->slot[i];
        note(H, &s->P, &s->S, L->buf, L->pos, s->last, s->base);
        A->ctx[i] = run(&s->P, &s->S, L->buf, L->pos, s->last, s->base);
    }
    for (int r = 0; r < L->R; r++) {
        note(H, &L->sel[r], &L->selS[r], L->buf, L->pos, L->selLast[r], 1);
        uint32_t h = L->sel[r].n ? run(&L->sel[r], &L->selS[r], L->buf, L->pos, L->selLast[r], 1) : 0;
        int set = (int)(h >> 24);
        A->w[r] = L->W[r].used[set] == 1 ? &L->W[r].w[set * 8] : NULL;
    }
}

static inline float ahead_bit(Learner *L, Ahead *A, const Bucket *const *B, int b, int node) {
    v16 x = {0};
    for (int i = 0; i < L->S; i++) {
        uint32_t e = B[i]->e[node];
        int s = STRETCH[e >> 20], j = (s + 2048 + 64) >> 7;
        x[i] = (float)STRETCH[L->slot[i].trust[count_class(e & 1023)][j] >> 20];
    }
    x *= L->use;
    float y = 0;
    for (int r = 0; r < L->R; r++) y += hsum((A->w[r] ? A->w[r][b] : L->init) * x);
    return y * (1.0f / L->R);
}

static inline uint64_t rnd(uint64_t *s) {                          /* splitmix64 */
    uint64_t z = (*s += 0x9E3779B97F4A7C15ull);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}

/* The code length of `text` as a continuation of what was read, nothing being learned from it. */
double ulm_ask(void *p, const uint8_t *text, int n) {
    Learner *L = p;
    static __thread Hold H;
    hold(L, &H);
    double total = 0;
    for (int q = 0; q < n && L->pos < L->cap; q++) {
        Ahead A; const Bucket *B[16];
        ahead_byte(L, &H, &A);
        int node = 1;
        for (int b = 0; b < 8; b++) {
            if (b == 0) for (int i = 0; i < L->S; i++) B[i] = look(&L->slot[i], mix32(A.ctx[i], 1));
            if (b == 4) { for (int i = 0; i < L->S; i++) B[i] = look(&L->slot[i], mix32(A.ctx[i], 0x100u + (uint32_t)node)); node = 1; }
            float y = ahead_bit(L, &A, B, b, node);
            int bit = text[q] >> (7 - b) & 1;
            total += COST[bit ? sqi(y) : SQN - sqi(y)];
            node = node * 2 + bit;
        }
        L->buf[L->pos++] = text[q];
    }
    back(L, &H);
    return total;
}

/* Write `lines` continuations of what was read, each up to a newline or `most` characters. Only
 * characters in `allowed` (a 256-entry table) and the newline can be written: the learner's own
 * distribution, conditioned on that. out: `lines` rows of `most` + 1 bytes, zero-terminated. */
void ulm_write_from(void *p, const char *start, int given, int lines, int most, const uint8_t *allowed, float temperature,
                    uint64_t seed, char *out) {
    Learner *L = p;
    static __thread Hold H;
    for (int k = 0; k < lines; k++) {
        uint64_t s = seed + 0xD1342543DE82EF95ull * (uint64_t)(k + 1);
        char *row = out + (size_t)k * (size_t)(most + 1);
        memset(row, 0, (size_t)most + 1);
        hold(L, &H);
        for (int q = 0; q < given && L->pos < L->cap; q++) {            /* the line begins with `start` */
            Ahead A;
            ahead_byte(L, &H, &A);
            L->buf[L->pos++] = (uint8_t)start[q];
        }
        for (int q = 0; q < most && L->pos < L->cap; q++) {
            Ahead A; const Bucket *B0[16], *B1[16];
            ahead_byte(L, &H, &A);
            for (int i = 0; i < L->S; i++) B0[i] = look(&L->slot[i], mix32(A.ctx[i], 1));
            int c = '\n';
            for (int tries = 0; tries < 200; tries++) {
                int node = 1, byte = 0;
                for (int b = 0; b < 8; b++) {
                    if (b == 4) { for (int i = 0; i < L->S; i++) B1[i] = look(&L->slot[i], mix32(A.ctx[i], 0x100u + (uint32_t)node)); node = 1; }
                    float y = ahead_bit(L, &A, b < 4 ? B0 : B1, b, node) / temperature;
                    int bit = (float)(rnd(&s) >> 40) * (1.0f / 16777216.0f) < SQUASH[sqi(y)];
                    byte = byte * 2 + bit; node = node * 2 + bit;
                }
                if (byte == '\n' || allowed[byte]) { c = byte; break; }
            }
            if (c == '\n') break;
            row[q] = (char)c;
            L->buf[L->pos++] = (uint8_t)c;
        }
        back(L, &H);
    }
}

void ulm_write(void *p, int lines, int most, const uint8_t *allowed, float temperature, uint64_t seed, char *out) {
    ulm_write_from(p, "", 0, lines, most, allowed, temperature, seed, out);
}

/* ------------------------------------------------------------------ resonance */

/* How strongly a slot's opinions answer the error of a learner it is not part of. The learner's
 * error on every bit is broadcast; the slot's opinions x on the same bits are its answer. If the
 * slot were heard with a small weight w (one a bit position), the code length would fall by
 * w sum(e x) - w^2 / 2 sum(q (1 - q) x^2); the best w gives sum(e x)^2 / (2 sum(q (1 - q) x^2)).
 * out: these bits for every stream, summed over the bit positions, of the first `use` bytes heard. */
void ulm_resonance(Scratch *c, const char *src, const uint8_t *data, const int *len, int streams, int use,
                   const float *error, const float *room, double *out) {
    Slot s;
    compile(src, &s.P);
    s.T = c->T; s.last = c->last;
    size_t t0 = 0;
    for (int k = 0; k < streams; k++) {
        slot_reset(&s, next_stamp(c), c->base);
        int n = len[k] < use ? len[k] : use;
        float ex[8] = {0}, xx[8] = {0};
        for (int pos = 0; pos < n; pos++) {
            slot_byte(&s, data, (uint32_t)pos);
            int byte = data[pos], node = 1;
            const float *e = error + t0 + 8 * (size_t)pos, *q = room + t0 + 8 * (size_t)pos;
            for (int b = 7; b >= 0; b--) {
                uint32_t *en, *tr;
                float x = (float)slot_out(&s, node, &en, &tr) * (1.0f / 256);
                ex[b] += e[7 - b] * x; xx[b] += q[7 - b] * x * x;
                int bit = byte >> b & 1;
                learn_bit(en, bit, s.limit);
                learn_bit(tr, bit, 255);
                node = node * 2 + bit;
                if (b == 4) { s.cur = find(&s, mix32(s.ctx, 0x100u + (uint32_t)node)); node = 1; }
            }
        }
        double total = 0;
        for (int b = 0; b < 8; b++) total += (double)ex[b] * ex[b] / (2.0 * xx[b] + 1e-3);
        out[k] = total * 1.4426950408889634;
        c->base += (uint32_t)len[k] + 2;
        if (c->base > 0xF0000000u) { memset(c->last, 0, sizeof(Last) << LAST_BITS); c->base = 1; }
        data += len[k]; t0 += 8 * (size_t)len[k];
    }
}
