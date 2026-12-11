import unittest
from types import SimpleNamespace

from rsi6.kernel.metamath import Database, Rejected
from rsi6.learner.proof_skeletons import SkeletonBank
from rsi6.learner.prover import Library
from rsi6.learner.typed import TEntry


DB = """
$c wff |- T N $.
$v ph $.
wph $f wff ph $.
wt $a wff T $.
wn $a wff N ph $.
${ h $e |- ph $. lift $a |- N ph $. $}
${ h1 $e |- T $. first $p |- N N T $= wt wn wt h1 lift lift $. $}
${ h2 $e |- N T $. next $p |- N N N T $= wt wn wn wt wn h2 lift lift $. $}
${ h3 $e |- N N T $. last $p |- N N N N T $= wt wn wn wn wt wn wn h3 lift lift $. $}
"""


class TestProofSkeletons(unittest.TestCase):
    def setUp(self):
        self.db = Database.read(DB)
        full = Library()
        for name in self.db.order:
            if self.db.assertions[name].typecode == "|-":
                full.add(TEntry(self.db, name))
        self.bank = SkeletonBank(SimpleNamespace(db=self.db, full=full))
        self.source = ["wt", "wn", "wt", "h1", "lift", "lift"]

    def test_transfers_two_rule_skeleton_with_new_substitution_and_hypothesis(self):
        self.assertGreater(self.bank.add("first", self.source), 0)
        self.assertEqual(self.bank.add("first", self.source), 0)
        proof, units = self.bank.prove("next")
        self.assertIsNotNone(proof)
        self.assertTrue(self.db.verify("next", proof))
        self.assertEqual(proof.count("lift"), 2)
        self.assertIn("h2", proof)
        self.assertNotIn("first", proof)
        self.assertEqual(self.bank.prove("next", units), (proof, units))
        self.assertEqual(self.bank.prove("next", units - 1), (None, units - 1))
        self.bank.add("next", proof)
        self.assertEqual(self.bank.prove("next"), (proof, units))
        later, _ = self.bank.prove("last")
        self.assertIsNotNone(later)
        self.assertTrue(self.db.verify("last", later))

    def test_invalid_sources_and_chronology(self):
        with self.assertRaises(Rejected):
            self.bank.add("first", ["h1"])
        self.assertEqual(len(self.bank), 0)
        self.bank.add("first", self.source)
        self.assertEqual(self.bank.prove("first"), (None, 0))
        self.assertEqual(self.bank.prove("lift"), (None, 0))
        self.assertEqual(self.bank.prove("next", 0), (None, 0))

    def test_relative_ranks_use_only_earlier_rules_of_same_arity_and_preserve_literals(self):
        for rank in (0, 1, 15, 16):
            with self.subTest(rank=rank):
                fixtures = ["$c wff |- A B C $.", "wa $a wff A $.", "wb $a wff B $.",
                            "wc $a wff C $.", "old $a |- A $."]
                fixtures.extend(f"before{i} $a |- C $." for i in range(rank))
                fixtures.extend(["seed $p |- A $= old $.", "new $a |- B $."])
                fixtures.extend(f"after{i} $a |- C $." for i in range(rank))
                fixtures.extend(["${ h $e |- C $. laterUnary $a |- A $. $}",
                                 "goal $p |- B $= new $.", "literalGoal $p |- A $= old $."])
                db = Database.read("\n".join(fixtures))
                full = Library()
                for name in db.order:
                    if db.assertions[name].typecode == "|-":
                        full.add(TEntry(db, name))
                world = SimpleNamespace(db=db, full=full)
                literal = SkeletonBank(world)
                relative = SkeletonBank(world, relative=True)
                for bank in (literal, relative):
                    bank.add("seed", ["old"])
                    self.assertEqual(bank.prove("seed"), (None, 0))
                    self.assertEqual(bank.prove("literalGoal")[0], ["old"])
                self.assertIsNone(literal.prove("goal")[0])
                proof, units = relative.prove("goal")
                if rank < 16:
                    self.assertEqual(proof, ["new"])
                    self.assertTrue(db.verify("goal", proof))
                    self.assertEqual(relative.prove("goal", units - 1), (None, units - 1))
                else:
                    self.assertIsNone(proof)
