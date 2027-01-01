"""next61 -> next62: four mends in the life that a review has found before the trial. argv: THE COPY TO CHANGE (a fresh one)
1. A pack that is not (any longer) to be led is told so, whoever had told it otherwise before. 2. What was last found by trying is held until hands are tried out again, also over the end of a life: the practised hand is measured by it all the time.
3. A step in which eight moments are run ahead at once does not make a world too slow. 4. The moments that copies run ahead are written down when they are lived, and not when the last of them is shown."""
import sys
P = sys.argv[1] + "/studies/liquid_mind/life.py"; s = open(P).read()
for a, b in [
    ("        p[\"guided\"] = bool(self.craft and p[\"stays\"] and more > 2 * error) and self.crew.answer(self.crew.ask(p[\"hand\"], \"lead\", p[\"id\"], self.craft, self.weighs())) is True\n",
     "        may = bool(self.craft and p[\"stays\"] and more > 2 * error)\n"
     "        p[\"guided\"] = (may or bool(p.get(\"guided\"))) and self.crew.answer(self.crew.ask(p[\"hand\"], \"lead\", p[\"id\"], self.craft if may else None, self.weighs())) is True\n"),
    ("        if since > 0 and since % SPAN == 0:\n            p.setdefault(\"lived\", []).append((p[\"t\"], (p[\"n\"] - 1) * SPAN / LOOK))\n",
     "        if since % SPAN == 1:                                                                  # these eight moments were lived before the first of them was shown\n            p.setdefault(\"lived\", []).append((p[\"t\"], (p[\"n\"] - 1) * SPAN / LOOK))\n        if since > 0 and since % SPAN == 0:\n"),
    ("                if p[\"steps\"] > 8 and p[\"cost\"] > SLOW and not p[\"done\"]:  ", "                if p[\"steps\"] > 8 and p[\"cost\"] > SLOW * (1.5 if p.get(\"guided\") else 1) and not p[\"done\"]:  "),
    ("            s[\"firm\"][rows] = np.where(apart | x[\"jump\"], 0, firm - 1).clip(0)\n",
     "            led = np.isin(rows, np.concatenate([np.zeros(0, int)] + [p[\"at\"] for p in self.packs if p.get(\"guided\")]))    # beside what has been practised it is held until hands are tried out again\n"
     "            s[\"firm\"][rows] = np.where(apart | x[\"jump\"] & ~led, 0, firm - 1).clip(0)\n"),
]:
    assert s.count(a) == 1, (s.count(a), a[:100]); s = s.replace(a, b)
open(P, "w").write(s); print("through", P)
