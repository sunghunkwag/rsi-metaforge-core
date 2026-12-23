"""The light wiring of a body: what is sensed comes in, what is foreseen can be compared with what is sensed, and every move gets a place in the common latent action."""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from .core import mlp


class Adapter(nn.Module):
    def __init__(self, cfg, body):
        super().__init__()
        self.body, self.picture = body, len(body.sight) == 3
        if self.picture:
            c, h, w = body.sight
            a, b, step = cfg.embed // 4, cfg.embed * 3 // 8, 1 if h // 4 <= 8 else 2
            side = (h // 4 + step - 1) // step
            self.eye = nn.Sequential(nn.Conv2d(c, a, 4, 4), nn.SiLU(), nn.Conv2d(a, b, 3, step, 1), nn.SiLU(), nn.Flatten(), nn.Linear(b * side * side, cfg.embed))
            self.coarse = h // 14 if h % 14 == 0 else h // 16
            self.shape = (c, h // self.coarse, w // self.coarse)
            self.stats = (1, c, 1, 1)
        else:
            self.eye = mlp(body.sight[0], cfg.hidden, cfg.embed)
            self.shape, self.stats = body.sight, (1, body.sight[0])
        size = int(torch.tensor(self.shape).prod())
        self.back = mlp(cfg.embed, cfg.hidden, size)                                    # from what is foreseen to what can be observed
        moves = torch.randn(max(body.moves, cfg.act), cfg.act)
        self.moves = nn.Parameter((nn.init.orthogonal_(moves) if body.moves <= cfg.act else moves / cfg.act ** 0.5)[:body.moves] * 1.5)
        self.choose = nn.Linear(cfg.hidden, body.moves)
        nn.init.zeros_(self.choose.weight), nn.init.zeros_(self.choose.bias)
        # running means and spreads: of what is observed, and of its code by the slow encoder
        n = self.stats[1]
        self.register_buffer("sight_mean", torch.zeros(n)), self.register_buffer("sight_var", torch.ones(n))
        self.register_buffer("code_mean", torch.zeros(cfg.embed)), self.register_buffer("code_var", torch.ones(cfg.embed))
        self.register_buffer("count", torch.zeros(())), self.register_buffer("step_var", torch.ones(()))        # ... and how far the code moves in one moment,
        self.register_buffer("sight_step", torch.ones(()))                              # and the sight itself
        self.embed = cfg.embed

    # -- in
    def plain(self, sight):
        """What can be observed, at the grain at which it is foreseen; every channel or reading has mean 0 and variance 1 over the life so far."""
        x = F.avg_pool2d(sight.float() / 255, self.coarse) if self.picture else sight.float()
        return (x - self.sight_mean.view(self.stats)) / self.sight_var.view(self.stats).clamp_min(1e-6).sqrt()

    def see(self, sight):
        x = sight.float() / 255 - 0.4 if self.picture else self.plain(sight).clamp(-8, 8)
        return F.layer_norm(self.eye(x), (self.embed,))

    @torch.no_grad()
    def get_used_to(self, sight, code):
        """Keep the running means and spreads (a fixed rule: a plain average at first, a slow one later)."""
        x = F.avg_pool2d(sight.float() / 255, self.coarse) if self.picture else sight.float()
        axes = [i for i in range(x.dim()) if i != 1]
        self.count += 1
        rate = max(0.005, 1.0 / float(self.count))
        for mean, var, m, v in ((self.sight_mean, self.sight_var, x.mean(axes), x.var(axes)), (self.code_mean, self.code_var, code.mean(0), code.var(0))):
            shift = m - mean
            mean += rate * shift
            var += rate * (v - var + (1 - rate) * shift ** 2)

    @torch.no_grad()
    def get_used_to_change(self, code, sight, first):
        for x, var in ((code, self.step_var), (sight, self.sight_step)):
            moved = ((x[:, 1:] - x[:, :-1]) ** 2).mean(-1)[first[:, 1:] == 0]
            if len(moved):
                var += max(0.005, 1.0 / float(self.count)) * (moved.mean() - var)

    # -- the common code of what is foreseen. A code is whitened by the life so far; what is foreseen is the change, in units of how far this sense usually moves in one moment. So an error of 1
    #    means the same for every body: no better than expecting that nothing changes
    def stride(self):
        return self.step_var.sqrt().clamp_min(0.02)

    def spread(self):
        return self.code_var.sqrt().clamp_min(0.1)

    def whiten(self, code):
        return (code - self.code_mean) / self.spread()

    def as_sense(self, code):
        """What the core would have been given, had this been seen."""
        return F.layer_norm(code * self.spread() + self.code_mean, (self.embed,))

    # -- out
    def next_sight(self, sight, code, ahead):
        """What could be observed if the code went from `code` to `ahead`: a picture is drawn anew, readings go on from what is read now."""
        drawn = self.back(ahead)
        return drawn if self.picture else sight + drawn - self.back(code)

    def act(self, move):
        return torch.tanh(self.moves[move])

    def wish(self, hidden, intent):
        return self.choose(hidden) + intent @ torch.tanh(self.moves).t()
