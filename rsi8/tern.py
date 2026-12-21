"""A rule whose connections are ternary: -1, 0 or +1, with one gain for every unit.

The reference is the matrix-multiplication-free language model of Zhu et al. (arXiv 2406.02528),
whose dense layers hold ternary weights with a scale, so that a layer is additions and
subtractions. Here the same form is given to the 171 numbers of the search rule: a connection is
absent, excitatory or inhibitory; every hidden unit and every output has one real gain; biases
stay real. What is searched is a vector of 190 "latent" numbers: 171 in the places of the rule's
own numbers (a connection is on when its latent's size passes the threshold) and 19 gains. Which
connections exist is thereby part of what a search changes.
"""
from __future__ import annotations

import numpy as np

from rsi7 import engine as E

NH, NFW, NFL = E.NH, E.NFW, E.NFL
P = E.num_params()
GAINS = 2 * NH + 3            # rows of W1, the vector W2, rows of V1, the two rows of V2
PT = P + GAINS
THRESHOLD = 0.5

_o = np.cumsum([0, NH * NFW, NH, NH, 1, NH * NFL, NH, 2 * NH, 2])
W1, B1, W2, B2, V1, C1, V2, C2 = [slice(int(a), int(b)) for a, b in zip(_o[:-1], _o[1:])]
assert _o[-1] == P


def ternary(lat) -> np.ndarray:
    """The connection pattern of the 171 places: -1, 0 or +1 (biases' places are not read)."""
    x = np.asarray(lat, dtype=np.float64)[:P]
    return np.sign(x) * (np.abs(x) > THRESHOLD)


def expand(lat) -> np.ndarray:
    """The 171 numbers the core executes."""
    lat = np.asarray(lat, dtype=np.float64)
    assert lat.shape == (PT,)
    t, g, th = ternary(lat), lat[P:], lat[:P].copy()
    th[W1] = (g[0:NH, None] * t[W1].reshape(NH, NFW)).ravel()
    th[W2] = g[NH] * t[W2]
    th[V1] = (g[NH + 1:2 * NH + 1, None] * t[V1].reshape(NH, NFL)).ravel()
    th[V2] = (g[2 * NH + 1:2 * NH + 3, None] * t[V2].reshape(2, NH)).ravel()
    return th


def connections(lat) -> int:
    """How many connections are on."""
    t = ternary(lat)
    return int(sum(np.count_nonzero(t[s]) for s in (W1, W2, V1, V2)))


def designed(seed: int = 0) -> np.ndarray:
    """The designed starting rule of RSI-7 in ternary form: two connections (hidden unit 0 reads
    the centred rank; the weight falls with it) and the two biases of the learning rates. It
    computes exactly what ``engine.theta_init`` computes. The other latents start below the
    threshold at small random values, so that a search can switch connections on."""
    rng = np.random.default_rng(2000 + seed)
    lat = np.zeros(PT)
    lat[:P] = np.clip(rng.normal(0.0, 0.15, size=P), -0.4, 0.4)
    for s in (B1, B2, C1):
        lat[s] = 0.0
    lat[C2] = (np.log(0.9 / 0.1), np.log(0.1 / 0.9))
    w1 = np.zeros((NH, NFW)); w1[1:] = lat[W1].reshape(NH, NFW)[1:]; w1[0, 1] = 1.0
    lat[W1] = w1.ravel()
    lat[W2][0] = -1.0
    w2 = lat[W2].copy(); w2[0] = -1.0; lat[W2] = w2
    lat[P:] = 1.0
    lat[P + 0] = 8.0
    lat[P + NH] = 12.0
    return lat
