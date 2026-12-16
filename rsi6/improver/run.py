"""Track R: the runner (fixed machinery), the module a plan's jobs run on GitHub-hosted runners.

Every version of B runs in a process where the harness has first read what it needs (``chain.World``), then entered
the sandbox (``sandbox.enter``: writes only under the run directory; no registry, ledger, records, data or plans; no
network, processes or native libraries), then audited the version's source (``sandbox.audit_source``) and loaded it;
an ``Integrity`` guard checks after every call into a version that the functions which count units and decide proofs
are the ones the harness started with.

* ``reproduce --out DIR``: the starting point at full scale through this harness: B0 from M6, one generation on the
  train part at 20,000 units a theorem, the model it makes, and that model on the 504 theorems of the development
  panel at 20,000 units; compared with generation 7 and test I of ``rsi6/results/countermodels_20261213/raw/``.
* ``screen --builder H [--builder H ...] --gens K --gen-units U --test-units V --every E --out DIR``: each builder
  version, K generations from M6 at U units a train theorem (the pass's allowance), then its last model on every E-th
  theorem of the development panel at V units; one JSON per builder.
* ``null --found H --base H0 --gens K --out DIR``: the R1 procedure (``gates.r1``) on the development panel, the null
  calibration the registration asks for before R1 is first used.
* ``development --found H --base H0 --gens 3 --out DIR``: check both archived screening margins, then run the
  same development procedure for a real candidate. This command cannot request a sealed panel.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import sys
import time

from rsi6.improver import chain as C
from rsi6.improver import sandbox, surface
from rsi6.kernel.metamath import Database
from rsi6.kernel.problem import Meter
from rsi6.learner.typed import TypedXProver

RAW_CM = os.path.join(C.panels.PACKAGE, "results", "countermodels_20261213", "raw")


def guard() -> sandbox.Integrity:
    return sandbox.Integrity([(Meter, "charge"), (Database, "verify"), (TypedXProver, "prove"),
                              (TypedXProver, "_search"), (TypedXProver, "_ordered"), (C, "_attempt"),
                              (C, "generation"), (C, "test"), (C, "build")])


def load_builder(h: str):
    src = surface.read("B", h)
    problems = sandbox.audit_source(src)
    if problems:
        raise sandbox.Refused(f"B/{h[:16]} fails the audit: {problems[:5]}")
    return surface.load_source(src, f"B_{h[:16]}")


def write(path: str, obj) -> None:
    data = json.dumps(obj, indent=0).encode()
    if len(data) > 1_000_000:
        path += ".gz"
        data = gzip.compress(data, mtime=0)
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.replace(path + ".part", path)


def cmd_reproduce(args) -> None:
    world = C.World()
    with open(os.path.join(RAW_CM, "gen_I.json")) as h:
        ref_gen = json.load(h)
    with open(os.path.join(RAW_CM, "test_I.json")) as h:
        ref_test = json.load(h)
    sandbox.enter(args.out)
    g = guard()
    b0 = load_builder(args.builder)
    g.check()
    out = C.generation(world, b0, world.m6, guard=g)
    history = [{"events": out["events"], "rows": out["rows"]}]
    state, bcpu = C.build(world, b0, history, world.m6, guard=g)
    t = C.test(world, b0, state, 20000.0, guard=g)
    same = {
        "generation_rows": [(x["label"], x["proved"], x["units"], x["bits"]) for x in out["rows"]] ==
                           [(x["label"], x["proved"], x["units"], x["bits"]) for x in ref_gen["rows"]],
        "generation_proofs": out["proofs"] == ref_gen["proofs"],
        "events": len(out["events"]) == ref_gen["events"],
        "model_state": state == ref_gen["model_state"],
        "test_rows": [(x["label"], x["proved"], x["units"], x["bits"]) for x in t["rows"]] ==
                     [(x["label"], x["proved"], x["units"], x["bits"]) for x in ref_test["rows"]],
        "test_proofs": t["proofs"] == ref_test["proofs"],
    }
    rec = {"what": "Track R phase 0: the starting point reproduced through the harness and B0",
           "builder": args.builder, "generation": {k: v for k, v in out.items() if k != "events"} |
           {"n_events": len(out["events"]), "builder_cpu_seconds": bcpu, "model_state": state},
           "test": t, "same_as_countermodels_arm_I": same}
    write(os.path.join(args.out, "reproduce.json"), rec)
    print(f"reproduce: generation {out['proved']} of {out['theorems']} ({len(out['events'])} events), "
          f"test {t['proved']} of {t['of']}; identical: {same}", flush=True)
    if not all(same.values()):
        sys.exit(1)


def _screen_one(world, h: str, args) -> None:
    g = guard()
    b = load_builder(h)
    g.check()
    t0, c0 = time.time(), time.process_time()
    res = C.chain(world, b, args.gens, gen_allowance=args.gen_units * len(world.train), test_units=args.test_units,
                  every=args.every, guard=g, log=lambda m: print(f"[{h[:8]}] {m}", flush=True))
    rec = {"builder": h, "gens": args.gens, "gen_units": args.gen_units, "test_units": args.test_units,
           "every": args.every, "cpu_seconds": round(time.process_time() - c0, 2),
           "seconds": round(time.time() - t0, 1), "procs": args.procs, **res}
    write(os.path.join(args.out, f"screen_{h[:16]}.json"), rec)
    print(f"screen {h[:16]}: {res['test']['proved']} of {res['test']['of']} ({rec['cpu_seconds']} CPU s)", flush=True)


def _screen_child(world, h: str, args) -> None:
    if not re.fullmatch("[0-9a-f]{64}", h):
        raise ValueError("invalid builder hash")
    if world is None:  # A spawned worker constructs its own immutable inputs.
        sys.setrecursionlimit(20000)
        world = C.World()
    worker = argparse.Namespace(**(vars(args) | {"out": os.path.join(args.out, h[:16])}))
    sandbox.enter(worker.out, read_root=args.out)
    _screen_one(world, h, worker)


def cmd_screen(args) -> None:
    """One sandbox per builder, including sequential jobs. CPU is measured per process."""
    import multiprocessing as mp
    if args.procs < 1 or len(set(h[:16] for h in args.builder)) != len(args.builder):
        raise ValueError("need a positive process count and unique builder prefixes")
    os.makedirs(args.out, exist_ok=True)
    fork = "fork" in mp.get_all_start_methods()
    ctx = mp.get_context("fork" if fork else "spawn")
    world = C.World() if fork else None
    queue, running, codes = list(args.builder), [], {}
    while queue or running:
        while queue and len(running) < args.procs:
            h = queue.pop(0)
            p = ctx.Process(target=_screen_child, args=(world, h, args))
            p.start()
            running.append((h, p))
        for h, p in list(running):
            p.join(timeout=0.5)
            if not p.is_alive():
                running.remove((h, p))
                codes[h] = p.exitcode
    bad = {h[:16]: c for h, c in codes.items() if c != 0}
    if bad:
        print(f"screen: failed {bad}", flush=True)
        sys.exit(1)


def _require_screen(args, view) -> None:
    """Apply both strict margins in registry/track_r_qualification.json before starting the job."""
    from rsi6.improver.screen_audit import B0, MARGIN, PANEL
    if args.base != B0 or args.gens != 3:
        raise ValueError("development requires B0 and three generations")
    builders = {v["hash"]: v for v in view if v["kind"] == "B" and v["origin"] != "calibration"}
    candidate = builders.get(args.found)
    if not candidate or candidate["origin"] not in ("internal", "lm"):
        raise ValueError("expected an archived candidate")

    def count(h):
        screen = builders.get(h, {}).get("screen")
        if not screen or screen["of"] != PANEL or not 0 <= screen["proved"] <= PANEL:
            raise ValueError("missing or invalid development screen")
        return screen["proved"]

    proved = count(args.found)
    parent = count(candidate["parent"])
    if (proved <= max(parent, count(B0)) + MARGIN or candidate.get("beats_parent") is not True
            or candidate.get("gain") != proved - parent):
        raise ValueError("candidate did not clear both registered screening margins")


def cmd_compare(args) -> None:
    from rsi6.improver import gates
    if args.cmd == "development":
        from rsi6.improver import archive
        _require_screen(args, archive.view(archive.open_archive()))
    world = C.World()
    sandbox.enter(args.out)
    g = guard()
    found, base = load_builder(args.found), load_builder(args.base)
    g.check()
    print(f"{args.cmd} on the development panel: F = B/{args.found[:16]}, B0 = B/{args.base[:16]}", flush=True)
    rec = gates.r1(world, found, base, generations=args.gens, guard=g, log=lambda m: print(m, flush=True))
    rec |= {"what": "Track R: the R1 procedure on the development panel (null calibration)", "found": args.found,
            "base": args.base, "generations": args.gens}
    if args.cmd == "development":
        rec.update(stage="development", what="Track R development qualification on 504 theorems")
    write(os.path.join(args.out, f"{args.cmd}_{args.found[:16]}.json"), rec)
    print(f"{args.cmd}: holds {rec['holds']}; tests {json.dumps(rec['tests'])}; holm "
          f"{json.dumps({k: round(v['adjusted'], 4) for k, v in rec['holm'].items()})}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("reproduce")
    a.add_argument("--builder", required=True)
    a.add_argument("--out", required=True)
    s = sub.add_parser("screen")
    s.add_argument("--builder", action="append", required=True)
    s.add_argument("--gens", type=int, default=1)
    s.add_argument("--gen-units", type=float, default=5000.0)
    s.add_argument("--test-units", type=float, default=5000.0)
    s.add_argument("--every", type=int, default=2)
    s.add_argument("--procs", type=int, default=1)
    s.add_argument("--out", required=True)
    for mode in ("null", "development"):
        n = sub.add_parser(mode)
        n.add_argument("--found", required=True)
        n.add_argument("--base", required=True)
        n.add_argument("--gens", type=int, default=3)
        n.add_argument("--out", required=True)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    {"reproduce": cmd_reproduce, "screen": cmd_screen, "null": cmd_compare, "development": cmd_compare}[args.cmd](args)


if __name__ == "__main__":
    main()
