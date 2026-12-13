from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from rsi6.environments.forecasting import smape
from rsi6.experiments.dev_forecast_blends import ALPHAS, Panel, artifact_bytes, learn, predictions, update


def panel(actual):
    actual = np.asarray(actual, dtype=float)
    size = len(actual)
    experts = np.ones((size, 5, 1))
    experts[:, 1:3, :] = 3
    return Panel([str(i) for i in range(size)], np.zeros((size, 4)), experts,
                 actual.reshape(-1, 1), np.ones(size, dtype=int))


class TestForecastBlends(unittest.TestCase):
    def test_frozen_artifact_digest_input_is_identical_with_crlf(self):
        canonical = b'{"policies":[]}\n'
        with TemporaryDirectory() as scratch:
            source = Path(scratch, "frozen.json")
            source.write_bytes(canonical.replace(b"\n", b"\r\n"))
            self.assertEqual(artifact_bytes(source), canonical)

    def test_blends_forecasts_before_scoring_and_weights_each_horizon(self):
        test = Panel(["short", "long"], np.zeros((2, 4)), np.zeros((2, 5, 3)),
                     np.array([[3., 0., 0.], [2., 4., 6.]]), np.array([1, 3]))
        test.experts[:, 1, :] = 2 * test.actual
        rule = dict(feature=None, side=None, threshold=None, action=1, alpha=.5)
        blend = predictions(test, [rule])
        np.testing.assert_array_equal(blend, test.actual)
        np.testing.assert_array_equal(test.losses(blend), [0, 0])
        unrelated = np.array([[4., 0., 0.], [1., 3., 5.]])
        np.testing.assert_allclose(test.losses(unrelated), [
            smape(unrelated[0, :1], test.actual[0, :1]), smape(unrelated[1], test.actual[1])])

    def test_append_on_prefix_first_tie_and_discard_non_improvements(self):
        first = panel([1., 2.] * 16)
        first.x[1::2, 0] = 1.
        stages = panel([1., 2.] * 64)
        stages.x[1::2, 0] = 1.
        policies = learn(stages)
        rule = dict(feature=0, side=">", threshold=0., action=1, alpha=.5)
        self.assertEqual(update(first, [], ALPHAS), [rule])
        self.assertEqual(policies, [[], [rule], [rule], [rule], [rule]])
        stages.actual[32:] = 5.
        self.assertEqual(learn(stages)[:2], policies[:2])

    def test_region_requires_sixteen_cases(self):
        small = panel([2.] * 15)
        self.assertEqual(update(small, [], ALPHAS), [])
        self.assertEqual(update(panel([2.] * 16), [], ALPHAS),
                         [dict(feature=None, side=None, threshold=None, action=1, alpha=.5)])
