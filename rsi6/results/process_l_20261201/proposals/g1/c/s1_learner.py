"""A learner built on the incumbent: the same uninformed behaviour, more acquired from the training problems.

With no capability ``apply`` is the incumbent's, call for call. What changes is what ``acquire`` takes from the
training problems and how ``apply`` uses it:

* the constructive policy is searched with the same descriptors, but by constructions that cost less
  processor time (``Roll``), with every unit of the budget used, and it is accepted on the held-back problems by
  how much better it is, not by how often;
* the capability also holds which ways of improving a complete answer paid off on the training problems
  (elementary changes of several kinds, rebuilding a part of the answer with the learned policy), and ``apply``
  spends its units where they paid;
* for the prediction form the capability holds the weights of a small set of generic predictors, fitted on
  the training problems and on what each problem hides from itself, and kept only if it wins on held-back ones.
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
    def run(self, theta, rng, shortlist: int, hold=None, keep=None, noise: float = 0.0):
        """One construction under ``theta``. ``keep`` (an answer and a boolean mask, free order; or an answer
        and a length, ordered) fixes a part of the answer first, at one unit a variable. ``noise`` perturbs
        the values of the options (a randomised construction). Returns ``(totals, answer)``."""
        P, lay = self.P, self.lay
        if not self.fast:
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
        reserve = (1.0 + finalists) * check_cost * 1.05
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
        chosen_theta, learned = start, False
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
                    keys = self._keys(rolls, check, np.stack(cands), rng, shortlist)
                    better = self._better(keys)
                    report["held_back_start"] = keys[0].mean(axis=0).tolist()
                    report["held_back_learned"] = keys[1].mean(axis=0).tolist()
                    report["held_back_better"] = [float(x) for x in better]
                    pick = int(np.argmax(better))
                    if pick == 0 and o["ties"] and better[1] == 0.0:
                        pick = 1
                    if pick > 0 and (better[pick] > 0 or (o["ties"] and better[pick] == 0.0)):
                        chosen_theta, learned = cands[pick], True
                    else:
                        report["failed"] = "model: the learned weights did not beat the starting weights on the held-back problems"
            except BudgetExhausted:
                report["failed"] = "decide: the budget ended inside the held-back check"
        report["learned"] = learned
        capability = {"kind": "assign", "weights": lay0.weights(chosen_theta), "learned": learned, "made": "roll"}
        return capability, report

    @staticmethod
    def _better(keys: np.ndarray) -> np.ndarray:
        """How much better each policy is than the first, over the problems: the mean of the relative change of
        the cost (a hard violation removed counts as much as the whole soft cost)."""
        ref = keys[0]
        out = np.zeros(len(keys))
        for c in range(1, len(keys)):
            total = 0.0
            for i in range(keys.shape[1]):
                (h0, s0), (h1, s1) = ref[i], keys[c, i]
                if h0 > TINY or h1 > TINY:
                    total += float(np.clip((h0 - h1) / (max(h0, h1) + TINY), -1.0, 1.0))
                else:
                    total += float(np.clip((s0 - s1) / (max(abs(s0), abs(s1)) + TINY), -1.0, 1.0))
            out[c] = total / keys.shape[1]
        return out

    # ---- the assignment form: answering -----------------------------------------------------------------
    def apply(self, capability, problem, rng):
        """With no capability, or one this learner did not make: the incumbent's answer, call for call."""
        if not capability or capability.get("made") != "roll":
            return super().apply(capability, problem, rng)
        if problem.kind == "predict":
            return self._apply_predict(capability, problem)
        return self._apply_learned(capability, problem, rng)

    def _apply_learned(self, capability, P, rng):
        v = self.v
        lay = Layout(P, v)
        roll = Roll(P, lay, v["feat.scale"] == "minmax")
        theta = lay.vector(capability["weights"])
        shortlist = int(v["shortlist"])
        hard, soft = roll.hard_mask, roll.soft_mask
        if P.start_answer is not None:
            best = P.start_answer.copy()
            try:
                totals = P.start_totals if P.start_totals is not None else P.evaluate(best)
            except BudgetExhausted:
                return best
            best_key = _key(totals, hard, soft)
            # an answer is known already; the learned policy may still construct a better one to begin from
            if capability.get("learned"):
                while shortlist > 1 and roll.cost(shortlist) > 0.5 * P.meter.left():
                    shortlist //= 2
                if roll.cost(shortlist) <= 0.5 * P.meter.left():
                    try:
                        totals, answer = roll.run(theta, rng, shortlist)
                        key = _key(totals, hard, soft)
                        if key < best_key:
                            best, best_key = answer, key
                    except BudgetExhausted:
                        return best
        else:
            if not P.ordered:
                while shortlist > 1 and roll.cost(shortlist) > P.meter.left():
                    shortlist //= 2
            hold = []
            try:
                totals, answer = roll.run(theta, rng, shortlist, hold=hold)
                best, best_key = answer, _key(totals, hard, soft)
            except BudgetExhausted:
                return self._finish(P, hold[0] if hold else None)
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
        parts, so that variants are made from one pass: ``(near, rest, centre, scale, anchor, step)`` with
        ``near`` the K columns of nearby targets in standardised units, ``rest`` the other columns, and
        ``step`` the mean absolute change between neighbouring observed targets in the same units."""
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
            horizon = (qry_x[:, 0] - pos[-1]) / (gap * K)
            anchor = np.full(h, last)
            extra = [horizon[:, None]]
            rest = slice(1, None)
            step = float(np.abs(np.diff(ys)).mean()) if len(ys) > 1 else 1.0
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
        if v["predict.attrs"] and ctx_x[:, rest].shape[1] > 0:
            sd = ctx_x[:, rest].std(axis=0)
            sd = np.where(sd > TINY, sd, 1.0)
            extra.append((qry_x[:, rest] - ctx_x[:, rest].mean(axis=0)) / sd)
        extra.append(np.ones((h, 1)))
        return feats, np.column_stack(extra), centre, scale, anchor, (step if step > TINY else 1.0)

    @staticmethod
    def _variant(mode: int, near, rest, anchor, step, target=None):
        """Rows of one variant. 0: the incumbent's (levels); 1: changes from the nearest observed target;
        2: the same changes in units of the usual change between neighbours."""
        if mode == 0:
            return np.column_stack([near, rest]), target
        unit = step if mode == 2 else 1.0
        X = np.column_stack([(near - anchor[:, None]) / unit, rest])
        return X, (None if target is None else (target - anchor) / unit)

    def _acquire_predict(self, problems, rng):
        v = self.v
        n = len(problems)
        ordered = bool(problems[0].ordered)
        report = {"form": "predict", "fit": n, "held_back": 0, "failed": None, "iterations": 1}
        modes = (0, 1, 2) if ordered else (0, 1)
        blocks = []                                             # per problem: its own queries, and what it hid from itself
        try:
            for P in problems:
                P.meter.charge(P.construction_units())
                near, rest, centre, scale, anchor, step = self._desc(ordered, P.ctx_x, P.ctx_y, P.qry_x)
                own = (near, rest, anchor, step, (P.qry_y - centre) / scale)
                hidden = []
                h, m = len(P.qry_x), len(P.ctx_y)
                if ordered:
                    order = np.argsort(P.ctx_x[:, 0], kind="stable")
                    for j in range(1, 5):
                        cut = m - j * h
                        if cut < max(6, h):
                            break
                        keep, hide = order[:cut], order[cut:cut + h]
                        a, b, c2, s2, an, st = self._desc(True, P.ctx_x[keep], P.ctx_y[keep], P.ctx_x[hide])
                        hidden.append((a, b, an, st, (P.ctx_y[hide] - c2) / s2))
                elif m >= 4 * max(1, h):
                    for _ in range(2):
                        order = rng.permutation(m)
                        keep, hide = order[h:], order[:h]
                        a, b, c2, s2, an, st = self._desc(False, P.ctx_x[keep], P.ctx_y[keep], P.ctx_x[hide])
                        hidden.append((a, b, an, st, (P.ctx_y[hide] - c2) / s2))
                blocks.append((own, hidden))
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended before the fit"
            return None, report
        width = blocks[0][0][0].shape[1] + blocks[0][0][1].shape[1]
        # sums of squares per problem, for every variant: a fit on any set of problems is then a small solve
        gram = {}
        for mode in modes:
            for part in (0, 1):
                G, g = np.zeros((n, width, width)), np.zeros((n, width))
                for i, (own, hidden) in enumerate(blocks):
                    for near, rest, anchor, step, target in ([own] if part == 0 else hidden):
                        X, t = self._variant(mode, near, rest, anchor, step, target)
                        G[i] += X.T @ X
                        g[i] += X.T @ t
                gram[(mode, part)] = (G, g)
        base_lam = 10.0 ** float(v["predict.ridge"])
        configs = [(0, 0, -1.0)] + [(mode, part, rho) for mode in modes for part in (0, 1) for rho in (1e-3, 3e-2, 0.3)]
        folds = np.arange(n) % min(4, n) if n > 1 else np.zeros(1, dtype=int)
        folds = folds[np.argsort(rng.permutation(n), kind="stable")] if n > 1 else folds

        def solve(config, rows):
            mode, part, rho = config
            G = gram[(mode, 0)][0][rows].sum(axis=0)
            g = gram[(mode, 0)][1][rows].sum(axis=0)
            if part:
                G = G + gram[(mode, 1)][0][rows].sum(axis=0)
                g = g + gram[(mode, 1)][1][rows].sum(axis=0)
            lam = base_lam if rho < 0 else rho * float(np.trace(G)) / width + 1e-9
            return np.linalg.solve(G + lam * np.eye(width), g)

        def errors(config, coef, i):
            """Mean absolute error of the queries of problem ``i`` in units of the spread of its observed targets."""
            near, rest, anchor, step, target = blocks[i][0]
            X, _ = self._variant(config[0], near, rest, anchor, step)
            out = X @ coef
            if config[0]:
                out = out * (step if config[0] == 2 else 1.0) + anchor
            return float(np.mean(np.abs(out - target)))

        naive = np.array([float(np.mean(np.abs(own[2] - own[4]))) for own, _ in blocks])
        errs = np.full((len(configs), n), np.inf)
        if n > 1:
            for c, config in enumerate(configs):
                try:
                    for f in range(int(folds.max()) + 1):
                        rows = np.flatnonzero(folds != f)
                        coef = solve(config, rows)
                        for i in np.flatnonzero(folds == f):
                            errs[c, i] = errors(config, coef, int(i))
                except np.linalg.LinAlgError:
                    errs[c] = np.inf
            score = np.where(np.isfinite(errs).all(axis=1), errs.mean(axis=1), np.inf)
            pick = int(np.argmin(score))
            report["held_back"] = n
            report["held_back_start"], report["held_back_learned"] = float(naive.mean()), float(score[pick])
            wins = float(np.mean(errs[pick] < naive)) if np.isfinite(score[pick]) else 0.0
            report["held_back_wins"] = wins
            good = bool(np.isfinite(score[pick]) and score[pick] < 0.98 * naive.mean() and wins >= 0.5)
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
        near, rest, centre, scale, anchor, step = self._desc(bool(P.ordered), P.ctx_x, P.ctx_y, P.qry_x)
        coef = None if capability.get("coef") is None else np.asarray(capability["coef"], dtype=float)
        mode = int(capability.get("mode", 0))
        if coef is None or len(coef) != near.shape[1] + rest.shape[1]:
            return anchor * scale + centre                      # uninformed: the nearest observed target
        X, _ = self._variant(mode, near, rest, anchor, step)
        out = X @ coef
        if mode:
            out = out * (step if mode == 2 else 1.0) + anchor
        out = out * scale + centre
        return np.where(np.isfinite(out), out, anchor * scale + centre)
