"""Workers on one machine that are one mind. They hold the same weights, the same library of moves and the same live field, and they meet at every moment: what one body writes into the field all others can read at the next moment, in whichever
worker they live. A stretch of common memory is all there is between them.

Nothing here depends on who comes first: every worker waits for all, and sums are made in the order of the workers, so that all of them hold the same numbers to the last bit.
"""
from __future__ import annotations

import mmap
import os
import pickle
import time

import numpy as np
import torch

POST, MET = 0, 1
MAIL = 1 << 25                                                   # most bytes that a worker tells the others at once


class Alone:
    """The same for a mind that lives in one process."""
    rank, ranks = 0, 1

    def post(self, x):
        self.last = x

    def collect(self):
        return self.last

    def mean(self, tensors):
        pass

    def tell(self, x):
        return [x]


class Link:
    def __init__(self, fd: int, rank: int, ranks: int, small: int, big: int):
        self.rank, self.ranks, self.big, self.met, self.posted = rank, ranks, big, 0, 0
        whole, at = mmap.mmap(fd, self.size(ranks, small, big)), 0

        def part(kind, *shape):
            nonlocal at
            x = np.frombuffer(whole, kind, int(np.prod(shape)), at).reshape(shape)
            at += -(-x.nbytes // 64) * 64
            return x
        self.count, self.length = part(np.int64, 2, ranks, 8), part(np.int64, ranks)
        self.words, self.grad, self.sum, self.mail = part(np.float32, 2, ranks, small), part(np.float32, ranks, big), part(np.float32, big), part(np.uint8, ranks, MAIL)

    @staticmethod
    def size(ranks, small, big):
        return 4096 + 200 * ranks + 4 * (2 * ranks * small + (ranks + 1) * big) + ranks * MAIL

    @staticmethod
    def open(ranks, small, big) -> int:
        """Common memory without a name; it is gone when the last worker is."""
        fd = os.memfd_create("many_worlds")
        os.ftruncate(fd, Link.size(ranks, small, big))
        return fd

    def wait(self, what, t):
        k = 0
        while self.count[what, :, 0].min() < t:
            k += 1
            if k > 20:
                time.sleep(2e-5 if k < 20000 else 2e-3)

    def meet(self):
        self.met += 1
        self.count[MET, self.rank, 0] = self.met
        self.wait(MET, self.met)

    # -- at every moment
    def post(self, x):
        """Said now, heard at the next moment. Two sets of places take turns, so nobody writes where others still read."""
        self.posted += 1
        self.words[self.posted % 2, self.rank] = x.detach().reshape(-1).cpu().numpy()
        self.count[POST, self.rank, 0] = self.posted
        self.shape, self.device = x.shape, x.device

    def collect(self):
        self.wait(POST, self.posted)
        return torch.from_numpy(self.words[self.posted % 2].sum(0)).view(self.shape).to(self.device)

    # -- at every window
    def mean(self, tensors):
        """The mean over all workers, put in the place of every tensor."""
        flat = torch.cat([x.reshape(-1) for x in tensors]).cpu().numpy()
        n = len(flat)
        self.grad[self.rank, :n] = flat
        self.meet()
        a, b = (n * k // self.ranks for k in (self.rank, self.rank + 1))
        self.sum[a:b] = self.grad[:, a:b].sum(0) / self.ranks
        self.meet()
        back = torch.from_numpy(self.sum[:n].copy()).to(tensors[0].device).split([x.numel() for x in tensors])
        for x, y in zip(tensors, back):
            x.copy_(y.view_as(x))

    def tell(self, x):
        """What every worker has to say to all."""
        b = pickle.dumps(x, 5)
        if len(b) > MAIL:
            raise ValueError(f"{len(b)} bytes are too much to tell at once")
        self.mail[self.rank, : len(b)], self.length[self.rank] = np.frombuffer(b, np.uint8), len(b)
        self.meet()
        out = [pickle.loads(self.mail[k, : self.length[k]].tobytes()) for k in range(self.ranks)]
        self.meet()
        return out
