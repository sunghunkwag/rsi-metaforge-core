"""The registered reading of RSI-10 (``rsi10/PLAN.md``), from the records of its exams; RSI-9's reading, with G1, G2 and T.

    python -m rsi10.experiments.reading --root DIR --seeds 33 34 ... 48 --earlier rsi9/results/registered/reading.json rsi9/results/repaired/reading.json --out reading.json

``--earlier``: readings of RSI-9's protocols, whose four deciding tests join the family.

``DIR`` holds ``awake_<seed>_<part>.json``, ``asleep_<seed>.json`` (``exams``) and ``others.json``, as they were
written or packed (``.json.gz``).

An advantage is the mean of the logarithm of the second side's code length over the first side's,
in per cent (1: the first side needs 1% fewer bits); positive favours the first. Every reading has
two tests: over kinds (a kind's advantage is averaged over its streams and over the lives; a
sign-flip test) and over lives (a life's advantage is averaged over the kinds; the exact sign-flip
test). CPU: the first side's over the second's, measured with the jobs of a stream interleaved.
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

from rsi7.stats import holm, sign_flip, sign_flip_exact

REPO = Path(__file__).resolve().parents[2]
CPU_LIMIT = 1.15


def records(root: Path, name: str) -> list[dict]:
    """The records whose file is called ``name`` (a pattern), packed or not."""
    paths = sorted(root.glob(name + ".json")) or sorted(root.glob(name + ".json.gz"))
    assert paths, (root, name)
    return [json.loads(gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()) for p in paths]


def earlier_comparisons(readings=()) -> dict:
    """The item-level tests of the hypothesis in the protocols before this one, with their p-values as registered.
    ``readings``: those of RSI-9 itself, oldest first."""
    from rsi8.experiments.reading import earlier_comparisons as before
    out = dict(before())
    r8 = json.loads((REPO / "rsi8/results/registered/reading.json").read_text())["readings"]
    out["RSI-8 A1"], out["RSI-8 B1"] = r8["A1"]["p_items"], r8["B1"]["p_items"]
    for i, path in enumerate(readings, 1):
        r9 = json.loads(Path(path).read_text())["readings"]
        out |= {f"RSI-9, protocol {i}, {n}": r9[n]["p_kinds"] for n in ("A1", "B1", "B2", "C1")}
    return out


def tested(table: np.ndarray, kinds) -> dict:
    """``table[life, stream]``: advantages in per cent. ``kinds``: the kind of every stream."""
    names, k = sorted(set(kinds)), np.array(kinds)
    by_kind = np.array([table[:, k == n].mean() for n in names])
    by_life = np.array([np.mean([row[k == n].mean() for n in names]) for row in table])
    t, x = sign_flip({"kinds": by_kind}, resamples=200000), sign_flip_exact(by_life)
    return {"advantage": float(by_kind.mean()), "p_kinds": t["p"], "kinds": {n: float(v) for n, v in zip(names, by_kind)},
            "kinds_positive": int((by_kind > 0).sum()), "n_kinds": len(names), "p_lives": x["p"], "lives": [float(v) for v in by_life],
            "lives_positive": int((by_life > 0).sum()), "n_lives": len(by_life)}


class Awake:
    def __init__(self, root: Path, seeds):
        self.v, self.days, self.streams = [], None, None
        for s in seeds:
            parts = records(root, f"awake_{s}_*")
            assert all(p["seed"] == s for p in parts), s
            rows = [r for p in parts for r in p["rows"]]
            v = {(r["job"], r["kind"], r["instance"]): r for r in rows}
            assert len(v) == len(rows)
            streams = sorted({(r["kind"], r["instance"]) for r in rows})
            assert self.streams in (None, streams) and self.days in (None, parts[0]["days"])
            self.streams, self.days = streams, parts[0]["days"]
            self.v.append(v)
        self.kinds = [k for k, _ in self.streams]
        self.jobs = list(dict.fromkeys(j for j, _, _ in self.v[0]))
        assert all(len(v) == len(self.jobs) * len(self.streams) for v in self.v)

    def table(self, job, field="after") -> np.ndarray:
        return np.array([[v[(job, *s)][field] for s in self.streams] for v in self.v], dtype=float)

    def compare(self, a, b, more=None) -> dict:
        """``a`` against ``b``. Where the measured CPU of ``a`` is above the limit and ``more`` names the
        control in which ``b`` has more computing, that control takes the place of ``b``."""
        ratio = float(self.table(a, "cpu").sum() / self.table(b, "cpu").sum())
        first = {"cpu": ratio, "second": b, "advantage": float(tested(100 * np.log(self.table(b) / self.table(a)), self.kinds)["advantage"])}
        if ratio > CPU_LIMIT and more:
            b, ratio = more, float(self.table(a, "cpu").sum() / self.table(more, "cpu").sum())
        out = tested(100 * np.log(self.table(b) / self.table(a)), self.kinds)
        out |= {"cpu": ratio, "work": float(self.table(a, "work").sum() / self.table(b, "work").sum()), "first": a, "second": b, "as planned": first}
        return out

    def growth(self, what: str, against: str | None = None) -> dict:
        """What a doubling of its age adds to the advantage of ``what`` (over ``against`` of the same age):
        the slope on the binary logarithm of the day, over the ages from the fourth day on."""
        ages = sorted(int(j[len(what):]) for j in self.jobs if j.startswith(what + " ") and j[len(what):].strip().isdigit())
        ages = [d for d in ages if d >= 4]
        x = np.log2(ages) - np.mean(np.log2(ages))
        adv = np.array([-100 * np.log(self.table(f"{what} {d}")) for d in ages])
        if against:
            adv = adv + np.array([100 * np.log(self.table(f"{against} {d}")) for d in ages])
        out = tested(np.tensordot(x / (x ** 2).sum(), adv, axes=1), self.kinds)
        cpu = lambda w, d: float(self.table(f"{w} {d}", "cpu").sum())
        out |= {"cpu": cpu(what, ages[-1]) / cpu(against or what, ages[-1] if against else ages[0]), "first": f"{what}, a doubling of its age",
                "second": f"{against} of the same age" if against else "itself", "ages": ages}
        # the steps from age to age, each averaged over the kinds: do they shrink?
        steps = [tested(b - a, self.kinds) for a, b in zip(adv[:-1], adv[1:])]
        out["steps"] = [{"from": a, "to": b, "advantage": t["advantage"], "p_kinds": t["p_kinds"], "p_lives": t["p_lives"]} for a, b, t in zip(ages[:-1], ages[1:], steps)]
        return out


    def pace(self, what: str) -> dict:
        """T, the test of a take-off: the gain a day over the last half of the life (days 64 to 128) minus that over the
        days 16 to 32 (an eighth to a quarter of the life), in per cent a day. Positive: the system grows faster late in
        its life than in its middle."""
        end = self.days
        mid, late = (end // 8, end // 4), (end // 2, end)
        adv = {d: -100 * np.log(self.table(f"{what} {d}")) for d in (*mid, *late)}
        rate = lambda a, b: (adv[b] - adv[a]) / (b - a)
        out = tested(rate(*late) - rate(*mid), self.kinds)
        k = np.array(self.kinds)
        mean = lambda t: float(np.mean([t[:, k == n].mean() for n in sorted(set(self.kinds))]))
        out |= {"cpu": float(self.table(f"{what} {late[1]}", "cpu").sum() / self.table(f"{what} {mid[1]}", "cpu").sum()),
                "first": f"{what}, gain a day over days {late[0]} to {late[1]}", "second": f"the same over days {mid[0]} to {mid[1]}",
                "rate_mid": mean(rate(*mid)), "rate_late": mean(rate(*late))}
        return out

    def course(self) -> dict:
        """The advantage over birth, life by life: of three arms at every age, of the hand arm on the last day."""
        k = np.array(self.kinds)

        def over_birth(job):
            t = 100 * np.log(self.table("birth") / self.table(job))
            return [float(np.mean([row[k == n].mean() for n in sorted(set(self.kinds))])) for row in t]
        ages = sorted(int(j.split()[-1]) for j in self.jobs if j.startswith("system self "))
        return {"ages": ages, **{arm: np.array([over_birth(f"system {arm} {d}") for d in ages]).T.tolist() for arm in ("self", "fixed", "frozen")},
                "hand": over_birth(f"system hand {self.days}")}


def asleep(root: Path, seeds) -> dict:
    """The successors of the author of the last day against those of the author of birth or, where the
    first used more than the limit's share of CPU, of ``birth+``, which writes three times as many lines."""
    def against(other) -> dict:
        tables, cpu, by_start = [], np.zeros(2), {}
        for s in seeds:
            d, = records(root, f"asleep_{s}")
            cells, rows = {}, []
            for r in d["rows"]:
                cells.setdefault((r["start"], r["repeat"]), {})[r["author"]] = r
            for (start, _), c in sorted(cells.items()):
                adv = 100 * np.log(np.array(c[other]["bits"]) / np.array(c["last"]["bits"]))
                rows.append(adv)
                by_start.setdefault(start, []).append(float(adv.mean()))
                cpu += (c["last"]["cpu"], c[other]["cpu"])
            tables.append(np.mean(rows, axis=0))
        return tested(np.array(tables), d["kinds"]) | {
            "cpu": float(cpu[0] / cpu[1]), "by_start": {k: float(np.mean(v)) for k, v in by_start.items()},
            "first": "successors made by the author of the last day", "second": f"successors made by the author of {other}"}
    out = against("birth")
    first = {k: out[k] for k in ("cpu", "second", "advantage", "p_kinds", "p_lives")}
    return (against("birth+") if out["cpu"] > CPU_LIMIT else out) | {"as planned": first}


def verdicts(R: dict, names, family: dict) -> None:
    """A reading holds when its advantage is positive, its test over kinds is at most 0.05 after Holm's
    correction in ``family``, its exact test over lives is at most 0.05 and the first side's CPU is at
    most 1.15 times the second's."""
    h = holm(family)
    for n in names:
        r = R[n]
        r["p_kinds_holm"], r["cpu_ok"] = h[n]["holm"], bool(r["cpu"] <= CPU_LIMIT)
        r["holds"] = bool(r["advantage"] > 0 and h[n]["holm"] <= 0.05 and r["p_lives"] <= 0.05 and r["cpu_ok"])


FIRST = ("A1", "B1", "B2", "C1", "G1")
SECOND = ("C2", "D1", "D2", "D3", "E1", "E2", "G2", "T")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--earlier", nargs="*", default=[])
    a = ap.parse_args(argv)
    root = Path(a.root)
    W = Awake(root, a.seeds)
    end = W.days
    R = {
        "A1": W.compare(f"system self {end}", "birth", "birth+"),
        "B1": W.compare("author last", "author birth", "author birth+"),
        "B2": asleep(root, a.seeds),
        "C1": W.compare(f"system self {end}", f"system frozen {end}", f"system frozen {end}+"),
        "G1": W.compare(f"system self {end}", f"system fixed {end}", f"system fixed {end}+"),
        "C2": W.compare(f"system self {end}", f"system hand {end}"),
        "D1": W.growth("improver self"),
        "D2": W.growth("system self"),
        "D3": W.growth("system self", "system frozen"),
        "E1": W.compare(f"improver self {end}", f"improver hand {end}"),
        "E2": W.compare(f"improver self {end}", f"improver frozen {end}"),
        "G2": W.growth("system self", "system fixed"),
        "T": W.pace("system self"),
    }
    family = {**{n: R[n]["p_kinds"] for n in FIRST}, **earlier_comparisons(a.earlier)}
    verdicts(R, FIRST, family)
    verdicts(R, SECOND, {n: R[n]["p_kinds"] for n in SECOND})

    others = records(root, "others")[0]["rows"]
    by = {(r["kind"], r["instance"]): r for r in others}
    names = list(others[0]["second half"])
    O = {n: np.array([by[s]["second half"][n] for s in W.streams]) for n in names}
    O["the best of them on every stream"] = np.min([O[n] for n in names], axis=0)
    O["the learner written by hand"] = np.array([by[s]["by hand"]["second half"] for s in W.streams])
    against = {n: {"rewritten": tested(100 * np.log(v / W.table(f"system self {end}")), W.kinds),
                   "not rewritten": tested(100 * np.log(v / W.table(f"system self {end}", "before")), W.kinds)} for n, v in O.items()}
    k = np.array(W.kinds)
    level = lambda t: float(np.exp(np.mean([np.log(np.atleast_2d(t)[:, k == n]).mean() for n in sorted(set(W.kinds))])))
    out = {"seeds": a.seeds, "days": end, "streams": len(W.streams), "readings": R,
           "claim": {"family": family, "holds": all(R[n]["holds"] for n in ("A1", "B1", "B2")), "recursion_pays": R["C1"]["holds"],
                     "frame_pays": R["G1"]["holds"], "take_off": R["T"]["holds"]},
           "levels": {j: {"before": level(W.table(j, "before")), "after": level(W.table(j)), "tries": float(W.table(j, "tries").mean()),
                          "cpu": float(W.table(j, "cpu").mean()), "work": float(W.table(j, "work").mean())} for j in W.jobs},
           "others": against, "others_levels": {n: level(v) for n, v in O.items()}, "course": W.course()}
    Path(a.out).write_text(json.dumps(out, indent=1))
    show(out)


def show(out: dict) -> None:
    for n, r in out["readings"].items():
        print(f"{n}: {r['first']} against {r['second']}: {r['advantage']:+.2f}%  kinds {r['kinds_positive']}/{r['n_kinds']} p {r['p_kinds']:.6f} "
              f"(Holm {r['p_kinds_holm']:.6f})  lives {r['lives_positive']}/{r['n_lives']} p {r['p_lives']:.5f}  cpu {r['cpu']:.3f}  "
              f"{'HOLDS' if r['holds'] else 'does not hold'}")
    for n in ("D1", "D2", "D3", "G2"):
        print(f"  {n}, from age to age:", "  ".join(f"{t['from']}-{t['to']}: {t['advantage']:+.2f}" for t in out["readings"][n]["steps"]))
    print("claim (A1, B1 and B2):", out["claim"]["holds"], "  the recursion pays (C1):", out["claim"]["recursion_pays"], "  writing its frame pays (G1):",
          out["claim"]["frame_pays"], "  take-off (T):", out["claim"]["take_off"], f"(a day: {out['readings']['T']['rate_mid']:+.4f}% in the middle, {out['readings']['T']['rate_late']:+.4f}% late)")
    for j, v in out["levels"].items():
        print(f"  {j:22s} {v['before']:.4f} -> {v['after']:.4f}  tries {v['tries']:.0f}  cpu {v['cpu']:.2f}  work {v['work'] / 1e9:.2f}")
    print("  others", {k: round(v, 4) for k, v in out["others_levels"].items()})


if __name__ == "__main__":
    main()
