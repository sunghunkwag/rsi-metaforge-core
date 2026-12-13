import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import continue_optimizer as late
from rsi6.learner import recursive_optimizer as opt


class TestContinuation(unittest.TestCase):
    def test_length_control_and_gate(self):
        loss = lambda p: float(np.sum((p - 1)**2))
        state = opt.initial()
        for length in (0., .1, .8):
            child, log = late.length_control(state, loss, loss, loss, length)
            self.assertAlmostEqual(np.linalg.norm(log["proposed"]), length)
            self.assertEqual(log["accepted"], length > 0)
            rejected, record = late.length_control(state, loss, loss, lambda p: -loss(p), length)
            self.assertEqual(rejected, state)
            self.assertFalse(record["accepted"])
            self.assertEqual(child["theta"], log["proposed"])

    @patch.object(late.transfer_reading, "RESAMPLES", 31)
    def test_continued_window_cannot_borrow_earlier_transitions(self):
        def rows(g):
            return [g / 50.] * 12
        original = {a: [rows(i) for i in range(9)] for a in late.stats.ARMS}
        future = {"recursive": [rows(8)] * 7 + [rows(10)], "ordinary": [rows(8)] * 8,
                  "length": [rows(7), rows(9)]}
        def scores(row):
            return {p: {d: row for d in late.stats.DOMAINS} for p in late.stats.PANELS}
        early = dict(scores=scores(original),
                     reading={"holm": {str(i): {"p": .8} for i in range(476)}})
        result = late.reading(early, scores(future))
        self.assertEqual(len(result["holm"]), 588)
        group = result["groups"]["digits+chess"]["positive"]
        self.assertEqual(group["window"], [15, 16])
        self.assertFalse(group["continued"])
        future["recursive"][6] = rows(9)
        group = late.reading(early, scores(future))["groups"]["digits+chess"]["positive"]
        self.assertEqual(group["window"], [14, 16])
        self.assertTrue(group["continued"])

    def test_refuse_repeated_source_ids(self):
        with self.assertRaises(ValueError):
            late.resume_panel({}, [["duplicate"]] * 33, {})
