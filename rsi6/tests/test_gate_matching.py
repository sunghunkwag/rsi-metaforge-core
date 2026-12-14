"""Track R gate scheduling and compute controls on deterministic synthetic runs."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rsi6.improver import gates


def outcome(cpu, solved):
    rows = [{"label": str(i), "proved": i in solved} for i in range(16)]
    return dict(cpu_seconds=cpu, proved=len(solved), of=len(rows), rows=rows)


class GateMatching(unittest.TestCase):
    def run_gate(self, costs, results):
        self.calls, self.tests = [], []

        def generation(world, builder, state, guard, scale, history):
            self.calls.append((builder, scale, state, len(history)))
            return dict(cpu_seconds=1, proved=0, rows=[], events=[])

        def build(world, builder, history, state, guard):
            return state + 1, 1

        def test(world, builder, state, units, guard):
            self.tests.append((builder, state, units))
            # Test time plus each generation and build gives the requested total.
            i = len(self.tests) - 1
            return outcome(costs[i] - 2 * state, results[i])

        with patch.multiple(gates.C, generation=generation, build=build, test=test):
            return gates.r1(SimpleNamespace(m6=0), "found", "base", test_units=300, log=None)

    def test_interleaved_generations_and_separate_histories(self):
        result = self.run_gate([100, 90, 110], [[], [], []])
        self.assertEqual(self.calls, [
            ("found", 1, 0, 0), ("base", 1, 0, 0), ("found", 3, 0, 0),
            ("found", 1, 1, 1), ("base", 1, 1, 1),
            ("found", 1, 2, 2), ("base", 1, 2, 2)])
        self.assertEqual(result["controls"], {})

    def test_f_cheaper_uses_the_first_match_separately_for_each_opponent(self):
        result = self.run_gate([100, 120, 145, 110, 111, 136],
                               [[0], [1], [2], [1, 3], [4], [5, 6]])
        controls = result["controls"]
        self.assertEqual([len(controls[k]["tried"]) for k in ("B0", "QF")], [1, 2])
        self.assertEqual([controls[k]["arm"] for k in ("B0", "QF")], ["F", "F"])
        self.assertEqual(result["tests"]["F_vs_B0"]["gained"], 1)
        self.assertEqual(result["tests"]["F_vs_B0"]["lost"], 0)
        self.assertEqual(result["tests"]["F_vs_QF"]["gained"], 2)
        self.assertEqual(result["tests"]["F_vs_QF"]["lost"], 1)
        self.assertEqual(result["arms"]["F"]["test"]["proved"], 1)
        self.assertFalse(any(result["void"].values()))

    def test_qf_starts_from_triple_scale_and_keeps_one_generation(self):
        result = self.run_gate([100, 100, 80, 95], [[0], [], [], [0]])
        self.assertEqual(self.tests[-1][:2], ("found", 1))
        self.assertAlmostEqual(self.tests[-1][2], 330)
        self.assertAlmostEqual(result["controls"]["QF"]["run"]["scale"], 3.3)
        self.assertEqual(result["tests"]["F_vs_QF"]["difference"], 0)

    def test_last_allowed_step_can_match(self):
        result = self.run_gate([100, 50, 100] + [80] * 19 + [95], [[]] * 23)
        self.assertEqual(len(result["controls"]["B0"]["tried"]), 20)
        self.assertFalse(result["void"]["B0"])

    def test_no_match_voids_an_otherwise_significant_comparison(self):
        result = self.run_gate([100, 150, 100] + [120] * 20, [range(16), [], []] + [range(16)] * 20)
        self.assertTrue(result["void"]["B0"])
        self.assertFalse(result["holds"])


if __name__ == "__main__":
    unittest.main()
