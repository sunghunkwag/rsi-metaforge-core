"""Tests of RSI-7's core, engine, loop and readings.

    python -m unittest rsi7.tests.test_core

No sealed family or category is run with a learned rule here: the sealed kinds are built and
checked with hand-written rules only.
"""
from __future__ import annotations

import unittest

import numpy as np

from rsi7 import engine as E
from rsi7 import kinds as K
from rsi7 import loop as LP
from rsi7 import stats as ST


class Families(unittest.TestCase):
    def test_optimum_is_zero_and_minimal(self):
        rng = np.random.default_rng(0)
        for fam in E.FAMILY_NAMES:
            for d in (2, 7, 20):
                seed = 1000 + fam
                xs = E.task_optimum(fam, d, seed)
                self.assertLess(E.task_values(fam, d, seed, xs[None, :])[0], 1e-9, (fam, d))
                probes = xs[None, :] + rng.normal(0.0, 1.0, size=(500, d))
                v = E.task_values(fam, d, seed, probes)
                self.assertTrue(np.all(np.isfinite(v)) and np.all(v >= 0.0), (fam, d))
                self.assertGreater(E.task_f0(fam, d, seed), 0.0)

    def test_noise_only_in_the_noisy_family(self):
        x = np.ones((4, 5))
        self.assertTrue(np.array_equal(E.task_values(1, 5, 3, x), E.task_values(1, 5, 3, x, noise_seed=9)))
        self.assertFalse(np.array_equal(E.task_values(8, 5, 3, x), E.task_values(8, 5, 3, x, noise_seed=9)))


class Rules(unittest.TestCase):
    def setUp(self):
        self.th = E.theta_init(0)
        self.tasks = E.draw_tasks(5, E.TRAIN_FAMILIES, 6)

    def test_parameter_count(self):
        self.assertEqual(E.num_params(), 171)
        self.assertEqual(self.th.shape, (171,))

    def test_runs_repeat_and_do_not_depend_on_threads(self):
        a = E.eval_batch(E.LEARNED, self.th[None, :], self.tasks, threads=1)
        b = E.eval_batch(E.LEARNED, self.th[None, :], self.tasks, threads=2)
        c = E.eval_batch(E.LEARNED, np.stack([self.th, self.th]), self.tasks, threads=2)
        self.assertTrue(np.array_equal(a, b))
        self.assertTrue(np.array_equal(c[0], c[1]) and np.array_equal(a[0], c[0]))

    def test_ask_tell_from_python_equals_the_run_in_c(self):
        for rule in (E.Rule.learned(self.th), E.Rule.hand(E.SEPCMA), E.Rule.hand(E.SNES),
                     E.Rule.hand(E.OPENAI, 0.3), E.Rule.hand(E.HILL)):
            fam, d, ts, N, T, s0, rs = 2, 6, 77, 16, 25, 0.8, 4242
            curve = E.run_curve(rule, fam, d, ts, N, T, s0, rs)
            s = E.Search(rule, d=d, N=N, T=T, sigma0=s0, seed=rs)
            for _ in range(T):
                X = s.ask()
                s.tell(E.task_values(fam, d, ts, X))
            fm = E.task_values(fam, d, ts, s.mean()[None, :])[0]
            want = float(np.clip(np.log10(max(fm / E.task_f0(fam, d, ts), 1e-12)), -12.0, 2.0))
            self.assertAlmostEqual(curve[-1], want, places=9, msg=rule.name())

    def test_hand_rules_converge_on_a_sphere(self):
        tk = E.draw_tasks(1, (0,), 20, dims=(5,), pops=(16,), horizons=(100,), s0_range=(1.0, 1.0))
        self.assertLess(E.scores(E.Rule.hand(E.SEPCMA), tk).mean(), -8.0)
        self.assertLess(E.scores(E.Rule.hand(E.SNES), tk).mean(), -5.0)
        self.assertLess(E.scores(E.Rule.learned(self.th), tk).mean(), -2.0)

    def test_non_finite_values_do_not_break_a_rule(self):
        for rule in (E.Rule.learned(self.th), E.Rule.hand(E.SEPCMA), E.Rule.hand(E.SNES)):
            s = E.Search(rule, d=4, N=8, T=5, seed=3)
            for g in range(5):
                X = s.ask()
                f = (X ** 2).sum(axis=1)
                f[g % 8] = np.inf
                f[(g + 3) % 8] = np.nan
                s.tell(f)
            self.assertTrue(np.all(np.isfinite(s.mean())), rule.name())


class ExtendedFrame(unittest.TestCase):
    """The frame of the structural proposal (rsi7/PLAN_S1.md): two more numbers, one more
    direction to sample along."""

    def setUp(self):
        self.base = E.theta_init(0)
        self.ext = E.extend(self.base)

    def test_frames_are_told_apart_by_their_size(self):
        self.assertEqual(E.num_params_ext(), E.num_params() + 2)
        self.assertEqual(E.kind_of(self.base), E.LEARNED)
        self.assertEqual(E.kind_of(self.ext), E.LEARNED2)
        with self.assertRaises(ValueError):
            E.kind_of(np.zeros(5))

    def test_runs_repeat_and_python_equals_c(self):
        rule = E.Rule.learned(self.ext)
        tk = E.draw_tasks(6, E.TRAIN_FAMILIES, 4)
        a = E.eval_batch(rule.kind, self.ext[None, :], tk, threads=1)
        b = E.eval_batch(rule.kind, self.ext[None, :], tk, threads=2)
        self.assertTrue(np.array_equal(a, b) and np.all(np.isfinite(a)))
        fam, d, ts, N, T, s0, rs = 2, 6, 77, 16, 25, 0.8, 4242
        curve = E.run_curve(rule, fam, d, ts, N, T, s0, rs)
        s = E.Search(rule, d=d, N=N, T=T, sigma0=s0, seed=rs)
        for _ in range(T):
            s.tell(E.task_values(fam, d, ts, s.ask()))
        fm = E.task_values(fam, d, ts, s.mean()[None, :])[0]
        want = float(np.clip(np.log10(max(fm / E.task_f0(fam, d, ts), 1e-12)), -12.0, 2.0))
        self.assertAlmostEqual(curve[-1], want, places=9)

    def test_the_direction_is_used_and_can_be_switched_off(self):
        tk = E.draw_tasks(7, (2,), 30)
        on = E.scores(E.Rule.learned(self.ext), tk)
        off = self.ext.copy()
        off[-2] = -50.0                                  # a gain of exp(-10): no direction to speak of
        self.assertFalse(np.array_equal(on, E.scores(E.Rule.learned(off), tk)))
        self.assertLess(E.scores(E.Rule.learned(off), tk).mean(), 0.0)

    def test_a_meta_step_stays_in_its_frame(self):
        tk = E.draw_tasks(8, E.TRAIN_FAMILIES, 2)
        cand, _ = E.meta_step(E.Rule.learned(self.ext), self.ext, tk, 8, 2, 0.1, seed=5)
        self.assertEqual(cand.shape, (E.num_params_ext(),))
        c = LP.compare(cand, self.base, tk)              # rules of two frames on the same problems
        self.assertTrue(np.isfinite(c["utility"]))


class Loop(unittest.TestCase):
    def test_a_rule_against_itself_is_a_tie(self):
        th = E.theta_init(0)
        c = LP.compare(th, th, E.draw_tasks(3, E.TRAIN_FAMILIES, 5))
        self.assertEqual(c["utility"], 0.0)
        self.assertEqual(c["p"], 1.0)

    def test_meta_step_repeats_and_costs_the_same_for_every_improver(self):
        th = E.theta_init(0)
        tk = E.draw_tasks(8, E.TRAIN_FAMILIES, 2)
        a, tr_a = E.meta_step(E.Rule.learned(th), th, tk, 8, 3, 0.1, seed=5)
        b, tr_b = E.meta_step(E.Rule.learned(th), th, tk, 8, 3, 0.1, seed=5)
        c, tr_c = E.meta_step(E.Rule.hand(E.SEPCMA), th, tk, 8, 3, 0.1, seed=5)
        self.assertTrue(np.array_equal(a, b))
        self.assertEqual(len(tr_a), len(tr_c))
        self.assertFalse(np.array_equal(a, c))

    def test_second_chance_recommends_the_best_it_saw(self):
        # an improver that selects the wrong way: its mean drifts to worse rules
        th = E.theta_init(0)
        bad = th.copy()
        bad[E.NH * E.NFW + E.NH] = 12.0            # hidden unit 0's outgoing weight, sign reversed
        tk = E.draw_tasks(8, E.TRAIN_FAMILIES, 3)
        sel = E.draw_tasks(9, E.TRAIN_FAMILIES, 6)
        mean_only, _ = E.meta_step(E.Rule.learned(bad), th, tk, 16, 6, 0.2, seed=5)
        chosen, trace = E.meta_step(E.Rule.learned(bad), th, tk, 16, 6, 0.2, seed=5, elite=4, select=sel)
        self.assertIn(int(trace[-1][2]), range(5))
        u_mean = LP.compare(mean_only, th, sel)["utility"]
        u_chosen = LP.compare(chosen, th, sel)["utility"]
        self.assertLessEqual(u_chosen, u_mean + 1e-12)
        # without the second chance the step is what it was
        again, _ = E.meta_step(E.Rule.learned(bad), th, tk, 16, 6, 0.2, seed=5, elite=0)
        self.assertTrue(np.array_equal(mean_only, again))

    def test_arms_see_the_same_problems(self):
        cfg = LP.Config(n_meta=8, t_meta=2, batch_per_family=1, val_per_family=4)
        th = E.theta_init(0)
        r1 = LP.run_loop("rec", th, 2, cfg, 31)
        r2 = LP.run_loop("fix_init", th, 2, cfg, 31)
        # generation 1 is identical by construction: both improvers are the starting rule
        self.assertEqual(r1["records"][0]["candidate"], r2["records"][0]["candidate"])
        self.assertEqual(r1["records"][0]["gate_utility"], r2["records"][0]["gate_utility"])


class Stats(unittest.TestCase):
    def test_sign_flip(self):
        rng = np.random.default_rng(1)
        null = ST.sign_flip({"a": rng.normal(0, 1, 200), "b": rng.normal(0, 1, 200)}, resamples=2000)
        self.assertGreater(null["p"], 0.01)
        shifted = ST.sign_flip({"a": rng.normal(0.5, 1, 200), "b": rng.normal(0.5, 1, 200)}, resamples=2000)
        self.assertLess(shifted["p"], 0.01)
        self.assertEqual(ST.sign_flip({"a": [0.0, 0.0]}, resamples=100)["p"], 1.0)

    def test_exact_and_holm(self):
        e = ST.sign_flip_exact([1.0, 2.0, 0.5, 1.5, 0.7, 0.9])
        self.assertAlmostEqual(e["p"], 2 / 64)
        h = ST.holm({"x": 0.01, "y": 0.04, "z": 0.03})
        self.assertTrue(h["x"]["rejected"])
        self.assertFalse(h["y"]["rejected"])
        self.assertAlmostEqual(h["z"]["holm"], 0.06)


class Kinds(unittest.TestCase):
    def test_every_category_builds_and_a_hand_rule_runs(self):
        for table in (K.SEALED, K.DEV):
            for cats in table.values():
                for c in cats:
                    p = K.make(c, 1)
                    X = p.x0[None, :] + np.random.default_rng(0).normal(0, p.sigma0, size=(3, p.d))
                    self.assertTrue(np.all(np.isfinite(p.values(X, 0))), c)
                    r = K.run(E.Rule.hand(E.SEPCMA), p, seed=2, T=3)
                    self.assertTrue(np.isfinite(r["start"]), c)

    def test_instances_repeat(self):
        a, b = K.make("flowshop", 4), K.make("flowshop", 4)
        X = np.random.default_rng(0).normal(size=(5, a.d))
        self.assertTrue(np.array_equal(a.values(X, 0), b.values(X, 0)))
        self.assertFalse(np.array_equal(a.values(X, 0), K.make("flowshop", 5).values(X[:, :K.make('flowshop', 5).d], 0))
                         if K.make("flowshop", 5).d == a.d else False)


if __name__ == "__main__":
    unittest.main()
