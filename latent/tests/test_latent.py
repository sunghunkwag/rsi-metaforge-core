"""Tests of Track B's data, models, compute counts and training loop (no network, < 1 minute).

    python -m unittest latent.tests.test_latent
"""
from __future__ import annotations

import json
import random
import unittest

import numpy as np
import torch

from latent import stats, train
from latent.data import cues, encode as E, generator as G
from latent.data.prosqa import MANIFEST
from latent.model import core, flops


class TestGenerator(unittest.TestCase):
    def test_every_depth_holds_its_promises(self):
        rng = random.Random(5)
        for d in range(G.MIN_DEPTH, G.MAX_DEPTH + 1):
            for _ in range(15):
                p = G.generate(d, rng)
                G.verify(p, d)                       # raises on any broken property
                self.assertEqual(p["depth"], d)
                self.assertEqual(len(p["steps"]), d)
                for cue in ("undirected", "indegree", "ancestors", "two_hop"):
                    self.assertEqual(cues.credit(p, cue), 0.5, (d, cue))

    def test_deterministic(self):
        a = json.dumps(G.generate_set([3, 7], 5, seed=11))
        b = json.dumps(G.generate_set([3, 7], 5, seed=11))
        self.assertEqual(a, b)
        self.assertNotEqual(a, json.dumps(G.generate_set([3, 7], 5, seed=12)))

    def test_prosqa_format(self):
        p = G.generate(4, random.Random(1))
        for key in ("question", "answer", "steps", "idx_to_symbol", "edges", "root", "target",
                    "neg_target"):
            self.assertIn(key, p)
        self.assertTrue(p["question"].endswith("?"))
        self.assertTrue(p["answer"].startswith(p["idx_to_symbol"][p["root"]] + " is a "))

    def test_manifest_pins_three_files(self):
        self.assertEqual(len(MANIFEST["commit"]), 40)
        for name, spec in MANIFEST["files"].items():
            self.assertEqual(len(spec["sha256"]), 64, name)


class TestEncoding(unittest.TestCase):
    def test_tokens_label_and_emissions(self):
        rng = random.Random(3)
        nrng = np.random.default_rng(3)
        for d in (3, 8, 12):
            p = G.generate(d, rng)
            e = E.encode(p)
            self.assertEqual(e["n_tokens"], len(p["edges"]) + 3)
            ca, cb = E.candidates(p)
            self.assertEqual(e["label"], 0 if ca == p["target"] else 1)
            order = E.emission_order(e, nrng)
            pos = {"target": e["n_tokens"] - 2 + e["label"], "neg": e["n_tokens"] - 1 - e["label"]}
            self.assertIn(pos["target"], order)
            self.assertNotIn(pos["neg"], order)
            mask = np.zeros(e["n_tokens"], dtype=bool)
            mask[order] = True
            self.assertFalse(E.valid_next(e, mask).any())

    def test_permutation_keeps_label(self):
        p = G.generate(5, random.Random(9))
        perm = np.concatenate([np.random.default_rng(0).permutation(len(E.VOCAB)), [E.START, E.QUERY]])
        a, b = E.encode(p), E.encode(p, perm)
        self.assertEqual(a["label"], b["label"])
        self.assertTrue((b["heads"] == perm[a["heads"]]).all())


class TestModels(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(0)
        rng = random.Random(4)
        self.encs = [E.encode(G.generate(d, rng)) for d in (3, 4, 5, 6)]
        self.bt = train.tensors(E.batch(self.encs))

    def test_same_size(self):
        b, f, e = core.Backbone(), core.OnePass(), core.Explicit()
        self.assertEqual(core.parameter_count(b), core.parameter_count(f))
        self.assertLess(abs(core.parameter_count(e) / core.parameter_count(b) - 1), 0.005)

    def test_fact_order_does_not_matter(self):
        m = core.Backbone().eval()
        bt = self.bt
        n_facts = self.encs[0]["n_tokens"] - 3
        perm = torch.cat([torch.randperm(n_facts), torch.arange(n_facts, bt["heads"].shape[1])])
        def run(order):
            b = {k: v[:, order] for k, v in bt.items() if k in ("heads", "tails", "kinds", "mask", "reach")}
            b["graph"] = bt["graph"][:, order][:, :, order]
            x = m.embed(b["heads"], b["tails"], b["kinds"])
            y, z = m.initial(x.shape[0], x.shape[1])
            rl = m.supervision_step(x, y, z, core.context(b), bt["cand"])[2]
            return torch.gather(rl, 1, bt["cand"])
        a = run(torch.arange(bt["heads"].shape[1]))
        b = run(perm)
        self.assertTrue(torch.allclose(a, b, atol=1e-5))

    def test_gradient_only_through_last_cycle(self):
        m = core.Backbone(n=2, T=3)
        bt = self.bt
        x = m.embed(bt["heads"], bt["tails"], bt["kinds"])
        y, z = m.initial(x.shape[0], x.shape[1])
        calls = {"grad": 0, "nograd": 0}
        orig = m.core.forward
        def counting(*a, **k):
            calls["grad" if torch.is_grad_enabled() else "nograd"] += 1
            return orig(*a, **k)
        m.core.forward = counting
        m.supervision_step(x, y, z, core.context(bt), bt["cand"])
        self.assertEqual(calls, {"grad": 3, "nograd": 6})
        self.assertEqual(m.applications_per_step(), 9)

    def test_flop_count(self):
        L, d, i, h = 10, 8, 16, 2
        per = (2*(2*L*d) + 2*(2*d*d) + d) + (2*d*2*i + 4*i + 2*i*d) + 2*(4*d + d)
        self.assertEqual(flops.per_token_layer(L, d, i, h), per)
        self.assertEqual(flops.application(L, d, i, h, 2), 2 * L * per + L * d)
        a = flops.application(L, d, i, h, 2)
        self.assertEqual(flops.backbone_training_step(L, d, i, h, 2, n=3, T=2), 8 * a + 8 * a)

    def test_the_graph_mixer_is_the_only_one(self):
        with self.assertRaises(ValueError):
            core.Backbone(mixer="attention")
        with self.assertRaises(ValueError):
            flops.per_token_layer(10, 8, 16, 2, "attention")

    def test_explicit_decoding_respects_caps(self):
        m = core.Explicit().eval()
        out = train.eval_explicit(m, self.encs, caps=(2, 5))
        for c in (2, 5):
            self.assertTrue(all(1 <= s <= c for s in out["steps"][c]))
            self.assertEqual(len(out["pred"][c]), len(self.encs))
        small = train.eval_explicit(m, self.encs, caps=(2,))
        self.assertEqual(small["pred"][2], out["pred"][2])


class TestTraining(unittest.TestCase):
    def test_onepass_training_repeats_exactly(self):
        def once():
            train.setup_torch(3)
            m = core.OnePass()
            train.train_onepass(m, train.Stream(5), budget=3e9, batch_size=8)
            return b"".join(p.detach().numpy().tobytes() for p in m.parameters())
        self.assertEqual(once(), once())

    def test_backbone_and_explicit_train(self):
        train.setup_torch(1)
        r = train.train_backbone(core.Backbone(), train.Stream(2), budget=2e10, n_sup=2, batch_size=8,
                                 log_every=1)
        self.assertGreater(r["optimizer_steps"], 0)
        self.assertTrue(all(np.isfinite(x["loss"]) for x in r["log"]))
        r = train.train_explicit(core.Explicit(), train.Stream(2), budget=3e9, batch_size=8,
                                 log_every=1)
        self.assertTrue(all(np.isfinite(x["loss"]) for x in r["log"]))


class TestStats(unittest.TestCase):
    def test_horizon(self):
        acc = {3: 0.9, 4: 0.8, 5: 0.74, 6: 0.95}
        self.assertEqual(stats.horizon(acc), 4)
        self.assertEqual(stats.horizon({3: 0.6, 4: 0.9}), 2)
        self.assertEqual(stats.horizon({d: 1.0 for d in range(3, 13)}), 12)

    def test_mcnemar(self):
        r = stats.mcnemar_items([1, 1, 1, 0, 1], [0, 0, 1, 0, 1])
        self.assertEqual((r["gained"], r["lost"]), (2, 0))
        self.assertAlmostEqual(r["p"], 0.5)


if __name__ == "__main__":
    unittest.main()
