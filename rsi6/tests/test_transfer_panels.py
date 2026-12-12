import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import transfer_panels as panels
from rsi6.kernel.ledger import digest


class TestTransferPanels(unittest.TestCase):
    def test_new_inputs_exclude_both_contexts_old_queries_and_duplicates(self):
        validation = np.column_stack((np.arange(512), np.zeros(512)))
        test = np.column_stack((np.arange(400) + 1000, np.zeros(400)))
        test[256:261, 0] = [10, 290, 811, 900, 900]
        previous = np.array([[811.]])
        selected = panels.query_indices(validation, test, previous)
        self.assertEqual(selected, [259, *range(261, 388)])
        test[:, -1] = np.arange(len(test))
        self.assertEqual(panels.query_indices(validation, test, previous), selected)
        with self.assertRaisesRegex(ValueError, "insufficient"):
            panels.query_indices(validation, test[:387], previous)

    def test_locked_category_aborts_before_loading_either_panel(self):
        with (patch.object(panels.roles, "check", side_effect=["source", "target"]),
              patch.object(panels, "forecast_panels") as loader,
              self.assertRaises(PermissionError)):
            panels.load()
        loader.assert_not_called()

    def test_real_panel_identity_and_coverage(self):
        data, source = panels.load()
        self.assertEqual(digest(source["ids"]),
                         "d7c4a3be1b649dfdb8edd8f71ceb52878bfa7b90f2210bf47bc312e80994d5ea")
        self.assertEqual(source["regression"]["index_sha256"],
                         "accf200b64e0cac7d4e8e481adc7590df8bc8e921e217751bd5d55b25064dce0")
        for name, counts in (("A", (40, 20)), ("B", (39, 19))):
            forecasts, laws = data[name]["forecasting"], data[name]["regression"]
            self.assertEqual((len(forecasts["train"]), len(forecasts["test"])), (1024, 2048))
            self.assertEqual((len(laws["train"]), len(laws["test"])), counts)
            for domain in (forecasts, laws):
                for row in domain["train"] + domain["test"]:
                    self.assertFalse(any(np.shares_memory(a, row.target) for a in (row.x, row.y, row.q)))
            self.assertEqual({row.group for row in laws["test"]}, {"medium"})
            for batch in np.array_split(forecasts["train"], 6):
                self.assertEqual({row.key[0] for row in batch}, {"Y", "Q"})
            for batch in np.array_split(laws["train"], 6):
                self.assertEqual({row.group for row in batch}, {"easy", "hard"})
            for row in laws["train"] + laws["test"]:
                self.assertEqual(row.x.shape, (256, 8))
                self.assertEqual(row.q.shape, (128, 8))
                self.assertEqual(len(set(map(tuple, row.q))), 128)
                self.assertTrue(set(map(tuple, row.q)).isdisjoint(map(tuple, row.x)))
