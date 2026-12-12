"""The learned exit, fix 1 (L04): the gate is trained on problems some of which need more than one supervision step.

L03 (``runs/l03_learned_exit/``) put Ouro's exit (``exit.py``) on the backbone and trained its gate, after every
training batch, on the states and per-problem losses of that batch (depths 3 to 6 on 30-node graphs). Once trained,
the backbone answers every such problem in its first supervision step, so the losses hardly change from step to step,
the gate's objectives are nearly the same for every problem, and the gate ended near 0.5 everywhere: it never ran more
than two supervision steps, where the panel's deepest problems need four or five.

This module changes how the gate is trained, and nothing else (the backbone, its training, the gate's form and input,
Ouro's Stage I objective, Q-exit and its threshold are ``exit.py``'s):

* **The gate's problems** (``GateStream``): depths 3 to 12 drawn uniformly on graphs of 30, 42, 54 or 66 nodes drawn
  uniformly (facts = nodes + 6, the slack of ``generator.py``), built by ``deep.generate`` and encoded with its
  vocabulary under a fresh permutation per problem, from a stream of their own. One supervision step carries the answer
  seven to nine levels (L03's records), so problems of depths 10 to 12 need a second step and the shallower ones do
  not; the sizes vary so that the gate does not learn the step it needs from the size of the graph. Every depth is at
  most 12 and every graph smaller than the panel's 78 nodes.
* **When and how long** (Ouro's Stage II setting): after the backbone's training, with the backbone frozen, the gate
  reads ``n_problems`` such problems run through the backbone for ``steps`` supervision steps (no gradients), and is
  trained on their pooled answer states and per-problem losses for ``updates`` steps of AdamW (``lr``, batches of
  ``batch`` drawn with a fixed generator). In L03 the gate took one step of the backbone's learning rate per training
  batch (123 steps in all), which in development did not separate problems even on these problems (``PROTOCOL.md``).
* **The label of Stage II** (``stage2_next``): whether the *next* supervision step lowers the problem's loss,
  ``sigmoid(k (max(0, L_t - L_{t+1}) - gamma))`` for the decision to continue after step ``t``, with Ouro's ``k`` and
  ``gamma``. Ouro's own label is whether the step just taken lowered it (``exit.stage2_objective``), which keeps the
  gate going for one step after the answer is found.

The backbone's weights are those of the backbone trained alone (it is trained by ``exit.train`` with ``gate=None``
before the gate exists); the gate's passes and updates are counted as its operations and its CPU.
"""
from __future__ import annotations

import random
import time

import numpy as np
import torch
import torch.nn.functional as F

from latent import exit as X
from latent.data import deep as D
from latent.model import core, flops

GATE_DEPTHS = tuple(range(3, 13))
GATE_SIZES = (30, 42, 54, 66)           # nodes; facts = nodes + 6
GATE_PROBLEMS = 1024
GATE_STEPS = 4                          # supervision steps per gate problem (the backbone's N_sup in training)
GATE_UPDATES = 3000
GATE_LR = 1e-2
GATE_BATCH = 64


class GateStream:
    """The gate's problems: depth and size drawn uniformly from ``depths`` and ``sizes``, built by ``deep.generate``,
    encoded under a fresh permutation of all the vocabulary's ids per problem (as ``deep.Stream`` encodes training
    problems)."""

    def __init__(self, seed: int, depths=GATE_DEPTHS, sizes=GATE_SIZES):
        self.rng = random.Random(seed)
        self.np = np.random.default_rng(seed)
        self.depths, self.sizes = tuple(depths), tuple(sizes)
        self.count = 0
        self.drawn = {}

    def next(self) -> dict:
        d = self.depths[self.rng.randrange(len(self.depths))]
        n = self.sizes[self.rng.randrange(len(self.sizes))]
        p = D.generate(d, self.rng, n, n + 6)
        perm = self.np.permutation(len(D.VOCAB))
        self.count += 1
        key = f"{d}/{n}"
        self.drawn[key] = self.drawn.get(key, 0) + 1
        return D.encode(p, perm)

    def batch(self, size: int) -> list:
        return [self.next() for _ in range(size)]


def stage2_next(lam: torch.Tensor, losses: torch.Tensor, k: float = X.K_SHARP, gamma: float = X.GAMMA) -> torch.Tensor:
    """Stage II with the label of the next step: binary cross-entropy between the predicted probability of continuing
    after step t, ``1 - lam_t``, and ``sigmoid(k (max(0, L_t - L_{t+1}) - gamma))``, over t = 1..T-1 (the last step
    takes the remaining mass and decides nothing), summed and divided by T, as Ouro's."""
    T = lam.shape[1]
    total = lam.new_zeros(())
    for t in range(0, T - 1):
        imp = (losses[:, t] - losses[:, t + 1]).clamp_min(0.0)
        w = torch.sigmoid(k * (imp - gamma))
        total = total + F.binary_cross_entropy((1.0 - lam[:, t]).clamp(1e-6, 1 - 1e-6), w)
    return total / T


@torch.no_grad()
def gate_pass(model, encs: list, steps: int) -> tuple:
    """Problems run through the backbone for ``steps`` supervision steps without gradients: the pooled answer state and
    the per-problem loss after every step, and the operations spent."""
    bt = X.tensors(D.batch(encs))
    x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
    am = core.context(bt)
    y, z = model.initial(x.shape[0], x.shape[1])
    pooled, losses = [], []
    for _ in range(steps):
        y, z, rl = model.supervision_step(x, y, z, am, bt["cand"])
        pooled.append(X.Gate.pool(y, bt["mask"]))
        losses.append(X.per_problem_loss(rl, bt))
    L = bt["heads"].shape[1]
    ops = flops.backbone_inference(L, n=model.n, T=model.T, n_sup=steps, **X._cfg(model)) * len(encs)
    return torch.stack(pooled, 1), torch.stack(losses, 1), ops


def gate_phase(model, gate, stream: GateStream, n_problems: int = GATE_PROBLEMS, steps: int = GATE_STEPS,
               updates: int = GATE_UPDATES, lr: float = GATE_LR, batch: int = GATE_BATCH, beta: float = X.BETA,
               label: str = "next", chunk: int = 64, seed: int = 0, log_every: int = 500) -> dict:
    """Train ``gate`` on ``n_problems`` problems of ``stream`` run through the frozen ``model``: Stage I
    (``exit.stage1_objective``) plus Stage II with the next step's label (``stage2_next``; ``label="ouro"``: Ouro's
    label of the step taken, ``exit.stage2_objective``), summed as in L03."""
    if label not in ("next", "ouro"):
        raise ValueError(label)
    cpu0, wall0 = time.process_time(), time.perf_counter()
    model.eval()
    Ps, Ls, ops = [], [], 0.0
    for i in range(0, n_problems, chunk):
        P, Lm, o = gate_pass(model, stream.batch(min(chunk, n_problems - i)), steps)
        Ps.append(P)
        Ls.append(Lm)
        ops += o
    P, Lm = torch.cat(Ps), torch.cat(Ls)
    data_cpu = time.process_time() - cpu0
    opt = X._optimizer(list(gate.parameters()), lr)
    g = torch.Generator().manual_seed(seed)
    log, gate_ops = [], 0.0
    width = P.shape[2]
    for u in range(1, updates + 1):
        idx = torch.randint(0, P.shape[0], (batch,), generator=g)
        lam = gate(P[idx])
        s1 = X.stage1_objective(lam, Lm[idx], beta)
        s2 = stage2_next(lam, Lm[idx]) if label == "next" else X.stage2_objective(lam, Lm[idx])
        obj = s1 + s2
        opt.zero_grad(set_to_none=True)
        obj.backward()
        opt.step()
        gate_ops += 3 * batch * steps * (2 * width + 2)
        if u % log_every == 0 or u == updates:
            with torch.no_grad():
                la = gate(P)
            log.append({"update": u, "objective": round(obj.item(), 5), "stage1": round(s1.item(), 5),
                        "stage2": round(s2.item(), 5),
                        "lambda_mean": [round(v, 4) for v in la.mean(0).tolist()],
                        "lambda_sd": [round(v, 4) for v in la.std(0).tolist()]})
    imp = (Lm[:, :-1] - Lm[:, 1:]).clamp_min(0.0)
    return {"problems": n_problems, "drawn": dict(sorted(stream.drawn.items())), "steps": steps, "updates": updates,
            "label": label,
            "lr": lr, "batch": batch, "pass_flops": ops, "map_flops": gate_ops, "flops": ops + gate_ops,
            "data_cpu_s": data_cpu, "cpu_s": time.process_time() - cpu0, "wall_s": time.perf_counter() - wall0,
            "loss_by_step": [round(v, 5) for v in Lm.mean(0).tolist()],
            "fraction_improving_next": [round(v, 4) for v in (imp > X.GAMMA).float().mean(0).tolist()],
            "log": log}
