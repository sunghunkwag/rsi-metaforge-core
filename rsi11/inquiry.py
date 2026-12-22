"""An inquiry: how the system goes about one law. The *way* it goes about it is the second thing that improves itself.

The system may ask: it names values for the variables, inside the published ranges, and is told the quantity. A *question* is a quantity that
it can work out at any values by asking: the law itself, or something made of it. To answer a question is to find a sentence for it. A sentence
may mention other questions, as *words*; then these are what is left to answer. A way is a list of steps, and one step is
``(k, kind, inner, outer, b, s, n)``. Every step but the plainest makes an experiment, looks for a sentence that says what came out, and leaves
questions with fewer variables:

    ``open``    vary ``k`` of the variables while the others are held still, at several settings of the others, and look for a sentence in the k alone that
              holds at every setting, with two numbers in it that may be different at each. These two numbers are the new questions.
    ``hold``    take as words the same quantity with k of the variables held at each of the values in ``inner``, and with all the others held at
              each of the values in ``outer``, and look for a sentence for the whole.
    ``+ - * /``  hold one variable at each of the values in ``inner`` and move k others so that their sum (difference, product, ratio) with it stays what it
              was. Take what the quantity is then as a word, and look for a sentence for the whole.

The search (``core/seek.c``) may take ``2**b`` units, and each question that its sentence leaves may take ``1 / 2**s`` of what may then still be
spent. These are answered in the same way, from the first step on. If that does not end in an answer, pick other variables, ``n`` times in all.

With ``k = 0`` nothing is held or varied by itself: the step is to look for a sentence at once. At birth the way is this one step with everything
there is. Nothing tells the system that anything else is of use, or when, with how many variables, at which values and in what order.
"""
from __future__ import annotations

import numpy as np

from rsi11 import engine as E

OPEN, HOLD, MOVES = "open", "hold", ("+", "-", "*", "/")
BIRTH = ((0, HOLD, (), (), 24, 0, 1),)
PLACES = ("here", "there", "one", "zero", "two", "low", "high")   # where a variable is held: two chance values, fixed for the inquiry; ...
ROWS, SETTINGS = 96, 8                       # rows on which a sentence has to hold; settings of the rest, with 8 rows inside each
GROUP = np.concatenate([np.arange(E.P) % 4, 4 + np.arange(E.P) % 4]).astype(np.int32)       # as the search wants them
IN_GROUPS = np.stack([np.flatnonzero(GROUP == g) for g in range(SETTINGS)])
FINE = 1e-7
ASK, SEARCH = 128, 2048                      # what it costs to ask for one list, and to begin a search, in units (rsi11/README.md: as in real time)
SAME = 1e-9                                  # two answers that differ by less are the same


class Question:
    """``worth(X)``: its value at the rows of X, which name all variables of the law; ``of``: the variables it can depend on."""
    __slots__ = ("worth", "of", "name", "answer", "tried", "free", "fine")

    def __init__(self, worth, of, name, fine=FINE):
        self.worth, self.of, self.name, self.answer, self.tried, self.free, self.fine = worth, tuple(of), name, None, 0, None, fine


class Inquiry:
    def __init__(self, tongue, way, seed, compiled: dict | None = None):
        self.tongue, self.way = tongue, way
        self.rng = np.random.default_rng([11, *(seed if isinstance(seed, (list, tuple)) else [seed])])
        self.compiled = compiled if compiled is not None else {}
        self.arity = [tongue.arity(k) for k in range(tongue.nsym)]
        self.sentences = []                                      # every sentence that held, as it was said: with words

    def law(self, ask, ranges: np.ndarray, units: int, step: tuple | None = None):
        """``ask(X)``: the quantity at the rows of X. Returns a tree over all variables, or None. With ``step`` the law itself is approached with that
        one step alone, and only what it leaves to answer in the usual way: a trial of the step."""
        self.first = step
        self.ranges, self.left, self.spent, self.asked = np.asarray(ranges, float), int(units), 0, 0
        lo, hi = self.ranges[:, 0], self.ranges[:, 1]
        self.lo, self.wide = lo, hi - lo
        near = lambda v: np.clip(v, lo, hi)
        self.at = {"here": self.rng.uniform(lo, hi), "there": self.rng.uniform(lo, hi), "one": near(1.0), "zero": near(0.0), "two": near(2.0), "low": lo, "high": hi}
        def worth(X):
            self.asked += len(X)
            self._pay(ASK * ((len(X) + E.P - 1) // E.P))
            return ask(X)
        self.all = {}
        root = self._question(worth, range(len(lo)), ("law",))
        with np.errstate(all="ignore"):
            return self._answer(root, (), self.left)

    def _pay(self, units: int):
        self.left -= units
        self.spent += units

    def _question(self, worth, of, name, fine=FINE) -> Question:
        if name not in self.all:                                 # the same question is not asked twice
            self.all[name] = Question(worth, of, name, fine)
        return self.all[name]

    def _draw(self, n):
        return self.rng.random((n, len(self.lo))) * self.wide + self.lo

    def _table(self, q: Question, n: int):
        """n rows at which it has a value."""
        xs, ys, have = [], [], 0
        for _ in range(8):
            X = self._draw(n)
            y = q.worth(X)
            ok = np.isfinite(y) & (np.abs(y) < 1e200)
            xs.append(X[ok]); ys.append(y[ok]); have += int(ok.sum())
            if have >= n:
                return np.concatenate(xs)[:n], np.concatenate(ys)[:n]
            if not have or self.left <= 0:
                break
        return None, None

    # ------------------------------------------------------------ one question
    def _answer(self, q: Question, beside: tuple, may: int):
        """``beside``: questions that came up together with it; ``may``: what may be spent on it."""
        if q.answer is not None or may <= q.tried:
            return q.answer
        q.tried, end = may, max(0, self.left - may)
        X, y = self._table(q, ROWS)
        if X is None:
            return None
        if np.ptp(y) <= SAME * np.abs(y).max():
            q.answer = ("number", float(np.median(y)))
            return q.answer
        if q.free is None:                                       # to which variables does it answer?
            free = []
            for j in q.of:
                Z = X[:E.P].copy()
                Z[:, j] = self._draw(E.P)[:, j]
                if not np.all(np.abs(q.worth(Z) - y[:E.P]) <= SAME * np.abs(y[:E.P])):
                    free.append(j)
            q.free = tuple(free)
        d = len(q.free)
        if not 0 < d <= 10:
            return None
        for k, kind, inner, outer, b, share, n in (self.first,) if self.first and q.name == ("law",) else self.way:
            if k >= d:
                continue
            seen = set()
            for _ in range(3 * n):
                if self.left <= end:
                    return None
                S = self.rng.choice(q.free, size=k + (kind in MOVES), replace=False).tolist() if k else []
                S = (*S[:1], *sorted(S[1:])) if kind in MOVES else tuple(sorted(S))
                if S in seen:
                    continue
                seen.add(S)
                units = min(2 ** b, self.left - end)
                if k and kind == OPEN:
                    q.answer = self._open(q, S, units, share, end)
                elif k and kind in MOVES:
                    q.answer = self._move(q, S[0], S[1:], kind, inner, units, share, end)
                else:
                    q.answer = self._whole(q, X, y, S, inner, outer, beside, units, share, end)
                if q.answer is not None:
                    return q.answer
                if len(seen) >= n:
                    break
        return None

    def _tongue(self, d, words):
        if (d, words) not in self.compiled:
            self.compiled[(d, words)] = self.tongue.compiled(d, words)
        return self.compiled[(d, words)]

    def _seek(self, d, columns, y, units, about=(), group=None, fine=FINE):
        r = E.seek(self._tongue(d, len(about)), columns, y, max(1, units), about=about, group=group, fine=fine)
        self._pay(SEARCH + r["units"])
        if not r["found"]:
            return None
        t = self.tongue.expand(E.tree_of(r["said"], self.arity, r["line"], d))
        self.sentences.append((t, d, len(about)))
        return t

    def _whole(self, q, X, y, S, inner, outer, beside, units, share, end):
        """A sentence for the question itself, with parts of it, and what came up beside it, as words."""
        free, rest = list(q.free), [j for j in q.free if j not in S]
        words, columns, about = [], [X[:, free]], []
        parts = [w for w in beside if w.free is not None and set(w.free) <= set(free)]
        if S:
            for hold, places in ((S, inner), (rest, outer)):
                for where in places:
                    parts.append(self._question(self._held(q, tuple(hold), where), [j for j in free if j not in hold], (q.name, tuple(hold), where), q.fine))
        for w in parts:
            v = w.worth(X)
            if np.isfinite(v).all() and np.ptp(v) > SAME * np.abs(v).max():
                words.append(w); columns.append(v[:, None]); about.append(sum(1 << free.index(j) for j in (w.free or w.of)))
        if S and not words:
            return None
        t = self._seek(len(free), np.column_stack(columns), y, units, about, None, q.fine)
        if t is None:
            return None
        # what is left to answer: the words that it mentions; and where words of the same variables stand together, what they make together
        t, joint = together(t, [frozenset(w.free or w.of) for w in words])
        open_ = []
        for i, u in joint.items():
            if u[0] == "w":
                open_.append((i, words[u[1]]))
            else:
                about_ = sorted({j for w in mentions(u) for j in (words[w].free or words[w].of)})
                open_.append((i, self._question(self._made(u, words), about_, (q.name, repr(u), tuple(words[w].name for w in sorted(mentions(u)))), min(1e-5, q.fine * 3))))
        told, known = {}, ()
        for i, w in sorted(open_, key=lambda o: (len(o[1].of), o[0])):
            if self._answer(w, known, max(0, self.left - end) >> share) is None:
                return None
            told[i] = w.answer
            if w.answer[0] != "number":
                known += (w,)
        return put(t, free, told)

    def _made(self, u, words):
        order = sorted(mentions(u)); swap = {w: ("w", i) for i, w in enumerate(order)}
        v = renamed(u, swap)
        return lambda X: value_with(v, [words[w].worth(X) for w in order])

    def _move(self, q, j, others, by, places, units, share, end):
        """A sentence for the question with, as words, what it is when x_j is held at a value and the others are moved to make up for it."""
        free, words, others = list(q.free), [], list(others)
        for where in places:
            v = float(self.at[where][j])
            if by == "*" and v == 0:
                continue
            X = self._draw(4096)
            M = made_up(X, j, others, by, v)
            ok = np.all((M[:, others] >= self.ranges[others, 0]) & (M[:, others] <= self.ranges[others, 1]), axis=1)
            if ok.sum() < ROWS:
                continue
            X, M = X[ok][:ROWS], M[ok][:ROWS]
            y, w = q.worth(X), q.worth(M)
            good = np.isfinite(y) & np.isfinite(w)
            if good.sum() < 2 * E.P or np.ptp(w[good]) <= SAME * np.abs(w[good]).max():
                continue
            t = self._seek(len(free), np.column_stack([X[good][:, free], w[good]]), y[good], units, [(1 << len(free)) - 1], None, q.fine)
            if t is None:
                continue
            if not mentions(t):                                  # it was the law of the whole by itself
                return put(t, free, {})
            part = self._question(self._held(q, (j,), where), [i for i in free if i != j], (q.name, (j,), where), q.fine)
            if self._answer(part, (), max(0, self.left - end) >> share) is None:
                return None
            swap = {i: {"+": ("line", 1.0, -v, (E.ADD, ("x", i), ("x", j))), "-": ("line", 1.0, v, (E.SUB, ("x", i), ("x", j))),
                        "*": ("line", 1.0 / v if v else 0.0, 0.0, (E.MUL, ("x", i), ("x", j))), "/": ("line", v, 0.0, (E.DIV, ("x", i), ("x", j)))}[by] for i in others}
            return put(t, free, {0: instead(part.answer, swap)})
        return None

    def _held(self, q, hold, where):
        hold, at = list(hold), self.at[where]
        def worth(X):
            X = X.copy(); X[:, hold] = at[hold]
            return q.worth(X)
        return worth

    def _open(self, q, S, units, share, end):
        """A sentence in the variables S whose two numbers depend on the rest."""
        S, rest = list(S), [j for j in q.free if j not in S]
        group = GROUP
        for _ in range(4):
            X = self._draw(len(group))
            X[:, rest] = self._draw(SETTINGS)[group][:, rest]
            y = q.worth(X)
            if np.isfinite(y).all():
                break
            if self.left <= end:
                return None
        else:
            return None
        each = y[IN_GROUPS]
        if (each.max(1) - each.min(1) <= SAME * np.abs(each).max(1)).any():
            return None
        t = self._seek(len(S), X[:, S], y, units, (), group, q.fine)
        if t is None:
            return None
        # the two numbers, as questions about the rest: worked out from the quantity at two settings of S
        inside = line_of(t)
        Z = self._draw(64)
        if inside is None:
            probe = Z[:1]
        else:
            e = E.value(inside, Z[:, S])
            if not np.isfinite(e).all() or np.ptp(e) == 0:
                return None
            o = np.argsort(e); probe = Z[[o[6], o[57]]]; e = e[[o[6], o[57]]]
        def numbers(X):
            m = len(probe)
            A = np.repeat(X, m, 0); A[:, S] = np.tile(probe[:, S], (len(X), 1))
            z = inverse(t, q.worth(A), A[:, S]).reshape(len(X), m)
            if inside is None:
                return None, z[:, 0]
            a = (z[:, 1] - z[:, 0]) / (e[1] - e[0]); b = z[:, 0] - a * e[0]
            return a, np.where(np.abs(b) <= SAME * np.abs(z).max(1), 0.0, b)
        name, fine = (q.name, tuple(S), repr(t)), min(1e-5, q.fine * 3)
        a = self._question(lambda X: numbers(X)[0], rest, (*name, "a"), fine) if inside is not None else None
        b = self._question(lambda X: numbers(X)[1], rest, (*name, "b"), fine)
        if a is not None and self._answer(a, (), max(0, self.left - end) >> share) is None:
            return None
        if self._answer(b, () if a is None or a.answer[0] == "number" else (a,), max(0, self.left - end) >> share) is None:
            return None
        return put_open(t, ("number", 1.0) if a is None else a.answer, b.answer, S)


# ---------------------------------------------------------------- sentences

def line_of(t: tuple):
    if t[0] == "line":
        return t[3]
    if t[0] in ("x", "w", "number"):
        return None
    return next((r for r in map(line_of, t[1:]) if r is not None), None)


def _open(t: tuple) -> bool:
    return t[0] in ("line", "number") or (t[0] not in ("x", "w") and any(_open(k) for k in t[1:]))


def inverse(t: tuple, y: np.ndarray, X: np.ndarray) -> np.ndarray:
    """What stands at the line (or the free number) of the sentence, when the whole is y."""
    if t[0] in ("line", "number"):
        return y
    i = next(i for i, k in enumerate(t[1:]) if _open(k))
    g = E.value(t[2 - i], X) if len(t) == 3 else None
    z = {4: lambda: -y, 5: lambda: 1 / y, 6: lambda: np.sqrt(y), 7: lambda: y * y, 8: lambda: np.log(y), 9: lambda: np.exp(y), 10: lambda: np.arcsin(y),
         11: lambda: np.arccos(y), 12: lambda: np.arctanh(y), 13: lambda: np.sin(y), 14: lambda: y - g, 15: lambda: y + g if i == 0 else g - y,
         16: lambda: y / g, 17: lambda: y * g if i == 0 else g / y}[t[0]]()
    return inverse(t[1 + i], z, X)


def made_up(X, j: int, others: list, by: str, v: float) -> np.ndarray:
    """x_j is v, and the others are moved so that their sum (difference, product, ratio) with it stays what it was."""
    M, a, b = X.copy(), X[:, others], X[:, [j]]
    M[:, j] = v
    M[:, others] = {"+": lambda: a + b - v, "-": lambda: a - b + v, "*": lambda: a * b / v, "/": lambda: a * v / b}[by]()
    return M


def instead(t: tuple, swap: dict) -> tuple:
    if t[0] == "x":
        return swap.get(t[1], t)
    if t[0] == "number":
        return t
    if t[0] == "line":
        return ("line", t[1], t[2], instead(t[3], swap))
    return (t[0], *(instead(k, swap) for k in t[1:]))


def together(t: tuple, about: list):
    """The sentence with every largest sub-sentence that is made of words of the same variables alone turned into one word; and what these are."""
    joint = {}
    def alone(k):                                                # the variables it speaks of, if it is made of words and numbers alone
        if k[0] == "w":
            return about[k[1]]
        if k[0] in ("x", "line", "number"):
            return None
        sets = [alone(x) for x in k[1:] if not (len(x) == 1)]
        return sets[0] if sets and all(a is not None and a == sets[0] for a in sets) else None
    def go(k):
        if alone(k) is not None:
            i = next((i for i, u in joint.items() if u == k), len(joint))
            joint[i] = k
            return ("w", i)
        if k[0] in ("x", "number") or len(k) == 1:
            return k
        return (*k[:3], go(k[3])) if k[0] == "line" else (k[0], *map(go, k[1:]))
    return go(t), joint


def renamed(t: tuple, swap: dict) -> tuple:
    if t[0] == "w":
        return swap[t[1]]
    return t if t[0] in ("x", "number") or len(t) == 1 else (t[0], *(renamed(k, swap) for k in t[1:]))


def value_with(t: tuple, words: list) -> np.ndarray:
    """The values of a sentence made of words alone."""
    return E.value(renamed(t, {i: ("x", i) for i in range(len(words))}), np.column_stack(words))


def mentions(t: tuple) -> set:
    if t[0] == "w":
        return {t[1]}
    return set() if t[0] in ("x", "number") else mentions(t[3]) if t[0] == "line" else {w for k in t[1:] for w in mentions(k)}


def put(t: tuple, names: list, words) -> tuple:
    """The sentence with its variables called by their names and the words written out."""
    if t[0] == "x":
        return ("x", names[t[1]])
    if t[0] == "w":
        return words[t[1]]
    if t[0] == "number":
        return t
    if t[0] == "line":
        return ("line", t[1], t[2], put(t[3], names, words))
    return (t[0], *(put(k, names, words) for k in t[1:]))


def put_open(t: tuple, a: tuple, b: tuple, names: list) -> tuple:
    """The sentence with its two numbers replaced by what was found for them."""
    if t[0] == "x":
        return ("x", names[t[1]])
    if t[0] == "number":
        return b
    if t[0] == "line":
        e = put_open(t[3], a, b, names)
        if a[0] == "number" and b[0] == "number":
            return ("line", a[1], b[1], e)
        body = e if a == ("number", 1.0) else (E.MUL, a, e)
        return body if b[0] == "number" and b[1] == 0.0 else (E.ADD, body, b)
    return (t[0], *(put_open(k, a, b, names) for k in t[1:]))
