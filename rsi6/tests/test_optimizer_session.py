import json
import unittest
from pathlib import Path

import numpy as np

from rsi6.learner import optimizer_session as session, recursive_optimizer as opt


class TestSession(unittest.TestCase):
    def setUp(self):
        self.loss = lambda p: float(np.sum((p - .5)**2))
        self.guard = session.Batch(("guard",), self.loss)
        self.first = session.start(self.guard, 20.)

    def test_json_restart_and_overlapping_batches(self):
        current = self.first
        for g in range(3):
            train = session.Batch((f"proposal-{g}",), self.loss)
            validation = session.Batch((f"validation-{g}",), self.loss)
            before = json.dumps(current, allow_nan=False)
            child = session.advance(json.loads(before), train, validation, self.guard)
            self.assertTrue(child["decision"]["accepted"])
            self.assertEqual(child["previous"], current["digest"])
            self.assertEqual(child["generation"], g + 1)
            self.assertEqual(json.dumps(current), before)
            current = child
        for duplicate in ("guard", "proposal-0", "validation-2", "new"):
            with self.assertRaisesRegex(ValueError, "disjoint"):
                session.advance(current, session.Batch(("new",), self.loss),
                                session.Batch((duplicate,), self.loss), self.guard)

    def test_rejection_records_cases_and_detects_tampering(self):
        train = session.Batch(("proposal",), self.loss)
        bad = session.Batch(("fresh",), lambda p: -self.loss(p))
        result = session.advance(self.first, train, bad, self.guard)
        self.assertFalse(result["decision"]["accepted"])
        self.assertEqual(result["state"], opt.initial())
        self.assertEqual(result["consumed"], ["fresh", "guard", "proposal"])
        self.assertRaises(ValueError, session.advance, result, train, bad, self.guard)
        result["state"]["velocity"][0] = 1.
        with self.assertRaisesRegex(ValueError, "corrupt"):
            session.verify(result)

    def test_invalid_guard_or_ids(self):
        for bad in ((), ("",), ("a", "a")):
            self.assertRaises(ValueError, session.Batch, bad, self.loss)
        with self.assertRaisesRegex(ValueError, "changed retention"):
            session.advance(self.first, self.guard, self.guard, session.Batch(("alt",), self.loss))

    def test_both_portable_checkpoints_match_g16_and_every_source_id(self):
        folder = Path(__file__).resolve().parents[1] / "results/recursive_optimizer"
        archive = json.loads((folder / "continuation.json").read_bytes())
        for p in ("A", "B"):
            data = json.loads((folder / f"session_{p}.json").read_bytes())
            session.verify(data)
            self.assertEqual(data["generation"], 16)
            self.assertEqual(data["consumed"], sorted(sum(archive["source"]["ids"][p], [])))
            self.assertEqual(data["state"], archive["panels"][p]["states"]["recursive"][-1])
