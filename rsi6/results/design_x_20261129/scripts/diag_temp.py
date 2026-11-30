"""Post-hoc (after design x was read; python diag_temp.py CHAIN-PROOFS.json), train sections only: do models fitted on some sections of design x's generation-3 record predict a
section they were not fitted on better when made softer (a temperature on the scores)?"""
import sys, json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.setrecursionlimit(20000)
import numpy as np
from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments.dev_proof_w import theorems
from rsi6.kernel.metamath import Database
from rsi6.learner import design_x as X
from rsi6.learner.prover import Library

db = Database.read(pool_text(open(SETMM, 'rb').read().decode()))
proofs = json.load(open(sys.argv[1]))['proofs']
chain = json.load(open(os.path.join(HERE, '..', '..', '..', 'runs', 'dev-proof-x-chain.json')))['generations']
readable = [l for l, a, e in theorems(db) if e is not None and a.kind == 'p']
pos = {l: i for i, l in enumerate(readable)}
def section(l):
    i = pos[l]
    return 0 if i < 202 else (1 if i < 392 else 2)

def ptree(label, proof):
    stack = []
    for step in proof:
        if step in db.hyp:
            kind, tc, st = db.hyp[step]
            stack.append((st, ('hyp:' + step, st, []) if st[0] == '|-' else None)); continue
        b = db.assertions[step]; need = len(b.hyps)
        args = stack[len(stack) - need:]; del stack[len(stack) - need:]
        sub = {}
        for h, (got, _) in zip(b.hyps, args):
            kind, tc, st = db.hyp[h]
            if kind == 'f': sub[st[1]] = got[1:]
        kids = [n for (got, n), h in zip(args, b.hyps) if db.hyp[h][0] == 'e']
        st = db.substitute(b.stmt, sub)
        stack.append((st, (step, st, kids) if st[0] == '|-' else None))
    return stack[0][1]

def replay(gen):
    pr = proofs[gen]
    lib, evs = Library(), []
    for label, a, e in theorems(db):
        if e is None: continue
        if a.kind == 'a': lib.add(e); continue
        if pos[label] >= 850: break
        if label in pr:
            prover = X.XProver(db, lib, X.XModel(), record=True)
            def walk(node, ctx):
                step, st, kids = node
                if step.startswith('hyp:'): return
                g = db.parse('wff', st[1:])
                cands, costs, order, codes = prover._ordered(g, {}, ctx)
                labs = [x.label for x in cands]
                if step in labs: evs.append((codes, labs.index(step), label))
                b = db.assertions[step]
                place = min(sum(1 for h in b.hyps if db.hyp[h][0] == 'e'), 3)
                for j, kid in enumerate(kids): walk(kid, ((place, j), ctx[1] + 1))
            walk(ptree(label, pr[label]), ('^h' if a.essentials else '^c', 0))
            lib.add(e)
    return evs

for gen in ('M3',):
    evs = replay(gen)
    rec = X.Record(evs)
    secs = np.array([section(t) for _, _, t in evs])
    print(gen, 'events', len(evs), 'per section', np.bincount(secs, minlength=3).tolist(), flush=True)
    for key in ('M2', 'M3'):
        specs = [tuple(s) for s in chain[key]['model_state']['specs']]
        for s in range(3):
            tr = rec.subset(secs != s); te = rec.subset(secs == s)
            if te.n < 30: continue
            w = X.fit(tr, specs, 1.0)
            base = X.score_rows(te, w)
            row = []
            for tau in (0.5, 0.75, 1.0, 1.5, 2.0, 3.0):
                row.append((tau, round(X._loglik(te, base / tau)[0] / te.n, 4)))
            best = max(row, key=lambda x: x[1])
            print(f'  {key} observers ({len(specs)}), held-out section {s} ({te.n} events): per-event log-lik by temperature {row}; best {best[0]}', flush=True)
