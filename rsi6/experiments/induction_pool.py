"""Read Design W's machine-generated witnesses from the released propositional pool.

The G7 searches already had this pool as statements. These are different
training targets from the G7 witnesses, not a previously unseen domain.
Replay the archive in order of discovery, then expose the root decisions
in database order. Never supply a theorem's own entry or later statements.
"""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rsi6.experiments import dev_proof_w, independent_check, induction_proofs as base
from rsi6.experiments.dev_proof_depth import pool_text
from rsi6.experiments.dev_proof_p import earlier
from rsi6.kernel.ledger import digest
from rsi6.learner.prover import Library


SOURCE = "results/design_w_20261129/proofs_whole_pool_WD.json"
DISCOVERY = "92cfde39c5ebccb4a18240e7bf2b65cae0316dcfe450aa3c81d2a4e7792e63ed"
MINIMUM = 9


@lru_cache(maxsize=1)
def _read():
    text, sha = base.stage.setmm_text()
    prefix = pool_text(text)
    db = base.stage.Database.read(prefix)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "pool.mm"
        path.write_bytes(prefix.encode())
        checker = independent_check.Database(path)
    if db.order != checker.order:
        raise ValueError("different pool ordering in the two checkers")
    for label, assertion in db.assertions.items():
        assertion.proof = checker.asr[label]["proof"] = None

    source = json.loads((Path(base.stage.PACKAGE) / SOURCE).read_bytes())
    proofs = source["proofs"]
    if (source["set.mm sha256"] != sha or source["model"] != "observers"
            or source["way"] != "bank" or digest(list(proofs.items())) != DISCOVERY):
        raise ValueError("changed witness source or discovery order")

    # Design W's original parser determines which entries were available.
    entries = {k: e for k, _, e in dev_proof_w.theorems(db) if e is not None}
    library = Library()
    for label, entry in entries.items():
        if db.assertions[label].kind == "a":
            library.add(entry)

    found = {}
    for label, proof in proofs.items():
        entry = entries[label]
        # A retry can be made after newer theorems were acquired. Filter
        # both those and future axioms out before verifying or encoding.
        prior = earlier(library, entry.index)
        base._verify(db, checker, prior, label, proof)
        if len(prior.candidates(entry.head)) >= MINIMUM:
            prover = base.mm.CMProver(db, prior, base.design.XModel(), record=True)
            ctx = ("^h" if db.assertions[label].essentials else "^c", 0)
            candidates, _, _, codes = prover._ordered(entry.concl, {}, ctx)
            names = [item.label for item in candidates]
            found[label] = (base.matrix(codes, len(names)), names.index(proof[-1]), names)
        library.add(entry)

    rows = {k: found[k] for k in db.order if k in found}
    info = dict(source=SOURCE, setmm_sha256=sha, features=list(base.FEATURES),
                discovery_sha256=DISCOVERY, witnesses_sha256=digest(proofs),
                train_witnesses=len(proofs), train_labels=list(rows), probe_labels=[],
                examples=len(rows), ids_sha256=digest(list(rows)), minimum=MINIMUM,
                library_sha256=digest({k: names for k, (_, _, names) in rows.items()}))
    return rows, info


def load():
    """Return independent copies of the candidate matrices, choices, labels and provenance."""
    return deepcopy(_read())
