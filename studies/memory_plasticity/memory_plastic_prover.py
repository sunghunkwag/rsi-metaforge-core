"""Condition MetaForge's typed premise ranker on a theorem's public token stream."""
from hashlib import blake2s
from itertools import accumulate

import numpy as np
import torch
from torch import nn

from rsi6.learner.design_x import CAND, GOAL, XModel
from studies.memory_plasticity.memory_plastic_cell import MemoryPlasticCell
from rsi6.learner.shape_filter import ShapeFilteredProver


_TOKEN_BUCKETS = 257
_HYPOTHESIS, _CONCLUSION = _TOKEN_BUCKETS, _TOKEN_BUCKETS + 1
_HIDDEN = 16


def _token_id(token):
    data = blake2s(token.encode("utf-8"), digest_size=4).digest()
    return int.from_bytes(data, "little") % _TOKEN_BUCKETS


def _statement_tokens(assertion):
    for _, _, tokens in assertion.essentials:
        yield _HYPOTHESIS
        yield from map(_token_id, tokens)
    yield _CONCLUSION
    yield from map(_token_id, assertion.stmt)


class ProofMemoryController(nn.Module):
    """Encode one theorem, then read a bounded correction for each candidate."""

    def __init__(self):
        super().__init__()
        self.tokens = nn.Embedding(_TOKEN_BUCKETS + 2, _HIDDEN)
        self.cell = MemoryPlasticCell(input_dim=_HIDDEN, hidden_dim=_HIDDEN)
        self.goal = nn.Embedding(sum(GOAL.values()), _HIDDEN)
        self.goal_offsets = tuple(accumulate(GOAL.values(), initial=0))[:-1]
        self.candidate_offsets = tuple(accumulate(CAND.values(), initial=0))[:-1]
        self.readout = nn.Linear(_HIDDEN, sum(CAND.values()))
        nn.init.normal_(self.readout.weight, std=0.01)
        nn.init.zeros_(self.readout.bias)

    def encode(self, db, label, *, memory=True, plastic=True):
        device = self.tokens.weight.device
        ids = torch.tensor(list(_statement_tokens(db.assertions[label])), device=device)
        state = self.cell.initial_state(1, device=device)
        for token in self.tokens(ids).unbind():
            hidden, state = self.cell(token.unsqueeze(0), state, memory=memory, plastic=plastic)
        return hidden[0]

    def residual(self, context, codes, n):
        goal_ids = [offset + int(codes[name]) for name, offset in zip(GOAL, self.goal_offsets)]
        goal = self.goal(torch.tensor(goal_ids, device=context.device)).mean(dim=0)
        # The theorem and subgoal jointly choose one coefficient per feature bin.
        weights = self.readout(torch.tanh(context + goal))
        ids = np.stack([offset + np.broadcast_to(codes[name], (n,))
                        for name, offset in zip(CAND, self.candidate_offsets)])
        selected = weights[torch.as_tensor(ids, dtype=torch.long, device=context.device)]
        return 2 * torch.tanh(selected.sum(dim=0) / len(CAND) ** 0.5)


class _TheoremModel(XModel):
    """Use XModel's probability smoothing and bit costs with conditional logits."""

    def __init__(self, base, controller, context):
        # Each primitive actually contributes to scores, even for a uniform base.
        super().__init__(specs=[(field,) for field in CAND], floor=base.floor, eps=base.eps)
        self.base = base
        self.controller = controller
        self.context = context

    def scores(self, codes, n):
        delta = self.controller.residual(self.context, codes, n)
        return self.base.scores(codes, n) + delta.detach().cpu().numpy()


@torch.inference_mode()
def prove_with_controller(db, library, label, base_model, controller, meter, *, memory=True, plastic=True):
    """Initialize episode state, search with the supplied meter and recheck the proof."""
    context = controller.encode(db, label, memory=memory, plastic=plastic)
    model = _TheoremModel(base_model, controller, context)
    prover = ShapeFilteredProver(db, library, model, record=False)
    proof = prover.prove(label, meter)
    if proof is not None and not db.verify(label, proof):
        raise ValueError(f"kernel rejected {label}")
    return proof
