/* RSI-10: a learner for any stream of bytes, whose parts are small programs; RSI-9's core (rsi9/core/ulm.c, repaired)
 * with a frame the learner writes too: up to 63 slots and 8 selectors, and a third sort of part, the refiner, which
 * corrects the final prediction under a context its own program computes (see "mixing" below).
 *
 * From RSI-9:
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
#define PARTS 64                          /* room for 63 slots and one on trial */
typedef float vin __attribute__((vector_size(4 * PARTS), aligned(64)));      /* one number a slot */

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
typedef struct { uint32_t stamp; uint16_t p[33]; uint16_t pad; } Row;
static Row ROW0;                          /* a refiner's map that changes nothing */
static float NLOG[65537];                 /* -log2(i / 65536) */
static float LOGIT[65536];                /* ln(i / (65536 - i)) */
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
    for (int j = 0; j < 33; j++) ROW0.p[j] = (uint16_t)(65535.0 / (1.0 + exp(-(j - 16) / 2.0)));
    ROW0.stamp = 0xFFFFFFFFu;
    NLOG[0] = 16.0f;
    for (int i = 1; i <= 65536; i++) NLOG[i] = (float)(-log2(i / 65536.0));
    LOGIT[0] = -11.09f;
    for (int i = 1; i < 65536; i++) LOGIT[i] = (float)log(i / (65536.0 - i));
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

/* out: the context of a refiner before every byte: its program's result (0 for the empty program) */
void ulm_refiner(Scratch *c, const char *src, const uint8_t *data, const int *len, int streams, uint32_t *out) {
    Prog P; PState S;
    compile(src, &P);
    for (int k = 0; k < streams; k++) {
        S.self = S.reg = 0;
        for (int pos = 0; pos < len[k]; pos++) *out++ = P.n ? run(&P, &S, data, (uint32_t)pos, c->last, c->base) : 0;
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

/* A learner uses the first nc chunks of 16 lanes of its vectors, so a larger learner costs more to mix. With nc = 2
 * (up to 32 parts) every sum is formed in the same order as in RSI-9. */
static inline int chunks_of(int parts) { return parts < 1 ? 1 : (parts + 15) >> 4; }
static inline float dotn(const vin *a, const vin *b, int nc) {
    const v16 *x = (const v16 *)a, *y = (const v16 *)b;
    v16 s = x[0] * y[0];
    for (int c = 1; c < nc; c++) s += x[c] * y[c];
    return hsum(s);
}
static inline void addn(vin *w, float e, const vin *x, int nc) {
    v16 *a = (v16 *)w;
    const v16 *b = (const v16 *)x;
    for (int c = 0; c < nc; c++) a[c] += e * b[c];
}
typedef struct { vin w[SETS * 8]; uint32_t used[SETS]; uint32_t now; } Weights;

/* A refiner corrects the final prediction: an adaptive map from the mixer's logit to a probability, one map for
 * every context its program computes and every partial byte (33 points over -8 to 8). The final probability is the
 * mean of the mixer's and the refiners' (1/2 and 1/2). Rows are made anew in every stream, by a stamp. */
#define RBITS 16
#define REFINERS 4                        /* a learner's most */
#define TRIED 8                           /* the most refiners, and twice the most selectors, a batch can try at once */
typedef struct { Row *rows; uint32_t now; } Refiner;

static inline Row *row_of(Refiner *F, uint32_t h, int c0) {
    Row *r = &F->rows[mix32(h, (uint32_t)c0) >> (32 - RBITS)];
    if (r->stamp != F->now) { memcpy(r->p, ROW0.p, sizeof ROW0.p); r->stamp = F->now; }
    return r;
}
static inline const Row *row_seen(const Refiner *F, uint32_t h, int c0) {         /* without writing */
    const Row *r = &F->rows[mix32(h, (uint32_t)c0) >> (32 - RBITS)];
    return r->stamp == F->now ? r : &ROW0;
}
/* The final probability of a 1, in 16 bits, from what the mixer said and the refiners' rows. */
static inline int refined(float y, const Row *const *rw, int K, int *jj) {
    float z = (y > 7.999f ? 7.999f : y < -7.999f ? -7.999f : y) * 2.0f + 16.0f, s = 0;
    int j = (int)z;
    float fr = z - (float)j;
    for (int q = 0; q < K; q++) s += ((float)rw[q]->p[j] * (1.0f - fr) + (float)rw[q]->p[j + 1] * fr) * (1.0f / 65536);
    float p = 0.5f * SQUASH[sqi(y)] + 0.5f * s / (float)K;
    int p16 = (int)(p * 65536.0f + 0.5f);
    *jj = j;
    return p16 < 1 ? 1 : p16 > 65535 ? 65535 : p16;
}
static inline void refine_learn(Row *const *rw, int K, int j, int bit) {
    int target = bit ? 65535 : 0;
    for (int q = 0; q < K; q++) {
        int v = rw[q]->p[j];
        rw[q]->p[j] = (uint16_t)(v + ((target - v) >> 6));
        v = rw[q]->p[j + 1];
        rw[q]->p[j + 1] = (uint16_t)(v + ((target - v) >> 6));
    }
}

typedef struct { Weights *W; int n; Refiner F[TRIED]; } Mixers;

void *ulm_mixers_new(int n) {
    ulm_init();
    Mixers *m = malloc(sizeof *m);
    m->n = n;
    m->W = aligned_alloc(64, sizeof(Weights) * (size_t)n);
    memset(m->W, 0, sizeof(Weights) * (size_t)n);
    for (int q = 0; q < TRIED; q++) { m->F[q].rows = calloc((size_t)1 << RBITS, sizeof(Row)); m->F[q].now = 0; }
    return m;
}
void ulm_mixers_free(void *p) {
    Mixers *m = p;
    for (int q = 0; q < TRIED; q++) free(m->F[q].rows);
    free(m->W); free(m);
}

/* X: PARTS numbers a bit, the outputs of the slots (columns not in `mask` are ignored); `extra`, if given, is a
 * further column put at place `at`. set[r], rate[r]: a selector's outputs, one a byte; rctx[q]: a refiner's context,
 * one a byte. bits: the code length of each stream, in bits. error, room, said (or NULL): for every bit, the bit minus
 * the mixer's prediction q, q (1 - q), and the mixer's prediction before squashing: what ulm_council listens to. */
void ulm_mix(void *mix, const int16_t *X, uint64_t mask, const int16_t *extra, int at, const uint8_t *const *set,
             const int8_t *const *rate, int R, const uint32_t *const *rctx, int K, const uint8_t *data, const int *len, int streams,
             float w0, float lr, double *bits, float *error, float *room, float *said) {
    Mixers *M = mix;
    if (R > M->n || R > 2 * TRIED || K > TRIED) abort();             /* more than the mixers were made for */
    vin use, init, one;                                              /* one: the place of the further column */
    int parts = 0;
    for (int i = 0; i < PARTS; i++) {
        int trial = extra && i == at;
        use[i] = (mask >> i & 1ull) && !trial ? 1.0f / 256 : 0.0f;
        one[i] = trial ? 1.0f / 256 : 0.0f;
        init[i] = w0;
        if ((mask >> i & 1ull) || trial) parts = i + 1;
    }
    const int nc = chunks_of(parts);
    const float each = 1.0f / R;
    size_t t = 0, B = 0;
    static const float RATE_OF[16] = {0.0f, .0625f, .125f, .25f, .5f, 1.f, 1.5f, 2.f, 3.f, 4.f, 6.f, 8.f, 12.f, 16.f, 24.f, 32.f};
    typedef int16_t h16 __attribute__((vector_size(32), aligned(2)));
    typedef int32_t i16x __attribute__((vector_size(64)));
    for (int k = 0; k < streams; k++) {
        double total = 0;
        for (int r = 0; r < R; r++) M->W[r].now++;
        for (int q = 0; q < K; q++) M->F[q].now++;
        for (int pos = 0; pos < len[k]; pos++, B++) {
            vin *w[2 * TRIED];
            float eta[2 * TRIED];
            for (int r = 0; r < R; r++) {
                Weights *W = &M->W[r];
                int q = set[r][B];
                w[r] = &W->w[q * 8];
                if (W->used[q] != W->now) { W->used[q] = W->now; for (int j = 0; j < 8; j++) w[r][j] = init; }
                int c = rate[r][B];
                eta[r] = lr * (c < 0 ? 1.0f : RATE_OF[c]);
            }
            uint32_t hq[TRIED];
            for (int q = 0; q < K; q++) hq[q] = rctx[q][B];
            int byte = data[B], c0 = 1;
            for (int b = 0; b < 8; b++, t++) {
                vin x;
                v16 *xv = (v16 *)&x;
                const v16 *uv = (const v16 *)&use, *ov = (const v16 *)&one;
                for (int c = 0; c < nc; c++) {
                    xv[c] = __builtin_convertvector(__builtin_convertvector(*(const h16 *)(X + PARTS * t + 16 * c), i16x), v16) * uv[c];
                    if (extra) xv[c] += ov[c] * (float)extra[t];
                }
                float bit = (float)(byte >> (7 - b) & 1), y = 0;
                for (int r = 0; r < R; r++) {
                    float d = dotn(&w[r][b], &x, nc);
                    float err = (bit - SQUASH[sqi(d)]) * eta[r];
                    y += d;
                    addn(&w[r][b], err, &x, nc);
                }
                y *= each;
                if (K == 0) total += COST[bit > 0 ? sqi(y) : SQN - sqi(y)];
                else {
                    Row *rw[TRIED];
                    int j;
                    for (int q = 0; q < K; q++) rw[q] = row_of(&M->F[q], hq[q], c0);
                    int p16 = refined(y, (const Row *const *)rw, K, &j);
                    total += bit > 0 ? NLOG[p16] : NLOG[65536 - p16];
                    refine_learn(rw, K, j, bit > 0);
                }
                if (error) { float q = SQUASH[sqi(y)]; error[t] = bit - q; room[t] = q * (1.0f - q); said[t] = y; }
                c0 = c0 * 2 + (byte >> (7 - b) & 1);
            }
        }
        bits[k] = total;
    }
}

/* ------------------------------------------------------------------ a whole learner, run symbol by symbol */

/* The same computation as ulm_slot + ulm_selector + ulm_refiner + ulm_mix on one stream, with all parts in memory at
 * once, so that after reading a text the learner can be asked how likely a continuation is, or to write one. While it
 * is asked nothing is learned: every write is undone. */
typedef struct {
    int S, R, K, nc;
    Slot slot[PARTS];
    Prog sel[8]; PState selS[8]; Last *selLast[8];
    Prog ref[REFINERS]; PState refS[REFINERS]; Last *refLast[REFINERS]; Refiner F[REFINERS];
    Weights *W;
    vin use, init;
    float lr;
    uint8_t *buf; uint32_t pos, cap;
} Learner;

void *ulm_learner_new(const char *const *slots, int S, const char *const *sels, int R, const char *const *refs, int K, float w0, float lr, int cap) {
    ulm_init();
    Learner *L = aligned_alloc(64, (sizeof(Learner) + 63) / 64 * 64);
    memset(L, 0, sizeof *L);
    L->S = S; L->R = R; L->K = K; L->lr = lr; L->cap = (uint32_t)cap; L->nc = chunks_of(S);
    for (int i = 0; i < PARTS; i++) { L->use[i] = i < S ? 1.0f / 256 : 0.0f; L->init[i] = w0; }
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
    for (int q = 0; q < K; q++) {
        compile(refs[q], &L->ref[q]);
        L->refLast[q] = L->ref[q].mem ? calloc((size_t)1 << LAST_BITS, sizeof(Last)) : NULL;
        L->F[q].rows = calloc((size_t)1 << RBITS, sizeof(Row));
        L->F[q].now = 1;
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
    const size_t last = sizeof(Last) << LAST_BITS, rows = sizeof(Row) << RBITS;
    for (int i = 0; i < L->S; i++) {
        C->slot[i].T = aligned_alloc(64, sizeof(Bucket) << BUCKET_BITS);
        memcpy(C->slot[i].T, L->slot[i].T, sizeof(Bucket) << BUCKET_BITS);
        if (L->slot[i].last) { C->slot[i].last = malloc(last); memcpy(C->slot[i].last, L->slot[i].last, last); }
    }
    for (int r = 0; r < L->R; r++)
        if (L->selLast[r]) { C->selLast[r] = malloc(last); memcpy(C->selLast[r], L->selLast[r], last); }
    for (int q = 0; q < L->K; q++) {
        if (L->refLast[q]) { C->refLast[q] = malloc(last); memcpy(C->refLast[q], L->refLast[q], last); }
        C->F[q].rows = malloc(rows); memcpy(C->F[q].rows, L->F[q].rows, rows);
    }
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
    for (int q = 0; q < L->K; q++) { free(L->refLast[q]); free(L->F[q].rows); }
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
    const int nc = L->nc;
    for (int q = 0; q < n && L->pos < L->cap; q++) {
        for (int i = 0; i < L->S; i++) slot_byte(&L->slot[i], L->buf, L->pos);
        vin *w[8]; float eta[8];
        for (int r = 0; r < L->R; r++) {
            uint32_t h = L->sel[r].n ? run(&L->sel[r], &L->selS[r], L->buf, L->pos, L->selLast[r], 1) : 0;
            int c = L->sel[r].n ? L->selS[r].rate : -1, set = (int)(h >> 24);
            Weights *W = &L->W[r];
            w[r] = &W->w[set * 8];
            if (W->used[set] != 1) { W->used[set] = 1; for (int j = 0; j < 8; j++) w[r][j] = L->init; }
            eta[r] = L->lr * (c < 0 ? 1.0f : RATES[c]);
        }
        uint32_t hq[REFINERS];
        for (int k = 0; k < L->K; k++) hq[k] = L->ref[k].n ? run(&L->ref[k], &L->refS[k], L->buf, L->pos, L->refLast[k], 1) : 0;
        int byte = text[q], node = 1, c0 = 1;
        for (int b = 0; b < 8; b++) {
            uint32_t *e[PARTS], *t[PARTS];
            vin x = {0};
            for (int i = 0; i < L->S; i++) x[i] = (float)slot_out(&L->slot[i], node, &e[i], &t[i]);
            x *= L->use;
            int bit = byte >> (7 - b) & 1;
            float y = 0;
            for (int r = 0; r < L->R; r++) {
                float d = dotn(&w[r][b], &x, nc), err = ((float)bit - SQUASH[sqi(d)]) * eta[r];
                y += d;
                addn(&w[r][b], err, &x, nc);
            }
            y *= 1.0f / L->R;
            if (L->K == 0) total += COST[bit ? sqi(y) : SQN - sqi(y)];
            else {
                Row *rw[REFINERS];
                int j;
                for (int k = 0; k < L->K; k++) rw[k] = row_of(&L->F[k], hq[k], c0);
                int p16 = refined(y, (const Row *const *)rw, L->K, &j);
                total += bit ? NLOG[p16] : NLOG[65536 - p16];
                refine_learn(rw, L->K, j, bit);
            }
            for (int i = 0; i < L->S; i++) { learn_bit(e[i], bit, L->slot[i].limit); learn_bit(t[i], bit, 255); }
            node = node * 2 + bit; c0 = c0 * 2 + bit;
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
/* What is put back after the learner was asked or has written: the states of its programs (slots, then selectors from
 * PARTS on, then refiners from PARTS + 8 on), its place in the text and what its associative memories held. */
#define LOGGED 65536
typedef struct { PState s[PARTS + 8 + REFINERS]; uint32_t pos; int n; Undo log[LOGGED]; } Hold;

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
            if (H->n < LOGGED) { H->log[H->n].at = e; H->log[H->n++].old = *e; }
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
    for (int r = 0; r < L->R; r++) H->s[PARTS + r] = L->selS[r];
    for (int k = 0; k < L->K; k++) H->s[PARTS + 8 + k] = L->refS[k];
}
static void back(Learner *L, Hold *H) {
    while (H->n) { H->n--; *H->log[H->n].at = H->log[H->n].old; }
    L->pos = H->pos;
    for (int i = 0; i < L->S; i++) L->slot[i].S = H->s[i];
    for (int r = 0; r < L->R; r++) L->selS[r] = H->s[PARTS + r];
    for (int k = 0; k < L->K; k++) L->refS[k] = H->s[PARTS + 8 + k];
}

typedef struct { uint32_t ctx[PARTS]; vin *w[8]; uint32_t rq[REFINERS]; } Ahead;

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
    for (int k = 0; k < L->K; k++) {
        note(H, &L->ref[k], &L->refS[k], L->buf, L->pos, L->refLast[k], 1);
        A->rq[k] = L->ref[k].n ? run(&L->ref[k], &L->refS[k], L->buf, L->pos, L->refLast[k], 1) : 0;
    }
}

/* What the learner says about the coming bit, as a logit; c0: the bits of the byte so far, after a leading 1. */
static inline float ahead_bit(Learner *L, Ahead *A, const Bucket *const *B, int b, int node, int c0) {
    vin x = {0};
    for (int i = 0; i < L->S; i++) {
        uint32_t e = B[i]->e[node];
        int s = STRETCH[e >> 20], j = (s + 2048 + 64) >> 7;
        x[i] = (float)STRETCH[L->slot[i].trust[count_class(e & 1023)][j] >> 20];
    }
    x *= L->use;
    float y = 0;
    for (int r = 0; r < L->R; r++) y += dotn(A->w[r] ? &A->w[r][b] : &L->init, &x, L->nc);
    y *= 1.0f / L->R;
    if (L->K == 0) return y;
    const Row *rw[REFINERS];
    int j;
    for (int k = 0; k < L->K; k++) rw[k] = row_seen(&L->F[k], A->rq[k], c0);
    return LOGIT[refined(y, rw, L->K, &j)];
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
        Ahead A; const Bucket *B[PARTS];
        ahead_byte(L, &H, &A);
        int node = 1, c0 = 1;
        for (int b = 0; b < 8; b++) {
            if (b == 0) for (int i = 0; i < L->S; i++) B[i] = look(&L->slot[i], mix32(A.ctx[i], 1));
            if (b == 4) { for (int i = 0; i < L->S; i++) B[i] = look(&L->slot[i], mix32(A.ctx[i], 0x100u + (uint32_t)node)); node = 1; }
            float y = ahead_bit(L, &A, B, b, node, c0);
            int bit = text[q] >> (7 - b) & 1;
            total += COST[bit ? sqi(y) : SQN - sqi(y)];
            node = node * 2 + bit; c0 = c0 * 2 + bit;
        }
        L->buf[L->pos++] = text[q];
    }
    back(L, &H);
    return total;
}

/* Write `lines` continuations of what was read, each up to a newline or `most` characters. Only characters in
 * `allowed` (a 256-entry table) and the newline can be written: the learner's own distribution, conditioned on that.
 * out: `lines` rows of `most` + 1 bytes, zero-terminated. */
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
            Ahead A; const Bucket *B0[PARTS], *B1[PARTS];
            ahead_byte(L, &H, &A);
            for (int i = 0; i < L->S; i++) B0[i] = look(&L->slot[i], mix32(A.ctx[i], 1));
            int c = '\n';
            for (int tries = 0; tries < 200; tries++) {
                int node = 1, byte = 0, c0 = 1;
                for (int b = 0; b < 8; b++) {
                    if (b == 4) { for (int i = 0; i < L->S; i++) B1[i] = look(&L->slot[i], mix32(A.ctx[i], 0x100u + (uint32_t)node)); node = 1; }
                    float y = ahead_bit(L, &A, b < 4 ? B0 : B1, b, node, c0) / temperature;
                    int bit = (float)(rnd(&s) >> 40) * (1.0f / 16777216.0f) < SQUASH[sqi(y)];
                    byte = byte * 2 + bit; node = node * 2 + bit; c0 = c0 * 2 + bit;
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

/* ------------------------------------------------------------------ the council */

/* Many parts, those of the learner and those that would join it, each with the vector x of its
 * opinions on the same bits. The learner broadcasts what it said (y), how it erred (e = bit - q) and
 * how much of a bit is still open (r = q (1 - q)). Near the present prediction the code length of a team
 * with weights u is, to second order, const - h u + u H u / 2 with
 *     h_i = sum x_i (e + r y),    H_ij = sum r x_i x_j,
 * so all that has to pass between the parts is these inner products of their vectors. They are taken
 * for each stream and each of the eight bit positions, for which the mixers have weights of their own. */

typedef double d8 __attribute__((vector_size(64), aligned(64)));       /* one number for each bit position */
enum { SPAN = 256, WIDE = SPAN / 2 };                                  /* bytes a block; a v16 holds two bytes */

/* The opinions of a part on a block of c bytes (even), each weighed by the root of what is open. */
static inline void weighed(const int16_t *x, const v16 *root, int c, v16 *z) {
    typedef int16_t s16 __attribute__((vector_size(32), aligned(2)));
    typedef int32_t s32 __attribute__((vector_size(64)));
    for (int q = 0; q < c / 2; q++)
        z[q] = __builtin_convertvector(__builtin_convertvector(*(const s16 *)(x + 16 * q), s32), v16) * root[q];
}
/* What the learner broadcasts on a block: the root of what is open, and what it would have to hear. */
static inline void broadcast(const float *error, const float *room, const float *said, int c, v16 *root, v16 *goal) {
    float *r = (float *)root, *g = (float *)goal;
    for (int t = 0; t < 8 * c; t++) {
        float s = sqrtf(room[t]);
        r[t] = s * (1.0f / 256);
        g[t] = error[t] / (s + 1e-6f) + s * said[t];
    }
}
static inline void give(d8 *to, v16 a) { for (int b = 0; b < 8; b++) (*to)[b] += (double)a[b] + (double)a[b + 8]; }

/* The inner products of u with the m vectors z[0], z[1], ..., each WIDE long, over `c` bytes. */
static void products(const v16 *u, const v16 *z, int m, int c, d8 *to) {
    int j = 0;
    for (; j + 7 < m; j += 8) {
        const v16 *v = z + (size_t)j * WIDE;
        v16 a0 = {0}, a1 = {0}, a2 = {0}, a3 = {0}, a4 = {0}, a5 = {0}, a6 = {0}, a7 = {0};
        for (int q = 0; q < c / 2; q++) {
            v16 w = u[q];
            a0 += w * v[q];            a1 += w * v[q + WIDE];     a2 += w * v[q + 2 * WIDE]; a3 += w * v[q + 3 * WIDE];
            a4 += w * v[q + 4 * WIDE]; a5 += w * v[q + 5 * WIDE]; a6 += w * v[q + 6 * WIDE]; a7 += w * v[q + 7 * WIDE];
        }
        give(&to[j], a0); give(&to[j + 1], a1); give(&to[j + 2], a2); give(&to[j + 3], a3);
        give(&to[j + 4], a4); give(&to[j + 5], a5); give(&to[j + 6], a6); give(&to[j + 7], a7);
    }
    for (; j < m; j++) {
        const v16 *v = z + (size_t)j * WIDE;
        v16 a = {0};
        for (int q = 0; q < c / 2; q++) a += u[q] * v[q];
        give(&to[j], a);
    }
}

/* One step of Gauss-Jordan elimination (the sweep operator) on symmetric matrices A of m rows, one for
 * each bit position, whose last row holds h: takes part p into the team or, done again, out of it. */
static void sweep(d8 *A, int m, int p, d8 *row, int out) {
    d8 *P = A + (size_t)p * (size_t)m, d = P[p], one = {1, 1, 1, 1, 1, 1, 1, 1}, back = out ? -one : one;
    for (int j = 0; j < m; j++) row[j] = P[j];
    for (int i = 0; i < m; i++) {
        if (i == p) continue;
        d8 *R = A + (size_t)i * (size_t)m, f = R[p] / d;
        for (int j = 0; j < m; j++) R[j] -= f * row[j];
        R[p] = back * f;
    }
    for (int j = 0; j < m; j++) P[j] = back * row[j] / d;
    P[p] = -one / d;
}
static inline double all8(d8 a) { return ((a[0] + a[4]) + (a[2] + a[6])) + ((a[1] + a[5]) + (a[3] + a[7])); }

/* ulm_council: the parts agree on a team. Parts 0 .. inside-1 are the learner's own, the others would
 * join. cols[i]: the opinions of part i on the first `use` bytes of every stream, 8 a byte, stream after
 * stream; error, room, said: of the whole streams, as ulm_mix wrote them. The value of a team is what its
 * best weights save, in bits, counting that the mixers learn them on line (which costs about
 * |u - w0|^2 / (2 rate): `stiff` is 1 / rate), over all streams, each with its weight. price[i]: what it costs,
 * in bits, to have part i in the team (for a part of the learner: what is refunded when it leaves). A team
 * has at most `most` parts.
 *
 * First every newcomer hears the learner's own parts: alone[i] is what it would save if it alone joined
 * and nobody left (price not counted). The `brief` newcomers that would save most then hear each other. Move
 * after move the one that adds most joins and, when the team is over full, the part that is missed least
 * leaves, until nobody adds more than its price or `moves` are done.
 * joined[m], left[m]: who joined and who left (-1: nobody) in move m; value[m]: what the moves up to m save
 * together, net of prices. Returns the number of moves. */
int ulm_council(const int16_t *const *cols, int n, int inside, int most, int brief, const int *len, int streams, int use,
                const float *error, const float *room, const float *said, const double *weight, const double *price,
                double stiff, double w0, int moves, int *joined, int *left, double *value, double *alone) {
    const double bit = 1.4426950408889634;
    double constant = 0;
    for (int k = 0; k < streams; k++) constant += weight[k];
    constant *= 8 * 0.5 * stiff * w0 * w0;
    int come = n - inside, few = come < brief ? come : brief;
    size_t row = (size_t)n + 1;
    d8 *B = aligned_alloc(64, sizeof(d8) * (size_t)streams * (size_t)inside * row);      /* own parts with all, last: h */
    d8 *D = aligned_alloc(64, sizeof(d8) * (size_t)streams * (size_t)n * 2);             /* all: with themselves, h */
    v16 *Z = aligned_alloc(64, sizeof(v16) * (size_t)(n + 1) * WIDE), root[WIDE];
    memset(B, 0, sizeof(d8) * (size_t)streams * (size_t)inside * row);
    memset(D, 0, sizeof(d8) * (size_t)streams * (size_t)n * 2);
    double *worth = malloc(sizeof(double) * (size_t)n);
    int *who = malloc(sizeof(int) * (size_t)(inside + few + 1));
    for (int i = 0; i < n; i++) alone[i] = 0;

    size_t from = 0, at = 0;
    for (int k = 0; k < streams; k++) {
        int whole = len[k] < use ? len[k] : use, m = whole & ~1;
        for (int lo = 0; lo < m; lo += SPAN) {
            int c = m - lo < SPAN ? m - lo : SPAN;
            size_t x0 = from + 8 * (size_t)lo, t0 = at + 8 * (size_t)lo;
            v16 *goal = Z + (size_t)n * WIDE;
            broadcast(error + t0, room + t0, said + t0, c, root, goal);
            for (int i = 0; i < n; i++) weighed(cols[i] + x0, root, c, Z + (size_t)i * WIDE);
            for (int i = 0; i < inside; i++)
                products(Z + (size_t)i * WIDE, Z + (size_t)i * WIDE, n + 1 - i, c, B + ((size_t)k * (size_t)inside + (size_t)i) * row + i);
            for (int i = inside; i < n; i++) {
                d8 *d = D + ((size_t)k * (size_t)n + (size_t)i) * 2;
                products(Z + (size_t)i * WIDE, Z + (size_t)i * WIDE, 1, c, &d[0]);
                products(Z + (size_t)i * WIDE, goal, 1, c, &d[1]);
            }
        }
        from += 8 * (size_t)whole; at += 8 * (size_t)len[k];
    }

    /* every newcomer hears the learner's own parts */
    int own = inside + 1;
    d8 *K = aligned_alloc(64, sizeof(d8) * (size_t)own * (size_t)own), *line = aligned_alloc(64, sizeof(d8) * (size_t)(inside + few + 2));
    const d8 zero = {0}, half = zero + 0.5, soft = zero + stiff, pull = zero + stiff * w0;
    for (int k = 0; k < streams; k++) {
        const d8 *Bk = B + (size_t)k * (size_t)inside * row;
        for (int i = 0; i < inside; i++) {
            for (int j = i; j < inside; j++) K[i * own + j] = K[j * own + i] = Bk[(size_t)i * row + (size_t)j] + (i == j ? soft : zero);
            K[i * own + inside] = K[inside * own + i] = Bk[(size_t)i * row + (size_t)n] + pull;
        }
        K[inside * own + inside] = zero;
        for (int i = 0; i < inside; i++) sweep(K, own, i, line, 0);
        for (int i = inside; i < n; i++) {
            const d8 *d = D + ((size_t)k * (size_t)n + (size_t)i) * 2;
            d8 open = d[0] + soft, says = d[1] + pull;
            for (int p = 0; p < inside; p++) {
                d8 a = zero;
                for (int q = 0; q < inside; q++) a += K[p * own + q] * Bk[(size_t)q * row + (size_t)i];   /* minus the inverse, times */
                open += a * Bk[(size_t)p * row + (size_t)i];
                says -= K[p * own + inside] * Bk[(size_t)p * row + (size_t)i];
            }
            alone[i] += weight[k] * all8(half * says * says / open);
        }
    }
    for (int i = inside; i < n; i++) { alone[i] = (alone[i] - constant) * bit; worth[i] = alone[i] - price[i]; }

    /* the most promising hear each other */
    for (int i = 0; i < inside; i++) who[i] = i;
    for (int f = 0; f < few; f++) {
        int best = -1;
        for (int i = inside; i < n; i++) if (worth[i] > -1e300 && (best < 0 || worth[i] > worth[best])) best = i;
        who[inside + f] = best; worth[best] = -1e301;
    }
    int N = inside + few, M = N + 1, done = 0, size = inside;
    d8 *A = aligned_alloc(64, sizeof(d8) * (size_t)streams * (size_t)M * (size_t)M), *G = aligned_alloc(64, sizeof(d8) * (size_t)streams * (size_t)(few + 1) * (size_t)(few + 1));
    memset(G, 0, sizeof(d8) * (size_t)streams * (size_t)(few + 1) * (size_t)(few + 1));
    from = at = 0;
    for (int k = 0; k < streams; k++) {
        int whole = len[k] < use ? len[k] : use, m = whole & ~1;
        for (int lo = 0; lo < m; lo += SPAN) {
            int c = m - lo < SPAN ? m - lo : SPAN;
            size_t x0 = from + 8 * (size_t)lo, t0 = at + 8 * (size_t)lo;
            broadcast(error + t0, room + t0, said + t0, c, root, Z + (size_t)n * WIDE);
            for (int i = 0; i < few; i++) weighed(cols[who[inside + i]] + x0, root, c, Z + (size_t)i * WIDE);
            for (int i = 0; i < few; i++)
                products(Z + (size_t)i * WIDE, Z + (size_t)i * WIDE, few - i, c, G + ((size_t)k * (size_t)(few + 1) + (size_t)i) * (size_t)(few + 1) + i);
        }
        from += 8 * (size_t)whole; at += 8 * (size_t)len[k];
    }
    for (int k = 0; k < streams; k++) {
        d8 *a = A + (size_t)k * (size_t)M * (size_t)M;
        const d8 *Bk = B + (size_t)k * (size_t)inside * row, *g = G + (size_t)k * (size_t)(few + 1) * (size_t)(few + 1);
        for (int i = 0; i < N; i++) {
            for (int j = i; j < N; j++) {
                d8 v = i < inside ? Bk[(size_t)i * row + (size_t)who[j]] : g[(i - inside) * (few + 1) + (j - inside)];
                a[i * M + j] = a[j * M + i] = v + (i == j ? soft : zero);
            }
            a[i * M + N] = a[N * M + i] = (i < inside ? Bk[(size_t)i * row + (size_t)n] : D[((size_t)k * (size_t)n + (size_t)who[i]) * 2 + 1]) + pull;
        }
        a[N * M + N] = zero;
        for (int i = 0; i < inside; i++) sweep(a, M, i, line, 0);
    }

    /* who joins, who leaves */
    char in[N], was[N];
    for (int i = 0; i < N; i++) in[i] = was[i] = i < inside;
    double total = 0;
    while (done < moves) {
        int best = -1, worst = -1;
        double added = 0, missed = 0;
        for (int i = 0; i < N; i++) {
            if (in[i] || was[i]) continue;
            double g = 0;
            for (int k = 0; k < streams; k++) {
                const d8 *a = A + (size_t)k * (size_t)M * (size_t)M;
                g += weight[k] * all8(half * a[i * M + N] * a[i * M + N] / a[i * M + i]);
            }
            g = (g - constant) * bit - price[who[i]];
            if (g > added) { added = g; best = i; }
        }
        if (best < 0) break;
        for (int k = 0; k < streams; k++) sweep(A + (size_t)k * (size_t)M * (size_t)M, M, best, line, 0);
        in[best] = was[best] = 1; size++;
        if (size > most) {
            for (int j = 0; j < N; j++) {
                if (!in[j] || j == best) continue;
                double g = 0;
                for (int k = 0; k < streams; k++) {
                    const d8 *a = A + (size_t)k * (size_t)M * (size_t)M;
                    g += weight[k] * all8(-half * a[j * M + N] * a[j * M + N] / a[j * M + j]);
                }
                g = (g - constant) * bit - price[who[j]];
                if (worst < 0 || g < missed) { missed = g; worst = j; }
            }
            if (added - missed <= 0) break;                           /* the newcomer is worth less than whoever would go */
            for (int k = 0; k < streams; k++) sweep(A + (size_t)k * (size_t)M * (size_t)M, M, worst, line, 1);
            in[worst] = 0; size--;
        }
        total += added - (worst < 0 ? 0 : missed);
        joined[done] = who[best]; left[done] = worst < 0 ? -1 : who[worst]; value[done] = total;
        done++;
    }
    free(A); free(G); free(B); free(D); free(Z); free(K); free(line); free(worth); free(who);
    return done;
}
