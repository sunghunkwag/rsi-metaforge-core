"""Tests of the study of 2026-12-08: the learner that expects itself (``rsi6/selfexp``), the model made
from verified runs (``consolidate``) and the loop that makes it (``rsi6/experiments/dev_selfexp_loop.py``).
No data."""
import hashlib
import json
import os
import tempfile
import unittest

import numpy as np

from rsi6.experiments import dev_selfexp_loop as loop
from rsi6.kernel.problem import AssignProblem, Meter, view
from rsi6.learner import learner as base
from rsi6.learner import plug
from rsi6.selfexp import consolidate, learner_se

D1 = plug.incumbent("d1")


class Fixture(AssignProblem):
    """Each variable pays a random cost per option; options hold two."""

    def __init__(self, n, k, seed, meter, ordered=False):
        self.table = np.random.default_rng(seed).random((n, k))
        super().__init__(n, k, hard=[False], ordered=ordered, capacity=np.full(k, 2), var_opt=(self.table,), meter=meter)

    def partial_totals(self, a):
        placed = a >= 0
        return np.array([self.table[np.flatnonzero(placed), a[placed]].sum()])


def problems(limit, ordered=False, n=8, k=5, count=8):
    meter = Meter(limit)
    return [view(Fixture(n, k, seed, meter, ordered)) for seed in range(count)]


def with_model(model, **attrs):
    """A learner class with the given model (a file with its hash) and verification attributes."""
    folder = tempfile.mkdtemp()
    raw = loop.canonical(model)
    path = os.path.join(folder, "model.json")
    with open(path, "wb") as handle:
        handle.write(raw)
    return type("Learner", (learner_se.SelfExpecting,), dict(MODEL=path, EXPECTED=hashlib.sha256(raw).hexdigest(), **attrs))


def model(entries, threshold=None, spread=False, gate=None):
    return {"expectation": entries, "search": {"spread": spread, "floor": 0.3},
            "start": None if threshold is None else {"threshold": threshold}, "gate": gate}


class TestLearner(unittest.TestCase):
    def test_blank_search_is_the_incumbents_draw_for_draw(self):
        for ordered in (False, True):
            forced = type("L", (learner_se.SelfExpecting,), {"MODE": "learned"})(D1)
            cap, _, report = forced.acquire(problems(60000.0, ordered), np.random.default_rng(2), None)
            ref, _, ref_report = base.Learner(dict(D1, **{"assess.strict": 0})).acquire(problems(60000.0, ordered),
                                                                                    np.random.default_rng(2), None)
            self.assertGreater(report["iterations"], 1)
            self.assertEqual(report["iterations"], ref_report["iterations"])
            self.assertEqual(cap["weights"], ref["weights"])
            self.assertEqual(report["start"], "p0")
            json.dumps(report)

    def test_blank_gate_is_the_incumbents_rule(self):
        self.assertEqual(learner_se.decide(None, {"held": 0.25})[0], "learned")
        self.assertEqual(learner_se.decide(None, {"held": 0.0})[0], "start")
        self.assertEqual(learner_se.decide(None, {"held": -0.5})[0], "start")
        cap, _, report = learner_se.SelfExpecting(D1).acquire(problems(60000.0), np.random.default_rng(2), None)
        self.assertEqual(report["decision"], "learned" if report["evidence"]["held"] > 0 else "start")
        self.assertEqual(cap["learned"], report["decision"] == "learned")
        self.assertLessEqual(report["evidence"]["n_extra"], learner_se.EXTRA)

    def test_gate_of_a_model(self):
        gate = {"features": ["pooled", "rounds"], "learned": {"intercept": -0.01, "coef": [0.1, 0.0]}}
        self.assertEqual(learner_se.decide(gate, {"held": -1.0, "pooled": 0.2, "rounds": 1.0})[0], "learned")
        self.assertEqual(learner_se.decide(gate, {"held": 1.0, "pooled": 0.05, "rounds": 1.0})[0], "start")

    def test_the_first_check_and_the_rule(self):
        lay = base.Layout(problems(1e9)[0], D1)
        name = lay.names[0]
        entries = {name: {"mean": float(lay.prior(D1)[0]) - 2.0, "spread": 0.1}}
        told = with_model(model(entries), START="m", MODE="start")(D1)
        cap, _, report = told.acquire(problems(60000.0), np.random.default_rng(2), None)
        self.assertEqual(report["start"], "m")
        self.assertAlmostEqual(cap["weights"][name], entries[name]["mean"])
        self.assertIn("expectation_evidence", report)
        never = with_model(model(entries, threshold=2.0))(D1)                 # no evidence reaches 2
        self.assertEqual(never.acquire(problems(60000.0), np.random.default_rng(2), None)[2]["start"], "p0")
        always = with_model(model(entries, threshold=-1.0))(D1)
        self.assertEqual(always.acquire(problems(60000.0), np.random.default_rng(2), None)[2]["start"], "m")
        none = with_model(model(entries))(D1)                                 # a model without a rule never starts there
        self.assertEqual(none.acquire(problems(60000.0), np.random.default_rng(2), None)[2]["start"], "p0")

    def test_an_expectation_that_is_the_start_costs_no_check(self):
        lay = base.Layout(problems(1e9)[0], D1)
        entries = {lay.names[0]: {"mean": float(lay.prior(D1)[0]), "spread": 0.1}}
        report = with_model(model(entries, threshold=-1.0))(D1).acquire(problems(60000.0), np.random.default_rng(2), None)[2]
        self.assertEqual(report["start"], "p0")
        self.assertNotIn("expectation_evidence", report)

    def test_spread_search_keeps_the_rounds(self):
        lay = base.Layout(problems(1e9)[0], D1)
        entries = {name: {"mean": float(x) - 0.5, "spread": 0.0} for name, x in zip(lay.names, lay.prior(D1))}
        plain = with_model(model(entries), START="m", MODE="learned")(D1)
        narrow = with_model(model(entries, spread=True), START="m", MODE="learned")(D1)
        a = plain.acquire(problems(60000.0), np.random.default_rng(2), None)[2]
        b = narrow.acquire(problems(60000.0), np.random.default_rng(2), None)[2]
        self.assertEqual(a["iterations"], b["iterations"])
        self.assertLess(b["evidence"]["moved"], a["evidence"]["moved"])       # the floor of the spread is below the incumbent's

    def test_no_search(self):
        told = type("L", (learner_se.SelfExpecting,), {"SEARCH": False})(D1)
        cap, _, report = told.acquire(problems(60000.0), np.random.default_rng(2), None)
        self.assertEqual((report["iterations"], report["decision"], cap["learned"]), (0, "start", False))
        self.assertEqual(cap["weights"], report["start_weights"])

    def test_a_tiny_budget_learns_nothing_and_says_so(self):
        cap, _, report = learner_se.SelfExpecting(D1).acquire(problems(40.0), np.random.default_rng(0), None)
        self.assertFalse(cap["learned"])
        self.assertIsNotNone(report["failed"])

    def test_answers(self):
        P1, P2 = problems(400.0, count=1)[0], problems(400.0, count=1)[0]
        a = learner_se.SelfExpecting(D1).apply(None, P1, np.random.default_rng(5))
        b = base.Learner(D1).apply(None, P2, np.random.default_rng(5))
        self.assertTrue(np.array_equal(a, b))
        cap = learner_se.SelfExpecting(D1).acquire(problems(60000.0), np.random.default_rng(2), None)[0]
        P = problems(500.0, count=1)[0]
        self.assertTrue(P.well_formed(learner_se.SelfExpecting(D1).apply(cap, P, np.random.default_rng(3))))

    def test_a_changed_model_file_is_refused(self):
        cls = with_model(model({}))
        with open(cls.MODEL, "ab") as handle:
            handle.write(b" ")
        with self.assertRaises(ValueError):
            cls(D1)


def row(kind, seed, weights, gain, probe="learned", start="p0", evidence=None, e_m=None, acquired=None):
    report = {"start": start, "decision": "learned" if probe != "m" else "start", "weights": weights,
              "start_weights": {name: (-1.0 if name == "opt:dsoft" else 0.0) for name in weights},
              "mode": [None if start == "p0" else "m", "start" if probe == "m" else "learned", probe != "m"]}
    if evidence is not None:
        report["evidence"] = evidence
    if e_m is not None:
        report["expectation_evidence"] = e_m
    return {"probe": probe, "category": kind, "seed": seed, "untrained": 0.5, "acquired": 0.5 + gain if acquired is None else acquired,
            "cpu": {"acquire": 1.0, "apply": 0.1}, "report": report, "error": None}


def blank_rows(rng, kinds=("k1", "k2", "k3"), ends=None, n=24):
    """Kinds that end ``a`` at +1 and ``b`` at their own place; k3's learning does not pay."""
    rows = []
    for kind in kinds:
        for seed in range(n):
            b = {"k1": 1.5, "k2": -1.5, "k3": 0.0}.get(kind, 0.0)
            weights = {"opt:dsoft": -1.0 + 0.3 * rng.standard_normal(), "a": 1.0 + 0.3 * rng.standard_normal(),
                       "b": b + 0.3 * rng.standard_normal()}
            gain = (-0.01 if kind == "k3" else 0.05) + 0.01 * rng.standard_normal()
            pooled = float(np.clip(gain * 10 + 0.2 * rng.standard_normal(), -1, 1))
            rows.append(row(kind, seed, weights, gain, evidence={"pooled": pooled, "held": pooled, "rounds": 1.5}))
    return rows


class TestConsolidate(unittest.TestCase):
    def test_random_effects(self):
        mean, se, tau = consolidate.random_effects([1.0, 1.0, 1.0], [0.01, 0.01, 0.01])
        self.assertAlmostEqual(mean, 1.0)
        self.assertAlmostEqual(tau, 0.0)
        self.assertAlmostEqual(se, (0.01 / 3) ** 0.5)
        mean, se, tau = consolidate.random_effects([1.5, -1.5], [0.01, 0.01])
        self.assertAlmostEqual(mean, 0.0)
        self.assertGreater(tau, 1.5)

    def test_expectation(self):
        rows = blank_rows(np.random.default_rng(0))
        found = consolidate.expectation(rows)
        self.assertEqual({k: v["verified"] for k, v in found["kinds"].items()}, {"k1": True, "k2": True, "k3": False})
        entries = found["entries"]
        self.assertAlmostEqual(entries["a"]["mean"], 1.0, delta=0.15)        # both verified kinds end near +1
        self.assertLess(entries["a"]["spread"], 0.2)
        self.assertEqual(entries["b"]["mean"], 0.0)                           # they end far apart: the start is kept
        self.assertGreater(entries["b"]["spread"], 1.0)                       # and the model says how far apart
        self.assertEqual(entries["opt:dsoft"]["mean"], -1.0)
        self.assertEqual(consolidate.expectation(rows, leave_out=("k2",))["entries"], {})     # one verified kind is no expectation

    def test_gate(self):
        rows = blank_rows(np.random.default_rng(1))
        gate = consolidate.fit_gate(consolidate.gate_rows(rows), features=("pooled",))
        self.assertGreater(gate["learned"]["coef"][0], 0.0)
        self.assertGreater(consolidate.predict(gate, {"pooled": 0.9}), 0.0)
        self.assertLess(consolidate.predict(gate, {"pooled": -0.9}), 0.0)
        self.assertEqual(gate["kinds"], ["k1", "k2", "k3"])

    def test_start_rule(self):
        pays = [("k1", e, 0.5, 0.5 + (0.05 if e >= 0.5 else -0.05)) for e in (-0.5, 0.0, 0.5, 1.0) for _ in range(5)]
        self.assertEqual(consolidate.start_rule(pays)["threshold"], 0.5)
        never = [("k1", e, 0.5, 0.4) for e in (-0.5, 0.0, 0.5, 1.0)]
        self.assertIsNone(consolidate.start_rule(never)["threshold"])


class TestLoop(unittest.TestCase):
    def rows(self):
        rng = np.random.default_rng(3)
        rows = blank_rows(rng, kinds=("k1", "k2", "k3", "k4"))
        for kind in ("k1", "k2", "k3", "k4"):
            for seed in range(24):
                good = kind != "k3"                                           # the expectation pays on every kind but k3
                e_m = 0.75 if good else -0.5
                at_m = 0.5 + (0.04 if good else -0.03) + 0.005 * rng.standard_normal()
                rows.append(row(kind, seed, {"a": 1.0}, 0.0, probe="m", start="m", e_m=e_m, acquired=at_m))
                for probe, extra in (("m_learned", 0.01), ("m_spread", 0.02)):
                    rows.append(row(kind, seed, {"a": 1.0}, 0.0, probe=probe, start="m", e_m=e_m, acquired=at_m + extra,
                                    evidence={"pooled": 0.5, "held": 0.5, "rounds": 1.5}))
        return rows

    def test_make_and_evaluate(self):
        rows = self.rows()
        made, notes = loop.make(rows)
        self.assertTrue(made["search"]["spread"])                             # spreading paid on every kind
        self.assertEqual(made["start"]["threshold"], 0.75)
        self.assertEqual(sorted(made["gate"]), ["features", "learned"])
        self.assertIn("a", made["expectation"])
        self.assertEqual(loop.canonical(made), loop.canonical(json.loads(loop.canonical(made))))
        table = loop.evaluate(rows)
        self.assertGreater(table["k1"]["mean"], 0.005)                        # believed, and what was learned from it kept
        self.assertEqual(table["k1"]["believed"], 24)
        self.assertEqual(table["k3"]["believed"], 0)                          # below the threshold: the incumbent's start
        self.assertGreater(table["all"]["mean_of_kinds"], 0.0)

    def test_the_tested_panel_is_refused(self):
        for kind in loop.HELD:
            with self.assertRaises(SystemExit):
                loop._open([kind])

    def test_wrapper(self):
        folder = tempfile.mkdtemp()
        version = loop.wrapper(folder, "se_m_k", loop.PROBES["m"], loop.model_of({"a": {"mean": 1.0, "spread": 0.2, "z": 3.0}}, True))
        self.assertEqual(version["design"], "se_m_k")
        plug.install()
        learner = plug.make(version)
        self.assertEqual((learner.START, learner.MODE, learner.SEARCH), ("m", "start", False))
        self.assertEqual(learner.model["expectation"], {"a": {"mean": 1.0, "spread": 0.2}})


class TestReading(unittest.TestCase):
    def test_a_panel_measured_in_several_jobs(self):
        from rsi6.experiments import read_ideas
        folder = tempfile.mkdtemp()
        paths = []
        for job, seeds in enumerate((range(1, 5), range(5, 9))):
            runs = []
            for c in ("k1", "k2"):
                for seed in seeds:
                    for name, acq, cpu in (("a", 0.5, 1.0 + job), ("b", 0.5 + 0.01 + 0.001 * seed, 1.1 + job)):
                        runs.append({"learner": name, "category": c, "seed": seed, "untrained": 0.4, "acquired": acq,
                                     "gain": acq - 0.4, "cpu": {"acquire": cpu, "apply": 0.0}, "error": None})
            data = {"budget": {"train": 40.0}, "categories": ["k1", "k2"], "seeds": list(seeds),
                    "learners": {"a": {"x": 1}, "b": {"x": 2}}, "runs": runs}
            paths.append(os.path.join(folder, f"job{job}.json"))
            with open(paths[-1], "w") as handle:
                json.dump(data, handle)
        r = read_ideas.pair(",".join(paths), paths, "a", "b", ["k1", "k2"])
        self.assertEqual(r["deciding"]["runs"], 16)
        self.assertAlmostEqual(r["deciding"]["mean_change"]["acquired"], 0.0145, places=9)
        self.assertAlmostEqual(r["deciding"]["cpu"]["ratio"], (1.1 + 2.1) / (1.0 + 2.0))
        self.assertEqual(r["deciding"], r["confirmation"])
        self.assertTrue(r["supported"])


if __name__ == "__main__":
    unittest.main()
