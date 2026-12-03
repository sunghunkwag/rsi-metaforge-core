"""Amendment 8's driver: its search is amendment 7's, and its reading is the plan's.

    python -m rsi6.tests.test_registered_8      (fetches set.mm by hash on first use)

The search is checked against the record: M3, frozen, on theorems of both halves of the registered test, must give
the rows amendment 7's outputs hold for T3 (the same theorems proved, the same units, the same refusals).
"""
from __future__ import annotations

import json
import os
import sys
import unittest

from rsi6 import fetch
from rsi6.experiments import test_proof_registered as R7
from rsi6.experiments import test_proof_registered_8 as R8
from rsi6.learner.design_x import XModel
from rsi6.tests.test_proof import SETMM


class Registered8(unittest.TestCase):
    def test_the_search_is_amendment_7_s(self):
        if not os.path.exists(SETMM):
            fetch.fetch("setmm", quiet=True)
        db, spans = R7.database()
        targets = R7.test_theorems(db, spans)
        self.assertEqual(len(targets), 1178)
        m3 = XModel.from_state(R7.model_state("T3"))
        for part, pick in ((0, slice(0, 10)), (0, slice(300, 304)), (1, slice(0, 4)), (1, slice(400, 404))):
            with open(os.path.join(R8.OUTPUTS_7, f"T3-20000-{part}.json")) as f:
                recorded = json.load(f)["rows"][pick]
            sample = R7.part_of(targets, part)[pick]
            self.assertEqual([x["label"] for x in recorded], sample)
            rows, proofs = R8.search(db, m3, 20000.0, sample)
            self.assertEqual(rows, recorded)
            for label, proof in proofs.items():
                self.assertTrue(db.verify(label, proof))

    def test_the_reading_is_the_plan_s(self):
        n = 1178                                   # 1% is 12
        base = set(range(700))

        def got(t4, t5, t6, tq6, tr):
            sets = {"T3": base, "T4": t4, "T5": t5, "T6": t6, "TQ6": tq6, "TR": tr}
            return {(t, b): s for t, s in sets.items() for b in R8.BUDGETS}

        up = lambda k: set(range(700 + k))
        r = R8.reading(got(up(5), up(9), up(12), set(range(600)), up(0)), n)
        self.assertEqual(r["needed"], 12)
        self.assertTrue(r["extension_holds"])
        self.assertEqual(r["budgets"]["20000"]["T6_vs_T3"], {"difference": 12, "gained": 12, "lost": 0})
        r = R8.reading(got(up(5), up(4), up(12), set(range(600)), up(0)), n)          # the fifth below the fourth
        self.assertFalse(r["a_holds"])
        self.assertFalse(r["extension_holds"])
        self.assertTrue(r["b_holds"] and r["c_holds"] and r["d_holds"])
        r = R8.reading(got(up(5), up(9), up(11), set(range(600)), up(0)), n)          # eleven above the third
        self.assertFalse(r["b_holds"])
        r = R8.reading(got(up(5), up(9), up(12), set(range(600)), up(5)), n)          # seven above the control R
        self.assertFalse(r["d_holds"])
        self.assertTrue(r["c_holds"])
        swapped = set(range(20, 732))                                                 # twelve more, but 20 lost and 32 gained
        r = R8.reading(got(up(5), up(9), swapped, set(range(600)), up(0)), n)
        self.assertEqual(r["budgets"]["100000"]["T6_vs_T3"], {"difference": 12, "gained": 32, "lost": 20})
        self.assertTrue(r["b_holds"])

    def test_the_code_of_the_search_is_what_amendment_7_registered(self):
        with open(R7.AMENDMENT) as f:
            seven = json.load(f)["registered"]["code"]
        for path, sha in seven.items():
            self.assertEqual(R8._sha(os.path.join(R8.ROOT, path)), sha, path)
        self.assertEqual(set(R8.CODE) - set(seven), {"rsi6/experiments/test_proof_registered_8.py"})


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
