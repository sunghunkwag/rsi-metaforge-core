"""Before design y's plan, on the train part's record only: how the observers of design x's models carry between
the sections of a generation's record. The events are replayed from the generation's proofs (fully instantiated
goals; the search's own events are not kept in design x's records). For each section that holds out: a model with
the given observers is fitted (penalty 1) on the other sections' events, and its per-event log-likelihood of the
held-out section's choices is printed.

    python diag_kinds.py rsi6/results/design_x_20261129/proofs_chain.json rsi6/runs/dev-proof-x-chain.json
"""
import json
import sys

import numpy as np

from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments.dev_proof_w import theorems
from rsi6.kernel.metamath import Database
from rsi6.learner import design_x as X
from rsi6.learner.prover import Library

sys.setrecursionlimit(20000)
db = Database.read(pool_text(open(SETMM, "rb").read().decode()))
proofs = json.load(open(sys.argv[1]))["proofs"]
chain = json.load(open(sys.argv[2]))["generations"]
readable = [l for l, a, e in theorems(db) if e is not None and a.kind == "p"]
pos = {l: i for i, l in enumerate(readable)}


def section(label):
    i = pos[label]
    return 0 if i < 202 else (1 if i < 392 else 2)


def tree(label, proof):
    stack = []
    for step in proof:
        if step in db.hyp:
            kind, tc, st = db.hyp[step]
            stack.append((st, ("hyp:" + step, st, []) if st[0] == "|-" else None))
            continue
        b = db.assertions[step]
        need = len(b.hyps)
        args = stack[len(stack) - need:]
        del stack[len(stack) - need:]
        sub = {}
        for h, (got, _) in zip(b.hyps, args):
            kind, tc, st = db.hyp[h]
            if kind == "f":
                sub[st[1]] = got[1:]
        kids = [n for (got, n), h in zip(args, b.hyps) if db.hyp[h][0] == "e"]
        st = db.substitute(b.stmt, sub)
        stack.append((st, (step, st, kids) if st[0] == "|-" else None))
    return stack[0][1]


def replay(gen):
    pr = proofs[gen]
    lib, evs = Library(), []
    for label, a, e in theorems(db):
        if e is None:
            continue
        if a.kind == "a":
            lib.add(e)
            continue
        if pos[label] >= 850:
            break
        if label in pr:
            prover = X.XProver(db, lib, X.XModel(), record=True)

            def walk(node, ctx):
                step, st, kids = node
                if step.startswith("hyp:"):
                    return
                cands, _, _, codes = prover._ordered(db.parse("wff", st[1:]), {}, ctx)
                labs = [c.label for c in cands]
                if step in labs:
                    evs.append((codes, labs.index(step), label))
                b = db.assertions[step]
                place = min(sum(1 for h in b.hyps if db.hyp[h][0] == "e"), 3)
                for j, kid in enumerate(kids):
                    walk(kid, ((place, j), ctx[1] + 1))

            walk(tree(label, pr[label]), ("^h" if a.essentials else "^c", 0))
            lib.add(e)
    return evs


for gen, keys in (("M2", ("M1", "M2")), ("M3", ("M2", "M3"))):
    evs = replay(gen)
    rec = X.Record(evs)
    secs = np.array([section(t) for _, _, t in evs])
    print(f"generation {gen[1]}'s record: {len(evs)} events, per section {np.bincount(secs, minlength=3).tolist()}", flush=True)
    for key in keys:
        specs = [tuple(s) for s in chain[key]["model_state"]["specs"]]
        for s in range(3):
            tr, te = rec.subset(secs != s), rec.subset(secs == s)
            if te.n < 20 or tr.n < 20:
                continue
            w = X.fit(tr, specs, 1.0)
            ll = X._loglik(te, X.score_rows(te, w))[0] / te.n
            print(f"  observers of {key} ({len(specs)}): section {s + 1} held out ({te.n} events, fitted on {tr.n}): "
                  f"{ll:.4f} nats per event", flush=True)
