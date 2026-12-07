"""The loop of the study of 2026-12-08: the learner's model of itself, made by verification.

    python -m rsi6.experiments.dev_selfexp_loop blank --categories binpacking,jobshop --seeds 906001-906096 \
        --out run_out/gen1_a.json [--workers 4]
    python -m rsi6.experiments.dev_selfexp_loop expect --category binpacking --records <folder of gen1_*.json> \
        --out run_out/gen2_binpacking.json [--seeds 906001-906048] [--workers 4]
    python -m rsi6.experiments.dev_selfexp_loop make --records <folder of gen1_*.json and gen2_*.json> \
        --model rsi6/selfexp/model_g.json --out <reading.json>

Two generations of *verification runs* of ``rsi6/selfexp/learner_se.py`` (runs in which the
learner is told where to start and what to deploy, so that their outcomes say whether a belief
would have been right), on kinds that are free for development and are not in the panel the
model is tested on afterwards (``HELD``, refused here):

1. ``blank``. No model. On every kind and seed the learner searches from the incumbent's start
   and deploys what it learned whatever its evidence says (``learned``).
2. ``expect``, kind by kind. For the kind ``k`` the ends of *the other kinds* are made from the
   first generation's runs (``consolidate.ends``), so that ``k`` is a kind those ends have not
   seen. On ``k`` and the first generation's seeds the learner then makes its first check and
   starts at the best end it found, whatever the evidence: it deploys that end without any
   search (``m``), or searches from it and deploys what it learned (``m_learned``). And it makes
   the first check and starts at the incumbent's weights all the same, searches and deploys what
   it learned (``p_learned``: what the first check costs when it is not believed). The incumbent
   itself is measured on the same seeds (``d1``), so that the estimate below can also be read
   against it.

``make``: the model, from these runs and from nothing else (and, beside it, the same model without
its ends, ``<model>_gate.json``). The ends of all verified kinds (first
those that paid on a kind other than their own in the second generation, then by the t of their
verification); the gate, a regression of the gain of deploying what was learned on the evidence
the learner had; and the threshold of the first check above which starting at the end it found
paid. ``evaluate`` says what the whole procedure would have deployed on each kind with the gate
and the threshold fitted without that kind's runs (its ends never saw it), against the blank
procedure and against the incumbent: an estimate from the loop's own runs, written beside the
model, and no test.

Every run is ``rsi6.kernel.run.measure`` unchanged, the registrations' run budget, purpose
``development``, in a process forked for it; nothing is written to a ledger.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing
import os
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np

from rsi6.environments import fresh
from rsi6.experiments.dev_llm_eval import check, seeds_of
from rsi6.kernel import run
from rsi6.learner import plug
from rsi6.selfexp import consolidate

HELD = ("quadratic", "projects", "clique")        # the panel the model is tested on: never read here
PAID_RUNS, PAID_T = 8, 2.0                        # an end paid on a kind: the best of the first check in at least 8 runs, t at least 2
PROBES = {"learned": {"START": None, "MODE": "learned", "SEARCH": True},
          "m": {"START": "m", "MODE": "start", "SEARCH": False},
          "m_learned": {"START": "m", "MODE": "learned", "SEARCH": True},
          "p_learned": {"START": "p0", "MODE": "learned", "SEARCH": True}}
WRAPPER = '''from rsi6.selfexp.learner_se import SelfExpecting


class Learner(SelfExpecting):
    MODEL = {model!r}
    EXPECTED = {expected!r}
    START = {START!r}
    MODE = {MODE!r}
    SEARCH = {SEARCH!r}
'''


def say(*parts) -> None:
    print(time.strftime("%H:%M:%S"), *parts, flush=True)


def canonical(model: dict) -> bytes:
    return (json.dumps(model, indent=1, sort_keys=True) + "\n").encode()


def model_of(ends: list, start=None, gate=None) -> dict:
    return {"ends": [dict(end) for end in ends], "start": start, "gate": gate}


def wrapper(folder: str, name: str, probe: dict, model: dict | None) -> dict:
    """The version record of the learner in the given verification mode with the given model (a file of ``folder``)."""
    path, expected = None, None
    if model is not None:
        raw = canonical(model)
        expected = hashlib.sha256(raw).hexdigest()
        path = os.path.join(folder, f"{name}.json")
        with open(path, "wb") as handle:
            handle.write(raw)
    source = os.path.join(folder, f"{name}.py")
    with open(source, "w") as handle:
        handle.write(WRAPPER.format(model=path, expected=expected, **probe))
    return plug.version(name, source)


def _measure(task) -> dict:
    probe, category, version, seed = task
    started = time.process_time()
    row = {"probe": probe, "category": category, "seed": int(seed)}
    try:
        record = run.measure({"env": category, "version": version, "seed": int(seed), "budget": dict(run.BUDGET),
                              "purpose": "development"})["record"]
        report = {k: v for k, v in record["report"].items() if k != "descriptors"}
        return dict(row, untrained=record["untrained"], acquired=record["acquired"], cpu=record["cpu"], report=report, error=None)
    except KeyboardInterrupt:
        raise
    except BaseException as error:                               # noqa: BLE001
        return dict(row, untrained=0.0, acquired=0.0, cpu={"acquire": round(time.process_time() - started, 3), "apply": 0.0},
                    report={}, error=f"{type(error).__name__}: {error}")


def measure(tasks, workers: int) -> list:
    if workers > 1 and len(tasks) > 1:
        with multiprocessing.get_context("fork").Pool(workers, maxtasksperchild=1) as pool:
            return pool.map(_measure, tasks, chunksize=1)
    return [_measure(task) for task in tasks]


# ---- the model, from the runs -----------------------------------------------------------------------
def _index(rows, probe: str) -> dict:
    return {(r["category"], r["seed"]): r for r in rows if r["probe"] == probe and r["error"] is None}


def _deployed(row: dict, start_outcome: float, gate) -> float:
    """The outcome of the run had the gate decided: what was learned if the gate trusts the evidence, else the start."""
    evidence = row["report"].get("evidence")
    if evidence is None:
        return start_outcome
    trust = consolidate.predict(gate, evidence) > 0.0 if gate is not None else evidence["held"] > 0
    return row["acquired"] if trust else start_outcome


def parts(rows, leave_out=()) -> dict:
    """The gate and the first check's threshold, from the rows of the kinds that are not in ``leave_out``."""
    rows = [r for r in rows if r["category"] not in leave_out and r["error"] is None]
    at_m = {key: r["acquired"] for key, r in _index(rows, "m").items()}
    table = consolidate.gate_rows([r for r in rows if r["probe"] in ("learned", "p_learned", "m_learned")], at_m)
    gate = consolidate.fit_gate(table) if table else None
    # the first check: what starting at the end it found led to, against what starting at the incumbent's weights led
    # to after the same check, each as this gate would have deployed
    kept, moved = _index(rows, "p_learned"), _index(rows, "m_learned")
    pairs = []
    for key, r in moved.items():
        if key in kept and key in at_m and "expectation_evidence" in r["report"]:
            pairs.append((key[0], r["report"]["expectation_evidence"], _deployed(kept[key], kept[key]["untrained"], gate),
                          _deployed(r, at_m[key], gate)))
    return {"gate": gate, "start": consolidate.start_rule(pairs) if pairs else None}


def paid(rows, orders: dict) -> dict:
    """``{source kind: [kinds it paid on]}``. An end paid on a kind (not its own: it was never tried there) if it was
    the best of the first check in at least ``PAID_RUNS`` of that kind's runs and deploying it without any search
    gained over the untrained answers there with a t of at least ``PAID_T``."""
    out = {}
    for kind, runs in consolidate.by_kind([r for r in rows if r["probe"] == "m" and r["error"] is None]).items():
        gains = {}
        for r in runs:
            best = r["report"].get("first_check", {}).get("best")
            if best is not None and r["report"]["start"] == "m":
                gains.setdefault(orders[kind][best], []).append(r["acquired"] - r["untrained"])
        for source, g in gains.items():
            g = np.array(g)
            sd = float(g.std(ddof=1)) if len(g) > 1 else 0.0
            if len(g) >= PAID_RUNS and g.mean() > 0 and (sd == 0.0 or g.mean() / (sd / math.sqrt(len(g))) >= PAID_T):
                out.setdefault(source, []).append(kind)
    return {k: sorted(v) for k, v in sorted(out.items())}


def make(rows, orders: dict) -> tuple:
    """``(model, notes)``: the model from all rows, and how it was made. ``orders[kind]`` is the order of the source
    kinds whose ends were tried on ``kind`` in the second generation."""
    found = consolidate.ends([r for r in rows if r["probe"] == "learned" and r["error"] is None])
    record = paid(rows, orders)
    order = sorted(found["order"], key=lambda k: (-len(record.get(k, [])), found["order"].index(k)))
    fitted = parts(rows)
    start = {"threshold": fitted["start"]["threshold"]} if fitted["start"] is not None else None
    gate = {k: fitted["gate"][k] for k in ("features", "learned")} if fitted["gate"] is not None else None
    model = model_of([found["ends"][k] for k in order], start, gate)
    return model, {"kinds": found["kinds"], "ends": {k: found["ends"][k] for k in order}, "order": order, "paid": record,
                   "start": fitted["start"], "gate": fitted["gate"]}


def evaluate(rows) -> dict:
    """What the procedure would have deployed on each kind with the gate and the threshold fitted without that kind
    (its ends never saw it), against the blank procedure and against the incumbent, per seed."""
    kinds = sorted({r["category"] for r in rows})
    out = {}
    for kind in kinds:
        fitted = parts(rows, leave_out=(kind,))
        mine = [r for r in rows if r["category"] == kind and r["error"] is None]
        blank, at_m, moved, kept = _index(mine, "learned"), _index(mine, "m"), _index(mine, "m_learned"), _index(mine, "p_learned")
        incumbent = _index(mine, "d1")
        threshold = fitted["start"]["threshold"] if fitted["start"] is not None else None
        diffs, against_d1, believed, trusted, blank_trusted = [], [], 0, 0, 0
        for key, b in sorted(blank.items()):
            if kept and key not in kept:                                                # a seed the second generation did not measure
                continue
            base = _deployed(b, b["untrained"], None)                                   # the blank procedure
            r, p = moved.get(key), kept.get(key, b)
            e = r["report"].get("expectation_evidence") if r is not None else None
            if r is not None and key in at_m and e is not None and threshold is not None and e >= threshold:
                value = _deployed(r, at_m[key]["acquired"], fitted["gate"])
                believed += 1
                trusted += int(value == r["acquired"] and value != at_m[key]["acquired"])
            else:
                value = _deployed(p, p["untrained"], fitted["gate"])
                trusted += int(value == p["acquired"] and value != p["untrained"])
            blank_trusted += int(base == b["acquired"] and base != b["untrained"])
            diffs.append(value - base)
            if key in incumbent:
                against_d1.append((value - incumbent[key]["acquired"], base - incumbent[key]["acquired"]))
        d = np.array(diffs)
        out[kind] = {"runs": len(d), "mean": float(d.mean()) if len(d) else 0.0,
                     "se": float(d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else 0.0,
                     "against_d1": float(np.mean([x for x, _ in against_d1])) if against_d1 else None,
                     "blank_against_d1": float(np.mean([y for _, y in against_d1])) if against_d1 else None,
                     "believed": believed, "trusted": trusted, "blank_trusted": blank_trusted, "threshold": threshold,
                     "gate": fitted["gate"]["learned"] if fitted["gate"] is not None else None}
    means = [out[k]["mean"] for k in kinds]
    out["all"] = {"mean_of_kinds": float(np.mean(means)) if means else 0.0, "kinds_up": int(sum(m > 0 for m in means)),
                  "kinds_down": int(sum(m < 0 for m in means))}
    for field in ("against_d1", "blank_against_d1"):
        values = [out[k][field] for k in kinds if out[k][field] is not None]
        out["all"][field] = float(np.mean(values)) if values else None
    return out


# ---- the generations ------------------------------------------------------------------------------------
def _open(categories) -> list:
    categories = check(categories)
    if any(c in HELD for c in categories):
        raise SystemExit(f"{sorted(set(categories) & set(HELD))}: the panel the model is tested on is not read by the loop")
    plug.install()
    fresh.install()
    return categories


def _write(out: str, result: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out + ".part", "w") as handle:
        json.dump(result, handle)
    os.replace(out + ".part", out)


def read(folder: str, generation: str) -> list:
    """The files ``<generation>_*.json`` of the folder, in the order of their names."""
    return [json.load(open(os.path.join(folder, name))) for name in sorted(os.listdir(folder))
            if name.startswith(generation + "_") and name.endswith(".json")]


def rows_of(files) -> list:
    return [row for data in files for row in data["rows"]]


def blank(categories, seeds, out: str, workers: int) -> dict:
    categories = _open(categories)
    folder = os.path.join(os.path.dirname(os.path.abspath(out)), "loop_models")
    os.makedirs(folder, exist_ok=True)
    version = wrapper(folder, "se_learned", PROBES["learned"], None)
    result = {"generation": 1, "categories": categories, "seeds": [int(s) for s in seeds], "budget": dict(run.BUDGET),
              "probes": {"learned": PROBES["learned"]}, "rows": []}
    for kind in categories:                                        # written again after every kind
        result["rows"] += measure([("learned", kind, version, s) for s in seeds], workers)
        _write(out, result)
        row = consolidate.verified([r for r in result["rows"] if r["error"] is None and r["category"] == kind]).get(kind)
        say(f"{kind}: {row}")
    result["errors"] = sum(r["error"] is not None for r in result["rows"])
    _write(out, result)
    return result


def expect(category: str, records: str, out: str, workers: int, only=None) -> dict:
    category = _open([category])[0]
    first = [r for r in rows_of(read(records, "gen1")) if r["error"] is None]
    seeds = sorted({r["seed"] for r in first if r["category"] == category and (only is None or r["seed"] in only)})
    if not seeds:
        raise SystemExit(f"{category}: no first-generation runs in {records}")
    found = consolidate.ends(first, leave_out=(category,))
    folder = os.path.join(os.path.dirname(os.path.abspath(out)), "loop_models")
    os.makedirs(folder, exist_ok=True)
    result = {"generation": 2, "category": category, "seeds": seeds, "budget": dict(run.BUDGET),
              "probes": dict({k: PROBES[k] for k in ("m", "m_learned", "p_learned")}, d1="the incumbent"),
              "order": found["order"], "ends": found["ends"], "kinds": found["kinds"], "rows": []}
    say(f"{category}: the ends of {found['order']}")
    model = model_of([found["ends"][k] for k in found["order"]])
    for probe in ("d1", "m", "m_learned", "p_learned"):
        version = plug.incumbent("d1") if probe == "d1" else wrapper(folder, f"se_{probe}_{category}", PROBES[probe], model)
        result["rows"] += measure([(probe, category, version, s) for s in seeds], workers)
        _write(out, result)
        say(f"{category}: {probe}: acquired {np.mean([r['acquired'] for r in result['rows'] if r['probe'] == probe]):.4f}")
    result["errors"] = sum(r["error"] is not None for r in result["rows"])
    _write(out, result)
    return result


def made(records: str, model_path: str, out: str) -> dict:
    second = read(records, "gen2")
    rows = rows_of(read(records, "gen1")) + rows_of(second)
    orders = {data["category"]: data["order"] for data in second}
    model, notes = make(rows, orders)
    raw = canonical(model)
    result = {"rows": len(rows), "errors": sum(r["error"] is not None for r in rows), "model": model,
              "model_sha256": hashlib.sha256(raw).hexdigest(), "notes": notes, "left_one_out": evaluate(rows)}
    os.makedirs(os.path.dirname(os.path.abspath(model_path)), exist_ok=True)
    with open(model_path, "wb") as handle:
        handle.write(raw)
    # the same model without its ends, for a reading of what the gate does alone
    gate_only = canonical(model_of([], None, model["gate"]))
    result["gate_only_sha256"] = hashlib.sha256(gate_only).hexdigest()
    with open(os.path.splitext(model_path)[0] + "_gate.json", "wb") as handle:
        handle.write(gate_only)
    _write(out, result)
    say("model", result["model_sha256"], "rows", result["rows"], "errors", result["errors"])
    for kind, row in result["left_one_out"].items():
        if kind != "all":
            say(f"  {kind}: left out, against blank {row['mean']:+.4f} (se {row['se']:.4f}), believed {row['believed']} of {row['runs']}")
    say(f"  mean of kinds {result['left_one_out']['all']['mean_of_kinds']:+.4f}")
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("blank")
    p.add_argument("--categories", required=True)
    p.add_argument("--seeds", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    p = sub.add_parser("expect")
    p.add_argument("--category", required=True)
    p.add_argument("--records", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--seeds", default=None, help="only these of the kind's first-generation seeds")
    p.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    p = sub.add_parser("make")
    p.add_argument("--records", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.command == "blank":
        result = blank(args.categories.split(","), seeds_of(args.seeds), args.out, args.workers)
    elif args.command == "expect":
        result = expect(args.category, args.records, args.out, args.workers, set(seeds_of(args.seeds)) if args.seeds else None)
    else:
        result = made(args.records, args.model, args.out)
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
