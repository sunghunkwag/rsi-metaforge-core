"""A local test bed: made-up instances of realistic size with fast incremental state methods.

    python proposal/tools/bench.py proposal/learner.py [--kinds bins,shop,quad,sack,series,plain,fix]
                                   [--seeds 1,2,3] [--base] [--fresh 12] [--control]

Run from the folder that holds ``rsi6/`` (PYTHONPATH unset). ``--base`` also runs the incumbent
(``incumbent/g1a_s2.py``, or the file given by ``--base-file``) on the same instances and prints
both, with the CPU ratio. ``--control`` also answers every fresh instance with each capability that
holds nothing learned (the learner's own ``controls(problems)`` if it has one, else the recipe of
``record/controls.md`` for the incumbent) and prints the learned part: the acquired score minus the
best of the untrained score and the controls, each a mean over the seeds of a kind.

The kinds have the generic layout of the five train kinds of the record (which arrays a view
exposes, ordered or not, capacities, hard and detail groups) at sizes close to the recorded ones,
plus four layouts no train kind has: ``plain`` (prediction without an order), ``fix`` (an
assignment problem that comes with a start answer and a domain), ``route`` (ordered variables whose
options are used once) and ``tasks`` (free variables with descriptors, a domain and capacities). The data are random numbers; the
references are simple bounds or the best of a few strong heuristics. Scores here are not benchmark
scores, but the protocol, the unit budgets and the unit accounting are the kernel's (copied from
``harness/smoke.py``), and the state methods are fast, so CPU is dominated by the learner as on
the real kinds.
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
ROOT = HERE
while not os.path.isfile(os.path.join(ROOT, "rsi6", "kernel", "problem.py")):
    ROOT = os.path.dirname(ROOT)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np

from rsi6.kernel.problem import AssignProblem, Meter, PredictProblem, view

BUDGET = {"train": 40.0, "test_c": 2.0, "test_e": 1.0}
N_TRAIN = 16
REFS = {}


class Bins(AssignProblem):
    """Items into boxes of one capacity. Groups: [0] boxes in use (soft); [1] size above capacity (hard)."""

    def __init__(self, rng, meter, fresh):
        n = int(rng.choice((120, 250))) if fresh else int(rng.choice((120, 250, 500)))
        self.sizes = rng.integers(20, 101, size=n).astype(float)
        self.room = 150.0
        m = int(math.ceil(self.sizes.sum() / self.room * 1.6)) + 2
        super().__init__(n, m, hard=[False, True], var_attr=self.sizes[:, None], opt_attr=np.full((m, 1), self.room), meter=meter)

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
        out[:, :, 0] = (load == 0.0)[None, :]
        new = load[None, :] + self.sizes[variables][:, None]
        out[:, :, 1] = np.maximum(new - self.room, 0.0) - np.maximum(load - self.room, 0.0)[None, :]
        return out

    def _push(self, s, v, o):
        size, load = self.sizes[v], s["load"]
        s["tot"] = s["tot"] + np.array([float(load[o] == 0.0), max(load[o] + size - self.room, 0.0) - max(load[o] - self.room, 0.0)])
        load[o] += size
        s["a"][v] = o

    def score(self, a):
        boxes, over = self.partial_totals(a)
        return 0.0 if over > 0 else float(min(1.0, math.ceil(self.sizes.sum() / self.room) / boxes))


class Shop(AssignProblem):
    """Jobs of several steps on machines; position k names the job whose next step is placed then.
    Groups: [0] the time the last placed step ends (soft); [1] the sum of the ending times (detail)."""

    def __init__(self, rng, meter, fresh):
        jobs, steps = [(10, 5), (15, 5), (20, 5), (10, 10), (15, 10), (20, 10), (15, 15), (20, 15)][int(rng.integers(8))]
        self.machine = np.array([rng.permutation(steps) for _ in range(jobs)])
        self.duration = rng.integers(1, 100, size=(jobs, steps)).astype(float)
        self.steps = steps
        super().__init__(jobs * steps, jobs, hard=[False, False], detail=[False, True], ordered=True,
                         capacity=np.full(jobs, steps), occ_attr=(self.duration,), meter=meter)

    def partial_totals(self, a):
        done = np.zeros(self.n_opts, dtype=int)
        job_ready, machine_ready = [0.0] * self.n_opts, [0.0] * self.steps
        end = total = 0.0
        mach, dur = self.machine.tolist(), self.duration.tolist()
        for j in a.tolist():
            if j < 0:
                break
            k = done[j]
            m = mach[j][k]
            finish = max(job_ready[j], machine_ready[m]) + dur[j][k]
            job_ready[j] = machine_ready[m] = finish
            done[j] += 1
            end, total = max(end, finish), total + finish
        return np.array([end, total])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(2), "n": 0, "jr": np.zeros(self.n_opts), "mr": np.zeros(self.steps)}

    def _rows(self, s, variables):
        used = s["used"]
        k = np.minimum(used, self.steps - 1)
        jobs = np.arange(self.n_opts)
        m = self.machine[jobs, k]
        finish = np.maximum(s["jr"], s["mr"][m]) + self.duration[jobs, k]
        out = np.zeros((len(variables), self.n_opts, 2))
        ok = used < self.steps
        out[:, :, 0] = np.where(ok, np.maximum(finish - s["tot"][0], 0.0), 0.0)[None, :]
        out[:, :, 1] = np.where(ok, finish, 0.0)[None, :]
        return out

    def _push(self, s, v, o):
        k = int(s["used"][o])
        m = self.machine[o, k]
        finish = max(s["jr"][o], s["mr"][m]) + self.duration[o, k]
        s["jr"][o] = s["mr"][m] = finish
        s["tot"] = np.array([max(s["tot"][0], finish), s["tot"][1] + finish])
        s["a"][v] = o

    def score(self, a):
        busy = np.bincount(self.machine.ravel(), weights=self.duration.ravel())
        return float(min(1.0, max(self.duration.sum(axis=1).max(), busy.max()) / self.partial_totals(a)[0]))


class Quad(AssignProblem):
    """Every variable takes an option of its own; two variables cost their flow times the distance of
    their options. One group: the cost of the pairs placed (soft)."""

    def __init__(self, rng, meter, fresh):
        n = int(rng.integers(20, 61))
        style = int(rng.integers(3))
        if style == 0:                                           # grid distances, sparse flows
            side = int(math.ceil(math.sqrt(n)))
            pts = np.array([(i // side, i % side) for i in range(n)], dtype=float)
            far = np.abs(pts[:, None, :] - pts[None, :, :]).sum(axis=2)
            flow = rng.integers(0, 10, size=(n, n)).astype(float) * (rng.random((n, n)) < 0.4)
            flow = flow + flow.T
        elif style == 1:                                         # random distances and flows, not symmetric
            far = rng.integers(1, 100, size=(n, n)).astype(float)
            flow = rng.integers(0, 100, size=(n, n)).astype(float)
        else:                                                    # clustered points, a few heavy flows
            pts = rng.uniform(0.0, 100.0, size=(n, 2))
            far = np.round(np.sqrt(((pts[:, None, :] - pts[None, :, :]) ** 2).sum(axis=2)))
            flow = np.round(rng.pareto(1.5, size=(n, n)) * 3.0) * (rng.random((n, n)) < 0.3)
            flow = flow + flow.T
        np.fill_diagonal(far, 0.0)
        np.fill_diagonal(flow, 0.0)
        self.flow, self.far = flow, far
        self._ref = None
        self._seed = int(rng.integers(1 << 30))
        super().__init__(n, n, hard=[False], capacity=np.ones(n, dtype=np.int64), var_var=(flow,), opt_opt=(far,), meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        return np.array([float((self.flow[np.ix_(on, on)] * self.far[np.ix_(a[on], a[on])]).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(1), "n": 0}

    def _delta(self, s, variables):
        on = np.flatnonzero(s["a"] >= 0)
        if len(on) == 0:
            return np.zeros((len(variables), self.n_opts))
        at = s["a"][on]
        return self.flow[np.ix_(variables, on)] @ self.far[:, at].T + self.flow[np.ix_(on, variables)].T @ self.far[at, :]

    def _rows(self, s, variables):
        return self._delta(s, np.asarray(variables))[:, :, None]

    def _push(self, s, v, o):
        on = np.flatnonzero(s["a"] >= 0)
        at = s["a"][on]
        s["tot"] = s["tot"] + float(self.flow[v, on] @ self.far[o, at] + self.flow[on, v] @ self.far[at, o])
        s["a"][v] = o

    def cost(self, a):
        return float((self.flow * self.far[np.ix_(a, a)]).sum())

    def reference(self):
        """The best of a few descents over exchanges of two variables (first improvement)."""
        if self._ref is None:
            rng = np.random.default_rng(self._seed)
            best = math.inf
            for _ in range(4):
                a = rng.permutation(self.n_vars)
                c = self.cost(a)
                improved = True
                while improved:
                    improved = False
                    for i in range(self.n_vars - 1):
                        for j in range(i + 1, self.n_vars):
                            b = a.copy()
                            b[i], b[j] = b[j], b[i]
                            d = self._swap_delta(a, i, j)
                            if d < -1e-9:
                                a, c, improved = b, c + d, True
                best = min(best, c)
            self._ref = best
        return self._ref

    def _swap_delta(self, a, i, j):
        F, D = self.flow, self.far
        ai, aj = a[i], a[j]
        d = (F[i] * (D[aj, a] - D[ai, a])).sum() + (F[j] * (D[ai, a] - D[aj, a])).sum() \
            + (F[:, i] * (D[a, aj] - D[a, ai])).sum() + (F[:, j] * (D[a, ai] - D[a, aj])).sum()
        # the four entries among i and j were counted with the old positions of the other one
        d -= F[i, i] * (D[aj, ai] - D[ai, ai]) + F[i, j] * (D[aj, aj] - D[ai, aj]) + F[j, i] * (D[ai, ai] - D[aj, ai]) \
            + F[j, j] * (D[ai, aj] - D[aj, aj])
        d -= F[i, i] * (D[ai, aj] - D[ai, ai]) + F[j, i] * (D[aj, aj] - D[aj, ai]) + F[i, j] * (D[ai, ai] - D[ai, aj]) \
            + F[j, j] * (D[aj, ai] - D[aj, aj])
        d += F[i, i] * (D[aj, aj] - D[ai, ai]) + F[i, j] * (D[aj, ai] - D[ai, aj]) + F[j, i] * (D[ai, aj] - D[aj, ai]) \
            + F[j, j] * (D[ai, ai] - D[aj, aj])
        return float(d)

    def score(self, a):
        chance = self.flow.sum() * self.far.sum() / (self.n_vars * (self.n_vars - 1))
        ref = self.reference()
        return float(min(1.0, max(0.0, (chance - self.cost(np.asarray(a))) / (chance - ref))))


class Sack(AssignProblem):
    """Every item is left (0) or taken (1); a taken item uses several resources, each with a limit.
    Groups: [0] minus the worth of the taken items (soft); [1] the amount above the limits (hard).
    The attributes of an item: its worth and its use of each of ten resources (zeros where an instance has fewer)."""

    def __init__(self, rng, meter, fresh):
        n = 100 if fresh else int(rng.choice((100, 100, 250, 500)))
        k = 10 if fresh else int(rng.choice((5, 10)))
        self.use = rng.integers(1, 1000, size=(k, n)).astype(float)
        self.limit = float(rng.choice((0.25, 0.5, 0.75))) * self.use.sum(axis=1)
        self.worth = np.round(self.use.mean(axis=0) + 500.0 * rng.random(n))
        shown = np.zeros((n, 10))
        shown[:, :k] = self.use.T
        self._ref = None
        super().__init__(n, 2, hard=[False, True], var_attr=np.column_stack([self.worth, shown]), meter=meter)

    def partial_totals(self, a):
        taken = a == 1
        return np.array([-float(self.worth[taken].sum()), float(np.maximum(self.use[:, taken].sum(axis=1) - self.limit, 0.0).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(2, dtype=np.int64), "tot": np.zeros(2),
                "n": 0, "load": np.zeros(len(self.limit))}

    def _rows(self, s, variables):
        out = np.zeros((len(variables), 2, 2))
        out[:, 1, 0] = -self.worth[variables]
        new = s["load"][:, None] + self.use[:, variables]
        out[:, 1, 1] = np.maximum(new - self.limit[:, None], 0.0).sum(axis=0) - np.maximum(s["load"] - self.limit, 0.0).sum()
        return out

    def _push(self, s, v, o):
        if o == 1:
            before = np.maximum(s["load"] - self.limit, 0.0).sum()
            s["load"] += self.use[:, v]
            s["tot"] = s["tot"] + np.array([-self.worth[v], np.maximum(s["load"] - self.limit, 0.0).sum() - before])
        s["a"][v] = o

    def reference(self):
        """The best of a few greedy fills by worth over scaled use, each followed by exchanges."""
        if self._ref is None:
            best = 0.0
            for power in (0.5, 1.0, 2.0):
                load = np.zeros(len(self.limit))
                taken = np.zeros(self.n_vars, dtype=bool)
                for _ in range(3):
                    slack = np.maximum(self.limit - load, 1e-9) / self.limit
                    ratio = self.worth / ((self.use / self.limit[:, None]) / slack[:, None] ** power).sum(axis=0)
                    for v in np.argsort(-ratio):
                        if not taken[v] and np.all(load + self.use[:, v] <= self.limit):
                            taken[v] = True
                            load += self.use[:, v]
                    # exchanges of one taken and one left item that raise the worth
                    for _ in range(2):
                        for v in np.flatnonzero(~taken)[np.argsort(-self.worth[~taken])]:
                            room = self.limit - load - self.use[:, v]
                            if np.all(room >= 0):
                                taken[v] = True
                                load += self.use[:, v]
                                continue
                            inside = np.flatnonzero(taken & (self.worth < self.worth[v]))
                            if len(inside) == 0:
                                continue
                            fits = np.all(room[:, None] + self.use[:, inside] >= 0, axis=0)
                            if fits.any():
                                u = inside[fits][np.argmin(self.worth[inside[fits]])]
                                taken[u], taken[v] = False, True
                                load += self.use[:, v] - self.use[:, u]
                    best = max(best, float(self.worth[taken].sum()))
            self._ref = best
        return self._ref

    def score(self, a):
        worth, over = self.partial_totals(np.asarray(a))
        return 0.0 if over > 0 else float(min(1.0, -worth / self.reference()))


class Fix(AssignProblem):
    """Tasks go to agents with limited room; a start answer and a domain are given. Groups: [0] the cost of the
    task on its agent (soft); [1] the load above an agent's room (hard). ``var_opt`` holds the costs and the loads."""

    def __init__(self, rng, meter, fresh):
        n, m = int(rng.integers(40, 101)), int(rng.choice((5, 8, 10)))
        self.cost = rng.integers(10, 51, size=(n, m)).astype(float)
        self.load = rng.integers(5, 26, size=(n, m)).astype(float)
        self.room = 0.9 * self.load.sum(axis=0) / m * 1.3
        domain = rng.random((n, m)) < 0.8
        domain[np.arange(n), rng.integers(m, size=n)] = True
        # a start answer: every task on an agent of its domain with the most room left
        left, start = self.room.copy(), np.zeros(n, dtype=np.int64)
        for v in rng.permutation(n):
            o = int(np.argmax(np.where(domain[v], left - self.load[v], -np.inf)))
            start[v] = o
            left[o] -= self.load[v, o]
        self._lb = float(np.where(domain, self.cost, np.inf).min(axis=1).sum())
        super().__init__(n, m, hard=[False, True], var_opt=(self.cost, self.load), opt_attr=self.room[:, None], domain=domain,
                         start_answer=start, meter=meter)
        self.start_totals = np.asarray(self.partial_totals(start), dtype=float)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        used = np.bincount(a[on], weights=self.load[on, a[on]], minlength=self.n_opts)
        return np.array([float(self.cost[on, a[on]].sum()), float(np.maximum(used - self.room, 0.0).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(2), "n": 0, "w": np.zeros(self.n_opts)}

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 2))
        out[:, :, 0] = self.cost[variables]
        out[:, :, 1] = np.maximum(s["w"][None, :] + self.load[variables] - self.room, 0.0) - np.maximum(s["w"] - self.room, 0.0)[None, :]
        return out

    def _push(self, s, v, o):
        before = max(s["w"][o] - self.room[o], 0.0)
        s["w"][o] += self.load[v, o]
        s["tot"] = s["tot"] + np.array([self.cost[v, o], max(s["w"][o] - self.room[o], 0.0) - before])
        s["a"][v] = o

    def score(self, a):
        cost, over = self.partial_totals(np.asarray(a))
        return 0.0 if over > 0 else float(min(1.0, self._lb / cost))


class Route(AssignProblem):
    """Position k of a round trip takes one place; every place is taken once. One group: the length of the
    trip so far, closed when the last position is filled (soft). ``opt_opt`` holds the distances and
    ``opt_attr`` the coordinates. A layout no train kind has: ordered variables with options used once."""

    def __init__(self, rng, meter, fresh):
        n = int(rng.integers(30, 81))
        self.pts = rng.uniform(0.0, 100.0, size=(n, 2))
        self.far = np.sqrt(((self.pts[:, None, :] - self.pts[None, :, :]) ** 2).sum(axis=2))
        self._ref = None
        super().__init__(n, n, hard=[False], ordered=True, capacity=np.ones(n, dtype=np.int64), opt_opt=(self.far,),
                         opt_attr=self.pts, meter=meter)

    def partial_totals(self, a):
        k = int(np.count_nonzero(a >= 0))
        total = float(self.far[a[:k - 1], a[1:k]].sum()) if k > 1 else 0.0
        if k == self.n_vars and k > 1:
            total += float(self.far[a[-1], a[0]])
        return np.array([total])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(1), "n": 0}

    def _rows(self, s, variables):
        k = s["n"]
        row = np.zeros(self.n_opts)
        if k > 0:
            row = self.far[s["a"][k - 1]].copy()
            if k == self.n_vars - 1:
                row = row + self.far[:, s["a"][0]]
        return np.repeat(row[None, :, None], len(variables), axis=0)

    def _push(self, s, v, o):
        k = s["n"]
        add = 0.0
        if k > 0:
            add = self.far[s["a"][k - 1], o] + (self.far[o, s["a"][0]] if k == self.n_vars - 1 else 0.0)
        s["tot"] = s["tot"] + add
        s["a"][v] = o

    def reference(self):
        """Nearest place first, then reversals of a stretch while they shorten the trip."""
        if self._ref is None:
            n, far = self.n_vars, self.far
            ring, left = [0], set(range(1, n))
            while left:
                nxt = min(left, key=lambda j: far[ring[-1], j])
                ring.append(nxt)
                left.remove(nxt)
            improved = True
            while improved:
                improved = False
                for i in range(1, n - 1):
                    for j in range(i + 1, n):
                        a, b, c, d = ring[i - 1], ring[i], ring[j], ring[(j + 1) % n]
                        if far[a, c] + far[b, d] < far[a, b] + far[c, d] - 1e-9:
                            ring[i:j + 1] = ring[i:j + 1][::-1]
                            improved = True
            self._ref = float(sum(far[ring[k], ring[(k + 1) % n]] for k in range(n)))
        return self._ref

    def score(self, a):
        return float(min(1.0, self.reference() / self.partial_totals(np.asarray(a))[0]))


class Tasks(AssignProblem):
    """Tasks go to agents; an agent takes a limited number of tasks and has limited room, and a task may go only
    to some agents (a domain). Groups: [0] the cost (soft); [1] the load above the room (hard). ``var_attr`` holds
    two sizes of a task, ``var_opt`` its cost and load on every agent. A layout no train kind has: free variables
    with descriptors of their own, a domain and capacities above one."""

    def __init__(self, rng, meter, fresh):
        n, m = int(rng.integers(40, 121)), int(rng.choice((5, 8, 10)))
        size = rng.integers(5, 26, size=n).astype(float)
        self.cost = rng.integers(10, 51, size=(n, m)).astype(float)
        self.load = np.round(size[:, None] * rng.uniform(0.7, 1.3, size=(n, m)))
        self.room = np.full(m, 1.15 * size.sum() / m)
        domain = rng.random((n, m)) < 0.8
        domain[np.arange(n), rng.integers(m, size=n)] = True
        self._lb = float(np.where(domain, self.cost, np.inf).min(axis=1).sum())
        super().__init__(n, m, hard=[False, True], capacity=np.full(m, int(math.ceil(1.5 * n / m))),
                         var_attr=np.column_stack([size, self.cost.min(axis=1)]), var_opt=(self.cost, self.load),
                         opt_attr=self.room[:, None], domain=domain, meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        used = np.bincount(a[on], weights=self.load[on, a[on]], minlength=self.n_opts)
        return np.array([float(self.cost[on, a[on]].sum()), float(np.maximum(used - self.room, 0.0).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64),
                "tot": np.zeros(2), "n": 0, "w": np.zeros(self.n_opts)}

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 2))
        out[:, :, 0] = self.cost[variables]
        out[:, :, 1] = np.maximum(s["w"][None, :] + self.load[variables] - self.room, 0.0) - np.maximum(s["w"] - self.room, 0.0)[None, :]
        return out

    def _push(self, s, v, o):
        before = max(s["w"][o] - self.room[o], 0.0)
        s["w"][o] += self.load[v, o]
        s["tot"] = s["tot"] + np.array([self.cost[v, o], max(s["w"][o] - self.room[o], 0.0) - before])
        s["a"][v] = o

    def score(self, a):
        cost, over = self.partial_totals(np.asarray(a))
        return 0.0 if over > 0 else float(min(1.0, self._lb / cost))


class Cut(AssignProblem):
    """Nodes go to one of two sides; the edges between the sides count. One group: minus the weight of
    the edges cut (soft). ``var_var`` holds the weights. A layout no train kind has: two options, pairs."""

    def __init__(self, rng, meter, fresh):
        n = int(rng.integers(60, 151))
        dense = float(rng.uniform(0.05, 0.25))
        W = (rng.random((n, n)) < dense).astype(float)
        if rng.random() < 0.4:
            W = W * rng.choice((-1.0, 1.0), size=(n, n))
        W = np.triu(W, 1)
        self.W = W + W.T
        self._ref = None
        self._seed = int(rng.integers(1 << 30))
        super().__init__(n, 2, hard=[False], var_var=(self.W,), meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        sub = self.W[np.ix_(on, on)]
        return np.array([-0.5 * float((sub * (a[on][:, None] != a[on][None, :])).sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(2, dtype=np.int64), "tot": np.zeros(1), "n": 0}

    def _rows(self, s, variables):
        a = s["a"]
        on = a >= 0
        out = np.zeros((len(variables), 2, 1))
        for o in range(2):
            out[:, o, 0] = -(self.W[np.asarray(variables)][:, on] * (a[on] != o)[None, :]).sum(axis=1)
        return out

    def _push(self, s, v, o):
        a = s["a"]
        on = a >= 0
        s["tot"] = s["tot"] - float((self.W[v, on] * (a[on] != o)).sum())
        a[v] = o

    def cut(self, a):
        return 0.5 * float((self.W * (a[:, None] != a[None, :])).sum())

    def reference(self):
        """The best of a few one-flip descents from random sides."""
        if self._ref is None:
            rng = np.random.default_rng(self._seed)
            best = -math.inf
            for _ in range(4):
                a = rng.integers(2, size=self.n_vars)
                while True:
                    s = 2.0 * a - 1.0
                    gain = (self.W * (s[:, None] == s[None, :])).sum(axis=1) - (self.W * (s[:, None] != s[None, :])).sum(axis=1)
                    i = int(np.argmax(gain))
                    if gain[i] <= 1e-9:
                        break
                    a[i] = 1 - a[i]
                best = max(best, self.cut(a))
            self._ref = best
        return self._ref

    def score(self, a):
        ref = self.reference()
        return float(min(1.0, max(0.0, self.cut(np.asarray(a)) / ref))) if ref > 0 else 0.0


class Color(AssignProblem):
    """Nodes take one of k colours; neighbours must differ. Groups: [0] colours in use (soft); [1] pairs of
    neighbours with one colour (hard). ``var_var`` holds the edges. A layout no train kind has."""

    def __init__(self, rng, meter, fresh):
        n = int(rng.integers(40, 101))
        dense = float(rng.uniform(0.08, 0.25))
        A = np.triu((rng.random((n, n)) < dense).astype(float), 1)
        self.A = A + A.T
        self.k_ref = self.dsatur()
        k = self.k_ref + 3
        super().__init__(n, k, hard=[False, True], var_var=(self.A,), meter=meter)

    def dsatur(self):
        n = len(self.A)
        col = np.full(n, -1)
        deg = self.A.sum(axis=1)
        for _ in range(n):
            sat = np.array([len(set(col[(self.A[i] > 0) & (col >= 0)].tolist())) if col[i] < 0 else -1 for i in range(n)])
            i = int(np.lexsort((-deg, -sat))[0]) if False else int(max(range(n), key=lambda j: (sat[j], deg[j])))
            used = set(col[(self.A[i] > 0) & (col >= 0)].tolist())
            c = 0
            while c in used:
                c += 1
            col[i] = c
        return int(col.max()) + 1

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        sub = self.A[np.ix_(on, on)]
        clash = 0.5 * float((sub * (a[on][:, None] == a[on][None, :])).sum())
        return np.array([float(len(set(a[on].tolist()))), clash])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64), "tot": np.zeros(2), "n": 0}

    def _rows(self, s, variables):
        a = s["a"]
        on = a >= 0
        out = np.zeros((len(variables), self.n_opts, 2))
        out[:, :, 0] = (s["used"] == 0)[None, :]
        nb = self.A[np.asarray(variables)][:, on]
        for o in range(self.n_opts):
            out[:, o, 1] = (nb * (a[on] == o)[None, :]).sum(axis=1)
        return out

    def _push(self, s, v, o):
        a = s["a"]
        on = a >= 0
        s["tot"] = s["tot"] + np.array([float(s["used"][o] == 0), float((self.A[v, on] * (a[on] == o)).sum())])
        a[v] = o

    def score(self, a):
        k, clash = self.partial_totals(np.asarray(a))
        return 0.0 if clash > 0 else float(min(1.0, self.k_ref / k))


class Site(AssignProblem):
    """Customers go to sites; a site in use costs its opening cost. One group: the distances plus the opening
    costs of the sites in use (soft). ``var_opt`` holds the distances, ``opt_attr`` the opening costs."""

    def __init__(self, rng, meter, fresh):
        n, m = int(rng.integers(50, 151)), int(rng.integers(10, 31))
        pc, ps = rng.uniform(0, 100, size=(n, 2)), rng.uniform(0, 100, size=(m, 2))
        self.D = np.round(np.sqrt(((pc[:, None, :] - ps[None, :, :]) ** 2).sum(axis=2)) * rng.uniform(0.5, 2.0, size=n)[:, None])
        self.F = np.round(rng.uniform(50, 600, size=m))
        self._ref = None
        super().__init__(n, m, hard=[False], var_opt=(self.D,), opt_attr=self.F[:, None], meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        open_ = np.unique(a[on])
        return np.array([float(self.D[on, a[on]].sum() + self.F[open_].sum())])

    def _new(self):
        return {"a": np.full(self.n_vars, -1, dtype=np.int64), "used": np.zeros(self.n_opts, dtype=np.int64), "tot": np.zeros(1), "n": 0}

    def _rows(self, s, variables):
        out = np.zeros((len(variables), self.n_opts, 1))
        out[:, :, 0] = self.D[np.asarray(variables)] + (s["used"] == 0)[None, :] * self.F[None, :]
        return out

    def _push(self, s, v, o):
        s["tot"] = s["tot"] + float(self.D[v, o] + (self.F[o] if s["used"][o] == 0 else 0.0))
        s["a"][v] = o

    def cost(self, open_mask):
        return float(np.where(open_mask[None, :], self.D, np.inf).min(axis=1).sum() + self.F[open_mask].sum())

    def reference(self):
        """Sites added while that lowers the cost, then single sites dropped, added or exchanged while that does."""
        if self._ref is None:
            m = self.n_opts
            open_ = np.zeros(m, dtype=bool)
            open_[int(np.argmin([self.cost(np.eye(m, dtype=bool)[o]) for o in range(m)]))] = True
            best = self.cost(open_)
            improved = True
            while improved:
                improved = False
                for o in range(m):
                    trial = open_.copy()
                    trial[o] = not trial[o]
                    if trial.any():
                        c = self.cost(trial)
                        if c < best - 1e-9:
                            open_, best, improved = trial, c, True
            self._ref = best
        return self._ref

    def score(self, a):
        return float(min(1.0, self.reference() / self.partial_totals(np.asarray(a))[0]))


class Series(PredictProblem):
    """A series with a level, a wandering trend and for some a period; the queries are its next positions.
    The score is one minus the symmetric percentage error over 200."""

    def __init__(self, rng, meter, training, fresh):
        style = int(rng.integers(3))
        history = int(rng.integers(20, 45)) if style == 0 else int(rng.integers(40, 120))
        horizon, period = ((6, 1), (8, 4), (13, 1))[style]
        n = history + horizon
        drift = rng.normal(0.02, 0.03)
        steps = drift + rng.normal(0.0, 0.04 if style < 2 else 0.02, size=n) + 0.3 * rng.normal(0.0, 0.03) * np.sin(np.arange(n) / 9.0)
        level = np.exp(np.cumsum(steps))
        if period > 1 and rng.random() < 0.6:
            shape = 1.0 + rng.normal(0.0, 0.12, size=period)
            level = level * shape[np.arange(n) % period]
        y = rng.uniform(50.0, 5000.0) * level * (1.0 + 0.01 * rng.standard_normal(n))
        t = np.arange(n, dtype=float)
        self.future = y[history:]
        super().__init__(t[:history, None], y[:history], t[history:, None], True, target=self.future if training else None, meter=meter)

    def score(self, answer):
        error = np.mean(200.0 * np.abs(answer - self.future) / (np.abs(answer) + np.abs(self.future) + 1e-12))
        return float(1.0 - min(error, 200.0) / 200.0)


class Plain(PredictProblem):
    """Entities with attributes and a target that is a smooth function of them plus noise; no order.
    The score is one minus the mean absolute error over the mean absolute deviation of the targets."""

    def __init__(self, rng, meter, training, fresh):
        a, m, h = 6, int(rng.integers(40, 200)), int(rng.integers(10, 30))
        live = int(rng.integers(3, 7))
        X = rng.standard_normal((m + h, a)) * rng.uniform(0.5, 20.0, size=a)
        X[:, live:] = 0.0
        w = rng.standard_normal(a) / (X.std(axis=0) + 1e-9) * (np.arange(a) < live)
        u = rng.standard_normal(a) / (X.std(axis=0) + 1e-9) * (np.arange(a) < live)
        y = X @ w + rng.uniform(0.0, 1.5) * np.sin(X @ u) + rng.uniform(0.05, 0.4) * rng.standard_normal(m + h)
        y = rng.uniform(-50, 50) + rng.uniform(1.0, 30.0) * y
        self.future = y[m:]
        self.spread = float(np.mean(np.abs(y[:m] - np.median(y[:m])))) + 1e-9
        super().__init__(X[:m], y[:m], X[m:], False, target=self.future if training else None, meter=meter)

    def score(self, answer):
        return float(1.0 - min(1.0, np.mean(np.abs(answer - self.future)) / self.spread))


KINDS = {"bins": Bins, "shop": Shop, "quad": Quad, "sack": Sack, "fix": Fix, "route": Route, "tasks": Tasks,
         "series": Series, "plain": Plain, "cut": Cut, "color": Color, "site": Site}


def instance(kind, seed, number, meter, training):
    rng = np.random.default_rng([seed, sorted(KINDS).index(kind), number])
    fresh = not training
    if kind in ("series", "plain"):
        return KINDS[kind](rng, meter, training, fresh)
    return KINDS[kind](rng, meter, fresh)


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


def incumbent_controls(learner, problems):
    """The controls of ``record/controls.md`` for the incumbent (g1a_s2): its capability had its search
    ended at the starting weights, no second policy, with no and with six further constructions."""
    module = sys.modules[type(learner).__module__]
    if problems[0].kind == "predict":
        return [None]
    from rsi6.learner import learner as base
    v = learner.v
    lays = [base.Layout(P, v) for P in problems]
    fast = all(learner._quick(P, lay) is not None for P, lay in zip(problems, lays)) if hasattr(learner, "_quick") else False
    known = all(P.start_answer is not None for P in problems)
    if not hasattr(module, "Quick"):
        return [None]
    out = []
    for extra in ((0, 6) if fast else (0,)):
        out.append({"kind": "assign", "weights": lays[0].weights(lays[0].prior(v)), "learned": True, "fast": bool(fast),
                    "shortlist": 1 if fast else int(v["shortlist"]), "alts": [], "rebuild": bool(known), "extra": extra})
    return out


def protocol(cls, version, kind, seed, n_fresh, keep_report=False, control=False):
    learner = cls(dict(version))
    meter = Meter(0.0)
    problems = [instance(kind, seed, i, meter, True) for i in range(N_TRAIN)]
    meter.limit = BUDGET["train"] * sum(P.construction_units() for P in problems)
    started = time.process_time()
    views = [view(P) for P in problems]
    capability, memory, report = learner.acquire(views, np.random.default_rng([seed, 0]), None)
    out = {"cpu_acquire": time.process_time() - started, "train": (meter.used, meter.limit), "malformed": 0}
    json.dumps(capability), json.dumps(memory), json.dumps(report)
    if keep_report:
        out["report"], out["capability"] = report, capability
    plans = [("untrained", None), ("acquired", capability)]
    if control:
        free = [view(instance(kind, seed, i, Meter(float("inf")), True)) for i in range(N_TRAIN)]
        caps = learner.controls(free) if hasattr(learner, "controls") else incumbent_controls(learner, free)
        out["n_controls"] = len(caps)
        plans += [(f"control{c}", cap) for c, cap in enumerate(caps)]
    for label, cap in plans:
        scores, used, limit, spent = [], 0.0, 0.0, 0.0
        for i in range(n_fresh):
            P = instance(kind, seed, N_TRAIN + i, Meter(0.0), False)
            P.meter.limit = test_limit(P)
            if hasattr(P, "_ref"):
                P._ref = REFS.get((kind, seed, i))
            started = time.process_time()
            answer = learner.apply(cap, view(P), np.random.default_rng([seed, 1, i]))
            spent += time.process_time() - started
            ok = valid(P, answer)
            scores.append(P.score(answer) if ok else 0.0)
            if hasattr(P, "_ref"):
                REFS[(kind, seed, i)] = P._ref
            out["malformed"] += not ok
            used, limit = used + P.meter.used, limit + P.meter.limit
        out["cpu_" + label] = spent
        out[label], out["scores_" + label], out["units_" + label] = float(np.mean(scores)), scores, (used, limit)
    return out


def learned_part(runs):
    """Acquired minus the best of untrained and every control, each a mean over the runs; and the
    per-run learned part against that same best (for the spread over seeds)."""
    un = float(np.mean([r["untrained"] for r in runs]))
    best = un
    k = 0
    while all(f"control{k}" in r for r in runs):
        best = max(best, float(np.mean([r[f"control{k}"] for r in runs])))
        k += 1
    ac = float(np.mean([r["acquired"] for r in runs]))
    return ac - best, best, [r["acquired"] - best for r in runs]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.Learner


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--kinds", default="bins,shop,quad,sack,series")
    parser.add_argument("--seeds", default="1,2")
    parser.add_argument("--fresh", type=int, default=12)
    parser.add_argument("--base", action="store_true")
    parser.add_argument("--base-file", default=None, help="the learner to compare with (default incumbent/g1a_s2.py)")
    parser.add_argument("--control", action="store_true")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                        help="a constant of the proposal's module to change, e.g. FORCE_EXTRA=True")
    args = parser.parse_args(argv)
    with open(os.path.join(ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    learners = [("new", load(args.file, "proposal_learner"))]
    for item in args.set:
        name, value = item.split("=", 1)
        setattr(sys.modules["proposal_learner"], name, json.loads(value.lower()) if value.lower() in ("true", "false", "null") else float(value))
    if hasattr(sys.modules["proposal_learner"], "STRICT") and not any(i.startswith("STRICT=") for i in args.set):
        sys.modules["proposal_learner"].STRICT = True            # the test bed shows exceptions instead of hiding them
    if args.base:
        learners.insert(0, ("old", load(args.base_file or os.path.join(ROOT, "incumbent", "g1a_s2.py"), "incumbent_learner")))
        old_module = sys.modules["incumbent_learner"]
        if hasattr(old_module, "STRICT"):
            old_module.STRICT = True
    seeds = [int(x) for x in args.seeds.split(",")]
    for kind in args.kinds.split(","):
        rows = {}
        for name, cls in learners:
            runs = []
            for seed in seeds:
                try:
                    runs.append(protocol(cls, version, kind, seed, args.fresh, args.report, args.control))
                except Exception as error:                       # noqa: BLE001  (as the kernel: a run that raises counts as 0)
                    print(f"{kind:7s}{name:4s} seed {seed} ENDED IN AN ERROR: {type(error).__name__}: {error}")
                    runs.append({"untrained": 0.0, "acquired": 0.0, "cpu_acquire": 0.0, "cpu_untrained": 0.0, "cpu_acquired": 0.0,
                                 "train": (0.0, 1.0), "units_acquired": (0.0, 1.0), "malformed": 0, "report": {}, "capability": None})
            rows[name] = runs
            un, ac = np.mean([r["untrained"] for r in runs]), np.mean([r["acquired"] for r in runs])
            cpu = (np.sum([r["cpu_acquire"] for r in runs]), np.sum([r["cpu_untrained"] for r in runs]), np.sum([r["cpu_acquired"] for r in runs]))
            per = " ".join(f"{r['acquired'] - r['untrained']:+.3f}" for r in runs)
            print(f"{kind:7s}{name:4s} untrained {un:.4f} acquired {ac:.4f} gain {ac - un:+.4f} [{per}]  "
                  f"train units {np.mean([r['train'][0] / r['train'][1] for r in runs]):.2f}  "
                  f"test units {np.mean([r['units_acquired'][0] / r['units_acquired'][1] for r in runs]):.3f}  "
                  f"cpu acq {cpu[0]:.2f} un {cpu[1]:.2f} ac {cpu[2]:.2f} bad {sum(r['malformed'] for r in runs)}", flush=True)
            if args.control and all("control0" in r for r in runs):
                lp, best, per_run = learned_part(runs)
                ctl = " ".join(f"{np.mean([r[f'control{k}'] for r in runs]):.4f}" for k in range(runs[0]['n_controls']))
                print(f"{kind:7s}{name:4s} controls [{ctl}] best with nothing learned {best:.4f} LEARNED PART {lp:+.4f} "
                      f"[{' '.join(f'{x:+.3f}' for x in per_run)}]", flush=True)
            if args.report:
                for r in runs:
                    rep = {k: v for k, v in r["report"].items() if k != "descriptors"}
                    print("     report:", json.dumps(rep)[:1500])
        if len(learners) == 2:
            old, new = rows["old"], rows["new"]
            total = lambda runs: sum(r["cpu_acquire"] + r["cpu_untrained"] + r["cpu_acquired"] for r in runs)
            d_ac = np.mean([n["acquired"] - o["acquired"] for n, o in zip(new, old)])
            d_un = np.mean([n["untrained"] - o["untrained"] for n, o in zip(new, old)])
            print(f"{kind:7s}diff acquired {d_ac:+.4f} untrained {d_un:+.4f} gain {d_ac - d_un:+.4f}  cpu ratio {total(new) / max(total(old), 1e-9):.2f}"
                  f"  cpu old {total(old):.2f} new {total(new):.2f}", flush=True)
            if args.control and all("control0" in r for r in old + new):
                lp_old, _, per_old = learned_part(old)
                lp_new, _, per_new = learned_part(new)
                print(f"{kind:7s}diff LEARNED PART {lp_new - lp_old:+.4f} (old {lp_old:+.4f}, new {lp_new:+.4f}) per seed "
                      f"[{' '.join(f'{a - b:+.3f}' for a, b in zip(per_new, per_old))}]", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
