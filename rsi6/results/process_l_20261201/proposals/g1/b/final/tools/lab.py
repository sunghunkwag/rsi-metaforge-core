"""A local laboratory: two learners side by side on made-up instances of realistic size.

    python proposal/tools/lab.py proposal/learner.py [--base incumbent/learner.py] [--kinds packing,jobs]
                                 [--seeds 1,2] [--fresh 12] [--train 16]

``harness/smoke.py`` shows that a learner keeps the contract; its instances are tiny and its adapters
use the slow default state methods, so neither its scores nor its CPU say much. This file follows the
same protocol (one training meter of 40 constructions an instance, a fresh meter of two constructions
and one unit per pair of variables, every fresh instance answered untrained and with the capability)
on larger made-up instances whose adapters have fast ``_new``/``_rows``/``_push`` (checked against
``partial_totals`` by ``--selfcheck``), and it prints the proposal next to the base learner on the very
same instances: untrained, acquired, gain, units, CPU and the number of failed runs.

Kinds with the layout of the five train kinds: packing, jobs, matching, selection, series.
Kinds with other layouts, to see what a change does on something the train kinds do not cover:
routing (ordered, one use per option, an option-option table), colouring (free order, a
variable-variable table, a hard group), allot and loads (free order, variable-option tables, limits in no
exposed array), pairs (free order, one variable-option table, one use per option), regress and sheet (the prediction form without an order), gaps (the prediction form, ordered,
queries inside).

Nothing here is benchmark data. Scores are measured against simple bounds made up with the instances.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np

from rsi6.kernel.problem import AssignProblem, Meter, PredictProblem, view

BUDGET = {"train": 40.0, "test_c": 2.0, "test_e": 1.0}


class Packing(AssignProblem):
    def __init__(self, rng, meter, training):
        n = int(rng.choice((150, 200))) if training else int(rng.choice((60, 120)))
        self.sizes, self.room = rng.integers(20, 101, size=n).astype(float), 150.0
        super().__init__(n, n, hard=[False, True], var_attr=self.sizes[:, None], opt_attr=np.full((n, 1), self.room), meter=meter)

    def partial_totals(self, a):
        on = a >= 0
        load = np.bincount(a[on], weights=self.sizes[on], minlength=self.n_opts)
        return np.array([float(np.count_nonzero(load)), float(np.maximum(load - self.room, 0.0).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(2), "n": 0, "load": np.zeros(self.n_opts)}

    def _rows(self, s, variables):
        load = s["load"]
        out = np.zeros((len(variables), self.n_opts, 2))
        out[:, :, 0] = (load == 0)[None, :]
        over = np.maximum(load - self.room, 0.0)
        out[:, :, 1] = np.maximum(load[None, :] + self.sizes[variables][:, None] - self.room, 0.0) - over[None, :]
        return out

    def _push(self, s, v, o):
        load = s["load"]
        d0 = float(load[o] == 0)
        before = max(load[o] - self.room, 0.0)
        load[o] += self.sizes[v]
        s["a"][v] = o
        s["tot"] = s["tot"] + np.array([d0, max(load[o] - self.room, 0.0) - before])

    def score(self, a):
        boxes, over = self.partial_totals(a)
        return 0.0 if over > 0 else float(min(1.0, math.ceil(self.sizes.sum() / self.room) / boxes))


class Jobs(AssignProblem):
    def __init__(self, rng, meter, training):
        jobs, steps = [(10, 5), (15, 5), (20, 5), (10, 10), (15, 10), (20, 10), (15, 15)][int(rng.integers(7))]
        self.steps = steps
        self.machine = np.array([rng.permutation(steps) for _ in range(jobs)])
        self.duration = rng.integers(1, 100, size=(jobs, steps)).astype(float)
        self.rows = np.arange(jobs)
        super().__init__(jobs * steps, jobs, hard=[False, False], detail=[False, True], ordered=True,
                         capacity=np.full(jobs, steps), occ_attr=(self.duration,), meter=meter)

    def partial_totals(self, a):
        done = np.zeros(self.n_opts, dtype=int)
        job_ready, machine_ready = np.zeros(self.n_opts), np.zeros(self.steps)
        end = total = 0.0
        for j in a:
            if j < 0:
                break
            m = self.machine[j, done[j]]
            finish = max(job_ready[j], machine_ready[m]) + self.duration[j, done[j]]
            job_ready[j] = machine_ready[m] = finish
            done[j] += 1
            end, total = max(end, finish), total + finish
        return np.array([end, total])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(2), "n": 0, "jr": np.zeros(self.n_opts), "mr": np.zeros(self.steps)}

    def _rows(self, s, variables):
        done = s["used"]
        ok = done < self.steps
        k = np.minimum(done, self.steps - 1)
        fin = np.maximum(s["jr"], s["mr"][self.machine[self.rows, k]]) + self.duration[self.rows, k]
        row = np.zeros((self.n_opts, 2))
        row[ok, 0] = np.maximum(fin[ok] - s["tot"][0], 0.0)
        row[ok, 1] = fin[ok]
        return np.repeat(row[None], len(variables), axis=0)

    def _push(self, s, v, o):
        k = s["used"][o]
        m = self.machine[o, k]
        fin = max(s["jr"][o], s["mr"][m]) + self.duration[o, k]
        s["jr"][o] = s["mr"][m] = fin
        s["a"][v] = o
        s["tot"] = np.array([max(s["tot"][0], fin), s["tot"][1] + fin])

    def score(self, a):
        busy = np.bincount(self.machine.ravel(), weights=self.duration.ravel())
        return float(min(1.0, max(self.duration.sum(axis=1).max(), busy.max()) / self.partial_totals(a)[0]))


class Matching(AssignProblem):
    def __init__(self, rng, meter, training):
        n = int(rng.integers(20, 41))
        style = int(rng.integers(3))
        if style == 0:
            self.flow = rng.integers(0, 10, size=(n, n)).astype(float)
        elif style == 1:
            self.flow = (rng.random((n, n)) < 0.3) * rng.integers(1, 50, size=(n, n)).astype(float)
        else:
            self.flow = np.floor(rng.exponential(5.0, size=(n, n)))
        self.flow = np.triu(self.flow, 1) + np.triu(self.flow, 1).T
        points = rng.uniform(0.0, 10.0, size=(n, 2))
        self.far = np.round(np.abs(points[:, None, :] - points[None, :, :]).sum(axis=2), 2)
        super().__init__(n, n, hard=[False], capacity=np.ones(n, dtype=np.int64), var_var=(self.flow,), opt_opt=(self.far,),
                         meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        return np.array([float((self.flow[np.ix_(on, on)] * self.far[np.ix_(a[on], a[on])]).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(1), "n": 0}

    def _delta(self, s, v):
        on = np.flatnonzero(s["a"] >= 0)
        au = s["a"][on]
        return self.far[:, au] @ self.flow[v, on] + self.far[au, :].T @ self.flow[on, v] + self.flow[v, v] * np.diag(self.far)

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 1))
        for i, v in enumerate(variables):
            out[i, :, 0] = self._delta(s, int(v))
        return out

    def _push(self, s, v, o):
        d = self._delta(s, v)[o]
        s["a"][v] = o
        s["tot"] = s["tot"] + np.array([d])

    def score(self, a):
        off = ~np.eye(self.n_vars, dtype=bool)
        chance = self.flow.sum() * self.far.sum() / (self.n_vars * (self.n_vars - 1))
        bound = float(np.sort(self.flow[off])[::-1] @ np.sort(self.far[off]))
        return float(min(1.0, max(0.0, (chance - self.partial_totals(a)[0]) / (chance - bound))))


class Selection(AssignProblem):
    def __init__(self, rng, meter, training):
        n, resources = 100, 10
        self.use = rng.integers(1, 1000, size=(resources, n)).astype(float)
        self.worth = np.floor(self.use.sum(axis=0) / resources + 500.0 * rng.random(n))
        self.limit = float(rng.choice((0.25, 0.5, 0.75))) * self.use.sum(axis=1)
        super().__init__(n, 2, hard=[False, True], var_attr=np.column_stack([self.worth, self.use.T]), meter=meter)
        self.reference = self._reference()

    def _reference(self):
        """A good answer by a known rule (worth over scaled use, then exchanges): the made-up reference."""
        best = 0.0
        for power in (0.0, 0.5, 1.0, 2.0):
            ratio = self.worth / ((self.use / self.limit[:, None]) ** (1.0 + power)).sum(axis=0) ** (1.0 / (1.0 + power))
            load, taken = np.zeros(len(self.limit)), np.zeros(self.n_vars, dtype=bool)
            for j in np.argsort(-ratio):
                if np.all(load + self.use[:, j] <= self.limit):
                    load += self.use[:, j]
                    taken[j] = True
            improved = True
            while improved:
                improved = False
                for i in np.flatnonzero(taken):
                    for j in np.flatnonzero(~taken):
                        if self.worth[j] > self.worth[i] and np.all(load - self.use[:, i] + self.use[:, j] <= self.limit):
                            load += self.use[:, j] - self.use[:, i]
                            taken[i], taken[j] = False, True
                            improved = True
                            break
                for j in np.flatnonzero(~taken):
                    if np.all(load + self.use[:, j] <= self.limit):
                        load += self.use[:, j]
                        taken[j] = True
                        improved = True
            best = max(best, float(self.worth[taken].sum()))
        return best

    def partial_totals(self, a):
        taken = a == 1
        return np.array([-float(self.worth[taken].sum()), float(np.maximum(self.use[:, taken].sum(axis=1) - self.limit, 0.0).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(2), "n": 0, "load": np.zeros(len(self.limit))}

    def _rows(self, s, variables):
        out = np.zeros((len(variables), 2, 2))
        over = np.maximum(s["load"] - self.limit, 0.0).sum()
        out[:, 1, 0] = -self.worth[variables]
        out[:, 1, 1] = np.maximum(s["load"][:, None] + self.use[:, variables] - self.limit[:, None], 0.0).sum(axis=0) - over
        return out

    def _push(self, s, v, o):
        s["a"][v] = o
        if o == 1:
            before = np.maximum(s["load"] - self.limit, 0.0).sum()
            s["load"] += self.use[:, v]
            s["tot"] = s["tot"] + np.array([-self.worth[v], np.maximum(s["load"] - self.limit, 0.0).sum() - before])

    def score(self, a):
        worth, over = self.partial_totals(a)
        return 0.0 if over > 0 else float(min(1.0, -worth / self.reference))


class Routing(AssignProblem):
    """Positions of a round trip take places, one each; the cost is the length of the trip so far."""

    def __init__(self, rng, meter, training):
        n = int(rng.integers(30, 61))
        points = rng.uniform(0.0, 100.0, size=(n, 2))
        self.far = np.round(np.sqrt(((points[:, None, :] - points[None, :, :]) ** 2).sum(axis=2)), 1)
        super().__init__(n, n, hard=[False], ordered=True, capacity=np.ones(n, dtype=np.int64), opt_opt=(self.far,), meter=meter)

    def partial_totals(self, a):
        k = int(np.count_nonzero(a >= 0))
        total = float(self.far[a[:k - 1], a[1:k]].sum()) if k > 1 else 0.0
        if k == self.n_vars:
            total += float(self.far[a[-1], a[0]])
        return np.array([total])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(1), "n": 0}

    def _row(self, s):
        k = s["n"]
        if k == 0:
            return np.zeros(self.n_opts)
        d = self.far[s["a"][k - 1]].copy()
        if k == self.n_vars - 1:
            d = d + self.far[:, s["a"][0]]
        return d

    def _rows(self, s, variables):
        return np.repeat(self._row(s)[None, :, None], len(variables), axis=0)

    def _push(self, s, v, o):
        d = self._row(s)[o]
        s["a"][v] = o
        s["tot"] = s["tot"] + np.array([d])

    def score(self, a):
        n = self.n_vars
        bound = 0.7124 * math.sqrt(n * 100.0 * 100.0)                # the known limit law of a random uniform trip
        return float(min(1.0, bound / self.partial_totals(a)[0]))


class Colouring(AssignProblem):
    """Nodes take one of k colours; joined nodes of one colour are a hard violation; the soft cost is the sum of
    the colour numbers used by the nodes (low colours are cheap)."""

    def __init__(self, rng, meter, training):
        n = int(rng.integers(40, 81))
        p = float(rng.uniform(0.08, 0.2))
        up = np.triu(rng.random((n, n)) < p, 1)
        self.join = (up | up.T).astype(float)
        k = int(max(4, np.ceil(self.join.sum(axis=1).max() / 2.0) + 1))
        self.price = np.arange(k, dtype=float)
        super().__init__(n, k, hard=[False, True], var_var=(self.join,), opt_attr=self.price[:, None], meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        same = (a[on][:, None] == a[on][None, :]) * self.join[np.ix_(on, on)]
        return np.array([float(self.price[a[on]].sum()), float(same.sum() / 2.0)])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(2), "n": 0, "near": np.zeros((self.n_vars, self.n_opts))}

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 2))
        out[:, :, 0] = self.price[None, :]
        out[:, :, 1] = s["near"][variables]
        return out

    def _push(self, s, v, o):
        d = np.array([self.price[o], s["near"][v, o]])
        s["near"][:, o] += self.join[:, v]
        s["a"][v] = o
        s["tot"] = s["tot"] + d

    def score(self, a):
        price, clash = self.partial_totals(a)
        if clash > 0:
            return 0.0
        return float(min(1.0, 0.35 * self.n_vars / max(price, 1e-9)))


class Allot(AssignProblem):
    """Tasks go to agents; a task costs and uses an amount that depend on the agent; an agent has a limit in no
    exposed array. Groups: the cost (soft); the amount above the limits (hard)."""

    def __init__(self, rng, meter, training):
        n, m = int(rng.integers(40, 81)), int(rng.choice((5, 8, 10)))
        self.use = rng.integers(5, 26, size=(n, m)).astype(float)
        self.cost = np.floor(111.0 - 3.0 * self.use + rng.integers(-10, 11, size=(n, m)))
        self.limit = np.full(m, 0.8 * self.use.sum() / m / m * 1.0) * 1.15
        super().__init__(n, m, hard=[False, True], var_opt=(self.cost, self.use), meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        load = np.bincount(a[on], weights=self.use[on, a[on]], minlength=self.n_opts)
        return np.array([float(self.cost[on, a[on]].sum()), float(np.maximum(load - self.limit, 0.0).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(2), "n": 0, "load": np.zeros(self.n_opts)}

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 2))
        out[:, :, 0] = self.cost[variables]
        over = np.maximum(s["load"] - self.limit, 0.0)
        out[:, :, 1] = np.maximum(s["load"][None, :] + self.use[variables] - self.limit[None, :], 0.0) - over[None, :]
        return out

    def _push(self, s, v, o):
        before = max(s["load"][o] - self.limit[o], 0.0)
        s["load"][o] += self.use[v, o]
        s["a"][v] = o
        s["tot"] = s["tot"] + np.array([self.cost[v, o], max(s["load"][o] - self.limit[o], 0.0) - before])

    def score(self, a):
        cost, over = self.partial_totals(a)
        return 0.0 if over > 0 else float(min(1.0, self.cost.min(axis=1).sum() / cost))


class Loads(Allot):
    """As ``Allot``, but the tasks differ much in size (the amount a task uses is its size times a factor of the
    agent) and the cost does not follow the amount: the order in which the tasks are placed matters more."""

    def __init__(self, rng, meter, training):
        n, m = int(rng.integers(40, 81)), int(rng.choice((5, 8, 10)))
        size = np.exp(rng.normal(0.0, 0.8, size=n)) * 10.0
        use = np.ceil(size[:, None] * rng.uniform(0.7, 1.3, size=(n, m)))
        cost = rng.integers(10, 60, size=(n, m)).astype(float)
        limit = np.full(m, 1.12 * use.mean(axis=1).sum() / m)
        AssignProblem.__init__(self, n, m, hard=[False, True], var_opt=(cost, use), meter=meter)
        self.use, self.cost, self.limit = use, cost, limit


class Pairs(AssignProblem):
    """Every variable takes an option of its own; the cost is the sum of the entries of one array by variable and
    option, some of them far larger than the rest. One soft group; no descriptors of a variable but its row."""

    def __init__(self, rng, meter, training):
        n = int(rng.integers(25, 51))
        self.cost = np.round(rng.uniform(1.0, 100.0, size=(n, n)) * np.exp(rng.normal(0.0, 0.6, size=(n, 1))), 1)
        super().__init__(n, n, hard=[False], capacity=np.ones(n, dtype=np.int64), var_opt=(self.cost,), meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        return np.array([float(self.cost[on, a[on]].sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(1), "n": 0}

    def _rows(self, s, variables):
        return self.cost[variables][:, :, None].copy()

    def _push(self, s, v, o):
        s["a"][v] = o
        s["tot"] = s["tot"] + np.array([self.cost[v, o]])

    def score(self, a):
        bound = max(self.cost.min(axis=1).sum(), self.cost.min(axis=0).sum())
        return float(min(1.0, bound / self.partial_totals(a)[0]))


def _smape_score(answer, truth):
    error = np.mean(200.0 * np.abs(answer - truth) / (np.abs(answer) + np.abs(truth) + 1e-12))
    return float(1.0 - min(error, 200.0) / 200.0)


class Series(PredictProblem):
    """Series like those of forecasting competitions: a level that wanders with a drift, sometimes a seasonal
    pattern, noise; three sampling rates with their own horizons."""

    def __init__(self, rng, meter, training):
        rate = int(rng.integers(3))
        horizon, period = ((6, 1), (8, 4), (13, 52))[rate]
        history = int(rng.integers(*((14, 46), (24, 120), (110, 400))[rate]))
        n = history + horizon
        vol = float(rng.uniform(0.01, 0.12)) / math.sqrt(max(period, 1) ** 0.5)
        drift = float(rng.normal(0.02, 0.04)) / max(period, 1) ** 0.5 if rng.random() < 0.8 else 0.0
        steps = drift + vol * rng.standard_t(4, size=n)
        level = np.exp(np.cumsum(steps))
        if period > 1 and rng.random() < 0.6:
            shape = rng.normal(0.0, float(rng.uniform(0.03, 0.2)), size=period)
            if period > 12:
                shape = np.convolve(np.tile(shape, 3), np.ones(7) / 7.0, mode="same")[period:2 * period]
            level = level * np.exp(shape - shape.mean())[np.arange(n) % period]
        y = float(rng.uniform(50.0, 5000.0)) * level * np.exp(float(rng.uniform(0.0, 0.03)) * rng.standard_normal(n))
        t = np.arange(n, dtype=float)
        self.future = y[history:]
        super().__init__(t[:history, None], y[:history], t[history:, None], True, target=self.future if training else None, meter=meter)

    def score(self, answer):
        return _smape_score(answer, self.future)


class Gaps(PredictProblem):
    """An ordered series with holes: the queries are positions inside the observed range."""

    def __init__(self, rng, meter, training):
        n = int(rng.integers(80, 200))
        t = np.arange(n, dtype=float)
        y = 100.0 + np.cumsum(rng.normal(0.0, 1.0, size=n)) + 5.0 * np.sin(2.0 * np.pi * t / float(rng.integers(8, 30)))
        hide = np.sort(rng.choice(np.arange(3, n - 3), size=max(4, n // 8), replace=False))
        keep = np.setdiff1d(np.arange(n), hide)
        self.future = y[hide]
        super().__init__(t[keep, None], y[keep], t[hide, None], True, target=self.future if training else None, meter=meter)

    def score(self, answer):
        return float(max(0.0, 1.0 - np.mean(np.abs(answer - self.future)) / (np.std(self.future) + 1e-9)))


class Regress(PredictProblem):
    """Entities with attributes and a target that is a smooth function of them plus noise; no order."""

    def __init__(self, rng, meter, training):
        m, h, a = int(rng.integers(60, 200)), int(rng.integers(15, 40)), 4
        x = rng.normal(size=(m + h, a)) * rng.uniform(0.5, 20.0, size=a)
        w = rng.normal(size=a) / x.std(axis=0)
        centre = x[int(rng.integers(m))]
        y = x @ w + float(rng.uniform(0.0, 2.0)) * np.sin((x / x.std(axis=0))[:, 0] * 2.0) \
            + float(rng.uniform(0.0, 2.0)) * np.exp(-(((x - centre) / x.std(axis=0)) ** 2).sum(axis=1) / a) \
            + float(rng.uniform(0.05, 0.5)) * rng.standard_normal(m + h)
        y = 50.0 + 10.0 * y
        self.future = y[m:]
        super().__init__(x[:m], y[:m], x[m:], False, target=self.future if training else None, meter=meter)

    def score(self, answer):
        return float(max(0.0, 1.0 - np.mean(np.abs(answer - self.future)) / (np.mean(np.abs(self.future - np.median(self.future))) + 1e-9)))


class Sheet(PredictProblem):
    """As ``Regress`` with six attributes of which two or three do not enter the target, and with products of
    attributes in it: what a list of measured entities often looks like."""

    def __init__(self, rng, meter, training):
        m, h, a = int(rng.integers(50, 160)), int(rng.integers(15, 40)), 6
        x = rng.normal(size=(m + h, a)) * rng.uniform(0.5, 20.0, size=a)
        z = x / x.std(axis=0)
        w = rng.normal(size=a) * (rng.random(a) < 0.6)
        y = z @ w + float(rng.uniform(0.0, 1.0)) * z[:, 0] * z[:, 1] + float(rng.uniform(0.0, 0.7)) * z[:, 2] ** 2 \
            + float(rng.uniform(0.05, 0.5)) * rng.standard_normal(m + h)
        y = 50.0 + 10.0 * y
        self.future = y[m:]
        super().__init__(x[:m], y[:m], x[m:], False, target=self.future if training else None, meter=meter)

    def score(self, answer):
        return float(max(0.0, 1.0 - np.mean(np.abs(answer - self.future)) / (np.mean(np.abs(self.future - np.median(self.future))) + 1e-9)))


KINDS = {"packing": Packing, "jobs": Jobs, "matching": Matching, "selection": Selection, "series": Series,
         "routing": Routing, "colouring": Colouring, "allot": Allot, "regress": Regress, "gaps": Gaps, "loads": Loads, "pairs": Pairs, "sheet": Sheet}
TRAIN_LIKE = ("packing", "jobs", "matching", "selection", "series")


def instance(kind, seed, number, meter, training):
    rng = np.random.default_rng([seed, sorted(KINDS).index(kind), number])
    return KINDS[kind](rng, meter, training)


def test_limit(P):
    if P.kind == "predict":
        return 4.0 * P.construction_units()
    return BUDGET["test_c"] * P.construction_units() + BUDGET["test_e"] * P.n_vars * P.n_vars


def valid(P, answer):
    if not isinstance(answer, np.ndarray):
        return False
    if P.kind == "predict":
        return answer.dtype.kind == "f" and answer.shape == (P.n_queries,) and bool(np.all(np.isfinite(answer)))
    return answer.dtype.kind in "iu" and bool(P.well_formed(answer))


OVERRIDE = {}                                                    # constants of the proposal set from the command line


def protocol(cls, version, kind, seed, n_train, n_fresh):
    learner = cls(dict(version))
    if cls.__module__ == "lab_new":
        for name, value in OVERRIDE.items():
            object.__setattr__(learner, name, value)
    meter = Meter(0.0)
    problems = [instance(kind, seed, i, meter, True) for i in range(n_train)]
    meter.limit = BUDGET["train"] * sum(P.construction_units() for P in problems)
    started = time.process_time()
    capability, memory, report = learner.acquire([view(P) for P in problems], np.random.default_rng([seed, 0]), None)
    out = {"cpu_acquire": time.process_time() - started, "train": (meter.used, meter.limit), "report": report,
           "capability": capability}
    json.dumps(capability), json.dumps(memory), json.dumps(report)
    for label, cap in (("untrained", None), ("acquired", capability)):
        scores, used, limit = [], 0.0, 0.0
        started = time.process_time()
        for i in range(n_fresh):
            P = instance(kind, seed, 1000 + i, Meter(0.0), False)
            P.meter.limit = test_limit(P)
            answer = learner.apply(cap, view(P), np.random.default_rng([seed, 1, i]))
            scores.append(P.score(answer) if valid(P, answer) else 0.0)
            used, limit = used + P.meter.used, limit + P.meter.limit
        out[label], out["units_" + label], out["cpu_" + label] = float(np.mean(scores)), (used, limit), time.process_time() - started
        out["scores_" + label] = scores
    return out


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.Learner


def selfcheck(seed=3):
    """The fast state methods of every assignment kind against the slow exact defaults."""
    for kind, cls in KINDS.items():
        P = instance(kind, seed, 0, Meter(float("inf")), True)
        if P.kind != "assign":
            continue
        rng = np.random.default_rng(seed)
        s, worst = P.start(), 0.0
        for _ in range(min(P.n_vars, 25)):
            U = P.unassigned(s)
            pick = U[:2] if not P.ordered else U
            fast = P.candidates(s, pick)
            slow = AssignProblem._rows(P, s, pick)
            ok = P.allowed(s)
            worst = max(worst, float(np.abs(fast[:, ok] - slow[:, ok]).max()))
            v = int(pick[0])
            o = int(rng.choice(np.flatnonzero(ok)))
            P.assign(s, v, o)
            worst = max(worst, float(np.abs(P.totals(s) - P.partial_totals(s["a"])).max()))
        print(f"{kind:10s} largest difference {worst:.2e}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("file", nargs="?", default=os.path.join(ROOT, "proposal", "learner.py"))
    parser.add_argument("--base", default=os.path.join(ROOT, "incumbent", "learner.py"))
    parser.add_argument("--kinds", default=",".join(TRAIN_LIKE))
    parser.add_argument("--seeds", default="1,2")
    parser.add_argument("--train", type=int, default=16)
    parser.add_argument("--fresh", type=int, default=12)
    parser.add_argument("--nobase", action="store_true", help="run the proposal only")
    parser.add_argument("--selfcheck", action="store_true")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                        help="a constant of the proposal (JSON value), e.g. --set SHARE=0.8")
    parser.add_argument("--units", type=float, default=None, help="training constructions an instance (the protocol has 40)")
    parser.add_argument("--report", action="store_true", help="print the report of every acquisition of the proposal")
    args = parser.parse_args(argv)
    if args.selfcheck:
        selfcheck()
        return 0
    for item in args.set:
        name, value = item.split("=", 1)
        OVERRIDE[name] = json.loads(value)
    if args.units is not None:
        BUDGET["train"] = args.units
    with open(os.path.join(ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    kinds = KINDS if args.kinds == "all" else args.kinds.split(",")
    seeds = [int(x) for x in args.seeds.split(",")]
    learners = [("new", load(args.file, "lab_new"))] + ([] if args.nobase else [("base", load(args.base, "lab_base"))])
    summary = {}
    for kind in kinds:
        rows = {name: [] for name, _ in learners}
        for seed in seeds:
            for name, cls in learners:
                r = protocol(cls, version, kind, seed, args.train, args.fresh)
                rows[name].append(r)
                if args.report and name == "new":
                    brief = {k: v for k, v in r["report"].items() if k not in ("descriptors",)}
                    print(f"   report {kind} seed {seed}: {json.dumps(brief)[:1500]}")
        print(f"{kind}")
        for name, _ in learners:
            R = rows[name]
            mean = lambda key: float(np.mean([r[key] for r in R]))
            gains = [r["acquired"] - r["untrained"] for r in R]
            print(f"  {name:5s} untrained {mean('untrained'):.4f}  acquired {mean('acquired'):.4f}  gain {np.mean(gains):+.4f} "
                  f"(per seed {' '.join(f'{g:+.3f}' for g in gains)})  units acq {np.mean([r['train'][0] / r['train'][1] for r in R]):.2f} "
                  f"test {np.mean([r['units_acquired'][0] / r['units_acquired'][1] for r in R]):.2f}  "
                  f"cpu acq {mean('cpu_acquire'):.2f} untr {mean('cpu_untrained'):.2f} acqd {mean('cpu_acquired'):.2f}")
            summary[(kind, name)] = (mean("untrained"), mean("acquired"), mean("cpu_acquire") + mean("cpu_untrained") + mean("cpu_acquired"))
        sys.stdout.flush()
    if not args.nobase:
        d_acq = np.mean([summary[(k, "new")][1] - summary[(k, "base")][1] for k in kinds])
        d_unt = np.mean([summary[(k, "new")][0] - summary[(k, "base")][0] for k in kinds])
        cpu = sum(summary[(k, "new")][2] for k in kinds) / max(sum(summary[(k, "base")][2] for k in kinds), 1e-9)
        worst = max(summary[(k, "new")][2] / max(summary[(k, "base")][2], 1e-9) for k in kinds)
        print(f"over {len(kinds)} kinds: acquired {d_acq:+.4f}, untrained {d_unt:+.4f}, gain {d_acq - d_unt:+.4f}; "
              f"cpu total x{cpu:.2f}, worst kind x{worst:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
