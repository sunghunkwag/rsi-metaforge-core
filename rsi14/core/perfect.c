/* Perfect versions of parts that could be built, to ask of a chain at rest: would it lift the ceiling? (rsi14/perfect/). Compiled only with -DPERFECT: the core that the registered runs use does not hold this file.
 *
 * The key     is an act that opens small questions and is as good as such an act can be: a question of at most `most` variables that is not known is found out at once (or as soon as `after` units were spent on it in vain),
 *             for `price` units, whatever it is. Its answer is the truth, looked up in the world without paying.
 * The choice  is acts that call acts, as good as they can be: an inquiry is made twice from the same seed. The first time it is noted by which act every question was found out, the second time nothing else is done.
 *
 * And the census: where did the units go that were spent in vain? */
static struct { int most; double after, price; long long used; int way; } KEY;       /* way: 1 note it, 2 go it */
typedef struct { uint64_t key; int how, act, i, j; double paid; Tree rule; } Hint;    /* how: 1 a sentence, 2 a rule of the library, 3 a rule that a look found, 0 of no use */
static Hint *HINTS; static int NHINT; static int *HINT_AT; static double CENSUS[NCLASS][4], STUCK[8];
#define HINT_MASK 65535
void perfect_set(int most, double after, double price, int way) { KEY.most = most; KEY.after = after; KEY.price = price; KEY.way = way; KEY.used = 0; }
/* [class][4]: questions that stayed open, units spent on them alone, questions that were found out, units spent on them alone; then the open question that took most: variables, units, how deep, kind, and how often the key was used */
void perfect_census(double *out) { memcpy(out, CENSUS, sizeof CENSUS); memcpy(out + 4 * NCLASS, STUCK, sizeof STUCK); out[4 * NCLASS + 4] = (double)KEY.used; }

static void peek(Inq *I, Node *o, Split *s); static void go_on(Inq *I, Node *o, Split *s);
static int perfect_key(Inq *I, Node *o) {
    if (o->a || o->n < 1 || o->n > KEY.most || o->own < KEY.after) return 0;
    Answer *a = take(I, sizeof *a); memset(a, 0, sizeof *a); a->kind = A_TRUE; a->told = o->q; a->act = o->n; o->a = a; pay(I, (long long)KEY.price); KEY.used++; return 1;
}
static Hint *hint_of(uint64_t key) { if (!HINT_AT) return 0; for (uint64_t at = key >> 5 & HINT_MASK;; at = (at + 1) & HINT_MASK) { int k = HINT_AT[at]; if (k < 0) return 0; if (HINTS[k].key == key) return &HINTS[k]; } }
static void note_way(Inq *I) {
    if (!HINT_AT) { HINT_AT = malloc((HINT_MASK + 1) * sizeof(int)); HINTS = malloc((HINT_MASK / 2) * sizeof(Hint)); } NHINT = 0; for (int k = 0; k <= HINT_MASK; k++) HINT_AT[k] = -1;
    for (const Node *o = I->all; o && NHINT < HINT_MASK / 2; o = o->next) {
        const Answer *a = o->a; if (!a || !o->pr || (a->kind != A_SAID && a->kind != A_RULE && a->kind != A_JOIN) || hint_of(o->key)) continue;
        Hint *h = &HINTS[NHINT]; h->key = o->key; h->act = a->act; h->i = a->i; h->j = a->j; h->how = a->kind == A_SAID ? 1 : a->act >= 0 && a->act < I->mind->nrules ? 2 : 3; h->paid = 0;
        if (a->kind != A_SAID) { int found = 0; for (int k = 0; k < o->have; k++) { const Split *s = &o->alt[k]; if (s->rule == a->rule && s->i == a->i && s->j == a->j) { h->paid = s->paid; found = 1; } } if (!found || a->act < 0) continue; h->rule = *a->rule; }
        uint64_t at = o->key >> 5 & HINT_MASK; while (HINT_AT[at] >= 0) at = (at + 1) & HINT_MASK; HINT_AT[at] = NHINT++;
    }
}
static int replayed(Inq *I, Node *o) {
    if (KEY.way != 2 || o->a || !o->pr) return 0;
    Hint *h = hint_of(o->key); if (!h || !h->how) return 0;
    const Mind *M = I->mind; long long u0 = I->spent;
    if (h->how == 1) { Tree *u = say_it(I, o->q, o->rel, o->n, 1LL << (8 + 2 * (h->act - M->nrules))); o->own += I->spent - u0; if (u) { o->a = say_as_answer(I, u, h->act); return 1; } h->how = 0; return 0; }
    const Tree *t = h->how == 2 ? &M->rule[h->act] : &h->rule; int two = t->own == 2; Split *s = 0; for (int k = 0; k < o->have; k++) if (o->alt[k].rule == t && o->alt[k].i == h->i && (!two || o->alt[k].j == h->j)) s = &o->alt[k];
    if (!s) {
        int k = -1; for (int z = 0; z < o->n0; z++) if (o->rel0[z] == h->i) k = z; if (k < 0) { h->how = 0; return 0; }
        Split z; int got = two ? join(I, o->q, t, h->act, o->rel, o->n, h->i, h->j, &o->pr[k], o->y, o->e, &z) : split(I, o->q, t, h->act, o->rel, o->n, h->i, &o->pr[k], o->y, o->e, &z);
        z.paid = h->paid; if (h->how == 3 && I->spent - u0 < h->paid) pay(I, (long long)h->paid - (I->spent - u0));      /* the search that found it */
        o->own += I->spent - u0; if (!got) { h->how = 0; return 0; }
        if (remembers(M)) peek(I, o, &z); add_split(I, o, &z); return 1;
    }
    if (split_costs(I, s) > 1e299 || I->depth >= 380) { h->how = 0; return 0; }
    go_on(I, o, s); if (!o->a && I->spent == u0) { h->how = 0; return 0; } return 1;
}
static void perfect_end(Inq *I) {
    memset(CENSUS, 0, sizeof CENSUS); memset(STUCK, 0, sizeof STUCK);
    for (const Node *o = I->all; o; o = o->next) if (o->pr) { double *z = CENSUS[o->c] + (o->a ? 2 : 0); z[0]++; z[1] += o->own; if (!o->a && o->own > STUCK[1]) { int deep = 0; for (const Question *q = o->q; q->kind; q = q->up) deep++; STUCK[0] = o->n; STUCK[1] = o->own; STUCK[2] = deep; STUCK[3] = o->q->kind; } }
    if (KEY.way == 1) note_way(I);
}
