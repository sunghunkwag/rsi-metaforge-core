"""loops84: a guided pack goes ahead again and again, and does not wait for hands to be tried out (applied once to a fresh copy of loops83)."""
p = "/tmp/claude-0/s/727497978870/scratchpad/ways/loops84/studies/liquid_mind/"; s = open(p + "worlds.py").read()
def put(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
put("        self.runs, self.leads = False, best > 0\n", "        self.runs, self.leads, self.since = True, best > 0, self.since + SPAN                     # and so it goes on until they are all done with it\n        if self.since > FRESH:\n            g.forget()\n")
put("        self.runs = self.guide.sums is not None\n", "        self.runs, self.since = self.guide.sums is not None, 0\n")
put("    guide, runs, leads, ahead = None, False, False, ()", "    guide, runs, leads, ahead, since = None, False, False, (), 0")
put("from .craft import ", "from .craft import FRESH, ")
open(p + "worlds.py", "w").write(s)
s = open(p + "craft.py").read()
put("LAGS, SPAN, CALM = 3, 8, 6.", "LAGS, SPAN, CALM, FRESH = 3, 8, 6., 8")
put("    def follow(self, copy: int):", "    def forget(self):\n        \"\"\"What the last look has shown is too old to go by.\"\"\"\n        for k in (self.best, self.leans, self.told):\n            k[:] = 0\n\n    def follow(self, copy: int):")
open(p + "craft.py", "w").write(s)
