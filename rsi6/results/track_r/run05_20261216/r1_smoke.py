import json, sys, time
sys.setrecursionlimit(20000)
from rsi6.improver import chain as C, gates, surface, run as RUN
B0 = "14800b2871168d6cd3f3caa9b1dfedbb0f515addb358a05131f7dd47f98eae53"
EDIT = "0bfd117f069a763c"
world = C.World()
def small(h, units):
    src = surface.read("B", h)
    g = surface.genome(src)
    g["curriculum"]["units"] = units
    return surface.load_source(surface.set_genome(src, g), "small_" + h[:8])
C.GEN_UNITS = 400.0
world.dev_panel = world.dev_panel[:24]
t0 = time.time()
rec = gates.r1(world, small(EDIT, 400.0), small(B0, 400.0), generations=2, test_units=400.0)
RUN.write("/tmp/claude-0/-home-claude/c631f975-4be5-548f-9877-e6eaa52dc572/scratchpad/r1_smoke.json", rec)
print("seconds", round(time.time() - t0, 1), "holds", rec["holds"], "void", rec["void"])
print(json.dumps(rec["compared"], indent=1)[:1500])
