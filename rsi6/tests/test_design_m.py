"""Design m (a train part that moves on): the walk, its workers, a walk that was cut, and what its attempts are.

    python -m rsi6.tests.test_design_m      (fetches set.mm by hash on first use)
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

from rsi6 import fetch
from rsi6.experiments import dev_proof_m as M
from rsi6.learner.design_x import XModel
from rsi6.tests.test_proof import SETMM

RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs")
_WORLD = {}


def world(small: bool):
    if not os.path.exists(SETMM):
        fetch.fetch("setmm", quiet=True)
    if small not in _WORLD:
        w = M.World()
        if small:
            lo = w.sections[0][1][0]
            w = M.World(sections=[("first", (lo, lo + 45)), ("second", (lo + 45, lo + 90))])
        _WORLD[small] = w
    return _WORLD[small]


def untimed(state: dict) -> dict:
    out = json.loads(json.dumps(state))
    for row in out["passes"]:
        for k in ("seconds", "cpu_seconds", "improver_seconds"):
            row.pop(k, None)
    return out


class DesignM(unittest.TestCase):
    def test_workers_and_a_cut_walk_change_nothing(self):
        w = world(True)
        whole = M.walk(w, M.fresh("chain", 12, 3000.0, 1), workers=1)
        self.assertEqual(whole["cursor"][0], 2)
        self.assertGreater(len(whole["proofs"]), 8)
        self.assertTrue(whole["model_state"]["specs"], "nothing was learned: the check would check nothing")
        first = [whole["first"][l]["proved"] for l in w.theorems[0] + w.theorems[1]]
        self.assertEqual(len(first), len(w.theorems[0]) + len(w.theorems[1]))
        self.assertGreater(len(whole["proofs"]), sum(first) - 1)
        for label, proof in whole["proofs"].items():
            self.assertTrue(w.db.verify(label, proof))
        self.assertEqual(untimed(M.walk(w, M.fresh("chain", 12, 3000.0, 1), workers=2)), untimed(whole))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "state.json.gz")
            cut = M.walk(w, M.fresh("chain", 12, 3000.0, 1), workers=2, save=lambda st: M.save_state(path, st), stop_after=3)
            self.assertLess(len(cut["passes"]), len(whole["passes"]))
            self.assertEqual(untimed(M.walk(w, M.load_state(path), workers=1)), untimed(whole))

    def test_the_control_learns_from_a_search_that_uses_nothing(self):
        w = world(True)
        st = M.walk(w, M.fresh("control", 12, 3000.0, 1), workers=2)
        self.assertEqual(st["cursor"][0], 2)
        self.assertTrue(all(p["phase"] == "first" for p in st["passes"]))
        M._JOB = (w, XModel(), 2 * 3000.0)
        try:
            for label in (w.theorems[0] + w.theorems[1])[:20]:
                self.assertEqual(M._attempt(label)["proof"], st["proofs"].get(label))
        finally:
            M._JOB = None

    def test_an_attempt_is_the_attempt_of_design_p_s_tests(self):
        """First sight with a model is what ``dev_proof_p test`` measures with that model: the same library, the same
        search. Checked on M3 and the recorded rows of its test at 20,000 units."""
        w = world(False)
        with open(os.path.join(RUNS, "dev-proof-p-test-M3-20000.json")) as f:
            recorded = {r["label"]: r for r in json.load(f)["rows"]}
        with open(os.path.join(RUNS, "dev-proof-p-chain.json")) as f:
            m3 = XModel.from_state(json.load(f)["generations"]["M3"]["model_state"])
        sample = w.theorems[1][:6] + w.theorems[1][200:204] + w.theorems[2][:4] + w.theorems[2][60:64]
        rows = M.attempts(w, sample, m3, 20000.0, workers=2)
        for x in rows:
            self.assertEqual((x["proved"], x["units"]), (recorded[x["label"]]["proved"], recorded[x["label"]]["units"]), x["label"])
        self.assertEqual([len(t) for t in w.theorems], [354, 379, 125, 157])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
