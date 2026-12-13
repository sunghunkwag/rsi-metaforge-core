import json
import unittest
from pathlib import Path

import numpy as np

from rsi6.kernel.ledger import digest
from rsi6.learner import momentum_session as session, optimizer_session as legacy
from rsi6.learner import projected_momentum as opt


class TestMomentumSession(unittest.TestCase):
    def setUp(self):
        self.loss = lambda p, mode: float(np.sum((p - .5)**2))
        self.guard = session.Batch(("guard",), self.loss)
        self.parent = legacy.start(legacy.Batch(("guard",), lambda p: self.loss(p, "plain")), 20.)
        self.first = session.upgrade(self.parent)
        self.train = session.Batch(("proposal",), self.loss)
        self.valid = session.Batch(("validation",), self.loss)

    def test_upgrade_does_not_claim_an_improvement(self):
        self.assertEqual(self.first["generation"], self.parent["generation"])
        self.assertEqual(self.first["previous"], self.parent["digest"])
        self.assertEqual(self.first["state"], dict(self.parent["state"], mode="plain"))
        self.assertIsNone(self.first["decision"])
        self.assertRaises(ValueError, session.upgrade, self.first)
        self.assertRaises(ValueError, legacy.verify, self.first)

    def test_rejected_switch_keeps_plain_and_consumes_cases(self):
        bad = session.Batch(("bad",), lambda p, mode: -self.loss(p, mode))
        current = session.advance(self.first, self.train, bad, self.guard)
        self.assertFalse(current["decision"]["accepted"])
        self.assertEqual(current["decision"]["proposal"]["mode"], "project")
        self.assertEqual(current["state"], self.first["state"])
        self.assertEqual(current["consumed"], ["bad", "guard", "proposal"])
        for duplicate in ("bad", "guard", "proposal", "validation"):
            with self.assertRaisesRegex(ValueError, "disjoint"):
                session.advance(current, session.Batch((duplicate,), self.loss), self.valid, self.guard)
        with self.assertRaisesRegex(ValueError, "changed retention"):
            session.advance(current, self.train, self.valid, session.Batch(("other",), self.loss))

    def test_admit_then_rollback_preserves_rule_and_velocity(self):
        saved = json.dumps(self.first, allow_nan=False)
        accepted = session.advance(self.first, self.train, self.valid, self.guard)
        self.assertEqual(json.dumps(self.first), saved)
        self.assertTrue(accepted["decision"]["accepted"])
        self.assertEqual(accepted["state"]["mode"], "project")
        self.assertTrue(any(accepted["state"]["velocity"]))
        result = session.advance(json.loads(json.dumps(accepted)), session.Batch(("t2",), self.loss),
                                 session.Batch(("v2",), lambda p, mode: 1.), self.guard)
        self.assertFalse(result["decision"]["accepted"])
        self.assertEqual(result["previous"], accepted["digest"])
        self.assertEqual(result["generation"], 2)
        self.assertEqual(result["state"], accepted["state"])

    def test_tampering_and_invalid_history(self):
        corrupt = json.loads(json.dumps(self.first))
        corrupt["state"]["velocity"][0] = 1.
        with self.assertRaisesRegex(ValueError, "corrupt"):
            session.verify(corrupt)
        for item in [dict(state={**self.first["state"], "mode": "accelerated"}),
                     dict(state=self.parent["state"]), dict(consumed=["other"]),
                     dict(retention=["guard", "guard"]), dict(scale=-1), dict(generation=-1)]:
            entry = {k: v for k, v in self.first.items() if k != "digest"}
            entry.update(item)
            self.assertRaises(ValueError, session.verify, dict(**entry, digest=digest(entry)))

    def test_archived_sessions_include_every_id_and_solve_in_projected_mode(self):
        folder = Path(__file__).resolve().parents[1] / "results/momentum_transfer"
        fit = json.loads((folder / "rules.json").read_bytes())
        for p in ("A", "B"):
            record = json.loads((folder / f"session_{p}.json").read_bytes())
            session.verify(record)
            self.assertEqual(record["consumed"], sorted(sum(fit["source"]["ids"][p], [])))
            self.assertEqual(record["generation"], 24)
            self.assertEqual(record["state"], fit["panels"][p]["states"]["full"][-1])
            self.assertEqual(record["state"]["mode"], "project")
            task = (np.array([1., -1.]), lambda x: x, 1., 3)
            got = session.solve(record, *task)
            np.testing.assert_array_equal(got, opt.solve(record["state"], *task))
            plain = dict(record["state"], mode="plain")
            self.assertFalse(np.allclose(got, opt.solve(plain, *task)))
