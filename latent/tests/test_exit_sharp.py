"""Track B, L05: the learned exit, fix 2: Stage II's label of the next step made sharper (``latent/exit_sharp.py``).
No data.

    python -m unittest latent.tests.test_exit_sharp
"""
from __future__ import annotations

import math
import unittest

import torch

from latent import exit as X
from latent import exit_deep as XD
from latent import exit_sharp as XS
from latent import train as TR
from latent.data import deep as D


class TestLabel(unittest.TestCase):
    def test_k_50_is_l04s_label_and_k_300_pushes_a_solved_step_to_exit(self):
        losses = torch.tensor([[1.0, 0.1, 0.1, 0.1], [0.1, 0.1, 0.1, 0.1]])
        lam = torch.full((2, 4), 0.5)
        self.assertAlmostEqual(XD.stage2_next(lam, losses, k=50.0).item(), XD.stage2_next(lam, losses).item(), 6)
        # the exit probability that minimises the label's cross-entropy for a step the next does not improve
        for k, target in ((50.0, 1 - 1 / (1 + math.exp(0.25))), (XS.K_FIX, 1 - 1 / (1 + math.exp(1.5)))):
            grid = torch.linspace(0.01, 0.99, 99)
            vals = [XD.stage2_next(torch.full((1, 2), float(g)), torch.tensor([[0.1, 0.1]]), k=k).item() for g in grid]
            best = float(grid[min(range(len(vals)), key=vals.__getitem__)])
            self.assertAlmostEqual(best, target, delta=0.011)
        self.assertEqual(XS.K_FIX, 300.0)

    def test_the_hard_label_of_the_pilots_is_the_limit(self):
        losses = torch.tensor([[1.0, 0.1, 0.1, 0.1]])
        lam = torch.tensor([[0.2, 0.7, 0.6, 0.5]])
        self.assertAlmostEqual(XS.stage2_hard(lam, losses).item(), XD.stage2_next(lam, losses, k=1e6).item(), 4)


class TestGatePhase(unittest.TestCase):
    def test_the_phase_trains_the_gate_at_k_and_leaves_the_backbone(self):
        TR.setup_torch(7)
        model = X.DeepBackbone(n=2, T=1, n_symbols=D.N_SYMBOLS, width=16, heads=2, inner=32, layers=1)
        before = X.params_sha(model)
        st = XS.gate_phase(model, X.Gate(16), XD.GateStream(3), n_problems=24, steps=3, updates=20, lr=1e-2, batch=8,
                           chunk=12, log_every=10)
        self.assertEqual(X.params_sha(model), before)
        self.assertEqual(st["k"], XS.K_FIX)
        self.assertEqual(st["label"], "sharp")
        self.assertEqual(len(st["lambda_by_label"]), 2)
        # at k = 50 the phase is L04's phase exactly (same gate after the same updates)
        g1, g2 = X.Gate(16), X.Gate(16)
        XS.gate_phase(model, g1, XD.GateStream(3), n_problems=24, steps=3, updates=20, lr=1e-2, batch=8, chunk=12,
                      k=50.0)
        XD.gate_phase(model, g2, XD.GateStream(3), n_problems=24, steps=3, updates=20, lr=1e-2, batch=8, chunk=12)
        self.assertEqual(X.params_sha(g1), X.params_sha(g2))
        with self.assertRaises(ValueError):
            XS.gate_phase(model, X.Gate(16), XD.GateStream(3), n_problems=8, updates=1, label="ouro")


if __name__ == "__main__":
    unittest.main()
