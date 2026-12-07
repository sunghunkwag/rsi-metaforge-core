"""Episode-local joint memory and fast synapses for a MetaForge proof controller."""
import math
from typing import NamedTuple

import torch
from torch import Tensor, nn


class MemoryPlasticState(NamedTuple):
    hidden: Tensor         # [batch, hidden]
    short: Tensor          # [batch, short_slots, hidden], oldest input first
    long: Tensor           # [batch, long_slots, hidden]
    fast: Tensor           # [batch, hidden, hidden]


class MemoryPlasticCell(nn.Module):
    """One recurrent tick. Call initial_state for each new independent episode.

    The short buffer carries the raw bounded synaptic inputs; updated short
    tokens feed this tick's temporal activation. Updated long slots persist.
    The current activation modifies the effective weights of the *next* tick.
    Disabled mechanisms leave the corresponding episode state stationary.
    """

    def __init__(self, input_dim, hidden_dim=16, short_slots=4, long_slots=3):
        super().__init__()
        if min(input_dim, hidden_dim, short_slots, long_slots) < 1:
            raise ValueError("cell dimensions and slot counts must be positive")
        self.input_dim, self.hidden_dim = input_dim, hidden_dim
        self.short_slots, self.long_slots = short_slots, long_slots
        self.projection = nn.Linear(input_dim + hidden_dim, hidden_dim)
        self.fixed = nn.Parameter(torch.empty(hidden_dim, hidden_dim))
        nn.init.orthogonal_(self.fixed)

        self.long_seed = nn.Parameter(torch.empty(long_slots, hidden_dim))
        self.positions = nn.Parameter(torch.empty(short_slots + long_slots, hidden_dim))
        nn.init.normal_(self.long_seed, std=0.05)
        nn.init.normal_(self.positions, std=0.05)
        self.qkv = nn.Linear(hidden_dim, 3 * hidden_dim, bias=False)
        self.rewrite = nn.Linear(hidden_dim, hidden_dim)
        self.write_gate = nn.Linear(2 * hidden_dim, hidden_dim)
        self.temporal = nn.Parameter(torch.full((short_slots, hidden_dim), 1 / short_slots))
        self.activation_bias = nn.Parameter(torch.zeros(hidden_dim))
        self.decay_logit = nn.Parameter(torch.tensor(2.0))
        self.gain_logit = nn.Parameter(torch.tensor(-1.0))

    def initial_state(self, batch, device=None):
        seed = self.long_seed.to(device=device)
        return MemoryPlasticState(
            seed.new_zeros(batch, self.hidden_dim),
            seed.new_zeros(batch, self.short_slots, self.hidden_dim),
            seed.tanh().unsqueeze(0).expand(batch, -1, -1).clone(),
            seed.new_zeros(batch, self.hidden_dim, self.hidden_dim),
        )

    def _read_write(self, short, long):
        tokens = torch.cat((short, long), dim=1)
        q, k, v = self.qkv(tokens + self.positions).chunk(3, dim=-1)
        attention = (q @ k.transpose(1, 2) / math.sqrt(self.hidden_dim)).softmax(dim=-1)
        content = attention @ v
        gate = self.write_gate(torch.cat((tokens, content), dim=-1)).sigmoid()
        rewritten = torch.lerp(tokens, self.rewrite(content).tanh(), gate)
        return rewritten.split((self.short_slots, self.long_slots), dim=1)

    def forward(self, x: Tensor, state: MemoryPlasticState, *, memory=True, plastic=True):
        hidden, short, long, fast = state
        if x.ndim != 2 or x.shape != (hidden.shape[0], self.input_dim):
            raise ValueError("expected a [batch, input_dim] observation matching the episode state")
        drive = self.projection(torch.cat((x, hidden), dim=-1))
        preactivation = drive @ self.fixed.T
        if plastic:
            # Match the Frobenius scale of the transient and fixed maps per episode.
            norm = torch.linalg.vector_norm(fast, dim=(-2, -1), keepdim=True).clamp_min(1e-6)
            gain = self.gain_logit.sigmoid() * torch.linalg.vector_norm(self.fixed)
            response = torch.bmm(fast / norm, drive.unsqueeze(-1)).squeeze(-1)
            preactivation = preactivation + gain * response
        short = torch.cat((short[:, 1:], preactivation.tanh().unsqueeze(1)), dim=1)
        current = short
        if memory:
            current, long = self._read_write(short, long)
        hidden = ((current * self.temporal).sum(dim=1) + self.activation_bias).tanh()
        if plastic:
            coactivity = hidden.unsqueeze(2) * hidden.unsqueeze(1)
            fast = torch.lerp(coactivity, fast, self.decay_logit.sigmoid())
        return hidden, MemoryPlasticState(hidden, short, long, fast)
