"""Tests of the self-simulation (idea 3 of 2026-12-07): ``rsi6/selfsim`` and the loop's arms."""
import json
import math
import os
import tempfile
import unittest

import numpy as np

from rsi6.learner import plug
from rsi6.learner import version as versions
from rsi6.selfsim import learner_ss, simulate
from rsi6.selfsim import model as smodel

D1 = plug.incumbent("d1")
FREE = [(200, 20, False, 200 * 21 + 1.0)] * 16                       # sixteen unordered problems
ORDERED = [(100, 10, True, 100 * 11 + 1.0)] * 16


class TestCharges(unittest.TestCase):
    def test_cost_is_the_learners_estimate(self):
        self.assertEqual(simulate.cost((200, 20, False, 0.0), 4), 4 * 200 * 20 + 201)
        self.assertEqual(simulate.cost((200, 20, True, 0.0), 4), 200 * 20 + 201)       # in order: one variable a step

    def test_charge_counts_the_variables_looked_at(self):
        # 3 variables, 5 options, shortlist 2: steps look at min(2, 3), min(2, 2), min(2, 1) variables
        self.assertEqual(simulate.charge((3, 5, False, 0.0), 2), 1 + 3 + 5 * (2 + 2 + 1))
        self.assertEqual(simulate.charge((3, 5, True, 0.0), 2), 1 + 3 + 5 * 3)
        self.assertEqual(simulate.charge((1, 5, False, 0.0), 4), 1 + 1 + 5)

    def test_charge_never_exceeds_the_estimate(self):
        for shape in [(50, 7, False, 0.0), (9, 3, False, 0.0), (40, 4, True, 0.0)]:
            for s in (1, 2, 4, 8):
                self.assertLessEqual(simulate.charge(shape, s), simulate.cost(shape, s))


class TestSimulate(unittest.TestCase):
    def test_a_smaller_batch_gets_more_rounds(self):
        two = simulate.simulate(dict(D1, **{"model.batch": 2}), FREE, draws=50)
        four = simulate.simulate(dict(D1, **{"model.batch": 4}), FREE, draws=50)
        self.assertGreater(two["rounds"], four["rounds"])

    def test_shortlist_does_not_matter_in_order(self):
        a = simulate.simulate(dict(D1, shortlist=1), ORDERED, draws=50)
        b = simulate.simulate(dict(D1, shortlist=8), ORDERED, draws=50)
        self.assertEqual(a["rounds"], b["rounds"])

    def test_no_budget_no_round(self):
        out = simulate.simulate(D1, FREE, draws=20, train=0.5)
        self.assertEqual(out["rounds"], 0.0)
        self.assertEqual(out["zero"], 1.0)
        self.assertEqual(out["steps"], 0.0)

    def test_same_seed_same_answer(self):
        self.assertEqual(simulate.simulate(D1, FREE, draws=30, seed=3), simulate.simulate(D1, FREE, draws=30, seed=3))


class TestModel(unittest.TestCase):
    def test_ridge_recovers_a_plain_relation(self):
        rng = np.random.default_rng(0)
        rows, y = [], []
        for _ in range(400):
            x = float(rng.normal())
            on = float(rng.random() < 0.5)
            row = {"d_log_rounds": x}
            if on:
                row["shortlist=1"] = 1.0
            rows.append(row)
            y.append(0.03 * x + 0.02 * on)
        m = smodel.Model(penalty_mechanism=1e-6, penalty_setting=1e-6).fit(rows, y)
        coef = dict(zip(m.names, m.coef))
        self.assertAlmostEqual(coef["d_log_rounds"], 0.03, places=5)
        self.assertAlmostEqual(coef["shortlist=1"], 0.02, places=5)
        self.assertAlmostEqual(m.predict_one({}), 0.0)                   # no change, no predicted change

    def test_round_trip(self):
        m = smodel.Model(penalty_mechanism=2.0, penalty_setting=3.0).fit([{"d_zero": 1.0, "a=1": 1.0}], [0.5])
        again = smodel.Model.from_json(json.loads(json.dumps(m.to_json())))
        self.assertEqual(again.names, m.names)
        self.assertTrue(np.allclose(again.coef, m.coef))
        both = smodel.SelfModel(m, m, {"x": 1})
        self.assertEqual(smodel.SelfModel.from_json(json.loads(json.dumps(both.to_json()))).to_json(), both.to_json())

    def test_features_of_no_change_are_zero(self):
        f = smodel.features(D1, D1, FREE)
        self.assertEqual(set(f), set(smodel.MECHANISM))
        self.assertTrue(all(v == 0.0 for v in f.values()))
        g = smodel.features(D1, versions.validate(dict(D1, shortlist=1)), FREE)
        self.assertEqual(g["shortlist=1"], 1.0)
        self.assertGreater(g["d_log_rounds"], 0.0)


class TestLearner(unittest.TestCase):
    def test_the_committed_model_is_the_one_named(self):
        s0 = learner_ss.load(learner_ss.SelfSimulating.MODEL, learner_ss.SelfSimulating.EXPECTED)
        self.assertIn("d_log_rounds", s0.effect.names)
        self.assertIn("d_log_steps", s0.cpu.names)
        with self.assertRaises(ValueError):
            learner_ss.load(learner_ss.SelfSimulating.MODEL, "0" * 64)

    def test_singles_leave_prediction_and_transfer_alone(self):
        out = learner_ss.singles(D1)
        self.assertTrue(out)
        for change in out:
            (name, value), = change.items()
            self.assertFalse(name.startswith(("predict.", "transfer.")))
            self.assertNotEqual(value, D1[name])

    def test_choice_respects_the_cpu_limit(self):
        learner = learner_ss.SelfSimulating(D1)
        change, gain, cpu, considered = learner.choose(FREE)
        self.assertGreater(considered, 0)
        self.assertLessEqual(cpu, learner_ss.CPU_LIMIT)
        if change:
            self.assertGreaterEqual(gain, learner_ss.MARGIN)
            versions.validate(dict(D1, **change))

    def test_wrapper_modules_name_their_committed_models(self):
        import hashlib
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for module, model in (("ss0.py", "s0.json"), ("ssa.py", "sa.json")):
            source = open(os.path.join(here, "learner", "ideas", module)).read()
            sha = hashlib.sha256(open(os.path.join(here, "selfsim", model), "rb").read()).hexdigest()
            self.assertIn(f'MODEL = "{model}"', source)
            self.assertIn(sha, source)


class TestLoopArms(unittest.TestCase):
    def test_c_adds_up_parts_it_has_not_measured(self):
        from rsi6.experiments import dev_selfsim_loop as loop
        s0 = learner_ss.load(learner_ss.SelfSimulating.MODEL, learner_ss.SelfSimulating.EXPECTED)
        rows = [{"scan": "d1", "category": "x", "field": "shortlist", "value": "1", "change": 0.02, "n": 8, "cpu": math.log(1.2)},
                {"scan": "d1", "category": "x", "field": "model.pop", "value": "8", "change": 0.01, "n": 8, "cpu": math.log(1.0)}]
        arm = loop.Arm("C", {"x": FREE}, rows, s0)
        gain, cpu = arm.score("x", {"shortlist": 1, "model.pop": 8})
        self.assertAlmostEqual(gain, 0.03)
        self.assertAlmostEqual(cpu, 1.2)
        arm.learn("x", {"shortlist": 1}, {"change": 0.0, "n": 8, "cpu_ratio": 1.2, "diffs": [0.0] * 8})
        self.assertAlmostEqual(arm.score("x", {"shortlist": 1})[0], 0.01)

    def test_keys_do_not_depend_on_order(self):
        from rsi6.experiments import dev_selfsim_loop as loop
        self.assertEqual(loop.key_of({"a": 1, "b": 2}), loop.key_of({"b": 2, "a": 1}))


if __name__ == "__main__":
    unittest.main()
