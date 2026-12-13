"""Track R: one meta-generation of the improver (fixed machinery; orchestration by the working session).

``propose``: the archive's view (``archive.view``) and the versions are handed to a child process that enters the
sandbox, loads the improver version and the incumbent builder (the screened builder with the highest count; the
earliest among equals), lets the builder ``build`` the edit model from ``I.edit_events(view)`` (the self-application
link), and lets the improver choose parents and propose children with that model as its ranking. The parent process
(not sandboxed; it runs no version's code) then stores each child as a version of B (its parent's source with the
child's genome), appends a ``version`` record per child to the archive, and writes the plan that screens them.

    python -m rsi6.improver.meta propose --improver H --meta-generation N --seed S --plan NAME [--jobs 6]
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
SCREEN = ["--gens", "2", "--gen-units", "20000", "--test-units", "20000", "--every", "2"]


def incumbent(view: list) -> dict:
    scored = [d for d in view if d["kind"] == "B" and d["screen"] is not None]
    return max(scored, key=lambda d: (d["screen"]["proved"], -view.index(d)))


def child(args) -> None:
    """Runs inside the sandbox: reads ``in.json`` from the run directory, writes ``out.json`` there."""
    with open(os.path.join(args.run, "in.json")) as f:
        job = json.load(f)
    sandbox.enter(args.run)
    sources = {}
    for kind, h in (("I", job["improver"]), ("B", job["incumbent"])):
        src = surface.read(kind, h)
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


def propose(improver: str, meta_generation: int, seed: int, plan: str, jobs: int = 6) -> dict:
    book = A.open_archive()
    view = A.view(book)
    inc = incumbent(view)
    with tempfile.TemporaryDirectory() as run:
        with open(os.path.join(run, "in.json"), "w") as f:
            json.dump({"improver": improver, "incumbent": inc["hash"], "seed": seed, "view": view}, f)
        done = subprocess.run([sys.executable, "-m", "rsi6.improver.meta", "child", "--run", run],
                              env=dict(os.environ, PYTHONPATH=ROOT), cwd=ROOT)
        if done.returncode != 0:
            raise SystemExit("the improver's child process failed")
        with open(os.path.join(run, "out.json")) as f:
            res = json.load(f)
    made = []
    for kid in res["children"]:
        parent_src = surface.read("B", kid["parent"])
        src = surface.set_genome(parent_src, kid["genome"])
        h = surface.store("B", src)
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
    with open(os.path.join(PACKAGE, "runs", f"{plan}.json"), "w") as f:
        json.dump(out, f, indent=1)
    return {"made": made, "edit_events": res["edit_events"], "parents": res["parents"], "incumbent": inc["hash"]}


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
