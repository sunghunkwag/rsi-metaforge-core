"""Probe 2 before design x's plan: what the database's own proofs of the third-section theorems that design x's
first model (probe 1's, rebuilt) does not prove cost under that model, step by step. Train sections only."""
import sys, json, time, math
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
from probe_x import run_range
from human import tree

db = Database.read(pool_text(open(SETMM, 'rb').read().decode()))
tr = run_range(db, 0, 392, X.XModel(), 50000, 'x', record=True)
m1 = X.make(tr['events'])
json.dump(m1.state(), open(os.path.join(HERE, 'x_m1_A.json'), 'w'))
va = run_range(db, 392, 850, m1, 20000, 'x', record=False)
proved = set(va['proved'])
print('val proved', len(proved), flush=True)
lib = Library(); r = 0; out = []
for label, a, e in theorems(db):
    if e is None: continue
    if a.kind == 'p':
        if r >= 850: break
        if r >= 392 and label not in proved:
            prover = X.XProver(db, lib, m1, record=True)
            hyps = {h for h, _, _ in a.essentials}
            rows = []
            def walk(node, ctx):
                step, st, kids = node
                if step.startswith('hyp:'):
                    return
                g = db.parse('wff', st[1:])
                cands, costs, order, codes = prover._ordered(g, {}, ctx)
                labs = [cands[k].label for k in order]
                pos = labs.index(step) if step in labs else None
                rows.append((step, len(cands), pos, round(costs[pos], 2) if pos is not None else None, len(kids)))
                e2 = db.assertions[step]
                ess = [h for h in e2.hyps if db.hyp[h][0] == 'e']
                place = min(len(ess), 3)
                for j, k in enumerate(kids):
                    walk(k, ((place, j), ctx[1] + 1))
            t = tree(db, label)
            walk(t, ('^h' if a.essentials else '^c', 0))
            bits = sum(x[3] for x in rows if x[3] is not None)
            out.append((label, round(bits, 1), rows))
        r += 1
    lib.add(e)
for label, bits, rows in sorted(out, key=lambda x: x[1]):
    print(label, bits, rows)
