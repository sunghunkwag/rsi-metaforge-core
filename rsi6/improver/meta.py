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
import time

import numpy as np  # Load the numerical runtime before installing the version hooks.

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
    start = time.process_time_ns()
    sandbox.enter(args.run)

    def load(kind, h):
        src = surface.read(kind, h, job.get("root", surface.VERSIONS))
        problems = sandbox.audit_source(src)
        if problems:
            raise sandbox.Refused(f"{kind}/{h[:16]} fails the audit: {problems[:5]}")
        return surface.load_source(src, f"{kind}_{h[:16]}")

    imp = load("I", job["improver"])
    rng = random.Random(job["seed"])
    if job.get("self_edit"):
        genome, edit = imp.self_edit(rng)
        result = {"genome": genome, "edit": edit}
    else:
        costs = [] if job.get("trace_costs") else None
        result = _proposals(imp, load("B", job["incumbent"]), rng, job["view"], costs)
        if costs is not None:
            result["costs"] = costs
    result["cpu_ns"] = time.process_time_ns() - start
    with open(os.path.join(args.run, "out.json"), "w") as f:
        json.dump(result, f, allow_nan=False)


def _proposals(imp, bld, rng, view, trace=None):
    """Shared path for a regular meta-generation and a paired comparison."""
    history = imp.edit_events(view)
    n_events = len(history[0]["events"]) if history else 0
    rank, model_state = None, None
    if n_events:
        model_state = bld.build(history, None, imp.EDIT_SCHEMA)
        model = bld.model(model_state, imp.EDIT_SCHEMA)

        def rank(feats):
            codes = {p: np.array([f[p] for f in feats]) for p in imp.EDIT_SCHEMA["cand"]}
            for p in imp.EDIT_SCHEMA["goal"]:
                codes[p] = feats[0][p]
            costs = [float(c) for c in model.costs(codes, None, len(feats))]
            if trace is not None:
                trace.append({"parent": p_hash, "values": costs.copy()})
            return costs
    parents = imp.choose_parents(view, rng)
    per = max(1, imp.GENOME["children"] // max(1, len(parents)))
    out = []
    for p in parents:
        p_hash = p["hash"]
        for kid in imp.propose(p, rng, rank=rank, n=per):
            out.append({"parent": p_hash, "genome": kid["genome"], "edits": kid["edits"],
                        "features": kid["features"], "ranked": kid["ranked"]})
    return {"children": out, "edit_events": n_events, "edit_model": model_state,
            "parents": [p["hash"] for p in parents]}


def preview(job: dict) -> dict:
    """Execute one audited version call without entering anything in the archive."""
    with tempfile.TemporaryDirectory() as run:
        with open(os.path.join(run, "in.json"), "w") as f:
            json.dump(job, f, allow_nan=False)
        subprocess.run([sys.executable, "-B", "-m", "rsi6.improver.meta", "child", "--run", run],
                       env=dict(os.environ, PYTHONPATH=ROOT), cwd=ROOT, check=True)
        with open(os.path.join(run, "out.json")) as f:
            return json.load(f)


def propose(improver: str, meta_generation: int, seed: int, plan: str, jobs: int = 6, archive_path: str = A.PATH,
            versions_root: str = surface.VERSIONS, runs_dir: str = None) -> dict:
    """One meta-generation: candidates stored as versions under ``versions_root``, entered in the archive at
    ``archive_path``, and the plan that screens them written to ``runs_dir`` (the package's ``runs/``)."""
    runs_dir = runs_dir or os.path.join(PACKAGE, "runs")
    book = A.open_archive(archive_path)
    view = A.view(book)
    inc = incumbent(view)
    res = preview({"improver": improver, "incumbent": inc["hash"], "seed": seed, "view": view,
                   "root": os.path.abspath(versions_root)})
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
    return {"made": made, "edit_events": res["edit_events"], "parents": res["parents"], "incumbent": inc["hash"],
            "proposal_cpu_ns": res["cpu_ns"]}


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
