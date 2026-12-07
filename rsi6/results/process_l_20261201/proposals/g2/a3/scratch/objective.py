"""Development copy of the model of the objective (merged into the learner when it works)."""
from __future__ import annotations

import numpy as np

TINY = 1e-12
EXACT = 1e-7             # a model is exact when no answer's total is further from it than this, relative
MAX_TERMS = 4            # terms in the model of one total, at most
FEW_OPTIONS = 4          # where there are at most this many options, each option is a term of its own


def term_specs(P) -> list:
    """Candidate terms of the hard and soft totals of a complete answer: generic functions of the
    answer and of the arrays the view exposes. A term is a list (plain data): its family, then indices."""
    n, m = P.n_vars, P.n_opts
    va, oa = P.var_attr, P.opt_attr
    out = []
    for r, V in enumerate(P.var_opt):
        if V.shape == (n, m):
            out.append(["lin", r])
    for r, F in enumerate(P.var_var):
        if F.shape != (n, n):
            continue
        for s, D in enumerate(P.opt_opt):
            if D.shape == (m, m):
                out.append(["quad", r, s])
        out.append(["same", r])
        out.append(["differ", r])
    if P.ordered:
        for s, D in enumerate(P.opt_opt):
            if D.shape == (m, m):
                out.append(["chain", s])
                out.append(["close", s])
    out.append(["count"])
    for c in range(oa.shape[1]):
        out.append(["open", c])
    sources = [["va", k] for k in range(va.shape[1])] + [["vo", r] for r, V in enumerate(P.var_opt) if V.shape == (n, m)]
    for src in sources:
        for c in range(oa.shape[1]):
            out.append(["over", src[0], src[1], c])
    xs = [["one", 0]] + [["va", k] for k in range(va.shape[1])]
    us = [["oa", c] for c in range(oa.shape[1])] + ([["at", o] for o in range(m)] if m <= FEW_OPTIONS else [])
    for x in xs:
        for u in us:
            out.append(["prod", x[0], x[1], u[0], u[1]])
    return out


class Term:
    """One term on one problem: its arrays, its value for a complete answer, and the exact change of
    its value under every reassignment and every exchange (``Search``)."""

    def __init__(self, P, spec):
        n, m = P.n_vars, P.n_opts
        self.spec, self.family = spec, spec[0]
        self.n, self.m = n, m
        f = self.family
        if f in ("quad", "same", "differ", "chain", "close"):
            if f == "quad":
                F, D = np.asarray(P.var_var[spec[1]], float), np.asarray(P.opt_opt[spec[2]], float)
            elif f in ("same", "differ"):
                F = np.asarray(P.var_var[spec[1]], float)
                D = np.eye(m) if f == "same" else 1.0 - np.eye(m)
            else:
                D = np.asarray(P.opt_opt[spec[1]], float)
                F = np.zeros((n, n))
                if f == "chain":
                    F[np.arange(n - 1), np.arange(1, n)] = 1.0
                elif n > 1:
                    F[n - 1, 0] = 1.0
            self.F, self.D = F, D
            self.dF, self.dD = np.diag(F).copy(), np.diag(D).copy()
            Fo = F.copy()
            np.fill_diagonal(Fo, 0.0)
            self.Fo, self.Fs = Fo, Fo + Fo.T
            self.kind = "quad"
        elif f == "lin":
            self.V = np.asarray(P.var_opt[spec[1]], float)
            self.kind = "lin"
        elif f in ("count", "open"):
            self.u = np.ones(m) if f == "count" else np.asarray(P.opt_attr[:, spec[1]], float)
            self.kind = "open"
        elif f == "over":
            src, k, c = spec[1], spec[2], spec[3]
            if src == "va":
                self.W = np.repeat(np.asarray(P.var_attr[:, k], float)[:, None], m, axis=1)
            else:
                self.W = np.asarray(P.var_opt[k], float)
            self.cap = np.asarray(P.opt_attr[:, c], float)
            self.kind = "over"
        elif f == "prod":
            self.x = np.ones(n) if spec[1] == "one" else np.asarray(P.var_attr[:, spec[2]], float)
            if spec[3] == "oa":
                self.uo = np.asarray(P.opt_attr[:, spec[4]], float)
            else:
                self.uo = np.zeros(m)
                if spec[4] < m:
                    self.uo[spec[4]] = 1.0
            self.kind = "prod"
        else:
            raise ValueError("unknown term")

    def value(self, a: np.ndarray) -> float:
        k = self.kind
        if k == "quad":
            return float((self.F * self.D[np.ix_(a, a)]).sum())
        if k == "lin":
            return float(self.V[np.arange(self.n), a].sum())
        if k == "open":
            used = np.bincount(a, minlength=self.m) > 0
            return float(self.u @ used)
        if k == "over":
            load = np.bincount(a, weights=self.W[np.arange(self.n), a], minlength=self.m)
            return float(np.maximum(load - self.cap, 0.0).sum())
        return float(self.x @ self.uo[a])


def features(terms, a) -> np.ndarray:
    return np.array([t.value(a) for t in terms])


def fit(X, y, groups, max_terms=MAX_TERMS):
    """Forward selection of at most ``max_terms`` columns of ``X`` whose least-squares combination
    gives ``y`` exactly (relative to the size of ``y`` within each group). Returns
    ``(columns, coefficients)`` or ``None``."""
    N, T = X.shape
    size = np.zeros(N)
    for g in np.unique(groups):
        sel = groups == g
        size[sel] = np.abs(y[sel]).max()
    tol = EXACT * (size + np.abs(y).max() * 1e-3 + TINY)
    if np.all(np.abs(y) <= tol):
        return [], np.zeros(0)
    scale = np.sqrt((X * X).mean(axis=0))
    usable = [t for t in range(T) if scale[t] > TINY and np.all(np.isfinite(X[:, t]))]
    chosen = []
    for _ in range(max_terms):
        best, best_err = None, np.inf
        for t in usable:
            if t in chosen:
                continue
            cols = chosen + [t]
            A = X[:, cols] / scale[cols]
            coef, *_ = np.linalg.lstsq(A, y, rcond=None)
            err = float(np.square(A @ coef - y).sum())
            if err < best_err:
                best, best_err = t, err
        if best is None:
            return None
        chosen.append(best)
        A = X[:, chosen] / scale[chosen]
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        res = A @ coef - y
        if np.all(np.abs(res) <= tol):
            coef = coef / scale[chosen]
            # round coefficients that are whole or simple fractions, where that keeps the fit exact
            snapped = np.where(np.abs(coef * 4 - np.round(coef * 4)) < 1e-6 * np.maximum(1.0, np.abs(coef)), np.round(coef * 4) / 4, coef)
            if np.all(np.abs(X[:, chosen] @ snapped - y) <= tol):
                coef = snapped
            return chosen, coef
    return None


class Search:
    """Local search on a model of the objective: the hard total of a complete answer is the sum of
    its terms weighted by ``ch``, the soft total weighted by ``cs``. Moves: a variable takes another
    option (where that option has room), two variables exchange their options. Every change of the
    two totals is exact (under the model) and computed for all moves at once."""

    def __init__(self, P, terms, ch, cs):
        self.n, self.m = P.n_vars, P.n_opts
        self.terms = [(t, float(h), float(s)) for t, h, s in zip(terms, ch, cs) if h != 0.0 or s != 0.0]
        self.cap = None if P.capacity is None else np.asarray(P.capacity, dtype=np.int64)
        self.dom = None if P.domain is None else np.asarray(P.domain, dtype=bool)
        self.rows = np.arange(self.n)
        self.opts = np.arange(self.m)
        self.upper = np.triu(np.ones((self.n, self.n), dtype=bool), 1)
        self.moves = 0

    def reset(self, a):
        a = np.array(a, dtype=np.int64)
        self.a = a
        self.cnt = np.bincount(a, minlength=self.m)
        H = S = 0.0
        for t, h, s in self.terms:
            if t.kind == "quad":
                t.Out = t.Fo @ t.D[:, a].T
                t.In = t.Fo.T @ t.D[a, :]
            elif t.kind == "over":
                t.L = np.bincount(a, weights=t.W[self.rows, a], minlength=self.m)
            val = t.value(a)
            H += h * val
            S += s * val
        self.H, self.S = H, S

    def totals(self):
        return self.H, self.S

    def deltas(self, rows):
        """For the variables ``rows``: the change of the hard and the soft total if each took each
        option (``k x m``) and if each exchanged options with each variable (``k x n``)."""
        n, m, a = self.n, self.m, self.a
        ar = a[rows]
        k = len(rows)
        out = {}
        for key in ("h", "s"):
            out[key] = [np.zeros((k, m)), np.zeros((k, n))]
        for t, h, s in self.terms:
            if t.kind == "quad":
                cur = t.Out[self.rows, a] + t.In[self.rows, a]            # (n,)
                R = t.Out[rows] + t.In[rows] - cur[rows][:, None]
                B = (t.Out[:, ar] + t.In[:, ar]) - cur[:, None]            # (n, k): j to the option of row i
                if t.dF.any():
                    R = R + t.dF[rows][:, None] * (t.dD[None, :] - t.dD[ar][:, None])
                    B = B + t.dF[:, None] * (t.dD[ar][None, :] - t.dD[a][:, None])
                G = t.D[np.ix_(ar, a)]                                     # (k, n): D[a_i, a_j]
                GT = t.D[np.ix_(a, ar)].T                                  # (k, n): D[a_j, a_i]
                C = t.Fs[rows] * (G + GT - t.dD[ar][:, None] - t.dD[a][None, :])
                W = R[:, a] + B.T + C
            elif t.kind == "lin":
                V = t.V
                cur = V[self.rows, a]
                R = V[rows] - cur[rows][:, None]
                W = R[:, a] + (V[:, ar] - cur[:, None]).T
            elif t.kind == "prod":
                ua = t.uo[a]
                R = t.x[rows][:, None] * (t.uo[None, :] - ua[rows][:, None])
                W = (t.x[rows][:, None] - t.x[None, :]) * (ua[None, :] - ua[rows][:, None])
            elif t.kind == "open":
                e0 = t.u * (self.cnt == 0)
                e1 = t.u * (self.cnt == 1)
                R = e0[None, :] - e1[ar][:, None]
                R[np.arange(k), ar] = 0.0
                W = None
            else:                                                          # "over"
                L, cap, Wt = t.L, t.cap, t.W
                cur = np.maximum(L - cap, 0.0)
                w_cur = Wt[self.rows, a]
                lp = L[ar] - w_cur[rows]
                R = np.maximum(L[None, :] + Wt[rows] - cap[None, :], 0.0) - cur[None, :] + \
                    (np.maximum(lp - cap[ar], 0.0) - cur[ar])[:, None]
                R[np.arange(k), ar] = 0.0
                # i in rows (option p) and j (option q): p loses i and gains j, q loses j and gains i
                gain_p = Wt[:, ar].T                                       # (k, n): W[j, a_i]
                gain_q = Wt[rows][:, a]                                    # (k, n): W[i, a_j]
                W = np.maximum(lp[:, None] + gain_p - cap[ar][:, None], 0.0) - cur[ar][:, None] + \
                    np.maximum((L[a] - w_cur)[None, :] + gain_q - cap[a][None, :], 0.0) - cur[a][None, :]
            for key, coef in (("h", h), ("s", s)):
                if coef != 0.0:
                    out[key][0] += coef * R
                    if W is not None:
                        out[key][1] += coef * W
        return out["h"], out["s"]

    def masks(self, rows):
        a = self.a
        ar = a[rows]
        rm = ar[:, None] != self.opts[None, :]
        if self.cap is not None:
            rm &= (self.cnt < self.cap)[None, :]
        if self.dom is not None:
            rm &= self.dom[rows]
        sm = ar[:, None] != a[None, :]
        if self.dom is not None:
            sm &= self.dom[rows][:, a] & self.dom[:, ar].T
        return rm, sm

    def best(self, rows):
        """The best move of one of the variables ``rows`` under the model:
        ``(kind, i, x, dH, dS)``, or ``None`` if none of them improves."""
        (RH, WH), (RS, WS) = self.deltas(rows)
        rm, sm = self.masks(rows)
        eh = 1e-9 * (1.0 + abs(self.H))
        es = 1e-9 * (1.0 + abs(self.S))
        found = None
        for kind, DH, DS, mask in (("r", RH, RS, rm), ("s", WH, WS, sm)):
            if not mask.any():
                continue
            hv = np.where(mask, DH, np.inf)
            lo = hv.min()
            if lo < -eh:
                sel = mask & (DH <= lo + eh)
            else:
                sel = mask & (np.abs(DH) <= eh)
            sv = np.where(sel, DS, np.inf)
            idx = int(np.argmin(sv))
            r, x = divmod(idx, DS.shape[1])
            if not sel[r, x]:
                continue
            dh, ds = float(DH[r, x]), float(DS[r, x])
            if dh < -eh or ds < -es:
                if found is None or (dh < found[3] - eh) or (abs(dh - found[3]) <= eh and ds < found[4]):
                    found = (kind, int(rows[r]), int(x), dh, ds)
        return found

    def move(self, i, o):
        """Variable ``i`` takes option ``o``."""
        a = self.a
        p = int(a[i])
        for t, _, _ in self.terms:
            if t.kind == "quad":
                t.Out += t.Fo[:, i][:, None] * (t.D[:, o] - t.D[:, p])[None, :]
                t.In += t.Fo[i, :][:, None] * (t.D[o, :] - t.D[p, :])[None, :]
            elif t.kind == "over":
                t.L[p] -= t.W[i, p]
                t.L[o] += t.W[i, o]
        self.cnt[p] -= 1
        self.cnt[o] += 1
        a[i] = o

    def step(self, found):
        kind, i, x, dh, ds = found
        if kind == "r":
            self.move(i, x)
        else:
            p, q = int(self.a[i]), int(self.a[x])
            self.move(i, q)
            self.move(x, p)
        self.H += dh
        self.S += ds
        self.moves += 1

    def cost(self, k):
        """Work of one call of ``best`` on ``k`` variables, in elements handled."""
        return (len(self.terms) + 3) * 8 * k * (self.n + self.m) + 20000

    def move_cost(self):
        return sum(4 * self.n * self.m for t, _, _ in self.terms if t.kind == "quad") + 2000

    def reset_cost(self):
        return sum(2 * self.n * self.n * self.m // 8 + 4 * self.n * self.n for t, _, _ in self.terms if t.kind == "quad") \
            + 10 * len(self.terms) * self.n + 5000

    def descend(self, rng, budget, chunk):
        """Moves that improve, until none of any variable does or ``budget`` is spent. Returns the
        work spent and whether a local optimum was reached."""
        n = self.n
        spent, quiet = 0.0, 0
        order, pos = rng.permutation(n), 0
        while spent < budget:
            if pos >= n:
                order, pos = rng.permutation(n), 0
            rows = np.sort(order[pos:pos + chunk])
            pos += chunk
            found = self.best(rows)
            spent += self.cost(len(rows))
            if found is None:
                quiet += len(rows)
                if quiet >= n:
                    return spent, True
                continue
            quiet = 0
            self.step(found)
            spent += self.move_cost()
        return spent, False

    def kick(self, rng, count):
        """``count`` random moves (any change of the totals is computed exactly)."""
        n = self.n
        done = 0
        for _ in range(4 * count):
            if done >= count:
                break
            i = int(rng.integers(n))
            rows = np.array([i])
            (RH, WH), (RS, WS) = self.deltas(rows)
            rm, sm = self.masks(rows)
            choices = [("r", x) for x in np.flatnonzero(rm[0])] + [("s", x) for x in np.flatnonzero(sm[0])]
            if not choices:
                continue
            kind, x = choices[int(rng.integers(len(choices)))]
            dh, ds = (float(RH[0, x]), float(RS[0, x])) if kind == "r" else (float(WH[0, x]), float(WS[0, x]))
            self.step((kind, i, int(x), dh, ds))
            done += 1
        return 4 * count * self.cost(1)


def lex_less(k1, k2, eh, es):
    return k1[0] < k2[0] - eh or (abs(k1[0] - k2[0]) <= eh and k1[1] < k2[1] - es)


def improve(search, a, rng, budget, chunk, kick=3):
    """Descent from ``a``, then kicks and descents while the budget lasts. Returns the best answer
    under the model, its model totals, and the work spent."""
    search.reset(a)
    spent = search.reset_cost()
    used, _ = search.descend(rng, budget - spent, chunk)
    spent += used
    best_a, best_k = search.a.copy(), search.totals()
    while spent < budget:
        spent += search.kick(rng, kick)
        used, _ = search.descend(rng, budget - spent, chunk)
        spent += used
        k = search.totals()
        eh, es = 1e-9 * (1 + abs(best_k[0])), 1e-9 * (1 + abs(best_k[1]))
        if lex_less(k, best_k, eh, es):
            best_a, best_k = search.a.copy(), k
        elif lex_less(best_k, k, eh, es):
            search.reset(best_a)
            spent += search.reset_cost()
    return best_a, best_k, spent
