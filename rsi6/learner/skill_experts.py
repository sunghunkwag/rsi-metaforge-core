"""Observation-only prediction candidates. Their order is part of the learned policy."""
import numpy as np

from rsi6.learner import design_t


def names(ordered):
    if ordered:
        return ("last", "smooth", "damped_drift", "seasonal", "difference_ar", "theta")
    return ("nearest", "ridge", "quadratic", "signed_power", "local_linear", "log_kernel")


def _ordered(history, horizon):
    """Predict a contiguous future block. Infer any period from the observations."""
    steps = np.arange(1, horizon + 1)
    smooth = design_t._forecast(dict(model="level", alpha=0.4, season=False, y="raw"),
                                history, horizon)
    # Medians of two adjacent windows resist endpoint spikes. The slope decays with lead.
    width = min(8, len(history) // 2)
    recent = np.median(history[-width:])
    earlier = np.median(history[-2 * width:-width])
    slope = (recent - earlier) / width
    drift = recent + slope * ((width - 1) / 2 + np.cumsum(0.9 ** steps))

    period = design_t._period(history, 0.3)
    if period:
        cycles = history[-3 * period:].reshape(3, period)
        levels = cycles.mean(axis=1, keepdims=True)
        pattern = np.median(cycles - levels, axis=0)
        seasonal = levels[-1, 0] + np.resize(pattern, horizon)
    else:
        seasonal = design_t._forecast(dict(model="trend", alpha=0.65, beta=0.15, phi=0.85,
                                           season=False, y="raw"), history, horizon)

    spread = np.std(history)
    scaled = (history - history[-1]) / spread
    ar = design_t._forecast(dict(model="ar", p=3, diff=True, lam=-3, season=False, y="raw"),
                            scaled, horizon) * spread + history[-1]
    theta = design_t._forecast(dict(model="theta", alpha=0.75, w=0.5, season=False, y="raw"),
                               history, horizon)
    return np.stack([np.full(horizon, history[-1]), smooth, drift, seasonal, ar, theta])


def _log_kernel(x, y, q):
    """Predict with the log-space RBF kernel using off-diagonal distances."""
    dxx = design_t._d2(x, x)
    # Tiny positive self-distances from the Gram product can change the
    # median's rank after a unit conversion or column permutation.
    np.fill_diagonal(dxx, 0.)
    positive = dxx[dxx > 0]
    width = 2 * .65**2 * (np.median(positive) if positive.size else 1.)
    mean = y.mean()
    gram = np.exp(-dxx / width) + (1e-6 * len(x) + 1e-10) * np.eye(len(x))
    alpha = np.linalg.solve(gram, y - mean)
    return np.exp(-design_t._d2(q, x) / width) @ alpha + mean


def _unordered(x, y, q):
    # Rescale before forming second moments. The training columns alone set every scale.
    scale = np.max(np.abs(x), axis=0)
    scale = np.where(scale > 0, scale, 1.0)
    with np.errstate(over="ignore"):
        x, q = x / scale, np.clip(q / scale, -1e8, 1e8)
    raw, queries = design_t.xmap(x, q, "z")
    log_x, log_q = design_t.xmap(x, q, "log")
    # Fit magnitude for an entirely negative response and put its sign back after decoding.
    sign = -1.0 if np.all(y < 0) else 1.0
    log_y, inverse = design_t.ymap(sign * y, "log")
    nearest = y[np.argmin(design_t._d2(queries, raw), axis=1)]
    _, linear = design_t._ridge(raw, y, queries, degree=1, lam=1e-5)
    _, quadratic = design_t._ridge(raw, y, queries, degree=2, lam=1e-5)
    _, power = design_t._ridge(log_x, log_y, log_q, degree=1, lam=1e-6)
    _, local = design_t._loclin(raw, y, queries, K=max(12, 3 * raw.shape[1]), lam=1e-4)
    kernel = _log_kernel(log_x, log_y, log_q)
    return np.stack([nearest, linear, quadratic, sign * inverse(power), local, sign * inverse(kernel)])


def candidates(x, y, q, ordered):
    """Return one row per predictor and one column per query, in the supplied query order."""
    x, y, q = (np.asarray(values, dtype=float) for values in (x, y, q))
    if (x.ndim != 2 or q.ndim != 2 or x.shape[1] != q.shape[1] or not x.shape[1]
            or y.shape != (len(x),) or not len(x)
            or any(not np.isfinite(values).all() for values in (x, y, q))):
        raise ValueError("invalid observation or query arrays")
    if not len(q) or np.all(y == y[0]):
        return np.full((len(names(ordered)), len(q)), y[0])

    scale = np.max(np.abs(y))
    normalized = y / scale
    if ordered:
        history = normalized[np.argsort(x[:, 0], kind="stable")]
        order = np.argsort(q[:, 0], kind="stable")
        forecasts = _ordered(history, len(q))
        rows = np.empty_like(forecasts)
        rows[:, order] = forecasts
    else:
        rows = _unordered(x, normalized, q)

    # Permit extrapolation by one observed range, respecting any observed sign constraint.
    low, high = normalized.min(), normalized.max()
    span = high - low
    lower = 0.0 if low >= 0 else low - span
    upper = 0.0 if high <= 0 else high + span
    if scale > np.finfo(float).max / 4:
        limit = np.finfo(float).max / scale
        lower, upper = max(lower, -limit), min(upper, limit)
    return np.clip(rows, lower, upper) * scale
