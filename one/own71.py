"""The one hand betters itself by its own practice, in every body it knows: it lives whole visits at the speed of the engines, knows of its wires only what some looks have shown, sways a little, and does more often what brought more than was to be expected. What was to be expected is said by the judge of each body, who is told everything
and is needed for nothing but practice. So that no body is forgotten meanwhile, a lesson out of what was lived in another one goes with every step: what its teacher does there, or, once the one hand brings more than that teacher, what it did itself when it was there last.
Any number of these may run side by side: they push one and the same weights, which lie in DIR/w.f32.
argv: PROGRAM DIR INIT(all.pkl of a learner) ; DIR/bodies.txt: a teacher's file a line, " left" behind it: never touched, " own": its teacher is worth nothing, so it goes by nothing but its own practice ; env OTHERS=3 (lessons in other bodies with every step) ROOM=600 (megabytes for the worlds of a visit) NICE WORLDS=64 LAWS=4 LONG=128 (moments of a round) ROUNDS=4 (of a visit) EPOCHS=4 BATCH=24 (visits) MANY=64 (moments of each) KEEN=1e-4 LOUD=.3 HOLD=3 STORE NEAR LOOKS ; ends with DIR/stop"""
import os, sys, time, pickle, json, zlib, mmap, signal
import multiprocessing as mp
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("950"); program, at, init = sys.argv[1:4]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    import hand67 as h
    forks.Brood.here = forks.Brood(); torch.set_num_threads(1); d = h.d = np.random.default_rng([70, os.getpid(), int(time.time())]); torch.manual_seed(int(d.integers(2 ** 31)))
    N, LAWS, T, ROUNDS, EPOCHS, B, MANY, LOUD, HOLD, WORTH, AUX = (int(E("WORLDS", 64)), int(E("LAWS", 4)), int(E("LONG", 128)), int(E("ROUNDS", 4)), int(E("EPOCHS", 4)), int(E("BATCH", 24)), int(E("MANY", 64)), float(E("LOUD", .3)), float(E("HOLD", 3)), float(E("WORTH", .1)), float(E("AUX", .05)))
    weigh, GAMMA, LAM = (1., -1.27), P.FADE_, .95; STORE, NEAR, LOOKS = E("STORE", S + "one/k3/store"), E("NEAR", S + "one/g67/near:" + S + "one/p68/near").split(":"), E("LOOKS", S + "one/g67/looks"); [os.makedirs(f"{at}/{x}", exist_ok=True) for x in ("took", "own", "sums", "judges", "good")]; root = lambda f: zlib.crc32(f.encode()) % (1 << 20)
    k0 = torch.load(init, weights_only=False); net = h.One(); net.load_state_dict(k0["net"]); names = [n for n, _ in net.named_parameters()]; params = list(net.parameters()); sizes = [p.numel() for p in params]; total = sum(sizes)
    if not os.path.exists(at + "/w.f32"):
        try:
            os.mkdir(at + "/took/first"); w = np.memmap(at + "/w.tmp", np.float32, "w+", shape=(2, total)); i = 0
            for n, p, k in zip(names, params, sizes): w[0, i:i + k] = p.data.numpy().reshape(-1); w[1, i:i + k] = k0["mean"][n].numpy().reshape(-1); i += k
            w[0] = w[1]; w.flush(); os.replace(at + "/w.tmp", at + "/w.f32")                 # it begins with the mean of the learner's weights
        except FileExistsError: pass
        while not os.path.exists(at + "/w.f32"): time.sleep(.2)
    w = np.memmap(at + "/w.f32", np.float32, "r+", shape=(2, total)); i, means = 0, []
    for p, k in zip(params, sizes): p.data = torch.from_numpy(w[0, i:i + k]).view(p.shape); means.append(torch.from_numpy(w[1, i:i + k]).view(p.shape)); i += k
    opt = torch.optim.Adam(params, float(E("KEEN", 1e-4)), betas=(.9, .99), eps=1e-6); steps, saved, t00 = 0, time.time(), time.time(); buffers = {n: b for n, b in net.named_buffers()}
    class Sums(h.Looks):
        """All looks of a body as sums, on the disk, so that all that learn side by side have them only once."""
        def __init__(s, f):
            p = f"{at}/sums/{f}"; src = f"{LOOKS}/{f}"; age = os.path.getmtime(src)
            if not (os.path.exists(p + "/done") and float(open(p + "/done").read()) >= age):
                import shutil
                t = f"{p}.{os.getpid()}"; os.makedirs(t, exist_ok=True); h.Looks.__init__(s, src); [np.save(f"{t}/{k}.npy", v.numpy()) for k, v in s.all.items()]; np.save(t + "/who.npy", np.stack([s.delay, s.visit, s.age])); open(t + "/size", "w").write(f"{s.D} {s.J}"); open(t + "/done", "w").write(str(age)); shutil.rmtree(p, True); os.rename(t, p)
            s.D, s.J = map(int, open(p + "/size").read().split()); s.all = {k: torch.from_numpy(np.load(f"{p}/{k}.npy", mmap_mode="c")) for k in h.KEYS}; s.delay, s.visit, s.age = np.load(p + "/who.npy"); s.first = {w: [np.flatnonzero((s.visit == v)) for v in np.unique(s.visit[s.delay == w])] for w in range(4)}; s.same = {w: np.flatnonzero(s.delay == w) for w in range(4)}; every = [np.flatnonzero(s.visit == v) for v in np.unique(s.visit)]; s.first = {w: s.first[w] or every for w in range(4)}; s.same = {w: s.same[w] if len(s.same[w]) else np.arange(len(s.delay)) for w in range(4)}
    looks, heads, teachers, alone, wrong, OTHERS = {}, {}, {}, set(), {}, int(E("OTHERS", 3))
    def body(p):
        f = os.path.basename(p)
        if f not in looks: looks[f] = Sums(f)
        if f not in teachers:
            q = pickle.load(open(p, "rb")); j = {n: torch.from_numpy(np.array(v)) for n, v in q["judge"].items()}; a = "abc" if "a.weight" in j else "024"; judge = nn.Sequential(nn.Linear(j[a[0] + ".weight"].shape[1], 128), nn.SiLU(), nn.Linear(128, 128), nn.SiLU(), nn.Linear(128, 1)); judge.load_state_dict({f"{i}.{x}": j[f"{k}.{x}"] for i, k in zip("024", a) for x in ("weight", "bias")})
            hand = {n: torch.from_numpy(np.array(v)) for n, v in q["hand"].items()}; r = np.nan_to_num(q["tale"][-1][2]); teachers[f] = {"name": q["name"], "know": q["know"], "unit": float(q["unit"]), "judge": judge, "hand": hand, "home": float(r.mean())}
        return f, looks[f], teachers[f]
    def teaches(f, x):
        w = teachers[f]["hand"]; return torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(x, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"]))
    stores = {}
    def store(f):
        """What was lived in this body: what it did itself there once it is better than its teacher, what its teacher does otherwise."""
        good = f in alone or os.path.exists(f"{at}/good/{f}"); where = [f"{at}/own/{f}"] if good or os.path.exists(f"{at}/own/{f}.size") and d.random() < .5 else [f"{STORE}/{f}", *(f"{q}/{f}" for q in NEAR)]; where = [q for q in where if os.path.exists(q + ".size")]
        if not where: return None
        q = where[int(d.integers(len(where)))]
        if q not in stores: stores[q] = h.Lived(q, *map(int, open(q + ".size").read().split()))
        return stores[q] if stores[q].full() else None
    def head(f, D, J):
        if f not in heads:
            heads[f] = nn.ModuleList([h.Head(D), h.Head(J)])
            if f in k0["heads"]: heads[f].load_state_dict(k0["heads"][f])
            heads[f].requires_grad_(False); heads[f].known = f in k0["heads"]
        return heads[f]
    def live(there, f, looks_, t_, wait, sums, mem, seed):
        """The child: it holds the worlds and lives one round after the other, always with the weights of now."""
        signal.signal(signal.SIGTERM, signal.SIG_DFL); g = P.Ground(t_["name"], N, LAWS, seed, room=float(E("ROOM", 600))); n, J, D = g.n, g.joints, g.x.shape[1]; hand, unit = P.Hand(D, J, np.random.default_rng(0), t_["know"]), t_["unit"]; mine = h.One(); e = np.random.default_rng([71, os.getpid()]); wait = wait[:n]
        x = last = np.concatenate([g.x, np.zeros((n, P.CAME))], 1); did, clock, dt, fresh, age = np.zeros((n, 6, J)), e.random(n), 1., np.zeros(n), 0; one = h.Acts(mine, n, D, J); led = np.arange(n) % 8 == 7; there.send(n)
        while (k := there.recv()) is not None:
            with torch.no_grad(): [p.copy_(q) for p, q in zip(mine.parameters(), params)]
            one.sums = None; one.hear({q: v[:n] for q, v in sums[k].items()})
            felt = lambda: hand.feel(x, (x - last) / dt ** .5, clock, did, dt, wait)
            for t in range(T):
                five = np.concatenate([did[:, :3], np.zeros((n, 2, J))], 1); mu, word = one.moves(x[:, :D], last[:, :D], dt, clock, x[:, D:] * unit, fresh, five, np.zeros((n, 2))); y = felt(); home = teaches(f, torch.from_numpy(y)).numpy().astype(float); a = np.where(led[:, None], home, mu) + LOUD * e.normal(size=mu.shape)
                mem["X"][:n, t], mem["M"][:n, t], mem["Q"][:n, t], mem["A"][:n, t], mem["MU"][:n, t], mem["FEEL"][:n, t], mem["GONE"][:n, t] = np.concatenate([x[:, :D], last[:, :D]], 1), np.stack([np.full(n, dt), clock, x[:, D] * unit, x[:, D + 1] * unit, fresh, 0 * fresh, 0 * fresh, word * one.units["g"][:, 0].numpy()], 1), five, a, mu, y, g.gone
                did = np.concatenate([P.quarters(a)[:, None], did[:, :-1]], 1); ticks, gain, cost, over, cut = g.step(did[np.arange(n), wait].astype(np.float32)); got = gain * weigh[0] + cost * weigh[1]; new = g.anew; came = P.tasted(x[:, D:], got / unit, ticks, new); now = np.concatenate([g.x, came], 1); last = np.where(new[:, None], now, x); x, dt, clock, fresh = now, float(ticks), clock + ticks / hand.beat, new.astype(float); did[new, 1:] = 0
                mem["R"][:n, t], mem["TICK"][0, t], mem["CUT"][:n, t] = got, ticks, cut & ~over; age += 1
            mem["FEEL"][:n, T], mem["GONE"][:n, T] = felt(), g.gone; there.send(k)
        g.close()
    def credit(f, t_, v, n):
        """What every move brought beyond what was to be expected, and what was to be expected after all. Then the judge learns."""
        judge = t_["judge"]; R, G, GONE, CUT = v["R"][:n].T.astype(float), GAMMA ** v["TICK"][0], v["GONE"][:n].T > 0, v["CUT"][:n].T > 0; r = np.clip(R / t_["unit"], -10, 10); feel = torch.from_numpy(np.array(v["FEEL"][:n])).transpose(0, 1)
        with torch.no_grad(): V = judge(feel)[..., 0].numpy().astype(float)
        begun = V[1:][GONE[:T]]; t_["first"] = float(begun.mean()) if len(begun) > 1 else t_.get("first", float(V[0].mean())); V[T][GONE[T]] = GAMMA * t_["first"]; adv, last = np.zeros((T, n)), np.zeros(n)
        for t in range(T - 1, -1, -1):
            g = G[t] * ~CUT[t]; end = G[t] * CUT[t]; V[t] = np.where(GONE[t], r[t] + g * V[t + 1], V[t]); last = np.where(GONE[t], g * last, r[t] + g * V[t + 1] + end * V[t] - V[t] + g * LAM * last); adv[t] = last
        goal, on = (adv + V[:T]).astype(np.float32), ~GONE[:T] & (np.arange(n) % 8 != 7); x, y = feel[:T][torch.from_numpy(on)], torch.from_numpy(goal[on]); told = 1 - float(((judge(x)[:, 0] - y) ** 2).mean().detach() / (y.var() + 1e-9))
        if "opt" not in t_: t_["opt"] = torch.optim.Adam(judge.parameters(), 3e-4, eps=1e-5)
        for _ in range(4):
            for i in torch.randperm(len(x)).split(512): t_["opt"].zero_grad(); F.smooth_l1_loss(judge(x[i])[:, 0], y[i]).backward(); nn.utils.clip_grad_norm_(judge.parameters(), 1.); t_["opt"].step()
        return ((adv - adv[on].mean()) / max(adv[on].std(), .2)).astype(np.float32).T, goal.T, on.T, told
    def save():
        i, out = 0, {}
        for n, p, k in zip(names, params, sizes): out[n] = np.array(w[1, i:i + k]).reshape(tuple(p.shape)); i += k
        out.update({n: b.numpy() for n, b in buffers.items()}); tmp = f"{at}/net.{os.getpid()}.tmp"; pickle.dump({"net": out, "lessons": k0["lessons"], "steps": steps}, open(tmp, "wb")); os.replace(tmp, at + "/net.pkl")
    keen = float(E("KEEN", 1e-4)); spent = [0., 0.]
    while not os.path.exists(at + "/stop"):
        marked = [l.split() for l in open(at + "/bodies.txt") if l.strip() and l.split()[1:] != ["left"]]; rows, count, last_ = [x[0] for x in marked], {}, {}; alone.update(os.path.basename(x[0]) for x in marked if x[1:] == ["own"])
        for l in open(at + "/told.txt") if os.path.exists(at + "/told.txt") else []: r = json.loads(l); count[r["f"]] = count.get(r["f"], 0) + 1; last_.setdefault(r["f"], []).append((r["brings"], r.get("home", 0)))
        got = None
        for p in sorted(rows, key=lambda p: (count.get(os.path.basename(p), 0), d.random())):
            f = os.path.basename(p)
            if not os.path.exists(f"{LOOKS}/{f}"): continue
            try: os.mkdir(f"{at}/took/{f}"); got = p; break
            except FileExistsError: continue
        if got is None: time.sleep(3); continue
        child = None
        try:
            t0 = time.time(); f, looks_, t_ = body(got); D, J = looks_.D, looks_.J; feels = t_["judge"][0].weight.shape[1]
            if os.path.exists(f"{at}/judges/{f}"): t_["judge"].load_state_dict(torch.load(f"{at}/judges/{f}"))
            wait = d.choice(P.WAITS, N, p=P.WAIT); gap = d.choice([8, 16, 32, 64], N); sums = [looks_.some(wait, np.minimum(d.integers(1, 4, N) + r * T // gap, 32)) for r in range(ROUNDS)]
            shape = {"X": (N, T, 2 * D), "M": (N, T, 8), "Q": (N, T, 5, J), "A": (N, T, J), "MU": (N, T, J), "FEEL": (N, T + 1, feels), "GONE": (N, T + 1), "R": (N, T), "TICK": (1, T), "CUT": (N, T)}; mem = {q: np.frombuffer(mmap.mmap(-1, 4 * int(np.prod(s))), np.float32).reshape(s) for q, s in shape.items()}
            here, there = mp.Pipe(); child = os.fork()
            if child == 0:
                try: here.close(); live(there, f, looks_, t_, wait, sums, mem, root(f) + int(d.integers(1 << 30)))
                except Exception as e: print(f, "living broke:", repr(e)[:300], flush=True)
                os._exit(0)
            there.close(); n = here.recv(); led = np.arange(n) % 8 == 7; homes, tale, kls, tolds, far = [], [], [], [], []; whole = {q: [] for q in ("X", "M", "Q", "MU")}
            for r in range(ROUNDS):
                a = time.time(); here.send(r); here.recv(); b = time.time(); adv, goal, on, told = credit(f, t_, mem, n); tick_ = mem["TICK"][0].sum(); tale.append(float(mem["R"][:n][~led].sum() / (~led).sum() / tick_)); homes.append(float(mem["R"][:n][led].sum() / led.sum() / tick_)); tolds.append(told); v = {q: np.array(mem[q][:n]) for q in ("X", "M", "Q", "A", "MU")}; v["M"][..., 7] = goal * t_["unit"] * (1 - GAMMA)
                with torch.no_grad(): far.append(float(((teaches(f, torch.from_numpy(np.array(mem["FEEL"][:n, :T]))).numpy() - v["MU"]) ** 2)[on].mean()))
                good = f in alone or os.path.exists(f"{at}/good/{f}"); [whole[q].append(v[q]) for q in whole]
                if not good: whole["MU"][-1] = teaches(f, torch.from_numpy(np.array(mem["FEEL"][:n, :T]))).detach().numpy()
                still = torch.from_numpy(np.sqrt((whole["X"][0][:, :8, :D].astype(float) ** 2).mean(1)).astype(np.float32))[:, None]; kl_ = []
                for e in range(EPOCHS if count.get(f, 0) or r > 1 else 0):                  # at first only the judge learns, who knows nobody but the teacher
                    order = np.stack([d.permutation(T) for _ in range(n)]); said = []
                    for who in np.array_split(d.permutation(n), max(round(n / B), 1)):
                        for c in range(0, T - MANY + 1, MANY):
                            i = (who[:, None], order[who, c:c + MANY]); q = lambda k_: torch.from_numpy(v[k_][i]); ten = torch.from_numpy; s = {k_: x[ten(who)] for k_, x in sums[r].items()}; *known, units = h.tell(s, D, J); codes = net.codes(*known); x, m, did = q("X"), q("M"), q("Q")
                            u = h.shown(units, x[..., :D], x[..., D:], m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], ten((i[1] + r * T).astype(np.float32)), still[ten(who)], m[..., 5:7]); mu, word = net(codes, *u[:3], did, u[3]); act, was, live_, ad = q("A"), q("MU"), ten(on[i]).float(), ten(adv[i])
                            lp, l0 = -.5 * (((act - mu) / LOUD) ** 2).sum(-1), -.5 * (((act - was) / LOUD) ** 2).sum(-1); ratio = (lp - l0).clamp(-3, 3).exp(); all_ = live_.sum().clamp(min=1); loss = -(torch.min(ratio * ad, ratio.clamp(.8, 1.2) * ad) * live_).sum() / all_; kl = float(((((mu - was) / LOUD) ** 2).sum(-1) * live_).sum() / all_) / 2
                            loss = loss + WORTH * (F.smooth_l1_loss(word, (m[..., 7] / units["g"]).clamp(-5, 5), reduction="none") * live_).sum() / all_; opt.zero_grad(set_to_none=True); loss.backward()
                            ready = [x for x in map(os.path.basename, rows) if os.path.exists(f"{LOOKS}/{x}")]; far_ = np.array([(wrong.get(x, .1) + .005) ** .5 for x in ready])
                            for other in d.choice(ready, min(OTHERS, len(ready)), False, far_ / far_.sum()):           # where it is farther off, it learns oftener
                                other = str(other); st = store(other)
                                if st is None: continue
                                if other not in looks: looks[other] = Sums(other)
                                l, nm, mi = h.lesson(net, head(other, st.D, st.J), looks[other], st, B // 2, 48); ((HOLD * l + AUX * nm * heads[other].known + WORTH * mi) / OTHERS).backward(); said.append(float(l.detach())); wrong[other] = wrong.get(other, said[-1]) + .1 * (said[-1] - wrong.get(other, said[-1]))
                            nn.utils.clip_grad_norm_(params, 1.); opt.step(); steps += 1; kl_.append(kl)
                            with torch.no_grad(): [a_.add_(p_ - a_, alpha=.005) for a_, p_ in zip(means, params)]
                    if np.mean(kl_[-4:]) > .04: break
                kls.append(float(np.mean(kl_[-4:])) if kl_ else 0.); spent[0] += b - a; spent[1] += time.time() - b
                for o in opt.param_groups: o["lr"] = float(np.clip(o["lr"] * (.85 if kls[-1] > .03 else 1.08 if kl_ and kls[-1] < .012 else 1.), keen / 8, keen * 4))
            here.send(None); here.close(); os.waitpid(child, 0); child = None
            if T * ROUNDS == h.VISIT:
                v = {q: np.concatenate(x, 1) for q, x in whole.items()}; h.Lived(f"{at}/own/{f}", D, J, 192).put(v["X"][..., :D], v["X"][..., D:], v["M"], v["Q"], wait[:n], v["MU"]); open(f"{at}/own/{f}.size", "w").write(f"{D} {J} 192")
            torch.save(t_["judge"].state_dict(), f"{at}/judges/{f}.tmp"); os.replace(f"{at}/judges/{f}.tmp", f"{at}/judges/{f}"); line = {"f": f, "brings": float(np.mean(tale)), "tale": tale, "home": float(np.mean(homes)), "homes": homes, "off": far, "kl": kls, "told": tolds, "n": n, "s": time.time() - t0, "lr": opt.param_groups[0]["lr"], "at": time.time()}
            lately = [*last_.get(f, [])[-5:], (line["brings"], line["home"])]; ahead = np.array([a - b for a, b in lately])
            if len(lately) == 6 and np.isfinite(ahead).all() and ahead.mean() > 0: open(f"{at}/good/{f}", "w").write(str(ahead.mean()))
            elif len(lately) == 6 and os.path.exists(f"{at}/good/{f}"): os.remove(f"{at}/good/{f}")
            with open(at + "/told.txt", "a") as o: o.write(json.dumps(line) + "\n")
            print(f"{time.time() - t00:.0f} s (living {spent[0]:.0f}, lessons {spent[1]:.0f}) {f[:-4]} {count.get(f, 0) + 1}: brings a tick {' '.join(f'{x:.3g}' for x in tale)}, its teacher beside it {' '.join(f'{x:.3g}' for x in homes)} | off {far[-1]:.3f} | moved {' '.join(f'{x:.3f}' for x in kls)} | judge {np.mean(tolds):.2f} | others off {np.mean(said) if said else 0:.3f} | step {opt.param_groups[0]['lr']:.1e}, {steps} steps", flush=True)
        except Exception as e:
            print(got, "broke", repr(e)[:400], flush=True); import traceback; traceback.print_exc()
            with open(at + "/told.txt", "a") as o: o.write(json.dumps({"f": os.path.basename(got), "brings": float("-inf"), "broke": repr(e)[:200]}) + "\n")
        finally:
            if child:
                try: os.kill(child, signal.SIGKILL); os.waitpid(child, 0)
                except (ProcessLookupError, ChildProcessError): pass
            os.rmdir(f"{at}/took/{os.path.basename(got)}")
        if time.time() - saved > 20: save(); saved = time.time()
    save(); print("end", flush=True)
