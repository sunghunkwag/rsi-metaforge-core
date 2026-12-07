import importlib.util
import unittest
from types import SimpleNamespace

import numpy as np

from rsi6.kernel.metamath import Database
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import CAND, GOAL, XModel
from rsi6.learner.prover import Library
from rsi6.learner.typed import TEntry
from rsi6.tests.test_proof_capsules import DB

if importlib.util.find_spec("torch"):
    import torch
    from studies.memory_plasticity.memory_plastic_prover import ProofMemoryController, prove_with_controller


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires the optional PyTorch controller")
class TestMemoryPlasticProver(unittest.TestCase):
    def setUp(self):
        self.model = ProofMemoryController().eval()

    def test_encoding_uses_public_formulas_only(self):
        a = SimpleNamespace(essentials=[("left", "|-", ("|-", "ph"))], stmt=("|-", "ps"))
        b = SimpleNamespace(essentials=[("right", "|-", ("|-", "ph"))], stmt=("|-", "ps"))
        # Neither object has a proof field. Internal hypothesis and theorem labels differ.
        db = SimpleNamespace(assertions={"one": a, "two": b})
        torch.testing.assert_close(self.model.encode(db, "one"), self.model.encode(db, "two"))

    def test_residual_preserves_original_candidate_indices(self):
        codes = {k: np.arange(4) % size for k, size in CAND.items()}
        codes.update(dict.fromkeys(GOAL, 0))
        order = [2, 3, 1, 0]
        permuted = {k: codes[k][order] if k in CAND else v for k, v in codes.items()}
        context = torch.zeros(16)
        logits = self.model.residual(context, codes, 4)
        torch.testing.assert_close(logits[order], self.model.residual(context, permuted, 4))

    def test_uniform_base_produces_a_kernel_checked_proof(self):
        db = Database.read(DB)
        library = Library()
        for label in ("base", "lift", "source"):
            library.add(TEntry(db, label))
        meter = Meter(100)
        proof = prove_with_controller(db, library, "target", XModel(), self.model, meter)
        self.assertIsNotNone(proof)
        self.assertTrue(db.verify("target", proof))
        self.assertLessEqual(meter.used, 100)
