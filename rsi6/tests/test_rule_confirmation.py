import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import rule_confirmation as confirmation
from rsi6.kernel.ledger import digest


class TestRuleConfirmation(unittest.TestCase):
    def test_scan_skips_all_validation_kernel_and_three_query_blocks_by_value(self):
        validation = np.column_stack((np.arange(1000), np.zeros(1000)))
        test = np.column_stack((np.arange(1000) + 1000, np.zeros(1000)))
        test[:8, 0] = [10, 900, 1256, 1512, 1768, 2200, 2300, 2300]
        kernel = np.array([[2200.]])
        selected, second, third = confirmation.fresh_indices(validation, test, kernel)
        self.assertEqual(selected, [6, *range(8, 135)])
        self.assertEqual(second, list(range(512, 640)))
        self.assertEqual(third, list(range(768, 896)))
        validation[:, -1] = test[:, -1] = np.arange(len(test))
        self.assertEqual(confirmation.fresh_indices(validation, test, kernel), (selected, second, third))
        for start, end in ((0, 256), (384, 512), (640, 768), (896, 1000)):
            test[start:end, 0] = 2200
        with self.assertRaisesRegex(ValueError, "insufficient"):
            confirmation.fresh_indices(validation, test, kernel)

    def test_roles_and_frozen_inputs_checked_before_loading_panels(self):
        with (patch.object(confirmation.roles, "check", side_effect=["source", "target"]),
              patch.object(confirmation, "series") as loader, self.assertRaises(PermissionError)):
            confirmation.load({})
        loader.assert_not_called()
        with self.assertRaisesRegex(ValueError, "disagree"):
            confirmation.previous({}, "update_rule", "rules.json", "scores.json")

    def test_unused_series_and_queries_under_identical_law_contexts(self):
        root = confirmation.PACKAGE / "results"
        source = json.loads((root / "skill_transfer/policies.json").read_bytes())["source"]
        panels, info = confirmation.load(source)
        self.assertEqual(info["ids_sha256"], digest(info["ids"]))
        self.assertEqual(info["ids_sha256"],
                         "b2052938058b3d6fab5eebf4399228ea1a5be36baf81941bba1d057599617b53")
        self.assertEqual(info["index_sha256"],
                         "76d77af562b43af2e3dc967e3e8660d2987967085bb39ec5bdf75a4beca752d1")
        self.assertEqual(info["manifests"], source["manifests"])
        seen = {key for name in panels for side in ("train", "test")
                for key in source["ids"][name]["forecasting"][side]}
        for path in ("skill_transfer/confirmation.json", "update_rule/scores.json"):
            previous = json.loads((root / path).read_bytes())["source"]
            seen.update(key for name in panels for key in previous["ids"][name]["forecasting"])
        env = confirmation.Regression()
        for name, count in (("A", 20), ("B", 19)):
            forecasts, laws = panels[name]["forecasting"], panels[name]["regression"]
            self.assertEqual((len(forecasts), len(laws)), (354, count))
            self.assertEqual([sum(r.key[0] == k for r in forecasts) for k in "YQ"], [177, 177])
            self.assertTrue(set(source["forecasting"]["train_groups"]).isdisjoint(
                row.group for row in forecasts))
            for row in forecasts + laws:
                self.assertNotIn(row.key, seen)
                seen.add(row.key)
                self.assertFalse(any(np.shares_memory(a, row.target) for a in (row.x, row.y, row.q)))
            self.assertEqual([row.key for row in laws], source["ids"][name]["regression"]["test"])
            for row in laws:
                old, _, _ = confirmation.prior.law_rows(env, row.key)
                np.testing.assert_array_equal(row.x, old.x)
                np.testing.assert_array_equal(row.y, old.y)
                self.assertEqual(row.group, "medium")
                self.assertEqual(row.q.shape, (128, 8))
                queries = set(map(tuple, row.q))
                self.assertEqual(len(queries), 128)
                self.assertTrue(queries.isdisjoint(map(tuple, old.q)))
                self.assertTrue(queries.isdisjoint(map(tuple, row.x)))
