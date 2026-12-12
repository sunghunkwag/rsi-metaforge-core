"""One small core network and the three ways it is used.

Written for this repository from a reading of the official TRM code
(github.com/SamsungSAILMontreal/TinyRecursiveModels at c011037, MIT; ``UPSTREAM.json`` of each run
lists the files and functions read). What follows TRM (arXiv 2510.04871):

* the core is two post-norm blocks (a token mixer, then a SwiGLU MLP, each added to the stream
  and followed by an RMS norm without weights), applied to ``state + injection``;
* the backbone keeps two states per token, an answer state ``y`` and a latent state ``z``, both
  starting from fixed random vectors; one *cycle* updates ``z <- net(z, y + x)`` ``n`` times and
  then ``y <- net(y, z)`` once; one *supervision step* runs ``T`` cycles, the first ``T - 1``
  without gradients, and reads the answer from ``y``; deep supervision runs ``N_sup`` steps per
  batch, each with its own loss and optimizer step, the states carried over detached;
* token embeddings are scaled by sqrt(width) after an initialization of std 1/sqrt(width).

What differs, and why: no positional encoding (the facts are a set, not a sequence; TRM uses
rotary or learned positions on grids); the token mixer is attention-free, as TRM's MLP variant,
but mixes along the problem's own fact graph rather than by fixed positions (on a set of facts
there are no fixed positions; which token must read which is given by the shared symbols;
self-attention is kept behind a flag and did not learn the task in a development pilot,
``ARCHITECTURE.md``); the target is the full solution (every token reached or not), as TRM's
target is a whole grid, and the answer is read at the two candidate tokens; no halting head (Q-learning ACT),
no EMA of weights and no puzzle embeddings (L01 measures the recursion alone; the halting head is
the first candidate technique); softmax cross-entropy over the two candidates rather than
stablemax over a vocabulary; float32 rather than bfloat16 (CPU).
"""
from __future__ import annotations

import math

import torch
import torch.nn.functional as F
from torch import nn

from latent.data.encode import N_SYMBOLS


def rms_norm(x: torch.Tensor, eps: float = 1e-5) -> torch.Tensor:
    return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + eps)


class Attention(nn.Module):
    def __init__(self, width: int, heads: int):
        super().__init__()
        self.width, self.heads = width, heads
        self.qkv = nn.Linear(width, 3 * width, bias=False)
        self.out = nn.Linear(width, width, bias=False)

    def forward(self, h: torch.Tensor, attn_mask: torch.Tensor) -> torch.Tensor:
        B, L, D = h.shape
        q, k, v = self.qkv(h).view(B, L, 3, self.heads, D // self.heads).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v, attn_mask=attn_mask)
        return self.out(a.transpose(1, 2).reshape(B, L, D))


class GraphMix(nn.Module):
    """Attention-free token mixing along the problem's own fact graph: every token adds a linear
    map of the sum of its predecessors' states (tokens whose tail is its head) and another of the
    sum of its successors' states (tokens whose head is its tail). Which tokens are joined is
    read from the symbols (``latent.data.encode.batch``); the weights are the same for every
    problem, so the core does not see any symbol's identity through the mixing."""

    def __init__(self, width: int):
        super().__init__()
        self.pred = nn.Linear(width, width, bias=False)
        self.succ = nn.Linear(width, width, bias=False)

    def forward(self, h: torch.Tensor, graph: torch.Tensor) -> torch.Tensor:
        # graph: (B, L, L), graph[b, f, g] = 1 if token g's tail is token f's head
        return self.pred(torch.bmm(graph, h)) + self.succ(torch.bmm(graph.transpose(1, 2), h))


class SwiGLU(nn.Module):
    def __init__(self, width: int, inner: int):
        super().__init__()
        self.gate_up = nn.Linear(width, 2 * inner, bias=False)
        self.down = nn.Linear(inner, width, bias=False)

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        gate, up = self.gate_up(h).chunk(2, dim=-1)
        return self.down(F.silu(gate) * up)


class Block(nn.Module):
    """Post-norm, as TRM's block: h = norm(h + mix(h)); h = norm(h + mlp(h)). The token mixer is
    the graph mixer (default) or self-attention (kept behind ``mixer="attention"``)."""

    def __init__(self, width: int, heads: int, inner: int, mixer: str = "graph"):
        super().__init__()
        self.mixer = mixer
        self.mix = GraphMix(width) if mixer == "graph" else Attention(width, heads)
        self.mlp = SwiGLU(width, inner)

    def forward(self, h, ctx):
        h = rms_norm(h + self.mix(h, ctx["graph"] if self.mixer == "graph" else ctx["attn_mask"]))
        return rms_norm(h + self.mlp(h))


class Core(nn.Module):
    """The one small network: ``layers`` blocks applied to ``state + injection``."""

    def __init__(self, width: int, heads: int, inner: int, layers: int = 2, mixer: str = "graph"):
        super().__init__()
        self.blocks = nn.ModuleList(Block(width, heads, inner, mixer) for _ in range(layers))

    def forward(self, state, injection, ctx):
        h = state + injection
        for b in self.blocks:
            h = b(h, ctx)
        return h


class Embed(nn.Module):
    """A token is head symbol + tail symbol + kind (+ emitted flag, for the explicit model)."""

    def __init__(self, width: int, flags: bool = False):
        super().__init__()
        std = 1.0 / math.sqrt(width)
        self.scale = math.sqrt(width)
        self.head = nn.Parameter(torch.randn(N_SYMBOLS, width) * std)
        self.tail = nn.Parameter(torch.randn(N_SYMBOLS, width) * std)
        self.kind = nn.Parameter(torch.randn(3, width) * std)
        self.flag = nn.Parameter(torch.randn(2, width) * std) if flags else None

    def forward(self, heads, tails, kinds, flags=None):
        e = self.head[heads] + self.tail[tails] + self.kind[kinds]
        if self.flag is not None:
            e = e + self.flag[flags.long()]
        return self.scale * e / math.sqrt(3.0)


def context(bt: dict) -> dict:
    """What the token mixer reads besides the states: the fact graph (as float) and the
    attention mask of the valid tokens."""
    return {"graph": bt["graph"].float(), "attn_mask": bt["mask"][:, None, None, :]}


class _Model(nn.Module):
    def __init__(self, width=64, heads=4, inner=128, layers=2, flags=False, mixer="graph"):
        super().__init__()
        self.width, self.heads, self.inner, self.layers = width, heads, inner, layers
        self.mixer = mixer
        self.embed = Embed(width, flags)
        self.core = Core(width, heads, inner, layers, mixer)
        self.answer = nn.Linear(width, 1)

    def reach_logits(self, h):
        """For every token, the logit that it is reached (the full solution)."""
        return self.answer(h).squeeze(-1)                            # (B, L)

    def answer_logits(self, h, cand):
        return torch.gather(self.reach_logits(h), 1, cand)           # (B, 2)


class Backbone(_Model):
    """The TRM-style backbone: one core, recursively refining a latent z and an answer y."""

    def __init__(self, width=64, heads=4, inner=128, layers=2, n=3, T=2, seed_init=1234,
                 mixer="graph"):
        super().__init__(width, heads, inner, layers, mixer=mixer)
        self.n, self.T = n, T
        g = torch.Generator().manual_seed(seed_init)
        self.register_buffer("y_init", torch.randn(width, generator=g))
        self.register_buffer("z_init", torch.randn(width, generator=g))

    def initial(self, batch_size: int, length: int):
        y = self.y_init.expand(batch_size, length, -1).contiguous()
        z = self.z_init.expand(batch_size, length, -1).contiguous()
        return y, z

    def cycle(self, x, y, z, am):
        for _ in range(self.n):
            z = self.core(z, y + x, am)
        y = self.core(y, z, am)
        return y, z

    def supervision_step(self, x, y, z, am, cand):
        """T cycles (gradients through the last one only); returns the detached states and the
        reach logits of every token (the answer is read from them at the candidates)."""
        with torch.no_grad():
            for _ in range(self.T - 1):
                y, z = self.cycle(x, y, z, am)
        y, z = self.cycle(x, y, z, am)
        return y.detach(), z.detach(), self.reach_logits(y)

    def applications_per_step(self) -> int:
        return self.T * (self.n + 1)


class OnePass(_Model):
    """The non-recurrent control: the same core and readout, applied once."""

    def __init__(self, width=64, heads=4, inner=128, layers=2, mixer="graph"):
        super().__init__(width, heads, inner, layers, mixer=mixer)

    def forward(self, x, am):
        """Reach logits of every token after one application."""
        return self.reach_logits(self.core(torch.zeros_like(x), x, am))


class Explicit(_Model):
    """The explicit-token control: at each step the same core reads the problem with the tokens
    emitted so far flagged, and either points at one more token to emit (a fact whose head is
    already reached) or stops; on stopping it answers. Each step is one application."""

    def __init__(self, width=64, heads=4, inner=128, layers=2, mixer="graph"):
        super().__init__(width, heads, inner, layers, flags=True, mixer=mixer)
        self.pointer = nn.Linear(width, 1)
        self.stop = nn.Linear(width, 1)

    def step(self, x, am, cand, start_pos, mask):
        h = self.core(torch.zeros_like(x), x, am)
        ptr = self.pointer(h).squeeze(-1).masked_fill(~mask, float("-inf"))
        stop = self.stop(h[torch.arange(h.shape[0]), start_pos])          # (B, 1)
        return torch.cat([ptr, stop], dim=1), self.answer_logits(h, cand)


def parameter_count(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())
