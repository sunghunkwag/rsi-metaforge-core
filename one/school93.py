"""More visits to learn from, without end: the body with the fewest visits comes next; looks72.py makes some new ones of it in plain pools, each with laws of its own, and they go into the store on the disk (shaken93.Store). Several side by side share the work.
argv: STORE BODIES.txt(the learner's: lines with one word) ; env VISITS=24 (in one go) MOST=400 (then a body has enough) NICE=19 SPELL=900 (seconds for a go, at most) ROOM=1500 (MB of the disk that stay free) ; stop file STORE/stop"""
import os, sys, time, pickle, shutil, subprocess
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [S + "ways/next55", S + "one"]; sys.dont_write_bytecode = True
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 19))); import numpy as np, torch; torch.set_num_threads(1); from shaken93 import Store
    at, bodies = sys.argv[1], [l.split()[0] for l in open(sys.argv[2]) if len(l.split()) == 1]; VISITS, MOST, SPELL, ROOM = int(E("VISITS", 24)), int(E("MOST", 400)), float(E("SPELL", 900)), float(E("ROOM", 1500)); os.makedirs(at + "/took", exist_ok=True); bad = {}
    def visits(f): q = Store(f"{at}/{f}"); n = q.full(); m = np.array(np.memmap(q.path + "/meta", "i8", "r", shape=(n, 3))[:, 0]) if n else np.zeros(0, int); return len(set(m.tolist())), m
    while not os.path.exists(at + "/stop"):
        if shutil.disk_usage(at).free / 1e6 < ROOM: print("the disk is full", flush=True); break
        have = sorted((visits(f)[0] + 50 * bad.get(f, 0), f) for f in bodies if os.path.exists(f"{at}/{f}/size")); took = None
        for n, f in have:
            if n >= MOST: break
            try: os.mkdir(f"{at}/took/{f}"); took = f; break
            except FileExistsError:
                if time.time() - os.path.getmtime(f"{at}/took/{f}") > 3 * SPELL: shutil.rmtree(f"{at}/took/{f}", ignore_errors=True)
        if took is None:
            if have[0][0] >= MOST: break
            time.sleep(5); continue
        t0, out = time.time(), f"{at}/new_{os.getpid()}"; n, m = visits(took); dice = 700 + int(max([v // 1000 - 700 for v in m if v >= 700000], default=-1) + 1); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
        try:
            slow = took.startswith(("MetaWorld", "Safety", "Quad")); side = 4 if slow else 8; few = any(x in took for x in ("H1", "G1", "Mjlab")) or took.startswith(("myo", "Panda", "Spot")); rounds = max(1, VISITS // (8 if few else side)); teacher = next(q for q in (f"{S}master/{d}/{took}" for d in ("new", "judged")) if os.path.exists(q))
            subprocess.run([sys.executable, "-u", "-W", "ignore", S + "one/looks72.py", S + "ways/next55", out, teacher], env={**os.environ, "DICE": str(dice), "SIDE": str(side), "ROUNDS": str(rounds), "NICE": "0"}, timeout=SPELL, stdout=open(f"{at}/new.log", "a"), stderr=subprocess.STDOUT)
            rows = pickle.load(open(f"{out}/looks/{took}", "rb"))["looks"]; k = Store(f"{at}/{took}").add([dict(r, visit=int(r["visit"]) + dice * 1000) for r in rows]); print(time.strftime("%H:%M"), f"{took[:-4]}: {n} -> {visits(took)[0]} visits, {k} looks, {time.time() - t0:.0f} s", flush=True)
        except Exception as e: bad[took] = bad.get(took, 0) + 1; print(time.strftime("%H:%M"), took, "broke", repr(e)[:200], flush=True)
        finally: shutil.rmtree(out, ignore_errors=True); shutil.rmtree(f"{at}/took/{took}", ignore_errors=True)
    print("end", flush=True)
