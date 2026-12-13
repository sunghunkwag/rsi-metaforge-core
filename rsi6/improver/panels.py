"""Track R: the panels (fixed machinery; read-only to every version of the builder and the improver).

Instruction 35 asks for two sealed panels, pinned by hash before the first candidate, that no earlier run, panel,
train part or development reading has used:

* **S1**: theorems of the region already read (``set.mm`` up to "Subclasses and subsets"); if fewer than about 300
  such theorems remain, S1 is taken from the next unread section instead and S2 from the section after it.
* **S2**: theorems of the next section or sections that no search has read.

``inventory`` shows that no theorem of the read region is unused (every part of it is the pool, a train part, a
development panel or a registered test), so both panels come from the unread sections. A section of ``set.mm`` (the
``=-=-`` level the registrations of amendments 7 and 8 call a section) holds 16 to 248 theorems; one section can be
far smaller than the "about 300" the directive names as enough, so each sealed panel is the next unread sections in
order, whole, until it holds at least ``MIN_PANEL`` theorems the typed search can read:

* S1: "Subclasses and subsets, proper subclasses and subsets" and "Basic operations on classes" (369 theorems);
* S2: "The empty set", "The conditional operator for classes", "The weak deduction theorem for set theory" and
  "Power classes" (300 theorems).

Later levels of R3 take their fresh panels from the sections after these by the same rule, each pinned before its
confirmation. A sealed panel's labels are written to ``rsi6/registry/track_r_panels.json``; only a registered
confirmation reads them (``rsi6/improver/sandbox.py`` refuses that file, and the registry, to every version).

The development panels for screening are those of design x's development: the train part (Tarski's system S2, 354
theorems; the chain's generations attempt these) and the development panel of the auxiliary axiom schemes and
uniqueness (504 theorems, ``rsi6/results/lemma_invention_20261211/panel_dev.json``), disjoint from both sealed panels.
"""
from __future__ import annotations

import hashlib
import json
import os

from rsi6.experiments.pred_sections import _cut
from rsi6.kernel.metamath import Database
from rsi6.learner.typed import entry

PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETMM = os.path.join(PACKAGE, "data", "setmm", "set.mm")
SETMM_SHA256 = "6fe2ae61cb7ef74da2be30b3fbfc64f144c4e09bf502ff7570d6975d28290293"
SEALED_FILE = os.path.join(PACKAGE, "registry", "track_r_panels.json")
DEV_PANEL_FILE = os.path.join(PACKAGE, "results", "lemma_invention_20261211", "panel_dev.json")
DEV_PANEL_SHA256 = "b5a5760024bcec1f07b4afb1cdb173553684dad545b14ab96f647e36942352ee"
MIN_PANEL = 300

# The read region, part by part, with the use that spent it (rsi6/registry/amendment_7.json, amendment_8.json,
# rsi6/experiments/pred_sections.py, rsi6/results/zf_class_check_20261130/).
READ_REGION = (
    ("pool: propositional calculus before the kept section", None,
     "\n  Other axiomatizations related to classical propositional calculus\n",
     "development (designs w to u; the library of every later search)"),
    ("Other axiomatizations related to classical propositional calculus",
     "\n  Other axiomatizations related to classical propositional calculus\n",
     "\n  Predicate calculus with equality:  Tarski's system S2 (1 rule, 6 schemes)\n",
     "registered test of amendments 7 and 8"),
    ("Tarski's system S2", "\n  Predicate calculus with equality:  Tarski's system S2 (1 rule, 6 schemes)\n",
     "\n  Predicate calculus with equality:  Auxiliary axiom schemes (4 schemes)\n",
     "train part of design x's chain (development)"),
    ("Auxiliary axiom schemes and uniqueness",
     "\n  Predicate calculus with equality:  Auxiliary axiom schemes (4 schemes)\n",
     "\n  Other axiomatizations related to classical predicate calculus\n",
     "development panel (design x; Track A)"),
    ("Other axiomatizations related to classical predicate calculus",
     "\n  Other axiomatizations related to classical predicate calculus\n",
     "\n  ZF Set Theory - start with the Axiom of Extensionality\n",
     "registered test of amendments 7 and 8"),
    ("ZF set theory, start, to class abstractions", "\n  ZF Set Theory - start with the Axiom of Extensionality\n",
     "\n  Elementary properties of class abstractions\n", "development (the class check of 2026-11-30)"),
    ("Elementary properties of class abstractions to subclasses", "\n  Elementary properties of class abstractions\n",
     "\n  Subclasses and subsets, proper subclasses and subsets\n", "registered test of amendments 7 and 8"),
)

SECTIONS = {
    "S1": ("Subclasses and subsets, proper subclasses and subsets", "Basic operations on classes"),
    "S2": ("The empty set", "The conditional operator for classes", "The weak deduction theorem for set theory",
           "Power classes"),
}
# the section after the last one a panel holds (where the reading of set.mm for the panels may stop)
AFTER = {"S1": "The empty set", "S2": "Singletons, unordered pairs, unordered triples"}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def labels_digest(labels) -> str:
    return sha(json.dumps(list(labels)).encode())


def setmm_text() -> str:
    with open(SETMM, "rb") as h:
        raw = h.read()
    if sha(raw) != SETMM_SHA256:
        raise RuntimeError("set.mm is not the pinned file")
    return raw.decode()


def _mark(name: str) -> str:
    return f"\n  {name}\n"


def _readable(db, lo: int, hi: int) -> list:
    return [label for label in db.order[lo:hi]
            if db.assertions[label].typecode == "|-" and db.assertions[label].kind == "p" and entry(db, label) is not None]


def _index(text: str, pos: int) -> int:
    return len(Database.read(text[:pos]).order)


def inventory(text: str) -> list:
    """Every part of the read region, its typed-readable theorems, and the use that spent them."""
    end = _cut(text, READ_REGION[-1][2])
    db = Database.read(text[:end])
    out = []
    for name, start, stop, use in READ_REGION:
        lo = 0 if start is None else _index(text, _cut(text, start))
        hi = _index(text, _cut(text, stop))
        out.append({"part": name, "index": [lo, hi], "theorems": len(_readable(db, lo, hi)), "used_by": use})
    covered = sorted((p["index"] for p in out))
    gaps = [(a[1], b[0]) for a, b in zip(covered, covered[1:]) if a[1] != b[0]]
    if covered[0][0] != 0 or gaps:
        raise RuntimeError(f"the read region's parts leave gaps: {gaps}")
    return out


def sealed(text: str) -> dict:
    """S1 and S2: the labels of each, by the rule in the module's docstring, with their digests."""
    stop = _cut(text, _mark(AFTER["S2"]))
    db = Database.read(text[:stop])
    out = {}
    for key, names in SECTIONS.items():
        lo = _index(text, _cut(text, _mark(names[0])))
        hi = _index(text, _cut(text, _mark(AFTER[key])))
        labels = _readable(db, lo, hi)
        if len(labels) < MIN_PANEL:
            raise RuntimeError(f"{key} holds {len(labels)} theorems, fewer than {MIN_PANEL}")
        out[key] = {"sections": list(names), "index": [lo, hi], "theorems": len(labels), "labels": labels,
                    "sha256": labels_digest(labels)}
    if set(out["S1"]["labels"]) & set(out["S2"]["labels"]):
        raise RuntimeError("the sealed panels overlap")
    return out


def dev_panel() -> list:
    with open(DEV_PANEL_FILE) as h:
        plan = json.load(h)
    if labels_digest(plan["panel"]) != DEV_PANEL_SHA256:
        raise RuntimeError("the development panel is not the one fixed on 2026-12-11")
    return plan["panel"]


def load_sealed(key: str, expect_sha256: str) -> list:
    """The labels of a sealed panel, checked against the digest its registration pins (used only by a confirmation)."""
    with open(SEALED_FILE) as h:
        st = json.load(h)[key]
    if labels_digest(st["labels"]) != expect_sha256 or st["sha256"] != expect_sha256:
        raise RuntimeError(f"{key} is not the panel the registration pins")
    return st["labels"]


def main() -> None:
    text = setmm_text()
    inv = inventory(text)
    panels = sealed(text)
    for p in inv:
        print(f"{p['part'][:60]:62s} {p['theorems']:5d}  {p['used_by']}")
    print("unused theorems in the read region: 0 (every part is spent)")
    for key, st in panels.items():
        print(f"{key}: {st['theorems']} theorems, sha256 {st['sha256']}, sections {st['sections']}")
    if not os.path.exists(SEALED_FILE):
        with open(SEALED_FILE, "w") as h:
            json.dump({"what": "Track R's sealed panels (rsi6/improver/panels.py); read only by a registered confirmation",
                       "set.mm sha256": SETMM_SHA256, "min_panel": MIN_PANEL, "read_region": inv, **panels}, h, indent=1)
        print("written", SEALED_FILE)
    else:
        with open(SEALED_FILE) as h:
            st = json.load(h)
        for key in panels:
            if st[key]["sha256"] != panels[key]["sha256"]:
                raise SystemExit(f"{key} differs from the pinned file")
        print("the pinned file agrees")


if __name__ == "__main__":
    main()
