import os, sys, pickle, collections
os.nice(9); open("/proc/self/oom_score_adj", "w").write("960"); sys.path.insert(0, sys.argv[1])
import numpy as np
from studies.liquid_mind.life import Life
kept = pickle.load(open(sys.argv[2], "rb")); Life._carry(kept); mem = kept["memory"].visits
r = next(iter(next(iter(mem.values())).values())); print({k: (getattr(v, "shape", None) or (v if not isinstance(v, (dict, list)) else type(v).__name__)) for k, v in r.items()})
by = collections.defaultdict(lambda: collections.defaultdict(list))
for v, ks in mem.items():
    for k, q in ks.items(): by[q["name"], int(q["round"][0]) // 1][v].append(k)
worlds = collections.defaultdict(set)
for v, ks in mem.items():
    for q in ks.values(): worlds[q["name"]].add(v)
print(len(mem), "visits", len(worlds), "worlds; visits per world", sorted((len(v) for v in worlds.values()), reverse=True)[:40])
