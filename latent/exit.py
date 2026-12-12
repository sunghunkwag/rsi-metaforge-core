"""A learned exit from the backbone's loop (Track B, the first candidate technique; L03).

The technique is Ouro's (Zhu, Wang, Hua et al., "Scaling Latent Reasoning via Looped Language Models", arXiv
2510.25741), read in its method section (``runs/l03_learned_exit/LITERATURE.md``) and written here for the TRM-style
backbone of ``model/core.py``; no code of Ouro was read or copied (none is cited in the paper's method section).

**What Ouro does.** After loop step ``t`` a gate reads the hidden state and gives an instantaneous exit probability
``lambda_t = sigmoid(w . h_t + b)``. The probability of exiting at step ``t`` is ``p_t = lambda_t S_{t-1}`` with the
survival ``S_t = prod_{j <= t} (1 - lambda_j)`` (``S_0 = 1``); the last step ``T_max`` takes the remaining mass,
``p_{T_max} = S_{T_max - 1}``. Stage I trains with the expected task loss under this distribution minus an entropy
bonus, ``sum_t p_t L_t - beta H(p)`` (equal, up to a constant, to a KL term towards the uniform prior), with ``beta``
0.1 and then 0.05; the entropy keeps the mass from collapsing onto the last step. Stage II ("focused adaptive gate
training") freezes the language model and trains the gate alone by binary cross-entropy between its predicted
probability of continuing at step ``t``, ``1 - lambda_t``, and a soft label ``w_t = sigmoid(k (I_t - gamma))`` made
from the detached improvement of the loss at that step, ``I_t = max(0, L_{t-1} - L_t)``, with ``k = 50`` and ``gamma
= 0.005``, summed over ``t = 2 .. T_max`` and divided by ``T_max``. At inference the loop exits at the first step whose
cumulative exit probability ``1 - S_t`` reaches a threshold ``q`` ("Q-exit"); the paper reports no value of ``q``.

**How it is put on the backbone, and what differs.**

* A *loop step* is one supervision step of the backbone (``T`` cycles, ``T (n + 1)`` applications of the core): that
  is where the backbone reads its answer, and where deep supervision gives each step its own loss.
* The gate reads the answer state ``y`` after the step, averaged over the problem's tokens (one decision per problem;
  Ouro's gate reads every token of a sequence), through one linear map; its weights start at zero (``lambda = 0.5``),
  so building it draws nothing from the random stream and the backbone's initial weights are those of the backbone
  alone.
* The deep supervision of the backbone is unchanged: every supervision step has its own loss (the backbone's) and its
  own optimizer step, with the states carried over detached. Ouro trains the network and the gate on one objective
  through one graph; under deep supervision the graph of step ``t`` is gone (its optimizer step is taken) before the
  losses of the later steps exist, so the expected-loss objective cannot reach the core's weights. Here the gate is
  trained after each batch's supervision steps, from the per-problem losses of those steps and the states it read
  (both detached), with its own optimizer, on the sum of Ouro's two gate objectives: Stage I's ``sum_t p_t L_t - beta
  H(p)`` (``T_max`` the number of supervision steps taken on the batch, ``beta = 0.05``) and Stage II's cross-entropy
  against the improvement labels (``k = 50``, ``gamma = 0.005``). Ouro runs Stage II after Stage I with the language
  model frozen; here the backbone is never trained by the gate, which is what freezing achieves, and the two run
  together on every batch, which costs no forward pass beyond the backbone's own. The backbone's weights therefore
  follow exactly the trajectory of the backbone without the gate (same data, same order, same updates); what the
  technique adds is when to stop.
* Inference runs supervision steps up to a cap ``k_max`` and exits at the first step ``t`` with ``1 - S_t >= q``
  (step ``k_max`` takes the remaining mass). The answer is the one read after the exit step.

``Gate`` off (``gate=None``) is the backbone as it was: ``train`` then runs ``latent.train.train_backbone``'s loop with
this vocabulary's batches.
"""
from __future__ import annotations

import math
import time

import torch
import torch.nn.functional as F
from torch import nn

from latent.data import deep as D
from latent.model import core, flops

BETA = 0.05          # Ouro's entropy coefficient after its first stage
K_SHARP = 50.0       # Ouro's Stage II label sharpness
GAMMA = 0.005        # Ouro's Stage II improvement threshold


# ---- the backbone with the larger vocabulary ------------------------------------------------------------------------
class DeepBackbone(core.Backbone):
    """``core.Backbone`` whose symbol tables have ``deep.N_SYMBOLS`` rows (the vocabulary of ``latent/data/deep.py``).
    Everything else is the backbone's; the two tables are drawn after the core, from the same random stream."""

    def __init__(self, width=64, heads=4, inner=128, layers=2, n=3, T=2, seed_init=1234, mixer="graph",
                 n_symbols=D.N_SYMBOLS):
        super().__init__(width, heads, inner, layers, n=n, T=T, seed_init=seed_init, mixer=mixer)
        std = 1.0 / math.sqrt(width)
        self.embed.head = nn.Parameter(torch.randn(n_symbols, width) * std)
        self.embed.tail = nn.Parameter(torch.randn(n_symbols, width) * std)


class DeepOnePass(core.OnePass):
    """``core.OnePass`` with the larger vocabulary (the non-recurrent control)."""

    def __init__(self, width=64, heads=4, inner=128, layers=2, mixer="graph", n_symbols=D.N_SYMBOLS):
        super().__init__(width, heads, inner, layers, mixer=mixer)
        std = 1.0 / math.sqrt(width)
        self.embed.head = nn.Parameter(torch.randn(n_symbols, width) * std)
        self.embed.tail = nn.Parameter(torch.randn(n_symbols, width) * std)


# ---- the gate and its distribution ------------------------------------------------------------------------------------
class Gate(nn.Module):
    """``lambda = sigmoid(w . mean_tokens(y) + b)``; zero-initialized (no draw from the random stream)."""

    def __init__(self, width: int):
        super().__init__()
        self.w = nn.Parameter(torch.zeros(width))
        self.b = nn.Parameter(torch.zeros(()))

    @staticmethod
    def pool(y: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        m = mask.float().unsqueeze(-1)
        return (y * m).sum(1) / m.sum(1).clamp_min(1.0)

    def forward(self, pooled: torch.Tensor) -> torch.Tensor:
        return torch.sigmoid(pooled @ self.w + self.b)

    def flops(self, batch: int, length: int, width: int) -> int:
        """Pooling and the map, per supervision step, forward; training adds a backward of twice that."""
        return batch * (length * width + 2 * width + 2)


def exit_distribution(lam: torch.Tensor) -> torch.Tensor:
    """``lam``: (B, T) instantaneous exit probabilities of steps 1..T. Returns ``p`` (B, T): ``p_t = lam_t S_{t-1}``
    for t < T and ``p_T = S_{T-1}`` (the last step takes the remaining mass)."""
    B, T = lam.shape
    surv = torch.cumprod(1.0 - lam, dim=1)                                      # S_1 .. S_T
    prev = torch.cat([torch.ones(B, 1, dtype=lam.dtype), surv[:, :-1]], dim=1)  # S_0 .. S_{T-1}
    p = lam * prev
    return torch.cat([p[:, :-1], prev[:, -1:]], dim=1)


def stage1_objective(lam: torch.Tensor, losses: torch.Tensor, beta: float = BETA) -> torch.Tensor:
    """Ouro's Stage I objective for a batch: mean over problems of ``sum_t p_t L_t - beta H(p)``."""
    p = exit_distribution(lam)
    ent = -(p * torch.log(p.clamp_min(1e-12))).sum(1)
    return ((p * losses).sum(1) - beta * ent).mean()


def stage2_objective(lam: torch.Tensor, losses: torch.Tensor, k: float = K_SHARP, gamma: float = GAMMA) -> torch.Tensor:
    """Ouro's Stage II objective for a batch: binary cross-entropy between the predicted probability of continuing at
    step t, ``1 - lam_t``, and ``sigmoid(k (max(0, L_{t-1} - L_t) - gamma))``, over t = 2..T, summed and divided by T
    (``losses`` detached)."""
    T = lam.shape[1]
    total = lam.new_zeros(())
    for t in range(1, T):
        imp = (losses[:, t - 1] - losses[:, t]).clamp_min(0.0)
        w = torch.sigmoid(k * (imp - gamma))
        total = total + F.binary_cross_entropy((1.0 - lam[:, t]).clamp(1e-6, 1 - 1e-6), w)
    return total / T


def q_exit(lam: list, q: float, k_max: int) -> int:
    """The exit step (1-based) of one problem: the first t < k_max with ``1 - S_t >= q``, else ``k_max``."""
    s = 1.0
    for t in range(1, k_max):
        s *= 1.0 - lam[t - 1]
        if 1.0 - s >= q:
            return t
    return k_max


def per_problem_loss(rl: torch.Tensor, bt: dict) -> torch.Tensor:
    """The backbone's loss (``latent.train.solution_loss``) for each problem: binary cross-entropy of the reach logits
    averaged over the problem's tokens, plus the cross-entropy of its answer."""
    m = bt["mask"].float()
    bce = F.binary_cross_entropy_with_logits(rl, bt["reach"], reduction="none")
    bce = (bce * m).sum(1) / m.sum(1)
    ans = torch.gather(rl, 1, bt["cand"])
    return bce + F.cross_entropy(ans, bt["label"], reduction="none")


# ---- training -------------------------------------------------------------------------------------------------------
def tensors(b: dict) -> dict:
    return {k: torch.from_numpy(v) for k, v in b.items()}


def _cfg(model):
    return dict(width=model.width, inner=model.inner, heads=model.heads, layers=model.layers, mixer=model.mixer)


def _optimizer(params, lr):
    return torch.optim.AdamW(params, lr=lr, betas=(0.9, 0.95), weight_decay=0.01)


def _lr(step_flops, budget, base, warm=0.05):
    return base * min(1.0, step_flops / max(1.0, warm * budget))


def solution_loss(reach_logits, bt):
    """``latent.train.solution_loss`` (the same computation)."""
    m = bt["mask"]
    bce = F.binary_cross_entropy_with_logits(reach_logits[m], bt["reach"][m])
    ans = torch.gather(reach_logits, 1, bt["cand"])
    return bce + F.cross_entropy(ans, bt["label"]), ans


def train(model: DeepBackbone, stream, budget: float, n_sup: int, gate: Gate | None = None, beta: float = BETA,
          batch_size: int = 64, lr: float = 1e-3, log_every: int = 50) -> dict:
    """The backbone's training (``latent.train.train_backbone``, line for line, with this vocabulary's batches); with
    a ``gate``, after each batch's supervision steps the gate takes one step on Ouro's two gate objectives (Stage I and
    Stage II, summed). The budget counts the backbone's operations; the gate's are counted beside them
    (``gate_flops``)."""
    opt = _optimizer(list(model.parameters()), lr)
    gopt = _optimizer(list(gate.parameters()), lr) if gate is not None else None
    used, gate_used, steps, log, glog = 0.0, 0.0, 0, [], []
    cpu0, wall0 = time.process_time(), time.perf_counter()
    while used < budget:
        encs = stream.batch(batch_size)
        bt = tensors(D.batch(encs))
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
        am = core.context(bt)
        y, z = model.initial(x.shape[0], x.shape[1])
        L = bt["heads"].shape[1]
        per = flops.backbone_training_step(L, n=model.n, T=model.T, **_cfg(model)) * len(encs)
        pooled, losses = [], []
        for s in range(n_sup):
            if used >= budget:
                break
            for g in opt.param_groups:
                g["lr"] = _lr(used, budget, lr)
            y, z, rl = model.supervision_step(x, y, z, am, bt["cand"])
            loss, logits = solution_loss(rl, bt)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            used += per
            steps += 1
            x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
            if gate is not None:
                with torch.no_grad():
                    pooled.append(Gate.pool(y, bt["mask"]))
                    losses.append(per_problem_loss(rl.detach(), bt))
            if steps % log_every == 0:
                acc = (logits.argmax(1) == bt["label"]).float().mean().item()
                log.append({"step": steps, "flops": used, "loss": round(loss.item(), 5), "acc": round(acc, 4),
                            "sup": s})
        if gate is not None and len(pooled) >= 2:
            for g in gopt.param_groups:
                g["lr"] = _lr(used, budget, lr)
            P = torch.stack(pooled, 1)                                           # (B, T', width)
            Lm = torch.stack(losses, 1)                                          # (B, T')
            lam = gate(P)
            s1, s2 = stage1_objective(lam, Lm, beta), stage2_objective(lam, Lm)
            obj = s1 + s2
            gopt.zero_grad(set_to_none=True)
            obj.backward()
            gopt.step()
            gate_used += 3 * gate.flops(len(encs), L, model.width) * len(pooled)
            if steps % (log_every * n_sup) < n_sup:
                p = exit_distribution(lam.detach()).mean(0)
                glog.append({"step": steps, "objective": round(obj.item(), 5), "stage1": round(s1.item(), 5),
                             "stage2": round(s2.item(), 5),
                             "mean_p": [round(v, 4) for v in p.tolist()],
                             "lambda_sd": round(lam.detach().std(0).mean().item(), 5)})
    return {"flops": used, "gate_flops": gate_used, "optimizer_steps": steps, "problems": stream.count,
            "cpu_s": time.process_time() - cpu0, "wall_s": time.perf_counter() - wall0, "log": log,
            "gate_log": glog}


def train_onepass(model: DeepOnePass, stream, budget: float, batch_size: int = 64, lr: float = 1e-3,
                  log_every: int = 200) -> dict:
    """``latent.train.train_onepass`` with this vocabulary's batches."""
    opt = _optimizer(list(model.parameters()), lr)
    used, steps, log = 0.0, 0, []
    cpu0, wall0 = time.process_time(), time.perf_counter()
    while used < budget:
        for g in opt.param_groups:
            g["lr"] = _lr(used, budget, lr)
        encs = stream.batch(batch_size)
        bt = tensors(D.batch(encs))
        L = bt["heads"].shape[1]
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
        loss, logits = solution_loss(model(x, core.context(bt)), bt)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        used += flops.onepass_training(L, **_cfg(model)) * len(encs)
        steps += 1
        if steps % log_every == 0:
            acc = (logits.argmax(1) == bt["label"]).float().mean().item()
            log.append({"step": steps, "flops": used, "loss": round(loss.item(), 5), "acc": round(acc, 4)})
    return {"flops": used, "optimizer_steps": steps, "problems": stream.count,
            "cpu_s": time.process_time() - cpu0, "wall_s": time.perf_counter() - wall0, "log": log}


# ---- evaluation ------------------------------------------------------------------------------------------------------
@torch.no_grad()
def eval_steps(model: DeepBackbone, encs: list, k_max: int, gate: Gate | None = None, batch_size: int = 100) -> dict:
    """The answer after each of ``k_max`` supervision steps (``pred[k]``: after k + 1 steps), the gate's ``lambda``
    after each step (``lam[i][k]``, problem ``i``), and the operations of one supervision step per problem."""
    preds = [[] for _ in range(k_max)]
    lam = []
    step_flops = []
    cpu0 = time.process_time()
    for i in range(0, len(encs), batch_size):
        chunk = encs[i:i + batch_size]
        bt = tensors(D.batch(chunk))
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
        am = core.context(bt)
        y, z = model.initial(x.shape[0], x.shape[1])
        rows = [[] for _ in chunk]
        for k in range(k_max):
            y, z, rl = model.supervision_step(x, y, z, am, bt["cand"])
            preds[k] += torch.gather(rl, 1, bt["cand"]).argmax(1).tolist()
            if gate is not None:
                for j, v in enumerate(gate(Gate.pool(y, bt["mask"])).tolist()):
                    rows[j].append(v)
        lam += rows
        for e in chunk:
            step_flops.append(flops.backbone_inference(e["n_tokens"], n=model.n, T=model.T, n_sup=1, **_cfg(model)))
    return {"pred": preds, "lam": lam if gate is not None else None, "step_flops": step_flops,
            "cpu_s": time.process_time() - cpu0}


@torch.no_grad()
def run_adaptive(model: DeepBackbone, gate: Gate, encs: list, q: float, k_max: int, batch_size: int = 100) -> dict:
    """Inference as it would be deployed: every problem leaves the batch at its exit step (Q-exit at ``q``), so only
    the steps it takes are computed. Returns the answers, the steps taken and the CPU."""
    preds, used = [None] * len(encs), [None] * len(encs)
    cpu0 = time.process_time()
    for i in range(0, len(encs), batch_size):
        chunk = encs[i:i + batch_size]
        bt = tensors(D.batch(chunk))
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
        am = core.context(bt)
        y, z = model.initial(x.shape[0], x.shape[1])
        idx = torch.arange(len(chunk))
        surv = torch.ones(len(chunk))
        cand, mask = bt["cand"], bt["mask"]
        for k in range(1, k_max + 1):
            y, z, rl = model.supervision_step(x, y, z, am, cand)
            ans = torch.gather(rl, 1, cand).argmax(1)
            if k < k_max:
                surv = surv * (1.0 - gate(Gate.pool(y, mask)))
                done = (1.0 - surv) >= q
            else:
                done = torch.ones(len(idx), dtype=torch.bool)
            for j in done.nonzero().squeeze(1).tolist():
                preds[i + int(idx[j])] = int(ans[j])
                used[i + int(idx[j])] = k
            keep = (~done).nonzero().squeeze(1)
            if len(keep) == 0:
                break
            idx, surv, cand, mask = idx[keep], surv[keep], cand[keep], mask[keep]
            x, y, z = x[keep], y[keep], z[keep]
            am = {"graph": am["graph"][keep], "attn_mask": am["attn_mask"][keep]}
    return {"pred": preds, "steps": used, "cpu_s": time.process_time() - cpu0}


@torch.no_grad()
def eval_onepass(model: DeepOnePass, encs: list, batch_size: int = 200) -> dict:
    preds = []
    cpu0 = time.process_time()
    for i in range(0, len(encs), batch_size):
        chunk = encs[i:i + batch_size]
        bt = tensors(D.batch(chunk))
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
        rl = model(x, core.context(bt))
        preds += torch.gather(rl, 1, bt["cand"]).argmax(1).tolist()
    return {"pred": preds, "cpu_s": time.process_time() - cpu0}


def params_sha(model: nn.Module) -> str:
    import hashlib
    h = hashlib.sha256()
    for name, p in sorted(model.state_dict().items()):
        h.update(name.encode())
        h.update(p.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
