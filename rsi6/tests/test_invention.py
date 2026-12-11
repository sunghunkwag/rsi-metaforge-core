"""Lemma invention (Track A, instruction 34): the domain-independent step on a toy domain (no data), and the proof
form's adapter against set.mm (fetched by hash on first use).

    python -m rsi6.tests.test_invention
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

from rsi6.learner.invention import (Domain, Given, Step, antiunify, build_lemma, enumerate_frags, instances, invent,
                                    random_fragments, shape_text, statement_key)


# ---- a toy domain: implication and negation over one sort ------------------------------------------------------
class Toy(Domain):
    OPS = {"mp": 2, "syl": 3, "dn": 1, "ax": 2}

    def param_sorts(self, op):
        return ("p",) * self.OPS[op]

    def arg_sorts(self, ctor):
        return ("p", "p") if ctor == "imp" else ("p",)

    def instantiate(self, op, params):
        if op == "mp":
            x, y = params
            return (x, ("imp", x, y)), y
        if op == "syl":
            x, y, z = params
            return (("imp", x, y), ("imp", y, z)), ("imp", x, z)
        if op == "dn":
            (x,) = params
            return (x,), ("neg", ("neg", x))
        x, y = params
        return (), ("imp", x, ("imp", y, x))

    def var_sort(self, v):
        return "p"

    def var_names(self, sort):
        return ["a", "b", "c", "d", "e", "f"]


T = Toy()


def step(op, params, kids=()):
    prem, res = T.instantiate(op, params)
    for k, p in zip(kids, prem):
        assert k.result == p
    return Step(op, params, kids, res)


def given(t):
    return Given("h", t)


def dn_syl(x, y, z):
    """dn applied to syl of two given premises."""
    s = step("syl", (x, y, z), (given(("imp", x, y)), given(("imp", y, z))))
    return step("dn", (("imp", x, z),), (s,))


class TestToy(unittest.TestCase):
    def test_fragments_and_shapes(self):
        tree = dn_syl("a", "b", "c")
        frags = enumerate_frags(tree, 4)
        self.assertEqual(sorted(shape_text(f.shape()) for f in frags), ["dn(_)", "dn(syl(_,_))"])
        inst = instances({"t1": tree}, 4)
        self.assertEqual([shape_text(s) for s in inst], ["dn(syl(_,_))"])

    def test_antiunification_keeps_what_agrees_and_shares_what_differs_alike(self):
        f1 = enumerate_frags(dn_syl("a", ("neg", "b"), "c"), 4)
        f2 = enumerate_frags(dn_syl("d", ("neg", "e"), "d"), 4)
        big = [f for f in f1 if f.size == 2][0], [f for f in f2 if f.size == 2][0]
        steps, sorts = antiunify(list(big), T)
        # dn's parameter (imp x z) and syl's (x, y, z): x differs as (a, d), y keeps its (neg _) and generalizes
        # its argument, z differs as (c, d); the same difference gets the same variable everywhere
        (op1, p1), (op2, p2) = steps
        self.assertEqual((op1, op2), ("dn", "syl"))
        self.assertEqual(p1[0], ("imp", p2[0], p2[2]))
        self.assertEqual(p2[1][0], "neg")
        self.assertEqual(len(sorts), 3)

    def test_invent_finds_the_recurring_fragment_with_its_general_statement(self):
        sols = {"t1": dn_syl("a", "b", "c"), "t2": dn_syl("c", "d", "e"), "t3": dn_syl("b", "b", "a"),
                "t4": step("ax", ("a", "b"))}
        lemmas, stats = invent(sols, T, known_keys=set(), count=5, max_steps=4, min_support=3, max_holes=3)
        self.assertEqual(len(lemmas), 1)
        lem = lemmas[0]
        self.assertEqual(shape_text(lem.shape), "dn(syl(_,_))")
        self.assertEqual(lem.support, 3)
        # names are given in order of first occurrence: the conclusion first, then the premises
        self.assertEqual(lem.conclusion, ("neg", ("neg", ("imp", "a", "b"))))
        self.assertEqual(lem.premises, (("imp", "a", "c"), ("imp", "c", "b")))
        self.assertEqual(lem.sources, ("t1", "t2", "t3"))
        # the proof the lemma carries: dn over syl over its two premises
        self.assertEqual(lem.tree(), ("dn", (("imp", "a", "b"),), (("syl", ("a", "c", "b"), (("hole", 0), ("hole", 1))),)))

    def test_a_statement_the_library_has_is_not_new(self):
        sols = {"t1": dn_syl("a", "b", "c"), "t2": dn_syl("c", "d", "e"), "t3": dn_syl("b", "b", "a")}
        key = statement_key((("imp", "b", "c"), ("imp", "a", "b")), ("neg", ("neg", ("imp", "a", "c"))), T.var_sort)
        lemmas, stats = invent(sols, T, known_keys={key}, count=5, max_steps=4, min_support=3, max_holes=3)
        self.assertEqual(lemmas, [])
        self.assertEqual(stats["considered"][0]["why"], "already in the library")

    def test_statement_key_ignores_names_and_premise_order(self):
        k1 = statement_key((("imp", "a", "b"), ("imp", "b", "c")), ("imp", "a", "c"), T.var_sort)
        k2 = statement_key((("imp", "e", "f"), ("imp", "d", "e")), ("imp", "d", "f"), T.var_sort)
        k3 = statement_key((("imp", "a", "b"), ("imp", "b", "c")), ("imp", "c", "a"), T.var_sort)
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1, k3)

    def test_too_few_names_refuses_the_lemma(self):
        class Few(Toy):
            def var_names(self, sort):
                return ["a", "b"]
        f = [x for x in enumerate_frags(dn_syl("a", "b", "c"), 4) if x.size == 2]
        self.assertIsNone(build_lemma(f[0].shape(), f, Few(), support=1))

    def test_random_fragments_match_sizes_exclude_chosen_shapes_and_repeat_for_a_seed(self):
        sols = {"t1": dn_syl("a", "b", "c"), "t2": dn_syl("c", "d", "e"),
                "t3": step("dn", (("imp", "a", "b"),), (step("mp", ("a", ("imp", "a", "b")),
                                                             (given("a"), given(("imp", "a", ("imp", "a", "b"))))),))}
        chosen = {("dn", (("syl", ("_", "_")),))}
        r1, _ = random_fragments(sols, T, [2], set(), chosen, set(), seed=5)
        r2, _ = random_fragments(sols, T, [2], set(), chosen, set(), seed=5)
        self.assertEqual(len(r1), 1)
        self.assertEqual(shape_text(r1[0].shape), "dn(mp(_,_))")
        self.assertEqual((r1[0].premises, r1[0].conclusion), (r2[0].premises, r2[0].conclusion))


# ---- the proof form ----------------------------------------------------------------------------------------------
class TestProofForm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from rsi6 import fetch
        from rsi6.experiments.dev_proof_depth import SETMM
        from rsi6.experiments.pred_sections import PRED_START, dev_text, ranges
        from rsi6.kernel.metamath import Database
        from rsi6.learner.invention_mm import MMDomain, TextMap, header_end
        if not os.path.exists(SETMM):
            fetch.fetch("setmm", quiet=True)
        cls.text = open(SETMM).read()
        cls.dt = dev_text(cls.text)
        cls.db = Database.read(cls.dt)
        cls.r = ranges(cls.text)
        cls.tm = TextMap(cls.text, len(cls.dt))
        cls.dom = MMDomain(cls.db, declared=cls.tm.floats_at(len(cls.dt)))
        cls.floor = header_end(cls.text, PRED_START)
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.proofs = json.load(open(os.path.join(here, "results", "generations_20261201", "proofs_chain.json")))[
            "proofs"]["M6"]

    def trees(self):
        from rsi6.learner.invention_mm import proof_tree
        return {lab: proof_tree(self.db, self.dom, lab, pf) for lab, pf in sorted(self.proofs.items())}

    def test_every_committed_proof_of_the_sixth_generation_becomes_a_tree_of_its_theorem(self):
        trees = self.trees()
        self.assertEqual(len(trees), 195)

    def test_invented_lemmas_are_placed_after_what_they_use_and_both_checkers_accept_them(self):
        from rsi6.learner.invention_mm import check_both, insert, lemma_text, place
        lemmas, _ = invent(self.trees(), self.dom, set(), count=6, max_steps=4, min_support=2, max_holes=3)
        self.assertEqual(len(lemmas), 6)
        blocks, labels = [], []
        for k, lem in enumerate(lemmas, 1):
            off = place(self.dom, lem, self.tm, self.floor)
            self.assertGreaterEqual(off, self.floor)
            blocks.append((off, lemma_text(self.db, self.dom, lem, f"tlem{k}", self.tm.floats_at(off))))
            labels.append(f"tlem{k}")
        text = insert(self.dt, blocks)
        with tempfile.TemporaryDirectory() as d:
            res = check_both(text, labels, os.path.join(d, "t.mm"))
        self.assertTrue(all(k and i for k, i, _ in res.values()), res)

    def test_a_lemma_whose_distinct_variable_condition_is_dropped_is_refused_by_both(self):
        from rsi6.learner.invention_mm import check_both, insert, lemma_text, place
        lemmas, _ = invent(self.trees(), self.dom, set(), count=32, max_steps=4, min_support=2, max_holes=3)
        with_dv = None
        for lem in lemmas:
            off = place(self.dom, lem, self.tm, self.floor)
            block = lemma_text(self.db, self.dom, lem, "tlemd", self.tm.floats_at(off))
            if "$d" in block:
                with_dv = (off, block)
                break
        self.assertIsNotNone(with_dv)
        off, block = with_dv
        stripped = "\n".join(line for line in block.split("\n") if "$d" not in line)
        with tempfile.TemporaryDirectory() as d:
            res = check_both(insert(self.dt, [(off, stripped)]), ["tlemd"], os.path.join(d, "t.mm"))
        k_ok, i_ok, _ = res["tlemd"]
        self.assertFalse(k_ok)
        self.assertFalse(i_ok)

    def test_a_lemma_placed_before_an_assertion_it_uses_is_refused_by_both(self):
        from rsi6.learner.invention_mm import check_both, insert, lemma_text, place
        lemmas, _ = invent(self.trees(), self.dom, set(), count=32, max_steps=4, min_support=2, max_holes=3)
        from rsi6.learner.invention_mm import lemma_vars, used_labels
        # a lemma whose proof uses an assertion of the train part, put after its variables are declared but before
        # that assertion
        declared = {v: o for o, v, _ in self.tm.floats}
        block = None
        for lem in lemmas:
            off = place(self.dom, lem, self.tm, self.floor)
            early = max([self.floor] + [declared[v] for v in lemma_vars(lem)])
            used = max(self.tm.ends[lab] for lab in used_labels(self.dom, lem))
            if early < used:
                block = lemma_text(self.db, self.dom, lem, "tleme", self.tm.floats_at(off))
                break
        self.assertIsNotNone(block)
        with tempfile.TemporaryDirectory() as d:
            res = check_both(insert(self.dt, [(early, block)]), ["tleme"], os.path.join(d, "t.mm"))
        self.assertFalse(res["tleme"][0])
        self.assertFalse(res["tleme"][1])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
