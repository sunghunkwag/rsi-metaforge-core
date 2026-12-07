"""A probe, not a result: how many units does the search of design w need for ``biimp``?

One attempt per theorem at 200,000 units up to ``biimp``, the library the axioms and what the run
proved, the model learning from every accepted proof (``dev_proof_w single --model observers``);
then ``biimp`` with 30 million units.

    python rsi6/results/design_w_20261129/scripts/gate_probe.py
"""
import sys
import time

from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments.dev_proof_w import theorems
from rsi6.kernel.metamath import Database
from rsi6.kernel.problem import Meter
from rsi6.learner.design_w import GuidedProver, Model
from rsi6.learner.prover import Library

sys.setrecursionlimit(20000)
db = Database.read(pool_text(open(SETMM, "rb").read().decode()))
model, lib = Model(), Library()
for label, a, e in theorems(db):
    if e is None:
        continue
    if a.kind == "a":
        lib.add(e)
        continue
    last = label == "biimp"
    meter = Meter(30e6 if last else 200000)
    prover = GuidedProver(db, lib, model)
    t0 = time.process_time()
    proof = prover.prove(label, meter)
    ok = proof is not None and db.verify(label, proof)
    if ok:
        model.learn(prover.events)
        lib.add(e)
    if label in ("impbi", "biimp"):
        used = [s for s in (proof or ()) if s in lib.entries]
        print(f"{label}: proved {ok}, {meter.used:.0f} units, {prover.bits if ok else None} bits, "
              f"{time.process_time() - t0:.1f} CPU s, assertions {used}")
    if last:
        break
