"""Kinds of problem that no rule is improved on: learning, control, scheduling and assignment,
and the fitting of scientific models, each posed through the one interface of ``engine``: a black
box over a vector of numbers, an initial guess and a typical scale.

A *category* (``digits``, ``pendulum``, ``flowshop``, ...) makes problem instances from a seed.
An instance gives the rule ``values(X, generation)`` (what the search sees: possibly a minibatch
or a few noisy episodes) and ``report(x)`` (how good a recommendation is: on held-out data, many
episodes, or the noise-free model). Everything is generated here or read from the data sets that
ship inside scikit-learn; nothing is downloaded.

``SEALED`` categories are read by registered tests only. ``DEV`` categories are other categories of
the same kinds, for development.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import engine as E


@dataclass
class Problem:
    category: str
    d: int
    sigma0: float
    N: int
    T: int
    values: callable                    # (X[n, d], generation) -> f[n], lower is better
    report: callable                    # (x[d]) -> float, lower is better
    x0: np.ndarray = field(default=None)

    def __post_init__(self):
        if self.x0 is None:
            self.x0 = np.zeros(self.d)


def _rng(category: str, seed: int, salt: int = 0) -> np.random.Generator:
    key = [20261219, int(seed), int(salt)] + [ord(c) for c in category]
    return np.random.default_rng(key)


# ----------------------------------------------------------------------------- small networks

def _mlp_shapes(n_in, n_hid, n_out):
    return n_in * n_hid + n_hid + n_hid * n_out + n_out


def _mlp_forward(X, data, n_in, n_hid, n_out):
    """X[n, d] are n networks; data[b, n_in]. Returns outputs[n, b, n_out]."""
    n = X.shape[0]
    a = n_in * n_hid
    W1 = X[:, :a].reshape(n, n_in, n_hid)
    b1 = X[:, a:a + n_hid]
    W2 = X[:, a + n_hid:a + n_hid + n_hid * n_out].reshape(n, n_hid, n_out)
    b2 = X[:, a + n_hid + n_hid * n_out:]
    H = np.tanh(np.einsum("bi,nih->nbh", data, W1) + b1[:, None, :])
    return np.einsum("nbh,nho->nbo", H, W2) + b2[:, None, :]


def _xent(logits, y):
    z = logits - logits.max(axis=2, keepdims=True)
    logp = z - np.log(np.exp(z).sum(axis=2, keepdims=True))
    return -np.take_along_axis(logp, y[None, :, None], axis=2)[:, :, 0].mean(axis=1)


def _classification(category, loader, seed):
    from sklearn import datasets
    bunch = getattr(datasets, loader)()
    Xd, yd = np.asarray(bunch.data, dtype=np.float64), np.asarray(bunch.target, dtype=np.int64)
    rng = _rng(category, seed)
    perm = rng.permutation(Xd.shape[0])
    n_tr = int(0.7 * Xd.shape[0])
    tr, te = perm[:n_tr], perm[n_tr:]
    mu, sd = Xd[tr].mean(axis=0), Xd[tr].std(axis=0) + 1e-9
    Xtr, Xte, ytr, yte = (Xd[tr] - mu) / sd, (Xd[te] - mu) / sd, yd[tr], yd[te]
    n_in, n_out = Xd.shape[1], int(yd.max()) + 1
    n_hid = int(rng.choice([8, 16])) if n_in <= 40 else 8
    d = _mlp_shapes(n_in, n_hid, n_out)
    mb = min(256 if n_in <= 40 else 128, n_tr)

    def values(X, g):
        idx = _rng(category, seed, 1000 + g).choice(n_tr, size=mb, replace=False)
        return _xent(_mlp_forward(X, Xtr[idx], n_in, n_hid, n_out), ytr[idx])

    def report(x):
        return float(_xent(_mlp_forward(x[None, :], Xte, n_in, n_hid, n_out), yte)[0])

    return Problem(category, d, 0.5, 32, 50, values, report)


def _regression_tabular(category, loader, seed):
    from sklearn import datasets
    bunch = getattr(datasets, loader)()
    Xd, yd = np.asarray(bunch.data, dtype=np.float64), np.asarray(bunch.target, dtype=np.float64)
    rng = _rng(category, seed)
    perm = rng.permutation(Xd.shape[0])
    n_tr = int(0.7 * Xd.shape[0])
    tr, te = perm[:n_tr], perm[n_tr:]
    mu, sd = Xd[tr].mean(axis=0), Xd[tr].std(axis=0) + 1e-9
    ym, ys = yd[tr].mean(), yd[tr].std() + 1e-9
    Xtr, Xte, ytr, yte = (Xd[tr] - mu) / sd, (Xd[te] - mu) / sd, (yd[tr] - ym) / ys, (yd[te] - ym) / ys
    n_in, n_hid = Xd.shape[1], int(rng.choice([4, 8]))
    d = _mlp_shapes(n_in, n_hid, 1)
    mb = min(256, n_tr)

    def values(X, g):
        idx = _rng(category, seed, 1000 + g).choice(n_tr, size=mb, replace=False)
        out = _mlp_forward(X, Xtr[idx], n_in, n_hid, 1)[:, :, 0]
        return ((out - ytr[idx][None, :]) ** 2).mean(axis=1)

    def report(x):
        out = _mlp_forward(x[None, :], Xte, n_in, n_hid, 1)[0, :, 0]
        return float(((out - yte) ** 2).mean())

    return Problem(category, d, 0.5, 32, 50, values, report)


# ----------------------------------------------------------------------------- forecasting

def _series(category, rng):
    n = 1400
    if category == "mackey_glass":
        tau, x = int(rng.integers(15, 22)), np.full(n + 200, 1.2)
        x[:tau + 1] += 0.1 * rng.standard_normal(tau + 1)
        for t in range(tau, n + 199):
            x[t + 1] = x[t] + 0.2 * x[t - tau] / (1.0 + x[t - tau] ** 10) - 0.1 * x[t]
        s = x[200:]
    elif category == "lorenz":
        v = np.array([1.0, 1.0, 20.0]) + rng.standard_normal(3)
        rho, out, dt = 28.0 + rng.uniform(-2, 2), np.empty(n * 4), 0.01
        for t in range(n * 4):
            dv = np.array([10.0 * (v[1] - v[0]), v[0] * (rho - v[2]) - v[1], v[0] * v[1] - 8.0 / 3.0 * v[2]])
            v = v + dt * dv
            out[t] = v[0]
        s = out[::4]
    else:  # "sines": a sum of three sines with noise (development)
        t = np.arange(n)
        s = sum(rng.uniform(0.5, 1.5) * np.sin(2 * np.pi * t / rng.uniform(8, 60) + rng.uniform(0, 6.28)) for _ in range(3))
        s = s + 0.1 * rng.standard_normal(n)
    return (s - s.mean()) / (s.std() + 1e-9)


def _forecast(category, seed):
    rng = _rng(category, seed)
    s = _series(category, rng)
    lag, n_hid = 8, 8
    W = np.lib.stride_tricks.sliding_window_view(s, lag + 1)
    Xall, yall = W[:, :lag], W[:, lag]
    n_tr = int(0.7 * Xall.shape[0])
    Xtr, ytr, Xte, yte = Xall[:n_tr], yall[:n_tr], Xall[n_tr:], yall[n_tr:]
    d = _mlp_shapes(lag, n_hid, 1)

    def values(X, g):
        idx = _rng(category, seed, 1000 + g).choice(n_tr, size=256, replace=False)
        out = _mlp_forward(X, Xtr[idx], lag, n_hid, 1)[:, :, 0]
        return ((out - ytr[idx][None, :]) ** 2).mean(axis=1)

    def report(x):
        out = _mlp_forward(x[None, :], Xte, lag, n_hid, 1)[0, :, 0]
        return float(((out - yte) ** 2).mean())

    return Problem(category, d, 0.5, 32, 50, values, report)


# ----------------------------------------------------------------------------- control

def _policy(X, obs, n_obs, n_hid, n_act):
    """X[n, d]; obs[n, e, n_obs] -> actions[n, e, n_act] in [-1, 1]."""
    n = X.shape[0]
    a = n_obs * n_hid
    W1 = X[:, :a].reshape(n, n_obs, n_hid)
    b1 = X[:, a:a + n_hid]
    W2 = X[:, a + n_hid:a + n_hid + n_hid * n_act].reshape(n, n_hid, n_act)
    b2 = X[:, a + n_hid + n_hid * n_act:]
    H = np.tanh(np.einsum("neo,noh->neh", obs, W1) + b1[:, None, :])
    return np.tanh(np.einsum("neh,nha->nea", H, W2) + b2[:, None, :])


def _control(category, seed):
    rng = _rng(category, seed)
    n_hid, steps = 8, 200
    par = rng.uniform(0.8, 1.2, size=4)            # physical parameters of this instance

    if category == "pendulum":
        n_obs, n_act = 3, 1

        def rollout(X, init):
            n, e = X.shape[0], init.shape[0]
            th = np.broadcast_to(init[None, :, 0], (n, e)).copy()
            om = np.broadcast_to(init[None, :, 1], (n, e)).copy()
            g, m, l = 10.0, par[0], par[1]
            cost = np.zeros((n, e))
            for _ in range(steps):
                obs = np.stack([np.cos(th), np.sin(th), om / 8.0], axis=2)
                u = 2.0 * _policy(X, obs, n_obs, n_hid, n_act)[:, :, 0]
                ang = ((th + np.pi) % (2 * np.pi)) - np.pi
                cost += ang ** 2 + 0.1 * om ** 2 + 0.001 * u ** 2
                om = np.clip(om + (3 * g / (2 * l) * np.sin(th) + 3.0 / (m * l * l) * u) * 0.05, -8.0, 8.0)
                th = th + om * 0.05
            return cost.mean(axis=1) / steps

        def draw(r, e):
            return np.stack([r.uniform(-np.pi, np.pi, e), r.uniform(-1, 1, e)], axis=1)

    elif category == "cartpole":
        n_obs, n_act = 4, 1

        def rollout(X, init):
            n, e = X.shape[0], init.shape[0]
            s = np.broadcast_to(init[None, :, :], (n, e, 4)).copy()
            mc, mp, l = par[0], 0.1 * par[1], 0.5 * par[2]
            failed = np.zeros((n, e), dtype=bool)
            cost = np.zeros((n, e))
            for _ in range(steps):
                x, xd, th, thd = s[:, :, 0], s[:, :, 1], s[:, :, 2], s[:, :, 3]
                obs = np.stack([x / 2.4, xd / 3.0, th / 0.21, thd / 3.0], axis=2)
                F = 10.0 * _policy(X, obs, n_obs, n_hid, n_act)[:, :, 0]
                st, ct = np.sin(th), np.cos(th)
                tmp = (F + mp * l * thd ** 2 * st) / (mc + mp)
                thacc = (9.8 * st - ct * tmp) / (l * (4.0 / 3.0 - mp * ct ** 2 / (mc + mp)))
                xacc = tmp - mp * l * thacc * ct / (mc + mp)
                new = np.stack([x + 0.02 * xd, xd + 0.02 * xacc, th + 0.02 * thd, thd + 0.02 * thacc], axis=2)
                s = np.where(failed[:, :, None], s, new)
                failed |= (np.abs(s[:, :, 2]) > 0.21) | (np.abs(s[:, :, 0]) > 2.4)
                cost += np.where(failed, 1.0, 0.1 * (s[:, :, 2] / 0.21) ** 2 + 0.05 * (s[:, :, 0] / 2.4) ** 2)
            return cost.mean(axis=1) / steps

        def draw(r, e):
            return r.uniform(-0.1, 0.1, size=(e, 4))

    elif category == "acrobot":
        n_obs, n_act = 6, 1

        def rollout(X, init):
            n, e = X.shape[0], init.shape[0]
            s = np.broadcast_to(init[None, :, :], (n, e, 4)).copy()
            m1, m2, l1 = par[0], par[1], par[2]
            lc1 = lc2 = 0.5
            I1 = I2 = 1.0
            cost = np.zeros((n, e))
            for _ in range(steps):
                t1, t2, d1, d2 = s[:, :, 0], s[:, :, 1], s[:, :, 2], s[:, :, 3]
                obs = np.stack([np.cos(t1), np.sin(t1), np.cos(t2), np.sin(t2), d1 / 12.57, d2 / 28.27], axis=2)
                tau = 4.0 * _policy(X, obs, n_obs, n_hid, n_act)[:, :, 0]   # torque limit 4: at 1 no rule moves it
                dd1 = m1 * lc1 ** 2 + m2 * (l1 ** 2 + lc2 ** 2 + 2 * l1 * lc2 * np.cos(t2)) + I1 + I2
                dd2 = m2 * (lc2 ** 2 + l1 * lc2 * np.cos(t2)) + I2
                phi2 = m2 * lc2 * 9.8 * np.cos(t1 + t2 - np.pi / 2)
                phi1 = (-m2 * l1 * lc2 * d2 ** 2 * np.sin(t2) - 2 * m2 * l1 * lc2 * d2 * d1 * np.sin(t2)
                        + (m1 * lc1 + m2 * l1) * 9.8 * np.cos(t1 - np.pi / 2) + phi2)
                a2 = (tau + dd2 / dd1 * phi1 - m2 * l1 * lc2 * d1 ** 2 * np.sin(t2) - phi2) / (m2 * lc2 ** 2 + I2 - dd2 ** 2 / dd1)
                a1 = -(dd2 * a2 + phi1) / dd1
                d1 = np.clip(d1 + 0.05 * a1, -12.57, 12.57)
                d2 = np.clip(d2 + 0.05 * a2, -28.27, 28.27)
                s = np.stack([t1 + 0.05 * d1, t2 + 0.05 * d2, d1, d2], axis=2)
                height = -np.cos(s[:, :, 0]) - np.cos(s[:, :, 0] + s[:, :, 1])     # in [-2, 2]
                cost += (2.0 - height) / 4.0
            return cost.mean(axis=1) / steps

        def draw(r, e):
            return r.uniform(-0.1, 0.1, size=(e, 4))

    else:  # "reacher": a point mass with drag driven to a target (development)
        n_obs, n_act = 6, 2

        def rollout(X, init):
            n, e = X.shape[0], init.shape[0]
            pos = np.zeros((n, e, 2))
            vel = np.zeros((n, e, 2))
            tgt = np.broadcast_to(init[None, :, :2], (n, e, 2))
            cost = np.zeros((n, e))
            for _ in range(100):
                obs = np.concatenate([pos, vel, tgt], axis=2)
                u = _policy(X, obs, n_obs, n_hid, n_act)
                vel = vel + 0.1 * (2.0 * par[0] * u - 0.5 * par[1] * vel)
                pos = pos + 0.1 * vel
                cost += ((pos - tgt) ** 2).sum(axis=2) + 0.01 * (u ** 2).sum(axis=2)
            return cost.mean(axis=1) / 100

        def draw(r, e):
            return r.uniform(-1, 1, size=(e, 4))

    d = _mlp_shapes(n_obs, n_hid, n_act)
    eval_init = draw(_rng(category, seed, 7), 32)

    def values(X, g):
        return rollout(X, draw(_rng(category, seed, 1000 + g), 4))

    def report(x):
        return float(rollout(x[None, :], eval_init)[0])

    return Problem(category, d, 0.5, 32, 50, values, report)


# ----------------------------------------------------------------------------- scheduling and assignment

def _combinatorial(category, seed):
    rng = _rng(category, seed)
    if category == "flowshop":
        J, M = int(rng.choice([20, 30])), int(rng.choice([5, 10]))
        Pt = rng.integers(1, 100, size=(J, M)).astype(np.float64)

        def values(X, g=0):
            perm = np.argsort(X, axis=1, kind="stable")
            C = np.zeros((X.shape[0], M))
            for k in range(J):
                p = Pt[perm[:, k]]
                C[:, 0] += p[:, 0]
                for m in range(1, M):
                    C[:, m] = np.maximum(C[:, m], C[:, m - 1]) + p[:, m]
            return C[:, -1]
        d = J
    elif category == "quadassign":
        n = int(rng.choice([12, 16, 20]))
        F = rng.integers(0, 100, size=(n, n)).astype(np.float64)
        D = rng.integers(1, 100, size=(n, n)).astype(np.float64)
        F, D = np.triu(F, 1) + np.triu(F, 1).T, np.triu(D, 1) + np.triu(D, 1).T

        def values(X, g=0):
            perm = np.argsort(X, axis=1, kind="stable")
            return (F[None, :, :] * D[perm[:, :, None], perm[:, None, :]]).sum(axis=(1, 2))
        d = n
    elif category == "maxcut":
        n = int(rng.choice([40, 60, 80]))
        Wm = np.triu((rng.random((n, n)) < 0.2) * rng.integers(1, 10, size=(n, n)), 1).astype(np.float64)
        Wm = Wm + Wm.T

        def values(X, g=0):
            s = np.where(X >= 0.0, 1.0, -1.0)
            return -0.25 * (Wm.sum() - np.einsum("ni,ij,nj->n", s, Wm, s))
        d = n
    elif category == "knapsack":
        n, m = int(rng.choice([30, 50])), 5
        A = rng.integers(1, 100, size=(m, n)).astype(np.float64)
        v = A.mean(axis=0) + rng.uniform(0, 50, size=n)
        b = 0.4 * A.sum(axis=1)

        def values(X, g=0):
            z = (X > 0.0).astype(np.float64)
            over = np.maximum(0.0, z @ A.T - b[None, :]) / b[None, :]
            return -(z @ v) + 4.0 * v.sum() * over.sum(axis=1)
        d = n
    else:  # "tardiness": single-machine total weighted tardiness (development)
        n = int(rng.choice([20, 30]))
        p = rng.integers(1, 100, size=n).astype(np.float64)
        w = rng.integers(1, 10, size=n).astype(np.float64)
        due = rng.uniform(0.2, 0.8, size=n) * p.sum()

        def values(X, g=0):
            perm = np.argsort(X, axis=1, kind="stable")
            C = np.cumsum(p[perm], axis=1)
            return (w[perm] * np.maximum(0.0, C - due[perm])).sum(axis=1)
        d = n

    def report(x):
        return float(values(x[None, :])[0])

    x0 = 0.01 * rng.standard_normal(d)                 # ties broken at random, once
    return Problem(category, d, 1.0, 32, 50, values, report, x0=x0)


# ----------------------------------------------------------------------------- scientific models

def _rk4(fun, y0, dt, steps):
    y, out = y0, [y0]
    for _ in range(steps):
        k1 = fun(y)
        k2 = fun(y + 0.5 * dt * k1)
        k3 = fun(y + 0.5 * dt * k2)
        k4 = fun(y + dt * k3)
        y = y + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        out.append(y)
    return np.stack(out, axis=-1)                      # [..., state, time]


def _model_fit(category, seed):
    rng = _rng(category, seed)
    steps = 100
    if category == "oscillator":           # damped driven oscillator; observed: position
        true = np.array([rng.uniform(1.0, 3.0), rng.uniform(0.05, 0.4), rng.uniform(0.5, 2.0), rng.uniform(0.5, 3.0)])
        dt = 0.1

        def sim(p):
            w, z, A, wd = p[..., 0], p[..., 1], p[..., 2], p[..., 3]

            def fun(y):
                x, v, t = y[..., 0], y[..., 1], y[..., 2]
                return np.stack([v, -2 * z * w * v - w * w * x + A * np.cos(wd * t), np.ones_like(t)], axis=-1)
            y0 = np.zeros(p.shape[:-1] + (3,)); y0[..., 0] = 1.0
            return _rk4(fun, y0, dt, steps)[..., 0, :]
    elif category == "lotka_volterra":     # observed: both populations
        true = np.array([rng.uniform(0.8, 1.5), rng.uniform(0.3, 0.6), rng.uniform(0.8, 1.5), rng.uniform(0.2, 0.5)])
        dt = 0.1

        def sim(p):
            a, b, c, dl = p[..., 0], p[..., 1], p[..., 2], p[..., 3]

            def fun(y):
                x, z = y[..., 0], y[..., 1]
                return np.stack([a * x - b * x * z, dl * x * z - c * z], axis=-1)
            y0 = np.zeros(p.shape[:-1] + (2,)); y0[..., 0] = 2.0; y0[..., 1] = 1.0
            tr = _rk4(fun, y0, dt, steps)
            return np.concatenate([tr[..., 0, :], tr[..., 1, :]], axis=-1)
    elif category == "epidemic":           # SIR; observed: the infected share
        true = np.array([rng.uniform(0.8, 2.0), rng.uniform(0.2, 0.6), rng.uniform(0.005, 0.05)])
        dt = 0.2

        def sim(p):
            b, c, i0 = p[..., 0], p[..., 1], np.minimum(p[..., 2], 0.9)

            def fun(y):
                s, i = y[..., 0], y[..., 1]
                return np.stack([-b * s * i, b * s * i - c * i], axis=-1)
            y0 = np.stack([1.0 - i0, i0], axis=-1)
            return _rk4(fun, y0, dt, steps)[..., 1, :]
    elif category == "pharmacokinetics":   # two compartments; observed: central concentration
        true = np.array([rng.uniform(0.3, 1.0), rng.uniform(0.1, 0.5), rng.uniform(0.1, 0.4), rng.uniform(5.0, 20.0)])
        dt = 0.2

        def sim(p):
            k12, k21, ke, V = p[..., 0], p[..., 1], p[..., 2], p[..., 3]

            def fun(y):
                c1, c2 = y[..., 0], y[..., 1]
                return np.stack([-(k12 + ke) * c1 + k21 * c2, k12 * c1 - k21 * c2], axis=-1)
            y0 = np.stack([100.0 / V, np.zeros_like(V)], axis=-1)
            return _rk4(fun, y0, dt, steps)[..., 0, :]
    else:                                  # "growth": logistic growth (development)
        true = np.array([rng.uniform(0.3, 1.0), rng.uniform(5.0, 20.0), rng.uniform(0.2, 1.0)])
        dt = 0.2

        def sim(p):
            r, K = p[..., 0], p[..., 1]

            def fun(y):
                return r[..., None] * y * (1.0 - y / K[..., None])
            return _rk4(fun, p[..., 2:3], dt, steps)[..., 0, :]

    clean = sim(true)
    noisy = clean * (1.0 + 0.05 * rng.standard_normal(clean.shape)) + 0.02 * clean.std() * rng.standard_normal(clean.shape)
    guess = true * np.exp(rng.uniform(-1.0, 1.0, size=true.shape))
    var = float(clean.var()) + 1e-12

    def err(X, target):
        with np.errstate(all="ignore"):
            out = sim(guess[None, :] * np.exp(np.clip(X, -20.0, 20.0)))
            e = ((out - target[None, :]) ** 2).mean(axis=1) / var
        return np.where(np.isfinite(e), np.minimum(e, 1e6), 1e6)

    def values(X, g=0):
        return err(X, noisy)

    def report(x):
        return float(err(x[None, :], clean)[0])

    return Problem(category, true.shape[0], 0.5, 16, 50, values, report)


# ----------------------------------------------------------------------------- registry

SEALED = {
    "learning": ("digits", "wine", "breast_cancer", "diabetes", "mackey_glass", "lorenz"),
    "control": ("pendulum", "cartpole", "acrobot"),
    "combinatorial": ("flowshop", "quadassign", "maxcut", "knapsack"),
    "model_fit": ("oscillator", "lotka_volterra", "epidemic", "pharmacokinetics"),
}
DEV = {
    "learning": ("iris", "sines"),
    "control": ("reacher",),
    "combinatorial": ("tardiness",),
    "model_fit": ("growth",),
}
_LOADERS = {"digits": "load_digits", "wine": "load_wine", "breast_cancer": "load_breast_cancer", "iris": "load_iris"}


def make(category: str, seed: int) -> Problem:
    if category in _LOADERS:
        return _classification(category, _LOADERS[category], seed)
    if category == "diabetes":
        return _regression_tabular(category, "load_diabetes", seed)
    if category in ("mackey_glass", "lorenz", "sines"):
        return _forecast(category, seed)
    if category in ("pendulum", "cartpole", "acrobot", "reacher"):
        return _control(category, seed)
    if category in ("flowshop", "quadassign", "maxcut", "knapsack", "tardiness"):
        return _combinatorial(category, seed)
    if category in ("oscillator", "lotka_volterra", "epidemic", "pharmacokinetics", "growth"):
        return _model_fit(category, seed)
    raise KeyError(category)


def kind_of(category: str) -> str:
    for table in (SEALED, DEV):
        for kind, cats in table.items():
            if category in cats:
                return kind
    raise KeyError(category)


def run(rule: E.Rule, problem: Problem, seed: int, T: int | None = None) -> dict:
    """One rule on one problem instance: what the rule's recommended mean is worth (``report``),
    and the same for the initial guess."""
    T = problem.T if T is None else T
    s = E.Search(rule, d=problem.d, N=problem.N, T=T, x0=problem.x0, sigma0=problem.sigma0, seed=seed)
    for g in range(T):
        X = s.ask()
        f = np.asarray(problem.values(X, g), dtype=np.float64)
        s.tell(np.where(np.isfinite(f), f, np.inf))
    m = s.mean()
    r = problem.report(m) if np.all(np.isfinite(m)) else float("inf")
    return {"report": float(r) if np.isfinite(r) else float("inf"), "start": float(problem.report(problem.x0))}
