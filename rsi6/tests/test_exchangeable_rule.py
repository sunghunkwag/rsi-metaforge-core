from itertools import permutations
import unittest

import numpy as np

from rsi6.experiments import exchangeable_update as study
from rsi6.learner import update_rule as rule
from rsi6.learner.exchangeable_rule import symmetrize
from rsi6.tests.test_update_rule import wave


class TestExchangeableRule(unittest.TestCase):
    def test_projection_matches_all_720_reorderings(self):
        m = np.random.default_rng(31).normal(size=(10, 14))
        direct = np.zeros_like(m)
        for order in permutations(range(4, 10)):
            keys = [*range(4), *order]
            direct += m[np.ix_(keys, [*keys, *range(10, 14)])] / 720
        np.testing.assert_allclose(symmetrize(m), direct, atol=1e-13)
        np.testing.assert_allclose(symmetrize(symmetrize(m)), symmetrize(m))
        self.assertLessEqual(np.linalg.norm(symmetrize(m)), np.linalg.norm(m))

    def test_cold_adaptation_commutes_with_relabelling(self):
        parent = rule.initial()
        first = study.evolve("full", parent, wave(1))
        self.assertEqual(first, study.evolve("batch", parent, wave(1)))
        second = study.evolve("full", first, wave(2))
        feedback = rule.support(wave(3))
        for k in rule.FORMS:
            m = rule.matrix(second, k)
            order = [0, 1, 2, 3, 7, 4, 5, 6, 9, 8]
            direct = rule._step(m, feedback[k], feedback[not k], False)[0]
            rotated = rule._step(m, feedback[k][order], feedback[not k], False)[0]
            np.testing.assert_allclose(rotated, direct[order], atol=1e-14)
            self.assertAlmostEqual(np.linalg.norm(direct), np.linalg.norm(feedback[k]))
            self.assertGreater(np.linalg.norm(direct - feedback[k]), 1e-8)
