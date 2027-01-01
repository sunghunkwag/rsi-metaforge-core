"""How many looks out of how many visits every body has to learn from. argv: FOLDER"""
import sys, os, glob, pickle, numpy as np; os.nice(19)
all_ = []
for f in sorted(glob.glob(sys.argv[1] + "/*.pkl")):
    r = pickle.load(open(f, "rb")); v = np.array([x["visit"] for x in r["looks"]]); all_.append((len(set(v.tolist())), len(v), r["D"], r["J"], os.path.basename(f)[:-4]))
    del r
for n, k, D, J, name in sorted(all_): print(f"{n:4d} visits {k:5d} looks {D:4d} x {J:2d} {name}")
print(len(all_), "bodies; visits: middle", int(np.median([x[0] for x in all_])))
