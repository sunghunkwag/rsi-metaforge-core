"""Tests on synthetic observations only."""
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.learner import design_t
from rsi6.learner.skill_experts import candidates, names


class TestSkillExperts(unittest.TestCase):
    def test_forecasts_respect_time_order_and_recover_a_repeating_pattern(self):
        t = np.arange(82)
        y = 8.0 + np.sin(2 * np.pi * t / 5)
        x, q = t[:75, None], t[75:, None]
        predictions = candidates(x[::-1], y[:75][::-1], q[::-1], True)
        self.assertEqual(predictions.shape, (len(names(True)), len(q)))
        np.testing.assert_allclose(predictions[0], y[74])
        np.testing.assert_allclose(predictions[names(True).index("seasonal")], y[75:][::-1])
        np.testing.assert_allclose(predictions[:, ::-1], candidates(x, y[:75], q, True))

    def test_negative_power_law_and_rescaling_with_ineffective_columns(self):
        rng = np.random.default_rng(12)
        x = np.exp(rng.uniform(-5, 5, (180, 3)))
        y = -2e-38 * x[:, 0] ** 1.25 / x[:, 1] ** 0.4
        predictions = candidates(x[:-12], y[:-12], x[-12:], False)
        self.assertEqual(predictions.shape, (len(names(False)), 12))
        power = names(False).index("signed_power")
        np.testing.assert_allclose(predictions[power], y[-12:], rtol=3e-5, atol=0)
        permuted = x[:, [1, 2, 0]] * [1e-85, 1e60, 1e15]
        padded = np.column_stack([np.zeros(len(x)), permuted])
        alternative = candidates(padded[:-12], y[:-12], padded[-12:], False)
        np.testing.assert_allclose(alternative, predictions, rtol=1e-6, atol=1e-12 * abs(y).max())

    def test_log_kernel_ignores_roundoff_in_self_distances(self):
        rng = np.random.default_rng(12)
        x = np.exp(rng.uniform(-5, 5, (180, 3)))
        y = -2e-38 * x[:, 0] ** 1.25 / x[:, 1] ** 0.4
        original = design_t._d2

        def predict(count):
            # Simulate two BLAS reductions with different counts of tiny
            # positive diagonal entries in the Gram distance formula.
            def distances(a, b):
                d = original(a, b)
                if a is b:
                    np.fill_diagonal(d, 0.)
                    idx = np.arange(count)
                    d[idx, idx] = np.finfo(float).eps
                return d

            with patch.object(design_t, "_d2", side_effect=distances):
                return candidates(x[:-12], y[:-12], x[-12:], False)[names(False).index("log_kernel")]

        np.testing.assert_allclose(predict(18), predict(22), rtol=1e-6, atol=1e-12 * abs(y).max())

    def test_quadratic_and_nearest_use_observations_only(self):
        rng = np.random.default_rng(123)
        x = rng.uniform(-1, 1, size=(100, 2))
        q = rng.uniform(-1, 1, size=(10, 2))
        y = x[:, 0] * (x[:, 1] - 1)
        predictions = candidates(x, y, q, False)
        distances = np.linalg.norm((q[:, None] - x) / x.std(axis=0), axis=2)
        np.testing.assert_allclose(predictions[0], y[distances.argmin(axis=1)])
        quadratic = names(False).index("quadratic")
        np.testing.assert_allclose(predictions[quadratic], q[:, 0] * (q[:, 1] - 1), atol=5e-5)
        np.testing.assert_allclose(candidates(x, y, q[:3], False), predictions[:, :3])

    def test_small_contexts_extreme_units_and_invalid_shapes(self):
        for ordered in (True, False):
            for size in (1, 2, 5):
                x = np.arange(size)[:, None]
                q = np.arange(size, size + 3)[:, None]
                for scale in (1e-150, 1.0, 1e150):
                    y = (x[:, 0] - 1) * scale
                    result = candidates(x, y, q, ordered)
                    self.assertTrue(np.isfinite(result).all())
                    self.assertLessEqual(np.abs(result).max(), np.abs(y).max() + np.ptp(y))
                self.assertEqual(candidates(x, y, q[:0], ordered).shape, (len(names(ordered)), 0))
            with self.assertRaises(ValueError):
                candidates(x, y, np.zeros((3, 4)), ordered)
            with self.assertRaises(ValueError):
                candidates(x, y * np.nan, q, ordered)
