"""Tests of ideas 1, 2 and 4 of 2026-12-07: the view-growing learner, the goal-free learner and the
channels of the chains (``rsi6/learner/ideas``, ``rsi6/experiments/dev_views_chain.py``). No data."""
import json
import unittest

import numpy as np

from rsi6.experiments import dev_views_chain as chain
from rsi6.kernel.problem import AssignProblem, Meter, view
from rsi6.learner import learner as base
from rsi6.learner import plug
from rsi6.learner.ideas import goalfree, views

D1 = plug.incumbent("d1")


class Fixture(AssignProblem):
    """Each variable pays a random cost per option; options hold two."""

    def __init__(self, n, k, seed, meter, ordered=False):
        self.table = np.random.default_rng(seed).random((n, k))
        super().__init__(n, k, hard=[False], ordered=ordered, capacity=np.full(k, 2), var_opt=(self.table,), meter=meter)

    def partial_totals(self, a):
        placed = a >= 0
        return np.array([self.table[np.flatnonzero(placed), a[placed]].sum()])


def problems(limit, ordered=False, n=8, k=5, count=8):
    meter = Meter(limit)
    return [view(Fixture(n, k, seed, meter, ordered)) for seed in range(count)]


class TestExpressions(unittest.TestCase):
    def test_evaluate(self):
        cols = {"a": np.array([1.0, -2.0, 3.0]), "b": np.array([0.5, 0.5, 0.5])}
        self.assertTrue(np.allclose(views.evaluate(["add", ["var", "a"], ["var", "b"]], cols, 3), [1.5, -1.5, 3.5]))
        self.assertTrue(np.allclose(views.evaluate(["max", ["var", "a"], ["const", 0.0]], cols, 3), [1.0, 0.0, 3.0]))
        self.assertTrue(np.allclose(views.evaluate(["rank", ["var", "a"]], cols, 3), [0.5, 0.0, 1.0]))
        self.assertTrue(np.allclose(views.evaluate(["var", "missing"], cols, 3), 0.0))     # a name the problem lacks
        self.assertTrue(np.allclose(views.evaluate(["step", ["neg", ["var", "a"]]], cols, 3), [0.0, 1.0, 0.0]))

    def test_prior_is_d1s_starting_weights(self):
        P = problems(1e9)[0]
        lay = base.Layout(P, D1)
        rng = np.random.default_rng(0)
        s = P.start()
        D = P.candidates(s, [0])[0]
        F = base._opt_features(P, lay, base.Context(P, lay), s, 0, D, P.allowed(s), 0)
        by_weights = F @ lay.prior(D1)[:lay.n_opt]
        by_view = views.evaluate(views.PRIOR["o"], dict(zip(lay.opt_names, F.T)), P.n_opts)
        self.assertTrue(np.allclose(by_weights, by_view))
        del rng

    def test_mutation_keeps_json_and_limits(self):
        rng = np.random.default_rng(1)
        expr = views.PRIOR["o"]
        for _ in range(200):
            child = views.mutate(expr, rng, ["dsoft", "usage", "vo[0]"])
            json.dumps(child)
            if views.fits({"o": child, "v": None}):
                expr = child
        self.assertLessEqual(views.size({"o": expr, "v": None}), views.MAX_NODES)


class TestViewsLearner(unittest.TestCase):
    def test_contract_and_library(self):
        for ordered in (False, True):
            learner = views.Learner(D1)
            ps = problems(60000.0, ordered)
            cap, memory, report = learner.acquire(ps, np.random.default_rng(2), {"views": [views.PRIOR]})
            json.dumps(cap)
            json.dumps(memory)
            self.assertIn("views", memory)
            self.assertLessEqual(len(memory["views"]), views.LIBRARY)
            P = problems(500.0, ordered, count=1)[0]
            answer = learner.apply(cap, P, np.random.default_rng(3))
            self.assertTrue(P.well_formed(answer))

    def test_untrained_answer_is_d1s(self):
        P1, P2 = problems(400.0, count=1)[0], problems(400.0, count=1)[0]
        a = views.Learner(D1).apply(None, P1, np.random.default_rng(5))
        b = base.Learner(D1).apply(None, P2, np.random.default_rng(5))
        self.assertTrue(np.array_equal(a, b))

    def test_prior_view_answers_as_d1(self):
        P1, P2 = problems(400.0, count=1)[0], problems(400.0, count=1)[0]
        a = views.Learner(D1).apply({"kind": "view", "view": views.PRIOR, "learned": False}, P1, np.random.default_rng(7))
        b = base.Learner(D1).apply(None, P2, np.random.default_rng(7))
        self.assertTrue(np.array_equal(a, b))

    def test_a_tiny_budget_learns_nothing_and_says_so(self):
        cap, _, report = views.Learner(D1).acquire(problems(40.0), np.random.default_rng(0), None)
        self.assertFalse(cap["learned"])
        self.assertIsNotNone(report["failed"])


class TestGoalFree(unittest.TestCase):
    def test_contract(self):
        for ordered in (False, True):
            learner = goalfree.Learner(D1)
            cap, memory, report = learner.acquire(problems(60000.0, ordered), np.random.default_rng(4), None)
            json.dumps(cap)
            self.assertGreater(report["rounds"], 0)
            P = problems(500.0, ordered, count=1)[0]
            self.assertTrue(P.well_formed(learner.apply(cap, P, np.random.default_rng(5))))

    def test_hypothesis_fits_a_linear_cost_to_go(self):
        rng = np.random.default_rng(0)
        F = rng.random((200, 3))
        p = rng.random(200)
        y = 2.0 * F[:, 1] - 1.0 * p + 0.5
        h = goalfree.Hypothesis(("b",), ["a", "b", "c"])
        h.fit(F, p, y)
        self.assertLess(h.error(F, p, y), 0.01 * float(np.var(y)))      # the ridge penalty shrinks a little
        self.assertAlmostEqual(float(h.coef[0]), 2.0, delta=0.15)

    def test_untrained_answer_is_d1s(self):
        P1, P2 = problems(400.0, count=1)[0], problems(400.0, count=1)[0]
        a = goalfree.Learner(D1).apply(None, P1, np.random.default_rng(5))
        b = base.Learner(D1).apply(None, P2, np.random.default_rng(5))
        self.assertTrue(np.array_equal(a, b))


class TestChannels(unittest.TestCase):
    def test_channels(self):
        big = {"o": ["add"] + [["var", "dsoft"], ["add", ["var", "usage"], ["add", ["var", "a"], ["add", ["var", "b"], ["var", "c"]]]]], "v": None}
        small = views.PRIOR
        memory = {"views": [big, small, small, small]}
        self.assertEqual(chain.through("none", memory), {})
        self.assertEqual(len(chain.through("wide", memory)["views"]), 4)
        narrow = chain.through("narrow", memory)["views"]
        self.assertLessEqual(len(narrow), chain.NARROW_K)
        self.assertTrue(all(views.size(v) <= chain.NARROW_NODES for v in narrow))


class TestReadings(unittest.TestCase):
    def test_pair_reading_of_a_made_up_evaluation(self):
        import os
        import tempfile
        from rsi6.experiments import read_ideas
        runs = []
        for c in ("k1", "k2"):
            for seed in range(1, 9):
                for name, acq in (("a", 0.5), ("b", 0.5 + 0.01 + 0.001 * seed)):
                    runs.append({"learner": name, "category": c, "seed": seed, "untrained": 0.4, "acquired": acq,
                                 "gain": acq - 0.4, "cpu": {"acquire": 1.0, "apply": 0.1}, "error": None})
        data = {"budget": {"train": 40.0}, "categories": ["k1", "k2"], "seeds": list(range(1, 9)),
                "learners": {"a": {"x": 1}, "b": {"x": 2}}, "runs": runs}
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "e.json")
        with open(path, "w") as handle:
            json.dump(data, handle)
        r = read_ideas.pair(path, path, "a", "b", ["k1", "k2"])
        self.assertAlmostEqual(r["deciding"]["mean_change"]["acquired"], 0.0145, places=9)
        self.assertLess(r["deciding"]["sign_flip"]["p"], 0.01)
        self.assertAlmostEqual(r["deciding"]["cpu"]["ratio"], 1.0)
        self.assertTrue(r["supported"])


if __name__ == "__main__":
    unittest.main()
