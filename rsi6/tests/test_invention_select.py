"""Lemma invention, attempt 2 (Track A, instruction 34): candidates kept by their measured use. The selection on a toy
domain (no data), and the proof form's candidates through both checkers (fetches set.mm by hash on first use).

    python -m rsi6.tests.test_invention_select
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

from rsi6.learner.invention import Domain, Given, Step, shape_text, statement_key
from rsi6.learner.invention_select import pool, select, utility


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
    s = step("syl", (x, y, z), (given(("imp", x, y)), given(("imp", y, z))))
    return step("dn", (("imp", x, z),), (s,))


def dn_mp(x, y):
    m = step("mp", (x, ("imp", y, x)), (given(x), step("ax", (x, y))))
    return step("dn", (("imp", y, x),), (m,))


class TestPool(unittest.TestCase):
    def test_every_shape_is_a_candidate_even_once_and_sources_are_the_solutions_it_occurs_in(self):
        sols = {"t1": dn_syl("a", "b", "c"), "t2": dn_syl("c", "d", "e"), "t3": dn_mp("a", "b")}
        cands, stats = pool(sols, T, known_keys=set(), max_steps=4, max_holes=3)
        shapes = {shape_text(c.shape): c for c in cands}
        self.assertIn("dn(syl(_,_))", shapes)                 # seen twice
        self.assertIn("dn(mp(_,_))", shapes)                  # seen once: still a candidate
        self.assertEqual(shapes["dn(syl(_,_))"].sources, ("t1", "t2"))
        self.assertEqual(shapes["dn(mp(_,_))"].sources, ("t3",))
        self.assertEqual(stats["candidates"], len(cands))

    def test_a_statement_the_library_has_is_not_a_candidate(self):
        sols = {"t1": dn_syl("a", "b", "c"), "t2": dn_syl("c", "d", "e")}
        key = statement_key((("imp", "a", "b"), ("imp", "b", "c")), ("neg", ("neg", ("imp", "a", "c"))), T.var_sort)
        cands, stats = pool(sols, T, known_keys={key}, max_steps=4, max_holes=3)
        self.assertNotIn("dn(syl(_,_))", [shape_text(c.shape) for c in cands])
        self.assertIn("already in the library", [c["why"] for c in stats["considered"]])

    def test_candidates_have_distinct_statements_and_every_source(self):
        # two solutions of the same form under other names: every shape occurs in both
        sols = {"t1": dn_mp("a", "b"), "t2": dn_mp("c", "d")}
        cands, _ = pool(sols, T, known_keys=set(), max_steps=4, max_holes=3)
        keys = [statement_key(c.premises, c.conclusion, T.var_sort) for c in cands]
        self.assertEqual(len(keys), len(set(keys)))
        for c in cands:
            self.assertEqual(c.sources, ("t1", "t2"))


class TestUtility(unittest.TestCase):
    def test_counts_only_cited_use_on_other_problems_that_the_baseline_missed_or_paid_more_for(self):
        cands = {"l1": {"p1"}, "l2": set()}
        trial = {"p1": (True, 10, ["l1"]),           # a source of l1: never counts for it
                 "p2": (True, 10, ["l1", "l2"]),     # the baseline did not solve it: counts for both
                 "p3": (True, 50, ["l2"]),           # the baseline solved it more cheaply: cited, not helped
                 "p4": (True, 5, []),                # solved without citing anything: counts for nobody
                 "p5": (False, 99, [])}
        baseline = {"p1": (True, 30), "p2": (False, 99), "p3": (True, 20), "p4": (False, 99), "p5": (True, 7)}
        u = utility(cands, trial, baseline)
        self.assertEqual(u["l1"], {"helped": ["p2"], "cited": ["p2"]})
        self.assertEqual(u["l2"], {"helped": ["p2"], "cited": ["p2", "p3"]})

    def test_a_cheaper_solution_than_the_baselines_counts(self):
        u = utility({"l": set()}, {"p": (True, 10, ["l"])}, {"p": (True, 11)})
        self.assertEqual(u["l"]["helped"], ["p"])
        u = utility({"l": set()}, {"p": (True, 11, ["l"])}, {"p": (True, 11)})
        self.assertEqual(u["l"]["helped"], [])


class TestSelect(unittest.TestCase):
    def test_order_threshold_and_cap(self):
        sols = {"t1": dn_syl("a", "b", "c"), "t2": dn_mp("a", "b")}
        cands, _ = pool(sols, T, known_keys=set(), max_steps=4, max_holes=3)
        lem = {f"c{k}": c for k, c in enumerate(cands)}
        names = sorted(lem)
        util = {n: {"helped": [], "cited": []} for n in names}
        util[names[0]]["helped"] = ["x"]
        if len(names) > 1:
            util[names[1]]["helped"] = ["x", "y"]
        kept = select(lem, util, count=5, min_utility=1)
        self.assertEqual(kept[0], names[1] if len(names) > 1 else names[0])
        self.assertTrue(all(len(util[n]["helped"]) >= 1 for n in kept))
        self.assertEqual(select(lem, util, count=1, min_utility=1), kept[:1])
        self.assertEqual(select(lem, util, count=5, min_utility=3), [])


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

    def test_candidates_of_the_sixth_generation_are_placed_and_accepted_by_both_checkers(self):
        from rsi6.experiments.dev_lemma_invention import known_keys
        from rsi6.experiments.dev_lemma_invention_2 import check_many
        from rsi6.learner.invention_mm import lemma_text, place, proof_tree
        trees = {lab: proof_tree(self.db, self.dom, lab, pf) for lab, pf in sorted(self.proofs.items())}
        cands, stats = pool(trees, self.dom, known_keys(self.db, self.r, self.dom), max_steps=4, max_holes=3)
        # more candidates than attempt 1's recurring shapes (28 lemmas from 36 shapes of support >= 2)
        self.assertGreater(len(cands), 100)
        items = []
        for k, lem in enumerate(cands[:12], 1):
            off = place(self.dom, lem, self.tm, self.floor)
            self.assertGreaterEqual(off, self.floor)
            items.append((off, lemma_text(self.db, self.dom, lem, f"tsel{k}", self.tm.floats_at(off)), f"tsel{k}"))
        with tempfile.TemporaryDirectory() as d:
            res = check_many(self.dt, items, os.path.join(d, "t.mm"))
        self.assertTrue(all(k and i for k, i, _ in res.values()), res)

    def test_a_refused_text_is_split_until_the_refused_block_is_alone(self):
        from rsi6.experiments.dev_lemma_invention_2 import check_many
        from rsi6.learner.invention_mm import header_end
        from rsi6.experiments.pred_sections import PRED_START
        good = "\n  ${\n    tselok $p |- ( ph -> ph ) $=\n      wph id $.\n  $}\n"
        bad = "\n  ${\n    tselbad $p |- ( ph -> undeclaredsymbol ) $=\n      wph id $.\n  $}\n"
        off = header_end(self.text, PRED_START)
        with tempfile.TemporaryDirectory() as d:
            res = check_many(self.dt, [(off, good, "tselok"), (off, bad, "tselbad")], os.path.join(d, "t.mm"))
        self.assertTrue(res["tselok"][0] and res["tselok"][1], res)
        self.assertFalse(res["tselbad"][0] or res["tselbad"][1])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
