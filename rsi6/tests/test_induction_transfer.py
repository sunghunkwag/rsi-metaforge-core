import json
import unittest
from unittest.mock import Mock, patch

import numpy as np

from rsi6.experiments import induction_transfer as transfer
from rsi6.kernel.ledger import digest


def fixture(rows):
    return f"{len(rows)},2,a,b,c\n" + "\n".join(rows)


class TestInductionTransfer(unittest.TestCase):
    def setUp(self):
        self.rows = [f"{i},0,{i % 3}" for i in range(15)]

    def test_stratification_and_duplicate_removal_precede_assignment(self):
        panels, keys, meta = transfer._split("fixture", fixture(self.rows + ["0.0,-0,0"]))
        reversed_panels, reversed_keys, _ = transfer._split("fixture", fixture(self.rows[::-1]))
        self.assertEqual(keys, reversed_keys)
        self.assertEqual((meta["rows"], meta["unique_rows"]), (16, 15))
        seen = []
        for p, arrays in panels.items():
            for x, y in zip(arrays, reversed_panels[p]):
                np.testing.assert_array_equal(x, y)
            for x, y in (arrays[:2], arrays[2:]):
                self.assertEqual(set(y), {0, 1, 2})
                np.testing.assert_array_equal(x[:, 0] % 3, y)
                seen.extend(x[:, 0])
        self.assertEqual(sorted(seen), list(range(15)))

    def test_inconsistent_or_insufficient_data_rejected(self):
        for extra in ("0,0,1", "2,3,7", "3,nan,0", "3,4,0,0"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                transfer._split("fixture", fixture(self.rows + [extra]))
        with self.assertRaisesRegex(ValueError, "too small"):
            transfer._split("fixture", fixture(self.rows[:11]))
        with self.assertRaisesRegex(ValueError, "row count"):
            transfer._split("fixture", fixture(self.rows).replace("15,2,", "12,2,"))

    def test_missing_or_changed_inputs_fail_closed(self):
        with patch.object(transfer, "dataset_root", side_effect=FileNotFoundError):
            self.assertRaises(FileNotFoundError, transfer.load)
        root = Mock()
        root.__truediv__ = Mock(return_value=Mock(read_bytes=Mock(return_value=b"changed")))
        with self.assertRaisesRegex(ValueError, "pinned"):
            transfer._read(root, "wine")

    def test_packaged_files_and_split_digest_if_present(self):
        try:
            root = transfer.dataset_root()
        except FileNotFoundError:
            self.skipTest("optional scikit-learn data unavailable")
        if not all((root / path).is_file() for path, _ in transfer.FILES.values()):
            self.skipTest("optional classification files unavailable")
        panels, info = transfer.load()
        self.assertEqual(digest(json.loads(json.dumps(info))),
                         "d14575ddf79bf22bf9ecfbaae0db50694f2ebf95437aa35955e1b59ad7d7a32c")
        self.assertEqual(digest(info["ids"]), info["ids_sha256"])
        for domain, total, width in (("wine", 178, 13), ("iris", 149, 4)):
            seen = set()
            for p in ("A", "B"):
                x, y, q, target = panels[p][domain]
                for side, rows, labels in (("support", x, y), ("query", q, target)):
                    self.assertEqual(rows.shape, (info["counts"][p][domain][side], width))
                    self.assertEqual(labels.shape, (len(rows),))
                    self.assertEqual(set(labels), {0, 1, 2})
                    self.assertEqual([digest([domain, row]) for row in rows.tolist()],
                                     info["ids"][p][domain][side])
                    seen.update(map(tuple, rows))
            self.assertEqual(len(seen), total)
