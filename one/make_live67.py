S = "/tmp/claude-0/s/727497978870/scratchpad/one/"
def make(src, dst, puts):
    t = open(S + src).read()
    for a, b in puts:
        assert t.count(a) == 1, (src, t.count(a), a); t = t.replace(a, b)
    open(S + dst, "w").write(t)
make("live66.py", "live67.py", [
    ("import hand66 as h", "import hand67 as h"),
    ('LOOKS = E("LOOKS", "/tmp/claude-0/s/727497978870/scratchpad/one/looks")', 'LOOKS = E("LOOKS", "/tmp/claude-0/s/727497978870/scratchpad/one/g67/looks")'),
    ("looks (looks66.py)" if False else "(looks66.py)", "(gather67.py)"),
    ('w = {n: torch.from_numpy(np.array(v)) for n, v in q["hand"].items()};', 'w, jd = ({n: torch.from_numpy(np.array(v)) for n, v in q[i].items()} for i in ("hand", "judge")); ja, jb, jc = "abc" if "a.weight" in jd else "024";'),
    ("np.zeros((n, T, 5), np.float32), np.zeros((n, T, 4, J), np.float32)", "np.zeros((n, T, 8), np.float32), np.zeros((n, T, 5, J), np.float32)"),
    ('w["c.weight"], w["c.bias"])).numpy().astype(float)\n', 'w["c.weight"], w["c.bias"])).numpy().astype(float); V = F.linear(F.silu(F.linear(F.silu(F.linear(y, jd[ja + ".weight"], jd[ja + ".bias"])), jd[jb + ".weight"], jd[jb + ".bias"])), jd[jc + ".weight"], jd[jc + ".bias"])[:, 0].numpy().astype(float)\n'),
    ("a = one.moves(x[:, :D], last[:, :D], dt, clock, x[:, D:], fresh, did[:, :3]) if net is not None else b;", "five = np.concatenate([did[:, :3], np.zeros((n, 2, J))], 1); a = one.moves(x[:, :D], last[:, :D], dt, clock, x[:, D:] * unit, fresh, five, np.zeros((n, 2)))[0] if net is not None else b;"),
    ("np.stack([np.full(n, dt), clock, x[:, D], x[:, D + 1], fresh], 1), did[:, :4], b", "np.stack([np.full(n, dt), clock, x[:, D] * unit, x[:, D + 1] * unit, fresh, 0 * fresh, 0 * fresh, V * unit * (1 - P.FADE_)], 1), five, b"),
    ("; M[:, :, 2:4] *= unit", ""),
])
make("learn66.py", "learn67.py", [
    ("import hand66 as h", "import hand67 as h"),
    ('LOOKS = E("LOOKS", "/tmp/claude-0/s/727497978870/scratchpad/one/looks");', 'LOOKS, NEAR, WORTH = E("LOOKS", "/tmp/claude-0/s/727497978870/scratchpad/one/g67/looks"), E("NEAR", "/tmp/claude-0/s/727497978870/scratchpad/one/g67/near"), float(E("WORTH", .1)); near, age = {}, {};'),
    ('kept[f] = h.Lived(at + "/store/" + f, D, J, much); looks[f] = h.Looks(f"{LOOKS}/{f}")', 'kept[f] = h.Lived(at + "/store/" + f, D, J, much); again(f)\n    def again(f): looks[f] = h.Looks(f"{LOOKS}/{f}"); age[f] = os.path.getmtime(f"{LOOKS}/{f}"); near[f] = h.Lived(f"{NEAR}/{f}", *map(int, open(f"{NEAR}/{f}.size").read().split())) if os.path.exists(f"{NEAR}/{f}.size") else None'),
    ('os.path.exists(at + "/store/" + f + ".n"): meet(', 'os.path.exists(at + "/store/" + f + ".n") and os.path.exists(f"{LOOKS}/{f}"): meet('),
    ('        every = [f for f in kept if f in who]\n', '        for f in kept:\n            if os.path.getmtime(f"{LOOKS}/{f}") > age[f]: again(f)\n        every = [f for f in kept if f in who]\n'),
    ('for f in some: l, n = h.lesson(net, heads[f], looks[f], kept[f], B, MANY); ((l + AUX * n) / len(some)).backward(); o = off.setdefault(f, [float(l), float(n)]); o[0] += .05 * (float(l) - o[0]); o[1] += .05 * (float(n) - o[1])', '''for f in some:
                for where, store in enumerate((kept[f], near[f])):
                    if store is None or not store.full(): continue
                    l, n, v = h.lesson(net, heads[f], looks[f], store, B // 2, MANY); ((l + AUX * n + WORTH * v) / len(some) / 2).backward(); o = off.setdefault((f, where), [float(l), float(n), float(v)]); o[:] = [a_ + .05 * (float(b_) - a_) for a_, b_ in zip(o, (l, n, v))]'''),
    ('m = lambda i: np.mean([x[i] for x in off.values()]); print(f"{lessons} lessons, {time.time() - t0:.0f} s ({t_lesson / max(lessons, 1):.3f} s a lesson), {len(every)} bodies | off {m(0):.4f} named {m(1):.2f} | " + " ".join(f"{f[:-4][-14:]}:{v[0]:.3f}/{v[1]:.1f}" for f, v in sorted(off.items(), key=lambda x: -x[1][0])[:20]), flush=True)', 'm = lambda i, w: np.mean([x[i] for (f, q), x in off.items() if q == w] or [np.nan]); print(f"{lessons} lessons, {time.time() - t0:.0f} s ({t_lesson / max(lessons, 1):.3f} s a lesson), {len(every)} bodies | off {m(0, 0):.4f}, where looks are near {m(0, 1):.4f} | named {m(1, 0):.2f} | worth {m(2, 0):.3f} {m(2, 1):.3f} | " + " ".join(f"{f[:-4][-14:]}:{off[f, 0][0]:.3f},{off.get((f, 1), [np.nan])[0]:.3f}/{off[f, 0][1]:.1f}" for f in sorted(every, key=lambda f: -off[f, 0][0]) if (f, 0) in off), flush=True)'),
])
t = open(S + "go66.sh").read().replace("live66.py", "live67.py").replace("learn66.py", "learn67.py"); open(S + "go67.sh", "w").write(t)
