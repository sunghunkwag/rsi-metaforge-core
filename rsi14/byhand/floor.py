"""What a course or a total costs at the least in the language that the search is born with, and with one symbol more.

python -m rsi14.byhand.floor CHAIN OUT.json [KINDS]

A change is an act and a symbol. Nothing that the cheapest opening leaves behind (a higher power in a relation, and "the value at which this expression is nothing") says anything about the act of a course or a total: "for ever smaller h". So give the
search everything else for nothing: an oracle that hands it the symbol, and that tells it at once which answered act is the right one. What is left is to come to the act: all programs that are shorter, and of those that are as long the share that
stands before the first right one by lot. Nothing is found beforehand, so every symbol costs the same, and that is the cheapest way to write this act (results/price_bits.json: in the setting *open* each opening makes it dearer or leaves it as it is, but for one of the
other near relative). It is no least for a way of keeping that shortens the act: the two best pieces in hindsight do that for a course (results/two_pieces_bits.json), and four of the eight prices of arm 32 lie below it. "only limits": the oracle also tells it that the act is a limit.

Programs by lot from the lists, as in price.py; every one with every choice of variables, on the same eight questions.
"""
import json
import sys
import time

from rsi14.byhand import price as R, programs as P
from rsi14.byhand.common import C, enter, mind_of, np, say


def floor(chain: str, kind: str, seed: int = 1) -> dict:
    t0, L, rng = time.time(), P.Language(), np.random.default_rng(seed)
    top = min(L.price(P.whole(*a)) for a, _ in R.PAIRS[kind])
    Ls = R.lists(L, top)
    X = Ls["lim"][1]
    right = {int(np.flatnonzero(X["print"] == np.uint64(Ls["lim"][0].print_of(*a)))[0]) for a, _ in R.PAIRS[kind] if L.price(P.whole(*a)) == top}
    R._G.update(lists=Ls, mind=mind_of(chain)[0], vars={k: R.variables(k) for k in R.questions_of(kind)})
    size = [{w: int((X["total"] < top).sum()) for w, (_, X, _) in Ls.items()}, {w: int((X["total"] == top).sum()) for w, (_, X, _) in Ls.items()}]
    out = {}
    with C.mp.get_context("fork").Pool(C.cores()) as pool:
        for k in R.questions_of(kind):
            per = [{}, {}]
            for c in (0, 1):
                first = {w: 0 if c == 0 else size[0][w] for w in Ls}
                jobs = [(w, rows[a:a + 10], k, seed) for w in Ls if size[c][w] for rows in [first[w] + np.sort(rng.permutation(size[c][w])[:R.SAMPLE[kind][w]])] for a in range(0, len(rows), 10)]
                for w, tried, _ in pool.imap_unordered(R._acts, jobs, chunksize=1):
                    per[c].setdefault(w, []).extend(u for _, u, _, _ in tried)
            units = [{w: float(np.mean(v)) * size[c][w] for w, v in per[c].items()} for c in (0, 1)]
            share = lambda n_all: (n_all + 1) / (len(right) + 1) / n_all           # how much of the last class is tried before the first right act, by lot
            out[int(k)] = {"least": sum(units[0].values()) + share(sum(size[1].values())) * sum(units[1].values()), "only limits": units[0].get("lim", 0.0) + share(size[1]["lim"]) * units[1]["lim"], "units": units}
            say(kind=kind, question=int(k), **{z: out[int(k)][z] for z in ("least", "only limits")})
    R.free(Ls)
    return {"kind": kind, "cost of the act": top / 4, "right acts": len(right), "programs": size, **{z: float(np.median([v[z] for v in out.values()])) for z in ("least", "only limits")}, "questions": out, "seconds": round(time.time() - t0)}


if __name__ == "__main__":
    enter()
    rows = [floor(sys.argv[1], k) for k in (sys.argv[3].split(",") if len(sys.argv) > 3 else ("total", "course"))]
    json.dump({"chain": sys.argv[1], "rows": rows}, open(sys.argv[2], "w"), indent=1)
    for r in rows:
        say(**{k: v for k, v in r.items() if k != "questions"})
