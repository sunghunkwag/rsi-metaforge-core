"""Transfer evidence about when to trust a predictor across prediction tasks.

Each task supplies a small contextual bandit. All actions can be evaluated on
training queries, so we sum the policy gradient over actions instead of sampling.
Only the coefficients on backtest evidence are shared across predictor libraries.
"""
import numpy as np

from rsi6.learner.skill_experts import candidates, names


PRIOR = (1.0, 0.0, 0.0, 0.0)


def initial():
    return dict(version=1, shared=list(PRIOR), bias={})


def evidence(predictions, actual, ordered):
    """Mean pairwise relative advantage, bounded even for badly scaled outcomes."""
    actual = np.asarray(actual, dtype=float)
    if (actual.shape != (predictions.shape[1],) or not len(actual)
            or not np.isfinite(actual).all() or not np.isfinite(predictions).all()):
        raise ValueError("invalid predictions or outcomes")
    scale = max(float(np.max(np.abs(actual))), float(np.max(np.abs(predictions))), 1e-300)
    forecast, truth = predictions / scale, actual / scale
    error = np.abs(forecast - truth)
    if ordered:
        loss = np.mean(error / (np.abs(forecast) + np.abs(truth) + 1e-12), axis=1)
    else:
        loss = np.sqrt(np.mean(error ** 2, axis=1))
    contrast = (loss[None, :] - loss[:, None]) / (loss[None, :] + loss[:, None] + 1e-12)
    return contrast.mean(axis=1)


def splits(x, horizon, ordered):
    """Three forward-only backtests or disjoint observation folds."""
    n = len(x)
    if n < 8:
        return
    if ordered:
        order = np.argsort(x[:, 0], kind="stable")
        width = min(horizon, (n - 4) // 3)
        for i in range(3):
            end = n - i * width
            yield order[:end - width], order[end - width:end]
    else:
        order = np.arange(n)
        for i in range(3):
            yield order[order % 3 != i], order[order % 3 == i]


def describe(x, y, q, ordered):
    """Build the action features and proposals without access to query responses."""
    x, y, q = map(np.asarray, (x, y, q))
    if not len(q):
        raise ValueError("empty query")
    proposals = candidates(x, y, q, ordered)
    gains, marginal = [], []
    for fit, check in splits(x, len(q), ordered):
        guesses = candidates(x[fit], y[fit], x[check], ordered)
        gains.append(evidence(guesses, y[check], ordered))
        blended = (guesses + guesses.mean(axis=0)) / 2
        marginal.append(evidence(blended, y[check], ordered))
    if not gains:
        return np.zeros((len(proposals), len(PRIOR))), proposals
    gains = np.stack(gains)
    mean = gains.mean(axis=0)
    features = np.column_stack((mean, gains.min(axis=0), mean * np.abs(mean),
                                np.mean(marginal, axis=0)))
    return features, proposals


def probabilities(state, features, ordered):
    if state["version"] != 1:
        raise ValueError("unknown skill policy version")
    shared = np.asarray(state["shared"], dtype=float)
    biases = np.array([state["bias"].get(name, 0.0) for name in names(ordered)])
    if shared.shape != (len(PRIOR),) or features.shape[-2:] != (len(biases), len(PRIOR)):
        raise ValueError("incompatible skill coordinates")
    logits = features @ shared + biases
    if not np.isfinite(logits).all():
        raise ValueError("non-finite skill policy")
    weights = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return weights / weights.sum(axis=-1, keepdims=True)


def update(state, batches, *, reverse=False):
    """One equal-domain gradient step from labelled support batches only.

    A batch maps the ordered flag to (features, rewards) stacked by task.
    Both forms read the same parent. The diagnostic reversal negates all rewards.
    """
    if not batches:
        raise ValueError("no labelled batches")
    shared_gradients = []
    biases = dict(state["bias"])
    for ordered, (features, rewards) in batches.items():
        weights = probabilities(state, features, ordered)
        if (weights.ndim != 2 or not len(weights) or rewards.shape != weights.shape
                or not np.isfinite(rewards).all() or np.max(np.abs(rewards)) > 1):
            raise ValueError("invalid skill feedback")
        advantage = rewards - (weights * rewards).sum(axis=1, keepdims=True)
        score = weights * (-advantage if reverse else advantage)
        shared_gradients.append(np.einsum("nk,nkf->f", score, features) / len(weights))
        for name, change in zip(names(ordered), score.mean(axis=0)):
            biases[name] = float(biases.get(name, 0.0) + change)
    shared = np.asarray(state["shared"]) + np.mean(shared_gradients, axis=0)
    return dict(version=1, shared=shared.tolist(), bias=biases)


def predict(state, x, y, q, ordered):
    features, proposals = describe(x, y, q, ordered)
    return probabilities(state, features, ordered) @ proposals


def learn(state, tasks):
    """Continue a JSON checkpoint on (context x, context y, query x, target, ordered)."""
    groups = {}
    for x, y, q, target, ordered in tasks:
        features, proposals = describe(x, y, q, ordered)
        rewards = evidence(proposals, target, ordered)
        groups.setdefault(bool(ordered), []).append((features, rewards))
    return update(state, {key: tuple(np.stack(column) for column in zip(*rows))
                          for key, rows in groups.items()})
