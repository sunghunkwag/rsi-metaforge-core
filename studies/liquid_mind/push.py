"""One slow mind, pushed by several processes in one and the same update: each lives a part of the stretches through once more, their gradients are added, and every process moves its slice of the weights.

The weights, their gradients and what the optimizer remembers are plain rows of numbers in memory that all processes share. The optimizer is AdamW, written out, and it never changes.
"""
from __future__ import annotations

import contextlib
import ctypes
import os
import shutil
import signal
import sys
import traceback
from collections import deque

import numpy as np
import torch
import torch.multiprocessing as mp

from .crew import tidy
from .learn import Learner
from .mind import Mind

BETAS, EPS, DECAY, LIMIT = (.9, .98), 1e-8, 1e-3, 3.
SOON = 50                                                                                      # the mean of the weights is taken over the last fiftieth of all updates
# What a visit teaches is written in what the slow weights show and say, and a visit sees about a hundred updates. So these must hardly change while it lasts, above all the eye, or it means nothing by the end of it.
PACES = {"lead": 1., "deed_": 1., "paid_": 1., "sheet_": 1., "kind_": 1., "eye.": .1, "stir.": .1, "encoders.": .1, "": .3}


def plan_of(mind: Mind) -> tuple:
    """Where every weight and every running number lies in the row: name -> (place, shape)."""
    weights, buffers, n, k = {}, {}, 0, 0
    for name, p in mind.named_parameters():
        weights[name] = (n, tuple(p.shape))
        n += p.numel()
    for name, b in mind.named_buffers():
        if name in mind.state_dict() and b.is_floating_point():
            buffers[name] = (k, tuple(b.shape))
            k += b.numel()
    return weights, buffers, n, k


def cut(row: torch.Tensor, place: tuple) -> torch.Tensor:
    return row[place[0]:place[0] + int(np.prod(place[1], dtype=int))].view(place[1])


class Together:
    """What a process needs to know of the others while it computes: their share of a mean."""

    def __init__(self, rank: int, room: dict, barrier):
        self.rank, self.room, self.barrier, self.heard, self.place = rank, room, barrier, [], 0

    def anew(self, same: bool = False):
        """A new update begins, or the same one once more: then the others have gone on by now, and what they had to say has been heard already."""
        self.heard, self.place = self.heard if same else [], 0

    def mean(self, x: torch.Tensor) -> torch.Tensor:
        """The mean over all processes; the gradient flows through one's own part and is averaged with the others' later."""
        if self.place == len(self.heard):
            box = self.room["talk"]
            flat = x.detach().reshape(-1).to("cpu", torch.float32)
            box[self.rank, :len(flat)] = flat
            self.barrier.wait()
            self.heard.append(box[:, :len(flat)].mean(0).view(x.shape).to(x.device))
            self.barrier.wait()
        self.place += 1
        return self.heard[self.place - 1] + (x - x.detach())


class Melted:
    """The same moment with its many small steps melted into few by a C++ compiler, if this machine has one that works. On a processor most of the time went by between the steps, not in them. What it says is the
    same, and so is the gradient, but for the last digits. A moment in which hardly anybody does anything goes the plain way, or everything would be melted once more for so few."""

    def __init__(self, beat):
        with contextlib.suppress(ImportError, AttributeError):                                 # that two sizes happen to be the same means nothing: whoever takes it for a rule melts everything anew when they differ
            import torch.fx.experimental._config as config
            config.use_duck_shape = False
        self.beat, self.quick = beat, torch.compile(beat, dynamic=True) if shutil.which(os.environ.get("CXX", "g++")) else None

    def __call__(self, s, codes, now):
        return (self.quick if self.quick is not None and min(len(now["rows"]), len(now["dt"])) > 1 else self.beat)(s, codes, now)


def pusher(rank: int, hands: int, orders, answers, room: dict, barrier, seed: int, rate: float, device: str, threads: int, nice: int):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(1, signal.SIGKILL, 0, 0, 0)                                    # it ends with the mind, however that ends
    os.nice(nice)
    torch.set_num_threads(threads)
    torch.manual_seed(seed * 1000 + rank)
    mind = Mind()
    weights, buffers, n, _ = plan_of(mind)
    here = device == "cpu"
    if not here:
        torch.cuda.set_device(device)
    if not here:
        mind.to(device)
    else:
        mind.beat = Melted(mind.beat)
    for name, p in mind.named_parameters():
        if here:
            p.data = cut(room["weight"], weights[name])
            p.grad = cut(room["grad"][rank], weights[name])
    own = {k: b for k, b in mind.named_buffers() if k in buffers}
    together = Together(rank, room, barrier)
    learner = Learner(mind, seed=seed * 1000 + rank, together=together)
    a, z = n * rank // hands, n * (rank + 1) // hands
    heavy, pace, owner = torch.zeros(n), torch.ones(n), torch.zeros(n, dtype=torch.long)
    for i, (name, (at, shape)) in enumerate(weights.items()):
        much = slice(at, at + int(np.prod(shape, dtype=int)))
        heavy[much], pace[much], owner[much] = float(len(shape) > 1) * DECAY, next(p for k, p in PACES.items() if name.startswith(k)), i
    heavy, pace, owner = heavy[a:z], pace[a:z], owner[a:z]

    def fetch():
        with torch.no_grad():
            if not here:
                for name, p in mind.named_parameters():
                    p.copy_(cut(room["weight"], weights[name]))
            for k, b in own.items():
                b.copy_(cut(room["buffer"], buffers[k]))

    def push(batch, glimpses, now, taught=None, looks=()) -> dict:
        def pushes(same: bool = False) -> dict:
            if here:
                room["grad"][rank].zero_()
            else:
                mind.zero_grad(set_to_none=True)
            together.anew(same)
            return learner.gradient(batch, glimpses, now, taught, looks)
        dice, chance = learner.dice.bit_generator.state, torch.get_rng_state()
        try:
            sign = pushes()
        except Exception as wrong:                                                             # noqa: BLE001 if it was not the compiler's fault, the plain way will say so
            if getattr(mind.beat, "quick", None) is None:
                raise
            print("learning goes the plain way:", str(wrong)[:300], flush=True)
            mind.beat.quick, learner.dice.bit_generator.state = None, dice
            torch.set_rng_state(chance)
            fetch()
            sign = pushes(True)
        with torch.no_grad():
            if not here:
                for name, p in mind.named_parameters():
                    cut(room["grad"][rank], weights[name]).copy_(p.grad if p.grad is not None else torch.zeros_like(p))
            for k, b in own.items():
                cut(room["buffers"][rank], buffers[k]).copy_(b)
            barrier.wait()
            g, m, v, w = room["grad"][:, a:z].mean(0), room["first"][a:z], room["second"][a:z], room["weight"][a:z]
            step = int(room["steps"]) + 1
            room["norm"][rank] = 0
            room["norm"][rank, 0].index_add_(0, owner, g.double().square())
            room["norm"][rank, 1].index_add_(0, owner, v.double() / (1 - BETAS[1] ** step))
            barrier.wait()
            size, usual = room["norm"].sum(0).sqrt()
            norm = float(size.square().sum().sqrt())
            calm = np.isfinite(norm) and (step < 100 or norm < 100 * float(usual.square().sum().sqrt())) and bool(room["buffers"].isfinite().all())    # what is usual is not to be learned from what is quite out of the ordinary
            if np.isfinite(norm):
                lr = rate * min(1., step / 100)
                # no weight is pushed much harder than it usually is; what was never pushed takes the push as it comes
                hold = torch.where((usual > 0) & (size > LIMIT * usual), LIMIT * usual / size, 1.)
                g.mul_(hold.float()[owner])
                m.lerp_(g, 1 - BETAS[0])
                v.lerp_(g.square_(), 1 - BETAS[1])
                w.addcmul_(w, heavy, value=-lr)
                w.addcdiv_(m * pace, (v / (1 - BETAS[1] ** step)).sqrt_().add_(EPS), value=-lr / (1 - BETAS[0] ** step))
                room["mean"][a:z].lerp_(w, min(1., SOON / step))
            barrier.wait()
            if rank == 0:
                room["steps"] += int(np.isfinite(norm))
                if calm:
                    room["buffer"].copy_(room["buffers"].mean(0))
            barrier.wait()
            fetch()
        if int(room["steps"]) % 8 == 0:
            tidy()
        if not np.isfinite(norm) and (bad := [k for k, x in weights.items() if not cut(room["grad"][rank], x).isfinite().all()]):
            print(f"an update was thrown away: what is asked of {len(bad)} weights is no number, {bad[0]} the first of them", flush=True)
        if rank == 0 and np.isfinite(norm) and not calm:
            print(f"an update asks for {norm:.3g}, which is quite out of the ordinary", flush=True)
        sign.update(push=norm, held=float((hold < 1).float().mean()), lost=0.) if np.isfinite(norm) else sign.update(lost=1.)
        return sign
    while True:
        what, *rest = orders.get()
        try:
            if what == "push":
                answers.put((rank, push(*rest)))
            elif what == "fetch":
                fetch()
                answers.put((rank, None))
            elif what == "keep":
                answers.put((rank, {"dice": learner.dice.bit_generator.state, "torch": torch.get_rng_state(), "cuda": None if here else torch.cuda.get_rng_state(device), "asks": learner.asks.cpu().numpy()}))
            elif what == "take":
                learner.dice.bit_generator.state = rest[0]["dice"]
                if "asks" in rest[0]:
                    learner.asks[:, :rest[0]["asks"].shape[1]] = torch.from_numpy(rest[0]["asks"]).to(learner.device)
                torch.set_rng_state(rest[0]["torch"])
                if not here:                                                                   # a GPU has chances of its own
                    if rest[0].get("cuda") is None:
                        torch.cuda.manual_seed(int(torch.randint(2 ** 31, ())))
                    else:
                        torch.cuda.set_rng_state(rest[0]["cuda"], device)
                fetch()
                answers.put((rank, None))
            else:
                return
        except Exception:                                                                      # noqa: BLE001 - told to the mind, which stops
            answers.put((rank, traceback.format_exc()))
            barrier.abort()
            return


class Pushers:
    def __init__(self, mind: Mind, seed: int = 0, hands: int = 4, rate: float = 1e-3, devices: list | None = None, threads: int = 1, nice: int = 10):
        devices = devices or ["cpu"] * hands
        self.hands, self.open, self.per = len(devices), 0, [deque() for _ in devices]           # open: updates that are not made yet; per: what every process has said of those that are
        self.weights, self.buffers, n, k = plan_of(mind)
        self.room = {"weight": torch.zeros(n), "mean": torch.zeros(n), "first": torch.zeros(n), "second": torch.zeros(n), "grad": torch.zeros(self.hands, n), "buffer": torch.zeros(k), "buffers": torch.zeros(self.hands, k),
                     "norm": torch.zeros(self.hands, 2, len(self.weights), dtype=torch.float64), "steps": torch.zeros((), dtype=torch.int64), "talk": torch.zeros(self.hands, 1 << 16)}
        for v in self.room.values():
            v.share_memory_()
        self.give(mind)
        context = mp.get_context("spawn")
        self.orders, self.answers, barrier = [context.Queue() for _ in devices], context.Queue(), context.Barrier(self.hands)
        for q in self.orders:
            q.cancel_join_thread()                                                             # if the mind has to stop, it does not wait for letters nobody will read
        self.jobs = [context.Process(target=pusher, args=(r, self.hands, self.orders[r], self.answers, self.room, barrier, seed, rate, d, threads, nice), daemon=True) for r, d in enumerate(devices)]
        for j in self.jobs:
            j.start()
        self._all("fetch")

    def _hear(self, meanwhile=None) -> tuple:
        """meanwhile: what there is to do again and again as long as nothing comes."""
        while True:
            try:
                rank, x = self.answers.get(timeout=.1 if meanwhile else 5)
            except Exception:                                                                  # noqa: BLE001 - nothing came
                if not all(j.is_alive() for j in self.jobs):
                    raise RuntimeError("a pusher died") from None
                if meanwhile:
                    meanwhile()
                continue
            if isinstance(x, str):
                raise RuntimeError(x)
            return rank, x

    def _all(self, what: str, each: list | None = None) -> list:
        for r, q in enumerate(self.orders):
            q.put((what, *([each[r]] if each else [])))
        return [x for _, x in sorted((self._hear() for _ in self.orders), key=lambda y: y[0])]

    # -- what the mind does with them
    def submit(self, parts: list):
        """One update: a part of the stretches for every process."""
        for q, part in zip(self.orders, parts):
            q.put(("push", *part))
        self.open += 1

    def collect(self, meanwhile=None, late: int = 0) -> list:
        """Waits until no more than so many updates are still to be made; the vital signs of those that are."""
        out = []
        while True:
            while all(self.per):
                same = [q.popleft() for q in self.per]
                out.append({k: np.mean([s[k] for s in same if k in s], 0).tolist() for k in {k: 0 for s in same for k in s}})
                self.open -= 1
            if self.open <= late and self.answers.empty():
                return out
            rank, x = self._hear(meanwhile)
            self.per[rank].append(x)

    @property
    def steps(self) -> int:
        return int(self.room["steps"])

    @torch.no_grad()
    def give(self, mind: Mind):
        for k, p in mind.named_parameters():
            for row in ("weight", "mean"):
                cut(self.room[row], self.weights[k]).copy_(p)
        for k, b in mind.named_buffers():
            if k in self.buffers:
                cut(self.room["buffer"], self.buffers[k]).copy_(b)

    @torch.no_grad()
    def take(self, mind: Mind):
        """The newest weights for the mind that lives."""
        for k, p in mind.named_parameters():
            p.copy_(cut(self.room["weight"], self.weights[k]))
        for k, b in mind.named_buffers():
            if k in self.buffers:
                b.copy_(cut(self.room["buffer"], self.buffers[k]))

    def keep(self) -> dict:
        """By name, so that a mind whose program has grown can go on with what it has."""
        row = {k: {n: cut(self.room[k], place).numpy().copy() for n, place in self.weights.items()} for k in ("weight", "mean", "first", "second")}
        return {**row, "buffer": {n: cut(self.room["buffer"], place).numpy().copy() for n, place in self.buffers.items()}, "steps": self.steps, "each": self._all("keep")}

    @torch.no_grad()
    def take_up(self, kept: dict) -> list:
        """What has the same name goes over; where a weight has grown, the part it had. Gives back the names of what is new."""
        new = []
        for row, places in (("weight", self.weights), ("mean", self.weights), ("first", self.weights), ("second", self.weights), ("buffer", self.buffers)):
            for name, place in places.items():
                old, to = kept.get(row, kept["weight"]).get(name), cut(self.room[row], place)  # there was a time when no mean was kept
                if old is None or old.ndim != to.ndim:
                    new.append(name) if row == "weight" else None
                    continue
                if old.shape != tuple(to.shape):
                    new.append(name) if row == "weight" else None
                part = tuple(slice(0, min(x, y)) for x, y in zip(old.shape, to.shape))
                to[part] = torch.from_numpy(old[part])
        self.room["steps"].fill_(kept["steps"])
        each = kept["each"]
        self._all("take", [each[r % len(each)] for r in range(self.hands)])
        return new

    def end(self):
        for q in self.orders:
            q.put(("end",))
        for j in self.jobs:
            j.join(5)
            if j.is_alive():
                j.kill()
