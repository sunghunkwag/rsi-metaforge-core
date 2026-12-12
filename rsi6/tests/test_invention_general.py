"""Lemma invention, attempt 3 (Track A, instruction 34): every fragment generalized to the most general statement its
steps allow. The generalization on toy domains (no data), and the proof form's candidates through both Metamath
checkers (fetches set.mm by hash on first use).

    python -m rsi6.tests.test_invention_general
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

from rsi6.learner.invention import Domain, Given, Step, build_lemma, enumerate_frags, instances, shape_text, statement_key
from rsi6.learner.invention_general import (build_general, instance_of, match, pool, random_fragments, resolve,
                                            unify)


class Toy(Domain):
    """Implication and negation over one sort, as in the tests of attempts 1 and 2."""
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


def step(op, params, kids=(), dom=T):
    prem, res = dom.instantiate(op, params)
    for k, p in zip(kids, prem):
        assert k.result == p
    return Step(op, params, kids, res)


def given(t):
    return Given("h", t)


class TestUnify(unittest.TestCase):
    def test_unifier_occurs_check_and_sorts(self):
        from rsi6.learner.invention import _Var

        def v(name, sort):
            x = _Var(name)
            x.sort = sort
            return x

        p, q, s = v("?p", "p"), v("?q", "p"), v("?s", "s")
        S = {}
        self.assertTrue(unify(("imp", p, q), ("imp", ("neg", q), "a"), S))
        self.assertEqual(resolve(("imp", p, q), S), ("imp", ("neg", "a"), "a"))
        self.assertFalse(unify(p, ("neg", p), {}))                     # occurs check
        self.assertFalse(unify(p, s, {}))                              # two sorts are never identified

    def test_match_is_one_way(self):
        self.assertTrue(match(("imp", "a", "b"), ("imp", ("neg", "c"), "c"), {}))
        self.assertFalse(match(("imp", ("neg", "c"), "c"), ("imp", "a", "b"), {}))
        self.assertFalse(match(("imp", "a", "a"), ("imp", "b", "c"), {}))


class TestGeneral(unittest.TestCase):
    def test_a_fragment_becomes_its_steps_schema_under_its_own_wiring(self):
        # dn(syl(_, _)) seen once with compound terms: the lemma keeps only what the steps need
        x, y, z = ("neg", "a"), ("imp", "b", "c"), ("neg", ("neg", "d"))
        s = step("syl", (x, y, z), (given(("imp", x, y)), given(("imp", y, z))))
        tree = step("dn", (("imp", x, z),), (s,))
        frag = [f for f in enumerate_frags(tree, 4) if f.size == 2][0]
        g = build_general(frag, T)
        # names by sort in order of first occurrence: the conclusion's first, then the premises'
        self.assertEqual(g.premises, (("imp", "a", "c"), ("imp", "c", "b")))
        self.assertEqual(g.conclusion, ("neg", ("neg", ("imp", "a", "b"))))
        self.assertEqual(g.steps, [("dn", (("imp", "a", "b"),)), ("syl", ("a", "c", "b"))])
        # the single instance, as attempt 2 made it, is a strict instance of it
        au = build_lemma(frag.shape(), [frag], T, 1)
        self.assertTrue(instance_of((au.premises, au.conclusion), (g.premises, g.conclusion)))
        self.assertFalse(instance_of((g.premises, g.conclusion), (au.premises, au.conclusion)))

    def test_the_wiring_constrains_the_statement(self):
        # mp(_, ax): ax's result fills mp's second premise, so from |- a it gives |- ( b -> a )
        a, b = ("neg", "c"), ("imp", "d", "d")
        tree = step("mp", (a, ("imp", b, a)), (given(a), step("ax", (a, b))))
        frag = [f for f in enumerate_frags(tree, 4) if f.size == 2][0]
        g = build_general(frag, T)
        self.assertEqual(g.premises, ("b",))
        self.assertEqual(g.conclusion, ("imp", "a", "b"))
        self.assertEqual([op for op, _ in g.steps], ["mp", "ax"])

    def test_the_statement_depends_on_the_shape_alone(self):
        def dn_syl(x, y, z):
            s = step("syl", (x, y, z), (given(("imp", x, y)), given(("imp", y, z))))
            return step("dn", (("imp", x, z),), (s,))

        sols = {"t1": dn_syl("a", ("neg", "b"), "c"), "t2": dn_syl(("imp", "d", "e"), "e", "e")}
        inst = instances(sols, 4)
        occ = inst[("dn", (("syl", ("_", "_")),))]
        keys = {statement_key(build_general(f, T).premises, build_general(f, T).conclusion, T.var_sort)
                for _, f in occ}
        self.assertEqual(len(keys), 1)
        g = build_general(occ[0][1], T)
        for _, f in occ:                                               # every instance is an instance of it
            spec = ([f.node.kids[0].kids[0].result, f.node.kids[0].kids[1].result], f.node.result)
            self.assertTrue(instance_of(spec, (g.premises, g.conclusion)))

    def test_sorts_are_kept_apart(self):
        class Two(Toy):
            OPS = {"gen": 2, "sp": 2}

            def param_sorts(self, op):
                return ("p", "s")

            def arg_sorts(self, ctor):
                return ("s", "p") if ctor == "all" else ("p",)

            def instantiate(self, op, params):
                x, s = params
                if op == "gen":
                    return (x,), ("all", s, x)
                return (("all", s, x),), x

            def var_sort(self, v):
                return "s" if v in ("u", "w") else "p"

            def var_names(self, sort):
                return ["u", "w"] if sort == "s" else ["a", "b", "c"]

        D = Two()
        tree = step("sp", ("a", "u"), (step("gen", ("a", "u"), (given("a"),), D),), D)
        frag = [f for f in enumerate_frags(tree, 4) if f.size == 2][0]
        g = build_general(frag, D)
        self.assertEqual(g.premises, ("a",))
        self.assertEqual(g.conclusion, "a")
        self.assertEqual(g.steps, [("sp", ("a", "u")), ("gen", ("a", "u"))])


class TestPoolAndControl(unittest.TestCase):
    def test_pool_gives_one_candidate_per_statement_with_every_source(self):
        def dn_mp(x, y):
            m = step("mp", (x, ("imp", y, x)), (given(x), step("ax", (x, y))))
            return step("dn", (("imp", y, x),), (m,))

        sols = {"t1": dn_mp("a", "b"), "t2": dn_mp(("neg", "c"), "d")}
        cands, stats = pool(sols, T, known_keys=set(), max_steps=4, max_holes=3)
        keys = [statement_key(c.premises, c.conclusion, T.var_sort) for c in cands]
        self.assertEqual(len(keys), len(set(keys)))
        for c in cands:
            self.assertEqual(c.sources, ("t1", "t2"))
        known = {keys[0]}
        cands2, stats2 = pool(sols, T, known_keys=known, max_steps=4, max_holes=3)
        self.assertEqual(len(cands2), len(cands) - 1)
        self.assertIn("already in the library", [c["why"] for c in stats2["considered"]])

    def test_random_fragments_are_generalized_the_same_way_and_deterministic(self):
        def chain(x, y, z):
            node = step("syl", (x, y, z), (given(("imp", x, y)), given(("imp", y, z))))
            for _ in range(3):
                node = step("dn", (node.result,), (node,))
            return node

        sols = {"t1": chain(("neg", "a"), "b", "c")}
        a, _ = random_fragments(sols, T, [2, 3], set(), set(), set(), seed=7)
        b, _ = random_fragments(sols, T, [2, 3], set(), set(), set(), seed=7)
        self.assertEqual([(x.premises, x.conclusion) for x in a], [(x.premises, x.conclusion) for x in b])
        for lem in a:
            self.assertEqual(lem.premises, tuple(build_general_of(sols, lem).premises))


def build_general_of(sols, lem):
    for shape, occ in instances(sols, 4).items():
        if shape == lem.shape:
            return build_general(occ[0][1], T)
    raise AssertionError("shape not found")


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

    def test_general_candidates_are_placed_and_accepted_by_both_checkers(self):
        from rsi6.experiments.dev_lemma_invention import known_keys
        from rsi6.experiments.dev_lemma_invention_2 import check_many
        from rsi6.learner.invention_mm import lemma_text, place, proof_tree
        trees = {lab: proof_tree(self.db, self.dom, lab, pf) for lab, pf in sorted(self.proofs.items())}
        cands, stats = pool(trees, self.dom, known_keys(self.db, self.r, self.dom), max_steps=4, max_holes=3)
        self.assertGreater(len(cands), 100)
        items = []
        # the first twelve, and twelve that are strictly more general than their shape's single instance
        picked = cands[:12]
        inst = instances(trees, 4)
        for lem in cands[12:]:
            occ = inst[lem.shape]
            if len(occ) == 1:
                au = build_lemma(lem.shape, [occ[0][1]], self.dom, 1)
                if not instance_of((lem.premises, lem.conclusion), (au.premises, au.conclusion)):
                    picked.append(lem)
            if len(picked) >= 24:
                break
        self.assertEqual(len(picked), 24)
        for k, lem in enumerate(picked, 1):
            off = place(self.dom, lem, self.tm, self.floor)
            self.assertGreaterEqual(off, self.floor)
            items.append((off, lemma_text(self.db, self.dom, lem, f"tgen{k}", self.tm.floats_at(off)), f"tgen{k}"))
        with tempfile.TemporaryDirectory() as d:
            res = check_many(self.dt, items, os.path.join(d, "t.mm"))
        self.assertTrue(all(k and i for k, i, _ in res.values()), res)

    def test_every_instance_of_a_shape_is_an_instance_of_its_general_statement(self):
        from rsi6.learner.invention_mm import proof_tree
        trees = {lab: proof_tree(self.db, self.dom, lab, pf) for lab, pf in sorted(self.proofs.items())[:60]}
        for shape, occ in instances(trees, 4).items():
            g = build_general(occ[0][1], self.dom)
            self.assertIsNotNone(g, shape_text(shape))
            for _, f in occ:
                au = build_lemma(shape, [f], self.dom, 1)
                self.assertTrue(instance_of((au.premises, au.conclusion), (g.premises, g.conclusion)),
                                shape_text(shape))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
