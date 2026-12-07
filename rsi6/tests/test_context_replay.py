import unittest
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch

from rsi6.experiments.dev_context_replay import Memory, ReplayProver, shape
from rsi6.learner.typed import TypedXProver


class ContextReplayTests(unittest.TestCase):
    def test_shape_erases_variable_names(self):
        self.assertEqual(shape(("imp", "ph", ("not", "ps"))),
                         shape(("imp", "ps", ("not", "ch"))))
        self.assertNotEqual(shape(("not", "ph")), shape(("imp", "ph", "ps")))

    def test_context_breaks_ties_before_global(self):
        cands = [SimpleNamespace(label=l) for l in ("a", "b", "c")]
        prover = object.__new__(ReplayProver)
        prover.global_counts = Counter(a=4, b=2)
        prover.local_counts = {"c": 1}
        prover.orders = {}
        with patch.object(TypedXProver, "_ordered", return_value=(cands, [2]*3, [0, 1, 2], None)):
            self.assertEqual(prover._ordered(("imp", 0), {}, ())[2], [2, 0, 1])

    def test_rejected_proof_adds_no_evidence(self):
        memory = Memory()
        with self.assertRaises(ValueError):
            memory.accept(SimpleNamespace(verify=lambda label, proof: False), "target", ["a"])
        self.assertFalse(memory.accepted)
        self.assertFalse(memory.global_counts)
