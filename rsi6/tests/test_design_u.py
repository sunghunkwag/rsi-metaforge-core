"""Design u (design x with a memory of what its own proofs used): the second instances, the memory, the walk.

    python -m rsi6.tests.test_design_u      (fetches set.mm by hash on first use)
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

from rsi6.experiments import dev_proof_m as M
from rsi6.experiments import dev_proof_u as W
from rsi6.learner import design_u as U
from rsi6.learner import design_x, typed
from rsi6.tests.test_design_m import RUNS, untimed, world


def bare(state: dict) -> dict:
    out = untimed(state)
    out.pop("kit", None)
    return out


class DesignU(unittest.TestCase):
    def test_the_registered_instances_are_untouched(self):
        self.assertNotIn("used", design_x.CAND)
        self.assertNotIn("used", design_x.SIZE)
        self.assertEqual(len(design_x.grammar()), 95)
        self.assertEqual(len(U.X.grammar()), 110)
        self.assertIsNot(U.X, design_x)
        self.assertIsNot(U.T.TypedXProver, typed.TypedXProver)
        self.assertIs(sys.modules["rsi6.learner.design_x"], design_x)
        self.assertIs(sys.modules["rsi6.learner.typed"], typed)
        self.assertEqual([U.level(c) for c in (0, 1, 2, 3, 4, 7, 8, 15, 16, 31, 32, 1000)], [0, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6])

    def test_with_design_x_the_walk_is_design_m_s(self):
        w = world(True)
        for mode in ("chain", "control"):
            self.assertEqual(bare(W.walk(w, W.KitX(), W.fresh(W.KitX(), mode, 12, 3000.0, 1), workers=2)),
                             bare(M.walk(w, M.fresh(mode, 12, 3000.0, 1), workers=2)), mode)

    def test_with_nothing_in_memory_the_search_is_design_x_s(self):
        w = world(False)
        with open(os.path.join(RUNS, "dev-proof-p-test-M3-20000.json")) as f:
            recorded = {r["label"]: r for r in json.load(f)["rows"]}
        with open(os.path.join(RUNS, "dev-proof-p-chain.json")) as f:
            m3 = U.UModel.from_state(json.load(f)["generations"]["M3"]["model_state"])
        sample = w.theorems[1][:6] + w.theorems[1][200:204] + w.theorems[2][:4] + w.theorems[2][60:64]
        for x in W.attempts(w, W.KitU(), sample, m3, 20000.0, workers=2):
            self.assertEqual((x["proved"], x["units"]), (recorded[x["label"]]["proved"], recorded[x["label"]]["units"]), x["label"])
            for codes, _ in x["events"]:
                self.assertFalse(any(codes["used"]), "nothing is in memory")

    def test_the_memory_and_a_cut_walk(self):
        w, kit = world(True), W.KitU()
        whole = W.walk(w, kit, W.fresh(kit, "chain", 12, 3000.0, 1), workers=2)
        self.assertEqual(whole["model_state"]["usage"], dict(sorted(U.usage(w.db, whole["proofs"]).items())))
        self.assertGreater(max(whole["model_state"]["usage"].values()), 3)
        for label, proof in whole["proofs"].items():
            self.assertTrue(w.db.verify(label, proof))
        first_block = w.theorems[0][:12]
        seen = [c["used"] for l in whole["events"] for c, _ in whole["events"][l]]
        self.assertTrue(all(not any(c["used"]) for l in first_block if l in whole["events"]
                            and whole["first"][l]["proved"] for c, _ in whole["events"][l]),
                        "a proof of the first block was found with nothing in memory")
        self.assertTrue(any(any(u) for u in seen), "no event ever saw a statement that had been used")
        self.assertEqual(untimed(W.walk(w, kit, W.fresh(kit, "chain", 12, 3000.0, 1), workers=1)), untimed(whole))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "state.json.gz")
            W.walk(w, kit, W.fresh(kit, "chain", 12, 3000.0, 1), workers=2, save=lambda st: M.save_state(path, st), stop_after=4)
            self.assertEqual(untimed(W.walk(w, kit, M.load_state(path), workers=2)), untimed(whole))
        ctl = W.walk(w, kit, W.fresh(kit, "control", 12, 3000.0, 1), workers=2)
        self.assertTrue(any(any(c["used"]) for l in ctl["events"] for c, _ in ctl["events"][l]),
                        "the control's record never saw its memory")
        W._JOB = (w, W.KitX(), design_x.XModel(), 2 * 3000.0)       # its own attempts are a search with nothing learned
        try:
            for label in (w.theorems[0] + w.theorems[1])[:20]:
                self.assertEqual(W._attempt(label)["proof"], ctl["proofs"].get(label))
        finally:
            W._JOB = None


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
