"""ppo68 = ppo67 + a body that is new begins with the hand that does best in it, out of those that have practised with bodies of the same form."""
S = "/tmp/claude-0/s/727497978870/scratchpad/master/"; s = open(S + "ppo67.py").read()
def put(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
put("env NICE WORLDS=64", "env KIN=DIRS(a:b, hands of bodies with as many readings and joints are tried out in this one first, side by side, and the best of them is what it begins with) NICE WORLDS=64")
put("    var, ret, unit, lived, life, tale, spent, k = 1., None, 1., 0, None, [], [0., 0.], 0;", '''    def kin(most=12):
        """Which of the hands of bodies of the same form does best here, from the first moment on, beside one that knows nothing and beside standing still?"""
        import glob
        q, mine = [], name.replace("/", "_")
        for p in [p for a in E("KIN").split(":") for p in sorted(glob.glob(a + "/*.pkl"))]:
            f = os.path.basename(p)[:-4]
            if f.startswith("visit_") or f == mine or os.path.abspath(p) == os.path.abspath(out): continue
            try: k_ = pickle.load(open(p, "rb")); h_ = Two(know.feels, J, .01); h_.load_state_dict({n: torch.from_numpy(np.array(v)) for n, v in k_["hand"].items()}); w_ = P.Hand(D, J, d, k_["know"]); w_.beat = 20.
            except Exception: continue
            if len(k_["loud"]) == J and len(k_["know"]["mean"]) == D + P.CAME and np.shape(k_["hand"]["a.weight"]) == tuple(hand.a.weight.shape): q.append((len(os.path.commonprefix([f, mine])), f, k_, h_, w_))
        q = sorted(q, key=lambda x: -x[0])[:most]
        if not q: return [], None
        l = Life(root + 555, 8 * (len(q) + 2), 4, know); who, r = np.arange(l.n) % (len(q) + 2), np.zeros((256, l.n))
        with torch.no_grad():
            for t in range(256):
                a = np.zeros((l.n, J))
                for i, (_, f, k_, h_, w_) in enumerate(q):
                    i = who == i; x, last = l.x[i].copy(), l.last[i].copy(); x[:, D:] /= k_["unit"]; last[:, D:] /= k_["unit"]; a[i] = np.tanh(h_(torch.from_numpy(w_.feel(x, (x - last) / l.dt ** .5, l.clock[i], l.did[i], l.dt, l.wait[i]))).numpy())
                a[who == len(q)] = np.tanh(hand(torch.from_numpy(l.felt()[who == len(q)])).numpy()); _, r[t], *_ = l.step(P.quarters(a))
        l.close(); m = np.array([r[:, who == i].mean() for i in range(len(q) + 2)]); e = np.array([r[:, who == i].mean(0).std() / max((who == i).sum(), 2) ** .5 for i in range(len(q) + 2)]); i = int(m[:len(q)].argmax())
        return [(f, float(a), float(b)) for f, a, b in zip([x[1] for x in q] + ["knows nothing", "stands still"], m, e)], q[i][1:] if m[i] > m[len(q):].max() + e[i] else None
    told = []
    if E("KIN"):
        t1 = time.time(); told, best = kin(); print(f"{name} tried {len(told) - 2 if told else 0} hands of kin in {time.time() - t1:.0f} s: " + " ".join(f"{f[:28]} {a:.3g}({b:.2g})" for f, a, b in sorted(told, key=lambda x: -x[1])) + f" | begins with {best[0] if best else 'nothing'}", flush=True)
        if best: hand.load_state_dict(best[2].state_dict()); know = best[3]; know.seen = min(know.seen, 2e4); loud.data.copy_(torch.from_numpy(np.array(best[1]["loud"])).clamp(-1.2, -.5))
    wait_ = 3 if told and best else 0        # so many rounds only the judge learns: it knows nothing of what comes here
    var, ret, unit, lived, life, tale, spent, k = 1., None, 1., 0, None, [], [0., 0.], 0;''')
put('"still": still, "know": know.keep(), "unit": unit, "loud": loud.detach().numpy()}, open(out, "wb"))', '"still": still, "know": know.keep(), "unit": unit, "loud": loud.detach().numpy(), "kin": told}, open(out, "wb"))')
put("loss = -torch.min(ratio * z, ratio.clamp(.8, 1.2) * z).mean() + .5", "loss = -torch.min(ratio * z, ratio.clamp(.8, 1.2) * z).mean() * (k_rounds > wait_) + .5")
put("        lived += T * n; a1 = time.time();", "        k_rounds += 1; lived += T * n; a1 = time.time();")
put("    kept = time.time()\n", "    kept = time.time(); k_rounds = 0\n")
put("laws=8, long=512", "laws=int(E('ASKLAWS', 8)), long=512")
open(S + "ppo68.py", "w").write(s)
