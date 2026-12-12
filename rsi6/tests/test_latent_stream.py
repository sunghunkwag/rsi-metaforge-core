import json
import unittest

import numpy as np

from rsi6.experiments import llm_audit
from rsi6.kernel.problem import Meter, PredictProblem, view
from rsi6.learner import plug
from rsi6.learner.proposed import latent_stream as stream


def episode(learner, seed, memory=None, *, budget=10000, ordered=True):
    meter = Meter(budget)
    context = np.arange(12, dtype=float)
    query = np.arange(12, 15, dtype=float)
    problems = [view(PredictProblem(context, context * k, query, ordered, query * k, meter))
                for k in range(1, 7)]
    return learner.acquire(problems, np.random.default_rng(seed), memory), meter


class TestLatentStream(unittest.TestCase):
    def setUp(self):
        self.version = plug.version("latent_stream") | {"predict.diff": 1, "predict.attrs": 0}
        self.learner = plug.make(self.version)

    def test_proposal_and_restart(self):
        self.assertEqual(llm_audit.audit(plug.file_of("latent_stream"))["violations"], [])
        (_, initial, report), meter = episode(self.learner, 10)
        self.assertTrue(report["admitted"])
        self.assertEqual(meter.used, 4 * 15 + 4 * 2 * 3)
        before = json.dumps(initial, allow_nan=False)
        resumed, _ = episode(plug.make(self.version), 11, json.loads(before))
        continuous, _ = episode(self.learner, 11, initial)
        self.assertEqual(resumed, continuous)
        self.assertEqual(json.dumps(initial), before)
        self.assertEqual(resumed[1]["latent_stream"]["episodes"], 2)
        self.assertTrue(resumed[2]["transferred"])
        self.assertGreater(resumed[2]["rank"], 0)

    def test_no_fresh_feedback_and_no_cross_layout_weights(self):
        (capability, memory, _), _ = episode(self.learner, 10)
        (_, other, report), _ = episode(self.learner, 11, memory, ordered=False)
        self.assertEqual(report["rank"], 0)
        self.assertEqual(other["latent_stream"]["episodes"], 2)
        fresh = view(PredictProblem(np.arange(8), np.arange(8), [8, 9], True))
        rng = np.random.default_rng(8)
        pred = self.learner.apply(capability, fresh, rng)
        self.assertTrue(np.isfinite(pred).all())
        with self.assertRaises(PermissionError):
            self.learner.acquire([fresh, fresh], rng, memory)
        wrong = view(PredictProblem(np.arange(8), np.arange(8), [8, 9], False))
        with self.assertRaises(ValueError):
            self.learner.apply(capability, wrong, rng)

    def test_no_partial_update_or_overdraft(self):
        (_, parent, _), _ = episode(self.learner, 10)
        (cap, after, report), meter = episode(self.learner, 11, parent, budget=83)
        self.assertIsNone(cap)
        self.assertEqual(parent, after)
        self.assertTrue(report["failed"])
        self.assertEqual(meter.used, 0)

    def test_relabelled_covariates_share_prediction_coordinates(self):
        learner = plug.make(self.version | {"predict.attrs": 1})
        rng = np.random.default_rng(26)
        covariates = rng.normal(size=(16, 3))
        targets = covariates[:12, 0] - covariates[:12, 1]
        for ordered in (False, True):
            with self.subTest(ordered=ordered):
                reference = None
                for permutation in ([0, 1, 2], [2, 0, 1], [1, 2, 0]):
                    x = covariates[:, permutation]
                    if ordered:
                        x = np.column_stack((np.arange(len(x)), x))
                    p = view(PredictProblem(x[:12], targets, x[12:], ordered))
                    features, _, _, _ = learner._describe(p, p.ctx_x, p.ctx_y, p.qry_x)
                    if reference is None:
                        reference = features
                    np.testing.assert_allclose(features, reference)
                standardized = (covariates[12:] - covariates[:12].mean(axis=0)) / covariates[:12].std(axis=0)
                np.testing.assert_allclose(reference[:, -4:-1], np.sort(standardized, axis=1))
                legacy = {"coef": np.ones(reference.shape[1]).tolist(), "layout": learner._layout(p)[:4]}
                with self.assertRaisesRegex(ValueError, "layout"):
                    learner.apply(legacy, p, rng)

    def test_bounded_snapshots_and_ablations(self):
        memory = {}
        for seed in range(stream.MAX_SNAPSHOTS + 3):
            (_, memory, _), _ = episode(self.learner, seed, memory)
        state = memory["latent_stream"]
        self.assertEqual(len(state["snapshots"]), stream.MAX_SNAPSHOTS)
        self.assertGreater(np.linalg.norm(state["policy"]), 0.0)
        self.learner.use_memory = False
        (_, _, report), _ = episode(self.learner, 34, memory)
        self.assertEqual(report["rank"], 0)
        self.assertFalse(report["admitted"])
        frozen = plug.make(self.version)
        frozen.learn_policy = False
        (_, state, _), _ = episode(frozen, 10)
        self.assertEqual(np.linalg.norm(state["latent_stream"]["policy"]), 0.0)

    def test_late_reward_changes_earlier_action_probability(self):
        policy = np.zeros((2, 2))
        trajectory = [(np.array([1., 0.]), np.array([.5, .5]), 0, 0.0),
                      (np.array([0., 1.]), np.array([.5, .5]), 1, 1.0)]
        updated, _ = stream.policy_update(policy, trajectory, 0.0)
        self.assertGreater(updated[0, 0], updated[1, 0])
        self.assertGreater(updated[1, 1], updated[0, 1])
        self.assertFalse(policy.any())

    def test_latent_update_keeps_residual(self):
        weights = np.array([[1., 0., 0.], [2., 0., 0.]])
        basis = stream.basis_of(weights)
        self.assertEqual(basis.shape, (3, 1))
        initial = np.array([0., 2., 3.])
        new = stream.refine(np.eye(3), np.ones(3), initial, 1., basis)
        np.testing.assert_allclose(new, [0.5, 2., 3.])

    def test_bad_state_cannot_poison_update(self):
        (_, state, _), _ = episode(self.learner, 10)
        state["latent_stream"]["policy"][0][0] = float("nan")
        with self.assertRaises(ValueError):
            episode(self.learner, 11, state)
