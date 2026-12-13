from itertools import product
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from rsi6.experiments import cold_allocation as allocation
from rsi6.kernel.ledger import digest


class TestColdAllocation(unittest.TestCase):
    def setUp(self):
        self.p = np.array([8., 7., 5., 2., 2.])
        self.r = np.array([[5., 1., 4., 2., 2.], [1., 4., 3., 2., 2.]])
        self.b = np.array([8., 7.])
        self.items = np.array(list(product((0, 1), repeat=len(self.p))))
        feasible = (self.items @ self.r.T <= self.b).all(axis=1)
        self.optimum = float((self.items[feasible] @ self.p).max())
        self.instance = dict(profit=self.p, use=self.r, limit=self.b)
        self.env = SimpleNamespace(instances={"toy": self.instance},
                                   reference=Mock(return_value=self.optimum),
                                   score=Mock(side_effect=lambda key, a: float(a @ self.p / self.optimum)))
        self.problem = allocation.Problem("toy", self.env)

    def test_gradient_and_curvature_without_reference_or_scorer(self):
        problem = self.problem
        for point in (problem.start, np.array([0.28, 0.64]), np.array([0.7, 0.08])):
            h = 1e-6
            numeric = [(problem.smooth(point + step) - problem.smooth(point - step)) / (2 * h)
                       for step in h * np.eye(len(point))]
            gradient = problem.gradient(point)
            np.testing.assert_allclose(gradient, numeric, rtol=1e-6, atol=1e-8)
            step = problem.project(point - gradient / problem.scale)
            self.assertLessEqual(problem.smooth(step), problem.smooth(point) + 1e-12)
            self.assertLessEqual(np.linalg.norm(problem.gradient(step) - gradient),
                                 problem.scale * np.linalg.norm(step - point) + 1e-12)
        self.env.reference.assert_not_called()
        self.env.score.assert_not_called()

    def test_bound_matches_exhaustive_lagrangian_and_selection_is_feasible(self):
        for prices in (self.problem.start, np.array([.25, .55]), np.array([1.2, 1.4])):
            result = self.problem.metrics(prices)
            # Exhaust all binary selections in the original units, including infeasible ones.
            shadow = self.p.mean() * prices / self.r.mean(axis=1)
            bound = (self.items @ self.p + (self.b - self.items @ self.r.T) @ shadow).max()
            self.assertAlmostEqual(result["upper"], bound)
            self.assertGreaterEqual(bound, self.optimum)
            self.assertAlmostEqual(result["bound"], self.optimum / bound)
            chosen = result["selected"]
            self.assertEqual(len(chosen), len(set(chosen)))
            self.assertTrue((self.r[:, chosen].sum(axis=1) <= self.b).all())
            profit = self.p[chosen].sum()
            self.assertAlmostEqual(result["profit"], profit)
            self.assertAlmostEqual(result["feasible"], profit / self.optimum)
            np.testing.assert_array_equal(self.env.score.call_args.args[1],
                                          np.isin(np.arange(len(self.p)), chosen).astype(int))
        self.assertEqual(self.problem.metrics(self.problem.start)["selected"], [0, 1, 3])

    def test_invalid_inputs_and_inconsistent_reference(self):
        for bad in (dict(profit=np.zeros(5)), dict(profit=[1, 2, 3, 4, np.nan]),
                    dict(limit=[-1, 1]), dict(use=np.zeros((2, 5))), dict(use=np.eye(2))):
            self.env.instances["bad"] = {**self.instance, **bad}
            with self.assertRaises(ValueError):
                allocation.Problem("bad", self.env)
        for bad in ([0], [0, np.inf], [[0, 0]]):
            with self.assertRaises(ValueError):
                self.problem.gradient(bad)
        np.testing.assert_array_equal(self.problem.project([-1, 3]), [0, 3])
        with self.assertRaises(ValueError):
            self.problem.metrics([-1, 3])
        self.env.reference.return_value = 2 * self.p.sum()
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            self.problem.metrics(self.problem.start)

    def test_role_checked_before_loading(self):
        with (patch.object(allocation.roles, "check", return_value="target"),
              patch.object(allocation, "Knapsack") as loader,
              self.assertRaises(PermissionError)):
            allocation.load()
        loader.assert_not_called()

    def test_real_panels_are_disjoint_stratified_and_pinned(self):
        with (patch.object(allocation.Knapsack, "reference", side_effect=AssertionError),
              patch.object(allocation.Knapsack, "score", side_effect=AssertionError)):
            panels, info = allocation.load()
        self.assertEqual(digest(info), "0eecd988549f8e1885a76ff817e5f45dbc797bfeab7dd39a494b14a9a11e5000")
        self.assertEqual(info["ids_sha256"], digest(info["ids"]))
        self.assertEqual(set(panels), {"A", "B"})
        seen = set()
        for name, problems in panels.items():
            keys = [problem.key for problem in problems]
            self.assertEqual(keys, info["ids"][name])
            self.assertEqual(len(keys), 90)
            self.assertEqual(len(set(keys)), 90)
            self.assertTrue(seen.isdisjoint(keys))
            seen.update(keys)
            for group in allocation.FILES.values():
                for start in (0, 10, 20):
                    block = {f"{group}-{k:02d}" for k in range(start, start + 10)}
                    self.assertEqual(len(block.intersection(keys)), 5)
