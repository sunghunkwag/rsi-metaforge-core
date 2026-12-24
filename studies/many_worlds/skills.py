"""Moves made of moves. A course of action that worked again and again becomes one single move with a code of its own; bodies carry a few of them among their buttons, and the next course may be made of these. There is no limit to the depth."""
from __future__ import annotations

import torch

from .mind import rms


class Skills:
    """Candidates that wait for their next success, and an account of what every move in the library was worth. The codes themselves are weights of the mind (`Mind.library`)."""

    def __init__(self, c, device):
        k, n = 512, c.library
        z = lambda *s, t=torch.float32: torch.zeros(*s, dtype=t, device=device)                      # noqa: E731
        self.code, self.good, self.times, self.level, self.seen = z(k, c.code), z(k), z(k), z(k, t=torch.long), z(k)
        self.worth, self.used, self.born, self.near = z(n), z(n), z(n), 0.3
        self.now, self.births, self.deepest = 0, 0, 0

    def settle(self, m, tape, born, opt):
        """After a window: moves that ended are weighed, courses that worked are compared with the candidates, and what worked three times is born. Returns the places in the library that changed."""
        self.now += 1
        with torch.no_grad():
            tries = [(born["code"], born["worth"], born["level"])] if born is not None else []
            for e in tape.ends:
                own = e["lib"] >= 0
                lib, w = e["lib"][own], e["worth"][own].clamp(-2, 2)
                self.used.index_add_(0, lib, torch.ones_like(w))
                rate = 1 / self.used[lib].clamp(4, 50)
                self.worth.index_add_(0, lib, rate * (w - self.worth[lib]))
                dreamt = ~own & (e["worth"] > 0)                                                     # a course found in a dream and good in a real world as well
                if dreamt.any():
                    tries.append((e["code"][dreamt], e["worth"][dreamt], e["level"][dreamt]))
            if not tries:
                return []
            code, worth, level = (torch.cat(x) for x in zip(*tries))
            changed = [self.offer(m, *x, opt) for x in zip(code, worth.tolist(), level.tolist())]
        return sorted({x for x in changed if x is not None})

    def offer(self, m, code, worth, level, opt):
        d = rms(self.code - code) + 1e6 * (self.times == 0)
        j = int(d.argmin())
        met = float(d[j]) < self.near
        self.near = min(max(self.near * (0.98 if met else 1.01), 0.03), 0.8)                          # about one course in three meets one of its kind
        if not met:
            j = int((self.seen + 1e6 * (self.times > 0) + 20 * self.times).argmin())
            self.code[j], self.good[j], self.times[j], self.level[j] = code, 0.0, 0.0, 0
        self.times[j] += 1
        self.code[j] += (code - self.code[j]) / self.times[j]
        self.good[j] += (worth - self.good[j]) / self.times[j]
        self.level[j] = max(int(self.level[j]), level)
        self.seen[j] = self.now
        if self.times[j] < 3 or self.good[j] <= 0:
            return None
        price = self.worth + 1e6 * ((self.now - self.born < 100) & (m.level > 0)) - 1e6 * (m.level == 0)
        k = int(price.argmin())                                                                      # a free place, or that of the weakest grown move
        if m.level[k] > 0 and float(price[k]) > 1e5:
            return None
        m.library[k], m.level[k] = self.code[j], self.level[j]
        self.worth[k], self.used[k], self.born[k] = 0.0, 0.0, self.now
        if m.library in opt.state:
            for x in opt.state[m.library].values():
                if torch.is_tensor(x) and x.shape == m.library.shape:
                    x[k] = 0
        self.times[j], self.births, self.deepest = 0.0, self.births + 1, max(self.deepest, int(self.level[j]))
        return k


def arm(m, st, lay, skills, fresh, changed, gen):
    """Gives bodies moves to carry. Who is new gets a handful, good ones more often; newborn moves go to everybody at once, in place of the one a body used least."""
    c, dev, n = m.c, st.device, st.n
    have = (m.level > 0).nonzero()[:, 0]
    if len(have) == 0:
        return
    new = torch.zeros(n, c.quiver, dtype=torch.bool, device=dev)
    here = lay.eff_count > 0
    row = torch.where(here, lay.eff_off, 0)[:, None] + torch.arange(c.quiver, device=dev)[None]
    fresh = fresh & here
    with torch.no_grad():
        want = (skills.worth[have] * 4 + 2 * (skills.used[have] < 20)).clamp(-4, 4)
        who = fresh.nonzero()[:, 0]
        if len(who):
            g = want[None] - torch.log(-torch.log(torch.rand(len(who), len(have), generator=gen, device=dev).clamp(1e-9, 1 - 1e-7)))
            k = min(c.quiver, len(have))
            st.quiver[who, :k] = have[g.topk(k, -1).indices]
            new[who, :k] = True
        gone = (st.quiver >= 0) & (m.level[st.quiver.clamp(min=0)] == 0)
        st.quiver[gone] = -1
        new |= gone & here[:, None]
        busy = st.depth > 0
        for x in changed:
            has = (st.quiver == x)
            new |= has & here[:, None]                                                                               # its place in the library was given to another move
            free = (here & ~has.any(-1) & ~fresh & ~busy).nonzero()[:, 0]
            if len(free):
                slot = (st.presses[row[free]] + 1e6 * new[free] - 1e6 * (st.quiver[free] < 0)).argmin(-1)
                st.quiver[free, slot] = x
                new[free, slot] = True
        some = here & (torch.rand(n, generator=gen, device=dev) < 0.02) & ~busy & ~fresh                    # now and then one of them is exchanged
        who = some.nonzero()[:, 0]
        if len(who):
            slot = (st.presses[row[who]] - 1e6 * (st.quiver[who] < 0)).argmin(-1)
            st.quiver[who, slot] = have[torch.randint(0, len(have), (len(who),), generator=gen, device=dev)]
            new[who, slot] = True
    at, lib = row[new], st.quiver[new]
    if len(at) == 0:
        return
    st.codes = st.codes.index_copy(0, at, torch.where((lib >= 0)[:, None], m.library[lib.clamp(min=0)], m.code0[2]))
    with torch.no_grad():
        st.level[at] = torch.where(lib >= 0, m.level[lib.clamp(min=0)], 0).float()
        st.presses[at], st.trace[at], st.place[at] = 0.0, 0.0, -1
