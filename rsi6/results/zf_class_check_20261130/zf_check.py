"""Instruction 25: the typed search on the start of set theory (moved to development), to check class variables.

    python rsi6/results/zf_class_check_20261130/zf_check.py none 20000
    python rsi6/results/zf_class_check_20261130/zf_check.py M3 20000      (design x's third model from predicate calculus)
"""
import sys, time, json
sys.setrecursionlimit(20000)
from rsi6.experiments.dev_proof_depth import SETMM
from rsi6.experiments.pred_sections import zf_text, zf_ranges
from rsi6.kernel.metamath import Database
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.typed import TypedXProver, entry
from rsi6.learner.prover import Library
key, budget = sys.argv[1], float(sys.argv[2])
text = open(SETMM, 'rb').read().decode()
zr = zf_ranges(text)
db = Database.read(zf_text(text))
model = XModel() if key == 'none' else XModel.from_state(json.load(open('rsi6/runs/dev-proof-p-control.json' if key == 'Q' else 'rsi6/runs/dev-proof-p-chain.json'))['generations'][key]['model_state'])
lib = Library()
lo, hi = zr['zf_dev']
rows, c = [], time.process_time()
for label in db.order[:hi]:
    a = db.assertions[label]
    if a.typecode != '|-' or any(k0 <= a.index < k1 for k0, k1 in zr['kept']):
        continue
    e = entry(db, label)
    if a.kind == 'p' and a.index >= lo:
        p = TypedXProver(db, lib, model, record=False)
        m = Meter(budget)
        proof = p.prove(label, m)
        ok = proof is not None and db.verify(label, proof)
        rows.append({'label': label, 'proved': ok, 'units': m.used, 'refused': p.rejected, 'class': any(tc == 'class' for _, tc, _ in a.floats)})
    if e is not None:
        lib.add(e)
out = {'key': key, 'budget': budget, 'of': len(rows), 'proved': sum(r['proved'] for r in rows),
       'with_class_variables': sum(r['class'] for r in rows), 'proved_with_class_variables': sum(r['proved'] and r['class'] for r in rows),
       'kernel_refusals_before_acceptance': sum(r['refused'] for r in rows), 'cpu_seconds': round(time.process_time() - c, 1), 'rows': rows}
json.dump(out, open(f'rsi6/results/zf_class_check_20261130/check-{key}-{int(budget)}.json', 'w'))
print(key, budget, out['proved'], 'of', out['of'], '| with class variables', out['proved_with_class_variables'], 'of', out['with_class_variables'], '| refusals', out['kernel_refusals_before_acceptance'], '| CPU', out['cpu_seconds'], flush=True)
