"""A dimension-independent optimizer whose parameters can update themselves.

The step function accepts an arbitrary smooth objective through its gradient.
The outer loop uses the same step on a loss measuring how the inner algorithm
learns. Only fresh, independently validated steps may enter a checkpoint.
"""
import numpy as np


WIDTH = 5
DELTA = 1e-5


def initial():
    return dict(version=1, theta=[0.] * WIDTH, velocity=[0.] * WIDTH)


def parameters(state):
    pair = np.asarray([state["theta"], state["velocity"]], dtype=float)
    if state["version"] != 1 or pair.shape != (2, WIDTH) or not np.isfinite(pair).all():
        raise ValueError("invalid optimizer checkpoint")
    return pair


def identity(x):
    return x


def step(theta, x, velocity, gradient, scale, project=identity, *, batch=False, nesterov=None):
    """One gradient call. In batch mode each final-axis vector is its own problem."""
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("scale must be finite and positive")
    a, b, c, d, e = theta
    look = 0.45 * np.tanh(e) if nesterov is None else nesterov
    h = -np.asarray(gradient(x + look * velocity)) / scale
    if h.shape != x.shape or velocity.shape != x.shape or not np.isfinite(h).all():
        raise ValueError("invalid gradient or velocity")
    axes = -1 if batch else None
    def dot(left, right):
        return np.sum(left * right, axis=axes, keepdims=True)

    length = np.sqrt(dot(h, h) * dot(velocity, velocity))
    alignment = np.divide(dot(h, velocity), length, out=np.zeros_like(length), where=length > 1e-30)
    rate = 1 + 0.30 * np.tanh(a + b * alignment)
    momentum = 0.90 * np.tanh(c + d * alignment)
    if nesterov is not None:
        rate, momentum = 1., nesterov
    nxt = np.asarray(project(x + rate * h + momentum * velocity))
    if nxt.shape != x.shape or not np.isfinite(nxt).all():
        raise ValueError("invalid projected step")
    return nxt, nxt - x


def solve(state, start, gradient, scale, steps, project=identity, *, accelerated=False):
    """Fit from the supplied task start. Outer momentum never initializes the task."""
    theta, _ = parameters(state)
    x = np.array(start, dtype=float, copy=True)
    velocity = np.zeros_like(x)
    for i in range(steps):
        x, velocity = step(theta, x, velocity, gradient, scale, project,
                           nesterov=i / (i + 3) if accelerated else None)
    return x


def derivative(loss, theta):
    # Only five parameters. Symmetric differences require no task-specific Hessian.
    offsets = np.eye(WIDTH) * DELTA
    result = np.array([(loss(theta + p) - loss(theta - p)) / (2 * DELTA) for p in offsets])
    if result.shape != (WIDTH,) or not np.isfinite(result).all():
        raise ValueError("invalid learning curve")
    return result


def advance(parent, train_loss, validation_loss, retention_loss, scale, *, arm="recursive"):
    """Propose one edit, validate on independent problems and revert on either failure.

    Loss functions map a vector of optimizer coefficients to a scalar. Callers
    supply disjoint tasks for proposal and validation. The retention set never
    supplies a derivative. Return a fresh state plus a log even on rejection.
    """
    if arm not in ("recursive", "ordinary", "linear", "reset", "reverse"):
        raise ValueError("unknown meta update")
    theta, velocity = parameters(initial() if arm == "reset" else parent)
    outer = theta if arm in ("recursive", "reverse") else np.zeros_like(theta)

    def gradient(at):
        g = derivative(train_loss, np.zeros_like(at) if arm == "linear" else at)
        return -g if arm == "reverse" else g

    proposal, displacement = step(outer, theta, velocity, gradient, scale)
    before, after = map(float, (validation_loss(theta), validation_loss(proposal)))
    old, retained = map(float, (retention_loss(theta), retention_loss(proposal)))
    if not np.isfinite([before, after, old, retained]).all():
        raise ValueError("non-finite validation")
    keep = after < before - 1e-12 and retained <= old + 1e-12
    report = dict(accepted=keep, before=before, after=after, retention_before=old,
                  retention_after=retained, proposed=proposal.tolist())
    if keep:
        theta, velocity = proposal, displacement
    return dict(version=1, theta=theta.tolist(), velocity=velocity.tolist()), report
