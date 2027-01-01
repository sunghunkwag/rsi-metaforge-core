"""One practised hand for all bodies with joints.

Every other hand of the mind is found anew in every visit, by trying. This one keeps what it has come to do, in one small net that all bodies share, and is told nothing of how a body is wired. Hands that are tried out from
one and the same place differ in nothing but the hand: so what sets their sights apart is what the joints do. Sums over that, of every reading with every joint, with every other reading and with what came, and of these
times where every reading stood (what a pedal does goes with where the car looks, and which way things want to go with where the goal lies), are its only memory of a visit; they grow with every look by one fixed rule. From them the net reads, for every reading and every joint alike, what it is in this body, and then moves it, moment by moment, by what it reads now, by what it has just
done and by what the last look has shown. It also says what the place is worth to it where it stands. Order, sign and unit make no difference, by the way it is built.

Here it only acts, in plain numbers. In a visit it never takes the place of what is tried out: both go on side by side from every look, each in copies of the world, and all go on from where the best has come to (Guide, and
Pack._run_ahead in worlds.py). What really came chooses, and what that place is worth."""
import numpy as np

F = np.float32
CAME, LATELY, KEEPS, BEAT = 2, 20., .99, 20.       # what it feels of what came: now, and lately, over so many ticks; how much of the worth is left after a tick; and the ticks of its clock
MOST = 128                                         # readings a body may have
TURNS = 20000                                      # what every joint does to every reading is kept beside where every reading stood as long as that is no more than so many numbers
WAYS = "gx", "yx", "hg", "hy"                      # how what came goes with every reading and every joint, moment by moment and by the end: kept beside where every reading stood too
LAGS, SPAN, CALM = 3, 8, 6.                        # so many of its last moves it knows; for so many moments copies go ahead; and what sways a hand lasts so many ticks
DOUBT = 16.                                        # what so many tries have shown of its word counts half
FRESH, SELDOM = 16, 64                             # so many moments after hands were tried out it still goes by what that has shown; and as long as it does better than they, that is done no more seldom than so
SWAYS = (0., 0., .25, .5)                          # how much every copy sways: the first does what was found by trying, the second what the hand would do


def look(x0, sees, hands, brought, over, done, ticks) -> dict:
    """The sums of one look. x0, (readings,): where it was made; sees, (tries, moments, readings): what every hand came to see; hands, (tries, joints), from -1 to 1; brought and over, (tries, moments); done, (tries,);
    ticks, (moments,). In every moment only those count whose life goes on, and the look is over when nobody lives any more; hands that were not lived to their end count nowhere."""
    fine, over = np.asarray(done, bool), np.asarray(over, bool)
    alive = (np.cumsum(over, 1) - over == 0)[fine]
    long = int(alive.any(0).sum())
    alive, over, sees, hands, brought = alive[:, :long], over[fine][:, :long], np.nan_to_num(np.asarray(sees, float)[fine][:, :long]), np.asarray(hands, float)[fine], np.asarray(brought, float)[fine][:, :long]
    x0, ticks, t, many, lived, readings = np.asarray(x0, float), np.asarray(ticks, float)[:long], np.arange(long), alive.sum(0)[:, None], alive.sum(), sees.shape[2]
    each = lambda x: x.sum((0, 1)) / lived                                                     # noqa: E731
    mean = (sees * alive[..., None]).sum(0) / many
    off = (sees - mean) * alive[..., None]
    hand = (hands[:, None] - np.einsum("it,ij->tj", alive, hands) / many) * alive[..., None]   # how every hand differs from the others that still live
    size = np.sqrt((mean ** 2).mean(0) + each(off ** 2)) + 1e-12
    apart = (np.abs(off).max(0) > 1e-5 * size).any(1)                                          # moves wait on their way: nothing is set apart before they arrive
    first = int(apart.argmax()) if apart.any() else long - 1
    after = np.cumsum(np.where(t >= first, ticks, 0))
    span = np.where(t < first, -1, np.clip(np.floor(np.log2(np.maximum(after, 1))), 0, 5).astype(int))
    was = np.concatenate([np.zeros_like(off[:, :1]), off[:, :-1]], 1) * alive[..., None]
    fewer = (off - was).sum(0) / many                                                          # what the mean loses when somebody's life ends is nobody's motion
    speed = (off - was - fewer * alive[..., None]) / ticks[:, None]
    with_, much, turned = np.einsum("itd,itj->tdj", off, hand), (off ** 2).sum(0), (hand ** 2).sum(0)
    quick, fast = np.einsum("itd,itj->tdj", speed, hand), (speed ** 2).sum(0)
    spans, soon = [span == c for c in range(6)], (span >= 0) & (span <= 2)
    s = {"S": np.stack([with_[i].sum(0) for i in spans] + [quick[soon].sum(0)]), "N": np.stack([much[i].sum(0) for i in spans] + [fast[soon].sum(0)]), "M": np.stack([turned[i].sum(0) for i in [*spans, soon]])}
    both = lambda p, q: (p.T @ q, (p ** 2).sum(0), (q ** 2).sum(0))                            # noqa: E731
    early, late, here, goes = (x.reshape(-1, readings) for x in (off[:, soon], off[:, span >= 3], was[:, first + 1:], speed[:, first + 1:]))
    way, move = mean - x0, np.diff(mean, axis=0) + fewer[1:]
    pairs = [both(early, early), both(late, late), both(here, goes), both(way, way), both(way[:-1], move / ticks[1:, None])]
    s.update({k: np.stack([x[i] for x in pairs]) for i, k in enumerate(("R", "Ra", "Rb"))})
    rate, all_ = brought / ticks, (brought * alive).sum(1)
    came, all_ = (rate - (rate * alive).sum(0) / many[:, 0]) * alive, all_ - all_.mean()
    end, turn = off[np.arange(len(off)), alive.sum(1) - 1], hands - hands.mean(0)              # where every hand had come to when its life or the look was over
    end = end - end.mean(0)
    loud, whole, unit = np.sqrt((came ** 2).sum()) + 1e-12, np.sqrt((all_ ** 2).sum()) + 1e-12, lambda a, n: a / (np.sqrt(n) + 1e-12)
    s.update(gx=unit(np.einsum("itd,it->d", off, came) / loud, (off ** 2).sum((0, 1))), yx=unit(end.T @ all_ / whole, (end ** 2).sum(0)),
             hg=unit(np.einsum("itj,it->j", hand, came) / loud, (hand ** 2).sum((0, 1))), hy=unit(turn.T @ all_ / whole, (turn ** 2).sum(0)), dr=way.mean(0) / (np.sqrt((way ** 2).mean(0)) + 1e-12 * size))
    s.update(x1=mean.mean(0), x2=(mean ** 2).mean(0) + each(off ** 2), o2=each(off ** 2), o3=each(off ** 3), o4=each(off ** 4),
             q2=each(speed ** 2 * ticks[:, None]) + (move ** 2 / ticks[1:, None]).sum(0) / max(long - 1, 1))
    s["one"] = np.array([1., *(np.arange(5) == min(first, 4)), over.any(1).mean(), np.log2(ticks.mean()) / 2, float(loud > 1e-9), each((came ** 2)[..., None])[0] + each((rate * alive)[..., None])[0] ** 2])
    for k in WAYS:
        s["P" + k], s["Q" + k] = np.outer(s[k], s["x1"]), s[k] ** 2
    if readings ** 2 * hands.shape[1] <= TURNS:
        s["T"] = np.stack([s["S"][6], s["S"][:6].sum(0)])[..., None] * s["x1"]
    return {k: np.asarray(v, F) for k, v in s.items()}


def tell(s: dict) -> tuple:
    """What is known of every reading, of every joint and of both together, from sums over looks, free of units: what turns round with the sign of a reading and what does not, how it goes with every joint and every other
    reading, what turns round with the sign of a joint, and of all together, how what every joint does to every reading goes with where every reading stands, and where it pays to move which reading
    and which joint; and the units of this visit."""
    readings, joints = s["S"].shape[1:]
    n, s = max(float(s["one"][0]), 1.), {k: np.asarray(v, float) for k, v in s.items()}
    k, x1, x2, o2 = (s[i] / n for i in ("one", "x1", "x2", "o2"))
    size, own, spread, quick = np.sqrt(x2) + 1e-12, np.sqrt(o2), np.sqrt(np.maximum(x2 - x1 ** 2, 0)), np.sqrt(s["q2"] / n)
    live, there, log = (own > 1e-5 * size).astype(float), (size > 1e-9).astype(float), lambda a: np.log(np.maximum(a, 1e-6)) / 3
    tie = np.clip(s["S"] / np.sqrt(s["N"][..., None] * s["M"][:, None] + 1e-30), -1, 1) * live[:, None] * 2
    rel = np.clip(s["R"] / np.sqrt(s["Ra"][..., None] * s["Rb"][:, None] + 1e-30), -1, 1) * live[:, None] * live * 2
    rel = np.concatenate([rel, rel[2:3].transpose(0, 2, 1)])
    odd = np.stack([x1 / size, s["o3"] / n / (own ** 3 + 1e-30) / 2 * live, 2 * s["gx"] / n * live, 2 * s["yx"] / n * live, s["dr"] / n * live, np.sign(x1) * (1 - live)], -1).clip(-3, 3) * there[:, None]
    part = s["N"][:6] / (s["N"][:6].sum(0) + 1e-30) * live                                      # of what never moves there is only noise
    even = np.concatenate([np.stack([log(own / size), log(np.maximum(spread / size, 1e-3)), log(np.maximum(quick * 4 / (spread + 1e-3 * size), 1e-3)), np.minimum(s["o4"] / n / (o2 ** 2 + 1e-30), 12) / 6 - .5, live, there], -1),
                           np.log(np.maximum(part, 1e-5)).T / 4, np.abs(odd)], -1) * there[:, None]
    whole = np.concatenate([[np.log(n) / 2], k[1:9], [np.log(readings) / 4, np.log(joints) / 3, live.mean()]])
    units = {"size": size, "mean": x1, "spread": np.where(live > 0, spread + 1e-3 * size, size), "quick": np.maximum(quick, 1e-3 * size), "live": live, "came": float(np.sqrt(k[9]) + 1e-9)}
    turn = None
    if "T" in s:
        done, beside = np.stack([s["S"][6], s["S"][:6].sum(0)]), [np.stack([s[i][6], s[i][:6].sum(0)]) for i in ("N", "M")]
        turn = (s["T"] - done[..., None] * x1) / np.sqrt(beside[0][..., None] * beside[1][:, None] + 1e-30)[..., None] / units["spread"]
        turn = (2 * np.clip(turn, -1, 1) * n / (n + 3) * (live[:, None, None] * live)).astype(F)
    wide = np.maximum(spread, 1e-3 * size)
    gk, yk, hk, hy = (2 * np.clip((s["P" + i] / n - (s[i] / n)[:, None] * x1) / (np.sqrt(s["Q" + i] / n) + 1e-3)[:, None] / wide, -1, 1) * n / (n + 3) for i in WAYS)
    gk, yk = gk * live[:, None], yk * live[:, None]                                             # what never moves cannot pay
    pays = np.stack([gk, yk, gk.T, yk.T]), np.stack([hk.T, hy.T])
    return (*(x.astype(F) for x in (odd, even, tie, rel, np.stack([2 * s["hg"] / n, 2 * s["hy"] / n], -1), whole, *pays)), turn), units


def last_look(hands: np.ndarray, worth: np.ndarray) -> tuple:
    """What the hand hears of a look: the best of the hands, (joints,); which way every joint should go for more to come, (joints,); and how far the best lies above the others, and whether the look has told anything."""
    ok, joints = np.isfinite(worth), hands.shape[1]
    if ok.sum() < 4 or np.ptp(worth[ok]) < 1e-9:
        return np.zeros(joints), np.zeros(joints), np.zeros(2)
    y, x = worth[ok] - worth[ok].mean(), hands[ok] - hands[ok].mean(0)
    return hands[int(np.where(ok, worth, -np.inf).argmax())], 2 * (x.T @ y) / (np.sqrt((x ** 2).sum(0) * (y ** 2).sum()) + 1e-12), np.array([y.max() / (y.std() + 1e-12) / 2, 1.])


def swish(x: np.ndarray) -> np.ndarray:
    return x / (1 + np.exp(-np.clip(x, -40, 40)))


class Craft:
    """The net, as it was last learned."""

    def __init__(self, weights: dict):
        self.w = {k: np.asarray(v, F) for k, v in weights.items()}
        self.deep = sum(k.startswith("whole.") and k.endswith("weight") for k in self.w)

    def line(self, name: str, x: np.ndarray) -> np.ndarray:
        out = x @ self.w[name + ".weight"].T
        return out + self.w[name + ".bias"] if name + ".bias" in self.w else out

    def reads(self, odd, even, tie, rel, oddj, whole, pays, press, turn) -> tuple:
        """What every reading and every joint is in this body, and what the whole is: (readings, ..), (joints, ..), (..)."""
        (readings, joints), far, line = tie.shape[1:], lambda x, n: np.broadcast_to(x, (n, len(x))), self.line
        two = lambda name, *x: line(name + ".b", swish(line(name + ".a", np.concatenate(x, 1))))   # noqa: E731
        by = lambda how, x, law: np.einsum("kiq,qk->iq", how @ x, self.w[law + ".weight"])         # noqa: E731
        hard, near, back = np.abs(tie), np.abs(rel), tie.transpose(0, 2, 1)
        o, e = line("o0", odd), two("e0", even, hard.mean(2).T, near.mean(2).T, far(whole, readings))
        q, g = line("q0", oddj), two("j0", hard.mean(1).T, np.abs(oddj), far(whole, joints))
        sure, at = np.abs(press), np.arange(readings)
        e = e + line("pe", np.concatenate([np.abs(pays).mean(2), pays[:2, at, at], sure.mean(2)]).T)
        g = g + line("qe", sure.mean(1).T)
        if turn is not None:
            some, bent = self.w["td.0.weight"].shape[0], np.abs(turn)
            e, g = e + line("et", 4 * np.concatenate([bent.mean((2, 3)), bent.mean((1, 2))]).T), g + line("jt", 4 * bent.mean((1, 3)).T)
            as_moved, as_place = turn.reshape(-1, readings), turn.transpose(0, 2, 3, 1).reshape(-1, readings)

        def step(name, e, o, me, mo, a, more=0.):
            """One step of finding out: what is even, and what turns round with the sign."""
            p = line(name + ".o", np.concatenate([o, mo], 1)) + more
            h = swish(line(name + ".e", np.concatenate([e, me, np.abs(p), a], 1)))
            return e + line(name + ".f", h), o + p * line(name + ".g", h)
        for l in range(self.deep):
            a, hears = line(f"whole.{l}", np.concatenate([e.mean(0), g.mean(0)])), lambda name, x: np.tanh(line(f"{name}.{l}", x))    # noqa: B023
            x, y, u, v = hears("fo", o), hears("go", q), hears("fe", e), hears("ge", g)
            mo = np.concatenate([by(tie, y, f"ties.{l}") * joints ** -.5, by(rel, hears("ro", o), f"rels.{l}") * readings ** -.5], 1)
            me = np.concatenate([by(hard, v, f"hard.{l}") / joints, by(near, hears("re", e), f"hardr.{l}") / readings], 1)
            no, ne = by(back, x, f"ties.{l}") * readings ** -.5, by(np.abs(back), u, f"hard.{l}") / readings
            there = line(f"po.{l}", np.concatenate([by(pays, hears("pr", o), f"lr.{l}") * readings ** -.5, by(press, hears("pt", q), f"lt.{l}") * joints ** -.5], 1))
            by_joint = line(f"pj.{l}", by(press.transpose(0, 2, 1), hears("pb", o), f"lb.{l}") * readings ** -.5)
            if turn is not None:                                                                   # what a joint does to a reading, by where another stands: all three hear of it
                i, k, j = hears("td", o), hears("tk", o), hears("tj", q)
                moved, place = (as_moved @ k).reshape(2, readings, joints, some), (as_place @ i).reshape(2, joints, readings, some)
                law = lambda name, x: (x * self.w[f"{name}.{l}.weight"].T[:, None]).sum(0) * (readings * joints) ** -.5     # noqa: B023, E731
                there = there + line(f"tt.{l}", np.concatenate([law("ld", np.einsum("cdjq,jq->cdq", moved, j)), law("lk", np.einsum("cjkq,jq->ckq", place, j))], 1))
                by_joint = by_joint + line(f"ttj.{l}", law("lj", np.einsum("cdjq,dq->cjq", moved, i)))
            (e, o), (g, q) = step(f"turn.{l}", e, o, me, mo, far(a, readings), there), step(f"turnj.{l}", g, q, ne, no, far(a, joints), by_joint)
        return o, q, line("end", np.concatenate([e.mean(0), g.mean(0)]))

    def wired(self, known: tuple) -> dict:
        """All that depends on the body alone, made ready for many moments."""
        o, q, a = self.reads(*known)
        roles, parts = np.split(np.tanh(self.line("role", o)) * len(o) ** -.5, 3, 1), self.line("part", q)
        wide = (parts.shape[1] - 1) // 6
        joint = [parts[:, i * wide:(i + 1) * wide] for i in range(6)]
        return {"roles": roles, "out": joint[0], "hears": [np.tanh(x) * len(q) ** -.5 for x in joint[1:]], "bias": parts[:, -1], "whole": a, "one": 1 + self.line("ga", a), "two": 1 + self.line("gb", a)}

    def does(self, wires: dict, z, w, u, did, more) -> tuple:
        """What it does, (bodies, joints), and what the place is worth to it, (bodies,). z, w, u, (bodies, readings): see Guide.felt; did, (bodies, LAGS + 2, joints): its last moves, the best of the hands that were last tried
        out, and which way every joint should go; more, (bodies, ..)."""
        x = np.concatenate([*(a @ b for a, b in zip((z, w, u), wires["roles"])), *(did[:, i] @ b for i, b in enumerate(wires["hears"])), more, np.broadcast_to(wires["whole"], (len(z), len(wires["whole"])))], 1)
        x = swish(self.line("b", swish(self.line("a", x)) * wires["one"])) * wires["two"]
        return np.tanh(self.line("c", x) @ wires["out"].T + wires["bias"]), self.line("worth", x)[:, 0]


class Trust:
    """How far the word about what a place is worth is to be believed in this visit. Of every hand that was tried out it is known where it had led after half of the way, and what really came after that. As much as its words
    about hands that set out from the same place differ, so much should that differ which comes: if it does, they count in full; where they say nothing about it, only what has really come does."""

    def __init__(self):
        self.sums, self.much = np.zeros(2), 0.

    def hear(self, word: np.ndarray, came: np.ndarray, ticks: float, fine: np.ndarray):
        """word: what was said of the place where each of them had come to, in all that will ever come from there; came: what did come, in so many ticks."""
        if fine.sum() > 1:
            word, came = (x[fine] - x[fine].mean() for x in (word, came))
            self.sums += word @ came, word @ word * (1 - KEEPS ** ticks)
            self.much += fine.sum()

    def __float__(self) -> float:
        return float(np.clip(self.sums[0] / (self.sums[1] + 1e-30), 0, 1) * self.much / (self.much + DOUBT))


def quarters(hand: np.ndarray) -> np.ndarray:
    """Joints go in steps of a quarter."""
    return np.rint(4 * np.clip(hand, -1, 1)) / 4


class Guide:
    """The practised hand in a visit: what it has come to know of this body, and what each of its copies feels. All of them are in one and the same place whenever hands are tried out."""

    def __init__(self, craft: Craft, copies: int, readings: int, joints: int, weigh: tuple, dice):
        """weigh: what a gain and a cost are worth beside each other."""
        self.craft, self.n, self.weigh, self.dice, self.sums, self.seen, self.trust = craft, copies, weigh, dice, None, 0, Trust()
        self.x = self.was = np.zeros((copies, readings))
        self.did, self.came, self.fresh, self.clock, self.dt = np.zeros((copies, LAGS, joints)), np.zeros((copies, CAME)), np.zeros(copies), np.full(copies, dice.random()), 1.
        self.best, self.leans, self.told, self.sway, self.still = np.zeros((copies, joints)), np.zeros((copies, joints)), np.zeros((copies, 2)), dice.normal(size=(copies, joints)), np.zeros((copies, readings))

    def arrive(self, x: np.ndarray):
        """Where it begins."""
        self.x = self.was = np.asarray(x, float)
        self.still, self.seen = self.x ** 2, 1

    def felt(self, x, was, dt, clock, came, fresh, age, still, told) -> tuple:
        """What it is given in a moment: where every reading stands in this visit, how fast it changes, how large it is; and its clock, how long the moment was, what came, whether a life has just begun, and the last look."""
        u = self.units
        live = u["live"] > 0
        z = np.where(live, np.clip((x - u["mean"]) / u["spread"], -5, 5), 0)
        w = np.clip((x - was) / dt ** .5 / u["quick"], -5, 5) * live
        large = np.clip(x / np.where(live, u["size"], still + 1e-12), -3, 3)
        c, n = np.clip(came / u["came"], -5, 5), len(x)
        more = np.stack([np.sin(2 * np.pi * clock), np.cos(2 * np.pi * clock), np.full(n, np.log2(max(dt, 1)) - .7), c[:, 0], c[:, 1], fresh, np.full(n, np.log1p(min(age, 512)) / 6), told[:, 0], told[:, 1]], 1)
        return tuple(a.astype(F) for a in (z, w, large, more))

    def _still(self) -> np.ndarray:
        """How large every reading was in the first moments: the only unit of those that never move."""
        return np.sqrt(self.still / max(min(self.seen, 8), 1))

    def does(self) -> tuple:
        z, w, u, more = self.felt(self.x, self.was, self.dt, self.clock, self.came, self.fresh, self.seen - 1, self._still(), self.told)
        return self.craft.does(self.wires, z, w, u, np.concatenate([self.did, self.best[:, None], self.leans[:, None]], 1).astype(F), more)

    def moves(self) -> np.ndarray:
        """What every copy does next, (copies, joints)."""
        return quarters(self.does()[0] + np.resize(SWAYS, self.n)[:, None] * self.sway)

    def worth(self) -> np.ndarray:
        """What it is worth to stand where every copy has come to, in what a tick may bring, as far as that is to be believed."""
        return float(self.trust) * self.does()[1].astype(float) * self.units["came"] / (1 - KEEPS)

    def see(self, x: np.ndarray, moves: np.ndarray, gain, cost, ticks: float, new: np.ndarray):
        """What has come of it. moves: what every copy has done; new: whose sight is that of another life than the one before."""
        x, brought, keep = np.asarray(x, float), (np.asarray(gain, float) * self.weigh[0] + np.asarray(cost, float) * self.weigh[1]) / ticks, np.exp(-ticks / LATELY)
        self.came = np.where(new[:, None], 0, np.stack([brought, keep * self.came[:, 1] + (1 - keep) * brought], -1))
        self.was, self.x = np.where(new[:, None], x, self.x), x
        self.did = np.concatenate([np.asarray(moves, float)[:, None], self.did[:, :-1]], 1)
        for k in (self.best, self.leans, self.told):
            k[new] = 0
        self.fresh, self.dt, self.clock = new.astype(float), float(ticks), self.clock + ticks / BEAT
        self.sway = (q := np.exp(-ticks / CALM)) * self.sway + (1 - q * q) ** .5 * self.dice.normal(size=self.sway.shape)
        if self.seen < 8:
            self.still = self.still + x ** 2
        self.seen += 1

    def hear(self, sees, hands, gain, cost, over, done, ticks):
        """Hands have been tried out from where all copies stand: see `look`. gain and cost, (tries, moments)."""
        hands, ticks = np.asarray(hands, float), np.asarray(ticks, float)
        gain, cost = (np.nan_to_num(np.asarray(x, float), nan=0., posinf=0., neginf=0.) for x in (gain, cost))    # where a simulation breaks apart, nothing is gained
        brought = gain * self.weigh[0] + cost * self.weigh[1]
        fine = np.asarray(done, bool) & np.isfinite(sees).all((1, 2))
        if fine.sum() < 2:
            return
        one = look(self.x[0], sees, hands, brought, over, fine, ticks)
        self.sums = one if self.sums is None else {k: self.sums[k] + v for k, v in one.items()}
        known, self.units = tell(self.sums)
        self.wires = self.craft.wired(known)
        # what each of them has brought, and what the place is worth where it has led
        before, half = np.concatenate([[0], np.cumsum(ticks)]), len(ticks) // 2
        said, came = self._there(sees, hands, brought, ticks, half), (brought[:, half:] * KEEPS ** (before[half:-1] - before[half])).sum(1)
        self.trust.hear(said, came, before[-1] - before[half], fine & ~np.asarray(over, bool)[:, :half].any(1))
        worth = (brought * KEEPS ** before[:-1]).sum(1) + KEEPS ** before[-1] * self._there(sees, hands, brought, ticks, len(ticks))
        self.best[:], self.leans[:], self.told[:] = last_look(hands, np.where(fine, worth, -np.inf))

    def _there(self, sees, hands, brought, ticks, k: int) -> np.ndarray:
        """What it says of the places where hands that were tried out had led after k moments, (tries,)."""
        n, late = len(hands), np.full(len(hands), self.came[0, 1])
        for t in range(k):
            late = (keep := np.exp(-ticks[t] / LATELY)) * late + (1 - keep) * brought[:, t] / ticks[t]
        end, last = (np.nan_to_num(np.asarray(sees[:, k - i], float)) for i in (1, 2))
        z, w, u, more = self.felt(end, last, float(ticks[k - 1]), np.full(n, self.clock[0] + ticks[:k].sum() / BEAT), np.stack([brought[:, k - 1] / ticks[k - 1], late], 1), np.zeros(n), self.seen - 1,
                                  np.repeat(self._still()[:1], n, 0), np.zeros((n, 2)))
        did = np.concatenate([np.repeat(hands[:, None], LAGS, 1), np.zeros((n, 2, hands.shape[1]))], 1).astype(F)
        return self.craft.does(self.wires, z, w, u, did, more)[1].astype(float) * self.units["came"] / (1 - KEEPS)

    def forget(self):
        """What the last look has shown is too old to go by."""
        for k in (self.best, self.leans, self.told):
            k[:] = 0

    def follow(self, copy: int):
        """All copies go on from where one of them has come to."""
        for k in ("x", "was", "did", "came", "fresh", "clock", "best", "leans", "told", "still"):
            setattr(self, k, np.repeat(getattr(self, k)[copy:copy + 1], self.n, 0))
        self.sway = self.dice.normal(size=self.sway.shape)
