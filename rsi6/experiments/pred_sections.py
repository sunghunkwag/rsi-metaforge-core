"""The sections of ``set.mm`` used for predicate calculus, as instruction 24 fixed them (2026-11-29).

* **Development**: from "Predicate calculus with equality: Tarski's system S2" up to (not including) "Other
  axiomatizations related to classical predicate calculus": Tarski's system S2, the auxiliary axiom schemes, and
  uniqueness and unique existence.
* **Kept for a registered test**: "Other axiomatizations related to classical propositional calculus", which lies
  between the pool and predicate calculus, and everything from "Other axiomatizations related to classical
  predicate calculus" on. The kernel reads past the first (it must, to read what follows); ``kept`` gives the
  indices of its assertions, which no search, model or library may use.
"""
from __future__ import annotations

from rsi6.experiments.dev_proof_depth import POOL_END_MARK

PRED_START = "\n  Predicate calculus with equality:  Tarski's system S2 (1 rule, 6 schemes)\n"
DEV_END = "\n  Other axiomatizations related to classical predicate calculus\n"
# the top-level sections of the development part, and their own subsections, in order
DEV_SECTIONS = (
    "\n  Predicate calculus with equality:  Tarski's system S2 (1 rule, 6 schemes)\n",
    "\n  Predicate calculus with equality:  Auxiliary axiom schemes (4 schemes)\n",
    "\n  Uniqueness and unique existence\n",
)


def _cut(text: str, mark: str) -> int:
    k = text.find(mark)
    if k < 0:
        raise RuntimeError(f"{mark.strip()!r} is not where instruction 24 says it is")
    return text.rfind("$(", 0, k)


def dev_text(text: str) -> str:
    """``set.mm`` up to the end of the development sections."""
    return text[:_cut(text, DEV_END)]


def boundaries(text: str) -> dict:
    """Character positions: where the pool ends, where predicate calculus starts, where development ends."""
    return {"pool_end": _cut(text, POOL_END_MARK), "pred_start": _cut(text, PRED_START), "dev_end": _cut(text, DEV_END),
            "sections": [_cut(text, m) for m in DEV_SECTIONS]}


def count_before(text: str, pos: int) -> int:
    """How many assertions the database has before character ``pos``."""
    from rsi6.kernel.metamath import Database
    return len(Database.read(text[:pos]).order)


def ranges(text: str) -> dict:
    """Assertion indices: ``kept`` (the propositional section kept for a registered test), ``dev`` (development),
    and the start index of each development section."""
    b = boundaries(text)
    pool, pred, end = count_before(text, b["pool_end"]), count_before(text, b["pred_start"]), count_before(text, b["dev_end"])
    return {"kept": (pool, pred), "dev": (pred, end), "section_starts": [count_before(text, p) for p in b["sections"]]}


# ---- instruction 25: the start of set theory moved to development, to check class variables ----------------
ZF_START = "\n  ZF Set Theory - start with the Axiom of Extensionality\n"
ZF_DEV_END = "\n  Elementary properties of class abstractions\n"
# the registered test's last section ends where this one begins
REG_END = "\n  Subclasses and subsets, proper subclasses and subsets\n"


def zf_text(text: str) -> str:
    """``set.mm`` up to the end of the ZF sections moved to development."""
    return text[:_cut(text, ZF_DEV_END)]


def zf_ranges(text: str) -> dict:
    """Assertion indices: ``kept`` (the kept sections the kernel reads past to reach these), ``zf_dev`` (the start
    of set theory, moved to development)."""
    r = ranges(text)
    dev_end = r["dev"][1]
    zf_start = count_before(text, _cut(text, ZF_START))
    zf_end = count_before(text, _cut(text, ZF_DEV_END))
    return {"kept": [r["kept"], (dev_end, zf_start)], "pred_dev": r["dev"], "zf_dev": (zf_start, zf_end)}
