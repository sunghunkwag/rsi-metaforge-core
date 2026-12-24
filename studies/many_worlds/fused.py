"""The law of learning in one sweep through memory, for processors: `law.c`, compiled where it runs. Where there is no compiler, or the mind lives on a graphics card, `Mind.law` does the same with torch."""
from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
P, L = ctypes.c_void_p, ctypes.c_long
_code = None


def code():
    """The compiled kernel, or None."""
    global _code
    if _code is None:
        _code = False
        try:
            text = open(os.path.join(HERE, "law.c"), "rb").read()
            cpu = [x for x in open("/proc/cpuinfo").read().splitlines() if x.startswith(("model name", "flags"))][:2]
            name = os.path.join(HERE, "_build", f"law_{hashlib.sha256(text + repr(cpu).encode()).hexdigest()[:16]}.so")
            if not os.path.exists(name):
                os.makedirs(os.path.dirname(name), exist_ok=True)
                part = f"{name}.{os.getpid()}"
                subprocess.run(["gcc", "-O3", "-march=native", "-mprefer-vector-width=512", "-ffp-contract=fast", "-shared", "-fPIC", "-o", part, os.path.join(HERE, "law.c")], check=True, capture_output=True)
                os.replace(part, name)
            lib = ctypes.CDLL(name)
            lib.forward.argtypes, lib.backward.argtypes = [P] * 8 + [L] * 5, [P] * 12 + [L] * 5
            _code = lib
        except (OSError, subprocess.CalledProcessError):
            pass
    return _code or None


class Law(torch.autograd.Function):
    @staticmethod
    def forward(ctx, z, x, c, lz, lx, lo, lb):
        k, n, i, j = z.shape
        own = [t.detach().contiguous() for t in (z, x, c, lz, lx, lo, lb)]
        out = torch.empty_like(own[0])
        code().forward(*(t.data_ptr() for t in own), out.data_ptr(), n, i, j, 0, n)
        ctx.own = own
        return out

    @staticmethod
    def backward(ctx, g):
        z, x, c, lz, lx, lo, lb = own = ctx.own
        k, n, i, j = z.shape
        g, gz, gx, gc, w = g.contiguous(), torch.empty_like(z), torch.zeros_like(x), torch.empty_like(c), torch.empty(lz.numel() + lx.numel() + lo.numel() + lb.numel())
        code().backward(*(t.data_ptr() for t in own), *(t.data_ptr() for t in (g, gz, gx, gc, w)), n, i, j, 0, n)
        a, b, d, e = w.split([lz.numel(), lx.numel(), lo.numel(), lb.numel()])
        return gz, gx, gc, a.view_as(lz), b, d.view_as(lo), e
