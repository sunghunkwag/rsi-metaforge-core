"""python -m studies.continual_mind.look --life runs/first

Three looks at what a life has come to. None of them changes it, and none is a benchmark:

1. Does a response pattern find the same relation in another body? The relation is how many moments pass until a move shows in what is sensed.
2. What is a routine worth to a mind that has to begin anew: its own, one from another body in which effects came just as late, one from another body in which they did not?
3. Is the life so far of any use in a body it has never worn? Beside it: the same life with its memory of patterns taken away, and a newborn mind, each with the same new wiring in the same world. All
   three live along with the same moves, drawn by chance, so that they see the same things and only what they make of them differs; with --own each chooses its own moves.
"""
from __future__ import annotations

import argparse
import os
import pickle
import zlib

import numpy as np
import torch
import torch.nn.functional as F

from .config import Config
from .core import State
from .fields import BODIES, FIELDS, Streams
from .memory import Patterns
from .mind import Codec, Mind, Slow, collate
from .worker import Worker

SHOWS = {"room": 0, "board": 0, "pole": 1, "slope": 0}          # with moves that take effect at once, an effect can be sensed after so many further moments (a push on the pole shows in a speed first)
DELAYS = (1, 2, 3)


def awake(cfg, kept: dict | None, seat: str | None = None, seed: int = 5) -> Worker:
    """A worker with the mind of that life (and, with `seat`, that worker's memories), or a newborn one."""
    torch.manual_seed(cfg.seed)
    mind = Mind(cfg)
    w = Worker(cfg, "a", mind, Slow(mind), Codec(cfg), seed)
    if kept is not None and seat:
        w.take_up(pickle.loads(zlib.decompress(kept["seats"][seat]))["worker"])
        w.body, w.gen, w.dice, w.rng = None, torch.Generator().manual_seed(seed), torch.Generator().manual_seed(seed + 1), np.random.default_rng(seed)
        w.did.clear(), w.log.clear()
    elif kept is not None:
        for socket in kept["bodies"]:
            w.meet(BODIES[socket])
        mind.load_state_dict(kept["mind"]), w.slow.load_state_dict(kept["slow"])
    return w


def with_delay(name: str, delay: int, n: int, seed: int) -> Streams:
    streams = Streams(name, n, seed)
    for w in streams.worlds:
        w.lates = (delay - SHOWS[name],)
    return streams


@torch.no_grad()
def lived_through(cfg, kept, names, windows: int = 6):
    """Fragments of a mind that lives in every body with every delay, without learning, and its keys and routines at the middle of each."""
    fragments, labels, w = [], [], None
    for name in names:
        for delay in DELAYS:
            w, streams = awake(cfg, kept), with_delay(name, delay, cfg.streams, 11)
            event = streams.step([0] * cfg.streams)
            for _ in range(windows * cfg.window + 1):
                event = streams.step(w.step(streams.body, event))
            fragments += w.episodes.kept
            labels += [(name, delay)] * len(w.episodes.kept)
    batch, order = collate(fragments, "cpu")
    return w.mind, w.slow, batch, np.array([labels[i][0] for i in order]), np.array([labels[i][1] for i in order])


@torch.no_grad()
def routines_and_keys(cfg, kept, names) -> tuple:
    mind, slow, batch, body, delay = lived_through(cfg, kept, names)
    (n, t), x, embed = batch.move.shape, batch.numbers, cfg.embed
    h, over = t // 2, x["last"]
    stretch, act, code, _, scales = mind.prepare(slow, batch)
    ahead = torch.cat([x["elapsed"][:, 1:], x["elapsed"][:, -1:]], 1)
    part = lambda a, b: type(stretch)(*(y[:, a:b] for y in stretch))                    # noqa: E731
    mood, *_ = mind.live_through(mind.unflat(batch.mood), part(0, h), act[:, :h], ahead[:, :h], over[:, :h])
    routine, key = mind.response.routine(mood.habit), mind.response.key(mood.pattern)
    mean, spread, stride = scales.split([embed, embed, 1], 1)

    def someone(like):
        rows = [[j for j in range(n) if like(i, j)] for i in range(n)]
        return torch.stack([routine[r[np.random.default_rng(i).integers(len(r))]] for i, r in enumerate(rows)])
    readings = {"none": torch.zeros_like(routine), "its own": routine,
                "from another body, effects as late": someone(lambda i, j: body[i] != body[j] and delay[i] == delay[j]),
                "from another body, effects not as late": someone(lambda i, j: body[i] != body[j] and delay[i] != delay[j])}
    new, worth = mind.core.born(n)._replace(echo=mood.state.echo), {}
    for name, given in readings.items():
        _, belief, states, _, _ = mind.live_through(mood, part(h, t), act[:, h:], ahead[:, h:], over[:, h:], (new, given))
        off = base = 0
        for s0 in (0, 2, 5):
            s, state, b, where, still = h + s0, State(*(y[n:] for y in states[s0])), belief[n:, s0], code[:, h + s0], torch.ones(n)
            for k in range(cfg.horizon):
                still = still * (1 - over[:, s + k])
                f = mind.foresee(state, b, act[:, s + k], ahead[:, s + k], given, where / stride)
                where = where + f.change.mean(0) * stride
                off = off + ((where - code[:, s + k + 1]) ** 2).mean(-1) * still
                base = base + ((code[:, s + k + 1] - code[:, s]) ** 2).mean(-1) * still
                state, b, _ = mind.imagined(state, given, F.layer_norm(where * spread + mean, (embed,)), act[:, s + k], f.utility, f.cost, ahead[:, s + k], f.noise)
        worth[name] = {who: round(float(off[body == who].sum() / base[body == who].sum()), 3) for who in names}
    return worth, found(mind.response.likeness(key, key), body, delay)


def found(likeness, body, delay) -> dict:
    """How often the most alike pattern out of the other bodies is one with the same delay."""
    near, out = likeness.numpy(), {}
    for who in dict.fromkeys(body):
        mine, others = np.nonzero(body == who)[0], np.nonzero(body != who)[0]
        out[str(who)] = round(float((delay[others[near[np.ix_(mine, others)].argmax(1)]] == delay[mine]).mean()), 2)
    return out


def unfamiliar(cfg, kept, field: str, delay: int, moments: int, every: int, seed: int, own: bool):
    for who in ("with this life behind it", "with this life, without its patterns", "newborn"):
        w = awake(cfg, None if who == "newborn" else kept, "a", seed)
        if "without" in who:
            w.patterns = Patterns(cfg)
        streams, dice = with_delay(field, delay, cfg.streams, seed), np.random.default_rng(seed)
        event = streams.step([0] * cfg.streams)
        for i in range(moments):
            event = streams.step(w.step(streams.body, event, None if own else dice.integers(0, streams.body.moves, cfg.streams)))
            if w.ready_to_learn():
                w.learn()
            if (i + 1) % every == 0:
                d, done = w.did, streams.done
                yield who, i + 1, {"off by": round(d["off by, all readings"] / max(1, d["foreseen"]), 3), "utility": round(float(np.mean([x[0] for x in done])), 3) if done else None,
                                   "cost": round(float(np.mean([x[1] for x in done])), 3) if done else None, "episodes": len(done), "own won": d["own won"], "recalled won": d["recalled won"]}
                w.did.clear()
                streams.done = []


def main():
    p = argparse.ArgumentParser(prog="python -m studies.continual_mind.look", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--life", default="runs/life")
    p.add_argument("--field", default="board", choices=list(SHOWS), help="for the third look: a field whose body this life has never worn")
    p.add_argument("--delay", type=int, default=2)
    p.add_argument("--moments", type=int, default=600)
    p.add_argument("--every", type=int, default=100)
    p.add_argument("--seeds", type=int, default=1)
    p.add_argument("--own", action="store_true", help="in the third look, let every mind choose its own moves")
    p.add_argument("--only-third", action="store_true")
    a = p.parse_args()
    torch.set_num_threads(1)
    with open(os.path.join(a.life, "checkpoint.pkl"), "rb") as f:
        kept = pickle.load(f)
    cfg = Config(**{**kept["cfg"], "device": "cpu"})
    print(f"a life of {kept['now']} moments in each of two workers, {kept['sleeps']} sleeps; bodies worn: {', '.join(kept['bodies'])}")
    worn = [name for name in SHOWS if FIELDS[name][1].socket in kept["bodies"]]
    if len(worn) > 1 and not a.only_third:
        cfg.streams = 8
        worth, same = routines_and_keys(cfg, kept, worn)
        print(f"1. the most alike pattern out of the other bodies belongs to the same delay (by chance {1 / len(DELAYS):.2f}): {same}")
        print("2. begins anew and foresees five moments with a routine (error, 1 = expecting no change):")
        for name, by_body in worth.items():
            print(f"   {name:40s} {by_body}", flush=True)
    cfg.streams = kept["cfg"]["streams"]
    print(f"3. {a.field}, effects {a.delay} moments late, " + ("own moves" if a.own else "the same chance moves for all") + ("" if FIELDS[a.field][1].socket not in kept["bodies"] else " (this body is not new to it)"))
    for seed in range(5, 5 + a.seeds):
        for who, until, row in unfamiliar(cfg, kept, a.field, a.delay, a.moments, a.every, seed, a.own):
            print(f"   seed {seed}, {who}, until {until}: {row}", flush=True)


if __name__ == "__main__":
    main()
