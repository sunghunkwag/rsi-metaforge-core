"""What could one body hand on at most to a body of the same world with other wires, by the simplest law there is? A law of all other worlds is taken off first (what slow weights can know); what is left is learned by least
squares from one body's stretches and asked of the other body's, beside what a body learns from its own other stretches, and beside a body of a foreign world. argv: PROGRAM CHECKPOINT WORLDS name=SLOW .. (a file /eye_*.pkl holds only an eye)"""
import os, sys, pickle, time, collections
os.nice(int(os.environ.get("NICE", "7"))); open("/proc/self/oom_score_adj", "w").write("950"); os.environ.update(LRU_CACHE_CAPACITY="1", ONEDNN_PRIMITIVE_CACHE_CAPACITY="1"); sys.path.insert(0, sys.argv[1])
import numpy as np, torch   # noqa: E402
torch.set_num_threads(1); torch.set_grad_enabled(False)
from studies.liquid_mind import aside as A, learn as LM   # noqa: E402
from studies.liquid_mind.life import Life   # noqa: E402
from studies.liquid_mind.mind import Mind, LEVELS, N   # noqa: E402
kept = pickle.load(open(sys.argv[2], "rb")); Life._carry(kept); mem = kept["memory"].visits; T = LM.T; dice = np.random.default_rng(7)
bodies = collections.defaultdict(lambda: collections.defaultdict(list))
for v, ks in mem.items():
    for k, r in ks.items(): bodies[r["name"]][np.asarray(r["signs"]).tobytes()].append((k, v))
LEAST, MOST = int(os.environ.get("LEAST", 4)), 8
worlds = {}
for name, them in bodies.items():
    good = [[(v, k) for k, v in sorted(keys)] for keys in them.values() if len(keys) >= LEAST]
    if len(good) >= 2: worlds[name] = [g if len(g) <= MOST else [g[i] for i in sorted(dice.choice(len(g), MOST, replace=False))] for g in [good[i] for i in dice.permutation(len(good))[:3]]]
names = [sorted(worlds)[i] for i in dice.permutation(len(worlds))[:int(sys.argv[3])]]
print(len(bodies), "worlds,", len(worlds), "with two bodies of", LEAST, "stretches or more;", len(names), "asked,", sum(len(worlds[n]) for n in names), "bodies,", sum(len(g) for n in names for g in worlds[n]), "stretches", flush=True)
KS, LOOSE = (1, 4, 16), (.03, .1, .3, 1., 3.)
def bend(X, Y, los):                                                                           # ridge, many strengths at once: (D, D), (D, N) -> list of laws
    lam, U = (q.float() for q in torch.linalg.eigh(X.double())); w = U.T @ Y; return [U @ (w / (lam.clamp_min(0) + lo).unsqueeze(-1)) for lo in los]
for arg in sys.argv[4:]:
    if "=" not in arg: continue
    title, path = arg.split("=", 1); mind = Mind()
    if "/eye_" in path: mind.load_state_dict({n: torch.from_numpy(v) for n, v in pickle.load(open(path, "rb")).items()}, strict=False)
    else: A.put_on(mind, A.slow_of(path, True)["slow"])
    mind.eval(); learner = LM.Learner(mind, 0); began = time.time(); data = {}
    for w, name in enumerate(names):
        for g, keys in enumerate(worlds[name]):
            part = [mem[v][k] for v, k in keys]; b = learner._put(part, [], 0); x, dx, x_far, stir = learner.sights(b); own = learner.latents(b, x, x_far, stir)[0][:, 1:]; sure = b["sure"]; life = b["jump"].long().cumsum(0); clock = b["dt"].float().cumsum(0); S_ = len(part)
            for k in KS:
                t0 = torch.arange(1, T - k); t1 = t0 + k; ok = sure[t0] & sure[t1] & sure[t0 - 1] & (life[t0 - 1] == life[t1]); who = torch.arange(S_).expand(len(t0), S_)[ok]; tt = t0.view(-1, 1).expand(len(t0), S_)[ok]
                if len(who) < 60: continue
                span = clock[tt + k, who] - clock[tt, who]; tau = (span / span.mean() - 1).clamp(-1, 2)
                for l in range(LEVELS): data[k, l, w, g] = (own[l, tt, who], own[l, tt + k, who], own[l, tt, who] - own[l, tt - 1, who], tau, who)
    out = {}
    for k in KS:
        for l in range(LEVELS):
            items = {(w, g): d for (kk, ll, w, g), d in data.items() if kk == k and ll == l}
            size = torch.stack([(y0 - y0.mean(0)).square().sum(-1).mean() for y0, *_ in items.values()]).mean().sqrt()
            def form(d, c):
                y0, y1, dy, tau, _ = d; return torch.cat([(y0 - c) / size, dy / size, torch.full((len(y0), 1), .3), .3 * tau.unsqueeze(1)], 1), (y1 - y0) / size
            whole = {}
            for key, d in items.items(): F_, z = form(d, d[0].mean(0)); whole[key] = (F_.T @ F_ / len(F_), F_.T @ z / len(F_))
            XX, XY = sum(a for a, _ in whole.values()), sum(b for _, b in whole.values()); many = len(whole)
            for (w, g), d in items.items():
                mates = [key for key in items if key[0] == w and key[1] != g]; strangers = [key for key in items if key[0] != w]
                if not mates: continue
                inside = [key for key in items if key[0] == w]; base = bend(XX - sum(whole[q][0] for q in inside), XY - sum(whole[q][1] for q in inside), [.003 * many])[0]    # what holds in all other worlds
                rest = lambda key, c=None: (lambda F_, z: (F_, z - F_ @ base))(*form(items[key], items[key][0].mean(0) if c is None else c))   # noqa: E731
                law = lambda F_, r: bend(F_.T @ F_ / len(F_), F_.T @ r / len(F_), [q / 32 for q in LOOSE])   # noqa: E731
                learned = {"other": law(*rest(mates[0])), "strange": law(*rest(strangers[int(dice.integers(len(strangers)))]))}
                who = d[4]
                for h in who.unique().tolist():
                    a = who == h; f = ~a
                    if a.sum() < 8 or f.sum() < 60: continue
                    c = d[0][f].mean(0); F_, r = rest((w, g), c); z = (d[1][a] - c) / size; moved = (d[1][a] - d[1][a].mean(0)).square().sum() / size ** 2; e = [float(moved), float(z.square().sum()), float(r[a].square().sum())]
                    mine = law(F_[f], r[f])
                    for laws in (mine, learned["other"], learned["strange"]): e += [float((r[a] - F_[a] @ W).square().sum()) for W in laws]
                    # both: first what the other body knows, then what is left learned by oneself
                    out.setdefault((k, l), {}).setdefault(w, []).append(np.array(e))
    print(f"== {title} ({time.time() - began:.0f} s): left by the law of all other worlds, against the movement in the stretch | spared of that by a law from the body's own other stretches; from a body with other wires in the same world; from a body of a foreign world (best strength, error over worlds)")
    for k in KS:
        line = []
        for l in range(LEVELS):
            per = np.array([np.sum(v, 0) for v in out[k, l].values()]); per = per[per[:, 0] > .05 * np.median(per[:, 0])]; per = per / per[:, :1]; m = per.mean(0); n = len(LOOSE); cell = f"{m[2]:.2f}"
            for j in range(3):
                got = [1 - m[3 + j * n + q] / m[2] for q in range(n)]; q = int(np.argmax(got)); D = per[:, 2] - per[:, 3 + j * n + q]; cell += f" {got[q]:+.3f}({D.std() / len(D) ** .5 / m[2]:.3f})"
            line.append(cell)
        print(f"   {k:2d}: " + " || ".join(line), flush=True)
