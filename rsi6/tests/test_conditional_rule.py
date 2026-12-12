from dataclasses import replace
import json
import unittest

import numpy as np

from rsi6.environments.forecasting import smape
from rsi6.learner import conditional_rule as conditional
from rsi6.learner import skill_transfer as policy
from rsi6.learner import update_rule as rule
from rsi6.tests.test_update_rule import wave


def utility(state, rows, form):
    features = np.stack([row.features for row in rows])
    weights = conditional.probabilities(state, features, form)
    scores = []
    for row, w in zip(rows, weights):
        prediction = w @ row.proposals
        if form:
            scores.append(1 - smape(prediction, row.target) / 200)
        else:
            sse = np.sum((prediction - row.target) ** 2)
            sst = np.sum((row.target - row.target.mean()) ** 2)
            scores.append(-np.log1p(sse / sst))
    return np.mean(scores)


class TestConditionalRule(unittest.TestCase):
    def test_shorter_window_cannot_substitute_for_five_steps(self):
        from rsi6.experiments.confirm_conditional import passes

        reading = dict(endpoint=dict(joint_positive=True),
                       transitions=[dict(generation=i, joint_positive=True) for i in range(1, 7)])
        self.assertTrue(passes(reading, "joint_positive"))
        reading["transitions"][4]["joint_positive"] = False
        self.assertFalse(passes(reading, "joint_positive"))

    def test_map_and_context_gradients_match_mixture_utility_after_learning(self):
        parent = conditional.learn(conditional.initial(), wave(1))
        support, validation = rule.support(wave(2)), wave(3)
        for i in (1, 3):
            row = validation[True][i]
            validation[True][i] = replace(row, proposals=row.proposals[:, :4], target=row.target[:4])
        for form in rule.FORMS:
            key = str(form)
            m = rule.matrix(parent, form)
            c = np.array(parent["context"][key])
            dm, dc = conditional.hypergradient(m, c, support[form], support[not form],
                                                validation[form], form)
            self.assertEqual((dm.shape, dc.shape), (m.shape, c.shape))
            params = np.r_[m.ravel(), c]

            def objective(values):
                maps = {**parent["maps"], key: values[:m.size].reshape(m.shape).tolist()}
                context = {**parent["context"], key: values[m.size:].tolist()}
                state = conditional.adapt({**parent, "maps": maps, "context": context}, support)[key]
                return utility(state, validation[form], form)

            numerical = np.empty_like(params)
            for i in range(len(params)):
                change = np.zeros_like(params)
                change[i] = 1e-5
                numerical[i] = (objective(params + change) - objective(params - change)) / 2e-5
            self.assertGreater(np.linalg.norm(numerical[:m.size]), 1e-8)
            self.assertGreater(np.linalg.norm(numerical[m.size:]), 1e-8)
            np.testing.assert_allclose(np.r_[dm.ravel(), dc], numerical, atol=1e-9, rtol=1e-6)

    def test_per_task_norm_and_invariance_to_other_tasks_and_batch_order(self):
        parent = conditional.learn(conditional.initial(), wave(4))
        support, rows = rule.support(wave(5)), wave(6)
        states = conditional.adapt(parent, support)
        permutation = [3, 0, 4, 1, 2]
        for form in rule.FORMS:
            features, _ = rule.batch(rows[form])
            state = states[str(form)]
            steps = conditional.deltas(state, features)
            self.assertEqual(steps.shape, (len(features), len(support[form])))
            np.testing.assert_allclose(np.linalg.norm(steps, axis=1), np.linalg.norm(support[form]))
            self.assertGreater(np.linalg.norm(steps[1:] - steps[:1]), 1e-8)
            np.testing.assert_allclose(conditional.deltas(state, features[permutation]), steps[permutation])
            weights = conditional.probabilities(state, features, form)
            np.testing.assert_allclose(weights.sum(axis=1), 1)
            np.testing.assert_allclose(conditional.probabilities(state, features[permutation], form),
                                       weights[permutation])
            singles = [conditional.probabilities(state, x[None], form)[0] for x in features]
            np.testing.assert_allclose(singles, weights)

    def test_relabelling_experts_preserves_mixture_predictions(self):
        parent = conditional.learn(conditional.initial(), wave(15))
        support, validation = rule.support(wave(16)), wave(17)
        order = np.array([4, 0, 5, 2, 3, 1])
        indices = np.r_[np.arange(rule.SHARED), rule.SHARED + order]
        states = conditional.adapt(parent, support)
        for form in rule.FORMS:
            key = str(form)
            relabelled = conditional.adapt(parent, {**support, form: support[form][indices]})[key]
            features, _ = rule.batch(validation[form])
            original = conditional.probabilities(states[key], features, form)
            changed = conditional.probabilities(relabelled, features[:, order], form)
            np.testing.assert_allclose(changed, original[:, order], atol=1e-14)
            for row, p, q in zip(validation[form], original, changed):
                np.testing.assert_allclose(q @ row.proposals[order], p @ row.proposals, atol=1e-14)

    def test_zero_local_signal_cannot_move_the_policy_or_rule(self):
        parent = conditional.learn(conditional.initial(), wave(7))
        support, validation = rule.support(wave(8)), wave(9)
        for form in rule.FORMS:
            zero = np.zeros_like(support[form])
            self.assertGreater(np.linalg.norm(support[not form]), 0)
            state = conditional.adapt(parent, {**support, form: zero})[str(form)]
            features, _ = rule.batch(validation[form])
            np.testing.assert_allclose(conditional.probabilities(state, features, form),
                                       policy.probabilities(policy.initial(), features, form))
            m = rule.matrix(parent, form)
            c = np.array(parent["context"][str(form)])
            dm, dc = conditional.hypergradient(m, c, zero, support[not form], validation[form], form)
            np.testing.assert_array_equal(dm, np.zeros_like(m))
            np.testing.assert_array_equal(dc, np.zeros_like(c))

    def test_json_continuation_preserves_parent_and_context(self):
        parent = conditional.learn(conditional.initial(), wave(10))
        saved = json.dumps(parent, allow_nan=False)
        self.assertEqual(parent, conditional.learn(conditional.initial(), wave(10), linearize=True))
        rows = wave(11)
        child = conditional.learn(parent, rows)
        self.assertEqual(child, conditional.learn(json.loads(saved), rows))
        self.assertNotEqual(child["context"], parent["context"])
        self.assertEqual(saved, json.dumps(parent, allow_nan=False))
