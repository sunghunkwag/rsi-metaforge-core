"""Ways in which one and the same body can be seen: changes of places and signs (P, G among the readings, Q, Z among the joints) that leave it what it is, as even76.py has found them and the pools have borne them out. Numpy only."""
import os, pickle
import numpy as np
AT = os.environ.get("EVEN", "/tmp/claude-0/s/727497978870/scratchpad/one/even.pkl")


def ways(f):
    """of the body whose files are called f: nothing changed first, then every change"""
    try: kept = pickle.load(open(AT, "rb"))
    except FileNotFoundError: kept = {}
    return [None, *kept.get(os.path.basename(f), [])]


def seen(c, x, was, did):
    """x, was (.., D), did (.., J), in the order of home"""
    return (x, was, did) if c is None else (x[..., c[0]] * c[1], was[..., c[0]] * c[1], did[..., c[2]] * c[3])


def done(c, a):
    """moves that were said of the body so seen, as moves of the body itself"""
    if c is None: return a
    z = np.zeros_like(a); z[..., c[2]] = a * c[3]; return z


def best(each, last=None, wide=1., keep=1.):
    """each: (moves (n, J), worth (n,)) a way. At every place the word of the way that is held to lead farthest from there, by its worth in spreads (wide: how far worths lie apart in this body), less how far it lies from what was done last (n, J): who is on one way keeps to it, for two ways that are as good lose everything by turns."""
    a, v = np.stack([e[0] for e in each]), np.stack([e[1] for e in each]); i, at = (v / (wide + 1e-12) - (0. if last is None else keep * ((a - last) ** 2).mean(2))).argmax(0), np.arange(v.shape[1]); return a[i, at], v[i, at], i
