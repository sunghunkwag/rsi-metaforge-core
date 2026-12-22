"""Tests of RSI-11: ``python -m unittest rsi11.tests.test_core``."""
from __future__ import annotations

import os
import unittest
from unittest import mock

import numpy as np

from rsi11 import engine as E, inquiry as Q, laws as L, life as V, passive, read, run, tongue as T

RNG = np.random.default_rng(0)
F = E._F


def lists(*shape, lo=0.2, hi=0.9):
    return np.random.default_rng(3).uniform(lo, hi, size=(*shape, E.P)).astype(np.float32)


class Lists(unittest.TestCase):
    """The elementary operations on lists of values, and their undoing."""

    def test_operations(self):
        import ctypes
        p = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        a, b = lists(2)
        for op in range(4, 18):
            r = np.zeros(E.P, np.float32)
            E.lib().seek_apply(op, p(a), p(b), p(r))
            want = F[op](a.astype(float)) if E.ARITY[op] == 1 else F[op](a.astype(float), b.astype(float))
            np.testing.assert_allclose(r, want, rtol=3e-6, atol=3e-7, err_msg=E.SYMBOLS[op])

    def test_undoing(self):
        import ctypes
        p = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        a, b = lists(2)
        for op in range(4, 18):
            for place in range(E.ARITY[op]):
                r, back = np.zeros(E.P, np.float32), np.zeros(E.P, np.float32)
                x, y = (a, b) if place == 0 else (b, a)
                E.lib().seek_apply(op, p(x), p(y), p(r))
                E.lib().seek_undo(op, place, p(r), p(b), p(back))
                np.testing.assert_allclose(back, a, rtol=2e-5, atol=2e-6, err_msg=f"{E.SYMBOLS[op]} place {place}")


class Texts(unittest.TestCase):
    def test_a_sentence_read_as_text_has_the_same_values(self):
        rng = np.random.default_rng(5)

        def some(depth):
            kind = rng.integers(5)
            if depth == 0 or kind == 0:
                return ("x", int(rng.integers(3)))
            if kind == 1:
                return ("line", *(float(v) for v in ((-1.5, 0.0), (2.0, 0.0), (1.0, 0.5), (0.25, -3.0))[rng.integers(4)]), some(depth - 1))
            op = int(rng.integers(4, 18))
            return (op, *(some(depth - 1) for _ in range(E.ARITY[op])))
        X, names = rng.uniform(0.3, 1.7, (50, 3)), {**L.NAMES, "x1": 0, "x2": 0, "x3": 0}
        for _ in range(3000):
            t = some(4)
            with np.errstate(all="ignore"):
                v = E.value(t, X)
                w = eval(E.write(t).replace("^", "**"), {"__builtins__": {}, **names, "x1": X[:, 0], "x2": X[:, 1], "x3": X[:, 2]})
            np.testing.assert_allclose(w, v, rtol=1e-8, atol=1e-8, err_msg=E.write(t))


class Search(unittest.TestCase):
    def setUp(self):
        self.t = T.birth()
        self.X = np.random.default_rng(0).uniform(1, 3, (96, 3))

    def seek(self, y, X=None, units=3_000_000, **more):
        X = self.X if X is None else X
        r = E.seek(self.t.compiled(X.shape[1] - len(more.get("about", ())), len(more.get("about", ()))), X, y, units, **more)
        if r["found"]:
            r["tree"] = E.tree_of(r["said"], E.ARITY, r["line"], X.shape[1] - len(more.get("about", ())))
        return r

    def test_finds_and_gives_the_values(self):
        x, y, z = self.X.T
        for law in (2.5 * x * y / z, np.sqrt(x * x + y * z), np.exp(-x / y) * z, z / (1 + np.exp(x - y))):
            r = self.seek(law)
            self.assertTrue(r["found"])
            np.testing.assert_allclose(E.value(r["tree"], self.X), law, rtol=1e-6)

    def test_every_variable_is_mentioned_or_nothing_is_said(self):
        self.assertFalse(self.seek(self.X[:, 0] * 2, units=20_000)["found"])

    def test_words(self):
        x, y, z = self.X.T
        w = np.sin(y) / z
        r = self.seek(np.sqrt(x * w ** 2 + 3.3), np.column_stack([self.X, w]), about=[0b110])
        self.assertTrue(r["found"])
        self.assertEqual(Q.mentions(r["tree"]), {0})

    def test_open_numbers(self):
        """The two numbers of the line may differ from group to group; without groups the same table is no law."""
        g = Q.GROUP
        x = RNG.uniform(1, 3, len(g))
        a, b = RNG.uniform(1, 3, (2, 8))
        y = a[g] * np.log(x) + b[g]
        self.assertTrue(self.seek(y, x[:, None], group=g)["found"])
        self.assertFalse(self.seek(y, x[:, None], units=20_000)["found"])

    def test_the_count_is_the_same_twice(self):
        y = np.exp(-self.X[:, 0]) * self.X[:, 1] + self.X[:, 2]
        self.assertEqual(self.seek(y)["units"], self.seek(y)["units"])


class Tongues(unittest.TestCase):
    x, y, w = ("x", 0), ("x", 1), ("w", 0)

    def test_what_recurs_gets_a_name_and_keeps_its_meaning(self):
        law = lambda a, b: (E.DIV, a, (E.ADD, a, b))              # a / (a + b)
        trees = [((E.MUL, ("x", 2), law(self.x, self.y)), 3, 0)] * 30 + [(law((E.MUL, self.x, self.y), ("x", 2)), 3, 0)] * 30 + [((E.MUL, self.x, self.y), 2, 0)] * 10
        t = T.learn(trees)
        self.assertGreater(len(t.bodies), 0)
        k = E.NPRIM
        kids = [self.x, self.y, ("x", 2), ("x", 3)][:t.arity(k)]
        self.assertTrue(all(s < E.NPRIM for s in _symbols(t.expand((k, *kids)))))

    def test_costs_are_a_code(self):
        t = T.learn([((E.MUL, self.x, (8, self.y)), 2, 0)] * 20)
        for (p, s), row in t.cost.items():
            self.assertAlmostEqual(sum(2.0 ** -b for c, b in row.items() if c != E.WORD), 1.0, delta=0.02)

    def test_a_word_shares_the_chance_of_a_variable(self):
        """What a tongue learnt where there were no words says nothing about words."""
        t = T.learn([((E.MUL, self.x, self.y), 2, 0)] * 20)
        with_words, without = t.compiled(2, 1), t.compiled(2, 0)
        self.assertEqual(int(without["cost"][0, E.MUL, 0, E.WORD]), 0)
        self.assertEqual(int(with_words["cost"][0, E.MUL, 0, E.WORD]), int(with_words["cost"][0, E.MUL, 0, E.VAR]))


def _symbols(t):
    return [t[0]] * (t[0] != "x") + [s for k in t[1:] if isinstance(k, tuple) for s in _symbols(k)]


class Inquiries(unittest.TestCase):
    ranges = np.array([[1.0, 3.0]] * 5)
    product = staticmethod(lambda X: X[:, 0] * X[:, 1] / (X[:, 2] + X[:, 1]) * X[:, 3] / X[:, 4])
    law = staticmethod(lambda X: X[:, 0] * X[:, 1] / (X[:, 2] + X[:, 1]) * X[:, 3] + X[:, 4])

    def ask(self, way, units, law=None):
        q = Q.Inquiry(T.birth(), way, 1)
        with np.errstate(all="ignore"):
            return q, q.law(law or self.law, self.ranges, units)

    def test_parts_make_a_law_reachable(self):
        X = np.random.default_rng(1).uniform(1, 3, (50, 5))
        for way, law in ((run.HAND, self.product), (run.READY, self.law)):
            q, t = self.ask(way, 1_000_000, law)
            self.assertIsNotNone(t)
            np.testing.assert_allclose(E.value(t, X), law(X), rtol=1e-6)
            self.assertGreater(len(q.sentences), 1)
            self.assertIsNone(self.ask(Q.BIRTH, 1_000_000, law)[1])

    def test_the_purse_holds(self):
        for way in (Q.BIRTH, run.HAND):
            q, _ = self.ask(way, 50_000)
            self.assertLess(q.spent, 50_000 + Q.SEARCH + 40 * Q.ASK)

    def test_values_stay_inside_the_ranges(self):
        seen = []
        way = tuple((1, kind, ("one", "high", "here"), (), 8, 0, 9) for kind in (Q.HOLD, *Q.MOVES)) + Q.BIRTH
        def ask(X):
            seen.append((X.min(), X.max()))
            return self.law(X)
        with np.errstate(all="ignore"):
            Q.Inquiry(T.birth(), way, 1).law(ask, self.ranges, 200_000)
        self.assertGreaterEqual(min(s[0] for s in seen), 1.0)
        self.assertLessEqual(max(s[1] for s in seen), 3.0)


class Laws(unittest.TestCase):
    def test_the_sealed_half_is_refused(self):
        with mock.patch.dict(os.environ, {"RSI11_REGISTERED": ""}):
            with self.assertRaises(PermissionError):
                L.pool("sealed")

    def test_halves_follow_from_the_names(self):
        from rsi11.data.build import half
        for x in L._all().values():
            self.assertEqual(x.half, half(x.collection, x.name))

    def test_a_life_has_open_rate_laws_around_it(self):
        world = V.world_of(1, 0.8)
        self.assertTrue(all(L._all()[k].half == "open" and L._all()[k].collection == "biology" for k in world))
        self.assertNotEqual(world, V.world_of(2, 0.8))


class Lives(unittest.TestCase):
    def test_a_life_follows_from_its_arguments(self):
        s = V.Setting(units=20_000, steps=8, sample=(4, 8), follow=(8, 10), share=0.05)
        a, b = (V.live(3, 2, "self", s, say=lambda *_: None) for _ in range(2))
        self.assertEqual([(m["laws"], m["ways"], m["known"], m["mind"].way) for m in a], [(m["laws"], m["ways"], m["known"], m["mind"].way) for m in b])
        self.assertGreater(a[-1]["known"], 0)

    def test_memory_does_not_grow_with_the_number_of_tongues(self):
        """A life uses a hundred tongues and more; a process that kept what it worked out about each of them used up a machine's memory."""
        V._CACHE.clear()
        for i in range(12):
            V._worked_out(("test", i))["x"] = i
        self.assertLessEqual(len(V._CACHE), 3)
        self.assertEqual(V._worked_out(("test", 11))["x"], 11)
        V._CACHE.clear()

    def test_steps_are_well_formed(self):
        rng = np.random.default_rng(0)
        for _ in range(300):
            k, kind, inner, outer, b, share, n = V.changed(V.a_step(rng), rng)
            self.assertIn(kind, (Q.HOLD, *Q.MOVES))              # never the ready-made step
            self.assertTrue(0 <= k <= 4 and 6 <= b <= 24 and 0 <= share <= 3 and n >= 1 and set(inner) | set(outer) <= set(Q.PLACES))


class Readings(unittest.TestCase):
    inf = float("inf")

    def test_an_advantage_and_its_two_tests(self):
        laws = [f"l{i}" for i in range(40)]
        good = [{k: 1e4 if i < 30 else self.inf for i, k in enumerate(laws)} for _ in range(8)]
        poor = [{k: 1e4 if i < 10 else self.inf for i, k in enumerate(laws)} for _ in range(8)]
        r = read.compare(good, poor)
        self.assertEqual((r["advantage"], r["first"], r["second"]), (50.0, 75.0, 25.0))
        self.assertLess(r["p_laws"], 1e-4)
        self.assertEqual(r["p_lives"], 2 / 256)
        self.assertEqual(read.compare(good, poor, ratio=200.0)["first"], 0.0)       # dearer exams: a smaller purse

    def test_how_many_times_the_units(self):
        grown, born = {k: 5e4 for k in "abcd"} | {"e": self.inf}, {"a": 1e4, "b": 1e6, "c": 3e6, "d": 2e7, "e": self.inf}
        self.assertEqual(read.multiplier(grown, born), {"finds": 80.0, "times": 200.0})
        self.assertIsNone(read.multiplier({k: 1e4 for k in "abcde"}, born)["times"])

    def test_a_tongue_is_the_same_after_writing_it_down(self):
        import json
        t = T.learn([((E.MUL, ("w", 0), (E.ADD, ("x", 0), ("x", 1))), 2, 1)] * 20 + [((E.DIV, ("x", 0), ("x", 1)), 2, 0)] * 20)
        back = passive.load(json.loads(json.dumps(run.record(V.Mind(t)))))
        for words in (0, 2):
            a, b = t.compiled(3, words), back.compiled(3, words)
            self.assertEqual(a.tobytes(), b.tobytes())


if __name__ == "__main__":
    unittest.main()
