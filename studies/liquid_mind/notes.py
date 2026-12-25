"""What the mind writes down for itself, at the places of its worlds.

At every moment a body writes a note, in a code that nobody has chosen, and leaves it not only where it stands but, ever more faintly, at all the places that it has just come through. So what lies at a place is
what came after it, told in the mind's own words. Whoever stands there later reads it, in this body or in another, and so does every ghost that is sent there: long before the slow weights know anything of a
world, the mind can know what this or that leads to in it.

A place is a kind of state of the second level: as in places.py, the state opens or shuts a row of gates in each of eight tables. Again there are two fields, one's own with few places and one with many that
belongs to all. How much of a note is laid down, and how far either field is listened to, is set by gates of the body's own state.

What the world gave there, and what it took, is laid down in the same way without being asked, at the places of the lowest level: so whoever stands or thinks of standing somewhere knows at once what came of it for
those who stood there before, long before slow hope does.

Shapes: n bodies, H tables, NOTE numbers in a note (or GIVEN) and one more for how much of it was laid down.
"""
from __future__ import annotations

import numpy as np
import torch

from .mind import GIVEN, NOTE
from .places import ALL, OWN, SIDE, TABLES, gates_of, together

FAINTER, TRAIL = .9, 16                 # from moment to moment further back a note is laid down more faintly, and at this many moments' places at the most
STAYS = .95                             # what lies at a place gives way a little whenever somebody stands there again
MINE, OURS = TABLES << OWN, TABLES << ALL
KINDS = ((NOTE, 1), (GIVEN, 0))         # what lies at the places, and at those of which level: the mind's own words, and what the world gave and took


def where(gates, re, im, level: int) -> torch.Tensor:
    """States (.., L, n, slots, pairs) -> the places that they stand at on one level, in their own field and in that of all, counted from its first place: (.., n, 2, H)."""
    re, im = re[..., level, :, :, :], im[..., level, :, :, :]
    shut = (torch.cat([re.flatten(-2), im.flatten(-2)], -1) @ gates > 0).unflatten(-1, (TABLES, OWN + ALL))
    table, power = torch.arange(TABLES, device=re.device), 1 << torch.arange(ALL, device=re.device)
    return torch.stack([(table << OWN) + (shut[..., :OWN] * power[:OWN]).sum(-1), (table << ALL) + (shut[..., OWN:] * power).sum(-1)], -2)


class Notes:
    """The notes of all that live, or what was given to them."""

    def __init__(self, seats: int, device=None, wide: int = NOTE, level: int = 1):
        self.wide, self.level = wide, level
        self.gates, self.lies = gates_of(device), torch.zeros(OURS + seats * MINE, wide + 1, device=device)    # first the places that belong to all, then those of one body after the other
        self.path, self.steps = torch.zeros(seats, TRAIL, 2, TABLES, dtype=torch.long, device=device), torch.zeros(seats, dtype=torch.long, device=device)

    def at(self, seat, re, im) -> torch.Tensor:
        """re, im: (.., L, n, slots, pairs) -> rows of what lies: (.., n, 2, H)"""
        at = where(self.gates, re, im, self.level)
        at[..., 0, :] += OURS + seat.unsqueeze(-1) * MINE
        return at

    def read(self, at, present: bool = True) -> torch.Tensor:
        """What is written there, (.., n, 2, wide). present: whether this mind understands what the others have written."""
        x = self.lies[at]
        x = (x[..., :-1] / (1 + x[..., -1:])).mean(-2)
        if not present:
            x[..., 1, :] = 0
        return x

    def write(self, seat, at, note, weight, sure, over, present: bool = True):
        """note: (n, wide); weight: how much of it is laid down, (n,); sure: whether a body can tell where it stands; over: whether what comes next has nothing to do with this."""
        fields, on = 1 + present, torch.nonzero(sure).squeeze(-1)
        if len(on):
            place, _, many, _ = together(at[on][:, :fields].flatten())
            self.lies[place] *= (STAYS ** many).unsqueeze(1)
            self.path[seat[on]] = torch.cat([at[on].unsqueeze(1), self.path[seat[on], :-1]], 1)
            self.steps[seat[on]] = (self.steps[seat[on]] + 1).clamp_max(TRAIL)
        back = torch.arange(TRAIL, device=note.device).expand(len(seat), -1)
        back = back + (~sure).long().unsqueeze(1)                                              # how many moments ago it stood there
        faint = FAINTER ** back * (back < (self.steps[seat] + (~sure).long()).clamp_max(TRAIL).unsqueeze(1)) * weight.unsqueeze(1)
        what = faint.unsqueeze(-1) * torch.cat([note, torch.ones_like(note[:, :1])], 1).unsqueeze(1)
        self.lies.index_add_(0, self.path[seat, :, :fields].flatten(), what[:, :, None, None].expand(-1, -1, fields, TABLES, -1).reshape(-1, self.wide + 1))
        self.steps[seat[over]] = 0

    def enter(self, seats):
        """These bodies begin with nothing written anywhere of their own."""
        self.lies[OURS:].view(-1, MINE, self.wide + 1)[seats] = 0
        self.steps[seats] = 0

    def follow(self, seats, of):
        """What is written in the fields of some bodies is written from now on in those of others, who have come the same way."""
        own = self.lies[OURS:].view(-1, MINE, self.wide + 1)
        own[seats], self.steps[seats], path = own[of], self.steps[of], self.path[of]
        path[:, :, 0] += (path[:, :, 0] >= OURS) * (seats - of).view(-1, 1, 1) * MINE
        self.path[seats] = path

    def fade(self):
        """The slow weights have changed, and with them the code: what was written long ago is understood less and less."""
        self.lies *= .9
        self.lies[self.lies[:, -1] < 1e-3] = 0

    def keep(self) -> dict:
        at = torch.nonzero(self.lies[:, -1]).squeeze(-1)
        return {"at": at.cpu().numpy().astype(np.int32), "lies": self.lies[at].cpu().numpy(), "path": self.path.cpu().numpy().astype(np.int32), "steps": self.steps.cpu().numpy()}

    @classmethod
    def take_up(cls, kept: dict | None, seats: int, device=None, wide: int = NOTE, level: int = 1) -> "Notes":
        self = cls(seats, device, wide, level)
        if kept is not None:                                                                   # there may be more seats than there were
            self.lies[torch.from_numpy(kept["at"].astype(np.int64)).to(device)] = torch.from_numpy(kept["lies"]).to(device)
            self.path[:len(kept["path"])], self.steps[:len(kept["steps"])] = torch.from_numpy(kept["path"].astype(np.int64)).to(device), torch.from_numpy(kept["steps"]).to(device)
        return self


class Rewritten:
    """The same for stretches that are lived through once more, which begin with nothing written anywhere; those that lived side by side share a field. The gradient runs from whoever reads a note back to whoever
    wrote it: so the code is learned, and what is worth writing."""

    def __init__(self, side, chair, sides: int, sure, over, wide: int = NOTE, level: int = 1):
        """side, chair: which stretches share a field (see places.Within); sure, over: (T, n)"""
        dev, moments, self.wide, self.level = sure.device, len(sure), wide, level
        self.gates, self.side, self.chair, self.sides, self.notes = gates_of(dev), side, chair, sides, []
        t = torch.arange(moments, device=dev)
        back, cut = t.view(1, -1) - t.view(-1, 1), over.long().cumsum(0) - over.long()         # how many moments earlier; how often a life was over before this moment
        cut = cut.T
        laid = torch.where((back >= 0) & (back < TRAIL), FAINTER ** back.clamp_min(0).float(), 0.) * (cut.unsqueeze(2) == cut.unsqueeze(1)) * sure.T.unsqueeze(2)
        self.laid = laid.new_zeros(sides * SIDE, moments, moments).index_copy_(0, side * SIDE + chair, laid.transpose(1, 2))    # (chairs, t, v): how much of the note of moment t is laid where the body stood at moment v
        self.sure = sure.T
        self.here = torch.full((sides * SIDE, moments, 2, TABLES), -1, device=dev)             # where everybody stood at every moment

    def at(self, re, im) -> torch.Tensor:
        return where(self.gates, re, im, self.level)

    def read(self, at, body=None, upto=None) -> torch.Tensor:
        """at: places (.., m, 2, H), of these bodies (m,), of whom every one knows what was written in so many moments (m,): (.., m, 2, wide)."""
        many, now = at.shape[:-1], len(self.notes)
        if not now:
            return torch.zeros(*many, self.wide, device=at.device)
        at = at.flatten(0, -4).transpose(0, 1) if at.ndim > 3 else at.unsqueeze(1)             # (m, K, 2, H): the ghosts of a body read side by side what lies there once
        m = len(at)
        chair = self.side * SIDE + self.chair if body is None else (self.side * SIDE + self.chair)[body]
        notes, group = torch.stack(self.notes, 1), (self.side if body is None else self.side[body]).view(-1, 1) * SIDE + torch.arange(SIDE, device=at.device)
        known = None if upto is None else (torch.arange(now, device=at.device) < upto.view(-1, 1)).view(m, 1, now, 1)
        out = []
        for field, who in ((0, chair.view(-1, 1)), (1, group)):                                # (m, chairs)
            with torch.no_grad():
                here = self.here[:, :now, field][who]
                if known is not None:
                    here = here.masked_fill(~known, -1)
                same = (here.unsqueeze(3) == at[:, None, None, :, field]).float().flatten(-2)  # (m, chairs, v, K x H)
                since = same.sum(1, keepdim=True).cumsum(2)
                stays = STAYS ** (since[:, :, -1:] - since)
                share = self.laid[:, :now, :now][who] @ same * (stays if known is None else stays * known)
                share = share.flatten(1, 2).transpose(1, 2)                                    # (m, K x H, chairs x t)
            x = share @ notes[who].flatten(1, 2)
            out.append((x[..., :-1] / (1 + x[..., -1:])).unflatten(1, (-1, TABLES)).mean(2))
        return torch.stack(out, 2).transpose(0, 1).reshape(*many, self.wide)

    def write(self, at, note, weight, told):
        """told: whether a note was written at all, (n,)"""
        t, chair = len(self.notes), self.side * SIDE + self.chair
        self.here[chair, t] = torch.where(self.sure[:, t].view(-1, 1, 1), at, -1)
        what = torch.cat([note, torch.ones_like(note[:, :1])], 1) * (weight * told).unsqueeze(1)
        self.notes.append(what.new_zeros(self.sides * SIDE, self.wide + 1).index_copy(0, chair, what))
