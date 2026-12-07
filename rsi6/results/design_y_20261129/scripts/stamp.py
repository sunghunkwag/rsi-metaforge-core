"""Add to a search kept by search.py the state of the model it was searched with, and compare it with design x's
record of the same generation.

    python stamp.py SEARCH.pkl KEY_OF_THE_GENERATION_IN_DESIGN_X [KEY_OF_THE_MODEL_IT_WAS_SEARCHED_WITH]
"""
import json
import pickle
import sys

from rsi6.learner.design_x import XModel

chain = json.load(open("rsi6/runs/dev-proof-x-chain.json"))["generations"]
path, key = sys.argv[1], sys.argv[2]
guide = XModel.from_state(chain[sys.argv[3]]["model_state"]).state() if len(sys.argv) > 3 else XModel().state()
d = pickle.load(open(path, "rb"))
d["guide_state"] = guide
rec, x = d["record"], chain[key]
print(path, "proved", rec["proved"], "design x", x["proved"],
      "| same theorems", sorted(r["label"] for r in rec["rows"] if r.get("proved")) == sorted(r["label"] for r in x["rows"] if r.get("proved")),
      "| same rows", json.dumps(rec["rows"], sort_keys=True) == json.dumps(x["rows"], sort_keys=True),
      "| units", rec["spent_total"], x["spent_total"], "| events", len(d["events"]), x["events"])
pickle.dump(d, open(path, "wb"), protocol=5)
