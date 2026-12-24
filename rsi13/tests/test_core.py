"""python -m unittest rsi13.tests.test_core"""
from __future__ import annotations

import itertools
import os
import pickle
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from rsi11 import engine as E
from rsi13 import chain as C, engine as N, improver as I, learn, memory as Y, read, recheck, run as R, world as W

HERE = Path(__file__).resolve().parents[1]
RATE = "0 1 * 2 3 * 4 5 * 6 / - * 7 8 * / #1 2 7 / + #1 3 8 / + * #1 4 9 / + #1 5 10 / + * + #1 - /"      # a reversible rate law of 11 variables; places 2 and 3, 4 and 5 are twins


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


def renamed(text: str, to) -> str:
    """The same formula with other names: variable j becomes to[j]."""
    return " ".join(str(to[int(w)]) if w[0].isdigit() else w for w in text.split())


def rule(*nodes, own=1, places=()) -> np.ndarray:
    """A rule written by hand: nodes (op, a, b), the last is the whole. -1: x, -2: G, -3: place a."""
    t = np.zeros((), N.tree_t)
    t["n"], t["root"], t["root2"], t["np"], t["own"] = len(nodes), len(nodes) - 1, -1, len(places), own
    t["place"][:len(places)] = places
    for i, (o, *k) in enumerate(nodes):
        a, b = (list(k) + [0, 0])[:2]
        t["op"][i], t["a"][i], t["b"][i] = o, a, b
        t["on"][i] = o == -2 or (o >= 4 and t["on"][a]) or (o >= 14 and t["on"][b])
    return t


FACTOR = rule((-2,), (-1,), (E.MUL, 0, 1))                                               # G * x
LINE = rule((-2,), (-1,), (E.MUL, 0, 1), (-3, 0), (E.ADD, 2, 3), places=(0,))            # G * x + Q[0]
TERM = rule((-2,), (-3, 0), (E.ADD, 0, 1), own=0, places=(0,))                           # G + Q[0], another variable changes


def knowing(*rules, wholes=(None, None)) -> N.Mind:
    n = len(rules)
    rate = np.zeros((1 + n * N.PARTS, N.NCLASS, n + N.NSEEK))
    rate[:, :, n:n + N.NSAY] = -2.0
    rate[:, :, n + N.NSAY:] = -4.0
    return N.Mind(None, np.stack(rules) if rules else None, wholes, rate=rate)


def looking(*kinds) -> N.Mind:
    """A mind of birth that takes only looks of these kinds."""
    m = N.Mind()
    m.menu[:, :, [i for i, (kind, _) in enumerate(N.MENU) if kind not in kinds]] = 0
    m.menu /= m.menu.sum(2, keepdims=True)
    m.rate[:, :, :N.NSAY] = -6.0
    return m


def form(text: str, d: int) -> np.ndarray:
    """A formula of the data files as a form (only +, -, *, /, whole powers left out)."""
    op = {"+": E.ADD, "-": E.SUB, "*": E.MUL, "/": E.DIV, "neg": 4, "exp": 8, "ln": 9, "sqrt": 7}
    z, st = [], []
    for w in text.split():
        if w[0] == "#":
            z.append((-5, 0, 0, float(w[1:])))
        elif w in op:
            b = st.pop() if op[w] >= E.ADD else 0
            z.append((op[w], st.pop(), b, 0))
        else:
            z.append((-1, int(w), 0, 0))
        st.append(len(z) - 1)
    return Y.make(d, st[0], np.array(z, float))


def remembering(*texts) -> Y.Memory:
    m = Y.Memory()
    for t, d in texts:
        b = form(t, d)
        m._put(Y.alike(b), [b, 1e5, 1, 0])
    return m


class Core(unittest.TestCase):
    def test_an_answer_is_a_formula_that_gives_the_quantity(self):
        """What the core says it found, worked out outside of it at new points: by a mind that knows no form, and by one that knows many."""
        A = C.explore(N.Mind(), learn.Archive(), 6e6, 5)
        rng, known = np.random.default_rng(2), 0
        for mind in (knowing(FACTOR, LINE, TERM), knowing(FACTOR, LINE, TERM, wholes=(A.memory.packed(), None))):
            found = 0
            for k in rng.choice(W.life(), 50, replace=False):
                q = W.rows("curated")[k]
                r = N.inquire(N.Law(q["text"], q["d"]), mind, 200_000, 5, text=True, record=True)
                known += len(r["recalled"])
                if r["right"] == 1:
                    X = rng.uniform(0.5, 3, (200, q["d"]))
                    y, v = value(q["text"], X), np.broadcast_to(E.value(r["answer"], X), 200)
                    self.assertLess(np.median(np.abs(v - y) / np.abs(y).max()), 1e-6)
                    found += 1
            self.assertGreater(found, 15)
        self.assertGreater(known, 20)

    def test_the_same_seed_the_same_inquiry(self):
        q = W.rows("curated")[W.life()[7]]
        a, b = (N.inquire(N.Law(q["text"], q["d"]), N.Mind(), 150_000, 11) for _ in range(2))
        self.assertEqual([a[k] for k in ("right", "units", "asked", "questions")], [b[k] for k in ("right", "units", "asked", "questions")])

    def test_a_purse_is_kept(self):
        for purse in (1_000, 50_000, 400_000):
            for k in W.life()[:12]:
                q = W.rows("curated")[k]
                r = N.inquire(N.Law(q["text"], q["d"]), N.Mind(), purse, 2)
                self.assertLess(r["units"], purse + 40_000 + 200 * q["d"])                # what was begun is brought to an end, nothing new is begun

    def test_which_variables_matter(self):
        """Variables that cancel out are found out not to matter, among few and among many."""
        for n in (3, 20, 120):
            text = "0 " + " ".join(f"{j} {j} - +" for j in range(1, n)) + f" {n} +"      # x0 + (x1 - x1) + .. + xn
            r = N.inquire(N.Law(text, n + 1), knowing(TERM), 100_000, 1)
            self.assertEqual((r["right"], r["variables"]), (1, 2))

    def test_questions_that_belong_together_share_what_they_ask(self):
        """A sum of 24 products: every term that is split off asks again which variables matter; most of that was asked before."""
        text = "0 1 * " + " ".join(f"{2 * k} {2 * k + 1} * +" for k in range(1, 24))
        r = N.inquire(N.Law(text, 48), knowing(LINE, FACTOR), 1_000_000, 3)
        self.assertEqual(r["right"], 1)
        self.assertGreater(r["again"], r["asked"] // 16)
        self.assertLess(r["units"], 40_000)

    def test_a_rule_reads_as_it_was_written(self):
        self.assertEqual([N.show(t) for t in (FACTOR, LINE, TERM)], ["G*x", "(G*x + Q[0])", "(G + Q[0])  (another changes)"])
        self.assertEqual(len({learn.signature(t) for t in (FACTOR, LINE, TERM)}), 3)

    def test_a_look_along_lines_finds_a_rule(self):
        r = N.inquire(N.Law("0 1 * 2 0 + / 3 +", 4), looking(4), 3_000_000, 2, record=True, text=True)
        self.assertEqual(r["right"], 1)
        self.assertGreater(len(r["found"]), 0)
        X = np.random.default_rng(1).uniform(0.5, 3, (50, 4))
        self.assertLess(np.abs(E.value(r["answer"], X) / value("0 1 * 2 0 + / 3 +", X) - 1).max(), 1e-6)

    def test_a_rule_without_a_rest(self):
        """x0 * (x1 + x2 * x3) is x0 times what it is at x0 = 1: nothing else is left over."""
        r = N.inquire(N.Law("0 1 2 3 * + *", 4), looking(3), 3_000_000, 1, record=True)
        self.assertTrue(any(t["own"] == 3 for t in r["found"]))
        self.assertEqual(r["right"], 1)

    def test_two_that_matter_only_together_up_to_a_factor(self):
        """x0 * exp(x0 + x1): with x0 and x1 joined it is the same up to something made of the two."""
        for seed in range(6):
            r = N.inquire(N.Law("0 1 + exp 0 * 2 * 3 +", 4), looking(2), 5_000_000, seed, record=True, text=True)
            joins = [t for t in r["found"] if t["own"] == 2 and t["root2"] >= 0]
            if joins and r["right"] == 1:
                break
        self.assertTrue(joins)
        X = np.random.default_rng(1).uniform(0.5, 3, (50, 4))
        self.assertLess(np.abs(E.value(r["answer"], X) / value("0 1 + exp 0 * 2 * 3 +", X) - 1).max(), 1e-5)

    def test_a_small_second_number_is_not_lost(self):
        """1 / (1e-18 x + 2e-18): the second number is small next to the values of the quantity, but not next to the first one. It was taken for nothing once."""
        r = N.inquire(N.Law("#1 0 #1e-18 * #2e-18 + /", 1), N.Mind(), 1_000_000, 1)
        self.assertEqual(r["right"], 1)

    def test_a_way_that_leads_back(self):
        """Parts of a question whose parts are the question itself: the core once followed such a ring until its stack was full. Here every rule leaves something that is as large as before."""
        back = rule((-2,), (-1,), (E.ADD, 0, 1))                                         # G + x
        there = rule((-2,), (-1,), (E.SUB, 0, 1))                                        # G - x
        for k in W.life()[:25]:
            q = W.rows("curated")[k]
            for seed in range(4):
                r = N.inquire(N.Law(q["text"], q["d"]), knowing(back, there, FACTOR, LINE, TERM), 100_000, seed)
                self.assertGreaterEqual(r["units"], 0 if r["right"] else 95_000)         # and it does not give up before the purse is used up

    def test_an_answer_without_bound_is_wrong(self):
        """Where the answer has no value and the quantity has one, the answer is wrong: this passed the system's own test once."""
        A = C.explore(N.Mind(), learn.Archive(), 3e6, 3)
        m, few = learn.learned(A), [k for k in W.curated()["screen"] if "abs" in W.rows("curated")[int(k)]["text"]][:12]
        self.assertGreater(len(few), 5)
        wrong = sum((C.examine(m, "curated", few, 300_000, seed)[:, 0] < 0).sum() for seed in range(4))
        self.assertLessEqual(wrong, 1)                                                   # 48 inquiries into quantities that are bent somewhere

    def test_an_answer_that_fails_its_test_is_mended(self):
        """x0 * x1, but bent where x0 is above 2.9: often the 16 points with which an inquiry begins do not show it, and the form of x0 * x1 is taken for it. When the test at 16 new points fails, the inquiry
        goes on (once it gave up everything there and ended)."""
        m = knowing(FACTOR, LINE, wholes=(remembering(("0 1 *", 2)).packed(), None))
        law, ends = N.Law("0 1 * 0 #2.9 - abs 0 + #2.9 - #10 * +", 2), []
        for seed in range(30):
            r = N.inquire(law, m, 60_000, seed)
            ends.append((r["right"], r["units"]))
        self.assertTrue(all(u >= 60_000 for right, u in ends if right == 0), ends)
        self.assertGreater(sum(right == 0 for right, _ in ends), 5)


class Wholes(unittest.TestCase):
    def test_what_was_found_out_once_is_known_again(self):
        """A rate law of 11 variables, found out once by its parts, is known under other names, times a number and plus a number, for a fiftieth of the units."""
        A = C.explore(N.Mind(), learn.Archive(), 6e6, 5)
        mind, law = learn.learned(A), N.Law(RATE, 11)
        for seed in range(20):
            r = N.inquire(law, mind, 5_000_000, seed, record=True)
            if r["right"] == 1:
                break
        self.assertEqual(r["right"], 1)
        m = Y.Memory()
        for w in Y.read(r["wholes"]):
            m.add(*w)
        self.assertGreater(len(m), 5)
        wise, rng = knowing(FACTOR, wholes=(m.packed(), None)), np.random.default_rng(4)
        for seed in range(8):
            to = rng.permutation(11)
            again = N.inquire(N.Law(f"#{rng.uniform(0.2, 5):.6f} {renamed(RATE, to)} * #{rng.uniform(-3, 3):.6f} +", 11), wise, 100_000, seed, text=True, record=True)
            self.assertEqual((again["right"], len(again["recalled"]), again["questions"]), (1, 1, 1))
            self.assertLess(again["units"], r["units"] / 50)
        wise = knowing(FACTOR, LINE, wholes=(m.packed(), None))
        apart = [N.inquire(N.Law(f"11 12 * {RATE} -", 13), wise, 20_000, seed)["right"] == 1 for seed in range(12)]
        self.assertGreater(sum(apart), 3)                        # and as a part of something larger, when that is taken apart at the right place

    def test_places_that_are_alike(self):
        """In a sum of products every place looks like every other; which belong together is found out by what they do to each other. The same in a ring, where every place has two neighbours."""
        rng = np.random.default_rng(1)
        for text, d in (("0 1 * 2 3 * +", 4), ("0 1 * 2 3 * + 4 5 * + 6 7 * + 8 9 * +", 10), (" ".join(f"{k} {(k + 1) % 12} * exp" for k in range(12)) + " +" * 11, 12), ("0 1 + 2 3 + * 4 5 + /", 6)):
            mind = N.Mind(wholes=(remembering((text, d)).packed(), None))
            for seed in range(6):
                r = N.inquire(N.Law(renamed(text, rng.permutation(d)), d), mind, 20_000, seed)
                self.assertEqual((r["right"], r["questions"]), (1, 1), text)

    def test_a_form_that_only_looks_alike_is_not_taken(self):
        """The same print by itself is no proof: the form has to give the values where all variables differ."""
        text = "0 1 * 2 3 * + 4 5 * + 6 7 * + 8 9 * +"
        mind = N.Mind(wholes=(remembering((text, 10)).packed(), None))
        near = "0 1 * 2 3 * + 4 5 * + 6 7 * + 8 9 * + 0 1 - 2 3 - * 4 5 - * #0.000001 * +"       # the same where at most two variables differ from the others
        for seed in range(5):
            r = N.inquire(N.Law(near, 10), mind, 20_000, seed, record=True)
            self.assertEqual((r["right"], len(r["recalled"])), (0, 0))

    def test_one_of_each(self):
        """Two forms are one if they differ in names, a factor and a term, also in another process; they are two if they are different functions with the same print."""
        rng = np.random.default_rng(3)
        for t, d in ((RATE, 11), ("0 1 * 2 3 * +", 4), ("0 1 2 + /", 3), ("0 1 -", 2), ("0 1 / 2 3 / +", 4)):       # the last three are the same number wherever all places are alike
            a, b = form(t, d), form(f"#2.5 {renamed(t, rng.permutation(d))} * #1.25 -", d)
            self.assertEqual(Y.alike(a), Y.alike(b))
        chain, star = "0 1 * 1 2 * + 2 3 * + 3 4 * + 4 5 * + 5 0 * +", "0 1 * 1 2 * + 2 0 * + 3 4 * + 4 5 * + 5 3 * +"      # a ring of six, two rings of three: every place has two neighbours
        self.assertNotEqual(Y.alike(form(chain, 6)), Y.alike(form(star, 6)))
        self.assertEqual(int(Y.head(form(chain, 6))["key"]), int(Y.head(form(star, 6))["key"]))
        out = subprocess.run([sys.executable, "-W", "ignore", "-c", f"from rsi13.tests.test_core import form, RATE; from rsi13 import memory as Y; print(Y.alike(form(RATE, 11)))"], capture_output=True, text=True, cwd=HERE.parent)
        self.assertEqual(out.stdout.strip(), str(Y.alike(form(RATE, 11))), out.stderr)

    def test_the_shorter_form_is_kept(self):
        m = remembering(("0 1 * 0 2 * +", 3))
        long = Y.head(next(iter(m.forms.values()))[0])["cost"]
        m.merge(remembering(("0 1 2 + *", 3)))
        self.assertEqual(len(m), 1)
        f = next(iter(m.forms.values()))
        self.assertLess(Y.head(f[0])["cost"], long)
        self.assertEqual(f[2], 2)
        self.assertEqual(Y.show(f[0]).replace(" ", ""), "a*(b+c)")

    def test_a_memory_that_was_written_down(self):
        A = C.explore(N.Mind(), learn.Archive(), 3e6, 2)
        self.assertGreater(len(A.memory), 20)
        z = {k: np.array(v) for k, v in A.memory.pack().items()}
        back = Y.Memory.unpack(z)
        self.assertEqual(list(back.forms), list(A.memory.forms))
        self.assertTrue(all((a[0] == b[0]).all() for a, b in zip(back.forms.values(), A.memory.forms.values())))

    def test_forms_by_lot_know_nothing(self):
        A, rng = C.explore(N.Mind(), learn.Archive(), 3e6, 2), np.random.default_rng(1)
        lot = [b for b in (Y.jumbled(f[0], rng) for f in A.memory.forms.values()) if b is not None]
        self.assertGreater(len(lot), 0.3 * len(A.memory))
        self.assertLess(sum(Y.alike(b) in A.memory.forms for b in lot if Y.head(b)["n"] > 2), 0.1 * len(lot))


class Learning(unittest.TestCase):
    def test_a_mind_that_was_written_down_is_the_same_mind(self):
        A = C.explore(N.Mind(), learn.Archive(), 3e6, 2)
        m = learn.learned(A)
        k = N.Mind.unpack({a: np.array(b) for a, b in m.pack().items()}, (Y.Memory.unpack({a: np.array(b) for a, b in A.memory.pack().items()}).packed(), None))
        P = W.curated()["screen"][:40]
        a, b = C.examine(m, "curated", P, 100_000), C.examine(k, "curated", P, 100_000)
        self.assertTrue((a[:, :4] == b[:, :4]).all())

    def test_the_mind_of_birth_finds_rules_and_forms_by_itself(self):
        A = C.explore(N.Mind(), learn.Archive(), 2e6, 1)
        self.assertGreaterEqual(A.units, 2e6)
        self.assertGreater(len(A.rules), 2)
        self.assertGreater(len(A.memory), 10)
        self.assertEqual(sum(yes for yes, _ in A.asked.values()), A.found)
        m = learn.learned(A)
        self.assertEqual(m.rate.shape, (1 + len(m.rules) * N.PARTS, N.NCLASS, m.acts))
        self.assertTrue(np.allclose(m.menu.sum(2), 1))
        self.assertEqual(m.wholes[0]["n"], len(A.memory))

    def test_a_trial_within_a_trial(self):
        """To look whether a part is known opens a question, and that question may be tried out of turn as well. The two shared a row: one was lost, and an empty one was counted in its place. The first
        registered run of this experiment ended with it, because the empty row came from a rule that was not there."""
        A = C.explore(N.Mind(), learn.Archive(), 2e6, 1020001043, W.life(0.0625), True, purse=362542.0801077308, noise=0.9337447062225831, curious=0.1938475124111331, parts=8, small=-0.2201994727837137, again=0.12927490118518817, retry=0.8756157601563906)
        R = np.concatenate(A.trial)
        self.assertGreater(len(R), 5)
        self.assertTrue((R[:, 1] >= 1).all() and (R[:, 3] >= 256).all() and (R[:, 4] > 0).all())

    def test_a_study_within_a_study(self):
        found = C.explore(N.Mind(), learn.Archive(), 3e6, 2)
        A = C.explore(learn.learned(found), found, 6e6, 9)
        self.assertGreater(A.studied, 20)
        for sigs, m in A.study:
            n, left = m[:, 1], m[:, 4:].reshape(len(m), len(sigs), 5)[:, :, :4]
            self.assertTrue((n >= 1).all())                      # no empty row
            self.assertTrue((left < n[:, None, None]).all())     # a rule leaves fewer variables in every part than its question had, not than another one

    def test_a_closed_mind_remembers_nothing(self):
        A = C.explore(N.Mind(), learn.Archive(), 2e6, 1, remember=False)
        self.assertEqual((len(A.memory), learn.learned(A, remember=False).wholes), (0, (None, None)))

    def test_what_was_found_on_the_way_is_known_after_the_pause(self):
        """In a world of one quantity: from the second part on it is known at once, so that it is found out many more times for the same units."""
        k = next(int(k) for k in W.life() if W.rows("curated")[int(k)]["d"] == 9 and N.inquire(W.law("curated", int(k)), N.Mind(), 400_000, 1)["right"] == 1)
        n = [C.explore(N.Mind(), learn.Archive(), 4e6, 3, np.array([k]), remember=r, noise=0.01, curious=0.02).found for r in (True, False)]
        self.assertGreater(n[0], 3 * n[1])

    def test_it_asks_rather_about_what_it_does_not_know(self):
        few = np.array([int(k) for k in W.life() if W.rows("curated")[int(k)]["d"] == 3][:4])
        past = learn.Archive()
        past.asked = {int(few[0]): [3, 0], int(few[1]): [0, 2]}
        for settings, less in ((dict(again=0.01, retry=1.0), 0), (dict(again=1.0, retry=0.01), 1)):
            A = C.explore(N.Mind(), past, 3e5, 1, few, purse=3000, parts=1, **settings)
            n = [sum(A.asked.get(int(k), (0, 0))) for k in few]
            self.assertLess(n[less], 0.2 * np.mean([x for i, x in enumerate(n) if i != less]))

    def test_archives_add_up(self):
        a, b = (C.explore(N.Mind(), learn.Archive(), 1e6, s) for s in (1, 2))
        c = a.plus(b)
        self.assertEqual((c.units, c.found, c.quantities), (a.units + b.units, a.found + b.found, a.quantities + b.quantities))
        self.assertEqual(set(c.memory.forms), set(a.memory.forms) | set(b.memory.forms))
        self.assertEqual(sum(map(sum, c.asked.values())), c.quantities)
        self.assertLessEqual(len(a.memory), len(c.memory))                                # and the first is what it was
        self.assertEqual(a.quantities, sum(map(sum, a.asked.values())))

    def test_what_an_improver_wants(self):
        """To find out as many as possible with the purse of the exams, and then as cheaply as possible."""
        took = lambda *u: C.worth(np.array(u, float), 1e5)
        self.assertEqual((took(np.inf, np.inf), took(1e5, np.inf), took(1e4, 1e3)), (0.0, 0.5, 1 + C.CHEAP))
        self.assertGreater(took(1e5, 1e5), took(1e3, np.inf))
        self.assertGreater(took(5e4, 1e5), took(6e4, 1e5))
        few = W.curated()["screen"][:12]
        e = C.examine(learn.Mind(), "curated", few, 1e5)
        self.assertAlmostEqual(C.worth(C.took(e), 1e5), np.mean([(r == 1) * (1 + C.CHEAP * min(1, np.log10(1e5 / u))) for r, u in e[:, :2]]), 6)

    def test_settings_go_there_and_back(self):
        for s in (I.BIRTH, I.draw(I.BIRTH, 3)):
            back = I.from_scale(I.to_scale(s))
            self.assertTrue(all(abs(back[k] - s[k]) < 1e-6 * max(1, abs(s[k])) for k in s))
        e, l = I.use(I.draw(I.BIRTH, 4, 3.0))
        self.assertEqual(set(e) | set(l), set(I.BIRTH))
        self.assertEqual((set(e), set(l)), (set(C.EXPLORE), set(learn.SETTINGS)))
        self.assertTrue(all(isinstance(l[k], int) and lo <= l[k] <= hi for k, (lo, hi) in I.WHOLE.items() if k in l))

    def test_an_improver_learns_from_its_notes(self):
        """Notes of tries in which two settings mattered: the step goes there."""
        rng, slope = np.random.default_rng(1), np.zeros(len(I.NAMES))
        slope[I.NAMES.index("doubt")], slope[I.NAMES.index("again")] = -0.03, -0.02
        z = I.to_scale(I.BIRTH)
        Z = z + rng.normal(0, 0.5, (48, len(z)))
        new = I.to_scale(I.reflect(I.BIRTH, [(Z, Z @ slope + rng.normal(0, 0.005, 48))])) - z
        self.assertAlmostEqual(float(np.linalg.norm(new)), I.STRIDE, places=5)
        self.assertGreater(float(new @ slope), 0.8 * float(np.linalg.norm(slope)))
        self.assertEqual(I.reflect(I.BIRTH, [(np.tile(z, (4, 1)), [0.1] * 4)]), I.BIRTH)


def _chains(**wrong) -> tuple:
    """Two open chains of five levels in which everything holds, and that beat their closed ones, but for what is named: R1_3_S1_once=(p, points) in the first chain."""
    two = lambda p, points=5.0: {"p": p, "first": {"beat": 40 if points > 0 else 5, "of": 96}, "second": {"beat": 10, "of": 96}}
    def cell(gate, g, k, t=None):
        p, points = wrong.get("_".join(map(str, (gate, g, *([t] if t else []), k))), (1e-9, 5.0))
        return {"p": p, "points": points} if gate == "R1" else two(p, points)
    good = lambda: {"R2": {g: {k: two(1e-9) for k in ("before", "more")} for g in range(1, 5)}, "R1": {g: {t: {k: {"p": 1e-9, "points": 5.0} for k in ("before", "once")} for t in ("S1", "S2")} for g in range(2, 6)}}
    first = {"R2": {g: {k: cell("R2", g, k) for k in ("before", "more")} for g in range(1, 5)}, "R1": {g: {t: {k: cell("R1", g, k, t) for k in ("before", "once")} for t in ("S1", "S2")} for g in range(2, 6)}}
    closed = {s: {t: {"1e+05": dict(zip(("p", "points"), wrong.get(f"closed_{t}", (1e-9, 9.0)) if s == 1 else (1e-9, 9.0)))} for t in ("S1", "S2")} for s in (1, 2)}
    return {1: first, 2: good()}, closed


class Gates(unittest.TestCase):
    def test_three_rounds_in_a_row(self):
        go = lambda rounds=(1, 2, 3, 4), **w: read.decide(_chains(**w)[0], list(rounds), _chains(**w)[1], "1e+05")
        d = go()
        self.assertTrue(d["R3"] and d["chains"][1]["rounds in a row"] == 4 and d["tests"] == 34 and d["the open frame"])
        for wrong, row in ((dict(R2_2_more=(0.01, 0)), 2), (dict(R1_3_S1_once=(1e-9, 0.9)), 2), (dict(R1_3_S2_before=(0.06, 5.0)), 2), (dict(R1_5_S1_before=(0.02, 5.0)), 3), (dict(R2_1_before=(0.5, 0)), 3),
                           (dict(R1_4_S2_once=(1e-9, -3.0)), 2), (dict(R2_2_before=(1e-9, -1.0)), 2)):
            d = go(**wrong)
            self.assertEqual((d["chains"][1]["rounds in a row"], d["chains"][1]["R3"], d["chains with R3"], d["R3"]), (row, row >= 3, 1 + (row >= 3), row >= 3), wrong)      # claimed if two chains have it
        for wrong in (dict(closed_S1=(0.01, 9.0)), dict(closed_S2=(0.06, 9.0)), dict(closed_S2=(1e-9, 0.5)), dict(closed_S1=(1e-9, -4.0))):
            d = go(**wrong)
            self.assertEqual((d["open beats closed"], d["the open frame"], d["R3"]), ({1: False, 2: True}, False, True))
        d = go((2, 3, 4), R1_2_S1_once=(0.9, 0.1))                                       # a round that is not among those of the plan says nothing
        self.assertTrue(d["chains"][1]["R3"] and d["tests"] == 26)

    def test_signs_by_lot(self):
        rng = np.random.default_rng(3)
        for n in (1, 5, 11):
            d = rng.integers(-2, 3, n)
            all_ = [abs(sum(s * abs(x) for s, x in zip(signs, d))) for signs in itertools.product((-1, 1), repeat=n)]
            self.assertAlmostEqual(read.flips(d), np.mean([a >= abs(d.sum()) for a in all_]))
            self.assertAlmostEqual(recheck.signs(d.tolist()), read.flips(d))
        d = rng.choice([-2, -1, 0, 1, 1, 2], 3000)
        self.assertTrue(0 < read.flips(d) < 1e-6)
        self.assertAlmostEqual(np.log(recheck.signs(d.tolist())), np.log(read.flips(d)), 9)

    def test_the_rest_is_the_worlds(self):
        (c, closed), good = _chains(), dict(p=1e-9, points=5.0)
        def go(**wrong):
            w = {s: {t: {k: dict(zip(("p", "points"), wrong[f"{k}_{t}"])) if s == 2 and f"{k}_{t}" in wrong else good for k in ("open", "closed", "more")} for t in ("S1", "S2")} for s in (1, 2)}
            return read.decide(c, [1, 2, 3, 4], closed, "1e+05", w)
        d = go(closed_S1=(0.9, -0.1), closed_S2=(0.9, 0.1))                              # what the closed one gains counts only in the difference
        self.assertTrue(d["the rest is the world's"] and d["R3"] and d["tests"] == 38)
        for wrong in (dict(open_S1=(0.01, 5.0)), dict(open_S2=(0.06, 5.0)), dict(open_S1=(1e-9, 0.5)), dict(more_S1=(0.01, 5.0)), dict(more_S2=(1e-9, 0.9)), dict(more_S1=(1e-9, -5.0))):
            d = go(**wrong)
            self.assertEqual((d["a larger world"], d["the rest is the world's"], d["R3"]), ({1: True, 2: False}, False, True), wrong)
        self.assertFalse(read.decide(c, [1, 2, 3, 4], closed, "1e+05")["the rest is the world's"])
        four = lambda bad: {s: {t: {k: dict(p=0.9, points=5.0) if s <= bad else good for k in ("open", "closed", "more")} for t in ("S1", "S2")} for s in range(1, 5)}
        self.assertEqual([read.decide(c, [1, 2, 3, 4], closed, "1e+05", four(n))["the rest is the world's"] for n in (0, 1, 2)], [True, True, False])

    def test_the_correction_counts_the_earlier_tests(self):
        (c, closed), rng = _chains(), np.random.default_rng(1)
        for x in c.values():
            for g in x["R2"].values():
                for k in g:
                    g[k]["p"] = float(10 ** rng.uniform(-6, -1))
        d = read.decide(c, [1, 2, 3, 4], closed, "1e+05")["corrected"]
        p = sorted([x["R2"][g][k]["p"] for x in c.values() for g in x["R2"] for k in x["R2"][g]] + [1e-9] * 18)
        self.assertEqual(len(d), len(p))
        self.assertAlmostEqual(min(d.values()), p[0] * (read.EARLIER + len(p)))
        self.assertTrue(all(b >= a * (read.EARLIER + len(p) - i) * 0.999999 or b == 1 for i, (a, b) in enumerate(zip(p, sorted(d.values())))))

    def test_a_gate_that_passes_its_null_too_often_is_void(self):
        """Eight chains, 40 cases of each null of R1 and 24 of R2: more than a tenth at the level that the smallest p has to reach, and the gate is void and R3 is not claimed. A plan may name the levels that count."""
        two = lambda hit: {"p": 1e-9 if hit else 0.5, "first": {"beat": 60, "of": 96}, "second": {"beat": 2, "of": 96}}
        one = lambda hit: {"p": 1e-9 if hit else 0.5, "points": 5.0}
        def case(r1=(), r2=(), who="a change by lot", **kw):
            c = {s: {"R1": {g: {"S1": {f"null: {k}": one(k == who and (s, g) in r1) for k in ("itself under another seed", "a change by lot")}} for g in range(1, 6)},
                     "R2": {g: {f"null: {k}": two((s, g) in r2) for k in ("other seeds", "a change by lot")} for g in range(1, 4)}} for s in range(8)}
            return read.claim({"R3": True, "chains with R3": 5}, read.nulls(c, 144, **kw))
        first = [(s, 1) for s in range(8)]
        self.assertEqual([(d["R3"], d["void"]) for d in (case(), case(r1=first[:4]), case(r1=first[:5]), case(r1=first[:5], who="itself under another seed"), case(r2=first[:2]), case(r2=first[:3]))],
                         [(True, []), (True, []), (False, ["R1"]), (False, ["R1"]), (True, []), (False, ["R2"])])
        self.assertEqual(case(r1=first, levels={"R1": [2, 3, 4, 5]})["void"], [])
        self.assertEqual(case(r1=[(s, 2) for s in range(4)], levels={"R1": [2, 3, 4, 5]})["void"], ["R1"])
        self.assertEqual(case(r1=first[:5], who="a change by lot")["chains with R3"], 5)                  # what the comparisons say is not touched
        self.assertFalse(read.claim({"R3": False}, read.nulls({}, 144))["R3"])

    def test_a_later_plan_counts_all_tests_before_it(self):
        (c, closed), n = _chains(), 121 + 144
        a, b = (read.decide(c, [1, 2, 3, 4], closed, "1e+05", **k)["corrected"] for k in ({}, {"earlier": n}))
        self.assertAlmostEqual(min(b.values()) / min(a.values()), (n + len(b)) / (read.EARLIER + len(a)))

    def test_a_change_by_lot_is_as_large_and_knows_nothing(self):
        found = C.explore(learn.Mind(), learn.Archive(), 1e7, 3)
        old, new = I.Improver(learn.Mind()), I.Improver(learn.learned(found), I.draw(I.BIRTH, 5))
        self.assertGreater(len(new.mind.rules), 0)
        lot = R.by_lot(old, new, Y.Memory(), found.memory, 1)
        self.assertEqual(len(lot.mind.rules), len(new.mind.rules))
        self.assertGreater(lot.mind.wholes[0]["n"], 0.3 * len(found.memory))
        self.assertEqual((len(old.mind.rules), old.mind.wholes), (0, (None, None)))      # the old one is what it was
        far = lambda a, b: np.linalg.norm(I.to_scale(a.settings) - I.to_scale(b.settings))
        self.assertAlmostEqual(far(old, lot), far(old, new), delta=0.35 * far(old, new))      # settings end at their limits
        same = [learn.signature(a) == learn.signature(b) for a, b in zip(new.mind.rules, lot.mind.rules)]
        self.assertLess(sum(same), max(1, len(same)))
        few = W.curated()["screen"][:20]
        self.assertTrue((C.examine(lot.mind, "curated", few, 2e4)[:, 0] >= -1).all())
        more = found.plus(C.explore(new.mind, found, 4e6, 4))
        older = R.by_lot(new, I.Improver(learn.learned(more), I.draw(new.settings, 6)), found.memory, more.memory, 2)      # an old one that has learnt something itself
        self.assertGreaterEqual(older.mind.wholes[0]["n"], len(found.memory))
        tries = C.attempts({"lot": lot, "older": older}, found, [("lot", 1, 1e6, True), ("older", 2, 1e6, True)], few, 2e4)      # and both can make minds out of what they find
        self.assertEqual([r["spent"] >= 1e6 for r in tries], [True, True])

    def test_what_a_try_found_is_put_away(self):
        """A hundred archives of the later levels were more than a hosted runner can hold: its last jobs were ended from outside."""
        few, me, job = W.curated()["screen"][:10], {"new": I.Improver()}, [("new", 5, 1.5e6, True)]
        self.assertIsNone(C.attempts(me, learn.Archive(), job, few, 2e4)[0]["found"])
        with tempfile.TemporaryDirectory() as away:
            r = C.attempts(me, learn.Archive(), job, few, 2e4, keep=away)
            self.assertLess(len(pickle.dumps(r)), 100_000)
            A = C.brought(r[0])
            self.assertEqual((A.units, A.quantities, len(A.memory)), (r[0]["spent"], r[0]["quantities"], r[0]["forms"]))
            self.assertEqual(C.second_look(learn.Archive(), r, few, 2e4)[0][:, :2].tolist(), r[0]["look"][:, :2].tolist())

    def test_the_panels_have_nothing_in_common(self):
        plan = {"pool": "open", "open_exam": 800, "look": [50, 50, 100], "second": [80, 80, 150], "judge": 400}
        a, b = R.panel(plan, [0, 1])[1], R.panel(plan, 2)[1]
        self.assertEqual((len(a), len(b), len(set(a) & set(b))), (534, 266, 0))
        look, second, judge = R.panels(plan, 1, 2)
        self.assertEqual((len(look), len(second), len(judge), len(set(look) | set(second) | set(judge))), (100, 150, 400, 650))
        self.assertFalse((set(look) | set(second) | set(judge)) & (set(a) | set(b)))
        self.assertFalse(set(W.life()) & (set(look) | set(second) | set(judge) | set(a) | set(b)))


class World(unittest.TestCase):
    def test_a_smaller_world_is_made_of_whole_models(self):
        all_, few = W.life(), W.life(0.25)
        self.assertTrue(set(few) < set(all_))
        self.assertLess(abs(len(few) / len(all_) - 0.25), 0.05)
        of = lambda ks: {W.model_of("curated", int(k)) for k in ks}
        self.assertFalse(of(few) & of(set(all_) - set(few)))
        self.assertTrue(set(W.life(0.0625)) < set(few))

    def test_the_sealed_parts_are_closed(self):
        was = {k: os.environ.pop(k, None) for k in ("RSI13_REGISTERED", "RSI12_REGISTERED")}
        try:
            os.environ["RSI12_REGISTERED"] = "1"                                         # the key of the last experiment does not open them here
            with self.assertRaises(PermissionError):
                W.sealed(0)
        finally:
            del os.environ["RSI12_REGISTERED"]
            os.environ.update({k: v for k, v in was.items() if v is not None})

    def test_no_forbidden_design(self):
        """AGENTS.md, section 9: no attention, no transformers, in no form."""
        word = re.compile("atten" + "tion|trans" + "former|soft" + "max", re.I)
        for f in [*HERE.rglob("*.py"), *HERE.rglob("*.c")]:
            for line in f.read_text().splitlines():
                if word.search(line) and "AGENTS.md" not in line:
                    self.fail(f"{f}: {line}")


if __name__ == "__main__":
    unittest.main()
