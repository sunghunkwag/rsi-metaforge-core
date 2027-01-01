"""Looks of bodies on the disk, in half precision, as they were seen; a lesson reads only the few it needs and sums them anew, over other hands out of the sixteen (sums90). So any number of visits can be learned from, and the learner takes hardly any room beside the life.
Every body has one folder; looks are only ever added at its end. hand67 and its heirs call `some`, `sums`, `first`, `same`, `order`, `visit`, `age`, `delay`."""
import os, pickle, json
import numpy as np, torch
import hand90 as H, hand67 as h, sums90
LONG, TRIES = 16, 16
ROWS = {"x0": ("f4", "D"), "unit": ("f4", "D"), "mean": ("f4", "TD"), "off": ("f2", "NTD"), "hands": ("i1", "NJ"), "g": ("f4", "NT"), "alive": ("?", "NT"), "over": ("?", "NT"), "ticks": ("f4", "T"), "meta": ("i8", "3")}


class Store:
    """All looks of one body"""
    def __init__(s, path, D=None, J=None):
        s.path = path
        if D is not None and not os.path.exists(path + "/size"): os.makedirs(path, exist_ok=True); json.dump([int(D), int(J)], open(path + "/size", "w"))
        s.D, s.J = json.load(open(path + "/size"))
    def shape(s, k): return tuple({"D": s.D, "J": s.J, "T": LONG, "N": TRIES, "3": 3}[c] for c in ROWS[k][1])
    def full(s):
        try: return int(open(s.path + "/n").read())
        except FileNotFoundError: return 0
    def add(s, looks):
        """looks: dicts as looks72 and gather79 make them"""
        looks = [r for r in looks if r["off"].shape == (TRIES, LONG, s.D)]; n = s.full()
        if not looks: return n
        every = {k: np.stack([np.asarray(r[k]) for r in looks]) for k in ("x0", "mean", "hands", "g", "alive", "over", "ticks")}; off = np.stack([np.asarray(r["off"], np.float32) for r in looks]); every["unit"] = np.sqrt((off.astype(np.float64) ** 2).mean((1, 2))) + 1e-12 * np.abs(every["x0"]) + 1e-30
        every["off"] = np.clip(off / every["unit"][:, None, None].astype(np.float32), -6e4, 6e4); every["meta"] = np.array([[r["visit"], r["delay"], r["age"]] for r in looks])
        for k, (kind, _) in ROWS.items():
            with open(f"{s.path}/{k}", "ab") as f: f.truncate(n * int(np.prod(s.shape(k))) * np.dtype(kind).itemsize); f.seek(0, 2); f.write(every[k].astype(kind).tobytes())
        open(s.path + "/n.new", "w").write(str(n + len(looks))); os.replace(s.path + "/n.new", s.path + "/n"); return n + len(looks)
    def maps(s, n): return {k: np.memmap(f"{s.path}/{k}", kind, "r", shape=(n, *s.shape(k))) for k, (kind, _) in ROWS.items()}


class Shaken(H.Looks):
    places = None
    def __init__(s, path):
        s.path, q = path, Store(path); n = q.full(); s.D, s.J, s.raw = q.D, q.J, q.maps(n); s.visit, s.delay, s.age = np.array(s.raw["meta"]).T; s.all = {}
        s.first = {w: [np.flatnonzero((s.visit == v)) for v in np.unique(s.visit[s.delay == w])] for w in range(4)}; s.same = {w: np.flatnonzero(s.delay == w) for w in range(4)}; every = [np.flatnonzero(s.visit == v) for v in np.unique(s.visit)]; s.first = {w: s.first[w] or every for w in range(4)}; s.same = {w: s.same[w] if len(s.same[w]) else np.arange(n) for w in range(4)}; s.order = {int(v): (lambda i: i[np.argsort(s.age[i], kind="stable")])(np.flatnonzero(s.visit == v)) for v in np.unique(s.visit)}
    def parts(s, i, many, d):
        """The sums of these looks, over so many of their hands, others for every look."""
        k = {n: torch.from_numpy(np.array(s.raw[n][i])) for n in ("x0", "unit", "mean", "off", "hands", "g", "alive", "over", "ticks")}; off, alive, hands, B = k["off"].float() * k["unit"][:, None, None], k["alive"].float(), k["hands"].float() / 4, len(i); g, over, mean = k["g"], k["over"], k["mean"]
        if many < TRIES: w = torch.from_numpy(np.argsort(d.random((B, TRIES)), 1)[:, :many].copy()); row = torch.arange(B)[:, None]; off, alive, hands, g, over = off[row, w], alive[row, w], hands[row, w], g[row, w], over[row, w]; m = (off * alive[..., None]).sum(1) / alive.sum(1).clamp(min=1)[..., None]; mean = mean + m; off = (off - m[:, None]) * alive[..., None]
        return sums90.sums(k["x0"], mean, off, hands, g, alive, over, k["ticks"])
    def sums(s, i, who, w, B):
        d = h.d; many = TRIES if d.random() < .2 else int(d.integers(9, 16)); i = np.asarray(i); part = [s.parts(i[a:a + 64], many, d) for a in range(0, len(i), 64)]; every = {k: torch.cat([p[k] for p in part]) for k in h.KEYS}; at = torch.arange(len(i))
        return {**{k: torch.zeros(B, *v.shape[1:]).index_add_(0, who, v.to(torch.float32) * w.view(-1, *[1] * (v.ndim - 1))) for k, v in every.items()}, "T": H.turns(every, at, who, w, B), **H.places(every, at, who, w, B)}
    def some(s, wait, many):
        """Over so many looks for every one of some visits: of one visit, or of several bodies with the same delay; each look counts more or less."""
        d, i, who = h.d, [], []
        for b, (w, n) in enumerate(zip(wait, many)):
            first, same = s.first[int(w)], s.same[int(w)]; own = first[int(d.integers(len(first)))]; own = own[d.permutation(len(own))[:n]] if d.random() < .5 else own[:n]; own = own if d.random() < .6 or n == 1 else same[d.integers(0, len(same), n)]
            if len(own) < n: own = np.concatenate([own, same[d.integers(0, len(same), n - len(own))]])
            i.append(own); who.append(np.full(len(own), b))
        i, who = np.concatenate(i), torch.from_numpy(np.concatenate(who)); w = torch.from_numpy(np.exp(.5 * d.normal(size=len(i))).astype(np.float32)); much = torch.zeros(len(wait)).index_add_(0, who, w); w = w * torch.from_numpy(np.asarray(many, np.float32))[who] / much[who]
        told = s.sums(i, who, w, len(wait)); x = s.places.some(len(wait), d) if s.places is not None else None; return told if x is None else H.stuck(told, x, d)


def shaker(*_): return 0


if __name__ == "__main__":
    import sys
    os.nice(19); out, *files = sys.argv[1:]        # argv: FOLDER LOOKS.pkl.. : looks of the older form are taken over
    for f in files:
        r = pickle.load(open(f, "rb")); q = Store(f"{out}/{os.path.basename(f)}", r["D"], r["J"]); print(os.path.basename(f), q.full(), "->", q.full() if q.full() else q.add(r["looks"]), flush=True); del r
