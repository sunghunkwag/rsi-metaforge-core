"""Every form of a right pair, tried on the 24 smallest stuck questions of its kind with the purse of one try: is the act answered, and does its symbol then give the question back?

python -m rsi14.byhand.forms CHAIN OUT.json
"""
import json
import sys

from rsi14.byhand import price as R
from rsi14.byhand.common import C, N, W, enter, np, one_of, say
from rsi14.byhand.price import P

enter()
FORMS = {"level": [(x, x) for x in R.ROUND] + [((w, s, "+ z * h - w f z"),) * 2 for w, s in (("until", "1"),)], "course": R.PAIRS["course"], "total": R.PAIRS["total"]}
FORMS["level"] = FORMS["level"][:20]                            # "+ z * h - w f z" has ten symbols: its list is too long to be looked through here


def job(a):
    kind, n, k, i, j, at = a
    act, sym = FORMS[kind][n]
    Ls = R._G["lists"]
    (w, t), (w2, t2) = R._G["rows"][kind][n]
    _, out, right = R._symbols(((w, t, i, j), k, 1, {w2: np.array([t2])}))
    return kind, n, k, out is not None, any(x[2] == at for x in right)


if __name__ == "__main__":
    chain, out = sys.argv[1], sys.argv[2]
    L = P.Language()
    # one language that holds every form as a symbol without an open place would change the lists; the forms are looked up in the full ones
    Ls = R.lists(L, int(L.C[0, 0]) + 7 * int(L.C[1 + 3 * P.ID["+"], 0]))
    rows = {}
    for kind, forms in FORMS.items():
        rows[kind] = []
        for pair in forms:
            at = []
            for way, start, body in pair:
                bag, X, _ = Ls[way]
                f = np.flatnonzero(X["print"] == np.uint64(bag.print_of(way, start, body)))
                at.append((way, int(f[0])) if len(f) else None)
            rows[kind].append(at)
    piles = {k: R.pile(k) for k in R.KINDS}
    R._G.update(lists=Ls, mind=R.mind_of(chain)[0], vars={k: R.variables(k) for v in piles.values() for k in v}, rows=rows)
    w, jobs = enter(), []
    for kind, ks in piles.items():
        for n, pair in enumerate(rows[kind]):
            if None in pair:
                continue
            for k in ks:
                d, a = W.law("curated", int(k)).d, w["rows"][k]["solve"][0]
                i, j, at = (d - 2, -1, d - 2) if kind == "level" else (d - 1, a, a)
                if kind == "level" and FORMS[kind][n][0][1] == "v":
                    j = [x for x in R.variables(k) if x != i][0]
                jobs.append((kind, n, k, i, j, at))
    got, which = {}, {}
    with C.mp.get_context("fork").Pool(C.cores()) as p:
        for kind, n, k, answered, right in p.imap_unordered(job, jobs, chunksize=2):
            g = got.setdefault((kind, n), [0, 0, 0])
            g[0] += 1
            g[1] += answered
            g[2] += right
            which.setdefault(kind, {}).setdefault(int(k), []).append(int(right))
    table = [{"kind": kind, "act": " ".join(x for x in FORMS[kind][n][0] if x), "symbol": " ".join(x for x in FORMS[kind][n][1] if x), "asked": g[0], "answered": g[1], "right": g[2]} for (kind, n), g in sorted(got.items())]
    json.dump({"forms": table, "questions": {kind: {k: round(float(np.mean(v)), 2) for k, v in q.items()} for kind, q in which.items()}}, open(out, "w"), indent=0)
    for r in table:
        say(**r)
