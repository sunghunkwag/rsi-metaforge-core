"""Check a file of proofs written by ``dev_proof_w --proofs`` with the kernel's checker, without any search.

For every proof: the checker accepts it as a proof of its theorem, and it uses, besides the axioms and
definitions, only theorems of the same file that are earlier in the database. A run's count of proved
theorems can be confirmed this way by someone who does not trust the search or the model.

    python -m rsi6.experiments.check_proofs_w WD-proofs.json
"""
from __future__ import annotations

import hashlib
import json
import sys

from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.kernel.metamath import Database, Rejected


def check(path: str) -> dict:
    record = json.load(open(path))
    raw = open(SETMM, "rb").read()
    if record["set.mm sha256"] != hashlib.sha256(raw).hexdigest():
        raise SystemExit("the proofs were written against another set.mm")
    db = Database.read(pool_text(raw.decode()))
    proofs, idx = record["proofs"], db.assertions
    accepted, rejected, foreign = 0, [], []
    for label, proof in proofs.items():
        try:
            ok = db.verify(label, proof)
        except Rejected as e:
            ok = False
            rejected.append({"label": label, "reason": str(e)})
        if not ok:
            continue
        accepted += 1
        for step in set(proof):
            a = idx.get(step)
            if a is not None and a.kind == "p" and (step not in proofs or a.index >= idx[label].index):
                foreign.append({"label": label, "uses": step})
    return {"proofs": len(proofs), "accepted": accepted, "rejected": rejected,
            "use_of_a_theorem_not_in_the_file_or_not_earlier": foreign}


if __name__ == "__main__":
    out = check(sys.argv[1])
    print(json.dumps(out, indent=1))
    sys.exit(0 if out["accepted"] == out["proofs"] and not out["use_of_a_theorem_not_in_the_file_or_not_earlier"] else 1)
