import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import meta_holdout as holdout


class TestMetaHoldout(unittest.TestCase):
    def test_queries_exclude_all_contexts_three_prior_readings_and_duplicates(self):
        validation = np.column_stack((np.arange(1000), np.zeros(1000)))
        test = np.column_stack((np.arange(1000) + 1000, np.zeros(1000)))
        test[768:775, 0] = [10, 900, 1256, 1512, 2200, 2300, 2300]
        kernel = np.array([[2200.]])
        selected, previous = holdout.holdout_indices(validation, test, kernel)
        self.assertEqual(selected, [773, *range(775, 902)])
        self.assertEqual(previous, list(range(512, 640)))
        validation[:, -1] = test[:, -1] = np.arange(len(test))
        self.assertEqual(holdout.holdout_indices(validation, test, kernel), (selected, previous))
        with self.assertRaisesRegex(ValueError, "insufficient"):
            holdout.holdout_indices(validation, test[:901], kernel)
        with self.assertRaisesRegex(ValueError, "context"):
            holdout.holdout_indices(validation, test, np.array([[850.]]))

    def test_locked_domain_aborts_before_loading_series(self):
        with (patch.object(holdout.roles, "check", return_value="target"),
              patch.object(holdout, "series") as loader,
              self.assertRaises(PermissionError)):
            holdout.load({})
        loader.assert_not_called()

    def test_frozen_input_identity_and_coverage(self):
        folder = holdout.PACKAGE / "results/skill_transfer"
        source = json.loads((folder / "policies.json").read_bytes())["source"]
        repeat = json.loads((folder / "confirmation.json").read_bytes())["source"]
        panels, info = holdout.load(source)
        self.assertEqual(info["ids_sha256"],
                         "bdd4ef1d5b1e789a3de44d070036cd40c917ac8832f0a656e79a4ef4362ff8fd")
        self.assertEqual(info["index_sha256"],
                         "904cdf2c1d68c7f9f0645d7de3098751448205afc90bd007f627e1151349e15e")
        self.assertEqual(info["manifests"], source["manifests"])
        seen = set()
        for name in panels:
            for side in ("train", "test"):
                seen.update(source["ids"][name]["forecasting"][side])
            seen.update(repeat["ids"][name]["forecasting"])
        for name, count in (("A", 20), ("B", 19)):
            forecasts, laws = panels[name]["forecasting"], panels[name]["regression"]
            self.assertEqual((len(forecasts), len(laws)), (1024, count))
            self.assertEqual([sum(row.key[0] == k for row in forecasts) for k in "YQ"], [512, 512])
            self.assertTrue(set(source["forecasting"]["train_groups"]).isdisjoint(
                row.group for row in forecasts))
            for row in forecasts + laws:
                self.assertNotIn(row.key, seen)
                seen.add(row.key)
                self.assertFalse(any(np.shares_memory(a, row.target) for a in (row.x, row.y, row.q)))
            self.assertEqual([row.key for row in laws], source["ids"][name]["regression"]["test"])
            for row in laws:
                self.assertEqual(row.group, "medium")
                self.assertEqual(row.x.shape, (232, 8))
                self.assertEqual(row.q.shape, (128, 8))
                self.assertEqual(len(set(map(tuple, row.q))), 128)
                self.assertTrue(set(map(tuple, row.q)).isdisjoint(map(tuple, row.x)))
