"""Process L, from generation 2 on: the learned part of two learners, each against its own best
answer with nothing learned.

    python -m rsi6.experiments.read_llm_learned --eval FILE [--eval FILE ...] --incumbent X --incumbent-controls A,B \
        --nominee Y --nominee-controls C,D --categories a,b,c [--sources FILE] [--out FILE]

Nothing is measured here. The files are those ``dev_llm_eval`` wrote.

Why this and not ``read_llm_null``. Clause (d) of generation 1 subtracted from the nominee's
acquired score the score of one control, its way of answering with nothing learned. On one gate
kind that control answered far worse than the untrained answer, and the learned part read that
way was large for that reason (``rsi6/results/process_l_20261201/README.md``). A learner that has
learned nothing can always give its untrained answer. So here, for **each** of the two learners
and each category, what is subtracted is the best answer that learner's code gives with nothing
learned: of its own untrained answer and of its controls' acquired answers, the one with the
largest mean over the runs read (the untrained answer wins a tie, then the controls in the order
named). A learner with no control is read against its untrained answer, which is its gain.

* the **learned part** of a learner, run by run, is its acquired score minus the score of that
  source on the same category and seed;
* the **learned change** is the nominee's learned part minus the incumbent's;
* a mean is over the seeds of a category, then over the categories, as in ``read_llm_gate``;
* clause (L): the mean learned change is at least 0.005, and its 10 % point over 2000 resamples of
  the seeds within each category is above 0.

``--sources FILE`` takes the sources from an earlier reading (the one of the deciding seeds) in
place of choosing them here: the confirmation is read with the sources the deciding seeds chose.
Only runs that both learners and all their controls share (the same category and seed) are read.
A run kept as an error counts with its zeros.
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from rsi6.experiments.read_llm_gate import GENERATOR_SEED, LEVEL, MARGIN, RESAMPLES, load, runs_of

UNTRAINED = "untrained"


def reading(evals, nominee: str, incumbent: str, controls: dict, categories, sources=None, seed: int = GENERATOR_SEED) -> dict:
    """``controls`` maps each of the two learners to the names of its controls (possibly none). ``sources``, if
    given, maps each learner to ``{category: source}``, a source being ``"untrained"`` or one of its controls."""
    evals, categories = [evals] if isinstance(evals, dict) else list(evals), sorted(set(categories))
    controls = {who: list(controls.get(who, [])) for who in (incumbent, nominee)}
    names = [incumbent, nominee] + controls[incumbent] + controls[nominee]
    if nominee == incumbent or len(set(names)) != len(names) or UNTRAINED in names:
        raise ValueError("the incumbent, the nominee and every control are named once each, and none is called 'untrained'")
    runs = {name: runs_of(evals, name, categories) for name in names}
    keys = sorted(set.intersection(*(set(r) for r in runs.values())))
    index = {c: [k for k, key in enumerate(keys) if key[0] == c] for c in categories}
    for c, idx in index.items():
        if not idx:
            raise ValueError(f"no run of {c} is shared by the two learners and their controls")
    column = lambda name, field: np.array([runs[name][key][field] for key in keys])
    mean = lambda x: float(np.mean([x[idx].mean() for idx in index.values()]))
    read, base, learned = {}, {}, {}
    for who in (incumbent, nominee):
        offered = {UNTRAINED: column(who, "untrained")}
        offered.update({name: column(name, "acquired") for name in controls[who]})
        read[who], base[who] = {}, np.zeros(len(keys))
        for c, idx in index.items():
            if sources is not None:
                source = sources[who][c]
                if source not in offered:
                    raise ValueError(f"{source!r} is neither the untrained answer nor a control of {who!r}")
            else:
                source = max(offered, key=lambda name: float(offered[name][idx].mean()))     # the first named wins a tie
            read[who][c] = source
            base[who][idx] = offered[source][idx]
        learned[who] = column(who, "acquired") - base[who]
    change = learned[nominee] - learned[incumbent]
    rng = np.random.default_rng(seed)                            # resampled as the gate resamples the gain change
    means = [np.mean([change[rng.choice(idx, size=len(idx))].mean() for idx in index.values()]) for _ in range(RESAMPLES)]
    low = float(np.quantile(means, 1.0 - LEVEL))
    per_category = {}
    for c, idx in index.items():
        row = {"runs": len(idx)}
        for label, who in (("incumbent", incumbent), ("nominee", nominee)):
            row[label] = {"untrained": float(column(who, "untrained")[idx].mean()), "acquired": float(column(who, "acquired")[idx].mean()),
                          "controls": {name: float(column(name, "acquired")[idx].mean()) for name in controls[who]},
                          "source": read[who][c], "nothing_learned": float(base[who][idx].mean()), "learned": float(learned[who][idx].mean())}
        row["learned_change"] = float(change[idx].mean())
        row["acquired_change"] = row["nominee"]["acquired"] - row["incumbent"]["acquired"]
        row["errors"] = {name: sum(runs[name][keys[k]]["error"] is not None for k in idx) for name in names}
        per_category[c] = row
    return {"incumbent": incumbent, "nominee": nominee, "controls": controls, "sources": read, "sources_given": sources is not None,
            "categories": categories, "runs": len(keys), "unshared": len(set.union(*(set(r) for r in runs.values()))) - len(keys),
            "per_category": per_category,
            "mean": {"learned_incumbent": mean(learned[incumbent]), "learned_nominee": mean(learned[nominee]), "learned_change": mean(change),
                     "acquired_change": mean(column(nominee, "acquired") - column(incumbent, "acquired")),
                     "untrained_change": mean(column(nominee, "untrained") - column(incumbent, "untrained"))},
            "learned_change_lower_bound": low, "learned_change_above_zero": bool(mean(change) > 0.0),
            "clause_learned": bool(mean(change) >= MARGIN and low > 0.0),
            "errors": {name: sum(r["error"] is not None for r in runs[name].values()) for name in names},
            "rules": {"margin": MARGIN, "resamples": RESAMPLES, "point": round(1.0 - LEVEL, 6), "generator_seed": seed}}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--eval", action="append", required=True, metavar="FILE", help="a file written by dev_llm_eval (repeatable)")
    parser.add_argument("--incumbent", required=True)
    parser.add_argument("--incumbent-controls", default="", help="separated by commas; may be empty")
    parser.add_argument("--nominee", required=True)
    parser.add_argument("--nominee-controls", default="", help="separated by commas; may be empty")
    parser.add_argument("--categories", required=True, help="separated by commas")
    parser.add_argument("--sources", default=None, metavar="FILE", help="an earlier reading whose sources are used (the confirmation)")
    parser.add_argument("--out", default=None, help="write the JSON here as well")
    args = parser.parse_args(argv)
    names = lambda text: [x for x in text.split(",") if x]
    controls = {args.incumbent: names(args.incumbent_controls), args.nominee: names(args.nominee_controls)}
    sources = None
    try:
        if args.sources:
            with open(args.sources) as handle:
                sources = json.load(handle)["sources"]
        result = reading(load(args.eval), args.nominee, args.incumbent, controls, args.categories.split(","), sources=sources)
    except (KeyError, ValueError) as error:
        raise SystemExit(f"read_llm_learned: {error}")
    print(json.dumps(result, indent=1))
    if args.out:
        with open(args.out, "w") as handle:
            handle.write(json.dumps(result, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
