import unittest
from unittest.mock import patch

from rsi6.experiments import probe_latent_evidence as probe
from rsi6.kernel.ledger import digest


def generation(forecasting, regression):
    return {d: {"mean": value, "scores": [value]}
            for d, value in zip(probe.DOMAINS, (forecasting, regression))}


class TestEvidenceProbe(unittest.TestCase):
    def test_repeated_gain_requires_two_joint_steps_and_both_terminal_gains(self):
        cold = generation(.3, .3)
        controls = {name: {"generations": [cold]} for name in ("full", "reset")}
        history = [cold, generation(.4, .5), generation(.5, .6)]
        self.assertTrue(probe.reading(history, controls)["passed"])
        self.assertFalse(probe.reading(history[:2], controls)["passed"])
        self.assertFalse(probe.reading(history + [generation(.6, .3)], controls)["passed"])
        controls["reset"] = {"generations": [generation(.3, .2)]}
        with self.assertRaisesRegex(ValueError, "cold probe"):
            probe.reading(history, controls)

    def test_replay_checks_parent_and_child_after_stripping_only_evidence(self):
        child = {"latent_stream": {"episodes": 1}, "residual_evidence": [{"count": 6}]}
        projected = digest({"latent_stream": {"episodes": 1}})
        self.assertEqual(probe.base_digest(child), projected)
        self.assertEqual(probe.base_digest(None), digest(None))
        self.assertNotEqual(probe.base_digest(dict(child, unexpected=True)), projected)
        for parent_hash, child_hash in [("wrong", projected), (digest(None), "wrong")]:
            row = {"task": {"domain": "forecasting", "seed": 5},
                   "arms": {"full": {"memory_in": parent_hash, "memory_out": child_hash}}}
            with (patch.object(probe.plug, "make"), patch.object(probe, "measure", return_value=({}, child)),
                  self.assertRaisesRegex(ValueError, "base memory")):
                probe.replay([row], {}, {"forecasting": None}, {}, {})


if __name__ == "__main__":
    unittest.main()
