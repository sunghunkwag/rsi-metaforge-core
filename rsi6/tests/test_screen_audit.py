"""Track R development screen accounting against the published B0 calibration."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rsi6.improver import archive, check, screen_audit as screen


def checked(paths):
    return {p: dict(proofs=len(check.proofs_in(check.load(p))), refused_kernel=[], refused_independent=[])
            for p in paths}


class ScreenAudit(unittest.TestCase):
    def test_registration_is_pinned(self):
        self.assertEqual(screen._registered_margin(screen.LEDGER), 8)
        row = json.loads(screen.LEDGER.read_bytes().splitlines()[9923])
        row["m"] -= 1
        fake = self.root / "tampered.jsonl"
        fake.write_text("{}\n" * 9923 + json.dumps(row))
        with self.assertRaisesRegex(ValueError, "registration"):
            screen._registered_margin(fake)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "archive.jsonl"
        self.book = archive.open_archive(self.path)
        self.run = check.load(str(screen.BASELINE))
        self.run["builder"] = "a" * 64
        self.test = self.run["test"]

    def save(self):
        path = self.root / (self.run["builder"] + ".json")
        path.write_text(json.dumps(self.run), encoding="utf-8")
        return path

    def test_full_batch_checked_once_and_strict_margin(self):
        a, b = "a" * 64, "b" * 64
        for h, parent in [(a, screen.B0), (b, a)]:
            archive.add_version(self.book, "B", h, parent, "internal", {})
        before = self.path.read_bytes()
        missing = [r for r in self.test["rows"] if not r["proved"]][:9]
        for i, row in enumerate(missing):
            row.update(proved=True, units=1)
            self.test["proofs"][row["label"]] = ["fixture"]
            self.test["proved"] += 1
            self.test["units"] = sum(r["units"] for r in self.test["rows"])
            if i == 7:
                first = self.save()
        self.run["builder"] = b
        second = self.save()
        with patch.object(check, "check", side_effect=checked) as checker:
            report = screen.audit([first, second], archive_path=self.path)
        checker.assert_called_once_with([str(screen.BASELINE), str(first), str(second)])
        self.assertEqual(self.path.read_bytes(), before)
        x, y = (report["versions"][h] for h in (a, b))
        self.assertFalse(x["beats_baseline"])
        self.assertTrue(y["beats_baseline"])
        self.assertFalse(y["beats_parent"])
        self.assertEqual(y["parent_proved"], 168)
        self.assertEqual(y["gained"], sorted(r["label"] for r in missing))
        self.assertEqual(y["lost"], [])
        self.assertEqual(report["proofs_checked"], 3 * (192 + 193 + 160) + 17)
        self.assertEqual(report["cpu_seconds"], 2 * self.run["cpu_seconds"])

    def test_invalid_certificate_or_incomplete_checker_coverage(self):
        path = self.save()
        for field in ("refused_kernel", "refused_independent", "proofs"):
            with self.subTest(field=field):
                results = checked([str(screen.BASELINE), str(path)])
                results[str(path)][field] = 0 if field == "proofs" else ["a bad certificate"]
                with patch.object(check, "check", return_value=results):
                    with self.assertRaisesRegex(ValueError, "verification failed"):
                        screen.audit([path])

    def test_missing_or_empty_witness(self):
        for block in [self.test, *self.run["generations"]]:
            proofs = block["proofs"]
            key = next(iter(proofs))
            saved = proofs.pop(key)
            with self.assertRaisesRegex(ValueError, "disagree"):
                screen.audit([self.save()])
            proofs[key] = []
            with self.assertRaisesRegex(ValueError, "empty"):
                screen.audit([self.save()])
            proofs[key] = saved

    def test_wrong_protocol_labels_or_budget(self):
        self.run["test_units"] = 10_000
        with self.assertRaisesRegex(ValueError, "protocol"):
            screen.audit([self.save()])
        self.run["test_units"] = 20_000
        self.test["rows"].reverse()
        with self.assertRaisesRegex(ValueError, "labels differ"):
            screen.audit([self.save()])
        row = next(r for r in self.test["rows"] if r["proved"])
        self.test["units"] += 20_001 - row["units"]
        row["units"] = 20_001
        with self.assertRaisesRegex(ValueError, "budget exceeded"):
            screen.audit([self.save()])

    def test_training_cannot_include_a_test_theorem(self):
        failed = next(r for r in self.run["generations"][0]["rows"] if not r["proved"])
        failed["label"] = self.test["rows"][0]["label"]
        with patch.object(check, "check", side_effect=checked):
            with self.assertRaisesRegex(ValueError, "overlap"):
                screen.audit([self.save()])


if __name__ == "__main__":
    unittest.main()
