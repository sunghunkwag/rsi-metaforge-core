"""Moves made of moves. A course of action that worked again and again becomes one single move with a code of its own; bodies carry a few of them among their buttons, and the next course may be made of these. There is no limit to the depth.

A move is born only if its code says something: with it the hand has to bring back the course more surely than with the code of another course, and it must be unlike the moves that are there already. Two moves that have become alike are one."""
from __future__ import annotations

import torch

from .mind import rms


class Skills:
    """Candidates that wait for their next success, and an account of what every move in the library was worth. The codes themselves are weights of the mind (`Mind.library`). All workers keep the same account, because all hear the same notes in the
    same order."""

    def __init__(self, c):
        k, n = 512, c.library
        self.code, self.good, self.hits, self.times, self.level, self.seen = torch.zeros(k, c.code), torch.zeros(k), torch.zeros(k), torch.zeros(k), torch.zeros(k, dtype=torch.long), torch.zeros(k)
        self.worth, self.used, self.born, self.taken, self.near = torch.zeros(n), torch.zeros(n), torch.zeros(n), torch.zeros(n, dtype=torch.long), 0.3
        self.now, self.births, self.deepest, self.joined = 0, 0, 0, 0
        self.middle, self.wide, self.heard = torch.zeros(c.code), 0.0, 0         # where the codes of courses that worked lie, and how far they lie apart

    @staticmethod
    def notes(tape, born):
        """What a worker tells the others after a window: courses that worked, among them those that a dream found and that were good in a real world as well; and what the moves were worth that ended."""
        cpu = lambda *x: tuple(y.detach().cpu() for y in x)                                          # noqa: E731
        tries, ended = [] if born is None else [cpu(born["code"], born["worth"], born["level"], born["says"])], []
        for e in tape.ends:
            own = e["lib"] >= 0
            ended.append(cpu(e["lib"][own], e["worth"][own]))
            dreamt = ~own & (e["worth"] > 0)
            if dreamt.any():
                tries.append(cpu(e["code"][dreamt], e["worth"][dreamt], e["level"][dreamt], torch.ones_like(e["worth"][dreamt])))
        return dict(tries=tries, ended=ended)

    def settle(self, m, notes, opt):
        """Moves that ended are weighed, courses that worked are compared with the candidates, and what worked in four different windows is born. Returns the places in the library that changed."""
        self.now += 1
        with torch.no_grad():
            for lib, w in (e for x in notes for e in x["ended"]):
                w = w.clamp(-2, 2)
                self.used.index_add_(0, lib, torch.ones_like(w))
                self.worth.index_add_(0, lib, (w - self.worth[lib]) / self.used[lib].clamp(4, 50))
            tries = [z for x in notes for z in x["tries"]]
            if tries:
                codes = torch.cat([z[0] for z in tries])
                self.heard += len(codes)
                rate = max(0.02, len(codes) / self.heard)
                self.middle = torch.lerp(self.middle, codes.mean(0), rate)
                self.wide += (float(rms(codes - self.middle).mean()) - self.wide) * rate
            changed = [self.offer(m, *y, opt) for z in tries for y in zip(z[0], z[1].tolist(), z[2].tolist(), z[3].tolist()) if y[3] > 0.1]
            changed += self.join(m)
        return sorted({x for x in changed if x is not None})

    def join(self, m):
        """Of two moves that say the same the one that was worth less makes room."""
        have = (self.taken > 0).nonzero()[:, 0]
        out = []
        if len(have) > 1:
            code = m.library[have].cpu()
            d = torch.cdist(code, code) / code.shape[1] ** 0.5 + 1e6 * torch.eye(len(have))
            for k in d.min(1).values.argsort()[:4].tolist():
                j = int(d[k].argmin())
                if float(d[k, j]) < 0.35 * self.wide:
                    k = k if self.worth[have[k]] <= self.worth[have[j]] else j
                    d[k], d[:, k] = 1e6, 1e6
                    at = int(have[k])
                    m.library[at], m.level[at], self.taken[at], self.worth[at], self.used[at] = 0.0, 0, 0, 0.0, 0.0
                    self.joined += 1
                    out.append(at)
        return out

    def offer(self, m, code, worth, level, gain, opt):
        d = rms(self.code - code) + 1e6 * (self.times == 0)
        j = int(d.argmin())
        met = float(d[j]) < self.near
        self.near = min(max(self.near * (0.98 if met else 1.01), 0.03), 0.8)                          # about one course in three meets one of its kind
        if not met:
            j = int((self.seen + 1e6 * (self.times > 0) + 20 * self.times).argmin())
            self.code[j], self.good[j], self.hits[j], self.times[j], self.level[j] = code, 0.0, 0.0, 0.0, 0
        self.hits[j] += 1
        self.times[j] += self.times[j] == 0 or self.seen[j] < self.now                                # again and again: what many bodies do at once counts once
        self.code[j] += (code - self.code[j]) / self.hits[j]
        self.good[j] += (worth - self.good[j]) / self.hits[j]
        self.level[j] = max(int(self.level[j]), level)
        self.seen[j] = self.now
        if self.times[j] < 4 or self.good[j] <= 0:
            return None
        if (self.taken > 0).any() and float(rms(m.library[self.taken > 0].cpu() - self.code[j]).min()) < 0.7 * self.wide:
            self.times[j] = 0.0                                                                      # there is a move for this
            return None
        price = self.worth + 1e6 * ((self.now - self.born < 100) & (self.taken > 0)) - 1e6 * (self.taken == 0)
        k = int(price.argmin())                                                                      # a free place, or that of the weakest grown move
        if self.taken[k] > 0 and float(price[k]) > 1e5:
            return None
        self.taken[k] = self.level[j]
        m.library[k], m.level[k] = self.code[j].to(m.library.device), int(self.level[j])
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
        want = (skills.worth * 4 + 2 * (skills.used < 20)).clamp(-4, 4).to(dev)[have]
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
        for x in (x for x in changed if m.level[x] > 0):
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
    st.codes.put(at, torch.where((lib >= 0)[:, None], m.library[lib.clamp(min=0)], m.code0[2]))
    with torch.no_grad():
        st.level[at] = torch.where(lib >= 0, m.level[lib.clamp(min=0)], 0).float()
        st.presses[at], st.trace[at], st.place[at] = 0.0, 0.0, -1
