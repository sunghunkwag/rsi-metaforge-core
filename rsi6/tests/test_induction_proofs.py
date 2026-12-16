"""Exercise the proof adapter on a tiny independent library without downloads."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import induction_proofs as adapter
from rsi6.learner.prover import Library
from rsi6.learner.typed import TEntry


TEXT = """
$c wff |- ( ) -> $.
$v p q $.
wp $f wff p $.
wq $f wff q $.
imp $a wff ( p -> q ) $.
base-id $a |- ( p -> p ) $.
second-id $a |- ( q -> q ) $.
outside-pool $a |- ( p -> p ) $.
target-p $p |- ( p -> p ) $= wp base-id $.
target-q $p |- ( q -> q ) $= wq second-id $.
"""


def toy():
    db = adapter.stage.Database.read(TEXT)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "toy.mm"
        path.write_text(TEXT, encoding="utf-8")
        checker = adapter.independent_check.Database(path)
    lib = Library()
    for label in ("base-id", "second-id"):
        lib.add(TEntry(db, label))
    interps = adapter._invent(db, lib).interps
    return db, checker, lib, interps, {}, {"probe_labels": ["target-p", "target-q"]}


class TestProofAdapter(unittest.TestCase):
    def test_costs_ignore_candidate_names_and_reject_invalid_predictions(self):
        codes = {k: np.arange(3) for k in adapter.design.CAND}
        codes.update({k: 1 for k in adapter.design.GOAL}, name="not available to the learner")
        x = adapter.matrix(codes, 3)
        self.assertEqual(x.shape, (3, 14))
        np.testing.assert_equal(x[:, -1], np.ones(3))
        uniform = adapter.Guide(lambda x: np.zeros(len(x)))
        np.testing.assert_allclose(uniform.costs(codes, None, 3), np.log2(3))
        for invalid in ([1, 0], [1, 1, np.nan], [1, 1, -1], [1, 0, 1.1]):
            with self.assertRaises(ValueError):
                adapter.Guide(lambda x: invalid).costs(codes, None, 3)

    def test_search_uses_predictor_without_extending_the_library(self):
        world = toy()
        labels = world[-1]["probe_labels"]
        with patch.object(adapter, "_world", return_value=world):
            a = adapter.prove(lambda x: [1., 0.], labels, 8)
            b = adapter.prove(lambda x: [0., 1.], labels[::-1], 8)
            repeat = adapter.prove(lambda x: [1., 0.], labels[::-1], 8)
        self.assertEqual(a, repeat)
        self.assertEqual(set(world[2].entries), {"base-id", "second-id"})
        for label in labels:
            self.assertNotEqual(a[label]["proof"], b[label]["proof"])
            for result in (a[label], b[label]):
                self.assertLessEqual(result["units"], 8)
                for checker in world[:2]:
                    self.assertTrue(checker.verify(label, result["proof"]))

    def test_scope_and_independent_checker_are_mandatory(self):
        world = toy()
        db, checker, lib = world[:3]
        with self.assertRaisesRegex(ValueError, "outside"):
            adapter._verify(db, checker, lib, "target-p", ["wp", "outside-pool"])
        with patch.object(adapter, "_world", return_value=world):
            for labels, budget in ((["base-id"], 4), (["target-p"] * 2, 5), (["target-p"], 0)):
                with self.assertRaises(ValueError):
                    adapter.prove(lambda x: [0., 0.], labels, budget)
            with patch.object(checker, "verify", return_value=False):
                with self.assertRaisesRegex(ValueError, "unverified"):
                    adapter.prove(lambda x: [1., 0.], ["target-p"], 4)
