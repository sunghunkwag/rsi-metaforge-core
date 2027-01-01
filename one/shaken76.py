"""Looks that cannot be learned by heart. What the one hand hears of a look are sums over the hands that were tried out from one place; a look that is always summed in the same way is known again after some thousand lessons by its very numbers, and then the hand knows its wires only in looks it has met. So the sums are made anew
all the time, by a process of its own, each time over other hands out of the sixteen; and several looks of a visit count more or less, by chance."""
import os, pickle, signal
import numpy as np, torch
import hand76 as H, hand67 as h
RAW = ("x0", "mean", "off", "hands", "g", "alive", "over", "ticks")


def sums(x0, mean, off, hands, g, alive, over, ticks) -> dict:
    """hand67.look for many looks at once. x0 (B, D), mean (B, T, D), off (B, n, T, D), hands (B, n, J), g, alive, over (B, n, T), ticks (B, T)"""
    B, n, T, D = off.shape; big = ((mean ** 2).mean(1) + (off ** 2).mean((1, 2))).sqrt() + 1e-12; off, mean, x0 = off / big[:, None, None], mean / big[:, None], x0 / big; H = hands - hands.mean(1, keepdim=True)
    apart = (off.abs().amax(1) > 1e-5).any(2); t0 = torch.where(apart.any(1), apart.float().argmax(1), T - 1); at = torch.arange(T)[None]; on = at >= t0[:, None]; el = torch.where(on, ticks, 0. * ticks).cumsum(1); b = el.clamp(min=1).log2().floor().clamp(0, 5).long(); b = torch.where(on, b, -1); own = torch.stack([b == c for c in range(6)], 1).float(); first = ((b >= 0) & (b <= 2)).float()
    V = torch.diff(off, dim=2, prepend=torch.zeros_like(off[:, :, :1])) / ticks[:, None, :, None]; turned = lambda x: x.permute(0, 2, 3, 1) @ H[:, None]; XH, VH, X2, V2, H2 = turned(off), turned(V), (off ** 2).sum(1), (V ** 2).sum(1), (H ** 2).sum(1); s = {}
    s["S"] = torch.cat([torch.einsum("bct,btdj->bcdj", own, XH), torch.einsum("bt,btdj->bdj", first, VH)[:, None]], 1); s["N"] = torch.cat([own @ X2, (first[:, None] @ V2)], 1); s["M"] = torch.cat([own.sum(2), first.sum(1, keepdim=True)], 1)[..., None] * H2[:, None]
    flat = lambda x, w: (x * w[:, None, :, None]).reshape(B, -1, D); m = mean - x0[:, None]; u, v = m[:, :-1], torch.diff(m, dim=1) / ticks[:, 1:, None]; early, late = flat(off, first), flat(off, (b >= 3).float()); x, y = (off[:, :, :-1] * on[:, None, :-1, None]).reshape(B, -1, D), (V[:, :, 1:] * on[:, None, :-1, None]).reshape(B, -1, D)
    r = [(p.transpose(1, 2) @ q, (p ** 2).sum(1), (q ** 2).sum(1)) for p, q in ((early, early), (late, late), (x, y), (m, m), (u, v))]; s["R"], s["Ra"], s["Rb"] = (torch.stack([k[i] for k in r], 1) for i in range(3))
    G0 = g / ticks[:, None]; G = (G0 - G0.mean(1, keepdim=True)) * alive; Y = (g * alive).sum(2); Y = Y - Y.mean(1, keepdim=True); gn, yn = (G ** 2).sum((1, 2)).sqrt() + 1e-12, (Y ** 2).sum(1).sqrt() + 1e-12; z = lambda a, n_: a / (n_.sqrt() + 1e-12)
    s["gx"], s["yx"] = z(torch.einsum("bitd,bit->bd", off, G) / gn[:, None], (off ** 2).sum((1, 2))), z(torch.einsum("bid,bi->bd", off[:, :, -1], Y) / yn[:, None], (off[:, :, -1] ** 2).sum(1)); s["hg"], s["hy"] = z(torch.einsum("bij,bit->bj", H, G) / gn[:, None] / T ** .5, H2), z(torch.einsum("bij,bi->bj", H, Y) / yn[:, None], H2); s["dr"] = m.mean(1) / ((m ** 2).mean(1).sqrt() + 1e-12)
    s["x1"], s["x2"], s["o2"], s["o3"], s["o4"], s["q2"] = mean.mean(1), (mean ** 2).mean(1) + (off ** 2).mean((1, 2)), (off ** 2).mean((1, 2)), (off ** 3).mean((1, 2)), (off ** 4).mean((1, 2)), (V ** 2 * ticks[:, None, :, None]).mean((1, 2)) + (torch.diff(mean, dim=1) ** 2 / ticks[:, 1:, None]).mean(1)
    s["one"] = torch.cat([torch.ones(B, 1), torch.nn.functional.one_hot(t0.clamp(max=4), 5).float(), torch.stack([over.any(2).float().mean(1), ticks.mean(1).log2() / 2, (gn > 1e-9).float(), (G ** 2).mean((1, 2)) + G0.mean((1, 2)) ** 2], 1)], 1)
    for k, e in (("S", big[:, None, :, None]), ("N", big[:, None] ** 2), ("R", big[:, None, :, None] * big[:, None, None]), ("Ra", big[:, None] ** 2), ("Rb", big[:, None] ** 2), ("x1", big), ("x2", big ** 2), ("o2", big ** 2), ("o3", big ** 3), ("o4", big ** 4), ("q2", big ** 2)): s[k] = s[k] * e
    return s


def fewer(raw, i, many, dice) -> dict:
    """The same looks with only so many of their hands, others for every look."""
    k = {n: torch.from_numpy(raw[n][i]) for n in RAW}; off, alive, B, n = k["off"].float() * torch.from_numpy(raw["unit"]), k["alive"].float(), len(i), k["off"].shape[1]
    if many < n: w = torch.from_numpy(np.argsort(dice.random((B, n)), 1)[:, :many].copy()); row = torch.arange(B)[:, None]; off, alive, k["hands"], k["g"], k["over"] = off[row, w], alive[row, w], k["hands"][row, w], k["g"][row, w], k["over"][row, w]; m = (off * alive[..., None]).sum(1) / alive.sum(1).clamp(min=1)[..., None]; k["mean"] = k["mean"] + m; off = (off - m[:, None]) * alive[..., None]
    return sums(k["x0"], k["mean"], off, k["hands"], k["g"], alive, k["over"], k["ticks"])


class Shaken(H.Looks):
    places = None      # where a body has stood (hand75.Places): then some visits are told as if they had been stuck there
    """All looks of a body, as sums that lie in memory which all processes share."""
    def __init__(s, path):
        r = pickle.load(open(path, "rb")); s.path, s.D, s.J, rows = path, r["D"], r["J"], r["looks"]; s.raw = {k: np.stack([x[k] for x in rows]).astype(np.int8 if k == "hands" else bool if k in ("alive", "over") else np.float32) for k in RAW}; s.raw["hands"] = s.raw["hands"].astype(np.float32) / 4; s.raw["unit"] = (np.sqrt((s.raw["off"].astype(np.float64) ** 2).mean((0, 1, 2))) + 1e-12 * np.abs(s.raw["x0"]).max(0) + 1e-30).astype(np.float32); s.raw["off"] = (s.raw["off"] / s.raw["unit"]).astype(np.float16)
        s.delay, s.visit, s.age = (np.array([k[n] for k in rows]) for n in ("delay", "visit", "age")); dice = np.random.default_rng(0); parts = [fewer(s.raw, i, 16, dice) for i in np.array_split(np.arange(len(rows)), max(len(rows) // 64, 1))]; s.all = {k: torch.cat([p[k] for p in parts]).contiguous().share_memory_() for k in h.KEYS}
        s.first = {w: [np.flatnonzero((s.visit == v)) for v in np.unique(s.visit[s.delay == w])] for w in range(4)}; s.same = {w: np.flatnonzero(s.delay == w) for w in range(4)}; every = [np.flatnonzero(s.visit == v) for v in np.unique(s.visit)]; s.first = {w: s.first[w] or every for w in range(4)}; s.same = {w: s.same[w] if len(s.same[w]) else np.arange(len(s.delay)) for w in range(4)}; s.order = {int(v): (lambda i: i[np.argsort(s.age[i], kind="stable")])(np.flatnonzero(s.visit == v)) for v in np.unique(s.visit)}
    def shake(s, many: int, dice):
        """Some of the looks are summed anew, over other hands."""
        i = np.sort(dice.permutation(len(s.delay))[:many]); k = 16 if dice.random() < .2 else int(dice.integers(9, 16)); new = fewer(s.raw, i, k, dice); at = torch.from_numpy(i); [s.all[n].index_copy_(0, at, v.to(s.all[n].dtype)) for n, v in new.items()]
    def sums(s, i, who, w, B):
        """Over the looks i of the visits who, each counting w."""
        return {**{k: torch.zeros(B, *v.shape[1:]).index_add_(0, who, v.index_select(0, i) * w.view(-1, *[1] * (v.ndim - 1))) for k, v in s.all.items()}, "T": H.turns(s.all, i, who, w, B), **H.places(s.all, i, who, w, B)}
    def some(s, wait, many):
        """As before, but of several looks each counts more or less."""
        d, i, who = h.d, [], []
        for b, (w, n) in enumerate(zip(wait, many)):
            first, same = s.first[int(w)], s.same[int(w)]; own = first[int(d.integers(len(first)))]; own = own[d.permutation(len(own))[:n]] if d.random() < .5 else own[:n]; own = own if d.random() < .6 or n == 1 else same[d.integers(0, len(same), n)]
            if len(own) < n: own = np.concatenate([own, same[d.integers(0, len(same), n - len(own))]])
            i.append(own); who.append(np.full(len(own), b))
        i, who = torch.from_numpy(np.concatenate(i)), torch.from_numpy(np.concatenate(who)); w = torch.from_numpy(np.exp(.5 * d.normal(size=len(i))).astype(np.float32)); much = torch.zeros(len(wait)).index_add_(0, who, w); w = w * torch.from_numpy(np.asarray(many, np.float32))[who] / much[who]
        told = s.sums(i, who, w, len(wait)); x = s.places.some(len(wait), d) if s.places is not None else None
        return told if x is None else H.stuck(told, x, d)


def shaker(looks: dict, nice=5):
    """A process that goes on summing the looks of all these bodies anew. Gives back its number."""
    pid = os.fork()
    if pid: return pid
    try:
        signal.signal(signal.SIGTERM, signal.SIG_DFL); os.nice(nice); dice = np.random.default_rng([72, os.getpid()]); names = list(looks); mother = os.getppid(); n = 0
        while os.getppid() == mother:
            x = looks[names[int(dice.integers(len(names)))]]; x.shake(max(8, int(64 * min(1., 40 / x.D))), dice); n += 1
    except Exception as e: print("the shaker broke:", repr(e)[:300], flush=True)
    os._exit(0)
