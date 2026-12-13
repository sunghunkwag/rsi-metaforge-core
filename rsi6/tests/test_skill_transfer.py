import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import dev_skill_transfer as study
from rsi6.experiments.transfer_panels import Task
from rsi6.learner import skill_transfer as policy


def fixture(ordered, i):
    x = np.arange(24, dtype=float)[:, None]
    y = (x[:, 0] + 1) ** 2 + i
    q = np.arange(24, 28, dtype=float)[:, None]
    return Task(str(i), "fixture", x, y, q, (q[:, 0] + 1) ** 2 + i, ordered)


class TestSkillTransfer(unittest.TestCase):
    def test_policy_gradient_matches_finite_differences(self):
        rng = np.random.default_rng(7)
        features = rng.uniform(-1, 1, (3, 6, 4))
        rewards = rng.uniform(-1, 1, (3, 6))
        batch = {True: (features, rewards)}
        base = policy.initial()
        step = policy.update(base, batch)
        for j in range(4):
            def objective(change):
                state = policy.initial()
                state["shared"][j] += change
                p = policy.probabilities(state, features, True)
                return np.mean((p * rewards).sum(axis=1))

            slope = (objective(1e-5) - objective(-1e-5)) / 2e-5
            self.assertAlmostEqual(step["shared"][j] - base["shared"][j], slope, places=8)
        reverse = policy.update(base, batch, reverse=True)
        self.assertTrue(np.allclose(np.add(step["shared"], reverse["shared"]), 2 * np.array(base["shared"])))
        self.assertEqual(base, policy.initial())
        flat = policy.update(base, {True: (features, np.zeros_like(rewards))})
        self.assertEqual(flat["shared"], base["shared"])
        self.assertFalse(any(flat["bias"].values()))

    def test_foreign_feedback_can_transfer_only_through_shared_coordinates(self):
        features = np.zeros((1, 6, 4))
        features[0, 0, 0] = 1
        reward = np.eye(6)[0:1]
        cold = policy.initial()
        warm = policy.update(cold, {True: (features, reward)})
        self.assertNotIn("nearest", warm["bias"])
        self.assertGreater(policy.probabilities(warm, features, False)[0, 0],
                           policy.probabilities(cold, features, False)[0, 0])

    def test_fresh_targets_cannot_reach_fitting_or_predictions(self):
        panels = {"A": {str(k): {"train": [fixture(k, i) for i in range(6)],
                                  "test": [fixture(k, 7)]} for k in (True, False)}}
        first = study.fit(panels, {})
        task = panels["A"]["True"]["test"][0]
        states = first["panels"]["A"]["states"]
        original = policy.predict(states["full"][-1], task.x, task.y, task.q, True)
        task.target[:] = -1000
        second = study.fit(panels, {})
        self.assertEqual(states, second["panels"]["A"]["states"])
        np.testing.assert_array_equal(original, policy.predict(states["full"][-1], task.x, task.y, task.q, True))
        first["panels"]["A"]["states"]["full"][-1]["shared"][0] += 1
        with patch.object(study, "score_domain") as score, self.assertRaisesRegex(ValueError, "changed"):
            study.evaluate(first, panels, {})
        score.assert_not_called()

    def test_restored_policy_continues_without_mutating_parent(self):
        tasks = [fixture(k, 4) for k in (True, False)]
        batch = [(t.x, t.y, t.q, t.target, t.ordered) for t in tasks]
        state = policy.learn(policy.initial(), batch)
        saved = json.dumps(state, allow_nan=False)
        self.assertEqual(policy.learn(state, batch), policy.learn(json.loads(saved), batch))
        self.assertEqual(json.dumps(state), saved)
        with self.assertRaises(ValueError):
            policy.learn(state, [])
