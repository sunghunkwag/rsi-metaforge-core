import json
import unittest
from pathlib import Path

import numpy as np

from rsi6.experiments import annual_momentum as study
from rsi6.kernel.ledger import digest
from rsi6.learner import momentum_session as session


class AnnualStream(unittest.TestCase):
    def test_short_rows_use_the_same_lag_objective(self):
        rows = np.random.default_rng(42).normal(size=(6, 60))
        old = study.study.Curve(rows)
        new = study.HistoryCurve(rows)
        theta = np.linspace(.1, 1., 5)
        self.assertAlmostEqual(old.loss(theta, "project"), new.loss(theta, "project"), places=14)
        short = study.HistoryCurve(rows[:, -36:])
        self.assertTrue(np.isfinite(short.loss(theta, "project")))
        for invalid in (rows[:, :12], np.zeros((2, 36)), [[np.nan] * 36]):
            self.assertRaises(ValueError, study.HistoryCurve, invalid)

    def test_selection_rejects_duplicate_content_and_short_rows(self):
        history = {str(i): list(range(i, i+36)) for i in range(10)}
        history.update(omit=history["0"], constant=[1]*36, short=[1]*35, copy=history["2"])
        blocks = study.select(history, {"omit"}, [[91] + history["1"] + [92]], size=2, count=1)
        rows = [tuple(history[k]) for panel in blocks.values() for batch in panel for k in batch]
        self.assertEqual(len(rows), 8)
        self.assertEqual(set(rows), {tuple(history[str(i)]) for i in range(2, 10)})
        self.assertRaises(ValueError, study.select, history, set(), set(), size=3, count=1)

    def data(self):
        folder = Path(__file__).resolve().parents[1] / "results/momentum_transfer"
        rng = np.random.default_rng(3)
        annual = {str(i): rng.normal(size=36) for i in range(16)}
        meta = dict(ids=study.select(annual, set(), set(), size=2, count=2))
        parents = {p: study.read(folder / f"session_{p}.json") for p in study.PANELS}
        guards = {p: session.Batch(tuple(r["retention"]), study.HistoryCurve(rng.normal(size=(5, 60))).loss)
                  for p, r in parents.items()}
        return annual, parents, guards, meta

    def test_resume_matches_and_detects_rewritten_decision(self):
        data = self.data()
        first = study.run(data, 25)
        saved = json.dumps(first, allow_nan=False)
        resumed = study.run(data, 26, json.loads(saved))
        self.assertEqual(resumed["sessions"], study.run(data, 26)["sessions"])
        self.assertEqual(json.dumps(first), saved)
        self.assertRaises(ValueError, study.run, data, 25, first)
        first = json.loads(saved)
        first["logs"]["A"][0]["decision"]["training"] = ["wrong"]
        first["digest"] = digest({k: v for k, v in first.items() if k != "digest"})
        with self.assertRaisesRegex(ValueError, "source block"):
            study.run(data, 26, first)

    def test_archived_annual_chain_without_external_data(self):
        folder = Path(__file__).resolve().parents[1] / "results"
        first, final = [study.read(folder / f"annual_momentum/g{g}.json") for g in (28, 32)]
        parents = {p: study.read(folder / f"momentum_transfer/session_{p}.json") for p in study.PANELS}
        meta = first["source"]
        self.assertEqual(digest(meta), study.SOURCE)
        study.resume(first, meta, parents)
        sessions, logs = study.resume(final, meta, parents)
        seen = set()
        for p in study.PANELS:
            self.assertEqual(first["logs"][p], logs[p][:4])
            self.assertEqual(sessions[p]["generation"], 32)
            self.assertEqual(len(sessions[p]["consumed"]), 4160)
            self.assertEqual(sum(row["decision"]["accepted"] for row in logs[p]), 3)
            seen.update(sessions[p]["consumed"])
        self.assertEqual(len(seen), 8320)
