"""The same hand with a wider part that makes the moves: new neurons hear something by chance and are not heard yet, so that it does exactly what it did. argv: ALL.pkl OUT.pkl WIDE (numbers of a learner) ; the optimizer begins anew"""
import sys, numpy as np, torch
src, out, W = sys.argv[1], sys.argv[2], int(sys.argv[3]); k = torch.load(src, weights_only=False); g = torch.Generator().manual_seed(94)
def wider(net):
    n = {q: v.clone() for q, v in net.items()}; old = n["a.weight"].shape[0]; more = W - old; some = lambda rows, cols, like: torch.randn(rows, cols, generator=g) * like.std()    # noqa: E731
    a, b = n["a.weight"], n["b.weight"]; n["a.weight"] = torch.cat([a, some(more, a.shape[1], a)]); n["a.bias"] = torch.cat([n["a.bias"], torch.zeros(more)])
    n["b.weight"] = torch.cat([torch.cat([b, torch.zeros(old, more)], 1), some(more, W, b)]); n["b.bias"] = torch.cat([n["b.bias"], torch.zeros(more)])
    for q in ("c.weight", "worth.weight"): n[q] = torch.cat([n[q], torch.zeros(n[q].shape[0], more)], 1)
    for q in ("ga", "gb"): n[q + ".weight"] = torch.cat([n[q + ".weight"], torch.zeros(more, n[q + ".weight"].shape[1])]); n[q + ".bias"] = torch.cat([n[q + ".bias"], torch.zeros(more)])
    return n
torch.manual_seed(94); first = k["net"]; k["net"] = wider(first); g.manual_seed(94); k["mean"] = wider({**first, **k["mean"]}); k["opt"] = {"m": None} if False else {}
torch.save(k, out); print(k["lessons"], "lessons;", sum(v.numel() for v in first.values()), "->", sum(v.numel() for v in k["net"].values()), "numbers")
