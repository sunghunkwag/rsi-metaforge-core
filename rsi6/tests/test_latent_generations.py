import unittest
from unittest.mock import patch

from rsi6.experiments import probe_latent_generations as probe
from rsi6.kernel.environment import split


class TestLatentGenerations(unittest.TestCase):
    def test_joint_improvement_requires_both_domains_and_resets_at_ties(self):
        scores = [(0, 0), (.1, .1), (.3, .15), (.3, .16), (.5, .2), (.6, .1), (.7, .1 + 1e-13)]
        generations = [{d: {"mean": value} for d, value in zip(probe.DOMAINS, row)}
                       for row in scores]
        changes, longest = probe.transitions(generations)
        self.assertEqual(longest, 2)
        self.assertEqual([row["joint_positive"] for row in changes],
                         [True, True, False, True, False, False])
        self.assertEqual([row["generation"] for row in changes], list(range(1, 7)))

    def test_equal_probe_sizes_on_limited_disjoint_groups(self):
        class Data:
            name = "groups"

            def instance_ids(self):
                return [f"{group}/{item:02d}" for group in range(6) for item in range(20)]

            def group(self, item):
                return item.split("/")[0]

        data = Data()
        support, _ = split(data, len(data.instance_ids()), 2 * probe.EPISODES * probe.FRESH)
        fresh = sorted(set(data.instance_ids()) - set(support))
        history = {"support": sorted(support)[7:], "fresh": fresh[3:]}
        expected = sorted(support)[:6]
        tasks = probe.cohorts(data, history)
        self.assertEqual(tasks["A"], {"support": expected[:3], "fresh": fresh[:1]})
        self.assertEqual(tasks["B"], {"support": expected[3:], "fresh": fresh[1:2]})

    def test_lineage_mismatch_aborts_replay_at_the_first_bad_episode(self):
        episodes = [{"task": {"domain": d, "seed": i}, "arms": {"full": {
            "memory_in": "recorded-parent", "memory_out": "recorded-child"}}}
                    for i in range(probe.EPISODES) for d in probe.DOMAINS]
        bad = {"memory_in": "recorded-parent", "memory_out": "wrong-child"}
        envs = dict.fromkeys(probe.DOMAINS)
        with (patch.object(probe, "read_probes"), patch.object(probe, "make_learner"),
              patch.object(probe, "measure", return_value=(bad, {})) as measure):
            with self.assertRaisesRegex(ValueError, "replayed memory differs"):
                probe.replay({"episodes": episodes}, {}, envs, {})
        measure.assert_called_once()


if __name__ == "__main__":
    unittest.main()
