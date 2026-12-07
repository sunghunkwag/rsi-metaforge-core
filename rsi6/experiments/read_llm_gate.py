"""Process L: a nominee against the incumbent, read from the runs ``dev_llm_eval`` wrote.

    python -m rsi6.experiments.read_llm_gate --eval FILE [--eval FILE ...] --incumbent d1 --nominee X [--nominee Y ...] \
        --categories a,b,c [--out FILE] [--feedback FILE]

Nothing is measured here. The runs of the two learners are paired by category and seed, and the
clauses of the plan (``rsi6/results/process_l_20261201/PLAN.md``) are computed on the pairs:

(a)   the mean change of the acquired score and the mean change of the gain are both at least 0.005;
(a')  the mean change of the untrained score is not below -0.005;
(b)   the 10 % point of the mean gain change, over 2000 resamples of the seeds within each category, is above 0;
(c)   the CPU of the nominee's runs is at most 1.15 times the CPU of the incumbent's.

A mean change is the mean over the seeds of a category, then the mean over the categories. (a),
(b) and (c) are the registered gate of process d, ``rsi6.meta.rounds.gate``, whose arithmetic is
repeated here on other records (see ``gate``); (a') is the clause the plan adds. A run that was
kept as an error counts with its zeros. ``gain_change_above_zero`` is what the confirmation on
other seeds reads. ``measured_apart`` counts the pairs whose two runs come from different files:
their CPU was not measured side by side, and (c) says less than it seems to.

The command prints one JSON with the reading of every nominee. With several nominees it also
names the one ``selected``: the largest ``min_change`` (the smaller of the acquired and the gain
change) among those that meet (a') and (c) with ``min_change`` at least 0.005, or null.

``--feedback FILE`` writes, for a proposer, what the runs show category by category and instance
by instance. A proposer is shown the train kinds only, so feedback on any other category is
refused.
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from rsi6.experiments.dev_llm_eval import TRAIN

MARGIN = 0.005                 # (a): the least mean change of the acquired score and of the gain
UNTRAINED_FALL = 0.005         # (a'): the most the mean untrained score may fall
CPU_RATIO = 1.15               # (c)
RESAMPLES, LEVEL = 2000, 0.90  # (b): the point is 1 - LEVEL
GENERATOR_SEED = 600           # of the resampling; the one the gate of process d used
SCORES = ("untrained", "acquired", "gain")


def load(paths) -> list:
    out = []
    for path in paths:
        with open(path) as handle:
            out.append(json.load(handle))
    return out


def runs_of(evals, learner: str, categories) -> dict:
    """``(category, seed) -> run`` of one learner. The files must agree on the budget and on what the learner is,
    and hold no run twice."""
    evals = [evals] if isinstance(evals, dict) else list(evals)
    if len({json.dumps(e["budget"], sort_keys=True) for e in evals}) > 1:
        raise ValueError("the files were measured with different budgets")
    if len({json.dumps(e["learners"][learner], sort_keys=True) for e in evals if learner in e["learners"]}) > 1:
        raise ValueError(f"{learner!r} is not the same learner in every file")
    out = {}
    for e in evals:
        for r in e["runs"]:
            if r["learner"] == learner and r["category"] in categories:
                if (r["category"], r["seed"]) in out:
                    raise ValueError(f"{learner!r} has two runs of {r['category']} with seed {r['seed']}")
                out[(r["category"], r["seed"])] = r
    return out


def pairs(evals, nominee: str, incumbent: str, categories) -> tuple:
    """The runs of the incumbent and of the nominee that share a category and a seed, as two lists in one order
    (categories by name, seeds rising), and the number of runs left without a partner."""
    evals, categories = [evals] if isinstance(evals, dict) else list(evals), sorted(set(categories))
    base, other = runs_of(evals, incumbent, categories), runs_of(evals, nominee, categories)
    keys = sorted(set(base) & set(other))
    for c in categories:
        if not any(k[0] == c for k in keys):
            raise ValueError(f"no paired runs of {incumbent!r} and {nominee!r} on {c}")
    return [base[k] for k in keys], [other[k] for k in keys], len(set(base) ^ set(other))


def cpu_of(runs) -> float:
    return float(sum(r["cpu"]["acquire"] + r["cpu"]["apply"] for r in runs))


def gate(evals, nominee: str, incumbent: str, categories, seed: int = GENERATOR_SEED) -> dict:
    """The reading of one nominee against the incumbent on the given categories."""
    evals, categories = [evals] if isinstance(evals, dict) else list(evals), sorted(set(categories))
    base, other, unpaired = pairs(evals, nominee, incumbent, categories)
    origin = {id(r): k for k, e in enumerate(evals) for r in e["runs"]}
    index = {c: [k for k, r in enumerate(base) if r["category"] == c] for c in categories}
    change = {f: np.array([o[f] - b[f] for b, o in zip(base, other)]) for f in SCORES}
    # Mirrored from rsi6.meta.rounds (its gate() cannot be called here: it takes version records and a cache of
    # ledger runs, and these runs have neither). changes(): a mean change is the mean over the runs of a
    # category, then over the categories. gate(): the runs are resampled within each category, the categories
    # taken in one fixed order from one generator, and the bound is the (1 - level) quantile of the resampled
    # means; the CPU ratio is of the sums of acquire and apply over all runs. The tests hold this function
    # against rounds.gate on the same numbers.
    mean = {f: float(np.mean([change[f][idx].mean() for idx in index.values()])) for f in SCORES}
    rng = np.random.default_rng(seed)
    means = []
    for _ in range(RESAMPLES):
        means.append(np.mean([change["gain"][rng.choice(idx, size=len(idx))].mean() for idx in index.values()]))
    low = float(np.quantile(means, 1.0 - LEVEL))
    cpu = {"incumbent": cpu_of(base), "nominee": cpu_of(other)}
    cpu["ratio"] = cpu["nominee"] / max(cpu["incumbent"], 1e-9)
    clauses = {"a": bool(mean["acquired"] >= MARGIN and mean["gain"] >= MARGIN), "a_prime": bool(mean["untrained"] >= -UNTRAINED_FALL),
               "b": bool(low > 0.0), "c": bool(cpu["ratio"] <= CPU_RATIO)}
    per_category = {}
    for c, idx in index.items():
        mine, theirs = [base[k] for k in idx], [other[k] for k in idx]
        row = {"runs": len(idx), "incumbent": {f: float(np.mean([r[f] for r in mine])) for f in SCORES},
               "nominee": {f: float(np.mean([r[f] for r in theirs])) for f in SCORES},
               "change": {f: float(change[f][idx].mean()) for f in SCORES},
               "cpu": {"incumbent": cpu_of(mine), "nominee": cpu_of(theirs)},
               "errors": {"incumbent": sum(r["error"] is not None for r in mine), "nominee": sum(r["error"] is not None for r in theirs)}}
        row["cpu"]["ratio"] = row["cpu"]["nominee"] / max(row["cpu"]["incumbent"], 1e-9)
        per_category[c] = row
    return {"incumbent": incumbent, "nominee": nominee, "categories": categories, "runs": len(base), "unpaired": unpaired,
            "measured_apart": sum(origin[id(b)] != origin[id(o)] for b, o in zip(base, other)),
            "per_category": per_category, "mean_change": mean, "min_change": min(mean["acquired"], mean["gain"]),
            "gain_lower_bound": low, "gain_change_above_zero": bool(mean["gain"] > 0.0), "cpu": cpu,
            "errors": {who: sum(row["errors"][who] for row in per_category.values()) for who in ("incumbent", "nominee")},
            "clauses": clauses, "passes": bool(all(clauses.values())),
            "rules": {"margin": MARGIN, "untrained_fall": UNTRAINED_FALL, "cpu_ratio": CPU_RATIO, "resamples": RESAMPLES,
                      "point": round(1.0 - LEVEL, 6), "generator_seed": seed}}


def select(readings: dict):
    """Of several nominees read on the same categories: the one with the largest smaller change among those that
    keep the untrained score (a') and the CPU (c) and reach the margin; the first named wins a tie. ``None`` if
    there is none."""
    best = None
    for name, r in readings.items():
        if r["clauses"]["a_prime"] and r["clauses"]["c"] and r["min_change"] >= MARGIN:
            if best is None or r["min_change"] > readings[best]["min_change"]:
                best = name
    return best


# ---- what a proposer is told ----------------------------------------------------------------------
def _rows(head, rows) -> list:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]


def _units(runs, used: str, limit: str) -> str:
    have = [r["units"] for r in runs if r["units"] is not None]
    if not have:
        return "no run ended"
    a, b = float(np.mean([u[used] for u in have])), float(np.mean([u[limit] for u in have]))
    return f"{a:.0f} of {b:.0f} ({100.0 * a / max(b, 1e-9):.0f} %)"


def _category(name: str, row: dict, mine: list, theirs: list, incumbent: str, nominee: str) -> list:
    """The part of the feedback on one category: units, CPU, errors, and every fresh instance."""
    out = ["", f"## {name}", "", "Units a run used, on average, against its limit (the call that crosses a limit is counted too):", ""]
    for label, used, limit in (("acquiring", "train_used", "train_limit"), ("answering untrained", "test_untrained", "test_limit"),
                               ("answering with the capability", "test_acquired", "test_limit")):
        out.append(f"* {label}: {incumbent} {_units(mine, used, limit)}; {nominee} {_units(theirs, used, limit)}")
    out += ["", f"CPU: {incumbent} {row['cpu']['incumbent']:.1f} s, {nominee} {row['cpu']['nominee']:.1f} s."]
    errors = [f"* {who}, seed {r['seed']}: {r['error']}" for who, runs in ((incumbent, mine), (nominee, theirs)) for r in runs
              if r["error"] is not None]
    out += ["", "Runs that ended in an error (they count as 0):" + ("" if errors else " none.")] + ([""] + errors if errors else [])
    both = [(b, o) for b, o in zip(mine, theirs) if b["fresh_ids"] and b["fresh_ids"] == o["fresh_ids"]]
    both = [pair for pair in both if pair[0]["fresh_ids"] == both[0][0]["fresh_ids"]]
    if both:
        ids = both[0][0]["fresh_ids"]
        column = lambda k, field: np.mean([pair[k][field] for pair in both], axis=0)
        u0, u1, a0, a1 = column(0, "fresh_untrained"), column(1, "fresh_untrained"), column(0, "fresh_acquired"), column(1, "fresh_acquired")
        out += ["", f"Each fresh instance, mean over {len(both)} seeds:", ""]
        out += _rows(["instance", f"untrained: {incumbent}", nominee, f"acquired: {incumbent}", nominee, "change of acquired", "change of gain"],
                     [[i, f"{u0[k]:.4f}", f"{u1[k]:.4f}", f"{a0[k]:.4f}", f"{a1[k]:.4f}", f"{a1[k] - a0[k]:+.4f}",
                       f"{(a1[k] - u1[k]) - (a0[k] - u0[k]):+.4f}"] for k, i in enumerate(ids)])
    return out


def feedback(evals, nominee: str, incumbent: str, categories) -> str:
    """Markdown for a proposer: the two learners on each category (means, changes, CPU, units against the limits,
    errors) and on each fresh instance."""
    hidden = sorted(set(categories) - set(TRAIN))
    if hidden:
        raise ValueError("a proposer is shown the train kinds only: feedback is not written for " + ", ".join(hidden))
    reading = gate(evals, nominee, incumbent, categories)
    base, other, _ = pairs(evals, nominee, incumbent, categories)
    mean, cpu = reading["mean_change"], reading["cpu"]
    met = {k: "met" if v else "not met" for k, v in reading["clauses"].items()}
    out = [f"# {nominee} against {incumbent}", "",
           f"Paired runs (the same category and seed): {reading['runs']}. A change is {nominee} minus {incumbent}; a mean change is the "
           "mean over the seeds of a category, then over the categories.", "",
           f"* (a) acquired {mean['acquired']:+.4f} and gain {mean['gain']:+.4f}, both to be at least {MARGIN:+.3f}: {met['a']}",
           f"* (a') untrained {mean['untrained']:+.4f}, not to be below {-UNTRAINED_FALL:+.3f}: {met['a_prime']}",
           f"* (b) the 10 % point of the gain change over resampled seeds, {reading['gain_lower_bound']:+.4f}, to be above 0: {met['b']}",
           f"* (c) CPU {cpu['nominee']:.1f} s against {cpu['incumbent']:.1f} s, ratio {cpu['ratio']:.2f}, to be at most {CPU_RATIO}: {met['c']}",
           ""]
    rows = []
    for c, row in reading["per_category"].items():
        scores = [x for f in SCORES for x in (f"{row['incumbent'][f]:.4f}", f"{row['nominee'][f]:.4f}", f"{row['change'][f]:+.4f}")]
        rows.append([c, row["runs"]] + scores + [f"{row['cpu']['ratio']:.2f}"])
    out += _rows(["category", "runs"] + [f"{f}: {who}" for f in SCORES for who in (incumbent, nominee, "change")] + ["CPU ratio"], rows)
    for c, row in reading["per_category"].items():
        out += _category(c, row, [r for r in base if r["category"] == c], [r for r in other if r["category"] == c], incumbent, nominee)
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--eval", action="append", required=True, metavar="FILE", help="a file written by dev_llm_eval (repeatable)")
    parser.add_argument("--incumbent", default="d1")
    parser.add_argument("--nominee", action="append", required=True, help="repeatable")
    parser.add_argument("--categories", required=True, help="separated by commas")
    parser.add_argument("--out", default=None, help="write the JSON here as well")
    parser.add_argument("--feedback", default=None, metavar="FILE", help="write the feedback for a proposer (train kinds only)")
    args = parser.parse_args(argv)
    evals, categories = load(args.eval), args.categories.split(",")
    try:
        readings = {name: gate(evals, name, args.incumbent, categories) for name in args.nominee}
        text = "\n".join(feedback(evals, name, args.incumbent, categories) for name in args.nominee) if args.feedback else None
    except (KeyError, ValueError) as error:
        raise SystemExit(f"read_llm_gate: {error}")
    result = {"incumbent": args.incumbent, "categories": sorted(set(categories)), "readings": readings}
    if len(args.nominee) > 1:
        result["selected"] = select(readings)
    print(json.dumps(result, indent=1))
    for path, content in ((args.out, json.dumps(result, indent=1) + "\n"), (args.feedback, text)):
        if path:
            with open(path, "w") as handle:
                handle.write(content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
