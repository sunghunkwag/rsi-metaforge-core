"""What experience is, and how a mind is made out of it.

An ``Archive`` holds what inquiries left behind: everything that was found out, as forms (memory.py); the sentences and rules that were found; for questions drawn by lot, what every known rule would have
left of them, and what searches of every size found; how often every act was tried and what it saved, by how much had been tried before; what questions took, by their size and by how they came about; and
which quantities were asked about, and with what success.

``learned`` makes a mind out of an archive. The choices in it are the same for every arm and level of the experiment, and nothing in them is about what is asked:
  1. the toil of a question: units spent for every one that was answered, by its size; and, for the choices below, how many times that it takes when it came about as part p of rule r;
  2. the library: for questions of every size and kind, the rule that saves most of the toil for what it takes, then the one that saves most where the first does not hold,
     and so on; plain rules first when they are as good;
  3. the same order for questions that came about in every single way (part p of rule r), where there is enough experience, leaning on the order of their kind;
  4. for searches, what doing them has shown: how much less or more they saved than the trials promised, by how much had been tried before;
  5. the tongue: rsi11/tongue.py, from the sentences and the rules alike;
  6. all that was found out, to be known again.
"""
from __future__ import annotations

import collections
import copy
import functools

import numpy as np

from rsi11 import engine as E, tongue as T
from rsi14.engine import MAXV, NCLASS, NLOOK, NMENU, NPLACE, NSAY, NSEEK, NSTEP, PARTS, SEARCH, Mind, places, tree, tree_t
from rsi14.memory import Memory

SETTINGS = dict(least=0.003, most=24, near_size=0.35, good=0.45, plain=0.95, doubt=1.0, heavy=3.0, near=20.0, own=12, retire=120, patience=10.0, doing=30.0, menu=10.0, sentences=1500)
MIDDLE = np.array([1, 2, 3, 4, 5.5, 8, 12, 19, 36, 100.0])        # a size for every class
ROWS = 40_000                                                    # studies that an archive keeps
_X = np.c_[np.random.default_rng(3).uniform(0.5, 3, (8, 5)), np.random.default_rng(4).uniform(0.5, 3, (8, 4))]


def _second(s):
    return s if s[0] == "x" else ("x", 2) if s[0] == "w" else s if s[0] == "number" or len(s) == 1 else (s[0], *map(_second, s[1:]))


def signature(t) -> tuple:
    """The same for two rules that say the same thing."""
    def go(s):
        return s if s[0] == "x" else ("x", 1 + s[1]) if s[0] == "w" else s if s[0] == "number" or len(s) == 1 else ("line", s[1], s[2], go(s[3])) if s[0] == "line" else (s[0], *map(go, s[1:]))
    with np.errstate(all="ignore"):
        v = E.value(go(tree(t)), _X)
        if t["own"] == 2 and t["root2"] >= 0:                    # a join: what stands for y, and what is done with the joined value
            v = np.r_[v, E.value(_second(tree(t, int(t["root2"]))), _X)]
    return (int(t["own"]), places(t), tuple("%.7g" % z if np.isfinite(z) and abs(z) < 1e30 else "-" for z in v))


class Archive:
    def __init__(self):
        self.units = self.quantities = self.found = 0            # spent; asked about; found out
        self.forms = collections.Counter()                       # (sentence, variables) -> how often it was found
        self.rules = {}                                          # signature -> (rule, how often it was found)
        self.toll = np.zeros((NCLASS, 4))
        self.origin = {}                                         # signature -> [part][class][questions, answers, units]
        self.searches = np.zeros((3, NCLASS, NSEEK, NSTEP, 2))
        self.menus = np.zeros((3, NCLASS, NMENU, 2))
        self.study, self.studied, self.rows = [], 0, 0           # (signatures, rows); rows that there were; rows that are kept
        self.trial, self.trial_from = [], []                     # rows of 8, and for each the (signature, part) that the question came from
        self.memory = Memory()                                   # what was found out, as forms
        self.recalled = collections.Counter()                    # what a form is alike to -> how often a question was known
        self.relations, self.tried_items = collections.Counter(), 0      # terms of a relation that held -> what it saved, summed; how many sets were tried
        self.asked = {}                                          # quantity -> [how often it was found out, how often not]

    def add(self, o: "Archive") -> "Archive":
        for k in ("units", "quantities", "found"):
            setattr(self, k, getattr(self, k) + getattr(o, k))
        self.forms.update(o.forms)
        self.toll, self.searches, self.menus = self.toll + o.toll, self.searches + o.searches, self.menus + o.menus
        for k, v in o.origin.items():
            self.origin[k] = self.origin[k] + v if k in self.origin else v.copy()
        for g, (t, n) in o.rules.items():
            self.rules[g] = (self.rules[g][0], self.rules[g][1] + n) if g in self.rules else (t, n)
        self.trial, self.trial_from = self.trial + o.trial, self.trial_from + o.trial_from
        self.memory.merge(o.memory)
        self.recalled.update(o.recalled)
        self.relations.update(getattr(o, "relations", {}))
        self.tried_items = getattr(self, "tried_items", 0) + getattr(o, "tried_items", 0)
        for k, (yes, no) in o.asked.items():
            had = self.asked.get(k, (0, 0))
            self.asked[k] = [had[0] + yes, had[1] + no]
        p, q, total = self.rows / max(1, self.studied), o.rows / max(1, o.studied), self.studied + o.studied
        share = min(1.0, ROWS / max(1, total), *(x for x in (p, q) if x > 0))         # the same chance for every study that there ever was to be kept
        rng = np.random.default_rng([total, 12])
        thin = lambda study, had: [(s, m if had <= share else m[rng.random(len(m)) < share / had]) for s, m in study]
        self.study = [(s, m) for s, m in thin(self.study, p) + thin(o.study, q) if len(m)]
        self.studied, self.rows = total, sum(len(m) for _, m in self.study)
        return self

    def plus(self, *others: "Archive") -> "Archive":
        out = copy.deepcopy(self)
        for o in others:
            out.add(o)
        return out


# ---------------------------------------------------------------- toil

def toil(toll: np.ndarray) -> np.ndarray:
    """Units for every answer, by the number of variables; beyond what was answered it goes on as the last known power."""
    have = toll[:, 1] >= 4
    if have.sum() < 2:
        return Mind().toil
    out = np.full(NCLASS, np.nan)
    out[have] = np.log(toll[have, 3] / toll[have, 1])
    known = np.flatnonzero(have)
    for c in np.flatnonzero(~have):
        lo, hi = known[known < c], known[known > c]
        if len(lo) and len(hi):
            out[c] = np.interp(np.log(MIDDLE[c]), np.log(MIDDLE[[lo[-1], hi[0]]]), out[[lo[-1], hi[0]]])
        elif len(lo) >= 2:
            a, b = lo[-2], lo[-1]
            power = np.clip((out[b] - out[a]) / np.log(MIDDLE[b] / MIDDLE[a]), 1.0, 3.0)
            out[c] = out[b] + power * np.log(MIDDLE[c] / MIDDLE[b])
        elif len(lo):
            out[c] = out[lo[-1]] + 1.5 * np.log(MIDDLE[c] / MIDDLE[lo[-1]])
        else:
            out[c] = out[known[0]] - 0.5 * (known[0] - c)
    for c in range(1, NCLASS):
        out[c] = max(out[c], out[c - 1] + 0.05)
    n = np.arange(1, MAXV + 1)
    return np.r_[64.0, np.exp(np.interp(np.log(n), np.log(MIDDLE), out)) + n * 1e-3]


# ---------------------------------------------------------------- the order of rules

def _studies(A: Archive):
    """All studies as one table over all rules: class, variables, origin (rule * PARTS + part, -1: none), variables left in every part (-1: did not hold), what it took (nan: not known yet)."""
    col = {}
    for sigs, _ in A.study:
        for g in sigs:
            col.setdefault(g, len(col))
    n = sum(len(m) for _, m in A.study)
    c, d, fr, S, at = np.zeros(n, int), np.zeros(n, int), np.full(n, -1), np.full((n, len(col), PARTS + 1), np.nan, np.float32), 0
    for sigs, m in A.study:
        ix, e = np.array([col[g] for g in sigs], int), at + len(m)
        S[at:e, ix] = m[:, 4:].reshape(len(m), len(sigs), PARTS + 1)
        c[at:e], d[at:e], f = m[:, 0], m[:, 1], m[:, 2].astype(int)
        fr[at:e] = np.where(f >= 0, ix[np.maximum(f, 0) // PARTS] * PARTS + f % PARTS, -1)
        at = e
    return list(col), c, d, fr, S


def _order(saved, W, own, at, takes, plain, th) -> list:
    """Which rule saves most for what it takes, then which one where that does not hold, and so on: (rule, share of the toil that it still saves)."""
    best, left, seen, mine, out = np.zeros(len(saved)), np.arange(saved.shape[1]), np.zeros(NPLACE, bool), False, []
    total, count = W.sum(0) + 3.0, W.sum(0) ** 2 / np.maximum(1e-9, (W ** 2).sum(0)) + 3
    named = at.sum(1)
    while len(left) and len(out) < th["most"]:
        more = np.maximum(saved[:, left] - best[:, None], 0)
        mw = more * W[:, left]
        rate = mw.sum(0) / total[left]
        rate = rate - th["doubt"] * np.sqrt(np.maximum(0, (more * mw).sum(0) / total[left] - rate ** 2) / count[left])
        can = rate >= th["least"]                                # what does not save enough now will not later on
        if not can.any():
            break
        left, rate = left[can], rate[can]
        cost = takes[left] + (at[left] & ~seen).sum(1) + np.where(own[left], 0 if mine else 1, 1 + named[left]) + 0.02
        k = int(np.argmax(rate / cost * plain[left]))
        a = int(left[k])
        out.append((a, float(rate[k])))
        best, seen, mine = np.maximum(best, saved[:, a]), seen | at[a], mine or bool(own[a])
        left = np.delete(left, k)
    return out


# ---------------------------------------------------------------- the mind

def learned(A: Archive, shapes: dict | None = None, tongue=None, remember: bool = True, **settings) -> Mind:
    """The mind that this experience makes. ``shapes``: rules that studies in the archive speak of, if it does not hold them itself. ``remember``: does it know what was found out?"""
    th = {**SETTINGS, **settings}
    rng, near = np.random.default_rng(5), th["near_size"]
    shape = {**(shapes or {}), **A.rules}
    L = toil(A.toll)
    per = np.array([L[max(1, int(round(m)))] for m in MIDDLE])   # units for every answer, by class, failures and all
    ok = A.toll[:, 1] >= 4
    per[ok] = A.toll[ok, 2] / A.toll[ok, 1]
    heavy = {g: np.clip(((o[:, :, 2] / per).sum(1) + th["heavy"]) / (o[:, :, 1].sum(1) + th["heavy"]), 0.2, 20.0) for g, o in A.origin.items()}
    enough, library, chosen, retired = np.full(NCLASS, 0.25), [], {}, set()

    if A.study:
        sigs, c, d, fr, S = _studies(A)
        m = len(sigs)
        F = np.stack([heavy.get(g, np.ones(PARTS)) for g in sigs])
        got = ~np.isnan(S[:, :, PARTS])
        left = np.nan_to_num(S[:, :, :PARTS], nan=-1).astype(int)
        rest = sum(np.where(left[:, :, s] >= 0, L[np.maximum(left[:, :, s], 0)] * F[None, :, s], 0) for s in range(PARTS))
        base = L[d] * np.where(fr >= 0, F.reshape(-1)[np.maximum(fr, 0)], 1.0)
        saved = np.where((left[:, :, 0] >= 0) & got, np.maximum(0, 1 - rest / base[:, None]), 0)
        took = np.where(got, np.nan_to_num(S[:, :, PARTS]), 0)
        own = np.array([g[0] in (1, 3, 4) for g in sigs])           # speaks of the variable itself changed
        at = np.zeros((m, NPLACE), bool)
        for j, g in enumerate(sigs):
            if g[0] < 2:                                         # a join asks for the quantity once, whatever was asked before
                at[j, list(g[1])] = True
        plain = th["plain"] ** np.array([int(shape[g][0]["n"]) for g in sigs])
        kind = np.where(fr < 0, 0, np.where(fr % PARTS == 0, 1, 2))
        takes, top = np.zeros((NCLASS, m)), saved.max(1)
        by = np.argsort(top)
        for k in range(NCLASS):
            w = near ** np.abs(c - k)
            takes[k] = ((took * got * w[:, None]).sum(0) + 3 * 4.0) / ((got * w[:, None]).sum(0) + 3)
            if w.sum() < 3:
                continue
            run = np.cumsum(w[by])
            enough[k] = th["good"] * max(0.02, top[by][min(len(by) - 1, np.searchsorted(run, run[-1] / 2))])
            for z in range(3):
                v = w * np.where(kind == z, 1.0, 0.1)
                rows = np.flatnonzero(v > 0.005)
                if len(rows) > 2500:
                    rows = rng.choice(rows, 2500, replace=False)
                chosen[z, k] = [(sigs[a], x) for a, x in _order(saved[rows], v[rows][:, None] * got[rows], own, at, takes[k], plain, th)]
                library += [g for g, _ in chosen[z, k] if g not in library]
        retired = {g for j, g in enumerate(sigs) if got[:, j].sum() >= th["retire"] and g not in library}

    n, where = len(library), {g: i for i, g in enumerate(library)}
    acts = n + NSEEK
    by_kind, rate, dear = np.full((3, NCLASS, acts), -1e9), np.full((1 + n * PARTS, NCLASS, acts), -1e9), np.full((NCLASS, acts), 4.0)
    for (z, k), l in chosen.items():
        for g, x in l:
            by_kind[z, k, where[g]] = np.log(x)

    # searches: what trials drawn by lot found; one with a large size tells about all smaller ones
    R = np.concatenate(A.trial) if A.trial else np.zeros((0, 8))
    tf = np.array([where[g] * PARTS + p if g in where else (-1 if g is None else -3 if p else -2) for l in A.trial_from for g, p in l], int)
    tk = np.where(tf == -1, 0, np.where(tf == -2, 1, np.where(tf == -3, 2, np.where(tf % PARTS == 0, 1, 2))))
    spent = np.maximum(0, R[:, 4] - SEARCH - 6.0 * R[:, 6])
    size = [2.0 ** (8 + 2 * a) for a in range(NSAY)] + [2.0 ** (8 + 2 * a) for a in range(NLOOK)]
    what = [0] * NSAY + [1] * NLOOK
    could = [(R[:, 2] == what[a]) & (R[:, 3] >= size[a]) for a in range(NSEEK)]
    won = [np.where(could[a] & (spent <= size[a]), R[:, 5], 0) for a in range(NSEEK)]
    close = near ** np.abs(R[:, 0][None] - np.arange(NCLASS)[:, None])                  # [class][trial]
    for a in range(NSEEK):
        first = (won[a].sum() + 0.02) / (could[a].sum() + 2)
        for z in range(3):
            v = close * could[a] * np.where(tk == z, 1.0, 0.1)
            by_kind[z, :, n + a] = np.log(((won[a] * v).sum(1) + 2 * first) / (v.sum(1) + 2))
        v = close * could[a]
        dear[:, n + a] = SEARCH + ((np.minimum(spent, size[a]) * v).sum(1) + size[a]) / (v.sum(1) + 1)
    rate[0] = by_kind[0]

    if n:
        lib = np.array([sigs.index(g) for g in library], int)
        dear[:, :n] = takes[:, lib]
        s_, g_, o_, a_, p_ = saved[:, lib], got[:, lib], own[lib], at[lib], plain[lib]
        to = np.full(m * PARTS, -1)
        for i, j in enumerate(lib):
            to[j * PARTS:j * PARTS + PARTS] = np.arange(i * PARTS, i * PARTS + PARTS)
        came = np.where(fr >= 0, to[np.maximum(fr, 0)], -1)
        for f in range(n * PARTS):
            z = 1 if f % PARTS == 0 else 2
            rate[1 + f] = by_kind[z]
            t_ = np.flatnonzero(tf == f)
            if len(t_) >= th["own"]:
                enough_here = close[:, t_].sum(1) >= th["own"] / 2
                for a in range(NSEEK):
                    v = close[:, t_] * could[a][t_]
                    new = np.log(((won[a][t_] * v).sum(1) + th["near"] * np.exp(by_kind[z, :, n + a])) / (v.sum(1) + th["near"]))
                    rate[1 + f, enough_here, n + a] = new[enough_here]
            mine = np.flatnonzero(came == f)
            if len(mine) < th["own"]:
                continue
            for k in range(NCLASS):
                if (near ** np.abs(c[mine] - k)).sum() < th["own"] / 2:
                    continue
                some = mine if len(mine) <= 900 else rng.choice(mine, 900, replace=False)
                w = near ** np.abs(c[some] - k) * len(mine) / len(some)
                v = near ** np.abs(c - k) * np.where(kind == z, 1.0, 0.1)
                pool = rng.choice(len(c), min(500, len(c)), p=v / v.sum())
                rows = np.r_[some, pool]
                rate[1 + f, k, :n] = -1e9
                for a, x in _order(s_[rows], np.r_[w, np.full(len(pool), th["near"] / len(pool))][:, None] * g_[rows], o_, a_, takes[k, lib], p_, th):
                    rate[1 + f, k, a] = np.log(x)

    # what searching has shown, next to what the trials promise. Not so for rules: how much they saved was seen only where the mind's own order had put them, and a mind that took it for more than
    # that moved the most useful rule out of its way (results/development/README.md)
    Q = np.einsum("kc,zcafx->zkafx", near ** np.abs(np.arange(NCLASS)[:, None] - np.arange(NCLASS)[None]), A.searches)
    doing = np.zeros((3, NCLASS, acts, NSTEP))
    doing[:, :, n:] = np.minimum(np.log((Q[..., 1] / np.exp(np.maximum(by_kind[:, :, n:], -12))[..., None] + th["doing"]) / (Q[..., 0] + th["doing"])), 2.0)

    # which looks: as often as they paid, a fifth of them as at birth
    menu = Mind().menu
    tried, paid = A.menus[..., 0], A.menus[..., 1]
    mean = (paid.sum(2, keepdims=True) + 0.1) / (tried.sum(2, keepdims=True) + 1)
    share = (paid + th["menu"] * mean) / (tried + th["menu"])
    menu = 0.2 * menu + 0.8 * share / share.sum(2, keepdims=True)

    if tongue is None:
        said = [(f, k, 0) for (f, k), times in A.forms.items() for _ in range(min(3, times))]
        for i, g in enumerate(library):
            t = shape[g][0]
            if t["own"] == 4:                                    # its terms are not the tongue's
                continue
            said += [(tree(t), 2, 0) if t["own"] == 2 else (tree(t), 1, int(t["np"]) + 1)] * max(2, 12 - i)
        if len(said) > th["sentences"]:
            said = [said[i] for i in np.random.default_rng(1).choice(len(said), int(th["sentences"]), replace=False)]
        tongue = T.learn(said) if said else T.birth()
    M = Mind(tongue, np.array([shape[g][0] for g in library], tree_t) if n else None, (A.memory.packed() if remember else None, None), rate=rate, doing=doing, dear=dear, menu=menu, toil=L, enough=enough,
             patience=np.log(th["patience"] / (th["patience"] + np.array([0, 1, 2.5, 5.5, 11.5, 24]))))
    M.by_kind, M.retired = by_kind, retired
    M.items, M.itemw = packed_items(getattr(A, "relations", {}))
    return M


def packed_items(relations, most: int = 10, sets: int = 6):
    """Sets of terms out of the relations that held: every set begins with the relation that has saved most and is not in a set yet, and takes in what adds most for every further term."""
    left, items, weight = {frozenset(k): v for k, v in relations.items() if len(k) <= most}, [], []
    while left and len(items) < sets:
        have = set(max(left, key=left.get))
        while True:
            best, top = None, 0.0
            for s in left:
                more = len(s - have)
                if more and len(have) + more <= most:
                    gain = sum(v for t, v in left.items() if t <= have | s and not t <= have) / more
                    if gain > top:
                        best, top = s, gain
            if best is None:
                break
            have |= best
        items.append(sorted(have, key=lambda c: ([0, 1, 2, 3, 4, 1.5, 1.6, 2.1][c >> 2] + 1.2 * (c & 3), c)))
        weight.append(sum(v for t, v in left.items() if t <= have))
        left = {t: v for t, v in left.items() if not t <= have}
    out = np.zeros((len(items), 12), np.int8)
    for r, s in zip(out, items):
        r[0], r[1:1 + len(s)] = len(s), s
    w = np.array(weight, float)
    return out, (0.8 * w / w.sum() + 0.2 / len(w)) if len(w) else w
