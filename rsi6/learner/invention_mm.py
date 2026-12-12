"""The proof form's side of lemma invention (Track A; instruction 34, 2026-12-11).

``invention.py`` invents lemmas from verified solutions as trees of reusable steps and names no domain. This
module is the proof form's adapter to it:

* ``MMDomain``: an operation is an assertion of ``set.mm`` about truth (``|-``); its parameters are the terms
  that replace its variables, in the order of its floating hypotheses; its premises and what it establishes are
  its essential hypotheses and its conclusion under them. Terms are the kernel's trees (``Database.parse``).
* ``proof_tree``: the tree of steps of a proof in normal form (the chain's committed proofs).
* ``lemma_text``: a lemma as a ``set.mm`` statement in a scope of its own: its premises as ``$e`` hypotheses, the
  distinct-variable conditions its steps need as ``$d``, and its proof in normal form.
* ``insert``: the text of ``set.mm`` with every lemma placed after the top-level statement or block that holds the
  latest assertion its proof uses, and never before the header of Tarski's system S2 (the train part), so that a
  train theorem after it may use it, exactly as the kernel requires (an assertion is usable only after it).
* ``check_both``: every lemma's proof accepted by the kernel's checker (``rsi6/kernel/metamath.py``) and by the
  independent checker (``rsi6/experiments/independent_check.py``).
"""
from __future__ import annotations

import os
import re

from rsi6.kernel.metamath import Database, MetamathError, Rejected
from rsi6.learner.invention import Domain, Given, Step
from rsi6.learner.prover import _rename
from rsi6.learner.typed import TEntry

# canonical variable names of a lemma, by sort, in set.mm's usual order (only those declared globally before the
# train part are used)
NAMES = {
    "wff": "ph ps ch th ta et ze si rh mu la ka".split(),
    "setvar": "x y z w v u t s r q p a b c d e f g h i j k m n o".split(),
    "class": "A B C D E F G H I J K L M N O P Q R S T U V W X Y Z".split(),
}


class MMDomain(Domain):
    def __init__(self, db: Database, declared=None):
        self.db = db
        self.vt = db.var_types()
        self._entries = {}
        self._args = {}
        declared = set(self.vt) if declared is None else set(declared)
        self._names = {s: [v for v in vs if v in declared and self.vt.get(v) == s] for s, vs in NAMES.items()}

    def entry(self, op) -> TEntry:
        e = self._entries.get(op)
        if e is None:
            e = self._entries[op] = TEntry(self.db, op)
        return e

    def param_sorts(self, op) -> tuple:
        e = self.entry(op)
        return tuple(e.types[v] for v in e.vars)

    def arg_sorts(self, ctor) -> tuple:
        s = self._args.get(ctor)
        if s is None:
            s = self._args[ctor] = tuple(tc for _, tc, _ in self.db.assertions[ctor].floats)
        return s

    def instantiate(self, op, params) -> tuple:
        e = self.entry(op)
        m = dict(zip(e.vars, params))
        return tuple(_rename(h, m) for h in e.hyps), _rename(e.concl, m)

    def var_sort(self, v) -> str:
        return self.vt[v]

    def var_names(self, sort) -> list:
        return list(self._names.get(sort, []))


def proof_tree(db: Database, dom: MMDomain, label: str, proof):
    """The tree of steps of ``proof`` (labels, normal form) of the theorem ``label``."""
    a = db.assertions[label]
    stack = []
    for step in proof:
        if step in db.hyp:
            kind, tc, st = db.hyp[step]
            if kind == "f":
                stack.append(st[1])
            else:
                stack.append(Given(step, db.parse("wff", st[1:])))
            continue
        b = db.assertions[step]
        n = len(b.hyps)
        args = stack[len(stack) - n:] if n else []
        if n:
            del stack[len(stack) - n:]
        if b.typecode != "|-":
            stack.append((step,) + tuple(args))
            continue
        e = dom.entry(step)
        params, kids = [], []
        for (part, _), arg in zip(e.seq, args):
            (params if part == "f" else kids).append(arg)
        prem, res = dom.instantiate(step, params)
        for k, p in zip(kids, prem):
            if k.result != p:
                raise ValueError(f"{label}: step {step} does not fit its premise")
        stack.append(Step(step, params, kids, res))
    if len(stack) != 1 or not isinstance(stack[0], (Step, Given)):
        raise ValueError(f"{label}: not a proof tree")
    if stack[0].result != db.parse("wff", a.stmt[1:]):
        raise ValueError(f"{label}: the tree does not end on the theorem")
    return stack[0]


def _vars(t, out: set) -> set:
    if isinstance(t, str):
        out.add(t)
    else:
        for c in t[1:]:
            _vars(c, out)
    return out


def needed_dvs(dom: MMDomain, lemma) -> set:
    """The distinct-variable pairs the lemma's steps need; ``ValueError`` if a step needs a variable distinct from
    itself."""
    out = set()
    for op, params in lemma.steps:
        e = dom.entry(op)
        if not e.dvs:
            continue
        m = dict(zip(e.vars, params))
        for x, y in e.dvs:
            vx, vy = _vars(m[x], set()), _vars(m[y], set())
            for p in vx:
                for q in vy:
                    if p == q:
                        raise ValueError("a step needs a variable distinct from itself")
                    out.add(tuple(sorted((p, q))))
    return out


def used_labels(dom: MMDomain, lemma) -> set:
    """Every assertion the lemma's proof cites: its steps and the syntax axioms of its terms."""
    out = set()

    def syn(t):
        if isinstance(t, tuple):
            out.add(t[0])
            for c in t[1:]:
                syn(c)

    for op, params in lemma.steps:
        out.add(op)
        for t in params:
            syn(t)
    for t in list(lemma.premises) + [lemma.conclusion]:
        syn(t)
    return out


def lemma_text(db: Database, dom: MMDomain, lemma, label: str, floats: dict, note: str = "") -> str:
    """The lemma as a statement of ``set.mm`` in a scope of its own; ``floats``: variable -> its global ``$f``."""
    dvs = sorted(needed_dvs(dom, lemma))
    hyps = [f"{label}.{k + 1}" for k in range(len(lemma.premises))]
    proof = []

    def go(node):
        op, params, kids = node
        e = dom.entry(op)
        m = dict(zip(e.vars, params))
        for part, x in e.seq:
            if part == "f":
                proof.extend(db.syntax_proof(m[x], floats))
            else:
                kid = kids[x]
                if kid[0] == "hole":
                    proof.append(hyps[kid[1]])
                else:
                    go(kid)
        proof.append(op)

    go(lemma.tree())
    lines = ["", "  ${"]
    if note:
        lines.append(f"    $( {note} $)")
    for p, q in dvs:
        lines.append(f"    $d {p} {q} $.")
    for h, t in zip(hyps, lemma.premises):
        lines.append(f"    {h} $e |- {' '.join(db.unparse(t))} $.")
    lines.append(f"    {label} $p |- {' '.join(db.unparse(lemma.conclusion))} $=")
    lines.append("      " + " ".join(proof) + " $.")
    lines.append("  $}")
    return "\n".join(lines) + "\n"


# ---- where lemmas go -------------------------------------------------------------------------------------------
class TextMap:
    """Positions in the text of ``set.mm`` up to ``upto``: where the top-level statement or block that holds each
    assertion ends, and the global floating hypotheses (offset, variable, label) in order."""

    def __init__(self, text: str, upto: int):
        self.ends, self.floats = {}, []
        it = re.finditer(r"\S+", text[:upto])
        depth, pending, prev = 0, [], None
        for m in it:
            t = m.group()
            if t == "$(":
                for m2 in it:
                    if m2.group() == "$)":
                        break
                continue
            if t == "${":
                depth += 1
                continue
            if t == "$}":
                depth -= 1
                if depth == 0:
                    for lab in pending:
                        self.ends[lab] = m.end()
                    pending = []
                continue
            if t in ("$a", "$p", "$f", "$e", "$d", "$c", "$v"):
                toks, end = [], m.end()
                for m2 in it:
                    if m2.group() == "$.":
                        end = m2.end()
                        break
                    toks.append(m2.group())
                if t in ("$a", "$p"):
                    if depth == 0:
                        self.ends[prev] = end
                    else:
                        pending.append(prev)
                elif t == "$f" and depth == 0:
                    self.floats.append((end, toks[1], prev))
                continue
            prev = t

    def floats_at(self, offset: int) -> dict:
        return {v: lab for off, v, lab in self.floats if off <= offset}


def header_end(text: str, mark: str) -> int:
    """The offset just after the comment that holds ``mark``."""
    k = text.find(mark)
    if k < 0:
        raise RuntimeError(f"{mark.strip()!r} not found")
    j = text.find("$)", k)
    return j + 2


def insert(text: str, blocks) -> str:
    """``text`` with every ``(offset, block)`` inserted (blocks at one offset keep their order)."""
    out, last = [], 0
    for off, block in sorted(blocks, key=lambda x: x[0]):
        out.append(text[last:off])
        out.append(block)
        last = off
    out.append(text[last:])
    return "".join(out)


def lemma_vars(lemma) -> set:
    out = set()
    for _, params in lemma.steps:
        for t in params:
            _vars(t, out)
    for t in list(lemma.premises) + [lemma.conclusion]:
        _vars(t, out)
    return out


def place(dom: MMDomain, lemma, tmap: TextMap, floor: int) -> int:
    """The offset after which the lemma may stand: after every assertion its proof uses and after the global
    declaration of every variable it uses, not before ``floor``."""
    off = floor
    for lab in used_labels(dom, lemma):
        e = tmap.ends.get(lab)
        if e is None:
            raise ValueError(f"{lab} has no place in the text")
        off = max(off, e)
    declared = {v: o for o, v, _ in tmap.floats}
    for v in lemma_vars(lemma):
        if v not in declared:
            raise ValueError(f"variable {v} is not declared globally")
        off = max(off, declared[v])
    return off


def check_both(text: str, labels, path: str) -> dict:
    """Each label's proof in ``text`` checked by the kernel and by the independent checker (which reads ``path``,
    where ``text`` is written). Returns {label: (kernel ok, independent ok, reason)}."""
    from rsi6.experiments import independent_check as ic
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    try:
        kdb, kwhy = Database.read(text), ""
    except MetamathError as e:                    # the text itself is refused (a variable with no type in scope)
        kdb, kwhy = None, f"kernel: {e}"
    try:
        idb, iwhy = ic.Database(path), ""
    except ic.Refused as e:
        idb, iwhy = None, f"independent: {e}"
    out = {}
    for lab in labels:
        k_ok, i_ok, why = False, False, kwhy
        if kdb is not None:
            try:
                k_ok = kdb.verify(lab)
            except (Rejected, KeyError) as e:
                why = f"kernel: {e}"
        if idb is not None:
            try:
                i_ok = idb.verify(lab)
            except (ic.Refused, KeyError) as e:
                why += f" independent: {e}"
        else:
            why += " " + iwhy
        out[lab] = (bool(k_ok), bool(i_ok), why.strip())
    return out
