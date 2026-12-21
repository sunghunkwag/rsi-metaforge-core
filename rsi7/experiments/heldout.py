"""Rules on kinds of problem no rule was improved on.

    python -m rsi7.experiments.heldout --out FILE --rules name=path.json:generation ... \
        --hand sepcma snes hill openai --panel sealed|dev [--instances 12 --analytic 150 --part 0 --parts 1]

Two panels of the same shape: analytic families run in C (``analytic`` problems per family), and
categories of ``rsi7/kinds.py`` (``instances`` problem instances per category, one run each).
Every rule sees the same instances and the same seeds. ``--part k --parts n`` runs every n-th
category so that two processes can share the work.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from .. import engine as E
from .. import kinds as K
from .. import loop as LP
from .improver_test import rule_at
from .run_loops import HAND


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--rules", nargs="*", default=[])
    ap.add_argument("--hand", nargs="*", default=[])
    ap.add_argument("--panel", choices=("sealed", "dev"), required=True)
    ap.add_argument("--instances", type=int, default=12)
    ap.add_argument("--analytic", type=int, default=150)
    ap.add_argument("--instances-key", type=int, default=81, help="81: the instances RSI-7 read; another key draws new instances of the same categories and families")
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=1)
    a = ap.parse_args(argv)

    rules = {}
    for spec in a.rules:
        name, rest = spec.split("=", 1)
        path, gen = rest.rsplit(":", 1)
        rules[name] = E.Rule.learned(rule_at(path, int(gen)))
    for h in a.hand:
        rules["hand:" + h] = HAND[h]()
    key = a.instances_key if a.panel == "sealed" else 83
    out = {"panel": a.panel, "rules": list(rules), "analytic": {}, "categories": {}, "cpu": {n: 0.0 for n in rules}}
    t0 = time.time()

    if a.part == 0:
        families = E.SEALED_ANALYTIC if a.panel == "sealed" else E.DEV_FAMILIES
        tasks = E.draw_tasks(LP.stream(key, 1), families, a.analytic)
        out["analytic_tasks"] = {"fam": tasks.fam.tolist(), "dim": tasks.dim.tolist(), "N": tasks.N.tolist(), "T": tasks.T.tolist()}
        for name, rule in rules.items():
            c0 = time.process_time()
            out["analytic"][name] = E.scores(rule, tasks).tolist()
            out["cpu"][name] += time.process_time() - c0
        print(f"analytic families {[E.FAMILY_NAMES[f] for f in families]}: done, {time.time() - t0:.0f} s", flush=True)

    table = K.SEALED if a.panel == "sealed" else K.DEV
    cats = [c for cs in table.values() for c in cs]
    for i, cat in enumerate(cats):
        if i % a.parts != a.part:
            continue
        res = {name: [] for name in rules}
        start = []
        for inst in range(a.instances):
            prob = K.make(cat, LP.stream(key, 2, inst))
            for name, rule in rules.items():
                c0 = time.process_time()
                r = K.run(rule, prob, seed=LP.stream(key, 3, inst))
                out["cpu"][name] += time.process_time() - c0
                res[name].append(r["report"])
            start.append(r["start"])
        out["categories"][cat] = {"kind": K.kind_of(cat), "start": start, "report": res}
        print(f"{cat:18s} done, {time.time() - t0:.0f} s", flush=True)
    out["wall"] = time.time() - t0
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out))
    print("wrote", a.out, flush=True)


if __name__ == "__main__":
    main()
