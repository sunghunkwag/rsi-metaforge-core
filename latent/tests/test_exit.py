"""Track B, L03: the deeper problems (``latent/data/deep.py``) and the learned exit (``latent/exit.py``). No data.

    python -m unittest latent.tests.test_exit
"""
from __future__ import annotations

import random
import unittest

import torch

from latent import exit as X
from latent import train as TR
from latent.data import deep as D
from latent.data import generator as G


class TestDeep(unittest.TestCase):
    def test_vocabulary(self):
        self.assertEqual(len(D.NAMES), 64)
        self.assertEqual(len(D.CONCEPTS), 80)
        self.assertEqual(len(set(D.VOCAB)), len(D.VOCAB))
        self.assertEqual(D.VOCAB[:17], G.NAMES)
        self.assertTrue(all(w[0].isupper() for w in D.NAMES))
        self.assertTrue(all(w[0].islower() for w in D.CONCEPTS))
        self.assertEqual(D.N_SYMBOLS, len(D.VOCAB) + 2)

    def test_deeper_problems_hold_the_generators_properties(self):
        n, e = D.size_for(20)
        self.assertEqual((n, e), (46, 52))
        rng = random.Random(3)
        for d in (3, 11, 20):
            p = D.generate(d, rng, n, e)
            D.verify(p, d, n, e)                         # raises if a property fails
            self.assertEqual(p["depth"], d)
            enc = D.encode(p)
            self.assertEqual(enc["n_tokens"], e + 3)
            self.assertEqual(enc["reach"][enc["n_tokens"] - 2 + enc["label"]], 1.0)
        with self.assertRaises(ValueError):
            D.generate(22, rng, n, e)

    def test_generate_set_is_deterministic(self):
        n, e = D.size_for(16)
        a = D.generate_set([5, 16], 3, 11, n, e)
        b = D.generate_set([5, 16], 3, 11, n, e)
        self.assertEqual(a, b)

    def test_stream_draws_the_backbones_training_problems(self):
        # the same problems, in the same order, as latent.train.Stream for the same seed (only the ids differ)
        a, b = D.Stream(7), TR.Stream(7)
        for _ in range(20):
            x, y = a.next(), b.next()
            self.assertEqual(x["n_tokens"], y["n_tokens"])
            self.assertEqual(x["label"], y["label"])
            self.assertTrue((x["reach"] == y["reach"]).all())
            self.assertTrue((x["kinds"] == y["kinds"]).all())
            self.assertTrue(max(x["heads"].max(), x["tails"].max()) < D.N_SYMBOLS)


class TestExit(unittest.TestCase):
    def test_distribution(self):
        lam = torch.full((1, 4), 0.5)
        p = X.exit_distribution(lam)
        self.assertTrue(torch.allclose(p, torch.tensor([[0.5, 0.25, 0.125, 0.125]])))
        lam = torch.rand(5, 7)
        self.assertTrue(torch.allclose(X.exit_distribution(lam).sum(1), torch.ones(5)))

    def test_q_exit(self):
        self.assertEqual(X.q_exit([0.5, 0.5, 0.5], 0.5, 4), 1)
        self.assertEqual(X.q_exit([0.1, 0.1, 0.9], 0.5, 4), 3)
        self.assertEqual(X.q_exit([0.0, 0.0, 0.0], 0.5, 4), 4)        # the last step takes the rest

    def test_objective_prefers_the_step_with_the_lower_loss_and_rewards_entropy(self):
        losses = torch.tensor([[1.0, 0.1]])
        early = X.stage1_objective(torch.tensor([[0.9, 0.0]]), losses, beta=0.0)
        late = X.stage1_objective(torch.tensor([[0.1, 0.0]]), losses, beta=0.0)
        self.assertLess(late.item(), early.item())
        flat = torch.tensor([[0.5, 0.0]])
        self.assertLess(X.stage1_objective(flat, torch.zeros(1, 2), beta=0.05).item(),
                        X.stage1_objective(torch.tensor([[0.99, 0.0]]), torch.zeros(1, 2), beta=0.05).item())


class TestStage2(unittest.TestCase):
    def test_labels_follow_the_improvement(self):
        # step 2 improved a lot (continue), step 3 did not (stop)
        losses = torch.tensor([[1.0, 0.5, 0.5]])
        good = X.stage2_objective(torch.tensor([[0.5, 0.01, 0.99]]), losses)
        bad = X.stage2_objective(torch.tensor([[0.5, 0.99, 0.01]]), losses)
        self.assertLess(good.item(), bad.item())


class TestTraining(unittest.TestCase):
    def _train(self, gate: bool):
        TR.setup_torch(1000 + 5)
        model = X.DeepBackbone()
        g = X.Gate(model.width) if gate else None
        tr = X.train(model, D.Stream(105), 4e10, n_sup=4, gate=g, batch_size=16)
        return model, g, tr

    def test_the_gate_leaves_the_backbone_on_its_own_trajectory(self):
        m0, _, t0 = self._train(False)
        m1, g1, t1 = self._train(True)
        self.assertEqual(X.params_sha(m0), X.params_sha(m1))
        self.assertEqual(t0["optimizer_steps"], t1["optimizer_steps"])
        self.assertGreater(t1["gate_flops"], 0)
        self.assertGreater(g1.w.abs().sum().item(), 0.0)              # the gate learned something

    def test_adaptive_inference_agrees_with_the_full_record(self):
        TR.setup_torch(1000 + 6)
        model = X.DeepBackbone()
        gate = X.Gate(model.width)
        X.train(model, D.Stream(106), 2e10, n_sup=4, gate=gate, batch_size=16)
        with torch.no_grad():
            gate.b.fill_(-0.5)
            gate.w.copy_(torch.linspace(-1, 1, model.width))
        n, e = D.size_for(12)
        encs = [D.encode(p) for p in D.generate_set([3, 8, 12], 4, 5, n, e)]
        ev = X.eval_steps(model, encs, 6, gate=gate)
        ev0 = X.eval_steps(model, encs, 6, gate=None)
        self.assertEqual(ev["pred"], ev0["pred"])
        for q in (0.3, 0.6):
            ad = X.run_adaptive(model, gate, encs, q, 6)
            steps = [X.q_exit(l, q, 6) for l in ev["lam"]]
            self.assertEqual(ad["steps"], steps)
            self.assertEqual(ad["pred"], [ev["pred"][s - 1][i] for i, s in enumerate(steps)])


if __name__ == "__main__":
    unittest.main()
