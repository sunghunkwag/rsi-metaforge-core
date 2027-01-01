"""hand90, whose lessons are made sturdier: it knew the looks it learns from by heart (.06 from its teacher's word with looks it had learned from, .09 to .18 with new ones at the same places, however many: so what fails is not what a visit shows, but that what it has made of it holds only for those looks).
In a lesson a body may be told with fewer readings than it has (all that would be known of a body that reads less: every reading and every pair is told by itself), and single ties between what it reads and does are left out by chance, the others counting that much more. In use nothing is left out.
env LESS (share of the lessons in which readings are left out), FEWER (of every reading the chance to be left out then), GAPS (the chance of a tie to be left out)."""
import os
import numpy as np, torch
import hand90, hand67 as h
from hand90 import *    # noqa: F401,F403
LESS, FEWER, GAPS = (float(os.environ.get(k, v)) for k, v in (("LESS", .5), ("FEWER", .15), ("GAPS", .1)))
whole_tell, whole_shown, whole_head = h.tell, h.shown, None
here = {"keep": None}


def tell(s, D, J):
    """What is told of a body in a lesson."""
    *t, units = whole_tell(s, D, J)
    if not torch.is_grad_enabled(): return (*t, units)
    odd, even, tie, rel, oddj, whole, turn, where = t; d = h.d
    if GAPS:
        gap = lambda x: x * (torch.from_numpy((d.random(tuple(x.shape)) >= GAPS).astype(np.float32)) / (1 - GAPS)); tie, rel, turn = gap(tie), gap(rel), None if turn is None else gap(turn); where = None if where is None else tuple(gap(x) for x in where)
    keep = here["keep"]
    if keep is not None:
        k = torch.from_numpy(keep); whole = whole.clone(); whole[:, 9] = np.log(len(keep)) / 4; odd, even, tie, rel = odd[:, k], even[:, k], tie[:, :, k], rel[:, :, k][..., k]
        turn = None if turn is None else turn[:, :, k][..., k]; where = None if where is None else (where[0][:, :, k][..., k], where[1][:, :, k]); units = {n: v[:, k] if v.ndim == 2 and v.shape[1] == D else v for n, v in units.items()}
    return odd, even, tie, rel, oddj, whole, turn, where, units


def shown(units, x, was, dt, clock, came, fresh, age, still, told):
    keep = here["keep"]
    if keep is not None and x.shape[-1] != units["size"].shape[-1]: k = torch.from_numpy(keep); x, was, still = x[..., k], was[..., k], still[..., k]
    return whole_shown(units, x, was, dt, clock, came, fresh, age, still, told)


def fewer(D):
    """Which readings a lesson is told with."""
    if h.d.random() >= LESS: return None
    left = np.flatnonzero(h.d.random(D) >= FEWER); return left if max(2, D // 2) <= len(left) < D else None


def sturdy(one):
    def lesson(net, head, looks, lived, B, MANY, *more):
        keep = here["keep"] = fewer(lived.D)
        try:
            if keep is not None: k, a, b = torch.from_numpy(keep), head[0], head[1]; head = [(lambda x: a.h(x)[..., k], a.g[k]), b]
            return one(net, head, looks, lived, B, MANY, *more)
        finally: here["keep"] = None
    return lesson


lesson, own_lesson = sturdy(h.lesson), sturdy(hand90.own_lesson); h.tell, h.shown = tell, shown
