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


def model(ends, threshold=None, gate=None):
    return loop.model_of(ends, None if threshold is None else {"threshold": threshold}, gate)


def acquire(learner, limit=60000.0, seed=2):
    return learner.acquire(problems(limit), np.random.default_rng(seed), None)


class TestLearner(unittest.TestCase):
    def setUp(self):
        lay = base.Layout(problems(1e9)[0], D1)
        self.names, self.p0 = lay.names, lay.prior(D1)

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
            self.assertNotIn("first_check", report)
            json.dumps(report)

    def test_blank_gate_is_the_incumbents_rule(self):
        self.assertEqual(learner_se.decide(None, {"held": 0.25})[0], "learned")
        self.assertEqual(learner_se.decide(None, {"held": 0.0})[0], "start")
        self.assertEqual(learner_se.decide(None, {"held": -0.5})[0], "start")
        cap, _, report = acquire(learner_se.SelfExpecting(D1))
        self.assertEqual(report["decision"], "learned" if report["evidence"]["held"] > 0 else "start")
        self.assertEqual(cap["learned"], report["decision"] == "learned")
        self.assertLessEqual(report["evidence"]["n_extra"], learner_se.EXTRA)
        self.assertEqual(len(report["signs"]["extra"]), report["evidence"]["n_extra"])

    def test_gate_of_a_model(self):
        gate = {"features": ["pooled", "rounds"], "learned": {"intercept": -0.01, "coef": [0.1, 0.0]}}
        self.assertEqual(learner_se.decide(gate, {"held": -1.0, "pooled": 0.2, "rounds": 1.0})[0], "learned")
        self.assertEqual(learner_se.decide(gate, {"held": 1.0, "pooled": 0.05, "rounds": 1.0})[0], "start")

    def test_the_first_check_and_the_rule(self):
        name = self.names[0]
        end = {name: float(self.p0[0]) - 2.0}
        cap, _, report = acquire(with_model(model([end]), START="m", MODE="start")(D1))
        self.assertEqual(report["start"], "m")
        self.assertAlmostEqual(cap["weights"][name], end[name])
        self.assertEqual(report["first_check"]["tried"], [0])
        self.assertEqual(report["first_check"]["evidence"], report["expectation_evidence"])
        self.assertEqual(acquire(with_model(model([end], threshold=2.0))(D1))[2]["start"], "p0")      # no evidence reaches 2
        self.assertEqual(acquire(with_model(model([end], threshold=-1.0))(D1))[2]["start"], "m")
        self.assertEqual(acquire(with_model(model([end]))(D1))[2]["start"], "p0")      # a model without a rule never starts there
        kept = acquire(with_model(model([end], threshold=-1.0), START="p0", MODE="learned")(D1))[2]
        self.assertEqual(kept["start"], "p0")                                    # told to keep the incumbent's start
        self.assertIn("first_check", kept)                                       # after making the check all the same

    def test_the_best_of_several_ends_and_ends_that_change_nothing(self):
        worse = {self.names[0]: float(self.p0[0]) + 5.0}                           # the soft cost with the wrong sign
        same = {"not a descriptor of this kind": 1.0}
        again = dict(worse)
        fine = {self.names[0]: float(self.p0[0]) - 1.0}
        report = acquire(with_model(model([same, worse, again, fine]), START="m", MODE="start")(D1))[2]
        self.assertEqual(report["first_check"]["ends"], 2)                       # one changes nothing, one is a repeat
        self.assertEqual(report["first_check"]["tried"], [1, 3])
        self.assertEqual(report["first_check"]["best"], 3)
        none = acquire(with_model(model([same], threshold=-1.0))(D1))[2]
        self.assertNotIn("first_check", none)
        self.assertEqual(none["start"], "p0")

    def test_the_first_check_stays_inside_its_share(self):
        ends = [{self.names[0]: float(self.p0[0]) - 0.1 * (k + 1)} for k in range(40)]
        ps = problems(20000.0)
        report = with_model(model(ends), START="p0", MODE="learned")(D1).acquire(ps, np.random.default_rng(2), None)[2]
        tried = len(report["first_check"]["tried"])
        self.assertGreater(tried, 0)
        self.assertLess(tried, 40)
        one = 4 * 8 * 5 + 8 + 1                                                   # the learner's estimate of one construction
        self.assertLessEqual((tried + 1) * one, learner_se.FIRST_SHARE * 20000.0)
        blank = learner_se.SelfExpecting(D1).acquire(problems(20000.0), np.random.default_rng(2), None)[2]
        self.assertLessEqual(report["iterations"], blank["iterations"])

    def test_no_search(self):
        cap, _, report = acquire(type("L", (learner_se.SelfExpecting,), {"SEARCH": False})(D1))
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
        cap = acquire(learner_se.SelfExpecting(D1))[0]
        P = problems(500.0, count=1)[0]
        self.assertTrue(P.well_formed(learner_se.SelfExpecting(D1).apply(cap, P, np.random.default_rng(3))))

    def test_a_changed_model_file_is_refused(self):
        cls = with_model(model([]))
        with open(cls.MODEL, "ab") as handle:
            handle.write(b" ")
        with self.assertRaises(ValueError):
            cls(D1)


def row(kind, seed, probe, acquired, weights=None, evidence=None, e_m=None, best=None, untrained=0.5):
    start = "m" if probe in ("m", "m_learned") else "p0"
    mode = {"learned": [None, "learned", True], "m": ["m", "start", False], "m_learned": ["m", "learned", True],
            "p_learned": ["p0", "learned", True], "d1": None}[probe]
    weights = weights or {"a": 0.0}
    report = {"start": start, "decision": "start" if probe == "m" else "learned", "weights": weights, "mode": mode,
              "start_weights": {name: (-1.0 if name == "opt:dsoft" else 0.0) for name in weights}}
    if evidence is not None:
        report["evidence"] = evidence
    if e_m is not None:
        report["expectation_evidence"] = e_m
        report["first_check"] = {"ends": 2, "tried": [0, 1], "best": best, "evidence": e_m}
    if probe == "d1":
        report = {"learned": True}
    return {"probe": probe, "category": kind, "seed": seed, "untrained": untrained, "acquired": acquired,
            "cpu": {"acquire": 1.0, "apply": 0.1}, "report": report, "error": None}


def blank_rows(rng, kinds=("k1", "k2", "k3"), n=24):
    """k1 and k2 move ``a`` to +1 and ``b`` to their own place; k3's learning does not pay."""
    rows = []
    for kind in kinds:
        for seed in range(n):
            b = {"k1": 1.5, "k2": -1.5}.get(kind, 0.0)
            weights = {"opt:dsoft": -1.0 + 0.3 * rng.standard_normal(), "a": 1.0 + 0.3 * rng.standard_normal(),
                       "b": b + 0.3 * rng.standard_normal()}
            gain = (-0.01 if kind == "k3" else 0.05) + 0.01 * rng.standard_normal()
            pooled = float(np.clip(gain * 10 + 0.2 * rng.standard_normal(), -1, 1))
            rows.append(row(kind, seed, "learned", 0.5 + gain, weights, {"pooled": pooled, "held": pooled, "rounds": 1.5}))
    return rows


class TestConsolidate(unittest.TestCase):
    def test_ends(self):
        rows = blank_rows(np.random.default_rng(0))
        found = consolidate.ends(rows)
        self.assertEqual({k: v["verified"] for k, v in found["kinds"].items()}, {"k1": True, "k2": True, "k3": False})
        self.assertEqual(sorted(found["ends"]), ["k1", "k2"])                     # a kind whose learning did not pay has no end
        self.assertEqual(sorted(found["ends"]["k1"]), ["a", "b"])                 # the soft cost's weight did not move
        self.assertAlmostEqual(found["ends"]["k1"]["a"], 1.0, delta=0.2)
        self.assertAlmostEqual(found["ends"]["k2"]["b"], -1.5, delta=0.2)
        self.assertEqual(sorted(found["order"]), ["k1", "k2"])
        self.assertEqual(sorted(consolidate.ends(rows, leave_out=("k2",))["ends"]), ["k1"])

    def test_gate(self):
        rows = blank_rows(np.random.default_rng(1))
        gate = consolidate.fit_gate(consolidate.gate_rows(rows), features=("pooled",))
        self.assertGreater(gate["learned"]["coef"][0], 0.0)
        self.assertGreater(consolidate.predict(gate, {"pooled": 0.9}), 0.0)
        self.assertLess(consolidate.predict(gate, {"pooled": -0.9}), 0.0)
        self.assertEqual(gate["kinds"], ["k1", "k2", "k3"])

    def test_start_rule(self):
        pays = [("k1", e, 0.5, 0.5 + (0.05 if e >= 0.5 else -0.05)) for e in (-0.5, 0.0, 0.25, 0.5, 1.0) for _ in range(5)]
        self.assertEqual(consolidate.start_rule(pays)["threshold"], 0.5)
        self.assertGreater(min(consolidate.THRESHOLDS), 0.0)                      # never on a tie or against the evidence
        never = [("k1", e, 0.5, 0.4) for e in (-0.5, 0.0, 0.5, 1.0)]
        self.assertIsNone(consolidate.start_rule(never)["threshold"])


class TestLoop(unittest.TestCase):
    KINDS = ("k1", "k2", "k3", "k4", "k5")

    def rows(self):
        """The first check's best end pays on k4 and k5 (it is k1's end there), costs on k3, and changes nothing on
        k1 and k2."""
        rng = np.random.default_rng(3)
        rows = blank_rows(rng, kinds=self.KINDS)
        learned = {(r["category"], r["seed"]): r for r in rows}
        ev = {"pooled": 0.5, "held": 0.5, "rounds": 1.5}
        for kind in self.KINDS:
            for seed in range(24):
                b = learned[(kind, seed)]
                kept = row(kind, seed, "p_learned", b["acquired"] - 0.002, evidence=b["report"]["evidence"], best=0)
                if kind in ("k4", "k5"):                                      # the end is better, and learning adds to it
                    e_m, at_m = 1.0, 0.54
                    moved = row(kind, seed, "m_learned", max(at_m, b["acquired"]) + 0.01, evidence=ev, e_m=e_m, best=0)
                elif kind == "k3":                                            # the end is worse, and learning does not mend it
                    e_m, at_m = -0.5, 0.47
                    moved = row(kind, seed, "m_learned", at_m, evidence=ev, e_m=e_m, best=0)
                else:                                                         # the end changes nothing
                    e_m, at_m = 0.0, 0.5
                    moved = row(kind, seed, "m_learned", kept["acquired"], evidence=b["report"]["evidence"], e_m=e_m, best=0)
                kept["report"]["expectation_evidence"] = e_m
                rows += [row(kind, seed, "d1", b["acquired"] - 0.001), row(kind, seed, "m", at_m, e_m=e_m, best=0), moved, kept]
        return rows

    def test_make_and_evaluate(self):
        rows = self.rows()
        orders = {kind: [k for k in ("k1", "k2") if k != kind] for kind in self.KINDS}
        made, notes = loop.make(rows, orders)
        self.assertEqual(notes["paid"], {"k1": ["k4", "k5"]})                     # on k3 it was the best and did not pay
        self.assertEqual(notes["order"][0], "k1")
        self.assertEqual(len(made["ends"]), 4)                                    # every kind but k3 is verified
        self.assertEqual(made["start"]["threshold"], 1.0)                         # the strictest of the thresholds that tie
        self.assertEqual(sorted(made["gate"]), ["features", "learned"])
        self.assertEqual(loop.canonical(made), loop.canonical(json.loads(loop.canonical(made))))
        table = loop.evaluate(rows)
        self.assertGreater(table["k4"]["mean"], 0.005)                            # believed: the end, and what was learned from it
        self.assertEqual(table["k4"]["believed"], 24)
        self.assertEqual(table["k3"]["believed"], 0)                              # below the threshold: the incumbent's start
        self.assertEqual(table["k1"]["believed"], 0)
        self.assertGreater(table["all"]["mean_of_kinds"], 0.0)
        self.assertIsNotNone(table["all"]["against_d1"])

    def test_the_tested_panel_is_refused(self):
        for kind in loop.HELD:
            with self.assertRaises(SystemExit):
                loop._open([kind])

    def test_wrapper(self):
        folder = tempfile.mkdtemp()
        version = loop.wrapper(folder, "se_m_k", loop.PROBES["m"], loop.model_of([{"a": 1.0}]))
        self.assertEqual(version["design"], "se_m_k")
        plug.install()
        learner = plug.make(version)
        self.assertEqual((learner.START, learner.MODE, learner.SEARCH), ("m", "start", False))
        self.assertEqual(learner.model["ends"], [{"a": 1.0}])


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
