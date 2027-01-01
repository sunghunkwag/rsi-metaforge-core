"""The one hand learns from all that was lived with all bodies; what it hears of the looks is summed anew all the time, over other hands (shaken.py), so that it cannot know them by heart. argv: PROGRAM DIR ; matrices go along the orthogonal part of what their gradients have in common (Muon), the rest by Adam; bodies in which it is farther off are taken oftener ; env NICE THREADS=1 MUON=.02 BODIES=4 (in a lesson) BATCH=24 (visits of each) MANY=48 (moments of every visit) AUX=.05 KEEN=2e-3 (or what stands in DIR/keen) LOOKS FAIR=.03 (what is wrong in a body counts beside what has lately been wrong there ; 0: as it is)"""
import os, sys, time, pickle, glob
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("940"); program, at = sys.argv[1:3]; sys.path[:0] = [program, "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand90 as h, shaken92 as shaken
    class Muon:
        def __init__(s, named, lr):
            named = list(named); s.two = [p for _, p in named if p.ndim == 2 and min(p.shape) > 1]; ids = {id(p) for p in s.two}; s.rest = torch.optim.Adam([p for _, p in named if id(p) not in ids], lr, betas=(.9, .98), eps=1e-6); s.m = [torch.zeros_like(p) for p in s.two]; s.base = lr; s.param_groups = s.rest.param_groups; s.add_param_group = s.rest.add_param_group
        def zero_grad(s):
            s.rest.zero_grad()
            for p in s.two: p.grad = None
        def state_dict(s): return {"rest": s.rest.state_dict(), "m": s.m}
        def load_state_dict(s, k): s.rest.load_state_dict(k["rest"]); [a.copy_(b) for a, b in zip(s.m, k["m"])]; s.param_groups = s.rest.param_groups
        @torch.no_grad()
        def step(s):
            s.rest.step(); k = s.rest.param_groups[0]["lr"] / s.base * float(E("MUON", .02))
            for p, m in zip(s.two, s.m):
                if p.grad is None: continue
                m.mul_(.95).add_(p.grad); g = p.grad + .95 * m; tall = g.shape[0] > g.shape[1]; x = g.T if tall else g; x = x / (x.norm() + 1e-12)
                for _ in range(5): y = x @ x.T; z = y @ x; x = 3.4445 * x - 4.7750 * z + 2.0315 * (y @ z)
                p.add_(x.T if tall else x, alpha=-k * max(1, p.shape[0] / p.shape[1]) ** .5)
    LOOKS, NEAR, WORTH = E("LOOKS", "/tmp/claude-0/s/727497978870/scratchpad/one/g67/looks"), E("NEAR", "/tmp/claude-0/s/727497978870/scratchpad/one/g67/near"), float(E("WORTH", .1)); near, age = {}, {}; torch.set_num_threads(int(E("THREADS", 1))); torch.manual_seed(int(E("SEED", 0))); d = np.random.default_rng([67, os.getpid()]); net, heads = h.One(), {}; keen = float(E("KEEN", 2e-3)); opt = Muon(net.named_parameters(), keen); led, LED, OWN = {}, [(q.split("=")[0], int(q.split("=")[1])) for q in E("LED", "").split(":") if q], float(E("OWN", .6)); kept, looks, off, lessons, B, MANY, BODIES, AUX, t0, saved, said, t_lesson = {}, {}, {}, 0, int(E("BATCH", 24)), int(E("MANY", 48)), int(E("BODIES", 4)), float(E("AUX", .05)), time.time(), 0., 0, 0.
    def meet(f, D, J, much): heads[f] = nn.ModuleList([h.Head(D), h.Head(J)]); [setattr(p, 'data', p.data.contiguous().clone().share_memory_()) for p in heads[f].parameters()]; opt.add_param_group({"params": list(heads[f].parameters())}); kept[f] = h.Lived(at + "/store/" + f, D, J, much); again(f)
    def again(f): looks[f] = shaken.Shaken(f"{LOOKS}/{f}"); age[f] = os.path.getmtime(f"{LOOKS}/{f}"); near[f] = [h.Lived(f"{q}/{f}", *map(int, open(f"{q}/{f}.size").read().split())) for q in NEAR.split(":") if os.path.exists(f"{q}/{f}.size")]; led[f] = [x for x in (h.led_by(f"{q}/{f}", first) for q, first in LED) if x is not None and np.isin(x.ids(), looks[f].visit).any()]; looks[f].places = h.Places([kept[f], *near[f], *led[f]]) if E("STUCK", "1") == "1" else None
    if os.path.exists(at + "/all.pkl"):
        k = torch.load(at + "/all.pkl", weights_only=False); net.load_state_dict(k["net"]); mean, lessons = {**{n: p.detach().clone() for n, p in net.state_dict().items()}, **k["mean"]}, k["lessons"]
        for f, (D, J, much) in k["sizes"].items(): meet(f, D, J, much); heads[f].load_state_dict(k["heads"][f])
        if "m" in k["opt"]: opt.load_state_dict(k["opt"])
        begun = lessons if "m" not in k["opt"] else -1000; print("goes on after", lessons, "lessons", flush=True)
    else: begun, mean = 0, {n: p.detach().clone() for n, p in net.state_dict().items()}
    print(sum(p.numel() for p in net.parameters()), "numbers", flush=True); at_first = lessons
    import mmap, multiprocessing as mp, signal
    for p in net.parameters(): p.data = p.data.contiguous().clone().share_memory_()
    sizes, ROOM = [p.numel() for p in net.parameters()], 20000        # numbers of the two heads of one body, at most
    FAIR = float(E("FAIR", .03)); much_ = lambda f: [2 * FAIR / (off.get((f, w), [FAIR])[0] + FAIR) if FAIR else 1. for w in (0, 1, 2)]
    def work(some, of):
        """What these bodies say of the weights: their gradients stand in .grad afterwards; gives back how far off the hand was."""
        said = []
        for f, by in some:
            for where, store in enumerate((kept[f], near[f][int(d.integers(len(near[f])))] if near[f] else None)):
                if store is None or not store.full(): continue
                mine = where == 1 and bool(led[f]) and d.random() < OWN
                l, n, v = h.own_lesson(net, heads[f], looks[f], led[f][int(d.integers(len(led[f])))], B // 2, MANY) if mine else h.lesson(net, heads[f], looks[f], store, B // 2, MANY)
                if not np.isfinite(float(l) + float(n) + float(v)): print(f, where, 'is no number', float(l), float(n), float(v), flush=True); continue
                ((by[2 if mine else where] * l + AUX * n + WORTH * v) / of / 2).backward(); said.append(((f, 2 if mine else where), (float(l), float(n), float(v))))
        return said
    class Helper:
        def __init__(s, r):
            s.r, s.far, (s.here, there) = r, np.frombuffer(mmap.mmap(-1, 4 * (sum(sizes) + BODIES * ROOM)), np.float32), mp.Pipe(); s.pid = os.fork()
            if s.pid == 0:
                try:
                    global d
                    s.here.close(); d = h.h.d = np.random.default_rng([69, r, os.getpid()]); torch.manual_seed(int(h.h.d.integers(2 ** 31))); signal.signal(signal.SIGTERM, signal.SIG_DFL)
                    while (told := there.recv()) is not None:
                        some, of = told; net.zero_grad(set_to_none=True); [heads[f].zero_grad(set_to_none=True) for f, _ in some]; said = work(some, of); i = 0
                        for p, k in zip(net.parameters(), sizes): s.far[i:i + k] = 0 if p.grad is None else p.grad.numpy().reshape(-1); i += k
                        for j, (f, _) in enumerate(some):
                            i = sum(sizes) + j * ROOM
                            for p in heads[f].parameters(): s.far[i:i + p.numel()] = 0 if p.grad is None else p.grad.numpy().reshape(-1); i += p.numel()
                        there.send(said)
                except (EOFError, KeyboardInterrupt): pass
                except Exception as e: print("a helper broke:", repr(e)[:300], flush=True)
                os._exit(0)
            there.close()
        def ask(s, some, of): s.some = some; s.here.send((some, of))
        def add(s):
            said, i = s.here.recv(), 0
            for p, k in zip(net.parameters(), sizes): g = torch.from_numpy(s.far[i:i + k]).view_as(p); p.grad = g.clone() if p.grad is None else p.grad.add_(g); i += k
            for j, (f, _) in enumerate(s.some):
                i = sum(sizes) + j * ROOM
                for p in heads[f].parameters(): g = torch.from_numpy(s.far[i:i + p.numel()]).view_as(p); p.grad = g.clone() if p.grad is None else p.grad.add_(g); i += p.numel()
            return said
        def end(s):
            try: s.here.send(None)
            except Exception: pass
            s.here.close(); os.waitpid(s.pid, 0)
    crew, as_of, shaking = [], None, 0
    def quiet():
        if not shaking: return
        if shaking: os.kill(shaking, signal.SIGKILL); os.waitpid(shaking, 0)
    def save():
        pickle.dump({"net": {n: x.numpy() for n, x in mean.items()}, "lessons": lessons}, open(at + "/net.tmp", "wb")); os.replace(at + "/net.tmp", at + "/net.pkl")
        torch.save({"net": net.state_dict(), "mean": mean, "lessons": lessons, "sizes": {f: (s.D, s.J, s.much) for f, s in kept.items()}, "heads": {f: x.state_dict() for f, x in heads.items()}, "opt": opt.state_dict()}, at + "/all.tmp"); os.replace(at + "/all.tmp", at + "/all.pkl")
    while not os.path.exists(at + "/stop"):
        who = {os.path.basename(l.split()[0]) for l in open(at + "/bodies.txt") if l.strip() and len(l.split()) == 1}
        for p in sorted(glob.glob(at + "/store/*.size")):
            f = os.path.basename(p)[:-5]
            if f in who and f not in kept and os.path.exists(at + "/store/" + f + ".n") and os.path.exists(f"{LOOKS}/{f}"): meet(f, *map(int, open(p).read().split()))
        for f in kept:
            if os.path.getmtime(f"{LOOKS}/{f}") > age[f]: again(f)
        every = [f for f in kept if f in who]
        if not every: time.sleep(2); continue
        k = float(open(at + "/keen").read()) if os.path.exists(at + "/keen") else keen
        many = int(open(at + "/help").read()) if os.path.exists(at + "/help") else int(E("HELP", 0)); now = many, tuple(every), tuple(age[f] for f in every), tuple(len(near[f]) for f in every)
        if now != as_of: [x.end() for x in crew]; quiet(); shaking = shaken.shaker(looks, int(E("SHAKE", 5))); crew, as_of = [Helper(r) for r in range(many)], now        # they know the bodies and looks of the moment they began in
        for _ in range(50):
            for g in opt.param_groups: g["lr"] = k * min(1., (lessons - begun + 10) / 300)
            a = time.process_time(); opt.zero_grad(); far = np.array([min(off.get((f, 0), [.3])[0] + .005, .1) ** .5 for f in every]); some = [(every[j], much_(every[j])) for j in d.choice(len(every), min(BODIES * (1 + len(crew)), len(every)), False, far / far.sum())]; own = [some[j::1 + len(crew)] for j in range(1 + len(crew))]
            [x.ask(y, len(some)) for x, y in zip(crew, own[1:])]; said_ = work(own[0], len(some))
            for x in crew: said_ += x.add()
            for q, v in said_: o = off.setdefault(q, list(v)); o[:] = [a_ + .05 * (b_ - a_) for a_, b_ in zip(o, v)]
            nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); lessons += 1; keep = min(.998, lessons / (lessons + 20)); t_lesson += time.process_time() - a
            with torch.no_grad():
                for n, p in net.state_dict().items(): mean[n].mul_(keep).add_(p, alpha=1 - keep)
        if time.time() - saved > 30: save(); saved = time.time()
        if lessons - said >= 250 or lessons <= 50: said = lessons; m = lambda i, w: np.mean([x[i] for (f, q), x in off.items() if q == w] or [np.nan]); print(f"{lessons} lessons, {time.time() - t0:.0f} s ({(time.time() - t0) / max(lessons - at_first, 1):.2f} s a lesson, {len(crew)} help), {len(every)} bodies | off {m(0, 0):.4f}, where looks are near {m(0, 1):.4f}, in visits it led {m(0, 2):.4f} | named {m(1, 0):.2f} | worth {m(2, 0):.3f} {m(2, 1):.3f} | " + " ".join(f"{f[:-4][-14:]}:{off[f, 0][0]:.3f},{off.get((f, 1), [np.nan])[0]:.3f}/{off[f, 0][1]:.1f}" for f in sorted([f for f in every if (f, 0) in off], key=lambda f: -off[f, 0][0])), flush=True)
    [x.end() for x in crew]; quiet(); save(); print("end", flush=True)
