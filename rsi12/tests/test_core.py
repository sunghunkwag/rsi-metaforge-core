"""python -m unittest rsi12.tests.test_core"""
from __future__ import annotations

import itertools
import os
import re
import unittest
from math import comb
from pathlib import Path

import numpy as np

from rsi11 import engine as E, tongue as T
from rsi12 import chain as C, engine as N, improver as I, learn, read, run as R, stats as S, world as W
from rsi12.data import build

HERE = Path(__file__).resolve().parents[1]


def value(text: str, X: np.ndarray) -> np.ndarray:
    """A formula of the data files, worked out without the core."""
    f = {"+": np.add, "-": np.subtract, "*": np.multiply, "/": np.divide, "^": np.power, "neg": np.negative, "exp": np.exp, "ln": np.log, "sqrt": np.sqrt, "sin": np.sin, "cos": np.cos, "tan": np.tan, "tanh": np.tanh, "abs": np.abs, "asin": np.arcsin, "acos": np.arccos}
    st = []
    with np.errstate(all="ignore"):
        for w in text.split():
            if w[0] == "#":
                st.append(np.full(len(X), float(w[1:])))
            elif w in f:
                k = 2 if w in "+-*/^" else 1
                a = st[-k:]
                del st[-k:]
                st.append(f[w](*a))
            else:
                st.append(X[:, int(w)])
    return st[0]


def rule(*nodes, own=1, places=()) -> np.ndarray:
    """A rule written by hand: nodes (op, a, b), the last is the whole. -1: x, -2: G, -3: place a."""
    t = np.zeros((), N.tree_t)
    t["n"], t["root"], t["np"], t["own"] = len(nodes), len(nodes) - 1, len(places), own
    t["place"][:len(places)] = places
    for i, (o, *k) in enumerate(nodes):
        a, b = (list(k) + [0, 0])[:2]
        t["op"][i], t["a"][i], t["b"][i] = o, a, b
        t["on"][i] = o == -2 or (o >= 4 and t["on"][a]) or (o >= 14 and t["on"][b])
    return t


FACTOR = rule((-2,), (-1,), (E.MUL, 0, 1))                                               # G * x
LINE = rule((-2,), (-1,), (E.MUL, 0, 1), (-3, 0), (E.ADD, 2, 3), places=(0,))            # G * x + Q[0]
TERM = rule((-2,), (-3, 0), (E.ADD, 0, 1), own=0, places=(0,))                           # G + Q[0], another variable changes


def knowing(*rules) -> N.Mind:
    n = len(rules)
    rate = np.zeros((1 + n * N.PARTS, N.NCLASS, n + N.NSAY + N.NLOOK))
    rate[:, :, n:n + N.NSAY] = -2.0
    rate[:, :, n + N.NSAY:] = -4.0
    return N.Mind(rules=np.stack(rules), rate=rate)


class Core(unittest.TestCase):
    def test_the_world_is_worked_out_right(self):
        rng = np.random.default_rng(1)
        for name in ("curated", "uncurated"):
            rows = W.rows(name)
            for k in rng.choice(len(rows), 60, replace=False):
                q = rows[k]
                X = rng.uniform(0.5, 3, (3, q["d"]))
                self.assertTrue(np.isfinite(value(q["text"], X)).all())
                r = N.inquire(N.Law(q["text"], q["d"]), N.Mind(), 300, 1)                 # a purse for a few questions
                self.assertGreaterEqual(r["asked"], 16)

    def test_the_laws_of_physics_are_what_rsi11_has(self):
        from rsi11 import laws as L
        rng = np.random.default_rng(3)
        rows = W.rows("physics")
        self.assertEqual(len(rows), 133)
        for q in rows:
            law = L._all()[q["models"][0]]
            X = rng.uniform(q["low"], q["high"], (50, q["d"]))
            a, b = law(X), value(q["text"], X)
            ok = np.isfinite(a)
            self.assertTrue(np.allclose(a[ok], b[ok], rtol=1e-9))

    def test_an_answer_is_a_formula_that_gives_the_quantity(self):
        """What the core says it found, worked out outside of it at new points."""
        rng, found = np.random.default_rng(2), 0
        mind = knowing(FACTOR, LINE, TERM)
        for k in rng.choice(W.curated()["life"], 60, replace=False):
            q = W.rows("curated")[k]
            r = N.inquire(N.Law(q["text"], q["d"]), mind, 200_000, 5, text=True)
            self.assertNotEqual(r["right"], -1)
            if r["right"] == 1:
                X = rng.uniform(0.5, 3, (200, q["d"]))
                y, v = value(q["text"], X), np.broadcast_to(E.value(r["answer"], X), 200)
                self.assertLess(np.median(np.abs(v - y) / np.abs(y).max()), 1e-6)
                found += 1
        self.assertGreater(found, 15)

    def test_a_rule_holds_only_where_it_is_true(self):
        for text, d, right in (("0 1 *", 2, 1), ("0 1 * 2 +", 3, 1), ("0 1 * 2 3 * + 4 -", 5, 1)):
            r = N.inquire(N.Law(text, d), knowing(FACTOR, LINE, TERM), 100_000, 3, text=True)
            self.assertEqual(r["right"], right)
        bent = "0 1 * 2 + 0 0 * #0.0001 * +"                                             # almost a line in x0
        r = N.inquire(N.Law(bent, 3), knowing(LINE), 3_000_000, 3)
        self.assertNotEqual(r["right"], -1)

    def test_the_same_seed_the_same_inquiry(self):
        q = W.rows("curated")[W.curated()["life"][7]]
        a, b = (N.inquire(N.Law(q["text"], q["d"]), N.Mind(), 150_000, 11) for _ in range(2))
        self.assertEqual([a[k] for k in ("right", "units", "asked", "questions")], [b[k] for k in ("right", "units", "asked", "questions")])

    def test_a_purse_is_kept(self):
        for purse in (1_000, 50_000, 400_000):
            for k in W.curated()["life"][:12]:
                q = W.rows("curated")[k]
                r = N.inquire(N.Law(q["text"], q["d"]), N.Mind(), purse, 2)
                self.assertLess(r["units"], purse + 40_000 + 200 * q["d"])                # what was begun is brought to an end, nothing new is begun

    def test_what_was_asked_is_not_paid_twice(self):
        r = N.inquire(N.Law("0 1 * 2 3 * + 4 5 * + 6 7 * +", 8), knowing(FACTOR, LINE), 100_000, 3)
        self.assertEqual(r["right"], 1)
        self.assertGreater(r["again"], 0)
        self.assertLessEqual(r["asked"] // 16 * N.ASK, r["units"])

    def test_a_rule_reads_as_it_was_written(self):
        self.assertEqual([N.show(t) for t in (FACTOR, LINE, TERM)], ["G*x", "(G*x + Q[0])", "(G + Q[0])  (another changes)"])
        self.assertEqual(len({learn.signature(t) for t in (FACTOR, LINE, TERM)}), 3)

    def test_a_study_charges_a_rule_as_if_it_were_alone(self):
        """Two rules that ask for the same things cost the same, whichever is studied first (what one had asked for was free for the next)."""
        other = rule((-2,), (1,), (E.ADD, 1, 0), (-1,), (E.MUL, 2, 3), (-3, 0), (E.ADD, 4, 5), places=(0,))       # (1 + G) * x + Q[0]
        for pair in ((LINE, other), (other, LINE)):
            m = knowing(*pair)
            m.rate[:] = -1e9
            m.rate[:, :, -1] = 0.0
            m.curious, cost = 1.0, []
            for seed in range(60):
                r = N.inquire(N.Law("0 1 * 2 3 * + 4 5 * + 6 +", 7), m, 60_000, seed, record=True)
                cost += [(z[8], z[13]) for z in r["study"] if z[4] >= 0 and z[9] >= 0]
            a, b = np.mean(cost, 0)
            self.assertGreater(len(cost), 10)
            self.assertLess(abs(a / b - 1), 0.25)

    def test_two_variables_that_matter_only_together(self):
        """x0 and x1 come only as x0 + x1: a mind that is told to look for joins finds that, and the answer is right."""
        m = N.Mind()
        m.menu[:] = 0
        m.menu[:, :, [i for i, (kind, p) in enumerate(N.MENU) if kind == 2 and p == (0,)]] = 1
        m.rate[:, :, :N.NSAY] = -6.0
        r = N.inquire(N.Law("0 1 + 2 * exp 3 +", 4), m, 5_000_000, 4, record=True, text=True)
        self.assertEqual(r["right"], 1)
        self.assertIn("Q[x=0, y=(x + y)]", [N.show(t) for t in r["found"]])
        X = np.random.default_rng(1).uniform(0.5, 3, (50, 4))
        self.assertLess(np.abs(E.value(r["answer"], X) / value("0 1 + 2 * exp 3 +", X) - 1).max(), 1e-5)

    def test_a_mind_that_was_written_down_is_the_same_mind(self):
        A = C.explore(N.Mind(), {}, 3e6, 2)
        m = learn.learned(A)
        z = m.pack()
        k = N.Mind.unpack({a: np.array(b) for a, b in z.items()})
        P = W.curated()["screen"][:40]
        a, b = C.examine(m, "curated", P, 100_000), C.examine(k, "curated", P, 100_000)
        self.assertTrue((a[:, :4] == b[:, :4]).all())

    def test_the_mind_of_birth_finds_rules_by_itself(self):
        A = C.explore(N.Mind(), {}, 2e6, 1)
        self.assertGreaterEqual(A.units, 2e6)
        self.assertGreater(len(A.rules), 2)
        m = learn.learned(A)
        self.assertEqual(m.rate.shape, (1 + len(m.rules) * N.PARTS, N.NCLASS, m.acts))
        self.assertTrue(np.allclose(m.menu.sum(2), 1))


class Learning(unittest.TestCase):
    def test_an_archive_keeps_every_study_with_the_same_chance(self):
        was, learn.ROWS = learn.ROWS, 1000
        try:
            total = learn.Archive()
            for k in range(8):
                o = learn.Archive()
                o.study, o.studied, o.rows = [(("a",), np.full((700, 9), float(k), np.float32))], 700, 700
                total.add(o)
        finally:
            learn.ROWS = was
        kept = np.concatenate([m[:, 0] for _, m in total.study])
        self.assertEqual(total.studied, 5600)
        self.assertLess(abs(len(kept) - 1000), 150)
        self.assertLess(np.ptp(np.bincount(kept.astype(int), minlength=8)), 90)

    def test_known_rules_are_studied_but_not_used(self):
        m = C.widened(N.Mind(), {learn.signature(FACTOR): (FACTOR, 1)})
        self.assertEqual(len(m.rules), 1)
        self.assertTrue((m.rate[:, :, 0] < -1e8).all())
        self.assertEqual(m.rate.shape[0], 1 + N.PARTS)

    def test_settings_go_there_and_back(self):
        for s in (I.BIRTH, I.draw(I.BIRTH, 3)):
            back = I.from_scale(I.to_scale(s))
            self.assertTrue(all(abs(back[k] - s[k]) < 1e-6 * max(1, abs(s[k])) for k in s))
        e, l = I.use(I.draw(I.BIRTH, 4, 3.0))
        self.assertEqual(set(e) | set(l), set(I.BIRTH))
        self.assertTrue(all(isinstance(l[k], int) and lo <= l[k] <= hi for k, (lo, hi) in I.WHOLE.items() if k in l))

    def test_an_improver_learns_from_its_notes(self):
        """Notes of tries in which two settings mattered: the step goes there."""
        rng, slope = np.random.default_rng(1), np.zeros(len(I.NAMES))
        slope[I.NAMES.index("doubt")], slope[I.NAMES.index("curious")] = -0.03, 0.02
        z = I.to_scale(I.BIRTH)
        Z = z + rng.normal(0, 0.5, (48, len(z)))
        new = I.to_scale(I.reflect(I.BIRTH, [(Z, Z @ slope + rng.normal(0, 0.005, 48))])) - z
        self.assertAlmostEqual(float(np.linalg.norm(new)), I.STRIDE, places=5)
        self.assertGreater(float(new @ slope), 0.8 * float(np.linalg.norm(slope)))
        self.assertEqual(I.reflect(I.BIRTH, [(np.tile(z, (4, 1)), [0.1] * 4)]), I.BIRTH)


class Tests(unittest.TestCase):
    def test_exact_tests_against_counting(self):
        self.assertAlmostEqual(S.fisher(8, 10, 3, 10), 2 * sum(comb(10, i) * comb(10, 11 - i) for i in range(8, 11)) / comb(20, 11))
        self.assertAlmostEqual(S.fisher(8, 10, 3, 10), S.fisher(3, 10, 8, 10))
        self.assertAlmostEqual(S.mcnemar([1] * 5 + [0], [0] * 5 + [1])["p"], 2 * (6 + 1) / 64)
        self.assertAlmostEqual(S.mcnemar([1] * 5 + [0], [0] * 5 + [1])["p"], S.mcnemar([0] * 5 + [1], [1] * 5 + [0])["p"])
        rng = np.random.default_rng(1)
        for _ in range(3):
            a, b = rng.normal(0.5, 1, 5), rng.normal(0, 1, 5)
            pool, u = np.r_[a, b], (a[:, None] > b[None]).sum()
            hits = [(pool[list(ix)][:, None] > np.delete(pool, list(ix))[None]).sum() >= max(u, 25 - u) for ix in itertools.combinations(range(10), 5)]
            self.assertAlmostEqual(S.rank(a, b)["p"], min(1, 2 * np.mean(hits)))
        self.assertAlmostEqual(S.by_group([1] * 6, "abcdef")["p"], 2 / 64, delta=0.003)

    def test_a_gate_can_fail(self):
        self.assertGreater(S.mcnemar([1, 0, 1, 0], [0, 1, 0, 1])["p"], 0.5)
        self.assertGreater(S.fisher(3, 10, 5, 10), 0.5)


def _chains(**wrong) -> dict:
    """Two chains of five levels in which everything holds, but for what is named: R1_3_S1_once=(p, points) in the first chain."""
    two = lambda p, points=5.0: {"p": p, "first": {"beat": 40 if points > 0 else 5, "of": 96}, "second": {"beat": 10, "of": 96}}
    def cell(gate, g, k, t=None):
        p, points = wrong.get("_".join(map(str, (gate, g, *([t] if t else []), k))), (1e-9, 5.0))
        return {"p": p, "points": points} if gate == "R1" else two(p, points)
    good = lambda: {"R2": {g: {k: two(1e-9) for k in ("before", "more")} for g in range(1, 5)}, "R1": {g: {t: {k: {"p": 1e-9, "points": 5.0} for k in ("before", "once")} for t in ("S1", "S2")} for g in range(2, 6)}}
    first = {"R2": {g: {k: cell("R2", g, k) for k in ("before", "more")} for g in range(1, 5)}, "R1": {g: {t: {k: cell("R1", g, k, t) for k in ("before", "once")} for t in ("S1", "S2")} for g in range(2, 6)}}
    return {1: first, 2: good()}


class Gates(unittest.TestCase):
    def test_three_rounds_in_a_row(self):
        d = read.decide(_chains(), [1, 2, 3, 4])
        self.assertTrue(d["R3"] and d["chains"][1]["rounds in a row"] == 4 and d["tests"] == 32)
        for wrong, row in ((dict(R2_2_more=(0.01, 0)), 2), (dict(R1_3_S1_once=(1e-9, 0.9)), 2), (dict(R1_3_S2_before=(0.06, 5.0)), 2), (dict(R1_5_S1_before=(0.02, 5.0)), 3), (dict(R2_1_before=(0.5, 0)), 3),
                           (dict(R1_4_S2_once=(1e-9, -3.0)), 2), (dict(R2_2_before=(1e-9, -1.0)), 2)):
            d = read.decide(_chains(**wrong), [1, 2, 3, 4])
            self.assertEqual((d["chains"][1]["rounds in a row"], d["chains"][1]["R3"], d["R3"]), (row, row >= 3, row >= 3), wrong)

        d = read.decide(_chains(R1_2_S1_once=(0.9, 0.1)), [2, 3, 4])                     # a round that is not among those of the plan says nothing
        self.assertTrue(d["chains"][1]["R3"] and d["tests"] == 24)

    def test_the_correction_counts_the_earlier_tests(self):
        c, rng = _chains(), np.random.default_rng(1)
        for x in c.values():
            for g in x["R2"].values():
                for k in g:
                    g[k]["p"] = float(10 ** rng.uniform(-6, -1))
        d = read.decide(c, [1, 2, 3, 4])["corrected"]
        p = {f"{s} R2 {g} {k}": x["R2"][g][k]["p"] for s, x in c.items() for g in x["R2"] for k in x["R2"][g]} | {f"{s} R1 {g} {k}": 1e-9 for s in c for g in range(2, 6) for k in ("before", "once")}
        want = S.holm({**{f"earlier {i}": 0.0 for i in range(read.EARLIER)}, **p})
        first = min(p.values())                                  # here the earlier tests stand first and still count in full for the smallest p
        self.assertAlmostEqual(min(d.values()), first * (read.EARLIER + len(p)))
        self.assertTrue(all(d[k] >= want[k]["holm"] - 1e-15 for k in p))

    def test_a_change_by_lot_is_as_large_and_knows_nothing(self):
        found = C.explore(learn.Mind(), {}, 4e6, 3)
        old, new = I.Improver(learn.Mind()), I.Improver(learn.learned(found), I.draw(I.BIRTH, 5))
        self.assertGreater(len(new.mind.rules), 0)
        lot = R.by_lot(old, new, 1)
        self.assertEqual(len(lot.mind.rules), len(new.mind.rules))
        far = lambda a, b: np.linalg.norm(I.to_scale(a.settings) - I.to_scale(b.settings))
        self.assertAlmostEqual(far(old, lot), far(old, new), delta=0.35 * far(old, new))      # settings end at their limits
        same = [learn.signature(a) == learn.signature(b) for a, b in zip(new.mind.rules, lot.mind.rules)]
        self.assertLess(sum(same), max(1, len(same)))
        few = W.curated()["screen"][:20]
        self.assertTrue((C.examine(lot.mind, "curated", few, 2e4)[:, 0] >= -1).all())
        older = R.by_lot(new, I.Improver(learn.learned(found.plus(C.explore(new.mind, found.rules, 4e6, 4))), I.draw(new.settings, 6)), 2)      # an old one that has learnt something itself
        self.assertGreater(C.explore(older.mind, found.rules, 2e5, 5).units, 0)
        tries = C.attempts({"lot": lot, "older": older}, found, [("lot", 1, 1e6, True), ("older", 2, 1e6, True)], few, 2e4)      # and both can make minds out of what they find
        self.assertEqual([r["spent"] >= 1e6 for r in tries], [True, True])

    def test_the_panels_of_a_gate_have_nothing_in_common(self):
        plan = {"pool": "open", "open_exam": 800, "look": [40, 40, 60], "second": [100, 100, 150], "reach": [12, 12, 300], "judge": 400}
        a, b = R.panel(plan, [0, 1])[1], R.panel(plan, 2)[1]
        self.assertEqual((len(a), len(b), len(set(a) & set(b))), (534, 266, 0))
        look, second, judge = R.panels(plan, 1, 2)
        self.assertEqual(len(set(look) | set(second) | set(judge)), 610)
        self.assertFalse((set(look) | set(second) | set(judge)) & (set(a) | set(b)))
        look, second, judge = R.panels(plan, 1, 0)
        self.assertEqual((len(look), len(second), len(set(look) | set(second) | set(judge))), (40, 100, 540))
        d = lambda which: max(W.rows("curated")[int(k)]["d"] for k in which)
        self.assertTrue(d(look) <= 12 and d(second) <= 12 and d(judge) > 100)


class World(unittest.TestCase):
    def test_the_pools(self):
        c = W.curated()
        self.assertFalse(set(c["life"]) & set(c["screen"]))
        of = lambda name: {W.model_of("curated", int(k)) for k in c[name]}
        self.assertFalse(of("life") & of("screen"))
        self.assertEqual(len(c["life"]) + len(c["screen"]), len(W.rows("curated")))

    def test_the_sealed_parts_are_closed(self):
        was = os.environ.pop("RSI12_REGISTERED", None)
        try:
            W.sealed.cache_clear()
            with self.assertRaises(PermissionError):
                W.sealed(0)
        finally:
            if was is not None:
                os.environ["RSI12_REGISTERED"] = was

    def test_no_quantity_stands_on_both_sides(self):
        np.seterr(all="ignore")
        had = {build.signature_of(q["text"], q["d"]) for q in W.rows("curated")}
        new = [build.signature_of(q["text"], q["d"]) for q in W.rows("uncurated")]
        self.assertEqual(len(had), len(W.rows("curated")))
        self.assertEqual(len(set(new)), len(new))
        self.assertFalse(had & set(new))

    def test_no_forbidden_design(self):
        """AGENTS.md, section 9: no attention, no transformers, in no form."""
        word = re.compile("atten" + "tion|trans" + "former|soft" + "max", re.I)
        for f in [*HERE.rglob("*.py"), *HERE.rglob("*.c")]:
            for line in f.read_text().splitlines():
                if word.search(line) and "AGENTS.md" not in line:
                    self.fail(f"{f}: {line}")


if __name__ == "__main__":
    unittest.main()
