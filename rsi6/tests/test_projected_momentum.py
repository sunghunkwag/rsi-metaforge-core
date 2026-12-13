import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import momentum_transfer as run
from rsi6.learner import projected_momentum as momentum, recursive_optimizer as original


class TestGeometry(unittest.TestCase):
    def test_projection_only_removes_the_component_pointing_uphill(self):
        v = np.array([[2., 3.], [-2., 3.], [-2., 3.]])
        h = np.array([[1., 0.], [1., 0.], [0., 0.]])
        args = (v, h, momentum.dot(v, h, True), momentum.dot(h, h, True))
        out = momentum.corrected(*args, "project")
        np.testing.assert_allclose(out, [[2., 3.], [0., 3.], [-2., 3.]])
        np.testing.assert_allclose(momentum.corrected(*args, "restart")[1], [0., 0.])
        np.testing.assert_allclose(momentum.corrected(*args, "plain"), v)

    def test_budget_and_batch_independence(self):
        rng = np.random.default_rng(2)
        start = rng.normal(size=(12, 7))
        for mode in ("project", "plain", "restart", "accelerated"):
            state = dict(original.initial(), mode=mode, theta=rng.normal(size=5).tolist())
            calls = []
            def grad(x):
                calls.append(1)
                return x + np.sin(x)
            actual = momentum.solve(state, start, grad, 2., 12, batch=True)
            self.assertEqual(len(calls), 12)
            direct = [momentum.solve(state, x, grad, 2., 12) for x in start]
            np.testing.assert_allclose(actual, direct, atol=1e-13)
            if mode in ("plain", "accelerated"):
                previous = [original.solve(state, x, grad, 2., 12, accelerated=mode=="accelerated")
                            for x in start]
                np.testing.assert_allclose(actual, previous, atol=1e-13)

    def test_old_gap_and_new_plain_gap_agree(self):
        rng = np.random.default_rng(102)
        tasks = run.Curve(rng.normal(size=(15, 60)))
        theta = rng.normal(size=5) / 3.
        self.assertAlmostEqual(tasks(theta), tasks.loss(theta, "plain"))

    def test_new_mode_must_also_clear_the_gate(self):
        parent = dict(original.initial(), mode="plain")
        loss = lambda t, m: float(np.sum((t - 1.)**2))
        penalize = lambda t, m: loss(t, m) + (m == "project") * 10.
        state, row = momentum.advance(parent, loss, loss, penalize, 12., "project")
        self.assertEqual(state, parent)
        self.assertFalse(row["accepted"])
        self.assertEqual(row["proposal"]["mode"], "project")
        state, row = momentum.advance(parent, loss, loss, loss, 12., "project")
        self.assertEqual(state["mode"], "project")
        self.assertTrue(row["accepted"])

    def test_smooth_dual_batch_respects_individual_scales(self):
        from types import SimpleNamespace
        rng = np.random.default_rng(4)
        samples = [SimpleNamespace(_r=rng.uniform(size=(3, 9)), _p=rng.normal(size=9),
                                   _b=rng.uniform(size=3), scale=i + 2.) for i in range(5)]
        group = run.Prices(list(enumerate(samples)))
        prices = rng.uniform(size=(5, 3))
        for i, p in enumerate(samples):
            logits = (p._p - p._r.T @ prices[i]) / .1
            expected = p._b - p._r @ (1 / (1 + np.exp(-logits)))
            np.testing.assert_allclose(group.gradient(prices)[i], expected)
            self.assertEqual(group.scale[i, 0], p.scale)

    def test_corrupt_archive_never_reaches_confirmation(self):
        with patch.object(run.large_allocation, "load") as loader, self.assertRaises(ValueError):
            run.score(dict(digest="not a digest"), confirm=True)
        loader.assert_not_called()
