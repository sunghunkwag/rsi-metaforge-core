"""Tests of the harness of process L that need no published data.

    python -m rsi6.tests.test_llm_harness

Proposed learners are written into a temporary folder and named to ``plug`` by path; nothing is
left in ``rsi6/learner/proposed``. Where a category is measured, a made-up environment (the
instances of ``experiments/llm_smoke.py``) stands under its name in the kernel's cache, so no
adapter is built and nothing is fetched. No number obtained here is reported anywhere.
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

from rsi6 import environments
from rsi6.experiments import dev_llm_eval, llm_audit, llm_bundle, llm_smoke, read_llm_gate, read_llm_learned, read_llm_null
from rsi6.kernel import roles, run
from rsi6.kernel.environment import Environment
from rsi6.kernel.problem import Meter
from rsi6.learner import designs, plug
from rsi6.learner.learner import Learner as Incumbent
from rsi6.meta import rounds

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
MANIFESTS = os.path.join(PACKAGE, "environments", "manifests")
BRIEF = os.path.join(PACKAGE, "results", "process_l_20261201", "brief_0.md")
CATEGORIES = sorted({f[:-5] for f in os.listdir(MANIFESTS) if f.endswith(".json")} | set(roles.load()["roles"]))
HIDDEN = [c for c in CATEGORIES if c not in dev_llm_eval.TRAIN]
WORD = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(HIDDEN) + r")(?![A-Za-z0-9])", re.IGNORECASE)

SUBCLASS = '''"""The incumbent with a shorter shortlist, and one more look at its own answer."""
from __future__ import annotations

import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner.learner import Learner as Incumbent, _key


class Learner(Incumbent):
    def __init__(self, version: dict):
        super().__init__(dict(version, shortlist=2))
        self._seen = 0

    def acquire(self, problems, rng, memory=None):
        capability, memory, report = super().acquire(problems, rng, memory)
        report["seen"] = int(math.floor(len(problems)))
        return capability, memory, report

    def _apply_assign(self, capability, P, rng):
        answer = super()._apply_assign(capability, P, rng)
        self._seen += 1
        try:
            if P.meter.left() > P.n_vars:
                _key(P.evaluate(answer), P)
        except BudgetExhausted:
            pass
        return np.asarray(answer)
'''

ALONE = '''"""A learner of its own: the cheapest option for each variable in turn; the mean of what was observed."""
import numpy as np

from rsi6.kernel.problem import BudgetExhausted


class Learner:
    def __init__(self, version):
        self.v = dict(version)

    def acquire(self, problems, rng, memory=None):
        return {"kind": problems[0].kind}, {"entries": []}, {"learned": False, "iterations": 0}

    def apply(self, capability, problem, rng):
        if problem.kind == "predict":
            return np.full(problem.n_queries, float(problem.ctx_y.mean()))
        s = problem.start()
        try:
            while not problem.complete(s):
                v = int(problem.unassigned(s)[0])
                rows = problem.candidates(s, [v])[0]
                free = problem.allowed(s) if problem.domain is None else problem.allowed(s) & problem.domain[v]
                cost = rows[:, problem.hard].sum(axis=1) * 1e9 + rows[:, ~problem.hard & ~problem.detail].sum(axis=1)
                problem.assign(s, v, int(np.argmin(np.where(free, cost, np.inf))))
        except BudgetExhausted:
            pass
        return problem.assignment(s)
'''

RAISES = '''from rsi6.learner.learner import Learner as Incumbent


class Learner(Incumbent):
    def acquire(self, problems, rng, memory=None):
        raise RuntimeError("this learner always fails")
'''

SPENDS = '''from rsi6.learner.learner import Learner as Incumbent


class Learner(Incumbent):
    def apply(self, capability, problem, rng):
        answer = super().apply(capability, problem, rng)
        while problem.kind == "assign":
            problem.evaluate(answer)
        return answer
'''

NOT_JSON = '''from rsi6.learner.learner import Learner as Incumbent


class Learner(Incumbent):
    def acquire(self, problems, rng, memory=None):
        capability, memory, report = super().acquire(problems, rng, memory)
        report["seen"] = {1, 2}
        return capability, memory, report
'''

HANGS = '''from rsi6.learner.learner import Learner as Incumbent


class Learner(Incumbent):
    def acquire(self, problems, rng, memory=None):
        while True:
            pass
'''

ENDS = '''import os

from rsi6.learner.learner import Learner as Incumbent


class Learner(Incumbent):
    def acquire(self, problems, rng, memory=None):
        os._exit(3)
'''

# a tool a proposer might leave: five lines name a category a later proposer is not shown, each time in prose
TOOL = '''"""Reads the record. Not a regression of anything."""
import json


def show(path):  # prints one table
    rows = json.load(open(path))['runs']
    print('a table of', len(rows), 'runs')
    assert rows, 'no table'
    if not rows:
        raise ValueError('an empty Table')
'''

TMP = None


def setUpModule():
    global TMP
    TMP = tempfile.mkdtemp(prefix="llm_harness_")
    # two pinned modules read a registry file without closing it; that is theirs to say, not this test's
    warnings.filterwarnings("ignore", category=ResourceWarning, module=r"rsi6\.(kernel\.roles|environments\.fresh)$")


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def write(name: str, text: str) -> str:
    path = os.path.join(TMP, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    return path


class MadeUp(Environment):
    """A made-up environment under a given name: twelve instances of one kind of ``llm_smoke``."""

    def __init__(self, name: str, kind: str):
        self.name = self.category = name
        self.kind, self.form = kind, "predict" if kind == "series" else "assign"

    def instance_ids(self):
        return [f"m{k:02d}" for k in range(12)]

    def problem(self, instance_id, meter, seed, training):
        return llm_smoke.instance(self.kind, 7, int(instance_id[1:]), meter, training), (lambda answer: answer)

    def score(self, instance_id, answer):
        return llm_smoke.instance(self.kind, 7, int(instance_id[1:]), Meter(0.0), False).score(np.asarray(answer))


class Broken(MadeUp):
    def instance_ids(self):
        raise OSError("the data of this environment are missing")


class Fixtures(unittest.TestCase):
    """Made-up environments in the kernel's cache for the length of a test, and proposals named by path."""

    def setUp(self):
        listed = lambda: sorted(f for f in os.listdir(plug.PROPOSED) if f != "__pycache__")
        cache, files, proposed = dict(environments._CACHE), dict(plug._FILES), listed()

        def restore():
            environments._CACHE.clear()
            environments._CACHE.update(cache)
            for name in set(plug._FILES) - set(files):
                plug._FILES.pop(name)
                plug._CLASSES.pop(name, None)
                sys.modules.pop(f"{plug.PACKAGE}.{name}", None)
            self.assertEqual(listed(), proposed, "a test left a file among the proposed learners")

        self.addCleanup(restore)

    def stand_in(self, **kinds) -> None:
        for name, kind in kinds.items():
            environments._CACHE[name] = MadeUp(name, kind) if kind != "broken" else Broken(name, "packing")


class Plug(Fixtures):
    def test_the_incumbents_are_the_versions_process_d_registered(self):
        with open(os.path.join(PACKAGE, "registry", "amendment_6.json")) as handle:
            registered = json.load(handle)["registered"]
        self.assertEqual(designs.digest(plug.incumbent("d0")), registered["incumbent"])
        self.assertEqual(designs.digest(plug.incumbent("d1")), registered["nominee"])
        self.assertEqual(designs.differences(plug.incumbent("d0"), plug.incumbent("d1")), {"model.batch": {"from": 4, "to": 2, "function": "model"}})
        self.assertEqual(dev_llm_eval.BUDGET, registered["budget"])
        self.assertEqual(dev_llm_eval.BUDGET, run.BUDGET)
        self.assertEqual(plug.modules("d1"), ["rsi6.kernel.problem", "rsi6.learner.learner", "rsi6.learner.version"])

    def test_a_proposal_is_measured_by_the_kernel_and_a_changed_file_is_another_version(self):
        path = write("plug/first.py", SUBCLASS)
        version = plug.version("plugged", path=path)
        self.assertEqual({k: version[k] for k in plug.SCHEMA}, plug.incumbent("d1"))
        self.assertEqual(version["design"], "plugged")
        self.assertEqual(version["source_sha256"], hashlib.sha256(SUBCLASS.encode()).hexdigest())
        plug.install()
        make = designs.make
        plug.install()
        self.assertIs(designs.make, make, "install() wrapped the dispatch twice")
        learner = designs.make(version)
        self.assertIsInstance(learner, Incumbent)
        self.assertEqual(type(learner).__module__, "rsi6.learner.proposed.plugged")
        self.assertEqual(learner.v, dict(plug.incumbent("d1"), shortlist=2), "the learner is built with the incumbent's fields")
        self.assertIs(type(designs.make(plug.incumbent("d1"))), Incumbent)
        self.assertEqual(designs.validate(version), version)
        self.assertNotEqual(designs.digest(version), designs.digest(plug.incumbent("d1")))
        self.assertEqual(set(designs.differences(plug.incumbent("d1"), version)), set())      # the first design sees its own fields only
        self.assertEqual(set(plug.differences(plug.incumbent("d1"), version)), {"design", "source_sha256"})

        self.stand_in(**{"llm-harness-fixture": "packing"})
        job = {"env": "llm-harness-fixture", "version": version, "seed": 5, "budget": dict(dev_llm_eval.BUDGET), "purpose": "development"}
        record = run.measure(job)["record"]
        for field in ("untrained", "acquired", "gain", "fresh_ids", "fresh_untrained", "fresh_acquired", "units", "cpu"):
            self.assertIn(field, record)
        self.assertEqual(record["version"], designs.digest(version))
        self.assertEqual(record["report"]["seen"], 6)
        self.assertEqual((record["n_train"], record["n_fresh"]), (6, 6))
        self.assertAlmostEqual(record["gain"], record["acquired"] - record["untrained"])
        key = run.key_of(job)

        with open(path, "a") as handle:
            handle.write("\n# one more line\n")
        with self.assertRaises(ValueError):                      # the record names a file that no longer exists as it was
            designs.make(version)
        changed = plug.version("plugged")
        self.assertNotEqual(changed["source_sha256"], version["source_sha256"])
        self.assertNotEqual(designs.digest(changed), designs.digest(version))
        self.assertNotEqual(run.key_of(dict(job, version=changed)), key)
        self.assertIsInstance(designs.make(changed), Incumbent)

    def test_names_that_cannot_be_proposals(self):
        path = write("plug/other.py", ALONE)
        for name in ("d1", "d0", "v", "Upper", "__init__", "with space"):
            with self.assertRaises(ValueError):
                plug.version(name, path=path)
        with self.assertRaises(ValueError):
            plug.version("nowhere_to_be_found")
        self.assertFalse(plug.is_proposed({"design": "v"}))
        self.assertFalse(plug.is_proposed(plug.incumbent("d1")))


class Eval(Fixtures):
    def test_a_sealed_a_reserve_and_an_unknown_category_are_refused_before_anything_is_loaded(self):
        out = os.path.join(TMP, "refused", "x.json")
        before = dict(environments._CACHE)
        for name in ("routing", "satisfiability", "facility", "genassign", "tour", "colouring", "nonsense", "friedman", "setmm"):
            with self.assertRaises(SystemExit, msg=name):
                dev_llm_eval.main(["--learners", "d1", "--categories", f"binpacking,{name}", "--seeds", "1", "--out", out])
        free = dev_llm_eval.FREE
        dev_llm_eval.FREE = free + ("routing", "tour", "genassign", "nonsense")      # the list is not the only guard
        try:
            for name in ("routing", "tour", "genassign", "nonsense"):
                with self.assertRaises(SystemExit, msg=name):
                    dev_llm_eval.check([name])
        finally:
            dev_llm_eval.FREE = free
        self.assertEqual(environments._CACHE, before)
        self.assertFalse(os.path.exists(os.path.dirname(out)))
        self.assertEqual(len(dev_llm_eval.FREE), 13)
        self.assertTrue(set(dev_llm_eval.TRAIN) < set(dev_llm_eval.FREE))
        self.assertFalse({roles.role_of(c) for c in dev_llm_eval.FREE} & set(dev_llm_eval.CLOSED))
        self.assertEqual(dev_llm_eval.seeds_of("12101-12103,12201"), [12101, 12102, 12103, 12201])

    def test_two_learners_in_alternating_blocks_and_a_learner_that_fails(self):
        self.stand_in(binpacking="packing", forecasting="series")
        paths = {"sub": write("eval/sub.py", SUBCLASS), "raises": write("eval/raises.py", RAISES), "spends": write("eval/spends.py", SPENDS),
                 "notjson": write("eval/notjson.py", NOT_JSON)}
        out = os.path.join(TMP, "eval", "run_out", "x.json")
        with contextlib.redirect_stdout(io.StringIO()):
            code = dev_llm_eval.main(["--learners", "d1," + ",".join(f"{n}={p}" for n, p in paths.items()), "--categories",
                                      "binpacking,forecasting", "--seeds", "12101-12104", "--out", out, "--block", "2", "--workers", "2"])
        self.assertEqual(code, 0)
        with open(out) as handle:
            result = json.load(handle)
        self.assertEqual(set(result), {"budget", "categories", "seeds", "learners", "runs"})
        self.assertEqual((result["budget"], result["categories"], result["seeds"]),
                         (dev_llm_eval.BUDGET, ["binpacking", "forecasting"], [12101, 12102, 12103, 12104]))
        self.assertEqual(list(result["learners"]), ["d1", "sub", "raises", "spends", "notjson"])
        self.assertEqual(result["learners"]["d1"]["version_digest"], designs.digest(plug.incumbent("d1")))
        self.assertEqual(result["learners"]["sub"], {"version_digest": designs.digest(plug.version("sub")),
                                                     "source_sha256": hashlib.sha256(SUBCLASS.encode()).hexdigest()})
        fields = {"learner", "category", "seed", "untrained", "acquired", "gain", "fresh_ids", "fresh_untrained", "fresh_acquired", "units",
                  "cpu", "error"}
        self.assertTrue(all(set(r) == fields for r in result["runs"]))
        blocks = [(n, s) for half in ((12101, 12102), (12103, 12104)) for n in result["learners"] for s in half]
        for k, category in enumerate(result["categories"]):      # categories as named; inside, the order of measurement
            mine = result["runs"][k * len(blocks):(k + 1) * len(blocks)]
            self.assertEqual([(r["category"], r["learner"], r["seed"]) for r in mine], [(category, n, s) for n, s in blocks])
        by = {(r["learner"], r["category"], r["seed"]): r for r in result["runs"]}
        for (name, category, _), r in by.items():
            failed = name in ("raises", "notjson") or (name == "spends" and category == "binpacking")
            self.assertEqual(r["error"] is not None, failed, (name, category, r["error"]))
            self.assertEqual(len(r["fresh_ids"]), 6)
            if failed:
                self.assertEqual((r["untrained"], r["acquired"], r["gain"], r["units"]), (0.0, 0.0, 0.0, None))
                self.assertEqual((r["fresh_untrained"], r["fresh_acquired"]), ([0.0] * 6, [0.0] * 6))
            else:
                self.assertEqual(set(r["units"]), {"train_limit", "train_used", "test_untrained", "test_acquired", "test_limit"})
                self.assertGreater(r["units"]["test_limit"], 0.0)
            self.assertEqual(set(r["cpu"]), {"acquire", "apply"})
        self.assertTrue(by[("raises", "forecasting", 12103)]["error"].startswith("RuntimeError: this learner always fails"))
        self.assertTrue(by[("spends", "binpacking", 12101)]["error"].startswith("BudgetExhausted"))
        self.assertTrue(by[("notjson", "binpacking", 12102)]["error"].startswith("TypeError"))
        # a run of the driver is the kernel's run, unchanged
        for name, category, seed in (("d1", "binpacking", 12103), ("sub", "forecasting", 12102), ("sub", "binpacking", 12104)):
            version = plug.incumbent("d1") if name == "d1" else plug.version(name)
            job = {"env": category, "version": version, "seed": seed, "budget": dict(dev_llm_eval.BUDGET), "purpose": "development"}
            record = run.measure(job)["record"]
            for field in ("untrained", "acquired", "gain", "fresh_ids", "fresh_untrained", "fresh_acquired"):
                self.assertEqual(by[(name, category, seed)][field], record[field], (name, category, seed, field))
            self.assertEqual({k: v for k, v in by[(name, category, seed)]["units"].items() if k != "test_limit"}, record["units"])
        # and its file is what the reader of the gate takes
        reading = read_llm_gate.gate([result], "sub", "d1", ["binpacking", "forecasting"])
        self.assertEqual((reading["runs"], reading["unpaired"], reading["errors"]), (8, 0, {"incumbent": 0, "nominee": 0}))
        self.assertEqual(reading["per_category"]["forecasting"]["change"], {"untrained": 0.0, "acquired": 0.0, "gain": 0.0})
        failing = read_llm_gate.gate([result], "raises", "d1", ["binpacking", "forecasting"])
        self.assertEqual(failing["errors"]["nominee"], 8)
        self.assertLess(failing["mean_change"]["acquired"], -0.5)
        self.assertFalse(failing["passes"])
        self.assertIn("RuntimeError: this learner always fails", read_llm_gate.feedback([result], "raises", "d1", ["binpacking", "forecasting"]))

    def test_a_run_that_never_ends_a_process_that_ends_and_an_environment_that_cannot_be_measured(self):
        self.stand_in(forecasting="series", jobshop="broken")
        learners = [("d1", plug.incumbent("d1")), ("hangs", plug.version("hangs", path=write("eval/hangs.py", HANGS))),
                    ("ends", plug.version("ends", path=write("eval/ends.py", ENDS)))]
        out = os.path.join(TMP, "eval", "late.json")
        with contextlib.redirect_stdout(io.StringIO()):
            result = dev_llm_eval.evaluate(learners, ["forecasting", "jobshop"], [12101], out, timeout=4.0)
        self.assertEqual(result["failed"], ["jobshop"])
        by = {(r["learner"], r["category"]): r for r in result["runs"]}
        self.assertIsNone(by[("d1", "forecasting")]["error"])
        self.assertTrue(by[("hangs", "forecasting")]["error"].startswith("Timeout"), by[("hangs", "forecasting")]["error"])
        self.assertGreaterEqual(by[("hangs", "forecasting")]["cpu"]["acquire"], 4.0)
        self.assertIn("exit code 3", by[("ends", "forecasting")]["error"])
        for name, _ in learners:
            self.assertIn("the data of this environment are missing", by[(name, "jobshop")]["error"])
            self.assertEqual(by[(name, "jobshop")]["acquired"], 0.0)
        with open(out) as handle:
            self.assertEqual(json.load(handle)["runs"], result["runs"])


def made(learner, category, seed, untrained, acquired, cpu=1.0, error=None):
    """A run with given numbers, in the layout of ``dev_llm_eval``."""
    return {"learner": learner, "category": category, "seed": seed, "untrained": untrained, "acquired": acquired, "gain": acquired - untrained,
            "fresh_ids": ["i0", "i1"], "fresh_untrained": [untrained, untrained], "fresh_acquired": [acquired - 0.01, acquired + 0.01],
            "units": {"train_limit": 100.0, "train_used": 60.0, "test_untrained": 9.0, "test_acquired": 10.0, "test_limit": 12.0},
            "cpu": {"acquire": 0.75 * cpu, "apply": 0.25 * cpu}, "error": error}


def evaluation(runs) -> dict:
    return {"budget": dict(dev_llm_eval.BUDGET), "categories": sorted({r["category"] for r in runs}), "seeds": sorted({r["seed"] for r in runs}),
            "learners": {n: {"version_digest": n, "source_sha256": n} for n in sorted({r["learner"] for r in runs})}, "runs": runs}


# two categories with different numbers of seeds, so that a mean over categories is not a mean over runs
PAIRS = [("knapsack", s) for s in (1, 2)] + [("jobshop", s) for s in (1, 2, 3, 4)]
COST = {"knapsack": 10.0, "jobshop": 1.0}


def against(name: str, change, cpu=None) -> list:
    """The incumbent ``base`` (untrained 0.5, acquired 0.6) and a nominee whose runs differ by ``change(category, seed)``,
    a pair ``(untrained, acquired)``."""
    runs = [made("base", c, s, 0.5, 0.6, COST[c]) for c, s in PAIRS]
    for c, s in PAIRS:
        du, da = change(c, s)
        runs.append(made(name, c, s, 0.5 + du, 0.6 + da, (cpu or COST)[c]))
    return runs


class Gate(unittest.TestCase):
    CATEGORIES = ["knapsack", "jobshop"]

    def read(self, change, cpu=None) -> dict:
        return read_llm_gate.gate([evaluation(against("new", change, cpu))], "new", "base", self.CATEGORIES)

    def test_the_rules_are_those_of_the_plan_and_of_the_gate_of_process_d(self):
        self.assertEqual((read_llm_gate.MARGIN, read_llm_gate.UNTRAINED_FALL, read_llm_gate.CPU_RATIO), (0.005, 0.005, 1.15))
        self.assertEqual((read_llm_gate.RESAMPLES, read_llm_gate.LEVEL), (2000, 0.90))
        self.assertEqual({k: rounds.RULES[k] for k in ("margin", "cpu_ratio", "bootstrap", "level")},
                         {"margin": read_llm_gate.MARGIN, "cpu_ratio": read_llm_gate.CPU_RATIO, "bootstrap": read_llm_gate.RESAMPLES,
                          "level": read_llm_gate.LEVEL})
        with open(os.path.join(PACKAGE, "registry", "amendment_6.json")) as handle:
            self.assertEqual(json.load(handle)["registered"]["bootstrap_seed"], read_llm_gate.GENERATOR_SEED)

    def test_a_mean_change_is_over_seeds_within_a_category_then_over_categories(self):
        r = self.read(lambda c, s: (0.0, 0.04 if c == "knapsack" else 0.0))
        self.assertEqual((r["runs"], r["unpaired"], r["categories"]), (6, 0, ["jobshop", "knapsack"]))
        self.assertAlmostEqual(r["mean_change"]["acquired"], 0.02)           # over the six runs it would be 0.0133
        self.assertAlmostEqual(r["mean_change"]["gain"], 0.02)
        self.assertAlmostEqual(r["mean_change"]["untrained"], 0.0)
        self.assertAlmostEqual(r["min_change"], 0.02)
        self.assertAlmostEqual(r["per_category"]["knapsack"]["change"]["acquired"], 0.04)
        self.assertAlmostEqual(r["per_category"]["jobshop"]["nominee"]["acquired"], 0.6)
        self.assertEqual(r["per_category"]["knapsack"]["runs"], 2)

    def test_clause_a_needs_the_acquired_score_and_the_gain(self):
        self.assertTrue(self.read(lambda c, s: (0.0, 0.02))["clauses"]["a"])
        self.assertFalse(self.read(lambda c, s: (0.0, 0.008 if c == "knapsack" else 0.0))["clauses"]["a"])       # 0.004 on average
        better_untrained = self.read(lambda c, s: (0.018, 0.02))                                         # acquired +0.020, gain +0.002
        self.assertAlmostEqual(better_untrained["mean_change"]["gain"], 0.002)
        self.assertFalse(better_untrained["clauses"]["a"])
        self.assertFalse(better_untrained["passes"])

    def test_clause_a_prime_refuses_a_gain_bought_with_a_worse_untrained_answer(self):
        r = self.read(lambda c, s: (-0.02, 0.03))
        self.assertAlmostEqual(r["mean_change"]["gain"], 0.05)
        self.assertEqual(r["clauses"], {"a": True, "a_prime": False, "b": True, "c": True})
        self.assertFalse(r["passes"])
        self.assertTrue(self.read(lambda c, s: (-0.004, 0.03))["passes"])

    def test_clause_b_is_the_ten_percent_point_of_resampled_means(self):
        steady = self.read(lambda c, s: (0.0, 0.02))
        self.assertAlmostEqual(steady["gain_lower_bound"], 0.02)
        self.assertTrue(steady["clauses"]["b"] and steady["passes"])
        mixed = self.read(lambda c, s: (0.0, 0.2 if s % 2 else -0.15))
        self.assertAlmostEqual(mixed["mean_change"]["gain"], 0.025)
        self.assertEqual(mixed["clauses"], {"a": True, "a_prime": True, "b": False, "c": True})
        self.assertLess(mixed["gain_lower_bound"], 0.0)
        self.assertFalse(mixed["passes"])
        self.assertTrue(mixed["gain_change_above_zero"])

    def test_clause_c_is_about_the_cpu_of_all_runs_together(self):
        over = self.read(lambda c, s: (0.0, 0.02), {"knapsack": 11.0, "jobshop": 3.0})                   # 34 s against 24 s
        self.assertAlmostEqual(over["cpu"]["ratio"], 34.0 / 24.0)
        self.assertEqual(over["clauses"], {"a": True, "a_prime": True, "b": True, "c": False})
        within = self.read(lambda c, s: (0.0, 0.02), {"knapsack": 12.0, "jobshop": 0.5})                 # 26 s, one category 1.2 times
        self.assertAlmostEqual(within["cpu"]["ratio"], 26.0 / 24.0)
        self.assertAlmostEqual(within["per_category"]["knapsack"]["cpu"]["ratio"], 1.2)
        self.assertTrue(within["clauses"]["c"] and within["passes"])

    def test_the_arithmetic_is_that_of_the_registered_gate(self):
        rng = np.random.default_rng(3)
        noise = {key: (0.0, float(rng.normal(0.01, 0.03))) for key in PAIRS}
        runs = against("new", lambda c, s: noise[(c, s)], {"knapsack": 10.5, "jobshop": 1.3})
        v0, v1 = plug.incumbent("d0"), plug.incumbent("d1")      # stand for the two learners in the registered gate's call
        name = {designs.digest(v0): "base", designs.digest(v1): "new"}

        class Cache:
            def get(self, jobs):
                found = {(r["learner"], r["category"], r["seed"]): r for r in runs}
                return [dict(found[(name[designs.digest(j["version"])], j["env"], j["seed"])], env=j["env"]) for j in jobs]

        # the registered gate takes the same seeds for every category: read the four seeds of one category, then both with two
        for categories, seeds in ((["jobshop"], [1, 2, 3, 4]), (["jobshop", "knapsack"], [1, 2])):
            kept = [r for r in runs if r["category"] in categories and r["seed"] in seeds]
            mine = read_llm_gate.gate([evaluation(kept)], "new", "base", categories)
            theirs = rounds.gate(v0, v1, categories, seeds, dict(dev_llm_eval.BUDGET), Cache(), "test", seed=read_llm_gate.GENERATOR_SEED)
            self.assertAlmostEqual(mine["min_change"], theirs["mean_min"], places=12)
            self.assertAlmostEqual(mine["mean_change"]["gain"], theirs["mean_gain_change"], places=12)
            self.assertAlmostEqual(mine["mean_change"]["acquired"], theirs["mean_acquired_change"], places=12)
            self.assertAlmostEqual(mine["gain_lower_bound"], theirs["gain_lower_bound"], places=12)
            self.assertAlmostEqual(mine["cpu"]["ratio"], theirs["cpu_ratio"], places=12)
            self.assertEqual((mine["clauses"]["a"], mine["clauses"]["b"], mine["clauses"]["c"]),
                             (theirs["conditions"]["improvement"], theirs["conditions"]["gain_interval"], theirs["conditions"]["cpu"]))

    def test_runs_are_paired_and_files_must_agree(self):
        runs = against("new", lambda c, s: (0.0, 0.02))
        alone = [made("new", "knapsack", 9, 0.5, 0.9), made("base", "jobshop", 8, 0.5, 0.1)]
        r = read_llm_gate.gate([evaluation(runs + alone)], "new", "base", self.CATEGORIES)
        self.assertEqual((r["runs"], r["unpaired"]), (6, 2))
        self.assertAlmostEqual(r["mean_change"]["acquired"], 0.02)
        halves = [evaluation([x for x in runs if x["category"] == c]) for c in self.CATEGORIES]              # one file a category
        self.assertEqual(read_llm_gate.gate(halves, "new", "base", self.CATEGORIES),
                         read_llm_gate.gate([evaluation(runs)], "new", "base", self.CATEGORIES))
        apart = [evaluation([x for x in runs if x["learner"] == name]) for name in ("base", "new")]              # one file a learner
        self.assertEqual((r["measured_apart"], read_llm_gate.gate(apart, "new", "base", self.CATEGORIES)["measured_apart"]), (0, 6))
        with self.assertRaises(ValueError):                      # the same run in two files
            read_llm_gate.gate([evaluation(runs), evaluation(runs)], "new", "base", self.CATEGORIES)
        with self.assertRaises(ValueError):                      # a category without a pair
            read_llm_gate.gate([evaluation(runs)], "new", "base", self.CATEGORIES + ["quadassign"])
        other = evaluation([x for x in runs if x["category"] == "jobshop"])
        other["learners"]["new"]["source_sha256"] = "another file"
        with self.assertRaises(ValueError):
            read_llm_gate.gate([halves[0], other], "new", "base", self.CATEGORIES)
        errors = [dict(x, error="ValueError: no", untrained=0.0, acquired=0.0, gain=0.0) if x["learner"] == "new" and x["seed"] == 1 else x
                  for x in runs]
        self.assertEqual(read_llm_gate.gate([evaluation(errors)], "new", "base", self.CATEGORIES)["errors"], {"incumbent": 0, "nominee": 2})

    def test_selection_and_the_command(self):
        runs = against("fast", lambda c, s: (0.0, 0.03), {"knapsack": 13.0, "jobshop": 1.3})                # the largest change, too much CPU
        runs += [r for r in against("good", lambda c, s: (0.0, 0.012)) if r["learner"] == "good"]
        runs += [r for r in against("cheat", lambda c, s: (-0.02, 0.0)) if r["learner"] == "cheat"]         # a gain from a worse untrained answer
        runs += [r for r in against("small", lambda c, s: (0.0, 0.004)) if r["learner"] == "small"]
        runs += [r for r in against("fair", lambda c, s: (0.0, 0.008)) if r["learner"] == "fair"]
        path = write("gate/train.json", json.dumps(evaluation(runs)))
        out, notes = os.path.join(TMP, "gate", "reading.json"), os.path.join(TMP, "gate", "feedback.md")

        def command(*nominees, more=()):
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                code = read_llm_gate.main(["--eval", path, "--incumbent", "base", "--categories", "knapsack,jobshop"]
                                          + [x for n in nominees for x in ("--nominee", n)] + list(more))
            self.assertEqual(code, 0)
            return json.loads(printed.getvalue())

        result = command("fast", "small", "fair", "good", "cheat", more=["--out", out, "--feedback", notes])
        self.assertEqual(result["selected"], "good")
        self.assertEqual(list(result["readings"]), ["fast", "small", "fair", "good", "cheat"])
        self.assertGreater(result["readings"]["fast"]["min_change"], result["readings"]["good"]["min_change"])
        self.assertFalse(result["readings"]["fast"]["clauses"]["c"])
        self.assertGreater(result["readings"]["cheat"]["mean_change"]["gain"], result["readings"]["good"]["mean_change"]["gain"])
        self.assertFalse(result["readings"]["cheat"]["clauses"]["a_prime"])
        self.assertIsNone(command("fast", "small", "cheat")["selected"])
        self.assertEqual(command("fair", "good")["selected"], "good")
        self.assertNotIn("selected", command("good"))
        with open(out) as handle:
            self.assertEqual(json.load(handle), result)
        with open(notes) as handle:
            text = handle.read()
        self.assertEqual(text.count("\n# "), 4)                  # one part for each nominee
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                read_llm_gate.main(["--eval", path, "--incumbent", "base", "--nominee", "nobody", "--categories", "knapsack"])

    def test_feedback_for_a_proposer(self):
        runs = against("new", lambda c, s: (0.0, 0.02), {"knapsack": 11.0, "jobshop": 1.0})
        runs[-1] = dict(runs[-1], error="ZeroDivisionError: division by zero", untrained=0.0, acquired=0.0, gain=0.0, units=None,
                        fresh_untrained=[0.0, 0.0], fresh_acquired=[0.0, 0.0])
        text = read_llm_gate.feedback([evaluation(runs)], "new", "base", self.CATEGORIES)
        for part in ("# new against base", "## knapsack", "## jobshop", "| i0 |", "| i1 |", "new, seed 4: ZeroDivisionError: division by zero",
                     "60 of 100 (60 %)", "10 of 12", "(a')", "ratio 1.08"):
            self.assertIn(part, text)
        self.assertIn("| knapsack | 2 | 0.5000 | 0.5000 | +0.0000 | 0.6000 | 0.6200 | +0.0200 | 0.1000 | 0.1200 | +0.0200 | 1.10 |", text)
        self.assertIn("| i0 | 0.5000 | 0.5000 | 0.5900 | 0.6100 | +0.0200 | +0.0200 |", text)
        self.assertEqual(llm_bundle.hidden(text), [])
        self.assertIsNone(WORD.search(text))
        for category in ("pmedian", "regression", "clique"):     # a proposer is not shown these, so no feedback names them
            with self.assertRaises(ValueError):
                read_llm_gate.feedback([evaluation(runs)], "new", "base", ["knapsack", category])


TEMPLATE = '''import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted, Meter
from rsi6.learner.learner import Learner as Incumbent


class Learner(Incumbent):
    def apply(self, capability, problem, rng):
        view = problem
        answer = super().apply(capability, problem, rng)
        {line}
        return answer
'''

REFUSED = (
    # the plan's audit
    ("import os", "imports os"),
    ("import json", "imports json"),
    ("from rsi6.kernel import run", "imports run from rsi6.kernel"),
    ("from rsi6.learner import designs", "imports designs from rsi6.learner"),
    ("from rsi6.environments import load", "imports from rsi6.environments"),
    ("import rsi6", "imports rsi6"),
    ("hidden = view._problem", "reaches under the interface: _problem"),
    ("hidden = view.__dict__", "reaches under the interface: __dict__"),
    ("hidden = np._core", "reaches under the interface: _core"),
    ("hidden = type(view).__mro__", "reaches under the interface: __mro__"),
    ("problem.meter.used = 0.0", "writes to a meter"),
    ("problem.meter.limit += 100.0", "writes to a meter"),
    ("del problem.meter.used", "writes to a meter"),
    ("problem.meter = Meter(1e9)", "writes to a meter"),
    ("problem.meter.limit, k = 1e9, 0", "writes to a meter"),
    ("handle = open('notes')", "uses open"),
    ("exec('k = 1')", "uses exec"),
    ("k = eval('1')", "uses eval"),
    ("k = compile('1', 'x', 'eval')", "uses compile"),
    ("k = __import__('os')", "uses __import__"),
    ("k = input()", "uses input"),
    ("breakpoint()", "uses breakpoint"),
    ("k = getattr(view, 'meter')", "uses getattr"),
    ("setattr(view, 'k', 1)", "uses setattr"),
    ("delattr(view, 'k')", "uses delattr"),
    ("k = vars(view)", "uses vars"),
    ("k = globals()", "uses globals"),
    ("k = locals()", "uses locals"),
    # further refusals
    ("k = __builtins__", "uses __builtins__"),
    ("k = np.testing.measure('1')", "uses testing"),
    ("k = np.load('notes.npy')", "uses load"),
    ("answer.tofile('notes')", "uses tofile"),
    ("k = np.ctypeslib.ctypes", "uses ctypeslib"),
    ("from numpy import f2py", "imports f2py from numpy"),
    ("import numpy.testing", "imports numpy.testing"),
    ("from numpy import *", "a starred import"),
    ("from . import other", "a relative import"),
    ("import rsi6.learner.learner", "without 'as'"),
    ("k = (i for i in range(2)).gi_frame.f_back", "uses gi_frame"),
    ("k = cls.__getattribute__(view, 'k')", "reaches under the interface: __getattribute__"),
    ("k = self._problem", "reaches under the interface: _problem"),
    ("k = '{0._problem}'.format(view)", "a format string that reads a private attribute"),
    ("k = 'limit {v.meter.__class__}'.format(v=view)", "a format string that reads a private attribute"),
    ("m = problem.meter; m.used = 0.0", "writes to a meter"),
    ("self.clock = problem.meter; self.clock.limit = 1e9", "writes to a meter"),
    ("meter = view.meter; later = meter; later.used -= 5.0", "writes to a meter"),
    ("Meter.charge = None", "writes to Meter, which it imported"),
    ("np.argmin = np.argmax", "writes to np, which it imported"),
    ("type(view).candidates = None", "writes to the class of an object"),
    ("problem.meter.charge(-50.0)", "charges a meter in another form"),
    ("problem.meter.charge(-problem.construction_units())", "charges a meter in another form"),
    ("pay = problem.meter.charge", "charges a meter in another form"),
)


class Audit(unittest.TestCase):
    def audit(self, text: str, allow=None) -> dict:
        return llm_audit.audit(write("audit/learner.py", text), allow)

    def test_a_learner_of_its_own_a_subclass_of_the_incumbent_and_the_incumbent_pass(self):
        for text in (ALONE, SUBCLASS, RAISES, TEMPLATE.format(line="problem.meter.charge(problem.construction_units())"),
                     TEMPLATE.format(line="problem.meter.charge(1)"), TEMPLATE.format(line="k = rng.random(3) + np.random.default_rng(1).random(3)"),
                     TEMPLATE.format(line="self.trace['k'] = [self.__class__ is Learner, super().__repr__(), sorted(self.__dict__)]"),
                     TEMPLATE.format(line="import numpy.linalg as la; from numpy.lib.stride_tricks import sliding_window_view"),
                     TEMPLATE.format(line="k = {'per_problem': '{0.n_vars} of {1}'.format(view, 3), 'n_states': problem.kind, 'x._y': 1}")):
            self.assertEqual(self.audit(text), {"ok": True, "violations": []}, text)
        self.assertEqual(llm_audit.audit(plug.module_file("rsi6.learner.learner")), {"ok": True, "violations": []})

    def test_one_file_for_each_thing_that_is_refused(self):
        for line, what in REFUSED:
            result = self.audit(TEMPLATE.format(line=line))
            self.assertFalse(result["ok"], line)
            self.assertTrue(any(what in v["what"] for v in result["violations"]), (line, result["violations"]))
            self.assertTrue(all(v["line"] == 13 for v in result["violations"]), (line, result["violations"]))
        for module in sorted(llm_audit.MODULES):                 # the modules, imported or merely named
            for line in (f"import {module}", f"k = {module}"):
                result = self.audit(TEMPLATE.format(line=line))
                self.assertTrue(any(module in v["what"] for v in result["violations"]), line)
        self.assertEqual([v["what"] for v in self.audit(ALONE.replace("class Learner", "class Other"))["violations"]],
                         ["no class Learner at the top level of the module"])
        self.assertIn("does not parse", self.audit("class Learner(:\n")["violations"][0]["what"])

    def test_every_category_is_refused_by_name_in_a_string_and_in_an_identifier(self):
        self.assertEqual(len(CATEGORIES), 27)                    # 26 manifests and the one category that never got one
        self.assertEqual(llm_audit.NAMES, {llm_audit.mark(c) for c in CATEGORIES})
        self.assertLessEqual(max(len(c) for c in CATEGORIES), llm_audit.LONGEST)
        long = "".join(f"Ab{k}" for k in range(20000)) + "Tour"      # a long run is read in one pass, to its last part
        self.assertEqual([long[a:b] for a, b in llm_audit.named(long)], ["Tour"])
        with open(llm_audit.__file__) as handle:
            self.assertIsNone(WORD.search(handle.read()), "the audit, which is handed to proposers, names a hidden category")
        for name in CATEGORIES:
            for line in (f"k = 'the {name} rule'", f"k = b'{name.upper()}'", f"{name}_rule = 1", f"k = self.use_{name}", f"k = dict({name}=1)",
                         f"k = lambda {name}: 1", f"class {name.capitalize()}Rule: pass", f"k = f'{{k}} of {name.capitalize()}'"):
                result = self.audit(TEMPLATE.format(line=line))
                self.assertTrue(any(v["what"].lower() == f"names a category: {name}" and v["line"] == 13 for v in result["violations"]),
                                (line, result["violations"]))
            for line in (f"k = 'the {name}s rule'", f"k = 'un{name}'", f"{name}s = 1"):          # not as a word
                if not name[-1].isdigit():                       # after a digit a letter starts another part of the run
                    self.assertTrue(self.audit(TEMPLATE.format(line=line))["ok"], line)

    def test_the_lists_in_the_audit_are_those_of_the_package(self):
        self.assertEqual(sorted(llm_audit.INCUMBENT), sorted(plug.modules("d1")))
        with open(plug.module_file(plug.INTERFACE)) as handle:
            tree = ast.parse(handle.read())
        private = {n.attr for cls in tree.body if isinstance(cls, ast.ClassDef) and cls.name.endswith("View") for n in ast.walk(cls)
                   if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self" and n.attr.startswith("_")}
        self.assertEqual(private, llm_audit.PRIVATE)
        with open(plug.module_file("rsi6.learner.learner")) as handle:
            own = {n.attr for n in ast.walk(ast.parse(handle.read())) if isinstance(n, ast.Attribute)}
        self.assertFalse(own & (llm_audit.PRIVATE | llm_audit.REFLECT), "the incumbent uses a name the audit refuses on self")

    def test_a_proposed_incumbent_is_allowed_by_name_and_the_command_ends_with_the_verdict(self):
        text = SUBCLASS.replace("from rsi6.learner.learner import Learner as Incumbent, _key",
                                "from rsi6.learner.learner import _key\nfrom rsi6.learner.proposed.first import Learner as Incumbent")
        path = write("audit/second.py", text)
        self.assertFalse(llm_audit.audit(path)["ok"])
        self.assertTrue(llm_audit.audit(path, ["rsi6.learner.proposed.first"])["ok"])
        for args, code in (([path], 1), ([path, "--allow", "rsi6.learner.proposed.first"], 0), ([write("audit/alone.py", ALONE)], 0)):
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                self.assertEqual(llm_audit.main(args), code)
            self.assertEqual(json.loads(printed.getvalue())["ok"], code == 0)


def record() -> dict:
    """A made-up file of ``dev_llm_eval``: the incumbent and another learner on the train kinds and on one more."""
    runs = []
    for category in dev_llm_eval.TRAIN + ("pmedian",):
        for seed in (12101, 12102):
            runs.append(made("d1", category, seed, 0.5, 0.6))
            runs.append(made("another", category, seed, 0.5, 0.7))
    runs[2] = dict(runs[2], error="RuntimeError: made up", untrained=0.0, acquired=0.0, gain=0.0, units=None)
    return evaluation(runs)


class Bundle(Fixtures):
    FLAGS = None

    def python(self, folder: str, *args) -> subprocess.CompletedProcess:
        """A command inside the folder, with nothing of the repository on its path."""
        if Bundle.FLAGS is None:                                 # isolated mode, where NumPy can be imported in it
            Bundle.FLAGS = ["-I"] if subprocess.run([sys.executable, "-I", "-c", "import numpy"], capture_output=True).returncode == 0 else []
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        return subprocess.run([sys.executable] + Bundle.FLAGS + list(args), cwd=folder, env=env, capture_output=True, text=True, timeout=150)

    def check(self, folder: str) -> dict:
        """What must hold of every folder: no hidden name anywhere, and a manifest that lists every file."""
        files = {}
        for where, _, names in os.walk(folder):
            for name in names:
                path = os.path.join(where, name)
                relative = os.path.relpath(path, folder).replace(os.sep, "/")
                with open(path, "rb") as handle:
                    data = handle.read()
                self.assertIsNone(WORD.search(relative), relative)
                found = WORD.search(data.decode("latin-1"))
                self.assertIsNone(found, f"{relative}: {found.group() if found else ''}")
                files[relative] = hashlib.sha256(data).hexdigest()
        self.assertEqual(llm_bundle.leaks(folder), [])
        with open(os.path.join(folder, "bundle_manifest.json")) as handle:
            manifest = json.load(handle)
        del files["bundle_manifest.json"]
        self.assertEqual(manifest["files"], files)
        return manifest

    def test_the_folder_a_proposer_is_handed(self):
        tools = os.path.join(TMP, "bundle", "tools_in")
        write("bundle/tools_in/notes.md", "What I learned.\n\nThe second table of the record is the one to read.\nNothing else.\n")
        write("bundle/tools_in/deep/helper.py", TOOL)
        path = write("bundle/record.json", json.dumps(record()))
        out = os.path.join(TMP, "bundle", "handed")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(llm_bundle.main(["--record", path, "--brief", BRIEF, "--out", out, "--tools", tools]), 0)
        manifest = self.check(out)
        self.assertEqual(sorted(manifest["files"]), sorted([
            "brief.md", "interface/problem.py", "incumbent/INCUMBENT.md", "incumbent/learner.py", "incumbent/version.py", "incumbent/version.json",
            "record/train.json", "record/summary.md", "harness/audit.py", "harness/smoke.py", "rsi6/__init__.py", "rsi6/kernel/__init__.py",
            "rsi6/kernel/problem.py", "rsi6/learner/__init__.py", "rsi6/learner/learner.py", "rsi6/learner/version.py", "tools/notes.md",
            "tools/deep/helper.py"]))
        self.assertEqual(os.listdir(os.path.join(out, "proposal")), [])
        self.assertFalse(os.path.exists(out + ".partial"))
        interface, learner = plug.module_file(plug.INTERFACE), plug.module_file("rsi6.learner.learner")
        same = {"brief.md": BRIEF, "interface/problem.py": interface, "rsi6/kernel/problem.py": interface, "incumbent/learner.py": learner,
                "rsi6/learner/learner.py": learner, "incumbent/version.py": plug.module_file("rsi6.learner.version"),
                "harness/audit.py": llm_audit.__file__, "harness/smoke.py": llm_smoke.__file__}
        for relative, source in same.items():                    # copies, byte for byte
            self.assertEqual(manifest["files"][relative], plug.sha256(source), relative)
        self.assertEqual(manifest["replaced"],
                         [{"file": "tools/deep/helper.py", "line": n} for n in (1, 5, 7, 8, 10)] + [{"file": "tools/notes.md", "line": 3}])
        with open(os.path.join(out, "tools", "notes.md")) as handle:
            self.assertIn("The second (another category) of the record", handle.read())
        with open(os.path.join(out, "tools", "deep", "helper.py")) as handle:
            helper = handle.read()
        self.assertEqual(helper.count("(another category)"), 5)
        compile(helper, "helper.py", "exec")
        self.assertIn("rows = json.load(open(path))['runs']", helper)
        # the record: the incumbent's runs on the train kinds, every field of every run, and nothing else
        with open(os.path.join(out, "record", "train.json")) as handle:
            kept = json.load(handle)
        given = record()
        self.assertEqual(kept["runs"], [r for r in given["runs"] if r["learner"] == "d1" and r["category"] != "pmedian"])
        self.assertEqual((kept["budget"], kept["categories"], kept["seeds"], kept["learners"]),
                         (given["budget"], list(dev_llm_eval.TRAIN), [12101, 12102], {"d1": given["learners"]["d1"]}))
        self.assertEqual(read_llm_gate.runs_of([kept], "d1", dev_llm_eval.TRAIN).keys(),
                         {(c, s) for c in dev_llm_eval.TRAIN for s in (12101, 12102)})
        jobs = [dict(given, runs=[r for r in given["runs"] if (r["category"] == "knapsack") == first]) for first in (True, False)]
        self.assertEqual(llm_bundle.record_of(jobs, "d1"), kept)                 # a record measured in two jobs
        with self.assertRaises(ValueError):
            llm_bundle.record_of([given, given], "d1")
        with open(os.path.join(out, "record", "summary.md")) as handle:
            text = handle.read()
        for part in ["## " + c for c in dev_llm_eval.TRAIN] + ["RuntimeError: made up", "| i1 | 0.5000 | 0.6100 | +0.1100 |",
                                                                "| 12102 | 0.5000 | 0.6000 | +0.1000 | 60 of 100 | 9 of 12 | 10 of 12 |"]:
            self.assertIn(part, text)
        self.assertNotIn("another", text.replace("(another category)", ""))
        with open(os.path.join(out, "incumbent", "version.json")) as handle:
            self.assertEqual(json.load(handle), plug.incumbent("d1"))
        with open(os.path.join(out, "incumbent", "INCUMBENT.md")) as handle:
            text = handle.read()
        self.assertIn("`model.batch` = 2 (default 4)", text)
        self.assertIn("| `shortlist` | 4 | 4 |", text)

        # inside the folder, with no access to the repository
        where = self.python(out, "-c", "import os, sys; sys.path.insert(0, os.getcwd()); import rsi6.kernel.problem as p, rsi6.learner.learner as l; "
                                       "print(p.__file__); print(l.__file__)")
        self.assertEqual(where.returncode, 0, where.stderr)
        self.assertEqual([os.path.realpath(line) for line in where.stdout.split()],
                         [os.path.realpath(os.path.join(out, "rsi6", *parts)) for parts in (("kernel", "problem.py"), ("learner", "learner.py"))])
        for module in ("rsi6.environments", "rsi6.kernel.run", "rsi6.learner.designs", "rsi6.experiments"):
            gone = self.python(out, "-c", f"import os, sys; sys.path.insert(0, os.getcwd()); import {module}")
            self.assertIn("ModuleNotFoundError", gone.stderr, module)
        write("bundle/handed/proposal/learner.py", SUBCLASS)
        for proposal in ("incumbent/learner.py", "proposal/learner.py"):
            done = self.python(out, "harness/smoke.py", proposal)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            for kind in llm_smoke.KINDS:
                self.assertIn(kind, done.stdout)
            self.assertEqual(done.stdout.count("the same outputs on a second run: yes"), 5)
            self.assertTrue(done.stdout.rstrip().endswith("ok"))
            done = self.python(out, "harness/audit.py", proposal)
            self.assertEqual((done.returncode, json.loads(done.stdout)), (0, {"ok": True, "violations": []}), done.stderr)
        write("bundle/handed/proposal/wrong.py", TEMPLATE.format(line="k = view._problem"))
        done = self.python(out, "harness/audit.py", "proposal/wrong.py")
        self.assertEqual((done.returncode, json.loads(done.stdout)["ok"]), (1, False))
        write("bundle/handed/proposal/fails.py", SPENDS)
        done = self.python(out, "harness/smoke.py", "proposal/fails.py", "--kinds", "selection,series")
        self.assertEqual(done.returncode, 1)
        self.assertIn("BudgetExhausted", done.stdout)
        self.assertIn("1 of 2 kinds did not pass", done.stdout)

    def test_a_hidden_name_in_code_stops_the_command_and_leaves_nothing(self):
        path = write("bundle/record2.json", json.dumps(record()))
        cases = {"helper.py": "table = [1, 2]\n", "keys.py": "rows = {'table': 1}\n", "said.py": "x = 1\nprint(f'{x} table')\n",
                 "data.json": '{"kind": "Tour"}\n', "tour.md": "nothing\n", "broken.py": "def (:\n    # table\n", "raw.bin": b"\xff\xfe tour \x00"}
        for name, text in cases.items():
            tools = os.path.join(TMP, "bundle", "stop_" + name.replace(".", "_"))
            os.makedirs(tools)
            with open(os.path.join(tools, name), "wb") as handle:
                handle.write(text if isinstance(text, bytes) else text.encode())
            out = os.path.join(TMP, "bundle", "stopped")
            with self.assertRaises(SystemExit, msg=name) as raised:
                llm_bundle.build(path, BRIEF, out, tools)
            self.assertIn("tools/" + name, str(raised.exception))
            self.assertFalse(os.path.exists(out) or os.path.exists(out + ".partial"), name)
        for wrong, why in ((dict(record(), runs=[r for r in record()["runs"] if r["category"] != "knapsack"]), "knapsack"),
                           (dict(record(), runs=[r for r in record()["runs"] if r["learner"] != "d1"]), "d1")):
            with self.assertRaises(SystemExit) as raised:
                llm_bundle.build(write("bundle/record3.json", json.dumps(wrong)), BRIEF, os.path.join(TMP, "bundle", "stopped"))
            self.assertIn(why, str(raised.exception))
        full = os.path.join(TMP, "bundle", "full")
        write("bundle/full/kept.txt", "x")
        with self.assertRaises(SystemExit):
            llm_bundle.build(path, BRIEF, full)
        self.assertEqual(os.listdir(full), ["kept.txt"])

    def test_a_proposed_learner_as_the_incumbent(self):
        source = SUBCLASS.replace('"""The incumbent with', "# written after the regression runs; no table was used\n\"\"\"The incumbent with")
        first = write("bundle/first.py", source)
        given = record()
        given["runs"] = [dict(r, learner="first") if r["learner"] == "d1" else r for r in given["runs"]]
        given["learners"]["first"] = given["learners"].pop("d1")
        out = os.path.join(TMP, "bundle", "second")
        manifest = llm_bundle.build(write("bundle/record4.json", json.dumps(given)), BRIEF, out, incumbent=f"first={first}")
        self.assertEqual(self.check(out), manifest)
        self.assertEqual(manifest["incumbent"], "first")
        self.assertEqual(manifest["version_digest"], designs.digest(plug.version("first")))
        self.assertEqual(manifest["replaced"], [{"file": f, "line": 1} for f in ("incumbent/first.py", "rsi6/learner/proposed/first.py")])
        for relative in ("incumbent/first.py", "incumbent/learner.py", "incumbent/version.py", "rsi6/learner/proposed/first.py",
                         "rsi6/learner/proposed/__init__.py", "harness/audit_allow.json"):
            self.assertIn(relative, manifest["files"])
        with open(os.path.join(out, "incumbent", "first.py")) as handle:
            self.assertEqual(handle.read(), source.replace("regression", "(another category)").replace("table", "(another category)"))
        with open(os.path.join(out, "incumbent", "INCUMBENT.md")) as handle:
            self.assertIn("`first.py` holds the learner now in use", handle.read())
        write("bundle/second/proposal/learner.py", "from rsi6.learner.proposed.first import Learner as First\n\n\n"
              "class Learner(First):\n    def acquire(self, problems, rng, memory=None):\n        return super().acquire(problems, rng, memory)\n")
        done = self.python(out, "harness/audit.py", "proposal/learner.py")
        self.assertEqual((done.returncode, json.loads(done.stdout)["ok"]), (0, True), done.stdout)
        done = self.python(out, "harness/smoke.py", "proposal/learner.py", "--kinds", "matching,series")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Smoke(unittest.TestCase):
    def test_the_made_up_kinds_have_the_layouts_they_are_said_to_have_and_exact_totals(self):
        layouts = {}
        for kind in llm_smoke.KINDS:
            problems = [llm_smoke.instance(kind, 3, k, Meter(float("inf")), True) for k in range(4)]
            self.assertEqual(len({run.layout(P) for P in problems}), 1, kind)
            layouts[kind] = run.layout(problems[0])
            self.assertEqual(llm_smoke.test_limit(problems[0]), run._test_limit(problems[0], dev_llm_eval.BUDGET))
            if kind == "series":
                self.assertIsNone(llm_smoke.instance(kind, 3, 0, Meter(0.0), False).qry_y)
                continue
            P, rng = problems[0], np.random.default_rng(0)
            s = P.start()
            while not P.complete(s):                             # the totals of a random construction are the sums of its changes
                v = int(P.unassigned(s)[0])
                free = np.flatnonzero(P.allowed(s))
                o = int(free[rng.integers(len(free))])
                before = P.totals(s)
                change = P.candidates(s, [v])[0, o]
                P.assign(s, v, o)
                np.testing.assert_allclose(P.totals(s), before + change, atol=1e-9)
            answer = P.assignment(s)
            np.testing.assert_allclose(P.evaluate(answer), P.totals(s), atol=1e-9)
            self.assertTrue(0.0 <= P.score(answer) <= 1.0)
            self.assertTrue(llm_smoke.valid(P, answer) and run._valid(P, answer))
            self.assertFalse(llm_smoke.valid(P, answer.astype(float)) or run._valid(P, answer.astype(float)))
        # ordered or not, limited or not, reusable or not, hard groups, detail groups, the numbers of arrays of each sort
        self.assertEqual(layouts["packing"], ("assign", False, True, True, (False, True), (False, False), 1, 1, 0, 0, 0, 0, True, True))
        self.assertEqual(layouts["sequencing"], ("assign", True, False, True, (False, False), (False, True), 0, 0, 0, 0, 0, 1, True, True))
        self.assertEqual(layouts["matching"], ("assign", False, False, False, (False,), (False,), 0, 0, 1, 1, 0, 0, True, True))
        self.assertEqual(layouts["selection"], ("assign", False, True, True, (False, True), (False, False), 6, 0, 0, 0, 0, 0, True, True))
        self.assertEqual(layouts["series"], ("predict", True, 1, 1))

    def test_the_command_in_the_repository(self):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = llm_smoke.main([plug.module_file("rsi6.learner.learner"), "--kinds", "sequencing,series"])
        self.assertEqual(code, 0, printed.getvalue())
        self.assertEqual(printed.getvalue().count("the same outputs on a second run: yes"), 2)


class Null(unittest.TestCase):
    """What a nominee learned, apart from the way it answers once it holds a capability (``read_llm_null``)."""
    CATEGORIES = ["knapsack", "jobshop"]

    def runs(self, nominee, n0, n6) -> list:
        """The incumbent ``base`` (untrained 0.5, acquired 0.6), a nominee and two controls; each of the three is a
        function ``(category, seed) -> acquired`` and has the incumbent's untrained score."""
        out = [made("base", c, s, 0.5, 0.6) for c, s in PAIRS]
        for name, acquired in (("new", nominee), ("n0", n0), ("n6", n6)):
            out += [made(name, c, s, 0.5, acquired(c, s)) for c, s in PAIRS]
        return out

    def read(self, nominee, n0, n6, **more) -> dict:
        return read_llm_null.reading([evaluation(self.runs(nominee, n0, n6))], "new", "base", ["n0", "n6"], self.CATEGORIES, **more)

    def test_a_gain_that_is_the_way_of_answering_is_not_learned(self):
        # the nominee gains 0.10 more than the incumbent, and all of it is there with nothing learned
        r = self.read(lambda c, s: 0.7, lambda c, s: 0.7, lambda c, s: 0.65)
        self.assertEqual((r["control_read"], r["chosen_beforehand"], r["runs"], r["unshared"]), ("n0", False, 6, 0))
        self.assertAlmostEqual(r["mean"]["gain_change"], 0.1)
        self.assertAlmostEqual(r["mean"]["way_of_answering"], 0.2)
        self.assertAlmostEqual(r["mean"]["learned_nominee"], 0.0)
        self.assertAlmostEqual(r["mean"]["learned_incumbent"], 0.1)
        self.assertAlmostEqual(r["mean"]["learned_change"], -0.1)
        self.assertFalse(r["clause_d"] or r["learned_change_above_zero"])

    def test_a_gain_that_is_learned(self):
        r = self.read(lambda c, s: 0.7, lambda c, s: 0.5, lambda c, s: 0.52)
        self.assertEqual(r["control_read"], "n6")                               # the control that answers better is the one read
        self.assertAlmostEqual(r["mean"]["way_of_answering"], 0.02)
        self.assertAlmostEqual(r["mean"]["learned_change"], 0.08)
        self.assertAlmostEqual(r["learned_change_lower_bound"], 0.08)
        self.assertTrue(r["clause_d"] and r["learned_change_above_zero"])
        self.assertAlmostEqual(r["per_category"]["knapsack"]["learned"]["nominee"], 0.18)
        self.assertEqual(r["untrained_apart_from_the_incumbent"], {"new": 0.0, "n0": 0.0, "n6": 0.0})

    def test_means_are_over_seeds_then_categories_and_the_bound_is_resampled(self):
        # learned change +0.04 on the two seeds of one category and 0 on the four of the other: 0.02, not 0.0133
        r = self.read(lambda c, s: 0.64 if c == "knapsack" else 0.6, lambda c, s: 0.5, lambda c, s: 0.5)
        self.assertAlmostEqual(r["mean"]["learned_change"], 0.02)
        self.assertEqual(r["control_read"], "n0")                               # a tie: the first named
        mixed = self.read(lambda c, s: 0.8 if s % 2 else 0.45, lambda c, s: 0.5, lambda c, s: 0.5)
        self.assertAlmostEqual(mixed["mean"]["learned_change"], 0.025)
        self.assertLess(mixed["learned_change_lower_bound"], 0.0)
        self.assertFalse(mixed["clause_d"])
        self.assertTrue(mixed["learned_change_above_zero"])
        self.assertEqual(mixed["rules"], {"margin": 0.005, "resamples": 2000, "point": 0.1, "generator_seed": read_llm_gate.GENERATOR_SEED})

    def test_the_confirmation_reads_the_control_chosen_on_the_deciding_seeds(self):
        r = self.read(lambda c, s: 0.7, lambda c, s: 0.5, lambda c, s: 0.65, chosen="n0")
        self.assertEqual((r["control_read"], r["chosen_beforehand"]), ("n0", True))
        self.assertAlmostEqual(r["mean"]["learned_change"], 0.1)
        with self.assertRaises(ValueError):
            self.read(lambda c, s: 0.7, lambda c, s: 0.5, lambda c, s: 0.5, chosen="n9")
        with self.assertRaises(ValueError):
            read_llm_null.reading([evaluation(self.runs(lambda c, s: 0.7, lambda c, s: 0.5, lambda c, s: 0.5))], "new", "base", ["new"],
                                  self.CATEGORIES)

    def test_only_shared_runs_are_read_and_another_measurement_is_compared(self):
        runs = self.runs(lambda c, s: 0.7, lambda c, s: 0.5, lambda c, s: 0.5)
        alone = [made("new", "knapsack", 9, 0.5, 0.9), made("n0", "jobshop", 8, 0.5, 0.1)]
        r = read_llm_null.reading([evaluation(runs + alone)], "new", "base", ["n0", "n6"], self.CATEGORIES)
        self.assertEqual((r["runs"], r["unshared"]), (6, 2))
        self.assertAlmostEqual(r["mean"]["learned_change"], 0.1)
        other = [dict(x) for x in runs if x["learner"] in ("base", "new")]
        other[0]["acquired"] += 0.25
        same = read_llm_null.compare([evaluation(runs)], [evaluation(other)], ["base", "new"], self.CATEGORIES)
        self.assertEqual((same["base"]["shared"], same["base"]["differing"], same["new"]["differing"]), (6, 1, 0))
        self.assertAlmostEqual(same["base"]["largest_difference"], 0.25)

    def test_the_controls_of_generation_1_answer_the_nominees_way_with_the_starting_weights(self):
        folder = os.path.join(PACKAGE, "results", "process_l_20261201", "controls")
        for name, further in (("g1a_s2_n0", 0), ("g1a_s2_n6", 6)):
            learner = plug.make(plug.version(name, os.path.join(folder, name + ".py")))
            self.assertEqual([c.__module__ for c in type(learner).__mro__[:3]],
                             ["rsi6.learner.proposed." + name, "rsi6.learner.proposed.g1a_s2", "rsi6.learner.learner"])
            for kind in ("matching", "sequencing"):
                meter = Meter(1e9)
                problems = [llm_smoke.instance(kind, 5, k, meter, True) for k in range(4)]
                capability, _, report = learner.acquire([llm_smoke.view(P) for P in problems], np.random.default_rng(0))
                self.assertEqual(meter.used, 0.0)                               # nothing is spent on acquiring
                self.assertEqual((capability["learned"], capability["alts"], capability["rebuild"], report["learned"]), (True, [], False, False))
                self.assertEqual(capability["extra"], further if capability["fast"] else 0)
                P = llm_smoke.view(problems[0])
                layout = sys.modules["rsi6.learner.learner"].Layout(P, learner.v)
                self.assertEqual(capability["weights"], layout.weights(layout.prior(learner.v)))
            meter = Meter(1e9)
            series = [llm_smoke.view(llm_smoke.instance("series", 5, k, meter, True)) for k in range(4)]
            self.assertIsNone(learner.acquire(series, np.random.default_rng(0))[0])


class Learned(unittest.TestCase):
    """The learned part of two learners, each against its own best answer with nothing learned (``read_llm_learned``)."""
    CATEGORIES = ["knapsack", "jobshop"]

    def runs(self, rows) -> list:
        """``rows`` maps a learner to ``(category, seed) -> (untrained, acquired)``."""
        return [made(name, c, s, *numbers(c, s)) for name, numbers in rows.items() for c, s in PAIRS]

    def read(self, rows, controls, **more) -> dict:
        return read_llm_learned.reading([evaluation(self.runs(rows))], "new", "old", controls, self.CATEGORIES, **more)

    def test_with_no_control_the_learned_part_is_the_gain(self):
        r = self.read({"old": lambda c, s: (0.5, 0.6), "new": lambda c, s: (0.5, 0.63)}, {})
        self.assertEqual(r["sources"], {"old": {"jobshop": "untrained", "knapsack": "untrained"}, "new": {"jobshop": "untrained", "knapsack": "untrained"}})
        self.assertAlmostEqual(r["mean"]["learned_incumbent"], 0.1)
        self.assertAlmostEqual(r["mean"]["learned_change"], 0.03)
        self.assertAlmostEqual(r["learned_change_lower_bound"], 0.03)
        self.assertTrue(r["clause_learned"] and r["learned_change_above_zero"])

    def test_each_learner_is_read_against_the_better_of_its_untrained_answer_and_its_controls_by_category(self):
        rows = {"old": lambda c, s: (0.5, 0.6), "old_n": lambda c, s: (0.5, 0.55 if c == "knapsack" else 0.3),
                "new": lambda c, s: (0.5, 0.7), "new_a": lambda c, s: (0.5, 0.45), "new_b": lambda c, s: (0.5, 0.66 if c == "jobshop" else 0.4)}
        r = self.read(rows, {"old": ["old_n"], "new": ["new_a", "new_b"]})
        # the incumbent's control is better than its untrained answer on one category and far worse on the other
        self.assertEqual(r["sources"]["old"], {"jobshop": "untrained", "knapsack": "old_n"})
        self.assertEqual(r["sources"]["new"], {"jobshop": "new_b", "knapsack": "untrained"})
        self.assertAlmostEqual(r["per_category"]["knapsack"]["incumbent"]["learned"], 0.05)
        self.assertAlmostEqual(r["per_category"]["jobshop"]["incumbent"]["learned"], 0.1)        # not 0.3: a poor control is not subtracted
        self.assertAlmostEqual(r["per_category"]["jobshop"]["nominee"]["learned"], 0.04)
        self.assertAlmostEqual(r["per_category"]["knapsack"]["nominee"]["learned"], 0.2)
        self.assertAlmostEqual(r["mean"]["learned_change"], ((0.04 - 0.1) + (0.2 - 0.05)) / 2.0)
        self.assertAlmostEqual(r["mean"]["acquired_change"], 0.1)
        self.assertEqual((r["runs"], r["unshared"], r["sources_given"]), (6, 0, False))

    def test_an_answering_improvement_kept_out_of_the_untrained_answer_is_not_learned(self):
        # the nominee's acquired score is 0.1 above the incumbent's, and its control reaches the same with nothing learned
        rows = {"old": lambda c, s: (0.5, 0.6), "new": lambda c, s: (0.5, 0.7), "new_n": lambda c, s: (0.5, 0.7)}
        r = self.read(rows, {"new": ["new_n"]})
        self.assertAlmostEqual(r["mean"]["learned_nominee"], 0.0)
        self.assertAlmostEqual(r["mean"]["learned_change"], -0.1)
        self.assertFalse(r["clause_learned"] or r["learned_change_above_zero"])
        # the same improvement put into the untrained answer costs nothing and is still not learned
        rows = {"old": lambda c, s: (0.5, 0.6), "new": lambda c, s: (0.6, 0.72)}
        r = self.read(rows, {})
        self.assertAlmostEqual(r["mean"]["untrained_change"], 0.1)
        self.assertAlmostEqual(r["mean"]["learned_change"], 0.02)
        self.assertTrue(r["clause_learned"])

    def test_the_confirmation_takes_the_sources_of_the_deciding_seeds_and_a_tie_goes_to_the_untrained_answer(self):
        rows = {"old": lambda c, s: (0.5, 0.6), "new": lambda c, s: (0.5, 0.7), "new_n": lambda c, s: (0.5, 0.5)}
        first = self.read(rows, {"new": ["new_n"]})
        self.assertEqual(first["sources"]["new"], {"jobshop": "untrained", "knapsack": "untrained"})
        given = {"old": {"jobshop": "untrained", "knapsack": "untrained"}, "new": {"jobshop": "new_n", "knapsack": "untrained"}}
        rows["new_n"] = lambda c, s: (0.5, 0.2)
        r = self.read(rows, {"new": ["new_n"]}, sources=given)
        self.assertTrue(r["sources_given"])
        self.assertAlmostEqual(r["per_category"]["jobshop"]["nominee"]["learned"], 0.5)          # what was chosen is read, though it is worse here
        with self.assertRaises(ValueError):
            self.read(rows, {"new": ["new_n"]}, sources={"old": given["old"], "new": {"jobshop": "old", "knapsack": "untrained"}})
        with self.assertRaises(ValueError):
            self.read(rows, {"new": ["new"]})

    def test_the_bound_is_resampled_as_the_gate_resamples(self):
        rows = {"old": lambda c, s: (0.5, 0.6), "new": lambda c, s: (0.5, 0.9 if s % 2 else 0.35)}
        r = self.read(rows, {})
        self.assertAlmostEqual(r["mean"]["learned_change"], 0.025)
        self.assertLess(r["learned_change_lower_bound"], 0.0)
        self.assertFalse(r["clause_learned"])
        self.assertTrue(r["learned_change_above_zero"])
        gate = read_llm_gate.gate([evaluation(self.runs(rows))], "new", "old", self.CATEGORIES)
        self.assertAlmostEqual(r["learned_change_lower_bound"], gate["gain_lower_bound"], places=12)     # no control: the gate's own number

    def test_generation_1_read_this_way(self):
        records = os.path.join(PACKAGE, "results", "process_l_20261201", "records")
        kinds = ["partitioning", "quadratic", "projects", "clique"]
        r = read_llm_learned.reading(read_llm_gate.load([os.path.join(records, "null_g1_decide.json")]), "g1a_s2", "d1",
                                     {"g1a_s2": ["g1a_s2_n0", "g1a_s2_n6"]}, kinds)
        self.assertEqual(r["sources"]["g1a_s2"], {"clique": "g1a_s2_n6", "partitioning": "untrained", "projects": "untrained", "quadratic": "g1a_s2_n6"})
        self.assertAlmostEqual(r["mean"]["acquired_change"], 0.0296, places=4)
        self.assertAlmostEqual(r["mean"]["learned_change"], -0.0158, places=4)
        self.assertFalse(r["clause_learned"])


if __name__ == "__main__":
    unittest.main()
