"""The learner, as a subclass of the incumbent.

Without a capability the learner answers exactly as the incumbent does (the calls go to the
parent class). What changes is what is acquired from the training problems and how it is used:

Assignment form.
* Constructions while acquiring are run by ``Quick``: the incumbent's descriptors, but only the
  ones that carry weight, built in one matrix per step. Where the variables have an order, or
  have descriptors of their own, one variable is looked at per step instead of a short list of
  four, which costs a quarter of the units. The search may therefore try many more policies in
  the same units and the same computing time.
* Training problems are drawn in proportion to the inverse of what a construction on them costs:
  the same units buy more constructions.
* At the end the last mean of the search, the average of its last means and the best policy of
  its last round are constructed on the training problems next to the starting weights. The one
  with the largest mean relative improvement is kept if that mean is positive on the held-back
  problems too (the incumbent asks for a majority of held-back problems, which refuses many good
  policies). A second policy is kept beside it when the better of the two answers per problem
  beats the first alone; both are then constructed on a new problem and the better answer kept.
* Where every problem comes with a known answer, the policy is measured against those answers,
  and is constructed on a new problem only if it beat them while acquiring.

Prediction form.
* Beside the incumbent's linear fit, a second model is fitted: a few simple predictors computed
  on the problem itself (smoothed levels, slopes, the value one period back; or neighbours and a
  linear fit of the observed entities), combined by weights learned over the training problems.
  The models and the uninformed answer are compared by leaving groups of training problems out,
  and the best is refitted on all of them.
"""
from __future__ import annotations

import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner import learner as base

TINY = 1e-12
STEP_FACTOR = 2.0        # construction steps while acquiring, as a multiple of the incumbent's own
STEP_ORDERED = 1.5       # the same where the variables have an order (the incumbent's steps are lighter there)
FINALISTS = 3
COST_POWER = 0.5         # a training problem is drawn in proportion to its cost to the power of minus this
ACTIVE = 6.0             # descriptors whose weights one candidate policy changes, on average
TRACE = False            # for the tools: put every mean of the search into the report


def _key(totals, P) -> tuple:
    """Hard violations first, then the soft total (detail groups are not part of the cost)."""
    return (float(totals[P.hard].sum()), float(totals[~P.hard & ~P.detail].sum()))


def _better(key, ref) -> float:
    """How much better ``key`` is than ``ref``, relative to their size: the hard part counts four
    times the soft part. Zero for equal keys, positive when ``key`` is the smaller."""
    out = 0.0
    top = max(key[0], ref[0])
    if top > TINY:
        out += 4.0 * (ref[0] - key[0]) / top
    size = max(abs(key[1]), abs(ref[1]))
    if size > TINY:
        out += (ref[1] - key[1]) / size
    return out


def _unit(x: np.ndarray):
    """Scaled to [0, 1]; a constant vector becomes zero."""
    lo, hi = x.min(), x.max()
    span = hi - lo
    if not span >= TINY or not np.isfinite(span):
        return 0.0
    return (x - lo) / span


def _slope(z: np.ndarray) -> float:
    """Least-squares slope of the values against their index."""
    w = len(z)
    if w < 2:
        return 0.0
    t = np.arange(w) - 0.5 * (w - 1)
    return float(t @ z) / float(t @ t)


def _finish(P, s) -> np.ndarray:
    """A well-formed answer from an unfinished state, without any evaluation."""
    a = np.full(P.n_vars, -1, dtype=np.int64) if s is None else s["a"].copy()
    used = np.bincount(a[a >= 0], minlength=P.n_opts)
    for i in np.flatnonzero(a < 0):
        free = np.ones(P.n_opts, dtype=bool) if P.capacity is None else used < P.capacity
        if P.domain is not None:
            free = free & P.domain[i]
        o = int(np.flatnonzero(free)[0])
        a[i] = o
        used[o] += 1
    return a


class Quick:
    """One problem prepared for constructions that look at one variable per step. The descriptors
    are the incumbent's (``base.Layout`` names them); a policy's choice is the same as under
    ``base.construct`` with a short list of one, up to how exact ties are broken."""

    def __init__(self, P, lay):
        self.P, self.lay = P, lay
        kinds = []
        if lay.any_soft:
            kinds.append(("dsoft", 0))
        if lay.any_hard:
            kinds += [("viol", 0), ("dhard", 0)]
        if lay.per_group:
            kinds += [("d", g) for g in range(P.n_groups)]
        if lay.usage:
            kinds.append(("usage", 0))
        if lay.last:
            kinds += [("last", r) for r in range(len(P.opt_opt))]
        if lay.rem:
            kinds += [("rem", r) for r in range(len(P.opt_opt))]
        if lay.var_opt:
            kinds += [("vo", r) for r in range(len(P.var_opt))]
        if lay.opt_attr:
            kinds += [("oa", c) for c in range(P.opt_attr.shape[1])]
        if lay.occ:
            for r in range(len(P.occ_attr)):
                kinds += [("next", r), ("left", r)]
        if lay.optsum:
            kinds += [("optsum", c) for c in range(P.var_attr.shape[1])]
        self.kinds = kinds
        self.valid = len(kinds) == lay.n_opt and (P.ordered or lay.n_var1 > 0)
        self.softf, self.hardf = lay.soft.astype(float), lay.hard.astype(float)
        self.index = np.arange(P.n_opts)
        self.n_va = P.var_attr.shape[1] if (lay.free and lay.static_va is not None) else 0

    def run(self, theta, rng, hold=None, keep=None, noise: float = 0.0):
        """One construction under ``theta``: ``(totals, answer)``. ``hold`` receives the state.
        ``keep`` (an answer and a mask) fixes the masked variables to the answer's options."""
        P, lay = self.P, self.lay
        n, m = P.n_vars, P.n_opts
        w = theta[:lay.n_opt]
        t_v1 = theta[lay.n_opt:lay.n_opt + lay.n_var1]
        dmat, dw, slots, sw, os_idx, os_w = [], [], [], [], [], []
        w_viol = w_dhard = 0.0
        oa_score = None
        for (kind, idx), weight in zip(self.kinds, w.tolist()):
            if weight == 0.0:
                continue
            if kind == "dsoft":
                dmat.append(self.softf)
                dw.append(weight)
            elif kind == "d":
                e = np.zeros(P.n_groups)
                e[idx] = 1.0
                dmat.append(e)
                dw.append(weight)
            elif kind == "viol":
                w_viol = weight
            elif kind == "dhard":
                w_dhard = weight
            elif kind == "oa":
                oa_score = weight * lay.static_oa[:, idx] if oa_score is None else oa_score + weight * lay.static_oa[:, idx]
            elif kind == "optsum":
                os_idx.append(idx)
                os_w.append(weight)
            else:
                slots.append((kind, idx))
                sw.append(weight)
        kd, n_os = len(dmat), len(os_idx)
        M = np.column_stack(dmat) if kd else None
        K = kd + len(slots) + n_os
        wR = np.array(dw + sw + os_w, dtype=float)
        R = np.zeros((m, K))
        s = P.start()
        if hold is not None:
            hold.append(s)
        used, cap, dom = s["used"], P.capacity, P.domain
        rem_r = [idx for kind, idx in slots if kind == "rem"]
        left_r = [idx for kind, idx in slots if kind == "left"]
        rem_sum = {r: P.opt_opt[r].sum(axis=1).astype(float) for r in rem_r}
        rem_count = float(m)
        left = {r: P.occ_attr[r].sum(axis=1).astype(float) for r in left_r}
        optsum = np.zeros((m, n_os))
        va_os = P.var_attr[:, os_idx] if n_os else None
        prev = -1
        tie = 1e-9 * rng.random(m)
        order, dyn, un = None, [], None
        if not P.ordered:
            vs = 1e-9 * rng.random(n)
            if self.n_va:
                vs = vs + lay.static_va @ t_v1[:self.n_va]
            if noise > 0.0:
                vs = vs + noise * rng.standard_normal(n)
            for r in range(len(P.var_var)):
                wd, wo = float(t_v1[self.n_va + 2 * r]), float(t_v1[self.n_va + 2 * r + 1])
                if wd != 0.0 or wo != 0.0:
                    dyn.append((P.var_var[r], wd, wo, np.zeros(n), P.var_var[r].sum(axis=1).astype(float)))
            if dyn:
                un = np.ones(n, dtype=bool)
            else:
                order = np.argsort(-vs, kind="stable")
        for step in range(n):
            if P.ordered:
                i = step
            elif order is not None:
                i = int(order[step])
            else:
                U = np.flatnonzero(un)
                if len(U) > 1:
                    sc = vs[U]
                    for _, wd, wo, done, row in dyn:
                        dn = done[U]
                        sc = sc + wd * _unit(dn) + wo * _unit(row[U] - dn)
                    i = int(U[int(np.argmax(sc))])
                else:
                    i = int(U[0])
            if cap is not None:
                allowed = used < cap
                if dom is not None:
                    allowed = allowed & dom[i]
            elif dom is not None:
                allowed = dom[i]
            else:
                allowed = None
            D = P.candidates(s, (i,))[0]
            if K:
                if kd:
                    R[:, :kd] = D @ M
                k = kd
                for kind, idx in slots:
                    if kind == "usage":
                        R[:, k] = used
                    elif kind == "last":
                        R[:, k] = P.opt_opt[idx][prev] if prev >= 0 else 0.0
                    elif kind == "rem":
                        R[:, k] = rem_sum[idx] / max(rem_count, 1.0)
                    elif kind == "vo":
                        R[:, k] = P.var_opt[idx][i]
                    elif kind == "next":
                        A = P.occ_attr[idx]
                        R[:, k] = np.where(used < A.shape[1], A[self.index, np.minimum(used, A.shape[1] - 1)], 0.0)
                    else:
                        R[:, k] = left[idx]
                    k += 1
                if n_os:
                    R[:, k:] = optsum
                if allowed is None:
                    lo, hi = R.min(axis=0), R.max(axis=0)
                else:
                    sub = R[allowed]
                    if len(sub) == 0:
                        raise ValueError("no option is left for a variable")
                    lo, hi = sub.min(axis=0), sub.max(axis=0)
                span = hi - lo
                good = span >= TINY
                if np.all(np.isfinite(span)):
                    value = R @ np.where(good, wR / np.maximum(span, TINY), 0.0)
                else:
                    good = good & np.isfinite(span)
                    value = R[:, good] @ (wR[good] / span[good])
            else:
                if allowed is not None and not allowed.any():
                    raise ValueError("no option is left for a variable")
                value = np.zeros(m)
            if w_viol != 0.0 or w_dhard != 0.0:
                amount = D @ self.hardf
                if w_viol != 0.0:
                    value = value + w_viol * (amount > TINY)
                if w_dhard != 0.0:
                    top = amount.max() if allowed is None else amount[allowed].max()
                    if top > TINY:
                        value = value + (w_dhard / top) * amount
            if oa_score is not None:
                value = value + oa_score
            value = value + tie
            if allowed is not None:
                value = np.where(allowed, value, -np.inf)
            o = int(np.argmax(value))
            if keep is not None and keep[1][i]:
                o_old = int(keep[0][i])
                if allowed is None or allowed[o_old]:
                    o = o_old
            P.assign(s, i, o)
            prev = o
            if rem_r and used[o] >= cap[o]:
                for r in rem_r:
                    rem_sum[r] -= P.opt_opt[r][:, o]
                rem_count -= 1.0
            if dyn:
                un[i] = False
                for VV, _, _, done, _ in dyn:
                    done += VV[:, i]
            if left_r:
                kk = int(used[o]) - 1
                for r in left_r:
                    A = P.occ_attr[r]
                    if kk < A.shape[1]:
                        left[r][o] -= A[o, kk]
            if n_os:
                optsum[o] += va_os[i]
        return P.totals(s), P.assignment(s)


class Learner(base.Learner):
    def __init__(self, version: dict):
        super().__init__(version)

    # ---- the assignment form -----------------------------------------------------------------
    def _quick(self, P, lay):
        """The fast constructor of a problem, or ``None`` where it does not apply."""
        if self.v["feat.scale"] != "minmax" or lay.templates:
            return None
        q = Quick(P, lay)
        return q if q.valid else None

    def _acquire_assign(self, problems, rng, memory):
        v = self.v
        meter = problems[0].meter
        n = len(problems)
        layouts = [base.Layout(P, v) for P in problems]
        lay0 = layouts[0]
        d = lay0.size
        quick = [self._quick(P, lay) for P, lay in zip(problems, layouts)]
        fast = all(q is not None for q in quick)
        shortlist = 1 if fast else int(v["shortlist"])
        costs = np.array([self._cost(P, shortlist) for P in problems])
        steps = np.array([float(P.n_vars) for P in problems])
        same = [lay.names == lay0.names for lay in layouts]
        order = rng.permutation(n)
        n_check = min(max(1, int(round(v["assess.holdback"] * n))), n - 1) if n > 1 else 0
        check, fit = order[:n_check], order[n_check:]
        start = lay0.prior(v)
        recalled = self._recall(problems[0], memory) if (v["transfer.on"] and memory.get("entries")) else None
        if recalled is not None:
            start = (1.0 - v["transfer.blend"]) * start + v["transfer.blend"] * lay0.vector(recalled)
        known = all(P.start_answer is not None for P in problems)
        report = {"form": "assign", "descriptors": lay0.names, "fit": len(fit), "held_back": len(check), "iterations": 0,
                  "constructions": 0, "transferred": recalled is not None, "failed": None, "fast": bool(fast),
                  "known_answers": bool(known)}
        capability = {"kind": "assign", "weights": lay0.weights(start), "learned": False}
        budget = meter.left()
        # what the incumbent's search would take in construction steps: the measure of computing time
        own = np.array([self._cost(P, int(v["shortlist"])) for P in problems])
        factor = 1.0 if not fast else STEP_ORDERED if problems[0].ordered else STEP_FACTOR
        step_cap = factor * budget * steps.mean() / own.mean()
        spent = [0.0]

        def roll(i, theta, seed):
            """The key of one construction. Policies that are compared share ``seed``: ties are then
            broken alike for all of them, and a policy cannot win by the luck of an order."""
            lay = layouts[i]
            th = theta if same[i] else lay.vector(dict(zip(lay0.names, theta.tolist())))
            spent[0] += steps[i]
            report["constructions"] += 1
            chance = np.random.default_rng(seed)
            if quick[i] is not None and fast:
                totals, _ = quick[i].run(th, chance)
            else:
                totals, _ = base.construct(problems[i], lay, th, chance, shortlist)
            return _key(totals, problems[i])

        # the problems on which the finalists are compared at the end: the held-back ones first
        per = FINALISTS + (0 if known else 1)
        final = sorted((int(i) for i in check), key=lambda i: costs[i]) + sorted((int(i) for i in fit), key=lambda i: costs[i])
        sel, units_sel, steps_sel = [], 0.0, 0.0
        for i in final:
            if sel and (per * (units_sel + costs[i]) > 0.3 * budget or per * (steps_sel + steps[i]) > 0.3 * step_cap):
                continue
            sel.append(i)
            units_sel, steps_sel = units_sel + costs[i], steps_sel + steps[i]
        reserve_units, reserve_steps = per * units_sel + 1.0, per * steps_sel
        mu, sigma = start.copy(), np.full(d, float(v["model.sigma"]))
        pop, batch = int(v["model.pop"]), min(int(v["model.batch"]), len(fit))
        n_elite = max(2, int(round(v["model.elite"] * pop)))
        history, top = [], None
        try:
            if d > 0 and len(fit) > 0:
                weight = costs[fit] ** -COST_POWER
                weight = weight / weight.sum()
                share = min(1.0, ACTIVE / d)
                rounds = min((budget - reserve_units) / (pop * batch * float(weight @ costs[fit])),
                             (step_cap - reserve_steps) / (pop * batch * float(weight @ steps[fit])))
                decay = float(np.clip(0.1 ** (1.0 / max(rounds, 1.0)), 0.75, 0.97))
                cheapest = np.argsort(costs[fit], kind="stable")[:batch]
                while True:
                    chosen = rng.choice(len(fit), size=batch, replace=False, p=weight)
                    for attempt in (chosen, cheapest):
                        ok = meter.left() - reserve_units >= pop * costs[fit[attempt]].sum() and \
                            spent[0] + pop * steps[fit[attempt]].sum() <= step_cap - reserve_steps
                        if ok:
                            chosen = attempt
                            break
                    if not ok:
                        break
                    change = rng.standard_normal((pop, d))
                    if share < 1.0:                              # few weights at a time: the others cannot blur the comparison
                        change = change * (rng.random((pop, d)) < share)
                    cands = mu + sigma * change
                    cands[0] = mu
                    keys = np.zeros((pop, batch, 2))
                    seeds = [int(x) for x in rng.integers(1 << 30, size=batch)]
                    for c in range(pop):
                        for j, f in enumerate(chosen):
                            keys[c, j] = roll(int(fit[f]), cands[c], seeds[j])
                    fitness = self._fitness(keys)
                    ranked = np.argsort(-fitness, kind="stable")
                    ahead = [int(c) for c in ranked[:n_elite] if fitness[c] > fitness[0]]
                    if ahead:                                    # the mean moves only towards policies that beat it here
                        mu = cands[ahead].mean(axis=0)
                    # the size of the changes follows their success: smaller after a round without one,
                    # larger when many candidates were ahead; from the floor it starts again
                    wins = int(np.count_nonzero(fitness > fitness[0]))
                    sigma = sigma * (0.7 if wins == 0 else 1.2 if 4 * wins >= pop else decay)
                    if float(sigma.max()) < 0.03:
                        sigma = np.full(d, 0.5 * float(v["model.sigma"]))
                    sigma = np.minimum(sigma, 2.0 * float(v["model.sigma"]))
                    history.append(mu.copy())
                    top = cands[ranked[0]].copy()
                    report["iterations"] += 1
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside a construction"
        if not history:
            report["failed"] = report["failed"] or "decide: the budget did not allow one round of learning"
            report["learned"] = False
            return capability, report
        if TRACE:
            report["trace"] = [[float(x) for x in h] for h in history]
        finals = [history[-1], np.mean(history[-max(1, len(history) // 3):], axis=0), top]
        finals = [f for k, f in enumerate(finals) if not any(np.allclose(f, g) for g in finals[:k])]
        scores = np.full((len(finals), n), np.nan)
        try:
            for i in sel:
                if meter.left() < (len(finals) + 1) * costs[i] + 1.0:
                    continue
                seed = int(rng.integers(1 << 30))
                if known:
                    P = problems[i]
                    ref = _key(P.start_totals if P.start_totals is not None else P.evaluate(P.start_answer), P)
                else:
                    ref = roll(i, start, seed)
                row = [_better(roll(i, f, seed), ref) for f in finals]
                scores[:, i] = row
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside the comparison of the finalists"
        done = ~np.isnan(scores).any(axis=0)
        if not done.any():
            report["failed"] = report["failed"] or "decide: no budget left to compare the finalists"
            report["learned"] = False
            return capability, report
        mean_all = scores[:, done].mean(axis=1)
        c = int(np.argmax(mean_all))
        held = [int(i) for i in check if done[i]]
        mean_held = float(scores[c, held].mean()) if held else float(mean_all[c])
        learned = bool(mean_all[c] > 0.0 and mean_held > 0.0)
        report["steps"] = [float(spent[0]), float(step_cap)]
        report["compared_on"] = int(done.sum())
        report["per_problem"] = [[int(problems[i].n_vars), round(float(scores[c, i]), 4)] for i in np.flatnonzero(done)]
        report["improvement"] = [float(x) for x in mean_all]
        report["improvement_held_back"] = mean_held
        report["learned"] = learned
        if not learned:
            report["failed"] = "model: the learned weights did not improve on " + \
                               ("the known answers" if known else "the starting weights") + " on the held-back problems"
            return capability, report
        alts = []
        if len(finals) > 1:
            gains = [float(np.maximum(scores[c, done], scores[j, done]).mean() - mean_all[c]) if j != c else -1.0
                     for j in range(len(finals))]
            j = int(np.argmax(gains))
            report["second_adds"] = gains[j]
            if gains[j] > 0.002:
                alts.append(lay0.weights(finals[j]))
        capability = {"kind": "assign", "weights": lay0.weights(finals[c]), "learned": True, "fast": bool(fast),
                      "shortlist": int(shortlist), "alts": alts, "rebuild": bool(known)}
        return capability, report

    def _apply_assign(self, capability, P, rng):
        if not capability or not capability.get("learned") or "fast" not in capability:
            return super()._apply_assign(capability, P, rng)
        used = P.meter.used
        try:
            return self._apply_learned(capability, P, rng)
        except (ValueError, IndexError):
            if P.meter.used > used and P.start_answer is not None:
                return P.start_answer.copy()
            return super()._apply_assign(None, P, rng)

    def _apply_learned(self, capability, P, rng):
        v = self.v
        best, best_key = None, None
        if P.start_answer is not None:
            best = P.start_answer.copy()
            try:
                totals = P.start_totals if P.start_totals is not None else P.evaluate(best)
            except BudgetExhausted:
                return best
            best_key = _key(totals, P)
            if not capability.get("rebuild"):
                return self._improve(capability, P, rng, best, best_key)
        lay = base.Layout(P, v)
        quick = self._quick(P, lay) if capability["fast"] else None
        shortlist = 1 if quick is not None else int(v["shortlist"])
        if not P.ordered:
            while shortlist > 1 and self._cost(P, shortlist) > P.meter.left():
                shortlist //= 2
        cost = self._cost(P, shortlist)
        for k, weights in enumerate([capability["weights"]] + list(capability.get("alts", []))):
            left = P.meter.left()
            if (k > 0 or best is not None) and left - cost < 0.9 * P.n_vars * P.n_vars:
                break                                        # keep the evaluations for the changes that follow
            theta = lay.vector(weights)
            hold = []
            try:
                if quick is not None:
                    totals, answer = quick.run(theta, rng, hold=hold)
                else:
                    totals, answer = base.construct(P, lay, theta, rng, shortlist, hold=hold)
            except BudgetExhausted:
                if best is None:
                    return _finish(P, hold[0] if hold else None)
                return best
            key = _key(totals, P)
            if best is None or key < best_key:
                best, best_key = answer, key
        return self._improve(capability, P, rng, best, best_key)

    # ---- the prediction form --------------------------------------------------------------
    def _parts(self, P, ctx_x, ctx_y, qry_x, full: bool = False):
        """``(anchor, C, scale, F)``: an uninformed answer to each query, the differences of a few
        simple predictors from it (one column each), the size of the targets and, if ``full`` and
        the entities have no order, the incumbent's descriptors of the queries."""
        if P.ordered:
            return self._parts_series(ctx_x[:, 0], ctx_y, qry_x[:, 0])
        return self._parts_plain(ctx_x, ctx_y, qry_x, full)

    @staticmethod
    def _parts_series(pos, y, q):
        order = np.argsort(pos, kind="stable")
        p, ys = pos[order], y[order]
        n, h = len(ys), len(q)
        last = float(ys[-1])
        gap = 1.0
        if n > 1:
            g = float(np.sort(np.diff(p))[(n - 1) // 2])     # the middle gap
            if g > TINY:
                gap = g
        k = np.maximum((q - p[-1]) / gap, 0.0)
        dk = 4.0 * (1.0 - 0.8 ** k)                          # a trend that fades: the sum of 0.8^j up to the horizon
        C = np.zeros((h, 8))
        C[:, 0] = ys[-3:].mean() - last
        C[:, 1] = ys[-6:].mean() - last
        s_mid = _slope(ys[-12:])
        w = min(n, 4)
        s_short = (last - float(ys[-w])) / max(w - 1, 1)
        C[:, 2] = k * _slope(ys[-60:])
        C[:, 3] = k * s_mid
        C[:, 4] = dk * s_mid
        C[:, 5] = dk * s_short
        period = 0
        if n >= 10:
            dz = np.diff(ys)
            dz = dz - dz.mean()
            den = float(dz @ dz)
            longest = min((n - 1) // 3, 60)
            if den > TINY and longest >= 2:
                ac = np.correlate(dz, dz, "full")[len(dz):len(dz) + longest + 1] / den     # lags 1 .. longest + 1
                inner = ac[1:-1]                             # lags 2 .. longest
                peak = (inner > ac[:-2]) & (inner > ac[2:]) & (inner > 0.3)
                if peak.any():
                    j = int(np.argmax(np.where(peak, inner, -np.inf)))
                    near = np.flatnonzero(peak & (inner >= 0.9 * inner[j]))
                    period = int(near[0]) + 2
        if period:
            kk = np.maximum(np.rint(k).astype(np.int64), 1)
            phase = (kk - 1) % period
            cycles = min(3, n // period)
            tail = ys[n - cycles * period:].reshape(cycles, period)
            rise = float(tail[-1].mean() - tail[0].mean()) / ((cycles - 1) * period) if cycles > 1 else s_mid
            back = period - 1 - phase                        # how far behind the last entity the same phase stands
            C[:, 6] = ys[n - period + phase] + rise * back - last
            profile = tail.mean(axis=0) + rise * (period - 1 - np.arange(period))
            C[:, 7] = profile[phase] - profile[period - 1]
        scale = float(np.abs(ys[-12:]).mean()) if ys.min() > 0.0 else float(ys.std())
        return np.full(h, last), C, max(scale, TINY), None

    def _parts_plain(self, X, y, Q, full):
        m, h, a = len(y), len(Q), X.shape[1]
        K = int(self.v["predict.K"])
        mean, sd = X.mean(axis=0), X.std(axis=0)
        sd = np.where(sd > TINY, sd, 1.0)
        A, B = (X - mean) / sd, (Q - mean) / sd
        d2 = (B * B).sum(axis=1)[:, None] + (A * A).sum(axis=1)[None, :] - 2.0 * (B @ A.T)
        top = min(max(8, K), m)
        if top < m:                                          # the nearest ones only, then those in order
            near = np.argpartition(d2, top - 1, axis=1)[:, :top]
            near = np.take_along_axis(near, np.argsort(np.take_along_axis(d2, near, axis=1), axis=1, kind="stable"), axis=1)
        else:
            near = np.argsort(d2, axis=1, kind="stable")
        anchor = y[near[:, 0]]
        C = np.zeros((h, 6))
        C[:, 0] = y[near[:, :3]].mean(axis=1) - anchor
        C[:, 1] = y[near[:, :8]].mean(axis=1) - anchor
        centre = float(y.mean())
        C[:, 4] = centre - anchor
        if a > 0:
            G, b = A.T @ A, A.T @ (y - centre)
            for j, lam in enumerate((0.01, 1.0)):
                beta = np.linalg.solve(G + (lam * m + TINY) * np.eye(a), b)
                fitted = B @ beta + centre
                C[:, 2 + j] = fitted - anchor
                if j == 0:
                    rest = y - (A @ beta + centre)
                    C[:, 5] = fitted + rest[near[:, :5]].mean(axis=1) - anchor
        else:
            C[:, 2] = C[:, 3] = C[:, 5] = centre - anchor
        spread = float(y.std())
        scale = float(np.abs(y).mean()) if y.min() > 0.0 else spread
        F = None
        if full:                                             # as the incumbent describes a query, from the same neighbours
            spread = spread if spread > TINY else 1.0
            k = min(K, m)
            ys = (y - centre) / spread
            F = np.zeros((h, 2 * K))
            F[:, :k] = ys[near[:, :k]]
            F[:, K:K + k] = np.sqrt(np.maximum(np.take_along_axis(d2, near[:, :k], axis=1), 0.0))
            if self.v["predict.diff"]:
                F[:, :K] -= F[:, :1].copy()
            cols = [F] + ([B] if self.v["predict.attrs"] and a > 0 else []) + [np.ones((h, 1))]
            F = np.column_stack(cols)
        return anchor, C, max(scale, TINY), F

    def _acquire_predict(self, problems, rng):
        v = self.v
        report = {"form": "predict", "fit": 0, "held_back": 0, "failed": None, "iterations": 1}
        lam_a = 10.0 ** float(v["predict.ridge"])
        grid = (0.01, 0.1, 1.0)
        rows = []                                            # per problem: what each model needs
        try:
            for P in problems:
                P.meter.charge(P.construction_units())
                anchor, C, size, F = self._parts(P, P.ctx_x, P.ctx_y, P.qry_x, True)
                truth = P.qry_y
                sc = float(P.ctx_y.std())
                sc = sc if sc > TINY else 1.0
                row = {"C": C, "anchor": anchor, "truth": truth, "size": size, "sc": sc, "F": None,
                       "naive": float(np.mean(np.abs(anchor - truth))) / size}
                XB, tB = C / size, (truth - anchor) / size
                if P.ordered:
                    m, h = len(P.ctx_y), max(1, len(truth))
                    order = np.argsort(P.ctx_x[:, 0], kind="stable")
                    for back in (1, 2):                      # further pairs: the last observed entities, hidden
                        if m - back * h >= max(2 * h, 10):
                            keep, hide = order[:m - back * h], order[m - back * h:m - (back - 1) * h]
                            a2, C2, s2, _ = self._parts(P, P.ctx_x[keep], P.ctx_y[keep], P.ctx_x[hide])
                            XB, tB = np.vstack([XB, C2 / s2]), np.concatenate([tB, (P.ctx_y[hide] - a2) / s2])
                    if P.ctx_x.shape[1] > 1:                 # attributes beside the position: the incumbent's fit can use them
                        pairs = self._pairs(P, rng)
                        row["F"], row["t"], row["anc"] = pairs[0]
                        XA = np.vstack([f for f, _, _ in pairs])
                        tA = np.concatenate([(tt - aa) if v["predict.diff"] else tt for _, tt, aa in pairs])
                        row["GA"], row["rA"] = XA.T @ XA, XA.T @ tA
                else:
                    centre = float(P.ctx_y.mean())
                    row["F"], row["t"], row["anc"] = F, (truth - centre) / sc, (anchor - centre) / sc
                    tA = row["t"] - row["anc"] if v["predict.diff"] else row["t"]
                    row["GA"], row["rA"] = F.T @ F, F.T @ tA
                row["GB"], row["rB"] = XB.T @ XB, XB.T @ tB
                rows.append(row)
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended before every training problem was read"
        n = len(rows)
        report["fit"] = n
        if n == 0:
            report["learned"] = False
            return None, report
        with_a = all(r["F"] is not None for r in rows) and len({r["GA"].shape for r in rows}) == 1
        GB, rB = sum(r["GB"] for r in rows), sum(r["rB"] for r in rows)
        eye_b = np.eye(GB.shape[0])
        if with_a:
            GA, rA = sum(r["GA"] for r in rows), sum(r["rA"] for r in rows)
            eye_a = np.eye(GA.shape[0])

        def solve_b(G, r):
            pen = float(np.trace(G)) / len(G)
            return np.column_stack([np.linalg.solve(G + (lam * pen + TINY) * eye_b, r) for lam in grid])

        folds = min(4, n)
        fold = rng.permutation(n) % folds
        errors = np.full((1 + len(grid), n), np.inf)         # the incumbent's fit, then the second model per penalty
        for f in range(folds):
            inside = [i for i in range(n) if fold[i] == f]
            Gb, rb = GB.copy(), rB.copy()
            if folds > 1:
                for i in inside:
                    Gb -= rows[i]["GB"]
                    rb -= rows[i]["rB"]
            coefs_b = solve_b(Gb, rb)
            if with_a:
                Ga, ra = GA.copy(), rA.copy()
                if folds > 1:
                    for i in inside:
                        Ga -= rows[i]["GA"]
                        ra -= rows[i]["rA"]
                coef_a = np.linalg.solve(Ga + lam_a * eye_a, ra)
            for i in inside:
                r = rows[i]
                out = r["anchor"][:, None] + r["C"] @ coefs_b
                errors[1:, i] = np.abs(out - r["truth"][:, None]).mean(axis=0) / r["size"]
                if with_a:
                    out = r["F"] @ coef_a + (r["anc"] if v["predict.diff"] else 0.0)
                    errors[0, i] = float(np.mean(np.abs(out - r["t"]))) * r["sc"] / r["size"]
        naive = float(np.mean([r["naive"] for r in rows]))
        mean = errors.mean(axis=1)
        mean = np.where(np.isfinite(mean), mean, np.inf)
        j = int(np.argmin(mean))
        margin = 1.0 if folds > 1 else 0.9
        report["held_back"] = n if folds > 1 else 0
        report["held_back_start"], report["held_back_learned"] = naive, float(mean[j])
        report["candidates"] = [float(x) if np.isfinite(x) else None for x in mean]
        if not mean[j] < margin * naive:
            report["failed"] = "model: no fitted predictor beat the nearest observed value on left-out problems"
            report["learned"] = False
            return {"kind": "predict", "coef": None, "learned": False}, report
        report["learned"] = True
        if j == 0:
            coef = np.linalg.solve(GA + lam_a * eye_a, rA)
            return {"kind": "predict", "coef": [float(x) for x in coef], "learned": True, "model": "fit"}, report
        coef = solve_b(GB, rB)[:, j - 1]
        return {"kind": "predict", "coef": [float(x) for x in coef], "learned": True, "model": "parts"}, report

    def _apply_predict(self, capability, P):
        if not capability or capability.get("coef") is None:
            return super()._apply_predict(None, P)
        if capability.get("model") != "parts":
            return super()._apply_predict(capability, P)
        anchor, C, _, _ = self._parts(P, P.ctx_x, P.ctx_y, P.qry_x)
        coef = np.asarray(capability["coef"], dtype=float)
        if len(coef) != C.shape[1]:
            return super()._apply_predict(None, P)
        out = anchor + C @ coef
        if P.ctx_y.min() > 0.0:
            out = np.maximum(out, 0.5 * float(P.ctx_y.min()))    # targets that were all positive stay positive
        if not np.all(np.isfinite(out)):
            return super()._apply_predict(None, P)
        return np.asarray(out, dtype=float)
