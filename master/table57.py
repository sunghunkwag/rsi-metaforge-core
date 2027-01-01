"""Practised hands beside sixteen tries, every body one witness. argv: visits.txt [-v]"""
import sys, re, collections, math
by, much = collections.defaultdict(list), {}
for l in open(sys.argv[1]):
    m = re.match(r"(\S+) visit (\d+): the practised hand \(([\d.]+) M\) (\S+) a moment, sixteen tries (\S+), (\S+) spreads", l)
    if m and float(m[3]) > 0: by[m[1]].append(float(m[6])); much[m[1]] = float(m[3])
fam = lambda n: "metaworld" if n.startswith("MetaWorld") else "safety" if n.startswith("Safety") else "muscles" if n.startswith("myo") else "other"
v = {n: sum(x) / len(x) for n, x in by.items()}
def line(name, x): m = sum(x) / len(x); e = math.sqrt(sum((a - m) ** 2 for a in x) / max(len(x) - 1, 1) / len(x)); print(f"{name}: {m:+.3f} ({e:.3f}) in {len(x)} bodies, ahead in {sum(a > 0 for a in x)}, middle {sorted(x)[len(x) // 2]:+.2f}")
if "-v" in sys.argv:
    for n, x in sorted(v.items(), key=lambda q: q[1]): print(f"  {x:+.2f}  {n} ({much[n]:.2f} M) {by[n]}")
line("all", list(v.values()))
for f in sorted(set(map(fam, v))): line(f, [x for n, x in v.items() if fam(n) == f])
