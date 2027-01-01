"""Looks of bodies as they were seen, without any sums kept: what a lesson hears is summed anew every time, over other hands out of the sixteen (sums90). So nothing can be known by heart by its numbers, no process has to go on shaking, and a body takes a tenth of the room: all the learner needs fits beside the life."""
import os, pickle
import numpy as np, torch
import hand90 as H, hand67 as h, sums90, shaken76 as X
X.sums = sums90.sums
KEPT = int(os.environ.get("KEPT", 1 << 30))      # looks of a body, at most: the newest


class Shaken(X.Shaken):
    def __init__(s, path):
        r = pickle.load(open(path, "rb")); rows = r["looks"][-KEPT:]; s.path, s.D, s.J = path, r["D"], r["J"]; s.raw = {k: np.stack([x[k] for x in rows]).astype(np.int8 if k == "hands" else bool if k in ("alive", "over") else np.float32) for k in X.RAW if k != "off"}; s.raw["hands"] = s.raw["hands"].astype(np.float32) / 4
        square = sum((x["off"].astype(np.float64) ** 2).mean((0, 1)) for x in rows) / len(rows); s.raw["unit"] = (np.sqrt(square) + 1e-12 * np.abs(s.raw["x0"]).max(0) + 1e-30).astype(np.float32); off = np.empty((len(rows), *rows[0]["off"].shape), np.float16)
        for i, x in enumerate(rows): off[i] = x["off"] / s.raw["unit"]
        s.raw["off"] = off; s.delay, s.visit, s.age = (np.array([k[n] for k in rows]) for n in ("delay", "visit", "age"))
        s.first = {w: [np.flatnonzero((s.visit == v)) for v in np.unique(s.visit[s.delay == w])] for w in range(4)}; s.same = {w: np.flatnonzero(s.delay == w) for w in range(4)}; every = [np.flatnonzero(s.visit == v) for v in np.unique(s.visit)]; s.first = {w: s.first[w] or every for w in range(4)}; s.same = {w: s.same[w] if len(s.same[w]) else np.arange(len(s.delay)) for w in range(4)}; s.order = {int(v): (lambda i: i[np.argsort(s.age[i], kind="stable")])(np.flatnonzero(s.visit == v)) for v in np.unique(s.visit)}
    def sums(s, i, who, w, B):
        """Over the looks i of the visits who, each counting w, every time over other hands"""
        d = h.d; many = 16 if d.random() < .2 else int(d.integers(9, 16)); i = i.numpy(); part = [X.fewer(s.raw, i[a:a + 64], many, d) for a in range(0, len(i), 64)]; every = {k: torch.cat([p[k] for p in part]) for k in h.KEYS}; at = torch.arange(len(i))
        return {**{k: torch.zeros(B, *v.shape[1:]).index_add_(0, who, v.to(torch.float32) * w.view(-1, *[1] * (v.ndim - 1))) for k, v in every.items()}, "T": H.turns(every, at, who, w, B), **H.places(every, at, who, w, B)}
    def shake(s, *_): pass


def shaker(*_): return 0
