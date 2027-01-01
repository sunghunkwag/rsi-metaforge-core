"""Puts looks of further pools beside those that are there, where the learner reads them: visits keep numbers of their own by folder. argv: LOOKSDIR POOLDIR=OFFSET.. ; goes on until POOLDIR/stop is there"""
import os, sys, time, pickle, glob
dst, pools = sys.argv[1], [(a.split("=")[0], int(a.split("=")[1])) for a in sys.argv[2:]]; seen = {}
while not any(os.path.exists(p + "/stop") for p, _ in pools):
    for src, off in pools:
        for p in glob.glob(src + "/looks/*.pkl"):
            t = os.path.getmtime(p)
            if seen.get(p) == t: continue
            time.sleep(.5); f = os.path.basename(p); new = pickle.load(open(p, "rb")); rows = [dict(r, visit=int(r["visit"]) + off) for r in new["looks"]]; q = f"{dst}/{f}"
            if not os.path.exists(q): continue
            old = [r for r in pickle.load(open(q, "rb"))["looks"] if not off <= r["visit"] < off + 100000]
            pickle.dump(dict(new, looks=old + rows), open(q + ".tmp", "wb")); os.replace(q + ".tmp", q); seen[p] = t; print(time.strftime("%H:%M"), f, len(old), "+", len(rows), flush=True)
    time.sleep(5)
