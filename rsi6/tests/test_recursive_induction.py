"""Behavioral checks for the same learner acting on tasks and on itself."""
import json
import unittest

import numpy as np

from rsi6.experiments import dev_recursive_induction as experiment
from rsi6.learner import recursive_induction as core


class RecursiveInduction(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(33)
        self.blocks = []
        for _ in range(5):
            x = rng.normal(size=(48, 4))
            y = (x[:, 0] + rng.normal(size=len(x)) > x[:, 1]**2).astype(float)
            self.blocks.append((x, y))

    def test_feedback_never_changes_the_learner_collecting_it(self):
        (x, y), (q, t) = self.blocks[:2]
        tree, first = core.induce(None, x, y, feedback=(q, t))
        other, second = core.induce(None, x, y, feedback=(q, 1-t))
        self.assertEqual(tree, other)
        self.assertTrue(first)
        self.assertFalse(np.array_equal(first[0][1], second[0][1]))
        self.assertEqual(first[0][0].shape[1], len(core.STATS))

    def test_structural_effect_of_parent_on_identical_induction_examples(self):
        evidence = core.evidence(None, self.blocks)
        rule, _ = core.induce(None, *evidence)
        new_tape = core.evidence(rule, self.blocks)
        parent = dict(generation=1, consumed=["a"], policy=rule)

        def score(p):
            return (1., 1.) if p == rule else (0., 1.)
        args = parent, ["b"], ["c"], new_tape, score
        state, recursive = core.advance(*args)
        _, fixed = core.advance(*args, fixed_builder=True)
        self.assertEqual(fixed["parent"], recursive["parent"])
        self.assertNotEqual(fixed["builder"], recursive["builder"])
        self.assertNotEqual(core.topology(fixed["proposal"]), core.topology(recursive["proposal"]))
        self.assertTrue(recursive["accepted"])
        self.assertTrue(recursive["topology_changed"])
        restored = json.loads(json.dumps(state, allow_nan=False))
        self.assertEqual(core.induce(restored["policy"], *self.blocks[0])[0],
                         core.induce(state["policy"], *self.blocks[0])[0])

    def test_rollback_counts_and_isolates_rejected_cases(self):
        tape = core.evidence(None, self.blocks)
        parent = core.start()
        state, step = core.advance(parent, ["x"], ["y"], tape,
                                   lambda p: (1., 0.) if p is None else (0., 1.))
        self.assertFalse(step["accepted"])
        self.assertEqual(parent, core.start())
        self.assertIsNone(state["policy"])
        self.assertEqual(state["generation"], 1)
        for keys in (["x"], ["y"], ["q"]):
            with self.assertRaises(ValueError):
                core.advance(state, keys, ["q"], tape, lambda p: (1., 1.))
        with self.assertRaises(ValueError):
            core.advance(state, ["u"], ["v"], tape, lambda p: (1., np.nan))

    def test_program_accepts_new_raw_width_and_no_query_labels(self):
        rule, _ = core.induce(None, *core.evidence(None, self.blocks))
        x = np.arange(75, dtype=float).reshape((15, 5))
        y = np.repeat([0, 1, 2], 5)
        a = experiment.classification(rule, (x, y, x[:4], y[:4]), 16)
        b = experiment.classification(rule, (x, y, x[:4], 2-y[:4]), 16)
        self.assertEqual(a["tree"], b["tree"])
        self.assertEqual(a["probabilities"], b["probabilities"])
        self.assertNotEqual(a["scores"], b["scores"])

    def test_first_cpu_match_and_no_unearned_speed_claim(self):
        a, b = dict(arm="a", cpu=1.), dict(arm="b", cpu=1.5)
        called = []
        def evaluate(arm, budget):
            called.append(budget)
            return dict(cpu=budget/100.)
        trial = experiment.match(a, b, evaluate, 100)
        self.assertEqual(called, [110, 121, 133, 146])
        self.assertTrue(trial["matched"])
        self.assertFalse(experiment.match(a, b, lambda *_: dict(cpu=1.), 100)["matched"])

    def test_empty_inputs_and_constant_targets(self):
        self.assertRaises(ValueError, core.induce, None, np.zeros((0, 2)), [])
        self.assertRaises(ValueError, core.induce, None, np.full((3, 1), np.inf), [1, 2, 3])
        tree, _ = core.induce(None, np.zeros((4, 3)), [0, 1, 0, 1])
        self.assertEqual(tree["root"], {"value": [.5]})
        self.assertRaises(ValueError, core.predict, tree, np.ones((1, 2)))
