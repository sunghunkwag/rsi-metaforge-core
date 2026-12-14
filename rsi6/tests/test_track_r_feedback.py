"""A complete, isolated Track R generation can supply the next proposal worker."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rsi6.improver import archive, check, feedback, screen_audit, surface
from rsi6.tests.test_improver import B0, I0
from rsi6.tests.test_screen_audit import checked


class Feedback(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.path = self.folder / "archive.jsonl"
        self.root = self.folder / "versions"
        self.plan = self.folder / "track-r-mg1.json"
        self.book = archive.open_archive(self.path)
        for kind, h in (("B", B0), ("I", I0)):
            src = surface.read(kind, h)
            surface.store(kind, src, self.root)
            archive.add_version(self.book, kind, h, None, "seed", surface.genome(src))
        archive.add_screen(self.book, B0, "baseline", 1, 160, 252, 1., 8)

    def wave(self):
        # Synthetic outcomes exercise the full boundary without reading a new panel.
        first = feedback.meta.propose(I0, 1, 1, "track-r-mg1", archive_path=self.path,
                                      versions_root=self.root, runs_dir=self.folder)
        for i, h in enumerate(first["made"]):
            run = check.load(str(screen_audit.BASELINE))
            run["builder"] = h
            test = run["test"]
            if i == 0:
                missing = [r for r in test["rows"] if not r["proved"]][:9]
                for r in missing:
                    r.update(proved=True, units=1)
                    test["proofs"][r["label"]] = ["fixture"]
                test.update(proved=169, units=sum(r["units"] for r in test["rows"]))
            (self.folder / f"screen_{i}.json").write_text(json.dumps(run))
        return first["made"]

    def read(self, record=True, run=81):
        return feedback.accept(self.folder, self.plan, 1, run, record=record, path=self.path)

    def test_winner_trains_next_worker_and_losers_stay_in_archive(self):
        hashes = self.wave()
        before = self.path.read_bytes()
        with patch.object(check, "check", side_effect=checked):
            self.assertEqual(self.read(False)["needs_development_check"], hashes[:1])
            self.assertEqual(before, self.path.read_bytes())
            result = self.read()
            self.assertEqual(result["all_candidates"], result["internal_only"])
            self.assertEqual(result["internal_only"]["best"], 169)
            self.assertEqual(result["progress"][0]["internal_wins"], 1)
            self.assertEqual(result["progress"][0]["proposals"], 12)
            self.assertEqual(self.read()["archive_head"], result["archive_head"])
            with self.assertRaisesRegex(ValueError, "different result"):
                self.read(run=82)
        n = feedback.propose_next(I0, path=self.path, root=self.root, runs_dir=self.folder)
        self.assertEqual(n["previous_head"], result["archive_head"])
        self.assertEqual(n["incumbent"], hashes[0])
        self.assertEqual(n["edit_events"], 1)
        self.assertTrue(n["made"])
        self.assertEqual(n["generation"], 2)
        with self.assertRaisesRegex(ValueError, "incomplete generation"):
            feedback.propose_next(I0, path=self.path, root=self.root, runs_dir=self.folder)

    def test_refuse_partial_duplicate_or_invalid_batch_before_append(self):
        self.wave()
        before = self.path.read_bytes()
        with patch.object(check, "check", return_value={}) as checker:
            f = self.folder / "screen_0.json"
            saved = f.rename(self.folder / "partial.json")
            with self.assertRaisesRegex(ValueError, "exactly one"):
                self.read()
            f.write_bytes((self.folder / "screen_1.json").read_bytes())
            with self.assertRaisesRegex(ValueError, "exactly one"):
                self.read()
            checker.assert_not_called()
            f.write_bytes(saved.read_bytes())
        with patch.object(check, "check", side_effect=ValueError("unverified")):
            with self.assertRaisesRegex(ValueError, "unverified"):
                self.read()
        self.assertEqual(self.path.read_bytes(), before)

    def test_six_misses_stop_the_next_proposal(self):
        for g in range(1, 7):
            archive.add_version(self.book, "B", str(g), B0, "lm", {}, meta_generation=g)
            archive.add_screen(self.book, str(g), f"mg{g}", g, 168, 252, 1., 8, parent_proved=160)
        summary = feedback.generation_summary(archive.view(self.book))
        self.assertEqual(summary[-1]["stalled"], 6)
        self.assertEqual(summary[-1]["internal"], 0)
        with self.assertRaisesRegex(ValueError, "six consecutive"):
            feedback.propose_next(I0, path=self.path, root=self.root, runs_dir=self.folder)


if __name__ == "__main__":
    unittest.main()
