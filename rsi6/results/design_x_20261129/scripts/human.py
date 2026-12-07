"""Human proofs as trees of |- applications (for diagnostics only)."""
import sys
sys.setrecursionlimit(20000)
from rsi6.kernel.metamath import Rejected

def tree(db, label):
    """The database's proof of `label` as nested (step, statement, children) for |- steps; hyps are leaves."""
    a = db.assertions[label]
    steps, labels = db._decode(a, a.proof)
    stack, saved = [], []
    def apply(step):
        if step in db.hyp:
            kind, tc, st = db.hyp[step]
            node = ("hyp:" + step, st, []) if st[0] == "|-" else None
            return st, node
        b = db.assertions[step]
        need = len(b.hyps)
        args = stack[len(stack) - need:]
        del stack[len(stack) - need:]
        sub = {}
        for h, (got, _) in zip(b.hyps, args):
            kind, tc, st = db.hyp[h]
            if kind == "f":
                sub[st[1]] = got[1:]
        kids = [n for (got, n), h in zip(args, b.hyps) if db.hyp[h][0] == "e"]
        st = db.substitute(b.stmt, sub)
        node = (step, st, kids) if st[0] == "|-" else None
        return st, node
    if labels is None:
        for s in steps:
            stack.append(apply(s))
    else:
        nl = len(labels)
        for s in steps:
            if s == "Z":
                saved.append(stack[-1])
            elif s <= nl:
                stack.append(apply(labels[s - 1]))
            else:
                stack.append(saved[s - nl - 1])
    return stack[0][1]

def count(node):
    if node is None: return 0
    step, st, kids = node
    if step.startswith("hyp:"): return 0
    return 1 + sum(count(k) for k in kids)

def depth(node):
    if node is None or node[0].startswith("hyp:"): return 0
    return 1 + max([depth(k) for k in node[2]], default=0)
