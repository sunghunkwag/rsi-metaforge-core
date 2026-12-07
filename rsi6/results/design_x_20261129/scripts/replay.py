"""Probe: events replayed from design w's own-library proofs of the first two sections; models made from
section 1 only and from sections 1-2; both read on section 3 with library C. Development, train sections only."""
import sys, json, time
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.setrecursionlimit(20000)
import numpy as np
from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments.dev_proof_w import theorems
from rsi6.kernel.metamath import Database
from rsi6.learner import design_x as X
from rsi6.learner.design_w import GuidedProver, Model
from rsi6.learner.prover import Library
from probe_x import run_range

db = Database.read(pool_text(open(SETMM, 'rb').read().decode()))
proofs = json.load(open('rsi6/results/design_w_20261129/proofs_first_two_sections.json'))['proofs']
readable = [l for l, a, e in theorems(db) if e is not None and a.kind == 'p']
pos = {l: i for i, l in enumerate(readable)}

def ptree(label, proof):
    a = db.assertions[label]
    stack = []
    for step in proof:
        if step in db.hyp:
            kind, tc, st = db.hyp[step]
            stack.append((st, ('hyp:' + step, st, []) if st[0] == '|-' else None))
            continue
        b = db.assertions[step]
        need = len(b.hyps)
        args = stack[len(stack) - need:]
        del stack[len(stack) - need:]
        sub = {}
        for h, (got, _) in zip(b.hyps, args):
            kind, tc, st = db.hyp[h]
            if kind == 'f':
                sub[st[1]] = got[1:]
        kids = [n for (got, n), h in zip(args, b.hyps) if db.hyp[h][0] == 'e']
        st = db.substitute(b.stmt, sub)
        stack.append((st, (step, st, kids) if st[0] == '|-' else None))
    return stack[0][1]

def events_for(kind):
    lib, evs = Library(), []
    for label, a, e in theorems(db):
        if e is None:
            continue
        if a.kind == 'a':
            lib.add(e); continue
        if label in proofs:
            prover = X.XProver(db, lib, X.XModel(), record=True) if kind == 'x' else GuidedProver(db, lib, Model(use=()), record=True)
            def walk(node, ctx):
                step, st, kids = node
                if step.startswith('hyp:'):
                    return
                g = db.parse('wff', st[1:])
                c = ctx if kind == 'x' else (ctx[0] if ctx[1] == 0 else ctx[0])
                cands, costs, order, codes = prover._ordered(g, {}, ctx if kind == 'x' else ctx[0])
                labs = [x.label for x in cands]
                if step in labs:
                    k = labs.index(step)
                    evs.append(((codes, k, label) if kind == 'x' else (codes, ctx[0], k), pos[label]))
                b = db.assertions[step]
                place = min(sum(1 for h in b.hyps if db.hyp[h][0] == 'e'), 3)
                for j, kid in enumerate(kids):
                    walk(kid, ((place, j), ctx[1] + 1))
            walk(ptree(label, proofs[label]), ('^h' if a.essentials else '^c', 0))
            lib.add(e)
    return evs

out = {}
for kind in ('w', 'x'):
    evs = events_for(kind)
    for name, cut in (('section 1', 202), ('sections 1-2', 392)):
        sel = [ev for ev, p in evs if p < cut]
        t = time.time()
        if kind == 'x':
            m = X.make(sel)
            desc = len(m.specs)
        else:
            m = Model(); m.learn(sel); desc = 6
        va = run_range(db, 392, 850, m, 20000, kind, record=False)
        out[f'{kind} {name}'] = {'events': len(sel), 'observers': desc, 'val': len(va['proved']), 'labels': va['proved']}
        print(kind, name, 'events', len(sel), 'observers', desc, 'validation', len(va['proved']), 'of 458', round(time.time() - t), 's', flush=True)
json.dump(out, open(os.path.join(HERE, 'replay.json'), 'w'))
