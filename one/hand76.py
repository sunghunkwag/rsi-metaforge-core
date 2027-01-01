"""hand75, and lessons out of visits that the hand has led itself (gather76.py): what it had heard by then, it hears; where it had come to, it stands. So it is taught where its own mistakes lead it, by what it knew there."""
import os
import numpy as np, torch, torch.nn.functional as F
import hand75 as H, hand67 as h
from hand75 import *    # noqa: F401,F403


class Led(h.Lived):
    """What was lived in visits that it led, and which visit every row belongs to."""
    def __init__(s, path, D, J, much, first):
        super().__init__(path, D, J, much); s.first = first
    def ids(s): return np.load(s.path + ".v.npy")[:s.full()] + s.first


def own_lesson(net, head, looks, led, B, MANY):
    """What it does wrong in B pieces of visits that it has led: the sums are those of the looks it had made by then."""
    d = h.d; ids = led.ids(); there = np.flatnonzero(np.isin(ids, looks.visit)); who = np.sort(there[d.integers(0, len(there), B)]); i, rows, when = [], [], np.zeros((B, MANY), int)
    for b, r in enumerate(who):
        mine = looks.order[int(ids[r])]; ages = looks.age[mine]; n = max(1, int((ages <= d.integers(0, h.VISIT)).sum())); at = int(ages[n - 1]); to = min(h.VISIT, max(at + 64, int(ages[n]) if n < len(ages) else h.VISIT)); when[b] = d.integers(at, to, MANY); i.append(mine[:n]); rows.append(np.full(n, b))
    i, rows = torch.from_numpy(np.concatenate(i)), torch.from_numpy(np.concatenate(rows)); s = looks.sums(i, rows, torch.from_numpy(np.exp(.3 * d.normal(size=len(i))).astype(np.float32)), B)
    *t, units = h.tell(s, led.D, led.J); codes = net.codes(*t); f = lambda a: torch.from_numpy(np.array(a)); x = f(led.x[who[:, None], when]); m = f(led.m[who[:, None], when]); did = f(led.q[who[:, None], when]).float() / 50; label = f(led.r[who[:, None], when]).float() / 125; x, was = x[..., :led.D], x[..., led.D:]
    still = f(np.sqrt((np.asarray(led.x[who, :8, :led.D], np.float64) ** 2).mean(1)).astype(np.float32))[:, None]; g = h.shown(units, x, was, m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f(when).float(), still, m[..., 5:7]); does, worth = net(codes, *g[:3], did, g[3]); off = ((does - label) ** 2).mean(); goal = (m[..., 7] / units["g"]).clamp(-5, 5); miss = F.smooth_l1_loss(worth, goal) / (goal.std() + .1); said = 0.
    for x, o, (a, c) in zip((codes[0], codes[2]), (codes[1], codes[3]), head): k = x.shape[1]; said = said + F.cross_entropy(a(x).flatten(0, 1), torch.arange(k).repeat(B)) + F.softplus(-2 * (o * c).sum(-1)).mean()
    return off, said, miss


def led_by(path, first):
    """The store of visits it has led, if there is one."""
    return Led(path, *map(int, open(path + ".size").read().split()), first) if os.path.exists(path + ".size") and os.path.exists(path + ".v.npy") else None
