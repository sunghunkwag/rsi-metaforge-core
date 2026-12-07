"""The second, independently written Metamath checker (rsi6/experiments/independent_check.py).

    python -m rsi6.tests.test_independent_check      (fetches set.mm by hash on first use)

It must accept every proof of set.mm, refuse altered proofs and proofs that break a
disjoint-variable condition, and accept every committed proof of the registered tests and of the
generation chains, with the counts of the registered readings.
"""
import json
import os
import random
import sys
import unittest

from rsi6 import fetch
from rsi6.experiments import independent_check as ic

DB = None


def setUpModule():
    global DB
    if not os.path.exists(ic.SETMM):
        fetch.fetch("setmm", quiet=True)
    DB = ic.Database(ic.SETMM)


class TestTheCheckerItself(unittest.TestCase):
    def test_every_proof_of_set_mm_is_accepted(self):
        r = DB.self_check()
        self.assertEqual(r["refused"], [])
        self.assertGreater(r["verified"], 48000)

    def test_altered_proofs_are_refused(self):
        r = DB.mutants(count=300, seed=7)
        self.assertEqual(r["accepted"], [])

    def test_a_missing_disjoint_variable_condition_is_refused(self):
        rng = random.Random(3)
        needing = [x for x in DB.order[:20000] if DB.asr[x]["kind"] == "$p" and DB.asr[x]["act_d"]]
        refused = 0
        for label in rng.sample(needing, 200):
            thm = DB.asr[label]
            saved = thm["act_d"]
            thm["act_d"] = frozenset()
            try:
                DB.verify(label)
            except ic.Refused:
                refused += 1
            finally:
                thm["act_d"] = saved
        self.assertGreater(refused, 150)            # most theorems in scope of a $d need it

    def test_a_proof_of_another_statement_is_refused(self):
        with self.assertRaises(ic.Refused):
            DB.verify("a1i", DB.asr["mpd"]["proof"])
        with self.assertRaises(ic.Refused):
            DB.verify("a1i", ["wph", "?"])


class TestTheCommittedProofs(unittest.TestCase):
    def test_every_committed_proof_is_accepted(self):
        report = ic.check_files(DB, ic.committed_proof_files())
        refused = {k: v["refused"][:3] for k, v in report.items() if v["refused"]}
        self.assertEqual(refused, {})
        self.assertEqual(sum(v["proofs"] for v in report.values()),
                         12095 + 36 + 75 + 124 + 152 + 184 + 195 + 159 + 36)

    def test_counts_equal_the_registered_readings(self):
        counts = {}
        for folder in ic.REGISTERED:
            for path in sorted(os.listdir(os.path.join(ic.RESULTS, folder, "outputs"))):
                with open(os.path.join(ic.RESULTS, folder, "outputs", path)) as handle:
                    out = json.load(handle)
                key = (out["test"], str(int(out["budget"])))
                counts[key] = counts.get(key, 0) + len(out["proofs"])
        for folder in ic.REGISTERED:
            with open(os.path.join(ic.RESULTS, folder, "reading.json")) as handle:
                reading = json.load(handle)
            for budget, part in reading["budgets"].items():
                for test, proved in part["proved"].items():
                    if (test, budget) in counts:                     # TQ6 is T1's test (rule "same_model")
                        self.assertEqual(counts[(test, budget)], proved, (folder, test, budget))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
