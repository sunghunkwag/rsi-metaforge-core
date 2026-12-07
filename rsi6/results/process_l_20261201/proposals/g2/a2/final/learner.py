"""The learner, as a subclass of the incumbent (``g1a_s2``).

Without a capability the learner answers exactly as the incumbent does (the calls go to the parent
class). What changes is what is acquired from the training problems and what is done with it.

Assignment form.

* **A model of the objective, learned.** Before the incumbent's search for the weights of a policy,
  a few answers of every training problem are evaluated (random well-formed answers and small
  changes of them: at most ``MODEL_SHARE`` of the units, and only four problems' worth if nothing is
  explained by then). The two cost totals (hard, soft) are explained by generic terms computed from
  the exposed arrays only (``_makers``): the options in use (counted, or weighed by an option
  attribute); the count and the attribute sum of the variables on an option (few options); the
  cost of a variable on its option (``var_opt``, or a variable attribute times an option
  attribute); ``var_var`` times ``opt_opt``, times "same option", or times "these two options";
  the amount by which the load of an option (a count, a variable attribute, a ``var_opt`` matrix)
  exceeds an option attribute; the largest load and the sum of squared loads; the largest cost
  of a variable on its option; and, where the variables are ordered, ``opt_opt`` between
  neighbours and from the last to the first. Terms are chosen one at a time while they reduce the
  largest error of the differences of totals within a problem (what is constant in a problem
  does not matter). A total's model is kept only if it reproduces every evaluated total exactly,
  also when fitted on either half of the problems and checked on the other.
* **Its use on a new problem.** The answer constructed the incumbent's way is checked against the
  model on two evaluated small changes of it. Where both totals have a model, it is searched
  without units: the exact changes of both totals for every reassignment and every exchange are
  computed from the arrays, the best change is made, and so on; where none improves, an equal one
  that gathers the load on fewer options (where the soft total counts the options in use) or
  levels it (where it is the largest load); where the soft total is a path through the options,
  reversals of stretches, several at once where they lie apart. Then restarts from small random
  changes of the best answer, while the allowance of array work lasts (``WORK``, ``WORK_UNIT``)
  and until ``STALL`` restarts bring nothing. The answer found is evaluated once more and kept
  only if its totals are those predicted and it is better. Where one total only has a model, the
  changes it says improve that total (or add no violation) are evaluated, in random order, and
  the first that improves the answer is made.
* **Nothing learned is no longer a step back.** Where the incumbent's search learns nothing, the
  incumbent answers as untrained (a short list of four, no fast constructor). This learner answers
  as with a capability that holds the starting weights, the control's way, with the incumbent's
  trial deciding further constructions (none where the objective has a model).

The capability holds the fitted parts (``weights``, ``alts``: the policies; ``model``: the model of
the objective) and the switches the incumbent already had (``extra``, ``rebuild``), and the starting
weights (``start``). ``controls`` returns the capabilities of the control: starting weights, no
second policy, no model, every switch each way.

Prediction form: as the incumbent.
"""
from __future__ import annotations

import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner import learner as base
from rsi6.learner.proposed import g1a_s2 as inc

TINY = 1e-12
STRICT = False           # for the tools: let unexpected exceptions through
MODEL_SHARE = 0.04       # the part of the training units the answers for the model may take
MODEL_ANSWERS = 6        # evaluated answers per training problem for the model
MODEL_TERMS = 6          # terms one total may use
SMALL = 4                # options up to which counts and attribute sums per option are terms
QUAD_MAX = 1500          # variables up to which products of matrices are terms
LOAD_MAX = 4.0e6         # variables times options up to which loads of options are terms
EXACT = 1e-7             # relative error up to which a model counts as exact
WORK = 3.0e7             # the computing allowance of the search on a model, in array elements, per problem
WORK_UNIT = 3000.0       # ... and at most this many per unit of the problem's meter left
REVERSE = True           # reversals of a stretch, where the soft total is the length of a path through the options
GATHER = True            # equal changes that gather the load, where the soft total counts the options in use
STALL = 4                # restarts of the search on a model without a better answer, before it stops
GUIDED = True            # with a model of one total only: let it choose the changes that are evaluated
GUIDED_RANDOM = True     # ... in random order (True) or best first
RETRY = False            # changes that did not improve are tried again after the answer changed
SEARCH_MAX = 4.0e6       # variables times variables (or options) up to which a model is searched


def _key(totals, P) -> tuple:
    """Hard violations first, then the soft total (detail groups are not part of the cost)."""
    return (float(totals[P.hard].sum()), float(totals[~P.hard & ~P.detail].sum()))


# ---- the terms of a model of the objective ---------------------------------------------------------
class Term:
    """One generic term: its value for a complete answer, and its exact change for every
    reassignment (``n x m``) and every exchange of two variables (``n x n``, ``None``: no change)."""

    name = ""
    swaps = True

    def value(self, p, cnt):
        raise NotImplementedError

    def reassign(self, p, cnt, cache):
        raise NotImplementedError

    def swap(self, p, cnt, cache):
        return None

    def cost(self, n, m):
        """Array elements one computation of both changes touches, roughly."""
        return 4.0 * n * m + (6.0 * n * n if self.swaps else 0.0)


class Used(Term):
    """Options in use, each weighed by ``w`` (ones: their number)."""

    swaps = False

    def __init__(self, name, w):
        self.name, self.w = name, np.asarray(w, dtype=float)

    def value(self, p, cnt):
        return float(self.w @ (cnt > 0))

    def reassign(self, p, cnt, cache):
        return (self.w * (cnt == 0))[None, :] - (self.w[p] * (cnt[p] == 1))[:, None]


class OnOption(Term):
    """The sum of ``x`` over the variables on option ``o`` (``x`` ones: their count)."""

    def __init__(self, name, x, o):
        self.name, self.x, self.o = name, np.asarray(x, dtype=float), int(o)

    def value(self, p, cnt):
        return float(self.x @ (p == self.o))

    def reassign(self, p, cnt, cache):
        m = len(cnt)
        return self.x[:, None] * ((np.arange(m) == self.o)[None, :].astype(float) - (p == self.o)[:, None])

    def swap(self, p, cnt, cache):
        on = (p == self.o).astype(float)
        return (self.x[:, None] - self.x[None, :]) * (on[None, :] - on[:, None])

    def cost(self, n, m):
        return 3.0 * n * m + 4.0 * n * n


class Pair(Term):
    """The cost ``V[i, a_i]`` of every variable on its option."""

    def __init__(self, name, V):
        self.name, self.V = name, np.asarray(V, dtype=float)

    def value(self, p, cnt):
        return float(self.V[np.arange(len(p)), p].sum())

    def reassign(self, p, cnt, cache):
        return self.V - self.V[np.arange(len(p)), p][:, None]

    def swap(self, p, cnt, cache):
        Vp = self.V[:, p]
        d = np.diag(Vp)
        return Vp + Vp.T - d[:, None] - d[None, :]


class Quad(Term):
    """``sum_kl F[k, l] * D[a_k, a_l]``: the products of a matrix over the variables and one over the options.
    ``D`` ``None`` stands for "the same option" (the identity). A sparse ``F`` with one entry per row and per
    column at most and none on the diagonal (neighbours in an order) is handled without matrix products."""

    def __init__(self, name, F, D, m):
        self.name = name
        self.F = np.asarray(F, dtype=float)
        self.FT = self.F.T
        self.D = np.eye(m) if D is None else np.asarray(D, dtype=float)
        n = len(self.F)
        self.dF = np.diag(self.F).copy()
        self.sparse = False
        if not self.dF.any() and np.count_nonzero(self.F) <= 2 * n:
            r, c = np.nonzero(self.F)
            if len(np.unique(r)) == len(r) and len(np.unique(c)) == len(c):
                self.sparse = True
                self.r, self.c, self.w = r, c, self.F[r, c]
        self.diagD = np.diag(self.D).copy()

    def _M(self, p, cache):
        key = ("M", id(self.D))
        if key not in cache:
            cache[key] = self.D[np.ix_(p, p)]
        return cache[key]

    def value(self, p, cnt):
        if self.sparse:
            return float(self.w @ self.D[p[self.r], p[self.c]])
        return float((self.F * self.D[np.ix_(p, p)]).sum())

    def reassign(self, p, cnt, cache):
        n, m = len(p), self.D.shape[0]
        M = self._M(p, cache)
        if self.sparse:
            T = np.zeros((n, m))
            T[self.r] += self.w[:, None] * self.D[:, p[self.c]].T
            T[self.c] += self.w[:, None] * self.D[p[self.r], :]
            here = self.w * M[self.r, self.c]
            b = np.bincount(self.r, weights=here, minlength=n) + np.bincount(self.c, weights=here, minlength=n)
            return T - b[:, None]
        Y = self.D[:, p].T                                    # Y[l, o] = D[o, a_l]
        Z = self.D[p, :]                                      # Z[k, o] = D[a_k, o]
        T = self.F @ Y + self.FT @ Z
        FM = self.F * M
        dM = np.diag(M)
        T -= (FM.sum(axis=1) + FM.sum(axis=0))[:, None]
        if self.dF.any():                                     # the diagonal of F: the variable with itself
            T -= self.dF[:, None] * (Y + Z)
            T += (2.0 * self.dF * dM)[:, None]
            T += self.dF[:, None] * (self.diagD[None, :] - dM[:, None])
        return T

    def swap(self, p, cnt, cache):
        n = len(p)
        M = self._M(p, cache)
        if self.sparse:
            A = np.zeros((n, n))
            B = np.zeros((n, n))
            A[self.r] = self.w[:, None] * M[:, self.c].T
            B[self.c] = self.w[:, None] * M[self.r, :]
            here = self.w * M[self.r, self.c]
            rc = np.bincount(self.r, weights=here, minlength=n) + np.bincount(self.c, weights=here, minlength=n)
        else:
            A = self.F @ M.T
            B = self.FT @ M
            FM = self.F * M
            rc = FM.sum(axis=1) + FM.sum(axis=0)
        F, FT = self.F, self.FT
        dF, dM = self.dF, np.diag(M)
        MT = M.T
        out = A + A.T + B + B.T - rc[:, None] - rc[None, :]
        # the entries among i and j were counted above with the old positions of the other one
        out -= (dF[:, None] - FT) * (MT - dM[:, None]) + (F - dF[None, :]) * (dM[None, :] - M) \
            + (dF[:, None] - F) * (M - dM[:, None]) + (FT - dF[None, :]) * (dM[None, :] - MT)
        out += dF[:, None] * (dM[None, :] - dM[:, None]) + F * (MT - M) + FT * (M - MT) + dF[None, :] * (dM[:, None] - dM[None, :])
        return out

    def cost(self, n, m):
        if self.sparse:
            return 8.0 * n * m + 30.0 * n * n
        return 6.0 * n * m + 30.0 * n * n + (2.0 * n * n * m + 2.0 * n * n * n) / 8.0


class Over(Term):
    """``sum_o max(0, load_o - cap_o)``: the load of an option, from ``X[i, o]`` of the variables on it, above
    ``cap``."""

    def __init__(self, name, X, cap):
        self.name, self.X, self.cap = name, np.asarray(X, dtype=float), np.asarray(cap, dtype=float)

    def _load(self, p, cnt, cache):
        key = ("L", id(self.X))
        if key not in cache:
            cache[key] = np.bincount(p, weights=self.X[np.arange(len(p)), p], minlength=len(cnt))
        return cache[key]

    def value(self, p, cnt):
        L = np.bincount(p, weights=self.X[np.arange(len(p)), p], minlength=len(cnt))
        return float(np.maximum(L - self.cap, 0.0).sum())

    def reassign(self, p, cnt, cache):
        n = len(p)
        L = self._load(p, cnt, cache)
        over = np.maximum(L - self.cap, 0.0)
        add = np.maximum(L[None, :] + self.X - self.cap[None, :], 0.0) - over[None, :]
        mine = self.X[np.arange(n), p]
        rem = np.maximum(L[p] - mine - self.cap[p], 0.0) - over[p]
        return add + rem[:, None]

    def swap(self, p, cnt, cache):
        L = self._load(p, cnt, cache)
        G = self.X[:, p]                                  # G[k, l]: what variable k weighs on the option of l
        d = np.diag(G)
        Lp, cp = L[p], self.cap[p]
        over = np.maximum(Lp - cp, 0.0)
        to_i = G.T - d[:, None]                           # the option of i: gains j, loses i
        to_j = G - d[None, :]                             # the option of j: gains i, loses j
        out = np.maximum(Lp[:, None] + to_i - cp[:, None], 0.0) - over[:, None] \
            + np.maximum(Lp[None, :] + to_j - cp[None, :], 0.0) - over[None, :]
        return np.where(p[:, None] == p[None, :], 0.0, out)

    def cost(self, n, m):
        return 6.0 * n * m + 12.0 * n * n


class Square(Term):
    """``sum_o load_o ** 2``: how unevenly the load (``X[i, o]`` of the variables on an option) is spread."""

    def __init__(self, name, X):
        self.name, self.X = name, np.asarray(X, dtype=float)

    def value(self, p, cnt):
        L = np.bincount(p, weights=self.X[np.arange(len(p)), p], minlength=len(cnt))
        return float(L @ L)

    def reassign(self, p, cnt, cache):
        n, m = len(p), len(cnt)
        mine = self.X[np.arange(n), p]
        L = np.bincount(p, weights=mine, minlength=m)
        return 2.0 * self.X * L[None, :] + self.X * self.X - (2.0 * mine * L[p] - mine * mine)[:, None]

    def swap(self, p, cnt, cache):
        n, m = len(p), len(cnt)
        mine = self.X[np.arange(n), p]
        L = np.bincount(p, weights=mine, minlength=m)
        Xp = self.X[:, p]
        d1, d2 = Xp.T - mine[:, None], Xp - mine[None, :]
        Lp = L[p]
        out = 2.0 * Lp[:, None] * d1 + d1 * d1 + 2.0 * Lp[None, :] * d2 + d2 * d2
        return np.where(p[:, None] == p[None, :], 0.0, out)

    def cost(self, n, m):
        return 8.0 * n * m + 14.0 * n * n


def _top3(x):
    """The indices and values of the three largest entries (``-1`` and ``-inf`` where there are fewer)."""
    order = np.argsort(-x, kind="stable")[:3]
    idx = np.full(3, -1, dtype=np.int64)
    val = np.full(3, -np.inf)
    idx[:len(order)] = order
    val[:len(order)] = x[order]
    return idx, val


class MostPair(Term):
    """The largest cost ``V[i, a_i]`` of a variable on its option."""

    def __init__(self, name, V):
        self.name, self.V = name, np.asarray(V, dtype=float)

    def value(self, p, cnt):
        return float(self.V[np.arange(len(p)), p].max())

    def reassign(self, p, cnt, cache):
        n = len(p)
        v = self.V[np.arange(n), p]
        idx, val = _top3(v)
        rest = np.where(np.arange(n) == idx[0], val[1], val[0])
        return np.maximum(rest[:, None], self.V) - val[0]

    def swap(self, p, cnt, cache):
        n = len(p)
        v = self.V[np.arange(n), p]
        idx, val = _top3(v)
        k = np.arange(n)
        hit1 = (k == idx[0])[:, None] | (k == idx[0])[None, :]
        hit2 = (k == idx[1])[:, None] | (k == idx[1])[None, :]
        rest = np.where(~hit1, val[0], np.where(~hit2, val[1], val[2]))
        Vp = self.V[:, p]
        return np.maximum(np.maximum(rest, Vp), Vp.T) - val[0]

    def cost(self, n, m):
        return 4.0 * n * m + 14.0 * n * n


class MostLoad(Term):
    """The largest load of an option, from ``X[i, o]`` of the variables on it."""

    def __init__(self, name, X):
        self.name, self.X = name, np.asarray(X, dtype=float)

    def value(self, p, cnt):
        return float(np.bincount(p, weights=self.X[np.arange(len(p)), p], minlength=len(cnt)).max())

    def reassign(self, p, cnt, cache):
        n, m = len(p), len(cnt)
        mine = self.X[np.arange(n), p]
        L = np.bincount(p, weights=mine, minlength=m)
        idx, val = _top3(L)
        hit1 = (p == idx[0])[:, None] | (np.arange(m) == idx[0])[None, :]
        hit2 = (p == idx[1])[:, None] | (np.arange(m) == idx[1])[None, :]
        rest = np.where(~hit1, val[0], np.where(~hit2, val[1], val[2]))
        out = np.maximum(np.maximum(rest, (L[p] - mine)[:, None]), L[None, :] + self.X)
        return out - val[0]

    def swap(self, p, cnt, cache):
        n, m = len(p), len(cnt)
        mine = self.X[np.arange(n), p]
        L = np.bincount(p, weights=mine, minlength=m)
        idx, val = _top3(L)
        hit1 = (p == idx[0])[:, None] | (p == idx[0])[None, :]
        hit2 = (p == idx[1])[:, None] | (p == idx[1])[None, :]
        rest = np.where(~hit1, val[0], np.where(~hit2, val[1], val[2]))
        Xp = self.X[:, p]
        left = (L[p] - mine)[:, None] + Xp.T                   # the option of i: loses i, gains j
        right = (L[p] - mine)[None, :] + Xp                   # the option of j: loses j, gains i
        out = np.maximum(np.maximum(rest, left), right) - val[0]
        return np.where(p[:, None] == p[None, :], 0.0, out)

    def cost(self, n, m):
        return 8.0 * n * m + 16.0 * n * n


def _terms(P, only=None) -> list:
    """The candidate terms of a problem, in the order in which they are preferred (``only``: those named)."""
    makers = _makers(P)
    if only is not None:
        want = set(only)
        makers = [(name, make) for name, make in makers if name in want]
    return [make() for _, make in makers]


def _makers(P) -> list:
    """``(name, maker)`` of every candidate term of a problem. Which terms there are depends on the shapes of
    the exposed arrays only."""
    n, m = P.n_vars, P.n_opts
    oa, va = P.opt_attr, P.var_attr
    makers = [("used", lambda: Used("used", np.ones(m)))]
    for c in range(oa.shape[1]):
        makers.append((f"used{c}", lambda c=c: Used(f"used{c}", oa[:, c])))
    for r, V in enumerate(P.var_opt):
        if V.shape == (n, m):
            makers.append((f"pair{r}", lambda r=r, V=V: Pair(f"pair{r}", V)))
    if m <= SMALL:
        for o in range(m):
            makers.append((f"count{o}", lambda o=o: OnOption(f"count{o}", np.ones(n), o)))
        for c in range(va.shape[1]):
            for o in range(m):
                makers.append((f"attr{c}on{o}", lambda c=c, o=o: OnOption(f"attr{c}on{o}", va[:, c], o)))
    if n <= QUAD_MAX:
        hollow = {}

        def off(r, F):
            """``F`` without its diagonal, made once."""
            if r not in hollow:
                hollow[r] = F - np.diag(np.diag(F)) if np.diag(F).any() else F
            return hollow[r]
        for r, F in enumerate(P.var_var):
            if F.shape != (n, n):
                continue
            for s, D in enumerate(P.opt_opt):
                if D.shape == (m, m):
                    makers.append((f"quad{r}x{s}", lambda r=r, s=s, F=F, D=D: Quad(f"quad{r}x{s}", F, D, m)))
            makers.append((f"same{r}", lambda r=r, F=F: Quad(f"same{r}", off(r, F), None, m)))
            if m <= SMALL:                                    # the pairs of variables on two given options
                for o1 in range(m):
                    for o2 in range(m):
                        def pick(r=r, F=F, o1=o1, o2=o2):
                            E = np.zeros((m, m))
                            E[o1, o2] = 1.0
                            return Quad(f"link{r}on{o1}and{o2}", off(r, F), E, m)
                        makers.append((f"link{r}on{o1}and{o2}", pick))
        if P.ordered and n > 1:
            def chain(s, D):
                F = np.zeros((n, n))
                F[np.arange(n - 1), np.arange(1, n)] = 1.0
                return Quad(f"chain{s}", F, D, m)

            def ring(s, D):
                F = np.zeros((n, n))
                F[n - 1, 0] = 1.0
                return Quad(f"ring{s}", F, D, m)
            for s, D in enumerate(P.opt_opt):
                if D.shape == (m, m):
                    makers.append((f"chain{s}", lambda s=s, D=D: chain(s, D)))
                    if n > 2:
                        makers.append((f"ring{s}", lambda s=s, D=D: ring(s, D)))
    if n * m <= LOAD_MAX:
        loads = [("one", lambda: np.broadcast_to(np.ones(1), (n, m)))]
        for c in range(va.shape[1]):
            loads.append((f"attr{c}", lambda c=c: np.broadcast_to(va[:, c][:, None], (n, m))))
        for r, V in enumerate(P.var_opt):
            if V.shape == (n, m):
                loads.append((f"pair{r}", lambda V=V: V))
        for c in range(oa.shape[1]):
            for label, X in loads:
                makers.append((f"over{label}by{c}", lambda c=c, label=label, X=X: Over(f"over{label}by{c}", X(), oa[:, c])))
        for label, X in loads:                                # objectives that are the largest of their terms
            makers.append((f"most{label}", lambda label=label, X=X: MostLoad(f"most{label}", X())))
        for label, X in loads:                                # ... or how evenly the load is spread
            makers.append((f"square{label}", lambda label=label, X=X: Square(f"square{label}", X())))
        if va.shape[1] * oa.shape[1] <= 16:                   # an attribute of the variable times one of its option
            for c in range(va.shape[1]):
                for d in range(oa.shape[1]):
                    makers.append((f"times{c}by{d}", lambda c=c, d=d: Pair(f"times{c}by{d}", np.outer(va[:, c], oa[:, d]))))
        for r, V in enumerate(P.var_opt):
            if V.shape == (n, m):
                makers.append((f"worst{r}", lambda r=r, V=V: MostPair(f"worst{r}", V)))
    return makers


def _values(terms, p, m) -> np.ndarray:
    cnt = np.bincount(p, minlength=m)
    return np.array([t.value(p, cnt) for t in terms], dtype=float)


def _select(X, y, tol):
    """Terms (columns of ``X``) chosen one at a time while they reduce the largest error, and their
    coefficients; ``None`` if no choice of up to ``MODEL_TERMS`` terms reproduces ``y`` within ``tol``."""
    if float(np.abs(y).max(initial=0.0)) <= tol:
        return [], []
    live = [k for k in range(X.shape[1]) if float(np.abs(X[:, k]).max(initial=0.0)) > TINY]
    chosen, last = [], math.inf
    for _ in range(MODEL_TERMS):
        best = None
        for k in live:
            if k in chosen:
                continue
            cols = chosen + [k]
            coef = np.linalg.lstsq(X[:, cols], y, rcond=None)[0]
            err = float(np.abs(y - X[:, cols] @ coef).max())
            if best is None or err < best[0] - 1e-12 * (1.0 + abs(best[0])):
                best = (err, k, coef)
        if best is None or not best[0] < last * (1.0 - 1e-9):
            return None
        last = best[0]
        chosen.append(best[1])
        if best[0] <= tol:
            return chosen, [float(x) for x in best[2]]
    return None


def _random_answer(P, rng):
    """A well-formed answer drawn at random (the most constrained variables first), or ``None``."""
    n, m = P.n_vars, P.n_opts
    cap, dom = P.capacity, P.domain
    a = np.full(n, -1, dtype=np.int64)
    used = np.zeros(m, dtype=np.int64)
    order = rng.permutation(n)
    if dom is not None:
        order = order[np.argsort(dom[order].sum(axis=1), kind="stable")]
    for i in order:
        free = np.ones(m, dtype=bool) if cap is None else used < cap
        if dom is not None:
            free = free & dom[i]
        idx = np.flatnonzero(free)
        if len(idx) == 0:
            return None
        o = int(idx[int(rng.integers(len(idx)))])
        a[i] = o
        used[o] += 1
    return a if P.well_formed(a) else None


def _moves(P, a, k, rng):
    """``a`` after ``k`` random well-formed reassignments or exchanges (fewer if few are possible)."""
    n, m = P.n_vars, P.n_opts
    cap, dom = P.capacity, P.domain
    b = a.copy()
    cnt = np.bincount(b, minlength=m)
    done = tries = 0
    while done < k and tries < 20 * k + 20:
        tries += 1
        i = int(rng.integers(n))
        if rng.random() < 0.5:
            o = int(rng.integers(m))
            if o == b[i] or (cap is not None and cnt[o] >= cap[o]) or (dom is not None and not dom[i, o]):
                continue
            cnt[b[i]] -= 1
            cnt[o] += 1
            b[i] = o
        else:
            j = int(rng.integers(n))
            if b[i] == b[j] or (dom is not None and not (dom[i, b[j]] and dom[j, b[i]])):
                continue
            b[i], b[j] = b[j], b[i]
        done += 1
    return b


class Model:
    """A fitted model, made ready for one problem: the terms it uses and their weights in the two totals."""

    def __init__(self, P, spec):
        names = list(dict.fromkeys(list(spec["hard"]) + list(spec["soft"])))
        by = {t.name: t for t in _terms(P, names)} if names else {}
        if any(nm not in by for nm in names):
            raise KeyError("a term of the model does not exist here")
        self.terms = [by[nm] for nm in names]
        self.wh = np.array([float(spec["hard"].get(nm, 0.0)) for nm in names])
        self.ws = np.array([float(spec["soft"].get(nm, 0.0)) for nm in names])
        self.exact = (spec.get("hard_exact", True), spec.get("soft_exact", True))
        self.P = P
        self.loop = None
        live = [(t, wh, ws) for t, wh, ws in zip(self.terms, self.wh, self.ws) if wh != 0.0 or ws != 0.0]
        if P.ordered and P.domain is None and live and all(wh == 0.0 for _, wh, _ in live):
            # the soft total is the length of a path through the options (and back to the first): reversing a
            # stretch changes two of its steps only, if the steps are alike both ways
            chains = [t for t, _, _ in live if t.name.startswith("chain")]
            if len(chains) == 1 and all(t.name in (chains[0].name, "ring" + chains[0].name[5:]) for t, _, _ in live):
                weights = {t.name: ws for t, _, ws in live}
                D = chains[0].D
                ring = len(live) == 2
                if np.allclose(D, D.T) and (not ring or abs(weights[chains[0].name] - weights["ring" + chains[0].name[5:]]) <= 1e-9 *
                                           (1.0 + abs(weights[chains[0].name]))):
                    self.loop = (D, float(weights[chains[0].name]), ring)
        # where the soft total counts the options in use, equal changes may gather the load on fewer options (the
        # load of a term that limits it, or the count of the variables); where it is the largest load, level it
        self.gather = None                                    # (load, +1 to gather it or -1 to level it)
        if any(isinstance(t, Used) and w > 0.0 for t, w in zip(self.terms, self.ws)):
            over = [t for t, wh, ws in zip(self.terms, self.wh, self.ws) if isinstance(t, Over) and (wh > 0.0 or ws > 0.0)]
            self.gather = (over[0].X if over else np.broadcast_to(np.ones(1), (P.n_vars, P.n_opts)), 1.0)
        else:
            most = [t for t, w in zip(self.terms, self.ws) if isinstance(t, MostLoad) and w > 0.0]
            if most:
                self.gather = (most[0].X, -1.0)

    def totals(self, p):
        v = _values(self.terms, p, self.P.n_opts)
        return float(self.wh @ v), float(self.ws @ v)

    def changes(self, p, cnt, want_reassign, want_swap):
        """Changes of the two totals: ``(RH, RS)`` for reassignments, ``(WH, WS)`` for exchanges."""
        n, m = self.P.n_vars, self.P.n_opts
        cache = {}
        RH = RS = WH = WS = None
        if want_reassign:
            RH, RS = np.zeros((n, m)), np.zeros((n, m))
        if want_swap:
            WH, WS = np.zeros((n, n)), np.zeros((n, n))
        for t, wh, ws in zip(self.terms, self.wh, self.ws):
            if wh == 0.0 and ws == 0.0:
                continue
            if want_reassign:
                R = t.reassign(p, cnt, cache)
                if wh != 0.0:
                    RH += wh * R
                if ws != 0.0:
                    RS += ws * R
            if want_swap and t.swaps:
                W = t.swap(p, cnt, cache)
                if W is not None:
                    if wh != 0.0:
                        WH += wh * W
                    if ws != 0.0:
                        WS += ws * W
        return RH, RS, WH, WS

    def reversals(self, p):
        """The change of the soft total for reversing the stretch ``i..j`` of the order (``i < j``)."""
        D, w, ring = self.loop
        n = len(p)
        before, after = np.roll(p, 1), np.roll(p, -1)
        A = D[before][:, p] - D[before, p][:, None]           # the step into position i now comes from the option of j
        B = D[p][:, after] - D[p, after][None, :]             # the step out of position j now leaves from the option of i
        if not ring:
            A[0, :] = 0.0
            B[:, n - 1] = 0.0
        return w * (A + B)

    def cost(self, want_reassign, want_swap):
        """Array elements one computation of the changes and the choice among them touches, roughly."""
        n, m = self.P.n_vars, self.P.n_opts
        total = 0.0
        for t in self.terms:
            c = t.cost(n, m)
            if not want_swap:
                c -= 6.0 * n * n if t.swaps else 0.0
            total += max(c, 2.0 * n * m) + 5.0e3
        return total + (14.0 * n * n if want_swap else 0.0) + (10.0 * n * m if want_reassign else 0.0) + 1.0e4


class Learner(inc.Learner):
    def __init__(self, version: dict):
        super().__init__(version)

    # ---- the control -----------------------------------------------------------------------------
    @staticmethod
    def controls(capability, problem=None) -> list:
        """The capabilities of the control: this learner's way of answering with starting values only (the
        starting weights, no second policy, no model of the objective), every switch each way. In the
        prediction form there is none (the control answers as untrained)."""
        if not capability or capability.get("kind") != "assign":
            return []
        out = []
        for extra in sorted({0, int(inc.EXTRA)}):
            for rebuild in (False, True):
                out.append(dict(capability, weights=dict(capability.get("start", capability["weights"])), alts=[], model=None,
                                learned=True, extra=extra, rebuild=rebuild))
        return out

    # ---- acquiring, the assignment form ----------------------------------------------------------
    def _acquire_assign(self, problems, rng, memory):
        try:
            model, mrep = self._fit_model(problems)
        except BudgetExhausted:
            model, mrep = None, {"failed": "the budget ended while answers were evaluated"}
        except (ValueError, IndexError, KeyError, TypeError, ArithmeticError, np.linalg.LinAlgError, MemoryError):
            if STRICT:
                raise
            model, mrep = None, {"failed": "an exception was raised"}
        capability, report = super()._acquire_assign(problems, rng, memory)
        v = self.v
        lay0 = base.Layout(problems[0], v)
        start = lay0.prior(v)
        recalled = self._recall(problems[0], memory) if (v["transfer.on"] and memory.get("entries")) else None
        if recalled is not None:
            start = (1.0 - v["transfer.blend"]) * start + v["transfer.blend"] * lay0.vector(recalled)
        if "fast" not in capability:
            # nothing was learned: answer as with a capability that holds the starting weights (the control's
            # way), not as untrained; whether further constructions pay is tried as the incumbent tries it
            layouts = [base.Layout(P, v) for P in problems]
            quick = [self._quick(P, lay) for P, lay in zip(problems, layouts)]
            fast = all(q is not None for q in quick)
            extra = 0
            full = model is not None and model.get("hard_exact") and model.get("soft_exact")
            if fast and not full:                             # with an exact model no further constructions are made
                try:
                    extra = self._start_trial(problems, layouts, quick, start, rng, report)
                except BudgetExhausted:
                    report["failed"] = report.get("failed") or "decide: the budget ended inside the trial"
                except (ValueError, IndexError, KeyError, TypeError, ArithmeticError):
                    if STRICT:
                        raise
            capability = {"kind": "assign", "weights": lay0.weights(start), "learned": False, "fast": bool(fast),
                          "shortlist": 1 if fast else int(v["shortlist"]), "alts": [],
                          "rebuild": all(P.start_answer is not None for P in problems), "extra": int(extra)}
        capability["start"] = lay0.weights(start)
        capability["model"] = model
        if model is not None and model.get("hard_exact") and model.get("soft_exact"):
            capability["extra"] = 0                           # the search on the model does better with the units than more constructions
        report["model"] = mrep
        return capability, report

    def _start_trial(self, problems, layouts, quick, start, rng, report) -> int:
        """The incumbent's trial of further constructions, under the starting weights."""
        lay0 = layouts[0]
        costs = np.array([self._cost(P, 1) for P in problems])

        def roll(i, theta, seed, keep=None):
            lay = layouts[i]
            th = theta if lay.names == lay0.names else lay.vector(dict(zip(lay0.names, theta.tolist())))
            try:
                totals, answer = quick[i].run(th, np.random.default_rng(seed))
            except (ValueError, IndexError):
                return (inc.BAD, inc.BAD)
            if keep is not None:
                keep.append(answer)
            return _key(totals, problems[i])

        return self._trial(problems, list(range(len(problems))), costs, start, roll, rng, report)

    def _fit_model(self, problems):
        """A model of the hard and the soft total from generic terms, or ``None``; and a report. The answers of
        the first four problems decide whether the rest are evaluated at all."""
        meter = problems[0].meter
        allowance = MODEL_SHARE * meter.left()
        rep = {"answers": 0, "problems": 0}
        common = None                                         # the terms every problem has
        for P in problems:
            here = [name for name, _ in _makers(P)]
            common = here if common is None else [name for name in common if name in set(here)]
        names = common or []
        if not names:
            rep["failed"] = "no terms"
            return None, rep
        chance = np.random.default_rng(len(problems) * 7919 + problems[0].n_vars)   # its own: the search's draws stay as they were
        per = max(2, min(MODEL_ANSWERS, int(allowance / max(1.0, sum(P.n_vars for P in problems)))))
        rows, hard, soft, group = [], [], [], []
        spent = 0.0
        for g, P in enumerate(problems):
            terms = _terms(P, names)
            if [t.name for t in terms] != names:
                continue
            if spent + per * P.n_vars > allowance:
                break
            got = []
            first = second = None
            for k in range(per):
                if k in (0, 1, 4):
                    a = _random_answer(P, chance)
                    if a is None:
                        break
                    if k == 0:
                        first = a
                    elif k == 1:
                        second = a
                else:
                    a = _moves(P, first if k in (2, 3) else second, {2: 1, 3: 3, 5: 2}.get(k, 2), chance)
                if not P.well_formed(a):
                    continue
                key = _key(P.evaluate(a), P)
                spent += P.n_vars
                got.append((_values(terms, a, P.n_opts), key))
            if len(got) < 2:
                continue
            for vals, key in got:
                rows.append(vals)
                hard.append(key[0])
                soft.append(key[1])
                group.append(g)
            rep["problems"] += 1
            if rep["problems"] == 4 and len(problems) > 4:   # nothing explained on four problems: no more units for it
                X, gr = np.array(rows), np.array(group)
                if not self._useful([self._explain(X, np.array(y), gr) for y in (hard, soft)]):
                    break
        rep["answers"] = len(rows)
        if rep["problems"] < 2:
            rep["failed"] = "too few answers"
            return None, rep
        X, group = np.array(rows), np.array(group)
        found = [self._explain(X, np.array(y), group) for y in (hard, soft)]
        spec = {"hard": {}, "soft": {}}
        for label, got in zip(("hard", "soft"), found):
            if got is not None:
                spec[label] = {names[k]: c for k, c in zip(*got)}
        exact = [got is not None for got in found]
        rep["exact"] = exact
        rep["terms"] = {"hard": spec["hard"], "soft": spec["soft"]}
        if not self._useful(found):
            rep["failed"] = "no total is explained exactly"
            return None, rep
        spec["hard_exact"], spec["soft_exact"] = bool(exact[0]), bool(exact[1])
        return spec, rep

    @staticmethod
    def _useful(found) -> bool:
        """Both totals explained, or one of them by at least one term."""
        return all(got is not None for got in found) or any(got is not None and len(got[0]) > 0 for got in found)

    @staticmethod
    def _explain(X, y, group):
        """Terms and coefficients that reproduce ``y`` exactly within every problem, or ``None``. The choice
        is made on all problems and checked by fitting on either half and predicting the other."""
        Xc, yc = X.copy(), y.copy()
        for g in np.unique(group):
            on = group == g
            Xc[on] -= Xc[on].mean(axis=0)
            yc[on] -= yc[on].mean()
        tol = EXACT * (float(np.abs(y).max(initial=0.0)) + float(np.abs(yc).max(initial=0.0))) + 1e-9
        got = _select(Xc, yc, tol)
        if got is None:
            return None
        cols, coef = got
        if not cols:
            return got
        groups = np.unique(group)
        if len(groups) >= 4:
            half = np.isin(group, groups[::2])
            for a, b in ((half, ~half), (~half, half)):
                c = np.linalg.lstsq(Xc[a][:, cols], yc[a], rcond=None)[0]
                if float(np.abs(yc[b] - Xc[b][:, cols] @ c).max()) > tol:
                    return None
        return cols, coef

    # ---- answering, the assignment form ----------------------------------------------------------
    def _apply_assign(self, capability, P, rng):
        if capability and capability.get("kind") == "assign" and "fast" in capability and not capability.get("learned"):
            capability = dict(capability, learned=True)      # starting weights, answered the fast way (the control's)
        return super()._apply_assign(capability, P, rng)

    def _improve(self, capability, P, rng, best, best_key):
        spec = (capability or {}).get("model")
        if spec and best is not None and P.n_vars > 1:
            try:
                got = self._on_model(spec, P, rng, np.asarray(best, dtype=np.int64), best_key)
            except BudgetExhausted:
                return best
            except (ValueError, IndexError, KeyError, TypeError, ArithmeticError, np.linalg.LinAlgError, MemoryError):
                if STRICT:
                    raise
                got = None
            if got is not None:
                best, best_key, finished = got
                if finished:
                    return best
        return super()._improve(capability, P, rng, best, best_key)

    def _on_model(self, spec, P, rng, best, best_key):
        """The search on a model of the objective. ``(answer, key, finished)``, or ``None`` where the model does
        not hold here or cannot be searched. ``finished``: nothing is left for the incumbent's random changes."""
        n, m = P.n_vars, P.n_opts
        if n * n > SEARCH_MAX or n * m > SEARCH_MAX or not P.well_formed(best):
            return None
        model = Model(P, spec)
        hard_ok, soft_ok = model.exact
        full = hard_ok and soft_ok
        if not (full or (GUIDED and len(spec["soft" if soft_ok else "hard"]) > 0)):
            return None
        allowance = min(WORK, WORK_UNIT * max(P.meter.left() - 3.0 * n, 0.0))
        if full and 3.0 * model.cost(True, True) > allowance:
            return None                                       # not even a few steps: the units go the incumbent's way
        # the model must hold on this problem: two small changes of the answer, evaluated
        h0, s0 = model.totals(best)
        for k in (1, 3):
            q = _moves(P, best, k, rng)
            if np.array_equal(q, best):
                continue
            if P.meter.left() < 2 * n + 1:
                return None
            key = _key(P.evaluate(q), P)
            h, s = model.totals(q)
            if (hard_ok and not self._same(best_key[0] + h - h0, key[0])) or \
                    (soft_ok and not self._same(best_key[1] + s - s0, key[1])):
                return None
            if key < best_key:
                best, best_key = q, key
                h0, s0 = h, s
        if full:
            return self._descend_all(model, P, rng, best, best_key, allowance)
        return self._guided(model, P, rng, best, best_key)

    @staticmethod
    def _same(a, b) -> bool:
        return abs(a - b) <= 1e-6 * (1.0 + abs(a) + abs(b))

    @staticmethod
    def _ahead(h, s, h2, s2) -> bool:
        """``(h, s)`` better than ``(h2, s2)``, hard first, beyond rounding."""
        if h < h2 - 1e-9 * (1.0 + abs(h2)):
            return True
        return abs(h - h2) <= 1e-9 * (1.0 + abs(h2)) and s < s2 - 1e-9 * (1.0 + abs(s2))

    def _descend_all(self, model, P, rng, best, best_key, allowance):
        """Descents on an exact model, restarted from small random changes of the best answer while the
        allowance lasts; the answer found is evaluated once more."""
        n, m = P.n_vars, P.n_opts
        cap, dom = P.capacity, P.domain
        reusable = cap is None or int(cap.max()) > 1 or m > n
        spent = [0.0]

        def descend(p, h, s):
            p = p.copy()
            while spent[0] < allowance:
                if model.loop is not None and REVERSE:        # reversals first, several apart at once
                    spent[0] += 14.0 * n * n
                    tol_s = 1e-9 * (1.0 + abs(s))
                    done, ds = self._reverse(model, p, tol_s)
                    if done:
                        s += ds
                        continue
                cnt = np.bincount(p, minlength=m)
                want_r = reusable and (cap is None or bool((cnt < cap).any()))
                spent[0] += model.cost(want_r, True)
                RH, RS, WH, WS = model.changes(p, cnt, want_r, True)
                tol_h, tol_s = 1e-9 * (1.0 + abs(h)), 1e-9 * (1.0 + abs(s))
                masks = self._masks(p, cnt, cap, dom, want_r, True, m)
                move = self._pick(masks, RH, RS, WH, WS, tol_h, tol_s)
                if move is None and model.gather is not None and GATHER:
                    spent[0] += 12.0 * n * (n + m)
                    move = self._flat(masks, model.gather[0], model.gather[1], p, m, RH, RS, WH, WS, tol_h, tol_s)
                if move is None:
                    return p, h, s, True
                kind, i, j, dh, ds = move
                if kind == 0:
                    p[i] = j
                else:
                    p[i], p[j] = p[j], p[i]
                h, s = h + dh, s + ds
            return p, h, s, False

        p, h, s, settled = descend(best, best_key[0], best_key[1])
        top = (best.copy(), best_key[0], best_key[1])
        if self._ahead(h, s, top[1], top[2]):
            top = (p.copy(), h, s)
        rounds = stall = 0
        while settled and spent[0] < allowance and stall < STALL:
            rounds += 1
            stall += 1
            k = int(rng.integers(2, max(3, n // 8) + 1))
            q = _moves(P, top[0], k, rng)
            ht, st = model.totals(top[0])
            hq, sq = model.totals(q)
            p, h, s, settled = descend(q, top[1] + hq - ht, top[2] + sq - st)
            if self._ahead(h, s, top[1], top[2]):
                top = (p.copy(), h, s)
                stall = 0
        self.trace = {"model": True, "rounds": rounds, "work": float(spent[0])}
        if np.array_equal(top[0], best) or P.meter.left() < n + 1:
            return best, best_key, True
        key = _key(P.evaluate(top[0]), P)
        if not (self._same(key[0], top[1]) and self._same(key[1], top[2])):
            return None                                       # the model does not hold here after all
        if key < best_key:
            return top[0], key, True
        return best, best_key, True

    @staticmethod
    def _reverse(model, p, tol_s):
        """Reversals of stretches of the order that shorten the path, the best first and then every one that
        lies apart from those already made (their changes add up); in place. ``(made any, change)``."""
        n = len(p)
        V = model.reversals(p)
        ok = np.triu(np.ones((n, n), dtype=bool), 1)
        ring = model.loop[2]
        if ring:
            ok[0, n - 1] = False
        vv = np.where(ok, V, np.inf).ravel()
        good = np.flatnonzero(vv < -tol_s)
        if len(good) == 0:
            return False, 0.0
        if len(good) > 64:
            good = good[np.argpartition(vv[good], 63)[:64]]
        good = good[np.argsort(vv[good], kind="stable")]
        made, total = [], 0.0
        for t in good:
            i, j = int(t // n), int(t % n)
            if made and ring and (i == 0 or j == n - 1):
                continue                                      # a stretch at the ends meets the step back to the first
            if any(not (j + 2 <= a or b + 2 <= i) for a, b in made):
                continue
            made.append((i, j))
            total += float(vv[t])
        for i, j in made:
            p[i:j + 1] = p[i:j + 1][::-1].copy()
        return True, total

    @staticmethod
    def _masks(p, cnt, cap, dom, want_r, want_w, m):
        """Which reassignments and which exchanges (``i < j``) are well formed."""
        n = len(p)
        ok_r = ok_w = None
        if want_r:
            ok_r = np.ones((n, m), dtype=bool)
            ok_r[np.arange(n), p] = False
            if cap is not None:
                ok_r &= (cnt < cap)[None, :]
            if dom is not None:
                ok_r &= dom
        if want_w:
            ok_w = np.triu(np.ones((n, n), dtype=bool), 1) & (p[:, None] != p[None, :])
            if dom is not None:
                ok_w &= dom[:, p] & dom[:, p].T
        return ok_r, ok_w

    @staticmethod
    def _pick(masks, RH, RS, WH, WS, tol_h, tol_s):
        """The best change by the two totals (hard first), or ``None`` if none improves."""
        best = None
        for kind, ok, DH, DS in ((0, masks[0], RH, RS), (1, masks[1], WH, WS)):
            if ok is None or DH is None or not ok.any():
                continue
            hh = np.where(ok, DH, np.inf)
            low = float(hh.min())
            if low < -tol_h:
                sel = ok & (DH <= low + tol_h)
            else:
                sel = ok & (np.abs(DH) <= tol_h)
                if not sel.any():
                    continue
            ss = np.where(sel, DS, np.inf)
            idx = np.unravel_index(int(np.argmin(ss)), ss.shape)
            if not low < -tol_h and not float(ss[idx]) < -tol_s:
                continue
            cand = (float(DH[idx]), float(DS[idx]), kind, int(idx[0]), int(idx[1]))
            if best is None or (cand[0] < best[0] - tol_h) or (abs(cand[0] - best[0]) <= tol_h and cand[1] < best[1]):
                best = cand
        if best is None:
            return None
        dh, ds, kind, i, j = best
        return kind, i, j, dh, ds

    @staticmethod
    def _flat(masks, X, sign, p, m, RH, RS, WH, WS, tol_h, tol_s):
        """Where no change improves: the change that keeps both totals and, with ``sign`` +1, gathers the load
        (``X``) most on the fuller options (where the soft total counts the options in use, so that the
        emptier ones can empty), with ``sign`` -1, levels it most (where the soft total is the largest load)."""
        n = len(p)
        L = np.bincount(p, weights=X[np.arange(n), p], minlength=m)
        mine = X[np.arange(n), p]
        best, gain = None, 1e-9 * (1.0 + float(L @ L))
        if masks[0] is not None and RH is not None:
            G = sign * (2.0 * X * L[None, :] + X * X - (2.0 * mine * L[p] - mine * mine)[:, None])
            sel = masks[0] & (np.abs(RH) <= tol_h) & (np.abs(RS) <= tol_s)
            if sel.any():
                gg = np.where(sel, G, -np.inf)
                idx = np.unravel_index(int(np.argmax(gg)), gg.shape)
                if float(gg[idx]) > gain:
                    best, gain = (0, int(idx[0]), int(idx[1]), float(RH[idx]), float(RS[idx])), float(gg[idx])
        if masks[1] is not None and WH is not None:
            Xp = X[:, p]
            d = np.diag(Xp)
            d1, d2 = Xp.T - d[:, None], Xp - d[None, :]
            Lp = L[p]
            G = sign * (2.0 * Lp[:, None] * d1 + d1 * d1 + 2.0 * Lp[None, :] * d2 + d2 * d2)
            sel = masks[1] & (np.abs(WH) <= tol_h) & (np.abs(WS) <= tol_s)
            if sel.any():
                gg = np.where(sel, G, -np.inf)
                idx = np.unravel_index(int(np.argmax(gg)), gg.shape)
                if float(gg[idx]) > gain:
                    best = (1, int(idx[0]), int(idx[1]), float(WH[idx]), float(WS[idx]))
        return best

    def _guided(self, model, P, rng, best, best_key):
        """Where only one total has an exact model: the changes it says improve that total (or, for a model of
        the hard total, add no violation) are evaluated, best first (in random order where they are alike),
        and the first that improves the answer is made; until the units end or no such change is left."""
        n, m = P.n_vars, P.n_opts
        cap, dom = P.capacity, P.domain
        hard_ok, soft_ok = model.exact
        reusable = cap is None or int(cap.max()) > 1 or m > n
        tried = set()
        while P.meter.left() >= n + 1:
            cnt = np.bincount(best, minlength=m)
            want_r = reusable and (cap is None or bool((cnt < cap).any()))
            RH, RS, WH, WS = model.changes(best, cnt, want_r, True)
            parts = []
            masks = self._masks(best, cnt, cap, dom, want_r, True, m)
            for kind, D in ((0, RS if soft_ok else RH), (1, WS if soft_ok else WH)):
                if D is None or masks[kind] is None:
                    continue
                ok = masks[kind].copy()
                if soft_ok:
                    ok &= D < -1e-9 * (1.0 + abs(best_key[1]))
                else:
                    ok &= D <= 1e-9 * (1.0 + abs(best_key[0]))
                where = np.flatnonzero(ok.ravel())
                if len(where):
                    width = D.shape[1]
                    parts.append((kind, where // width, where % width, D.ravel()[where]))
            if not parts:
                break
            kinds = np.concatenate([np.full(len(x[1]), x[0]) for x in parts])
            first = np.concatenate([x[1] for x in parts])
            second = np.concatenate([x[2] for x in parts])
            score = np.concatenate([x[3] for x in parts])
            if GUIDED_RANDOM:
                score = rng.random(len(score))
            else:
                score = score + 1e-9 * (1.0 + np.abs(score).max()) * rng.random(len(score))
            take = min(len(score), 4 * n)
            order = np.argpartition(score, take - 1)[:take] if take < len(score) else np.arange(len(score))
            order = order[np.argsort(score[order], kind="stable")]
            moved = False
            for t in order:
                kind, i, j = int(kinds[t]), int(first[t]), int(second[t])
                sig = (kind, i, j, int(best[i]), int(best[j]) if kind else -1)
                if sig in tried:
                    continue
                tried.add(sig)
                if P.meter.left() < n + 1:
                    break
                q = best.copy()
                if kind == 0:
                    q[i] = j
                else:
                    q[i], q[j] = q[j], q[i]
                key = _key(P.evaluate(q), P)
                if key < best_key:
                    best, best_key, moved = q, key, True
                    if RETRY:
                        tried = set()                         # the answer changed: what failed before may hold now
                    break
            if not moved:
                break
        return best, best_key, False
