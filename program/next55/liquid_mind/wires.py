"""Finding the wires of a body again. In every visit its readings and joints are shuffled, turned over and measured in other units, and nobody tells the mind. What it can find out by moving at random for a while: how its readings go together, how they go with the change of others a little later, and how they answer to its joints.
A body that it has practised with it knows by the same picture, in one order, with how much of it differs from visit to visit. The two pictures are laid on one another: which reading here is which one there, and which way round. Every sum is weighed by how sure it is. That is a matching of two graphs, softened first and sharpened
step by step, from many beginnings; the nearest one stays."""
import time
from itertools import permutations, product

import numpy as np

LAGS = (2, 4, 8, 16, 32)                                                                           # in ticks of the world
FLOORS = (.3, .1, .03)                                                                             # how sure any sum can be at most: from soft to sharp
STARTS = (.3, .5, .2, 1., .1, .3)
OFTEN = 24                                                                                         # beginnings, as long as there is time
WAITS = 4                                                                                          # by how many moments a move may come late
MOST = 128                                                                                         # bodies with more readings are not known again
PARTS = (.02, .1, .25, .5, .75, .9, .98)                                                           # how much of all it has shown lies below each of the marks of a reading
FIRM = 100.                                                                                        # from how sure they are the marks of a reading are believed whatever it does
SINCE = (4, 16, 64)                                                                                # and where it stood so many ticks after the beginning, when all copies were alike


def pairs(cost: np.ndarray) -> np.ndarray:
    """The cheapest one-to-one of rows (as many or fewer) to columns: the column of every row."""
    n, m = cost.shape
    u, v, p, way, c = np.zeros(n + 1), np.zeros(m + 1), np.zeros(m + 1, int), np.zeros(m + 1, int), np.zeros((n + 1, m + 1))
    c[1:, 1:] = cost
    for i in range(1, n + 1):
        p[0], j0, low, used = i, 0, np.full(m + 1, np.inf), np.zeros(m + 1, bool)
        while True:
            used[j0] = True
            i0 = p[j0]
            cur, free = c[i0] - u[i0] - v, ~used
            free[0] = False
            better = free & (cur < low)
            low[better], way[better] = cur[better], j0
            j1 = int(np.where(free, low, np.inf).argmin())
            step = low[j1]
            u[p[used]] += step
            v[used] -= step
            low[~used] -= step
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    out = np.zeros(n, int)
    out[p[1:][p[1:] > 0] - 1] = np.flatnonzero(p[1:] > 0)
    return out


def picture(x: np.ndarray, moves: np.ndarray, over: np.ndarray, dt: np.ndarray, worth: np.ndarray, wait: int | None = None) -> dict:
    """x: readings (moments + 1, copies, readings); moves: (moments, copies, joints); worth: what every moment brought, (moments, copies); over: whether a life has ended before this sight, (moments + 1, copies); dt: how long it took until this sight, (moments + 1,); wait: after how many moments a move is felt, found out if not given."""
    T, n, D = x.shape
    flat = x.reshape(-1, D).astype(np.float64)
    mean, std = flat.mean(0), flat.std(0)
    live = std > 1e-6 * (1 + np.abs(mean))
    z, dead = np.where(live, np.clip((x - mean) / np.where(live, std, 1), -5, 5), 0.), np.cumsum(over, 0)
    u = np.concatenate([moves, moves[-1:]]).astype(np.float64)
    u = (u - u.mean((0, 1))) / np.maximum(u.std((0, 1)), 1e-9)
    now, together, answers = np.cumsum(np.concatenate([[0], dt[1:]])), [np.einsum("tnd,tne->de", z, z, optimize=True) / (T * n)], []
    if wait is None:
        one = (z[1:] - z[:-1]) * (dead[1:] == dead[:-1])[..., None]
        one = one / np.maximum(np.sqrt((one ** 2).mean((0, 1))), 1e-9)
        power = [(np.maximum(np.abs(np.einsum("tnd,tnj->dj", one[k:], u[:T - 1 - k], optimize=True)) / (n * (T - 1 - k)) - 2 / (n * T) ** .5, 0) ** 2).sum() for k in range(5)]
        wait = int(np.flatnonzero(np.array(power) > .25 * max(power))[0]) if max(power) > 0 else 0
    for lag in LAGS:
        to = np.abs(now[None] - now[:, None] - lag).argmin(1)
        t = np.flatnonzero((to > np.arange(T)) & (np.abs(now[to] - now - lag) <= max(lag / 3, 1.01)))
        t = t[t >= wait]
        if not len(t):
            t, to = np.arange(wait, T - 1), np.minimum(np.arange(T) + 1, T - 1)
        ok = (dead[to[t]] == dead[t])[..., None]
        dz, many = (z[to[t]] - z[t]) * ok, max(ok.sum(), 1)
        size = np.sqrt((dz ** 2).sum((0, 1)) / many)
        dz = dz / np.where(size > 1e-9, size, 1)
        together.append(np.einsum("tnd,tne->de", z[t] * ok, dz, optimize=True) / many)
        answers.append(np.einsum("tnd,tnj->dj", dz, u[t - wait] * ok, optimize=True) / many)
    t = np.arange(T - 1)                                                                           # what a reading has moved in a moment beside where another stood meanwhile: where the one is how fast the other moves, that is the same in every visit
    ok = (dead[1:] == dead[:-1])[..., None]
    meanwhile, moved = (x[t] + x[t + 1]) / 2 * ok, (x[t + 1] - x[t]) * ok / np.maximum(now[t + 1] - now[t], 1)[:, None, None]
    square, both = (meanwhile.astype(np.float64) ** 2).sum((0, 1)), np.einsum("tnd,tne->de", meanwhile, moved, optimize=True).astype(np.float64)
    slopes = both / np.maximum(square, 1e-30)[:, None]
    tight = both / np.maximum(np.sqrt(square[:, None] * (moved.astype(np.float64) ** 2).sum((0, 1))[None]), 1e-30)
    g = np.concatenate([np.zeros((1, n)), worth]).astype(np.float64)                               # how readings go with what is brought: where a body could be turned, only that tells which way is forward
    g = np.clip((g - g[1:].mean()) / max(g[1:].std(), 1e-9), -5, 5)
    g[0], step = 0, (z[1:] - z[:-1]) * (dead[1:] == dead[:-1])[..., None]
    step = step / np.maximum(np.sqrt((step ** 2).mean((0, 1))), 1e-9)
    soon = np.stack([g[k:T - 8 + k] for k in range(1, 9)]).mean(0)
    pays = np.stack([np.einsum("tnd,tn->d", z[1:], g[1:]) / (T - 1), np.einsum("tnd,tn->d", step, g[1:]) / (T - 1), np.einsum("tnd,tn->d", z[:T - 8], soon) / (T - 8)], 1) / n
    marks = np.concatenate([np.quantile(flat, PARTS, 0), x[:1].mean(1), *(x[np.abs(now - s).argmin()][None].mean(1) for s in SINCE)]).T
    out = {"together": np.stack(together), "answers": np.stack(answers), "shape": shape(marks, mean, std, live), "marks": marks, "slopes": slopes, "tight": tight, "pays": pays, "live": live.astype(float), "mean": mean, "std": std}
    out["reading"], out["joint"] = alone(out)
    out["push"], out["pushed"] = (np.stack(v) for v in zip(*(pushes(x, moves, dead, now, w) for w in range(WAITS))))
    out["wait"] = np.array(float(wait))
    return out


def pushes(x: np.ndarray, moves: np.ndarray, dead: np.ndarray, now: np.ndarray, wait: int) -> tuple:
    """By how much a move of a joint shifts a reading, for every tick that it is made, all joints at once; and how unsure that is, beside how large it is, squared. (readings, joints) both."""
    t = np.arange(wait, len(x) - 1)
    ok, tick = (dead[t + 1] == dead[t - wait])[..., None], (now[t + 1] - now[t])[:, None, None]
    m, d = moves[t - wait].astype(np.float64) * ok, (x[t + 1].astype(np.float64) - x[t]) * ok
    A = np.linalg.inv(np.einsum("tnj,tnk->jk", m * tick, m, optimize=True) + 1e-6 * np.eye(m.shape[2]))
    by = (A @ np.einsum("tnj,tnd->jd", m, d, optimize=True))                                        # moments that last longer tell more, as if each of their ticks had been seen
    off = ((d - np.einsum("tnj,jd->tnd", m * tick, by, optimize=True)) ** 2 / tick).sum((0, 1)) / max(ok.sum() - m.shape[2], 1)
    return by.T, (np.diag(A)[:, None] * off[None] * 3 / np.maximum(by ** 2, 1e-30)).T               # neighbouring moments tell nearly the same


def alone(a: dict) -> tuple:
    """What a reading, or a joint, is by itself, whatever the others are called: how strongly it goes with the rest, sorted."""
    top = lambda m, n: -np.sort(-np.abs(m), -1)[..., :n]                                                                                                                                          # noqa: E731
    c, b, own = a["together"], a["answers"], np.stack([np.diagonal(m) for m in a["together"][1:]], 1)
    few = min(b.shape[2], 6)
    return (np.concatenate([top(m, 10) for m in c] + [top(m.T, 10) for m in c[1:]] + [own, own] + [top(m, few) for m in b] * 2, 1),
            np.concatenate([top(m.T, 12) for m in b], 1))


def add(known: dict | None, a: dict) -> dict:
    """One more visit in what is known of a body: the mean of everything and how much it differs from visit to visit."""
    if known is None:
        return {"visits": 1, **{k: (v.astype(np.float32), np.zeros_like(v, np.float32)) for k, v in a.items()}}
    n, out = known["visits"] + 1, {}
    part = max(1 / n, 1 / 64)
    for k, v in a.items():
        mean, var = known[k]
        off = v - mean
        out[k] = (mean + part * off).astype(np.float32), ((1 - part) * (var + part * off ** 2)).astype(np.float32)
    return {"visits": n, **out}


def shape(marks: np.ndarray, mean: np.ndarray, std: np.ndarray, live: np.ndarray) -> np.ndarray:
    """The marks of readings whatever their units are; and where nought lies among them, which no unit and no sign moves."""
    by = np.where(live, std, 1)[:, None]
    far = np.arcsinh(np.stack([mean, marks[:, len(PARTS)]], 1) / by)
    return np.where(live[:, None], np.concatenate([np.clip((marks - mean[:, None]) / by, -8, 8), far, far], 1), 0.)


def turned_over(marks: np.ndarray) -> np.ndarray:
    """The marks of the same readings with the other sign."""
    n = len(PARTS)
    return -np.concatenate([marks[..., :n][..., ::-1], marks[..., n:]], -1)


class Fit:
    """How far a visit is from a body that is known when its wires are laid in some way. q: how much every reading of the visit is taken for every one of the body; m: that with its sign; r, k: the same for joints."""

    def __init__(self, a: dict, known: dict, floor: float, same: bool = True):
        """same: whether the task is the same as well, so that readings go with what is brought as they do there."""
        (M, V), (N, U) = known["together"], known["answers"]
        self.C, self.B, self.M, self.N = a["together"], a["answers"], M, N
        self.W, self.U = 1 / (V + floor ** 2), 1 / (U + floor ** 2)
        self.D, self.J = self.B.shape[1:]
        turned = lambda x: np.ascontiguousarray(x.transpose(0, 2, 1))                                                                                                                             # noqa: E731
        # both ways of every pair in one row of matrices: how one goes with the change of the other, and the other with its own
        both = lambda x: np.concatenate([x, turned(x[1:])]).astype(np.float32)                                                                                                                     # noqa: E731
        c, w, m = both(self.C), both(self.W), both(self.M)
        self.w, self.m = w, m
        self.cc, self.wt, self.mmt, self.c, self.mwt = c ** 2, turned(w), (m ** 2 * w).sum(0).T, c, turned(m * w)
        b, n, u = self.B.astype(np.float32), N, self.U
        self.bb, self.ut, self.nnt, self.b, self.nut = b ** 2, turned(u), (n ** 2 * u).sum(0).T, b, turned(n * u)
        self.bbt, self.u, self.nn, self.bt, self.nu = turned(b ** 2), u, (n ** 2 * u).sum(0), turned(b), n * u
        (S, T), (am, _) = known["shape"], known["live"]
        by = .5 / (T + max(floor, .05) ** 2)                                                        # neighbouring marks say nearly the same
        right, wrong = (((a_[:, None] - S[None]) ** 2 * by[None]).sum(-1) for a_ in (a["shape"], turned_over(a["shape"])))
        if same:
            (S, T), x = known["pays"], a["pays"]
            by = 2 / (T + floor ** 2)
            right, wrong = right + ((x[:, None] - S[None]) ** 2 * by[None]).sum(-1), wrong + ((x[:, None] + S[None]) ** 2 * by[None]).sum(-1)
        self.lone, self.lean = ((right + wrong) / 2 + 9. * (a["live"][:, None] != (am > .5)[None])).astype(np.float32), ((wrong - right) / 4).astype(np.float32)

    def readings(self, q, m, r, k) -> tuple:
        """For every reading of the visit and every one of the body: how badly they fit, and by how much one way round fits better than the other."""
        bad = self.lone + (self.cc @ q @ self.wt).sum(0) + (q @ self.mmt).sum(0)[None] + 2 * ((self.bb @ r @ self.ut).sum(0) + (r @ self.nnt).sum(0)[None])
        return bad, self.lean + (self.c @ m @ self.mwt).sum(0) + 2 * (self.b @ k @ self.nut).sum(0)

    def joints(self, q, m) -> tuple:
        return (self.bbt @ q @ self.u).sum(0) + (q @ self.nn).sum(0)[None], (self.bt @ m @ self.nu).sum(0)

    def nearer(self, P, sp, Q, sq) -> tuple:
        """Of all pairs of readings that could change places, each of them either way round, and of all readings that could turn round: which brings the whole nearest, reckoned exactly: by how much, the two, and which way round they lie then."""
        c, s, t, rows = self.c, sp.astype(np.float32), sq.astype(np.float32), np.arange(self.D)
        w, m = self.w[:, P][:, :, P], self.m[:, P][:, :, P]
        mw, mm, own = m * w, m * m * w, c[:, rows, rows]                                            # own: a reading with itself
        w_, m_, o_ = w[:, rows, rows], mw[:, rows, rows], mm[:, rows, rows]
        # i where j lies: beside all others, without itself and without j
        bad = (self.cc @ w.transpose(0, 2, 1)).sum(0) + mm.sum((0, 2))[None]
        lean = ((c * s) @ mw.transpose(0, 2, 1)).sum(0)
        turned = w.transpose(0, 2, 1), mw.transpose(0, 2, 1), mm.transpose(0, 2, 1)
        less = np.einsum("ki,kij->ij", own ** 2, turned[0]) + turned[2].sum(0) + np.einsum("kij,kj->ij", self.cc, w_) + o_.sum(0)[None]
        slant = s[:, None] * np.einsum("ki,kij->ij", own, turned[1]) + np.einsum("kij,kj->ij", c, m_) * s[None]
        alone = np.einsum("ki,kj->ij", own ** 2, w_) - 2 * np.einsum("ki,kj->ij", own, m_) + o_.sum(0)[None]
        u, n = self.u[:, P][:, :, Q], self.nu[:, P][:, :, Q]
        by = 2 * ((self.bb @ u.transpose(0, 2, 1)).sum(0) + (self.N[:, P][:, :, Q] * n).sum((0, 2))[None]) + self.lone[:, P]
        tilt = 2 * ((self.b * t) @ n.transpose(0, 2, 1)).sum(0) + self.lean[:, P]
        V, L = 2 * (bad - less) + alone + by, 2 * (lean - slant) + tilt
        at = 2 * (bad[rows, rows] - (own ** 2 * w_ + o_).sum(0)) + alone[rows, rows] + by[rows, rows]
        way = 2 * (lean[rows, rows] - s * (own * m_).sum(0)) + tilt[rows, rows]
        now = at - 2 * s * way
        old = 2 * ((self.cc * w).sum(0) + mm.sum(0)) - 4 * s[:, None] * s[None] * (c * mw).sum(0)
        new, both = 2 * ((self.cc * turned[0]).sum(0) + turned[2].sum(0)), 2 * (c * turned[1]).sum(0)
        gain = V + V.T + new - now[:, None] - now[None] + old
        best = 4 * s * way
        i = int(best.argmin())
        best, i, j, x, y = float(best[i]), i, i, -s[i], -s[i]
        for x_, y_ in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            g = gain - 2 * x_ * L - 2 * y_ * L.T - 2 * x_ * y_ * both
            np.fill_diagonal(g, np.inf)
            k = int(g.argmin())
            if g.flat[k] < best:
                best, (i, j), x, y = float(g.flat[k]), divmod(k, self.D), x_, y_
        return best, i, j, x, y

    def far(self, P, sp, Q, sq) -> float:
        """The same for wires that are laid, every pair counted twice and every reading by itself once."""
        rows, x, y = np.arange(self.D), sp * sp[:, None], sp[:, None] * sq
        M, W, N, U = self.M[:, P][:, :, P], self.W[:, P][:, :, P], self.N[:, P][:, :, Q], self.U[:, P][:, :, Q]
        c = ((self.C - x * M) ** 2 * W).sum((1, 2))
        return float(c[0] + 2 * c[1:].sum() + 2 * ((self.B - y * N) ** 2 * U).sum() + self.lone[rows, P].sum() - 2 * (sp * self.lean[rows, P]).sum())


def even(x: np.ndarray, rounds: int = 20) -> np.ndarray:
    """From how good every pair is to how much each is taken for each: rows and columns sum to one."""
    x = np.exp(x - x.max(1, keepdims=True)) + 1e-12
    for _ in range(rounds):
        x = x / x.sum(1, keepdims=True)
        x = x / x.sum(0, keepdims=True)
    return (x / x.sum(1, keepdims=True)).astype(np.float32)


def hard(P: np.ndarray, sign: np.ndarray, n: int) -> tuple:
    q = np.eye(n, dtype=np.float32)[P]
    return q, q * sign[:, None].astype(np.float32)


def settle(f: Fit, P, sp, Q, sq) -> tuple:
    """Joints go to where they fit best beside the readings as they lie: that is one matching. Then two readings change places, or one turns round, whatever brings it nearest; and again, until nothing does."""
    e, J, rows = f.far(P, sp, Q, sq), f.J, np.arange(f.D)
    for _ in range(4 * f.D):
        bad, lean = f.joints(*hard(P, sp, f.D))
        Q2 = pairs(bad - 2 * np.abs(lean))
        s2 = np.where(lean[np.arange(J), Q2] < 0, -1., 1.)
        new = f.far(P, sp, Q2, s2)
        if new < e:
            e, Q, sq = new, Q2, s2
        by, i, j, x, y = f.nearer(P, sp, Q, sq)
        if by > -1e-3 - 1e-6 * abs(e):
            break
        P2, s2 = P.copy(), sp.copy()
        P2[[i, j]], s2[i], s2[j] = P[[j, i]], x, y
        new = f.far(P2, s2, Q, sq)
        if new >= e:
            break
        e, P, sp = new, P2, s2
    return e, P[rows], sp, Q, sq


def once(fits: list, by: tuple, dice: np.random.Generator, start: float, wild: float, laid: tuple | None = None) -> tuple:
    """laid: which joint each is and which way round, if the readings are to be found for just that."""
    f = fits[-1]
    D, J, (ur, uj) = f.D, f.J, by
    luck = lambda n: dice.gumbel(size=(n, n))                                                                                                                                                     # noqa: E731
    q, r = even(-ur / 2 + wild * luck(D)), even(-uj / 2 + wild * luck(J))
    m, k = q * np.tanh(dice.normal(size=(D, D)) + f.lean / 8).astype(np.float32), r * np.tanh(dice.normal(size=(J, J))).astype(np.float32)
    if laid is not None:
        r, k = hard(*laid, J)
    for n, f in enumerate(fits):
        size, large = np.median(f.readings(q, m, r, k)[0]), np.median(f.joints(q, m)[0]) + 1e-9
        for heat in np.geomspace(start / 3 ** n, .02 if n < len(fits) - 1 else .003, 12):
            for _ in range(2):
                bad, lean = f.readings(q, m, r, k)
                q = .3 * q + .7 * even(-(bad - 2 * np.abs(lean)) / (heat * size) - ur * heat)
                m = q * np.tanh(2 * lean / (heat * size))
                if laid is not None:
                    continue
                bad, lean = f.joints(q, m)
                r = .3 * r + .7 * even(-(bad - 2 * np.abs(lean)) / (heat * large) - uj * heat)
                k = r * np.tanh(2 * lean / (heat * large))
    P, Q = pairs(-q), pairs(-r)
    return settle(fits[-1], P, np.where(m[np.arange(D), P] < 0, -1., 1.), Q, np.where(k[np.arange(J), Q] < 0, -1., 1.))


def find(a: dict, known: dict, seconds: float, seed: int = 0, same: bool = True, often: int = OFTEN, kicks: int = 400) -> list:
    """The wires of a visit laid to those of a body that is known, the nearest first: how far; for every reading and every joint which one it is there, and which way round. Those that are the same are named once.
    After the beginnings the nearest is shaken: a few of its readings change places by chance, all settles again, and what lies nearer is gone on from."""
    fits, dice, until, found = [Fit(a, known, x, same) for x in FLOORS], np.random.default_rng(seed), time.process_time() + seconds, {}
    by = tuple(((a[k][:, None] - known[k][0][None]) ** 2 / (known[k][1][None] + .05 ** 2)).mean(-1).astype(np.float32) for k in ("reading", "joint"))

    def put(x: tuple) -> tuple:
        found[(tuple(x[1]), tuple(x[2]), tuple(x[3]), tuple(x[4]))] = x
        return x

    for n in range(often):
        put(once(fits, by, dice, STARTS[n % len(STARTS)], .5 if n < 2 else 1.))
        if time.process_time() > until - seconds / 2:
            break
    _, _, _, Q, sq = min(found.values(), key=lambda x: x[0])
    J = len(Q)                                                                                     # many bodies are much the same the other way round: what is forward in one way is backward in the other, and little tells them apart
    ways = [(np.array(o), np.array(w)) for o in permutations(range(J)) for w in product((-1., 1.), repeat=J)] if J <= 2 else [(Q, -sq)]
    for laid in ways:
        if time.process_time() > until - seconds / 4:
            break
        put(once(fits, by, dice, STARTS[0], 0., laid))
    f, vain = fits[-1], 0
    best = min(found.values(), key=lambda x: x[0])
    while vain < kicks and time.process_time() < until and f.D > 3:
        _, P, sp, Q, sq = best
        P, sp, i = P.copy(), sp.copy(), dice.choice(f.D, min(int(dice.integers(3, 8)), f.D), replace=False)
        P[i], sp[i] = np.roll(P[i], 1), dice.choice([-1., 1.], len(i))
        new = put(settle(f, P, sp, Q, sq))
        best, vain = (new, 0) if new[0] < best[0] - 1e-3 else (best, vain + 1)
    return sorted(found.values(), key=lambda x: x[0])


def units(a: dict, known: dict, P: np.ndarray, sp: np.ndarray, sure_: bool = False, Q: np.ndarray | None = None, sq: np.ndarray | None = None, wait: int = 0):
    """By what a reading has to be taken to stand where it would at home. Only signs and units are changed there, nothing is added: so its marks say how much it is, each weighed by how much it differs from visit to visit. And where one reading is
    how fast another moves, the one tells the unit of the other: that holds in every visit, whatever its laws are. All that is said is laid together, in logarithms, by how sure it is."""
    (m, v), std, live = known["marks"], known["std"][0].astype(np.float64), (a["live"] > 0) & (known["live"][0][P] > .5)
    here, there = np.where(sp[:, None] < 0, turned_over(a["marks"]), a["marks"]).astype(np.float64), m[P].astype(np.float64)
    by, usual = 1 / (v[P].astype(np.float64) + (.02 * std[P][:, None]) ** 2 + 1e-12), std[P] / np.maximum(a["std"], 1e-30)
    slope = (here * there * by).sum(1) / np.maximum((here ** 2 * by).sum(1), 1e-30)
    firm = (there ** 2 * by).sum(1)                                                                # where nothing but nought is known of a reading only how much it varies tells its unit; but often it stands nearly still in one visit and not in another
    slope = np.where(live & ((slope > 0) & (firm > FIRM) | (slope > .1 * usual) & (slope < 10 * usual)), slope, usual)
    log, sure = np.log(np.maximum(slope, 1e-30)), 1 / (3 / np.maximum(firm, 1e-9) + .01 ** 2)
    (k, kv), (r, _) = known["slopes"], known["tight"]
    k, kv, r = k[P][:, P].astype(np.float64), kv[P][:, P].astype(np.float64), r[P][:, P]
    off = kv / np.maximum(k ** 2, 1e-30)
    link = (np.abs(r) > .7) & (np.abs(a["tight"]) > .7) & (off < .5 ** 2) & live[:, None] & live[None]
    np.fill_diagonal(link, False)
    n, way = len(P), np.where(link, np.log(np.maximum(np.abs(a["slopes"]), 1e-30)) - np.log(np.maximum(np.abs(k), 1e-30)), 0.)    # by how much the first has to be taken more than the second
    w = np.where(link, 1 / ((1 - np.minimum(np.abs(r), np.abs(a["tight"])) ** 2) + .03 ** 2), 0.)
    A, b, out, into = np.zeros((n + 1, n + 1)), np.zeros(n + 1), w.sum(1), w.sum(0)                 # the last one: how much faster or slower time goes in this visit than at home, which is the same for all of them
    A[:n, :n], b[:n] = np.diag(sure + out + into) - w - w.T, sure * log + (w * way).sum(1) - (w * way).sum(0)
    A[n, :n] = A[:n, n] = out - into
    A[n, n], b[n] = out.sum() + 1 / (np.median(off[link]) + .02 ** 2 if link.any() else 1.), (w * way).sum()
    if Q is not None and "push" in known:                                                          # and what a joint shifts a reading by tells its unit, as far as that was the same in every visit; where all of them answer more or less than at home, the laws are others here
        (m, v), here = known["push"], a["push"][wait] * sq
        m, v = m[0][P][:, Q].astype(np.float64), v[0][P][:, Q].astype(np.float64)
        off = np.where(here * m * sp[:, None] > 0, v / np.maximum(m ** 2, 1e-30) + a["pushed"][wait], np.inf)
        f, rows = off.argmin(1), np.arange(n)
        off = off[rows, f]
        ok = live & (off < .4 ** 2)
        w = np.where(ok, 1 / (np.where(ok, off, 1.) / 2 + .03 ** 2), 0.)
        way = np.where(ok, np.log(np.maximum(np.abs(m[rows, f]), 1e-30)) - np.log(np.maximum(np.abs(here[rows, f]), 1e-30)), 0.)
        B = np.zeros((n + 2, n + 2))
        B[:n + 1, :n + 1] = A
        B[rows, rows] += w
        B[rows, -1] = B[-1, rows] = w
        B[-1, -1] = w.sum() + 1 / (np.median(off[ok]) / 2 + .03 ** 2 if ok.any() else 1.)
        b[:n] += w * way
        A, b = B, np.append(b, (w * way).sum())
    by = sp * np.exp(np.linalg.solve(A, b)[:n]) * live
    return (by, A[:n, :n] - A[:n, n:] @ np.linalg.solve(A[n:, n:], A[n:, :n])) if sure_ else by
