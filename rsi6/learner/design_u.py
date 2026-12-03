"""Design u: design x with a memory of what its own proofs used (2026-12-01, instruction 27).

Design m (``rsi6/results/design_m_20261201/``) let design x's chain learn from every section as it went, and going
on did not help at first sight: the model the chain had after its first section did as well later as the model that
had kept learning. Design x's model sees only relations between a goal and a candidate; a name never enters it. So
it can hold how proofs go in general, and nothing about which statements a library's proofs lean on. A chain that
walks on meets new statements all the time, and that is the one thing it has no place to keep.

**One more candidate primitive, ``used``**: in how many of the chain's own proofs so far the candidate was a step
(0, 1, 2-3, 4-7, 8-15, 16-31, 32 or more). It is still not a name: it is the chain's own experience with a statement,
and it changes as the chain goes on. The grammar becomes 11 + 55 + 44 = 110 observers, and whether ``used`` enters the
model, alone or paired, is the improver's choice from the record, as for every other observer. An event keeps the
value the search saw when the proof was found, so a proof never counts toward its own choice.

Nothing of design x or of the typed search is copied or changed. This module runs their code a second time, as
second instances of the two modules, and adds the primitive to the tables of the second instance; the first
instances, the ones amendments 7 and 8 fix by digest, are untouched (``rsi6/tests/test_design_u.py`` checks that
they are, and that with nothing in memory and no ``used`` in the model the search is design x's, row for row).
"""
from __future__ import annotations

import importlib.util
import sys

import numpy as np

LEVELS = 7                # 0, 1, 2-3, 4-7, 8-15, 16-31, 32+


def _second(name: str, replace: dict):
    """A second instance of module ``name``: its code is run again in a new module object, with the modules in
    ``replace`` standing in for those it imports under these names. The first instance is not touched."""
    spec = importlib.util.find_spec(name)
    module = importlib.util.module_from_spec(spec)
    saved = {k: sys.modules.get(k) for k in replace}
    sys.modules.update(replace)
    try:
        spec.loader.exec_module(module)
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return module


X = _second("rsi6.learner.design_x", {})
X.CAND["used"] = LEVELS
X.SIZE["used"] = LEVELS
T = _second("rsi6.learner.typed", {"rsi6.learner.design_x": X})
entry, library_c = T.entry, T.library_c


def level(count: int) -> int:
    return min(int(count).bit_length(), LEVELS - 1)


def usage(db, proofs: dict) -> dict:
    """For every statement about truth: in how many of ``proofs`` (theorem -> the labels of its proof) it is a step."""
    out = {}
    for proof in proofs.values():
        for label in set(proof):
            a = db.assertions.get(label)
            if a is not None and a.typecode == "|-":
                out[label] = out.get(label, 0) + 1
    return out


class UModel(X.XModel):
    """Design x's model, and the memory its ``used`` primitive reads: statement -> number of the chain's proofs."""

    def __init__(self, *args, usage=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usage = dict(usage or {})
        self.now = None                       # the levels of the candidates of the goal in hand, set by the prover

    def used(self, cands) -> np.ndarray:
        get = self.usage.get
        return np.fromiter((level(get(e.label, 0)) for e in cands), dtype=np.intp, count=len(cands))

    def costs(self, codes, ctx, n: int):
        codes["used"] = self.now
        return super().costs(codes, ctx, n)

    def state(self) -> dict:
        return dict(super().state(), usage=dict(sorted(self.usage.items())))

    @classmethod
    def from_state(cls, st: dict) -> "UModel":
        w = {tuple(k.split("|")): v for k, v in st["weights"].items()}
        return cls(specs=[tuple(s) for s in st["specs"]], weights=w, l2=st["l2"], eps=st["eps"], floor=st["floor"],
                   events=st["events"], chosen=st.get("chosen", []), usage=st.get("usage"))


class UProver(T.TypedXProver):
    """The typed search of design x; before a goal's candidates are ordered, the model is told their levels."""

    def __init__(self, db, library, model, record: bool = True):
        super().__init__(db, library, model, record=record)
        self._used = {}

    def _ordered(self, g, S, ctx):
        head = g[0] if isinstance(g, tuple) else None
        used = self._used.get(head)
        if used is None:
            used = self._used[head] = self.model.used(self.library.candidates(head))
        self.model.now = used
        return super()._ordered(g, S, ctx)


def make(events, proofs_usage: dict | None = None, **kwargs) -> UModel:
    """Design x's improver over the larger grammar, and the memory as it now stands."""
    made = X.make(events, **kwargs)
    return UModel(specs=made.specs, weights=made.weights, l2=made.l2, eps=made.eps, floor=made.floor,
                  events=made.events, chosen=made.chosen, usage=proofs_usage)
