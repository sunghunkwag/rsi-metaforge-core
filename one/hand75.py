"""hand74, for which a visit may have been stuck. What it hears of a visit are sums over looks; in the looks it learns from, its teacher has led from place to place, and so the mean place of a visit told it nearly where home is. In a visit that it leads itself it may lie in a corner for a hundred moments, and then
every look tells of that one place: the mean of the visit is that corner, and the hand took the corner for home. So in learning some visits are told as if so many more looks had been made from one and the same place, a place where the hand or its teacher has really stood. What the looks show is left as it was; only the place changes, and how often."""
import numpy as np, torch
import hand74 as H, hand67 as h
from hand74 import *    # noqa: F401,F403
SHARE, LITTLE, MOST = .5, .3, 30.


def stuck(s, x, dice, share=SHARE):
    """s: sums over the looks of some visits; x (visits, readings): a place for each. Some of them (share) have stood there for so many looks more: from a third of those they have made to thirty times as many."""
    B = len(x); n = s["one"][:, :1].clamp(min=1e-6); r = torch.from_numpy(np.where(dice.random(B) < share, np.exp(dice.uniform(np.log(LITTLE), np.log(MOST), B)), 0).astype(np.float32))[:, None]; x = x.to(s["x1"].dtype); new = {k: v * (1 + r.view(-1, *[1] * (v.ndim - 1))) for k, v in s.items() if v is not None}
    new["x1"] = s["x1"] + r * n * x; new["x2"] = s["x2"] + r * n * (x ** 2 + s["o2"] / n)
    if s.get("T") is not None: done = torch.stack([s["S"][:, 6], s["S"][:, :6].sum(1)], 1); new["T"] = s["T"] + r.view(-1, 1, 1, 1, 1) * done[..., None] * x[:, None, None, None]
    else: new["T"] = None
    for k in ("gx", "yx", "hg", "hy"): new["P" + k] = s["P" + k] + r[..., None] * s[k][..., None] * x[:, None]
    return new


class Places:
    """Where a body has stood: rows out of what was lived with it, by its teacher and by the hand itself."""
    def __init__(s, stores): s.stores = [q for q in stores if q is not None]
    def some(s, B, dice):
        full = [q for q in s.stores if q.full()]
        if not full: return None
        x = np.empty((B, full[0].D), np.float32)
        for b in range(B): q = full[int(dice.integers(len(full)))]; x[b] = q.x[int(dice.integers(q.full())), int(dice.integers(h.VISIT)), :q.D]
        return torch.from_numpy(x)
