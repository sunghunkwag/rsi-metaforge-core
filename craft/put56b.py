P = "/tmp/claude-0/s/727497978870/scratchpad/ways/next56/studies/liquid_mind/"
def file(name):
    global t, here
    here, t = P + name, open(P + name).read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
def done(): open(here, "w").write(t)
file("crew.py")
put("from .forks import Broken, Brood, holds\n", "from .craft import Craft\nfrom .forks import Broken, Brood, holds\n")
done()
file("life.py")
put("from .course import settle\n", "from .course import settle\nfrom .craft import SPAN\n")
put("        self.lead(p)\n        p.update(t=0", "        self.guide(p)\n        p.update(t=0")
put('''    def lead(self, p: dict):
        """Where copies''', '''    def guide(self, p: dict):
        """Where copies''')
put('''        p["stays"], p["parted"], self.seat["part"][p["at"]] = False, int(self.seat["k"][p["at"][0]]), self.seat["age"][p["at"]] + self.dice.integers(SPAN, 2 * SPAN)
        if p["guided"]:
            p["guided"] = self.crew.answer(self.crew.ask(p["hand"], "lead", p["id"], None, (1., 0.))) is True
''', '''        p["stays"], p["parted"], self.seat["part"][p["at"]] = False, int(self.seat["k"][p["at"][0]]), self.seat["age"][p["at"]] + self.dice.integers(1, 9)
        if p.get("guided"):                                                                    # what has been lived ahead is still to be shown, and the same to all of them
            p["guided"], self.seat["part"][p["at"]] = self.crew.answer(self.crew.ask(p["hand"], "lead", p["id"], None, (1., 0.))) is True, self.seat["part"][p["at"]] + SPAN
''')
put('''                p.setdefault("lived", []).append((p["t"], int(done.sum())))
''', '''                p.setdefault("lived", []).append((p["t"], int(done.sum()) + ((p["n"] - 1) * SPAN / LOOK if p.get("guided") else 0)))    # a hand for every LOOK moments; where the body is guided, copies go ahead from there as well
''')
put('''                p["splits"], p["looks"] = told["splits"], bool(p.get("looks") and told["looks"])
''', '''                p["splits"], p["looks"] = told["splits"], bool(p.get("looks") and told["looks"])
                self.guide(p)
''')
done()
