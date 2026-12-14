import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import audit_induction, continue_induction as late, dev_recursive_induction as first
from rsi6.learner import induction_session as session
from rsi6.kernel.ledger import digest
from rsi6.tests.test_induction_proofs import toy


class TestAudit(unittest.TestCase):
    def witnesses(self, proof, units):
        split = {"probes": {"A": ["target-p"], "B": ["target-q"]}}
        results = {"target-p": dict(proof=proof, units=units)}
        scores = dict(raw={p: {"proof": {}} for p in split["probes"]},
                      matched={p: {"proof": {}} for p in split["probes"]})
        scores["raw"]["A"]["proof"]["G0"] = dict(arm="G0", results=results, scores=[1])
        with patch.object(audit_induction.proofs, "_world", return_value=toy()):
            return audit_induction.replay_witnesses(scores, split)

    def test_empty_witness_cannot_score(self):
        self.assertRaises(ValueError, self.witnesses, [], 1)

    def test_solved_theorem_cannot_use_the_failed_charge(self):
        proof = ["wp", "base-id"]
        self.assertEqual(len(self.witnesses(proof, first.BUDGET)), 1)
        self.assertRaises(ValueError, self.witnesses, proof, first.BUDGET + 1)

    def test_accuracy_must_match_the_predictions(self):
        x, y = np.arange(6.)[:, None], np.repeat(np.arange(3), 2)
        task = x, y, x, y
        item = first.classification(None, task, 16)
        item["correct"] -= 1
        with self.assertRaisesRegex(ValueError, "accuracy"):
            audit_induction.replay_classifier(item, task, None, 16)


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
