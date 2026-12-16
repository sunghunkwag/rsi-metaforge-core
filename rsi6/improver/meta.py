"""Track R: one meta-generation of the improver (fixed machinery; orchestration by the working session).

``propose``: the archive's view (``archive.view``) and the versions are handed to a child process that enters the
sandbox, loads the improver version and the incumbent builder (the screened builder with the highest count; the
earliest among equals), lets the builder ``build`` the edit model from ``I.edit_events(view)`` (the self-application
link), and lets the improver choose parents and propose children with that model as its ranking. The parent process
(not sandboxed; it runs no version's code) then stores each child as a version of B (its parent's source with the
child's genome), appends a ``version`` record per child to the archive, and writes the plan that screens them.

    python -m rsi6.improver.meta propose --improver H --meta-generation N --seed S --plan NAME [--jobs 6]

``add_lm`` enters a language-model proposer's version (written by a sub-agent of the working session from the
improver's ``BRIEF``) the same way, with origin ``lm``; every claim is reported over all candidates and over internal
edits only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile

from rsi6.improver import archive as A
from rsi6.improver import sandbox, surface

PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PACKAGE)
SCREEN = ["--gens", "2", "--gen-units", "20000", "--test-units", "20000", "--every", "2"]   # one CPU per hosted job (nproc 1)


def incumbent(view: list) -> dict:
    scored = [d for d in view if d["kind"] == "B" and d["screen"] is not None]
    return max(scored, key=lambda d: (d["screen"]["proved"], -view.index(d)))


def child(args) -> None:
    """Runs inside the sandbox: reads ``in.json`` from the run directory, writes ``out.json`` there."""
    with open(os.path.join(args.run, "in.json")) as f:
        job = json.load(f)
    sandbox.enter(args.run)
    if job.get("mode") == "self_edit":
        src = surface.read("I", job["improver"], job.get("root", surface.VERSIONS))
        problems = sandbox.audit_source(src)
        if problems:
            raise sandbox.Refused(f"I/{job['improver'][:16]} fails the audit: {problems[:5]}")
        imp = surface.load_source(src, f"I_{job['improver'][:16]}")
        g, edit = imp.self_edit(random.Random(job["seed"]))
        with open(os.path.join(args.run, "out.json"), "w") as f:
            json.dump({"genome": g, "edit": edit}, f)
        return
    sources = {}
    for kind, h in (("I", job["improver"]), ("B", job["incumbent"])):
        src = surface.read(kind, h, job.get("root", surface.VERSIONS))
        problems = sandbox.audit_source(src)
        if problems:
            raise sandbox.Refused(f"{kind}/{h[:16]} fails the audit: {problems[:5]}")
        sources[kind] = surface.load_source(src, f"{kind}_{h[:16]}")
    imp, bld = sources["I"], sources["B"]
    rng = random.Random(job["seed"])
    history = imp.edit_events(job["view"])
    n_events = len(history[0]["events"]) if history else 0
    rank, model_state = None, None
    if n_events:
        model_state = bld.build(history, None, imp.EDIT_SCHEMA)
        model = bld.model(model_state, imp.EDIT_SCHEMA)

        def rank(feats):
            import numpy as np
            codes = {p: np.array([f[p] for f in feats]) for p in imp.EDIT_SCHEMA["cand"]}
            for p in imp.EDIT_SCHEMA["goal"]:
                codes[p] = feats[0][p]
            return [float(c) for c in model.costs(codes, None, len(feats))]
    parents = imp.choose_parents(job["view"], rng)
    per = max(1, imp.GENOME["children"] // max(1, len(parents)))
    out = []
    for p in parents:
        for kid in imp.propose(p, rng, rank=rank, n=per):
            out.append({"parent": p["hash"], "genome": kid["genome"], "edits": kid["edits"],
                        "features": kid["features"], "ranked": kid["ranked"]})
    with open(os.path.join(args.run, "out.json"), "w") as f:
        json.dump({"children": out, "edit_events": n_events, "edit_model": model_state,
                   "parents": [p["hash"] for p in parents]}, f)


def propose(improver: str, meta_generation: int, seed: int, plan: str, jobs: int = 6, archive_path: str = A.PATH,
            versions_root: str = surface.VERSIONS, runs_dir: str = None) -> dict:
    """One meta-generation: candidates stored as versions under ``versions_root``, entered in the archive at
    ``archive_path``, and the plan that screens them written to ``runs_dir`` (the package's ``runs/``)."""
    runs_dir = runs_dir or os.path.join(PACKAGE, "runs")
    book = A.open_archive(archive_path)
    view = A.view(book)
    inc = incumbent(view)
    with tempfile.TemporaryDirectory() as run:
        with open(os.path.join(run, "in.json"), "w") as f:
            json.dump({"improver": improver, "incumbent": inc["hash"], "seed": seed, "view": view,
                       "root": versions_root}, f)
        done = subprocess.run([sys.executable, "-m", "rsi6.improver.meta", "child", "--run", run],
                              env=dict(os.environ, PYTHONPATH=ROOT), cwd=ROOT)
        if done.returncode != 0:
            raise SystemExit("the improver's child process failed")
        with open(os.path.join(run, "out.json")) as f:
            res = json.load(f)
    made = []
    for kid in res["children"]:
        parent_src = surface.read("B", kid["parent"], versions_root)
        src = surface.set_genome(parent_src, kid["genome"])
        h = surface.store("B", src, versions_root)
        if any(r["type"] == "version" and r["hash"] == h for r in book.records):
            continue
        A.add_version(book, "B", h, kid["parent"], "internal", kid["genome"], improver=improver,
                      meta_generation=meta_generation, edits=kid["edits"],
                      diff_sha256=hashlib.sha256(surface.diff(parent_src, src).encode()).hexdigest(),
                      features=kid["features"], note="ranked" if kid["ranked"] else "explore")
        made.append(h)
    groups = [made[i::jobs] for i in range(jobs) if made[i::jobs]]
    out = {"what": f"Track R, meta-generation {meta_generation}: screening of {len(made)} candidates proposed by "
                   f"I/{improver[:16]} (rsi6/improver/meta.py); the screening protocol of rsi6/registry/track_r.json",
           "tests": ["rsi6.tests.test_improver"], "fetch": ["setmm"],
           "jobs": [{"id": f"screen-{k}", "module": "rsi6.improver.run",
                     "args": ["screen"] + sum((["--builder", h] for h in g), []) + SCREEN + ["--out", f"run_out/screen-{k}"]}
                    for k, g in enumerate(groups)]}
    with open(os.path.join(runs_dir, f"{plan}.json"), "w") as f:
        json.dump(out, f, indent=1)
    return {"made": made, "edit_events": res["edit_events"], "parents": res["parents"], "incumbent": inc["hash"]}


class _Prefix:
    """The first ``n`` records of an archive, in the form ``archive.view`` takes (a pinned snapshot)."""

    def __init__(self, book, n: int):
        if not 0 < n <= len(book.records):
            raise ValueError(f"a snapshot of {n} records of an archive of {len(book.records)}")
        self.records = book.records[:n]


def _run_child(job: dict) -> tuple:
    """The improver's code in a sandboxed child process (``child``); returns (its output, its CPU-seconds)."""
    import resource
    with tempfile.TemporaryDirectory() as run:
        with open(os.path.join(run, "in.json"), "w") as f:
            json.dump(job, f)
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        done = subprocess.run([sys.executable, "-m", "rsi6.improver.meta", "child", "--run", run],
                              env=dict(os.environ, PYTHONPATH=ROOT), cwd=ROOT)
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        if done.returncode != 0:
            raise SystemExit("the improver's child process failed")
        with open(os.path.join(run, "out.json")) as f:
            res = json.load(f)
    cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    return res, round(cpu, 3)


def propose_arm(improver: str, meta_generation: int, seed: int, snapshot: int, note: str = "explore",
                archive_path: str = A.PATH, versions_root: str = surface.VERSIONS) -> dict:
    """One proposal of an improver from a pinned snapshot of the archive (its first ``snapshot`` records), for R2's
    arms (``rsi6/registry/track_r.json``, ``gates.R2``): the same as ``propose`` without a plan, except that every
    child is returned in order, a child that is already in the archive (proposed before, by this improver under
    another meta-seed or by another improver) included: it is the same builder, screened once, and counts in every arm
    that proposed it, and a child equal to a builder screened before (an edit that undoes its parent's, say) is
    counted with that screen; ``children`` keeps each child's parent in this proposal, against which it is read (the
    archive's record of a builder names the parent it was first proposed from). New children are entered in the
    archive as ``propose`` enters them, ``note`` appended."""
    book = A.open_archive(archive_path)
    view = A.view(_Prefix(book, snapshot))
    inc = incumbent(view)
    res, cpu = _run_child({"improver": improver, "incumbent": inc["hash"], "seed": seed, "view": view,
                           "root": versions_root})
    known = {r["hash"] for r in book.records if r["type"] == "version"}
    proposed, pairs, new = [], [], []
    for kid in res["children"]:
        parent_src = surface.read("B", kid["parent"], versions_root)
        src = surface.set_genome(parent_src, kid["genome"])
        h = surface.store("B", src, versions_root)
        proposed.append(h)
        pairs.append({"hash": h, "parent": kid["parent"], "edits": kid["edits"]})
        if h in known:
            continue
        A.add_version(book, "B", h, kid["parent"], "internal", kid["genome"], improver=improver,
                      meta_generation=meta_generation, edits=kid["edits"],
                      diff_sha256=hashlib.sha256(surface.diff(parent_src, src).encode()).hexdigest(),
                      features=kid["features"], note=("ranked" if kid["ranked"] else "explore") + f"; {note}")
        known.add(h)
        new.append(h)
    return {"improver": improver, "seed": seed, "snapshot": snapshot, "snapshot_head": book.records[snapshot - 1]["h"],
            "incumbent": inc["hash"], "parents": res["parents"], "edit_events": res["edit_events"],
            "proposed": proposed, "children": pairs, "new": new, "child_cpu_seconds": cpu}


def self_edit(improver: str, seed: int, origin: str, meta_generation: int, note: str, archive_path: str = A.PATH,
              versions_root: str = surface.VERSIONS) -> dict:
    """An internal edit of an improver by itself: its ``self_edit`` run in the sandboxed child with
    ``random.Random(seed)``; the new version (its source with the new ``GENOME`` block) stored as a version of I and
    entered in the archive with ``origin`` (``internal``, or ``calibration`` for R2's null calibration (ii), which is
    never continued as an improver)."""
    res, cpu = _run_child({"mode": "self_edit", "improver": improver, "seed": seed, "root": versions_root})
    src = surface.read("I", improver, versions_root)
    new_src = surface.set_genome(src, res["genome"])
    problems = sandbox.audit_source(new_src)
    if problems:
        raise sandbox.Refused(f"the self-edited improver fails the audit: {problems[:5]}")
    h = surface.store("I", new_src, versions_root)
    book = A.open_archive(archive_path)
    A.add_version(book, "I", h, improver, origin, res["genome"], improver=improver, meta_generation=meta_generation,
                  edits=[res["edit"]], diff_sha256=hashlib.sha256(surface.diff(src, new_src).encode()).hexdigest(),
                  note=note)
    return {"hash": h, "edit": res["edit"], "genome": res["genome"], "child_cpu_seconds": cpu}


def predicted_cost(genome: dict) -> float:
    """A rough relative screening cost of a builder for balancing a plan's jobs (never read by a gate): its train
    allowance per theorem relative to B0's 20,000 units, and one for the test."""
    units = float(genome.get("curriculum", {}).get("units", 20000.0))
    return 0.6 * units / 20000.0 + 0.4


def screening_plan(hashes: list, costs: list, what: str, jobs: int = 6) -> dict:
    """A plan that screens ``hashes`` (each once) by the registered screening protocol, in at most ``jobs`` jobs
    balanced by ``costs`` (longest first, each to the job with the least so far)."""
    if len(set(hashes)) != len(hashes):
        raise ValueError("a builder is screened once")
    groups = [[] for _ in range(min(jobs, len(hashes)))]
    load = [0.0] * len(groups)
    for h, c in sorted(zip(hashes, costs), key=lambda x: (-x[1], hashes.index(x[0]))):
        k = min(range(len(groups)), key=lambda i: (load[i], i))
        groups[k].append(h)
        load[k] += c
    return {"what": what, "tests": ["rsi6.tests.test_improver"], "fetch": ["setmm"],
            "jobs": [{"id": f"screen-{k}", "module": "rsi6.improver.run",
                      "args": ["screen"] + sum((["--builder", h] for h in g), []) + SCREEN + ["--out", f"run_out/screen-{k}"]}
                     for k, g in enumerate(groups)],
            "predicted_load": [round(x, 2) for x in load]}


API_FUNCTIONS = {"B": ("curriculum", "search", "build", "model"),
                 "I": ("choose_parents", "propose", "mutate", "edit_events", "self_edit")}


def add_lm(kind: str, parent: str, source_path: str, improver: str, meta_generation: int, note: str,
           archive_path: str = A.PATH, versions_root: str = surface.VERSIONS) -> str:
    """A language-model proposer's version (a sub-agent of the working session wrote ``source_path`` from
    ``improver``'s ``BRIEF``): audited, checked for the functions the harness calls, stored, and entered in the
    archive with origin ``lm``. Returns its hash."""
    import ast
    with open(source_path) as f:
        src = f.read()
    problems = sandbox.audit_source(src)
    if problems:
        raise sandbox.Refused(f"the proposed {kind} fails the audit: {problems[:5]}")
    defs = {n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}
    missing = [fn for fn in API_FUNCTIONS[kind] if fn not in defs]
    if missing:
        raise ValueError(f"the proposed {kind} lacks {missing}")
    parent_src = surface.read(kind, parent, versions_root)
    h = surface.store(kind, src, versions_root)
    try:
        genome = surface.genome(src)
    except (ValueError, SyntaxError):
        genome = None
    book = A.open_archive(archive_path)
    A.add_version(book, kind, h, parent, "lm", genome, improver=improver, meta_generation=meta_generation,
                  edits=[{"component": "code", "field": "source", "old": parent[:16], "new": h[:16]}],
                  diff_sha256=hashlib.sha256(surface.diff(parent_src, src).encode()).hexdigest(), note=note)
    return h


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("child")
    c.add_argument("--run", required=True)
    p = sub.add_parser("propose")
    p.add_argument("--improver", required=True)
    p.add_argument("--meta-generation", type=int, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--plan", required=True)
    p.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    if args.cmd == "child":
        child(args)
    else:
        print(json.dumps(propose(args.improver, args.meta_generation, args.seed, args.plan, args.jobs), indent=1))


if __name__ == "__main__":
    main()
