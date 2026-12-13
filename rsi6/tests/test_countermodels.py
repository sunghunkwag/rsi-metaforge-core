"""Track A, mechanism 2 (instruction 34): countermodels the system invents for its own library, and the filter they
make. A toy calculus (no data): the search for interpretations finds exactly the classical tables of implication and
negation from three axioms and modus ponens, validity and refutation (with open variables), extension and dropping as a
library grows. On the proof form (fetches set.mm by hash on first use): every invented interpretation makes every
statement it was invented from valid, and the search with the filter finds the same proofs as design x's search with
no more units, since it drops only goals that cannot be derived.

    python -m rsi6.tests.test_countermodels
"""
from __future__ import annotations

import sys
import unittest

from rsi6.learner import countermodels as CM

SIG = CM.Signature({"imp": (("p", "p"), "p"), "neg": (("p",), "p"), "ind": (("i",), "p")}, {"p": 2, "i": 1}, "p")
V = {"a": "p", "b": "p", "c": "p"}


def imp(x, y):
    return ("imp", x, y)


def neg(x):
    return ("neg", x)


AXIOMS = [
    CM.Statement("mp", {"a": "p", "b": "p"}, ["a", imp("a", "b")], "b"),
    CM.Statement("k", V, [], imp("a", imp("b", "a"))),
    CM.Statement("s", V, [], imp(imp("a", imp("b", "c")), imp(imp("a", "b"), imp("a", "c")))),
    CM.Statement("con", V, [], imp(imp(neg("a"), neg("b")), imp("b", "a"))),
]


class Toy(unittest.TestCase):
    def test_the_classical_tables_are_found_and_only_they(self):
        found, tried = CM.find(SIG, AXIOMS, cap=10)
        self.assertEqual(len(found), 1)
        it = found[0]
        # imp's index is a + 2 b: (0,0) -> 1, (1,0) -> 0, (0,1) -> 1, (1,1) -> 1; neg: 0 -> 1, 1 -> 0
        self.assertEqual(it.tables["imp"], (1, 0, 1, 1))
        self.assertEqual(it.tables["neg"], (1, 0))
        self.assertGreater(tried, 4)
        for s in AXIOMS:
            self.assertTrue(CM.valid(s, it))
        self.assertFalse(CM.valid(CM.Statement("bad", V, [], imp("a", "b")), it))
        self.assertTrue(CM.valid(CM.Statement("hyp", V, [imp("a", "b"), "a"], "b"), it))

    def test_refutation_needs_true_hypotheses_and_every_value_of_open_variables(self):
        it = CM.find(SIG, AXIOMS, cap=1)[0][0]
        ctx = CM.Context([it], V, [])
        self.assertTrue(ctx.refutes("a", []))                       # a bare variable is not a theorem
        self.assertFalse(ctx.refutes(imp("a", "a"), []))
        self.assertFalse(ctx.refutes(imp(-1, "a"), [-1]))           # ?x := a makes it true
        self.assertFalse(ctx.refutes(-1, [-1]))                     # an open goal is never refuted
        self.assertTrue(ctx.refutes(neg(imp(-1, -1)), [-1]))        # false whatever ?x is
        with_hyp = CM.Context([it], V, [imp("a", "b"), "a"])
        self.assertFalse(with_hyp.refutes("b", []))                 # true wherever the hypotheses are
        self.assertTrue(with_hyp.refutes(neg("b"), []))
        never = CM.Context([it], V, ["a", neg("a")])                # no assignment makes the hypotheses true
        self.assertFalse(never.refutes(neg("a"), []))
        self.assertEqual(ctx.skipped, 0)
        wide = CM.Context([it], V, [], max_open=1)
        self.assertFalse(wide.refutes(neg(imp(-1, -2)), [-1, -2]))  # too many open variables: not checked
        self.assertEqual(wide.skipped, 1)

    def test_a_type_with_one_value_is_dropped(self):
        it = CM.find(SIG, AXIOMS + [CM.Statement("i1", {"x": "i"}, [], imp(("ind", "x"), ("ind", "x")))], cap=4)[0]
        self.assertEqual(len(it), 2)                                # ind's one argument has one value: two tables
        for x in it:
            self.assertEqual(len(x.tables["ind"]), 1)                # one entry, its argument dropped
        self.assertEqual(sorted(x.tables["ind"] for x in it), [(0,), (1,)])

    def test_extension_gives_a_new_constructor_the_tables_its_statement_allows(self):
        it = CM.find(SIG, AXIOMS, cap=1)[0][0]
        sig2 = CM.Signature({**SIG.constructors, "and": (("p", "p"), "p")}, SIG.sizes, "p")
        base = CM.Interpretation(sig2, it.tables)
        # and(a, b) <-> -. (a -> -. b), written with -> both ways
        d1 = CM.Statement("d1", V, [], imp(("and", "a", "b"), neg(imp("a", neg("b")))))
        d2 = CM.Statement("d2", V, [], imp(neg(imp("a", neg("b"))), ("and", "a", "b")))
        ext = CM.extend(base, [d1, d2], cap=4)
        self.assertEqual(len(ext), 1)
        self.assertEqual(ext[0].tables["and"], (0, 0, 0, 1))
        self.assertEqual(CM.extend(ext[0], [CM.Statement("bad", V, [], ("and", "a", neg("a")))]), [])


class ProofForm(unittest.TestCase):
    """On ``set.mm``'s development text: the invented interpretations and the filtered search."""

    @classmethod
    def setUpClass(cls):
        from rsi6.experiments import dev_countermodels as D
        from rsi6.experiments.dev_lemma_invention import m6_state
        from rsi6.learner import countermodels_mm as CMM
        from rsi6.learner import design_x as X
        cls.D, cls.CMM = D, CMM
        cls.db, cls.r, _, _ = D.database()
        cls.sig = CMM.signature(cls.db)
        cls.sts = CMM.statements(cls.db, D.invention_labels(cls.db, cls.r))
        cls.found, _ = CM.find(cls.sig, cls.sts, cap=2)
        cls.m6 = X.XModel.from_state(m6_state())

    def test_every_statement_it_was_invented_from_is_valid(self):
        self.assertEqual(len(self.found), 2)
        for it in self.found:
            for s in self.sts:
                self.assertTrue(CM.valid(s, it), s.name)
        # nothing told it what implication is: it found the classical table
        self.assertEqual(self.found[0].tables["wi"], (1, 0, 1, 1))
        self.assertEqual(self.found[0].tables["wn"], (1, 0))

    def test_the_filtered_search_finds_the_same_proofs_with_no_more_units(self):
        from rsi6.experiments.dev_proof_p import base_library, typed_theorems
        db, r, D = self.db, self.r, self.D
        filt = self.CMM.Filter(db, self.found)
        plain = D.FilterAttempts(db, self.m6, record=True)
        filtered = D.FilterAttempts(db, self.m6, record=True, filt=filt)
        lib_p, lib_f = base_library(db, r), base_library(db, r)
        for label in lib_f.entries:
            filt.add(label)
        tried, dropped = 0, 0
        for label, a, e in typed_theorems(db, r["dev"][0], r["section_starts"][1]):
            if e is None:
                continue
            if a.kind == "a":
                lib_p.add(e)
                lib_f.add(e)
                filt.add(label)
                continue
            if tried >= 14:
                break
            ok_p, used_p, _ = plain(label, 3000.0, lib_p)
            ok_f, used_f, _ = filtered(label, 3000.0, lib_f)
            self.assertEqual(ok_p, ok_f, label)
            self.assertLessEqual(used_f, used_p, label)
            dropped += filtered.dropped[label]
            tried += 1
            lib_p.add(e)
            lib_f.add(e)
            filt.add(label)
        self.assertEqual(plain.proofs, filtered.proofs)
        self.assertGreater(tried, 10)
        self.assertEqual(len(filt.interps), 2)                       # the train part's statements keep both valid
        self.assertFalse(filt.log["dropped"])

    def test_the_random_control_is_never_checked(self):
        used = sorted(set().union(*[s.constructors for s in self.sts]))
        rnd = self.CMM.random_interps(self.sig, used, 3, 7)
        again = self.CMM.random_interps(self.sig, used, 3, 7)
        self.assertEqual([x.state() for x in rnd], [x.state() for x in again])
        filt = self.CMM.Filter(self.db, rnd, validated=False, seed=7)
        for s in self.sts[:200]:
            filt.add(s.name)
        self.assertEqual(len(filt.interps), 3)
        self.assertEqual(filt.log["checked"], 0)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
