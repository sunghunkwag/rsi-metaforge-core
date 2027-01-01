"""How many moments a second of one core the plain engines of bodies give (64 worlds, uneven time as in practice). argv: PROGRAM LIST OUT ; several side by side"""
import os, sys, time, json, signal
if __name__ == "__main__":
    os.nice(5); open("/proc/self/oom_score_adj", "w").write("960"); program, names, out = sys.argv[1:4]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import practice as P, forks
    forks.Brood.here = forks.Brood(); d = np.random.default_rng(0); os.makedirs(out, exist_ok=True)
    def late(*_): raise TimeoutError
    signal.signal(signal.SIGALRM, late)
    for name in [l.split()[0] for l in open(names) if l.strip() and not l.startswith("#")]:
        f = f"{out}/{name.replace('/', '_')}"
        try: os.mkdir(f + ".taken")
        except FileExistsError: continue
        try:
            signal.alarm(90); a = time.process_time(); g = P.Ground(name, 64, 4, 1); opened = time.process_time() - a; [g.step(d.choice([-1., 0., 1.], (g.n, g.joints)).astype(np.float32)) for _ in range(5)]; a, k = time.process_time(), 0
            while time.process_time() - a < 1.5 and k < 200: g.step(d.choice([-1., -.5, 0., .5, 1.], (g.n, g.joints)).astype(np.float32)); k += 1
            t = time.process_time() - a; r = {"name": name, "rate": k * g.n / t, "opened": opened, "D": int(g.x.shape[1]), "J": int(g.joints), "n": int(g.n)}; signal.alarm(0); g.close()
        except BaseException as e: signal.alarm(0); r = {"name": name, "why": repr(e)[:200]}
        json.dump(r, open(f + ".json", "w")); print(r, flush=True)
