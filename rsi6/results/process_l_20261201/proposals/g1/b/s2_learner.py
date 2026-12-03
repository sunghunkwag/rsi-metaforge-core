"""A learner that acquires more from the training instances than the incumbent it extends.

Untrained behaviour (``apply`` with no capability) is the incumbent's code, unchanged: every
difference is in what ``acquire`` extracts from the training instances and in how ``apply`` uses it.

Assignment form
  * ``build``: the incumbent's construction (same descriptors, same scaling, same choices) computed
    on one work array a step, which costs far less CPU a step; CPU, not units, is what bounds the
    number of constructions when the order of the variables is free;
  * descriptors of a variable that the incumbent lacks: what its row in an array by variable and
    option says (mean, least, most) and how many options it may take; where variables have
    descriptors of their own, one variable is examined a step instead of several;
  * the search for weights uses every training instance and ends in a grid: finalists, and draws
    around the best of them, each constructed on all training instances. From the grid come
    (a) the policy with the best mean relative cost, accepted against the starting policy by the
    size of the effect over all instances, (b) further policies that are best where the first is
    weak, in the order in which they add most (a portfolio), and (c) whether draws around a good
    policy pay, and with what spread;
  * with a capability, ``apply`` constructs with the first policy, then with further ones and
    with draws while a share of the budget lasts, keeps the best answer and hands it to the
    incumbent's edits. If nothing beat the start in training, it answers as the incumbent does.

Prediction form
  * a family of predictors fitted on the observed part of one instance alone (ordered: level,
    damped trend, a period found in the instance, values between observed positions; not ordered:
    nearest entities, linear fits on the attributes and their products, both together); what is
    acquired is which members of the family answer the training queries best, alone or averaged.
    The incumbent's own fit across instances stays a candidate, compared out of sample.

Nothing here reads a name or a constant of a benchmark family: every branch is on what a view
exposes (ordered or not, capacities, which arrays exist) or on what was measured in training.
"""
from __future__ import annotations

import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner.learner import Context, Layout, _finish_arbitrarily, _key
from rsi6.learner.learner import Learner as Incumbent

TINY = 1e-12


# ------------------------------------------------------------------------------------------------
# the assignment form: a lean construction
# ------------------------------------------------------------------------------------------------
class Plan:
    """What one problem needs for the lean construction: the incumbent's layout and, for every
    descriptor that is scaled over the allowed options, its row in a work array."""

    def __init__(self, P, version: dict, wide: bool = True):
        lay = Layout(P, version)
        self.lay = lay
        self.lean = version["feat.scale"] == "minmax" and not lay.templates
        at = {name: i for i, name in enumerate(lay.opt_names)}
        rows = []
        self.soft_cols, self.hard_cols = np.flatnonzero(lay.soft), np.flatnonzero(lay.hard)
        self.r_soft = self.r_group = self.r_usage = self.r_last = self.r_rem = self.r_vo = self.r_occ = self.r_sum = -1
        if lay.any_soft:
            self.r_soft = len(rows)
            rows.append(at["dsoft"])
        if lay.per_group:
            self.r_group = len(rows)
            rows += [at[f"d[{g}]"] for g in range(P.n_groups)]
        if lay.usage:
            self.r_usage = len(rows)
            rows.append(at["usage"])
        if lay.last:
            self.r_last = len(rows)
            rows += [at[f"last[{r}]"] for r in range(len(P.opt_opt))]
        if lay.rem:
            self.r_rem = len(rows)
            rows += [at[f"rem[{r}]"] for r in range(len(P.opt_opt))]
        if lay.var_opt:
            self.r_vo = len(rows)
            rows += [at[f"vo[{r}]"] for r in range(len(P.var_opt))]
        if lay.occ:
            self.r_occ = len(rows)
            for r in range(len(P.occ_attr)):
                rows += [at[f"next[{r}]"], at[f"left[{r}]"]]
        if lay.optsum:
            self.r_sum = len(rows)
            rows += [at[f"optsum[{c}]"] for c in range(P.var_attr.shape[1])]
        self.rows = np.array(rows, dtype=np.int64)
        self.i_viol, self.i_dhard = at.get("viol", -1), at.get("dhard", -1)
        self.i_oa = np.array([at[f"oa[{c}]"] for c in range(P.opt_attr.shape[1])], dtype=np.int64) if lay.opt_attr else None
        v1 = {name: i for i, name in enumerate(lay.var1_names)}
        self.i_va = np.array([v1[f"va[{c}]"] for c in range(P.var_attr.shape[1])], dtype=np.int64) \
            if lay.static_va is not None else None
        self.i_vv = [(v1[f"vv_done[{r}]"], v1[f"vv_open[{r}]"]) for r in range(len(P.var_var))] if lay.free else []
        self.opts = np.arange(P.n_opts)
        self.steps = np.arange(P.n_vars)
        # further descriptors of a variable, fixed over a construction, which the incumbent does not have: what the
        # row of the variable in an array by variable and option says (its mean, its least, its largest value over
        # the options the variable may take), and how many options it may take at all
        more, names = [], []
        if lay.free and wide:
            may = P.domain
            for r, C in enumerate(P.var_opt):
                if may is None:
                    cols = (C.mean(axis=1), C.min(axis=1), C.max(axis=1))
                else:
                    count = np.maximum(may.sum(axis=1), 1)
                    cols = (np.where(may, C, 0.0).sum(axis=1) / count, np.where(may, C, np.inf).min(axis=1),
                            np.where(may, C, -np.inf).max(axis=1))
                for label, col in zip(("mean", "least", "most"), cols):
                    more.append(_column(col))
                    names.append(f"var1:row_{label}[{r}]")
            if may is not None:
                more.append(_column(may.sum(axis=1).astype(float)))
                names.append("var1:choices")
        self.more = np.column_stack(more) if more else None
        self.more_names = names
        self.size = lay.size + len(names)
        self.names = lay.names + names

    def vector(self, weights: dict) -> np.ndarray:
        """Weights by descriptor name, as a parameter vector (unknown names are ignored)."""
        return np.concatenate([self.lay.vector(weights), [float(weights.get(name, 0.0)) for name in self.more_names]])

    def weights(self, theta: np.ndarray) -> dict:
        out = self.lay.weights(theta[:self.lay.size])
        out.update({name: float(x) for name, x in zip(self.more_names, theta[self.lay.size:])})
        return out

    def prior(self, version: dict) -> np.ndarray:
        return np.concatenate([self.lay.prior(version), np.zeros(len(self.more_names))])


def _column(x: np.ndarray) -> np.ndarray:
    """A column scaled to [0, 1] over all its entries; zeros if it is constant or not finite."""
    x = np.asarray(x, dtype=float)
    if not np.all(np.isfinite(x)):
        return np.zeros(len(x))
    lo = x.min()
    span = x.max() - lo
    return (x - lo) / span if span >= TINY else np.zeros(len(x))


def _unit(x: np.ndarray):
    """A vector scaled to [0, 1]; zero if it is constant."""
    lo = x.min()
    span = x.max() - lo
    if not span >= TINY or not math.isfinite(span):
        return 0.0
    return (x - lo) / span


def _second(D: np.ndarray, allowed: np.ndarray, everything: bool, plan: Plan, weights: np.ndarray) -> np.ndarray:
    """The weighted second-stage descriptors of the shortlisted variables (the incumbent's: how many options stay
    free of a hard violation, the best combined change, the gap to the second best), each scaled over the shortlist."""
    soft_cols, hard_cols = plan.soft_cols, plan.hard_cols
    k, n_opts = D.shape[0], D.shape[1]
    out = np.zeros(k)
    hard = soft = None
    if len(hard_cols):
        hard = D[:, :, hard_cols[0]] if len(hard_cols) == 1 else D[:, :, hard_cols].sum(axis=2)
        if weights[0] != 0.0:
            free = hard <= TINY
            out = out + weights[0] * _unit((free if everything else free & allowed).sum(axis=1).astype(float))
    if len(soft_cols):
        soft = D[:, :, soft_cols[0]] if len(soft_cols) == 1 else D[:, :, soft_cols].sum(axis=2)
    if weights[1] == 0.0 and weights[2] == 0.0:
        return out
    scale = 1.0
    if soft is not None and (everything or allowed.any()):
        scale = float(np.abs(soft if everything else soft[:, allowed]).max()) + 1.0
    if hard is None:
        combined = soft if soft is not None else np.zeros((k, n_opts))
    else:
        combined = hard * (4.0 * scale) if soft is None else hard * (4.0 * scale) + soft
    if not everything:
        combined = np.where(allowed, combined, np.inf)
    if n_opts > 1:
        part = np.partition(combined, 1, axis=1)
        best, second = part[:, 0], part[:, 1]
    else:
        best = second = combined[:, 0]
    if weights[1] != 0.0:
        out = out + weights[1] * _unit(best)
    if weights[2] != 0.0:
        out = out + weights[2] * _unit(np.where(np.isfinite(second), second - best, 0.0))
    return out


def build(P, plan: Plan, theta: np.ndarray, rng, shortlist: int, hold=None):
    """One construction under the policy ``theta``: the choices of the incumbent's ``construct``
    (same descriptors, same scaling, same random tie-breaks), computed on one work array per step.
    Returns ``(totals, answer)``; raises ``BudgetExhausted`` when the meter runs out, and ``hold``
    (a list) then holds the unfinished state."""
    lay = plan.lay
    n_vars, n_opts = P.n_vars, P.n_opts
    t_opt = theta[:lay.n_opt]
    w_rows = t_opt[plan.rows]
    w_viol = float(t_opt[plan.i_viol]) if plan.i_viol >= 0 else 0.0
    w_dhard = float(t_opt[plan.i_dhard]) if plan.i_dhard >= 0 else 0.0
    fixed = lay.static_oa @ t_opt[plan.i_oa] if plan.i_oa is not None else None
    s = P.start()
    if hold is not None:
        hold.append(s)
    ctx = Context(P, lay)
    used, a = s["used"], s["a"]
    cap, dom = P.capacity, P.domain
    X = np.zeros((len(plan.rows), n_opts))
    everything = np.ones(n_opts, dtype=bool)
    soft_cols, hard_cols = plan.soft_cols, plan.hard_cols
    one_soft = int(soft_cols[0]) if len(soft_cols) == 1 else -1
    one_hard = int(hard_cols[0]) if len(hard_cols) == 1 else -1
    free = lay.free
    if free:
        t_v1 = theta[lay.n_opt:lay.n_opt + lay.n_var1]
        t_v2 = theta[lay.n_opt + lay.n_var1:lay.size]
        rank = lay.static_va @ t_v1[plan.i_va] if plan.i_va is not None else None
        extra = theta[lay.size:]
        if plan.more is not None and len(extra) == plan.more.shape[1] and extra.any():
            rank = plan.more @ extra if rank is None else rank + plan.more @ extra
        pairs = [(r, float(t_v1[i]), float(t_v1[j])) for r, (i, j) in enumerate(plan.i_vv)]
        pairs = [p for p in pairs if p[1] != 0.0 or p[2] != 0.0]
        second = lay.n_var2 > 0 and bool(np.any(t_v2 != 0.0))
    r_soft, r_group, r_usage, r_last, r_rem, r_vo, r_occ, r_sum = (plan.r_soft, plan.r_group, plan.r_usage, plan.r_last,
                                                                    plan.r_rem, plan.r_vo, plan.r_occ, plan.r_sum)
    n_groups = P.n_groups
    n_sum = P.var_attr.shape[1]
    for step in range(n_vars):
        allowed = everything if cap is None else used < cap
        if free:
            U = np.flatnonzero(a < 0)
            nu = len(U)
            if nu > 1:
                score = 1e-9 * rng.random(nu)
                if rank is not None:
                    score += rank[U]
                for r, w_done, w_open in pairs:
                    done = ctx.done[r][U]
                    if w_done != 0.0:
                        score += w_done * _unit(done)
                    if w_open != 0.0:
                        score += w_open * _unit(ctx.row[r][U] - done)
                if nu > shortlist:
                    pick = np.argpartition(-score, shortlist - 1)[:shortlist]
                    pick = pick[np.argsort(-score[pick], kind="stable")]
                else:
                    pick = np.argsort(-score, kind="stable")
                short = U[pick]
                D = P.candidates(s, short)
                i = 0
                if second and len(short) > 1:
                    i = int(np.argmax(score[pick] + _second(D, allowed, allowed is everything, plan, t_v2)))
                v, Dv = int(short[i]), D[i]
            else:
                v = int(U[0])
                Dv = P.candidates(s, U)[0]
        else:
            v = step
            Dv = P.candidates(s, plan.steps[step:step + 1])[0]
        if dom is not None:
            allowed = allowed & dom[v]
        if r_soft >= 0:
            X[r_soft] = Dv[:, one_soft] if one_soft >= 0 else Dv[:, soft_cols].sum(axis=1)
        if r_group >= 0:
            X[r_group:r_group + n_groups] = Dv.T
        if r_usage >= 0:
            X[r_usage] = used
        if r_last >= 0 and ctx.prev >= 0:
            for r, R in enumerate(P.opt_opt):
                X[r_last + r] = R[ctx.prev]
        if r_rem >= 0:
            for r in range(len(P.opt_opt)):
                X[r_rem + r] = ctx.rem_sum[r] / max(ctx.rem_count, 1.0)
        if r_vo >= 0:
            for r, C in enumerate(P.var_opt):
                X[r_vo + r] = C[v]
        if r_occ >= 0:
            for r, A in enumerate(P.occ_attr):
                width = A.shape[1]
                X[r_occ + 2 * r] = np.where(used < width, A[plan.opts, np.minimum(used, width - 1)], 0.0)
                X[r_occ + 2 * r + 1] = ctx.left[r]
        if r_sum >= 0:
            X[r_sum:r_sum + n_sum] = ctx.optsum.T
        if allowed is everything:
            lo, hi = X.min(axis=1), X.max(axis=1)
        else:
            Xa = X[:, allowed]
            if Xa.shape[1] == 0:
                lo = hi = np.zeros(len(X))
            else:
                lo, hi = Xa.min(axis=1), Xa.max(axis=1)
        span = hi - lo
        good = (span >= TINY) & np.isfinite(span)
        value = (w_rows * good / np.where(good, span, 1.0)) @ (X - lo[:, None]) if len(X) else np.zeros(n_opts)
        if w_viol != 0.0 or w_dhard != 0.0:
            amount = Dv[:, one_hard] if one_hard >= 0 else Dv[:, hard_cols].sum(axis=1)
            if w_viol != 0.0:
                value = value + w_viol * (amount > TINY)
            if w_dhard != 0.0:
                top = amount[allowed].max() if allowed.any() else 0.0
                if top > TINY:
                    value = value + (w_dhard / top) * amount
        if fixed is not None:
            value = value + fixed
        value = np.where(allowed, value + 1e-9 * rng.random(n_opts), -np.inf)
        o = int(np.argmax(value))
        P.assign(s, v, o)
        ctx.update(P, lay, s, v, o)
    return P.totals(s), a.copy()


def _relative(keys: np.ndarray) -> np.ndarray:
    """Costs of policies (rows) on problems (columns) on one scale: the soft total over its size
    on that problem, and one whole unit more, at least, for an answer that breaks a hard group."""
    hard, soft = keys[:, :, 0], keys[:, :, 1]
    scale = np.maximum(np.maximum(np.abs(soft[0]), np.abs(soft).mean(axis=0)), 1e-9)
    worst = np.maximum(hard.max(axis=0), TINY)
    return soft / scale + np.where(hard > TINY, 1.0 + hard / worst, 0.0)


# ------------------------------------------------------------------------------------------------
# the prediction form: predictors fitted on one instance
# ------------------------------------------------------------------------------------------------
def _period(y: np.ndarray):
    """The lag at which the changes of an evenly spaced series repeat most, and how strongly."""
    m = len(y)
    if m < 8:
        return 0, 0.0
    dx = np.diff(y)
    dx = dx - dx.mean()
    top = min((m - 2) // 2, 400)
    if top < 2:
        return 0, 0.0
    size = 1
    while size < 2 * len(dx):
        size *= 2
    spec = np.fft.rfft(dx, size)
    acf = np.fft.irfft(spec * np.conj(spec))[:top + 1]
    if not acf[0] > TINY:
        return 0, 0.0
    acf = acf / acf[0]
    best = int(np.argmax(acf[2:])) + 2
    near = np.flatnonzero(acf[2:best + 1] >= 0.9 * acf[best])
    p = int(near[0]) + 2 if len(near) else best
    return p, float(acf[p])


class Series:
    """One ordered instance, taken apart once: positions, level, changes, and a repeating pattern
    if its changes show one."""

    def __init__(self, ctx_x, ctx_y, qry_x):
        pos = ctx_x[:, 0]
        order = np.argsort(pos, kind="stable")
        self.pos, self.y = pos[order], ctx_y[order]
        gaps = np.diff(self.pos)
        self.gap = float(np.median(gaps)) if len(gaps) and np.median(gaps) > TINY else 1.0
        self.q = qry_x[:, 0]
        self.ahead = (self.q - self.pos[-1]) / self.gap
        self.m = len(self.y)
        self.p, self.strength = _period(self.y)
        self._season, self._level, self._reach, self._index = {}, {}, {}, {}
        self.inside, self.some_inside = None, False

    def season(self, mode: str):
        """``(indices, adjusted series)`` of the repeating pattern, or ``None`` if there is none to use."""
        if mode in self._season:
            return self._season[mode]
        out = None
        p, y, m = self.p, self.y, self.m
        if p >= 2 and self.strength >= 0.3 and m >= 2 * p + 2 and (mode == "add" or y.min() > TINY):
            kernel = np.ones(p + 1) if p % 2 == 0 else np.ones(p)
            if p % 2 == 0:
                kernel[0] = kernel[-1] = 0.5
            half = len(kernel) // 2
            centre = np.convolve(y, kernel / p, mode="valid")
            part = y[half:m - half]
            dev = part - centre if mode == "add" else part / centre
            phase = (np.arange(half, m - half)) % p
            count = np.bincount(phase, minlength=p)
            if count.min() > 0:
                index = np.bincount(phase, weights=dev, minlength=p) / count
                index = index - index.mean() if mode == "add" else index / max(index.mean(), TINY)
                full = index[np.arange(m) % p]
                out = (index, y - full if mode == "add" else y / np.maximum(full, TINY))
        self._season[mode] = out
        return out

    def predict(self, method: dict) -> np.ndarray:
        y, m = self.y, self.m
        mode = method.get("season", "none")
        parts = self.season(mode) if mode != "none" else None
        if parts is None:
            mode = "none"
        z = parts[1] if parts is not None else y
        alpha = float(method.get("level", 1.0))
        key = (mode, alpha)
        if key not in self._level:
            if alpha >= 1.0 or m < 3:
                self._level[key] = float(z[-1])
            else:
                k = min(m, int(math.ceil(-12.0 / math.log(1.0 - alpha))))
                w = alpha * (1.0 - alpha) ** np.arange(k)
                self._level[key] = float(w @ z[::-1][:k] / w.sum())
        out = self._level[key]
        trend = method.get("trend", "none")
        if trend != "none" and m >= 3:
            span = m - 1 if trend == "all" else min(m - 1, int(method.get("window", 8)))
            damp = float(method.get("damp", 1.0))
            if damp not in self._reach:
                ahead = np.maximum(self.ahead, 0.0)
                self._reach[damp] = ahead if damp >= 1.0 else damp * (1.0 - damp ** ahead) / (1.0 - damp)
            out = out + (float(z[-1] - z[-1 - span]) / span) * self._reach[damp]
        else:
            out = np.full(len(self.q), out)
        if parts is not None:
            if mode not in self._index:
                self._index[mode] = parts[0][(m - 1 + np.maximum(np.rint(self.ahead).astype(np.int64), 0)) % self.p]
            out = out + self._index[mode] if mode == "add" else out * self._index[mode]
        if self.inside is None:
            self.inside = self.ahead <= 0.0
            self.some_inside = bool(self.inside.any())
        if self.some_inside:
            if method.get("inside", "last") == "between":
                out = np.where(self.inside, np.interp(self.q, self.pos, y), out)
            else:
                out = np.where(self.inside, y[-1], out)
        return out


class Cloud:
    """One instance without an order, taken apart once: scaled attributes, distances from every
    query to every observed entity, and linear fits of the targets on the attributes."""

    def __init__(self, ctx_x, ctx_y, qry_x):
        self.y = ctx_y
        mean, sd = ctx_x.mean(axis=0), ctx_x.std(axis=0)
        sd = np.where(sd > TINY, sd, 1.0)
        self.a, self.b = (ctx_x - mean) / sd, (qry_x - mean) / sd
        self._order, self._fit = {}, {}
        self.m, self.h = len(ctx_y), len(qry_x)

    def order(self, lens: bool = False):
        """The nearest observed entities of every query and their distances. With ``lens`` an attribute counts
        in the distance by the size of its coefficient in a linear fit of the targets."""
        if lens not in self._order:
            a, b = self.a, self.b
            if lens and a.shape[1] > 1:
                weight = np.abs(self.linear(0.1)[2])
                if weight.max() > TINY:
                    weight = np.maximum(weight / weight.max(), 0.05)
                    a, b = a * weight, b * weight
            aa, bb = (a ** 2).sum(axis=1), (b ** 2).sum(axis=1)
            dist = np.sqrt(np.maximum(bb[:, None] + aa[None, :] - 2.0 * b @ a.T, 0.0))
            k = min(self.m, 32)
            near = np.argpartition(dist, k - 1, axis=1)[:, :k] if k < self.m else np.tile(np.arange(self.m), (self.h, 1))
            d = np.take_along_axis(dist, near, axis=1)
            rank = np.argsort(d, axis=1, kind="stable")
            self._order[lens] = (np.take_along_axis(near, rank, axis=1), np.take_along_axis(d, rank, axis=1))
        return self._order[lens]

    def linear(self, ridge: float, square: bool = False):
        """``(fit at the queries, residuals of the observed, coefficients)`` of a ridge fit on the scaled
        attributes, or with ``square`` on the attributes and their products two by two."""
        key = (float(ridge), bool(square))
        if key not in self._fit:
            A, B = self.a, self.b
            if square and 0 < A.shape[1] <= 8:
                i, j = np.triu_indices(A.shape[1])
                wide = A[:, i] * A[:, j]
                mean, sd = wide.mean(axis=0), wide.std(axis=0)
                sd = np.where(sd > TINY, sd, 1.0)
                A, B = np.hstack([A, (wide - mean) / sd]), np.hstack([B, (B[:, i] * B[:, j] - mean) / sd])
            centre = float(self.y.mean())
            G = A.T @ A + key[0] * self.m * np.eye(A.shape[1])
            coef = np.linalg.solve(G, A.T @ (self.y - centre))
            self._fit[key] = (centre + B @ coef, self.y - centre - A @ coef, coef)
        return self._fit[key]

    def predict(self, method: dict) -> np.ndarray:
        k = int(min(max(int(method.get("k", 1)), 0), self.m))
        ridge = method.get("ridge")
        out = np.zeros(self.h)
        target = self.y
        if ridge is not None:
            out, target, _ = self.linear(float(ridge), bool(method.get("square", 0)))
        if k > 0:
            near, dist = self.order(bool(method.get("lens", 0)))
            near, dist = near[:, :k], dist[:, :k]
            if method.get("weigh", 0):
                w = 1.0 / (dist + 1e-6 * (dist.mean() + TINY) + TINY)
                out = out + (w * target[near]).sum(axis=1) / w.sum(axis=1)
            elif method.get("middle", 0):
                out = out + np.median(target[near], axis=1)
            else:
                out = out + target[near].mean(axis=1)
        elif ridge is None:
            out = out + float(self.y.mean())
        return out


def _series_family() -> list:
    out = []
    for season in ("none", "add", "mul"):
        for level in (1.0, 0.4):
            out.append({"season": season, "level": level, "trend": "none"})
            for trend in ("all", "recent"):
                for damp in (1.0, 0.85):
                    out.append({"season": season, "level": level, "trend": trend, "damp": damp})
    return out


def _cloud_family() -> list:
    out = [{"k": 1}]
    for k in (3, 5, 10, 20):
        out.append({"k": k})
        out.append({"k": k, "weigh": 1})
    for k in (3, 5, 9, 15):
        out.append({"k": k, "middle": 1})
    out.append({"k": 0})
    for ridge in (0.001, 0.1, 1.0):
        out.append({"k": 0, "ridge": ridge})
        for k in (3, 10):
            out.append({"k": k, "ridge": ridge, "weigh": 1})
    for k in (5, 10):
        out.append({"k": k, "weigh": 1, "lens": 1})
        out.append({"k": k, "ridge": 0.1, "weigh": 1, "lens": 1})
    for ridge in (0.1, 1.0):
        out.append({"k": 0, "ridge": ridge, "square": 1})
        out.append({"k": 5, "ridge": ridge, "square": 1, "weigh": 1})
    return out


# ------------------------------------------------------------------------------------------------
# the learner
# ------------------------------------------------------------------------------------------------
class Learner(Incumbent):
    SHARE = 0.6            # of the budget left after the first construction, open to further ones
    MOST = 8               # constructions for one answer at most: constructions are what costs CPU when answering
    FINAL = 0.3            # of the training budget, kept for the grid of finalists
    EFFECT = 1.0           # standard errors by which a choice must beat what it replaces
    ROWS = True            # descriptors of a variable from its rows in the arrays by variable and option
    SHORT = 0              # variables examined a step when the order is free: 0 by the rule in _acquire_assign, else 1 or 2
    DRAW = 0.002           # the relative gain of the best of the training draws from which draws are made when answering
    PACE = (1.2, 0.06, 0.15, 1.15, 2.0, 1.35)  # steps of constructions while acquiring, against the incumbent's: base,
                                               # per scaled descriptor, less per array by variable and variable, least,
                                               # most, and a factor where one variable is examined a step

    # ---- the assignment form: acquiring ---------------------------------------------------------
    def _allowance(self, problems, units: float, pace: float) -> float:
        """How many constructions of mean length this learner allows itself while acquiring: ``pace`` times the
        number the incumbent would make with these units. CPU is counted beside the units and cannot be read
        here, and it goes with the steps of constructions, so the steps are what is bounded."""
        v, n = self.v, len(problems)
        first = float(np.mean([self._cost(P, int(v["shortlist"])) for P in problems]))
        n_check = min(max(1, int(round(v["assess.holdback"] * n))), n - 1) if n > 1 else 0
        pop, batch = int(v["model.pop"]), min(int(v["model.batch"]), max(n - n_check, 1))
        rounds = max(0.0, math.floor((units - 3.0 * n_check * first) / (pop * batch * first)))
        return pace * max(rounds * pop * batch + 2 * n_check, 1.0)

    def _grid(self, problems, plans, thetas, rng, shortlist):
        keys = np.zeros((len(thetas), len(problems), 2))
        for c, theta in enumerate(thetas):
            for i, (P, plan) in enumerate(zip(problems, plans)):
                totals, _ = build(P, plan, theta, rng, shortlist)
                keys[c, i] = _key(totals, P)
        return keys

    def _acquire_assign(self, problems, rng, memory):
        try:
            return self._acquire_grid(problems, rng, memory)
        except BudgetExhausted:
            # every metered call in there is guarded; should one slip through, the start is what was acquired
            lay = Layout(problems[0], self.v)
            return ({"kind": "assign", "weights": lay.weights(lay.prior(self.v)), "learned": False},
                    {"form": "assign", "learned": False, "iterations": 0, "failed": "decide: the budget ended unguarded"})
        except (ValueError, IndexError, KeyError, ArithmeticError, np.linalg.LinAlgError):
            # something this learner did not foresee in the problems: acquire as the incumbent does, with what
            # is left of the budget
            return super()._acquire_assign(problems, rng, memory)

    def _acquire_grid(self, problems, rng, memory):
        v = self.v
        plans = [Plan(P, v, self.ROWS) for P in problems]
        lay0 = plans[0].lay
        d, n = plans[0].size, len(problems)
        if d == 0 or not all(plan.lean for plan in plans) or any(plan.names != plans[0].names for plan in plans):
            return super()._acquire_assign(problems, rng, memory)
        meter = problems[0].meter
        # how many variables a step examines when the order is free: one where the variables have descriptors of
        # their own to rank them by, two where only the second-stage descriptors (which need the exact changes of
        # the examined variables) can tell them apart
        shortlist = 1
        if lay0.free and (self.SHORT >= 2 or (self.SHORT == 0 and plans[0].size == lay0.n_opt + lay0.n_var2)):
            shortlist = min(int(v["shortlist"]), max(self.SHORT, 2))
        start = plans[0].prior(v)
        recalled = self._recall(problems[0], memory) if (v["transfer.on"] and memory.get("entries")) else None
        if recalled is not None:
            start = (1.0 - v["transfer.blend"]) * start + v["transfer.blend"] * plans[0].vector(recalled)
        cost = np.array([self._cost(P, shortlist) for P in problems])
        whole = float(cost.sum())
        opened = meter.left()
        # a step of the lean construction costs less CPU than the incumbent's, the more so the more descriptors
        # are scaled at every step: that is the room for more steps than the incumbent makes
        tables = len(problems[0].var_var) if lay0.free else 0
        pace = float(min(max(self.PACE[0] + self.PACE[1] * len(plans[0].rows) - self.PACE[2] * tables, self.PACE[3]), self.PACE[4]))
        if lay0.free and shortlist == 1:
            pace *= self.PACE[5]                                    # no second stage, one row of exact changes a step
        budget = min(opened, self._allowance(problems, opened, pace) * float(cost.mean()))
        left = lambda: budget - (opened - meter.left())             # what this learner still allows itself
        report = {"form": "assign", "descriptors": plans[0].names, "fit": n, "held_back": 0, "iterations": 0, "constructions": 0,
                  "transferred": recalled is not None, "failed": None, "shortlist": shortlist}
        capability = {"kind": "assign", "weights": plans[0].weights(start), "learned": False}
        n_final = int(min(10, max(3, self.FINAL * budget / whole)))
        if n_final * whole > 0.45 * budget:
            n_final = int(0.45 * budget / whole)
        if n_final < 2:
            report["failed"] = "decide: the budget does not allow two policies on every training problem"
            report["learned"] = False
            return capability, report
        reserve = n_final * whole
        pop, batch = int(v["model.pop"]), min(int(v["model.batch"]), n)
        n_elite = max(2, int(round(v["model.elite"] * pop)))
        if (budget - reserve) / (pop * batch * cost.mean()) < 6.0:
            batch = 1                                               # few rounds: one problem a round, twice the rounds
        planned = max(1, int((budget - reserve) / (pop * batch * cost.mean())))
        decay = float(min(max(0.25 ** (1.0 / planned), 0.6), 0.92))
        keep = min(1.0, 10.0 / d)                                   # the share of the weights one candidate moves
        mu, sigma = start.copy(), np.full(d, float(v["model.sigma"]))
        trail = []
        by_cost = np.argsort(cost, kind="stable")
        try:
            while True:
                chosen = rng.choice(n, size=batch, replace=False)
                if left() - reserve < pop * cost[chosen].sum():
                    chosen = by_cost[:batch]                         # the cheapest problems may still fit
                    if left() - reserve < pop * cost[chosen].sum():
                        break
                step = sigma * rng.standard_normal((pop, d))
                if keep < 1.0:
                    step = step * (rng.random((pop, d)) < keep)
                cands = mu + step
                cands[0] = mu
                keys = self._grid([problems[i] for i in chosen], [plans[i] for i in chosen], cands, rng, shortlist)
                ranked = np.argsort(-self._fitness(keys), kind="stable")
                mu = cands[ranked[:n_elite]].mean(axis=0)
                top = cands[ranked[0]] if ranked[0] != 0 else cands[ranked[1]]
                trail.append((mu.copy(), top.copy()))
                sigma = np.maximum(sigma * decay, 0.02)
                report["iterations"] += 1
                report["constructions"] += pop * len(chosen)
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside a construction"
        # the grid of finalists: the starting policy, then means and best candidates, latest first; then draws
        # around the best of them, made as the last rounds of the search made theirs
        n_final = min(n_final, int(min(left(), meter.left()) / whole))
        n_probe = min(4, n_final // 3) if n_final >= 6 else 0
        finalists = [start]
        for mean, top in reversed(trail):
            for theta in (mean, top):
                if len(finalists) < n_final - n_probe and not any(np.allclose(theta, other) for other in finalists):
                    finalists.append(theta)
        if report["iterations"] == 0 or len(finalists) < 2:
            report["failed"] = report["failed"] or "decide: the budget did not allow one round of learning"
            report["learned"] = False
            return capability, report
        centre = -1
        try:
            keys = self._grid(problems, plans, finalists, rng, shortlist)
            if n_probe:
                centre = int(np.argmin(_relative(keys).mean(axis=1)))
                step = sigma * rng.standard_normal((n_probe, d))
                if keep < 1.0:
                    step = step * (rng.random((n_probe, d)) < keep)
                probes = [finalists[centre] + row for row in step]
                keys = np.concatenate([keys, self._grid(problems, plans, probes, rng, shortlist)], axis=0)
                finalists = finalists + probes
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside the grid of finalists"
            report["learned"] = False
            return capability, report
        n_final = len(finalists)
        report["constructions"] += n_final * n
        rel = _relative(keys)
        mean = rel.mean(axis=1)
        best = int(np.argmin(mean))
        diff = rel[best] - rel[0]
        error = float(diff.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0
        learned = best != 0 and float(diff.mean()) < -self.EFFECT * error - TINY
        if not learned:
            best = 0
        report["start_cost"], report["learned_cost"] = float(mean[0]), float(mean[best])
        report["effect"], report["effect_error"] = float(diff.mean()), error
        # further policies, by how much each lowers the cost of the best answer over the problems
        members, now, adds = [best], rel[best].copy(), []
        while len(members) < min(n_final, 6):
            gain = np.maximum(now[None, :] - rel, 0.0).mean(axis=1)
            gain[members] = -1.0
            nxt = int(np.argmax(gain))
            if gain[nxt] < 5e-4:
                break
            members.append(nxt)
            adds.append(float(gain[nxt]))
            now = np.minimum(now, rel[nxt])
        report["portfolio"], report["portfolio_adds"] = len(members), adds
        # what a draw around a good policy is worth: the best of the draws against their centre, over the problems
        spread, draw = 0.0, 0.0
        if n_probe:
            best_of = float(np.maximum(rel[centre] - rel[n_final - n_probe:].min(axis=0), 0.0).mean())
            report["draws"], report["draws_gain"] = n_probe, best_of
            if best_of >= self.DRAW:
                spread, draw = float(sigma.mean()), best_of / n_probe
        report["learned"] = bool(learned or len(members) > 1 or spread > 0.0)
        if not report["learned"]:
            # nothing was found that beats the start: the capability is the start, answered as the incumbent answers
            report["failed"] = report["failed"] or "model: no policy beat the starting weights on the training problems"
            return capability, report
        capability = {"kind": "assign", "weights": plans[0].weights(finalists[best]), "learned": report["learned"],
                      "portfolio": [plans[0].weights(finalists[f]) for f in members], "adds": adds, "shortlist": shortlist,
                      "spread": spread, "keep": float(keep), "draw": draw}
        if all(P.start_answer is not None for P in problems):
            # an answer is known for every instance: is it worth building one instead?
            try:
                known = np.array([_key(P.start_totals if P.start_totals is not None else P.evaluate(P.start_answer), P)
                                  for P in problems])
                both = _relative(np.concatenate([keys[members], known[None]], axis=0))
                edge = both[-1] - both[:-1].min(axis=0)
                capability["rebuild"] = bool(edge.mean() > self.EFFECT * edge.std(ddof=1) / math.sqrt(n) + TINY) if n > 1 else False
            except BudgetExhausted:
                capability["rebuild"] = False
            report["rebuild"] = capability["rebuild"]
        return capability, report

    # ---- the assignment form: answering ----------------------------------------------------------
    def _apply_assign(self, capability, P, rng):
        if not capability or not capability.get("portfolio"):
            return super()._apply_assign(capability, P, rng)
        try:
            return self._apply_portfolio(capability, P, rng)
        except BudgetExhausted:
            # every metered call in there is guarded; should one slip through, a well-formed answer costs nothing
            return P.start_answer.copy() if P.start_answer is not None else _finish_arbitrarily(P, None)
        except (ValueError, IndexError, KeyError, ArithmeticError, np.linalg.LinAlgError):
            # something this learner did not foresee in the problem: answer as the incumbent does with the first policy
            plain = {"kind": "assign", "weights": capability.get("weights", {}), "learned": capability.get("learned", False)}
            return super()._apply_assign(plain, P, rng)

    def _apply_portfolio(self, capability, P, rng):
        v = self.v
        known = P.start_answer is not None
        if known and not capability.get("rebuild"):
            return super()._apply_assign(capability, P, rng)
        plan = Plan(P, v, self.ROWS)
        if not plan.lean:
            return super()._apply_assign(capability, P, rng)
        thetas = [plan.vector(w) for w in capability["portfolio"]]
        shortlist = int(capability.get("shortlist", v["shortlist"]))
        if not P.ordered:
            while shortlist > 1 and self._cost(P, shortlist) > P.meter.left():
                shortlist //= 2
        cost = self._cost(P, shortlist)
        best, best_key = None, None
        if known:
            best = P.start_answer.copy()
            try:
                totals = P.start_totals if P.start_totals is not None else P.evaluate(best)
            except BudgetExhausted:
                return best
            best_key = _key(totals, P)
            spare = self.SHARE * P.meter.left()
        else:
            hold = []
            try:
                totals, answer = build(P, plan, thetas[0], rng, shortlist, hold=hold)
            except BudgetExhausted:
                return _finish_arbitrarily(P, hold[0] if hold else None)
            best, best_key = answer, _key(totals, P)
            thetas = thetas[1:]
            spare = self.SHARE * P.meter.left()
        # further policies of the portfolio, then draws around the first one where training found draws worth
        # making; a policy that added less in training than a draw did gives way to the draws
        spread, draw = float(capability.get("spread", 0.0)), float(capability.get("draw", 0.0))
        adds = list(capability.get("adds", []))[-len(thetas):] if thetas else []
        if spread > 0.0 and len(adds) == len(thetas):
            thetas = [theta for theta, add in zip(thetas, adds) if add >= draw]
        centre = plan.vector(capability["portfolio"][0])
        keep = float(capability.get("keep", 1.0))
        made = 0 if known else 1
        while cost <= spare and cost <= P.meter.left() and made < self.MOST:
            made += 1
            if thetas:
                theta, thetas = thetas[0], thetas[1:]
            elif spread > 0.0:
                step = spread * rng.standard_normal(len(centre))
                theta = centre + (step * (rng.random(len(centre)) < keep) if keep < 1.0 else step)
            else:
                break
            try:
                totals, answer = build(P, plan, theta, rng, shortlist)
            except BudgetExhausted:
                return best
            spare -= cost
            key = _key(totals, P)
            if key < best_key:
                best, best_key = answer, key
        return self._improve(capability, P, rng, best, best_key)

    # ---- the prediction form -------------------------------------------------------------------
    @staticmethod
    def _parts(P, ctx_x, ctx_y, qry_x):
        return Series(ctx_x, ctx_y, qry_x) if P.ordered else Cloud(ctx_x, ctx_y, qry_x)

    @staticmethod
    def _blend(parts, methods) -> np.ndarray:
        out = parts.predict(methods[0])
        for method in methods[1:]:
            out = out + parts.predict(method)
        return out / len(methods)

    def _acquire_predict(self, problems, rng):
        try:
            return self._acquire_family(problems, rng)
        except (ValueError, IndexError, KeyError, ArithmeticError, np.linalg.LinAlgError):
            return super()._acquire_predict(problems, rng)

    def _acquire_family(self, problems, rng):
        n = len(problems)
        report = {"form": "predict", "fit": n, "held_back": 0, "failed": None, "iterations": 1}
        try:
            for P in problems:
                P.meter.charge(P.construction_units())
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended before the fit"
            return None, report
        ordered = bool(problems[0].ordered)
        family = _series_family() if ordered else _cloud_family()
        inside = ordered and any(bool(np.any(P.qry_x[:, 0] <= P.ctx_x[:, 0].max())) for P in problems)
        if inside:
            family = family + [dict(method, inside="between") for method in family]
        described = [self._describe(P, P.ctx_x, P.ctx_y, P.qry_x) for P in problems]
        # every case is one set of queries with known targets: the queries of a training instance, and, where
        # an ordered instance asks for what follows it, the same question put earlier inside its observed part
        cases, owner = [], []
        for i, P in enumerate(problems):
            scale = float(np.mean(np.abs(P.ctx_y)) + P.ctx_y.std()) + TINY
            _, centre, spread, anchor = described[i]
            cases.append((self._parts(P, P.ctx_x, P.ctx_y, P.qry_x), P.qry_y, scale, anchor * spread + centre))
            owner.append(i)
            h, m = len(P.qry_x), len(P.ctx_y)
            if ordered and not inside and h > 0:
                by = np.argsort(P.ctx_x[:, 0], kind="stable")
                for back in (1, 2):
                    cut = m - back * h
                    if cut < max(8, 2 * h):
                        break
                    seen, hidden = by[:cut], by[cut:cut + h]
                    cases.append((self._parts(P, P.ctx_x[seen], P.ctx_y[seen], P.ctx_x[hidden]), P.ctx_y[hidden], scale,
                                  np.full(h, P.ctx_y[seen[-1]])))
                    owner.append(i)
        owner = np.array(owner)
        share = 1.0 / np.bincount(owner, minlength=n)[owner]         # every instance weighs the same

        def per_instance(case_errors):
            return np.bincount(owner, weights=case_errors * share, minlength=n)

        errors = np.full((len(family), len(cases)), np.inf)
        naive = per_instance(np.array([float(np.mean(np.abs(first - truth))) / scale for _, truth, scale, first in cases]))
        for j, (part, truth, scale, _) in enumerate(cases):
            for c, method in enumerate(family):
                guess = part.predict(method)
                if np.all(np.isfinite(guess)):
                    errors[c, j] = float(np.mean(np.abs(guess - truth))) / scale
        errors = np.array([per_instance(row) for row in errors])
        mean = errors.mean(axis=1)
        order = np.argsort(mean, kind="stable")
        choices = [[family[order[0]]]]
        for size in (2, 3):
            if len(order) >= size and np.isfinite(mean[order[size - 1]]):
                choices.append([family[c] for c in order[:size]])
        rows = [errors[order[0]]]
        for methods in choices[1:]:
            rows.append(per_instance(np.array([float(np.mean(np.abs(self._blend(part, methods) - truth))) / scale
                                               for part, truth, scale, _ in cases])))
        rows = np.array(rows)
        truths = [P.qry_y for P in problems]
        scales = [cases[int(np.flatnonzero(owner == i)[0])][2] for i in range(n)]
        pick = int(np.argmin(rows.mean(axis=1)))
        chosen, chosen_error = choices[pick], rows[pick]
        # the incumbent's fit across instances, judged on instances it was not fitted on
        fitted, fitted_error = None, None
        try:
            if n >= 4 and len({F.shape[1] for F, _, _, _ in described}) == 1:
                lam = 10.0 ** float(self.v["predict.ridge"])
                targets = [(P.qry_y - centre) / spread - (anchor if self.v["predict.diff"] else 0.0)
                           for P, (F, centre, spread, anchor) in zip(problems, described)]

                def solve(index):
                    X = np.vstack([described[i][0] for i in index])
                    t = np.concatenate([targets[i] for i in index])
                    return np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ t)

                fold = rng.permutation(n) % 4
                fitted_error = np.zeros(n)
                for f in range(4):
                    coef = solve(np.flatnonzero(fold != f))
                    for i in np.flatnonzero(fold == f):
                        F, centre, spread, anchor = described[i]
                        guess = (F @ coef + (anchor if self.v["predict.diff"] else 0.0)) * spread + centre
                        fitted_error[i] = float(np.mean(np.abs(guess - truths[i]))) / scales[i]
                fitted = solve(np.arange(n))
                if not (np.all(np.isfinite(fitted)) and np.all(np.isfinite(fitted_error))):
                    fitted, fitted_error = None, None
        except (np.linalg.LinAlgError, ValueError):
            fitted, fitted_error = None, None
        report["start_error"], report["family_error"] = float(naive.mean()), float(chosen_error.mean())
        report["fitted_error"] = None if fitted_error is None else float(fitted_error.mean())
        capability = {"kind": "predict", "coef": None, "learned": False}

        def beats(error):
            diff = error - naive
            spread = float(diff.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0
            return bool(np.all(np.isfinite(error))) and float(diff.mean()) < -self.EFFECT * spread - TINY

        if fitted is not None and beats(fitted_error) and not fitted_error.mean() >= chosen_error.mean():
            capability = {"kind": "predict", "coef": fitted.tolist(), "learned": True}
        elif beats(chosen_error):
            capability = {"kind": "predict", "coef": None, "learned": True, "methods": chosen}
        else:
            report["failed"] = "model: no predictor beat the nearest observed value on the training instances"
        report["learned"] = capability["learned"]
        report["methods"] = capability.get("methods")
        return capability, report

    def _apply_predict(self, capability, P):
        methods = capability.get("methods") if capability else None
        if not methods:
            return super()._apply_predict(capability, P)
        try:
            out = self._blend(self._parts(P, P.ctx_x, P.ctx_y, P.qry_x), methods)
        except (ValueError, IndexError, KeyError, ArithmeticError, np.linalg.LinAlgError):
            return super()._apply_predict(None, P)
        if out.shape != (len(P.qry_x),) or not np.all(np.isfinite(out)):
            return super()._apply_predict(None, P)
        return np.asarray(out, dtype=float)
