"""The one hand with more room: all that comes after the codes is a mixture of several sets of weights, and what a body is as a whole says how they are mixed, once for every visit (a gate, no comparison). So many bodies can share one net without standing in each other's way, and a moment costs no more than before. All else is hand67."""
from hand67 import *        # noqa: F401,F403
import hand67 as _h
import math
import torch, torch.nn as nn, torch.nn.functional as F
SETS = int(_h.E("SETS", 8)); RE, RO, Q, WM, LAYERS, S, K, W, MORE = _h.RE, _h.RO, _h.Q, _h.WM, _h.LAYERS, _h.S, _h.K, _h.W, _h.MORE


class Sets(nn.Module):
    """SETS linear maps, mixed for every visit by its gate."""
    def __init__(s, i, o, bias=True, std=None):
        super().__init__(); s.w = nn.Parameter(torch.empty(SETS, o * i)); s.size = o, i; s.v = nn.Parameter(torch.zeros(SETS, o)) if bias else None
        for k in range(SETS): nn.init.normal_(s.w[k], 0, std) if std is not None else nn.init.kaiming_uniform_(s.w.data[k].view(o, i), a=math.sqrt(5))
    def forward(s, x, g):       # x (visits, rows, i), g (visits, SETS)
        w = (g @ s.w).view(len(g), *s.size); y = x @ w.transpose(1, 2); return y if s.v is None else y + (g @ s.v)[:, None]


class One(_h.One):
    def __init__(s):
        super().__init__()
        for n in ("role", "part", "a", "b", "c"): delattr(s, n)
        s.role, s.part, s.a, s.b, s.c = Sets(RO, 3 * S, False), Sets(RO, 6 * K + 1, False), Sets(3 * S + 5 * K + MORE + RE, W), Sets(W, W), Sets(W, K, True, .02); s.gate = nn.Linear(RE, SETS); nn.init.normal_(s.gate.weight, 0, .5); nn.init.zeros_(s.gate.bias)
    def forward(s, codes, z, w, u, did, more):
        _, o, _, q, a = codes; D, J = o.shape[1], q.shape[1]; G = torch.softmax(s.gate(a), 1)
        A, B, C = (torch.tanh(s.role(o, G)) * D ** -.5).chunk(3, -1); v, *by, bias = s.part(q, G).split([K] * 6 + [1], -1); by = [torch.tanh(k) * J ** -.5 for k in by]; m = lambda x, g: F.silu(x) * (1 + g(a)[:, None])
        x = m(s.a(torch.cat([z @ A, w @ B, u @ C, *(did[:, :, i] @ k for i, k in enumerate(by)), more, a[:, None].expand(-1, z.shape[1], -1)], -1), G), s.ga); x = m(s.b(x, G), s.gb); return torch.tanh(s.c(x, G) @ v.transpose(1, 2) + bias.transpose(1, 2)), s.worth(x)[..., 0]
