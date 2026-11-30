"""Run one generation's search of design x's chain again (the bank, a frozen model as its record stores it) and keep its events, for --reuse.
python search.py OUT.pkl [--model CHAIN.json KEY]   (no --model: nothing learned)"""
import sys, json, pickle, time
sys.setrecursionlimit(20000)
from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments import dev_proof_x as D
from rsi6.experiments.dev_proof_gate import ALLOWANCE, FIRST
from rsi6.kernel.metamath import Database
from rsi6.learner.design_x import XModel
out = sys.argv[1]
model = XModel()
if len(sys.argv) > 2:
    model = XModel.from_state(json.load(open(sys.argv[3]))['generations'][sys.argv[4]]['model_state'])
raw = open(SETMM, 'rb').read(); text = pool_text(raw.decode()); db = Database.read(text); cut = D.split(text)
rec, events, proofs = D.bank(db, cut, model, ALLOWANCE, FIRST)
pickle.dump({'record': rec, 'events': events, 'proofs': proofs}, open(out, 'wb'), protocol=5)
print(out, rec['proved'], rec['per_section'], rec['impbi'], rec['biimp'], len(events), rec['cpu_seconds'], flush=True)
