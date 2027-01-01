"""What was lived, kept as stretches of T moments of one body in one visit, and put together again for learning.

A stretch holds only what came in (the pieces that changed, time, gain, cost), what was done, and the state the body was in when it began. Sights are read again by the present weights.
"""
from __future__ import annotations

import mmap
import zlib

import numpy as np
import torch

from .ahead import GHOSTS, LOOK
from .grasp import WORD, does, just_done, shown, spread, still_true, whole_of
from .habits import PAID
from .mind import CODE, KNOT, LAGS, LATE, LEVELS, MINE, MOVE, N, OFFER, SIDES, SIGHT, SIGN, TAU, Mind
from .worlds import FINGERS, PIECE, WHERE

T = 64                                  # moments in a stretch
HALVES = np.array([t.bit_count() % 2 for t in range(T)])                                       # which half of what is known of its fingers a moment teaches: never the same more than twice in a row, and each as often where a
                                        # finger is used at every moment, or at every second, fourth or eighth; in other rhythms it evens out over some stretches
STATE = ("re", "im", "a_re", "a_im", "q", "trace", "since", "clock", "felt", "want", "read", "heed", "links", "way", "hint", "hope")
PER_LEVEL = {"re", "im", "a_re", "a_im", "q", "trace", "since", "clock", "felt", "want"}


class Memory:
    """Stretches by visit, within a bound on their bytes. What gives way is drawn by chance, so that old and new stay mixed."""

    def __init__(self, room: float):
        self.room, self.used, self.visits, self.order, self.began, self.forks = room, 0, {}, [], {}, {}    # forks: where copies of one body parted -> the stretches in which they lived on

    def __setstate__(self, kept: dict):
        self.__dict__.update({"forks": {}, **kept})

    @staticmethod
    def size(r: dict) -> int:
        flat = [v for x in r.values() for v in (x if isinstance(x, tuple) else x.values() if isinstance(x, dict) else [x])]
        return sum(v.nbytes if isinstance(v, np.ndarray) else len(v) for v in flat if isinstance(v, (np.ndarray, bytes)))

    def add(self, r: dict, dice: np.random.Generator):
        self.visits.setdefault(r["visit"], {})[r["k"]] = r
        self.order.append((r["visit"], r["k"]))
        self.began.setdefault(int(r["round"][0]), set()).add((r["visit"], r["k"]))
        if "fork" in r:
            self.forks.setdefault(r["fork"][:2], set()).add((r["visit"], r["k"]))
        self.used += self.size(r)
        self.shrink(dice)

    def shrink(self, dice: np.random.Generator):
        while self.used > self.room and len(self.order) > 1:
            last = len(self.order) * 3 // 4                                                    # the newest quarter stays
            i = int(dice.integers(last))
            self.order[i], self.order[last] = self.order[last], self.order[i]
            self._drop(self.order.pop(last))

    def _drop(self, key: tuple):
        v, k = key
        gone = self.visits[v].pop(k)
        self.used -= self.size(gone)
        began = int(gone["round"][0])
        self.began[began].discard(key)
        if not self.began[began]:
            del self.began[began]
        if "fork" in gone:
            self.forks[gone["fork"][:2]].discard(key)
            if not self.forks[gone["fork"][:2]]:
                del self.forks[gone["fork"][:2]]
        if not self.visits[v]:
            del self.visits[v]

    @staticmethod
    def hands(r: dict) -> int:
        """How many fingers were free in a stretch, over all moments."""
        return T * r["fingers"] if r["free_t"] is None else len(r["free_t"])

    def draw(self, n: int, dice: np.random.Generator, most: int = 10 ** 9, side_by_side: int = 4, begun: tuple | list = ()) -> list:
        """n stretches by chance, a few always from bodies that lived side by side, and now and then another time of the same visit or another visit to the same world; passing over some if there would be too
        many fingers. begun: those that are there already. Where a body has parted from its copies, what they have come to belongs beside it."""
        out, taken, same = [], {(r["visit"], r["k"]) for r in begun}, {}
        for v, ks in self.visits.items():
            same.setdefault(next(iter(ks.values()))["name"], []).append(v)

        def add(key: tuple):
            nonlocal most
            r = self.visits[key[0]][key[1]]
            if len(out) < n and key not in taken and self.hands(r) <= most:
                most -= self.hands(r)
                taken.add(key)
                out.append(r)

        def before(r: dict):
            """What copies have found out about their fingers at one parting is of use at the next: so two partings of the same body belong together, those that lie near one another above all."""
            first, k = r["fork"][:2]
            near = [(first, q) for q in range(max(0, k - 4), k + 5) if q != k and len(self.forks.get((first, q), ())) > 1]
            if near:
                far = np.array([abs(q - k) for _, q in near], float)
                keys = sorted(self.forks[near[int(dice.choice(len(near), p=(1 / far) / (1 / far).sum()))]] - taken)
                for key in keys if len(out) + len(keys) <= n else ():
                    add(key)

        def again(visit: int, name: str):
            chance = dice.random()
            if chance < .3:
                visit = same.get(name, [visit])[int(dice.integers(len(same.get(name, [visit]))))]
            ks = [k for k in self.visits.get(visit, {}) if (visit, k) not in taken]
            if ks and chance < .6:
                add((visit, ks[int(dice.integers(len(ks)))]))
        parted = {r["fork"][:2]: r for r in begun if "fork" in r}
        many = max(1, (n + len(begun)) // 16)
        for fork in list(parted)[:2 * many]:
            for key in sorted(self.forks.get(fork, ())):
                add(key)
        for r in list(parted.values())[:2 * many]:
            before(r)
        for r in self.partings(many, dice) if dice.random() < .5 else ():                      # few find two partings of one visit by chance, and only those tell whether what fingers have found out holds
            add((r["visit"], r["k"]))
        for r in begun:
            again(r["visit"], r["name"])
        for i in dice.integers(len(self.order), size=4 * n).tolist():
            if len(out) >= n:
                break
            first, r = self.order[i], self.visits[self.order[i][0]][self.order[i][1]]
            copies = sorted(self.forks[r["fork"][:2]] - {first}) if "fork" in r else []
            peers = sorted(self.began[int(r["round"][0])] - {first, *copies})
            for key in [first] + (copies + [peers[j] for j in dice.permutation(len(peers)).tolist()])[:side_by_side - 1]:
                add(key)
            if "fork" in r:
                before(r)
            again(first[0], r["name"])
        return out

    def partings(self, n: int, dice: np.random.Generator) -> list:
        """Stretches in which copies of one body parted, always two such times of one visit, near one another, all copies of both: n times that."""
        many = {key: len(keys) for key, keys in self.forks.items() if len(keys) > 1}
        two = [((first, q), (first, k)) for first, k in many for q in range(k - 4, k) if (first, q) in many]
        near, out, taken = np.array([1 / (b[1] - a[1]) for a, b in two]), [], set()
        for i in dice.choice(len(two), min(4 * n, len(two)), replace=False, p=near / near.sum()).tolist() if two else ():
            if len(taken) < 2 * n and not taken & set(two[i]):
                taken |= set(two[i])
                out += [self.visits[v][k] for fork in two[i] for v, k in sorted(self.forks[fork])]
        return out

    def others(self, r: dict, n: int, dice: np.random.Generator) -> list:
        """Other stretches of the same visit, near and far. One that has led nowhere has no later ones, and is none for them."""
        ks = [k for k, q in self.visits.get(r["visit"], {}).items() if k != r["k"] and k > 0 and not q.get("ends") and (k < r["k"] or not r.get("ends"))]
        if len(ks) > n:
            far = np.abs(np.array(ks) - r["k"]).astype(float)
            ks = dice.choice(ks, n, replace=False, p=(1 / far) / (1 / far).sum())
        return [self.visits[r["visit"]][int(k)] for k in ks]


def mended(state: dict) -> dict:
    """From before every level heard of the moves in words of its own: what two traces told then, one from the beginning of the visit and one from there to the anchor, is told by one that begins at the anchor. And from
    before moves left a trace of all that their fingers bring about: that part of it is empty."""
    if "a_trace" in state:
        fade = np.exp(-np.asarray(state["since"], np.float32)[..., None] / np.array(TAU, np.float32))[..., None]
        state = {**{k: v for k, v in state.items() if k != "a_trace"}, "trace": np.asarray(state["trace"], np.float32) - fade * np.asarray(state["a_trace"], np.float32)}
    if "trace" in state and (less := MOVE - state["trace"].shape[-1]):
        state = {**state, "trace": np.pad(np.asarray(state["trace"]), [(0, 0)] * (state["trace"].ndim - 1) + [(0, less)])}
    return state


def thin(feats: np.ndarray, touched: np.ndarray) -> tuple:
    """What the fingers of a body have been found to bring about, as it is kept: only of those of which anything is known, and every row of it in steps of a hundredth of its largest number. What an upper level believed
    when its step began is kept where something else is believed by now."""
    which = np.flatnonzero(touched)
    x = feats[which]
    most = np.abs(x).max(-1, initial=1e-9)
    other = np.abs(x[:, 2:] - Mind.work(torch.from_numpy(x)).numpy()[:, None]).max(-1) > .01 * most[:, :2].max(1, keepdims=True)
    rows = np.flatnonzero(np.concatenate([np.ones_like(other, shape=(len(x), 2, LAGS)), other], 1))
    x, most = x.reshape(-1, N)[rows], most.reshape(-1)[rows]
    return which.astype(np.int16), rows.astype(np.int32), most.astype(np.float32), np.rint(x / most[:, None] * 127).astype(np.int8)


def thick(kept: tuple | None, fingers: int, feats=None, touched=None) -> tuple:
    """And all of it again, (fingers, SIDES, LAGS, N), and of which of them anything is known; or into tables of noughts that are there already."""
    if feats is None:
        feats, touched = np.zeros((fingers, SIDES, LAGS, N), np.float32), np.zeros(fingers, bool)
    if kept is not None:
        which, rows, most, x = kept
        full = np.full((len(which) * SIDES * LAGS, N), np.nan, np.float32)
        full[rows] = x * (most[:, None] / 127)
        full = full.reshape(-1, SIDES, LAGS, N)
        feats[which], touched[which] = np.where(np.isnan(full), Mind.work(torch.from_numpy(full)).numpy()[:, None], full), True
    return feats, touched


def fold(x: np.ndarray):
    """A row of moments in which little changes: when it changes, and to what."""
    new = np.flatnonzero(np.concatenate([[True], (x[1:] != x[:-1]).reshape(len(x) - 1, -1).any(1)]))
    return new.astype(np.uint8), x[new].astype(np.float16)


def unfold(x) -> np.ndarray:
    return x if isinstance(x, np.ndarray) else np.repeat(x[1], np.diff(np.append(x[0], T)), 0)


def pack(pieces: np.ndarray) -> bytes:
    return zlib.compress(pieces.tobytes(), 1)


def unpack(b: bytes) -> np.ndarray:
    return np.frombuffer(zlib.decompress(b), np.uint8).reshape(-1, PIECE)


def glimpse(r: dict) -> dict:
    """Only what is needed to see where the visit stood at the beginning of a stretch."""
    return {k: r[k] for k in ("key_i", "key_b", "where", "sights", "state", "clock0", "lives0", "grasp", "former", "whole") if k in r}


def spoken(r: dict) -> dict | None:
    """The code by which the state is told in which a stretch begins (see grasp.py): its own, but for where it was taken over as it was when the stretch before had ended."""
    return r["former"] if "former" in r else r.get("grasp")


def put_together(batch: list, glimpses: list, now: int, born: dict, device="cpu") -> dict:
    """batch: B stretches; glimpses: (which of them, another stretch of the same visit), read only at its beginning. Everything flat, sorted by moment. born: the state of a newborn body, for what
    the program did not yet keep when a stretch was lived."""
    bodies, far = len(batch), len(glimpses)
    one = {k: np.stack([r[k] for r in batch], 1) for k in ("dt", "gain", "cost", "ended", "jump", "sure", "count", "logp", "acts", "err")}
    out = {k: torch.from_numpy(v).to(device) for k, v in one.items()}
    # what was wanted, how far thought went, which skill was called, and what the body was after
    for k, blank in (("deep", np.zeros(T, np.int64)), ("keen", np.zeros(T, np.float32)), ("asked", np.ones(T, bool)), ("apt", np.zeros(T, np.float32)), ("called", np.zeros(T, np.int64)), ("hit", np.zeros(T, bool)), ("brought", np.zeros(T, np.float32)), ("begun", np.zeros(T, np.float32)), ("want", np.zeros((T, LEVELS, KNOT), np.float32)), ("aim", np.zeros((T, N), np.float32))):
        out[k] = torch.from_numpy(np.stack([unfold(r[k]).astype(blank.dtype) if k in r else blank for r in batch], 2 if k == "want" else 1)).to(device)
    for k, blank in (("offer", np.zeros((OFFER, KNOT), np.float16)), ("offer_lasts", np.ones(OFFER, np.float16))):
        out[k] = torch.from_numpy(np.stack([r.get(k, blank) for r in batch]).astype(np.float32)).to(device)
    led = np.stack([np.broadcast_to(r.get("led", False), T) for r in batch], 1).copy()         # (T, B): where somebody else moved the hand
    led[:-1] &= (one["dt"][1:] <= 16) & ~one["jump"][1:]                                       # what was done in a long while is no single move, and none is made while a world begins anew
    led[-1] = False                                                                            # what was done last came to be known only when the stretch was over
    out["moved"] = torch.from_numpy(np.stack([r.get("moved", np.zeros(SIGHT)) for r in batch]).astype(np.float32)).to(device)    # what was seen moving just before
    out["own"], out["led"] = torch.tensor([bool(r.get("own", False)) for r in batch], device=device), torch.from_numpy(led).to(device)
    out["old_goal"] = torch.tensor(["brought" not in r for r in batch], device=device)         # from before a goal was a change: it was a place
    out["world"] = np.unique([r["name"] for r in batch], return_inverse=True)[1]
    # the last moment that copies of one body had in common, and which they are; and from then on, as long as each is in the life in which they parted, what sets them apart was done by their hands
    forks, kin, parted, lives = {}, np.arange(bodies), np.zeros((T, bodies), np.float32), one["jump"].cumsum(0)
    for b, r in enumerate(batch):
        if "fork" in r:
            forks.setdefault(r["fork"], []).append(b)
    out["forks"], out["tried"] = [(u, who) for (_, _, u), who in forks.items() if len(who) > 1], []
    for u, who in out["forks"]:
        kin[who], parted[u + 1:, who] = who[0], (one["sure"] & (lives == lives[u]))[u + 1:, who]
        # and the last that these bodies are seen doing before that, all together
        visits, (first, k, _) = {batch[b]["visit"] for b in who}, batch[who[0]]["fork"]
        early = [b for b, r in enumerate(batch) if r["k"] < k and (r["visit"] in visits or "fork" in r and r["fork"][0] == first)]
        if early:
            last = max(batch[b]["k"] for b in early)
            early = [b for b in early if batch[b]["k"] == last]
            left = still_true(*((batch[b].get("grasp") or {"sure": 0.})["sure"] for b in (who[0], early[0])))    # how much of what they knew of their fingers then holds as they see now
            out["tried"].append((u, who, early, max([v for v, w in out["forks"] if early[0] in w], default=-1), float(left)))
    litter, hands = {r["visit"]: r["fork"][0] for r in batch if "fork" in r}, {}               # bodies with the same fingers: copies of one body, and other times of its visit
    for b, r in enumerate(batch):
        hands.setdefault(litter.get(r["visit"], r["visit"]), []).append(b)
    out["hands"], out["k"] = list(hands.values()), [r["k"] for r in batch]
    out["kin"], out["parted"] = torch.from_numpy(kin).to(device), torch.from_numpy(parted).to(device)
    out["round"], out["fresh"] = np.stack([r["round"] for r in batch], 1), torch.tensor([r["before"] is None for r in batch], device=device)
    out["tick"] = torch.from_numpy(np.stack([r["tick"] for r in batch], 2)).to(device)         # (T, L, B)
    # pieces: what is held at the beginning, then what is new; a piece goes when another takes its place. And what each of them adds to what is seen through the hand, by the code of the stretch; and what was seen there
    # at first by the code in which the state is told
    piece, where, on, off, last, was, new, stirs, many, shows, told, whole = [], [], [], [], (T + 1) * bodies + far, [], [], [], 0, [], [], []
    ends = {k: [] for k in ("at", "whole", "new", "to", "old", "of", "was")}                       # where hands that were tried out have led: the pieces that lay there in the end, and what they took the place of
    for b, r in enumerate(batch):
        place, time = np.concatenate([r["key_i"], r["pi"]]).astype(np.int64), np.concatenate([np.zeros(len(r["key_i"]), np.int64), r["pt"].astype(np.int64) + 1])
        order = np.lexsort((time, place))
        nxt = np.full(len(place), -1)
        same = place[order[1:]] == place[order[:-1]]
        nxt[order[:-1][same]] = time[order[1:][same]]
        was.append(order[:-1][same] + many)                                                    # what lay in a place before, and what took its place
        new.append(order[1:][same] + many)
        stirs.append(time[order[1:][same]] * bodies + b)
        many += len(place)
        piece += [unpack(r["key_b"]), unpack(r["pb"])]
        shows.append(shown(r.get("grasp"), place, np.concatenate(piece[-2:])))
        whole.append(whole_of(r))
        told.append(shown(spoken(r), r["key_i"], piece[-2]).sum(0) + spread(spoken(r), r["sights"], None if whole[-1] is None else whole[-1][0]))
        where.append(r["where"][place])
        on.append(time * bodies + b)
        off.append(np.where(nxt >= 0, nxt * bodies + b, last))
        if "index" in r.get("tried", ()) and (r["tried"]["index"] >= 0).any():
            tried, begun = r["tried"], len(ends["at"])
            w, c = np.nonzero(tried["index"] >= 0)
            spot, when, row = tried["index"][w, c].astype(np.int64), tried["t"][w].astype(np.int64) + 1, begun * GHOSTS + w * GHOSTS
            there = (place == spot[:, None]) & (time <= when[:, None]) & ((nxt < 0) | (nxt > when[:, None]))
            i, j = np.nonzero(there)
            ends["at"] += (tried["t"].astype(np.int64) * bodies + b).tolist()
            ends["whole"] += list(tried["whole"])
            ends["new"].append(np.arange(len(w) * GHOSTS) + many)
            ends["to"].append((row[:, None] + np.arange(GHOSTS)).reshape(-1))
            ends["old"].append(np.repeat(j + many - len(place), GHOSTS))
            ends["of"].append((row[i, None] + np.arange(GHOSTS)).reshape(-1))
            ends["was"].append(unpack(tried["was"]))
            piece.append(unpack(tried["end"]))
            shows.append(shown(r.get("grasp"), spot.repeat(GHOSTS), piece[-1]))
            where.append(r["where"][spot.repeat(GHOSTS)])
            on.append(np.full(len(piece[-1]), last))                                           # nobody has lived them: they lie outside of the course of the stretch
            off.append(np.full(len(piece[-1]), last))
            many += len(piece[-1])
    for g, (b, r) in enumerate(glimpses):
        piece.append(unpack(r["key_b"]))
        shows.append(shown(batch[b].get("grasp"), r["key_i"], piece[-1]))
        whole.append(None if (x := whole_of(r)) is None else x[:1])
        told.append(shown(spoken(r), r["key_i"], piece[-1]).sum(0) + spread(spoken(r), r["sights"], None if x is None else x[0]))
        where.append(r["where"][r["key_i"]])
        on.append(np.full(len(r["key_i"]), (T + 1) * bodies + g))
        off.append(np.full(len(r["key_i"]), last))
    out["piece"], out["where"] = torch.from_numpy(np.concatenate(piece)).to(device), torch.from_numpy(np.concatenate(where)).to(device)
    out["on"], out["off"] = torch.from_numpy(np.concatenate(on)).to(device), torch.from_numpy(np.concatenate(off)).to(device)
    out["was"], out["new"], out["stirs"] = (torch.from_numpy(np.concatenate(x)).to(device) for x in (was, new, stirs))
    out["shows"], out["told"] = torch.from_numpy(np.concatenate(shows)).to(device), torch.from_numpy(np.stack(told)).to(device)
    # and what the sight as a whole adds to that at every moment, and at the glimpses: (T + 1, B, WORD), (glimpses, WORD)
    adds = [np.zeros((n, WORD), np.float32) if x is None else spread(r.get("grasp"), r["sights"], x) for x, n, r in zip(whole, [T + 1] * bodies + [1] * far, batch + [batch[b] for b, _ in glimpses])]
    out["whole"], out["far_whole"] = torch.from_numpy(np.stack(adds[:bodies], 1)).to(device), torch.from_numpy(np.concatenate(adds[bodies:] or [np.zeros((0, WORD), np.float32)])).to(device)
    if ends["at"]:
        out["ends"] = {"at": torch.tensor(ends["at"], device=device), "whole": torch.from_numpy(np.stack(ends["whole"])).to(device), **{k: torch.from_numpy(np.concatenate(ends[k])).to(device) for k in ("new", "to", "old", "of", "was")}}
    for name, codes in (("grasped", [r.get("grasp") for r in batch] + [batch[b].get("grasp") for b, _ in glimpses]), ("told_sure", [spoken(r) for r in batch + [r for _, r in glimpses]])):
        out[name] = torch.tensor([c["sure"] if c else 0. for c in codes], dtype=torch.float32, device=device)    # how far these codes are believed
    out["does"] = torch.from_numpy(np.concatenate([does(r.get("grasp"), r["fingers"], r["joints"]) for r in batch])).to(device)
    out["lasts"] = torch.from_numpy(np.stack([r["grasp"]["lasts"] if r.get("grasp") else np.zeros((len(TAU), WORD), np.float32) for r in batch])).to(device)
    # the moves of every stretch side by side: how far every joint was turned, or which of the buttons used in it was pressed
    made = [(r["turn"].astype(np.float32) - 4) / 4 if r["joints"] else (r["turn"][:, None] == np.unique(r["turn"][r["turn"] >= 0])).astype(np.float32) for r in batch]
    out["made"], out["jointed"] = np.zeros((T, bodies, max(1, max(m.shape[1] for m in made))), np.float32), torch.tensor([r["joints"] > 0 for r in batch], device=device)
    for b, m in enumerate(made):
        out["made"][:, b, :m.shape[1]] = m
    out["made"] = torch.from_numpy(out["made"]).to(device)
    out["size"] = torch.tensor([r["sights"] for r in batch] + [r["sights"] for _, r in glimpses], dtype=torch.float32, device=device)
    # fingers: every body's codes lie one after another in one table
    many = np.array([r["fingers"] for r in batch])
    base = np.concatenate([[0], np.cumsum(many)])
    out["owner"], out["base"] = torch.from_numpy(np.arange(bodies).repeat(many)).to(device), base.tolist()
    out["codes"] = torch.from_numpy(np.concatenate([r["codes"] for r in batch]).astype(np.float32)).to(device)
    out["signs"] = torch.from_numpy(np.concatenate([r["signs"] for r in batch]).astype(np.float32)).to(device)
    room = mmap.mmap(-1, max(1, int(base[-1])) * SIDES * LAGS * N * 4, mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
    room.madvise(mmap.MADV_NOHUGEPAGE)                                                         # a board has thousands of fingers, and few of them are ever used: what nobody writes takes no room
    feats, touched = np.frombuffer(room, np.float32).reshape(-1, SIDES, LAGS, N)[:base[-1]], np.zeros(base[-1], bool)
    for b, r in enumerate(batch):
        thick(r.get("feats"), r["fingers"], feats[base[b]:base[b + 1]], touched[base[b]:base[b + 1]])
        if (left := still_true(*((c or {"sure": 0.})["sure"] for c in (r.get("grasp"), spoken(r))))) < 1:
            feats[base[b] + np.flatnonzero(touched[base[b]:base[b + 1]]), :, :, :MINE] *= np.float32(left)
    out["feats"], out["touched"] = torch.from_numpy(feats).to(device), torch.from_numpy(touched).to(device)
    pressed, free, lived, paid = [], [], [], []
    for b, r in enumerate(batch):
        last = just_done(r)                                                                    # (T, 1 + LATE, ..)
        if r["joints"]:
            t = np.arange(r["before"] is None, T)
            pressed.append(rows_of_joints(last[t], t, b, base[b]))
        else:
            pressed.append(rows_of_buttons(last, np.arange(T), np.full(T, b), np.full(T, base[b])))
        if r["free_t"] is None:
            t, f = np.repeat(np.arange(T), r["fingers"]), np.tile(np.arange(r["fingers"]), T)
            slot = f
        else:
            t, f, slot = r["free_t"].astype(np.int64), r["free_f"].astype(np.int64), r["free_s"].astype(np.int64)
        pick = r["turn"][t, f] if r["joints"] else (r["turn"][t] == f)
        drawn = np.unpackbits(r["drawn"], count=T * (r["joints"] or 1)).reshape(T, -1)[t, f if r["joints"] else 0] | led[t, b] if "drawn" in r else np.ones(len(t), np.uint8)
        ways = np.zeros((len(t), GHOSTS), np.int64)                                            # how each of the hands that were tried out for real would have had it: which turn; or in which of the moments it is pressed, one bit for each
        if "tried" in r:
            when, hands = r["tried"]["t"].astype(int), r["tried"]["hands"].astype(np.int64)
            lived += [(m * bodies + b, *more) for m, *more in zip(when.tolist(), r["tried"]["worth"].astype(np.float32), r["tried"]["until"].astype(np.float32), r["tried"]["ticks"].tolist(), r["tried"].get("hums", np.zeros((len(when), GHOSTS), np.float32)).astype(np.float32))]
            order = np.full(T, -1)
            order[when] = np.arange(len(when))
            at = np.flatnonzero(order[t] >= 0)
            if r["joints"]:
                ways[at] = hands[order[t[at]], :, f[at]]
            elif hands.ndim == 3:
                ways[at] = (hands[order[t[at]]] == f[at, None, None]) @ (1 << np.arange(LOOK))
            else:
                ways[at] = (hands[order[t[at]]] == f[at, None]) * ((1 << LOOK) - 1)            # held all the time
        free.append((t, np.full(len(t), b), base[b] + f, slot, np.full(len(t), r["joints"] > 0), pick, drawn, ways))
        # what every finger was known to have brought by then when hands were tried out: a hand is chosen before it is known what comes of those that are tried out in the same moment
        paid.append(r["paid"][np.searchsorted(r["paid_t"], t), f].astype(np.float32) if "paid" in r else np.zeros((len(t), PAID), np.float32))
    out.update(sort_pressed(pressed, T, device))
    t, b, row, slot, joint, pick, drawn, ways = (np.concatenate(x) for x in zip(*free))
    order = np.argsort(t, kind="stable")
    t, b, row, slot, joint, pick, drawn, ways = (x[order] for x in (t, b, row, slot, joint, pick, drawn, ways))
    out["free"] = {"at": t * bodies + b, "row": row, "slot": slot, "joint": np.flatnonzero(joint), "button": np.flatnonzero(~joint), "pick": pick.astype(np.int64), "drawn": drawn.astype(np.float32)}
    if any("paid" in r for r in batch):
        out["free"]["paid"] = np.concatenate(paid)[order]
    if lived:
        out["free"]["ways"] = ways
        out["lived"] = tuple(torch.from_numpy(np.array(x, k)).to(device) for x, k in zip(zip(*sorted(lived, key=lambda x: x[0])), (np.int64, np.float32, np.float32, np.float32, np.float32)))    # where, what each hand brought, and what until a life ended, how long a moment was
    out["free"] = {k: torch.from_numpy(v).to(device) for k, v in out["free"].items()}
    out["free_cut"] = np.searchsorted(t, np.arange(T + 1)).tolist()
    # the state every body was in, and the states at the glimpses
    for name, rs in (("state", batch), ("far", [r for _, r in glimpses])):
        states = [mended(r["state"]) for r in rs]
        out[name] = {k: torch.from_numpy(np.stack([s.get(k, born[k]) for s in states], 1 if k in PER_LEVEL else 0).astype(np.float32)).to(device) for k in STATE} if rs else None
        for k in ("clock0", "lives0"):
            out[name + "_" + k] = torch.tensor([r[k] for r in rs], dtype=torch.float32, device=device)
    out["far_of"] = torch.tensor([b for b, _ in glimpses], dtype=torch.long, device=device)
    out["bodies"], out["n_far"], out["old"] = bodies, far, torch.tensor([now - r["chapter"] > 3 for r in batch], device=device)
    return out


def rows_of_buttons(last: np.ndarray, t: np.ndarray, body: np.ndarray, base: np.ndarray) -> tuple:
    """last: the finger just used and those before it, the newest first, (rows, 1 + LATE). What was used some moments ago may show its effect only now. One row for every finger among them: how far it was turned, the
    square of that, how much of what comes is for it, and in which of the moments before it was used."""
    first = (last >= 0) & ~((last[:, :, None] == last[:, None]) & np.tri(1 + LATE, k=-1, dtype=bool)).any(2)
    i, j = np.nonzero(first)
    return t[i], body[i], base[i] + last[i, j], np.concatenate([np.stack([j == 0, j == 0, .6 ** j], 1), last[i, 1:] == last[i, j][:, None]], 1).astype(np.float32)


def rows_of_joints(last: np.ndarray, t: np.ndarray, body, base) -> tuple:
    """last: which of the nine turns every joint has just made, and in the moments before, (rows, 1 + LATE, joints); one row of it for every moment, or for every body."""
    n, late, j = last.shape
    v = ((last - 4) / 4 / j ** .5).astype(np.float32).transpose(0, 2, 1).reshape(n * j, late)
    return t.repeat(j), np.broadcast_to(body, n).repeat(j), (np.broadcast_to(base, n)[:, None] + np.arange(j)).reshape(-1), np.concatenate([v[:, :1], v[:, :1] ** 2 * j ** .5, np.ones_like(v[:, :1]), v[:, 1:]], 1)


def sort_pressed(parts: list, moments: int, device) -> dict:
    t, body, row, w = (np.concatenate(x) for x in zip(*parts))
    order = np.argsort(t, kind="stable")
    return {"rows": torch.from_numpy(row[order]).to(device), "body": torch.from_numpy(body[order]).to(device), "w": torch.from_numpy(w[order]).to(device), "cut": np.searchsorted(t[order], np.arange(moments + 1)).tolist()}


__all__ = ["CODE", "FINGERS", "HALVES", "LEVELS", "Memory", "PIECE", "SIGN", "STATE", "T", "WHERE", "fold", "glimpse", "mended", "pack", "put_together", "rows_of_buttons", "rows_of_joints", "sort_pressed", "spoken", "thick", "thin"]
