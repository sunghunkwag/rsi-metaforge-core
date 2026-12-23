"""One persistent worker. Its online step takes what the world answered and gives back the next moves; learning goes on in between, one bounded update at a time."""
from __future__ import annotations

import math
from collections import Counter, deque
from dataclasses import replace

import numpy as np
import torch
import torch.nn.functional as F

from .fields import BODIES
from .learn import study
from .memory import LAGS, SHIFTS, Episodes, Fragment, Patterns, relations
from .mind import Codec, Mind, Mood, Now, Slow, collate
from .teach import lesson
from .think import UNDERSTAND

NOBODY, SELF, HEARD = -1, -2, -3                                # where a reading comes from, when not from the store of patterns


class Worker:
    def __init__(self, cfg, name: str, mind: Mind, slow: Slow, codec: Codec, seed: int):
        self.cfg, self.name, self.mind, self.slow, self.codec = cfg, name, mind, slow, codec
        self.codec_optimizer = torch.optim.Adam(codec.parameters(), lr=cfg.lr, betas=(0.9, 0.99), eps=1e-6)
        self.rng, self.gen, self.dice = np.random.default_rng(seed), torch.Generator().manual_seed(seed), torch.Generator().manual_seed(seed + 1)
        self.optimizer = torch.optim.Adam(mind.parameters(), lr=cfg.lr, betas=(0.9, 0.99), eps=1e-6)
        self.episodes, self.patterns = Episodes(cfg.fragments), Patterns(cfg)
        self.common = deque(maxlen=128)                         # observations both workers have, so that their codes do not drift apart
        self.readings_n = 1 + cfg.recalled + 1                  # its own, the recalled ones, and what the other worker said
        self.now = self.here = self.updates = self.uid = 0
        self.body = None
        self.log, self.did = {}, Counter()

    @property
    def device(self):
        return next(self.mind.parameters()).device

    def meet(self, body):
        if self.mind.meet(body):
            self.optimizer.add_param_group({"params": list(self.mind.bodies[body.socket].parameters())})
            self.slow.meet(self.mind, body.socket)

    # -- arriving somewhere: the senses and the moves are other ones, the mind is the same
    @torch.no_grad()
    def arrive(self, body):
        self.meet(body)
        s, h, c = self.cfg.streams, self.readings_n, self.cfg
        fresh = self.mind.born(s)
        old = getattr(self, "mood", None)
        self.body, self.here = body, 0
        # what it has come to expect of the world goes with it: the slow state, the response pattern and the routine that served last
        self.mood = fresh if old is None else Mood(fresh.state._replace(slow=old.state.slow), old.pattern, old.habit, fresh.trace, fresh.said, fresh.noise, fresh.ready)
        self.state = self.mood.state.map(lambda x: x.repeat_interleave(h, 0))
        z = lambda *a: torch.zeros(*a, device=self.device)     # noqa: E731
        self.readings, self.weight, self.merit, self.tried = z(s, h, c.routine), z(s, h) - 1e9, z(s, h), z(s, h)
        self.readings[:, 0], self.weight[:, 0] = self.mind.response.routine(self.mood.habit), 0.0
        self.source = torch.full((s, h), NOBODY)
        self.source[:, 0] = SELF
        self.belief, self.move, self.started, self.code = z(s * h, c.belief), z(s).long(), False, z(s, c.embed)
        self.since, self.pace, self.doubt, self.missed = torch.full((s,), 0), z(s) + 1.0, z(s), z(s)
        self.track, self.tape, self.marks = deque(maxlen=LAGS + SHIFTS + 2), deque(maxlen=2 * c.window), deque(maxlen=3)

    # -- the online step
    @torch.no_grad()
    def step(self, body, event, forced=None) -> np.ndarray:
        """Takes in what happened, lets the readings compete, recalls, simulates, and returns the next moves. (`forced`: moves somebody else has chosen; it then only lives along.)"""
        if self.body is None or body.socket != self.body.socket:
            self.arrive(body)
        if self.here % self.cfg.window == 0:
            self.boundary()
        c, mind, s, h, dev = self.cfg, self.mind, self.cfg.streams, self.readings_n, self.device
        ad, wide = mind.bodies[body.socket], lambda x: x.repeat_interleave(h, 0)
        sight = torch.from_numpy(event.sight)
        seen = sight.to(dev)
        utility, cost, first, last, ended, elapsed = (torch.from_numpy(x).to(dev) for x in event[1:])
        sense, code, led = ad.see(seen), ad.whiten(self.slow.bodies[body.socket].see(seen)), ad.act(self.move) * (1 - first)[:, None]
        self.pace = torch.where(first > 0, self.pace, 0.9 * self.pace + 0.1 * elapsed)

        # evidence: every reading had foreseen something
        ready = (1 - first) * float(self.started)
        said = mind.foresee(self.state, self.belief, wide(ad.act(self.move)), wide(elapsed), self.readings.flatten(0, 1), wide(self.code / ad.stride()))
        moved = (code - self.code) / ad.stride() * ready[:, None]
        off = ((said.change.mean(0) - wide(moved)) ** 2).mean(-1).view(s, h)
        self.code = code
        noise = said.noise.view(s, h)
        fits = -0.5 * c.evidence * (off * torch.exp(-noise) + noise) - 2 * (said.utility.view(s, h) - utility[:, None]) ** 2
        alive = self.source != NOBODY
        alive_d = alive.to(dev)
        self.before = self.weight.clone()
        self.weight = torch.where(alive_d, self.weight * torch.where(ready > 0, c.forget, 1.0)[:, None] + fits * ready[:, None], -1e9)
        self.weight = self.weight - self.weight.max(1, keepdim=True).values
        self.merit += (fits - fits[:, :1]).clamp(-10, 10) * ready[:, None] * alive_d / c.evidence
        self.tried += ready[:, None] * alive_d
        surprise = off.clamp(max=4) * ready[:, None]
        self.missed += surprise[:, 0] / c.window
        self.did["foreseen"] += float(ready.sum())               # for the log: how far off it was while living, against 1 for expecting that nothing changes
        self.did["off by, own reading"] += float(surprise[:, 0].sum())
        self.did["off by, all readings"] += float((surprise * torch.softmax(torch.where(alive_d, self.before, -1e9), 1)).sum())
        share = torch.softmax(self.weight, 1)
        self.doubt = -(share * torch.log(share.clamp_min(1e-9))).sum(1) / math.log(h)

        # its own reading: how this place answers, out of the past alone
        self.track.append((code, led, utility, cost, first, elapsed))
        told = relations(*(torch.stack(x, 1) for x in zip(*self.track)))[0][:, -1]
        pattern, habit = mind.response(self.mood.pattern, self.mood.habit, told, surprise[:, 0], self.mood.trace, elapsed)
        self.readings[:, 0] = mind.response.routine(habit)

        # the event, under every reading
        now = Now(*(wide(x) for x in (sense, code / ad.stride(), moved, led, told, utility, cost, first, elapsed, self.doubt)))
        self.state, self.belief, trace = mind.moment(self.state, self.readings.flatten(0, 1), now, surprise.flatten(), noise.flatten(), hurry=True)
        own = torch.arange(s, device=dev) * h
        self.mood = Mood(self.state.map(lambda x: x[own]), pattern, habit, torch.cat([trace.usage, trace.written, trace.effort[:, None]], -1)[own], self.mood.said, self.mood.noise, self.mood.ready)
        self.since += 1

        doubt = self.doubt
        share = self.remember(surprise, noise, share)
        if forced is None:
            plan, chance = self.steer(ad, share)
            self.move = torch.multinomial(chance.cpu(), 1, generator=self.dice)[:, 0].to(dev)
        else:
            plan = chance = torch.full((s, body.moves), 1 / body.moves, device=dev)
            self.move = torch.as_tensor(forced, device=dev).long()
        odds = chance.gather(1, self.move[:, None])[:, 0]
        numbers = torch.stack([utility, cost, first, last, ended, elapsed, odds, doubt], -1)
        self.tape.append((sight.clone(), self.move.cpu(), numbers.cpu(), plan.cpu()))
        self.started = True
        self.here += 1
        self.now += 1
        self.did["thoughts"] += float(trace.effort.mean())
        return self.move.cpu().numpy()

    # -- steering: a fixed function of what was learned; whether to recall, to simulate, to simulate again, to act. Nothing in here is learned
    def remember(self, surprise, noise, share):
        """Looks into memory when the readings disagree, when the best of them fails, or when there is room for one more. Returns how much each reading is believed."""
        c = self.cfg
        best, rows = share.argmax(1), torch.arange(c.streams, device=self.device)
        lost = surprise[rows, best] > 1.5 * torch.exp(noise[rows, best]) + 0.1
        vacant = (self.source[:, 1:1 + c.recalled] == NOBODY).any(1)
        ask = (((self.doubt > c.doubt) | lost).cpu() | vacant) & (self.since >= 8)
        if len(self.patterns) and bool(ask.any()):
            self.recall(ask.nonzero()[:, 0].tolist(), best)
        return torch.softmax(self.weight, 1)

    def steer(self, ad, share):
        """Simulates every first move and weighs what it would bring: utility, observable cost and what could be found out."""
        c, s, h, dev = self.cfg, self.cfg.streams, self.readings_n, self.device
        rows = torch.arange(s, device=dev)
        m, p, moves = min(c.minds, h), c.plans, self.body.moves
        weigh, which = share.topk(m, 1)
        weigh = weigh / weigh.sum(1, keepdim=True)
        at = (rows[:, None] * h + which)                         # [streams, minds]
        prior = F.log_softmax((torch.stack([self.mind.logits(self.belief[at[:, i]], self.body.socket) for i in range(m)], 1) * weigh[..., None]).sum(1), -1)
        score, tries = torch.zeros(s, moves, device=dev), torch.zeros(s, moves, device=dev)
        value, news = torch.zeros(s, moves, device=dev), torch.zeros(s, moves, device=dev)
        for again in range(2):
            if moves <= p:
                firsts = torch.arange(p, device=dev).expand(s, p) % moves
            else:                                                # more moves than plans: those it would like most, with some luck
                luck = -torch.log(-torch.log(torch.rand(s, moves, generator=self.dice).clamp(1e-6, 1 - 1e-6))).to(dev)
                firsts = (prior + luck).topk(p, 1).indices
            good, new = self.simulate(ad, at, weigh, firsts)
            value.scatter_add_(1, firsts, good), news.scatter_add_(1, firsts, new), tries.scatter_add_(1, firsts, torch.ones_like(good))
            tried = tries > 0
            score = (value + c.curiosity * news) / tries.clamp_min(1)
            typical = (score * tried).sum(1, keepdim=True) / tried.sum(1, keepdim=True)
            score = torch.where(tried, score, typical)
            top = score.topk(2, 1).values
            if again or float((top[:, 0] - top[:, 1]).min()) > c.margin:
                break
            self.did["simulated again"] += 1
        plan = torch.softmax(prior + (score - typical) / c.margin, -1)
        chosen = plan.argmax(1, keepdim=True)
        useful, curious = ((x / tries.clamp_min(1) - (x / tries.clamp_min(1)).mean(1, keepdim=True)).gather(1, chosen) for x in (value, c.curiosity * news))
        self.did["looked"] += int((curious > useful).sum())
        self.did["acted"] += int((curious <= useful).sum())
        return plan, (1 - c.random) * plan + c.random / moves

    def simulate(self, ad, at, weigh, firsts):
        """Every first move under the likeliest readings and a different world model each, a few moments on. Returns its worth and what it would settle, [streams, plans]."""
        c, (s, m), p, dev = self.cfg, at.shape, firsts.shape[1], self.device
        row = at[:, :, None].expand(s, m, p).reshape(-1)
        state, belief, routine = self.state.map(lambda x: x[row]), self.belief[row], self.readings.flatten(0, 1)[row]
        move, pace = firsts[:, None].expand(s, m, p).reshape(-1), self.pace[:, None].expand(s, m * p).reshape(-1)
        n = len(row)
        member, going = (torch.arange(n, device=dev) + int(torch.randint(c.ensemble, (1,), generator=self.dice))) % c.ensemble, torch.ones(n, device=dev)
        good, news, line, code, stride = torch.zeros(n, device=dev), torch.zeros(n, device=dev), torch.arange(n, device=dev), self.code[row // self.readings_n], ad.stride()
        for k in range(c.horizon):
            act = ad.act(move)
            f = self.mind.foresee(state, belief, act, pace, routine, code / stride)
            mean = f.change.mean(0)
            open_ = ((f.change - mean) ** 2).mean(-1).sum(0) / (c.ensemble - 1)
            if k == 0 and m > 1:                                 # the readings themselves may be told apart by this move
                mean = mean.view(s, m, p, -1)
                middle = (mean * weigh[:, :, None, None]).sum(1, keepdim=True)
                open_ = open_ + (((mean - middle) ** 2).mean(-1) * weigh[:, :, None]).sum(1, keepdim=True).expand(s, m, p).reshape(-1)
            news = news + going * 0.5 * torch.log1p(open_ * torch.exp(-f.noise))           # against the error that stays however often it is seen
            good = good + going * (f.utility - c.effort * f.cost)
            going = going * c.gamma ** pace * (1 - torch.sigmoid(f.end))
            code = code + f.change[member, line] * stride
            state, belief, _ = self.mind.imagined(state, routine, ad.as_sense(code), act, f.utility, f.cost, pace, f.noise)
            if k < c.horizon - 1:
                move = torch.multinomial(torch.softmax(self.mind.logits(belief, self.body.socket), -1).cpu(), 1, generator=self.dice)[:, 0].to(dev)
        end = self.slow.worth(belief)
        good = good + going * (end[:, 0] - c.effort * end[:, 1])
        return tuple((x.view(s, m, p) * weigh[:, :, None]).sum(1) for x in (good, news / c.horizon))

    def recall(self, streams: list, best):
        """Candidates by response pattern. Each is applied to the current slots at once, and from then on has to foresee better than the others."""
        c, h, dev = self.cfg, self.readings_n, self.device
        found = self.patterns.find(self.mind.response, self.mind.response.key(self.mood.pattern[streams]), c.recalled, self.source[streams])
        share, rows, new = torch.softmax(self.weight, 1), [], []
        for i, s in enumerate(streams):
            self.since[s] = 0
            slots = [j for j in range(1, 1 + c.recalled) if self.source[s, j] == NOBODY or float(share[s, j]) < 0.5 / h]
            for j, which in zip(slots, [w for w in found[i].tolist() if w >= 0]):
                self.source[s, j], self.merit[s, j], self.tried[s, j] = which, 0, 0
                self.readings[s, j] = self.patterns.routines[which].to(dev)
                self.weight[s, j] = -1.0 - min(1.0, float(self.patterns.column("unsure")[which]))
                rows.append(s * h + j), new.append(s * h + int(best[s]))
        if rows:
            self.did["recalled"] += len(rows)
            self.try_out(rows, new)

    @torch.no_grad()
    def hear(self, message):
        """What the other worker said becomes one more reading to try. It conditions the router and everything foreseen under it, and has to win by evidence like any other."""
        if self.body is None or not self.started:
            return
        routine, faith = self.codec.decode(message.to(self.device))
        h, best = self.readings_n, self.weight.argmax(1)
        losing = torch.softmax(self.weight, 1)[:, -1] < 0.5 / h
        take = [s for s in range(self.cfg.streams) if self.source[s, -1] == NOBODY or bool(losing[s])]
        for s in take:
            self.source[s, -1], self.readings[s, -1], self.weight[s, -1], self.merit[s, -1], self.tried[s, -1] = HEARD, routine[s], -1.0 + float(faith[s]), 0, 0
        if take:
            self.did["heard"] += len(take)
            self.try_out([s * h + h - 1 for s in take], [s * h + int(best[s]) for s in take])

    def try_out(self, rows: list, like: list):
        """A new reading begins from the state of the likeliest one and thinks once more, its own way."""
        for x in self.state:
            x[rows] = x[like]
        some = self.state.map(lambda x: x[rows])
        unsure = torch.zeros(len(rows), 3, device=self.device)
        state, belief, _ = self.mind.thought(self.mind.core, some, self.readings.flatten(0, 1)[rows], unsure, UNDERSTAND, self.cfg.thoughts, self.mind.few)
        for x, y in zip(self.state, state):
            x[rows] = y
        self.belief[rows] = belief

    def say(self):
        """A message for every stream: the routine that serves best, the pattern it serves for, what is unresolved and what it brings."""
        if self.body is None or not self.started:
            return None
        rows, best = torch.arange(self.cfg.streams, device=self.device), self.weight.argmax(1)
        surprise = torch.stack([x[2] for x in self.track], 1).mean(1)
        with torch.no_grad():
            return self.codec.encode(self.readings[rows, best], self.mind.response.key(self.mood.pattern), self.doubt, self.weight[rows, 0].abs().clamp(max=4), surprise)

    # -- every half fragment
    def boundary(self):
        """What has been lived through becomes a fragment, and out of it comes a pattern; readings that were tried get the credit they have earned."""
        c, w, h = self.cfg, self.cfg.window, self.readings_n
        key, routine = self.mind.response.key(self.mood.pattern), self.readings[:, 0].clone()
        self.marks.append((self.mood.flat().cpu(), self.move.cpu().clone(), key.cpu(), routine.cpu(), self.here))
        if len(self.marks) < 3:
            self.merit.zero_(), self.tried.zero_(), self.missed.zero_()
            return
        moods, before, *_ = self.marks[0]
        _, _, mid_key, mid_routine, _ = self.marks[1]
        sight, move, numbers, plan = (torch.stack(x, 1) for x in zip(*self.tape))
        off, missed, busy = (self.merit / self.tried.clamp_min(1)).cpu(), self.missed.cpu(), set(self.source[self.source >= 0].tolist())
        for s in range(c.streams):
            self.uid += 1
            fragment = Fragment(self.body.socket, sight[s].clone(), move[s].clone(), numbers[s].clone(), plan[s].clone(), moods[s].clone(), int(before[s]), key=mid_key[s].clone())
            uid = self.uid * 2 + (self.name == "b")
            self.episodes.put(fragment, self.rng, uid)
            won = max(range(h), key=lambda j: float(off[s, j]) - 0.03 * (j > 0) if self.source[s, j] != NOBODY and self.tried[s, j] >= w // 2 else -9.0)
            for j in range(1, 1 + c.recalled):
                if self.source[s, j] >= 0 and self.tried[s, j] >= w // 2:
                    self.patterns.credit(int(self.source[s, j]), float(off[s, j]), self.body.socket, uid, self.now)
                    self.did["served" if off[s, j] > 0.03 else "did not serve"] += 1
            if won == 0 or self.source[s, won] == HEARD:         # its own way of thinking was the best there was (or the one it was told): worth keeping
                self.did["own won" if won == 0 else "heard won"] += 1
                kept = mid_routine[s] if won == 0 else self.readings[s, won].cpu()
                self.patterns.add(mid_key[s], kept, float(missed[s]), fragment.half(), self.now, busy)
            else:
                self.did["recalled won"] += 1
        self.merit.zero_(), self.tried.zero_(), self.missed.zero_()

    # -- learning, one bounded update at a time
    def ready_to_learn(self) -> bool:
        return self.episodes.made >= self.cfg.batch and self.now % self.cfg.train_every == 0

    def learn(self):
        """Recent transitions and older memories in the same update, and a few observations that both workers have in common."""
        c, mind = self.cfg, self.mind
        more = [self.common[i] for i in self.rng.integers(len(self.common), size=c.common)] if self.common else []
        fragments = self.episodes.take(c.batch - len(more), c.recent, self.rng) + more
        batch, order = collate(fragments, self.device)
        mind.few = c.sparse_ops if self.updates >= c.sparse_after else 0
        loss, report, to_learn, _ = study(mind, self.slow, self.codec, batch, self.gen)
        self.optimizer.zero_grad(set_to_none=True), self.codec_optimizer.zero_grad(set_to_none=True)
        loss.backward()
        report["grad"] = torch.nn.utils.clip_grad_norm_(mind.parameters(), c.clip)
        torch.nn.utils.clip_grad_norm_(self.codec.parameters(), 1.0)
        self.optimizer.step(), self.codec_optimizer.step()
        self.slow.follow(mind, c.ema)
        for i, x in zip(order, to_learn.tolist()):
            fragments[i].worth = x
        self.updates += 1
        for name, x in report.items():
            self.log[name] = 0.95 * self.log[name] + 0.05 * float(x.detach()) if name in self.log else float(x.detach())
        return report

    # -- one mind out of two
    def matters(self) -> dict:
        """By how much every number of the mind has mattered lately (its mean squared gradient)."""
        out = {}
        for name, p in self.mind.named_parameters():
            state = self.optimizer.state.get(p)
            if state:
                out[name] = state["exp_avg_sq"].cpu()
        return out

    def lend(self, n: int) -> tuple:
        """Real fragments for consolidation: first those in which a pattern out of memory has kept helping, then old and new ones of every kind. With each, the pattern's routine if there is one."""
        chosen, hints = [], []
        if not self.episodes.kept:
            return chosen, hints
        for i in self.patterns.proven()[: n // 4]:
            for f in self.episodes.by_uid(self.patterns.where[i])[:2]:
                chosen.append(f), hints.append(self.patterns.routines[i].clone())
        chosen, hints = chosen[: n // 2], hints[: n // 2]
        rest = self.episodes.take(n - len(chosen), 0, self.rng)
        return [replace(f) for f in chosen + rest], hints + [None] * len(rest)              # (what is lent is a copy; the memory stays private)

    @torch.no_grad()
    def teach(self, batches: list) -> list:
        """What this worker foresees for these fragments, with whatever its memory has to offer. `batches`: [(fragments, routines that helped there)]."""
        out = []
        for fragments, hints in batches:
            for f in fragments:
                self.meet(BODIES[f.socket])
            batch, order = collate(fragments, self.device)
            given = [hints[i] for i in order]

            def recalled(key):
                found = self.patterns.find(self.mind.response, key, 1)
                rows = [g if g is not None else self.patterns.routines[int(w)] if int(w) >= 0 else torch.zeros(self.cfg.routine) for g, w in zip(given, found[:, 0])]
                return torch.stack(rows).to(self.device)
            out.append(lesson(self.mind, self.slow, batch, recalled))
        return out

    @torch.no_grad()
    def wake(self, weights: dict, refresh: int):
        """The consolidated knowledge comes back. Private memories stay; the ongoing state of mind is read again from what has just been lived through, and memory keys from their source fragments."""
        for socket in weights["bodies"]:
            self.meet(BODIES[socket])
        self.mind.load_state_dict(weights["mind"]), self.slow.load_state_dict(weights["slow"]), self.codec.load_state_dict(weights["codec"])
        if self.body is not None and self.started and self.tape:
            c, h, s = self.cfg, self.readings_n, self.cfg.streams
            sight, move, numbers, plan = (torch.stack(x, 1) for x in zip(*self.tape))
            back = self.here - len(self.tape)                    # the last mark that lies on the tape
            mark = max(0, (self.here - 1) // c.window * c.window - c.window) if self.here > c.window else 0
            mood, before = next((m[0], m[1]) for m in self.marks if m[4] == mark)
            cut = mark - back
            fragments = [Fragment(self.body.socket, sight[i, cut:], move[i, cut:], numbers[i, cut:], plan[i, cut:], mood[i], int(before[i])) for i in range(s)]
            batch, _ = collate(fragments, self.device)
            stretch, act, code, _, _ = self.mind.prepare(self.slow, batch)
            x = batch.numbers
            ahead = torch.cat([x["elapsed"][:, 1:], x["elapsed"][:, -1:]], 1)
            begin = self.mind.unflat(batch.mood)
            others = (begin.state.map(lambda y: y.repeat(h - 1, *[1] * (y.dim() - 1))), self.readings[:, 1:].transpose(0, 1).flatten(0, 1))
            mood, belief, states, routines, _ = self.mind.live_through(begin, stretch, act, ahead, x["last"], others)
            turn = torch.arange(h * s, device=self.device).view(h, s).t().flatten()                                              # [readings, streams] -> [streams, readings]
            self.state, self.belief, self.code = states[-1].map(lambda y: y[turn].clone()), belief[turn, -1].clone(), code[:, -1].clone()
            self.mood = Mood(states[-1].map(lambda y: y[:s].clone()), *mood[1:4], *self.mood[4:])
            self.readings[:, 0] = routines[-1]
            led = torch.cat([self.mind.bodies[self.body.socket].act(batch.before)[:, None], act[:, :-1]], 1) * (1 - x["first"])[..., None]
            last = range(max(0, code.shape[1] - self.track.maxlen), code.shape[1])
            self.track = deque([(code[:, i], led[:, i], x["utility"][:, i], x["cost"][:, i], x["first"][:, i], x["elapsed"][:, i]) for i in last], maxlen=self.track.maxlen)
        self.patterns.refresh(lambda halves: self.mind.reread(self.slow, halves), refresh, self.rng)

    # -- everything it is, to be kept and to be taken up again (on the same device or another)
    PARTS = ("mind", "slow", "codec", "optimizer", "codec_optimizer")
    AT_WORK = ("mood", "state", "readings", "weight", "merit", "tried", "belief", "move", "code", "pace", "doubt", "missed", "track", "before")

    def keep(self) -> dict:
        kept = {k: carry(v, "cpu") if k in self.AT_WORK else v for k, v in self.__dict__.items() if k not in self.PARTS + ("gen", "dice", "cfg")}
        return {"rest": kept, "bodies": list(self.mind.bodies), "gen": self.gen.get_state(), "dice": self.dice.get_state(), **{k: carry(getattr(self, k).state_dict(), "cpu") for k in self.PARTS}}

    def take_up(self, kept: dict):
        for socket in kept["bodies"]:
            self.meet(BODIES[socket])
        for k in self.PARTS:
            getattr(self, k).load_state_dict(kept[k])
        self.gen.set_state(kept["gen"]), self.dice.set_state(kept["dice"])
        self.__dict__.update({k: carry(v, self.device) if k in self.AT_WORK else v for k, v in kept["rest"].items()})


def carry(x, device):
    """The same thing with every tensor in it on that device."""
    if torch.is_tensor(x):
        return x.to(device)
    if isinstance(x, dict):
        return type(x)((k, carry(v, device)) for k, v in x.items())
    if isinstance(x, deque):
        return deque((carry(v, device) for v in x), maxlen=x.maxlen)
    if isinstance(x, tuple) and hasattr(x, "_fields"):
        return type(x)(*(carry(v, device) for v in x))
    if isinstance(x, (list, tuple)):
        return type(x)(carry(v, device) for v in x)
    return x
