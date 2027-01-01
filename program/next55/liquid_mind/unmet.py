"""What a new world costs. Some worlds are kept from the life for good (unmet.txt): the mind has never met them. Here it goes into them, one body in four copies for each, for points and without learning anything that would last,
just as it lives. What is counted are the real moments, those that were lived and those that were lived by copies nobody watched, for hands to be tried out, until a body brings three quarters of the most that it comes to
bring in this visit.

    python -m studies.liquid_mind.unmet live CHECKPOINT OUT                    with the mind of this checkpoint
    python -m studies.liquid_mind.unmet live CHECKPOINT OUT --older MIND       with an older mind under the program of today
    python -m studies.liquid_mind.unmet live CHECKPOINT OUT --chance           with hands by chance and no mind: nothing but what was really tried has a say
    python -m studies.liquid_mind.unmet keep CHECKPOINT MIND                   the mind of a checkpoint without its life, to be asked again when it has grown older
    python -m studies.liquid_mind.unmet beside NAME=OUT NAME=OUT ..            how they compare, world by world

And what stays when trying stops: does trying out hands only move the hand, or does it better what moves it? The same visits once more, in one of them no hands are tried out any more after four stretches, in the other never.
What the stretches after that bring, stopped beside never as a part of going on beside never, is the share of what search has found that has become the mind's own.

    python -m studies.liquid_mind.unmet live CHECKPOINT OUT --until 4          hands are tried out for four stretches and then no more; 0: never
    python -m studies.liquid_mind.unmet stays GOING_ON STOPPED NEVER           three such runs with the same seeds; or several of each, with commas between them
"""
from __future__ import annotations

import argparse
import os
import pickle
import time
from itertools import combinations

for cache in ("LRU_CACHE_CAPACITY", "ONEDNN_PRIMITIVE_CACHE_CAPACITY"):
    os.environ.setdefault(cache, "1")
import numpy as np                                                                             # noqa: E402
import torch                                                                                   # noqa: E402

from .aside import Newcomer                                                                    # noqa: E402
from .habits import PAID, Habit                                                                      # noqa: E402
from .life import GHOSTS, LOOK, SIGHTS, machine                                                # noqa: E402
from .mind import FINGERS, VALUES                                                              # noqa: E402
from .worlds import unmet                                                                      # noqa: E402

ITSELF = ("slow", "library", "skills")                                                         # what of a checkpoint is the mind, and not its life
COPIES, STRETCHES, OVER, PART = 4, 8, 32, .75                                                  # copies of the one body; how long it stays; over so many moments it is seen what it brings; and which part of the most


class Mute(Habit):
    """Hears what hands bring and says nothing."""

    def account(self, fingers: int, joints: int) -> np.ndarray:
        return np.zeros((fingers, PAID), np.float32)


class Guest(Newcomer):
    """Lives for some stretches in every world of a list."""
    tells, parting, older, chance, until = False, 0., None, False, None                                     # until: so many stretches long hands are tried out, and then no more

    @staticmethod
    def _carry(kept: dict) -> list:
        if Guest.older is not None:
            with open(Guest.older, "rb") as f:
                older = pickle.load(f)                                                         # noqa: S301 - our own
            assert older["form"] == kept["count"]["form"], "a mind of another form has to be carried over first"
            kept.update({k: older[k] for k in ITSELF}, elders={})
            for row in ("first", "second"):                                                      # what its learner had gathered was not kept, and nobody learns here
                kept["slow"].setdefault(row, {k: np.zeros_like(v) for k, v in kept["slow"]["weight"].items()})
        return Newcomer._carry(kept)

    def visit(self, names: list, seed: int, stretches: int):
        self.begin_aside(seed)
        self.root, self.stretches, self.script, self.met = seed, stretches, list(enumerate(names)), {}
        if self.chance:
            self.mind.lean = self._anything
        torch.manual_seed(seed)

    def choose(self) -> tuple:
        return self.script[0][1]

    def open(self, room: int) -> int:
        if not self.script:
            return room
        i, (family, name) = self.script[0]
        players, (slow, ram) = self.known.get(name, 1), self.known.get(family, (.001, 30.))
        n = COPIES * players
        if n > min(room, 32) or self.packs and self.ram - self.crew.held.sum() < COPIES * ram and machine()[1] < 1500:
            return room
        self.script.pop(0)
        load = [sum(p["cost"] / p.get("stride", 1) for p in self.packs + self.coming if p["hand"] == h) if h != self.sealed else 1e9 for h in range(self.hands)]
        homes, idle = self.homes.setdefault(family, []), int(np.argmin(load))
        if not homes or (len(homes) < 2 and load[homes[0]] > 1.5 * load[idle] + .01):
            homes.append(idle)
        p = {"family": family, "name": name, "id": self.count["packs"], "hand": min(homes, key=lambda h: load[h]), "n": n, "cost": slow * n, "ram": ram * COPIES, "back": None, "road": 0, "gone": {}, "guest": i,
             "seed": int(np.random.default_rng([self.root, i]).integers(2 ** 31))}
        self.count["packs"] += 1
        p["term"], p["asked"] = self.crew.term[p["hand"]], self.crew.ask(p["hand"], "open", p["id"], name, COPIES, COPIES, p["seed"], 32, SIGHTS, None, 16, 0., False, None)
        self.coming.append(p)
        return n

    def arrive(self, p: dict):
        can, self.elders = bool(p.get("looks")), {}
        super().arrive(p)
        p = self.packs[-1]
        at = p["at"]
        self.seat["own"][at], self.seat["who"][at] = False, 0
        p["habits"] = {g: (Mute if self.chance else Habit)() for g in p["sums"]}
        p["looks"] = p["heeds"] = bool(can and not p["masked"] and self.until != 0)
        p["sheets"] = {} if self.chance else self.sheets_for(p)
        p["kinds"] = {} if self.chance else self.kinds_for(p, True)
        self.stay(p)
        self.met[p["guest"]] = {"name": p["name"], "family": p["family"], "joints": p["joints"], "fingers": p["fingers"], "looks": p["looks"], "n": p["n"], "raw": [], "ended": [], "asked": [], "one": []}

    def end(self, p: dict):
        got, w, at = self.met[p["guest"]], self.paper, p["at"]
        got["raw"].append(np.nan_to_num(w["raw"][:, at]).astype(np.float32))
        got["ended"].append(w["ended"][:, at].copy())
        got["asked"].append(p.get("lived", []))                                                # when hands were tried out, and how many
        got["one"].append(p["stays"])
        super().end(p)
        if self.until is not None and p["windows"] >= self.until:
            p["looks"] = False
            if p.get("guide"):                                                                 # nor does a body that is known
                self.crew.answer(self.crew.ask(p["hand"], "guide", p["id"]))
                p["guide"] = None
            if p["stays"]:
                self.go_apart(p)
        p["done"] = p["windows"] >= self.stretches
        if p["done"]:
            p["rests"] = None

    # hands by chance
    def _anything(self, wish, code, sign, free: dict) -> tuple:
        b, j = free["button"], free["joint"]
        x = torch.full((wish.shape[0], FINGERS), -1e9, device=wish.device).index_put((free["at"][b], free["slot"][b]), torch.zeros(len(b), device=wish.device))
        return x.log_softmax(-1), torch.zeros(len(j), len(VALUES), device=wish.device).log_softmax(-1)

    def _ahead(self, mind, rows, state, news, aim, does, far, known=None) -> tuple:
        good, done, more = super()._ahead(mind, rows, state, news, aim, does, far, known)
        return (self.dice.random(good.shape).astype(good.dtype), np.zeros_like(done), 0.) if self.chance else (good, done, more)

    def _call(self, mind, h, rows, like, may, chance, likely, *more) -> tuple:
        if not self.chance:
            return super()._call(mind, h, rows, like, may, chance, likely, *more)
        return likely, np.zeros(len(rows), int), np.zeros(len(rows), bool), np.zeros(len(rows), np.float32)


def live(path: str, out: str, older: str | None, chance: bool, seed: int, stretches: int, worlds: str, every: int, leave: float, workers: int, until: int | None = None):
    Guest.older, Guest.chance, Guest.until = older, chance, until
    life = Guest.take_up(path, workers=workers, room=5e8, leave=leave, scouts=0)
    names, began, k = unmet(worlds)[::every], time.time(), 0
    life.visit(names, seed, stretches)
    try:
        while life.script or life.packs or life.coming:
            life.go_on()
            k += 1
            with open(out, "wb") as f:
                pickle.dump({"names": names, "met": life.met, "seed": seed, "chance": chance, "older": older, "until": until, "chapter": life.count["chapter"]}, f, 5)
            print(f"{time.time() - began:.0f} s | {len(life.packs)} worlds open, {len(life.script)} to come, {sum(len(v['raw']) for v in life.met.values())} stretches", flush=True)
            if k > 400:
                break
    finally:
        life.finish()


def keep(path: str, out: str):
    with open(path, "rb") as f:
        kept = pickle.load(f)                                                                  # noqa: S301 - our own checkpoint
    small = {**{k: kept[k] for k in ITSELF}, "form": kept["count"]["form"], "chapter": kept["count"]["chapter"]}
    small["slow"] = {k: v for k, v in small["slow"].items() if k in ("weight", "buffer", "steps")}
    with open(out, "wb") as f:
        pickle.dump(small, f, 5)


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- reading
def price(met: dict) -> np.ndarray:
    """The real moments in one world up to every moment lived: those of all copies, or of one where they stay one, and those of all hands that were tried out."""
    n, out = met["n"], []
    for k, (asked, raw) in enumerate(zip(met["asked"], met["raw"])):
        asked = [x if isinstance(x, tuple) else (x, GHOSTS * n) for x in asked]                # from before their number was written down
        out.append((1 if met.get("one", [False] * (k + 1))[k] else n) + LOOK * np.bincount([t for t, _ in asked], [many for _, many in asked], len(raw)))
    return np.cumsum(np.concatenate(out))


def level(met: dict, over: int) -> np.ndarray:
    """What each of the copies of a body brings in a moment, over so many moments up to every one, (copies, moments): where they stay one they are all alike, and where they do not each of them is as uneven as that one."""
    sums = np.concatenate([np.zeros((1, met["n"])), np.concatenate(met["raw"]).astype(np.float64).cumsum(0)])
    return (sums[over:] - sums[:-over]).T / over


def costs(runs: list, over: int = OVER, part: float = PART) -> list:
    """World by world: family, name, and what each of the runs has paid until it brought that part of the most it came to bring itself, and until it brought that part of the most that any of them came to bring there
    (or all that it has paid, if it never did)."""
    out = []
    for i in range(len(runs[0]["names"])):
        met = [r["met"].get(i) for r in runs]
        if any(m is None or len(m["raw"]) < 3 for m in met):
            continue
        n = min(sum(map(len, m["raw"])) for m in met)
        lines, paid = [level(m, over)[:, :n - over + 1] for m in met], [price(m)[over - 1:n] for m in met]
        if max(np.ptp(x) for x in lines) < 1e-9:
            continue
        low, high = np.mean([x[:, 0].mean() for x in lines]), max(x.max(1).mean() for x in lines)

        def first(x, p, bottom, top):
            there = np.flatnonzero(x >= bottom + part * (top - bottom) - 1e-12)
            return float(p[there[0]] if len(there) else p[-1]), bool(len(there))
        own = [2 ** np.mean([np.log2(first(y, p, y[0], y.max())[0]) for y in x]) for x, p in zip(lines, paid)]
        all_ = [np.array([first(y, p, min(low, high), high) for y in x]) for x, p in zip(lines, paid)]
        out.append({"family": met[0]["family"], "name": met[0]["name"], "own": own, "common": [2 ** np.log2(x[:, 0]).mean() for x in all_], "reached": [x[:, 1].mean() for x in all_], "brings": [float(x.mean()) for x in lines],
                    "wide": float(np.std(np.concatenate([x.ravel() for x in lines])))})
    return out


def beside(names: list, runs: list, over: int = OVER, part: float = PART, worlds: bool = False) -> list:
    rows, lines = costs(runs, over, part), []
    said = lambda v: f"{np.mean(v):+.3f} ({np.std(v, ddof=1) / len(v) ** .5:.3f})"            # noqa: E731
    lines.append(f"{len(rows)} worlds in which something came, seen over {over} moments, {part:.2f} of the most")
    if len(rows) < 2:
        return lines
    for key, what in (("own", "of the most it came to bring itself"), ("common", "of the most that any of them brought there")):
        t = np.log2([r[key] for r in rows])
        lines.append(f"  {what}: real moments " + ", ".join(f"{n} {2 ** t[:, k].mean():.0f}" for k, n in enumerate(names)) + (" | came so far in " + ", ".join(f"{np.mean([r['reached'][k] for r in rows]):.2f}" for k in range(len(names))) if key == "common" else ""))
        for a, b in combinations(range(len(names)), 2):
            d = t[:, a] - t[:, b]
            lines.append(f"    {names[a]} beside {names[b]}: {said(d)} doublings, {2 ** d.mean():.2f} of it; sooner in {np.mean(d < 0):.2f}, later in {np.mean(d > 0):.2f} of the worlds")
    for a, b in combinations(range(len(names)), 2):
        lines.append(f"  a moment brings {names[a]} {said([(r['brings'][a] - r['brings'][b]) / max(r['wide'], 1e-12) for r in rows])} spreads more than {names[b]}")
    if worlds:
        lines += [f"  {r['family']:14s} {r['name'][:44]:44s} " + " ".join(f"{c:8.0f}" for c in r["own"]) + " | " + " ".join(f"{c:8.0f}{' ' if y else '+'}" for c, y in zip(r["common"], r["reached"])) + " | " + " ".join(f"{b:9.4g}" for b in r["brings"]) for r in rows]
    return lines


def stays(going: list, stopped: list, never: list) -> list:
    """Runs in the same worlds with the same dice, in as many visits of each kind. After the stretch in which one of them has stopped, world by world: what a stretch brings, in spreads between bodies and stretches there."""
    until, worlds = next(r["until"] for r in stopped), {}
    for runs in zip(going, stopped, never):
        for i, one in enumerate(runs[0]["names"]):
            met = [r["met"].get(i) for r in runs]
            if any(m is None or len(m["raw"]) <= until for m in met) or not met[0]["looks"]:
                continue
            long = min(len(m["raw"]) for m in met)
            x = np.stack([[y.sum(0) for y in m["raw"][:long]] for m in met]).astype(np.float64)    # (3, stretches, bodies)
            worlds.setdefault(tuple(one), []).append(x)
    rows = []
    for x in worlds.values():
        wide = np.std(np.concatenate([y.reshape(3, -1) for y in x], 1))
        if wide > 1e-9:
            rows.append(np.mean([[y[:, until:].mean((1, 2)) / wide, y[:, :until].mean((1, 2)) / wide] for y in x], 0))
    rows = np.array(rows)                                                                      # (worlds, after and before, the three)
    said = lambda v: f"{v.mean():+.3f} ({v.std(ddof=1) / len(v) ** .5:.3f})"                   # noqa: E731
    lines = [f"{len(rows)} worlds in which something came; hands were tried out for {until} stretches"]
    for k, what in ((1, "until then"), (0, "from then on")):
        on, off = rows[:, k, 0] - rows[:, k, 2], rows[:, k, 1] - rows[:, k, 2]
        less = np.array([np.delete(off, i).mean() / np.delete(on, i).mean() for i in range(len(on))])    # the share without each of the worlds in turn
        lines.append(f"  {what}, in spreads beside never: going on {said(on)}, stopped {said(off)}; the share that stays {off.mean() / on.mean():.2f} ({((len(on) - 1) * less.var()) ** .5:.2f})")
    return lines


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=("live", "keep", "beside", "stays"))
    a.add_argument("paths", nargs="+")
    a.add_argument("--older")
    a.add_argument("--chance", action="store_true")
    a.add_argument("--until", type=int, default=None, help="try hands out for so many stretches and then no more")
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--stretches", type=int, default=STRETCHES)
    a.add_argument("--worlds", default="", help="another list than unmet.txt")
    a.add_argument("--every", type=int, default=1, help="only every so many of the worlds")
    a.add_argument("--leave", type=float, default=1500)
    a.add_argument("--workers", type=int, default=4)
    a.add_argument("--over", type=int, default=OVER)
    a.add_argument("--part", type=float, default=PART)
    a.add_argument("--all", action="store_true", help="world by world")
    x = a.parse_args()
    if x.what == "live":
        live(*x.paths, x.older, x.chance, x.seed, x.stretches, x.worlds, x.every, x.leave, x.workers, x.until)
    elif x.what == "keep":
        keep(*x.paths)
    elif x.what == "stays":
        runs = []
        for some in x.paths:
            runs.append([])
            for path in some.split(","):
                with open(path, "rb") as f:
                    runs[-1].append(pickle.load(f))                                            # noqa: S301 - our own
        assert all(r["names"] == runs[0][0]["names"] and r["seed"] == q["seed"] for three in zip(*runs) for q, r in zip(three[:1] * 3, three)), "they were in other worlds"
        print("\n".join(stays(*runs)))
    else:
        names, runs = [p.partition("=")[0] for p in x.paths], []
        for p in x.paths:
            with open(p.partition("=")[2], "rb") as f:
                runs.append(pickle.load(f))                                                    # noqa: S301 - our own
        assert all(r["names"] == runs[0]["names"] for r in runs), "they were in other worlds"
        print("\n".join(beside(names, runs, x.over, x.part, x.all)))


if __name__ == "__main__":
    main()
