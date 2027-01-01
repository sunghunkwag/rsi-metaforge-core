"""What is it that the one hand has learned by heart of the looks: the chance in them (which hands were tried), or the visits themselves (their laws and places)? Off with looks it has learned from; with the same looks when only some of their sixteen hands are counted; with looks of new visits. argv: PROGRAM DIR NET.pkl NEWLOOKS NAMES.. ; env HANDS=12"""
import os, sys, pickle, time
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, at, path, new, *names = sys.argv[1:]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand67 as h
    torch.set_num_threads(1); k = pickle.load(open(path, "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); H = int(os.environ.get("HANDS", 12)); full = h.look
    def some(x0, mean, off, hands, g, alive, over, ticks):
        i = np.sort(dice.permutation(len(hands))[:H]); z = off[i]; live = alive[i]; m = (z * live[..., None]).sum(0) / np.maximum(live.sum(0), 1)[:, None]; return full(x0, mean + m, (z - m) * live[..., None], hands[i], g[i], live, over[i], ticks)
    for name in names:
        f = name.replace("/", "_") + ".pkl"; D, J, much = map(int, open(f"{at}/store/{f}.size").read().split()); lived = h.Lived(f"{at}/store/{f}", D, J, much); head = nn.ModuleList([h.Head(D), h.Head(J)])
        for what, where, how in (("learned from", S + "one/g67/looks/" + f, full), (f"learned, {H} of 16 hands", S + "one/g67/looks/" + f, some), ("new", new + "/looks/" + f, full), (f"new, {H} of 16 hands", new + "/looks/" + f, some)):
            if not os.path.exists(where): continue
            dice = np.random.default_rng(3); h.look = how; t0 = time.time(); looks, r = h.Looks(where), []; t0 = time.time() - t0
            for n in (1, 2, 4, 8, 12):
                h.d = np.random.default_rng(7)
                with torch.no_grad(): r.append(np.mean([float(h.lesson(net, head, looks, lived, 24, 48, n)[0]) for _ in range(6)]))
            print(f"{name:20s} {what:26s} ({len(looks.visit)} looks, {t0:.1f} s to sum): off after 1 2 4 8 12 looks " + " ".join(f"{x:.3f}" for x in r) + f" | {np.mean(r):.3f}", flush=True)
