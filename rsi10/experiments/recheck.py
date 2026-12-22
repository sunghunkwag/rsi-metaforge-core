"""The registered readings once more, from the raw rows of the exams and with nothing of the package:
other code, other random numbers. It prints the means, the tests over kinds and over lives and the CPU ratios.

    python rsi10/experiments/recheck.py rsi10/results/registered 33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48
"""
import glob
import gzip
import json
import sys
from collections import defaultdict

import numpy as np


def load(path):
    raw = open(path, "rb").read()
    return json.loads(gzip.decompress(raw) if path.endswith(".gz") else raw)


def exact(x):
    """Two-sided sign-flip test over all 2^n signs."""
    n, x = len(x), np.array(x)
    signs = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1) * 2 - 1
    return float((np.abs(signs @ x) >= abs(x.sum()) - 1e-12).mean())


def sampled(x, rounds=20):
    """The same with 400,000 random signs."""
    rng, x, hit = np.random.default_rng(123), np.array(x), 0
    for _ in range(rounds):
        hit += int((np.abs(rng.choice([-1, 1], size=(20000, len(x))) @ x) >= abs(x.sum()) - 1e-12).sum())
    return (hit + 1) / (20000 * rounds + 1)


def main():
    root, seeds = sys.argv[1], [int(s) for s in sys.argv[2].split(",")]
    after, cpu = {}, defaultdict(float)                          # job -> {(seed, kind, instance): bits a byte}
    for s in seeds:
        for path in glob.glob(f"{root}/awake_{s}_*.json*"):
            d = load(path)
            assert d["seed"] == s
            for r in d["rows"]:
                key = (s, r["kind"], r["instance"])
                assert key not in after.setdefault(r["job"], {})
                after[r["job"]][key] = r["after"]
                cpu[r["job"]] += r["cpu"]
    end, keys = d["days"], sorted(after["birth"])
    assert all(sorted(v) == keys for v in after.values())
    print(len(keys), "exams a job,", len({k[1] for k in keys}), "kinds,", len(seeds), "lives,", len(after), "jobs,", end, "days")

    def show(name, table, ratio=None):
        cell = defaultdict(lambda: defaultdict(list))
        for (s, k, _), v in table.items():
            cell[s][k].append(v)
        m = np.array([[np.mean(cell[s][k]) for k in sorted(cell[s])] for s in seeds])
        k, l = m.mean(0), m.mean(1)
        print(f"{name:4s} {m.mean():+.3f}%  kinds {(k > 0).sum()}/{len(k)} p {sampled(k):.6f}  lives {(l > 0).sum()}/{len(l)} p {exact(l):.6f}"
              + (f"  cpu {ratio:.3f}" if ratio else ""))

    def gain(a, b):
        return {k: 100 * np.log(after[b][k] / after[a][k]) for k in keys}
    system, improver = f"system self {end}", f"improver self {end}"
    for name, a, b in (("A1", system, "birth"), ("A1+", system, "birth+"), ("B1", "author last", "author birth"), ("B1+", "author last", "author birth+"),
                       ("C1", system, f"system frozen {end}"), ("C1+", system, f"system frozen {end}+"), ("G1", system, f"system fixed {end}"),
                       ("G1+", system, f"system fixed {end}+"), ("C2", system, f"system hand {end}"), ("E1", improver, f"improver hand {end}"),
                       ("E2", improver, f"improver frozen {end}")):
        show(name, gain(a, b), cpu[a] / cpu[b])
    ages = [d for d in (4, 8, 16, 32, 64, 128, 256) if f"system self {d}" in after]
    x = np.log2(ages) - np.mean(np.log2(ages))
    x = x / (x ** 2).sum()
    for name, f in (("D1", lambda k, d: -100 * np.log(after[f"improver self {d}"][k])), ("D2", lambda k, d: -100 * np.log(after[f"system self {d}"][k])),
                    ("D3", lambda k, d: 100 * np.log(after[f"system frozen {d}"][k] / after[f"system self {d}"][k])),
                    ("G2", lambda k, d: 100 * np.log(after[f"system fixed {d}"][k] / after[f"system self {d}"][k]))):
        show(name, {k: sum(w * f(k, d) for w, d in zip(x, ages)) for k in keys})
    m, l = (end // 8, end // 4), (end // 2, end)                   # T: the gain a day late in life minus that in its middle
    g = lambda k, d: -100 * np.log(after[f"system self {d}"][k])
    show("T", {k: (g(k, l[1]) - g(k, l[0])) / (l[1] - l[0]) - (g(k, m[1]) - g(k, m[0])) / (m[1] - m[0]) for k in keys})
    for other in ("birth", "birth+"):
        table, used = {}, np.zeros(2)
        for s in seeds:
            d = load(glob.glob(f"{root}/asleep_{s}.json*")[0])
            cells = {(r["author"], r["start"], r["repeat"]): r for r in d["rows"]}
            last = [k[1:] for k in cells if k[0] == "last"]
            used += (sum(cells[("last", *k)]["cpu"] for k in last), sum(cells[(other, *k)]["cpu"] for k in last))
            mean = np.mean([100 * np.log(np.array(cells[(other, *k)]["bits"]) / np.array(cells[("last", *k)]["bits"])) for k in last], axis=0)
            table.update({(s, k, i): v for i, (k, v) in enumerate(zip(d["kinds"], mean))})
        show("B2" if other == "birth" else "B2+", table, used[0] / used[1])


if __name__ == "__main__":
    main()
