import unittest
from unittest.mock import patch

from rsi6.experiments import replay_update as run, transfer_reading
from rsi6.tests.test_dev_update_rule import training
from rsi6.tests.test_update_rule import wave


class TestReplay(unittest.TestCase):
    @patch.object(run.base, "timed", lambda fn, repeats: (fn(), 1.0))
    def test_all_arms_see_prefix_and_no_probe_items(self):
        data = [wave(i) for i in range(7)]
        seen = {a: [] for a in run.base.LEARNED}

        def record(arm, parent, prefix):
            seen[arm].append([id(row) for k in prefix for row in prefix[k]])
            return run.base.evolve(arm, parent, prefix)

        with patch.object(run.base, "encode", side_effect=data):
            result = run.replay(training(), record)
        for histories in seen.values():
            for i, keys in enumerate(histories):
                self.assertEqual(keys, [id(row) for k in (True, False)
                                        for w in data[:i+1] for row in w[k]])
        self.assertEqual(result["rules"]["batch"][1], result["rules"]["full"][1])
        self.assertNotEqual(result["rules"]["batch"][6], result["rules"]["full"][6])

    @patch.object(transfer_reading, "RESAMPLES", 127)
    def test_new_family_counts_even_the_failed_protocol(self):
        scores = {p: {d: {a: [[g / 10 if a == "full" else 0] * 18 for g in range(7)]
                          for a in run.base.ARMS} for d in run.stats.FLOORS} for p in ("A", "B")}
        prior = {str(i): {"p": 0.3} for i in range(164)}
        result = run.reading(scores, prior, 164)
        self.assertEqual(len(result["holm"]), 212)
        self.assertTrue(result["descriptive_passed"])
        self.assertFalse(result["inferential_passed"])
        with self.assertRaises(ValueError):
            run.reading(scores, prior, 116)
