"""The step by hand of RSI-14 (rsi14/byhand/): what decides there is a price that is worked out from parts. Here the search is played out step by step on small cases, and the mean of what it pays is held against the formula."""
import random
import unittest

import numpy as np

from rsi14.byhand import counted as K, price as R, programs as P


def played(case, n, first, rng, acts=(7, 30), wrong=(3, 8), symbols=(20, 25)):
    """Units of one search, literally: every act costs 5 units if it is cheaper than the right pair and 3 if it costs the same, every symbol 2 or 1 on an answer. n right pairs."""
    lo, at = ["wrong"] * wrong[0] + ["open"] * (acts[0] - wrong[0]), ["wrong"] * wrong[1] + ["open"] * (acts[1] - wrong[1])
    if case == "waits":
        lo += [("right", z) for z in range(n)]
    else:
        at += [("right", z) for z in range(n)]
    rng.shuffle(at)
    kin = [z if z < n else None for z in range(symbols[1])] if case != "met" else [None] * symbols[1]        # which of the symbols that cost as much is whose
    paid = 5 * len(lo)
    held = [x for x in lo if x != "open"]
    paid += 2 * symbols[0] * len(held)                           # all cheaper symbols on all cheaper acts that were answered

    def late(answers):
        """The symbols of this cost, one after the other, each on all answers."""
        nonlocal paid
        rng.shuffle(kin)
        for z in kin:
            paid += len(answers)
            if z is not None and ("right", z) in answers:
                return True
        return False

    if first == "S" and late(list(held)):
        return paid
    for x in at:
        paid += 3
        if x == "open":
            continue
        if case == "met" and x != "wrong":
            return paid + 2 * symbols[0]
        paid += 2 * symbols[0]
        if first == "S":
            if x != "wrong":                                     # its own symbol stands somewhere among those of this cost
                return paid + rng.randint(1, symbols[1])
            paid += symbols[1]
        held.append(x)
    return paid if late(held) else None


class Prices(unittest.TestCase):
    def test_the_formula_is_the_mean_of_the_search(self):
        rng = random.Random(7)
        for case in ("waits", "met", "both"):
            for n in (1, 3):
                lo, at, wrong = 7 + (n if case == "waits" else 0), 30 + (n if case != "waits" else 0), (3, 8)
                A, S = R.orders(case, n, at, (5 * lo, 3 * at), wrong, [[40, 25], [40, 25]], (40, 25))
                for first, said in (("A", A), ("S", S)):
                    got = np.mean([played(case, n, first, rng) for _ in range(6000)])
                    self.assertLess(abs(got / said - 1), 0.03, (case, n, first, got, said))

    def test_right_pairs_are_written_as_cheaply_as_their_length_says(self):
        L = P.Language()
        one = int(L.C[1 + 3 * P.ID["+"], 0])
        for kind, sizes in {"level": (8, 8), "course": (7, 8), "total": (7, 8)}.items():
            act, symbol = R.cheapest(L, kind)
            self.assertEqual((round((act - int(L.C[0, 0])) / one) + 1, round((symbol - int(L.C[0, 0])) / one) + 1), sizes, kind)

    def test_what_the_other_road_leaves_shortens_a_symbol_and_no_act(self):
        L, K = P.Language(), R.language(("root",), "open", 0)
        for kind in ("course", "total"):
            (a, b), (c, d) = R.cheapest(L, kind), R.cheapest(K, kind)
            self.assertGreater(c, a)
            self.assertLess(d, b)

    def test_every_program_stands_in_one_lot(self):
        """Of the third run: what is tried for a lot counts for all its programs, so the lots have to hold every program once, and no body whose F moves may stand among those in which it stands still."""
        L = P.Language()
        last = R.cheapest(L, "course")[0]
        Ls = R.lists(L, last)
        by, still = K.lots(Ls, last)
        for c, which in ((0, lambda t: t < last), (1, lambda t: t == last)):
            for way, (_, X, _) in Ls.items():
                self.assertEqual(sum(int(n.sum()) for name, (_, _, n) in by[c].items() if name.split()[0] == way), int(which(X["total"]).sum()), (way, c))
        bag, X, _ = Ls["until"]
        seen = {bag.text(X[t]).split(" ; ")[1]: still["until"][int(X["body"][t])] for t in range(len(X))}
        self.assertTrue(seen["- f 0 z"])
        self.assertTrue(seen["/ f 1 z"])
        self.assertFalse(seen["- w f z"])
        self.assertFalse(seen["f f z"])
        R.free(Ls)


if __name__ == "__main__":
    unittest.main()
