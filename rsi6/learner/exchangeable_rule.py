"""Project the learned update onto maps equivariant to expert permutations."""
import numpy as np

from rsi6.learner import update_rule as rule


def symmetrize(m):
    """Average P_out.T @ m @ P_in over all permutations, in closed form.

    The four shared coordinates and the four foreign inputs do not move.
    The same permutation acts on own expert inputs and outputs. Ordered
    expert pairs have exactly two orbits, the diagonal and its complement.
    """
    out = m.copy()
    n, width = m.shape
    s = rule.SHARED
    if n < s + 2 or width != n + s:
        raise ValueError("unexpected rule shape")
    out[:s, s:n] = m[:s, s:n].mean(axis=1, keepdims=True)
    out[s:, :s] = m[s:, :s].mean(axis=0)
    out[s:, n:] = m[s:, n:].mean(axis=0)
    expert = m[s:, s:n]
    diagonal = np.eye(n - s, dtype=bool)
    out[s:, s:n] = np.where(diagonal, expert[diagonal].mean(), expert[~diagonal].mean())
    return out


def learn(parent, wave, **options):
    updated = rule.learn(parent, wave, **options)
    return dict(version=1, maps={str(k): symmetrize(rule.matrix(updated, k)).tolist()
                                 for k in rule.FORMS})
