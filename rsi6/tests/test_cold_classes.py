import json
import unittest
from unittest.mock import Mock, patch

import numpy as np

from rsi6.experiments import cold_classes as data
from rsi6.kernel.ledger import digest


class TestColdClasses(unittest.TestCase):
    def test_nominal_header_controls_encoding_even_for_unseen_values(self):
        arff = """% comment
        @relation nominal
        @attribute 'first' {'a','b','c'}
        @attribute 'second' {'x','y'}
        @attribute 'class' {'won','nowin'}
        @data
        'b','x','nowin'
        'a','y','won'
        """
        x, y, names, classes = data._chess(arff)
        np.testing.assert_array_equal(x, [[0, 1, 0, 1, 0], [1, 0, 0, 0, 1]])
        np.testing.assert_array_equal(y, [1, 0])
        self.assertEqual(names, ["first=a", "first=b", "first=c", "second=x", "second=y"])
        self.assertEqual(classes, ["won", "nowin"])
        for bad in ("'z','x','won'", "'a','x','?'", "'a','won'"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                data._chess(arff + bad)

    def test_digits_are_raw_pixels_and_labels_are_separate(self):
        row = ",".join(["16", *(["0"] * 63), "9"])
        x, y, features, classes = data._digits(row)
        self.assertEqual(x.shape, (1, 64))
        self.assertEqual(x.sum(), 16)
        self.assertEqual(len(features), 64)
        self.assertEqual(classes[y[0]], "9")
        for bad in (row.replace("16", "17"), row.replace("16", "2.5"), row + ",0", row[:-1] + "10"):
            with self.assertRaises(ValueError):
                data._digits(bad)

    def test_split_is_order_independent_and_rejects_duplicates(self):
        x = np.arange(48).reshape(24, 2)
        y = np.repeat([0, 1], 12)

        def groups(features, targets):
            parts, ids = data._split("example", features, targets, 2)
            return [[ids[i] for i in side] for p in parts.values() for side in p.values()]

        chosen = groups(x, y)
        self.assertEqual(chosen, groups(x[::-1], y[::-1]))
        self.assertEqual(list(map(len, chosen)), [8, 4, 8, 4])
        self.assertEqual(len(set().union(*chosen)), len(x))
        with self.assertRaisesRegex(ValueError, "class too small"):
            groups(x[:13], y[:13])
        x[-1] = x[0]
        with self.assertRaisesRegex(ValueError, "duplicate feature"):
            groups(x, y)

    def test_load_fails_closed_on_missing_package_or_changed_bytes(self):
        with patch.object(data, "find_spec", return_value=None), self.assertRaises(FileNotFoundError):
            data.load()
        root = Mock()
        root.__truediv__ = Mock(return_value=Mock(read_bytes=Mock(return_value=b"changed")))
        with self.assertRaisesRegex(ValueError, "differs from the pinned"):
            data._read(root, "chess")

    def test_offline_input_hashes_coverage_and_disjointness(self):
        try:
            root = data.dataset_root()
        except FileNotFoundError:
            self.skipTest("optional scikit-learn wheel is absent")
        if not all((root / path).is_file() for path, _ in data.FILES.values()):
            self.skipTest("optional offline data files are absent")
        panels, info = data.load()
        self.assertEqual(digest(json.loads(json.dumps(info))),
                         "1fbab13532ac39951af85742ea32a282ac2258ff8dd415573d5f6813093b2a33")
        self.assertEqual(info["ids_sha256"], digest(info["ids"]))
        for domain, total, size, classes in (("digits", 1797, 64, 10), ("chess", 3196, 74, 2)):
            seen = set()
            for p in ("A", "B"):
                x, y, q, target, test_ids = panels[p][domain]
                self.assertEqual(test_ids, info["ids"][p][domain]["test"])
                for side, rows, labels in (("train", x, y), ("test", q, target)):
                    self.assertEqual(rows.shape, (len(labels), size))
                    self.assertEqual(labels.ndim, 1)
                    self.assertEqual(set(labels), set(range(classes)))
                    self.assertEqual(info["counts"][p][domain][side], len(labels))
                    self.assertTrue(np.isfinite(rows).all())
                    seen.update(map(tuple, rows))
                count = np.bincount(y) + np.bincount(target)
                np.testing.assert_array_equal(np.bincount(target), (count + 1) // 3)
            self.assertEqual(len(seen), total)
