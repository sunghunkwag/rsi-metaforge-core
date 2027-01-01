"""next57 = next56 + copies go ahead again and again, and hands are tried out the more seldom the longer the practised hand does better than what was found by trying (applied once to a fresh copy of next56)."""
P = "/tmp/claude-0/s/727497978870/scratchpad/ways/next57/studies/liquid_mind/"
def file(name):
    global t, here
    here, t = P + name, open(P + name).read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
def done(): open(here, "w").write(t)
file("craft.py")
put("LAGS, SPAN, CALM = 3, 8, 6.                        # so many of its last moves it knows; for so many moments copies go ahead; and what sways a hand lasts so many ticks",
    "LAGS, SPAN, CALM = 3, 8, 6.                        # so many of its last moves it knows; for so many moments copies go ahead; and what sways a hand lasts so many ticks\nFRESH, SELDOM = 16, 64                             # so many moments after hands were tried out it still goes by what that has shown; and as long as it does better than they, that is done no more seldom than so")
put("    def follow(self, copy: int):", '''    def forget(self):
        """What the last look has shown is too old to go by."""
        for k in (self.best, self.leans, self.told):
            k[:] = 0

    def follow(self, copy: int):''')
done()
file("worlds.py")
put("from .craft import KEEPS, MOST, SPAN, Guide", "from .craft import FRESH, KEEPS, MOST, SPAN, Guide")
put("    guide, runs, leads, ahead = None, False, False, ()                                         # the practised hand of this body, see craft.py; whether copies go ahead with the next moment; whether the hand that has won there moves this one;\n                                                                                               # and what has been lived there and is still to be shown\n",
    "    guide, runs, leads, ahead = None, False, False, ()                                         # the practised hand of this body, see craft.py; whether copies go ahead with the next moment; whether the hand that has won there moves this one;\n                                                                                               # and what has been lived there and is still to be shown\n    won, since = False, 0                                                                      # whether it did no worse there than what was found by trying, where it made a difference what was done; and how long ago hands were tried out\n")
put("        self.runs, self.leads = False, best > 0\n", "        self.leads, self.won, self.since = best > 0, bool(np.ptp(good) > 1e-6 * np.abs(good).max() and good[1] >= good[0] - 1e-6 * np.ptp(good)), self.since + SPAN    # and so it goes on, whether hands are tried out again before that or not\n        if self.since >= FRESH:\n            g.forget()\n")
put("        self.runs = self.guide.sums is not None\n", "        self.runs, self.since = self.guide.sums is not None, 0\n")
put('out["past"][at], out["taken"][at] = 255, -1, self.lent(), flew, self.past, taken\n', 'out["past"][at], out["taken"][at], out["won"][at] = 255, -1, self.lent(), flew, self.past, taken, self.won\n')
put('"taken": False, "flew": True, "past": False}.items():', '"taken": False, "won": False, "flew": True, "past": False}.items():')
put('"taken": np.zeros(bodies, bool), "flew"', '"taken": np.zeros(bodies, bool), "won": np.zeros(bodies, bool), "flew"')
done()
file("life.py")
put("from .craft import SPAN\n", "from .craft import SELDOM, SPAN\n")
put("    return (SOON if p[\"stays\"] else LOOK) * (1 +", "    return (p.get(\"gap\", SOON) if p[\"stays\"] else LOOK) * (1 +")
put('''        p["guided"] = bool(self.craft and p["stays"]) and''', '''        p["gap"], (more, error) = SOON, self.practised.get(p["name"], (1., 0.))                # where it has practised it has to have brought something; where it never was it may try
        p["guided"] = bool(self.craft and p["stays"] and more > 2 * error) and''')
put("    craft = None                        # what hands have practised, as it was last learned (craft.py)\n", "    craft = None                        # what hands have practised, as it was last learned (craft.py)\n    practised = {}                      # world -> what that hand has brought there by itself beyond hands by chance when it practised, and the error of it\n")
put('''    def weighs(self) -> tuple:
''', '''    def thin_out(self, p: dict, won: bool):
        """Copies have gone ahead once more. As long as what has been practised does better there than what was found by trying, hands are tried out more and more seldom; as soon as it does not, that is done at once."""
        since = int(self.seat["age"][p["at"][0]]) - p["last_look"]
        if since > 0 and since % SPAN == 0:
            p.setdefault("lived", []).append((p["t"], (p["n"] - 1) * SPAN / LOOK))
            p["gap"] = (min(2 * p["gap"], SELDOM) if since == SPAN else p["gap"]) if won else SOON
            p["due"] = p["last_look"] + seldom(p)

    def weighs(self) -> tuple:
''')
put('''        self.looking = [p for p in packs if p.get("looks") and s["age"][p["at"][0]] >= p["due"] and''', '''        for p in packs:
            if p.get("guided") and "last_look" in p:
                self.thin_out(p, bool(now["won"][p["at"][0]]))
        self.looking = [p for p in packs if p.get("looks") and s["age"][p["at"][0]] >= p["due"] and not (p.get("guided") and "last_look" in p and (s["age"][p["at"][0]] - p["last_look"]) % SPAN) and''')
put('''            leans[b, j], chance[b, j] = turns[k], turned[0, k]
''', '''            leans[b, j], chance[b, j] = turns[k], turned[0, k]
            if p.get("guided"):                                                                # whoever has led it meanwhile: it goes on from what was last found by trying
                now[b, j] = turned[1, k]
''')
put('''            s["firm"][rows[tried]] = np.where(np.isin(rows[tried], [b for p in self.looking if p["stays"] for b in p["at"]]), SOON, LOOK)
''', '''            firm = np.full(self.cfg["seats"], float(LOOK))
            for p in self.looking:
                if p["stays"]:
                    firm[p["at"]] = SELDOM if p.get("guided") else SOON
            s["firm"][rows[tried]] = firm[rows[tried]]
''')
put('''                p["due"], p["looks"] = s["age"][at[0]] + seldom(p), p["heeds"] or seen is not None    # sights''', '''                p["last_look"] = int(s["age"][at[0]])
                p["due"], p["looks"] = p["last_look"] + seldom(p), p["heeds"] or seen is not None    # sights''')
put('''append((p["t"], int(done.sum()) + ((p["n"] - 1) * SPAN / LOOK if p.get("guided") else 0)))    # a hand for every LOOK moments; where the body is guided, copies go ahead from there as well
''', '''append((p["t"], int(done.sum())))    # a hand for every LOOK moments; see thin_out
''')
done()
# what the hand says of a place counts as far as it has told, in this visit, what came of the hands that were tried out
file("craft.py")
put('''def quarters(hand: np.ndarray) -> np.ndarray:''', '''class Trust:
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


def quarters(hand: np.ndarray) -> np.ndarray:''')
put("FRESH, SELDOM = 16, 64 ", "DOUBT = 16.                                        # what so many tries have shown of its word counts half\nFRESH, SELDOM = 16, 64 ")
put("        self.craft, self.n, self.weigh, self.dice, self.sums, self.seen = craft, copies, weigh, dice, None, 0\n", "        self.craft, self.n, self.weigh, self.dice, self.sums, self.seen, self.trust = craft, copies, weigh, dice, None, 0, Trust()\n")
put('''        """What it is worth to stand where every copy has come to, in what a tick may bring."""
        return self.does()[1].astype(float) * self.units["came"] / (1 - KEEPS)
''', '''        """What it is worth to stand where every copy has come to, in what a tick may bring, as far as that is to be believed."""
        return float(self.trust) * self.does()[1].astype(float) * self.units["came"] / (1 - KEEPS)
''')
put('''        n, before, none = len(hands), np.concatenate([[0], np.cumsum(ticks)]), np.zeros((len(hands), 2, hands.shape[1]))
        end, last = np.nan_to_num(np.asarray(sees[:, -1], float)), np.nan_to_num(np.asarray(sees[:, -2], float))
        came = np.repeat(brought[:, -1:] / ticks[-1], CAME, 1)
        z, w, u, more = self.felt(end, last, float(ticks[-1]), np.full(n, self.clock[0] + before[-1] / BEAT), came, np.zeros(n), self.seen - 1, np.repeat(self._still()[:1], n, 0), np.zeros((n, 2)))
        there = self.craft.does(self.wires, z, w, u, np.concatenate([np.repeat(hands[:, None], LAGS, 1), none], 1).astype(F), more)[1] * self.units["came"] / (1 - KEEPS)
        worth = (brought * KEEPS ** before[:-1]).sum(1) + KEEPS ** before[-1] * there
''', '''        before, half = np.concatenate([[0], np.cumsum(ticks)]), len(ticks) // 2
        said, came = self._there(sees, hands, brought, ticks, half), (brought[:, half:] * KEEPS ** (before[half:-1] - before[half])).sum(1)
        self.trust.hear(said, came, before[-1] - before[half], fine & ~np.asarray(over, bool)[:, :half].any(1))
        worth = (brought * KEEPS ** before[:-1]).sum(1) + KEEPS ** before[-1] * self._there(sees, hands, brought, ticks, len(ticks))
''')
put('''    def forget(self):''', '''    def _there(self, sees, hands, brought, ticks, k: int) -> np.ndarray:
        """What it says of the places where hands that were tried out had led after k moments, (tries,)."""
        n, late = len(hands), np.full(len(hands), self.came[0, 1])
        for t in range(k):
            late = (keep := np.exp(-ticks[t] / LATELY)) * late + (1 - keep) * brought[:, t] / ticks[t]
        end, last = (np.nan_to_num(np.asarray(sees[:, k - i], float)) for i in (1, 2))
        z, w, u, more = self.felt(end, last, float(ticks[k - 1]), np.full(n, self.clock[0] + ticks[:k].sum() / BEAT), np.stack([brought[:, k - 1] / ticks[k - 1], late], 1), np.zeros(n), self.seen - 1,
                                  np.repeat(self._still()[:1], n, 0), np.zeros((n, 2)))
        did = np.concatenate([np.repeat(hands[:, None], LAGS, 1), np.zeros((n, 2, hands.shape[1]))], 1).astype(F)
        return self.craft.does(self.wires, z, w, u, did, more)[1].astype(float) * self.units["came"] / (1 - KEEPS)

    def forget(self):''')
done()
