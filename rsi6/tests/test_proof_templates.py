import unittest

from rsi6.kernel.metamath import Database, Rejected
from rsi6.learner.proof_templates import TemplateBank


DATABASE = """
$c wff |- N B c $.
$v x y $.
fx $f wff x $.
fy $f wff y $.
n $a |- N x $.
b $a |- B x $.
nx $p |- N x $= fx n $.
bx $p |- B x $= fx b $.
ny $p |- N y $= fy n $.
by $p |- B y $= fy b $.
${ h1 $e |- N x $. echo1 $p |- N x $= h1 $. $}
${ h2 $e |- N y $. echo2 $p |- N y $= h2 $. $}
cax $a |- c $.
cfirst $p |- c $= cax $.
${ need $e wff x $. drop $a |- c $. $}
dummy $p |- c $= fx fx drop $.
csecond $p |- c $= cfirst $.
"""


class TestTemplateBank(unittest.TestCase):
    def setUp(self):
        self.db = Database.read(DATABASE)
        self.bank = TemplateBank(self.db)

    def test_typed_arguments_dedup_and_monotone_success(self):
        self.assertTrue(self.bank.add("nx", ["fx", "n"]))
        self.assertEqual(self.bank.try_prove("ny", 2), (["fy", "n"], 2))
        self.assertFalse(self.bank.add("ny", ["fy", "n"]))
        self.assertTrue(self.bank.add("bx", ["fx", "b"]))
        self.assertEqual(len(self.bank), 2)
        self.assertEqual(self.bank.try_prove("ny", 2), (["fy", "n"], 2))
        self.assertEqual(self.bank.try_prove("by", 3), (None, 2))
        self.assertEqual(self.bank.try_prove("by", 4), (["fy", "b"], 4))

    def test_essential_argument_survives_scope_change(self):
        self.bank.add("echo1", ["h1"])
        self.assertEqual(self.bank.try_prove("echo2", 1), (["h2"], 1))
        self.assertEqual(self.bank.try_prove("ny"), (None, 0))

    def test_inaccessible_global_and_optional_dummy_are_excluded(self):
        self.assertFalse(self.bank.add("dummy", ["fx", "fx", "drop"]))
        self.assertTrue(self.bank.add("csecond", ["cfirst"]))
        self.assertEqual(self.bank.try_prove("cfirst"), (None, 0))
        self.assertEqual(self.bank.try_prove("csecond"), (["cfirst"], 1))

    def test_kernel_rejects_mismatched_source_and_instantiation(self):
        with self.assertRaises(Rejected):
            self.bank.add("nx", ["fx", "b"])
        self.assertEqual(len(self.bank), 0)
        self.bank.add("nx", ["fx", "n"])
        self.assertEqual(self.bank.try_prove("by"), (None, 2))
