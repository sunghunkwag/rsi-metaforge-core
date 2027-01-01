"""next60 -> next61 (and loops87 -> loops88): two mends that a review has found before the trial. argv: THE COPY TO CHANGE (a fresh one)
1. After all copies have gone on from where the k-th of them stood, the engine lives what the k-th does: as long as copies are one, everybody now does what it is the first one's turn to do.
2. The luck of time is the same with and without a practised hand beside what is tried: in moments that are run ahead it is drawn in the same order as in others, and who goes on where several are as good is drawn from the hand's own dice."""
import sys
P = sys.argv[1] + "/studies/liquid_mind/worlds.py"; s = open(P).read()
for a, b in [
    ("        *told, over, done, shown = self.engine.futures(raw, ticks)\n        if (by != by[:, :, like]).any():\n            met = own((*told, over, done[:, None], shown))\n",
     "        other = bool((by != by[:, :, like]).any())\n        *told, over, done, shown = self.engine.futures(in_turn(raw, like, turns, 0, each) if other else raw, ticks)    # which of those that are one is really lived depends on whose way all of them have gone\n"
     "        if other:\n            met = own((*told, over, (np.asarray(done, bool) & (np.repeat(turns, each) == 0))[:, None], shown))\n"),
    ("        late = d.random((self.worlds, self.engine.players)) < .06                              # or nothing new, where the sight comes late\n",
     "        late = d.random((self.worlds, self.engine.players)) < .06 if late is None else late    # or nothing new, where the sight comes late\n"),
    ("        ticks, here, flew, able, self.anew, taken, stands = 1, len(self.beats), False, self.able, np.zeros(b, bool), False, None\n",
     "        ticks, here, flew, able, self.anew, taken, stands, late = 1, len(self.beats), False, self.able, np.zeros(b, bool), False, None, None\n"),
    ("            (did, sight, gain, cost, ended, cut, can, ticks, stands), self.ahead = self.ahead[0], self.ahead[1:]\n",
     "            (did, sight, gain, cost, ended, cut, can, ticks, stands, late), self.ahead = self.ahead[0], self.ahead[1:]\n"),
    ("            lived.append((made, sight, gain, cost, ended, cut, can, ticks, len(self.beats)))\n",
     "            lived.append((made, sight, gain, cost, ended, cut, can, ticks, len(self.beats), self.dice.random((self.worlds, self.engine.players)) < .06))    # so that time has the same luck as where nobody runs ahead\n"),
    ("        best = int((good + 1e-9 * np.ptp(good) * self.dice.random(b)).argmax())\n", "        best = int((good + 1e-9 * np.ptp(good) * g.dice.random(b)).argmax())\n"),
    ("*(x[rows] for x in (gain, cost, ended, cut)), can, ticks, stands) for made, sight, gain, cost, ended, cut, can, ticks, stands in lived]\n",
     "*(x[rows] for x in (gain, cost, ended, cut)), can, ticks, stands, late) for made, sight, gain, cost, ended, cut, can, ticks, stands, late in lived]\n"),
]:
    assert s.count(a) == 1, (s.count(a), a[:100]); s = s.replace(a, b)
open(P, "w").write(s); print("through", P)
