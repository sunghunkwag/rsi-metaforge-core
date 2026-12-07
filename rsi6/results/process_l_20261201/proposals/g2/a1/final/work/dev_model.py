"""Development copy of the model part (terms, fit, search); merged into learner.py when it works."""
from __future__ import annotations

import numpy as np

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
            cells += CELL * (8.0 * n * m + 6.0 * r * n) + 4.0 * OVERHEAD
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
        self.work += CELL * 14.0 * n * n + 3.0 * OVERHEAD
        return D, A

    # ---- the search ----------------------------------------------------------------------------
    def tolerance(self, D=None):
        scale = np.abs(self.val) + 1.0
        if D is not None and D.size:
            scale = scale + 1e-3 * np.abs(D).reshape(2, -1).max(axis=1)
        return 1e-9 * scale

    @staticmethod
    def lexmin(D, A, eps):
        """The allowed entry that lowers the hard cost most and, among those, the soft cost most:
        ``(dh, ds, flat index)``, or ``None``."""
        if not A.any():
            return None
        h = np.where(A, D[0], np.inf)
        low = float(h.min())
        near = A & (D[0] <= low + eps[0])
        s = np.where(near, D[1], np.inf)
        j = int(np.argmin(s))
        return float(D[0].flat[j]), float(D[1].flat[j]), j

    @staticmethod
    def gains(dh, ds, eps) -> bool:
        return dh < -eps[0] or (dh <= eps[0] and ds < -eps[1])

    def rows(self):
        if self.n <= ROWS:
            return self.idx
        return np.sort(self.rng.choice(self.n, size=ROWS, replace=False))

    def step(self) -> bool:
        """Make the best move if it lowers the cost; ``False`` at a local optimum."""
        rows = self.rows()
        Dre, Are, Dsw, Asw = self.scan(rows)
        eps = self.tolerance(Dsw)
        best = None
        if self.can_reassign():
            got = self.lexmin(Dre, Are, eps)
            if got is not None and self.gains(got[0], got[1], eps):
                best = ("re", got)
        got = self.lexmin(Dsw, Asw, eps)
        if got is not None and self.gains(got[0], got[1], eps) and (best is None or (got[0], got[1]) < best[1][:2]):
            best = ("sw", got)
        if self.obj.turnable and self.n >= 4:
            Dt, At = self.turns()
            got = self.lexmin(Dt, At, eps)
            if got is not None and self.gains(got[0], got[1], eps) and (best is None or (got[0], got[1]) < best[1][:2]):
                best = ("tu", got)
        if best is None:
            return False
        kind, (dh, ds, j) = best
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


def search(walk, limit, kick_size):
    """Descent, then kicks and descents while the work allows: the best answer found and its
    model cost."""
    walk.descend(limit)
    walk.val = walk.obj.value(walk.a)
    best_a, best_v = walk.a.copy(), walk.val.copy()
    while walk.work < limit:
        walk.kick(kick_size)
        walk.descend(limit)
        walk.val = walk.obj.value(walk.a)
        eps = walk.tolerance()
        if better(walk.val, best_v, eps):
            best_a, best_v = walk.a.copy(), walk.val.copy()
        elif better(best_v, walk.val, eps):
            walk.reset(best_a, best_v)
    return best_a, best_v
