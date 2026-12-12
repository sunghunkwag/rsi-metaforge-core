"""Analytic floating-point operation counts (a multiply-add counts as 2).

One *application* of the core on ``L`` tokens is counted from its matrix products and the
elementwise work of attention, SwiGLU and the norms; embedding lookups and the readouts (a few
hundred operations per token) are left out and are the same for every arm. A backward pass is
counted as twice its forward pass.
"""
from __future__ import annotations


def per_token_layer(L: int, width: int, inner: int, heads: int, mixer: str = "graph") -> int:
    d, i = width, inner
    if mixer == "graph":
        # two dense (L x L)(L x d) products (the graph and its transpose; counted dense, as run)
        # and two d x d maps, plus their sum
        mix = 2 * (2 * L * d) + 2 * (2 * d * d) + d
    else:
        qkv = 2 * d * 3 * d
        scores = 2 * L * d                  # all heads together
        softmax = 5 * L * heads
        av = 2 * L * d
        out = 2 * d * d
        mix = qkv + scores + softmax + av + out
    mlp = 2 * d * 2 * i + 4 * i + 2 * i * d
    norms_residuals = 2 * (4 * d + d)
    return mix + mlp + norms_residuals


def application(L: int, width: int, inner: int, heads: int, layers: int,
                mixer: str = "graph") -> int:
    """One forward application of the core on L tokens (one problem)."""
    return layers * L * per_token_layer(L, width, inner, heads, mixer) + L * width   # + injection


def backbone_training_step(L, width, inner, heads, layers, n, T, mixer="graph") -> int:
    """One supervision step of the backbone for one problem: T(n+1) forward applications, and a
    backward pass through the last cycle's n+1 applications (counted as twice forward)."""
    a = application(L, width, inner, heads, layers, mixer)
    return T * (n + 1) * a + 2 * (n + 1) * a


def backbone_inference(L, width, inner, heads, layers, n, T, n_sup, mixer="graph") -> int:
    return n_sup * T * (n + 1) * application(L, width, inner, heads, layers, mixer)


def onepass_training(L, width, inner, heads, layers, mixer="graph") -> int:
    return 3 * application(L, width, inner, heads, layers, mixer)


def onepass_inference(L, width, inner, heads, layers, mixer="graph") -> int:
    return application(L, width, inner, heads, layers, mixer)
