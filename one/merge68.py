"""Puts the looks out of pools beside those out of packs, where the learner reads them. argv: POOLDIR LOOKSDIR ; goes on until POOLDIR/stop is there"""
import os, sys, time, pickle, glob
src, dst = sys.argv[1:3]; seen = {}
while not os.path.exists(src + "/stop"):
    for p in glob.glob(src + "/looks/*.pkl"):
        t = os.path.getmtime(p)
        if seen.get(p) == t: continue
        time.sleep(.5); f = os.path.basename(p); new = pickle.load(open(p, "rb")); rows = [dict(r, visit=int(r["visit"]) + 100000) for r in new["looks"]]; q = f"{dst}/{f}"; old = [r for r in pickle.load(open(q, "rb"))["looks"] if r["visit"] < 100000] if os.path.exists(q) else []
        pickle.dump(dict(new, looks=old + rows), open(q + ".tmp", "wb")); os.replace(q + ".tmp", q); seen[p] = t; print(f, len(old), "+", len(rows), flush=True)
    time.sleep(5)
