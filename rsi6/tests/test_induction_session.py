import json
import unittest

import numpy as np

from rsi6.experiments import audit_induction, continue_induction as late, dev_recursive_induction as first
from rsi6.learner import induction_session as session
from rsi6.kernel.ledger import digest


class TestSession(unittest.TestCase):
    def task(self, seed, width):
        rng = np.random.default_rng(seed)
        x = rng.normal(size=(40, width))
        y = (x[:, 0] > x[:, 1]).astype(float)
        return dict(support=(x[:24], y[:24]), query=(x[24:], y[24:]))

    def test_restart_and_counterfactual(self):
        guards = {"old": self.task(1, 2)}
        first_record = session.start(guards)
        train = {"a": self.task(2, 5), "b": self.task(3, 4)}
        validate = {"c": self.task(4, 3)}
        state = session.advance(first_record, train, validate, guards)
        self.assertEqual(state["decision"]["proposal"], state["decision"]["counterfactual"]["proposal"])
        self.assertEqual(state["previous"], first_record["digest"])
        self.assertEqual(state["learner"]["consumed"], ["a", "b", "c"])
        restored = json.loads(json.dumps(state))
        session.verify(restored)
        x, y = validate["c"]["support"]
        q, _ = validate["c"]["query"]
        self.assertEqual(session.acquire(restored, x, y, q).shape, (16, 1))
        self.assertRaises(ValueError, session.advance, restored, train, validate, guards)
        self.assertRaises(ValueError, session.advance, restored, {"new": train["a"]},
                          {"other": self.task(9, 3)}, guards)
        self.assertRaises(ValueError, session.advance, restored, train, validate, {"old": self.task(3, 2)})
        restored["learner"]["generation"] += 1
        self.assertRaises(ValueError, session.verify, restored)

    def test_archived_admissions_have_real_distinct_parents(self):
        initial = first.read_fit(first.FOLDER / "fit.json")
        later = late.read_fit(first.FOLDER / "continuation.json")
        rows = audit_induction.chain(initial, later)
        self.assertEqual([v["generation"] for v in rows if v["accepted"]], [4, 8, 12])
        self.assertEqual([v["generation"] for v in rows if v["recursive"]], [8, 12])
        self.assertFalse(rows[-1]["counterfactual_accepted"])
        bad = later["logs"]["full"][3]
        bad["tape_digest"] = "other"
        later["digest"] = digest({k: v for k, v in later.items() if k != "digest"})
        self.assertRaises(ValueError, audit_induction.chain, initial, later)
