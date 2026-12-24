"""One life: hundreds of bodies in many worlds at the same moment, one mind in all of them, and all six engines at once.

The life may be spread over several workers (`link.py`). Each of them holds its own bodies and worlds; the mind, the library of moves, the live field and the memory of where it has been are one.

Everything that decides about the life is drawn from generators that are saved with it and never from a clock, so that a life that is taken up again goes on exactly as it would have gone on.
"""
from __future__ import annotations

import collections
import ctypes
import json
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch

from . import streams
from .catalogue import FILE
from .config import Size
from .dream import dream
from .learn import Rule
from .link import Alone
from .mind import Layout, Mind, use_half
from .moment import ACT, BUTTON, DIAL, MOVE, Bodies, Codes, Tape, moment
from .skills import Skills, arm
from .worlds import Party

SELVES = 6                                                       # earlier selves that are kept as opponents


class Side:
    """Bodies worn by one self: the present one or an earlier one."""

    def __init__(self, m: Mind, n: int, device):
        self.m, self.n = m, n
        self.st = Bodies(m, n, device)
        self.field, self.said = torch.zeros(m.c.slots, m.c.word, device=device), None    # the live field, and what was written last and is not yet in it
        self.lay, self.body, self.fresh = None, [None] * n, np.ones(n, bool)       # body: (party, row) that sits here

    def free(self):
        return [i for i, b in enumerate(self.body) if b is None]

    def lay_out(self, device):
        """The flat lists of everything these bodies have."""
        q = self.m.c.quiver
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
    st.codes = Codes(take(None if first else st.codes.kept, e, m.code0.detach()[lay.eff_kind]))
    new = ((e < 0) & (lay.eff_count[lay.eff_body] <= 200)).nonzero()[:, 0]
    if len(new):
        st.codes.put(new, m.code0[lay.eff_kind[new]])
    st.trace, st.presses, st.level = take(None if first else st.trace, e, none[None].expand(1, 3)), take(None if first else st.presses, e, none), take(None if first else st.level, e, none)
    st.asked = take(None if first else st.asked, e, none.bool())
    st.noise = take(None if first else st.noise, e, none)
    was = None if first else torch.where(e[lay.dial_row] >= 0, old.dial_no[e[lay.dial_row].clamp(min=0)], -1)
    st.shake = take(None if first else st.shake, torch.full_like(lay.dial_row, -1) if first else was, none[None].expand(1, m.c.dial))
    place = take(None if first else st.place, e, torch.full((1,), -1, device=dev))
    if not first:
        place = torch.where(place >= 0, place - old.piece_off[lay.eff_body] + lay.piece_off[lay.eff_body], place)
        st.last = torch.where(st.last >= 0, st.last - old.eff_off + lay.eff_off, st.last)
    st.place = place
    size = torch.where(lay.has_table, (lay.eff_count - lay.n_moves) * lay.piece_count, 0)
    owner = torch.repeat_interleave(torch.arange(st.n, device=dev), size)
    st.table = take(None if first else st.table, follow(owner, lay.table_off, None if first else old.table_off), none)


def trim():
    """Gives memory that lies idle between two windows back to the machine, which all workers share."""
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass


def breadth(x):
    """In how many directions these vectors really differ."""
    if len(x) < 3:
        return 0.0
    v = torch.linalg.eigvalsh(torch.cov(x.float().t())).clamp(min=0)
    return float(v.sum() ** 2 / v.square().sum().clamp(min=1e-12))


class Life:
    def __init__(self, c: Size, device: str, folder: str, seed: int = 0, link=None, say=print, worlds: str = ""):
        self.c, self.device, self.folder, self.say, self.link, self.seed = c, device, folder, say, link or Alone(), seed
        os.makedirs(folder, exist_ok=True)
        use_half(c.half, device)
        torch.manual_seed(seed)                                                                      # all workers are born with the same weights
        self.m, self.old = Mind(c).to(device), Mind(c).to(device).requires_grad_(False)
        self.gen, self.rng = torch.Generator(device).manual_seed(seed * 1000 + self.link.rank + 1), np.random.default_rng([seed, self.link.rank])
        self.rule, self.skills = Rule(self.m, c, self.link), Skills(c)
        self.sides, self.own = [Side(self.m, c.seats, device), Side(self.old, c.elders, device)], Alone()
        self.selves = [self.portrait()]
        self.old.load_state_dict(self.selves[0])
        self.parties, self.queue = [], collections.deque()
        self.moments = self.windows = self.visits = 0
        self.past, self.been, self.strange, self.firsts, self.changed, self.news = {}, collections.Counter(), {}, {}, [], self.nothing()
        self.pulse, self.beat = collections.defaultdict(float), 0
        self.worlds = [w for w in json.load(open(worlds or FILE)) if w["pieces"] <= c.pieces_most and w["n"] <= c.buttons_most and w["k"] <= c.dials_most and w["players"] <= c.crowd and w["ms"] < c.load / 8 and w["mb"] < c.memory / 8]
        have = streams.there(os.path.join(folder, "cache"))
        self.worlds = [w for w in self.worlds if not w["id"].startswith("Stream/") or w["id"].split("/")[1] in have]
        fams, r = sorted({w["family"] for w in self.worlds}), self.link.rank                         # every engine lives in every second worker: it needs room for itself, whoever uses it
        self.worlds = [w for w in self.worlds if self.link.ranks == 1 or (fams.index(w["family"]) + r) % 2 == 0]
        self.by, self.known = collections.defaultdict(list), {w["id"] for w in self.worlds}
        for w in self.worlds:
            self.by[w["family"]].append(w)
        self.kin = collections.defaultdict(lambda: len(fams), {f: i for i, f in enumerate(fams)})     # a body may still live in a world that is no longer on the list of this worker
        self.openers, self.eyes = ThreadPoolExecutor(1), ThreadPoolExecutor(c.eyes)

    @staticmethod
    def nothing():
        """What a worker has to tell the others about its worlds."""
        return dict(been=collections.Counter(), past={}, strange={}, firsts=[], moments=0, visits=0)

    def portrait(self):
        """The present self as it will be met again later; half as fine as the original."""
        return {k: v.detach().to("cpu", torch.bfloat16 if v.is_floating_point() else v.dtype, copy=True) for k, v in self.m.state_dict().items()}

    # ------------------------------------------------------------ who enters which world
    def plan(self):
        """The next world: every family equally often, never one of those just chosen, places nobody has been to first. One in four goes where something strange and strong has happened. None if what was drawn finds no room in the time and
        memory that are left; the worlds that wait open at the door take their share of both."""
        rng, c = self.rng, self.c
        time, memory = (c_ - sum(getattr(p, k) for p in self.parties) - sum(q[k] for q in self.queue) for c_, k in ((c.load, "ms"), (c.memory, "mb")))
        late = {q["family"] for q in self.queue}
        been = self.been + self.news["been"]
        ids = sorted(i for i in self.strange if i in self.known)
        if ids and rng.random() < 0.25:
            w = np.array([self.strange[i] for i in ids]) + 1e-6
            there = ids[rng.choice(len(ids), p=w / w.sum())]
            world = next(x for x in self.worlds if x["id"] == there)
        else:
            fams = [f for f in sorted(self.by) if f not in late] or sorted(self.by)
            here = self.by[fams[rng.integers(len(fams))]]
            new = min(been[x["id"]] for x in here)
            here = [x for x in here if been[x["id"]] == new] if rng.random() < 0.7 else here
            world = here[rng.integers(len(here))]
        envs = max(1, round(c.party / world["players"])) if world["players"] > 1 else int(rng.integers(max(1, c.party // 2), c.party + 1))
        envs = min(envs, int(min(c.load / 8, time) / max(1e-3, world["ms"])), int(min(c.memory / 8, memory) / max(1e-3, world["mb"])))
        if envs < 1:
            return None
        self.news["been"][world["id"]] += envs * world["players"]
        return dict(id=world["id"], family=world["family"], seed=int(rng.integers(1 << 40)), envs=envs, rows=envs * world["players"], ms=world["ms"] * envs, mb=world["mb"] * envs, players=world["players"], past=self.past.get(world["id"]),
                    apart="lost" in world, cap=min(1 << 20, 1024 << int(rng.geometric(0.5) - 1)))

    def order(self, q):
        q["party"] = self.openers.submit(Party, q["id"], q["seed"], q["envs"], os.path.join(self.folder, "cache"), q["past"], q["apart"])
        return q

    def reseat(self):
        """At the border between two windows: who learns nothing more leaves, and the next ones come in."""
        c = self.c
        moved = self.sides[0].lay is None
        for p in [p for p in self.parties if self.done(p)]:
            self.leave(p)
            moved = True
        while True:
            for _ in range(50):
                if len(self.queue) < c.ahead and (q := self.plan()):
                    self.queue.append(self.order(q))
            room, elders = self.sides[0].free(), self.sides[1].free()
            q = next((q for q in self.queue if q["rows"] <= len(room) + (min(len(elders), q["envs"] * (q["players"] // 2)) if q["players"] > 1 else 0)), None)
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
        p.family, p.ms, p.mb, p.cap, p.age, p.players = q["family"], q["ms"], q["mb"], q["cap"], 0, q["players"]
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
        self.news["visits"] += int((~p.old).sum())

    def done(self, p):
        """Leave when learning stops: the world is foreseen no better than long before, and utility rises no more."""
        if p.age < self.c.stay:
            return False
        return p.age >= p.cap or not p.learning

    def leave(self, p):
        self.news["past"][p.id] = [float(x) for x in np.maximum(np.median(p.most, 0), 1e-6)]
        for r in range(p.rows):
            side = self.sides[int(p.old[r])]
            side.body[p.seat[r]], side.fresh[p.seat[r]] = None, True
        self.parties.remove(p)
        p.close()

    # ------------------------------------------------------------ one moment
    def gather(self, k):
        """What all worlds show to the bodies of one side."""
        side, dev = self.sides[k], self.device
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

    def hear(self, side, link):
        """What everybody wrote at the last moment goes into the field. The gradient follows what the own bodies wrote."""
        if side.said is not None:
            whole = link.collect()
            side.field, side.said = side.m.stir(side.field, whole if whole is side.said else whole + (side.said - side.said.detach())), None

    def step(self, tape):
        did = []
        for k, (side, link) in enumerate(zip(self.sides, (self.link, self.own))):
            if k and all(b is None for b in side.body):
                did.append(None)
                continue
            see, world = self.gather(k)
            with torch.set_grad_enabled(k == 0 and tape is not None):
                self.hear(side, link)
                side.said, local, rows, bins = moment(side.m, side.st, side.lay, side.field, see, world, tape if k == 0 else None, self.gen)
            link.post(side.said)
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
        self.news["moments"] += sum(int((~p.old).sum()) for p in self.parties)
        for k, v in self.sides[0].st.pulse.items():
            self.pulse[k] = max(self.pulse[k], float(v)) if k == "deepest" else self.pulse[k] + float(v)
        self.beat += 1

    # ------------------------------------------------------------ one window
    def window(self, orders=None):
        """Some moments, one step of the gradient rule, and what the workers have to tell each other. `orders`, given by the first worker, reach all of them; returns the ones that hold."""
        c, live = self.c, self.sides[0]
        self.reseat()
        for side in self.sides:
            side.m.ready()
            with torch.set_grad_enabled(side is live):
                side.st.total = side.m.bind_all(side.st.col, side.lay)
        tape = Tape()
        for _ in range(c.window):
            self.step(tape)
        night, gift, note = None, None, {}
        if self.windows % 2:
            kin = torch.tensor([-1 if b is None else self.kin[b[0].family] for b in live.body], device=self.device)
            night, gift, note = dream(self.m, live.st, live.lay, live.field.detach(), kin, self.rule, self.gen)
        born = self.rule(self.m, live.st, live.lay, tape, night, self.gen)
        for side, link in zip(self.sides, (self.link, self.own)):
            side.st.let_go()
            with torch.no_grad():
                side.m.ready()
                self.hear(side, link)
        if gift is not None and len(gift[0]):                                                        # what a dream found is tried in the real world at once
            live.st.wish_code[gift[0]], live.st.wish[gift[0]] = gift[1], True
        self.look_back(tape, note, born)
        told = self.link.tell(dict(self.news, skills=self.skills.notes(tape, born), orders=orders))
        self.changed = self.skills.settle(self.m, [x["skills"] for x in told], self.rule.opt)
        self.remember(told)
        self.windows += 1
        if self.windows % 4 == 0:
            trim()
        if self.windows % c.portrait == 0:
            self.selves.append(self.portrait())
            if len(self.selves) > SELVES:                                                            # the first and the latest stay
                self.selves.pop(int(np.random.default_rng([self.seed, self.windows]).integers(1, SELVES - 1)))
        if self.windows % 16 == 0:
            self.old.load_state_dict(self.selves[self.rng.integers(len(self.selves))])
            side = self.sides[1]
            side.st.quiver = torch.where(self.old.level[side.st.quiver.clamp(min=0)] > 0, side.st.quiver, -1)
        return told[0]["orders"]

    def remember(self, told):
        for x in told:
            self.been.update(x["been"])
            self.past.update(x["past"])
            self.moments, self.visits = self.moments + x["moments"], self.visits + x["visits"]
            for i, v in x["strange"].items():
                self.strange[i] = max(v, self.strange.get(i, 0.0))
            for i in x["firsts"]:
                self.firsts.setdefault(i, self.moments)
        self.strange = dict(sorted(((k, v * 0.997) for k, v in self.strange.items()), key=lambda x: (-x[1], x[0]))[:40])
        self.news = self.nothing()

    def look_back(self, tape, note, born):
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
                self.news["strange"][p.id] = max(float(surprise[s].max()), self.news["strange"].get(p.id, 0.0))
            else:
                p.learning = True
            if (p.fast > 0).any() and p.id not in self.firsts:
                self.news["firsts"].append(p.id)
        if born is not None:
            note = dict(note, tries=len(born["says"]), enough=float((born["says"] > 0.1).sum()), says=float(born["says"].sum()))
        for k, v in dict(note, ends=sum(len(e["who"]) for e in tape.ends), courses=sum(len(e["who"]) for e in tape.closed), goals=sum(len(x[3]) for x in tape.tried), reached=sum(float(x[3].sum()) for x in tape.tried)).items():
            self.pulse["w_" + k] += v

    def report(self, seconds):
        """Signs of life, to notice an engine that has gone dead. Asked of all workers at the same window; the first one gets the line."""
        body = [b for b in self.sides[0].body if b is not None]
        st, here = self.sides[0].st, [k for k, b in enumerate(self.sides[0].body) if b is not None]
        lib = self.m.library.detach()[self.m.level > 0]
        self.pulse.update({"d_" + k: self.beat * breadth(x) for k, x in dict(core=st.f[here], code=st.codes.kept[(st.presses > 0) & (self.sides[0].lay.eff_kind == BUTTON)], plastic=st.py[here], goal=st.phi[here], field=self.sides[0].field, moves=lib).items()})
        mine = dict(self.pulse, n=self.beat, bodies=len(body), parties=len(self.parties), fams={p.family for p in self.parties}, own=sum(bool(b[0].wants[b[1]]) for b in body), elders=sum(b is not None for b in self.sides[1].body), skipped=self.rule.skipped)
        self.pulse.clear()
        self.beat, told = 0, self.link.tell(mine)
        n, many = max(1, told[0]["n"]), len(told)
        g = lambda k: sum(x.get(k, 0.0) for x in told) / n / many                                    # noqa: E731
        q = lambda k: sum(x.get("w_" + k, 0.0) for x in told) / n * self.c.window                    # noqa: E731
        s = lambda k: sum(x[k] for x in told)                                                        # noqa: E731
        return (f"window {self.windows} | visits {self.visits} in {len(self.been)} worlds, something won in {len(self.firsts)} | {s('bodies')} bodies, {s('parties')} parties, {len(set().union(*(x['fams'] for x in told)))} families | {self.moments / 1e6:.2f} M moments,"
                f" {s('bodies') * n / max(seconds, 1e-9):.0f} a second | foresight {g('wrong'):.3f} | breadth of cores {g('d_core'):.1f} codes {g('d_code'):.1f} plastic {g('d_plastic'):.1f} goals {g('d_goal'):.1f} field {g('d_field'):.1f} moves {g('d_moves'):.1f} | field ears {g('ears'):.3f} open {g('ears_wide'):.3f} mouths {g('mouths'):.1f} news {g('news'):.3f} | law {g('law'):.3f} | thought {g('steps'):.2f} steps, turned"
                f" {g('turned'):.2f}, price {float(self.m.price):.3f} by {float(self.m.soft):.3f}, trust {float(torch.nn.functional.softplus(self.m.trust)):.2f} | a change tells {self.rule.tells[0]:.2f} of {self.rule.tells[1]:.2f} about its button | own goals {s('own')} bodies, {q('goals'):.0f} ended {q('reached'):.0f} reached | dreams {q('dreams'):.0f} | moves {int((self.m.level > 0).sum())} (level {int(self.m.level.max())}, {self.skills.births} born), on {g('on'):.2f},"
                f" ended {q('ends'):.0f}, deepest {max(x.get('deepest', 0.0) for x in told):.0f}, courses {q('courses'):.0f}, a code says {q('says') / max(1e-9, q('tries')):.2f}, enough in {q('enough') / max(1e-9, q('tries')):.2f}, joined {self.skills.joined} | elders {s('elders')}, selves {len(self.selves)} | pull {self.rule.pull:.2f} skipped {self.rule.skipped}")

    def close(self):
        for p in self.parties:
            p.close()
        for q in self.queue:
            try:
                q["party"].result().close()
            except Exception:                                                                        # noqa: BLE001
                pass
        self.openers.shutdown(), self.eyes.shutdown()
