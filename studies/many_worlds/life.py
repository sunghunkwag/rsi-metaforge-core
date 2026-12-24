"""One life: hundreds of bodies in many worlds at the same moment, one mind in all of them, and all six engines at once.

Everything that decides about the life is drawn from generators that are saved with it and never from a clock, so that a life that is taken up again goes on exactly as it would have gone on.
"""
from __future__ import annotations

import collections
import copy
import json
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch

from .catalogue import FILE
from .config import Size
from .dream import dream
from .learn import Rule
from .mind import Layout, Mind, use_half
from .moment import ACT, BUTTON, DIAL, MOVE, Bodies, Tape, moment
from .skills import Skills, arm
from .worlds import Party

SELVES = 6                                                       # earlier selves that are kept as opponents


class Side:
    """Bodies worn by one self: the present one or an earlier one."""

    def __init__(self, m: Mind, n: int, device):
        self.m, self.n = m, n
        self.st = Bodies(m, n, device)
        self.field = torch.zeros(m.c.slots, m.c.word, device=device)
        self.lay, self.body, self.fresh = None, [None] * n, np.ones(n, bool)       # body: (party, row) that sits here

    def free(self):
        return [i for i, b in enumerate(self.body) if b is None]

    def lay_out(self, device):
        """The flat lists of everything these bodies have."""
        c, q = self.m.c, self.m.c.quiver
        pos, kind, near, own, eff, at = [np.zeros((0, 20), np.float32)], [np.zeros(0, int)], [np.zeros((0, 4), int)], [np.zeros(0, int)], [np.zeros(0, int)], [np.zeros(0, int)]
        pieces, effs, buttons, joints, base = (np.zeros(self.n, int) for _ in range(5))
        total = 0
        for s, b in enumerate(self.body):
            if b is None:
                continue
            p, r = b
            pos.append(p.sight.pos[r]), kind.append(p.sight.kind), near.append(p.sight.side + total), own.append(np.full(p.pieces, s))
            pieces[s], base[s], buttons[s], joints[s] = p.pieces, total, p.n, p.k
            hand = [MOVE] * q + ([BUTTON] * p.n if p.n else [ACT] + [DIAL] * p.k)
            eff.append(np.asarray(hand)), at.append(np.maximum(np.arange(len(hand)) - q - 1, 0) if p.k else np.zeros(len(hand), int))
            effs[s], total = len(hand), total + p.pieces
        off = np.cumsum(effs) - effs
        size = np.where(buttons > 0, buttons * pieces, 0)
        base = np.where(pieces > 0, base, np.cumsum(pieces) - pieces)
        lay = Layout(self.n, device, piece_body=np.concatenate(own), piece_pos=np.concatenate(pos), piece_kind=np.concatenate(kind), side=np.concatenate(near), piece_count=pieces, piece_off=base,
                     eff_body=np.repeat(np.arange(self.n), effs), eff_kind=np.concatenate(eff), eff_off=off, eff_count=effs, dial_at=np.concatenate(at), has_dials=joints > 0, has_table=buttons > 0, table_off=np.cumsum(size) - size,
                     n_eff=int(effs.sum()), n_moves=q, n_table=int(size.sum()))
        for s, b in enumerate(self.body):
            if b is not None:
                b[0].base[b[1]], b[0].hold[b[1]] = base[s], off[s] + q
        return lay


def hand_over(m, st, old, lay, fresh):
    """After somebody left or came: who stays keeps everything, a seat with somebody new begins where a visit begins."""
    dev, first = st.device, old is None
    for names in (st.SEAT, st.STACK):
        for k, (shape, start) in names.items():
            x = getattr(st, k)
            shape = shape if names is st.SEAT else "D" + ("," + shape if shape else "")
            setattr(st, k, torch.where(fresh.view(-1, *[1] * (x.ndim - 1)), st.blank(shape, start, st.n), x))
    st.f, st.w = torch.where(fresh[:, None], m.f0, st.f), torch.where(fresh[:, None], m.w0, st.w)
    st.z = torch.where(fresh[None, :, None, None], torch.tanh(m.z0), st.z)

    def follow(owner, off_new, off_old):
        """For every row the row it was before, or -1."""
        at = torch.arange(len(owner), device=dev) - off_new[owner]
        return torch.full_like(owner, -1) if first else torch.where(fresh[owner], -1, off_old[owner] + at)

    def take(x, src, start):
        if first or len(x) == 0:
            return start.expand(len(src), *start.shape[1:]).clone()
        return torch.where((src >= 0).view(-1, *[1] * (x.ndim - 1)), x[src.clamp(min=0)], start)
    none = torch.zeros(1, device=dev)
    p = follow(lay.piece_body, lay.piece_off, None if first else old.piece_off)
    st.col = take(None if first else st.col, p, m.col0[None])
    st.usual = take(None if first else st.usual, p, none)
    e = follow(lay.eff_body, lay.eff_off, None if first else old.eff_off)
    st.codes = take(None if first else st.codes, e, m.code0[lay.eff_kind])
    st.trace, st.presses, st.level = take(None if first else st.trace, e, none[None].expand(1, 3)), take(None if first else st.presses, e, none), take(None if first else st.level, e, none)
    st.asked = take(None if first else st.asked, e, none.bool())
    st.noise = take(None if first else st.noise, e, none[None].expand(1, m.c.dial))
    place = take(None if first else st.place, e, torch.full((1,), -1, device=dev))
    if not first:
        place = torch.where(place >= 0, place - old.piece_off[lay.eff_body] + lay.piece_off[lay.eff_body], place)
        st.last = torch.where(st.last >= 0, st.last - old.eff_off + lay.eff_off, st.last)
    st.place = place
    size = torch.where(lay.has_table, (lay.eff_count - lay.n_moves) * lay.piece_count, 0)
    owner = torch.repeat_interleave(torch.arange(st.n, device=dev), size)
    st.table = take(None if first else st.table, follow(owner, lay.table_off, None if first else old.table_off), none)


class Life:
    def __init__(self, c: Size, device: str, folder: str, seed: int = 0, say=print):
        self.c, self.device, self.folder, self.say = c, device, folder, say
        os.makedirs(folder, exist_ok=True)
        use_half(c.half, device)
        torch.manual_seed(seed)
        self.gen, self.rng = torch.Generator(device).manual_seed(seed), np.random.default_rng(seed)
        self.m, self.old = Mind(c).to(device), Mind(c).to(device).requires_grad_(False)
        self.old.load_state_dict(self.m.state_dict())
        self.rule, self.skills = Rule(self.m, c), Skills(c, device)
        self.sides = [Side(self.m, c.seats, device), Side(self.old, c.elders, device)]
        self.selves = [self.portrait()]
        self.parties, self.queue = [], collections.deque()
        self.moments = self.windows = self.visits = 0
        self.past, self.been, self.strange, self.firsts, self.changed = {}, collections.Counter(), {}, {}, []
        self.pulse, self.beat = collections.defaultdict(float), 0
        self.worlds = [w for w in json.load(open(FILE)) if w["pieces"] <= c.pieces_most and w["n"] <= c.buttons_most and w["k"] <= c.dials_most and w["players"] <= c.crowd and w["ms"] < c.load / 4]
        self.by = collections.defaultdict(list)
        for w in self.worlds:
            self.by[w["family"]].append(w)
        self.kin = {f: i for i, f in enumerate(sorted(self.by))}
        self.openers, self.eyes = ThreadPoolExecutor(1), ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) - 1)))

    def portrait(self):
        return {k: v.detach().to("cpu", copy=True) for k, v in self.m.state_dict().items()}

    # ------------------------------------------------------------ who enters which world
    def plan(self):
        """The next world: every family equally often, never one of those just chosen, places nobody has been to first. One in four goes where something strange and strong has happened."""
        rng, c = self.rng, self.c
        late = {q["family"] for q in self.queue}
        if self.strange and rng.random() < 0.25:
            ids = sorted(self.strange)
            w = np.array([self.strange[i] for i in ids]) + 1e-6
            there = ids[rng.choice(len(ids), p=w / w.sum())]
            world = next(x for x in self.worlds if x["id"] == there)
        else:
            fams = [f for f in sorted(self.by) if f not in late] or sorted(self.by)
            here = self.by[fams[rng.integers(len(fams))]]
            new = min(self.been[x["id"]] for x in here)
            here = [x for x in here if self.been[x["id"]] == new] if rng.random() < 0.7 else here
            world = here[rng.integers(len(here))]
        envs = max(1, round(c.party / world["players"])) if world["players"] > 1 else int(rng.integers(max(1, c.party // 2), c.party + 1))
        envs = max(1, min(envs, int(c.load / 6 / max(1e-3, world["ms"]))))
        self.been[world["id"]] += envs * world["players"]
        return dict(id=world["id"], family=world["family"], seed=int(rng.integers(1 << 40)), envs=envs, rows=envs * world["players"], ms=world["ms"] * envs, players=world["players"], past=self.past.get(world["id"]),
                    cap=min(1 << 20, 1024 << int(rng.geometric(0.5) - 1)))

    def order(self, q):
        q["party"] = self.openers.submit(Party, q["id"], q["seed"], q["envs"], os.path.join(self.folder, "cache"), q["past"])
        return q

    def reseat(self):
        """At the border between two windows: who learns nothing more leaves, and the next ones come in."""
        c, rng = self.c, self.rng
        moved = self.sides[0].lay is None
        for p in [p for p in self.parties if self.done(p)]:
            self.leave(p)
            moved = True
        while True:
            while len(self.queue) < c.ahead:
                self.queue.append(self.order(self.plan()))
            room, elders, load = self.sides[0].free(), self.sides[1].free(), sum(p.ms for p in self.parties)
            q = next((q for q in self.queue if q["rows"] <= len(room) + (min(len(elders), q["envs"] * (q["players"] // 2)) if q["players"] > 1 else 0) and load + q["ms"] <= c.load), None)
            if q is None:
                break
            self.queue.remove(q)
            try:
                p = q["party"].result()
            except Exception as e:                                                                   # a world that does not open is not a reason to stop living
                self.say(f"could not open {q['id']}: {e!r}"[:200])
                continue
            self.enter(p, q, room, elders)
            moved = True
        if moved:
            for side in self.sides:
                fresh = torch.as_tensor(side.fresh, device=self.device)
                old, side.lay = side.lay, side.lay_out(self.device)
                hand_over(side.m, side.st, old, side.lay, fresh)
                arm(side.m, side.st, side.lay, self.skills, fresh, self.changed if side is self.sides[0] else [], self.gen)
                if fresh.any() and side is self.sides[0]:
                    n = int(fresh.sum())
                    side.st.rho[fresh] = torch.tensor([0.0, 0.5, 0.8, 0.95], device=self.device)[torch.randint(0, 4, (n,), generator=self.gen, device=self.device)]
                    side.st.wants[fresh] = torch.as_tensor([side.body[s] is not None and side.body[s][0].wants[side.body[s][1]] for s in np.nonzero(side.fresh)[0]], device=self.device)
                side.fresh[:] = False
        elif self.changed:
            side = self.sides[0]
            arm(side.m, side.st, side.lay, self.skills, torch.zeros(side.n, dtype=torch.bool, device=self.device), self.changed, self.gen)
        self.changed = []

    def enter(self, p, q, room, elders):
        rng = self.rng
        p.family, p.ms, p.cap, p.age, p.players = q["family"], q["ms"], q["cap"], 0, q["players"]
        p.old, p.base, p.hold = np.zeros(p.rows, bool), np.zeros(p.rows, int), np.zeros(p.rows, int)
        p.fast, p.slow, p.good = np.zeros(p.rows), np.zeros(p.rows), np.zeros(p.rows)
        if p.players > 1:                                                                            # half of the tables have one side played by an earlier self
            seat = p.engine.seat
            for e in range(p.envs):
                here = p.engine.owner == e
                camp = (seat < p.players // 2, seat >= p.players // 2, seat % 2 == 0, seat % 2 == 1)[rng.integers(4)]
                them = here & (camp if rng.random() < 0.5 else p.engine.bots)
                if them.sum() + p.old.sum() <= len(elders):
                    p.old |= them
            short = (~p.old).sum() - len(room)
            if short > 0:                                                                            # too few seats for the present self: an earlier one takes the rest
                p.old[np.nonzero(~p.old)[0][-short:]] = True
        p.seat = np.zeros(p.rows, int)
        p.seat[~p.old], p.seat[p.old] = room[: (~p.old).sum()], elders[: p.old.sum()]
        own = sum(b is not None and b[0].wants[b[1]] for b in self.sides[0].body), sum(b is not None for b in self.sides[0].body)
        p.wants = np.zeros(p.rows, bool)
        if not (p.players > 1 and p.now["legal"] is not None):                                       # half of all bodies follow goals of their own; at a table everybody plays
            much = np.clip(0.5 + 2 * (0.5 - own[0] / max(1, own[1])), 0, 1) if own[1] > 20 else 0.55
            p.wants = (rng.random(p.rows) < much) & ~p.old
        for r in range(p.rows):
            side = self.sides[int(p.old[r])]
            side.body[p.seat[r]], side.fresh[p.seat[r]] = (p, r), True
        self.parties.append(p)
        self.visits += int((~p.old).sum())

    def done(self, p):
        """Leave when learning stops: the world is foreseen no better than long before, and utility rises no more."""
        if p.age < self.c.stay:
            return False
        return p.age >= p.cap or not p.learning

    def leave(self, p):
        self.past[p.id] = [float(x) for x in np.maximum(np.median(p.most, 0), 1e-6)]
        for r in range(p.rows):
            side = self.sides[int(p.old[r])]
            side.body[p.seat[r]], side.fresh[p.seat[r]] = None, True
        self.parties.remove(p)
        p.close()

    # ------------------------------------------------------------ one moment
    def gather(self, k):
        """What all worlds show to the bodies of one side."""
        side, q, dev = self.sides[k], self.c.quiver, self.device
        idx, x, much = [np.zeros(0, int)], [np.zeros((0, self.c.piece), np.float32)], [np.zeros(0, np.float32)]
        flat = {n: np.zeros(side.n, t) for n, t in (("u", np.float32), ("cost", np.float32), ("ended", bool), ("started", bool), ("awake", bool))}
        legal = np.ones(side.lay.n_eff, bool)
        for p in self.parties:
            mine = p.old if k else ~p.old
            if not mine.any():
                continue
            now, all_ = p.now, mine.all()
            row = now["row"] if all_ else None
            pick = slice(None) if all_ else mine[now["row"]]
            idx.append(p.base[now["row"][pick] if row is None else row] + now["piece"][pick]), x.append(now["x"][pick]), much.append(now["much"][pick])
            for n in flat:
                flat[n][p.seat[mine]] = now[n][mine]
            if now["legal"] is not None:
                legal[p.hold[mine][:, None] + np.arange(p.n)] = now["legal"][mine]
        put = lambda a: torch.from_numpy(a).to(dev, non_blocking=True)                               # noqa: E731
        return (put(np.concatenate(idx)), put(np.concatenate(x)), put(np.concatenate(much))), dict({n: put(a) for n, a in flat.items()}, legal=put(legal))

    def step(self, tape):
        c, did = self.c, []
        for k, side in enumerate(self.sides):
            if k and all(b is None for b in side.body):
                did.append(None)
                continue
            see, world = self.gather(k)
            with torch.set_grad_enabled(k == 0 and tape is not None):
                side.field, local, rows, bins = moment(side.m, side.st, side.lay, side.field, see, world, tape if k == 0 else None, self.gen)
            full = torch.full((side.lay.n_eff,), 3, dtype=torch.long, device=self.device)
            full[rows] = bins
            did.append((local.cpu().numpy(), full.cpu().numpy()))
        for p in self.parties:
            b, d = np.full(p.rows, -1), np.zeros((p.rows, p.k), int)
            for k, mine in enumerate((~p.old, p.old)):
                if mine.any():
                    b[mine] = did[k][0][p.seat[mine]]
                    if p.k:
                        d[mine] = did[k][1][p.hold[mine][:, None] + 1 + np.arange(p.k)]
            p.send(b, d)
        list(self.eyes.map(Party.recv, self.parties))
        self.moments += sum(int((~p.old).sum()) for p in self.parties)
        for k, v in self.sides[0].st.pulse.items():
            self.pulse[k] = max(self.pulse[k], float(v)) if k == "deepest" else self.pulse[k] + float(v)
        self.beat += 1

    # ------------------------------------------------------------ one window
    def window(self):
        c, live = self.c, self.sides[0]
        self.reseat()
        for side in self.sides:
            side.m.ready()
            with torch.set_grad_enabled(side is live):
                side.st.total = side.m.bind_all(side.st.col, side.lay)
        tape = Tape()
        for _ in range(c.window):
            self.step(tape)
        kin = torch.tensor([-1 if b is None else self.kin[b[0].family] for b in live.body], device=self.device)
        night, gift, note = dream(self.m, live.st, live.lay, live.field.detach(), kin, self.rule, self.gen)
        born = self.rule(self.m, live.st, live.lay, tape, night, self.gen)
        self.changed = self.skills.settle(self.m, tape, born, self.rule.opt)
        for side in self.sides:
            side.st.let_go()
            side.field = side.field.detach()
        if gift is not None and len(gift[0]):                                                        # what a dream found is tried in the real world at once
            live.st.wish_code[gift[0]], live.st.wish[gift[0]] = gift[1], True
        self.windows += 1
        self.look_back(tape, note)
        if self.windows % c.portrait == 0:
            self.selves.append(self.portrait())
            if len(self.selves) > SELVES:
                self.selves.pop(int(self.rng.integers(1, SELVES - 1)))                                # the first and the latest stay
        if self.windows % 16 == 0:
            self.old.load_state_dict(self.selves[self.rng.integers(len(self.selves))])
            side = self.sides[1]
            side.st.quiver = torch.where(self.old.level[side.st.quiver.clamp(min=0)] > 0, side.st.quiver, -1)

    def look_back(self, tape, note):
        """Is there still something to learn for these bodies, and has something strange and strong happened?"""
        st = self.sides[0].st
        with torch.no_grad():
            surprise = self.rule.last.max(0).values.cpu().numpy() if self.rule.last is not None else np.zeros(st.n)
            fast, slow = st.err_fast.cpu().numpy(), st.err_slow.cpu().numpy()
        for p in self.parties:
            p.age += self.c.window
            mine = ~p.old
            gain, p.gain = p.gain / np.maximum(p.most[:, 0], 1e-6) / self.c.window, np.zeros(p.rows)
            p.fast, p.slow = p.fast + (gain - p.fast) * min(1, self.c.window / 192), p.slow + (gain - p.slow) * min(1, self.c.window / 768)
            if mine.any():
                s = p.seat[mine]
                clearer = ((slow[s] - fast[s]) / (slow[s] + 1e-6)).mean()
                better = ((p.fast - p.slow) / (np.abs(p.slow) + 1e-3))[mine].mean()
                p.learning = clearer > 0.03 or better > 0.1
                now = float(surprise[s].max())
                self.strange[p.id] = max(now, self.strange.get(p.id, 0.0))
            else:
                p.learning = True
            if (p.fast > 0).any() and p.id not in self.firsts:
                self.firsts[p.id] = self.moments
        self.strange = dict(sorted(((k, v * 0.997) for k, v in self.strange.items()), key=lambda x: -x[1])[:40])
        for k, v in dict(note, ends=sum(len(e["who"]) for e in tape.ends), courses=sum(len(e["who"]) for e in tape.closed), goals=sum(len(x[2]) for x in tape.tried), reached=sum(float(x[2].sum()) for x in tape.tried)).items():
            self.pulse["w_" + k] += v

    def report(self, seconds):
        """Signs of life, to notice an engine that has gone dead."""
        n, w = max(1, self.beat), max(1, self.beat / self.c.window)
        g = lambda k: self.pulse[k] / n                                                              # noqa: E731
        q = lambda k: self.pulse["w_" + k] / w                                                       # noqa: E731
        fams = {p.family for p in self.parties}
        here = sum(b is not None for b in self.sides[0].body)
        want = sum(b is not None and b[0].wants[b[1]] for b in self.sides[0].body)
        old = sum(b is not None for b in self.sides[1].body)
        alive = int((self.m.level > 0).sum())
        text = (f"window {self.windows} | visits {self.visits} in {len(self.been)} worlds | {here} bodies in {len(self.parties)} parties, {len(fams)} families | {self.moments / 1e6:.2f} M moments, {here * n / max(seconds, 1e-9):.0f} a second"
                f" | field ears {g('ears'):.3f} open {g('ears_wide'):.3f} mouths {g('mouths'):.1f} news {g('news'):.3f} | law {g('law'):.3f} | thought {g('steps'):.2f} steps, turned {g('turned'):.2f} | goals {want} bodies, {q('goals'):.0f} ended {q('reached'):.0f} reached"
                f" | dreams {q('dreams'):.0f} | moves {alive} (level {int(self.m.level.max())}, {self.skills.births} born), on {g('on'):.2f}, ended {q('ends'):.0f}, deepest {self.pulse['deepest']:.0f}, courses {q('courses'):.0f} | elders {old}, selves {len(self.selves)} | skipped {self.rule.skipped}")
        self.pulse.clear()
        self.beat = 0
        return text

    def close(self):
        for p in self.parties:
            p.close()
        for q in self.queue:
            try:
                q["party"].result().close()
            except Exception:                                                                        # noqa: BLE001
                pass
        self.openers.shutdown(), self.eyes.shutdown()
