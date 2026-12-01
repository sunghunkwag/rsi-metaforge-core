"""Further generations of design x's chain: taking the chain up from a stored model, the log of attempts, a resumed run.

    python -m rsi6.tests.test_generations      (fetches set.mm by hash on first use)

The checks run the bank of ``dev_proof_p`` on the first statements of the train part with a small allowance: a
generation with nothing learned, then the generation after it four ways (as the loop of ``dev_proof_p`` makes it; from
the stored state of the model; with its attempts logged; resumed from half of that log). All four must give the same
record, the same events and the same next model.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

from rsi6.experiments import dev_proof_g as G
from rsi6.experiments import dev_proof_p as P
from rsi6.learner.design_x import XModel, make
from rsi6.tests.test_typed import database

STATEMENTS = 70          # of the train part
ALLOWANCE, FIRST = 6000.0, 3000.0
TIMED = ("seconds", "cpu_seconds", "attempts", "attempts_from_log", "cpu_seconds_of_logged_attempts",
         "improver_seconds")


def small():
    db, r = database()
    lo = r["dev"][0]
    return db, dict(r, section_starts=[lo, lo + STATEMENTS, lo + STATEMENTS + 1])


def same(rec: dict) -> dict:
    return {k: v for k, v in rec.items() if k not in TIMED}


def plain(events) -> list:
    return [[G._plain(c), int(k), t] for c, k, t in events]


class Generations(unittest.TestCase):
    def test_a_stored_model_a_log_and_a_resumed_run_change_nothing(self):
        db, r = small()
        first = P.FIRST
        P.FIRST = FIRST
        try:
            # generation 1 and what it hands on, as dev_proof_p's loop does it
            guide = XModel()
            rec1, events1, _ = P.bank(db, r, guide, ALLOWANCE, FIRST)
            made1 = make(events1, start=guide.specs)
            self.assertGreater(rec1["proved"], 5)
            self.assertTrue(made1.specs, "the first generation made no model: the check would check nothing")
            guide = XModel.from_state(made1.state())
            rec2, events2, proofs2 = P.bank(db, r, guide, ALLOWANCE, FIRST)
            made2 = make(events2, start=guide.specs)
            self.assertNotEqual([x["proved"] for x in rec1["rows"]], [x["proved"] for x in rec2["rows"]],
                                "the model changed nothing: the check would check nothing")

            # the same generation from the state as a record stores it, with its attempts logged
            stored = json.loads(json.dumps(made1.state()))
            with tempfile.TemporaryDirectory() as tmp:
                log = os.path.join(tmp, "M2.jsonl.gz")
                rec3, proofs3, made3 = G.generation(db, r, XModel.from_state(stored), ALLOWANCE, log)
                self.assertEqual(same(rec3), dict(same(rec2), model_state=made2.state()))
                self.assertEqual(proofs3, proofs2)
                rows = G.read_log(log)
                self.assertEqual(len(rows), rec3["attempts"])
                self.assertEqual(rec3["attempts_from_log"], 0)
                self.assertEqual([[c, k, x["label"]] for x in rows for c, k in x["events"]], plain(events2))

                # a run that was cut: half of the log, and a log cut in the middle of a row
                half = len(rows) // 2
                with open(log, "rb") as f:
                    raw = f.read()
                cut = os.path.join(tmp, "cut.jsonl.gz")
                with open(cut, "wb") as f:
                    f.write(raw[:len(raw) * 2 // 3])
                held = G.read_log(cut)
                self.assertTrue(0 < len(held) < len(rows))
                self.assertEqual(held, rows[:len(held)])
                for resume in (rows[:half], held):
                    again = os.path.join(tmp, f"again{len(resume)}.jsonl.gz")
                    rec4, proofs4, made4 = G.generation(db, r, XModel.from_state(stored), ALLOWANCE, again, resume)
                    self.assertEqual(rec4["attempts_from_log"], len(resume))
                    self.assertEqual(same(rec4), same(rec3))
                    self.assertEqual(proofs4, proofs2)
                    self.assertEqual(made4.state(), made2.state())
                    self.assertEqual(G.read_log(again), rows[:len(resume)] + G.read_log(again)[len(resume):])
                    self.assertEqual([{k: v for k, v in x.items() if k != "cpu"} for x in G.read_log(again)],
                                     [{k: v for k, v in x.items() if k != "cpu"} for x in rows])

                # a log of another run is refused
                wrong = [dict(rows[0], units=rows[0]["units"] + 1)]
                with self.assertRaises(SystemExit):
                    G.generation(db, r, XModel.from_state(stored), ALLOWANCE, None, wrong)
            self.assertIs(P.Attempts.__name__ == "Attempts", True, "the plain attempts were not put back")
        finally:
            P.FIRST = first


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
