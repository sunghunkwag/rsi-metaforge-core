"""An equivariant update whose direction can depend on local backtests."""
import numpy as np

from rsi6.learner import skill_transfer as policy, update_rule as rule
from rsi6.learner.exchangeable_rule import symmetrize


S = rule.SHARED


def initial():
    return {**rule.initial(), "context": {str(k): [0.0] * S for k in rule.FORMS}}


def _columns(features):
    centered = features - features.mean(axis=-2, keepdims=True)
    norm = np.linalg.norm(centered, axis=-2, keepdims=True)
    return centered / np.where(norm > 1e-12, norm, 1.0)


def _geometry(raw, length, context, features, fallback):
    columns = _columns(features)
    z = np.broadcast_to(raw, (*features.shape[:-2], len(raw))).copy()
    z[..., S:] += length * (columns @ context)
    norm = np.linalg.norm(z, axis=-1, keepdims=True)
    if not np.isfinite(norm).all():
        raise ValueError("invalid conditional displacement")
    unit = z / np.where(norm > 0, norm, 1.0)
    return np.where(norm > 0, length * unit, fallback), unit, norm, columns


def adapt(parent, gradients, *, isolated=False):
    states = {}
    for k in rule.FORMS:
        own, foreign = gradients[k], gradients[not k]
        m = rule.matrix(parent, k)
        delta, x, _, _ = rule._step(m, own, foreign, isolated)
        c = np.asarray(parent["context"][str(k)], dtype=float)
        if c.shape != (S,) or not np.isfinite(c).all():
            raise ValueError("invalid context coefficients")
        length = float(np.linalg.norm(own))
        if not length or not np.any(c):
            states[str(k)] = rule._state(k, delta)
        else:
            states[str(k)] = dict(contextual=1, raw=(m @ x).tolist(), length=length,
                                  context=c.tolist(), fallback=own.tolist())
    return states


def deltas(state, features):
    if state.get("contextual") != 1:
        raise ValueError("expected a conditional probe")
    return _geometry(np.asarray(state["raw"]), state["length"], np.asarray(state["context"]),
                     features, np.asarray(state["fallback"]))[0]


def _weights(delta, features):
    logits = (features * (delta[..., None, :S] + policy.PRIOR)).sum(axis=-1) + delta[..., S:]
    if not np.isfinite(logits).all():
        raise ValueError("non-finite conditional policy")
    exp = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return exp / exp.sum(axis=-1, keepdims=True)


def probabilities(state, features, form):
    if "contextual" not in state:
        return policy.probabilities(state, features, form)
    return _weights(deltas(state, features), features)


def predict(state, x, y, q, ordered):
    features, proposals = policy.describe(x, y, q, ordered)
    return probabilities(state, features, ordered) @ proposals


def _utilities(weights, rows, form):
    # Group by horizon so variable-length forecasts can be vectorized.
    groups = {}
    for i, row in enumerate(rows):
        groups.setdefault(len(row.target), []).append(i)
    result = np.zeros_like(weights)
    for horizon, indices in groups.items():
        w = weights[indices]
        proposals = np.stack([rows[i].proposals for i in indices])
        truth = np.stack([rows[i].target for i in indices])
        mixture = np.einsum("ij,ijk->ik", w, proposals)
        error = mixture - truth
        if form:
            denom = np.abs(mixture) + np.abs(truth) + 1e-12
            grad = (np.abs(error) / denom * np.sign(mixture) - np.sign(error)) / denom / horizon
        else:
            spread = ((truth - truth.mean(axis=1, keepdims=True)) ** 2).sum(axis=1, keepdims=True)
            denom = spread + (error ** 2).sum(axis=1, keepdims=True)
            grad = np.divide(-2 * error, denom, out=np.zeros_like(error), where=spread > 0)
        result[indices] = w * np.einsum("ijk,ik->ij", proposals - mixture[:, None, :], grad)
    return result


def hypergradient(m, c, own, foreign, validation, form, *, isolated=False):
    """Differentiate the same held-fold objective through each task's direction."""
    _, x, _, _ = rule._step(m, own, foreign, isolated)
    length = np.linalg.norm(own)
    features = np.stack([r.features for r in validation])
    delta, unit, norm, columns = _geometry(m @ x, length, c, features, own)
    score = _utilities(_weights(delta, features), validation, form)
    v = np.column_stack((np.einsum("ij,ijk->ik", score, features), score))
    tangent = v - unit * (v * unit).sum(axis=1, keepdims=True)
    derivative = tangent * np.divide(length, norm, out=np.zeros_like(norm), where=norm > 0)
    context = np.einsum("ij,ijk->k", derivative[:, S:], columns) * length / len(validation)
    return np.outer(derivative.mean(axis=0), x), context


def learn(parent, wave, *, isolated=False, reverse=False, linearize=False):
    if any(len(wave[k]) < 2 for k in rule.FORMS):
        raise ValueError("empty fit or validation fold")
    base = initial() if linearize else parent
    left = {k: wave[k][:len(wave[k]) // 2] for k in rule.FORMS}
    right = {k: wave[k][len(wave[k]) // 2:] for k in rule.FORMS}
    folds = [(rule.support(left), right), (rule.support(right), left)]
    child = initial()
    for k in rule.FORMS:
        m = rule.matrix(base, k)
        c = np.asarray(base["context"][str(k)])
        directions = [hypergradient(m, c, g[k], g[not k], check[k], k, isolated=isolated)
                      for g, check in folds]
        dm, dc = [np.mean(pair, axis=0) for pair in zip(*directions)]
        norm = np.hypot(np.linalg.norm(dm), np.linalg.norm(dc))
        if not np.isfinite(norm):
            raise ValueError("non-finite conditional gradient")
        factor = (-rule.RADIUS if reverse else rule.RADIUS) / max(norm, 1e-12)
        child["maps"][str(k)] = symmetrize(rule.matrix(parent, k) + factor * dm).tolist()
        child["context"][str(k)] = (np.asarray(parent["context"][str(k)]) + factor * dc).tolist()
    return child
