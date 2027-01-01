"""The memory of bodies. A body that has been practised (practice.py) is known again in a visit by how it moves (wires.py), and then its hand leads there, in whatever order the readings and joints have come this time.
Nobody tells which body it is, and nothing decides but what is really brought: many copies of the visit, which nobody watches, move at random for a while, the wires are laid, and hands and wires that could be meant are tried there against one another."""
import copy
import time

import numpy as np

from . import kinds, wires
from .habits import Sheet
from .practice import CAME, F, FADE_, FULL, SOFT, SPAN, WAITS, Body, Hand, changed, foretold, quarters, settled, sway, tasted
from .worlds import Pack, blank

COPIES = 32                                                                                        # so many copies of a visit find out which body it is
MET = COPIES * SPAN                                                                                # and so many moments they really live for it
FEW, KIN = 4, 2                                                                                       # so many pairs of a hand and wires are tried at first, and half of them go on; and so many bodies are looked at closely
PICTURE, STRAY, SURE, PAYS = 10., .5, -.2, 2.                                                                          # how much the picture counts beside what is foreseen; and how much it speaks against a pair that one moves and the other never does
LIKE, OWN, ALL, FIRM_ = 10., .1, .3, 1.                                                                                         # for how many moments, each a new throw, all that was foreseen in one visit counts: its laws are the same in all of them
FIRMS, DOUBTS = np.array([1., 3., 10., 30., 100., 300., 1000., 1e6]), 16                            # for how many moments of a visit all that a law of motion has learned at home may count; and over how many looks it shows whether it is any good
LONG, THOUGHTS, APART, SETTLE = 16, 256, .1, 4                                            # how many moments ahead a body that is known thinks; how many plans at once; how many of them are really tried out, and in how much of what they do these differ; and after how many looks it has to be settled how it is wired
PLANS, HANDS = 6, 16                                                                               # so many plans of either law, and so many hands that are held, may be tried out
NEED, LEAST, BLIND = (12, 10, 9, 8, 7, 5, 4, 3, 2, 1, 1), .3, 12                                   # if what is foreseen of sixteen hands goes with what they bring by 0, .1, .2 .., so many of them, the best by foresight, bring nine tenths of what the best of all brings (reckoned
# with a die); but where it goes with it by less than that, nobody is crossed out by foresight: so many hands are held as they come, beside two plans
MANY_ = 400                                                                                        # so many ways to lay the joints otherwise are looked at in one round
NEAR = 8.                                                                                             # ways that are farther than that behind the best are not tried


def evened(x: np.ndarray) -> np.ndarray:
    """How each of these stands beside the others of its row, in spreads."""
    x = x - x.mean(1, keepdims=True)
    return x / np.maximum(x.std(1, keepdims=True), 1e-9)


class Grown(Body):
    """A law of motion that goes on learning in a visit: its last layer, in closed form, from everything that is really tried out there. How firmly it stands by what it has learned at home shows by itself, for every reading and for what is
    brought alone: as firmly as it would have foreseen best what has come lately, before it heard of it."""
    most = 1000.

    def __init__(self, body: Body):
        self.__dict__.update(body.__dict__)
        n, self.least = body.net.sizes[2] + 1, np.append(np.full(self.D, -FULL), -self.most).astype(F)    # a visit may bring far more than was ever got at home
        self.met, self.off, self.more = np.zeros((n, n)), np.zeros((n, self.D + 1)), np.zeros((n, self.D + 1), F)
        self.ways, self.wrong = np.zeros((len(FIRMS), n, self.D + 1)), np.zeros((len(FIRMS), self.D + 1))    # what it would have learned with either firmness, and how wrong that has lately been

    def foresees(self, told: np.ndarray) -> tuple:
        keep = []
        said = self.net(told, keep) * self.much.astype(F)
        return np.clip(said + keep[-1] @ self.more[:-1] + self.more[-1], self.least, -self.least), self.chance(keep[-1])

    def hears(self, told: np.ndarray, came: np.ndarray):
        """told, came: every single moment as the law is told of it, and what has really come of it."""
        if not len(told):
            return
        keep = []
        off = came - self.net(told, keep) * self.much
        x = np.concatenate([keep[-1], np.ones((len(told), 1))], 1).astype(np.float64)
        self.wrong = .9 * self.wrong + np.stack([((off - x @ way) ** 2).mean(0) for way in self.ways])
        self.met, self.off = .95 * self.met + x.T @ x, .95 * self.off + x.T @ off
        size, to = np.linalg.eigh(self.met)
        learned = to.T @ self.off
        self.ways = np.stack([to @ (learned / (np.maximum(size, 0) + firm)[:, None]) for firm in FIRMS])
        self.more = np.take_along_axis(self.ways, self.wrong.argmin(0)[None, None], 0)[0].astype(F)


class Guide:
    """One way to know a body that is met: which hand and which law of motion from memory are its own, and how it is wired this time. at: which reading of its own each one here is; by: what it has to be taken by; to: which of its joints
    each finger is; way: which way round. By the law it goes through plans in thought; what comes after a plan its judges say."""

    def __init__(self, hand: Hand, body: Body, at: np.ndarray, by: np.ndarray, to: np.ndarray, way: np.ndarray, weigh: tuple, bodies: int, seed: int = 0, wait: int = 0):
        self.hand, self.body, self.at, self.by, self.to, self.way, self.weighs = hand, body, at, by.astype(np.float64), to, way.astype(np.float32), weigh
        self.dice, self.wait = np.random.default_rng([seed, 12]), np.full(bodies, wait)
        self.rest = np.where(self.by == 0, hand.mean[:hand.D][at], 0.)                             # a reading that stands still in this visit tells nothing: it is felt as it usually is
        self.did, self.clock, self.last, self.now, self.came = np.zeros((bodies, WAITS, hand.J), np.float32), np.full(bodies, self.dice.random()), None, None, np.zeros((bodies, CAME))
        self.dt, self.fresh, self.unseen = 1., np.ones(bodies, bool), np.zeros(bodies, bool)       # unseen: who lives another life already and has not seen it yet
        self.plan, self.planned = np.zeros((bodies, LONG, hand.J), np.float32), np.zeros(bodies, bool)    # what it is doing, and whether that was meant for the life that it lives now

    def turned(self, x: np.ndarray, came: np.ndarray) -> np.ndarray:
        """Readings as this visit shows them, (.., readings), as the hand knows them; with what came."""
        own = np.zeros((*x.shape[:-1], self.hand.D))
        own[..., self.at] = x * self.by + self.rest
        return np.concatenate([own, came], -1)

    def own(self, moves: np.ndarray) -> np.ndarray:
        """What the fingers do, (.., fingers), joint by joint of its own."""
        out = np.zeros(moves.shape, np.float32)
        out[..., self.to] = moves * self.way
        return out

    def see(self, x: np.ndarray, moves: np.ndarray | None = None, gain=0., cost=0., dt: float = 1., anew: np.ndarray | None = None, late: np.ndarray | None = None):
        """x: the readings as this visit shows them (bodies, readings); moves: what the fingers have just done; gain, cost: what came of it; dt: how long that took; anew: who lives another life now than at the last sight; late: whose sight has not come yet."""
        fresh = np.ones(len(x), bool) if anew is None else anew | self.unseen
        self.unseen = fresh & (False if late is None else late)
        if moves is not None:
            self.did = np.concatenate([self.own(moves)[:, None], self.did[:, :-1]], 1)
            self.clock, got = self.clock + dt / self.hand.beat, gain * self.weighs[0] + cost * self.weighs[1]
            self.came = tasted(self.came, got, dt, fresh)
            self.plan = np.concatenate([self.plan[:, 1:], self.plan[:, -1:]], 1)
        self.last, self.dt, self.fresh, self.now = self.now, dt, fresh, self.turned(x, self.came)
        i = np.flatnonzero(fresh)
        self.clock[i], self.planned[i] = self.dice.random(), False                                 # copies that are one stay one; and what was still on its way to the world comes there in the new life

    def _before(self) -> np.ndarray:
        return self.now if self.last is None else np.where(self.fresh[:, None], self.now, self.last)

    def _feels(self) -> np.ndarray:
        return self.hand.feel(self.now, (self.now - self._before()) / self.dt ** .5, self.clock, self.did, self.dt, self.wait)

    def moves(self) -> np.ndarray:
        """What it does now, finger by finger: what it has planned, or in a new life what the hand would do."""
        own = self.plan[:, 0]
        if not self.planned.all():
            own = np.where(self.planned[:, None], own, self.hand.moves(self._feels())[1])
        return (own[:, self.to] * self.way).astype(np.float32)

    def think(self, who: np.ndarray, tick: float, held: np.ndarray, many: int) -> np.ndarray:
        """Plans for some of the bodies: the hand's own ways to go on, hands that are held, and the plan that is being carried out with something of it changed. A few of them, (bodies, 2 + many, moments, joints):
        the plan as it is; what the mind would do, held: (bodies, joints); and what thought likes best, no two of them alike."""
        d, m, J, half, some = self.dice, len(who), self.hand.J, THOUGHTS // 2, THOUGHTS // 8
        rest, each = THOUGHTS - half - some, np.arange(m)

        def through(plans: np.ndarray, upto: int, sways: np.ndarray | None = None) -> tuple:
            n = plans.shape[1]
            x, last, did, clock, wait = (np.repeat(v[who], n, 0) for v in (self.now, self._before(), self.did, self.clock, self.wait))
            worth, _, moves = foretold(self.hand, self.body, x, last, did, clock, self.dt, wait, tick, plans.reshape(m * n, LONG, J), np.full(m * n, upto), sways)
            return worth.reshape(m, n), moves.reshape(m, n, LONG, J)

        loud, w = np.append(0., np.geomspace(.05, 1.2, half - 1))[None, :, None, None], d.random((m, half, 1, 1))
        sways = loud * (w * d.normal(size=(m, half, 1, J)) + (1 - w) * d.normal(size=(m, half, LONG, J)))
        a, by_hand = through(np.zeros((m, half, LONG, J), F), 0, sways.reshape(m * half, LONG, J))
        going = np.where(self.planned[who][:, None, None], self.plan[who], by_hand[each, a.argmax(1)])
        still, new = (d.integers(0, 9, (m, some, 1, J)) - 4) / 4, changed(np.repeat(going[:, None], rest, 1), d, LONG)
        still[:, 0, 0], new[:, 0] = quarters(held), going
        b, others = through(np.concatenate([np.repeat(still, LONG, 2), new], 1).astype(F), LONG)
        worth, plans, tries = np.concatenate([a, b], 1), np.concatenate([by_hand, others], 1), np.empty((m, 2 + many, LONG, J), np.float32)
        for i in range(m):
            order, take = np.argsort(-worth[i]), [half + some, half]
            for _ in range(many):                                                                  # the best that is not like any of those taken already
                k = next((k for k in order if ((plans[i, k] != plans[i, take]).mean((1, 2)) > APART).all()), None)
                take.append(int(next(k for k in order if k not in take) if k is None else k))
            tries[i] = plans[i, take]
        return tries

    def foretells(self, who: np.ndarray, tries: np.ndarray, tick: float) -> tuple:
        """What it expects of these plans, (bodies, tries, moments, joints), whoever has thought of them, (bodies, tries); and what of it they would bring themselves."""
        m, many, long, J = tries.shape
        x, last, did, clock, wait = (np.repeat(v[who], many, 0) for v in (self.now, self._before(), self.did, self.clock, self.wait))
        worth, gains, _ = foretold(self.hand, self.body, x, last, did, clock, self.dt, wait, tick, tries.reshape(m * many, long, J), np.full(m * many, long))
        return worth.reshape(m, many), gains.reshape(m, many)

    def hear(self, who: np.ndarray, tries: np.ndarray, sees: np.ndarray, gain: np.ndarray, cost: np.ndarray, over: np.ndarray, done: np.ndarray, ticks: np.ndarray) -> tuple:
        """What has really come of the tries of some bodies; everyone goes on by what brought most. tries: (bodies, tries, moments, joints); sees: the readings after every moment, (tries, moments, bodies, readings); gain, cost, over: what
        every moment brought, and whether a life was over with it, (tries, moments, bodies); done: what was lived to its end, (tries, bodies). What each of them is worth, and what it has brought itself, (tries, bodies)."""
        h, got, (many, long, m) = self.hand, gain * self.weighs[0] + cost * self.weighs[1], gain.shape    # (what came in the tries themselves, and what is worth how much)
        alive, fade = np.cumsum(over, 1) - over == 0, FADE_ ** (np.cumsum(ticks) - ticks)
        worth, came, last = (got / max(h.unit, 1e-9) * fade[:, None] * alive).sum(1), np.repeat(self.came[who][None], many, 0), float(ticks[-1])
        for t in range(long):
            before, came = came, tasted(came, got[:, t], ticks[t], over[:, t].astype(bool))
        now, was = (self.turned(sees[:, k], c).reshape(many * m, -1) for k, c in ((-1, came), (-2, before)))
        did = np.moveaxis(tries, 1, 0)[:, :, ::-1][:, :, :WAITS].reshape(many * m, WAITS, h.J)
        felt, gained = h.feel(now, (now - was) / last ** .5, np.tile(self.clock[who] + ticks.sum() / h.beat, many), did, last, np.tile(self.wait[who], many)), np.where(done, worth, -np.inf)
        worth += np.where(over.any(1), FADE_ ** np.where(alive, ticks[:, None], 0).sum(1) * h.level, FADE_ ** ticks.sum() * h.expects(felt, True).reshape(many, m))
        worth = np.where(done, worth, -np.inf)
        self.plan[who], self.planned[who] = tries[np.arange(m), worth.argmax(0)], True
        return worth, gained

    def lessons(self, who: np.ndarray, tries: np.ndarray, sees: np.ndarray, gain: np.ndarray, cost: np.ndarray, over: np.ndarray, ticks: np.ndarray) -> tuple:
        """Every single moment of the tries as a law of motion is told of it, and what has really come of it, if the body is wired like this; and which readings say anything."""
        h, D, (many, long, m) = self.hand, self.hand.D, gain.shape
        there, dt = np.cumsum(over, 1) == 0, np.append(self.dt, ticks)                             # where a life was over nobody has seen what came of it
        x = np.stack([self._before()[who][:, :D], self.now[who][:, :D]])
        x = np.concatenate([np.broadcast_to(x, (many, *x.shape)), self.turned(sees, np.zeros((*sees.shape[:-1], CAME)))[..., :D]], 1)
        live, quick = h.var[:D] > 1e-8 * (1 + h.mean[:D] ** 2), np.sqrt(np.maximum(h.quick[:D], 1e-12))
        z = np.where(live, np.clip((x[:, 1:-1] - h.mean[:D]) / np.sqrt(np.maximum(h.var[:D], 1e-12)), -FULL, FULL), 0)
        w = np.where(live, np.clip((x[:, 1:] - x[:, :-1]) / dt[:, None, None] ** .5 / quick, -FULL, FULL), 0)
        did = np.concatenate([np.repeat(self.did[who][:, ::-1][None], many, 0), np.moveaxis(tries, 1, 0)], 2)
        goes = np.moveaxis(did, 2, 1)[:, WAITS + np.arange(long) - int(self.wait[0])]
        long_, short = (np.broadcast_to(v[:, None], (many, long, m))[there] for v in (dt[1:], dt[:-1]))
        paid = (gain * self.weighs[0] + cost * self.weighs[1])[there] / long_ / max(h.unit, 1e-9)
        return Body.told(z[there], w[:, :-1][there], goes[there], long_, short), np.concatenate([w[:, 1:][there], paid[:, None]], 1), live

    def misses(self, *what) -> float:
        """How much of what every single moment of the tries has really brought is not foreseen, if the body is wired like this: in logarithms, over all readings; the less the better."""
        told, true, live = self.lessons(*what)
        said, true = self.body.foresees(told)[0], np.clip(true, -FULL, FULL)
        r = (said * true).sum(0) / np.sqrt((said ** 2).sum(0) * (true ** 2).sum(0) + 1e-12)
        return float(np.log(1.01 - np.clip(r[:-1][live], 0, 1) ** 2).sum() + PAYS * np.log(1.01 - np.sign(r[-1]) * r[-1] ** 2))

    def beside(self, body: Body) -> "Guide":
        """The same, with another law of motion."""
        other = copy.copy(self)
        other.body = body
        return other

    def follow(self, rows: np.ndarray):
        """Every body goes on from where another one stands."""
        for k in ("did", "clock", "last", "now", "fresh", "unseen", "came", "plan", "planned"):
            if getattr(self, k) is not None:
                setattr(self, k, getattr(self, k)[rows])


class Still:
    """Hands that are held, as a body tries them out that nobody knows: by the laws that the mind has found for which of them are worth trying (kinds.py, habits.py)."""

    def __init__(self, joints: int, bodies: int, laws: tuple, seed: int, before: tuple | None = None):
        """laws: that of the sheet; what every kind is worth; and how far it counts how far a hand is from those that are tried already (Mind.worth_trying). before: the best hands and the sheet of this visit so far, if there are any."""
        (self.law, self.worth, self.away), (self.kinds, self.sheet) = laws, before or (kinds.Kinds(), Sheet(joints, joints))
        self.dice, self.now, self.age = np.random.default_rng([seed, 16]), np.full((bodies, joints), -1), self.sheet.age    # now: which of them was best the last time

    def _worth(self, k: np.ndarray, far: np.ndarray) -> np.ndarray:
        x = np.log(np.clip(far, 0, 2) + .02) / 2
        return self.worth[k] + x * self.away[0] + x * x * self.away[1] / 2

    def some(self, who: np.ndarray, stands: np.ndarray) -> np.ndarray:
        """The sixteen that two copies of such a body would try out, for each of some bodies, (bodies, HANDS, joints), one of them that which was best the last time; stands: how their joints stand now."""
        d, J, middle, one = self.dice, stands.shape[1], kinds.MIDDLE, np.array([False, True])
        self.last = np.zeros((len(who), HANDS, J), int)
        for b, (i, x) in enumerate(zip(who, stands)):
            now, every = np.rint(x * middle).astype(int) + middle if self.now[i, 0] < 0 else self.now[i], []
            for _ in one:
                chance = np.where((d.random(J) < .25) | (np.arange(J) == d.integers(J)), d.integers(0, kinds.STEPS, J), now)
                out, may = self.kinds.hands(d, now, chance, 1e-3 * d.normal(size=(J, kinds.STEPS)), self.law, self.sheet)
                every.append(out)
            every = np.stack(every)
            self.last[b] = np.take_along_axis(every, self.kinds.pick(d, self._worth, every, may, HANDS // 2, one)[..., None], 1).reshape(HANDS, J)
        return ((self.last - middle) / middle).astype(np.float32)

    def heard(self, who: np.ndarray, which: np.ndarray, brought: np.ndarray):
        """What came of those of them that were tried out: which, (bodies, hands), brought, (hands, bodies)."""
        ok, hands = np.isfinite(brought), np.take_along_axis(self.last, which[..., None], 1)
        self.age += LONG // 2
        told = [(((x[k] - kinds.MIDDLE) / kinds.MIDDLE), y[k]) for x, y, k in zip(hands, brought.T, ok.T) if k.sum() > 1]
        if told:
            self.sheet.heard(self.law, told, self.age)
        if ok.any():
            self.kinds.heard(hands, np.where(ok, brought, -1e9).T)
            self.now[who] = hands[np.arange(len(who)), np.where(ok, brought, -np.inf).argmax(0)]


class Known:
    """A body that has been known again. As long as it may still be wired in more than one way, whatever is tried tells them apart: the one by which it is foreseen best leads. From then on two laws of its motion have a say: the one that it has
    brought from home, and that one going on with learning here. Either makes plans; beside them stand the hands that any body would try out, held. Before anything is tried it is foretold what each of them will bring, and what promises little is
    crossed out: the better it has lately been foretold what the tries bring, the fewer of them are needed. So whoever knows its body has to try little; and where nothing is foreseen all is as if nothing had been known."""

    def __init__(self, guides: list, still: Still):
        self.guides, self.miss, self.settled, self.looks, self.still = guides, np.zeros(len(guides)), False, 0, still
        self.goes, self.more, self.sure = np.zeros(3), 0., 0                                       # how what was foretold goes with what came, over the last looks; how much oftener than by chance plans have brought most; and how often there was something to tell

    def see(self, *args):
        for g in self.guides:
            g.see(*args)

    def moves(self) -> np.ndarray:
        return self.guides[0].moves()

    def knows(self) -> float:
        """How well it has lately been foretold which of the tries bring more, from -1 to 1."""
        return float(self.goes[0] / max((self.goes[1] * self.goes[2]) ** .5, 1e-9))

    def tries(self, who: np.ndarray, tick: float, held: np.ndarray) -> np.ndarray:
        """What some of its bodies will try out now, finger by finger, (bodies, tries, moments, fingers): what goes on; what the mind would do, held; and then plans and hands that are held, half and half, those of which most is foreseen."""
        g, r = self.guides[0], self.knows()
        need = NEED[int(10 * max(r, 0) + .5)]
        plans, hands = (2, BLIND) if r < LEAST else (need - need // 2, max(need // 2, 1))
        stands = np.where(g.planned[who][:, None], g.plan[who, 0][:, g.to] * g.way, held[who])
        every = [x.think(who, tick, g.own(held[who]), PLANS)[:, 2 * i:] for i, x in enumerate(self.guides[:1 + self.settled])]
        every = np.concatenate([*every, np.repeat(g.own(self.still.some(who, stands))[:, :, None], LONG, 2)], 1)
        (says, alone), n = (sum(evened(x) for x in told) for told in zip(*(x.foretells(who, every, tick) for x in self.guides[:1 + self.settled]))), every.shape[1] - HANDS
        self.which = np.argsort(np.tile(np.arange(HANDS) % (HANDS // 2), (len(who), 1)) if r < LEAST else -says[:, n:], 1, kind="stable")[:, :hands]
        take = np.concatenate([np.tile([0, 1], (len(who), 1)), 2 + np.argsort(-says[:, 2:n], 1)[:, :plans], n + self.which], 1)
        self.trying, self.says = np.take_along_axis(every, take[..., None, None], 1), np.take_along_axis(alone, take, 1)
        return self.trying[..., g.to] * g.way

    def hear(self, who: np.ndarray, like: np.ndarray, sees: np.ndarray, gain: np.ndarray, cost: np.ndarray, over: np.ndarray, done: np.ndarray, ticks: np.ndarray) -> bool:
        """What has come of it; like: for every body the first of those that are one with it, who does its trying. Whether it is still known."""
        g, tries, what = self.guides[0], self.trying, (sees[:, :, who], *(x[:, :, who] for x in (gain, cost, over)))
        (_, gained), self.looks = g.hear(who, tries, *what, done[:, who], ticks), self.looks + 1
        lived = (*what[:3], what[3].astype(bool) | ~done[:, None][:, :, who])                      # what was not lived to its end teaches nothing
        g.plan, g.planned = g.plan[like], g.planned[like]
        self.still.heard(who, self.which, gained[-self.which.shape[1]:])
        self.still.now = self.still.now[like]
        whole = np.isfinite(gained).all(0)
        told = whole & (np.where(whole, gained, 0.).std(0) > 1e-9)                                 # those for whom it made a difference. What the judges say of an end has no say here: only what has really come tells whether it is any good
        if told.any():
            x, y, held = evened(self.says[told]), evened(gained.T[told]), self.which.shape[1]
            self.goes, self.sure = .9 * self.goes + [(x * y).mean(), (x * x).mean(), (y * y).mean()], self.sure + 1
            self.more = .9 * self.more + (y[:, 2:].argmax(1) < y.shape[1] - 2 - held).mean() - (1 - held / (y.shape[1] - 2))
        if self.settled:
            self.guides[1].body.hears(*self.guides[1].lessons(who, tries, *lived, ticks)[:2])
            for k in ("plan", "planned", "clock"):
                setattr(self.guides[1], k, getattr(g, k).copy())
            return self.sure < DOUBTS or self.knows() > 0 or self.more > 0
        if len(self.guides) > 1:
            fingers = tries[..., g.to] * g.way
            self.miss = .9 * self.miss + [x.misses(who, x.own(fingers), *lived, ticks) for x in self.guides]
            order = np.argsort(self.miss, kind="stable")
            self.guides, self.miss = [self.guides[i] for i in order], self.miss[order]
            if (new := self.guides[0]) is not g:                                                   # what was begun is carried through; how well it foretells has to show anew
                new.plan, new.planned, self.goes = new.own(g.plan[..., g.to] * g.way), g.planned.copy(), 0 * self.goes
        if self.looks >= SETTLE:
            self.settled, self.guides = True, [self.guides[0], self.guides[0].beside(Grown(self.guides[0].body))]
        return True

    def follow(self, rows: np.ndarray):
        for g in self.guides:
            g.follow(rows)
        self.still.now = self.still.now[rows]


def lead(pack: Pack, bodies: dict, found: list, weigh: tuple, seed: int, laws: tuple, before: tuple | None = None):
    """From now on a body of a visit that is being lived is known. bodies: what is kept of those that it may be; found: in which ways it may be wired, as `known_again` gives them, the likeliest first; laws, before: see Still."""
    def one(i: int, f: dict) -> Guide:
        kept, D, J = bodies[f["body"]], len(f["at"]), pack.joints
        return Guide(Hand(D, J, np.random.default_rng([seed, 14, i]), kept["hand"]), Body(D, J, np.random.default_rng([seed, 15, i]), kept["body"]), f["at"], f["by"], f["to"], f["way"], weigh, pack.n, seed + i, f["wait"])

    pack.guide = Known([one(i, f) for i, f in enumerate(found)], Still(pack.joints, pack.n, laws, seed, before))
    on_its_way = np.take_along_axis(pack.queue, np.broadcast_to(pack.perm[:, None], pack.queue.shape), 2) * pack.turned[:, None]
    for g in pack.guide.guides:
        g.did = g.own(on_its_way)
    pack.guide.see(pack.readings())


class Twin(Pack):
    """Copies of a visit that is being lived elsewhere: the same world, laws, wires and clothes. of: how many worlds there are in that one."""

    def __init__(self, name: str, seed: int, of: int, copies: int = COPIES, pieces: int = 256):
        self.of = of
        super().__init__(name, copies, copies, seed, pieces)

    def _engine(self):
        root, self.root = self.root, (self.root[0], self.of, *self.root[2:])
        try:
            return super()._engine()
        finally:
            self.root = root


class Told:
    """How well what a body does would have been foreseen in the first moments of a visit if it were wired in some way: the readings after every moment, and what it brought. Under the right wires the body is what it was at home."""

    def __init__(self, x: np.ndarray, moves: np.ndarray, over: np.ndarray, dt: np.ndarray, worth: np.ndarray, a: dict, kept: dict, dice: np.random.Generator, many: int = 384):
        """x: sights (moments + 1, copies, readings); moves, worth: what was done in every moment, and what it brought; over, dt: whether a life had ended before a sight, and how long it took until then; a: the picture of it; kept: the body at home."""
        h, home, D, T = kept["hand"], kept["known"], x.shape[2], len(moves)
        self.body, self.unit = Body(D, moves.shape[2], dice, kept["body"]), h["unit"]
        self.sure = 1 / np.maximum(self.body.miss, SOFT)
        self.dice, dead, k = dice, np.cumsum(over, 0), WAITS
        t, c = np.nonzero((dead[k:T] == dead[1:T - k + 1]) & (dead[k:T] == dead[k + 1:T + 1]))
        i = dice.permutation(len(t))[:many]
        t, c = t[i] + k, c[i]
        mean, std, quick = h["mean"][:D].astype(np.float64), np.sqrt(np.maximum(h["var"][:D].astype(np.float64), 1e-12)), np.sqrt(np.maximum(h["quick"][:D].astype(np.float64), 1e-12))
        there, here = h["var"][:D] > 1e-8 * (1 + mean ** 2), a["live"] > 0
        (m, v), usual = home["marks"], home["std"][0][None] / np.maximum(a["std"], 1e-30)[:, None]
        by, take = 1 / (v + (.02 * home["std"][0][:, None]) ** 2 + 1e-12), []
        for way, marks in ((1, a["marks"]), (-1, wires.turned_over(a["marks"]))):                  # by what every reading here would have to be taken to stand where every one there does
            s = (marks[:, None] * m[None] * by[None]).sum(2) / np.maximum((marks[:, None] ** 2 * by[None]).sum(2), 1e-30)
            take.append(way * np.where((s > 0) & ((m ** 2 * by).sum(1) > wires.FIRM)[None] | (s > .1 * usual) & (s < 10 * usual), s, usual))
        take, live, x = np.stack(take, -1), (here[:, None] & there[None])[None, :, :, None], x.astype(np.float64)

        def felt(v: np.ndarray, mean, size: np.ndarray) -> np.ndarray:
            return (np.clip((v[:, :, None, None] * take[None] - mean) / size[None, None, :, None], -FULL, FULL) * live).astype(np.float32)

        self.raw = x[t, c], (x[t, c] - x[t - 1, c]) / dt[t, None] ** .5, (x[t + 1, c] - x[t, c]) / dt[t + 1, None] ** .5
        self.usual, self.moving, self.a, self.known = (mean, std, quick), (here, there), a, home
        self.z, self.w = felt(x[t, c], mean[None, None, :, None], std), felt((x[t, c] - x[t - 1, c]) / dt[t, None] ** .5, 0., quick)    # (moments, readings here, readings there, way round)
        self.stray, self.pair = np.where(here[:, None] & ~there[None], STRAY, 0.), here[:, None] & there[None]    # what moves here never moves there
        will = self.raw[2] / np.maximum((self.raw[2] ** 2).mean(0) ** .5, 1e-30) * here
        self.then = (np.clip(will, -3, 3) / np.maximum((np.clip(will, -3, 3) ** 2).mean(0) ** .5, 1e-9)).astype(np.float32)    # what every reading did next, whatever its unit
        self.moves, self.ticks, self.before = np.stack([moves[t - w, c] for w in range(WAITS)]).astype(np.float32), dt[t + 1], dt[t]
        self.got = np.clip(worth[t, c] / dt[t + 1] / max(self.unit, 1e-9), -FULL, FULL)
        self.paid = (np.clip(self.got / max((self.got ** 2).mean() ** .5, 1e-9), -3, 3) if self.got.std() > 1e-6 else 0 * self.got).astype(np.float32)

    def says(self, P: np.ndarray, sp: np.ndarray, Q: np.ndarray, sq: np.ndarray, wait: np.ndarray, fed: np.ndarray) -> np.ndarray:
        """What this body would do next at home, for each of many ways to be wired: (many, moments, readings there and what it brings). P, sp: (many, readings), Q, sq: (many, joints), wait: how long moves wait; fed: which of its readings are told, (many, readings
        there): the others are taken to stand as usual."""
        many, N, rows = len(P), len(self.ticks), np.arange(P.shape[1])
        inv = np.argsort(P, 1)
        s = np.take_along_axis((sp < 0).astype(int), inv, 1)
        z, w = (v[:, inv, rows[None], s].transpose(1, 0, 2) * fed[:, None] for v in (self.z, self.w))
        u = np.zeros((many, N, Q.shape[1]), np.float32)
        for i in range(many):
            u[i][:, Q[i]] = self.moves[wait[i]] * sq[i]
        said = self.body.net(Body.told(z, w, u, *(np.broadcast_to(v[None], (many, N)) for v in (self.ticks, self.before))).reshape(many * N, -1)).reshape(many, N, -1)
        said = np.clip(said, -3, 3)
        return said / np.sqrt((said ** 2).mean(1, keepdims=True) + 1e-9)

    def shares(self, ways: list) -> tuple:
        """How much of what every reading here did next is not foreseen, in logarithms: by how well the one goes with the other, whatever its unit, (ways, readings here); and the same for what was brought, (ways,)."""
        a, b = [], []
        for i in range(0, len(ways), 32):
            P, sp, Q, sq, wait, fed = (np.stack([np.asarray(w[k]) for w in ways[i:i + 32]]) for k in range(6))
            said = self.says(P, sp, Q, sq, wait, fed)
            r = np.einsum("mnd,nd->md", np.take_along_axis(said, P[:, None], 2), self.then, optimize=True) / len(self.ticks) * sp
            a.append(np.where(self.pair[np.arange(P.shape[1]), P], np.log(1.01 - np.clip(r, 0, 1) ** 2), self.stray[np.arange(P.shape[1]), P]))
            r = said[..., -1] @ self.paid / len(self.ticks)
            b.append(np.log(1.01 - np.sign(r) * r ** 2) if self.paid.any() else 0 * r)                  # where it is the other way round it speaks against
        return np.concatenate(a), np.concatenate(b)

    def fine(self, P: np.ndarray, sp: np.ndarray, Q: np.ndarray, sq: np.ndarray, wait: int, fed: np.ndarray, rounds: int = 12) -> np.ndarray:
        """By what every reading has to be taken. Its marks say it roughly; what the body does next says it better: only in the right units does it do what it is foreseen to do. Step by step from what the marks say, both laid together by how sure they are;
        that a reading would be foreseen best if it were taken for nothing is reckoned in, and so is that in this visit all may answer more or less than at home, as its laws are: where one reading's unit is sure, how much it answers tells the units of the others."""
        (by, firm), (mean, std, quick), (here, there), (x, was, will), net = wires.units(self.a, self.known, P, sp, True, Q, sq, wait), self.usual, self.moving, self.raw, self.body.net
        D, N, live = len(P), len(self.ticks), here & there[P] & (fed[P] > 0)
        start, inv, i = np.log(np.maximum(np.abs(by), 1e-30)), np.argsort(P), np.flatnonzero(live)
        n, u, seen = len(i), np.zeros((N, len(Q)), np.float32), np.append(live[inv], self.got.std() > 1e-6)
        if not n:
            return np.zeros(D)
        u[:, Q] = self.moves[wait] * sq
        K = np.zeros((2 * n + 1, 2 * n + 1))                                                        # how sure we are beforehand: of the units; of how much each reading answers beside the others, and all of them beside home
        K[:n, :n], K[range(n, 2 * n), range(n, 2 * n)], K[-1, -1] = FIRM_ * firm[i][:, i], 1 / OWN ** 2, 1 / ALL ** 2
        (W1, b1), (W2, b2), (W3, b3) = net.weights

        def reckon(p: np.ndarray, heed: np.ndarray | float = 1.) -> tuple:
            now = np.where(live, start, 0.)
            now[i] += p[:n]
            l = sp * np.exp(now) * live                                                                                                                                                          # noqa: E741
            z_, w_, t_ = (x * l - mean[P]) / std[P], was * l / quick[P], will * l / quick[P]
            z, w, t = np.clip(z_, -FULL, FULL) * live, np.clip(w_, -FULL, FULL) * live, t_ * live
            h1 = np.tanh(Body.told(z[:, inv], w[:, inv], u, self.ticks, self.before) @ W1 + b1)
            h2 = np.tanh(h1 @ W2 + b2)
            much, came = self.body.much.copy(), np.concatenate([t[:, inv], self.got[:, None]], 1)
            much[P[i]] *= np.exp(p[n:2 * n] + p[-1])
            said = (h2 @ W3 + b3) * much
            off = said - came
            left = (heed * off ** 2).mean(0) + .01 * (heed * came ** 2).mean(0) + 1e-12
            return LIKE * (np.log(left[seen]).sum() - 2 * now[i].sum()) + p @ K @ p, l, z_, w_, t_, h1, h2, off, left, said, much

        p, damp = np.zeros(2 * n + 1), 1.
        at = reckon(p)
        for _ in range(rounds):
            heed = np.minimum(1., 3 * np.median(np.abs(at[7]), 0) / np.maximum(np.abs(at[7]), 1e-12))                               # a moment that went quite otherwise than all the others counts for less, whatever the unit
            at = reckon(p, heed)
            _, l, z_, w_, t_, h1, h2, off, left, said, much = at                                                                                                                                 # noqa: E741
            dz, dw = np.where(np.abs(z_) < FULL, x * l / std[P], 0.), np.where(np.abs(w_) < FULL, w_, 0.)                                       # what changes if a reading is taken a little more
            d1 = (1 - h1 ** 2)[None] * (dz.T[i, :, None] * W1[P[i]][:, None] + dw.T[i, :, None] * W1[D + P[i]][:, None])
            d = np.zeros((2 * n + 1, N, D + 1))                                                    # (what may be otherwise, moments, what is foreseen)
            d[:n] = (((1 - h2 ** 2)[None] * (d1.astype(F) @ W2)) @ W3) * much
            d[np.arange(n), :, P[i]] -= t_.T[i]
            d[np.arange(n, 2 * n), :, P[i]] = said.T[P[i]]
            d[-1][:, P[i]] = said[:, P[i]]
            by_ = np.sqrt(heed * np.where(seen, LIKE / N / left, 0.))
            d_ = (d * by_[None]).reshape(2 * n + 1, -1)
            H, g = d_ @ d_.T + K, d_ @ (off * by_).ravel() + K @ p
            g[:n] -= LIKE
            for _ in range(6):
                then = p + np.clip(np.linalg.solve(H + damp * np.diag(np.diag(H)), -g), -.7, .7)
                new = reckon(then, heed)
                if new[0] < at[0]:
                    break
                damp *= 4
            if new[0] >= at[0]:
                break
            done, p, at, damp = at[0] - new[0] < .01, then, new, damp / 5
            if done:
                break
        self.answers = p[n:]
        return at[1]

    def grow(self, fit, Q: np.ndarray, sq: np.ndarray, wait: int, d0: float) -> tuple:
        """The readings laid from nothing but the joints: what goes as the moves alone would have it is sure at first, by that more is foreseen, and so on."""
        D, J, rows = len(self.stray), len(Q), np.arange(len(self.stray))
        pic, fed, way = PICTURE * np.stack([fit.lone - 2 * fit.lean, fit.lone + 2 * fit.lean], -1) / d0, np.zeros(D), None
        for n in range(8):
            P, sp = way[:2] if way else (rows, np.ones(D))
            r = np.einsum("nd,ne->de", self.then, self.says(*(np.asarray(v)[None] for v in (P, sp, Q, sq, wait, fed)))[0, :, :-1], optimize=True) / len(self.ticks)
            cost = pic + np.stack([np.where(self.pair, np.log(1.01 - np.clip(x * r, 0, 1) ** 2), self.stray) for x in (1, -1)], -1)
            P2 = wires.pairs(cost.min(-1))
            s2 = np.where(cost[rows, P2].argmin(-1) > 0, -1., 1.)
            if way and np.array_equal(P2, P) and np.array_equal(s2, sp) and n > 3:
                break
            fed = np.zeros(D)
            i = np.where(self.pair[rows, P2], np.log(1.01 - np.clip(s2 * r[rows, P2], 0, 1) ** 2), 0.)
            fed[P2] = i < (3 * SURE if n < 3 else SURE)
            way = P2, s2, Q, sq, wait, fed
            bad, lean = fit.readings(*wires.hard(P2, s2, D), *wires.hard(Q, sq, J))
            pic = PICTURE * np.stack([bad - 2 * lean, bad + 2 * lean], -1) / max(fit.far(P2, s2, Q, sq), 1e-9)
        return way

    def polish(self, fit, way: tuple, d0: float, rounds: int = 40, until: float = np.inf) -> tuple:
        """The picture says roughly how a body is wired; what it does next says it exactly. way: P, sp, Q, sq, wait. Which reading here does what one there was foreseen to do is one matching; two readings or two joints that change places, or turn round,
        are tried one by one; whatever brings picture and foresight nearest together is gone on from, until nothing does. Only readings that go as foreseen are told to the body: one that is taken for another misleads it about all of them.
        How far it is then, and the way, and which readings of the body are told."""
        D, J, rows = len(way[0]), len(way[2]), np.arange(len(way[0]))

        def far(ways: list) -> tuple:
            a, b = self.shares(ways)
            return PICTURE * np.log(np.array([max(fit.far(*w[:4]), 1e-9) for w in ways]) / d0) + a.sum(1) + PAYS * b, a

        def sure(way: tuple, share: np.ndarray) -> tuple:
            fed = np.zeros(D)
            fed[way[0]] = share < SURE
            return (*way[:5], fed)

        way = (*way[:4], int(way[4]), way[5] if len(way) > 5 else np.ones(D))
        now, share = far([way])
        other = sure(way, share[0])
        then, share2 = far([other])
        now, share, way = (float(now[0]), share[0], way) if now[0] <= then[0] else (float(then[0]), share2[0], other)
        for _ in range(rounds):
            P, sp, Q, sq, wait, fed = way
            bad, lean = fit.readings(*wires.hard(P, sp, D), *wires.hard(Q, sq, J))
            pic = PICTURE * np.stack([bad - 2 * lean, bad + 2 * lean], -1) / max(fit.far(P, sp, Q, sq), 1e-9)

            def laid(hands: list) -> list:
                """For each of some ways to lay the joints: what it costs to take a reading here for one there, by what the body is foreseen to do with these joints."""
                m = len(hands)
                said = np.concatenate([self.says(*(np.repeat(v[None], len(h), 0) for v in (P, sp)), *(np.stack([np.asarray(x[k]) for x in h]) for k in range(3)), np.repeat(fed[None], len(h), 0)) for h in (hands[i:i + 32] for i in range(0, m, 32))])[..., :-1]
                r = np.einsum("nd,mne->mde", self.then, said, optimize=True) / len(self.ticks)
                cost = np.stack([np.where(self.pair, np.log(1.01 - np.clip(x * r, 0, 1) ** 2), self.stray) for x in (1, -1)], -1)
                return pic[None] + cost

            cost = laid([(Q, sq, wait)])[0]
            least, at = cost.min(-1), cost[rows, P, (sp < 0).astype(int)]
            P2 = wires.pairs(least)
            ways = [(P2, np.where(cost[rows, P2].argmin(-1) > 0, -1., 1.), Q, sq, wait, fed)]
            swap = least[:, P] + least[:, P].T - at[:, None] - at[None]                             # what is won if i lies where j lies, and j where i does
            i, j = np.triu_indices(D, 1)
            for k in np.argsort(swap[i, j])[:40]:
                P2, s2, a, b = P.copy(), sp.copy(), i[k], j[k]
                P2[[a, b]] = P[[b, a]]
                s2[a], s2[b] = (-1. if cost[x, P2[x]].argmin() else 1. for x in (a, b))
                ways.append((P2, s2, Q, sq, wait, fed))
            for a in np.argsort(cost[rows, P, (sp > 0).astype(int)] - at)[:16]:
                s2 = sp.copy()
                s2[a] = -s2[a]
                ways.append((P, s2, Q, sq, wait, fed))
            f2 = np.zeros(D)
            f2[P] = share < SURE
            ways += [(P, sp, Q, sq, wait, f2), (P, sp, Q, sq, wait, np.ones(D))] + [(P, sp, Q, sq, w, fed) for w in range(WAITS) if w != wait]
            hands = [(Q, np.where(np.arange(J) == a, -sq, sq), wait) for a in range(J)]
            for a in range(J):
                for b in range(a + 1, J):
                    Q2 = Q.copy()
                    Q2[[a, b]] = Q[[b, a]]
                    hands += [(Q2, np.where(np.arange(J) == a, x * sq[b], np.where(np.arange(J) == b, y * sq[a], sq)), wait) for x in (1., -1.) for y in (1., -1.)]
            hands = [hands[k] for k in self.dice.permutation(len(hands))[:MANY_]]                    # a body of forty muscles has thousands of them
            costs = laid(hands)
            order = np.argsort([np.minimum(c.min(-1)[rows, P], c.min((-1, 1))).sum() for c in costs])[:8]
            for k in order:                                                                         # with other joints the readings lie otherwise as well
                P2 = wires.pairs(costs[k].min(-1))
                ways += [(P, sp, *hands[k], fed), (P2, np.where(costs[k][rows, P2].argmin(-1) > 0, -1., 1.), *hands[k], fed)]
            new, share_ = far(ways)
            k = int(new.argmin())
            if new[k] > now - 1e-3 or time.process_time() > until:
                break
            now, way, share = float(new[k]), ways[k], share_[k]
        return now, *way

    def search(self, near: list, fit, seconds: float, d0: float | None = None) -> list:
        """From the ways that the picture has found to those by which what the body does next is foreseen best: each way to lay the joints once, the nearest first. The best of what was found; the readings grown anew from the joints as they lie there and as they
        lie beside; and as long as there is time the best are shaken, some of their readings change places by chance, and all settles again."""
        until, d0, J, D, laid = time.process_time() + seconds, d0 or near[0][0], len(near[0][3]), len(near[0][1]), {}

        def put(way: tuple) -> tuple:
            k = (tuple(way[3]), tuple(way[4]))
            if k not in laid or way[0] < laid[k][0]:
                laid[k] = way
            return way

        first = {}
        for b in self.best(near):
            first.setdefault((tuple(b[3]), tuple(b[4])), b)
        for b in list(first.values())[:6]:
            if laid and time.process_time() > until - seconds / 2:
                break
            put(self.polish(fit, b[1:], d0, until=until))
        done = set()
        for _ in range(3):                                                                          # joints beside the best: two change places, or one turns round
            _, _, _, Q, sq, wait, _ = min(laid.values(), key=lambda x: x[0])
            if (tuple(Q), tuple(sq)) in done or time.process_time() > until - seconds / 3:
                break
            done.add((tuple(Q), tuple(sq)))
            hands = [(Q, sq)] + [(Q, np.where(np.arange(J) == a, -sq, sq)) for a in range(J)]
            for a in range(J):
                for b in range(a + 1, J):
                    Q2 = Q.copy()
                    Q2[[a, b]] = Q[[b, a]]
                    hands += [(Q2, np.where(np.arange(J) == a, x * sq[b], np.where(np.arange(J) == b, y * sq[a], sq))) for x in (1., -1.) for y in (1., -1.)]
            if len(hands) > 40:
                hands = hands[:1] + [hands[1 + k] for k in self.dice.permutation(len(hands) - 1)[:39]]
            grown = [self.grow(fit, *h, wait, d0) for h in hands]
            a, b = self.shares(grown)
            far = PICTURE * np.log(np.array([max(fit.far(*w[:4]), 1e-9) for w in grown]) / d0) + a.sum(1) + PAYS * b
            for k in np.argsort(far)[:4]:
                if time.process_time() < until:
                    put(self.polish(fit, grown[k], d0, until=until))
        for way in sorted(laid.values(), key=lambda x: x[0])[:4]:                                   # where a body could as well be turned, two readings turn round together or change places crosswise: only what it brings tells the one from the other
            for _ in range(3):
                now, P, sp, Q, sq, wait, fed = way
                i, ways = np.flatnonzero(self.pair[np.arange(D), P] & (fed[P] > 0)), []
                for k, a in enumerate(i):
                    for b in i[k + 1:]:
                        s2 = sp.copy()
                        s2[[a, b]] = -s2[[a, b]]
                        ways.append((P, s2, Q, sq, wait, fed))
                        P2 = P.copy()
                        P2[[a, b]] = P[[b, a]]
                        for x in (1., -1.):
                            for y in (1., -1.):
                                s2 = sp.copy()
                                s2[a], s2[b] = x, y
                                ways.append((P2, s2, Q, sq, wait, fed))
                if not ways or time.process_time() > until:
                    break
                if len(ways) > 1600:
                    ways = [ways[k] for k in self.dice.permutation(len(ways))[:1600]]
                a, b = self.shares(ways)
                far = PICTURE * np.log(np.array([max(fit.far(*w[:4]), 1e-9) for w in ways]) / d0) + a.sum(1) + PAYS * b
                if far.min() > now - 1e-3:
                    break
                way = put(self.polish(fit, ways[int(far.argmin())], d0, until=until))
        while time.process_time() < until and D > 3:
            some = sorted(laid.values(), key=lambda x: x[0])[:3]
            way = some[int(self.dice.integers(len(some)))]
            _, P, sp, Q, sq, wait, fed = way
            bad = self.shares([way[1:]])[0][0]
            P, sp, i = P.copy(), sp.copy(), np.argsort(-bad + 2 * self.dice.gumbel(size=D) * (bad.std() + 1e-9))[:int(self.dice.integers(2, 7))]
            P[i], sp[i] = np.roll(P[i], 1), self.dice.choice([-1., 1.], len(i))
            put(self.polish(fit, (P, sp, Q, sq, wait, fed), d0, 12, until))
        return sorted(laid.values(), key=lambda x: x[0])

    def best(self, near: list) -> list:
        """The ways that `wires.find` has found, by how near the picture is laid and by how much of what came would have been foreseen; and how long moves wait."""
        out, D = [], len(near[0][1])
        ways = [(P, sp, Q, sq, w, np.ones(D)) for _, P, sp, Q, sq in near for w in range(WAITS)]
        a, b = self.shares(ways)
        e = (a.sum(1) + PAYS * b).reshape(len(near), WAITS)
        for (d, P, sp, Q, sq), x in zip(near, e):
            out.append((float(PICTURE * np.log(max(d / near[0][0], 1e-9)) + x.min()), P, sp, Q, sq, int(x.argmin())))
        return sorted(out, key=lambda f: f[0])


def known_again(name: str, seed: int, of: int, bodies: dict, weigh: tuple, seconds: float = 8.) -> dict | None:
    """Which body from memory a visit has to do with, and how it is wired: what comes when copies of it move by chance is foreseen by the right one, under the right wires. bodies: those that could be meant, name -> what practice has kept.
    The likeliest ways to know it, the best first, and how many moments that took."""
    began, pack = time.monotonic(), Twin(name, seed, of)
    try:
        J, n = pack.joints, pack.n
        if not J or pack.masks or pack.led or n != COPIES or pack.readings() is None:
            return None
        out, at, dice = blank(n, 256), np.arange(n), np.random.default_rng([seed, 13])
        pack.step(None, out, at)
        D = pack.readings().shape[1]
        bodies = {k: v for k, v in bodies.items() if len(v["hand"]["loud"]) == J and len(v["hand"]["mean"]) == D + CAME}
        if not bodies:
            return None
        luck, met, moves = dice.normal(size=(n, J)), [(pack.readings(), np.zeros(n), np.zeros(n), 1., np.zeros(n, bool))], []

        def live(hand: np.ndarray) -> tuple:
            pack.step(hand, out, at)
            return pack.readings(), out["gain"][:n].copy(), out["cost"][:n].copy(), float(out["dt"][:n].mean()), pack.anew.copy()

        for _ in range(SPAN):
            moves.append(settled(luck))
            met.append(live(moves[-1]))
            luck = sway(luck, met[-1][3], dice)
        x, gain, cost, dt, anew = (np.stack(v) for v in zip(*met))
        worth = gain[1:] * weigh[0] + cost[1:] * weigh[1]
        a, some = wires.picture(x, np.stack(moves), anew, dt, worth), []
        for k, v in bodies.items():
            near = wires.find(a, v["known"], seconds * .4 / len(bodies), seed % 1000, k == name)
            some.append((k, Told(x, np.stack(moves), anew, dt, worth, a, v, dice), near, wires.Fit(a, v["known"], wires.FLOORS[-1], k == name)))
        d0 = min(near[0][0] for _, _, near, _ in some)                                              # all bodies are held against the same picture, and those that come nearest are looked at more closely
        some = sorted(some, key=lambda s: s[1].best(s[2])[0][0] + PICTURE * np.log(s[2][0][0] / d0))[:KIN]
        found = sorted([(e, k, *way) for k, told, near, fit in some for e, *way in told.search(near, fit, seconds * .6 / len(some), d0)], key=lambda f: f[0])
        told = {k: s for k, s, *_ in some}
        return {"found": [{"body": k, "at": P, "by": told[k].fine(P, sp, Q, sq, wait, fed), "to": Q, "way": sq, "wait": int(wait), "far": float(e)} for e, k, P, sp, Q, sq, wait, fed in found[:FEW] if e < found[0][0] + NEAR],
                "lived": SPAN * n, "took": time.monotonic() - began}
    finally:
        pack.close()
