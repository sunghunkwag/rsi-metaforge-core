"""next62 -> next63, loops88 -> loops89 (argv: PATH of a fresh copy): what the practised hand hears of a look heeds who is still alive; a new life begins for it where it really begins; moves that still wait on their way are not forgotten."""
import sys, re
P = sys.argv[1] + "/studies/liquid_mind/"
t = open(P + "craft.py").read(); a, b = t.index("def look("), t.index("def tell(")
new = '''def look(x0, sees, hands, brought, over, done, ticks) -> dict:
    """The sums of one look. x0, (readings,): where it was made; sees, (tries, moments, readings): what every hand came to see; hands, (tries, joints), from -1 to 1; brought and over, (tries, moments); done, (tries,);
    ticks, (moments,). In every moment only those count whose life goes on, and the look is over when nobody lives any more; hands that were not lived to their end count nowhere."""
    fine, over = np.asarray(done, bool), np.asarray(over, bool)
    alive = (np.cumsum(over, 1) - over == 0)[fine]
    long = int(alive.any(0).sum())
    alive, over, sees, hands, brought = alive[:, :long], over[fine][:, :long], np.nan_to_num(np.asarray(sees, float)[fine][:, :long]), np.asarray(hands, float)[fine], np.asarray(brought, float)[fine][:, :long]
    x0, ticks, t, many, lived, readings = np.asarray(x0, float), np.asarray(ticks, float)[:long], np.arange(long), alive.sum(0)[:, None], alive.sum(), sees.shape[2]
    each = lambda x: x.sum((0, 1)) / lived                                                     # noqa: E731
    mean = (sees * alive[..., None]).sum(0) / many
    off = (sees - mean) * alive[..., None]
    hand = (hands[:, None] - np.einsum("it,ij->tj", alive, hands) / many) * alive[..., None]   # how every hand differs from the others that still live
    size = np.sqrt((mean ** 2).mean(0) + each(off ** 2)) + 1e-12
    apart = (np.abs(off).max(0) > 1e-5 * size).any(1)                                          # moves wait on their way: nothing is set apart before they arrive
    first = int(apart.argmax()) if apart.any() else long - 1
    after = np.cumsum(np.where(t >= first, ticks, 0))
    span = np.where(t < first, -1, np.clip(np.floor(np.log2(np.maximum(after, 1))), 0, 5).astype(int))
    was = np.concatenate([np.zeros_like(off[:, :1]), off[:, :-1]], 1) * alive[..., None]
    fewer = (off - was).sum(0) / many                                                          # what the mean loses when somebody's life ends is nobody's motion
    speed = (off - was - fewer * alive[..., None]) / ticks[:, None]
    with_, much, turned = np.einsum("itd,itj->tdj", off, hand), (off ** 2).sum(0), (hand ** 2).sum(0)
    quick, fast = np.einsum("itd,itj->tdj", speed, hand), (speed ** 2).sum(0)
    spans, soon = [span == c for c in range(6)], (span >= 0) & (span <= 2)
    s = {"S": np.stack([with_[i].sum(0) for i in spans] + [quick[soon].sum(0)]), "N": np.stack([much[i].sum(0) for i in spans] + [fast[soon].sum(0)]), "M": np.stack([turned[i].sum(0) for i in [*spans, soon]])}
    both = lambda p, q: (p.T @ q, (p ** 2).sum(0), (q ** 2).sum(0))                            # noqa: E731
    early, late, here, goes = (x.reshape(-1, readings) for x in (off[:, soon], off[:, span >= 3], was[:, first + 1:], speed[:, first + 1:]))
    way, move = mean - x0, np.diff(mean, axis=0) + fewer[1:]
    pairs = [both(early, early), both(late, late), both(here, goes), both(way, way), both(way[:-1], move / ticks[1:, None])]
    s.update({k: np.stack([x[i] for x in pairs]) for i, k in enumerate(("R", "Ra", "Rb"))})
    rate, all_ = brought / ticks, (brought * alive).sum(1)
    came, all_ = (rate - (rate * alive).sum(0) / many[:, 0]) * alive, all_ - all_.mean()
    end, turn = off[np.arange(len(off)), alive.sum(1) - 1], hands - hands.mean(0)              # where every hand had come to when its life or the look was over
    end = end - end.mean(0)
    loud, whole, unit = np.sqrt((came ** 2).sum()) + 1e-12, np.sqrt((all_ ** 2).sum()) + 1e-12, lambda a, n: a / (np.sqrt(n) + 1e-12)
    s.update(gx=unit(np.einsum("itd,it->d", off, came) / loud, (off ** 2).sum((0, 1))), yx=unit(end.T @ all_ / whole, (end ** 2).sum(0)),
             hg=unit(np.einsum("itj,it->j", hand, came) / loud, (hand ** 2).sum((0, 1))), hy=unit(turn.T @ all_ / whole, (turn ** 2).sum(0)), dr=way.mean(0) / (np.sqrt((way ** 2).mean(0)) + 1e-12 * size))
    s.update(x1=mean.mean(0), x2=(mean ** 2).mean(0) + each(off ** 2), o2=each(off ** 2), o3=each(off ** 3), o4=each(off ** 4),
             q2=each(speed ** 2 * ticks[:, None]) + (move ** 2 / ticks[1:, None]).sum(0) / max(long - 1, 1))
    s["one"] = np.array([1., *(np.arange(5) == min(first, 4)), over.any(1).mean(), np.log2(ticks.mean()) / 2, float(loud > 1e-9), each((came ** 2)[..., None])[0] + each((rate * alive)[..., None])[0] ** 2])
    for k in WAYS:
        s["P" + k], s["Q" + k] = np.outer(s[k], s["x1"]), s[k] ** 2
    if readings ** 2 * hands.shape[1] <= TURNS:
        s["T"] = np.stack([s["S"][6], s["S"][:6].sum(0)])[..., None] * s["x1"]
    return {k: np.asarray(v, F) for k, v in s.items()}


'''
t = t[:a] + new + t[b:]
def put(t, pairs):
    for x, y in pairs: assert t.count(x) == 1, (t.count(x), x[:90]); t = t.replace(x, y)
    return t
t = put(t, [
    ('"""What has come of it. moves: what every copy has done; new: whose life is over."""', '"""What has come of it. moves: what every copy has done; new: whose sight is that of another life than the one before."""'),
    ("        self.did[new, 1:] = 0\n", ""),
    ("        brought = np.nan_to_num(np.asarray(gain, float)) * self.weigh[0] + np.nan_to_num(np.asarray(cost, float)) * self.weigh[1]\n",
     "        gain, cost = (np.nan_to_num(np.asarray(x, float), nan=0., posinf=0., neginf=0.) for x in (gain, cost))    # where a simulation breaks apart, nothing is gained\n        brought = gain * self.weigh[0] + cost * self.weigh[1]\n"),
])
open(P + "craft.py", "w").write(t)
w = open(P + "worlds.py").read()
w = put(w, [
    ("self.guide.see(self.reads(sight), moves, gain, cost, ticks, ended | cut)", "self.guide.see(self.reads(sight), moves, gain, cost, ticks, self.anew)"),
    ("            g.see(self.reads(sight), hands, gain, cost, ticks, ended | cut)\n", "            g.see(self.reads(sight), hands, gain, cost, ticks, self.anew)\n"),
    ("            self.queue = np.concatenate([made[:, None], self.queue[:, :-1]], 1)\n            sight, gain, cost, ended, cut, can, _, ticks = self._moment(", "            self.queue, self.anew = np.concatenate([made[:, None], self.queue[:, :-1]], 1), np.zeros(b, bool)\n            sight, gain, cost, ended, cut, can, _, ticks = self._moment("),
])
open(P + "worlds.py", "w").write(w); print("done", sys.argv[1])
