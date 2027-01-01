"""Which changes of readings and joints leave a body what it is. An arm seen in a mirror is the same arm, a walker whose legs have changed places is the same walker; then no visit can show which of its ways a teacher has made its habit, and the word of the teacher in the mirror is as good as its own. The program finds such changes by itself:
signed changes of places among the joints, and with them among the readings, that leave all it has seen of who moves whom, where, and what pays, as it was. What really comes in the plain pools then says whether the teacher in the mirror brings as much. argv: PROGRAM OUT.pkl TEACHER.pkl.. ; env TELL=1 (only what the looks say, no pools) MOST=.12 LONG=384 TRY=6 SHOW=0"""
import os, sys, pickle, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, torch.nn.functional as F
E = os.environ.get; norm = lambda x: float(np.sqrt((x ** 2).sum())) + 1e-12


def home(path):
    """Who moves whom at home, by all looks of a body, and by two halves of them"""
    import hand76 as H
    h = H.h; L = H.Looks(path); n = len(L.delay); order = np.random.default_rng(0).permutation(n); out = []
    for part in (order, order[: n // 2], order[n // 2:]):
        i = torch.from_numpy(np.sort(part)); who, w = torch.zeros(len(i), dtype=torch.long), torch.ones(len(i)); s = {**{k: v.index_select(0, i).sum(0, keepdim=True) for k, v in L.all.items()}, "T": H.turns(L.all, i, who, w, 1), **H.places(L.all, i, who, w, 1)}
        odd, even, tie, rel, oddj, whole, turn, where, units = h.tell(s, L.D, L.J); f = lambda x: x[0].double().numpy(); out.append(({"tie": f(tie), "rel": f(rel), **({} if turn is None else {"turn": f(turn)}), "pays": f(where[0]), "press": f(where[1])}, {k: f(v) for k, v in units.items()}))
    return L.D, L.J, out, n


def turned(k, x, P, G, Q, Z):
    """What a tensor of this kind would be if the body were seen so changed."""
    if k in ("tie", "press"): return x[:, P][:, :, Q] * G[:, None] * Z
    if k in ("rel", "pays"): return x[:, P][:, :, P] * G[:, None] * G
    return x[:, P][:, :, Q][..., P] * G[:, None, None] * Z[:, None] * G


def changes(D, J, all_, halves, most, limit=20.):
    """All signed changes of places that leave what was seen as it was, but for some of its size: a list of (left over, by kind, P, G, Q, Z)"""
    a, units = all_; t0 = time.time(); noise = {k: norm(halves[0][0][k] - halves[1][0][k]) / norm(a[k]) / 2 for k in a}; trust = {k: max(0., 1 - 2 * noise[k]) for k in a}; w = a["tie"].transpose(1, 0, 2); alive = units["live"] > 0; wide = np.log(units["spread"] + 1e-30)
    column = np.sort(np.abs(w), 0); like = np.array([[norm(column[:, :, i] - column[:, :, j]) / (norm(column[:, :, i]) + norm(column[:, :, j])) for j in range(J)] for i in range(J)]); can = [sorted([j for j in range(J) if like[i, j] < 1.5 * most or J < 4], key=lambda j: like[i, j]) for i in range(J)]
    apart = (np.abs(wide[:, None] - wide[None]) < .5) & (alive[:, None] == alive[None]); found, whole = [], (w ** 2).sum()
    def left(js, gs, k): mine, other = w[:, :, :k], w[:, :, js[:k]] * np.array(gs[:k]); m2, o2, c = (mine ** 2).sum((1, 2)), (other ** 2).sum((1, 2)), np.einsum("dki,eki->de", mine, other); return np.where(apart[..., None], np.stack([m2[:, None] + o2[None] - 2 * c, m2[:, None] + o2[None] + 2 * c], -1), np.inf)
    def go(js, gs):
        k = len(js)
        if time.time() - t0 > limit: return
        if k:
            r = left(js, gs, k); part = (w[:, :, :k] ** 2).sum()
            if J > 3 and r.min((1, 2)).sum() > (1.6 * most) ** 2 * part: return                       # of few joints every change is looked at
        if k == J: found.append((js[:], gs[:], r)); return
        for j in can[k]:
            if j not in js:
                for g in (1, -1): go(js + [j], gs + [g])
    go([], []); out, size = [], {k: (x ** 2).sum() + 1e-12 for k, x in a.items()}; loud = {k: np.sqrt(trust[k] / size[k]) for k in a}
    alone = lambda Q, Z: np.concatenate([(a[k][:, :, Q] * Z * loud[k]).transpose(1, 0, 2).reshape(D, -1) for k in ("tie", "press")], 1)                  # what is told of one reading alone, and of two together: (D, all) and (D, D, all)
    both = lambda Q, Z: np.concatenate([(a[k] * loud[k]).transpose(1, 2, 0) for k in ("rel", "pays")] + ([(a["turn"][:, :, Q] * Z[:, None] * loud["turn"]).transpose(1, 3, 0, 2).reshape(D, D, -1)] if "turn" in a else []), 2)
    X1, X2 = alone(np.arange(J), np.ones(J)), both(np.arange(J), np.ones(J))
    def here(Y1, Y2, P, G, at):
        """What is left over wherever one of these readings has a part"""
        t = 0.
        for n, d in enumerate(at):
            x = X1[d] - G[d] * Y1[P[d]]; t += x @ x; x = X2[d] - (G[d] * G)[:, None] * Y2[P[d]][P]; t += (x * x).sum(); x = X2[:, d] - (G[d] * G)[:, None] * Y2[P, P[d]]; x[list(at[:n + 1])] = 0; t += (x * x).sum()
            if n: x = X2[d, at[0]] - G[d] * G[at[0]] * Y2[P[d], P[at[0]]]; t -= x @ x
        return t
    begun = []
    for js, gs, r in found:                                                                  # first every exchange of joints with the nearest readings and their signs ; the best of them are mended further
        Q, Z, cost = np.array(js), np.array(gs, float), r / whole; P, G = np.full(D, -1), np.ones(D); free = set(range(D)); best = cost.min(2); Y1, Y2 = alone(Q, Z), both(Q, Z)
        for d in np.argsort(best.min(1) - np.partition(best, 1, 1)[:, 1]): e = min(free, key=lambda e: best[d, e] + (0 if e == d else 1e-9)); P[d], G[d] = e, 1 if cost[d, e, 0] <= cost[d, e, 1] else -1; free.discard(e)
        if not np.isfinite(best[np.arange(D), P]).all(): continue
        for _ in range(3):
            for d in range(D):
                g = G.copy(); g[d] = -g[d]
                if here(Y1, Y2, P, g, [d]) < here(Y1, Y2, P, G, [d]) - 1e-9: G = g
        begun.append((((X1 - G[:, None] * Y1[P]) ** 2).sum() + ((X2 - (G[:, None] * G)[:, :, None] * Y2[P][:, P]) ** 2).sum(), Q, Z, P, G))
    for _, Q, Z, P, G in sorted(begun, key=lambda b: b[0])[:int(E("MAPS", 12))]:
        Y1, Y2 = alone(Q, Z), both(Q, Z)
        def better(P, G, at, p, g):
            """How much less is left over with these places and signs instead"""
            P2, G2 = P.copy(), G.copy(); P2[at], G2[at] = p, g; return here(Y1, Y2, P, G, at) - here(Y1, Y2, P2, G2, at), P2, G2
        for _ in range(6):
            won = 0.
            for d in range(D):
                w_, p, g = better(P, G, [d], [P[d]], [-G[d]])
                if w_ > 1e-9: P, G, won = p, g, won + w_
            for d in range(D):
                for e in range(d):
                    tries = [better(P, G, [d, e], [P[d], P[e]], [-G[d], -G[e]])] + ([better(P, G, [d, e], [P[e], P[d]], uv) for uv in ((1, 1), (-1, -1), (1, -1), (-1, 1))] if apart[d, P[e]] and apart[e, P[d]] else []); w_, p, g = max(tries, key=lambda t: t[0])
                    if w_ > 1e-9: P, G, won = p, g, won + w_
            if won < 1e-7 or time.time() - t0 > 6 * limit: break
        now = sum(trust[k] * ((x - turned(k, x, P, G, Q, Z)) ** 2).sum() / size[k] for k, x in a.items()); by = {k: norm(x - turned(k, x, P, G, Q, Z)) / norm(x) for k, x in a.items()}; doubt = []
        for d in range(D):
            for e in range(d + 1): at = [d] if e == d else [d, e]; w_, _, g = better(P, G, at, P[at], -G[at]); doubt.append((-w_, P, g))
        sure = lambda g: all(norm(a[k] - turned(k, a[k], P, g, Q, Z)) / norm(a[k]) < by[k] + more for k, more in (("tie", .25), ("rel", .35)))      # what the looks say plainly is not in doubt
        out.append((now, by, P, G, Q, Z, [x for x in sorted(doubt, key=lambda x: x[0])[:60] if sure(x[2])]))
    return sorted(out, key=lambda x: x[0]), noise


class Teacher:
    def __init__(s, path):
        from studies.liquid_mind import practice as P
        s.q = q = pickle.load(open(path, "rb")); s.name, s.unit, s.know = q["name"], q["unit"], q["know"]; s.w, s.v = ({n: torch.from_numpy(np.array(v)) for n, v in q[i].items()} if i in q else None for i in ("hand", "judge")); s.P, s.hand = P, None
    def words(s, x, was, came, did, dt, clock, wait, change=None):
        """x, was (n, D) raw at home, came (n, 2) as it tastes, did (n, 3, J), dt, clock, wait (n,): its moves (n, J) and what the place is worth to it; change: (P, G, Q, Z), seen so."""
        n, D = x.shape; J = did.shape[2]; s.hand = s.hand or s.P.Hand(D, J, np.random.default_rng(0), s.know); y, v = np.zeros((n, J)), np.zeros(n)
        if change is not None: P, G, Q, Z = change; x, was, did = x[:, P] * G, was[:, P] * G, did[:, :, Q] * Z
        x, was, did = np.concatenate([x, came], 1), np.concatenate([was, came], 1), np.concatenate([did, np.repeat(did[:, -1:], 3, 1)], 1)
        layers = lambda w, z: F.linear(F.silu(F.linear(F.silu(F.linear(z, w[a + ".weight"], w[a + ".bias"])), w[b + ".weight"], w[b + ".bias"])), w[c + ".weight"], w[c + ".bias"])
        for t in np.unique(dt):
            i = dt == t; z = torch.from_numpy(s.hand.feel(x[i], (x[i] - was[i]) / t ** .5, clock[i], did[i], float(t), wait[i]))
            a, b, c = "abc" if "a.weight" in s.w else "024"; y[i] = torch.tanh(layers(s.w, z)).detach().numpy()
            if s.v is not None: a, b, c = "abc" if "a.weight" in s.v else "024"; v[i] = layers(s.v, z)[:, 0].detach().numpy()
        if change is not None: z = np.zeros_like(y); z[:, Q] = y * Z; y = z
        return y, v * s.unit * (1 - s.P.FADE_)


def best(teacher, ways, x, was, came, did, dt, clock, wait):
    import ways76
    """Of the words that are as good as the teacher's own, at every place the one that its judge holds to lead farthest from there: (moves, worth, which)"""
    each = [teacher.words(x, was, came, did, dt, clock, wait, c) for c in ways]; now = each[0][1].std(); teacher.wide = now if getattr(teacher, "wide", None) is None else .98 * teacher.wide + .02 * now; return ways76.best(each, did[:, 0], teacher.wide)


def pool(teacher, *a, **k):
    """pool_ in a child of its own: pools are never given back"""
    r, w = os.pipe(); kid = os.fork()
    if not kid:
        try: got = pool_(teacher, *a, **k), teacher.wrong
        except BaseException as e: got = repr(e)[:300], None
        with os.fdopen(w, "wb") as f: pickle.dump(got, f)
        os._exit(0)
    os.close(w)
    with os.fdopen(r, "rb") as f: got, teacher.wrong = pickle.load(f)
    os.waitpid(kid, 0); assert not isinstance(got, str), got
    return got


def pool_(teacher, change, seed, long, blind=False, other=None, ways=None):
    """What comes a tick in some worlds that are led by the teacher, seen so changed: (worlds,), and how far the word of other (another change) lies from its own."""
    P = teacher.P; g = P.Ground(teacher.name, 64, 4, seed); n, J = g.n, g.joints; d = np.random.default_rng(seed); teacher.wide = None; x = last = g.x.copy(); came, did, wait, clock, dt, got, much, far = np.zeros((n, 2)), np.zeros((n, 6, J)), d.choice(P.WAITS, n, p=P.WAIT), d.random(n), 1., np.zeros(n), 0., []; hold = d.integers(-4, 5, (n, J)) / 4.
    wrong, before, teacher.wrong = [], None, np.nan
    for t in range(long):
        a, v = (hold, None) if blind else best(teacher, ways, x, last, came, did[:, :3], np.full(n, dt), clock, wait)[:2] if ways else teacher.words(x, last, came, did[:, :3], np.full(n, dt), clock, wait, change)
        if before is not None and v is not None: v0, y0, t0, ok = before; wrong.append(np.abs(y0 + .99 ** t0 * v - v0)[ok])                # how far its judge was off from one moment to the next: in a body that is the same it is no more surprised than at home
        if t % 16 == 0: hold = d.integers(-4, 5, (n, J)) / 4.
        if other is not None and t % 8 == 0: far.append(((a - teacher.words(x, last, came, did[:, :3], np.full(n, dt), clock, wait, other[0])[0]) ** 2).mean())
        did = np.concatenate([P.quarters(a)[:, None], did[:, :-1]], 1); ticks, gain, cost, over, cut = g.step(did[np.arange(n), wait].astype(np.float32)); y = gain - 1.27 * cost; new = g.anew; came = P.tasted(came, y / teacher.unit, ticks, new); last = np.where(new[:, None], g.x, x); x, dt, clock = g.x.copy(), float(ticks), clock + ticks / teacher.hand.beat if teacher.hand is not None else clock; did[new, 1:] = 0; got += y; much += ticks; before = None if v is None else (v, y * (1 - teacher.P.FADE_), float(ticks), ~(new | (np.asarray(over) > 0) | (np.asarray(cut) > 0)))
    teacher.wrong = float(np.concatenate(wrong).mean()) if wrong else np.nan; g.close(); return got / much, float(np.mean(far)) if far else np.nan


if __name__ == "__main__":
    os.nice(int(E("NICE", 0))); torch.set_num_threads(1); kept = pickle.load(open(sys.argv[2], "rb")) if os.path.exists(sys.argv[2]) else {}
    for path in sys.argv[3:]:
        f = os.path.basename(path); t0 = time.time()
        try: D, J, (a, *halves), n = home(f"{S}one/g67/looks/{f}")
        except Exception as e: print(f, "no looks:", repr(e)[:200]); continue
        out, noise = changes(D, J, a, halves, float(E("MOST", .25))); plain = lambda c: bool((c[2] == np.arange(D)).all() and (c[4] == np.arange(J)).all() and (c[3] > 0).all() and (c[5] > 0).all()); short = lambda q, s: " ".join(f"{'+' if g > 0 else '-'}{j}" for j, g in zip(q, s)); out = [c for c in out if not plain(c) and all(v < 1.2 for k, v in c[1].items() if noise[k] < .3)][:int(E("TRY", 10))]
        print(f"{f[:-4]}: {D} readings, {J} joints, {n} looks, noise {' '.join(f'{k} {v:.2f}' for k, v in noise.items())} | {len(out)} changes tried, {time.time() - t0:.0f} s", flush=True)
        if out: te = Teacher(path); seed, long = 76, int(E("LONG", 256)); own, _ = pool(te, None, seed, long); plainly = te.wrong; blind, _ = pool(te, None, seed, long, True); good, base = [], own.mean() - blind.mean() + 1e-12; print(f"   the teacher brings {own.mean():.4f} a tick, chance {blind.mean():.4f}, {time.time() - t0:.0f} s", flush=True)
        for now, by, P_, G, Q, Z, doubt in out:
            far = pool(te, None, seed + 1, 64, other=((P_, G, Q, Z),))[1]
            if far < float(E("FAR", .15)): print(f"   joints {short(Q, Z)}: its word is nearly the same, {far:.3f} apart", flush=True); continue
            def share(c): r = pool(te, c, seed, long)[0]; return (r.mean() - blind.mean()) / base, te.wrong / plainly      # what comes, and how much more its judge is surprised than at home
            first, odd = share((P_, G, Q, Z)); it, tried = first, 1
            if first < .3: print(f"   joints {short(Q, Z)}: in the mirror only {first:.2f} of what the teacher brings", flush=True); continue
            for _, p, g in doubt[:int(E("DOUBTS", 8)) if odd > 1.05 else 0]:                                      # signs that the looks leave open: the judge is surprised least where the body is the same
                new, o = share((p, g, Q, Z)); tried += 1
                if o < odd and new > it - .1: it, odd, P_, G = new, o, p, g
            far = pool(te, None, seed + 1, 64, other=((P_, G, Q, Z),))[1]; ok = it > .8 and odd < 1.3 and far > float(E("FAR", .15)); print(f"   left over {' '.join(f'{k} {v:.2f}' for k, v in by.items())} | joints {short(Q, Z)} | readings {short(P_, G) if D < 40 else '..'} | in the mirror {first:.2f} of what the teacher brings, after {tried} tries {it:.2f}, its judge {odd:.2f} times as surprised as at home; {far:.3f} from its word {'KEPT' if ok else ''} | {time.time() - t0:.0f} s", flush=True)
            if ok: good.append((it, P_, G, Q, Z))
        if out and good:                                                                    # together with the others it has to bring more, else it is only nearly the same body
            two = lambda ways: np.mean([(pool(te, None, seed + q, long, ways=ways)[0].mean() - blind.mean()) / base for q in (0, 2)]); have, now = [], two([None]); first = now
            for it, *c in sorted(good, key=lambda g: -g[0]):
                new = two([None, *have, tuple(c)]); stays = new > now * (1 if have else .98); print(f"   the better word of {2 + len(have)} by its judge, with joints {short(c[2], c[3])}: {new / first:.2f} of what the teacher brings{' STAYS' if stays else ''} | {time.time() - t0:.0f} s", flush=True)
                if stays: have, now = [*have, tuple(c)], new
            good = have
        if out: kept = pickle.load(open(sys.argv[2], "rb")) if os.path.exists(sys.argv[2]) else {}; kept[f] = good; pickle.dump(kept, open(sys.argv[2] + ".tmp", "wb")); os.replace(sys.argv[2] + ".tmp", sys.argv[2])
