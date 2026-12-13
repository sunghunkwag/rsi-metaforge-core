import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from rsi6.experiments import dev_update_rule as run
from rsi6.tests.test_update_rule import wave


def training():
    return {k: [SimpleNamespace(key=str(i), ordered=k) for i in range(28)] for k in (True, False)}


class TestRun(unittest.TestCase):
    def test_partition_uses_every_item_once_and_reserves_a_whole_block(self):
        source = training()
        waves, probe = run.partition(source)
        for k in source:
            self.assertEqual(sum([w[k] for w in waves], []) + probe[k], source[k])
            self.assertEqual(len(probe[k]), 4)
        source[True][-1].key = "0"
        with self.assertRaises(ValueError):
            run.partition(source)

    @patch.object(run, "timed", lambda fn, repeats: (fn(), 1.0))
    def test_probe_never_changes_rules_and_future_waves_do_not_change_past(self):
        chunks = [wave(i) for i in range(7)]

        def fit(rows):
            with patch.object(run, "encode", side_effect=rows):
                return run.fit_panel(training())

        first = fit(chunks)
        changed_probe = fit([*chunks[:6], wave(11)])
        changed_wave = fit([*chunks[:5], wave(12), chunks[-1]])
        self.assertEqual(first["rules"], changed_probe["rules"])
        self.assertNotEqual(first["states"]["full"], changed_probe["states"]["full"])
        for arm in run.LEARNED:
            self.assertEqual(first["rules"][arm][:-1], changed_wave["rules"][arm][:-1])
            self.assertNotEqual(first["rules"][arm][-1], changed_wave["rules"][arm][-1])
        states = first["states"]
        self.assertEqual(states["fixed"], [states["full"][0]] * 7)
        self.assertEqual(states["batch"][1], states["full"][1])
        self.assertEqual(states["reset"][1], states["full"][1])
        for a in run.LEARNED:
            for k in ("True", "False"):
                def norm(state):
                    s = state[k]
                    return np.linalg.norm(np.r_[np.subtract(s["shared"], run.policy.PRIOR),
                                                list(s["bias"].values())])
                np.testing.assert_allclose([norm(s) for s in states[a]], norm(states["fixed"][0]))

    @patch.object(run.meta_holdout, "load")
    def test_tampered_record_rejected_before_new_tasks_are_loaded(self, loader):
        with self.assertRaises(ValueError):
            run.evaluate({"digest": "bad", "panels": {}})
        loader.assert_not_called()
