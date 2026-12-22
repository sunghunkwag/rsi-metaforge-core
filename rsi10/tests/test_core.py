"""Tests of RSI-10 (RSI-9's, adapted, and those of the frame). They read the train and gate kinds only; one test checks that a life does too.

    python -m unittest rsi10.tests.test_core
"""
from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from rsi10 import engine as E
from rsi10 import exam, world
from rsi10 import life as L
from rsi10.experiments import reading as R

SOME = ("", "0b", "1b0b", "2b1b0b", "l", "s7*0b+", "4b0b4r", "p4%1b", "!", "!0b8/")
FULL = tuple(f"{i}b" for i in range(10)) + tuple(f"{i}b8/" for i in range(10)) + tuple(f"p{i}%" for i in range(2, 10)) + ("p", "s1+", "")     # 31 poor slots
X = [world.stream(k, 0, 0, 2048) for k in world.kinds("train")]


def random_learner(rng):
    slots = [L.random_line(rng, "") for _ in range(int(rng.integers(1, 12)))]
    sels = [L.random_line(rng, "!") for _ in range(int(rng.integers(1, 5)))]
    return tuple(dict.fromkeys(slots)) + tuple(dict.fromkeys(sels))


class Engine(unittest.TestCase):
    def test_every_string_is_a_program(self):
        rng = np.random.default_rng(1)
        for _ in range(60):
            junk = "".join(chr(c) for c in rng.integers(33, 126, 20))
            v = E.bits((junk.replace("!", "").replace("#", ""), "!" + junk, "#" + junk), X[int(rng.integers(len(X)))][:300])
            self.assertTrue(np.isfinite(v) and 0 < v < 300 * 16)

    def test_slot_by_slot_equals_the_whole_learner(self):
        rng = np.random.default_rng(2)
        S = E.Streams(X)
        for g in [SOME, E.BLANK] + [random_learner(rng) for _ in range(6)]:
            whole = np.array([E.bits(g, x) for x in X])
            np.testing.assert_allclose(S.set(g), whole, rtol=1e-6)

    def test_nothing_sees_the_future(self):
        a = X[0].copy()
        b = a.copy()
        b[1000:] = 7
        for g in (SOME, ("l", "d", "0b1bl", "!d9m")):
            la, lb = E.Learner(g), E.Learner(g)
            self.assertEqual(la.read(a[:1000].tobytes()), lb.read(b[:1000].tobytes()))
            Sa, Sb = E.Streams([a]), E.Streams([b])
            for p in E.split(g)[0]:
                np.testing.assert_array_equal(Sa.slot(p)[:8000], Sb.slot(p)[:8000])

    def test_asking_and_writing_change_nothing(self):
        t = "".join("0b1b2b\n1b0bl\n2b\n" for _ in range(30)).encode()
        for g in (SOME, ("0b1bl", "3bd", "s0b+", "!l")):
            one, two = E.Learner(g), E.Learner(g)
            one.read(t), two.read(t)
            a = one.ask(b"0b1b2b\n")
            one.write(20, 5)
            one.write(5, 6, "!")
            self.assertEqual(a, one.ask(b"0b1b2b\n"))
            self.assertEqual(one.read(t), two.read(t))

    def test_a_full_learner_keeps_its_place_too(self):
        """A learner with as many slots as it may have: what it was asked or has written before makes no difference
        to an answer, to what it writes or to how it reads on. (The first registered test's core fails here: PLAN_2.md.)"""
        slots = [f"{i}b" for i in range(10)] + [f"{i}b{i + 1}b" for i in range(9)] + [f"p{i}%" for i in range(2, 8)] + ["0b1b2b", "0b1bl", "s0b+", "0bd", "ps-", "3b5&"]
        slots += [f"{i}b{j}b" for i in range(8) for j in range(i + 2, i + 6)][:32]
        g = tuple(slots) + ("!l", "!s1+", "!0b", "!p3%", "!1b", "!p4%", "!d", "!s") + ("#", "#0b", "#l", "#p2%1b")
        self.assertEqual((len(slots), len(E.split(g)[1]), len(E.refiners(g))), (E.MAX_SLOTS, E.MAX_SELECTORS, E.MAX_REFINERS))
        t = "".join("0b1b2b\n1b0bl\np4%2b\n" for _ in range(30)).encode()
        one, two = E.Learner(g), E.Learner(g)
        one.read(t), two.read(t)
        questions = (b"0b1b2b\n", b"p4%2b\n", b"1b0bl\n", b"%&|^^a\n")
        alone, written = [one.copy().ask(q) for q in questions], one.copy().write(20, 5)
        self.assertEqual(alone, [one.ask(q) for q in questions])
        self.assertEqual(written, one.write(20, 5))
        one.write(5, 6, "!")
        self.assertEqual(alone, [one.ask(q) for q in questions])
        self.assertEqual(one.read(t), two.read(t))

    def test_a_copy_goes_its_own_way(self):
        t = b"0b1b2b\n1b0bl\n" * 20
        one = E.Learner(SOME)
        one.read(t)
        two = one.copy()
        self.assertEqual(one.ask(b"1b0b\n"), two.ask(b"1b0b\n"))
        two.read(b"9b9b9b\n" * 30)
        self.assertNotEqual(one.ask(b"9b9b\n"), two.ask(b"9b9b\n"))
        three = E.Learner(SOME)
        three.read(t)
        self.assertEqual(one.read(t), three.read(t))

    def test_writing_follows_what_was_read(self):
        l = E.Learner(SOME)
        l.read(b"0b1b2b\n3b2b1b\n1b2b\n" * 40)
        lines = l.write(200, 3)
        self.assertEqual(lines, l.write(200, 3))
        self.assertTrue(all(set(x) <= set(E.TOKENS) and len(x) <= E.MAX_LINE for x in lines))
        self.assertGreater(np.mean([x.count("b") * 2 == len(x) for x in lines]), 0.7)
        self.assertLess(l.ask(b"0b1b2b\n"), l.ask(b"%&|^^a\n") / 2)

    def test_meaning_and_shortest_form(self):
        S = E.Streams(X)
        self.assertEqual(S.meaning("0b1b"), S.meaning("1b0b"))              # the same contexts under other names
        self.assertEqual(S.meaning("0b"), S.meaning("0b55*"))
        self.assertNotEqual(S.meaning("0b"), S.meaning("1b"))
        self.assertNotEqual(S.meaning("0b"), S.meaning("!0b"))
        self.assertEqual(S.shorten("0b3+3-7"), "b")                   # an instruction that finds no number reads 0
        for p in ("5&0b:+2/1b", "!0b8/77*"):
            q = S.shorten(p)
            self.assertLessEqual(len(q), len(p))
            self.assertEqual(S.meaning(p), S.meaning(q))

    def test_one_more_line_and_places(self):
        S = E.Streams(X[:4])
        S.set(SOME)
        np.testing.assert_allclose(S.added("3b"), E.Streams(X[:4]).set(E.placed(SOME, "3b", None)), rtol=1e-6)
        np.testing.assert_array_equal(S.added("!1b8/"), E.Streams(X[:4]).set(E.placed(SOME, "!1b8/", None)))
        full = FULL + ("!",)
        S.set(full)
        places = S.places("l", E.CLOSED)
        self.assertEqual([p for p, _ in places], list(range(31)))
        self.assertEqual([p for p, _ in S.places("l")], [None])
        np.testing.assert_array_equal(S.places("l")[0][1], E.Streams(X[:4]).set(E.placed(full, "l", None)))
        np.testing.assert_array_equal(S.added("#0b"), E.Streams(X[:4]).set(E.placed(full, "#0b", None)))
        self.assertEqual(S.places("#0b", E.CLOSED), [])
        np.testing.assert_array_equal(places[3][1], E.Streams(X[:4]).set(E.placed(full, "l", 3)))

    def test_a_trial_is_what_setting_would_be(self):
        S, T = E.Streams(X[:3]), E.Streams(X[:3])
        S.set(SOME)
        before = S.base.copy()
        other = E.placed(E.placed(SOME, "3b2b", 2), "7b", None)
        t = S.trial(other)
        np.testing.assert_array_equal(S.base, before)
        np.testing.assert_array_equal(t["base"], T.set(other))
        S.adopt(t)
        np.testing.assert_array_equal(S.added("9b"), T.added("9b"))
        np.testing.assert_array_equal(S.opinions("7b", 100)[800:1600], E.Streams([X[1][:100]]).slot("7b"))

    def test_the_council_does_its_arithmetic(self):
        """The moves and their values against a plain computation of the best weights of every team."""
        rng = np.random.default_rng(5)
        xs = [world.stream("gate/chess_games", 0)[:3000], world.stream("train/ecg_mit_bih", 0)[:1500]]
        own = list(FULL)
        come = [L.random_line(rng, "") for _ in range(25)] + ["2b1b0b", "l", "p2%", "0b1bl"]
        use, share, moves = 2000, [1.5, 0.5], 4
        S = E.Streams(xs)
        S.set(tuple(own) + ("!", "!0b"))
        T = E.Streams([x[:use] for x in xs])
        cols = [T.slot(p) for p in own + come]
        prices = [2.0 * len(p) for p in own] + [16 + 2.0 * len(p) for p in come]
        got, alone = S.council(cols, prices, len(own), use, share, moves, brief=100, most=31)          # full in RSI-9's frame: who joins makes one leave
        C, stiff, w0, n0 = np.array(cols, dtype=float) / 256, 1 / E.rate_for(31), E.start_weight(31), len(own)
        jobs, at, frm = [], 0, 0
        for k, x in enumerate(xs):
            m = min(len(x), use)
            e, r, y = (v[8 * at:8 * at + 8 * m].astype(float) for v in (S.error, S.room, S.said))
            for b in range(8):
                o = C[:, 8 * frm:8 * frm + 8 * m][:, b::8]
                jobs.append((share[k], (o * r[b::8]) @ o.T + stiff * np.eye(len(C)), o @ (e + r * y)[b::8] + stiff * w0))
            at, frm = at + len(x), frm + m

        def value(team):
            return sum(w * (0.5 * h[team] @ np.linalg.solve(A[np.ix_(team, team)], h[team]) - 0.5 * stiff * w0 ** 2 * len(team)) for w, A, h in jobs) / np.log(2)
        base, team, total, seen = value(list(range(n0))), list(range(n0)), 0.0, set()
        np.testing.assert_allclose(alone, [value(list(range(n0)) + [i]) - base for i in range(n0, len(C))], atol=0.05)
        for joins, leaves, said in got:
            others = [i for i in range(n0, len(C)) if i not in seen and i not in team]
            now = value(team)
            adds = [value(team + [i]) - now - prices[i] for i in others]
            self.assertEqual(joins, others[int(np.argmax(adds))])
            more = team + [joins]
            misses = [value(more) - value([a for a in more if a != j]) - prices[j] for j in team]
            self.assertEqual(leaves, team[int(np.argmin(misses))])
            team, total = [a for a in more if a != leaves], total + max(adds) - min(misses)
            self.assertAlmostEqual(said, total, delta=0.2)
            seen.add(joins)
        self.assertGreaterEqual(len(got), 2)

    def test_the_council_sees_what_a_try_finds(self):
        """The team it agrees on helps nearly as much as it says, and more than any single line."""
        x = world.stream("gate/chess_games", 0)[:8192]
        S = E.Streams([x])
        own = FULL + ("!",)
        base = float(S.set(own)[0])
        come = ["0b1b", "0b1b2b", "1b2b", "0b2b", "l", "0b1bl", "0b1b2bl", "5b0b", "3b2b1b0b"]
        n = len(FULL)
        parts = [S.opinions(p, 8192) for p in FULL] + [S.slot(c) for c in come]
        moves, _ = S.council(parts, [0.0] * n + [16.0] * len(come), n, 8192, [1.0], 5, most=31)
        team, came, gone = L.moved(own, come, moves)
        grown = L.moved(own, come, S.council(parts, [0.0] * n + [16.0] * len(come), n, 8192, [1.0], 5)[0])
        self.assertEqual(len(E.split(grown[0])[0]), n + len(grown[1]) - len(grown[2]))
        saved = base - float(S.trial(team)["base"][0])
        best = max(base - float(b[0]) for c in come for _, b in S.places(c))
        self.assertEqual((len(E.split(team)[0]), len(came)), (n, len(gone)))
        self.assertGreater(saved, best)
        self.assertGreater(saved, 0.4 * moves[-1][2])


class Life(unittest.TestCase):
    CFG = L.Life(days=2, streams=2, wake=L.Wake(work=0.12e9, heard=12, selectors=1),
                 sleep=L.Sleep(day=6, heard=6, moves=3, selectors=2))

    def test_wake_keeps_its_budget_and_only_gains(self):
        x = world.stream("train/table_weather", 1, 0, 4096)
        for mode, author in (("self", SOME), ("hand", None), ("soup", None)):
            rec = L.Record(["0b1b", "1b2b", "!0b8/"] * 5, ["99", "p", "!p"] * 5)
            runs = []
            for _ in range(2):
                w = E.METER.ns
                runs.append(L.wake(L.Improver(mode, author), rec, E.BLANK, x, np.random.default_rng(4), L.Wake(work=0.15e9)))
                self.assertLess(E.METER.ns - w, 0.4e9)
            self.assertEqual(runs[0], runs[1])
            g, kept, dropped, course = runs[0]
            c = [b for _, _, b in course]
            self.assertTrue(all(b <= a for a, b in zip(c[:-1], c[1:])) and c[-1] < c[0])
            slots, sels = E.split(g)
            self.assertTrue(1 <= len(slots) <= E.MAX_SLOTS and 1 <= len(sels) <= E.MAX_SELECTORS)
            self.assertAlmostEqual(c[-1], E.bits(g, x), delta=0.02)
            self.assertEqual(len(rec.kept), 15)                                   # a job does not touch the record it was given

    def test_a_record_of_any_length_can_be_read(self):
        kept, dropped = [f"{i % 10}b{i % 7}b{i % 3}l" for i in range(40000)], ["99", "p9"] * 20000
        imp = L.Improver("self", E.BLANK)
        imp.study(L.Record(kept, dropped))
        room = imp._a._room
        imp.study(L.Record(kept + ["0b"] * 5, dropped))
        self.assertEqual(room - imp._a._room, 15)                                  # what is new, and nothing twice
        self.assertGreater(room, 1 << 19)
        grown = L.Improver("self", E.BLANK)
        for n in range(4000, 40001, 4000):                                          # an author that never changes reads on
            grown.study(L.Record(kept[:n], dropped[:n]))
        self.assertGreater(grown._a._room, 1 << 18)
        self.assertEqual(L.few(list(range(100)), 4), [0, 25, 50, 75])
        self.assertEqual(L.few([1, 2], 4), [1, 2])

    def test_in_the_control_nobody_gives_opinions(self):
        x, calls, real = world.stream("train/code_c", 1, 0, 4096), [], E.Streams.council
        try:
            E.Streams.council = lambda self, *a: calls.append(1) or real(self, *a)
            for council in (True, False):
                calls.clear()
                g, kept, _, course = L.wake(L.Improver("self", SOME), L.Record(["0b1b", "1b2b"] * 9), E.BLANK, x, np.random.default_rng(4),
                                            L.Wake(work=0.15e9, council=council))
                self.assertEqual(bool(calls), council)
                self.assertTrue(kept and course[-1][2] < course[0][2])
        finally:
            E.Streams.council = real

    def test_lives_of_a_seed_share_their_world_and_never_read_sealed_kinds(self):
        seen = {}
        real = world.stream
        try:
            for arm in L.ARMS:
                calls = []

                def spy(kind, *a, **k):
                    calls.append((kind,) + a)
                    return real(kind, *a, **k)
                world.stream = spy
                d = L.live(arm, 5, world, self.CFG, log=lambda s: None)
                seen[arm] = calls
                self.assertEqual(len(d["days"]), 3)
                self.assertEqual(tuple(d["days"][0]["learner"]), E.BLANK)
                learner, rec = L.state(d, 2)
                self.assertEqual((len(rec.kept), len(rec.dropped)), (d["days"][2]["kept"], d["days"][2]["dropped"]))
        finally:
            world.stream = real
        for arm in L.ARMS:
            self.assertEqual(seen[arm], seen["self"])
            self.assertFalse([c for c in seen[arm] if c[0].startswith("sealed/")])
            self.assertFalse([c for c in seen[arm] if c[1] == world.DEV_INSTANCE])

    def test_the_frame_of_an_arm_holds(self):
        """The arm ``fixed`` keeps RSI-9's frame; the others may grow beyond it."""
        cfg = L.Life(days=3, streams=2)
        size = lambda g: (len(E.split(g)[0]), len(E.split(g)[1]), len(E.refiners(g)))
        fixed = [size(d["learner"]) for d in L.live("fixed", 7, world, cfg, log=lambda s: None)["days"]]
        self.assertTrue(all(a <= 31 and b <= 4 and c == 0 for a, b, c in fixed))
        own = [size(d["learner"]) for d in L.live("self", 7, world, cfg, log=lambda s: None)["days"]]
        self.assertTrue(all(a <= E.MAX_SLOTS and b <= E.MAX_SELECTORS and c <= E.MAX_REFINERS for a, b, c in own))

    def test_refiners_measured_line_by_line_equal_the_whole_learner(self):
        """With 63 slots, 8 selectors and 4 refiners the measure of a batch equals the learner read whole; with RSI-9's
        frame it equals RSI-9's engine."""
        import rsi9.engine as E9
        g = tuple(f"{i}b{j}b" for i in range(9) for j in range(i + 1, i + 8))[:63] + ("!", "!0b", "!p4%", "!1b", "!s", "!l", "!2b", "!d") + ("#", "#0b", "#p3%", "#1b0b")
        S = E.Streams(X[:5])
        np.testing.assert_allclose(S.set(g), [E.bits(g, x) for x in X[:5]], rtol=1e-6)
        np.testing.assert_array_equal(E.Streams(X[:5]).set(SOME), E9.Streams(X[:5]).set(SOME))
        np.testing.assert_array_equal(E.Streams(X[:5]).set(FULL + ("!",)), E9.Streams(X[:5]).set(FULL + ("!",)))
        self.assertLess(E.Streams(X[:5]).set(SOME + ("#", "#0b")).sum(), E.Streams(X[:5]).set(SOME).sum() * 1.02)
        full = E.join(E.split(g)[0], E.split(g)[1], E.refiners(g))               # a full frame can still try one more of each sort
        T = E.Streams(X[:2])
        T.set(full)
        for line in ("!p2%", "#1b", "5b"):
            self.assertEqual(len(T.added(line)), 2)

    def test_pools(self):
        pools = [set(k.split("/")[1] for k in world.kinds(p)) for p in ("train", "gate", "sealed")]
        self.assertEqual([len(p) for p in pools], [16, 12, 22])
        self.assertEqual(len(set.union(*pools)), 50)
        for k, v in world.pack().items():
            self.assertEqual(v.shape, (4, 16384), k)

    def test_acquire(self):
        x = world.stream("gate/table_co2", 0, 0, 4096)
        r = exam.acquire(L.Improver("self", SOME), L.Record(), SOME, x, 1, L.Wake(work=0.15e9))
        self.assertLess(r["after"], r["before"])
        d = x.tobytes()
        self.assertAlmostEqual(r["before"] * 2048, E.bits(SOME, x) - E.Learner(SOME).read(d[:2048]), delta=1e-3)


class Reading(unittest.TestCase):
    def test_signs_and_units(self):
        rng = np.random.default_rng(3)
        kinds = [f"k{i // 2:02d}" for i in range(44)]
        t = R.tested(2.0 + rng.normal(0, 1, (8, 44)), kinds)
        self.assertAlmostEqual(t["advantage"], 2.0, delta=0.4)
        self.assertEqual((t["n_kinds"], t["n_lives"], t["lives_positive"]), (22, 8, 8))
        self.assertLess(t["p_kinds"], 1e-4)
        self.assertAlmostEqual(t["p_lives"], 2 / 256)
        null = R.tested(rng.normal(0, 1, (8, 44)), kinds)
        self.assertGreater(null["p_kinds"], 0.01)

    def test_verdict_needs_everything(self):
        good = {"advantage": 1.0, "p_kinds": 1e-5, "p_lives": 0.0078, "cpu": 1.0}
        cases = {"good": good, "sign": {**good, "advantage": -1.0}, "lives": {**good, "p_lives": 0.07}, "cpu": {**good, "cpu": 1.3},
                 "kinds": {**good, "p_kinds": 0.04}}
        out = {n: dict(r) for n, r in cases.items()}
        R.verdicts(out, list(out), {n: r["p_kinds"] for n, r in out.items()} | {"x": 0.5, "y": 0.9})
        self.assertEqual({n: r["holds"] for n, r in out.items()}, {"good": True, "sign": False, "lives": False, "cpu": False, "kinds": False})

    def test_exams_are_read_as_planned(self):
        """Made-up exams of three lives in two parts: a system 10% better than birth and 4% better than
        birth with more computing, an improver that gains 2% with every doubling of its age and another
        that gains half a per cent."""
        def rows(seed, slow):
            for n, (k, i) in enumerate((f"sealed/{c}", i) for c in "abcde" for i in range(2)):
                b = 2.0 + 0.1 * n + 0.01 * seed
                yield k, i, "birth", b, 1.0
                yield k, i, "birth+", b * np.exp(-0.06), 1.25
                yield k, i, "system self", b * np.exp(-0.10), slow
                for d in (0, 4, 8, 16):
                    yield k, i, f"improver self {d}", b * np.exp(-0.02 * np.log2(max(d, 1))), 1.0
                    yield k, i, f"improver other {d}", b * np.exp(-0.005 * np.log2(max(d, 1))), 1.0
        for slow, second, want in ((1.1, "birth", 10.0), (1.3, "birth+", 4.0)):
            with tempfile.TemporaryDirectory() as d:
                for seed in (1, 2, 3):
                    r = [{"kind": k, "instance": i, "job": j, "after": v, "before": v, "cpu": c, "work": 1, "tries": 1} for k, i, j, v, c in rows(seed, slow)]
                    for part in (0, 1):
                        (Path(d) / f"awake_{seed}_{part}.json").write_text(json.dumps({"seed": seed, "days": 16, "rows": r[part::2]}))
                    adv = {"birth": ([2.0] * 4, 1.0), "birth+": ([2.0 * np.exp(-0.01)] * 4, 1.3), "last": ([2.0 * np.exp(-0.03)] * 4, slow)}
                    (Path(d) / f"asleep_{seed}.json").write_text(json.dumps({"kinds": ["a", "a", "b", "b"], "rows": [
                        {"start": "grown", "repeat": 0, "author": a, "bits": b, "cpu": c} for a, (b, c) in adv.items()]}))
                W = R.Awake(Path(d), (1, 2, 3))
                a1 = W.compare("system self", "birth", "birth+")
                self.assertEqual(a1["second"], second)
                self.assertAlmostEqual(a1["advantage"], want)
                self.assertAlmostEqual(a1["as planned"]["cpu"], slow)
                g = W.growth("improver self")
                self.assertEqual(g["ages"], [4, 8, 16])
                self.assertAlmostEqual(g["advantage"], 2.0)
                self.assertEqual([round(t["advantage"], 6) for t in g["steps"]], [2.0, 2.0])
                gap = W.growth("improver self", "improver other")
                self.assertAlmostEqual(gap["advantage"], 1.5)
                b2 = R.asleep(Path(d), (1, 2, 3))
                self.assertAlmostEqual(b2["advantage"], 3.0 if slow < 1.15 else 2.0)
                self.assertAlmostEqual(b2["as planned"]["advantage"], 3.0)

    def test_family_counts_the_earlier_protocols(self):
        self.assertEqual(len(R.earlier_comparisons()), 9)
        nine = E.HERE.parent / "rsi9" / "results"
        self.assertEqual(len(R.earlier_comparisons([nine / "registered/reading.json", nine / "repaired/reading.json"])), 17)


if __name__ == "__main__":
    unittest.main()
