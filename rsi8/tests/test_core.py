"""Tests of RSI-8: episodes, the ternary form, the level-2 step, its gate and its loop.

    python -m unittest rsi8.tests.test_core
"""
import unittest
from dataclasses import replace

import numpy as np

from rsi7 import engine as E
from rsi8 import loop2 as L2
from rsi8 import tern as TN
from rsi8.episodes import DEV, SEALED, TRAIN, Size, draw_episode, product, start_scores, versus

SMALL = Size(n=6, t=4, fams=2, per=2, val=4, dims=(2, 3, 5, 8))
CFG = replace(L2.Config(), n2=6, t2=3, e=1, elite=2, e_select=2, gate_train=6, gate_dev=4,
              monitor_train=3, monitor_dev=2, size=SMALL)


class Episodes(unittest.TestCase):
    def test_an_episode_follows_from_its_seed(self):
        a, b = draw_episode(5, TRAIN, SMALL), draw_episode(5, TRAIN, SMALL)
        self.assertTrue(np.array_equal(a.start, b.start))
        self.assertEqual(a.families, b.families)
        self.assertTrue(np.array_equal(a.val.tseed, b.val.tseed))
        self.assertFalse(np.array_equal(a.start, draw_episode(6, TRAIN, SMALL).start))

    def test_pools_do_not_overlap(self):
        self.assertFalse(set(TRAIN) & set(DEV))
        self.assertFalse(set(TRAIN) & set(SEALED))
        self.assertFalse(set(DEV) & set(SEALED))
        self.assertTrue(set(draw_episode(1, DEV, SMALL).families) <= set(DEV))

    def test_the_same_improver_gives_the_same_product(self):
        ep = draw_episode(7, TRAIN, SMALL)
        r = E.Rule.learned(E.theta_init(0))
        child, s = product(r, ep, SMALL)
        child2, s2 = product(r, ep, SMALL)
        self.assertTrue(np.array_equal(child, child2) and np.array_equal(s, s2))
        self.assertEqual(child.shape, (E.num_params(),))
        self.assertEqual(versus(s, s2, ep), 0.0)
        self.assertEqual(versus(s, start_scores(ep), ep), -versus(start_scores(ep), s, ep))

    def test_a_competent_improver_beats_a_blank_one(self):
        eps = [draw_episode(100 + i, TRAIN, SMALL) for i in range(12)]
        good = L2.products(E.Rule.learned(E.theta_init(0)), eps, SMALL)
        blank = L2.products(E.Rule.learned(E.theta_blank(3)), eps, SMALL)
        self.assertLess(L2.against(good, blank, eps).mean(), 0.0)


class Ternary(unittest.TestCase):
    def test_the_designed_rule_in_ternary_form_computes_the_designed_rule(self):
        lat = TN.designed(0)
        self.assertEqual(lat.shape, (TN.PT,))
        self.assertEqual(TN.connections(lat), 2)
        tasks = E.draw_tasks(3, E.TRAIN_FAMILIES, 4)
        a = E.scores(E.Rule.learned(TN.expand(lat)), tasks)
        b = E.scores(E.Rule.learned(E.theta_init(0)), tasks)
        self.assertTrue(np.allclose(a, b, rtol=0, atol=1e-12))

    def test_connections_are_ternary_times_a_gain(self):
        rng = np.random.default_rng(1)
        lat = rng.normal(0.0, 1.0, size=TN.PT)
        th = TN.expand(lat)
        w1 = th[TN.W1].reshape(TN.NH, TN.NFW)
        for k in range(TN.NH):
            self.assertTrue(set(np.round(np.abs(w1[k]), 12)) <= {0.0, round(abs(lat[TN.P + k]), 12)})
        self.assertTrue(np.array_equal(th[TN.C2], lat[TN.C2]))            # biases stay real
        lat2 = lat.copy()
        lat2[0] = 0.1 * np.sign(lat[0])                                    # below the threshold: off
        self.assertEqual(TN.expand(lat2)[0], 0.0)


class Level2(unittest.TestCase):
    def test_a_step_returns_a_candidate_and_is_repeatable(self):
        lat = L2.start("real")
        a, trace, pick = L2.l2_step(E.Rule.learned(lat), lat, "real", CFG, seed=11)
        b, _, _ = L2.l2_step(E.Rule.learned(lat), lat, "real", CFG, seed=11)
        self.assertEqual(a.shape, lat.shape)
        self.assertTrue(np.array_equal(a, b))
        self.assertEqual(len(trace), CFG.t2)
        self.assertIn(pick, range(CFG.elite + 1))
        mean_only, _, pick0 = L2.l2_step(E.Rule.learned(lat), lat, "real", replace(CFG, elite=0), seed=11)
        self.assertEqual(pick0, 0)
        self.assertEqual(mean_only.shape, lat.shape)

    def test_the_ternary_frame_is_searched_in_its_latents(self):
        lat = L2.start("tern")
        a, _, _ = L2.l2_step(L2.as_rule(lat, "tern"), lat, "tern", CFG, seed=12)
        self.assertEqual(a.shape, (TN.PT,))
        self.assertEqual(L2.executed(a, "tern").shape, (E.num_params(),))

    def test_the_gate_refuses_a_blank_improver_and_passes_a_competent_one(self):
        cfg = replace(CFG, gate_train=16, gate_dev=10)
        good, blank = E.theta_init(0), E.theta_blank(3)
        self.assertFalse(L2.l2_gate(blank, good, "real", cfg, seed=5)["adopted"])
        self.assertTrue(L2.l2_gate(good, blank, "real", cfg, seed=5)["adopted"])

    def test_arms_of_a_seed_start_alike_and_records_hold_what_readings_need(self):
        mon = L2.monitor(CFG)
        recs = {arm: L2.run_loop(arm, 1, CFG, 3, mon=mon, log=lambda s: None) for arm in L2.ARMS}
        self.assertEqual(recs["rec"]["monitor0"], recs["fix_init"]["monitor0"])
        self.assertEqual(recs["rec"]["monitor0"], recs["hand:sepcma"]["monitor0"])
        self.assertAlmostEqual(recs["rec"]["monitor0"]["train"], recs["tern"]["monitor0"]["train"], places=12)
        # in the first generation the recursive arm and the frozen arm are the same search
        self.assertEqual(recs["rec"]["records"][0]["lat"], recs["fix_init"]["records"][0]["lat"])
        for rec in recs.values():
            r = rec["records"][0]
            self.assertEqual(len(r["theta"]), E.num_params())
            self.assertEqual(len(rec["theta0"]), E.num_params())
            self.assertIn("adopted", r)


class Reading(unittest.TestCase):
    def test_an_advantage_is_positive_when_the_first_named_is_better(self):
        from rsi8.experiments import reading as RG
        rng = np.random.default_rng(0)
        better, worse = rng.normal(-3.0, 0.1, size=(30, 12)), rng.normal(-2.0, 0.1, size=(30, 12))   # scores: lower is better
        z = {"scores.a": better, "scores.b": worse, "scale": np.ones((30, 12))}
        pairs = RG.l1_pairs(z, "a", "b")
        self.assertEqual(pairs.shape, (30,))
        self.assertTrue((pairs < 0).all())
        r = RG.from_pairs(np.stack([pairs] * 6))
        self.assertGreater(r["advantage"], 0.5)
        self.assertEqual(r["loops"]["positive"], 6)
        self.assertAlmostEqual(r["loops"]["p"], 2 / 64)
        self.assertEqual(r["n_items"], 30)

    def test_level_two_items_are_cells_and_a_loop_that_did_not_move_counts_for_neither_side(self):
        from rsi8.experiments import reading as RG
        rng = np.random.default_rng(1)
        z = {}
        cells = [f"art.{s}" for s in range(1, 10)]
        for c in cells:
            z[f"scale.{c}"] = np.ones((20, 6))
            z[f"scores.{c}.x"] = rng.normal(-3.0, 0.1, size=(20, 6))
            z[f"scores.{c}.y"] = z[f"scores.{c}.x"] + 0.5
        cellwise = RG.l2_pairs(z, cells, "x", "y")
        self.assertEqual(cellwise.shape, (9,))
        r = RG.from_pairs(np.stack([cellwise] * 5 + [np.zeros(9)]))
        self.assertEqual(r["n_items"], 9)
        self.assertAlmostEqual(r["p_items"], 2 / 2 ** 9)          # exact: all nine cells on one side
        self.assertEqual((r["loops"]["positive"], r["loops"]["negative"]), (5, 0))
        self.assertGreater(r["loops"]["p"], 0.05)                  # five of six loops is not six of six

    def test_the_family_counts_the_seven_earlier_comparisons(self):
        from rsi8.experiments import reading as RG
        earlier = RG.earlier_comparisons()
        self.assertEqual(len(earlier), 7)
        self.assertTrue(all(0.0 < v <= 1.0 for v in earlier.values()))


if __name__ == "__main__":
    unittest.main()
