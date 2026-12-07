"""Idea 2 of 2026-12-07: a goal-free engine.

While it acquires, this learner never ranks policies by their cost. It builds constructions on its
training problems and **predicts what happens after each choice**: for the option taken at a step,
how much the soft totals will still grow until the answer is complete (the *cost to go*, in units
of the first step's typical change). What it learns is which descriptors carry that prediction,
and it does not fix them in advance:

* it holds a few **hypotheses**, each a set of descriptors (by generic name) a linear predictor of
  the cost to go reads, beside the progress of the construction;
* in every round it **pursues** one hypothesis: its current predictor steers the round's
  exploratory constructions (sampled, with the predicted cost to go added to the immediate change
  of each option), so the round collects experience where that hypothesis's predictions decide;
* after the round every predictor is fitted again on everything seen before it, and its error on the
  round's new experience is compared with its error on the round before: the drop is its **progress**;
* the next round pursues the hypothesis with the largest recent progress (another at random one
  round in five); a hypothesis whose progress has been at most zero in two of the rounds that
  pursued it, and that does not predict best, is **dropped** and replaced by a new random set of
  descriptors.

The score of the task enters once, at the end, as the test of the learner's judgement: the
predictor that predicts best is used to build answers on the held-back problems (each option
valued by its immediate change and its predicted cost to go, hard violations avoided first) and is
kept only if those answers beat the incumbent's starting way of answering there. Without a
capability, on problems without a soft total, and in the prediction form, it is ``d1``.
"""
from __future__ import annotations

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner import learner as base

ROUND_CONSTRUCTIONS = 4     # exploratory constructions per problem of a round
BATCH = 2                   # problems per round
TEMPERATURE = 0.5           # of the sampling of options while exploring (in units of the first step's change)
START = (("dsoft",), ("dsoft", "usage"), ("dsoft", "last[0]", "rem[0]"), None)     # None: every descriptor
MAX_HYPOTHESES = 4
RIDGE = 1.0
BIG = 1e6
TINY = 1e-12


def _design(F: np.ndarray, cols, progress: np.ndarray) -> np.ndarray:
    parts = [F[:, cols]] if len(cols) else []
    parts += [progress[:, None], (progress ** 2)[:, None], np.ones((len(progress), 1))]
    return np.column_stack(parts)


class Hypothesis:
    def __init__(self, names, all_names):
        self.names = tuple(n for n in (all_names if names is None else names) if n in all_names)
        self.cols = [all_names.index(n) for n in self.names]
        self.coef = None
        self.errors = []
        self.progress = []

    def fit(self, F, progress, y):
        if len(y) < 8:
            return
        X = _design(F, self.cols, progress)
        A = X.T @ X + RIDGE * np.eye(X.shape[1])
        self.coef = np.linalg.solve(A, X.T @ y)

    def predict(self, F, progress) -> np.ndarray:
        if self.coef is None:
            return np.zeros(len(progress))
        return _design(F, self.cols, progress) @ self.coef

    def error(self, F, progress, y) -> float:
        return float(np.mean((self.predict(F, progress) - y) ** 2)) if len(y) else float("inf")


def construct(P, layout, rng, shortlist: int, predictor=None, temperature: float = 0.0, record=None, hold=None):
    """A construction whose options are valued by their immediate soft change and, with a predictor, its
    predicted cost to go (both in units of the first step's mean absolute soft change); a new hard
    violation is avoided first. With ``record`` (a list), the descriptors of each chosen option, the
    progress, and the soft total after each step are appended. ``(totals, answer)``."""
    s = P.start()
    if hold is not None:
        hold.append(s)
    ctx = base.Context(P, layout)
    zero_v1 = np.zeros(layout.n_var1)
    scale = None
    steps = []
    for step in range(P.n_vars):
        U = P.unassigned(s)
        allowed = P.allowed(s)
        if len(U) > 1:
            score = (base._var1_features(P, layout, ctx, U) @ zero_v1 if layout.n_var1 else np.zeros(len(U)))
            score = score + 1e-9 * rng.random(len(U))
            short = U[np.argsort(-score, kind="stable")[:shortlist]]
            D = P.candidates(s, short)
            v, Dv = int(short[0]), D[0]
        else:
            v = int(U[0])
            Dv = P.candidates(s, U)[0]
        if P.domain is not None:
            allowed = allowed & P.domain[v]
        soft = Dv[:, layout.soft].sum(axis=1) if layout.any_soft else np.zeros(P.n_opts)
        hard = Dv[:, layout.hard].sum(axis=1) if layout.any_hard else np.zeros(P.n_opts)
        if scale is None:
            spread = np.abs(soft[allowed]).mean() if allowed.any() else 0.0
            scale = float(spread) if spread > TINY else 1.0
        F = base._opt_features(P, layout, ctx, s, v, Dv, allowed, step)
        progress = np.full(P.n_opts, step / max(P.n_vars - 1, 1))
        value = -soft / scale
        if predictor is not None:
            value = value - predictor.predict(F, progress)
        value = value - BIG * (hard > TINY)
        value = np.where(allowed, value + 1e-9 * rng.random(P.n_opts), -np.inf)
        if temperature > 0.0 and np.isfinite(value).sum() > 1:
            finite = np.isfinite(value)
            logits = np.where(finite, (value - value[finite].max()) / temperature, -np.inf)
            prob = np.where(finite, np.exp(np.maximum(logits, -50.0)), 0.0)
            o = int(rng.choice(P.n_opts, p=prob / prob.sum()))
        else:
            o = int(np.argmax(value))
        P.assign(s, v, o)
        ctx.update(P, layout, s, v, o)
        if record is not None:
            total = P.totals(s)
            steps.append((F[o].copy(), float(progress[o]), float(total[layout.soft].sum()) if layout.any_soft else 0.0))
    if record is not None and steps:
        final = steps[-1][2]
        for f, p, after in steps:
            record.append((f, p, (final - after) / scale))
    return P.totals(s), P.assignment(s)


class Learner(base.Learner):
    """``d1`` with a goal-free acquisition (see the module's description)."""

    def acquire(self, problems, rng, memory=None):
        if problems[0].kind == "predict":
            return super().acquire(problems, rng, memory)
        capability, report = self._explore(problems, rng)
        return capability, {"entries": list((memory or {}).get("entries", []))}, report

    def _explore(self, problems, rng):
        v = self.v
        meter = problems[0].meter
        layouts = [base.Layout(P, v) for P in problems]
        names = list(layouts[0].opt_names)
        report = {"form": "assign", "rounds": 0, "constructions": 0, "pursued": [], "dropped": 0, "learned": False,
                  "failed": None}
        if not layouts[0].any_soft or not names:
            report["failed"] = "no soft total to predict"
            return None, report
        shortlist = int(v["shortlist"])
        n = len(problems)
        order = rng.permutation(n)
        n_check = min(max(1, int(round(v["assess.holdback"] * n))), n - 1) if n > 1 else 0
        check, fit = order[:n_check], order[n_check:]
        reserve = 3.0 * sum(self._cost(problems[i], shortlist) for i in check)
        fit_cost = np.array([self._cost(problems[i], shortlist) for i in fit])
        hypotheses = [Hypothesis(h, names) for h in START]
        hypotheses = [h for h in hypotheses if h.cols or h is hypotheses[-1]]
        seen_F, seen_p, seen_y = [], [], []
        pursued = 0
        batch = min(BATCH, len(fit))
        try:
            while len(fit) > 0:
                chosen = rng.choice(len(fit), size=batch, replace=False)
                if meter.left() - reserve < ROUND_CONSTRUCTIONS * fit_cost[chosen].sum():
                    break
                h = hypotheses[pursued]
                record = []
                for i in chosen:
                    for _ in range(ROUND_CONSTRUCTIONS):
                        construct(problems[fit[i]], layouts[fit[i]], rng, shortlist, predictor=h,
                                  temperature=TEMPERATURE, record=record)
                report["rounds"] += 1
                report["constructions"] += ROUND_CONSTRUCTIONS * batch
                report["pursued"].append(h.names if len(h.names) <= 6 else f"{len(h.names)} descriptors")
                F = np.array([r[0] for r in record])
                p = np.array([r[1] for r in record])
                y = np.array([r[2] for r in record])
                # the progress of each hypothesis: its error on the new experience, against the round before
                for g in hypotheses:
                    g.errors.append(g.error(F, p, y) if g.coef is not None else float("inf"))
                    if len(g.errors) >= 2 and np.isfinite(g.errors[-2]):
                        g.progress.append(g.errors[-2] - g.errors[-1])
                seen_F.append(F)
                seen_p.append(p)
                seen_y.append(y)
                allF, allp, ally = np.concatenate(seen_F), np.concatenate(seen_p), np.concatenate(seen_y)
                for g in hypotheses:
                    g.fit(allF, allp, ally)
                # drop what stopped paying; pursue what pays most
                best_error = min(g.errors[-1] for g in hypotheses)
                for k, g in enumerate(list(hypotheses)):
                    stalled = sum(1 for d in g.progress[-4:] if d <= 0) >= 2
                    if stalled and g.errors[-1] > best_error and len(hypotheses) > 1:
                        size = int(rng.integers(1, min(5, len(names)) + 1))
                        pick = list(rng.choice(len(names), size=size, replace=False))
                        fresh = Hypothesis(tuple(sorted({names[j] for j in pick} | ({"dsoft"} & set(names)))), names)
                        fresh.fit(allF, allp, ally)
                        hypotheses[k] = fresh
                        report["dropped"] += 1
                recent = [np.mean(g.progress[-2:]) if g.progress else np.inf for g in hypotheses]
                pursued = int(rng.integers(len(hypotheses))) if rng.random() < 0.2 else int(np.argmax(recent))
        except BudgetExhausted:
            report["failed"] = "the budget ended inside a construction"
        fitted = [g for g in hypotheses if g.coef is not None]
        if not fitted or not seen_y:
            report["failed"] = report["failed"] or "nothing was predicted"
            return None, report
        last = (np.concatenate(seen_F[-1:]), np.concatenate(seen_p[-1:]), np.concatenate(seen_y[-1:]))
        best = min(fitted, key=lambda g: (g.errors[-1] if g.errors and np.isfinite(g.errors[-1]) else g.error(*last)))
        report["chosen"] = list(best.names)
        capability = {"kind": "goalfree", "names": list(best.names), "coef": [float(c) for c in best.coef], "learned": True}
        if n_check == 0:
            report["learned"] = True
            return capability, report
        # the one test of the task's score: the predictor's answers against the starting way of answering
        try:
            held = [problems[i] for i in check]
            if meter.left() < 2 * sum(self._cost(P, shortlist) for P in held):
                report["failed"] = "no budget left for the held-back check"
                return None, report
            keys = np.zeros((2, len(held), 2))
            for i, P in enumerate(held):
                lay = layouts[check[i]]
                totals, _ = base.construct(P, lay, lay.prior(v), rng, shortlist)
                keys[0, i] = base._key(totals, P)
                totals, _ = construct(P, lay, rng, shortlist, predictor=best)
                keys[1, i] = base._key(totals, P)
            f = self._fitness(keys)
            if f[1] > f[0]:
                report["learned"] = True
                return capability, report
            report["failed"] = "the predictor's answers did not beat the starting way on the held-back problems"
        except BudgetExhausted:
            report["failed"] = "the budget ended inside the held-back check"
        return None, report

    def apply(self, capability, problem, rng):
        if problem.kind == "predict" or not capability or capability.get("kind") != "goalfree":
            return super().apply(capability, problem, rng)
        P, v = problem, self.v
        if P.start_answer is not None:
            return super().apply(None, problem, rng)
        layout = base.Layout(P, v)
        names = list(layout.opt_names)
        predictor = Hypothesis(capability["names"], names)
        if len(predictor.names) != len(capability["names"]):
            return super().apply(None, problem, rng)                  # descriptors this problem does not have
        predictor.coef = np.asarray(capability["coef"], dtype=float)
        shortlist = int(v["shortlist"])
        if not P.ordered:
            while shortlist > 1 and self._cost(P, shortlist) > P.meter.left():
                shortlist //= 2
        hold = []
        try:
            totals, answer = construct(P, layout, rng, shortlist, predictor=predictor, hold=hold)
        except BudgetExhausted:
            return base._finish_arbitrarily(P, hold[0] if hold else None)
        return self._improve(None, P, rng, answer, base._key(totals, P))
