from dataclasses import replace
import json
import unittest

import numpy as np

from rsi6.environments.forecasting import smape
from rsi6.learner import skill_transfer as policy
from rsi6.learner import update_rule as rule
from rsi6.learner.skill_experts import names


def wave(seed):
    rng = np.random.default_rng(seed)

    def example(form):
        n = len(names(form))
        features = rng.uniform(-1, 1, size=(n, len(policy.PRIOR)))
        target = rng.normal(size=7)
        proposals = target + rng.normal(size=(n, len(target))) * 2
        return rule.Example(features, policy.evidence(proposals, target, form), proposals, target)

    return {form: [example(form) for _ in range(5)] for form in rule.FORMS}


def utility(state, rows, form):
    scores = []
    for row in rows:
        w = policy.probabilities(state, row.features, form)
        prediction = w @ row.proposals
        if form:
            scores.append(1 - smape(prediction, row.target) / 200)
        else:
            sse = np.sum((prediction - row.target) ** 2)
            sst = np.sum((row.target - row.target.mean()) ** 2)
            scores.append(-np.log1p(sse / sst))
    return np.mean(scores)


class TestUpdateRule(unittest.TestCase):
    def test_hypergradient_matches_mixture_utility_at_a_learned_map(self):
        parent = rule.learn(rule.initial(), wave(1))
        gradients, check = rule.support(wave(2)), wave(3)
        for form in rule.FORMS:
            m = rule.matrix(parent, form)
            expected = rule.hypergradient(m, gradients[form], gradients[not form], check[form], form)

            def objective(change):
                maps = {**parent["maps"], str(form): (m + change).tolist()}
                state = rule.adapt({**parent, "maps": maps}, gradients)[str(form)]
                return utility(state, check[form], form)

            numerical = np.empty_like(m)
            for index in np.ndindex(m.shape):
                change = np.zeros_like(m)
                change[index] = 1e-5
                numerical[index] = (objective(change) - objective(-change)) / 2e-5
            self.assertGreater(np.linalg.norm(numerical), 1e-5)
            np.testing.assert_allclose(expected, numerical, atol=1e-9, rtol=1e-6)

    def test_no_local_feedback_means_no_step_even_with_foreign_evidence(self):
        parent = rule.learn(rule.initial(), wave(4))
        rows = wave(5)
        for form in rule.FORMS:
            flat = [replace(r, rewards=np.zeros_like(r.rewards)) for r in rows[form]]
            batch = {**rows, form: flat}
            gradients = rule.support(batch)
            self.assertGreater(np.linalg.norm(gradients[not form]), 0)
            self.assertEqual(rule.adapt(parent, gradients)[str(form)], policy.initial())
            self.assertEqual(rule.learn(parent, batch)["maps"][str(form)], parent["maps"][str(form)])

    def test_reverse_negates_each_map_change_and_preserves_adaptation_length(self):
        parent = rule.learn(rule.initial(), wave(6))
        rows = wave(7)
        forward = rule.learn(parent, rows)
        reverse = rule.learn(parent, rows, reverse=True)
        gradients = rule.support(wave(8))
        for form in rule.FORMS:
            center = rule.matrix(parent, form)
            change = rule.matrix(forward, form) - center
            self.assertAlmostEqual(np.linalg.norm(change), rule.RADIUS)
            np.testing.assert_allclose(rule.matrix(reverse, form) - center, -change, atol=1e-15)
            for model in (forward, reverse):
                state = rule.adapt(model, gradients)[str(form)]
                delta = np.r_[np.subtract(state["shared"], policy.PRIOR),
                              [state["bias"][k] for k in names(form)]]
                self.assertAlmostEqual(np.linalg.norm(delta), np.linalg.norm(gradients[form]))

    def test_only_learned_cross_form_columns_use_foreign_support(self):
        rows, other = wave(9), wave(10)
        cold = rule.initial()
        full = rule.learn(cold, rows)
        isolated = rule.learn(cold, rows, isolated=True)
        feedback = rule.support(other)
        for form in rule.FORMS:
            changed = rule.learn(cold, {**rows, not form: other[not form]}, isolated=True)
            self.assertEqual(changed["maps"][str(form)], isolated["maps"][str(form)])
            foreign = feedback[not form].copy()
            foreign[rule.SHARED:] *= -1
            private = {**feedback, not form: foreign}
            flipped = {**feedback, not form: -feedback[not form]}

            def receive(model, signal, isolate=False):
                return rule.adapt(model, signal, isolated=isolate)[str(form)]

            self.assertEqual(receive(cold, feedback), receive(cold, flipped))
            self.assertEqual(receive(full, feedback), receive(full, private))
            self.assertEqual(receive(full, feedback, True), receive(full, flipped, True))
            self.assertNotEqual(receive(full, feedback), receive(full, flipped))

    def test_json_continuation_and_linearized_control(self):
        base = rule.initial()
        first = rule.learn(base, wave(11))
        self.assertEqual(first, rule.learn(base, wave(11), linearize=True))
        saved = json.dumps(first, allow_nan=False)
        rows = wave(12)
        full = rule.learn(first, rows)
        self.assertEqual(full, rule.learn(json.loads(saved), rows))
        linear = rule.learn(first, rows, linearize=True)
        fresh = rule.learn(base, rows)
        self.assertEqual(json.dumps(first), saved)
        for form in rule.FORMS:
            np.testing.assert_allclose(rule.matrix(linear, form) - rule.matrix(first, form),
                                       rule.matrix(fresh, form) - rule.matrix(base, form), atol=1e-15)
            self.assertGreater(np.linalg.norm(rule.matrix(full, form) - rule.matrix(linear, form)), 1e-6)
