"""Track B, L04: the learned exit's gate trained on problems some of which need more than one supervision step
(``latent/exit_deep.py``). No data.

    python -m unittest latent.tests.test_exit_deep
"""
from __future__ import annotations

import unittest

import torch

from latent import exit as X
from latent import exit_deep as XD
from latent import train as TR
from latent.data import deep as D


class TestGateStream(unittest.TestCase):
    def test_the_stream_is_deterministic_and_in_range(self):
        a, b = XD.GateStream(5), XD.GateStream(5)
        ea, eb = a.batch(12), b.batch(12)
        self.assertEqual([e["n_tokens"] for e in ea], [e["n_tokens"] for e in eb])
        self.assertTrue(all((x["heads"] == y["heads"]).all() for x, y in zip(ea, eb)))
        for key, count in a.drawn.items():
            d, n = (int(v) for v in key.split("/"))
            self.assertIn(d, XD.GATE_DEPTHS)
            self.assertIn(n, XD.GATE_SIZES)
        sizes = {e["n_tokens"] - 3 for e in ea}                  # facts
        self.assertTrue(sizes <= {n + 6 for n in XD.GATE_SIZES})
        self.assertLess(max(XD.GATE_DEPTHS), 13)
        self.assertLess(max(XD.GATE_SIZES), D.size_for(36)[0])   # every gate graph is smaller than the panel's


class TestStage2Next(unittest.TestCase):
    def test_the_label_is_the_next_steps_improvement(self):
        losses = torch.tensor([[1.0, 0.1, 0.1, 0.1], [0.1, 0.1, 0.1, 0.1]])
        # a gate that continues exactly where the next step improves has a lower objective than its opposite
        good = torch.tensor([[0.01, 0.99, 0.99, 0.5], [0.99, 0.99, 0.99, 0.5]])
        bad = torch.tensor([[0.99, 0.01, 0.01, 0.5], [0.01, 0.01, 0.01, 0.5]])
        self.assertLess(XD.stage2_next(good, losses).item(), XD.stage2_next(bad, losses).item())
        # Ouro's label (the step taken) would ask the first problem to continue after its second step
        ouro_good = torch.tensor([[0.5, 0.01, 0.99, 0.99], [0.5, 0.99, 0.99, 0.99]])
        self.assertLess(X.stage2_objective(ouro_good, losses).item(), X.stage2_objective(good, losses).item())


class TestGatePhase(unittest.TestCase):
    def test_the_phase_trains_the_gate_and_leaves_the_backbone(self):
        TR.setup_torch(7)
        model = X.DeepBackbone(n=2, T=1, n_symbols=D.N_SYMBOLS, width=16, heads=2, inner=32, layers=1)
        gate = X.Gate(16)
        before = X.params_sha(model)
        st = XD.gate_phase(model, gate, XD.GateStream(3), n_problems=24, steps=3, updates=20, lr=1e-2, batch=8,
                           chunk=12, log_every=10)
        self.assertEqual(X.params_sha(model), before)
        self.assertGreater(float(gate.w.abs().sum()), 0.0)
        self.assertEqual(st["problems"], 24)
        self.assertEqual(len(st["loss_by_step"]), 3)
        self.assertGreater(st["pass_flops"], 0)
        st2 = XD.gate_phase(model, X.Gate(16), XD.GateStream(3), n_problems=24, steps=3, updates=20, lr=1e-2,
                            batch=8, chunk=12, log_every=10)
        self.assertEqual(st["log"], st2["log"])                    # deterministic


if __name__ == "__main__":
    unittest.main()
