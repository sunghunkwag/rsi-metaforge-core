"""Bodies that have practised are given to the one hand as soon as their looks are there: those whose practised hand brings more than standing still does, by more than twice the error; what has learned nothing teaches nothing. argv: DIR(of the one hand) LOOKS NEAR HANDS.. ; ends with DIR/stop"""
import os, sys, time, glob, pickle
import numpy as np
S = "/tmp/claude-0/s/727497978870/scratchpad/"
def verdict(path):
    k = pickle.load(open(path, "rb")); r = np.nan_to_num(k["tale"][-1][2]).mean(0); e = r.std() / len(r) ** .5; return float(r.mean()), float(k["still"]), float(e), r.mean() > k["still"] + 2 * e + 1e-9
if __name__ == "__main__":
    sys.path.insert(0, S + "ways/next55"); at, looks, near, *dirs = sys.argv[1:]; told = set()
    while not os.path.exists(at + "/stop"):
        have = {l.split()[0] for l in open(at + "/bodies.txt") if l.strip()}
        for p in [p for d in dirs for p in sorted(glob.glob(d + "/*.pkl"), key=os.path.getmtime)]:
            f = os.path.basename(p)
            if p in have or p in told or f.startswith("visit_") or not os.path.exists(f"{looks}/{f}") or not os.path.exists(f"{near}/{f}.size"): continue
            if os.path.exists(p[:-4] + ".log") and not open(p[:-4] + ".log", errors="replace").read().rstrip().endswith("end"): continue
            a, b, e, good = verdict(p); told.add(p); many = len(pickle.load(open(f"{looks}/{f}", "rb"))["looks"]); few = many < 100        # a body whose sixteen worlds come apart gives one look a visit, which would be learned by heart
            good = good and not few
            if good: open(at + "/bodies.txt", "a").write(p + "\n")
            line = f"{time.strftime('%H:%M')} {f[:-4]} brings {a:.4g} ({e:.2g}), standing still {b:.4g}: {'teaches' if good else f'only {many} looks' if few else 'does not teach'}"; print(line, flush=True); open(at + "/grow.txt", "a").write(line + "\n")
        if "--once" in sys.argv: break
        time.sleep(15)
