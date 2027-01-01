/* a list of trees in base symbols, children first, for core/price.c: the same calls as byhand/programs.c's spell */
#include <string.h>
typedef struct { int n; const int *from, *len; const int *op, *a, *b; } Mine;
int mine_spell(const void *bag, int node, int *op, int *a, int *b, int most, int *root) {
    const Mine *m = bag; int f = m->from[node], n = m->len[node]; if (n > most) { *root = -1; return -1; }
    memcpy(op, m->op + f, n * sizeof(int)); memcpy(a, m->a + f, n * sizeof(int)); memcpy(b, m->b + f, n * sizeof(int)); *root = n - 1; return n;
}
