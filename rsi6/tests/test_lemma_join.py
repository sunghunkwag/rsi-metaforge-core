import unittest

from rsi6.kernel.metamath import Database
from rsi6.learner.lemma_join import try_lemmas
from rsi6.learner.typed import TEntry


SOURCE = """
$c wff |- N B T $.
$v x y $.
fx $f wff x $. fy $f wff y $.
t $a wff T $. n $a wff N x $. b $a wff B x $.
${ ax1 $e |- y $. ax2 $e |- B y $. intro $a |- N x $. $}
${ l1 $e |- y $. l2 $e |- B y $. learned $p |- N x $= fx fy l1 l2 intro $. $}
${ bad $e |- N T $. good $e |- T $. other $e |- B T $.
   target $p |- N T $= t t good other learned $. $}
${ only $e |- T $. missing $p |- N T $= ? $. $}
"""


class TestLemmaJoin(unittest.TestCase):
    def setUp(self):
        self.db = Database.read(SOURCE)
        self.entry = TEntry(self.db, "learned")
        self.assertTrue(self.db.verify("learned"))

    def test_backtracks_over_rigid_hypotheses_and_rebuilds_syntax(self):
        proof, used = try_lemmas(self.db, "target", [self.entry])
        self.assertEqual(proof, ["t", "t", "good", "other", "learned"])
        self.assertTrue(self.db.verify("target", proof))
        self.assertEqual(used, 9)
        self.assertEqual(try_lemmas(self.db, "target", [self.entry], 8), (None, 8))

    def test_requires_all_premises_and_refuses_self_and_future(self):
        entries = [TEntry(self.db, "missing"), self.entry]
        self.assertEqual(try_lemmas(self.db, "learned", entries), (None, 0))
        self.assertEqual(try_lemmas(self.db, "missing", [self.entry]), (None, 3))
        self.assertEqual(try_lemmas(self.db, "target", entries, 0), (None, 0))
