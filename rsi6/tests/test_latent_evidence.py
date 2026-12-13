import json
import unittest

import numpy as np

from rsi6.experiments import llm_audit
from rsi6.experiments.dev_latent_stream import FIELDS
from rsi6.learner import plug
from rsi6.learner.proposed.latent_evidence import prior_from
from rsi6.tests.test_latent_stream import episode


class TestResidualEvidence(unittest.TestCase):
    def setUp(self):
        self.version = plug.version("latent_evidence") | FIELDS
        self.learner = plug.make(self.version)
        self.base = plug.make(plug.version("latent_stream") | FIELDS)

    def test_read_previous_moments_before_incorporating_current_support(self):
        (_, parent, _), meter = episode(self.learner, 10)
        self.assertEqual(meter.used, 84 + 6 * 15)
        saved = json.dumps(parent, allow_nan=False)
        record = parent["residual_evidence"][0]
        prior, _, _, _ = prior_from(record, len(record["rhs"]), 1.0)
        (cap, after, report), _ = episode(plug.make(self.version), 11, json.loads(saved))
        (local, base, _), _ = episode(self.base, 11, parent)
        self.assertEqual(after["latent_stream"], base["latent_stream"])
        self.assertEqual(saved, json.dumps(parent))
        self.assertNotEqual(after["residual_evidence"], parent["residual_evidence"])
        weight = report["evidence_weight"]
        expected = (1 - weight) * np.asarray(local["coef"]) + weight * prior
        np.testing.assert_allclose(cap["coef"], expected)
        self.assertEqual((cap, after, report), episode(self.learner, 11, parent)[0])

    def test_incompatible_layout_and_insufficient_budget_do_not_mix(self):
        (_, parent, _), _ = episode(self.learner, 10)
        (_, other, report), _ = episode(self.learner, 11, parent, ordered=False)
        self.assertNotIn("evidence_weight", report)
        self.assertEqual(len(other["residual_evidence"]), 2)
        (cap, after, report), meter = episode(self.learner, 11, parent, budget=84)
        (expected, baseline, _), _ = episode(self.base, 11, parent)
        self.assertIn("evidence_skipped", report)
        self.assertEqual((cap, after), (expected, baseline))
        self.assertEqual(meter.used, 84)

    def test_only_audited_parent_dependency_and_valid_memory(self):
        path = plug.file_of("latent_evidence")
        self.assertTrue(llm_audit.audit(path, ["rsi6.learner.proposed.latent_stream"])["ok"])
        (_, parent, _), _ = episode(self.learner, 10)
        parent["residual_evidence"][0]["log_odds"] = float("nan")
        with self.assertRaisesRegex(ValueError, "invalid residual evidence"):
            episode(self.learner, 11, parent)
