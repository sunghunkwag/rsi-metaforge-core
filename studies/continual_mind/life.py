"""One continuing mind that lives in two workers at once.

Both begin from the same checkpoint and live through different streams. Every few moments they exchange a compact message; from time to time the shared core learns to foresee what both of them
foresee, goes back to them, and they live on with their own memories and in the middle of whatever they were doing. The workers can sit in two processes (one core each) or take turns in one
(one GPU); the outcome is the same, because they only meet at fixed moments.
"""
from __future__ import annotations

import copy
import json
import os
import pickle
import time
import zlib
from collections import Counter, defaultdict
from dataclasses import replace

import numpy as np
import torch

from .config import Config
from .fields import BODIES, FIELDS, Streams
from .learn import study
from .mind import Codec, Mind, Slow, collate
from .teach import lesson, merge_lessons, weigh_changes
from .worker import Worker, carry


class Desk:
    """A worker with the streams it lives in and the list of fields it passes through."""

    def __init__(self, cfg: Config, name: str, seed: int, road: list, stay: int):
        torch.manual_seed(cfg.seed)                              # both workers begin from the same mind
        mind = Mind(cfg).to(cfg.device)
        self.worker = Worker(cfg, name, mind, Slow(mind), Codec(cfg).to(cfg.device), seed)
        self.cfg, self.seed, self.road, self.stay = cfg, seed, road, stay
        self.visit, self.streams, self.event, self.lent = -1, None, None, 0

    def live(self, n: int) -> dict:
        """The online loop: the world answers, the worker takes it in and moves, and learns in between."""
        w, finished = self.worker, []
        for _ in range(n):
            visit = w.now // self.stay
            if visit != self.visit:                              # the stream changes under it; nobody tells it more than that its wires are other ones
                self.visit = visit
                self.streams = Streams(self.road[visit % len(self.road)], self.cfg.streams, self.seed * 7907 + visit)
                w.body = None
                self.event = self.streams.step([0] * self.cfg.streams)
            moves = w.step(self.streams.body, self.event)
            self.event = self.streams.step(moves)
            if self.streams.done:
                finished += [(self.streams.name, *x) for x in self.streams.done]
                self.streams.done = []
            if w.ready_to_learn():
                w.learn()
        did, w.did = dict(w.did), Counter()
        return {"now": w.now, "updates": w.updates, "field": self.streams.name, "log": dict(w.log), "did": did, "finished": finished, "patterns": len(w.patterns), "fragments": len(w.episodes.kept),
                "drift": w.patterns.drift}

    def say(self) -> dict:
        """A message, the state of the common language, and a few real observations to have in common."""
        w = self.worker
        new = min(self.cfg.lent, w.episodes.made - self.lent, len(w.episodes.kept))
        self.lent = w.episodes.made
        return {"message": w.say(), "codec": w.codec.state_dict(), "fragments": [replace(f) for f in w.episodes.kept[len(w.episodes.kept) - new:]]}

    def hear(self, message, codec: dict, fragments: list):
        w = self.worker
        w.codec.load_state_dict(codec)
        for f in fragments:
            w.meet(BODIES[f.socket])
            w.common.append(f)
        if message is not None:
            w.hear(message)

    def weights(self) -> dict:
        w = self.worker
        plain = lambda m: {k: v.cpu() for k, v in m.state_dict().items()}                # noqa: E731
        return {"mind": plain(w.mind), "slow": plain(w.slow), "codec": plain(w.codec), "matters": w.matters(), "bodies": list(w.mind.bodies), "updates": w.updates}

    def lend(self, n: int):
        return self.worker.lend(n)

    def teach(self, batches: list) -> list:
        return self.worker.teach(batches)

    def wake(self, weights: dict, refresh: int):
        self.worker.wake(weights, refresh)

    def turn(self, road: list):
        """Other fields from the next change on; the place in the list is kept."""
        self.road = road

    def keep(self) -> bytes:
        rest = {k: getattr(self, k) for k in ("visit", "streams", "event", "lent", "road", "stay", "seed")}
        return zlib.compress(pickle.dumps({"worker": self.worker.keep(), **rest}, 5), 1)

    def take_up(self, kept: bytes):
        x = pickle.loads(zlib.decompress(kept))
        self.worker.take_up(x.pop("worker"))
        self.__dict__.update(x)


def _sit(pipe, args, threads):
    torch.set_num_threads(threads)
    desk = Desk(*args)
    while True:
        try:
            what, given = pickle.loads(pipe.recv_bytes())
        except EOFError:                                         # the other side is gone
            return
        if what == "leave":
            return
        try:
            out = (True, getattr(desk, what)(*given))
        except Exception:                                        # noqa: BLE001  (told to the other side, which stops)
            import traceback
            out = (False, traceback.format_exc())
        try:
            pipe.send_bytes(pickle.dumps(out, 5))
        except BrokenPipeError:
            return


class Seat:
    """Where a desk stands: in this process, or in one of its own. `ask` begins something, `answer` waits for it."""

    def __init__(self, apart: bool, *args):
        self.desk = self.pipe = None
        if apart:
            import multiprocessing
            ctx = multiprocessing.get_context("spawn")
            self.pipe, there = ctx.Pipe()
            self.process = ctx.Process(target=_sit, args=(there, args, 1), daemon=True)
            self.process.start()
        else:
            self.desk = Desk(*args)

    def ask(self, what: str, *given):
        if self.desk is not None:
            self.out = (True, getattr(self.desk, what)(*given))
        else:
            self.pipe.send_bytes(pickle.dumps((what, given), 5))
        return self

    def answer(self):
        ok, out = self.out if self.desk is not None else pickle.loads(self.pipe.recv_bytes())
        if not ok:
            raise RuntimeError("a worker could not go on:\n" + out)
        return out

    def leave(self):
        if self.pipe is not None and self.process.is_alive():
            self.pipe.send_bytes(pickle.dumps(("leave", ()), 5))
            self.process.join(10)


class Life:
    def __init__(self, cfg: Config, roads: dict, stay: int, apart: bool):
        self.cfg = cfg
        self.seats = {name: Seat(apart, cfg, name, cfg.seed * 100 + i + 1, road, stay) for i, (name, road) in enumerate(roads.items())}
        torch.manual_seed(cfg.seed)
        self.mind = Mind(cfg).to(cfg.device)                     # the one persistent shared core
        self.slow, self.codec = Slow(self.mind), Codec(cfg).to(cfg.device)
        self.optimizer = torch.optim.Adam(self.mind.parameters(), lr=cfg.lr, betas=(0.9, 0.99), eps=1e-6)
        self.rng, self.gen = np.random.default_rng(cfg.seed + 17), torch.Generator().manual_seed(cfg.seed + 17)
        self.now = self.sleeps = self.steps = 0
        self.care = defaultdict(lambda: 1.0)                     # how much weight what is already known gets, for every wiring
        self.naps = Counter()

    def both(self, what: str, *given) -> dict:
        for seat in self.seats.values():
            seat.ask(what, *given)
        return {name: seat.answer() for name, seat in self.seats.items()}

    # -- awake
    def live(self, n: int) -> dict:
        """Both live on for n moments, a message going each way every few of them."""
        out, talk = None, self.cfg.talk_every
        for _ in range(max(1, n // talk)):
            new = self.both("live", talk)
            out = new if out is None else {k: {**new[k], "did": Counter(out[k]["did"]) + Counter(new[k]["did"]), "finished": out[k]["finished"] + new[k]["finished"]} for k in new}
            self.now += talk
            self.talk()
            if self.now % self.cfg.nap_every == 0 and self.now % self.cfg.sleep_every:
                self.naps[self.nap()["start"]] += 1
        return out

    def talk(self):
        said = self.both("say")
        a, b = said.values()
        codec = {k: (v + b["codec"][k]) / 2 for k, v in a["codec"].items()}              # a small language, brought together every few updates, so that both always speak the same one
        fragments = a["fragments"] + b["fragments"]
        for seat, other in zip(self.seats.values(), (b, a)):
            seat.ask("hear", other["message"], codec, fragments)
        for seat in self.seats.values():
            seat.answer()

    # -- asleep
    def meet(self, sockets):
        for socket in sockets:
            if self.mind.meet(BODIES[socket]):
                self.optimizer.add_param_group({"params": list(self.mind.bodies[socket].parameters())})
                self.slow.meet(self.mind, socket)

    @torch.no_grad()
    def judge(self, batches: list, lessons: list | None = None) -> dict:
        """How far off the core is on real fragments, for every wiring, in terms of what could be observed."""
        found = defaultdict(list)
        for i, batch in enumerate(batches):
            told = lessons[i] if lessons else lesson(self.mind, self.slow, batch)
            for socket, rows in batch.groups:
                found[socket] += told["error"][rows].tolist()
        return {k: float(np.mean(v)) for k, v in found.items()}

    def load(self, mind: dict, slow: dict):
        self.mind.load_state_dict(mind), self.slow.load_state_dict(slow)

    def gather(self, probes: list) -> tuple:
        """Where to go on from: the changes of both weighed number by number, or either worker alone where that foresees real fragments out of both lives clearly better; no average is taken on
        trust. (The core as it was before is no candidate: a mind that has just begun to learn something often foresees worse for a while.) Afterwards the shared core is that one."""
        told = self.both("weights")
        for w in told.values():
            self.meet(w["bodies"])
        plain = lambda m: {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}                                      # noqa: E731
        mind, slow = plain(self.mind), plain(self.slow)
        matter = [w["matters"] for w in told.values()]
        starts = {**{name: ({**mind, **w["mind"]}, {**slow, **w["slow"]}) for name, w in told.items()},
                  "both": (weigh_changes(mind, [w["mind"] for w in told.values()], matter), weigh_changes(slow, [w["slow"] for w in told.values()], matter))}
        self.mind.few = self.cfg.sparse_ops if self.steps >= self.cfg.sparse_after else 0
        errors = {}
        for name, x in starts.items():
            self.load(*x)
            errors[name] = self.judge(probes)
        sockets = sorted(errors["both"])
        best = {k: min(e[k] for e in errors.values()) for k in sockets}
        rank = {name: max(e[k] / (best[k] + 1e-3) for k in sockets) for name, e in errors.items()}                              # nobody's field is given up for the other's
        start = min(rank, key=lambda name: rank[name] * (1.0 if name == "both" else 1.15))         # the sample is small
        self.load(*starts[start])
        self.codec.load_state_dict({k: sum(w["codec"][k] for w in told.values()) / len(told) for k in self.codec.state_dict()})
        self.steps = max(self.steps, *(w["updates"] for w in told.values()))
        return {"start": start, "rank": rank, "best": best, "errors": errors[start]}, matter

    def give_back(self, refresh: int):
        plain = lambda m: {k: v.detach().cpu() for k, v in m.state_dict().items()}                                              # noqa: E731
        self.both("wake", {"mind": plain(self.mind), "slow": plain(self.slow), "codec": plain(self.codec), "bodies": list(self.mind.bodies)}, refresh)

    def nap(self) -> dict:
        """The changes of both workers come together while they are still small. Nothing is trained."""
        lent = self.both("lend", self.cfg.batch)
        if not all(fragments for fragments, _ in lent.values()):
            return {"start": "too early"}
        probes = [collate([f for fragments, _ in lent.values() for f in fragments[i::2]], self.cfg.device)[0] for i in range(2)]
        found, _ = self.gather(probes)
        self.give_back(8)
        return found

    def sleep(self) -> dict:
        """Distil both workers and what was known before into the shared core, look after what got lost, and send it back."""
        c, began, rows, n = self.cfg, time.time(), self.cfg.batch // 2, self.cfg.sleep_steps + 2
        lent, batches = self.both("lend", n * rows), []
        for i in range(n):                                       # every batch: real fragments out of both lives
            picks = [(f, h) for fragments, hints in lent.values() for f, h in list(zip(fragments, hints))[i::n]]
            batches.append(([f for f, _ in picks], [h for _, h in picks]))
        self.meet({f.socket for fragments, _ in batches for f in fragments})
        on = [collate(f, c.device)[0] for f, _ in batches]
        for seat in self.seats.values():                         # both say what they foresee before anything is changed
            seat.ask("teach", batches)
        taught = [seat.answer() for seat in self.seats.values()]
        mine = [lesson(self.mind, self.slow, b) for b in on]
        lessons = [merge_lessons(carry(x, c.device), z) for *x, z in zip(*taught, mine)]
        probes, on, lessons = on[:2], on[2:], lessons[2:]
        found, matter = self.gather(probes)
        self.settle(matter)
        best, errors = found["best"], found["errors"]

        def rate(e):                                             # over all wirings, and the worst one once more
            ratios = [e[k] / (best[k] + 1e-3) for k in best]
            return float(np.mean(ratios)) + max(ratios)

        def night(pairs, kept):
            """Learns from these lessons. What may stay of the night is the mean of the ways it has taken, and only if that foresees what really happened better than what there was."""
            mean, count, third = None, 0, max(1, len(pairs) // 3)
            for i, (batch, pair) in enumerate(pairs):
                self.step(batch, pair, sums)
                now = [p.detach().clone() for p in self.mind.parameters()]
                mean, count = mean or [x.clone() for x in now], count + 1
                torch._foreach_lerp_(mean, now, 1 / count)
                if (i + 1) % third == 0:
                    self.put(mean)
                    errors = self.judge(probes)
                    if rate(errors) < kept[0]:
                        kept = (rate(errors), errors, copy.deepcopy(self.mind.state_dict()), copy.deepcopy(self.slow.state_dict()))
                    self.put(now)
            self.load(*kept[2:])
            return kept
        sums = Counter()
        kept = night(list(zip(on, lessons)), (rate(errors), errors, copy.deepcopy(self.mind.state_dict()), copy.deepcopy(self.slow.state_dict())))
        lost = [k for k in best if kept[1][k] > 1.1 * best[k] + 0.01]
        if lost:                                                 # what got worse is replayed in its own contexts, and what was known weighs more there from now on
            for k in lost:
                self.care[k] = min(3.0, self.care[k] * 1.5)
            again = [x for x in zip(on, lessons) if any(s in lost for s, _ in x[0].groups)]
            kept = night(again[: max(3, len(on) // 3)], kept)
        for k in best:
            if k not in lost:
                self.care[k] = max(1.0, self.care[k] / 1.2)
        self.sleeps += 1
        self.give_back(48)
        return {"start": found["start"], "rank": found["rank"], "best before": best, "at the start": found["errors"], "after": kept[1], "lost": lost, "care": dict(self.care), "loss": sums["loss"] / sums["steps"],
                "recalled": float(np.mean([float(x["recalled"].float().mean()) for p in lessons for x in p])), "seconds": time.time() - began}

    @torch.no_grad()
    def put(self, numbers: list):
        for p, x in zip(self.mind.parameters(), numbers):
            p.copy_(x)

    def settle(self, matter: list):
        """The optimizer of the shared core takes over how much every number has mattered to the workers, so that its steps have the right size from the first one on."""
        params = dict(self.mind.named_parameters())
        for name, p in params.items():
            found = [m[name].to(p.device) for m in matter if name in m]
            if found:
                state = self.optimizer.state[p]
                state["step"], state["exp_avg"], state["exp_avg_sq"] = torch.tensor(1000.0), torch.zeros_like(p), sum(found) / len(found)

    def step(self, batch, lessons: list, sums: Counter):
        care = np.mean([self.care[socket] for socket, _ in batch.groups])
        cfg = self.mind.cfg
        self.mind.cfg = copy.copy(cfg)
        self.mind.cfg.distill = cfg.distill * float(care)
        try:
            loss, report, _, _ = study(self.mind, self.slow, self.codec, batch, self.gen, True, lessons)
        finally:
            self.mind.cfg = cfg
        self.optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.mind.parameters(), cfg.clip)
        self.optimizer.step()
        self.slow.follow(self.mind, cfg.ema)
        sums["steps"] += 1
        sums["loss"] += float(loss.detach())

    # -- the whole learning state, to a file and back
    def keep(self, path: str):
        kept = {"cfg": self.cfg.save(), "seats": self.both("keep"), **{k: carry(getattr(self, k).state_dict(), "cpu") for k in ("mind", "slow", "codec", "optimizer")}, "bodies": list(self.mind.bodies),
                "rng": self.rng, "gen": self.gen.get_state(), "now": self.now, "sleeps": self.sleeps, "steps": self.steps, "care": dict(self.care), "naps": self.naps}
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path + ".new", "wb") as f:
            pickle.dump(kept, f, 5)
        os.replace(path + ".new", path)

    @classmethod
    def take_up(cls, path: str, apart: bool, device: str | None = None) -> "Life":
        """Only for files this program has written itself: they are read with pickle."""
        with open(path, "rb") as f:
            kept = pickle.load(f)
        cfg = Config(**kept["cfg"])
        if device:
            cfg.device = device
        life = cls(cfg, {name: [next(iter(FIELDS))] for name in kept["seats"]}, 1, apart)
        for name, seat in life.seats.items():
            seat.ask("take_up", kept["seats"][name])
        for seat in life.seats.values():
            seat.answer()
        life.meet(kept["bodies"])
        for k in ("mind", "slow", "codec", "optimizer"):
            getattr(life, k).load_state_dict(kept[k])
        life.gen.set_state(kept["gen"])
        life.rng, life.now, life.sleeps, life.steps = kept["rng"], kept["now"], kept["sleeps"], kept["steps"]
        life.care.update(kept["care"]), life.naps.update(kept["naps"])
        return life

    def leave(self):
        for seat in self.seats.values():
            seat.leave()


def write(path: str, line: dict):
    with open(path, "a") as f:
        f.write(json.dumps(line) + "\n")
