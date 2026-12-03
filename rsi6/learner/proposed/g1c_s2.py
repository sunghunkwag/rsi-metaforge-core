"""A learner built on the incumbent: the same uninformed behaviour, more acquired from the training problems.

With no capability ``apply`` is the incumbent's, call for call. What changes is what ``acquire`` takes from the
training problems and how ``apply`` uses it:

* the constructive policy is searched with the same descriptors, but by constructions that cost less
  processor time (``Roll``), in smaller steps on a part of the weights at a time, with the last round the
  budget still pays, and it is accepted on the held-back problems by how much better it is, not by how often;
* where an answer is already known for a fresh instance, the learned policy still constructs one and the
  better of the two is improved;
* for the prediction form the capability holds the weights of one of a few generic predictors (levels, or
  changes from the nearest observed target with trend columns), fitted on the training problems and on what
  each problem hides from itself, chosen by leaving problems out and kept only if it beats the nearest
  observed value there.

The file also holds a way of learning how to improve a complete answer (which kinds of elementary change pay,
whether rebuilding a part of the answer with the learned policy pays). It is switched off (``OPTIONS["stats"]``
is 0): on made-up instances it did not add enough to change a measured path. See proposal/notes.md.
"""
from __future__ import annotations

import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner import learner as base

TINY = base.TINY
Layout = base.Layout


def _key(totals, hard, soft) -> tuple:
    return (float(totals[hard].sum()), float(totals[soft].sum()))


def _mm(x: np.ndarray) -> np.ndarray:
    """Scaled to [0, 1]; a constant column becomes zeros."""
    if x.size == 0:
        return np.zeros_like(x, dtype=float)
    lo, hi = x.min(), x.max()
    if not np.isfinite(hi - lo) or hi - lo < TINY:
        return np.zeros_like(x, dtype=float)
    return (x - lo) / (hi - lo)


def _var2(lay, D: np.ndarray, allowed: np.ndarray, t_v2: np.ndarray) -> np.ndarray:
    """The incumbent's descriptors of the shortlisted variables (how many options stay free of a hard
    violation, the best combined change, the gap to the second best), already weighted: one value a variable."""
    k, m = D.shape[0], D.shape[1]
    if lay.any_hard:
        hard = D[:, :, lay.hard].sum(axis=2)
        feasible = ((hard <= TINY) & allowed).sum(axis=1).astype(float)
    else:
        hard, feasible = None, np.full(k, float(np.count_nonzero(allowed)))
    soft = D[:, :, lay.soft].sum(axis=2) if lay.any_soft else np.zeros((k, m))
    scale = np.abs(soft[:, allowed]).max() + 1.0 if allowed.any() else 1.0
    combined = soft if hard is None else hard * (4.0 * scale) + soft
    if not allowed.all():
        combined = np.where(allowed, combined, np.inf)
    if m > 1:
        part = np.partition(combined, 1, axis=1)
        best, second = part[:, 0], part[:, 1]
        regret = np.where(np.isfinite(second), second - best, 0.0)
    else:
        best = combined[:, 0]
        regret = np.zeros(k)
    F = np.stack([feasible, best, regret])
    lo = F.min(axis=1, keepdims=True)
    span = F.max(axis=1, keepdims=True) - lo
    ok = (span >= TINY) & np.isfinite(span)
    return (t_v2 * ok[:, 0]) @ ((F - lo) / np.where(ok, span, 1.0))


class Roll:
    """One assignment problem prepared for many constructions. A construction here takes the same decisions,
    from the same descriptors and the same random draws, as the incumbent's ``construct``; it only computes them
    with fewer array operations."""

    def __init__(self, P, lay: Layout, minmax: bool = True):
        self.P, self.lay = P, lay
        n, m = P.n_vars, P.n_opts
        self.n, self.m = n, m
        self.soft_idx, self.hard_idx = np.flatnonzero(lay.soft), np.flatnonzero(lay.hard)
        self.hard_mask, self.soft_mask = np.asarray(P.hard, dtype=bool), np.asarray(lay.soft, dtype=bool)
        self.cap = P.capacity
        self.ones = np.ones(m, dtype=bool)
        self.rows = np.arange(m)
        # where each block of descriptors stands: in the weight vector (w_*) and in the buffer of raw columns (b_*)
        w = b = 0
        self.w_dsoft = self.b_dsoft = -1
        if lay.any_soft:
            self.w_dsoft, self.b_dsoft = w, b
            w, b = w + 1, b + 1
        self.w_viol = -1
        if lay.any_hard:
            self.w_viol = w
            w += 2
        self.dyn_w = [self.w_dsoft] if lay.any_soft else []
        self.b_group = -1
        if lay.per_group:
            self.b_group = b
            self.dyn_w += list(range(w, w + P.n_groups))
            w, b = w + P.n_groups, b + P.n_groups
        self.b_usage = -1
        if lay.usage:
            self.b_usage = b
            self.dyn_w.append(w)
            w, b = w + 1, b + 1
        self.b_last = -1
        if lay.last:
            self.b_last = b
            self.dyn_w += list(range(w, w + len(P.opt_opt)))
            w, b = w + len(P.opt_opt), b + len(P.opt_opt)
        self.b_rem = -1
        if lay.rem:
            self.b_rem = b
            self.dyn_w += list(range(w, w + len(P.opt_opt)))
            w, b = w + len(P.opt_opt), b + len(P.opt_opt)
        self.b_vo = -1
        if lay.var_opt:
            self.b_vo = b
            self.dyn_w += list(range(w, w + len(P.var_opt)))
            w, b = w + len(P.var_opt), b + len(P.var_opt)
        self.w_static = -1
        if lay.opt_attr:
            self.w_static = w
            w += P.opt_attr.shape[1]
        self.b_occ = -1
        if lay.occ:
            self.b_occ = b
            self.dyn_w += list(range(w, w + 2 * len(P.occ_attr)))
            w, b = w + 2 * len(P.occ_attr), b + 2 * len(P.occ_attr)
        self.b_optsum = -1
        if lay.optsum:
            self.b_optsum = b
            self.dyn_w += list(range(w, w + P.var_attr.shape[1]))
            w, b = w + P.var_attr.shape[1], b + P.var_attr.shape[1]
        self.n_buf = b
        self.dyn_w = np.asarray(self.dyn_w, dtype=np.int64)
        self.fast = (w == lay.n_opt) and not lay.templates and minmax
        self.free = lay.free
        self.n_static_v = P.var_attr.shape[1] if self.free else 0
        self.vv = len(P.var_var) if self.free else 0
        self.row_sum = [R.sum(axis=1).astype(float) for R in P.var_var] if self.free else []
        self.rem0 = [R.sum(axis=1).astype(float) for R in P.opt_opt] if lay.rem else []
        self.left0 = [A.sum(axis=1).astype(float) for A in P.occ_attr] if lay.occ else []
        self.next0 = [np.array(A[:, 0], dtype=float) if A.shape[1] > 0 else np.zeros(m) for A in P.occ_attr] if lay.occ else []
        self.cost1 = float(n * m + n + 1)

    def cost(self, shortlist: int) -> float:
        """Upper bound of the units of one full construction."""
        return float((shortlist if self.free else 1) * self.n * self.m + self.n + 1)

    # ---- one construction ----------------------------------------------------------------------------------
    def run(self, theta, rng, shortlist: int, hold=None, keep=None, noise: float = 0.0, force=None, trace=None):
        """One construction under ``theta``. ``keep`` (an answer and a boolean mask, free order; or an answer
        and a length, ordered) fixes a part of the answer first, at one unit a variable. ``noise`` perturbs
        the values of the options (a randomised construction). ``force`` (a step) takes the second best
        option at that step. ``trace`` (a list) receives, for every constructed step, by how much the best
        option led the second best. Returns ``(totals, answer)``."""
        P, lay = self.P, self.lay
        if not self.fast:                                       # (the callers ask for no part, step or trace then)
            return base.construct(P, lay, theta, rng, shortlist, hold=hold)
        n, m = self.n, self.m
        t_opt = theta[:lay.n_opt]
        t_v1 = theta[lay.n_opt:lay.n_opt + lay.n_var1]
        t_v2 = theta[lay.n_opt + lay.n_var1:]
        t_dyn = t_opt[self.dyn_w]
        static_val = lay.static_oa @ t_opt[self.w_static:self.w_static + lay.static_oa.shape[1]] if self.w_static >= 0 else None
        any_hard = lay.any_hard
        t_viol, t_dhard = (float(t_opt[self.w_viol]), float(t_opt[self.w_viol + 1])) if any_hard else (0.0, 0.0)
        soft_idx, hard_idx = self.soft_idx, self.hard_idx
        one_soft = int(soft_idx[0]) if len(soft_idx) == 1 else -1
        one_hard = int(hard_idx[0]) if len(hard_idx) == 1 else -1
        cap, domain = self.cap, P.domain
        s = P.start()
        if hold is not None:
            hold.append(s)
        used = s["used"]
        buf = np.zeros((m, self.n_buf))
        prev = -1
        rem = [x.copy() for x in self.rem0]
        rem_count = float(m)
        left = [x.copy() for x in self.left0]
        nxt = [x.copy() for x in self.next0]
        optsum = np.zeros((m, P.var_attr.shape[1])) if lay.optsum else None
        done = [np.zeros(n) for _ in range(self.vv)]
        free = self.free
        b_dsoft, b_group, b_usage, b_last, b_rem, b_vo, b_occ, b_optsum = (self.b_dsoft, self.b_group, self.b_usage, self.b_last,
                                                                             self.b_rem, self.b_vo, self.b_occ, self.b_optsum)
        G = P.n_groups
        opt_opt, var_opt, occ_attr, var_var, var_attr = P.opt_opt, P.var_opt, P.occ_attr, P.var_var, P.var_attr
        n_var2 = lay.n_var2
        static_v = lay.static_va @ t_v1[:self.n_static_v] if (free and lay.static_va is not None) else None
        t_vv = t_v1[self.n_static_v:] if free else None
        todo = np.ones(n, dtype=bool) if free else None
        first = 0
        if keep is not None:
            answer, part = keep
            if free:
                for v in np.flatnonzero(part):
                    o = int(answer[v])
                    P.assign(s, int(v), o)
                    todo[v] = False
                    prev = o
                    if b_rem >= 0 and used[o] >= cap[o]:
                        for r, R in enumerate(opt_opt):
                            rem[r] -= R[:, o]
                        rem_count -= 1.0
                    for r, R in enumerate(var_var):
                        done[r] += R[:, v]
                    if b_occ >= 0:
                        k = int(used[o]) - 1
                        for r, A in enumerate(occ_attr):
                            if k < A.shape[1]:
                                left[r][o] -= A[o, k]
                            nxt[r][o] = A[o, k + 1] if k + 1 < A.shape[1] else 0.0
                    if optsum is not None:
                        optsum[o] += var_attr[v]
                first = int(np.count_nonzero(part))
            else:
                first = int(part)
                for v in range(first):
                    o = int(answer[v])
                    P.assign(s, v, o)
                    prev = o
                    if b_rem >= 0 and used[o] >= cap[o]:
                        for r, R in enumerate(opt_opt):
                            rem[r] -= R[:, o]
                        rem_count -= 1.0
                    if b_occ >= 0:
                        k = int(used[o]) - 1
                        for r, A in enumerate(occ_attr):
                            if k < A.shape[1]:
                                left[r][o] -= A[o, k]
                            nxt[r][o] = A[o, k + 1] if k + 1 < A.shape[1] else 0.0
                    if optsum is not None:
                        optsum[o] += var_attr[v]
        for step in range(first, n):
            allowed = self.ones if cap is None else used < cap
            if free:
                U = np.flatnonzero(todo)
                if len(U) > 1:
                    if static_v is not None:
                        score = static_v[U]
                        fresh = True
                    else:
                        score = np.zeros(len(U))
                        fresh = False
                    for r in range(self.vv):
                        d = done[r][U]
                        lo, hi = d.min(), d.max()
                        if hi - lo >= TINY and t_vv[2 * r] != 0.0:
                            score = score + (t_vv[2 * r] / (hi - lo)) * (d - lo)
                        d = self.row_sum[r][U] - d
                        lo, hi = d.min(), d.max()
                        if hi - lo >= TINY and t_vv[2 * r + 1] != 0.0:
                            score = score + (t_vv[2 * r + 1] / (hi - lo)) * (d - lo)
                    score = score + 1e-9 * rng.random(len(U))
                    if len(U) > shortlist:
                        pick = np.argpartition(-score, shortlist - 1)[:shortlist]
                        pick = pick[np.argsort(-score[pick], kind="stable")]
                    else:
                        pick = np.argsort(-score, kind="stable")
                    short, score = U[pick], score[pick]
                    D = P.candidates(s, short)
                    if len(short) > 1 and n_var2:
                        score = score + _var2(lay, D, allowed, t_v2)
                    i = int(np.argmax(score))
                    v, Dv = int(short[i]), D[i]
                else:
                    v = int(U[0])
                    Dv = P.candidates(s, U)[0]
            else:
                v = step
                Dv = P.candidates(s, (v,))[0]
            if domain is not None:
                allowed = allowed & domain[v]
            # the raw columns of the descriptors that are scaled over the allowed options
            if b_dsoft >= 0:
                buf[:, b_dsoft] = Dv[:, one_soft] if one_soft >= 0 else Dv[:, soft_idx].sum(axis=1)
            if b_group >= 0:
                buf[:, b_group:b_group + G] = Dv
            if b_usage >= 0:
                buf[:, b_usage] = used
            if b_last >= 0 and prev >= 0:
                for r, R in enumerate(opt_opt):
                    buf[:, b_last + r] = R[prev]
            if b_rem >= 0:
                scale = 1.0 / max(rem_count, 1.0)
                for r in range(len(opt_opt)):
                    buf[:, b_rem + r] = rem[r] * scale
            if b_vo >= 0:
                for r, C in enumerate(var_opt):
                    buf[:, b_vo + r] = C[v]
            if b_occ >= 0:
                for r in range(len(occ_attr)):
                    buf[:, b_occ + 2 * r] = nxt[r]
                    buf[:, b_occ + 2 * r + 1] = left[r]
            if b_optsum >= 0:
                buf[:, b_optsum:] = optsum
            if self.n_buf:
                sel = buf if (cap is None and domain is None) else buf[allowed]
                if len(sel):
                    lo = sel.min(axis=0)
                    span = sel.max(axis=0) - lo
                    ok = (span >= TINY) & np.isfinite(span)
                    value = ((buf - lo) / np.where(ok, span, 1.0)) @ (t_dyn * ok)
                else:
                    value = np.zeros(m)
            else:
                value = np.zeros(m)
            if static_val is not None:
                value = value + static_val
            if any_hard:
                amount = Dv[:, one_hard] if one_hard >= 0 else Dv[:, hard_idx].sum(axis=1)
                top = amount[allowed].max() if allowed.any() else 0.0
                value = value + t_viol * (amount > TINY)
                if top > TINY:
                    value = value + (t_dhard / top) * amount
            value = np.where(allowed, value + 1e-9 * rng.random(m), -np.inf)
            if noise > 0.0:
                value = value + noise * rng.standard_normal(m)
            o = int(np.argmax(value))
            if trace is not None or force == step:
                lead = np.inf
                if m > 1:
                    rest = value.copy()
                    rest[o] = -np.inf
                    second = int(np.argmax(rest))
                    if np.isfinite(rest[second]):
                        lead = float(value[o] - rest[second])
                        if force == step:
                            o = second
                if trace is not None:
                    trace.append(lead)
            P.assign(s, v, o)
            # the running aggregates of the construction
            prev = o
            if b_rem >= 0 and used[o] >= cap[o]:
                for r, R in enumerate(opt_opt):
                    rem[r] -= R[:, o]
                rem_count -= 1.0
            if free:
                todo[v] = False
                for r, R in enumerate(var_var):
                    done[r] += R[:, v]
            if b_occ >= 0:
                k = int(used[o]) - 1
                for r, A in enumerate(occ_attr):
                    if k < A.shape[1]:
                        left[r][o] -= A[o, k]
                    nxt[r][o] = A[o, k + 1] if k + 1 < A.shape[1] else 0.0
            if optsum is not None:
                optsum[o] += var_attr[v]
        return P.totals(s), P.assignment(s)


OPTIONS = {
    "pop": 16,            # candidates a round
    "elite": 4,           # of which the best are averaged
    "batch": 2,           # training problems a round
    "sigma": 0.5,         # first step size
    "decay": 0.9,         # of the step size a round (used when "sigma_end" is 0)
    "sigma_end": 0.0,     # step size of the last round that the budget allows (0: "decay" a round instead)
    "ties": 0,            # 1: learned weights that are neither better nor worse on the held-back problems are kept
    "spread": 0.0,        # spread of the step size among the candidates of one round (0: none)
    "sparse": 0.3,        # share of the weights a candidate changes (1: all; never fewer than about six)
    "adapt": 0.0,         # how far the step size follows the step sizes of the best candidates
    "weighted": 0,        # 1: the best candidates are averaged with decreasing weights
    "finalists": 1,       # how many learned candidates are compared on the held-back problems
    "steps": 1.1,         # limit of construction steps as a multiple of what the incumbent would do (0: none)
    "stats": 0.0,         # share of the training budget kept for trying the ways of improving an answer (0: none,
                          # and fresh instances are then improved as the incumbent does; 0.06 switches all of it on)
    "stats_on": 3,        # on how many training problems they are tried
    "stats_evals": 60,    # elementary changes tried on each of them
    "stats_trials": 6,    # rebuilds tried on each of them
    "rebuild_steps": 4.0, # construction steps a fresh instance may spend on rebuilds, in whole constructions
    "rebuild_units": 0.6, # share of the units left after the first construction that rebuilds may take
    "prior_weight": 30.0, # how many trials the training statistics of a kind of change count for
    "predict_margin": 0.02,  # a fitted predictor is kept if it is this much better than the nearest observed value
}


class Learner(base.Learner):
    def __init__(self, version: dict):
        super().__init__(version)
        self.o = dict(OPTIONS)

    # ---- the assignment form: acquiring -----------------------------------------------------------------
    def _keys(self, rolls, idx, thetas, rng, shortlist):
        """Keys ``(hard, soft)`` of each policy on each of the problems ``idx``."""
        keys = np.zeros((len(thetas), len(idx), 2))
        for c, theta in enumerate(thetas):
            for j, i in enumerate(idx):
                roll = rolls[i]
                totals, _ = roll.run(theta, rng, shortlist)
                keys[c, j] = (float(totals[roll.hard_mask].sum()), float(totals[roll.soft_mask].sum()))
        return keys

    def _search(self, rolls, fit, start, rng, shortlist, meter, reserve, report, probe=None, step_limit=float("inf")):
        """Weights of the constructive policy by rounds of perturbed candidates on a few training problems.
        ``step_limit`` bounds the construction steps (one variable assigned), which is what processor time
        follows."""
        o, v = self.o, self.v
        d = len(start)
        steps = 0.0
        size_of = np.array([rolls[i].n for i in fit], dtype=float)
        pop, n_elite = int(o["pop"]), int(o["elite"])
        batch = min(int(o["batch"]), len(fit))
        mu, sigma = start.copy(), float(o["sigma"])
        cost = np.array([rolls[i].cost(shortlist) for i in fit])
        decay = float(o["decay"])
        if o["sigma_end"] > 0 and len(fit) > 0:
            # the rounds this budget allows, and the decay that brings the step size to its last value in them
            per_round = pop * batch
            planned = min((meter.left() - reserve) / max(per_round * float(cost.mean()), 1.0),
                          step_limit / max(per_round * float(size_of.mean()), 1.0))
            planned = max(1, int(planned))
            decay = (float(o["sigma_end"]) / sigma) ** (1.0 / max(planned - 1, 1)) if planned > 1 else 1.0
            report["planned"] = planned
        trail = [mu.copy()]
        weights = np.log(n_elite + 0.5) - np.log(np.arange(1, n_elite + 1)) if o["weighted"] else np.ones(n_elite)
        weights = weights / weights.sum()
        queue = []
        while d > 0 and len(fit) > 0:
            if len(queue) < batch:
                queue = queue + list(rng.permutation(len(fit)))
            chosen, queue = queue[:batch], queue[batch:]
            room = meter.left() - reserve
            each = float(cost[chosen].sum())
            size = pop if room >= pop * each else int(room // each)
            each_steps = float(size_of[chosen].sum())
            if steps + size * each_steps > step_limit:
                size = int((step_limit - steps) // each_steps)
            if size < max(n_elite + 2, pop // 2):
                break
            steps += size * each_steps
            z = rng.standard_normal((size, d))
            mult = np.exp(o["spread"] * rng.standard_normal(size)) if o["spread"] > 0 else np.ones(size)
            if o["sparse"] < 1.0:
                keep = rng.random((size, d)) < max(float(o["sparse"]), min(1.0, 6.0 / d))
                z = z * keep
            cands = mu + sigma * mult[:, None] * z
            cands[0] = mu
            mult[0] = 1.0
            keys = self._keys(rolls, [fit[i] for i in chosen], cands, rng, shortlist)
            order = np.argsort(-self._fitness(keys), kind="stable")[:n_elite]
            w = weights[:len(order)] / weights[:len(order)].sum()
            mu = w @ cands[order]
            if o["adapt"] > 0:
                sigma = sigma * float(np.exp(o["adapt"] * (w @ np.log(mult[order]))))
            sigma = max(sigma * decay, 0.02)
            trail.append(mu.copy())
            report["iterations"] += 1
            report["constructions"] += size * len(chosen)
            if probe is not None:
                probe(mu, sigma)
        return mu, trail

    def _acquire_assign(self, problems, rng, memory):
        v, o = self.v, self.o
        meter = problems[0].meter
        layouts = [Layout(P, v) for P in problems]
        lay0 = layouts[0]
        if any(lay.names != lay0.names for lay in layouts):
            return super()._acquire_assign(problems, rng, memory)
        rolls = [Roll(P, lay, v["feat.scale"] == "minmax") for P, lay in zip(problems, layouts)]
        shortlist = int(v["shortlist"])
        n = len(problems)
        order = rng.permutation(n)
        n_check = min(max(1, int(round(v["assess.holdback"] * n))), n - 1) if n > 1 else 0
        check, fit = [int(i) for i in order[:n_check]], [int(i) for i in order[n_check:]]
        start = lay0.prior(v)
        recalled = self._recall(problems[0], memory) if (v["transfer.on"] and memory.get("entries")) else None
        if recalled is not None:
            start = (1.0 - v["transfer.blend"]) * start + v["transfer.blend"] * lay0.vector(recalled)
        report = {"form": "assign", "descriptors": lay0.names, "fit": len(fit), "held_back": len(check), "iterations": 0,
                  "constructions": 0, "transferred": recalled is not None, "failed": None}
        check_cost = sum(rolls[i].cost(shortlist) for i in check)
        finalists = int(o["finalists"])
        tried_on = (check if check else fit)[:int(o["stats_on"])] if o["stats"] > 0 else []
        ways_units = 0.0
        for i in tried_on:
            ways_units += 2.0 * rolls[i].n * rolls[i].n + 0.5 * float(o["stats_trials"]) * rolls[i].cost(shortlist)
        ways_units = min(float(o["stats"]) * meter.left(), ways_units)
        reserve = (1.0 + finalists) * check_cost * 1.05 + ways_units
        step_limit = float("inf")
        if o["steps"] > 0 and fit:
            # what the incumbent would do with this budget: whole rounds of its population on its batch
            fit_cost = np.array([rolls[i].cost(shortlist) for i in fit])
            fit_size = np.array([rolls[i].n for i in fit], dtype=float)
            per_round = int(v["model.pop"]) * min(int(v["model.batch"]), len(fit))
            rounds = math.floor(max(0.0, meter.left() - 3.0 * check_cost) / max(per_round * float(fit_cost.mean()), 1.0))
            step_limit = float(o["steps"]) * max(rounds, 1) * per_round * float(fit_size.mean())
        report["step_limit"] = None if not np.isfinite(step_limit) else float(step_limit)
        best_theta, trail = start, [start]
        try:
            best_theta, trail = self._search(rolls, fit, start, rng, shortlist, meter, reserve, report, probe=self.o.get("probe"),
                                             step_limit=step_limit)
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside a construction"
        chosen_theta, learned, chosen_at, kept = start, False, 0, {}
        if report["iterations"] == 0:
            report["failed"] = report["failed"] or "decide: the budget did not allow one round of learning"
        elif n_check == 0:
            chosen_theta, learned = best_theta, True
        else:
            cands = [start, best_theta]
            if finalists > 1 and len(trail) > 3:
                cands.append(np.mean(trail[len(trail) // 2:], axis=0))
            try:
                if meter.left() < len(cands) * check_cost:
                    cands = cands[:2]
                if meter.left() < len(cands) * check_cost:
                    report["failed"] = "decide: no budget left for the held-back check"
                else:
                    keys = np.zeros((len(cands), len(check), 2))
                    for c, theta in enumerate(cands):
                        for j, i in enumerate(check):
                            trace = [] if (tried_on and c > 0 and rolls[i].fast and problems[i].ordered) else None
                            totals, answer = rolls[i].run(theta, rng, shortlist, trace=trace)
                            keys[c, j] = _key(totals, rolls[i].hard_mask, rolls[i].soft_mask)
                            kept[(c, i)] = (answer, trace)
                    better = self._better(keys)
                    report["held_back_start"] = keys[0].mean(axis=0).tolist()
                    report["held_back_learned"] = keys[1].mean(axis=0).tolist()
                    report["held_back_better"] = [float(x) for x in better]
                    pick = int(np.argmax(better))
                    if pick == 0 and o["ties"] and better[1] == 0.0:
                        pick = 1
                    if pick > 0 and (better[pick] > 0 or (o["ties"] and better[pick] == 0.0)):
                        chosen_theta, learned, chosen_at = cands[pick], True, pick
                    else:
                        report["failed"] = "model: the learned weights did not beat the starting weights on the held-back problems"
            except BudgetExhausted:
                report["failed"] = "decide: the budget ended inside the held-back check"
        report["learned"] = learned
        capability = {"kind": "assign", "weights": lay0.weights(chosen_theta), "learned": learned, "made": "roll"}
        if tried_on:
            try:
                ways = self._try_ways(problems, rolls, tried_on, chosen_theta, learned, chosen_at, kept, rng, shortlist,
                                      min(ways_units, meter.left()))
                capability["edits"], capability["rebuild"] = ways["edits"], ways["rebuild"]
                report["ways"] = ways
            except BudgetExhausted:
                report["ways"] = None
        return capability, report

    @staticmethod
    def _rel(k0, k1) -> float:
        """By how much the key ``k1`` is better than ``k0``, relative to the larger of the two (a hard violation
        removed counts as much as the whole soft cost)."""
        (h0, s0), (h1, s1) = k0, k1
        if h0 > TINY or h1 > TINY:
            return float(np.clip((h0 - h1) / (max(h0, h1) + TINY), -1.0, 1.0))
        return float(np.clip((s0 - s1) / (max(abs(s0), abs(s1)) + TINY), -1.0, 1.0))

    def _better(self, keys: np.ndarray) -> np.ndarray:
        """How much better each policy is than the first, over the problems: the mean relative change of the cost."""
        out = np.zeros(len(keys))
        for c in range(1, len(keys)):
            out[c] = float(np.mean([self._rel(keys[0, i], keys[c, i]) for i in range(keys.shape[1])]))
        return out

    # ---- the assignment form: improving a complete answer -----------------------------------------------
    def _arms(self, P) -> list:
        """The kinds of elementary change of an answer of this problem: ``(kind, reach)``. Where the variables
        are positions (ordered), a change can also move one option to another position or turn a stretch
        round, and it can be kept between positions that are near (reach 1) or not (reach 3)."""
        v = self.v
        arms = []
        if v["edit.reassign"] and (P.capacity is None or int(P.capacity.max()) > 1):
            arms.append(("reassign", 0))
        if P.ordered:
            kinds = (["swap"] if v["edit.swap"] else []) + ["insert", "reverse"]
            arms += [(kind, reach) for kind in kinds for reach in (1, 3)]
        elif v["edit.swap"]:
            arms.append(("swap", 0))
        return arms

    @staticmethod
    def _change(P, arm, a, rng):
        """One elementary change of the complete answer ``a``, or ``None`` if it gives nothing new or nothing
        well formed."""
        kind, reach = arm
        n = P.n_vars
        i = int(rng.integers(n))
        b = a.copy()
        if kind == "reassign":
            choices = np.arange(P.n_opts) if P.domain is None else np.flatnonzero(P.domain[i])
            choices = choices[choices != b[i]]
            if len(choices) == 0:
                return None
            o = int(choices[int(rng.integers(len(choices)))])
            if P.capacity is not None and np.count_nonzero(b == o) >= P.capacity[o]:
                return None
            b[i] = o
            return b
        if reach == 1:
            j = i + int(rng.integers(1, 4)) * (1 if rng.random() < 0.5 else -1)
            if j < 0 or j >= n:
                return None
        else:
            j = int(rng.integers(n - 1))
            j = j + 1 if j >= i else j
        if kind == "swap":
            if a[i] == a[j]:
                return None
            b[i], b[j] = a[j], a[i]
            if P.domain is not None and not (P.domain[i, b[i]] and P.domain[j, b[j]]):
                return None
            return b
        lo, hi = (i, j) if i < j else (j, i)
        if kind == "insert":
            if i < j:
                b[i:j] = a[i + 1:j + 1]
            else:
                b[j + 1:i + 1] = a[j:i]
            b[j] = a[i]
        else:
            b[lo:hi + 1] = a[lo:hi + 1][::-1]
        if np.array_equal(b[lo:hi + 1], a[lo:hi + 1]):
            return None
        if P.domain is not None and not bool(np.all(P.domain[np.arange(lo, hi + 1), b[lo:hi + 1]])):
            return None
        return b

    def _edits(self, P, rng, best, best_key, hard, soft, prior=None, limit=None, explore=False):
        """Elementary changes of a complete answer, one evaluation each, until the budget (or ``limit``
        evaluations) ends. Which kind is tried next follows what has paid: on the training problems
        (``prior``, kind -> [tried, paid]) and on this answer so far. ``explore`` tries every kind equally
        often. Returns ``(answer, key, record, evaluations)``."""
        arms = self._arms(P)
        names = [f"{kind}{reach}" for kind, reach in arms]
        tries, wins = np.zeros(len(arms)), np.zeros(len(arms))
        own_t, own_w = np.zeros(len(arms)), np.zeros(len(arms))
        if prior:
            weight = float(self.o["prior_weight"])
            for a, name in enumerate(names):
                t, w = (float(x) for x in prior.get(name, (0.0, 0.0))[:2])
                if t > 0:
                    f = min(1.0, weight / t)
                    tries[a], wins[a] = t * f, min(w, t) * f
        evaluations = 0
        if not arms or P.n_vars < 2:
            return best, best_key, {}, evaluations
        alive, missed, misses = np.ones(len(arms), dtype=bool), np.zeros(len(arms)), 0
        try:
            while misses < 50 * P.n_vars and alive.any() and (limit is None or evaluations < limit):
                if explore:
                    a = int(rng.choice(np.flatnonzero(alive)))
                else:
                    a = int(np.argmax(np.where(alive, rng.beta(wins + 1.0, tries - wins + 1.0), -1.0)))
                candidate = self._change(P, arms[a], best, rng)
                if candidate is None:
                    misses += 1
                    missed[a] += 1
                    if missed[a] >= 40 and own_t[a] == 0:       # a kind that never gives a well-formed change here
                        alive[a] = False
                    continue
                key = _key(P.evaluate(candidate), hard, soft)
                evaluations += 1
                tries[a] += 1.0
                own_t[a] += 1.0
                if key < best_key:
                    wins[a] += 1.0
                    own_w[a] += 1.0
                    best, best_key = candidate, key
        except BudgetExhausted:
            pass
        return best, best_key, {name: [float(own_t[a]), float(own_w[a])] for a, name in enumerate(names)}, evaluations

    def _rebuilds(self, P, roll, theta, rng, shortlist, best, best_key, leads, max_steps, max_units, max_trials=None):
        """Parts of the best answer rebuilt by the learned policy, while units and construction steps allow.
        Ordered: the answer is kept up to a position, there the policy's second choice is taken (at the
        positions where its first choice led by least, ``leads``; without them the position is random and no
        choice is forced), and the rest is constructed anew. Free order: the variables of one option and some
        others are taken out and put back by the policy, everything else being fixed.
        Returns ``(answer, key, leads, trials, wins, units)``."""
        n, m = roll.n, roll.m
        hard, soft = roll.hard_mask, roll.soft_mask
        meter = P.meter
        left0 = meter.left()
        steps, trials, wins, fails = 0.0, 0, 0, 0
        tried = np.zeros(n, dtype=bool)
        reusable = P.capacity is None or int(P.capacity.max()) > 1
        k = int(min(max(2, round(0.1 * n)), 12, max(n - 1, 1)))
        try:
            while n > 1 and fails < 8 and (max_trials is None or trials < max_trials):
                spent = left0 - meter.left()
                trace = None
                if P.ordered:
                    if leads is not None:
                        order = np.where(tried, np.inf, leads * (0.5 + rng.random(n)))
                        p = int(np.argmin(order))
                        if not np.isfinite(order[p]):
                            break
                    else:
                        p = int(rng.integers(n - 1))
                    need_units = p + 1 + (n - p) * (m + 1)
                    need_steps = (n - p) + 0.25 * p
                    tried[p] = True
                    if spent + need_units > max_units or steps + need_steps > max_steps or need_units > meter.left():
                        fails += 1
                        continue
                    trace = []
                    totals, answer = roll.run(theta, rng, shortlist, keep=(best, p), force=p if leads is not None else None, trace=trace)
                else:
                    if reusable:
                        out = np.flatnonzero(best == best[int(rng.integers(n))])
                        if len(out) > k:
                            out = rng.permutation(out)[:k]
                        elif len(out) < k:
                            rest = np.setdiff1d(np.arange(n), out)
                            out = np.concatenate([out, rng.permutation(rest)[:k - len(out)]])
                    else:
                        out = rng.permutation(n)[:k]
                    need_units = (n - len(out)) + 1 + len(out) * (shortlist * m + 1)
                    need_steps = len(out) + 0.25 * (n - len(out))
                    if spent + need_units > max_units or steps + need_steps > max_steps or need_units > meter.left():
                        break
                    part = np.ones(n, dtype=bool)
                    part[out] = False
                    totals, answer = roll.run(theta, rng, shortlist, keep=(best, part))
                steps += need_steps
                trials += 1
                key = _key(totals, hard, soft)
                if key < best_key or (not P.ordered and key == best_key):
                    wins += int(key < best_key)
                    if P.ordered and leads is not None and len(trace) == n - p:
                        leads = leads.copy()
                        leads[p:] = trace
                        leads[p] = np.inf
                        tried[p + 1:] = False
                    best, best_key = answer, key
        except BudgetExhausted:
            pass
        return best, best_key, leads, trials, wins, left0 - meter.left()

    def _try_ways(self, problems, rolls, tried_on, theta, learned, chosen_at, kept, rng, shortlist, units):
        """What the ways of improving a complete answer are worth here: on a few training problems, from the
        answer the chosen policy constructs, elementary changes of every kind (how often each pays) and,
        from the same answer again, rebuilds by the policy; rebuilds are to be used on fresh instances if they
        gained at least as much a unit as the elementary changes did."""
        o = self.o
        record, edit_gain, edit_units, rebuild_gain, rebuild_units, trials = {}, 0.0, 0.0, 0.0, 0.0, 0
        share = units / max(len(tried_on), 1)
        for i in tried_on:
            P, roll = problems[i], rolls[i]
            hard, soft = roll.hard_mask, roll.soft_mask
            if (chosen_at, i) in kept:
                answer, trace = kept[(chosen_at, i)]
            else:
                if roll.cost(shortlist) > min(0.3 * share, P.meter.left()):
                    continue
                trace = [] if (roll.fast and P.ordered) else None
                _, answer = roll.run(theta, rng, shortlist, trace=trace)
            key = _key(P.evaluate(answer), hard, soft) if P.meter.left() > share else None
            if key is None:
                continue
            leads = np.asarray(trace, dtype=float) if (trace is not None and len(trace) == roll.n) else None
            can_rebuild = learned and roll.fast
            limit = int(min(2 * roll.n, (0.5 if can_rebuild else 1.0) * share / roll.n))
            if limit > 0:
                left = P.meter.left()
                _, new_key, part, _ = self._edits(P, rng, answer, key, hard, soft, limit=limit, explore=True)
                edit_gain += self._rel(key, new_key)
                edit_units += left - P.meter.left()
                for name, (t, w) in part.items():
                    record[name] = [record.get(name, [0.0, 0.0])[0] + t, record.get(name, [0.0, 0.0])[1] + w]
            if can_rebuild:
                _, new_key, _, done, _, spent = self._rebuilds(P, roll, theta, rng, shortlist, answer, key, leads, float("inf"),
                                                               0.5 * share, max_trials=int(o["stats_trials"]))
                rebuild_gain += self._rel(key, new_key)
                rebuild_units += spent
                trials += done
        use = bool(rebuild_units > 0 and rebuild_gain > 0 and rebuild_gain / rebuild_units >= edit_gain / max(edit_units, 1.0))
        return {"edits": record, "rebuild": int(use), "edit_gain": edit_gain, "edit_units": edit_units, "rebuild_gain": rebuild_gain,
                "rebuild_units": rebuild_units, "rebuild_trials": trials}

    # ---- the assignment form: answering -----------------------------------------------------------------
    def apply(self, capability, problem, rng):
        """With no capability, or one this learner did not make: the incumbent's answer, call for call."""
        if not capability or capability.get("made") != "roll":
            return super().apply(capability, problem, rng)
        if problem.kind == "predict":
            return self._apply_predict(capability, problem)
        return self._apply_learned(capability, problem, rng)

    def _apply_learned(self, capability, P, rng):
        v, o = self.v, self.o
        lay = Layout(P, v)
        roll = Roll(P, lay, v["feat.scale"] == "minmax")
        theta = lay.vector(capability["weights"])
        shortlist = int(v["shortlist"])
        hard, soft = roll.hard_mask, roll.soft_mask
        learned = bool(capability.get("learned"))
        rebuild = learned and bool(capability.get("rebuild")) and roll.fast
        trace = [] if (rebuild and P.ordered) else None
        leads = None
        if P.start_answer is not None:
            best = P.start_answer.copy()
            try:
                totals = P.start_totals if P.start_totals is not None else P.evaluate(best)
            except BudgetExhausted:
                return best
            best_key = _key(totals, hard, soft)
            # an answer is known already; the learned policy may still construct a better one to begin from
            if learned:
                while shortlist > 1 and roll.cost(shortlist) > 0.5 * P.meter.left():
                    shortlist //= 2
                if roll.cost(shortlist) <= 0.5 * P.meter.left():
                    try:
                        totals, answer = roll.run(theta, rng, shortlist, trace=trace)
                        key = _key(totals, hard, soft)
                        if key < best_key:
                            best, best_key = answer, key
                            leads = trace
                    except BudgetExhausted:
                        return best
        else:
            if not P.ordered:
                while shortlist > 1 and roll.cost(shortlist) > P.meter.left():
                    shortlist //= 2
            hold = []
            try:
                totals, answer = roll.run(theta, rng, shortlist, hold=hold, trace=trace)
                best, best_key = answer, _key(totals, hard, soft)
                leads = trace
            except BudgetExhausted:
                return self._finish(P, hold[0] if hold else None)
        if rebuild:
            leads = np.asarray(leads, dtype=float) if (leads is not None and len(leads) == roll.n) else None
            best, best_key = self._rebuilds(P, roll, theta, rng, shortlist, best, best_key, leads, float(o["rebuild_steps"]) * roll.n,
                                            float(o["rebuild_units"]) * P.meter.left())[:2]
        if capability.get("edits") is not None:
            return self._edits(P, rng, best, best_key, hard, soft, prior=capability["edits"])[0]
        return self._improve(capability, P, rng, best, best_key)

    @staticmethod
    def _finish(P, s) -> np.ndarray:
        """A well-formed answer from an unfinished state, without any evaluation."""
        a = np.full(P.n_vars, -1, dtype=np.int64) if s is None else s["a"].copy()
        used = np.bincount(a[a >= 0], minlength=P.n_opts)
        for v in np.flatnonzero(a < 0):
            free = np.ones(P.n_opts, dtype=bool) if P.capacity is None else used < P.capacity
            if P.domain is not None:
                free = free & P.domain[v]
            o = int(np.flatnonzero(free)[0])
            a[v] = o
            used[o] += 1
        return a

    # ---- the prediction form ----------------------------------------------------------------------------
    def _desc(self, ordered: bool, ctx_x, ctx_y, qry_x):
        """The incumbent's descriptors of each query (targets of nearby observed entities, its attributes), in
        parts, so that every variant is made from one pass: ``(near, rest, centre, scale, anchor, step, trend)``.
        ``near``: the K columns of nearby targets in standardised units; ``rest``: the other columns;
        ``anchor``: the nearest observed target; ``step``: the mean absolute change between neighbouring
        observed targets; ``trend`` (ordered only): the recent and the overall change a position, each times
        the distance of the query from the last observed position, and how far the mean of the last few
        targets stands from the last one."""
        v = self.v
        K = int(v["predict.K"])
        centre, scale = float(ctx_y.mean()), float(ctx_y.std())
        scale = scale if scale > TINY else 1.0
        y = (ctx_y - centre) / scale
        h = len(qry_x)
        if ordered:
            pos = ctx_x[:, 0]
            order = np.argsort(pos, kind="stable")
            pos, ys = pos[order], y[order]
            gaps = np.diff(pos)
            gap = float(np.median(gaps)) if len(gaps) and np.median(gaps) > TINY else 1.0
            last = ys[-1]
            feats = np.empty((h, K))
            for d in range(1, K + 1):
                want = qry_x[:, 0] - d * gap
                j = np.clip(np.searchsorted(pos, want + 0.5 * gap) - 1, 0, len(pos) - 1)
                near = np.abs(pos[j] - want) <= 0.5 * gap
                feats[:, d - 1] = np.where(near, ys[j], last)
            ahead = (qry_x[:, 0] - pos[-1]) / gap
            anchor = np.full(h, last)
            extra = [(ahead / K)[:, None]]
            rest = slice(1, None)
            m = len(ys)
            step = float(np.abs(np.diff(ys)).mean()) if m > 1 else 1.0
            w = min(K, m - 1)
            recent = float(ys[-1] - ys[-1 - w]) / w if w >= 1 else 0.0
            overall = float(ys[-1] - ys[0]) / (m - 1) if m > 1 else 0.0
            trend = np.column_stack([ahead * recent, ahead * overall, np.full(h, float(ys[-min(4, m):].mean() - last))])
        else:
            sd = ctx_x.std(axis=0)
            sd = np.where(sd > TINY, sd, 1.0)
            a, b = (ctx_x - ctx_x.mean(axis=0)) / sd, (qry_x - ctx_x.mean(axis=0)) / sd
            dist = np.sqrt(((b[:, None, :] - a[None, :, :]) ** 2).sum(axis=2))
            k = min(K, len(y))
            near = np.argsort(dist, axis=1, kind="stable")[:, :k]
            feats = np.zeros((h, K))
            feats[:, :k] = y[near]
            far = np.zeros((h, K))
            far[:, :k] = np.take_along_axis(dist, near, axis=1)
            anchor = y[near[:, 0]]
            extra = [far]
            rest = slice(0, None)
            step = 1.0
            trend = np.zeros((h, 0))
        if v["predict.attrs"] and ctx_x[:, rest].shape[1] > 0:
            sd = ctx_x[:, rest].std(axis=0)
            sd = np.where(sd > TINY, sd, 1.0)
            extra.append((qry_x[:, rest] - ctx_x[:, rest].mean(axis=0)) / sd)
        extra.append(np.ones((h, 1)))
        return feats, np.column_stack(extra), centre, scale, anchor, (step if step > TINY else 1.0), trend

    @staticmethod
    def _variant(mode: int, near, rest, anchor, step, trend, target=None):
        """Rows of one variant. 0: the incumbent's (levels). 1: changes from the nearest observed target, with
        the trend columns. 2: the same in units of the usual change between neighbours. 3 and 4: as 1 and 2
        without the columns of nearby targets (a predictor of a handful of weights)."""
        if mode == 0:
            return np.column_stack([near, rest]), target
        unit = step if mode in (2, 4) else 1.0
        parts = ([] if mode >= 3 else [(near - anchor[:, None]) / unit]) + [trend / unit, rest]
        return np.column_stack(parts), (None if target is None else (target - anchor) / unit)

    @staticmethod
    def _undo(mode: int, out, anchor, step):
        return out if mode == 0 else out * (step if mode in (2, 4) else 1.0) + anchor

    def _acquire_predict(self, problems, rng):
        v = self.v
        n = len(problems)
        ordered = bool(problems[0].ordered)
        report = {"form": "predict", "fit": n, "held_back": 0, "failed": None, "iterations": 1}
        modes = (0, 1, 2, 3, 4) if ordered else (0, 1)
        blocks = []                                             # per problem: its own queries, and what it hid from itself
        try:
            for P in problems:
                P.meter.charge(P.construction_units())
                near, rest, centre, scale, anchor, step, trend = self._desc(ordered, P.ctx_x, P.ctx_y, P.qry_x)
                own = (near, rest, anchor, step, trend, (P.qry_y - centre) / scale)
                hidden = []
                h, m = len(P.qry_x), len(P.ctx_y)
                if ordered:
                    order = np.argsort(P.ctx_x[:, 0], kind="stable")
                    for j in range(1, 5):
                        cut = m - j * h
                        if cut < max(6, h):
                            break
                        keep, hide = order[:cut], order[cut:cut + h]
                        a, b, c2, s2, an, st, tr = self._desc(True, P.ctx_x[keep], P.ctx_y[keep], P.ctx_x[hide])
                        hidden.append((a, b, an, st, tr, (P.ctx_y[hide] - c2) / s2))
                elif m >= 4 * max(1, h):
                    for _ in range(2):
                        order = rng.permutation(m)
                        keep, hide = order[h:], order[:h]
                        a, b, c2, s2, an, st, tr = self._desc(False, P.ctx_x[keep], P.ctx_y[keep], P.ctx_x[hide])
                        hidden.append((a, b, an, st, tr, (P.ctx_y[hide] - c2) / s2))
                blocks.append((own, hidden))
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended before the fit"
            return None, report
        # sums of squares per problem, for every variant: a fit on any set of problems is then a small solve
        gram = {}
        for mode in modes:
            for part in (0, 1):
                G = g = None
                for i, (own, hidden) in enumerate(blocks):
                    for near, rest, anchor, step, trend, target in ([own] if part == 0 else hidden):
                        X, t = self._variant(mode, near, rest, anchor, step, trend, target)
                        if G is None:
                            G, g = np.zeros((n, X.shape[1], X.shape[1])), np.zeros((n, X.shape[1]))
                        G[i] += X.T @ X
                        g[i] += X.T @ t
                gram[(mode, part)] = (G, g)
        base_lam = 10.0 ** float(v["predict.ridge"])
        configs = [(0, 0, -1.0)] + [(mode, part, rho) for mode in modes for part in (0, 1) for rho in (1e-3, 3e-2, 0.3)]
        configs = [c for c in configs if gram[(c[0], 0)][0] is not None and (c[1] == 0 or gram[(c[0], 1)][0] is not None)]
        folds = np.arange(n) % min(4, n) if n > 1 else np.zeros(1, dtype=int)
        folds = folds[np.argsort(rng.permutation(n), kind="stable")] if n > 1 else folds

        def solve(config, rows):
            mode, part, rho = config
            G = gram[(mode, 0)][0][rows].sum(axis=0)
            g = gram[(mode, 0)][1][rows].sum(axis=0)
            if part:
                G = G + gram[(mode, 1)][0][rows].sum(axis=0)
                g = g + gram[(mode, 1)][1][rows].sum(axis=0)
            lam = base_lam if rho < 0 else rho * float(np.trace(G)) / len(g) + 1e-9
            return np.linalg.solve(G + lam * np.eye(len(g)), g)

        def error(config, coef, i):
            """Mean absolute error on the queries of problem ``i``, in units of the spread of its observed targets."""
            near, rest, anchor, step, trend, target = blocks[i][0]
            X, _ = self._variant(config[0], near, rest, anchor, step, trend)
            return float(np.mean(np.abs(self._undo(config[0], X @ coef, anchor, step) - target)))

        naive = np.array([float(np.mean(np.abs(own[2] - own[5]))) for own, _ in blocks])
        errs = np.full((len(configs), n), np.inf)
        if n > 1:
            for c, config in enumerate(configs):
                try:
                    for f in range(int(folds.max()) + 1):
                        coef = solve(config, np.flatnonzero(folds != f))
                        for i in np.flatnonzero(folds == f):
                            errs[c, i] = error(config, coef, int(i))
                except np.linalg.LinAlgError:
                    errs[c] = np.inf
            # how much better than the nearest observed value, problem by problem, each counting the same
            fine = np.isfinite(errs).all(axis=1)
            gain = np.where(fine[:, None], (naive - np.where(fine[:, None], errs, 0.0)) / np.maximum(np.maximum(naive, np.where(fine[:, None], errs, 0.0)), TINY), -1.0)
            score = np.clip(gain, -1.0, 1.0).mean(axis=1)
            pick = int(np.argmax(score))
            report["held_back"] = n
            report["held_back_start"], report["held_back_learned"] = float(naive.mean()), float(errs[pick].mean()) if fine[pick] else None
            report["held_back_better"] = float(score[pick])
            good = bool(fine[pick] and score[pick] > float(self.o["predict_margin"]))
        else:
            pick, good = 0, True
        capability = {"kind": "predict", "coef": None, "learned": False, "made": "roll", "mode": 0}
        if v["assess.strict"] and not good:
            report["failed"] = "model: no fitted predictor beat the nearest observed value on problems left out of its fit"
        else:
            try:
                coef = solve(configs[pick], np.arange(n))
                capability = {"kind": "predict", "coef": coef.tolist(), "learned": True, "made": "roll", "mode": int(configs[pick][0])}
                report["variant"] = [int(configs[pick][0]), int(configs[pick][1]), float(configs[pick][2])]
            except np.linalg.LinAlgError:
                report["failed"] = "model: the fit could not be solved"
        report["learned"] = capability["coef"] is not None
        return capability, report

    def _apply_predict(self, capability, P):
        if not capability or capability.get("made") != "roll":
            return super()._apply_predict(capability, P)
        near, rest, centre, scale, anchor, step, trend = self._desc(bool(P.ordered), P.ctx_x, P.ctx_y, P.qry_x)
        coef = None if capability.get("coef") is None else np.asarray(capability["coef"], dtype=float)
        mode = int(capability.get("mode", 0))
        plain = anchor * scale + centre                         # uninformed: the nearest observed target
        if coef is None:
            return plain
        X, _ = self._variant(mode, near, rest, anchor, step, trend)
        if X.shape[1] != len(coef):
            return plain
        out = self._undo(mode, X @ coef, anchor, step) * scale + centre
        # no prediction further outside the observed targets than they are wide
        low, high = float(P.ctx_y.min()), float(P.ctx_y.max())
        out = np.clip(out, low - (high - low), high + (high - low))
        return np.where(np.isfinite(out), out, plain)
