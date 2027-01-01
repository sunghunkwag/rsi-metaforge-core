P = "/tmp/claude-0/s/727497978870/scratchpad/ways/next56/studies/liquid_mind/"
t = open(P + "worlds.py").read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)

# readings in the units of the visit, for many moments at once
put('''        """In the units of this visit."""
        return np.nan_to_num(np.take_along_axis(x.astype(np.float32), self.order, 1), nan=0., posinf=1e6, neginf=-1e6).clip(-1e12, 1e12) * self.unit
''', '''        """In the units of this visit, (.., bodies, count)."""
        return np.nan_to_num(np.take_along_axis(x.astype(np.float32), np.broadcast_to(self.order, x.shape), -1), nan=0., posinf=1e6, neginf=-1e6).clip(-1e12, 1e12) * self.unit
''')
put("from .forks import Broken, Split, flat\n", "from .craft import KEEPS, MOST, SPAN, Guide\nfrom .forks import Broken, Split, flat\n")
put('''    """Bodies that live in one world. `step` takes their moves and writes what each of them meets into the rows `at` of the shared arrays `out`."""

''', '''    """Bodies that live in one world. `step` takes their moves and writes what each of them meets into the rows `at` of the shared arrays `out`."""

    guide, runs, leads, ahead = None, False, False, ()                                         # the practised hand of this body, see craft.py; whether copies go ahead with the next moment; whether the hand that has won there moves this one;
                                                                                               # and what has been lived there and is still to be shown

''')
put('''        if self.road is not None:
            return len(self.beats) < self.loose
        return np.broadcast_to''', '''        if self.road is not None:
            return len(self.beats) < self.loose
        if self.guide is not None:
            return np.full(self.n, self.leads)
        return np.broadcast_to''')
put('"lent": False, "flew": True, "past": False}.items():', '"lent": False, "taken": False, "flew": True, "past": False}.items():')
put('''        ticks, here, flew, able, self.anew = 1, len(self.beats), False, self.able, np.zeros(b, bool)
''', '''        ticks, here, flew, able, self.anew, taken, stands = 1, len(self.beats), False, self.able, np.zeros(b, bool), False, None
''')
put('''            did = np.full(b, -1) if self.buttons else did / (t + 1 - here)
        else:
''', '''            did = np.full(b, -1) if self.buttons else did / (t + 1 - here)
        elif self.ahead or self.runs:                                                          # the best of what copies have gone ahead to do is shown moment by moment
            if not self.ahead:
                self._run_ahead(moves)
            (did, sight, gain, cost, ended, cut, can, ticks, stands), self.ahead = self.ahead[0], self.ahead[1:]
            taken = not lent[0] and bool((np.abs(did - self._wired(moves)) > 1e-3).any())      # the mind had not been told that its hand would be led
            self.leads = self.leads and bool(self.ahead)
        else:
''')
put('''            if self.buttons:
                raw = self.perm[rows, moves]
            else:
                raw = np.empty_like(moves, np.float32)
                np.put_along_axis(raw, self.perm, moves * self.turned, 1)
            if road is not None and lent.any():''', '''            raw = self.perm[rows, moves] if self.buttons else self._wired(moves)
            if road is not None and lent.any():''')
put('''                cut = cut | self.homing                                                        # now all of them go back, and whatever else they were in ends here
        if moves is not None:
            self.stands.append(len(self.beats))
''', '''                cut = cut | self.homing                                                        # now all of them go back, and whatever else they were in ends here
            if self.guide is not None:
                self.guide.see(self.reads(sight), moves, gain, cost, ticks, ended | cut)
        if moves is not None:
            self.stands.append(stands or len(self.beats))
''')
put('''out["flew"][at], out["past"][at] = 255, -1, self.lent(), flew, self.past
        if moves is not None and (self.led or lent.any()):''', '''out["flew"][at], out["past"][at], out["taken"][at] = 255, -1, self.lent(), flew, self.past, taken
        if moves is not None and (self.led or lent.any() or taken):''')
# what reaches the world
put('''        rows, ticks = np.arange(self.n), np.full(long, 1 if self.engine.turns else max(int(self.pace), 1))
        moves = np.moveaxis(hands, 2, 1) if self.buttons and hands.ndim == 3 else np.repeat(hands[:, None], long, 1)
''', '''        rows, ticks, had = np.arange(self.n), np.full(long, 1 if self.engine.turns else max(int(self.pace), 1)), 1
        moves = np.moveaxis(hands, 2, 1) if self.buttons and hands.ndim == 3 else np.repeat(hands[:, None], long, 1)
''')
put('''        if self.buttons:
            raw = self.perm[rows, moves]
        else:
            raw = np.empty_like(moves, np.float32)
            np.put_along_axis(raw, np.broadcast_to(self.perm, moves.shape), moves * self.turned, -1)
        late = np.broadcast_to''', '''        raw = self.perm[rows, moves] if self.buttons else self._wired(moves)
        late = np.broadcast_to''')
put('''                take_over(met, (*told, over, done[:, None], shown), np.repeat(turns, each) == t)
''', '''                take_over(met, (*told, over, done[:, None], shown), np.repeat(turns, each) == t)
                had = t + 1
''')
put('''            *told, over, done, shown = met
            done = done[:, 0]
        return *told,''', '''            *told, over, done, shown = met
            done = done[:, 0]
        if self.guide is not None:
            self._listen(hands, *told, over, done, ticks, shown, had)
        return *told,''')
put('''    def _same(self) -> np.ndarray:
        """For every world the first of those''', '''    def _wired(self, moves: np.ndarray) -> np.ndarray:
        """What joints do when hands are turned so, (.., bodies, joints)."""
        raw = np.empty_like(moves, np.float32)
        np.put_along_axis(raw, np.broadcast_to(self.perm, moves.shape), moves * self.turned, -1)
        return raw

    def reads(self, sight=None, moments: int = 0) -> np.ndarray | None:
        """All that the bodies read in a sight, or in the last moments of every future, in the order and the units of this visit, (.., bodies, readings); nothing, where there is more to be seen than a few readings."""
        if not all(isinstance(sheet, Readings) for _, sheet in self.sheets) or sum(sheet.count for _, sheet in self.sheets) > MOST:
            return None
        sight = self.sight if sight is None else sight
        part = lambda path: [x[:, -moments:].reshape(len(x), moments, self.n, -1) if moments else x.reshape(self.n, -1) for x in (np.asarray(reach(sight, q)) for q in path)]    # noqa: E731
        return np.concatenate([sheet.units(np.concatenate(part(path), -1)) for path, sheet in self.sheets], -1)

    # -- a hand that has practised
    def lead(self, craft, weigh: tuple):
        """From the next time that hands are tried out, what has been practised goes beside them. craft: see craft.py, or nothing any more; weigh: what a gain and a cost are worth beside each other."""
        x = None if craft is None or not self.joints or self.engine.players > 1 or self.litter < self.worlds or self.road is not None or self.led or self.masks else self.reads()
        if x is None:
            self.guide = None                                                                  # what has been lived ahead is still shown to its end
            return
        self.guide = Guide(craft, self.n, x.shape[1], self.joints, weigh, np.random.default_rng([self.seed, 4, self.age]))
        self.guide.arrive(x)

    def _listen(self, hands: np.ndarray, gain, cost, over, done, ticks, shown, had: int):
        """The practised hand hears what has come of hands that were tried out: as long as copies are one, of those of the first `had` of them."""
        both, sees = lambda x: np.concatenate([x[..., b] for b in range(had)]), self.reads(shown, len(ticks))                                                                                  # noqa: E731
        self.guide.hear(np.concatenate([sees[:, :, b] for b in range(had)]), np.concatenate([hands[:, b] for b in range(had)]), both(gain), both(cost), both(over), both(done), ticks)
        self.runs = self.guide.sums is not None

    def _run_ahead(self, moves: np.ndarray):
        """Hands have just been tried out, and for some moments copies go on from there: the first does what was found by trying, the others what the practised hand does, each a little otherwise. Then all of them go on from
        where the best has come to, by what really came and by what that place is worth; nobody sees any more of it than the way that has led there."""
        g, b, lived, brought, left, far = self.guide, self.n, [], np.zeros(self.n), 1., len(self.log)
        for _ in range(SPAN):
            hands = g.moves()
            hands[0] = moves[0]
            made = self._wired(hands.astype(np.float32))
            self.queue = np.concatenate([made[:, None], self.queue[:, :-1]], 1)
            sight, gain, cost, ended, cut, can, _, ticks = self._moment(self.queue[np.arange(b), self.delay], self._ticks())
            g.see(self.reads(sight), hands, gain, cost, ticks, ended | cut)
            brought, left = brought + left * (gain * g.weigh[0] + cost * g.weigh[1]), left * KEEPS ** ticks
            lived.append((made, sight, gain, cost, ended, cut, can, ticks, len(self.beats)))
        good = brought + left * g.worth()
        best = int((good + 1e-9 * np.ptp(good) * self.dice.random(b)).argmax())
        rows = np.full(b, best)
        self.engine.gather(best)
        g.follow(best)
        self.log[far:], self.sums[-SPAN:] = [x[rows] for x in self.log[far:]], [x[rows] for x in self.sums[-SPAN:]]
        for k in self.OWN:
            setattr(self, k, getattr(self, k)[rows])
        self.ahead = [(made[rows], taken_from(sight, rows), *(x[rows] for x in (gain, cost, ended, cut)), can, ticks, stands) for made, sight, gain, cost, ended, cut, can, ticks, stands in lived]
        self.runs, self.leads = False, best > 0

    def _same(self) -> np.ndarray:
        """For every world the first of those''')
put('''def own(told):
    """A copy of what was told''', '''def taken_from(sight, rows: np.ndarray):
    """What these bodies see."""
    if isinstance(sight, dict):
        return {k: taken_from(v, rows) for k, v in sight.items()}
    return tuple(taken_from(v, rows) for v in sight) if isinstance(sight, tuple) else None if sight is None else np.asarray(sight)[rows]


def own(told):
    """A copy of what was told''')
put('''"lent": np.zeros(bodies, bool), "flew": np.zeros(bodies, bool),''', '''"lent": np.zeros(bodies, bool), "taken": np.zeros(bodies, bool), "flew": np.zeros(bodies, bool),''')
open(P + "worlds.py", "w").write(t)
