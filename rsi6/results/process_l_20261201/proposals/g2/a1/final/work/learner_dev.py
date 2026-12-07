"""The learner, as a subclass of the incumbent (``g1a_s2``), with a model of the objective.

Untrained answers and the prediction form are the incumbent's (the calls go to the parent class).

Assignment form, acquiring. Before the incumbent's weight search, answers drawn at random on every
training problem are evaluated, and every cost group total is fitted, with one set of coefficients
for all training problems, as a sum of generic terms computed from the exposed arrays only
(``term_list``): pairs of variables weighted by ``var_var`` and their options' relation in an
``opt_opt`` matrix (or same option, or any pair of options where there are few), sums of
``var_opt`` and of attribute products, options in use, overloads of an option attribute, and for
ordered variables consecutive positions. Only an exact fit is kept, checked by a search on the
model whose results are evaluated for real. Where only the soft groups fit, a partial model of
them is kept. The weight search is the incumbent's (copied, ``_search_policy``), planned with the
units there were before the model, and shorter (``MODEL_STEPS``) where a full model holds.

Assignment form, answering with a model: the incumbent's constructions, the model checked on their
real totals, then an iterated descent on the model without units (reassignments, exchanges, and
turning round a stretch where only consecutive positions cost), its result evaluated for real; with
a partial model, changes that the model says lower the soft cost, evaluated for real in random
order. Without a model the incumbent's way, unchanged.

The capability is the incumbent's plus ``model`` (fitted; none to start with). ``controls``
returns the capabilities that hold nothing learned, every switch each way.
"""
from __future__ import annotations

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner import learner as base
from rsi6.learner.proposed import g1a_s2 as incumbent

TINY = 1e-12
FEW = 3                  # options up to this many: every option and every pair of options is a term of its own
MOST_PRODUCTS = 64       # attribute products of variables and options beyond this many are left out
EXACT = 1e-7             # a fit is exact when no total is missed by more than this, relative to the totals
MOST_TERMS = 8           # terms of one group total at most


def term_list(P):
    """The generic terms of one problem, ``[(name, kind, data)]``: what a group total could be a
    sum of. Every term is computed from the exposed arrays and an answer only."""
    n, m = P.n_vars, P.n_opts
    few = m <= FEW
    VA, OA = np.asarray(P.var_attr, float), np.asarray(P.opt_attr, float)
    out = []
    mats = [(f"oo{s}", np.asarray(O, float)) for s, O in enumerate(P.opt_opt) if np.shape(O) == (m, m)]
    mats += [("same", np.eye(m)), ("all", np.ones((m, m)))]
    if few:
        for x in range(m):
            for y in range(m):
                E = np.zeros((m, m))
                E[x, y] = 1.0
                mats.append((f"e{x}{y}", E))
    for r, V in enumerate(P.var_var):
        if np.shape(V) != (n, n):
            continue
        for name, O in mats:
            out.append((f"q:vv{r}:{name}", "Q", (np.asarray(V, float), O)))
    for r, W in enumerate(P.var_opt):
        if np.shape(W) == (n, m):
            out.append((f"l:vo{r}", "L", (np.asarray(W, float), None)))
    cols_v = [(f"va{c}", VA[:, c]) for c in range(VA.shape[1])] + [("one", np.ones(n))]
    cols_o = [(f"oa{k}", OA[:, k]) for k in range(OA.shape[1])] + [("one", np.ones(m))]
    if few:
        cols_o += [(f"e{o}", np.eye(m)[o]) for o in range(m)]
    if len(cols_v) * len(cols_o) <= MOST_PRODUCTS:
        for vn, vc in cols_v:
            for on, oc in cols_o:
                out.append((f"l:{vn}*{on}", "L", (vc, oc)))
    for fn, f in [("one", np.ones(m))] + [(f"oa{k}", OA[:, k]) for k in range(OA.shape[1])]:
        out.append((f"u:{fn}", "U", f))
    loads = [("one", np.ones(n), None)] + [(f"va{c}", VA[:, c], None) for c in range(VA.shape[1])] + \
            [(f"vo{r}", None, np.asarray(W, float)) for r, W in enumerate(P.var_opt) if np.shape(W) == (n, m)]
    for k in range(OA.shape[1]):
        for ln, col, W in loads:
            out.append((f"h:{ln}/oa{k}", "H", (col, W, OA[:, k])))
    if P.ordered and n >= 2:
        for s, O in enumerate(P.opt_opt):
            if np.shape(O) == (m, m):
                out.append((f"c:oo{s}", "C", np.asarray(O, float)))
                out.append((f"z:oo{s}", "Z", np.asarray(O, float)))
    return out


def term_value(kind, data, a, n, m):
    """The value of one term for a complete answer ``a``."""
    if kind == "Q":
        V, O = data
        return float((V * O[np.ix_(a, a)]).sum())
    if kind == "L":
        x, y = data
        if y is None:
            return float(x[np.arange(n), a].sum())
        return float(x @ y[a])
    if kind == "U":
        return float(data @ (np.bincount(a, minlength=m) > 0))
    if kind == "H":
        col, W, cap = data
        w = col if W is None else W[np.arange(n), a]
        load = np.bincount(a, weights=w, minlength=m)
        return float(np.maximum(load - cap, 0.0).sum())
    if kind == "C":
        return float(data[a[:-1], a[1:]].sum())
    if kind == "Z":
        return float(data[a[-1], a[0]])
    raise ValueError(kind)


def term_values(terms, a, n, m):
    return np.array([term_value(kind, data, a, n, m) for _, kind, data in terms])


def pursue(X, y, tol):
    """The fewest columns of ``X`` whose least-squares combination meets ``y`` within ``tol``
    everywhere (a greedy pursuit), as ``(columns, coefficients)``; ``None`` if there is none."""
    if np.abs(y).max(initial=0.0) <= tol:
        return [], np.zeros(0)
    norm = np.sqrt((X * X).sum(axis=0))
    usable = norm > TINY
    Xn = X / np.where(usable, norm, 1.0)
    chosen, r = [], y.copy()
    while len(chosen) < MOST_TERMS:
        score = np.abs(Xn.T @ r)
        score[~usable] = -1.0
        score[chosen] = -1.0
        top = float(score.max())
        if top <= 0.0:
            return None
        j = int(np.flatnonzero(score >= top * (1.0 - 1e-9))[0])     # among equals, the simplest (the earliest)
        chosen.append(j)
        coef = np.linalg.lstsq(X[:, chosen], y, rcond=None)[0]
        r = y - X[:, chosen] @ coef
        if np.abs(r).max() <= tol:
            return chosen, coef
    return None


def fit_groups(rows, totals, names, groups, cost):
    """Per cost group: ``{term name: coefficient}`` meeting every row exactly, or ``None``."""
    X = np.asarray(rows, float)
    Y = np.asarray(totals, float)
    out = {}
    for g in range(groups):
        if not cost[g]:
            continue
        y = Y[:, g]
        tol = EXACT * max(1.0, float(np.abs(y).max(initial=0.0)))
        found = pursue(X, y, tol)
        if found is None:
            out[g] = None
            continue
        cols, coef = found
        out[g] = {names[j]: float(c) for j, c in zip(cols, coef)}
    return out


def hinge(x, cap):
    return np.maximum(x - cap, 0.0)


class Objective:
    """A fitted model on one problem: the hard and the soft part of the cost as sums of terms,
    combined by kind, and the prediction of every cost group (to check the model against real
    totals). ``None`` from ``build`` where a term of the model does not exist on the problem."""

    def __init__(self):
        self.q, self.h, self.groups = [], [], {}

    @classmethod
    def build(cls, P, model):
        n, m = P.n_vars, P.n_opts
        if n < 2 or n > LARGEST or n * m > LARGEST * LARGEST // 3:
            return None
        terms = {name: (kind, data) for name, kind, data in term_list(P)}
        hard = np.asarray(P.hard, bool)
        cost = ~np.asarray(P.detail, bool)
        if len(model.get("groups", {})) == 0 or int(model.get("n_groups", -1)) != P.n_groups:
            return None
        self = cls()
        self.n, self.m = n, m
        coef = {}                                        # term -> [hard, soft]
        for g_text, part in model["groups"].items():
            g = int(g_text)
            if not 0 <= g < P.n_groups or not cost[g]:
                return None
            for name, c in part.items():
                if name not in terms:
                    return None
                coef.setdefault(name, [0.0, 0.0])[0 if hard[g] else 1] += float(c)
                self.groups.setdefault(g, {})[name] = float(c)
        self.terms = {name: terms[name] for name in coef}
        self.lin = np.zeros((2, n, m))
        self.use = np.zeros((2, m))
        self.chain = np.zeros((2, m, m))
        self.close = np.zeros((2, m, m))
        qs = {}
        for name, (kind, data) in self.terms.items():
            c = np.array(coef[name])
            if kind == "Q":
                V, O = data
                key = name.split(":")[1]
                if key not in qs:
                    qs[key] = [V, np.zeros((2, m, m))]
                qs[key][1] += c[:, None, None] * O[None]
            elif kind == "L":
                x, y = data
                M = x if y is None else np.outer(x, y)
                self.lin += c[:, None, None] * M[None]
            elif kind == "U":
                self.use += c[:, None] * data[None]
            elif kind == "H":
                col, W, cap = data
                self.h.append((col, W, cap, c))
            elif kind == "C":
                self.chain += c[:, None, None] * data[None]
            elif kind == "Z":
                self.close += c[:, None, None] * data[None]
        self.q = [(V, O, np.diag(V).copy()) for V, O in qs.values()]
        self.has_lin = bool(np.any(self.lin))
        self.has_use = bool(np.any(self.use))
        self.has_chain = bool(np.any(self.chain)) or bool(np.any(self.close))
        self.parts = [k for k in (0, 1) if (any(np.any(O[k]) for _, O, _ in self.q) or np.any(self.lin[k]) or np.any(self.use[k])
                                            or any(c[k] != 0.0 for *_, c in self.h) or np.any(self.chain[k]) or np.any(self.close[k]))]
        # only consecutive positions: segments can be turned round
        self.turnable = bool(P.ordered and self.has_chain and not self.q and not self.has_lin and not self.h and P.domain is None)
        # where options in use cost, moves that change no cost are told apart by how much they gather
        # the load (of the first overload term, else the count) on fewer options
        self.gather = None
        if bool(np.any(self.use[1] > 0.0)) or bool(np.any(self.use[0] > 0.0)):
            col, W = (self.h[0][0], self.h[0][1]) if self.h else (np.ones(n), None)
            self.gather = (col, W)
        return self

    def predict(self, a):
        """Every cost group the model knows, for a complete answer."""
        out = {}
        for g, part in self.groups.items():
            out[g] = sum(c * term_value(*self.terms[name], a, self.n, self.m) for name, c in part.items())
        return out

    def value(self, a):
        """``[hard, soft]`` of a complete answer under the model."""
        n, m = self.n, self.m
        out = np.zeros(2)
        for V, O, _ in self.q:
            sub = np.ix_(a, a)
            for k in self.parts:
                out[k] += float((V * O[k][sub]).sum())
        if self.has_lin:
            out += self.lin[:, np.arange(n), a].sum(axis=1)
        cnt = np.bincount(a, minlength=m)
        if self.has_use:
            out += self.use @ (cnt > 0)
        for col, W, cap, c in self.h:
            w = col if W is None else W[np.arange(n), a]
            out += c * float(hinge(np.bincount(a, weights=w, minlength=m), cap).sum())
        if self.has_chain:
            out += self.chain[:, a[:-1], a[1:]].sum(axis=1) + self.close[:, a[-1], a[0]]
        return out


ROWS = 96                # exchanges are scanned for at most this many variables at a time
EMPTIES = 3              # the least used options a search tries to empty after each descent, where options in use cost
CELL = 8e-4              # the work of one array element in one operation, in microseconds (a measure, not a clock)
BLAS = 2e-4              # the same for one multiplication inside a matrix product
OVERHEAD = 12.0          # the work of one scan beside its elements, and of each kind of term in it


class Walk:
    """A complete answer of one problem and, under a fitted model, the exact change of the hard
    and the soft cost by every reassignment of one variable, every exchange of the options of two
    variables, and (where only consecutive positions cost) every turning round of a stretch."""

    def __init__(self, P, obj, a, rng):
        self.obj, self.rng = obj, rng
        self.n, self.m = P.n_vars, P.n_opts
        self.cap = None if P.capacity is None else np.asarray(P.capacity, np.int64)
        self.dom = None if P.domain is None else np.asarray(P.domain, bool)
        self.idx = np.arange(self.n)
        self.work = 0.0
        self.moves = 0
        self.reset(a)

    def reset(self, a, val=None):
        self.a = np.array(a, dtype=np.int64)
        self.cnt = np.bincount(self.a, minlength=self.m)
        self.val = self.obj.value(self.a) if val is None else np.array(val, float)

    def scan_cost(self) -> float:
        """The work one scan is counted at (as ``scan`` counts it), before it is made."""
        n, m, obj = self.n, self.m, self.obj
        r = min(n, ROWS)
        out = CELL * 6.0 * (n * m + r * n) + OVERHEAD
        for _ in obj.q:
            out += len(obj.parts) * (BLAS * 2.0 * n * n * m + CELL * (8.0 * n * m + 10.0 * r * n) + OVERHEAD)
        if obj.has_lin:
            out += CELL * (4.0 * n * m + 6.0 * r * n) + 0.5 * OVERHEAD
        if obj.has_use:
            out += CELL * 5.0 * n * m + 0.5 * OVERHEAD
        out += len(obj.h) * (CELL * (10.0 * n * m + 14.0 * r * n) + OVERHEAD)
        if obj.has_chain:
            out += CELL * (8.0 * n * m + 6.0 * r * n) + 10.0 * OVERHEAD
        return out

    def can_reassign(self):
        return self.cap is None or bool(np.any(self.cnt < self.cap))

    def scan(self, rows):
        """``(Dre, Are, Dsw, Asw)``: changes ``(2, n, m)`` of giving variable i option o and where
        that is allowed; changes ``(2, len(rows), n)`` of exchanging the options of i in ``rows``
        and j, and where that is allowed (each pair once)."""
        n, m, a, obj, idx = self.n, self.m, self.a, self.obj, self.idx
        ar = a[rows]
        r = len(rows)
        Dre = np.zeros((2, n, m))
        Dsw = np.zeros((2, r, n))
        cells = 0.0
        for V, O, dV in obj.q:
            for k in obj.parts:
                Ok = O[k]
                if not Ok.any():
                    continue
                Oca = Ok[:, a]                           # m x n: O[o, a_j]
                Oac = Ok[a, :]                           # n x m: O[a_i, o]
                C = V @ Oca.T + V.T @ Oac
                if dV.any():
                    C += dV[:, None] * (np.diag(Ok)[None, :] - Oca.T - Oac)
                R = C - C[idx, a][:, None]
                Dre[k] += R
                dO = np.diag(Ok)[a]
                Dsw[k] += R[rows][:, a] + R[:, ar].T + (V[rows] + V[:, rows].T) * \
                    (Oac[rows][:, a] + Oac[:, ar].T - dO[rows][:, None] - dO[None, :])
                cells += BLAS * 2.0 * n * n * m + CELL * (8.0 * n * m + 10.0 * r * n) + OVERHEAD
        if obj.has_lin:
            L = obj.lin
            R = L - L[:, idx, a][:, :, None]
            Dre += R
            Dsw += R[:, rows][:, :, a] + R[:, :, ar].transpose(0, 2, 1)
            cells += CELL * (4.0 * n * m + 6.0 * r * n) + 0.5 * OVERHEAD
        if obj.has_use:
            f = obj.use
            empty = (self.cnt == 0).astype(float)
            alone = (self.cnt[a] == 1).astype(float)
            R = f[:, None, :] * empty[None, None, :] - (f[:, a] * alone[None, :])[:, :, None]
            R[:, idx, a] = 0.0
            Dre += R
            cells += CELL * 5.0 * n * m + 0.5 * OVERHEAD
        for col, W, cap, c in obj.h:
            own = col if W is None else W[idx, a]
            load = np.bincount(a, weights=own, minlength=m)
            base = hinge(load, cap)
            Wf = col[:, None] if W is None else W
            R = hinge(load[None, :] + Wf, cap[None, :]) - base[None, :] + (hinge(load[a] - own, cap[a]) - base[a])[:, None]
            R[idx, a] = 0.0
            Dre += c[:, None, None] * R[None]
            wjp = col[None, :] if W is None else W[:, ar].T        # w[j, a_i]
            wiq = col[rows][:, None] if W is None else W[rows][:, a]    # w[i, a_j]
            lp = load[ar][:, None] - own[rows][:, None] + wjp
            lq = load[a][None, :] - own[None, :] + wiq
            S = hinge(lp, cap[ar][:, None]) - base[ar][:, None] + hinge(lq, cap[a][None, :]) - base[a][None, :]
            Dsw += c[:, None, None] * S[None]
            cells += CELL * (10.0 * n * m + 14.0 * r * n) + OVERHEAD
        if obj.has_chain and n >= 3:
            Ch, Z = obj.chain, obj.close
            prev, nxt = np.roll(a, 1), np.roll(a, -1)
            Ein = Ch[:, prev, :]
            Ein[:, 0, :] = Z[:, a[-1], :]
            Eout = np.transpose(Ch[:, :, nxt], (0, 2, 1)).copy()
            Eout[:, n - 1, :] = Z[:, :, a[0]]
            R = Ein + Eout
            R = R - R[:, idx, a][:, :, None]
            Dre += R
            Dsw += R[:, rows][:, :, a] + R[:, :, ar].transpose(0, 2, 1)
            # positions next to each other share an edge: their exchanges are computed directly
            adj, ends = self.adjacent()
            T = np.arange(r)
            up = rows <= n - 2
            Dsw[:, T[up], rows[up] + 1] = adj[:, rows[up]]
            down = rows >= 1
            Dsw[:, T[down], rows[down] - 1] = adj[:, rows[down] - 1]
            Dsw[:, T[rows == 0], n - 1] = ends[:, None]
            Dsw[:, T[rows == n - 1], 0] = ends[:, None]
            cells += CELL * (8.0 * n * m + 6.0 * r * n) + 10.0 * OVERHEAD
        Are = np.ones((n, m), dtype=bool)
        Are[idx, a] = False
        if self.cap is not None:
            Are &= (self.cnt < self.cap)[None, :]
        if self.dom is not None:
            Are &= self.dom
        Asw = ar[:, None] != a[None, :]
        Asw &= rows[:, None] < idx[None, :]
        if self.dom is not None:
            Asw &= self.dom[rows][:, a] & self.dom[:, ar].T
        self.work += cells + CELL * 6.0 * (n * m + r * n) + OVERHEAD
        return Dre, Are, Dsw, Asw

    def adjacent(self):
        """Exact changes of exchanging positions k and k + 1 (k < n - 1), and of exchanging the
        first and the last position, under the terms of consecutive positions."""
        n, a, Ch, Z = self.n, self.a, self.obj.chain, self.obj.close
        k = np.arange(n - 1)
        km, kp = (k - 1) % n, (k + 2) % n
        first = (k == 0)[None, :]
        inner = (k + 1 <= n - 2)[None, :]
        old = np.where(first, Z[:, a[km], a[k]], Ch[:, a[km], a[k]]) + Ch[:, a[k], a[k + 1]] + \
            np.where(inner, Ch[:, a[k + 1], a[kp]], Z[:, a[k + 1], a[kp]])
        new = np.where(first, Z[:, a[km], a[k + 1]], Ch[:, a[km], a[k + 1]]) + Ch[:, a[k + 1], a[k]] + \
            np.where(inner, Ch[:, a[k], a[kp]], Z[:, a[k], a[kp]])
        ends = (Ch[:, a[n - 2], a[0]] + Z[:, a[0], a[n - 1]] + Ch[:, a[n - 1], a[1]]) - \
            (Ch[:, a[n - 2], a[n - 1]] + Z[:, a[n - 1], a[0]] + Ch[:, a[0], a[1]])
        return new - old, ends

    def turns(self):
        """Changes ``(2, n, n)`` of turning round the positions k..l, and where that is allowed
        (k < l, not the whole order)."""
        n, a, Ch, Z, idx = self.n, self.a, self.obj.chain, self.obj.close, self.idx
        fwd = Ch[:, a[:-1], a[1:]]
        bwd = Ch[:, a[1:], a[:-1]]
        Fp = np.concatenate([np.zeros((2, 1)), np.cumsum(fwd, axis=1)], axis=1)
        Bp = np.concatenate([np.zeros((2, 1)), np.cumsum(bwd, axis=1)], axis=1)
        inner = (Bp[:, None, :] - Bp[:, :, None]) - (Fp[:, None, :] - Fp[:, :, None])
        into = Ch[:, np.roll(a, 1), :]
        into[:, 0, :] = Z[:, a[-1], :]
        out = np.transpose(Ch[:, :, np.roll(a, -1)], (0, 2, 1)).copy()
        out[:, n - 1, :] = Z[:, :, a[0]]
        D = into[:, :, a] - into[:, idx, a][:, :, None] + out[:, :, a].transpose(0, 2, 1) - out[:, idx, a][:, None, :] + inner
        A = idx[:, None] < idx[None, :]
        A[0, n - 1] = False
        self.work += CELL * 14.0 * n * n + 6.0 * OVERHEAD
        return D, A

    # ---- the search ----------------------------------------------------------------------------
    def tolerance(self, D=None):
        scale = np.abs(self.val) + 1.0
        if D is not None and D.size:
            scale = scale + 1e-3 * np.abs(D).reshape(2, -1).max(axis=1)
        return 1e-9 * scale

    @staticmethod
    def lexmin(D, A, eps, T=None):
        """The allowed entry that lowers the hard cost most, among those the soft cost most, and
        among those (with ``T``) the tie-break most: ``(dh, ds, dt, flat index)``, or ``None``."""
        if not A.any():
            return None
        h = np.where(A, D[0], np.inf)
        low = float(h.min())
        near = A & (D[0] <= low + eps[0])
        s = np.where(near, D[1], np.inf)
        j = int(np.argmin(s))
        if T is not None:
            near = near & (D[1] <= float(s.flat[j]) + eps[1])
            j = int(np.argmin(np.where(near, T, np.inf)))
            return float(D[0].flat[j]), float(D[1].flat[j]), float(T.flat[j]), j
        return float(D[0].flat[j]), float(D[1].flat[j]), 0.0, j

    @staticmethod
    def gains(dh, ds, eps, dt=0.0, et=0.0) -> bool:
        return dh < -eps[0] or (dh <= eps[0] and (ds < -eps[1] or (ds <= eps[1] and dt < -et)))

    def gathering(self, rows):
        """Changes of minus the sum of squared loads (reassign ``(n, m)``, exchange ``(r, n)``)."""
        n, m, a, idx = self.n, self.m, self.a, self.idx
        col, W = self.obj.gather
        own = col if W is None else W[idx, a]
        load = np.bincount(a, weights=own, minlength=m)
        Wf = col[:, None] if W is None else W
        lo, lp = load[None, :], load[a][:, None]
        Tre = -(2.0 * lo * Wf + Wf * Wf - 2.0 * lp * own[:, None] + (own * own)[:, None])
        ar = a[rows]
        wjp = col[None, :] if W is None else W[:, ar].T
        wiq = col[rows][:, None] if W is None else W[rows][:, a]
        Lp = load[ar][:, None]
        Lq = load[a][None, :]
        new_p = Lp - own[rows][:, None] + wjp
        new_q = Lq - own[None, :] + wiq
        Tsw = -((new_p * new_p - Lp * Lp) + (new_q * new_q - Lq * Lq))
        self.work += CELL * (8.0 * n * m + 10.0 * len(rows) * n) + OVERHEAD
        scale = float(np.abs(load).max(initial=0.0)) + 1.0
        return Tre, Tsw, 1e-9 * scale * scale

    def rows(self):
        if self.n <= ROWS:
            return self.idx
        return np.sort(self.rng.choice(self.n, size=ROWS, replace=False))

    def step(self) -> bool:
        """Make the best move if it lowers the cost; ``False`` at a local optimum."""
        rows = self.rows()
        Dre, Are, Dsw, Asw = self.scan(rows)
        eps = self.tolerance(Dsw)
        Tre = Tsw = None
        et = 0.0
        if self.obj.gather is not None:
            Tre, Tsw, et = self.gathering(rows)
        best = None
        if self.can_reassign():
            got = self.lexmin(Dre, Are, eps, Tre)
            if got is not None and self.gains(got[0], got[1], eps, got[2], et):
                best = ("re", got)
        got = self.lexmin(Dsw, Asw, eps, Tsw)
        if got is not None and self.gains(got[0], got[1], eps, got[2], et) and (best is None or self.ahead(got, best[1], eps)):
            best = ("sw", got)
        if self.obj.turnable and self.n >= 4:
            Dt, At = self.turns()
            got = self.lexmin(Dt, At, eps)
            if got is not None and self.gains(got[0], got[1], eps) and (best is None or self.ahead(got, best[1], eps)):
                best = ("tu", got)
        if best is None:
            return False
        kind, (dh, ds, _, j) = best
        if kind == "re":
            i, o = divmod(j, self.m)
            self.move_reassign(i, o)
        elif kind == "sw":
            t, jj = divmod(j, self.n)
            self.move_swap(int(rows[t]), jj)
        else:
            k, l = divmod(j, self.n)
            self.move_turn(k, l)
        self.val = self.val + np.array([dh, ds])
        self.moves += 1
        return True

    @staticmethod
    def ahead(x, y, eps) -> bool:
        """Whether the change ``x`` is better than ``y`` (hard, then soft, then the tie-break)."""
        if x[0] < y[0] - eps[0]:
            return True
        if x[0] > y[0] + eps[0]:
            return False
        if x[1] < y[1] - eps[1]:
            return True
        if x[1] > y[1] + eps[1]:
            return False
        return x[2] < y[2]

    def row(self, i):
        """``(D, A, T)``: the changes ``(2, m)`` of giving variable i each option, where that is
        allowed, and the tie-break changes (zeros without one)."""
        n, m, a, obj = self.n, self.m, self.a, self.obj
        p = int(a[i])
        D = np.zeros((2, m))
        cells = 0.0
        for V, O, dV in obj.q:
            for k in obj.parts:
                Ok = O[k]
                if not Ok.any():
                    continue
                c = V[i] @ Ok[:, a].T + V[:, i] @ Ok[a, :]
                if dV[i] != 0.0:
                    c = c + dV[i] * (np.diag(Ok) - Ok[:, p] - Ok[p, :])
                D[k] += c - c[p]
                cells += CELL * 6.0 * n * m
        if obj.has_lin:
            D += obj.lin[:, i, :] - obj.lin[:, i, p][:, None]
        if obj.has_use:
            f = obj.use
            add = f * (self.cnt == 0)[None, :] - (f[:, p] * float(self.cnt[p] == 1))[:, None]
            add[:, p] = 0.0
            D += add
        for col, W, cap, c in obj.h:
            own = col if W is None else W[self.idx, a]
            load = np.bincount(a, weights=own, minlength=m)
            wi = np.full(m, col[i]) if W is None else W[i]
            R = hinge(load + wi, cap) - hinge(load, cap) + (hinge(load[p] - own[i], cap[p]) - hinge(load[p], cap[p]))
            R[p] = 0.0
            D += c[:, None] * R[None, :]
            cells += CELL * 4.0 * n
        if obj.has_chain and n >= 3:
            Ch, Z = obj.chain, obj.close
            Ein = Ch[:, a[i - 1], :] if i > 0 else Z[:, a[-1], :]
            Eout = Ch[:, :, a[i + 1]] if i < n - 1 else Z[:, :, a[0]]
            R = Ein + Eout
            D += R - R[:, p][:, None]
        A = np.ones(m, dtype=bool)
        A[p] = False
        if self.cap is not None:
            A &= self.cnt < self.cap
        if self.dom is not None:
            A &= self.dom[i]
        T = np.zeros(m)
        if obj.gather is not None:
            gcol, gW = obj.gather
            gown = gcol if gW is None else gW[self.idx, a]
            gload = np.bincount(a, weights=gown, minlength=m)
            wi = np.full(m, gcol[i]) if gW is None else gW[i]
            T = -(2.0 * gload * wi + wi * wi - 2.0 * gload[p] * gown[i] + gown[i] * gown[i])
            cells += CELL * 4.0 * n
        self.work += cells + CELL * 20.0 * m + 2.0 * OVERHEAD
        return D, A, T

    def empty(self, o) -> bool:
        """Every variable of option ``o`` to its best other option, one after the other; kept if
        the model says the cost falls, else taken back."""
        members = np.flatnonzero(self.a == o)
        if len(members) == 0:
            return False
        saved_a, saved_cnt, saved_val = self.a.copy(), self.cnt.copy(), self.val.copy()
        eps = self.tolerance()
        for i in self.rng.permutation(members):
            D, A, T = self.row(int(i))
            A[o] = False
            got = self.lexmin(D, A, eps, T)
            if got is None:
                self.a, self.cnt, self.val = saved_a, saved_cnt, saved_val
                return False
            self.move_reassign(int(i), int(got[3]))
        value = self.obj.value(self.a)
        self.work += OVERHEAD + CELL * 3.0 * self.n * self.n * len(self.obj.q)
        if better(value, saved_val, eps):
            self.val = value
            self.moves += 1
            return True
        self.a, self.cnt, self.val = saved_a, saved_cnt, saved_val
        return False

    def gather_up(self, limit) -> None:
        """Where options in use cost: empty the least used options while that lowers the cost."""
        if self.obj.gather is None or not self.can_reassign():
            return
        changed = True
        while changed and self.work < limit:
            changed = False
            used = np.flatnonzero(self.cnt > 0)
            if len(used) < 2:
                return
            for o in used[np.argsort(self.cnt[used], kind="stable")][:EMPTIES]:
                if self.work >= limit:
                    return
                if self.empty(int(o)):
                    self.descend(limit)
                    changed = True
                    break

    def move_reassign(self, i, o):
        self.cnt[self.a[i]] -= 1
        self.cnt[o] += 1
        self.a[i] = o

    def move_swap(self, i, j):
        self.a[i], self.a[j] = self.a[j], self.a[i]

    def move_turn(self, k, l):
        self.a[k:l + 1] = self.a[k:l + 1][::-1].copy()

    def descend(self, limit) -> None:
        while self.work < limit and self.step():
            pass

    def kick(self, size) -> None:
        """``size`` random moves that keep the answer well formed, whatever they cost."""
        n, m, rng = self.n, self.m, self.rng
        if n < 2:
            return
        for _ in range(size):
            if self.obj.turnable and n >= 4 and rng.random() < 0.5:
                k, l = sorted(int(x) for x in rng.choice(n, size=2, replace=False))
                if (k, l) != (0, n - 1):
                    self.move_turn(k, l)
                continue
            if self.can_reassign() and (rng.random() < 0.5 or n < 2):
                i = int(rng.integers(n))
                ok = np.ones(m, dtype=bool)
                ok[self.a[i]] = False
                if self.cap is not None:
                    ok &= self.cnt < self.cap
                if self.dom is not None:
                    ok &= self.dom[i]
                choice = np.flatnonzero(ok)
                if len(choice):
                    self.move_reassign(i, int(choice[rng.integers(len(choice))]))
                    continue
            for _ in range(8):
                i, j = (int(x) for x in rng.choice(n, size=2, replace=False))
                if self.a[i] == self.a[j]:
                    continue
                if self.dom is not None and not (self.dom[i, self.a[j]] and self.dom[j, self.a[i]]):
                    continue
                self.move_swap(i, j)
                break
        self.val = self.obj.value(self.a)
        self.work += OVERHEAD + CELL * (size * 40.0 + 3.0 * n * n * len(self.obj.q))


def better(x, y, eps) -> bool:
    return x[0] < y[0] - eps[0] or (x[0] <= y[0] + eps[0] and x[1] < y[1] - eps[1])


def search(walk, limit, kick_size, stall=None):
    """Descent, then kicks and descents while the work allows and a kick still found a better
    answer within the last ``stall`` kicks: the best answer found and its model cost."""
    walk.descend(limit)
    walk.gather_up(limit)
    walk.val = walk.obj.value(walk.a)
    best_a, best_v = walk.a.copy(), walk.val.copy()
    idle = 0
    while walk.work < limit and (stall is None or idle < stall):
        walk.kick(kick_size)
        walk.descend(limit)
        walk.gather_up(limit)
        walk.val = walk.obj.value(walk.a)
        eps = walk.tolerance()
        idle += 1
        if better(walk.val, best_v, eps):
            best_a, best_v = walk.a.copy(), walk.val.copy()
            idle = 0
        elif better(best_v, walk.val, eps):
            walk.reset(best_a, best_v)
    return best_a, best_v


# ---- the learner -------------------------------------------------------------------------------
SAMPLES = 4              # answers drawn at random per training problem to fit the model on
CHECKS = 4               # training problems on which a search on the model is checked for real
CHECK_WORK = 3000.0      # the work of such a search
SEARCH = 1.0             # the work of a search on a new problem, as a multiple of the incumbent's answering
KICK = 0.06              # the share of the variables a kick moves (at least two)
STALL = 12               # kicks without a better answer after which a search ends
MODEL_STEPS = 0.75       # the construction steps of the weight search where a model holds, as a share of the incumbent's
STRICT = False           # for the tools: let unexpected exceptions through
LARGEST = 3000           # problems with more variables (or more variables times options than its square over
                         # three) get no model: the arrays of a search would be too large
TRY_PRIOR = False        # for the tools: answer with the starting weights beside the model


def cost_key(totals, P) -> tuple:
    """Hard violations first, then the soft total (detail groups are not part of the cost)."""
    totals = np.asarray(totals, float)
    return (float(totals[P.hard].sum()), float(totals[~P.hard & ~P.detail].sum()))


def relative_gain(key, ref) -> float:
    """How much better ``key`` is than ``ref``, relative to their size (the incumbent's measure): the
    hard part counts four times the soft part. Zero for equal keys, positive when ``key`` is smaller."""
    out = 0.0
    top = max(key[0], ref[0])
    if top > TINY:
        out += 4.0 * (ref[0] - key[0]) / top
    size = max(abs(key[1]), abs(ref[1]))
    if size > TINY:
        out += (ref[1] - key[1]) / size
    return out


def random_answer(P, rng):
    """A well-formed answer drawn at random, or ``None``."""
    n, m = P.n_vars, P.n_opts
    cap, dom = P.capacity, P.domain
    if cap is None and dom is None:
        return rng.integers(m, size=n).astype(np.int64)
    if dom is None:
        slots = np.repeat(np.arange(m), np.minimum(np.asarray(cap, np.int64), n))
        if len(slots) < n:
            return None
        return rng.permutation(slots)[:n].astype(np.int64)
    if cap is None:
        keys = np.where(dom, rng.random((n, m)), -1.0)
        a = np.argmax(keys, axis=1).astype(np.int64)
        return a if bool(np.all(dom[np.arange(n), a])) else None
    a = np.full(n, -1, dtype=np.int64)
    used = np.zeros(m, dtype=np.int64)
    for i in rng.permutation(n):
        idx = np.flatnonzero((used < cap) & dom[i])
        if len(idx) == 0:
            return None
        o = int(idx[int(rng.integers(len(idx)))])
        a[i] = o
        used[o] += 1
    return a


def informative(names) -> bool:
    """Whether a term list holds anything computed from the exposed arrays."""
    plain = ("l:one*one", "u:one")
    return any(not (nm in plain or nm.startswith("l:one*e")) for nm in names)


def apply_cost(P) -> float:
    """The work the incumbent spends answering one problem, in the units of ``Walk.work``: two
    constructions of one call per variable and one evaluation per variable."""
    n, m, g = P.n_vars, P.n_opts, P.n_groups
    return 2.0 * n * (40.0 + CELL * 20.0 * m * g) + n * (30.0 + CELL * 10.0 * n)


class Learner(incumbent.Learner):
    """The incumbent, and beside its policy a model of the objective learned from the training
    problems; a new problem is answered by a search on the model where the model holds."""

    # ---- acquiring ---------------------------------------------------------------------------
    def _acquire_assign(self, problems, rng, memory):
        """The model first (with a generator of its own, so that the weight search draws what the
        incumbent's draws), then the incumbent's weight search, planned with the units there were
        before the model, and shorter where a model holds."""
        budget = problems[0].meter.left()
        chance = np.random.default_rng([len(problems)] + [int(P.n_vars) for P in problems] + [int(P.n_opts) for P in problems])
        try:
            model, about = self._learn_model(problems, chance)
        except BudgetExhausted:
            model, about = None, {"failed": "the budget ended while the model was fitted"}
        except Exception:                                # noqa: BLE001  (a model that fails is no model)
            if STRICT:
                raise
            model, about = None, {"failed": "an exception was raised while the model was fitted"}
        full = model is not None and not model.get("partial")
        capability, report = self._search_policy(problems, rng, memory, budget, MODEL_STEPS if full else 1.0)
        report["model"] = about
        if model is not None and capability is not None:
            capability = dict(capability)
            capability["model"] = model
        return capability, report

    def _search_policy(self, problems, rng, memory, budget, scale):
        """The incumbent's search for the weights of its policy, copied, with the units it may plan
        with (``budget``) and a factor on its construction steps (``scale``) as arguments."""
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
        # what the incumbent's search would take in construction steps: the measure of computing time
        own = np.array([self._cost(P, int(v["shortlist"])) for P in problems])
        factor = scale * (1.0 if not fast else incumbent.STEP_ORDERED if problems[0].ordered else incumbent.STEP_FACTOR)
        step_cap = factor * budget * steps.mean() / own.mean()
        spent = [0.0]

        def roll(i, theta, seed, keep=None):
            """The key of one construction. Policies that are compared share ``seed``: ties are then
            broken alike for all of them, and a policy cannot win by the luck of an order."""
            lay = layouts[i]
            th = theta if same[i] else lay.vector(dict(zip(lay0.names, theta.tolist())))
            spent[0] += steps[i]
            report["constructions"] += 1
            chance = np.random.default_rng(seed)
            try:
                if quick[i] is not None and fast:
                    totals, answer = quick[i].run(th, chance)
                else:
                    totals, answer = base.construct(problems[i], lay, th, chance, shortlist)
            except (ValueError, IndexError):                 # no option was left for a variable: the worst key
                report["dead_ends"] = report.get("dead_ends", 0) + 1
                return (incumbent.BAD, incumbent.BAD)
            if keep is not None:
                keep.append(answer)
            return cost_key(totals, problems[i])

        # Every move of the mean is confirmed on all fit problems (``val``) before it is kept; the
        # held-back problems are constructed once, at the end. Seeds are fixed per problem.
        check_l, val = [int(i) for i in check], sorted((int(i) for i in fit), key=lambda i: costs[i])
        per = 1 if known else 2
        v_units, v_steps = float(costs[val].sum()), float(steps[val].sum())
        reserve_units = per * float(costs[check_l].sum()) + v_units + 1.0      # the held-back check and one last confirmation
        reserve_steps = per * float(steps[check_l].sum()) + v_steps
        if fast:                                             # and the trial of further constructions on the three cheapest
            reserve_units += sum(7.0 * costs[i] + steps[i] + 2.0 for i in val[:3])
            reserve_steps += sum(4.0 * steps[i] for i in val[:3])
        fixed = [int(x) for x in rng.integers(1 << 30, size=n)]
        ref, confirmed = {}, [0.0, 0.0]

        def reference(i):
            """The key to beat on a problem: its known answer's, or the starting weights'."""
            if i not in ref:
                P = problems[i]
                if known:
                    ref[i] = cost_key(P.start_totals if P.start_totals is not None else P.evaluate(P.start_answer), P)
                else:
                    ref[i] = roll(i, start, fixed[i])
            return ref[i]

        def confirm(theta):
            """The relative improvement of a policy on every fit problem."""
            confirmed[0], confirmed[1] = confirmed[0] + v_units, confirmed[1] + v_steps
            return np.array([relative_gain(roll(i, theta, fixed[i]), reference(i)) for i in val])

        def can_confirm():
            return meter.left() - reserve_units >= v_units and spent[0] + v_steps <= step_cap - reserve_steps and \
                confirmed[0] + v_units <= incumbent.CONFIRM_SHARE * budget and confirmed[1] + v_steps <= incumbent.CONFIRM_SHARE * step_cap

        mu, sigma = start.copy(), np.full(d, float(v["model.sigma"]))
        pop, batch = int(v["model.pop"]), min(int(v["model.batch"]), len(fit))
        n_elite = max(2, int(round(v["model.elite"] * pop)))
        best, best_rows, tested, loose, trace = None, None, [], False, []
        try:
            if d > 0 and len(fit) > 0 and meter.left() - reserve_units >= (0.0 if known else v_units):
                for i in val:
                    reference(i)
                weight = costs[fit] ** -incumbent.COST_POWER
                weight = weight / weight.sum()
                share = min(1.0, incumbent.ACTIVE / d)
                rounds = min((meter.left() - reserve_units) / (pop * batch * float(weight @ costs[fit])),
                             (step_cap - reserve_steps - spent[0]) / (pop * batch * float(weight @ steps[fit])))
                decay = float(np.clip(0.1 ** (1.0 / max(rounds, 1.0)), 0.75, 0.97))
                cheapest = np.argsort(costs[fit], kind="stable")[:batch]
                while True:
                    chosen = rng.choice(len(fit), size=batch, replace=False, p=weight)
                    for attempt in (chosen, cheapest):
                        ok = meter.left() - reserve_units >= pop * costs[fit[attempt]].sum() and \
                            spent[0] + pop * steps[fit[attempt]].sum() <= step_cap - reserve_steps and \
                            budget - meter.left() + pop * costs[fit[attempt]].sum() <= scale * budget - reserve_units
                        if ok:
                            chosen = attempt
                            break
                    if not ok:
                        break
                    change = rng.standard_normal((pop, d))
                    if share < 1.0:                              # few weights at a time: the others cannot blur the comparison
                        change = change * (rng.random((pop, d)) < share)
                    half = (pop - 1) // 2                        # every change comes with its opposite: one of the two signs helps
                    change[1 + half:1 + 2 * half] = -change[1:1 + half]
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
                    wins = int(np.count_nonzero(fitness > fitness[0]))
                    if ahead:                                    # towards the policies that beat the mean on these problems
                        moved = cands[ahead].mean(axis=0) if incumbent.MOVE == "mean" else cands[ahead[0]].copy()
                        if can_confirm():                        # ... unless the move loses on all fit problems together
                            rows = confirm(moved)
                            tested.append((moved, rows))
                            score = float(rows.mean())
                            if best is None or score >= float(best_rows.mean()):
                                mu, best, best_rows = moved, moved, rows
                            elif score >= float(best_rows.mean()) - incumbent.TOLERANCE:
                                mu = moved                       # a small loss is let through; the best confirmed policy is remembered
                            else:
                                wins = 0
                        else:
                            mu, loose = moved, True
                    # the size of the changes follows their success: smaller after a round without one,
                    # larger when many candidates were ahead; from the floor it starts again
                    sigma = sigma * (0.7 if wins == 0 else 1.2 if 4 * wins >= pop else decay)
                    if float(sigma.max()) < 0.03:
                        sigma = np.full(d, 0.5 * float(v["model.sigma"]))
                    sigma = np.minimum(sigma, 2.0 * float(v["model.sigma"]))
                    trace.append(mu.copy())
                    report["iterations"] += 1
                if loose and meter.left() - reserve_units + v_units >= v_units:
                    rows = confirm(mu)                           # moves made after the confirmations ran out
                    tested.append((mu, rows))
                    if best is None or float(rows.mean()) >= float(best_rows.mean()):
                        best, best_rows = mu, rows
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside a construction"
        if incumbent.TRACE:
            report["trace"] = [[float(x) for x in h] for h in trace]
        report["steps"] = [float(spent[0]), float(step_cap)]
        report["confirmations"] = len(tested)
        if best is None or not float(best_rows.mean()) > 0.0:
            report["failed"] = report["failed"] or ("decide: the budget did not allow one round of learning" if not report["iterations"]
                                                    else "model: no move of the weights held on all fit problems")
            report["learned"] = False
            return capability, report
        mean_fit = float(best_rows.mean())
        held = []
        try:
            for i in sorted(check_l, key=lambda i: costs[i]):
                if meter.left() >= per * costs[i] + 1.0:
                    held.append(relative_gain(roll(i, best, fixed[i]), reference(i)))
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside the held-back check"
        mean_held = float(np.mean(held)) if held else mean_fit
        # kept if it improves over all training problems together and the held-back ones do not
        # lose more than the fit ones gained (four problems alone say little about a small gain)
        pooled = (mean_fit * len(val) + mean_held * len(held)) / (len(val) + len(held))
        learned = bool(pooled > 0.0 and mean_held > -mean_fit)
        report["compared_on"] = len(val) + len(held)
        report["per_problem"] = [[int(problems[i].n_vars), round(float(x), 4)] for i, x in zip(val, best_rows)]
        report["improvement"] = [mean_fit]
        report["improvement_held_back"] = mean_held
        report["learned"] = learned
        if not learned:
            report["failed"] = "model: the learned weights did not improve on " + \
                               ("the known answers" if known else "the starting weights") + " on the held-back problems"
            return capability, report
        alts = []
        others = [(th, rows) for th, rows in tested if not np.allclose(th, best)]
        if others:                                           # the confirmed or refused policy that adds most beside the best
            gains = [float(np.maximum(best_rows, rows).mean()) - mean_fit for _, rows in others]
            j = int(np.argmax(gains))
            report["second_adds"] = gains[j]
            if gains[j] > 0.002:
                alts.append(lay0.weights(others[j][0]))
        extra = 0
        if fast:
            try:
                extra = self._trial(problems, val, costs, best, roll, rng, report)
            except BudgetExhausted:
                report["failed"] = "decide: the budget ended inside the trial of further constructions"
        capability = {"kind": "assign", "weights": lay0.weights(best), "learned": True, "fast": bool(fast),
                      "shortlist": int(shortlist), "alts": alts, "rebuild": bool(known), "extra": int(extra)}
        return capability, report

    def _learn_model(self, problems, rng):
        """Fit every cost group total of answers drawn at random on the generic terms, the same
        coefficients for every training problem; keep the model if it is exact and a search on it
        meets the real totals."""
        P0 = problems[0]
        meter = P0.meter
        if any(P.n_groups != P0.n_groups or not np.array_equal(P.hard, P0.hard) or not np.array_equal(P.detail, P0.detail)
               for P in problems):
            return None, {"failed": "the training problems differ in their groups"}
        if any(P.n_vars > LARGEST or P.n_vars * P.n_opts > LARGEST * LARGEST // 3 for P in problems):
            return None, {"failed": "problems too large for a model"}
        lists = [term_list(P) for P in problems]
        common = set(nm for nm, _, _ in lists[0])
        for terms in lists[1:]:
            common &= set(nm for nm, _, _ in terms)
        names = [nm for nm, _, _ in lists[0] if nm in common]
        if not names or not informative(names):
            return None, {"failed": "no terms"}
        need = sum((SAMPLES + 1.0) * P.n_vars for P in problems)
        if meter.left() < 1.05 * need + 1.0:
            return None, {"failed": "no units left to fit a model"}
        rows, totals, held = [], [], []
        for P, terms in zip(problems, lists):
            where = {nm: k for k, (nm, _, _) in enumerate(terms)}
            pick = [where[nm] for nm in names]
            drawn = []
            if P.start_answer is not None and P.start_totals is not None:
                drawn.append((np.asarray(P.start_answer, np.int64), np.asarray(P.start_totals, float)))
            for _ in range(SAMPLES):
                a = random_answer(P, rng)
                if a is None or not P.well_formed(a):
                    continue
                drawn.append((a, np.asarray(P.evaluate(a), float)))
            sub = [terms[k] for k in pick]
            for a, tot in drawn:
                rows.append(term_values(sub, a, P.n_vars, P.n_opts))
                totals.append(tot)
        if len(rows) < 8:
            return None, {"failed": "too few answers"}
        cost = ~np.asarray(P0.detail, bool)
        fitted = fit_groups(rows, totals, names, P0.n_groups, cost)
        missed = [int(g) for g, part in fitted.items() if part is None]
        hard = np.asarray(P0.hard, bool)
        if missed:
            soft = [g for g in fitted if not hard[g]]
            if not soft or any(fitted[g] is None for g in soft) or not any(fitted[g] for g in soft):
                return None, {"failed": "no exact fit", "groups_missed": missed,
                              "groups_fitted": {str(g): part for g, part in fitted.items() if part is not None}}
            return self._check_partial(problems, rng, fitted, rows)
        model = {"n_groups": int(P0.n_groups), "groups": {str(g): part for g, part in fitted.items()}}
        # a search on the model, checked for real on a few training problems
        checked, gains = 0, []
        for i in sorted(range(len(problems)), key=lambda i: problems[i].n_vars)[:CHECKS]:
            P = problems[i]
            obj = Objective.build(P, model)
            if obj is None:
                return None, {"failed": "the model does not apply to every training problem"}
            a = random_answer(P, rng)
            if a is None:
                continue
            walk = Walk(P, obj, a, rng)
            start = walk.val.copy()
            found, _ = search(walk, CHECK_WORK, max(2, int(round(KICK * P.n_vars))))
            if meter.left() < P.n_vars + 1.0:
                break
            real = np.asarray(P.evaluate(found), float)
            if not self._holds(obj, found, real):
                return None, {"failed": "a search on the model missed the real totals", "groups": model["groups"]}
            checked += 1
            gains.append([float(start[0] - walk.val[0]), float(start[1] - walk.val[1])])
        if checked == 0:
            return None, {"failed": "no search on the model could be checked"}
        return model, {"groups": model["groups"], "checked": checked, "rows": len(rows)}

    def _check_partial(self, problems, rng, fitted, rows):
        """A model of the soft cost alone (the hard groups it misses are left to real evaluations),
        checked on fresh answers drawn at random on a few training problems."""
        P0 = problems[0]
        model = {"n_groups": int(P0.n_groups), "groups": {str(g): part for g, part in fitted.items() if part is not None},
                 "partial": True}
        checked = 0
        for i in sorted(range(len(problems)), key=lambda i: problems[i].n_vars)[:CHECKS]:
            P = problems[i]
            obj = Objective.build(P, model)
            if obj is None:
                return None, {"failed": "the partial model does not apply to every training problem"}
            a = random_answer(P, rng)
            if a is None or P.meter.left() < P.n_vars + 1.0:
                continue
            if not self._holds(obj, a, np.asarray(P.evaluate(a), float)):
                return None, {"failed": "the partial model missed the real totals of a fresh answer"}
            checked += 1
        if checked == 0:
            return None, {"failed": "the partial model could not be checked"}
        return model, {"groups": model["groups"], "partial": True, "checked": checked, "rows": len(rows)}

    @staticmethod
    def _holds(obj, a, real) -> bool:
        """Whether the model meets the real totals of an answer in every group it knows."""
        pred = obj.predict(a)
        for g, value in pred.items():
            if abs(value - real[g]) > 1e-6 * (1.0 + abs(real[g]) + abs(value)):
                return False
        return True

    def controls(self, problems):
        """The capabilities that hold nothing learned (starting weights, no second policy, no model),
        with every switch that ``acquire`` sets tried each way: for the tools, and to say what the
        control of this learner is."""
        if problems[0].kind == "predict":
            return [None]
        v = self.v
        lays = [base.Layout(P, v) for P in problems]
        fast = all(self._quick(P, lay) is not None for P, lay in zip(problems, lays))
        known = all(P.start_answer is not None for P in problems)
        out = []
        for extra in ((0, incumbent.EXTRA) if fast else (0,)):
            out.append({"kind": "assign", "weights": lays[0].weights(lays[0].prior(v)), "learned": True, "fast": bool(fast),
                        "shortlist": 1 if fast else int(v["shortlist"]), "alts": [], "rebuild": bool(known), "extra": int(extra)})
        return out

    # ---- answering ---------------------------------------------------------------------------
    def _apply_assign(self, capability, P, rng):
        if capability and capability.get("model"):
            try:
                found = self._apply_model(capability, P, rng)
                if found is not None:
                    return found
            except (ValueError, IndexError, KeyError, TypeError, ArithmeticError):
                if STRICT:
                    raise
        return super()._apply_assign(capability, P, rng)

    def _apply_model(self, capability, P, rng):
        """The incumbent's constructions (or the known answer), the model checked on them, then a
        search on the model from the best of them, its result evaluated in place of the incumbent's
        random changes. ``None`` where the model does not apply here."""
        obj = Objective.build(P, capability["model"])
        if obj is None:
            return None
        made = self._starts(capability, P, rng)
        if not made and P.meter.left() >= 2.0 * P.n_vars + 1.0:
            a = random_answer(P, rng)
            if a is not None and P.well_formed(a):
                try:
                    tot = np.asarray(P.evaluate(a), float)
                except BudgetExhausted:
                    return a
                made = [(cost_key(tot, P), a, tot)]
        if not made:
            return None
        made.sort(key=lambda x: x[0])
        best_key, best, _ = made[0]
        if not all(self._holds(obj, a, tot) for _, a, tot in made):
            return self._improve(capability, P, rng, best, best_key)
        if capability["model"].get("partial"):
            try:
                return self._guided(P, obj, best, best_key, rng)
            except (ValueError, IndexError, KeyError, TypeError, ArithmeticError):
                if STRICT:
                    raise
                return best
        try:
            walk = Walk(P, obj, best, rng)
            limit = SEARCH * apply_cost(P)
            if walk.scan_cost() > 0.5 * limit:
                return best
            start = walk.val.copy()
            found, val = search(walk, limit, max(2, int(round(KICK * P.n_vars))), STALL)
            eps = walk.tolerance()
            if not better(val, start, eps) or P.meter.left() < P.n_vars:
                return best
            real = np.asarray(P.evaluate(found), float)
        except BudgetExhausted:
            return best
        except (ValueError, IndexError, KeyError, TypeError, ArithmeticError):
            if STRICT:
                raise
            return best
        if self._holds(obj, found, real) and cost_key(real, P) < best_key:
            return found
        return best

    def _guided(self, P, obj, best, best_key, rng):
        """Where the model knows the soft cost but not every hard group: the changes of one or two
        variables that lower the soft cost under the model are evaluated for real, in random order,
        and the first that lowers the real cost is made; until the units end or every such change
        of the answer has been tried (the incumbent's random changes, less those the model knows
        cannot help)."""
        n, m = P.n_vars, P.n_opts
        walk = Walk(P, obj, best, rng)
        tried = set()
        limit = SEARCH * apply_cost(P)
        idle = 0
        while P.meter.left() >= n + 1.0 and walk.work < limit and idle < 3:
            rows = walk.rows()
            Dre, Are, Dsw, Asw = walk.scan(rows)
            eps = walk.tolerance(Dsw)
            moves = []
            if walk.can_reassign():
                for i, o in zip(*np.nonzero(Are & (Dre[0] <= eps[0]) & (Dre[1] < -eps[1]))):
                    moves.append((int(i), -1 - int(o)))
            for t, k in zip(*np.nonzero(Asw & (Dsw[0] <= eps[0]) & (Dsw[1] < -eps[1]))):
                i = int(rows[t])
                moves.append((min(i, int(k)), max(i, int(k))))
            moves = [moves[j] for j in rng.permutation(len(moves))] if moves else []
            moved = False
            for move in moves:
                if move in tried:
                    continue
                tried.add(move)
                b = walk.a.copy()
                i, k = move
                if k < 0:
                    b[i] = -1 - k
                else:
                    b[i], b[k] = b[k], b[i]
                if not P.well_formed(b):
                    continue
                if P.meter.left() < n + 1.0:
                    return best
                try:
                    key = cost_key(P.evaluate(b), P)
                except BudgetExhausted:
                    return best
                if key < best_key:
                    best, best_key = b, key
                    walk.reset(b)
                    tried.clear()
                    moved = True
                    break
            if moved:
                idle = 0
            elif n <= ROWS:
                break
            else:
                idle += 1
        return best

    def _starts(self, capability, P, rng):
        """``[(key, answer, totals)]``: the known answer and the constructions the incumbent makes
        before its random changes (first policy, second policy, further constructions under slightly
        changed weights), with the same rules for the units."""
        v = self.v
        out = []
        if P.start_answer is not None:
            a = np.asarray(P.start_answer, np.int64).copy()
            try:
                tot = P.start_totals if P.start_totals is not None else P.evaluate(a)
            except BudgetExhausted:
                return out
            out.append((cost_key(tot, P), a, np.asarray(tot, float)))
            if not capability.get("rebuild"):
                return out
        learned = bool(capability.get("learned")) and "fast" in capability
        lay = base.Layout(P, v)
        quick = self._quick(P, lay) if capability.get("fast") else None
        shortlist = 1 if quick is not None else int(v["shortlist"])
        if not P.ordered:
            while shortlist > 1 and self._cost(P, shortlist) > P.meter.left():
                shortlist //= 2
        cost = self._cost(P, shortlist)
        main = lay.prior(v) if TRY_PRIOR else lay.vector(capability["weights"])
        plans = [main] + ([lay.vector(w) for w in capability.get("alts", [])] if learned else [])
        extra = int(capability.get("extra", 0)) if (quick is not None and learned) else 0
        half = None
        for k in range(len(plans) + extra):
            left = P.meter.left()
            if k < len(plans):
                if (k > 0 or out) and left - cost < 0.9 * P.n_vars * P.n_vars:
                    break
                theta = plans[k]
            else:
                if half is None:
                    half = 0.5 * left
                if left - cost < half:
                    break
                theta = main * (1.0 + incumbent.WOBBLE * rng.standard_normal(len(main)))
            try:
                if quick is not None:
                    totals, answer = quick.run(theta, rng)
                else:
                    totals, answer = base.construct(P, lay, theta, rng, shortlist)
            except BudgetExhausted:
                break
            except (ValueError, IndexError):
                continue
            out.append((cost_key(totals, P), answer, np.asarray(totals, float)))
        return out
