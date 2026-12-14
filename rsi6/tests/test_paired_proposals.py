"""Track R proposal replay tests. No proof or evaluation data required."""
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from rsi6.improver import archive, meta, paired_proposals as paired, surface
from rsi6.tests.test_improver import B0, I0


class TestPairedProposals(unittest.TestCase):
    def test_record_matches_the_archive_and_both_versions(self):
        folder = Path(__file__).resolve().parents[1] / "results" / "track_r" / "paired_proposals"
        record = json.loads((folder / "proposals.json").read_bytes())
        self.assertEqual(paired.verify(record), record["totals"])
        self.assertFalse(record["screened"])
        self.assertTrue(record["mutation"]["changed"])
        self.assertEqual(record["totals"]["parent_distinct"], 23)
        self.assertEqual(record["totals"]["child_distinct"], 22)
        self.assertEqual(record["totals"]["common"], 12)

    def test_only_the_declared_field_can_change(self):
        source = surface.read("I", I0)
        genome = surface.genome(source)
        edit = dict(field="ops.data", old=1.0, new=1.0)
        output = dict(genome=genome, edit=edit)
        self.assertEqual(source, paired.edited_source(source, output))
        edit["new"] = genome["ops"]["data"] = 2.0
        self.assertEqual(genome, surface.genome(paired.edited_source(source, output)))
        genome["children"] += 1
        with self.assertRaisesRegex(ValueError, "outside"):
            paired.edited_source(source, output)
        edit["old"] = 5.0
        with self.assertRaisesRegex(ValueError, "previous"):
            paired.edited_source(source, output)

    def test_same_set_different_order_and_repeats(self):
        row = paired.compare(["a", "a", "b"], ["b", "a", "c"])
        self.assertEqual(row["parent_slots"], 3)
        self.assertEqual(row["parent_distinct"], 2)
        self.assertEqual(row["common"], 2)
        self.assertEqual(row["child_only"], 1)
        self.assertFalse(paired.compare(["a", "b"], ["b", "a"])["identical_order"])

    def test_changed_replay_is_rejected(self):
        with patch.object(meta, "preview", side_effect=[dict(cpu_ns=2, children=[]),
                                                       dict(cpu_ns=1, children=[{}])]):
            with self.assertRaisesRegex(ValueError, "replay"):
                paired.arm({}, {})

    def test_real_workers_resume_the_frozen_prefix_without_publishing(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "book.jsonl"
            root = Path(folder) / "versions"
            book = archive.open_archive(path)
            for kind, h in (("B", B0), ("I", I0)):
                src = surface.read(kind, h)
                surface.store(kind, src, root)
                archive.add_version(book, kind, h, None, "seed", surface.genome(src))
            archive.add_screen(book, B0, "fixture", 1, 160, 252, 1., 8)
            archive.add_version(book, "B", "calibration", B0, "calibration", {})
            archive.add_screen(book, "calibration", "fixture", 1, 200, 252, 1., 8)
            head = book.head()
            archive.add_version(book, "B", "future", B0, "internal", {})
            archive.add_screen(book, "future", "fixture", 1, 210, 252, 1., 8)
            before = path.read_bytes()
            with self.assertRaisesRegex(ValueError, "unknown"):
                paired.snapshot(path, "missing")
            with self.assertRaisesRegex(ValueError, "distinct"):
                paired.rehearse(I0, 0, [1, 1], head, path=path, versions=root)
            out = paired.rehearse(I0, 7, [10, 20], head, path=path, versions=root)
            self.assertEqual(out["incumbent"], B0)
            self.assertEqual(out["eligible_parents"], 1)
            self.assertFalse(out["screened"])
            self.assertEqual(out["mutation"]["parent"], I0)
            self.assertEqual([p["seed"] for p in out["pairs"]], [10, 20])
            for p in out["pairs"]:
                self.assertEqual(p["parent"]["improver"], I0)
                self.assertEqual(p["child"]["improver"], out["mutation"]["successor"])
                for arm in ("parent", "child"):
                    self.assertEqual(p[arm]["parents"], [B0])
                    self.assertEqual(p[arm]["edit_events"], 0)
                    self.assertTrue(p[arm]["replay_identical"])
                    self.assertEqual(len(p[arm]["children"]), 12)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(len(list(root.rglob("*.py"))), 2)

    def test_ranked_worker_uses_the_incumbent_on_prior_winning_edits(self):
        # Exercise the populated path using the existing synthetic unit-test
        # convention. These records never enter a real archive.
        imp = surface.load("I", I0)
        base = dict(kind="B", hash=B0, genome=surface.genome(surface.read("B", B0)),
                    screen={"proved": 100}, depth=0)
        view = [base]
        rng = random.Random(42)
        for wave in range(8):
            for i, kid in enumerate(imp.propose(base, rng, n=4)):
                view.append(dict(kind="B", hash=f"dummy-{wave}-{i}", parent=B0, meta_generation=wave,
                                 features=kid["features"], genome=kid["genome"], depth=1,
                                 screen={"proved": 110 if not i else 90},
                                 gain=10 if not i else -10, beats_parent=not i))
        job = dict(improver=I0, incumbent=B0, seed=9, view=view)
        output = meta.preview(job)
        self.assertEqual(output["edit_events"], 8)
        self.assertIsNotNone(output["edit_model"])
        self.assertTrue(any(k["ranked"] for k in output["children"]))
        json.dumps(output, allow_nan=False)
