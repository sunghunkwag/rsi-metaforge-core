"""Made-up kinds for trying a learner, larger and more varied than those of harness/smoke.py.

Nothing here is benchmark data: every instance is drawn from random numbers. The first five kinds have the
generic layout of the five train kinds (as harness/smoke.py describes them) but are larger and have fast exact
state methods, so that a run looks more like a registered run. The others have layouts that none of the five
train kinds has (an ordered permutation with a relation between options, costs per variable and option with
limited options, a relation between variables with reusable options, a largest-of-terms objective, a domain,
a known start answer, unordered prediction): they are there to see that a learner does not break, and does not
get worse, on forms it was not written around.

``make(kind, seed, number, meter, training, scale)`` builds one instance; ``KINDS`` lists the names.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np

from rsi6.kernel.problem import AssignProblem, PredictProblem


class Packing(AssignProblem):
    """Items into boxes of one capacity, as many boxes as items. [0] boxes in use (soft); [1] overflow (hard)."""

    def __init__(self, rng, meter, scale=1.0):
        n = int(rng.integers(int(40 * scale), int(70 * scale) + 1))
        self.sizes, self.room = rng.integers(20, 101, size=n).astype(float), 150.0
        super().__init__(n, n, hard=[False, True], var_attr=self.sizes[:, None], opt_attr=np.full((n, 1), self.room), meter=meter)

    def partial_totals(self, a):
        on = a >= 0
        load = np.bincount(a[on], weights=self.sizes[on], minlength=self.n_opts)
        return np.array([float(np.count_nonzero(load)), float(np.maximum(load - self.room, 0.0).sum())])

    def _new(self):
        s = super()._new()
        s["load"] = np.zeros(self.n_opts)
        return s

    def _rows(self, s, variables):
        load = s["load"]
        out = np.zeros((len(variables), self.n_opts, 2))
        out[:, :, 0] = (load == 0.0)[None, :]
        new = load[None, :] + self.sizes[variables][:, None]
        out[:, :, 1] = np.maximum(new - self.room, 0.0) - np.maximum(load - self.room, 0.0)[None, :]
        return out

    def _push(self, s, v, o):
        s["a"][v] = o
        s["load"][o] += self.sizes[v]
        load = s["load"]
        s["tot"] = np.array([float(np.count_nonzero(load)), float(np.maximum(load - self.room, 0.0).sum())])

    def score(self, a) -> float:
        boxes, over = self.partial_totals(a)
        return 0.0 if over > 0 else float(min(1.0, math.ceil(self.sizes.sum() / self.room) / boxes))


class Sequencing(AssignProblem):
    """Jobs of several steps, each on one machine. Position k names the job whose next step is placed then.
    [0] the time the last placed step ends (soft); [1] the sum of the ending times (detail)."""

    def __init__(self, rng, meter, scale=1.0):
        jobs, steps = int(rng.integers(int(6 * scale), int(12 * scale) + 1)), int(rng.integers(int(4 * scale), int(8 * scale) + 1))
        self.machine = np.array([rng.permutation(steps) for _ in range(jobs)])
        self.duration = rng.integers(1, 100, size=(jobs, steps)).astype(float)
        self.steps = steps
        super().__init__(jobs * steps, jobs, hard=[False, False], detail=[False, True], ordered=True,
                         capacity=np.full(jobs, steps), occ_attr=(self.duration,), meter=meter)

    def partial_totals(self, a):
        done = np.zeros(self.n_opts, dtype=int)
        job_ready, machine_ready = np.zeros(self.n_opts), np.zeros(self.duration.shape[1])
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
        s = super()._new()
        s["done"] = np.zeros(self.n_opts, dtype=np.int64)
        s["jr"], s["mr"] = np.zeros(self.n_opts), np.zeros(self.steps)
        return s

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 2))
        done = s["done"]
        live = done < self.steps
        k = np.minimum(done, self.steps - 1)
        jobs = np.arange(self.n_opts)
        m = self.machine[jobs, k]
        finish = np.maximum(s["jr"], s["mr"][m]) + self.duration[jobs, k]
        end = s["tot"][0]
        out[0, :, 0] = np.where(live, np.maximum(end, finish) - end, 0.0)
        out[0, :, 1] = np.where(live, finish, 0.0)
        return out

    def _push(self, s, v, o):
        k = s["done"][o]
        m = self.machine[o, k]
        finish = max(s["jr"][o], s["mr"][m]) + self.duration[o, k]
        s["jr"][o] = s["mr"][m] = finish
        s["done"][o] += 1
        s["a"][v] = o
        s["tot"] = np.array([max(s["tot"][0], finish), s["tot"][1] + finish])

    def score(self, a) -> float:
        busy = np.bincount(self.machine.ravel(), weights=self.duration.ravel())
        return float(min(1.0, max(self.duration.sum(axis=1).max(), busy.max()) / self.partial_totals(a)[0]))


class Matching(AssignProblem):
    """Every variable takes an option of its own; two variables cost their flow times the distance of their
    options. One group (soft)."""

    def __init__(self, rng, meter, scale=1.0, start=False):
        n = int(rng.integers(int(12 * scale), int(30 * scale) + 1))
        style = int(rng.integers(3))
        if style == 0:
            self.flow = rng.integers(0, 10, size=(n, n)).astype(float)
        elif style == 1:
            self.flow = (rng.random((n, n)) < 0.3) * rng.integers(1, 50, size=(n, n)).astype(float)
        else:
            f = rng.integers(0, 10, size=(n, n)).astype(float)
            self.flow = f + f.T
        np.fill_diagonal(self.flow, 0.0)
        points = rng.uniform(0.0, 10.0, size=(n, 2))
        self.far = np.abs(points[:, None, :] - points[None, :, :]).sum(axis=2)
        kwargs = {}
        if start:
            first = rng.permutation(n)
            kwargs = {"start_answer": first, "start_totals": self._cost(first)}
        super().__init__(n, n, hard=[False], capacity=np.ones(n, dtype=np.int64), var_var=(self.flow,), opt_opt=(self.far,),
                         meter=meter, **kwargs)

    def _cost(self, a):
        on = np.flatnonzero(a >= 0)
        return np.array([float((self.flow[np.ix_(on, on)] * self.far[np.ix_(a[on], a[on])]).sum())])

    def partial_totals(self, a):
        return self._cost(a)

    def _rows(self, s, variables):
        a = s["a"]
        on = np.flatnonzero(a >= 0)
        out = np.zeros((len(variables), self.n_opts, 1))
        if len(on):
            out[:, :, 0] = self.flow[np.ix_(variables, on)] @ self.far[:, a[on]].T + self.flow[np.ix_(on, variables)].T @ self.far[a[on], :]
        return out

    def _push(self, s, v, o):
        a = s["a"]
        on = np.flatnonzero(a >= 0)
        delta = float(self.flow[v, on] @ self.far[o, a[on]] + self.flow[on, v] @ self.far[a[on], o]) if len(on) else 0.0
        a[v] = o
        s["tot"] = np.array([s["tot"][0] + delta])

    def score(self, a) -> float:
        off = ~np.eye(self.n_vars, dtype=bool)
        chance = self.flow.sum() * self.far.sum() / (self.n_vars * (self.n_vars - 1))
        bound = float(np.sort(self.flow[off])[::-1] @ np.sort(self.far[off]))
        return float(min(1.0, max(0.0, (chance - self.partial_totals(a)[0]) / (chance - bound))))


class Started(Matching):
    """The same with a known start answer (a random one) and its totals."""

    def __init__(self, rng, meter, scale=1.0):
        super().__init__(rng, meter, scale=scale, start=True)


class Selection(AssignProblem):
    """Every item is left (0) or taken (1); a taken item uses several resources, each with a hidden limit.
    [0] minus the worth taken (soft); [1] the amount above the limits (hard)."""

    def __init__(self, rng, meter, scale=1.0):
        n, resources = int(rng.choice((40, 60, 100)) * scale), int(rng.choice((5, 10)))
        self.use = rng.integers(1, 1000, size=(resources, n)).astype(float)
        self.worth = np.round(self.use.mean(axis=0) + 500.0 * rng.random(n))
        self.limit = float(rng.choice((0.25, 0.5, 0.75))) * self.use.sum(axis=1)
        shown = np.zeros((n, 10))
        shown[:, :resources] = self.use.T
        super().__init__(n, 2, hard=[False, True], var_attr=np.column_stack([self.worth, shown]), meter=meter)

    def partial_totals(self, a):
        taken = a == 1
        return np.array([-float(self.worth[taken].sum()), float(np.maximum(self.use[:, taken].sum(axis=1) - self.limit, 0.0).sum())])

    def _new(self):
        s = super()._new()
        s["sum"] = np.zeros(len(self.limit))
        return s

    def _rows(self, s, variables):
        out = np.zeros((len(variables), 2, 2))
        out[:, 1, 0] = -self.worth[variables]
        new = s["sum"][:, None] + self.use[:, variables]
        out[:, 1, 1] = (np.maximum(new - self.limit[:, None], 0.0) - np.maximum(s["sum"] - self.limit, 0.0)[:, None]).sum(axis=0)
        return out

    def _push(self, s, v, o):
        s["a"][v] = o
        if o == 1:
            s["sum"] += self.use[:, v]
            s["tot"] = np.array([s["tot"][0] - self.worth[v], float(np.maximum(s["sum"] - self.limit, 0.0).sum())])

    def score(self, a) -> float:
        worth, over = self.partial_totals(a)
        if over > 0:
            return 0.0
        # a bound from the tightest single resource, taken fractionally
        best = np.inf
        for r in range(len(self.limit)):
            order = np.argsort(-self.worth / self.use[r])
            room, value = self.limit[r], 0.0
            for i in order:
                take = min(1.0, room / self.use[r, i])
                value += take * self.worth[i]
                room -= take * self.use[r, i]
                if room <= 0:
                    break
            best = min(best, value)
        return float(min(1.0, -worth / best))


class Tour(AssignProblem):
    """Position k takes a place of its own; the cost is the way from each place to the next and back to the
    first. Ordered, one soft group, a relation between options."""

    def __init__(self, rng, meter, scale=1.0):
        n = int(rng.integers(int(15 * scale), int(40 * scale) + 1))
        points = rng.uniform(0.0, 100.0, size=(n, 2))
        self.far = np.sqrt(((points[:, None, :] - points[None, :, :]) ** 2).sum(axis=2))
        super().__init__(n, n, hard=[False], ordered=True, capacity=np.ones(n, dtype=np.int64), opt_opt=(self.far,), meter=meter)

    def partial_totals(self, a):
        k = int(np.count_nonzero(a >= 0))
        total = float(self.far[a[:k - 1], a[1:k]].sum()) if k > 1 else 0.0
        if k == self.n_vars and k > 1:
            total += float(self.far[a[-1], a[0]])
        return np.array([total])

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 1))
        k = s["n"]
        if k > 0:
            row = self.far[s["a"][k - 1]].copy()
            if k == self.n_vars - 1:
                row = row + self.far[:, s["a"][0]]
            out[0, :, 0] = row
        return out

    def _push(self, s, v, o):
        k = s["n"]
        delta = 0.0
        if k > 0:
            delta = self.far[s["a"][k - 1], o] + (self.far[o, s["a"][0]] if k == self.n_vars - 1 else 0.0)
        s["a"][v] = o
        s["tot"] = np.array([s["tot"][0] + delta])

    def score(self, a) -> float:
        # against a bound: half the sum of the two shortest ways out of every place
        part = np.sort(self.far + np.diag(np.full(self.n_vars, np.inf)), axis=1)[:, :2].sum() / 2.0
        return float(min(1.0, part / self.partial_totals(a)[0]))


class Agents(AssignProblem):
    """Every task goes to an agent; a task costs and weighs by agent; the agents have limits (shown as an
    attribute of the options). [0] cost (soft); [1] weight above the limits (hard). Free order, reusable
    options; with ``restricted`` some agents cannot take some tasks (a domain)."""

    def __init__(self, rng, meter, scale=1.0, restricted=False):
        n, m = int(rng.integers(int(20 * scale), int(40 * scale) + 1)), int(rng.integers(4, 9))
        self.weight = rng.integers(5, 26, size=(n, m)).astype(float)
        self.cost = np.round(111.0 - 3.0 * self.weight + 10.0 * rng.random((n, m)))
        self.limit = np.round(0.8 * self.weight.sum(axis=0) / m)
        domain = None
        if restricted:
            domain = rng.random((n, m)) < 0.7
            domain[np.arange(n), rng.integers(m, size=n)] = True
        super().__init__(n, m, hard=[False, True], var_opt=(self.cost, self.weight), opt_attr=self.limit[:, None], domain=domain,
                         meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        load = np.bincount(a[on], weights=self.weight[on, a[on]], minlength=self.n_opts)
        return np.array([float(self.cost[on, a[on]].sum()), float(np.maximum(load - self.limit, 0.0).sum())])

    def _new(self):
        s = super()._new()
        s["load"] = np.zeros(self.n_opts)
        return s

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 2))
        out[:, :, 0] = self.cost[variables]
        load = s["load"]
        out[:, :, 1] = np.maximum(load[None, :] + self.weight[variables] - self.limit, 0.0) - np.maximum(load - self.limit, 0.0)[None, :]
        return out

    def _push(self, s, v, o):
        s["a"][v] = o
        s["load"][o] += self.weight[v, o]
        s["tot"] = np.array([s["tot"][0] + self.cost[v, o], float(np.maximum(s["load"] - self.limit, 0.0).sum())])

    def score(self, a) -> float:
        cost, over = self.partial_totals(a)
        return 0.0 if over > 0 else float(min(1.0, self.cost.min(axis=1).sum() / cost))


class Restricted(Agents):
    def __init__(self, rng, meter, scale=1.0):
        super().__init__(rng, meter, scale=scale, restricted=True)


class Colours(AssignProblem):
    """Nodes take one of k classes; two linked nodes in one class are a conflict. [0] the number of classes in
    use (soft); [1] conflicts (hard). A relation between variables, reusable options."""

    def __init__(self, rng, meter, scale=1.0):
        n, k = int(rng.integers(int(20 * scale), int(40 * scale) + 1)), int(rng.integers(6, 10))
        hidden = rng.integers(k - 2, size=n)
        link = (rng.random((n, n)) < 0.25) & (hidden[:, None] != hidden[None, :])
        self.link = np.triu(link, 1)
        self.link = (self.link | self.link.T).astype(float)
        self.best = k - 2
        super().__init__(n, k, hard=[False, True], var_var=(self.link,), meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        same = (a[on][:, None] == a[on][None, :]) & (self.link[np.ix_(on, on)] > 0)
        return np.array([float(len(np.unique(a[on]))), float(same.sum() / 2.0)])

    def _rows(self, s, variables):
        a = s["a"]
        on = np.flatnonzero(a >= 0)
        out = np.zeros((len(variables), self.n_opts, 2))
        used = np.bincount(a[on], minlength=self.n_opts)
        out[:, :, 0] = (used == 0)[None, :]
        if len(on):
            onehot = np.zeros((len(on), self.n_opts))
            onehot[np.arange(len(on)), a[on]] = 1.0
            out[:, :, 1] = self.link[np.ix_(variables, on)] @ onehot
        return out

    def score(self, a) -> float:
        used, bad = self.partial_totals(a)
        return 0.0 if bad > 0 else float(min(1.0, self.best / used))


class Loads(AssignProblem):
    """Jobs of given lengths go to one of m machines; the cost is the largest load. [0] the largest load
    (soft); [1] the sum of the loads at which jobs end (detail). Free order, reusable options."""

    def __init__(self, rng, meter, scale=1.0):
        n, m = int(rng.integers(int(20 * scale), int(50 * scale) + 1)), int(rng.integers(3, 8))
        self.length = rng.integers(1, 100, size=n).astype(float)
        super().__init__(n, m, hard=[False, False], detail=[False, True], var_attr=self.length[:, None], meter=meter)

    def partial_totals(self, a):
        on = a >= 0
        load = np.bincount(a[on], weights=self.length[on], minlength=self.n_opts)
        return np.array([float(load.max()), float(load.sum())])

    def score(self, a) -> float:
        bound = max(self.length.sum() / self.n_opts, self.length.max())
        return float(min(1.0, bound / self.partial_totals(a)[0]))


class Series(PredictProblem):
    """Points of a series with a level, a trend, a period and noise of its own; the queries are its next
    positions. The score is one minus the symmetric percentage error over 200."""

    def __init__(self, rng, meter, training, scale=1.0):
        history, horizon, period = int(rng.integers(24, 150)), int(rng.choice((6, 8, 13, 18))), int(rng.choice((1, 4, 12, 52)))
        t = np.arange(history + horizon, dtype=float)
        level = rng.uniform(10.0, 5000.0)
        walk = np.cumsum(rng.standard_normal(len(t))) * rng.uniform(0.0, 0.03)
        season = rng.uniform(0.0, 0.15) * np.sin(2.0 * np.pi * t / period + rng.uniform(0, 6.28)) if period > 1 else 0.0
        y = level * np.maximum(0.05, 1.0 + rng.uniform(-0.004, 0.012) * t + season + walk + rng.uniform(0.0, 0.03) * rng.standard_normal(len(t)))
        self.future = y[history:]
        super().__init__(t[:history, None], y[:history], t[history:, None], True, target=self.future if training else None, meter=meter)

    def score(self, answer) -> float:
        error = np.mean(200.0 * np.abs(answer - self.future) / (np.abs(answer) + np.abs(self.future) + 1e-12))
        return float(1.0 - min(error, 200.0) / 200.0)


class Surface(PredictProblem):
    """Unordered entities with three attributes; the target is a smooth function of them (the same form in
    every instance, other coefficients) plus noise."""

    def __init__(self, rng, meter, training, scale=1.0):
        m, h = int(rng.integers(30, 80)), int(rng.integers(8, 20))
        x = rng.uniform(-1.0, 1.0, size=(m + h, 3))
        w = rng.uniform(-2.0, 2.0, size=3)
        y = 5.0 + x @ w + 0.5 * x[:, 0] * x[:, 1] + 0.1 * rng.standard_normal(m + h)
        self.future = y[m:]
        super().__init__(x[:m], y[:m], x[m:], False, target=self.future if training else None, meter=meter)

    def score(self, answer) -> float:
        error = np.mean(np.abs(answer - self.future)) / (np.std(self.future) + 1e-12)
        return float(max(0.0, 1.0 - 0.5 * error))


ASSIGN = {"packing": Packing, "sequencing": Sequencing, "matching": Matching, "selection": Selection, "tour": Tour,
          "agents": Agents, "restricted": Restricted, "colours": Colours, "loads": Loads, "started": Started}
PREDICT = {"series": Series, "surface": Surface}
KINDS = tuple(ASSIGN) + tuple(PREDICT)
SHAPED_LIKE_TRAIN = ("packing", "sequencing", "matching", "selection", "series")


def make(kind: str, seed: int, number: int, meter, training: bool, scale: float = 1.0):
    rng = np.random.default_rng([seed, KINDS.index(kind), number])
    if kind in PREDICT:
        return PREDICT[kind](rng, meter, training, scale=scale)
    return ASSIGN[kind](rng, meter, scale=scale)
