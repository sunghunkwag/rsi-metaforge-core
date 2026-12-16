"""A complete, isolated Track R generation can supply the next proposal worker."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rsi6.improver import archive, check, feedback, proposal_audit, retention, screen_audit, surface
from rsi6.tests.test_improver import B0, I0
from rsi6.tests.test_screen_audit import checked


class Retention(unittest.TestCase):
    def test_recovery_prior_sibling_and_shared_discovery(self):
        first = {"a": (B0, {1, 3}), "b": (B0, {1, 2, 4})}
        later = {"c": ("a", {1, 2, 4, 5}), "d": ("b", {1, 5})}
        rows = retention.summarize({1, 2}, [first, later])
        self.assertEqual(rows[1]["versions"]["c"], dict(
            parent="a", proved=4, retained=1, gained=3, lost=1, recovered=1,
            new_to_lineage=2, new_to_archive=1, never_lost_since_B0=1))
        self.assertEqual(rows[1]["versions"]["d"]["new_to_archive"], 1)
        self.assertEqual(rows[1]["new_cases"], 1)
        self.assertEqual(rows[1]["cumulative_coverage"], 5)
        self.assertEqual(rows, retention.summarize({1, 2}, [first, dict(reversed(list(later.items())))]))

    def test_reject_sibling_parent_and_duplicate_builder(self):
        wave = {"a": (B0, {1})}
        with self.assertRaises(ValueError):
            retention.summarize({1}, [dict(wave, b=("a", {1}))])
        with self.assertRaises(ValueError):
            retention.summarize({1}, [wave, wave])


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
            self.assertEqual(result["internal_only"], result["internal_lineage"])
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

    def test_internal_edit_with_external_ancestor(self):
        for origin in ("lm", "calibration"):
            parent = B0
            for i, edit in enumerate((origin, "internal", "internal")):
                h = f"{origin}{i}"
                archive.add_version(self.book, "B", h, parent, edit, {})
                parent = h
        self.assertEqual(feedback.internal_lineage(self.book.records), set())

    def test_evidence_counts_only_siblings_in_the_pinned_prefix(self):
        def add(h, gen, gain, feature):
            archive.add_version(self.book, "B", h, B0, "internal", {}, meta_generation=gen,
                                features={"field": feature})
            archive.add_screen(self.book, h, "example", 1, 160 + gain, 252, 1., 8, parent_proved=160)

        add("a", 1, 8, 1)
        add("b", 1, -1, 1)
        add("c", 2, 9, 2)
        add("d", 2, 9, 3)
        add("e", 3, 10, 4)
        batch = dict(improver=I0, incumbent="e", previous_head=self.book.head(), edit_events=1)
        add("f", 3, 12, 5)
        before = self.path.read_bytes()
        report = proposal_audit.evidence(batch, path=self.path)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual([g["eligible"] for g in report["groups"]], [False, True, False])
        self.assertEqual(report["groups_with_different_scores"], 1)
        self.assertEqual(report["totals"], dict(children=5, pairs=2, unequal_pairs=1,
                                                unequal_with_identical_features=1))
        with self.assertRaisesRegex(ValueError, "proposal worker"):
            proposal_audit.evidence(dict(batch, edit_events=2), path=self.path)
        with self.assertRaisesRegex(ValueError, "specific to I0"):
            proposal_audit.evidence(dict(batch, improver="another"), path=self.path)

    def test_replay_separates_tied_costs_from_no_ranker(self):
        self.wave()
        with patch.object(check, "check", side_effect=checked):
            self.read()
        result = feedback.propose_next(I0, path=self.path, root=self.root, runs_dir=self.folder)
        batch = dict(result, improver=I0)
        before = self.path.read_bytes()
        trace = proposal_audit.replay(batch, path=self.path, root=self.root)
        actual = trace["observed"]
        self.assertEqual(actual["edit_events"], 1)
        self.assertTrue(actual["ranked_slots"])
        self.assertEqual([p["parent"] for p in actual["costs"]], result["parents"])
        self.assertTrue(all(len(p["values"]) > 1 for p in actual["costs"]))
        self.assertEqual(actual["pools_with_distinct_costs"], 0)
        self.assertEqual(trace["without_edit_features"]["costs"], [])
        self.assertTrue(trace["identical_parents"])
        with self.assertRaisesRegex(ValueError, "replay differs"):
            proposal_audit.replay(dict(batch, made=[]), path=self.path, root=self.root)
        self.assertEqual(before, self.path.read_bytes())

    def test_retention_checks_raw_solve_sets_before_reporting(self):
        hashes = self.wave()
        with patch.object(check, "check", side_effect=checked):
            report = self.read()
        folder = self.folder / "mg01_fixture"
        raw = folder / "raw"
        raw.mkdir(parents=True)
        for item in self.folder.glob("screen_*.json"):
            (raw / item.name).write_bytes(item.read_bytes())
        report_file = folder / "screens.json"
        report_file.write_text(json.dumps(report))
        rows = retention.audit(1, path=self.path)
        self.assertEqual(rows[0]["new_cases"], 9)
        self.assertEqual(rows[0]["versions"][hashes[0]]["retained"], 160)
        report["versions"][hashes[0]]["gained"][0] = "wrong"
        report_file.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "does not match"):
            retention.audit(1, path=self.path)

    def test_lineage_reporting_does_not_change_screening(self):
        parent, child = "a" * 64, "b" * 64
        archive.add_version(self.book, "B", parent, B0, "lm", {}, meta_generation=0)
        archive.add_screen(self.book, parent, "prior", 1, 150, 252, 1., 8, parent_proved=160)
        archive.add_version(self.book, "B", child, parent, "internal", {}, meta_generation=1)
        self.plan.write_text(json.dumps(dict(jobs=[dict(module="rsi6.improver.run",
                                                       args=["screen", "--builder", child])])))
        run = check.load(str(screen_audit.BASELINE))
        run["builder"] = child
        (self.folder / "screen_0.json").write_text(json.dumps(run))
        with patch.object(check, "check", side_effect=checked):
            result = self.read()
        self.assertEqual(result["internal_only"]["wins"], 1)
        self.assertEqual(result["progress"][-1]["internal_wins"], 1)
        self.assertEqual(result["internal_lineage"], dict(proposals=0, wins=0, best=None, cpu_seconds=0))

    def test_reject_broken_or_cyclic_ancestry_before_archive_walk(self):
        archive.add_version(self.book, "B", "a", "b", "internal", {})
        with self.assertRaisesRegex(ValueError, "invalid archive ancestry"):
            self.read()
        archive.add_version(self.book, "B", "b", "a", "internal", {})
        with self.assertRaisesRegex(ValueError, "invalid archive ancestry"):
            self.read()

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
