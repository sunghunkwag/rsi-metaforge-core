"""Induce a branching program, including the one that induces the next program.

A policy maps anonymous split statistics to priority. Its executable text is
a JSON tree. The same induction procedure builds task predictors and policies.
No task names, feature identities, generation numbers or evaluation labels
enter a policy. Only trace collection sees a separate feedback set.
"""
from __future__ import annotations

import numpy as np

from rsi6.kernel.ledger import digest


STATS = ("gain", "balance", "small_fraction", "contrast", "residual_low",
         "residual_high", "relative_gap", "relative_gain", "peak_fraction",
         "position", "sample_fraction", "feature_diversity")
CUTS = 16
DEPTH = 4
MIN_LEAF = 2


def _arrays(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if y.ndim == 1:
        y = y[:, None]
    if (x.ndim != 2 or y.ndim != 2 or len(x) != len(y) or not x.shape[1] or not y.shape[1]
            or not np.isfinite(x).all() or not np.isfinite(y).all()):
        raise ValueError("expected finite matrices with matching rows")
    return x, y


def predict(tree, x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or x.shape[1] != tree["width"] or not np.isfinite(x).all():
        raise ValueError("invalid program inputs")
    out = np.empty((len(x), tree["outputs"]))

    def apply(node, ids):
        if "value" in node:
            out[ids] = node["value"]
            return
        mask = x[ids, node["axis"]] <= node["cut"]
        if mask.any():
            apply(node["left"], ids[mask])
        if not mask.all():
            apply(node["right"], ids[~mask])

    apply(tree["root"], np.arange(len(x)))
    return out


def _candidates(x, y, total, limit):
    """Describe possible cuts. Permuting axes can only affect tie breaking."""
    n = len(y)
    avg = y.mean(axis=0)
    variance = float(np.square(y-avg).sum()/n)
    if variance <= 1e-20:
        return None
    features, positions, boundaries = [], [], []
    for axis in range(x.shape[1]):
        order = np.argsort(x[:, axis], kind="stable")
        values = x[order, axis]
        edges = np.flatnonzero(values[:-1] < values[1:]) + 1
        edges = edges[(edges >= MIN_LEAF) & (edges <= n - MIN_LEAF)]
        if not len(edges):
            continue
        if len(edges) > limit:
            edges = edges[np.linspace(0, len(edges)-1, limit, dtype=int)]
        low, high = values[edges-1], values[edges]
        middle = .5*low + .5*high
        boundaries.append(np.where(middle < high, middle, low))
        positions.append(np.full(len(edges), axis))
        z = y[order] - avg
        sums = np.cumsum(z, axis=0)[edges-1]
        squares = np.cumsum(np.square(z).sum(axis=1))[edges-1]
        left, right = edges, n - edges
        a, b = sums / left[:, None], -sums / right[:, None]
        va = np.maximum(squares / left - (a*a).sum(axis=1), 0.)
        vb = np.maximum((variance*n-squares) / right - (b*b).sum(axis=1), 0.)
        mass = left/n
        gap = (high-low)/(values[-1]-values[0])
        contrast = np.square(a-b).sum(axis=1)/variance
        gain = mass*(1-mass)*contrast
        peak = gain.max()
        features.append(np.column_stack([
            gain, 4*mass*(1-mass), np.minimum(mass, 1-mass), contrast,
            np.minimum(va, vb)/variance, np.maximum(va, vb)/variance,
            gap, gain/max(peak, 1e-15), np.full(len(gain), peak), mass,
            np.full(len(gain), n/total), np.full(len(gain), len(edges)/limit)]))
    if not features:
        return None
    return np.concatenate(positions), np.concatenate(boundaries), np.vstack(features)


def induce(policy, x, y, *, feedback=None, depth=DEPTH, limit=CUTS):
    """Learn a tree. Returned utility labels cannot influence this tree's splits."""
    x, y = _arrays(x, y)
    if not len(y) or not 0 <= depth <= 12 or limit < 1:
        raise ValueError("invalid training data or depth")
    if feedback is not None:
        q, t = _arrays(*feedback)
        if q.shape[1] != x.shape[1] or t.shape[1] != y.shape[1]:
            raise ValueError("feedback width mismatch")
    else:
        q = t = ()
    trace = []

    def grow(rows, hidden, remaining):
        u, v = x[rows], y[rows]
        stats = _candidates(u, v, len(x), limit) if remaining and len(rows) >= 2*MIN_LEAF else None
        if stats is None:
            return {"value": v.mean(axis=0).tolist()}
        axes, cuts, desc = stats
        gain = desc[:, 0]
        priority = gain if policy is None else predict(policy, desc)[:, 0]
        # Ties prefer the original squared-error reduction.
        best = int(np.lexsort((-gain, -priority))[0])
        axis, cut = int(axes[best]), float(cuts[best])
        mask = u[:, axis] <= cut
        subset = hidden
        other = hidden
        if len(hidden):
            # Evaluate every candidate on unseen rows at this particular node.
            left = (u[:, axes] <= cuts).astype(float)
            num = left.sum(axis=0)[:, None]
            sums = left.T @ v
            lo, hi = sums/num, (v.sum(axis=0) - sums)/(len(v)-num)
            probe = q[hidden][:, axes] <= cuts
            actual = t[hidden]
            forecast = np.where(probe[:, :, None], lo, hi)
            error = np.square(forecast-actual[:, None, :]).sum(axis=2).mean(axis=0)
            baseline = np.square(actual - v.mean(axis=0)).sum(axis=1).mean()
            trace.append((desc, baseline - error))
            subset, other = hidden[probe[:, best]], hidden[~probe[:, best]]
        return dict(axis=axis, cut=cut, left=grow(rows[mask], subset, remaining-1),
                    right=grow(rows[~mask], other, remaining-1))

    root = grow(np.arange(len(x)), np.arange(len(q)), depth)
    return dict(root=root, width=x.shape[1], outputs=y.shape[1]), trace


def evidence(policy, blocks):
    """Each group stays together. Every group supplies out-of-fold rewards once."""
    features, utilities = [], []
    if len(blocks) < 2:
        raise ValueError("at least two feedback folds required")
    for i, held in enumerate(blocks):
        train = [b for j, b in enumerate(blocks) if j != i]
        x, y = [np.concatenate(a) for a in zip(*train)]
        _, trace = induce(policy, x, y, feedback=held)
        for desc, rewards in trace:
            features.append(desc)
            utilities.append(rewards)
    if not features:
        raise ValueError("no observable branching decisions")
    return np.vstack(features), np.concatenate(utilities)


def topology(tree):
    """Branch tests without constants or leaf values, for structural attribution."""
    def shape(node):
        if "value" in node:
            return None
        return [node["axis"], shape(node["left"]), shape(node["right"])]
    return shape(tree["root"]) if tree is not None else "greedy"


def start():
    return dict(generation=0, policy=None, consumed=[])


def advance(parent, training, validation, tape, evaluate, *, fixed_builder=False):
    """Propose by induction on a tape, then ask for sealed admission losses.

    The evaluator returns (new validation loss, retention loss) for its input
    policy. It receives only the finished program. A rejection consumes the
    cases while preserving the previous program.
    """
    ids = list(training) + list(validation)
    if (not training or not validation or len(set(ids)) != len(ids)
            or set(ids).intersection(parent["consumed"])):
        raise ValueError("fresh disjoint training and validation IDs required")
    old = parent["policy"]
    builder = None if fixed_builder else old
    proposal, _ = induce(builder, *tape)
    before, after = np.asarray([evaluate(rule) for rule in (old, proposal)], dtype=float)
    if before.shape != (2,) or not np.isfinite([before, after]).all():
        raise ValueError("invalid gate scores")
    keep = bool(after[0] < before[0]-1e-12 and after[1] <= before[1]+1e-12)
    child = dict(generation=parent["generation"]+1, policy=proposal if keep else old,
                 consumed=sorted(parent["consumed"] + ids))
    log = dict(accepted=keep, train=list(training), validation=list(validation),
               parent=digest(parent), builder=digest(builder), child=digest(child),
               before=before.tolist(), after=after.tolist(), proposal=proposal,
               topology_changed=topology(old) != topology(proposal), examples=len(tape[0]))
    return child, log
