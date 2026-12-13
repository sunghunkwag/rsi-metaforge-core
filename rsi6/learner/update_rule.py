"""Learn how to turn fresh bandit feedback into one policy step.

The only persistent parameters are two linear maps. A support gradient from
the receiving library sets the step length. The map can rotate that gradient,
using just the four transferable coordinates of the other library as context.
"""
from dataclasses import dataclass

import numpy as np

from rsi6.learner import skill_transfer as policy
from rsi6.learner.skill_experts import names


SHARED = len(policy.PRIOR)
FORMS = (True, False)
RADIUS = 0.125


@dataclass(frozen=True)
class Example:
    features: np.ndarray
    rewards: np.ndarray
    proposals: np.ndarray
    target: np.ndarray


def example(x, y, q, target, ordered):
    features, proposals = policy.describe(x, y, q, ordered)
    return Example(features, policy.evidence(proposals, target, ordered), proposals, target)


def initial():
    maps = {}
    for form in FORMS:
        size = SHARED + len(names(form))
        maps[str(form)] = np.eye(size, size + SHARED).tolist()
    return dict(version=1, maps=maps)


def matrix(rule, form):
    size = SHARED + len(names(form))
    m = np.asarray(rule["maps"][str(form)], dtype=float)
    if rule["version"] != 1 or m.shape != (size, size + SHARED) or not np.isfinite(m).all():
        raise ValueError("invalid update rule")
    return m


def batch(rows):
    return np.stack([r.features for r in rows]), np.stack([r.rewards for r in rows])


def support(rows):
    """The ordinary one-form gradient at the same cold policy on each call."""
    gradients = {}
    for form in FORMS:
        state = policy.update(policy.initial(), {form: batch(rows[form])})
        gradients[form] = np.r_[np.subtract(state["shared"], policy.PRIOR),
                                [state["bias"][k] for k in names(form)]]
    return gradients


def _step(m, own, foreign, isolated):
    length = np.linalg.norm(own)
    scale = np.linalg.norm(foreign[:SHARED])
    context = (np.zeros(SHARED) if isolated or scale == 0
               else foreign[:SHARED] * (length / scale))
    x = np.concatenate((own, context))
    raw = m @ x
    norm = np.linalg.norm(raw)
    if not np.isfinite(norm):
        raise ValueError("non-finite step")
    if norm == 0:
        return own.copy(), x, raw, 0.0
    unit = raw / norm
    return length * unit, x, unit, length / norm


def _state(form, delta):
    state = policy.initial()
    if np.any(delta):
        state["shared"] = (np.array(policy.PRIOR) + delta[:SHARED]).tolist()
        state["bias"] = dict(zip(names(form), delta[SHARED:].tolist()))
    return state


def adapt(rule, gradients, *, isolated=False):
    """One step from scratch. Without local feedback, even context cannot move it."""
    return {str(k): _state(k, _step(matrix(rule, k), gradients[k], gradients[not k],
                                     isolated)[0]) for k in FORMS}


def validation_gradient(state, rows, form):
    """Derivative of out-of-fold ensemble utility, through the actual softmax."""
    features = np.stack([r.features for r in rows])
    weights = policy.probabilities(state, features, form)
    logits_grad = []
    for row, w in zip(rows, weights):
        p = w @ row.proposals
        error = p - row.target
        if form:
            # 1 - sMAPE/200. Choose zero for the derivative of |x| at x=0.
            denom = np.abs(p) + np.abs(row.target) + 1e-12
            grad = (np.abs(error) / denom * np.sign(p) - np.sign(error)) / denom / len(p)
        else:
            # -log(1 + SSE/SST) keeps a gradient beyond the clipped R2 boundary.
            centered = row.target - row.target.mean()
            spread = centered @ centered
            grad = -2 * error / (spread + error @ error) if spread else np.zeros_like(p)
        logits_grad.append(w * ((row.proposals - p) @ grad))
    score = np.stack(logits_grad)
    return np.r_[np.einsum("nk,nkf->f", score, features) / len(rows), score.mean(axis=0)]


def hypergradient(m, own, foreign, validation, form, *, isolated=False):
    """Chain rule through the length constraint and the receiving map."""
    delta, x, unit, factor = _step(m, own, foreign, isolated)
    v = validation_gradient(_state(form, delta), validation, form)
    return factor * np.outer(v - unit * (v @ unit), x)


def learn(rule, wave, *, isolated=False, reverse=False, linearize=False):
    """Cross-fit on a fresh wave, then change both maps simultaneously.

    The linearized control accumulates updates evaluated at the identity
    instead of letting its past changes affect the next derivative.
    """
    if any(len(wave[k]) < 2 for k in FORMS):
        raise ValueError("two nonempty folds required in both forms")
    base = initial() if linearize else rule
    folds = [{k: wave[k][:len(wave[k]) // 2] for k in FORMS},
             {k: wave[k][len(wave[k]) // 2:] for k in FORMS}]
    changes = {k: np.zeros_like(matrix(rule, k)) for k in FORMS}
    for fit, check in (folds, folds[::-1]):
        g = support(fit)
        for k in FORMS:
            changes[k] += hypergradient(matrix(base, k), g[k], g[not k], check[k], k,
                                        isolated=isolated) / 2
    maps = {}
    for k, change in changes.items():
        norm = np.linalg.norm(change)
        if not np.isfinite(norm):
            raise ValueError("non-finite validation gradient")
        step = (-RADIUS if reverse else RADIUS) * change / max(norm, 1e-12)
        maps[str(k)] = (matrix(rule, k) + step).tolist()
    return dict(version=1, maps=maps)
