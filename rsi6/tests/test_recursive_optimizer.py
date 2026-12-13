import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import dev_recursive_optimizer as run, optimizer_stream as stream
from rsi6.learner import recursive_optimizer as opt


class TestOptimizer(unittest.TestCase):
    def test_cold_uses_exact_budget_and_never_outer_velocity(self):
        start = np.array([[2., 3.], [-1., 1.]])
        calls = []
        def gradient(x):
            calls.append(x.copy())
            return 2*x
        state = dict(**opt.initial())
        state["velocity"] = [99.] * opt.WIDTH
        answer = opt.solve(state, start, gradient, 4., 12)
        self.assertEqual(len(calls), 12)
        np.testing.assert_allclose(start / 4096, answer)
        np.testing.assert_array_equal(calls[0], start)
        with self.assertRaises(ValueError):
            opt.solve(state, start, gradient, 0., 1)
        with self.assertRaises(ValueError):
            opt.solve(state, start, lambda x: x[0], 1., 1)

    def test_projected_displacement_and_batch_are_exact(self):
        rng = np.random.default_rng(77)
        x, v = rng.normal(size=(2, 5, 7))
        theta = rng.normal(size=5)
        def project(z):
            return np.maximum(0, z)
        vector, delta = opt.step(theta, x, v, np.sin, 2., project, batch=True)
        np.testing.assert_allclose(delta, vector - x)
        self.assertTrue(np.all(vector >= 0))
        for i in range(len(x)):
            item, movement = opt.step(theta, x[i], v[i], np.sin, 2., project)
            np.testing.assert_allclose(vector[i], item)
            np.testing.assert_allclose(delta[i], movement)

    def test_rejection_is_an_exact_rollback_including_momentum(self):
        parent = dict(version=1, theta=[.1]*5, velocity=[.03]*5)
        saved = json.dumps(parent)
        loss = lambda p: np.sum((p - 1)**2)
        for bad in (1, 2):
            objectives = [loss]*3
            objectives[bad] = lambda p: -loss(p)
            child, record = opt.advance(parent, *objectives, 12.)
            self.assertFalse(record["accepted"])
            self.assertEqual(child, parent)
        self.assertEqual(saved, json.dumps(parent))

    def test_self_application_differs_from_ordinary_only_after_first_change(self):
        target = np.arange(1., 6.) / 5
        loss = lambda p: np.sum((p - target)**2)
        np.testing.assert_allclose(opt.derivative(loss, target / 2), -target, atol=1e-9)
        start = opt.initial()
        def go(parent, arm):
            return opt.advance(parent, loss, loss, loss, 20., arm=arm)[0]
        first = go(start, "recursive")
        self.assertEqual(first, go(start, "ordinary"))
        restored = json.loads(json.dumps(first))
        second = go(restored, "recursive")
        self.assertNotEqual(first, second)
        self.assertNotEqual(go(first, "ordinary"), second)
        self.assertEqual(go(first, "reset"), first)
        self.assertEqual(go(start, "reverse"), start)
        expected = opt.step(np.array(first["theta"]), np.array(first["theta"]),
                            np.array(first["velocity"]), lambda p: 2*(p-target), 20.)[0]
        np.testing.assert_allclose(second["theta"], expected, atol=1e-9)

    def test_source_curve_is_independent_per_series(self):
        samples = np.random.default_rng(109).normal(size=(6, 60))
        curve = stream.Curve(samples)
        theta = np.arange(5) / 9.
        separate = [stream.Curve(row[None, :])(theta) for row in samples]
        self.assertAlmostEqual(curve(theta), np.mean(separate))
        self.assertTrue(0 < curve(theta) < 1)
        with self.assertRaises(ValueError):
            stream.Curve(np.ones((1, 60)))

    def test_classification_fit_never_reads_queries_or_their_labels(self):
        rng = np.random.default_rng(3)
        x = rng.normal(size=(50, 6))
        q = rng.normal(size=(5, 6))
        y = np.arange(50) % 3
        first = run.Classification(x, y, q)
        other = run.Classification(x, y, q * 99)
        np.testing.assert_array_equal(first.gradient(first.start), other.gradient(other.start))
        self.assertEqual(first.scale, other.scale)
        logits = first.predict(opt.initial(), False, 12)
        np.testing.assert_allclose(np.exp(logits).sum(axis=1), 1.)

    def test_early_stop_on_bad_fingerprint(self):
        with patch.object(run.cold_classes, "load") as loader, self.assertRaises(ValueError):
            run.evaluate(dict(digest="changed"))
        loader.assert_not_called()
