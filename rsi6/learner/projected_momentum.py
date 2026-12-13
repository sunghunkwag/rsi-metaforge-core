"""A geometric safeguard for self-applied optimizer updates.

When momentum opposes the observed descent, project the velocity onto the
boundary of the non-opposing half-space. A restart instead drops it all.
The gradient call stays at the inherited lookahead point in every case.
"""
import numpy as np

from rsi6.learner import recursive_optimizer as base


MODES = ("plain", "project", "restart")


def dot(x, y, batch):
    if batch:
        return np.einsum("...i,...i->...", x, y)[..., None]
    return np.vdot(x, y)


def corrected(v, h, vh, hh, mode):
    if mode == "restart":
        return np.where(vh < 0, 0., v)
    if mode == "project":
        if np.ndim(hh) == 0:
            return v - (vh / hh) * h if vh < 0 and hh > 0 else v
        coeff = np.divide(np.minimum(vh, 0.), hh, out=np.zeros_like(hh), where=hh > 0)
        return v - coeff * h
    if mode != "plain":
        raise ValueError("unrecognized momentum mode")
    return v


def step(theta, x, v, gradient, scale, mode, project=base.identity, *, batch=False, accelerated=None):
    """One step, using the actual displacement after any feasibility projection."""
    if accelerated is not None:
        y = x + accelerated * v
        candidate = y - gradient(y) / scale
    else:
        a, b, c, d, e = theta
        h = -gradient(x + .45 * np.tanh(e) * v) / scale
        if h.shape != x.shape or v.shape != x.shape:
            raise ValueError("bad gradient shape")
        vh, hh = dot(v, h, batch), dot(h, h, batch)
        length = np.sqrt(dot(v, v, batch) * hh)
        if batch:
            s = np.divide(vh, length, out=np.zeros_like(length), where=length > 1e-30)
        else:
            s = vh / length if length > 1e-30 else 0.
        rate = 1 + .3 * np.tanh(a + b * s)
        inertia = .9 * np.tanh(c + d * s)
        candidate = x + rate * h + inertia * corrected(v, h, vh, hh, mode)
    child = project(candidate)
    if child.shape != x.shape or not np.isfinite(child).all():
        raise ValueError("invalid optimizer state")
    return child, child - x


def solve(state, start, gradient, scale, steps, project=base.identity, *, batch=False):
    theta, _ = base.parameters(state)
    x = np.array(start, dtype=float, copy=True)
    velocity = np.zeros_like(x)
    mode = state.get("mode", "plain")
    if (mode not in (*MODES, "accelerated") or not np.isfinite(scale).all()
            or np.any(np.asarray(scale) <= 0) or np.broadcast_shapes(np.shape(scale), x.shape) != x.shape):
        raise ValueError("invalid optimizer mode or scale")
    for i in range(steps):
        x, velocity = step(theta, x, velocity, gradient, scale, mode, project, batch=batch,
                           accelerated=i / (i + 3) if mode == "accelerated" else None)
    return x


def advance(parent, train, validate, guard, scale, mode, *, ordinary=False):
    """Propose both the safeguard and coefficients, then gate the entire change.

    Each loss takes a parameter vector and a mode. Until the new mode is
    admitted its validation comparator is the old unmodified mechanism.
    """
    if mode not in MODES or not np.isfinite(scale) or scale <= 0:
        raise ValueError("invalid proposal")
    old_mode = parent.get("mode", "plain")
    theta, v = base.parameters(parent)

    def gradient(at):
        return base.derivative(lambda t: train(t, mode), at)

    outer = np.zeros_like(theta) if ordinary else theta
    new, displacement = step(outer, theta, v, gradient, scale, "plain" if ordinary else mode)
    before, after = validate(theta, old_mode), validate(new, mode)
    old, retained = guard(theta, old_mode), guard(new, mode)
    if not np.isfinite([before, after, old, retained]).all():
        raise ValueError("non-finite gate")
    keep = bool(after < before - 1e-12 and retained <= old + 1e-12)
    proposal = dict(version=1, theta=new.tolist(), velocity=displacement.tolist(), mode=mode)
    decision = dict(accepted=keep, proposal=proposal, before=float(before), after=float(after),
                    retention_before=float(old), retention_after=float(retained))
    return (proposal if keep else dict(parent)), decision
