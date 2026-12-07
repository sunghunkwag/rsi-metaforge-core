"""The learner, as a subclass of the incumbent (``rsi6.learner.proposed.g1a_s2``).

What is new: in the assignment form the learner also acquires a *model of the objective*, and a new
problem is answered by a local search on that model where it holds.

Acquiring. The incumbent's search for the weights of a policy runs unchanged (the same random numbers,
the same units), but every complete answer it constructs is kept with its totals (up to ``KEEP`` per
training problem; they come for free). With the units the search left, ``SCATTER`` random or
perturbed answers of each training problem are evaluated besides. The hard total and the soft total
of all these answers are then fitted, by forward selection of at most ``MODEL_TERMS`` terms, on
generic terms of an answer ``a`` computed from the arrays a view exposes:

* ``sum_i var_opt[i, a_i]``; ``sum_i x_i u[a_i]`` for ``x`` a variable attribute or one, ``u`` an
  option attribute or (with at most ``FEW_OPTIONS`` options) the indicator of one option; a constant;
* ``sum_ij var_var[i, j] D[a_i, a_j]`` with ``D`` an ``opt_opt`` or a relation of two options (the
  same, another, the distance of their indices, later, right after, last-to-first; with few options
  each pair of options); for ordered variables ``sum_k opt_opt[a_k, a_k+1]`` and the closing pair;
* the number of options in use and the sum of an option attribute over them; the load of an option
  (a variable attribute or ``var_opt`` summed over its variables) above an option attribute; the
  largest load of any option.

A model is kept only where the selected terms give every total of every training problem exactly
(``EXACT``), and where a search on it, tried on ``TRIED`` training problems, reaches well-formed
answers whose real totals (one evaluation each) are the ones the model says. The trials also decide
whether kicks between descents are worth their computing time (not where the search improved no
kept answer at all).

Answering with a model. After the incumbent's constructions, the best answer is improved by a local
search on the model: every change of both totals under every move is exact, moves are a variable to
another option and the exchange of two variables' options (the reversal of a segment where the model
holds only consecutive pairs of a permutation), the best move of a batch of variables is taken,
moves that change no total gather variables into fuller options where options in use are counted
and even out loads where the largest load counts, random kicks separate descents. Its work is
counted in estimated nanoseconds (no clock) and capped at ``SEARCH_TIME`` microseconds per variable;
no unit is spent on it. Its result is evaluated once and replaces the constructed answer only if the
real totals agree with the model and are better. The random changes of the incumbent are left out
there (at a local optimum of an exact model no single change can improve). Where the model does not
give the totals of the constructed answer of this problem, the incumbent's random changes follow as
before.

The untrained answer and the answer when nothing was learned are the learner's own way of answering
with starting values (the incumbent's ``_apply_learned`` with the starting weights): an improvement
that needs nothing from the training instances is in the untrained answer as well.

The capability holds the fitted weights (``weights``, ``alts``), the fitted model (``model``: terms,
coefficients of the hard and the soft total, and the flag ``kicks`` the trials set), and the
switches ``fast``, ``shortlist``, ``rebuild`` and ``extra``. ``Learner.controls`` builds the
capabilities with starting values only (no fitted weights, no model) for every setting of the
switches. The prediction form, the trial of further constructions (``_trial``, which reads the
incumbent module's constants) and everything else are the incumbent's.
"""
from __future__ import annotations

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner import learner as base
from rsi6.learner.proposed import g1a_s2 as inc

Quick = inc.Quick        # the incumbent's fast constructor (named here for the tools)
TINY = 1e-12
STEP_FACTOR = 1.6        # construction steps while acquiring, as a multiple of the incumbent's own
STEP_ORDERED = 1.3       # the same where the variables have an order (the incumbent's steps are lighter there)
CONFIRM_SHARE = 0.3      # the part of the units and of the steps that confirmations of moves may take
TOLERANCE = 0.01         # a move may lose this much, relative, on the fit problems together and still be made
BAD = 1e300              # the key of a construction that could not be finished
EXTRA = 6                # further constructions on a new problem, where they paid while acquiring
WOBBLE = 0.3             # the relative change of every weight in such a construction
STRICT = False           # for the tools: let unexpected exceptions through
COST_POWER = 0.5         # a training problem is drawn in proportion to its cost to the power of minus this
ACTIVE = 6.0             # descriptors whose weights one candidate policy changes, on average
TRACE = False            # for the tools: put every mean of the search into the report
# the model of the objective
MODEL = True             # for the tools: False learns no model
MODEL_TERMS = 6          # terms in the model of one total, at most
EXACT = 1e-7             # a model must give every total to this, relative to the largest total of the problem
KEEP = 8                 # constructed answers kept per training problem for the fit
SCATTER = 4              # random or perturbed answers evaluated per training problem for the fit
TRIED = 3                # training problems on which a search on the model is tried before it is kept
FEW_OPTIONS = 4          # where there are at most this many options, "at option o" is a term of its own
LARGEST = 2000           # no terms over pairs of variables where there are more variables or options than this
# relations of two options that weigh a pair of variables (``var_var``) where no ``opt_opt`` does: the same option,
# another option, the distance of their indices, the first after the second, the second right after the first,
# the first the last and the second the first
RELATIONS = ("same", "differ", "gap", "later", "next", "wrap")
FEATURES = 6e7           # operations of the terms' values on the answers of one training problem, at most
SEARCH_TIME = 80.0       # operations of the search on a new problem: this many microseconds per variable
BATCH = 64               # variables whose moves one step of the search compares, at most
KICK = 3                 # random moves between two descents
QUIET = 30               # descents without an improvement after which the search stops
QUIET_TRIED = 12         # the same in a search tried on a training problem
FORCE_KICKS = None       # for the tools: True or False overrides what the trials found
SIDEWAYS = True          # moves that change no total: gather variables (options in use count), even out loads (a peak counts)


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


def _fill(P, rng, a=None) -> np.ndarray:
    """A complete answer from a partial one (or from nothing), without any evaluation: the
    variables with the fewest options first, each to the option with the most room left. Where
    no option is left, a variable that can go elsewhere makes room."""
    n, m = P.n_vars, P.n_opts
    a = np.full(n, -1, dtype=np.int64) if a is None else np.array(a, dtype=np.int64)
    used = np.bincount(a[a >= 0], minlength=m)
    cap, dom = P.capacity, P.domain
    todo = np.flatnonzero(a < 0)
    if dom is not None and len(todo) > 1:
        todo = todo[np.argsort(dom[todo].sum(axis=1), kind="stable")]
    for i in todo:
        free = np.ones(m, dtype=bool) if cap is None else used < cap
        if dom is not None:
            free = free & dom[i]
        idx = np.flatnonzero(free)
        if len(idx):
            room = 1e-9 * rng.random(len(idx)) if cap is None else (cap[idx] - used[idx]) + 1e-9 * rng.random(len(idx))
            o = int(idx[int(np.argmax(room))])
        else:
            o = -1
            mine = np.arange(m) if dom is None else np.flatnonzero(dom[i])
            for o1 in mine:                                  # move someone out of an option this variable may take
                for u in np.flatnonzero(a == o1):
                    other = used < cap
                    if dom is not None:
                        other = other & dom[u]
                    other = np.flatnonzero(other)
                    if len(other):
                        a[u] = int(other[0])
                        used[other[0]] += 1
                        used[o1] -= 1
                        o = int(o1)
                        break
                if o >= 0:
                    break
            if o < 0:                                        # nothing helps: the answer will not be well formed
                o = int(mine[0]) if len(mine) else 0
        a[i] = o
        used[o] += 1
    return a


def _scatter(P, rng) -> np.ndarray:
    """A random complete answer: the variables in random order, each to a random option that is
    still free and in its domain (a careful filling where none is)."""
    n, m = P.n_vars, P.n_opts
    a = np.full(n, -1, dtype=np.int64)
    used = np.zeros(m, dtype=np.int64)
    for i in rng.permutation(n):
        free = np.ones(m, dtype=bool) if P.capacity is None else used < P.capacity
        if P.domain is not None:
            free = free & P.domain[i]
        idx = np.flatnonzero(free)
        if not len(idx):
            return _fill(P, rng, a)
        o = int(idx[int(rng.integers(len(idx)))])
        a[i] = o
        used[o] += 1
    return a


def _change(P, kind: str, i: int, j: int, a: np.ndarray, rng):
    """One elementary change of a complete answer, as the incumbent makes them: variable ``i``
    takes another option, or ``i`` and ``j`` exchange theirs. ``None`` if not well formed."""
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
    else:
        if b[i] == b[j]:
            return None
        b[i], b[j] = b[j], b[i]
        if P.domain is not None and not (P.domain[i, b[i]] and P.domain[j, b[j]]):
            return None
    return b


# ---- the model of the objective ----------------------------------------------------------------

def term_specs(P) -> list:
    """The candidate terms of the hard and soft totals of a complete answer ``a``: generic
    functions of ``a`` and of the arrays the view exposes. A term is plain data: a family, then
    indices into the arrays."""
    n, m = P.n_vars, P.n_opts
    va, oa = P.var_attr, P.opt_attr
    vo = [r for r, V in enumerate(P.var_opt) if V.shape == (n, m)]
    oo = [s for s, D in enumerate(P.opt_opt) if D.shape == (m, m)]
    out = [["lin", r] for r in vo]
    pairs = max(n, m) <= LARGEST                         # terms over pairs of variables hold n x n tables
    for r, F in enumerate(P.var_var):
        if F.shape == (n, n) and pairs:
            out += [["quad", r, s] for s in oo]
            out += [[f, r] for f in RELATIONS]
            if m <= FEW_OPTIONS:                             # the first at option o and the second at option o'
                out += [["both", r, o1, o2] for o1 in range(m) for o2 in range(m)]
    if P.ordered and pairs:
        for s in oo:
            out += [["chain", s], ["close", s]]
    out.append(["one"])
    out.append(["count"])
    out += [["open", c] for c in range(oa.shape[1])]
    sources = [["va", k] for k in range(va.shape[1])] + [["vo", r] for r in vo]
    for src in sources:
        out += [["over", src[0], src[1], c] for c in range(oa.shape[1])]
        out.append(["peak", src[0], src[1]])
    xs = [["one", 0]] + [["va", k] for k in range(va.shape[1])]
    us = [["oa", c] for c in range(oa.shape[1])] + ([["at", o] for o in range(m)] if m <= FEW_OPTIONS else [])
    for x in xs:
        out += [["prod", x[0], x[1], u[0], u[1]] for u in us]
    return out


class Term:
    """One term on one problem: its arrays, its value for a complete answer and, for ``Search``,
    what it needs to give the exact change of its value under every move."""

    def __init__(self, P, spec):
        n, m = P.n_vars, P.n_opts
        self.spec, self.family, self.n, self.m = spec, spec[0], n, m
        f = self.family
        if f in ("quad", "both", "chain", "close") or f in RELATIONS:
            self.kind = "quad"
            if f == "quad":
                self.F, self.D = np.asarray(P.var_var[spec[1]], float), np.asarray(P.opt_opt[spec[2]], float)
            elif f == "both":
                self.F = np.asarray(P.var_var[spec[1]], float)
                self.D = np.zeros((m, m))
                if spec[2] < m and spec[3] < m:
                    self.D[spec[2], spec[3]] = 1.0
            elif f in RELATIONS:
                self.F = np.asarray(P.var_var[spec[1]], float)
                o = np.arange(m, dtype=float)
                self.D = {"same": lambda: np.eye(m), "differ": lambda: 1.0 - np.eye(m),
                          "gap": lambda: np.abs(o[:, None] - o[None, :]), "later": lambda: (o[:, None] > o[None, :]).astype(float),
                          "next": lambda: np.eye(m, k=1), "wrap": lambda: np.eye(m, k=1 - m)}[f]()
            else:
                self.D = np.asarray(P.opt_opt[spec[1]], float)
                self.F = None                                # built when a search needs it
            if (self.F is not None and self.F.shape != (n, n)) or self.D.shape != (m, m):
                raise ValueError("a term does not fit the problem")
        elif f == "lin":
            self.kind, self.V = "lin", np.asarray(P.var_opt[spec[1]], float)
            if self.V.shape != (n, m):
                raise ValueError("a term does not fit the problem")
        elif f == "one":                                     # a constant: no move changes it
            self.kind = "prod"
            self.x, self.uo = np.zeros(n), np.zeros(m)
        elif f in ("count", "open"):
            self.kind = "open"
            self.u = np.ones(m) if f == "count" else np.asarray(P.opt_attr[:, spec[1]], float)
        elif f in ("over", "peak"):
            self.kind = f
            if spec[1] == "va":
                w = np.asarray(P.var_attr[:, spec[2]], float)
                self.W = np.broadcast_to(w[:, None], (n, m))      # the same load on every option, without a copy
            else:
                self.W = np.asarray(P.var_opt[spec[2]], float)
            self.cap = np.asarray(P.opt_attr[:, spec[3]], float) if f == "over" else np.zeros(m)
            if self.W.shape != (n, m) or self.cap.shape != (m,):
                raise ValueError("a term does not fit the problem")
        elif f == "prod":
            self.kind = "prod"
            self.x = np.ones(n) if spec[1] == "one" else np.asarray(P.var_attr[:, spec[2]], float)
            if spec[3] == "oa":
                self.uo = np.asarray(P.opt_attr[:, spec[4]], float)
            else:
                self.uo = np.zeros(m)
                if spec[4] < m:
                    self.uo[spec[4]] = 1.0
        else:
            raise ValueError("unknown term")

    def value(self, a: np.ndarray) -> float:
        k, f = self.kind, self.family
        if f == "one":
            return 1.0
        if f == "chain":
            return float(self.D[a[:-1], a[1:]].sum())
        if f == "close":
            return float(self.D[a[-1], a[0]]) if self.n > 1 else 0.0
        if k == "quad":
            return float((self.F * self.D[np.ix_(a, a)]).sum())
        if k == "lin":
            return float(self.V[np.arange(self.n), a].sum())
        if k == "open":
            return float(self.u @ (np.bincount(a, minlength=self.m) > 0))
        if k in ("over", "peak"):
            load = np.bincount(a, weights=self.W[np.arange(self.n), a], minlength=self.m)
            return float(np.maximum(load - self.cap, 0.0).sum()) if k == "over" else float(load.max())
        return float(self.x @ self.uo[a])

    def work(self) -> float:
        """Operations of one ``value``."""
        if self.kind == "quad" and self.family not in ("chain", "close"):
            return 4.0 * self.n * self.n
        return 4.0 * self.n + self.m

    def prepare(self):
        """The matrices a search needs (built once)."""
        if self.kind != "quad" or hasattr(self, "Fs"):
            return
        n = self.n
        if self.F is None:
            self.F = np.zeros((n, n))
            if self.family == "chain":
                self.F[np.arange(n - 1), np.arange(1, n)] = 1.0
            elif n > 1:
                self.F[n - 1, 0] = 1.0
        self.dF, self.dD = np.diag(self.F).copy(), np.diag(self.D).copy()
        Fo = self.F.copy()
        np.fill_diagonal(Fo, 0.0)
        self.Fo, self.Fs = Fo, Fo + Fo.T


def fit_total(X, y, groups):
    """Forward selection of at most ``MODEL_TERMS`` columns of ``X`` whose least-squares
    combination gives ``y`` exactly (to ``EXACT`` relative to the largest ``|y|`` of the same
    problem). Returns ``(columns, coefficients)``, or ``None`` where no such combination is found."""
    N, T = X.shape
    size = np.zeros(N)
    for g in np.unique(groups):
        sel = groups == g
        size[sel] = np.abs(y[sel]).max()
    tol = EXACT * (size + 1e-3 * np.abs(y).max() + TINY)
    if np.all(np.abs(y) <= tol):
        return [], np.zeros(0)
    scale = np.sqrt((X * X).mean(axis=0))
    usable = [t for t in range(T) if scale[t] > TINY and bool(np.all(np.isfinite(X[:, t])))]
    chosen = []
    for _ in range(min(MODEL_TERMS, max(1, N // 5))):
        best, best_err = None, np.inf
        for t in usable:
            if t in chosen:
                continue
            cols = chosen + [t]
            A = X[:, cols] / scale[cols]
            coef = np.linalg.lstsq(A, y, rcond=None)[0]
            err = float(np.square(A @ coef - y).sum())
            if err < best_err:
                best, best_err = t, err
        if best is None:
            return None
        chosen.append(best)
        A = X[:, chosen] / scale[chosen]
        coef = np.linalg.lstsq(A, y, rcond=None)[0]
        if np.all(np.abs(A @ coef - y) <= tol):
            coef = coef / scale[chosen]
            snapped = np.round(coef * 4.0) / 4.0             # whole numbers and quarters, where they fit as well
            if np.all(np.abs(X[:, chosen] @ snapped - y) <= tol):
                coef = snapped
            return chosen, coef
    return None


def _lex_less(k1, k2) -> bool:
    eh, es = 1e-9 * (1.0 + abs(k2[0])), 1e-9 * (1.0 + abs(k2[1]))
    return k1[0] < k2[0] - eh or (abs(k1[0] - k2[0]) <= eh and k1[1] < k2[1] - es)


def _agree(k1, k2) -> bool:
    """The two keys are the same totals (up to rounding)."""
    return abs(k1[0] - k2[0]) <= 1e-6 * (1.0 + abs(k2[0])) and abs(k1[1] - k2[1]) <= 1e-6 * (1.0 + abs(k2[1]))


class Search:
    """Local search on a model of the objective: the hard total of a complete answer is the sum of
    its terms weighted by ``ch``, the soft total weighted by ``cs``. Moves: a variable takes another
    option that has room and is in its domain; two variables exchange their options. The change of
    both totals is exact under the model and computed for all moves of a batch of variables at once.
    ``spent`` counts the work in estimated nanoseconds."""

    def __init__(self, P, terms, ch, cs):
        self.n, self.m = P.n_vars, P.n_opts
        self.terms = [(t, float(h), float(s)) for t, h, s in zip(terms, ch, cs) if h != 0.0 or s != 0.0]
        for t, _, _ in self.terms:
            t.prepare()
        self.cap = None if P.capacity is None else np.asarray(P.capacity, dtype=np.int64)
        self.dom = None if P.domain is None else np.asarray(P.domain, dtype=bool)
        self.rows, self.opts = np.arange(self.n), np.arange(self.m)
        self.n_quad = sum(1 for t, _, _ in self.terms if t.kind == "quad")
        # where the number of options in use counts, moves that change no total may still gather the
        # variables into fewer options: from an option with fewer variables to one with as many or more
        self.gather = SIDEWAYS and any(t.family in ("count", "open") for t, _, _ in self.terms)
        # where the largest load counts, moves that change no total may still even out the loads
        peaks = [t for t, h, s in self.terms if t.kind == "peak" and (h > 0.0 or s > 0.0)]
        self.even = peaks[0] if SIDEWAYS and peaks else None
        # an order of all options over the variables, valued by consecutive pairs only: segments are reversed
        self.flips = bool(P.ordered and self.terms and all(t.family in ("chain", "close") for t, _, _ in self.terms)
                         and self.n == self.m and self.n > 3 and self.cap is not None and bool(np.all(self.cap == 1))
                         and self.dom is None)
        self.spent = 0.0
        self.a, self.cnt, self.H, self.S = None, None, 0.0, 0.0

    def reset(self, a):
        a = np.array(a, dtype=np.int64)
        self.a, self.cnt = a, np.bincount(a, minlength=self.m)
        H = S = 0.0
        for t, h, s in self.terms:
            if t.kind == "quad" and not self.flips:
                t.Out = t.Fo @ t.D[:, a].T
                t.In = t.Fo.T @ t.D[a, :]
            elif t.kind in ("over", "peak"):
                t.L = np.bincount(a, weights=t.W[self.rows, a], minlength=self.m)
            val = t.value(a)
            H += h * val
            S += s * val
        self.H, self.S = H, S
        quad = 0.0 if self.flips else self.n_quad * (0.5 * self.n * self.n * self.m + 4.0 * self.n * self.n)
        self.spent += 20000.0 + len(self.terms) * 10.0 * self.n + quad

    def deltas(self, rows):
        """For the variables ``rows``: the change of the hard and of the soft total if each took
        each option (``k x m``) and if each exchanged options with each variable (``k x n``)."""
        n, m, a = self.n, self.m, self.a
        ar, k = a[rows], len(rows)
        out = {"h": [np.zeros((k, m)), np.zeros((k, n))], "s": [np.zeros((k, m)), np.zeros((k, n))]}
        for t, h, s in self.terms:
            if t.kind == "quad":
                cur = t.Out[self.rows, a] + t.In[self.rows, a]
                R = t.Out[rows] + t.In[rows] - cur[rows][:, None]
                B = (t.Out[:, ar] + t.In[:, ar]) - cur[:, None]   # (n, k): variable j to the option of row i
                if t.dF.any():
                    R = R + t.dF[rows][:, None] * (t.dD[None, :] - t.dD[ar][:, None])
                    B = B + t.dF[:, None] * (t.dD[ar][None, :] - t.dD[a][:, None])
                G = t.D[np.ix_(ar, a)]
                GT = t.D[np.ix_(a, ar)].T
                W = R[:, a] + B.T + t.Fs[rows] * (G + GT - t.dD[ar][:, None] - t.dD[a][None, :])
            elif t.kind == "lin":
                cur = t.V[self.rows, a]
                R = t.V[rows] - cur[rows][:, None]
                W = R[:, a] + (t.V[:, ar] - cur[:, None]).T
            elif t.kind == "prod":
                ua = t.uo[a]
                R = t.x[rows][:, None] * (t.uo[None, :] - ua[rows][:, None])
                W = (t.x[rows][:, None] - t.x[None, :]) * (ua[None, :] - ua[rows][:, None])
            elif t.kind == "open":
                e0, e1 = t.u * (self.cnt == 0), t.u * (self.cnt == 1)
                R = e0[None, :] - e1[ar][:, None]
                R[np.arange(k), ar] = 0.0
                W = None                                     # an exchange opens and closes nothing
            elif t.kind == "peak":                           # the largest load: from the three largest ones
                L, Wt = t.L, t.W
                top = np.argsort(-L, kind="stable")[:3]
                idx = np.concatenate([top, -np.ones(3 - len(top), dtype=np.int64)])
                val = np.concatenate([L[top], np.full(3 - len(top), -np.inf)])

                def rest(p, q):
                    """The largest load of an option that is neither ``p`` nor ``q``."""
                    return np.where((idx[0] != p) & (idx[0] != q), val[0],
                                    np.where((idx[1] != p) & (idx[1] != q), val[1], val[2]))
                w_cur = Wt[self.rows, a]
                lp = L[ar] - w_cur[rows]
                R = np.maximum(np.maximum(rest(ar[:, None], self.opts[None, :]), lp[:, None]), L[None, :] + Wt[rows]) - val[0]
                R[np.arange(k), ar] = 0.0
                W = np.maximum(np.maximum(rest(ar[:, None], a[None, :]), lp[:, None] + Wt[:, ar].T),
                               (L[a] - w_cur)[None, :] + Wt[rows][:, a]) - val[0]
            else:                                            # "over"
                L, cap, Wt = t.L, t.cap, t.W
                cur = np.maximum(L - cap, 0.0)
                w_cur = Wt[self.rows, a]
                lp = L[ar] - w_cur[rows]
                R = np.maximum(L[None, :] + Wt[rows] - cap[None, :], 0.0) - cur[None, :] + \
                    (np.maximum(lp - cap[ar], 0.0) - cur[ar])[:, None]
                R[np.arange(k), ar] = 0.0
                W = np.maximum(lp[:, None] + Wt[:, ar].T - cap[ar][:, None], 0.0) - cur[ar][:, None] + \
                    np.maximum((L[a] - w_cur)[None, :] + Wt[rows][:, a] - cap[a][None, :], 0.0) - cur[a][None, :]
            for key, coef in (("h", h), ("s", s)):
                if coef != 0.0:
                    out[key][0] += coef * R
                    if W is not None:
                        out[key][1] += coef * W
        self.spent += 32000.0 + 380.0 * k + 1.8 * k * (n + m) * (len(self.terms) + 3)
        return out["h"], out["s"]

    def reversals(self, rows):
        """For segments that begin at ``rows``: the change of the hard and the soft total if the
        options of positions ``k .. l`` were taken in reverse order (``k x n``, ``l > k``)."""
        n, a = self.n, self.a
        K, Lm = rows[:, None], np.arange(n)[None, :]
        out = {"h": np.zeros((len(rows), n)), "s": np.zeros((len(rows), n))}
        for t, h, s in self.terms:
            D = t.D
            if t.family == "chain":
                c = D[a[1:], a[:-1]] - D[a[:-1], a[1:]]
                P = np.concatenate([[0.0], np.cumsum(c)])
                pk, sl = a[np.maximum(K - 1, 0)], a[np.minimum(Lm + 1, n - 1)]
                d = np.where(K >= 1, D[pk, a[Lm]] - D[pk, a[K]], 0.0) + \
                    np.where(Lm <= n - 2, D[a[K], sl] - D[a[Lm], sl], 0.0) + (P[Lm] - P[K])
            else:
                first = np.where(K == 0, a[Lm], a[0])
                last = np.where(Lm == n - 1, a[K], a[n - 1])
                d = D[last, first] - D[a[n - 1], a[0]]
            if h != 0.0:
                out["h"] += h * d
            if s != 0.0:
                out["s"] += s * d
        self.spent += 32000.0 + 380.0 * len(rows) + 1.8 * len(rows) * n * 6 * len(self.terms)
        return out["h"], out["s"], Lm > K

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
        """The best move of one of the variables ``rows``: ``(kind, i, x, dH, dS)``, or ``None``
        if no move of theirs improves the totals."""
        if self.flips:
            VH, VS, vm = self.reversals(rows)
            options = (("v", VH, VS, vm),)
        else:
            (RH, WH), (RS, WS) = self.deltas(rows)
            rm, sm = self.masks(rows)
            options = (("r", RH, RS, rm), ("s", WH, WS, sm))
        eh, es = 1e-9 * (1.0 + abs(self.H)), 1e-9 * (1.0 + abs(self.S))
        found = None
        for kind, DH, DS, mask in options:
            if not mask.any():
                continue
            lo = np.where(mask, DH, np.inf).min()
            sel = mask & ((DH <= lo + eh) if lo < -eh else (np.abs(DH) <= eh))
            idx = int(np.argmin(np.where(sel, DS, np.inf)))
            r, x = divmod(idx, DS.shape[1])
            if not sel[r, x]:
                continue
            dh, ds = float(DH[r, x]), float(DS[r, x])
            if (dh < -eh or ds < -es) and (found is None or dh < found[3] - eh or (abs(dh - found[3]) <= eh and ds < found[4])):
                found = (kind, int(rows[r]), int(x), dh, ds)
        if found is None and (self.gather or self.even is not None) and not self.flips:
            RH, RS, rm = options[0][1], options[0][2], options[0][3]
            ar = self.a[rows]
            if self.even is not None:                        # the fall of the sum of squared loads
                L, Wt = self.even.L, self.even.W
                wp = Wt[rows, ar]
                lift = ((L[ar] ** 2 - (L[ar] - wp) ** 2)[:, None] - ((L[None, :] + Wt[rows]) ** 2 - L[None, :] ** 2))
                lift = lift / (1.0 + np.abs(L).max() ** 2) - 1e-9
            else:
                lift = self.cnt[None, :] - self.cnt[ar][:, None]      # > -1: the variable joins at least as many
            ok = rm & (np.abs(RH) <= eh) & (np.abs(RS) <= es) & (lift >= 0)
            if ok.any():
                idx = int(np.argmax(np.where(ok, lift, -1)))
                r, x = divmod(idx, RS.shape[1])
                found = ("r", int(rows[r]), int(x), float(RH[r, x]), float(RS[r, x]))
        return found

    def move(self, i, o):
        """Variable ``i`` takes option ``o``."""
        p = int(self.a[i])
        for t, _, _ in self.terms:
            if t.kind == "quad":
                t.Out += t.Fo[:, i][:, None] * (t.D[:, o] - t.D[:, p])[None, :]
                t.In += t.Fo[i, :][:, None] * (t.D[o, :] - t.D[p, :])[None, :]
            elif t.kind in ("over", "peak"):
                t.L[p] -= t.W[i, p]
                t.L[o] += t.W[i, o]
        self.cnt[p] -= 1
        self.cnt[o] += 1
        self.a[i] = o
        self.spent += 1000.0 + self.n_quad * 3.0 * self.n * self.m

    def step(self, found):
        kind, i, x, dh, ds = found
        if kind == "v":
            self.a[i:x + 1] = self.a[i:x + 1][::-1].copy()
            self.spent += 1000.0 + 2.0 * (x - i)
        elif kind == "r":
            self.move(i, x)
        else:
            p, q = int(self.a[i]), int(self.a[x])
            self.move(i, q)
            self.move(x, p)
        self.H += dh
        self.S += ds

    def descend(self, rng, budget, batch):
        """Improving moves until no variable has one (a local optimum) or the work reaches
        ``budget``. Returns whether a local optimum was reached."""
        n = self.n
        quiet, order, pos = 0, rng.permutation(n), 0
        while self.spent < budget:
            if pos >= n:
                order, pos = rng.permutation(n), 0
            rows = np.sort(order[pos:pos + batch])
            pos += batch
            found = self.best(rows)
            if found is None:
                quiet += len(rows)
                if quiet >= n:
                    return True
                continue
            quiet = 0
            self.step(found)
        return False

    def kick(self, rng, count):
        """``count`` random moves (their change of the totals is computed exactly)."""
        if self.flips:                                        # segments B and C of A B C D exchanged
            cut = np.sort(rng.choice(np.arange(1, self.n), size=3, replace=False))
            a = self.a
            self.reset(np.concatenate([a[:cut[0]], a[cut[1]:cut[2]], a[cut[0]:cut[1]], a[cut[2]:]]))
            return
        done = 0
        for _ in range(4 * count):
            if done >= count:
                break
            i = int(rng.integers(self.n))
            rows = np.array([i])
            (RH, WH), (RS, WS) = self.deltas(rows)
            rm, sm = self.masks(rows)
            choices = [("r", int(x)) for x in np.flatnonzero(rm[0])] + [("s", int(x)) for x in np.flatnonzero(sm[0])]
            if not choices:
                continue
            kind, x = choices[int(rng.integers(len(choices)))]
            dh, ds = (float(RH[0, x]), float(RS[0, x])) if kind == "r" else (float(WH[0, x]), float(WS[0, x]))
            self.step((kind, i, x, dh, ds))
            done += 1

    def improve(self, a, rng, budget, kicks=True, quiet_limit=QUIET):
        """A descent from ``a``, then (if ``kicks``) random kicks and descents while the work stays
        below ``budget`` and until ``quiet_limit`` descents in a row found nothing better. Returns
        the best answer under the model, its totals ``(hard, soft)``, how many kicks led to a
        better answer; ``kicks`` holds how many led to a better answer, how many were made and how many
        ended in an answer of other totals."""
        batch = min(self.n, BATCH)
        self.reset(a)
        self.descend(rng, budget, batch)
        best_a, best_k = self.a.copy(), (self.H, self.S)
        quiet = won = made = other = 0
        while kicks and self.spent < budget and quiet < quiet_limit:
            made += 1
            self.kick(rng, KICK)
            self.descend(rng, budget, batch)
            k = (self.H, self.S)
            if _lex_less(k, best_k):
                best_a, best_k, quiet = self.a.copy(), k, 0
                won += 1
                other += 1
            else:
                quiet += 1
                if _lex_less(best_k, k):
                    self.reset(best_a)
                    other += 1
        self.kicks = [won, made, other]
        return best_a, best_k


class Learner(inc.Learner):
    """The incumbent, with a model of the objective acquired beside the policy."""

    @staticmethod
    def controls(problems, learner=None) -> list:
        """The capabilities with starting values only, for every setting of the switches that
        ``acquire`` sets: the starting weights, no second policy, no model. (For the coordinator's
        control; not used by the learner itself.)"""
        P = problems[0]
        if P.kind == "predict":
            return []
        v = learner.v if learner is not None else base.versions.validate(base.versions.default())
        lay = base.Layout(P, v)
        quick = all(v["feat.scale"] == "minmax" and not base.Layout(Q, v).templates and inc.Quick(Q, base.Layout(Q, v)).valid
                     for Q in problems)
        known = all(Q.start_answer is not None for Q in problems)
        out = []
        for fast in ([True, False] if quick else [False]):
            for rebuild in ([False, True] if known else [False]):
                for extra in ([0, EXTRA] if fast else [0]):
                    out.append({"kind": "assign", "weights": lay.weights(lay.prior(v)), "learned": False, "fast": fast,
                                "shortlist": 1 if fast else int(v["shortlist"]), "alts": [], "rebuild": rebuild, "extra": extra,
                                "model": None})
        return out

    # ---- the assignment form, acquiring ----------------------------------------------------------
    def _acquire_assign(self, problems, rng, memory):
        """The incumbent's search for the weights of a policy (unchanged but for the answers it keeps
        for the model), then the model of the objective."""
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
        plain = {"kind": "assign", "weights": lay0.weights(start), "learned": False, "fast": bool(fast),
                 "shortlist": int(shortlist), "alts": [], "rebuild": False, "extra": 0}
        budget = meter.left()
        own = np.array([self._cost(P, int(v["shortlist"])) for P in problems])
        factor = 1.0 if not fast else STEP_ORDERED if problems[0].ordered else STEP_FACTOR
        step_cap = factor * budget * steps.mean() / own.mean()
        spent = [0.0]
        pool = [[] for _ in range(n)]                        # constructed answers and their keys, for the model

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
                return (BAD, BAD)
            if keep is not None:
                keep.append(answer)
            key = _key(totals, problems[i])
            if len(pool[i]) < KEEP:
                pool[i].append((answer, key))
            return key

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
                    ref[i] = _key(P.start_totals if P.start_totals is not None else P.evaluate(P.start_answer), P)
                else:
                    ref[i] = roll(i, start, fixed[i])
            return ref[i]

        def confirm(theta):
            """The relative improvement of a policy on every fit problem."""
            confirmed[0], confirmed[1] = confirmed[0] + v_units, confirmed[1] + v_steps
            return np.array([_better(roll(i, theta, fixed[i]), reference(i)) for i in val])

        def can_confirm():
            return meter.left() - reserve_units >= v_units and spent[0] + v_steps <= step_cap - reserve_steps and \
                confirmed[0] + v_units <= CONFIRM_SHARE * budget and confirmed[1] + v_steps <= CONFIRM_SHARE * step_cap

        def finish(capability):
            """The capability with the model of the objective, where one holds."""
            capability = dict(plain, **capability)
            capability["model"] = None
            if MODEL:
                try:
                    capability["model"] = self._fit_model(problems, pool, rng, report, capability, costs)
                except BudgetExhausted:
                    report["model_failed"] = "the budget ended while the model was fitted"
                except (ValueError, IndexError, KeyError, TypeError, ArithmeticError, np.linalg.LinAlgError, MemoryError):
                    if STRICT:
                        raise
                    report["model_failed"] = "an exception was raised while the model was fitted"
            return capability

        mu, sigma = start.copy(), np.full(d, float(v["model.sigma"]))
        pop, batch = int(v["model.pop"]), min(int(v["model.batch"]), len(fit))
        n_elite = max(2, int(round(v["model.elite"] * pop)))
        best, best_rows, tested, loose, trace = None, None, [], False, []
        try:
            if d > 0 and len(fit) > 0 and meter.left() - reserve_units >= (0.0 if known else v_units):
                for i in val:
                    reference(i)
                weight = costs[fit] ** -COST_POWER
                weight = weight / weight.sum()
                share = min(1.0, ACTIVE / d)
                rounds = min((meter.left() - reserve_units) / (pop * batch * float(weight @ costs[fit])),
                             (step_cap - reserve_steps - spent[0]) / (pop * batch * float(weight @ steps[fit])))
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
                        moved = cands[ahead].mean(axis=0)
                        if can_confirm():                        # ... unless the move loses on all fit problems together
                            rows = confirm(moved)
                            tested.append((moved, rows))
                            score = float(rows.mean())
                            if best is None or score >= float(best_rows.mean()):
                                mu, best, best_rows = moved, moved, rows
                            elif score >= float(best_rows.mean()) - TOLERANCE:
                                mu = moved                       # a small loss is let through; the best confirmed policy is remembered
                            else:
                                wins = 0
                        else:
                            mu, loose = moved, True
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
        if TRACE:
            report["trace"] = [[float(x) for x in h] for h in trace]
        report["steps"] = [float(spent[0]), float(step_cap)]
        report["confirmations"] = len(tested)
        if best is None or not float(best_rows.mean()) > 0.0:
            report["failed"] = report["failed"] or ("decide: the budget did not allow one round of learning" if not report["iterations"]
                                                    else "model: no move of the weights held on all fit problems")
            report["learned"] = False
            return finish({}), report
        mean_fit = float(best_rows.mean())
        held = []
        try:
            for i in sorted(check_l, key=lambda i: costs[i]):
                if meter.left() >= per * costs[i] + 1.0:
                    held.append(_better(roll(i, best, fixed[i]), reference(i)))
        except BudgetExhausted:
            report["failed"] = "decide: the budget ended inside the held-back check"
        mean_held = float(np.mean(held)) if held else mean_fit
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
            return finish({}), report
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
        return finish(capability), report

    def _fit_model(self, problems, pool, rng, report, capability, costs):
        """The model of the hard and the soft total (plain data), or ``None``. Fitted on the kept
        constructed answers and on random and perturbed answers evaluated here; kept only where it
        gives every total exactly and a search on it, tried on ``TRIED`` training problems, reaches
        answers whose real totals are the ones it says."""
        P0 = problems[0]
        specs = term_specs(P0)
        for P in problems[1:]:                               # the terms every training problem has
            other = term_specs(P)
            specs = [spec for spec in specs if spec in other]
        if not specs:
            report["model_failed"] = "the training problems have no term in common"
            return None
        meter = P0.meter
        rows, yh, ys, groups = [], [], [], []
        for i, P in enumerate(problems):
            terms = [Term(P, spec) for spec in specs]
            most = max(3, int(FEATURES / max(sum(t.work() for t in terms), 1.0)))     # answers whose terms are computed
            answers = list(pool[i])[:max(1, most - SCATTER)]
            seen = [a for a, _ in answers]
            for r in range(min(SCATTER, max(0, most - len(answers)))):
                if meter.left() < P.n_vars + 2.0:
                    break
                if r % 2 == 0 or not seen:
                    a = _scatter(P, rng)
                else:                                        # a constructed answer with some random changes
                    a = seen[int(rng.integers(len(seen)))].copy()
                    for _ in range(int(rng.integers(1, max(2, P.n_vars // 4)))):
                        i1, i2 = (int(x) for x in rng.integers(P.n_vars, size=2))
                        b = _change(P, "reassign" if rng.random() < 0.5 else "swap", i1, i2, a, rng)
                        if b is not None:
                            a = b
                if not P.well_formed(a):
                    continue
                answers.append((a, _key(P.evaluate(a), P)))
            for a, key in answers:
                rows.append([t.value(a) for t in terms])
                yh.append(key[0])
                ys.append(key[1])
                groups.append(i)
            del terms
        X, groups = np.array(rows, dtype=float), np.array(groups)
        if len(X) < 10 or not np.all(np.isfinite(X)):
            report["model_failed"] = "too few answers"
            return None
        yh, ys = np.array(yh), np.array(ys)
        hard = fit_total(X, yh, groups) if P0.hard.any() else ([], np.zeros(0))
        soft = fit_total(X, ys, groups)
        report["model_answers"] = int(len(X))
        if hard is None or soft is None:
            report["model_failed"] = "no exact model of the " + ("hard" if hard is None else "soft") + " total"
            return None
        cols = sorted(set(hard[0]) | set(soft[0]))
        ch = [float(hard[1][hard[0].index(c)]) if c in hard[0] else 0.0 for c in cols]
        cs = [float(soft[1][soft[0].index(c)]) if c in soft[0] else 0.0 for c in cols]
        model = {"terms": [specs[c] for c in cols], "hard": ch, "soft": cs}
        report["model"] = model
        if not cols:
            report["model_failed"] = "the totals do not change"
            return None
        # tried: a search on the model from the best kept answer of the cheapest training problems
        tried = improved = won = made = other = 0
        ranked = sorted(range(len(problems)), key=lambda i: costs[i])
        picks = [ranked[(j * len(ranked)) // (TRIED + 1)] for j in range(TRIED)]          # from the cheapest to the middle
        for i in sorted(set(picks), key=lambda i: costs[i]) + [i for i in ranked if i not in picks]:
            if tried >= TRIED:
                break
            P = problems[i]
            if not pool[i] or meter.left() < P.n_vars + 2.0:
                continue
            a, key = min(pool[i], key=lambda e: e[1])
            search = Search(P, [Term(P, specs[c]) for c in cols], ch, cs)
            search.reset(a)
            if not _agree((search.H, search.S), key):
                report["model_failed"] = "the model missed a kept answer"
                return None
            b, bk = search.improve(a, np.random.default_rng(int(rng.integers(1 << 30))), SEARCH_TIME * 1000.0 * P.n_vars,
                                   quiet_limit=QUIET_TRIED)
            tried += 1
            won, made, other = won + search.kicks[0], made + search.kicks[1], other + search.kicks[2]
            if not P.well_formed(b):
                report["model_failed"] = "the search reached an answer that is not well formed"
                return None
            real = _key(P.evaluate(b), P)
            if not _agree(real, bk):
                report["model_failed"] = "the search reached an answer whose totals the model missed"
                return None
            improved += int(_lex_less(real, key))
        report["model_tried"] = [tried, improved, won, made, other]
        if tried == 0:
            report["model_failed"] = "no units were left to try a search on the model"
            return None
        # where the search improved no kept answer, a new problem gets one descent and no kicks
        model["kicks"] = bool(improved > 0)
        return model

    # ---- the assignment form, answering ----------------------------------------------------------
    def _apply_assign(self, capability, P, rng):
        """With nothing learned, as with a capability of starting values only."""
        if not capability or "fast" not in capability:
            capability = self._plain(P)
        if STRICT:
            return self._apply_learned(capability, P, rng)
        try:
            return self._apply_learned(capability, P, rng)
        except (ValueError, IndexError, ArithmeticError, np.linalg.LinAlgError):
            pass
        return self._rescue(P, rng)

    def _plain(self, P) -> dict:
        """The capability with starting values only, and the switches at their defaults."""
        lay = base.Layout(P, self.v)
        fast = self._quick(P, lay) is not None
        return {"kind": "assign", "weights": lay.weights(lay.prior(self.v)), "learned": False, "fast": bool(fast),
                "shortlist": 1 if fast else int(self.v["shortlist"]), "alts": [], "rebuild": False, "extra": 0, "model": None}

    def _apply_learned(self, capability, P, rng):
        v = self.v
        model = capability.get("model")
        best, best_key = None, None
        if P.start_answer is not None:
            best = P.start_answer.copy()
            try:
                totals = P.start_totals if P.start_totals is not None else P.evaluate(best)
            except BudgetExhausted:
                return best
            best_key = _key(totals, P)
            if not capability.get("rebuild"):
                return self._finish(capability, P, rng, best, best_key)
        lay = base.Layout(P, v)
        quick = self._quick(P, lay) if capability["fast"] else None
        shortlist = 1 if quick is not None else int(v["shortlist"])
        if not P.ordered:
            while shortlist > 1 and self._cost(P, shortlist) > P.meter.left():
                shortlist //= 2
        cost = self._cost(P, shortlist)
        main = lay.vector(capability["weights"])
        plans = [main] + [lay.vector(w) for w in capability.get("alts", [])]
        extra = int(capability.get("extra", 0)) if quick is not None and not model else 0
        half = None
        for k in range(len(plans) + extra):
            left = P.meter.left()
            if k < len(plans):
                if (k > 0 or best is not None) and left - cost < 0.9 * P.n_vars * P.n_vars:
                    break                                    # keep the evaluations for the changes that follow
                theta = plans[k]
            else:
                if half is None:
                    half = 0.5 * left                        # further constructions take at most half of what is left
                if left - cost < half:
                    break
                theta = main * (1.0 + WOBBLE * rng.standard_normal(len(main)))
            hold = []
            try:
                if quick is not None:
                    totals, answer = quick.run(theta, rng, hold=hold)
                else:
                    totals, answer = base.construct(P, lay, theta, rng, shortlist, hold=hold)
            except BudgetExhausted:
                if best is None:
                    return _fill(P, rng, hold[0]["a"] if hold else None)
                return best
            except (ValueError, IndexError):                 # this policy ran out of options here: try the next
                continue
            key = _key(totals, P)
            if best is None or key < best_key:
                best, best_key = answer, key
        if best is None:                                     # every policy ran out of options: the starting weights, then a filling
            if P.meter.left() >= self._cost(P, shortlist):
                return super()._apply_assign(None, P, rng)
            return self._rescue(P, rng)
        return self._finish(capability, P, rng, best, best_key)

    def _finish(self, capability, P, rng, best, best_key):
        """The search on the model where there is one and it holds on this problem, else the
        incumbent's random changes."""
        model = capability.get("model")
        if model:
            try:
                out = self._polish(model, P, rng, best, best_key)
            except BudgetExhausted:
                return best
            except (ValueError, IndexError, KeyError, TypeError, ArithmeticError, np.linalg.LinAlgError, MemoryError):
                if STRICT:
                    raise
                out = None
            if out is not None:
                return out
        return self._improve(capability, P, rng, best, best_key)

    def _polish(self, model, P, rng, best, best_key):
        """A local search on the model from ``best``; ``None`` where the model does not hold here."""
        terms = [Term(P, spec) for spec in model["terms"]]
        search = Search(P, terms, model["hard"], model["soft"])
        search.reset(best)
        if not _agree((search.H, search.S), best_key):
            return None
        kicks = bool(model.get("kicks", True)) if FORCE_KICKS is None else bool(FORCE_KICKS)
        b, bk = search.improve(best, rng, SEARCH_TIME * 1000.0 * P.n_vars, kicks=kicks)
        if not _lex_less(bk, best_key) or not P.well_formed(b):
            return best
        if P.meter.left() < P.n_vars:
            return b
        real = _key(P.evaluate(b), P)
        if _agree(real, bk) or _lex_less(real, best_key):
            return b
        return None
