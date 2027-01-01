P = "/tmp/claude-0/s/727497978870/scratchpad/ways/next56/studies/liquid_mind/"
def file(name):
    global t, here
    here, t = P + name, open(P + name).read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
def done(): open(here, "w").write(t)

file("worlds.py")
put('''    def lead(self, craft, weigh: tuple):
        """From the next time that hands are tried out, what has been practised goes beside them. craft: see craft.py, or nothing any more; weigh: what a gain and a cost are worth beside each other."""
        x = None if craft is None or not self.joints or self.engine.players > 1 or self.litter < self.worlds or self.road is not None or self.led or self.masks else self.reads()
        if x is None:
            self.guide = None                                                                  # what has been lived ahead is still shown to its end
            return
        self.guide = Guide(craft, self.n, x.shape[1], self.joints, weigh, np.random.default_rng([self.seed, 4, self.age]))
        self.guide.arrive(x)
''', '''    def lead(self, craft, weigh: tuple) -> bool:
        """From the next time that hands are tried out, what has been practised goes beside them. craft: see craft.py, or nothing any more; weigh: what a gain and a cost are worth beside each other. Whether that can be: only
        where all worlds are one and the same, and no more is seen than a few readings."""
        alone = self.joints and self.engine.players == 1 and self.litter == self.worlds and self.road is None and not (self.returns or self.led or self.masks)
        x = self.reads(self.sight if self.met is None else self.met[0]) if craft is not None and alone else None
        self.runs, self.guide = False, None if x is None else Guide(craft, self.n, x.shape[1], self.joints, weigh, np.random.default_rng([self.seed, 4, self.age]))    # what has been lived ahead is still shown to its end
        if x is not None:
            self.guide.arrive(x)
        return x is not None
''')
put('''        rest = {k: v for k, v in self.__dict__.items() if k not in ("engine", "sight", "earlier") and k not in self.LISTS}
''', '''        rest = {k: v for k, v in self.__dict__.items() if k not in ("engine", "sight", "earlier", "guide", "runs") and k not in self.LISTS}    # the mind gives it its guide anew
''')
put('''    def reads(self, sight=None, moments: int = 0) -> np.ndarray | None:
        """All that the bodies read in a sight, or in the last moments of every future, in the order and the units of this visit, (.., bodies, readings); nothing, where there is more to be seen than a few readings."""
        if not all(isinstance(sheet, Readings) for _, sheet in self.sheets) or sum(sheet.count for _, sheet in self.sheets) > MOST:
            return None
        sight = self.sight if sight is None else sight
''', '''    def reads(self, sight, moments: int = 0) -> np.ndarray | None:
        """All that the bodies read in a sight, or in the last moments of every future, in the order and the units of this visit, (.., bodies, readings); nothing, where there is more to be seen than a few readings."""
        if not all(isinstance(sheet, Readings) for _, sheet in self.sheets) or sum(sheet.count for _, sheet in self.sheets) > MOST:
            return None
''')
done()

file("crew.py")
put('''            elif what == "way":
                answer = packs[rest[0]].way(rest[1])
''', '''            elif what == "lead":                                                               # what has been practised goes beside what this pack tries out, where that can be
                answer = packs[rest[0]].lead(rest[1] and Craft(rest[1]), rest[2])
            elif what == "way":
                answer = packs[rest[0]].way(rest[1])
''')
done()

file("life.py")
put('''    parting = .25                       # so many of the packs whose copies could stay one go separate ways all the same
''', '''    parting = .25                       # so many of the packs whose copies could stay one go separate ways all the same
    craft = None                        # what hands have practised, as it was last learned (craft.py)
''')
put('''        self.stay(p)
        p.update(t=0, last=self.count["round"]''', '''        self.stay(p)
        self.lead(p)
        p.update(t=0, last=self.count["round"]''')
put('''    def go_apart(self, p: dict):
''', '''    def lead(self, p: dict):
        """Where copies of a body stay one, what has been practised goes beside what they try out, if it can be told of this body what its joints do: see Pack.lead."""
        p["guided"] = bool(self.craft and p["stays"]) and self.crew.answer(self.crew.ask(p["hand"], "lead", p["id"], self.craft, self.weighs())) is True

    def weighs(self) -> tuple:
        """What a gain and a cost are worth beside each other to a body that plays for points."""
        gain, cost = np.array(WEIGHTS)[0, :2] / self.mind.size[:2].cpu().numpy()
        return 1., float(cost / gain)

    def go_apart(self, p: dict):
''')
put('''        p["stays"], p["parted"], self.seat["part"][p["at"]] = False, int(self.seat["k"][p["at"][0]]), self.seat["age"][p["at"]] + self.dice.integers(1, 9)
''', '''        p["stays"], p["parted"], self.seat["part"][p["at"]] = False, int(self.seat["k"][p["at"][0]]), self.seat["age"][p["at"]] + self.dice.integers(SPAN, 2 * SPAN)
        if p["guided"]:
            p["guided"] = self.crew.answer(self.crew.ask(p["hand"], "lead", p["id"], None, (1., 0.))) is True
''')
put('''        led = rows[s["lent"][rows] & (s["age"][rows] > 0)]                                     # what a hand that was led has really done is known only now
''', '''        taken = rows[now["taken"][rows] & (t > 0)]                                             # of whom it turns out only now that it was led
        w["acts"][s["t"][taken] - 1, taken], w["lent"][s["t"][taken] - 1, taken] = False, True
        led = rows[(s["lent"] | now["taken"])[rows] & (s["age"][rows] > 0)]                    # what a hand that was led has really done is known only now
''')
done()
