"""The search for a level, played in full with real tries, when the near variants of what was found before are tried first (shape kept, one symbol after the other replaced; shells from near to far, by lot within a shell).
python play.py BEFORE LOT MOST OUT.json [FIRST_QUESTIONS]
An act: every choice of variables, as byhand/price.py (_acts). An answered act: its own program as a symbol at once, and all variants of the same and nearer shells as symbols with every choice."""
import ctypes, json, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
from rsi14.byhand.review import near as N, variants as V
from rsi14.byhand import programs as P, price as R
from rsi14.byhand.common import C, W, enter, mind_of
from rsi14.engine import lib
HOW = {"lim": 1, "until": 2, "for": 3, "from": 4}
with tempfile.TemporaryDirectory() as _t:
    subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", _t + "/mine.so", str(Path(__file__).with_name("mine.c"))], check=True)
    SO = ctypes.CDLL(_t + "/mine.so")

class Mine(ctypes.Structure):
    _fields_ = [("n", ctypes.c_int), ("from_", ctypes.c_void_p), ("len", ctypes.c_void_p), ("op", ctypes.c_void_p), ("a", ctypes.c_void_p), ("b", ctypes.c_void_p)]

class Table:
    """Trees as the C core reads them."""
    def __init__(self, trees):
        self.trees, self.ops, self.at, self.prog, self.two = trees, [], [], [], []
        fr, ln, op, a, b = [], [], [], [], []
        def add(t):
            o, x, y = [], [], []
            def go(u):
                k = [go(c) for c in u[1:]]
                o.append(P.ID[u[0]]); x.append(k[0] if k else -1); y.append(k[1] if len(k) > 1 else -1)
                return len(o) - 1
            go(t)
            fr.append(len(op)); ln.append(len(o)); op.extend(o); a.extend(x); b.extend(y)
            return len(fr) - 1
        for t in trees:
            body = add(t[-1]); start = add(t[1]) if len(t) == 3 else -1
            self.prog.append([HOW[t[0]], start, body])
            self.two.append(t[0] == "from" or "v" in V.has(t[-1]) or (len(t) == 3 and "v" in V.has(t[1])))
        self.arr = [np.array(z, np.int32) for z in (fr, ln, op, a, b)]
        self.c = Mine(len(fr), *(z.ctypes.data for z in self.arr))
        self.prog, self.two = np.array(self.prog, np.int32).reshape(-1, 3), np.array(self.two)
        self.bag = ctypes.cast(ctypes.pointer(self.c), ctypes.c_void_p)

T, MIND = None, None
ptr, P_ = R.ptr, R.P_
def acts(a):
    rows, k, seed = a
    law, m, n = W.law("curated", int(k)), MIND.c(None, 0.0), R.variables(k)
    prog, pair, of = [], [], []
    for t in rows:
        for i in n:
            for j in ([x for x in n if x != i] if T.two[t] else [-1]):
                prog.append(T.prog[t]); pair.append((i, j)); of.append(t)
    prog, pair, of = np.ascontiguousarray(np.array(prog, np.int32).reshape(-1, 3)), np.array(pair, np.int32).reshape(-1, 2), np.array(of)
    ends, units = np.zeros(len(prog), np.int8), np.zeros(len(prog), np.int32)
    lib().acts_try(ctypes.byref(law.c), ctypes.byref(m), law.low.ctypes.data_as(P_), law.high.ctypes.data_as(P_), ctypes.c_longlong(R.PURSE), ctypes.c_uint64(seed * 100003 + int(k)), SO.mine_spell, T.bag, ptr(prog), ptr(pair), ctypes.c_long(len(prog)), ptr(ends), ptr(units))
    return [(int(t), int(units[of == t].sum()), int((ends[of == t] == 4).sum())) for t in rows], [(int(of[t]), *map(int, pair[t])) for t in np.flatnonzero(ends == 4)]

def symbols(a):
    (t, i, j), k, seed, rows = a
    law, m, said, out = W.law("curated", int(k)), MIND.c(None, 0.0), R.Spoken(), np.zeros(4, np.int64)
    buf = ctypes.create_string_buffer(int(lib().prog_sizeof())); row = np.ascontiguousarray(T.prog[t])
    lib().prog_from(SO.mine_spell, T.bag, ptr(row), buf)
    end = lib().act_try(ctypes.byref(law.c), ctypes.byref(m), law.low.ctypes.data_as(P_), law.high.ctypes.data_as(P_), ctypes.c_longlong(R.PURSE), ctypes.c_uint64(seed * 100003 + int(k)), buf, i, j, ptr(out), ctypes.byref(said))
    if end != 4 or not said.n:
        return (t, i, j), None, []
    x = np.ascontiguousarray(np.random.default_rng(11).uniform(law.low, law.high, (16, law.d)).T); want = np.ascontiguousarray(law.values(x.T))
    rel = sorted({said.a[q] for q in range(said.n) if said.op[q] == -1})
    units, right = np.zeros(len(rows)), []
    prog, two = np.ascontiguousarray(T.prog[rows]), T.two[rows]
    for at in rel:
        for jj in [-1] + [v for v in range(law.d) if v != i and v in R.variables(k)]:
            sub = np.flatnonzero(two) if jj >= 0 else np.flatnonzero(~two)
            if not len(sub):
                continue
            q, ok, u = np.ascontiguousarray(prog[sub]), np.zeros(len(sub), np.int8), np.zeros(len(sub), np.int32)
            lib().symbols_try(ctypes.byref(said), law.d, ptr(x), ptr(want), at, i, jj, SO.mine_spell, T.bag, ptr(q), ctypes.c_long(len(sub)), ctypes.c_double(1e-5), ptr(ok), ptr(u))
            units[sub] += u; right += [int(rows[z]) for z in sub[ok >= 12]]
    return (t, i, j), units, right

if __name__ == "__main__":
    before, lot, most, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    qs = R.questions_of("level")[:int(sys.argv[5]) if len(sys.argv) > 5 else 8]
    enter(); t0 = time.time()
    seen, S = set(), []
    for d in range(most + 1):
        S.append(list(N.shell_of(R.found(before, lot), d, seen).values()))
    trees, shell = [t for s in S for t in s], np.array([d for d, s in enumerate(S) for _ in s])
    good = np.array([V.is_level(t) for t in trees]); T = Table(trees); MIND = mind_of("wide_2")[0]
    for k in qs: R.variables(k)
    res = {"before": before, "lot": lot, "shells": [len(s) for s in S], "right": [P.text_of(trees[z]) for z in np.flatnonzero(good)], "questions": {}}
    print(res, flush=True)
    last = int(shell[good].min()); rng = np.random.default_rng(3)
    with C.mp.get_context("fork").Pool(C.cores()) as pool:
        for k in qs:
            order = rng.permutation(len(trees)); jobs = [(np.sort(order[a:a + 12]), k, 1) for a in range(0, len(order), 12)]
            units, answered, held = np.zeros(len(trees)), np.zeros(len(trees), int), []
            for a, b in pool.imap_unordered(acts, jobs, chunksize=1):
                for t, u, n in a: units[t], answered[t] = u, n
                held += b
            solved = sorted({t for t, _, _ in held if good[t]})
            wrong = [x for x in held if not good[x[0]]]
            # symbols on every wrong answer up to the shell of the right one (at most 40 of them by lot), and do the right ones give the question back?
            pick = [wrong[z] for z in rng.permutation(len(wrong))[:40]]; rows = np.arange(len(trees))
            syms, fitted = [], []
            for (t, i, j), u, ok in pool.imap_unordered(symbols, [(x, k, 1, rows) for x in pick] + [(x, k, 1, np.array([x[0]])) for x in held if good[x[0]]], chunksize=1):
                if u is None: continue
                if good[t]: fitted += [t] if t in ok else []
                else:
                    syms.append((int(shell[t]), [float(u[shell == d].sum()) for d in range(most + 1)])); 
                    if ok: res.setdefault("fitted without being right", []).append([int(k), P.text_of(trees[t]), i, j, [P.text_of(trees[z]) for z in sorted(set(ok))[:4]]])
            res["questions"][str(int(k))] = q = {"units by shell": [float(units[shell == d].sum()) for d in range(most + 1)], "wrong answers by shell": [int(sum(shell[x[0]] == d for x in wrong)) for d in range(most + 1)], "right ones answered": len(solved), "right ones that give the question back": len(set(fitted)),
                                                  "right ones by shell": [int((good & (shell == d)).sum()) for d in range(most + 1)], "back by shell": [int(sum(shell[t] == d for t in set(fitted))) for d in range(most + 1)], "symbols on a wrong answer, by shell": np.mean([s for _, s in syms], 0).tolist() if syms else None}
            json.dump(res, open(out, "w"), indent=0)
            print(k, round(time.time() - t0), {a: ([float("%.3g" % z) for z in b] if isinstance(b, list) else b) for a, b in q.items()}, flush=True)
