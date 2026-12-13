"""The learned exit, fix 2 (L05): Stage II's label of the next step made sharper.

L04 (``runs/l04_exit_gate_training/``, ``exit_deep.py``) trained the gate after the backbone, with the backbone frozen,
on problems of depths 3 to 12 and graphs of 30 to 66 nodes, with Stage II labelled by whether the *next* supervision
step lowers the problem's loss: ``w_t = sigmoid(k (max(0, L_t - L_{t+1}) - gamma))``, Ouro's form with Ouro's ``k = 50``
and ``gamma = 0.005``. That label is soft at zero improvement: ``w = sigmoid(-k gamma) = sigmoid(-0.25) = 0.438``, so the
decision after a step that the next one does not improve is trained towards an exit probability of ``1 - 0.438 =
0.562``, not 1. Q-exit at ``q = 0.5`` lets a problem leave after its first step only if ``lambda_1 >= 0.5``. L04's
records show what that does: on the panel the gate's ``lambda_1`` stayed at 0.07 to 0.20 on average for the 1,519 to
1,647 problems that the backbone answers, and keeps answering, after one step, so they left after 2.4 to 2.9 steps,
and about 80% of the steps the exit spent above an oracle came from them (``runs/l05_exit_sharp_label/PROTOCOL.md``).

This module changes one thing, the sharpness of that label: ``k = K_FIX = 300`` instead of 50, with Ouro's ``gamma``
unchanged, so that a step the next one does not improve is labelled ``sigmoid(-1.5) = 0.18`` (exit target 0.82)
instead of 0.44 (exit target 0.56), while a step the next one improves by 0.02 or more is still labelled to continue
(``sigmoid(300 * 0.015) = 0.99``). ``stage2_hard`` (the limit ``k -> infinity``) is kept for the record of the
development pilots, which found that it exits too early on problems deeper than its training problems
(``runs/l05_exit_sharp_label/PROTOCOL.md``). Everything else is ``exit_deep.py``'s: the problems (``GateStream``), the
frozen backbone's passes (``gate_pass``), Stage I with ``beta = 0.05``, the summing of the two objectives, the
optimizer, the number of updates, the batches and their generator; the gate's form and input and Q-exit are
``exit.py``'s.
"""
from __future__ import annotations

import time

import torch
import torch.nn.functional as F

from latent import exit as X
from latent import exit_deep as XD

K_FIX = 300.0        # Stage II's label sharpness in this fix (Ouro's: 50)


def stage2_hard(lam: torch.Tensor, losses: torch.Tensor, gamma: float = X.GAMMA) -> torch.Tensor:
    """Stage II with a hard label of the next step: binary cross-entropy between the predicted probability of
    continuing after step t, ``1 - lam_t``, and ``1[L_t - L_{t+1} > gamma]``, over t = 1..T-1 (the last step takes the
    remaining mass and decides nothing), summed and divided by T, as ``exit_deep.stage2_next``."""
    T = lam.shape[1]
    total = lam.new_zeros(())
    for t in range(0, T - 1):
        w = ((losses[:, t] - losses[:, t + 1]) > gamma).to(lam.dtype)
        total = total + F.binary_cross_entropy((1.0 - lam[:, t]).clamp(1e-6, 1 - 1e-6), w)
    return total / T


def gate_phase(model, gate, stream: XD.GateStream, n_problems: int = XD.GATE_PROBLEMS, steps: int = XD.GATE_STEPS,
               updates: int = XD.GATE_UPDATES, lr: float = XD.GATE_LR, batch: int = XD.GATE_BATCH,
               beta: float = X.BETA, label: str = "sharp", k: float = K_FIX, chunk: int = 64, seed: int = 0,
               log_every: int = 500) -> dict:
    """``exit_deep.gate_phase`` with Stage II's label of the next step at sharpness ``k`` (``label="sharp"``, this fix;
    ``k = 50`` is L04's label exactly) or hard (``label="hard"``, development only); every other line is the same."""
    if label not in ("sharp", "hard"):
        raise ValueError(label)
    cpu0, wall0 = time.process_time(), time.perf_counter()
    model.eval()
    Ps, Ls, ops = [], [], 0.0
    for i in range(0, n_problems, chunk):
        P, Lm, o = XD.gate_pass(model, stream.batch(min(chunk, n_problems - i)), steps)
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
        s2 = stage2_hard(lam, Lm[idx]) if label == "hard" else XD.stage2_next(lam, Lm[idx], k=k)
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
    with torch.no_grad():
        la = gate(P)
    cont = imp > X.GAMMA
    sep = []
    for t in range(steps - 1):
        a, b = la[cont[:, t], t], la[~cont[:, t], t]
        sep.append({"step": t + 1, "continue_labelled": int(cont[:, t].sum()),
                    "lambda_mean_continue": round(a.mean().item(), 4) if len(a) else None,
                    "lambda_mean_exit": round(b.mean().item(), 4) if len(b) else None})
    return {"problems": n_problems, "drawn": dict(sorted(stream.drawn.items())), "steps": steps, "updates": updates,
            "label": label, "k": k if label == "sharp" else None,
            "lr": lr, "batch": batch, "pass_flops": ops, "map_flops": gate_ops, "flops": ops + gate_ops,
            "data_cpu_s": data_cpu, "cpu_s": time.process_time() - cpu0, "wall_s": time.perf_counter() - wall0,
            "loss_by_step": [round(v, 5) for v in Lm.mean(0).tolist()],
            "fraction_improving_next": [round(v, 4) for v in (imp > X.GAMMA).float().mean(0).tolist()],
            "lambda_by_label": sep,
            "log": log}
