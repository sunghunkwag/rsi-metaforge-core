import json
from pathlib import Path
import unittest
from unittest.mock import patch

from rsi6 import fetch
from rsi6.experiments import large_allocation as extra
from rsi6.kernel.ledger import digest


class TestLargeAllocation(unittest.TestCase):
    def test_split_is_stratified_complete_and_independent_of_input_order(self):
        keys = [f"{m}.500-{i:02d}" for m in (5, 10, 30) for i in range(30)]
        ids = extra.split(keys)
        self.assertEqual(ids, extra.split(reversed(keys)))
        self.assertEqual(digest(ids), "5d17b4e05b8264aa964073704a55eba1169ebe411ae97403fe055281bb535c7d")
        self.assertEqual(sorted(ids["A"] + ids["B"]), sorted(keys))
        for panel in ids.values():
            self.assertEqual(len(panel), 45)
            for m in (5, 10, 30):
                for start in (0, 10, 20):
                    block = {f"{m}.500-{i:02d}" for i in range(start, start + 10)}
                    self.assertEqual(len(block.intersection(panel)), 5)
        for malformed in (keys[:-1], keys + keys[:1], keys[1:] + ["5.100-00"]):
            with self.assertRaises(ValueError):
                extra.split(malformed)

    def test_role_is_the_existing_category_and_precedes_loading(self):
        with (patch.object(extra.roles, "check", return_value="target") as check,
              patch.object(extra, "LargeKnapsack") as loader, self.assertRaises(PermissionError)):
            extra.load()
        self.assertEqual(check.call_args.args[0], "knapsack")
        loader.assert_not_called()

    def test_manifest_extends_the_original_category(self):
        manifest = json.loads(Path(fetch.manifest_path(extra.DATA)).read_bytes())
        self.assertEqual(manifest["category"], "knapsack")
        self.assertEqual(manifest["name"], extra.DATA)
        self.assertEqual([f["path"] for f in manifest["files"]], [f"mknapcb{i}.txt" for i in (3, 6, 9)])
        self.assertEqual(digest(manifest), "b1ba49ce9c55681e1a45ac136eae9ad201f0609e477403dae9077ca3ed63464c")

    def test_pinned_inputs_if_present_never_call_the_scorer(self):
        for name in ("knapsack", extra.DATA):
            manifest = json.loads(Path(fetch.manifest_path(name)).read_bytes())
            if any(not Path(fetch.path(name, row["path"])).is_file() for row in manifest["files"]):
                self.skipTest("optional 500-item replication data unavailable")
        with (patch.object(extra.Knapsack, "reference", side_effect=AssertionError),
              patch.object(extra.Knapsack, "score", side_effect=AssertionError)):
            panels, info = extra.load()
        self.assertEqual(digest(info), "5f12e35c844d5e9e7bec8005f5c4d6fc902c5fe93cb6048cbfc716a7ce2cd18e")
        profits = set()
        for name, problems in panels.items():
            self.assertEqual([p.key for p in problems], info["ids"][name])
            for p in problems:
                self.assertEqual(p._profit.shape, (500,))
                self.assertEqual(p._use.shape, (int(p.key.split(".")[0]), 500))
                profits.add(p._profit.tobytes())
        self.assertEqual(len(profits), 90)
