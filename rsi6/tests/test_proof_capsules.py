import unittest
from types import SimpleNamespace

from rsi6.kernel.metamath import Database, Rejected
from rsi6.learner.proof_capsules import CapsuleBank
from rsi6.learner.prover import Library
from rsi6.learner.typed import TEntry


DB = """
$c wff |- T N $.
$v ph $.
wph $f wff ph $.
wt $a wff T $.
wn $a wff N ph $.
base $a |- T $.
${ h $e |- ph $. lift $a |- N ph $. $}
source $p |- N T $= wt base lift $.
target $p |- N N T $= wt wn source lift $.
another $p |- T $= base $.
"""


class TestProofCapsules(unittest.TestCase):
    def setUp(self):
        self.db = Database.read(DB)
        full = Library()
        for label in self.db.order:
            if self.db.assertions[label].typecode == "|-":
                full.add(TEntry(self.db, label))
        self.bank = CapsuleBank(SimpleNamespace(db=self.db, full=full))

    def test_new_goal_composes_learned_premises_and_preserves_success(self):
        proof = ["wt", "base", "lift"]
        self.assertTrue(self.bank.add("source", proof))
        self.assertFalse(self.bank.add("source", proof))
        result, spent = self.bank.extend_search("target", 0, 1, 25)
        self.assertIsNotNone(result)
        self.assertTrue(self.db.verify("target", result))
        self.assertGreater(spent, 0)
        self.assertLessEqual(spent, 25)
        self.bank.add("another", ["base"])
        self.assertEqual(self.bank.extend_search("target", 0, 2, 50), (result, spent))

    def test_refuses_bad_proof_and_excludes_self_and_forward_references(self):
        with self.assertRaises(Rejected):
            self.bank.add("source", ["base"])
        self.assertEqual(len(self.bank), 0)
        self.bank.add("source", ["wt", "base", "lift"])
        self.assertEqual(self.bank.extend_search("source", 0, 1, 25), (None, 0))
        self.assertEqual(self.bank.extend_search("base", 0, 1, 25), (None, 0))
        self.assertEqual(self.bank.extend_search("target", 0, 1, 0), (None, 0))
        self.assertEqual(self.bank.extend_search("target", 0, 1, 1), (None, 1))
