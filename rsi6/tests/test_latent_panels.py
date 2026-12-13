import json
import unittest
from unittest.mock import patch

from rsi6.experiments import probe_latent_panels as probe


class TestLatentPanels(unittest.TestCase):
    def setUp(self):
        self.panels = json.loads((probe.PACKAGE / "results/latent_stream/run.json").read_bytes())["panels"]
        self.pools = {d: [] for d in probe.DOMAINS}
        for name in ("A", "B"):
            for row in self.panels[name]["episodes"]:
                task = row["task"]
                self.pools[task["domain"]].append({k: v for k, v in task.items() if k != "seed"})

    def test_last_support_and_all_queries_are_fixed_without_changing_archive(self):
        for index, name in enumerate(("A", "B")):
            rows = self.panels[name]["episodes"]
            probes = probe.fixed_tasks(rows, self.pools, index)
            for domain, task in probes.items():
                original = [row["task"] for row in rows if row["task"]["domain"] == domain]
                self.assertEqual(task["seed"], original[-1]["seed"])
                self.assertEqual(task["support"], original[-1]["support"])
                self.assertEqual(len(set(task["fresh"])), 18)
                self.assertEqual(task["fresh"], [i for t in original for i in t["fresh"]])
                training = {i for t in original[:-1] for i in t["support"]}
                self.assertTrue(training.isdisjoint(task["support"] + task["fresh"]))
            rows[-1]["task"]["seed"] += 1
            with self.assertRaisesRegex(ValueError, "seed order"):
                probe.fixed_tasks(rows, self.pools, index)

    def test_probes_are_discarded_and_reset_never_inherits_training_memory(self):
        rows = self.panels["A"]["episodes"]
        probes = probe.fixed_tasks(rows, self.pools, 0)
        for arm in probe.ARMS:
            seen = []

            def measure(env, task, learner, memory):
                if task is probes[env]:
                    seen.append(memory)
                    return {"scores": [0.0], "mean": 0.0}, "probe state"
                step = task["seed"] - probe.SEED
                self.assertEqual(memory, None if arm == "reset" or not step else step)
                return rows[step]["arms"][arm], step + 1

            with patch.object(probe, "make_learner"), patch.object(probe, "measure", measure):
                result = probe.replay(rows, probes, {d: d for d in probes}, {}, arm)
            self.assertEqual(len(result["verified_lineage"]), 10)
            expected = [None] * 6 if arm == "reset" else [None, 2, 4, 6, 8, 10]
            self.assertEqual(seen, [state for state in expected for _ in probe.DOMAINS])


if __name__ == "__main__":
    unittest.main()
