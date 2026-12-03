import unittest
from unittest.mock import Mock, patch

from rsi6.learner.proof_portfolio import fit_schedule, outcome, prove


def trace(old, new):
    return {
        arm: {"proof": None if cost is None else [arm], "units": 3001 if cost is None else cost}
        for arm, cost in (("G0", old), ("G1", new))
    }


class TestProofPortfolio(unittest.TestCase):
    parent = (("G0", 3000),)

    def test_prefix_and_failure_boundary(self):
        split = (("G0", 500), ("G1", 2500))
        self.assertEqual(outcome(trace(500, 100), split), (["G0"], 500))
        self.assertEqual(outcome(trace(501, 2500), split), (["G1"], 3000))
        self.assertEqual(outcome(trace(501, 2501), split), (None, 3000))
        exhausted = trace(None, 2501)
        exhausted["G0"]["units"] = 100
        self.assertEqual(outcome(exhausted, split), (None, 2600))

    def test_better_coverage_cannot_displace_inherited_success(self):
        rows = [trace(3000, None), trace(None, 20), trace(None, 20)]
        self.assertEqual(fit_schedule(rows, self.parent, 1), self.parent)

    def test_inherited_schedule_wins_exact_ties(self):
        current = (("G1", 3000),)
        self.assertEqual(fit_schedule([trace(100, 100)], current, 1), current)
        self.assertEqual(fit_schedule([], current, 1), current)

    def test_calibration_can_choose_a_bounded_complementary_pair(self):
        rows = [trace(300, None), trace(None, 2400)]
        policy = fit_schedule(rows, self.parent, 1)
        self.assertEqual(policy, (("G0", 500), ("G1", 2500)))
        self.assertEqual(sum(cap for _, cap in policy), 3000)

    def test_invalid_slice_totals_rejected(self):
        for schedule in [(("G0", 3001),), (("G0", 3001), ("G1", -1))]:
            with self.assertRaises(ValueError):
                outcome(trace(1, 1), schedule)

    @patch("rsi6.learner.proof_portfolio.ShapeFilteredProver")
    def test_validate_all_slices_before_beginning_search(self, prover):
        models = {"G0": object(), "G1": object()}
        for schedule in (
            [], [("G0", 500), ("missing", 2500)], [("G0", 1500), ("G0", 1500)],
            [("G0", 500.0), ("G1", 2500)], [("G0", True), ("G1", 2999)],
            [("G0", 1000), ("G1", 1000), ("G2", 1000)],
        ):
            with self.subTest(schedule=schedule), self.assertRaises(ValueError):
                prove(None, None, "target", models, schedule)
        prover.assert_not_called()

    @patch("rsi6.learner.proof_portfolio.ShapeFilteredProver")
    def test_live_schedule_stops_at_first_verified_proof(self, prover):
        db, library = Mock(), object()
        models = {"G0": object(), "G1": object()}
        def solve(label, meter):
            meter.charge(500)
            return ["step"]
        prover.return_value.prove.side_effect = solve
        schedule = (("G0", 500), ("G1", 2500))
        self.assertEqual(prove(db, library, "target", models, schedule), (["step"], 500))
        prover.assert_called_once_with(db, library, models["G0"], record=False)
        db.verify.assert_called_once_with("target", ["step"])
