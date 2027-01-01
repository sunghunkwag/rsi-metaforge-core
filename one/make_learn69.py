"""learn69 = learn68 + helpers that reckon the same step together: each takes bodies of its own, all of them stand on the same weights, and one step is made from the mean of what they say. DIR/help holds how many help (looked at again every 50 lessons)."""
S = "/tmp/claude-0/s/727497978870/scratchpad/one/"; s = open(S + "learn68.py").read()
def put(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
put("    def save():\n", '''    import mmap, multiprocessing as mp, signal
    for p in net.parameters(): p.data = p.data.contiguous().clone().share_memory_()
    sizes, ROOM = [p.numel() for p in net.parameters()], 20000        # numbers of the two heads of one body, at most
    def work(some, of):
        """What these bodies say of the weights: their gradients stand in .grad afterwards; gives back how far off the hand was."""
        said = []
        for f in some:
            for where, store in enumerate((kept[f], near[f][int(d.integers(len(near[f])))] if near[f] else None)):
                if store is None or not store.full(): continue
                l, n, v = h.lesson(net, heads[f], looks[f], store, B // 2, MANY); ((l + AUX * n + WORTH * v) / of / 2).backward(); said.append(((f, where), (float(l), float(n), float(v))))
        return said
    class Helper:
        def __init__(s, r):
            s.r, s.far, (s.here, there) = r, np.frombuffer(mmap.mmap(-1, 4 * (sum(sizes) + BODIES * ROOM)), np.float32), mp.Pipe(); s.pid = os.fork()
            if s.pid == 0:
                try:
                    global d
                    s.here.close(); d = h.d = np.random.default_rng([69, r, os.getpid()]); torch.manual_seed(int(h.d.integers(2 ** 31))); signal.signal(signal.SIGTERM, signal.SIG_DFL)
                    while (told := there.recv()) is not None:
                        some, of = told; net.zero_grad(set_to_none=True); [heads[f].zero_grad(set_to_none=True) for f in some]; said = work(some, of); i = 0
                        for p, k in zip(net.parameters(), sizes): s.far[i:i + k] = 0 if p.grad is None else p.grad.numpy().reshape(-1); i += k
                        for j, f in enumerate(some):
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
            for j, f in enumerate(s.some):
                i = sum(sizes) + j * ROOM
                for p in heads[f].parameters(): g = torch.from_numpy(s.far[i:i + p.numel()]).view_as(p); p.grad = g.clone() if p.grad is None else p.grad.add_(g); i += p.numel()
            return said
        def end(s):
            try: s.here.send(None)
            except Exception: pass
            s.here.close(); os.waitpid(s.pid, 0)
    crew, as_of = [], None
    def save():
''')
put("heads[f] = nn.ModuleList([h.Head(D), h.Head(J)]);", "heads[f] = nn.ModuleList([h.Head(D), h.Head(J)]); [setattr(p, 'data', p.data.contiguous().clone().share_memory_()) for p in heads[f].parameters()];")
put("        k = float(open(at + \"/keen\").read()) if os.path.exists(at + \"/keen\") else keen\n", '''        k = float(open(at + "/keen").read()) if os.path.exists(at + "/keen") else keen
        many = int(open(at + "/help").read()) if os.path.exists(at + "/help") else int(E("HELP", 0)); now = many, tuple(every), tuple(age[f] for f in every), tuple(len(near[f]) for f in every)
        if now != as_of: [x.end() for x in crew]; crew, as_of = [Helper(r) for r in range(many)], now        # they know the bodies and looks of the moment they began in
''')
i = s.index("some = every if len(every) <= BODIES else"); j = s.index("            nn.utils.clip_grad_norm_("); s = s[:i] + '''some = [every[j] for j in d.choice(len(every), min(BODIES * (1 + len(crew)), len(every)), False, far / far.sum())]; own = [some[j::1 + len(crew)] for j in range(1 + len(crew))]
            [x.ask(y, len(some)) for x, y in zip(crew, own[1:])]; said_ = work(own[0], len(some))
            for x in crew: said_ += x.add()
            for q, v in said_: o = off.setdefault(q, list(v)); o[:] = [a_ + .05 * (b_ - a_) for a_, b_ in zip(o, v)]
''' + s[j:]
put("    save(); print(\"end\", flush=True)", "    [x.end() for x in crew]; save(); print(\"end\", flush=True)")
put("({t_lesson / max(lessons, 1):.3f} s a lesson)", "({(time.time() - t0) / max(lessons - at_first, 1):.2f} s a lesson, {len(crew)} help)")
put("    print(sum(p.numel() for p in net.parameters()), \"numbers\", flush=True)\n", "    print(sum(p.numel() for p in net.parameters()), \"numbers\", flush=True); at_first = lessons\n")
open(S + "learn69.py", "w").write(s)
