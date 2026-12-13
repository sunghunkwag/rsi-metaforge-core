import unittest

import numpy as np

from rsi6.experiments.dev_forecast_blends import Panel
from rsi6.experiments.dev_residual_curriculum import fit_policies, predict, summarize, update


def make_panel(blocks=1):
    n = 128 * blocks
    horizons = np.tile([6, 8], n // 2)
    split = np.tile([0., 0., 1., 1.], n // 4)
    x = np.zeros((n, 4))
    x[:, 0] = split
    actual = np.zeros((n, 8))
    experts = np.zeros((n, 5, 8))
    for i, h in enumerate(horizons):
        last = 10 + i % 3
        experts[i, :, :h] = last
        change = (1 if split[i] else -1) * np.arange(1, h + 1) / 20
        actual[i, :h] = last * (1 + change)
    return Panel([str(i) for i in range(n)], x, experts, actual, horizons)


class TestResidualCurriculum(unittest.TestCase):
    def test_two_leaf_profiles_are_horizon_specific_and_padding_stays_zero(self):
        panel = make_panel()
        chosen = update(panel, [], (.5, 1.))
        self.assertEqual(len(chosen), 1)
        self.assertEqual((chosen[0]["feature"], chosen[0]["threshold"], chosen[0]["alpha"]),
                         (0, 0., 1.))
        self.assertEqual([len(v[0]) for v in chosen[0]["medians"].values()], [6, 8])
        np.testing.assert_allclose(predict(panel, chosen), panel.actual, rtol=1e-14)
        stages = summarize(panel, [[], chosen], predict)
        self.assertEqual(stages["adjacent_counts"]["improved"], [128])
        self.assertLess(stages["scores"][1], 1e-12)

    def test_half_steps_accumulate_and_future_suffix_cannot_influence_parent(self):
        panel = make_panel(4)
        a = fit_policies(panel)
        self.assertEqual(list(map(len, a["residual"])), [0, 1, 2, 3, 4])
        for old, new in zip(a["residual"], a["residual"][1:]):
            self.assertEqual(old, new[:-1])
            self.assertLess(panel.losses(predict(panel, new)).mean(), panel.losses(predict(panel, old)).mean())
        panel.actual[128:] *= .7
        b = fit_policies(panel)
        self.assertEqual(a["residual"][:2], b["residual"][:2])

    def test_minimum_frequency_leaf_size_and_exact_ties(self):
        panel = make_panel().subset(slice(0, 126))
        # Truncation leaves fewer than 32 in a leaf of each frequency.
        update_rule = update(panel, [])
        self.assertTrue(all(step["feature"] is None for step in update_rule))
        panel.actual[:] = panel.experts[:, 0]
        self.assertEqual(update(panel, []), [])
