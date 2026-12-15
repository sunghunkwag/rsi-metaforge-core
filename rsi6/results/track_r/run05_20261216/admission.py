"""Track R run 5: the admission check of a language-model proposer's builder (before it enters the archive).

Checks, in order, and records each: (1) the static audit (``rsi6/improver/sandbox.audit_source``); (2) the four
functions the harness calls are defined (``rsi6/improver/meta.API_FUNCTIONS``); (3) a smoke run in a child process
inside the sandbox, beside the parent B0 under the same conditions: two short generations from M6 (the allowance of
12 train theorems at the version's own units), each followed by the version's ``build``, then the last model on every
42nd theorem of the development panel at 5,000 units. The smoke run decides only whether the version runs and how its
CPU compares with B0's (a screening job allows about 20 minutes a builder); its counts are not a screening and are not
read as one.

    python -m rsi6.results.track_r.run05_20261216.admission SOURCE OUT.json     (from the repository's root)
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile

from rsi6.improver import meta, sandbox, surface

B0 = "14800b2871168d6cd3f3caa9b1dfedbb0f515addb358a05131f7dd47f98eae53"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

CHILD = r"""
import json, sys, time
from rsi6.improver import chain as C, sandbox, surface
src_path, run = sys.argv[1], sys.argv[2]
src = open(src_path).read()
world = C.World()
sandbox.enter(run)
out = {}
for name, source in (("B0", surface.read("B", "%s")), ("candidate", src)):
    b = surface.load_source(source, "smoke_" + name)
    c0 = time.process_time()
    state, hist, gens = world.m6, [], []
    for g in range(2):
        o = C.generation(world, b, state, allowance=20000.0 * 12, history=hist)
        hist.append({"events": o["events"], "rows": o["rows"]})
        state, bcpu = C.build(world, b, hist, state)
        gens.append({"proved": o["proved"], "theorems": o["theorems"], "events": len(o["events"]),
                     "cpu_seconds": o["cpu_seconds"], "builder_cpu_seconds": bcpu, "rejected": o["rejected"]})
    t = C.test(world, b, state, 5000.0, every=42)
    out[name] = {"generations": gens, "test": {"proved": t["proved"], "of": t["of"], "cpu_seconds": t["cpu_seconds"],
                                               "rejected": t["rejected"]},
                 "cpu_seconds": round(time.process_time() - c0, 2)}
print(json.dumps(out))
""" % B0


def admit(source_path: str) -> dict:
    with open(source_path) as f:
        src = f.read()
    rec = {"source_sha256": surface.digest(src), "parent": B0}
    rec["audit"] = sandbox.audit_source(src)
    defs = {n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}
    rec["missing_functions"] = [fn for fn in meta.API_FUNCTIONS["B"] if fn not in defs]
    try:
        rec["genome"] = surface.genome(src)
    except (ValueError, SyntaxError) as e:
        rec["genome"] = f"unparsed: {e}"
    if rec["audit"] or rec["missing_functions"]:
        rec["admitted"] = False
        return rec
    with tempfile.TemporaryDirectory() as run:
        done = subprocess.run([sys.executable, "-c", CHILD, source_path, run], capture_output=True, text=True,
                              cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), timeout=1800)
    rec["smoke_returncode"] = done.returncode
    if done.returncode != 0:
        rec["smoke_error"] = done.stderr[-3000:]
        rec["admitted"] = False
        return rec
    rec["smoke"] = json.loads(done.stdout.strip().splitlines()[-1])
    b0, cand = rec["smoke"]["B0"]["cpu_seconds"], rec["smoke"]["candidate"]["cpu_seconds"]
    rec["cpu_ratio_to_B0"] = round(cand / b0, 3) if b0 else None
    # admitted when it runs and costs at most twice B0's CPU on the smoke run (a screening job's time is finite)
    rec["admitted"] = rec["cpu_ratio_to_B0"] is not None and rec["cpu_ratio_to_B0"] <= 2.0
    return rec


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    r = admit(sys.argv[1])
    with open(sys.argv[2], "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps({k: v for k, v in r.items() if k != "smoke"}, indent=1))
    print(json.dumps(r.get("smoke"), indent=1))
