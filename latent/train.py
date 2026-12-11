"""Training and evaluation of the three arms under one budget of training operations.

Every arm draws its training problems from the same seeded stream (depths 3 to 6 of the
generator, the depths of ProsQA's own splits), with a fresh permutation of the symbol ids per
problem, and trains until its counted training operations (``model/flops.py``) reach the
budget: the step that crosses it is the last. CPU-seconds (``time.process_time``) and wall time
are measured around training and around evaluation. One thread; deterministic algorithms.
"""
from __future__ import annotations

import math
import random
import time

import numpy as np
import torch
import torch.nn.functional as F

from latent.data import encode as E
from latent.data import generator as G
from latent.model import core, flops

TRAIN_DEPTHS = (3, 4, 5, 6)


def setup_torch(seed: int) -> None:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(seed)


class Stream:
    """Training problems: generator depths 3..6 in turn-free random order, a symbol permutation
    per problem. Deterministic given the seed; every arm with the same seed sees the same
    problems in the same order (an arm that consumes fewer stops earlier in the stream)."""

    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.np = np.random.default_rng(seed)
        self.count = 0

    def next(self) -> dict:
        d = TRAIN_DEPTHS[self.rng.randrange(len(TRAIN_DEPTHS))]
        p = G.generate(d, self.rng)
        perm = self.np.permutation(len(E.VOCAB))
        perm = np.concatenate([perm, [E.START, E.QUERY]])
        self.count += 1
        return E.encode(p, perm)

    def batch(self, size: int) -> list:
        return [self.next() for _ in range(size)]


def tensors(b: dict) -> dict:
    return {k: torch.from_numpy(v) for k, v in b.items()}


def _optimizer(model, lr):
    return torch.optim.AdamW(model.parameters(), lr=lr, betas=(0.9, 0.95), weight_decay=0.01)


def _lr(step_flops, budget, base, warm=0.05):
    return base * min(1.0, step_flops / max(1.0, warm * budget))


def solution_loss(reach_logits, bt):
    """The loss of the backbone and the non-recurrent control: binary cross-entropy of every
    token's reach logit against the full solution, plus cross-entropy of the answer (the two
    candidate tokens' logits)."""
    m = bt["mask"]
    bce = F.binary_cross_entropy_with_logits(reach_logits[m], bt["reach"][m])
    ans = torch.gather(reach_logits, 1, bt["cand"])
    return bce + F.cross_entropy(ans, bt["label"]), ans


def _cfg(model):
    return dict(width=model.width, inner=model.inner, heads=model.heads, layers=model.layers,
                mixer=model.mixer)


def train_backbone(model: core.Backbone, stream: Stream, budget: float, n_sup: int,
                   batch_size: int = 64, lr: float = 1e-3, log_every: int = 50) -> dict:
    opt = _optimizer(model, lr)
    used, steps, log = 0.0, 0, []
    cpu0, wall0 = time.process_time(), time.perf_counter()
    while used < budget:
        encs = stream.batch(batch_size)
        bt = tensors(E.batch(encs))
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
        am = core.context(bt)
        y, z = model.initial(x.shape[0], x.shape[1])
        L = bt["heads"].shape[1]
        per = flops.backbone_training_step(L, n=model.n, T=model.T, **_cfg(model)) * len(encs)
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
            # the embedding x is recomputed from the updated parameters at the next batch only
            x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
            if steps % log_every == 0:
                acc = (logits.argmax(1) == bt["label"]).float().mean().item()
                log.append({"step": steps, "flops": used, "loss": round(loss.item(), 5),
                            "acc": round(acc, 4), "sup": s})
    return {"flops": used, "optimizer_steps": steps, "problems": stream.count,
            "cpu_s": time.process_time() - cpu0, "wall_s": time.perf_counter() - wall0, "log": log}


def train_onepass(model: core.OnePass, stream: Stream, budget: float, batch_size: int = 64,
                  lr: float = 1e-3, log_every: int = 200) -> dict:
    opt = _optimizer(model, lr)
    used, steps, log = 0.0, 0, []
    cpu0, wall0 = time.process_time(), time.perf_counter()
    while used < budget:
        for g in opt.param_groups:
            g["lr"] = _lr(used, budget, lr)
        encs = stream.batch(batch_size)
        bt = tensors(E.batch(encs))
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
            log.append({"step": steps, "flops": used, "loss": round(loss.item(), 5),
                        "acc": round(acc, 4)})
    return {"flops": used, "optimizer_steps": steps, "problems": stream.count,
            "cpu_s": time.process_time() - cpu0, "wall_s": time.perf_counter() - wall0, "log": log}


def _explicit_states(encs: list, rng: np.random.Generator, p_complete: float = 0.25):
    """One training state per problem: a prefix of a random emission order."""
    B = len(encs)
    L = max(e["n_tokens"] for e in encs)
    flags = np.zeros((B, L), dtype=bool)
    valid = np.zeros((B, L + 1), dtype=bool)          # last column: STOP
    complete = np.zeros(B, dtype=bool)
    start = np.zeros(B, dtype=np.int64)
    for i, e in enumerate(encs):
        order = E.emission_order(e, rng)
        M = len(order) - 1
        m = M if rng.random() < p_complete else int(rng.integers(M + 1))
        mask = np.zeros(e["n_tokens"], dtype=bool)
        mask[order[:1 + m]] = True
        flags[i, :e["n_tokens"]] = mask
        v = E.valid_next(e, mask)
        if v.any():
            valid[i, :e["n_tokens"]] = v
        else:
            valid[i, L] = True
            complete[i] = True
        start[i] = e["n_tokens"] - 3
    return flags, valid, complete, start


def train_explicit(model: core.Explicit, stream: Stream, budget: float, batch_size: int = 64,
                   lr: float = 1e-3, log_every: int = 200, seed: int = 0) -> dict:
    opt = _optimizer(model, lr)
    rng = np.random.default_rng(seed + 7919)
    used, steps, log = 0.0, 0, []
    cpu0, wall0 = time.process_time(), time.perf_counter()
    while used < budget:
        for g in opt.param_groups:
            g["lr"] = _lr(used, budget, lr)
        encs = stream.batch(batch_size)
        bt = tensors(E.batch(encs))
        L = bt["heads"].shape[1]
        flags, valid, complete, start = _explicit_states(encs, rng)
        flags_t, valid_t = torch.from_numpy(flags), torch.from_numpy(valid)
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"], flags_t)
        allowed = bt["mask"] & ~flags_t
        logits, ans = model.step(x, core.context(bt), bt["cand"],
                                 torch.from_numpy(start), allowed)
        allowed_all = torch.cat([allowed, torch.ones(len(encs), 1, dtype=torch.bool)], 1)
        logz = torch.logsumexp(logits.masked_fill(~allowed_all, float("-inf")), 1)
        logv = torch.logsumexp(logits.masked_fill(~valid_t, float("-inf")), 1)
        loss = (logz - logv).mean()
        comp = torch.from_numpy(complete)
        if comp.any():
            loss = loss + F.cross_entropy(ans[comp], bt["label"][comp]) * comp.float().mean()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        used += flops.onepass_training(L, **_cfg(model)) * len(encs)
        steps += 1
        if steps % log_every == 0:
            log.append({"step": steps, "flops": used, "loss": round(loss.item(), 5)})
    return {"flops": used, "optimizer_steps": steps, "problems": stream.count,
            "cpu_s": time.process_time() - cpu0, "wall_s": time.perf_counter() - wall0, "log": log}


# ----------------------------------------------------------------------------- evaluation

@torch.no_grad()
def eval_backbone(model: core.Backbone, encs: list, n_sup: int, batch_size: int = 100) -> dict:
    """Answers after each of the ``n_sup`` supervision steps (``pred[k]``: after k + 1 steps,
    that is (k + 1) T (n + 1) applications); ``flops[k]`` the inference operations they cost."""
    preds = [[] for _ in range(n_sup)]
    inf_flops = [0.0] * n_sup
    cpu0 = time.process_time()
    for i in range(0, len(encs), batch_size):
        chunk = encs[i:i + batch_size]
        bt = tensors(E.batch(chunk))
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
        am = core.context(bt)
        y, z = model.initial(x.shape[0], x.shape[1])
        for k in range(n_sup):
            y, z, rl = model.supervision_step(x, y, z, am, bt["cand"])
            preds[k] += torch.gather(rl, 1, bt["cand"]).argmax(1).tolist()
        for e in chunk:
            for k in range(n_sup):
                inf_flops[k] += flops.backbone_inference(e["n_tokens"], n=model.n, T=model.T,
                                                         n_sup=k + 1, **_cfg(model))
    return {"pred": preds, "flops": inf_flops, "cpu_s": time.process_time() - cpu0}


@torch.no_grad()
def eval_onepass(model: core.OnePass, encs: list, batch_size: int = 200) -> dict:
    preds, inf_flops = [], 0.0
    cpu0 = time.process_time()
    for i in range(0, len(encs), batch_size):
        chunk = encs[i:i + batch_size]
        bt = tensors(E.batch(chunk))
        x = model.embed(bt["heads"], bt["tails"], bt["kinds"])
        rl = model(x, core.context(bt))
        preds += torch.gather(rl, 1, bt["cand"]).argmax(1).tolist()
        for e in chunk:
            inf_flops += flops.onepass_inference(e["n_tokens"], **_cfg(model))
    return {"pred": preds, "flops": inf_flops, "cpu_s": time.process_time() - cpu0}


@torch.no_grad()
def eval_explicit(model: core.Explicit, encs: list, caps, batch_size: int = 100) -> dict:
    """Greedy decoding with at most ``cap`` applications per problem, for every cap in ``caps``
    (one decoding to the largest cap: a smaller cap stops the same trajectory earlier, and its
    last application answers). ``pred[cap]``, ``steps[cap]`` (applications used), ``flops[cap]``."""
    caps = sorted(caps)
    top = caps[-1]
    preds = {c: [] for c in caps}
    steps = {c: [] for c in caps}
    inf_flops = {c: 0.0 for c in caps}
    cpu0 = time.process_time()
    for i in range(0, len(encs), batch_size):
        chunk = encs[i:i + batch_size]
        bt = tensors(E.batch(chunk))
        B, L = bt["heads"].shape
        start = torch.tensor([e["n_tokens"] - 3 for e in chunk])
        flags = torch.zeros(B, L, dtype=torch.bool)
        flags[torch.arange(B), start] = True
        stop_at = torch.full((B,), -1, dtype=torch.long)        # pass index (0-based) of STOP
        answers = torch.zeros(B, top, dtype=torch.long)          # each pass's answer readout
        am = core.context(bt)
        for t in range(top):
            x = model.embed(bt["heads"], bt["tails"], bt["kinds"], flags)
            allowed = bt["mask"] & ~flags
            logits, ans = model.step(x, am, bt["cand"], start, allowed)
            answers[:, t] = ans.argmax(1)
            allowed_all = torch.cat([allowed, torch.ones(B, 1, dtype=torch.bool)], 1)
            choice = logits.masked_fill(~allowed_all, float("-inf")).argmax(1)
            active = stop_at < 0
            newly = active & (choice == L)
            stop_at = torch.where(newly, torch.full_like(stop_at, t), stop_at)
            emit = active & (choice != L)
            if emit.any():
                flags[emit.nonzero().squeeze(1), choice[emit]] = True
            if (stop_at >= 0).all():
                break
        for j, e in enumerate(chunk):
            a = flops.application(e["n_tokens"], **_cfg(model))
            s = int(stop_at[j])
            for c in caps:
                used = s + 1 if 0 <= s < c else c
                preds[c].append(int(answers[j, used - 1]))
                steps[c].append(used)
                inf_flops[c] += used * a
    return {"pred": preds, "steps": steps, "flops": inf_flops, "cpu_s": time.process_time() - cpu0}
