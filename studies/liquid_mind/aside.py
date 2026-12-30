"""What the mind never learns from: some minutes of its life, laid aside. No change stays in the life before it has been tried on them.

    python -m studies.liquid_mind.aside lay CHECKPOINT FOLDER        the mind lives on beside its life for some minutes, in new worlds and without learning. Worlds are entered twice, wired anew the second time.
                                                                     What it lives there falls into two parts, a and b, that have no world in common
    python -m studies.liquid_mind.aside learn CHECKPOINT OUT         a copy of the mind learns from the memory of a checkpoint for some hundred updates, by dice that are given: so two programs learn from the same
                                                                     stretches in the same order
    python -m studies.liquid_mind.aside on CHECKPOINT COPY OUT       a checkpoint with which life goes on with what such a copy has learned, so that nothing a trial has learned is lost
    python -m studies.liquid_mind.aside read CHECKPOINT PART OUT     all visits of a part are gone through once more from their first moment with the slow weights of a checkpoint or of such a copy: what a visit has to
                                                                     teach is taught by it once more, with nothing left over from the weights with which it was lived. The vital signs of that, stretch by stretch
    python -m studies.liquid_mind.aside beside ONE OTHER             two such readings, stretch by stretch: how far the other one is ahead, and how sure that is. The stretches of one world do not bear witness
                                                                     independently of one another
"""
from __future__ import annotations

import argparse
import os
import pickle
import time
from collections import Counter

for cache in ("LRU_CACHE_CAPACITY", "ONEDNN_PRIMITIVE_CACHE_CAPACITY"):
    os.environ.setdefault(cache, "1")
import numpy as np                                                                             # noqa: E402
import torch                                                                                   # noqa: E402
import torch.nn.functional as F                                                                # noqa: E402

from .grasp import grasp_all                                                                   # noqa: E402
from .learn import WEIGHTS, Learner                                                            # noqa: E402
from .life import MOST, Life                                                                   # noqa: E402
from .memory import PER_LEVEL, STATE, T, Memory, glimpse, thin, unpack                         # noqa: E402
from .mind import CODE, LEVELS, MINE, N, SLOTS, WORDS, Mind                                    # noqa: E402
from .push import Pushers                                                                      # noqa: E402
from .ways import Ways                                                                         # noqa: E402

STRETCHES, PAIRS_OF, PACKS = 1000, 150, 50                                                     # what a part has to hold at least: stretches, partings of a copy from the first of its body, and packs in which there are such
LEARNED = ("weight", "mean", "first", "second", "buffer", "steps")
BODIES, ASKED_AT, DONORS, TIMES = 24, 16, 3, 3                                                 # bodies gone through side by side; pairs of moments for each pair of stretches; earlier stretches, and other visitors; and how often a parting is asked
SIGNS = ("same", "told", "found", "hand", "whose", "ranks", "points", "leans", "finds", "stays", "foretells", "led", "drawn", "minded", "within", "lasting", "passed_on", "passed_back", "far", "alone", "taught", "slots", "rank")


# --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- laying aside
class Resting:
    """In the place of those who push: the slow weights stay what they are."""
    hands, steps, open = 1, 0, 1 << 30                                                         # and they never want another update

    def __init__(self, mind: Mind, *_, **__):
        self.mind = mind

    def take_up(self, slow: dict) -> list:
        self.steps = slow["steps"]
        put_on(self.mind, slow)
        return []

    def take(self, mind: Mind):
        pass

    def collect(self, meanwhile=None, late: int = 0) -> list:
        return []

    def end(self):
        pass


@torch.no_grad()
def put_on(mind: Mind, slow: dict):
    for row, places in (("weight", dict(mind.named_parameters())), ("buffer", dict(mind.named_buffers()))):
        for name, x in slow[row].items():
            if name in places:
                places[name].copy_(torch.from_numpy(np.asarray(x)))


class Nowhere(Ways):
    """Nobody goes back to where the mind has been farthest: whoever is carried there has not lived his visit from its beginning."""

    def some(self, family: str, dice: np.random.Generator, busy: set = frozenset()):
        return None


class Witness(Life):
    """Lives on beside the life, learns nothing, and leaves nothing behind in it. What is kept of every visit besides its stretches: its pack, the one it is a copy of, and whose past it took over."""
    learners = Resting
    tells = True

    @staticmethod
    def _carry(kept: dict) -> list:
        grown = Life._carry(kept)
        kept.update(fresh=[], memory=Memory(0), ways=Nowhere())
        return grown

    def begin_aside(self, seed: int):
        self.dice = np.random.default_rng([seed, 21])
        self.pack_of, self.first, self.came, self.told_of, self.part, self.back = {}, {}, {}, {}, {}, []
        for p in self.packs:
            self.meet_pack(p)

    def learn(self):
        self.fresh = []

    def share_out(self, name: str, family: str) -> int:
        """In which part a world lies."""
        return 0

    def meet_pack(self, p: dict):
        visits, at, name = self.seat["visit"], p["at"], p["name"]
        self.part.setdefault(kind_of(name), self.share_out(kind_of(name), p["family"]))
        self.told_of[p["id"]] = {"name": name, "family": p["family"], "part": self.part[kind_of(name)], "litter": bool(p["one"])}
        self.pack_of.update({v: p["id"] for v in visits[at].tolist()})
        self.first.update({visits[b].item(): visits[self.seat["twin"][b]].item() for b in at.tolist() if self.seat["twin"][b] >= 0})

    def arrive(self, p: dict):
        super().arrive(p)
        self.meet_pack(self.packs[-1])

    def follow(self, p: dict):
        s, at = self.seat, p["at"]
        of = at[np.tile(np.arange(p["players"]), p["worlds"]) + p["rests"] * p["players"]]
        self.came.update({(v, k): w for v, k, w in zip(s["visit"][at].tolist(), s["k"][at].tolist(), s["visit"][of].tolist())})
        super().follow(p)

    def parts(self) -> list:
        """All that was lived. How a body stood at the beginning of a stretch is told by what came before it, wherever that is known."""
        out, all_ = [], {(v, k): r for v, ks in self.memory.visits.items() for k, r in ks.items()}
        for q in sorted(set(self.part.values())):
            packs = {i: x for i, x in self.told_of.items() if x["part"] == q}
            mine = {v for v, i in self.pack_of.items() if i in packs}
            part = {"packs": packs, "pack": {v: self.pack_of[v] for v in mine}, "first": {v: w for v, w in self.first.items() if v in mine}, "came": {key: w for key, w in self.came.items() if key[0] in mine}}
            known = lambda v, k: not k or past(part, all_, v, k) is not None                   # noqa: B023, E731
            drop = lambda r: ("state", "codes", "feats", *(() if r.get("looks") else ("grasp",)))    # noqa: E731
            out.append({**part, "stretches": {(v, k): {n: x for n, x in r.items() if n not in drop(r)} if known(v, k) else r for (v, k), r in all_.items() if v in mine}})
        return out


class Newcomer(Witness):
    """Begins in worlds that are all new to it. Most of them are entered twice, wired anew the second time; and they fall into two parts that have no world in common."""

    @staticmethod
    def _carry(kept: dict) -> list:
        grown = Witness._carry(kept)
        kept.update(packs=[], beside={})
        return grown

    def crossings(self) -> list:
        return []                                                                              # two worlds around one body could lie in both parts

    def share_out(self, name: str, family: str) -> int:
        of = {kind_of(x["name"]): x["family"] for x in self.told_of.values()}                  # families are shared out evenly, worlds are not shared
        return min((0, 1), key=lambda q: (sum(p == q and of.get(n) == family for n, p in self.part.items()), sum(p == q for p in self.part.values())))

    def choose(self) -> tuple:
        return self.back.pop(0) if self.back else super().choose()

    def leave_worlds(self):
        often = Counter(x["name"] for x in self.told_of.values())
        self.back += [(p["family"], p["name"]) for p in self.packs if p["done"] and not p.get("broken") and often[p["name"]] == 1]
        super().leave_worlds()


def kind_of(name: str) -> str:
    """The world behind a name: a machine is the same whether somebody else leads the hand there now and then or not."""
    return name.removesuffix("/led")


def past(part: dict, known, v: int, k: int):
    """In which visit the stretch before this one lies: its own, that of the copy whose past it took over, or that of the first of its body, as long as they were one."""
    for w in (part["came"].get((v, k), v), part["first"].get(v, v)):
        if (w, k - 1) in known:
            return w
    return None


def partings(part: dict) -> dict:
    """Where copies of one body parted: (first of them, stretch) -> their stretches."""
    out = {}
    for key, r in part["stretches"].items():
        if "fork" in r:
            out.setdefault(r["fork"][:2], []).append(key)
    return {fork: keys for fork, keys in out.items() if len(keys) > 1}


def holds(part: dict) -> tuple:
    apart = partings(part)
    return len(part["stretches"]), sum(len(keys) - 1 for keys in apart.values()), len({part["pack"][first] for first, _ in apart})


def lay(path: str, folder: str, seed: int, chapters: int, leave: float, workers: int):
    life = Newcomer.take_up(path, workers=workers, room=6e9, leave=leave)
    life.begin_aside(seed)
    torch.manual_seed(seed)
    began, chapter, parts = life.count["chapter"], 0, []
    try:
        while chapter < chapters or any(np.less(holds(p), (STRETCHES, PAIRS_OF, PACKS)).any() for p in parts):
            _, spent = life.go_on()
            chapter, parts = chapter + 1, life.parts()
            print(f"{chapter}: stretches, partings, packs with partings", *(holds(p) for p in parts), f"| {len(life.packs)} packs, {len({x['family'] for x in life.told_of.values()})} families,", f"{sum(spent.values()):.0f} s", flush=True)
            if chapter > 4 * chapters:
                break
    finally:
        life.finish()
    os.makedirs(folder, exist_ok=True)
    for name, p in zip("ab", parts):
        with open(os.path.join(folder, name + ".pkl"), "wb") as f:
            pickle.dump({**p, "chapter": began, "name": name}, f, 5)
        print(name, holds(p), len(p["packs"]), "packs in", len({x["name"] for x in p["packs"].values()}), "worlds of", len({x["family"] for x in p["packs"].values()}), "families", flush=True)


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------- two copies of one mind
def slow_of(path: str, mean: bool = False) -> dict:
    """The slow weights of a checkpoint, or of a copy that has learned; mean: not as they are, but as they have been lately on average."""
    with open(path, "rb") as f:
        kept = pickle.load(f)                                                                  # noqa: S301 - our own
    if "memory" in kept:
        kept.update(memory=Memory(0), packs=[])                                                # nothing else of it is asked for
        Life._carry(kept)
        kept = {"slow": kept["slow"], "chapter": kept["count"]["chapter"]}
    for k in ("weight", "mean", "first", "second"):                                            # a copy may have learned before the mind saw through the hand
        Life.led_on(kept["slow"].get(k, {}), k in ("first", "second"))
    if mean:
        kept["slow"]["weight"] = kept["slow"]["mean"]
    return kept


def seen_anew(memory: Memory, kept: dict | None = None):
    """The codes by which the stretches in memory are seen through the hand, learned again from what is still remembered of every visit: so programs with different rules learn from the same past. What was only seen while hands were tried out is lost."""
    first = {r["visit"]: r["fork"][0] for ks in memory.visits.values() for r in ks.values() if "fork" in r}
    if kept:
        visits = kept["seat"]["visit"]
        first.update({int(v): int(visits[p["at"][g]]) for p, _ in kept["packs"] for v, g in zip(visits[p["at"]], Life._kin(p))})
    litters, known, all_ = {}, 0, 0
    for v, ks in memory.visits.items():
        litters.setdefault(first.get(v, v), []).extend(ks.values())
    for rs in litters.values():
        grasp_all(rs, unpack)
        known, all_ = known + sum("whole" in r for r in rs), all_ + len(rs)
    print(f"{all_} stretches of {len(litters)} bodies are seen anew, {known} of them with what the sight gave as a whole", flush=True)


def elsewhere(memory: Memory, away: int = 10 ** 8):
    """The visits of other lives get numbers of their own: whoever has the same number as a visit of this life would be taken for a copy of that body."""
    memory.visits = {v + away: ks for v, ks in memory.visits.items()}
    memory.order = [(v + away, k) for v, k in memory.order]
    memory.began = {when: {(v + away, k) for v, k in keys} for when, keys in memory.began.items()}
    memory.forks = {(v + away, *rest): {(w + away, k) for w, k in keys} for (v, *rest), keys in memory.forks.items()}
    for ks in memory.visits.values():
        for r in ks.values():
            r["visit"] += away
            if "fork" in r:
                r["fork"] = (r["fork"][0] + away, *r["fork"][1:])


def learn(path: str, out: str, seed: int, updates: int, hands: int, size: int, also: int = 0, anew: bool = False, lives: str | None = None, of: int = 0):
    with open(path, "rb") as f:
        kept = pickle.load(f)                                                                  # noqa: S301 - our own checkpoint
    Life._carry(kept)
    if anew:
        seen_anew(kept["memory"], kept)
    memory, slow, taught, now = kept["memory"], kept["slow"], kept["library"].taught(), kept["count"]["chapter"]
    del kept
    if of:
        with open(lives, "rb") as f:
            other = pickle.load(f)                                                             # noqa: S301 - our own
        elsewhere(other)
        print(f"{of} of every {size} stretches come from {lives}: {sum(len(ks) for ks in other.visits.values())} stretches, {sum('tried' in r for ks in other.visits.values() for r in ks.values())} with hands that were tried out", flush=True)
    slow["each"] = [{"dice": np.random.default_rng([seed, 31, r]).bit_generator.state, "torch": torch.Generator().manual_seed(1000 * seed + r).get_state(), "cuda": None} for r in range(hands)]
    pushers, draw, began = Pushers(Mind(), seed, devices=["cpu"] * hands), np.random.default_rng([seed, 32]), time.time()
    pushers.take_up(slow)

    def write(name: str, many: int):
        slow = pushers.keep()
        with open(name, "wb") as f:
            pickle.dump({"slow": {k: slow[k] for k in LEARNED}, "chapter": now, "updates": many, "seed": seed}, f, 5)
    try:
        for u in range(updates):
            batches = []
            for _ in range(hands):
                mine = [(memory, size - of), (other, of)] if of else [(memory, size)]
                drawn = [(m, r) for m, n in mine for r in m.draw(n, draw, MOST * max(1, size // 16) * n // size)]
                batches.append(([r for _, r in drawn], [(b, glimpse(o)) for b, (m, r) in enumerate(drawn) for o in m.others(r, 2, draw)], now, taught))
            pushers.submit(batches)
            if u % 4 == 3 or u == updates - 1:
                signs = pushers.collect()
                if u % 20 == 19 or u == updates - 1:
                    show = {k: np.round(np.mean([s[k] for s in signs if k in s], 0), 3).tolist() for k in ("same", "told", "found", "hand", "within", "lasting", "passed_on", "slots", "foresight") if any(k in s for s in signs)}
                    print(f"{u + 1} updates, {time.time() - began:.0f} s", *(f"{k} {v}" for k, v in show.items()), flush=True)
            if u + 1 == also:
                write(out.replace(".pkl", f"_{also}.pkl"), also)
        write(out, updates)
    finally:
        pushers.end()


def go_on_with(path: str, copy: str, out: str):
    with open(path, "rb") as f:
        kept = pickle.load(f)                                                                  # noqa: S301 - our own files
    learned = slow_of(copy)
    assert learned["chapter"] == kept["count"]["chapter"], "this copy has learned from another checkpoint"
    Life._carry(kept)
    for k, rows in learned["slow"].items():
        if isinstance(rows, dict):
            assert all(np.shape(v) == np.shape(kept["slow"][k][n]) for n, v in rows.items() if n in kept["slow"].get(k, {})), "this copy is of another make"
    kept["slow"].update(learned["slow"])
    with open(out + ".part", "wb") as f:
        pickle.dump(kept, f, 5)
    os.replace(out + ".part", out)


# ----------------------------------------------------------------------------------------------------------------------------------------------------------- going through visits once more
class Reading:
    """The visits of a part, gone through from their first moment by one mind.

    older: its slow weights as they were some while before. In the life they go on being pushed while a visit lasts, about a hundred times, and what was learned in it is asked by other weights than those it was
    learned with. So with these, what earlier stretches, the bodies beside it and former visitors have left is what the older weights have made of the same moments."""

    def __init__(self, slow: dict, part: dict, older: dict | None = None):
        self.mind, self.part, self.out = Mind(), part, {k: {} for k in SIGNS}
        self.older = Reading(older, part) if older else None
        self.copies = {}
        for v in sorted(part["pack"]):
            self.copies.setdefault(part["first"].get(v, v), []).append(v)
        for visits in self.copies.values():                                                    # what is seen through the hand is learned from these stretches alone, from the first moment of every visit on
            if self.older is None and (mine := [r for (v, _), r in part["stretches"].items() if v in visits]):
                grasp_all(mine, unpack)
        if self.older is None:
            print(f"{sum('whole' in r for r in part['stretches'].values())} of {len(part['stretches'])} stretches have kept what the sight gave as a whole", flush=True)
        put_on(self.mind, slow)
        self.mind.eval().requires_grad_(False)
        self.learner, self.ends, self.sights, self.left_by, self.spread, self.lost = Learner(self.mind), {}, {}, {}, {}, 0

    def past(self, v: int, k: int):
        return past(self.part, self.ends, v, k)

    def begins(self, r: dict):
        """A stretch as it begins for this mind, or nothing where it is not known what came before."""
        v, k = r["visit"], r["k"]
        if not k:
            return {**r, "state": {}, "codes": np.zeros((r["fingers"], WORDS), np.float32), "former": None}
        if (w := self.past(v, k)) is None:                                                     # what came before was not laid aside: it goes on from how it was found
            return r if "state" in r else None
        end = self.ends[w, k - 1]
        codes, state, feats, touched = (end[n] for n in ("codes", "state", "feats", "touched"))
        if (v, k) in self.part["came"]:                                                        # what all copies have found out about their fingers since they parted, as in life.follow
            first = self.part["first"].get(v, v)
            all_ = [self.ends[u, k - 1] for u in sorted({u for u, f in self.part["first"].items() if f == first}) if (u, k - 1) in self.ends]
            most = sum(e["used"] for e in all_)
            codes = codes.copy()
            codes[:, :CODE] = np.where(most > 0, sum(e["codes"][:, :CODE] * e["used"] for e in all_) / np.maximum(most, 1e-6), codes[:, :CODE])
            wide = lambda x: x[..., None, None]                                                # noqa: E731
            feats, touched = np.where(wide(most) > 0, sum(e["feats"] * wide(e["used"]) for e in all_) / np.maximum(wide(most), 1e-6), feats), np.any([e["touched"] for e in all_], 0)
            feats[:, 2:] = end["feats"][:, 2:]                                                 # the steps that the upper levels are in go on in the words in which they began
            state = {**state, "links": self.goes_on(w, k - 1)}
        return {**r, "state": state, "codes": codes, "feats": thin(feats, touched), "former": self.part["stretches"][w, k - 1]["grasp"]}

    def goes_on(self, v: int, k: int) -> np.ndarray:
        """The connections with which a body leaves a stretch: where its copies come together afterwards, or leave the world, what all of them have learned."""
        first = self.part["first"].get(v, v)
        all_ = [u for u in self.copies[first] if (u, k) in self.ends]
        if len(all_) < 2 or any((u, k + 1) in self.part["stretches"] for u in all_) and not any((u, k + 1) in self.part["came"] for u in all_):
            return self.ends[v, k]["state"]["links"]
        return np.mean([self.ends[u, k]["state"]["links"] for u in all_], 0)

    def left(self, v: int, k: int) -> np.ndarray:
        """What a body that goes on, or another one, is asked with later."""
        return (self.older or self).goes_on(v, k)

    def follow(self, batch: list):
        """The same stretches, each from how this mind has left the one before."""
        batch = [self.begins(self.part["stretches"][r["visit"], r["k"]]) for r in batch]
        b = self.learner._put(batch, [], 0)
        self.ended(batch, b, self.learner.live_again(b))

    def ended(self, batch: list, b: dict, o: dict):
        """What every stretch leaves behind for the next."""
        for e in self.ends.values():                                                           # the tables are large, and those of the stretch before have been read
            e.pop("feats", None), e.pop("touched", None)
        (s, codes), when = o["last"], torch.arange(T).repeat_interleave(torch.tensor(b["cut"]).diff())
        since = torch.tensor([r["fork"][2] if "fork" in r else -1 for r in batch])
        late = when > since[b["body"]]
        use = torch.zeros(len(codes)).index_add(0, b["rows"][late], b["w"][late, 2]).unsqueeze(1).numpy()
        for i, r in enumerate(batch):
            v, k, (a, z) = r["visit"], r["k"], b["base"][i:i + 2]
            used = use[a:z]
            if "fork" not in r and len(all_ := self.copies[self.part["first"].get(v, v)]) > 1 and not any((u, k) in self.part["stretches"] for u in all_ if u != v):
                used = 0 * used                                                                # they were one to the end of this stretch: what they did until they parted counts for none of them
            elif k and "fork" not in r and (v, k) not in self.part["came"] and (w := self.past(v, k)) is not None:
                used = used + self.ends[w, k - 1]["used"]
            self.ends[v, k] = {"state": {n: (s[n][:, i] if n in PER_LEVEL else s[n][i]).numpy().copy() for n in STATE}, "codes": codes[a:z].numpy().copy(), "used": used,
                               **{n: o[n][a:z].numpy().copy() for n in ("feats", "touched")}}

    def go_through(self, packs: list, before: dict):
        """before: what former visitors of the same worlds were left with, name -> connections."""
        part, learner, out, here = self.part, self.learner, self.out, {}
        for (v, k), r in part["stretches"].items():
            if part["pack"][v] in packs:
                here.setdefault(k, []).append(r)
        for k in sorted(here):
            batch = [x for x in map(self.begins, sorted(here[k], key=lambda r: r["visit"])) if x is not None]
            self.lost += len(here[k]) - len(batch)
            if not batch:
                continue
            b = learner._put(batch, [], 0)
            o = learner.live_again(b)
            self.ended(batch, b, o)
            if self.older:
                self.older.follow(batch)
            learner.dice = np.random.default_rng([packs[0], k])
            keys, sure = [(r["visit"], k) for r in batch], b["sure"].float()
            # one moment ahead: what is left with what the visit has taught, and what there was
            left, all_ = ((x.square().sum(-1) * sure.unsqueeze(1)).sum(0).T.numpy() for x in (o["first"], o["first"] + o["adds"]))
            out["within"].update({key: np.stack([x, y]) for key, x, y in zip(keys, left, all_)})
            # connections of earlier stretches, of the bodies beside it, and of former visitors of the same world
            asked = []
            for i, (v, _) in enumerate(keys):
                w, line = v, []
                for j in range(k - 1, -1, -1):
                    if (w := self.past(w, j + 1)) is None:
                        break
                    line.append((w, j))
                asked += [("lasting", i, self.left(*line[j])) for j in sorted({0, len(line) // 2, len(line) - 1}) if line]
                mine, pack = part["first"].get(v, v), part["pack"][v]
                others = sorted({u for u in part["pack"] if part["pack"][u] == pack and part["first"].get(u, u) != mine and (u, k - 1) in self.ends}) if k else []
                asked += [("passed_on", i, self.left(u, k - 1)) for u in learner.dice.permutation(np.array(others, int))[:DONORS].tolist()]
                asked += [("passed_back", i, x) for x in before.get(part["packs"][pack]["name"], [])[:DONORS]]
            asked = asked + [("own", i, self.ends[key]["state"]["links"]) for i, key in enumerate(keys) if i not in {i for _, i, _ in asked}]
            late, given = torch.tensor([i for _, i, _ in asked]).repeat(ASKED_AT), torch.from_numpy(np.stack([x for *_, x in asked]))
            given = torch.where(torch.tensor([kind.startswith("passed") for kind, *_ in asked]).view(-1, 1, 1), learner.mind.lent(given).detach(), given)
            for level in range(LEVELS):
                ok, off = learner.spared(b, o, level, given.repeat(ASKED_AT, 1, 1), late, o["links"])
                if not len(ok):
                    continue
                per = torch.zeros(3, len(asked)).index_add(1, ok % len(asked), off).numpy()
                many = torch.zeros(len(asked)).index_add(0, ok % len(asked), torch.ones(len(ok))).numpy()
                for j, (kind, i, _) in enumerate(asked):
                    if kind != "own":
                        out[kind].setdefault(keys[i], np.zeros((LEVELS, 2)))[level] += per[:2, j]
                    out["far"].setdefault(keys[i], np.zeros((LEVELS, 2)))[level] += per[2, j], many[j]
            # what the latents do within a stretch
            y = o["y"][:, 1:]
            centre = (y * sure.unsqueeze(-1)).sum(1) / sure.sum(0).clamp_min(1).unsqueeze(-1)
            off = (y - centre.unsqueeze(1)) * sure.unsqueeze(-1)
            for i, (v, _) in enumerate(keys):
                at = self.spread.setdefault(part["pack"][v], [np.zeros((LEVELS, N, N)), 0.])
                at[0] += (off[:, :, i].transpose(1, 2) @ off[:, :, i]).numpy()
                at[1] += float(sure[:, i].sum())
                self.sights[v, k] = o["own"][:, :, i, :MINE].clone()
            self.apart(batch, b, o)
            self.tried(batch, b, o)
        for i in packs:                                                                        # what those who leave would hand on
            left = [self.left(*max(key for key in self.ends if key[0] == v)) for v in sorted({v for v, _ in self.ends if part["pack"][v] == i and part["first"].get(v, v) == v})]
            before.setdefault(part["packs"][i]["name"], []).extend(left[:DONORS])
        self.every_day(packs)
        self.ends, self.sights = {}, {}
        if self.older:
            self.older.ends = {}

    def apart(self, batch: list, b: dict, o: dict):
        """Where copies of one body parted: what was foreseen of what sets them apart, what the words of their fingers tell of it, and whether the better future was known."""
        if not b["forks"]:
            return
        mind, learner, out = self.mind, self.learner, self.out
        there = (b["aim"] != 0).any(-1, keepdim=True).float()
        o["aim"] = torch.cat([b["aim"], there], -1)
        h, _ = learner.ponder(b, o, mind.core(mind.context(o, o["news"], o["aim"])))
        value = mind.scale.value(mind.values_of(h))
        # how far a goal came nearer is counted by the eye that shows it now, and not by the one that saw it when this was lived; and what the mind itself expects of what can still be learned came from nowhere
        nearer = ((o["y"][1, 2:] - o["y"][1, 1:-1]) * b["aim"][:-1]).sum(-1) * b["own"] * ~b["jump"][1:]
        b = {**b, "brought": torch.cat([b["brought"][:1], torch.where(b["old_goal"], b["brought"][1:], nearer)])}
        _, fade, came = learner.fate(b, value, learner.learnable(o))
        weigh = torch.tensor(WEIGHTS)[b["own"].long()] / mind.size
        weigh[:, 2] = 0
        for u, who in b["forks"]:
            key, one = batch[who[0]]["fork"][:2], {**b, "forks": [(u, who)]}
            learner.dice = np.random.default_rng([*key, 7])
            seen = [learner.fork(o, one) for _ in range(TIMES)]
            if any(s[2][:, 1].any() for s in seen):
                out["hand"][key], out["whose"][key] = sum(s[2] for s in seen), np.mean([s[1] for s in seen], 0)
            words = b["codes"][o["moves"].used][:, :CODE], o["moves"].before                   # as they were known at the end of the stretch before
            for name, known in (("told", None), ("found", words if key[1] else None)):
                if name == "told" or key[1]:
                    _, share = learner.lesson(o, b, [(u, who, known)])
                    if share:
                        out[name][key] = np.array(share)
            if u <= T - 4:
                told, true = learner.sent(one, o, came, value, fade, weigh)
                g, c = (x[0] - x[0].mean(-1, keepdim=True) for x in (told, true))
                voice = float(torch.maximum(g.square().sum(), c.square().sum())) + .01 * len(who)    # every parting has one voice, however far apart its copies have come
                out["ranks" if b["own"][who[0]] else "points"][key] = np.array([float((g * c).sum()), float(g.square().sum()), float(c.square().sum())]) / voice

    def tried(self, batch: list, b: dict, o: dict):
        """Where several hands were tried out from one place: what instinct would bring if it chose among them, in spreads of what they have brought (leans); what if it chose only among those that neither rest upon the hand
        now nor are called for by a habit (finds); what it would bring to go on as before (stays); and whether the mind would have told beforehand which of them brings more (foretells)."""
        if "lived" not in b:
            return
        mind, learner = self.mind, self.learner
        o["aim"] = torch.cat([b["aim"], (b["aim"] != 0).any(-1, keepdim=True).float()], -1)
        h, _ = learner.ponder(b, o, mind.core(mind.context(o, o["news"], o["aim"])))
        lp, weigh = mind.lean(mind.finger_core(h).flatten(0, 1), o["code"], o["sign"], b["free"]), torch.tensor(WEIGHTS)[b["own"].long()] / mind.size
        was = learner.lived(b, o, lp, weigh, learner.per_joint(b))
        spot, came, until, likely, guess = (was[k] for k in ("spot", "came", "until", "likely", "guess"))
        again = torch.stack([((came[:k] == came[k]) & (likely[:k] == likely[k])).any(0) if k else torch.zeros_like(came[0], dtype=torch.bool) for k in range(len(came))])    # two ghosts may hold the same hand
        guess = guess - guess.mean(0)
        def among(those):                                                                      # what instinct's own choice among them would bring
            many = those.sum(0).clamp_min(1)
            middle = (came * those).sum(0) / many
            wide = (((came - middle) ** 2 * those).sum(0) / many).sqrt()
            return ((likely.masked_fill(~those, -1e9).softmax(0) * (came - middle)).sum(0) / wide.clamp_min(1e-9), wide, (came[1] - middle) / wide.clamp_min(1e-9))
        (leans, wide, stays), (finds, some, _) = among(~again), among(~again & (torch.arange(len(came)).view(-1, 1) > 1) & (torch.arange(len(came)).view(-1, 1) < 5))
        off = until - until.mean(0)
        tells = (guess * off).sum(0) / (guess.norm(dim=0) * off.norm(dim=0)).clamp_min(1e-9)
        # by how often hands had been tried out before in this visit; and what the habit would have told of the same hands
        alike = lambda x, y: F.cosine_similarity(x - x.mean(0), y - y.mean(0), 0)              # noqa: E731
        best = lambda x: ((came - came.mean(0)) / came.std(0, correction=0).clamp_min(1e-9)).gather(0, x.argmax(0, keepdim=True))[0] * (x.std(0) > 1e-9)    # noqa: E731
        held = torch.zeros_like(came)
        if was["paid"] is not None:
            held.index_add_(1, was["hand"]["at"], was["turned"] * was["paid"][:, 3] + was["turned"].square() * was["paid"][:, 4] + was["turned"].abs() * was["paid"][:, 5]).add_(was["hums"])
        every = torch.stack([leans, best(likely), tells, alike(guess, came), alike(held, until), alike(held, came), best(held), came.std(0, correction=0), alike(was["plain"], until)], 1).double().numpy()
        for j, s in enumerate(spot.tolist()):
            t, i = divmod(s, len(batch))
            r = batch[i]
            if came[:, j].std() > 1e-6 and "before" in r.get("tried", ()):
                self.out.setdefault("by_looks", {}).setdefault((r["visit"], r["k"]), []).append([int(r["tried"]["before"][r["tried"]["t"].tolist().index(t)]), *every[j]])
        for i in range(len(batch)):
            for name, x, w in (("leans", leans, wide), ("finds", finds, some), ("stays", stays, wide), ("foretells", tells, wide)):
                at = (spot % len(batch) == i) & (w > 1e-4)
                if at.any():                                                                   # where next to nothing is at stake a place says little
                    say = (w / (w + .05))[at]
                    self.out[name][batch[i]["visit"], batch[i]["k"]] = np.array([float((x[at] * say).sum() / say.sum())])
        # and where each of them has led: how much of what set the ends apart was foreseen (led), and told in a straight line in the slots kept for the hand (drawn); and how much likelier whoever wishes for what one hand has
        # brought about takes it than one who wishes for something else (minded)
        led = learner.led_to(b, o, was) if "ends" in b else None
        for i in range(len(batch)) if led is not None else ():
            at, key = spot[led["known"]] % len(batch) == i, (batch[i]["visit"], batch[i]["k"])
            if at.any():
                for name, guess, came in (("led", led["ahead"], led["came"]), ("drawn", led["told"], led["came"][..., :MINE])):
                    guess, came = guess[:, at], came[:, at]
                    self.out[name][key] = torch.stack([(2 * came * guess - guess.square()).sum((1, 2, 3)), came.square().sum((1, 2, 3))], -1).double().numpy()
                much = led["much"][at]
                if much.sum() > 1e-6:
                    self.out["minded"][key] = np.array([float((led["heeds"][at] * much).sum() / much.sum())])

    def every_day(self, packs: list):
        """What hands did in one part of a visit tells what they do in another: all copies of a body together."""
        whose = {}
        for v, k in self.sights:
            whose.setdefault(self.part["first"].get(v, v), []).append((v, k))
        for first, keys in sorted(whose.items()):
            dice = self.learner.dice = np.random.default_rng([first, 9])
            keys = [sorted(keys, key=lambda x: (x[1], x[0]))[i] for i in sorted(dice.permutation(len(keys))[:8].tolist())]
            batch = [{**self.part["stretches"][key], "state": {}, "codes": np.zeros((self.part["stretches"][key]["fingers"], WORDS), np.float32)} for key in keys]
            b = self.learner._put(batch, [], 0)
            b["hands"] = [list(range(len(batch)))]
            told = [x for _, x in (self.learner.daily(b, {"y": torch.stack([self.sights[key] for key in keys], 2)}, True) for _ in range(TIMES)) if x]
            if told:
                self.out["same"][first, 0] = np.mean(told, 0)


@torch.no_grad()
def read(slow: dict, part: dict, older: dict | None = None) -> dict:
    reading, before, group, bodies, began = Reading(slow, part, older), {}, [], 0, time.time()
    of = Counter(part["pack"][v] for v in {v for v, _ in part["stretches"]})
    order = [i for i in sorted(part["packs"]) if of[i]]
    for n, i in enumerate(order):
        met = part["packs"][i]["name"] in [part["packs"][j]["name"] for j in group]            # whoever comes to a world the second time comes after the first
        if group and (bodies + of[i] > BODIES or met):
            reading.go_through(group, before)
            group, bodies = [], 0
            print(f"{n} of {len(order)} packs, {time.time() - began:.0f} s", flush=True)
        group, bodies = group + [i], bodies + of[i]
    reading.go_through(group, before)
    return {"signs": reading.out, "spread": reading.spread, "pack": part["pack"], "packs": part["packs"], "part": part["name"], "lost": reading.lost}


# --------------------------------------------------------------------------------------------------------------------------------------------------------------------- one beside the other
SUMS = ("within", "lasting", "passed_on", "passed_back", "hand", "led", "drawn")               # signs that are a share of sums: of what is unforeseen in all stretches together, as in the log
WHOLE = ("far", "alone", "taught", "ranks", "points", "rank", "slots")                         # and what can only be told of all of them together
# Of what is unforeseen there is the less to be spared the better the slow weights foresee: a share of it grows when these grow worse. So beside the shares stands how much of all that the latents do is foreseen from one
# step to the next: by the slow weights alone, and with what the visit has taught


def sums(r: dict, sign: str) -> dict:
    """What was spared and what there was, stretch by stretch or parting by parting: (2, LEVELS), and all levels together."""
    x = r["signs"][sign]
    if sign in ("hand", "led", "drawn"):
        x = {k: v.T for k, v in x.items()}
    else:
        x = {k: np.stack([v[1] - v[0], v[1]]) for k, v in ((k, v if sign == "within" else v.T) for k, v in x.items())}
    return {k: np.concatenate([v, v.sum(1, keepdims=True)], 1) for k, v in x.items()}


def by_stretch(r: dict, sign: str) -> dict:
    """One number for every level and one for all of them together, stretch by stretch or parting by parting. In a share of sums a stretch counts by how much there was in it, and by how far it lies from the whole."""
    if sign in SUMS:
        x = sums(r, sign)
        spared, there = sum(x.values()) / len(x)
        return {k: spared / there + (v[0] - spared / there * v[1]) / there for k, v in x.items()}
    return {k: np.append(v, v.mean()) if len(v) == LEVELS else v for k, v in ((k, np.atleast_1d(v)) for k, v in r["signs"][sign].items())}


def world_of(r: dict, visit: int) -> str:
    return kind_of(r["packs"][r["pack"][visit]]["name"])


def whole(r: dict, sign: str, but=None) -> np.ndarray:
    """What can only be told of all of them together, without one world if so wished."""
    if sign in ("ranks", "points"):
        s = sum((v for k, v in r["signs"][sign].items() if world_of(r, k[0]) != but), np.zeros(3))
        return np.array([s[0] / max(np.sqrt(s[1] * s[2]), 1e-9)])
    spread = {i: x for i, x in r["spread"].items() if kind_of(r["packs"][i]["name"]) != but}
    if sign in ("alone", "taught"):
        left = {}
        for (v, _), x in r["signs"]["within"].items():
            left[r["pack"][v]] = left.get(r["pack"][v], 0) + x[int(sign == "alone")]
        left, size = (sum(x) for x in zip(*((left[i], np.trace(x, axis1=1, axis2=2)) for i, (x, _) in spread.items() if i in left)))
        return 1 - np.append(left, left.sum()) / np.append(size, size.sum())
    if sign == "far":                                                                          # how much of what the latents do is foreseen at any distance, every moment of every pack counted once
        off = {}
        for (v, _), x in r["signs"]["far"].items():
            off[r["pack"][v]] = off.get(r["pack"][v], 0) + x
        off, size = (sum(x) for x in zip(*((n * off[i][:, 0] / np.maximum(off[i][:, 1], 1), np.trace(x, axis1=1, axis2=2) / N * (off[i][:, 1] > 0)) for i, (x, n) in spread.items() if i in off)))    # where a level was asked nothing, it has nothing to tell
        return 1 - np.append(off, off.sum()) / np.append(size, size.sum())
    s = sum(x for x, _ in spread.values())
    e = np.linalg.eigvalsh(s) if sign == "rank" else np.diagonal(s, axis1=1, axis2=2).reshape(LEVELS, SLOTS, -1).sum(-1)
    e = np.maximum(e, 1e-12) / e.sum(-1, keepdims=True)
    e = np.exp(-(e * np.log(e)).sum(-1))
    return np.append(e, e.mean())


def beside(one: dict, other: dict | None = None) -> dict:
    """sign -> (how one is, how the other is, by how much that is ahead, and how sure this is), a number for each level and one for all together. Without another: how sure one is by itself. What a world does it
    does to everybody in it: so every world is one witness, however many packs have been there."""
    out = {}
    for sign in SIGNS:
        if sign in ("ranks", "points") and not all(r["signs"].get(sign) for r in (one, other or one)):    # no body of this kind parted, or it was read before this was asked for
            continue
        if sign in WHOLE:
            worlds = sorted({world_of(one, k[0]) for k in one["signs"][sign]} if sign in ("ranks", "points") else {kind_of(one["packs"][i]["name"]) for i in one["spread"]})
            a, z = whole(one, sign), whole(other, sign) if other else None
            each = np.stack([(whole(other, sign, i) if other else 0) - whole(one, sign, i) * (1 if other else -1) for i in worlds])
            sure = np.sqrt((len(worlds) - 1) / len(worlds) * np.square(each - each.mean(0)).sum(0))
            out[sign] = a, z, (z - a if other else None), sure, len(worlds)
            continue
        if len(one["signs"].get(sign, ())) < 2 or other and not other["signs"].get(sign):
            continue
        x, y = by_stretch(one, sign), by_stretch(other, sign) if other else None
        keys = sorted(k for k in x if y is None or k in y)
        x, y, worlds = np.stack([x[k] for k in keys]), np.stack([y[k] for k in keys]) if other else None, np.array([world_of(one, k[0]) for k in keys])
        d = y - x if other else x
        per = np.zeros((len(set(worlds.tolist())), d.shape[1]))
        np.add.at(per, np.unique(worlds, return_inverse=True)[1], d - d.mean(0))
        out[sign] = x.mean(0), y.mean(0) if other else None, d.mean(0) if other else None, np.sqrt(np.square(per).sum(0) * len(per) / max(len(per) - 1, 1)) / len(d), len(keys)
    return out


HOW_OFTEN = ((0, 3), (4, 7), (8, 11), (12, 999))                                                   # how often hands were tried out before in the visit
WHAT = ("leans", "its favourite", "foretells", "foretells all", "habit foretells", "habit, all", "habit's best", None, "slow alone")


def by_looks(one: dict, other: dict | None = None) -> str:
    """What is asked where several hands were tried out, by how often that had been done before in the visit; every world is one witness."""
    rows, got = [], [{(*key, i): np.array(x) for key, some in r["signs"].get("by_looks", {}).items() for i, x in enumerate(some)} for r in (one, other) if r]
    for i, name in enumerate(WHAT):
        line = []
        for lo, hi in HOW_OFTEN if name else ():
            per = {}
            for key in got[0] if len(got) == 1 else got[0].keys() & got[1].keys():
                if lo <= got[0][key][0] <= hi:
                    per.setdefault(world_of(one, key[0]), []).append([g[key][1 + i] for g in got])
            if len(per) < 2:
                line.append("-")
            else:
                x = np.array([np.mean(v, 0) for v in per.values()])
                sure = lambda v: v.std(ddof=1) / len(v) ** .5                                  # noqa: E731
                line.append(f"{x[:, 0].mean():+.3f}({sure(x[:, 0]):.3f})" if len(got) == 1 else f"{x[:, 0].mean():+.3f} -> {x[:, 1].mean():+.3f}, {(x[:, 1] - x[:, 0]).mean():+.3f}({sure(x[:, 1] - x[:, 0]):.3f})")
        if set(line) - {"-"}:
            rows.append(f"{name:16s} " + " | ".join(line))
    return "\n".join(rows)


def table(one: dict, other: dict | None = None) -> str:
    show, rows = lambda v: "/".join(f"{x:+.3f}" if abs(x) < 10 else f"{x:.1f}" for x in v), []                                                                                                # noqa: E731
    for sign, (a, z, d, sure, many) in beside(one, other).items():
        rows.append(f"{sign:12s} {show(a):40s} +- {show(sure)}   ({many})" if other is None else
                    f"{sign:12s} {show(a):32s} -> {show(z):32s} ahead by {show(d):32s} +- {show(sure):32s} ({many}) " + "/".join("ahead" if x > 2 * s else "behind" if x < -2 * s else "." for x, s in zip(d, sure)))
    return "\n".join(rows)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=("lay", "learn", "on", "read", "beside"))
    a.add_argument("paths", nargs="+")
    a.add_argument("--seed", type=int, default=0)
    a.add_argument("--chapters", type=int, default=32, help="how long the mind lives beside its life at least")
    a.add_argument("--mean", action="store_true", help="read not the newest weights but their mean")
    a.add_argument("--older", default=None, help="read: the same mind some hundred updates before; what a visit teaches is then learned with its weights and asked with the newer ones, as in the life")
    a.add_argument("--leave", type=float, default=2.2, help="gigabytes of memory that new worlds leave to others")
    a.add_argument("--workers", type=int, default=os.cpu_count())
    a.add_argument("--threads", type=int, default=1)
    a.add_argument("--updates", type=int, default=200)
    a.add_argument("--also", type=int, default=0, help="learn: a copy is written after so many updates as well")
    a.add_argument("--anew", action="store_true", help="learn: all codes of the hand are learned again from what is remembered, by the rule of this program")
    a.add_argument("--lives", default=None, help="learn: the memory of other lives, as a pickle")
    a.add_argument("--of", type=int, default=0, help="learn: so many of the stretches come from there")
    a.add_argument("--hands", type=int, default=2, help="processes that learn together")
    a.add_argument("--size", type=int, default=16, help="stretches for each of them")
    a.add_argument("--data", default=None, help="where the records of the real world lie; beside the checkpoint, if nothing is said")
    a = a.parse_args()
    os.environ["LIQUID_MIND_DATA"] = os.path.abspath(a.data or os.path.join(os.path.dirname(a.paths[0]) or ".", "data"))
    torch.set_num_threads(a.threads)
    if a.what == "lay":
        lay(*a.paths, a.seed, a.chapters, a.leave * 1e3, a.workers)
    elif a.what == "learn":
        learn(*a.paths, a.seed, a.updates, a.hands, a.size, a.also, a.anew, a.lives, a.of)
    elif a.what == "on":
        go_on_with(*a.paths)
    elif a.what == "read":
        slow, (part, out) = slow_of(a.paths[0], a.mean), a.paths[1:]
        with open(part, "rb") as f:
            part = pickle.load(f)                                                              # noqa: S301 - our own
        got = {**read(slow["slow"], part, slow_of(a.older, a.mean)["slow"] if a.older else None), "chapter": slow["chapter"], "path": a.paths[0], "older": a.older}
        with open(out, "wb") as f:
            pickle.dump(got, f, 5)
        print(table(got), flush=True)
        print(by_looks(got), flush=True)
    else:
        got = []
        for path in a.paths:
            with open(path, "rb") as f:
                got.append(pickle.load(f))                                                     # noqa: S301 - our own
        print(table(*got[:2]), flush=True)
        print(by_looks(*got[:2]), flush=True)


if __name__ == "__main__":
    main()
