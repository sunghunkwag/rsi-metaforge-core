"""How a batch of real fragments changes the mind. This rule is fixed: nothing the learner does reaches it."""
from __future__ import annotations

import torch
import torch.nn.functional as F

from .core import State
from .memory import FOLLOWS, when_effects_show
from .mind import Batch, Codec, Foresight, Mind, Slow
from .teach import distil

OWN, BORROWED, BLANK = 0, 1, 2                                  # three readings of the later half of every fragment


def grade(ahead: Foresight, moved, utility, cost, ended, valid, members):
    """The loss of every prediction [rows], and the squared error of the models' mean, against what happened."""
    off = ((ahead.change - moved) ** 2).mean(-1)                                         # [ensemble, rows]
    seen = off.detach().mean(0)
    loss = (off * members).sum(0) / members.sum(0).clamp_min(1)
    loss = loss + 2 * ((ahead.utility - utility) ** 2 + (ahead.cost - cost) ** 2) + 0.5 * F.binary_cross_entropy_with_logits(ahead.end, ended, reduction="none")
    loss = loss + 0.05 * (seen * torch.exp(-ahead.noise) + ahead.noise)
    return loss * valid, ((ahead.change.mean(0) - moved) ** 2).mean(-1).detach() * valid


def line_up(mine: list, theirs: list):
    """What two sets of rows held at every moment but the last, as one long list of rows."""
    return torch.cat([torch.stack(x[:-1], 1).flatten(0, 1) for x in (mine, theirs)])


def returns(utility, discount, ratio, value, valid, lam: float):
    """What a sequence was worth from every moment on (V-trace, Espeholt et al. 2018), corrected for having been lived under other wishes. [rows, time]; the last column only bootstraps."""
    clipped, out = ratio.clamp(max=1.0), value.clone()
    carry = torch.zeros_like(value[:, 0])
    for t in range(value.shape[1] - 2, -1, -1):
        delta = clipped[:, t] * (utility[:, t] + discount[:, t] * value[:, t + 1] - value[:, t])
        carry = valid[:, t] * (delta + discount[:, t] * lam * clipped[:, t] * carry)
        out[:, t] = value[:, t] + carry
    return out


def study(mind: Mind, slow: Slow, codec: Codec, batch: Batch, gen: torch.Generator, learn_stats: bool = True, lessons: list | None = None):
    """The loss of a batch, its report, and how much there still is to learn from every fragment. `lessons`: what two teachers foresee for the same fragments (consolidation)."""
    cfg, x = mind.cfg, batch.numbers
    (n, t), device = batch.move.shape, batch.move.device
    h, k_max = t // 2, min(cfg.horizon, t // 2 - 1)
    stretch, act, code, (known, moves), scales = mind.prepare(slow, batch, learn_stats)
    ahead, over = torch.cat([x["elapsed"][:, 1:], x["elapsed"][:, -1:]], 1), x["last"]
    part = lambda a, b: type(stretch)(*(y[:, a:b] for y in stretch))                    # noqa: E731
    draw = lambda *s: torch.rand(*s, generator=gen).to(device)                          # noqa: E731
    hurry = float(torch.rand((), generator=gen)) < 0.75                                  # mostly it stops thinking here as it does when it lives; sometimes it thinks on, to learn whether that pays

    # -- the earlier half: a response pattern and a routine form, out of the past alone
    mood, early, states, routines, traces = mind.live_through(mind.unflat(batch.mood), part(0, h), act[:, :h], ahead[:, :h], over[:, :h], hurry=hurry)
    key, routine = mind.response.key(mood.pattern), mind.response.routine(mood.habit)

    # -- the later half three times: going on as itself; and twice as one who mostly has to begin anew, once with nothing but a routine to go by and once without any. The routine is its
    #    own, that of a fragment that answered alike (often one lived through in another body), or anyone's; some of them come only as a message
    near = mind.response.likeness(key, key).detach() - 9 * (batch.uid[:, None] == batch.uid[None]).float()
    body = torch.cat([torch.full((rows.stop - rows.start,), i, device=device) for i, (_, rows) in enumerate(batch.groups)])
    alike, abroad = near.argmax(1), (near - 5 * (body[:, None] == body[None]).float()).argmax(1)
    anyone, me, luck = (torch.arange(n, device=device) + 1 + (draw(n) * (n - 1)).long()) % n, torch.arange(n, device=device), draw(n)
    other = torch.where(luck < 0.2, me, torch.where(luck < 0.45, alike, torch.where(luck < 0.75, abroad, anyone)))
    surprise = mind.surprise(mood, stretch.moved[:, h]) * (1 - x["first"][:, h])
    heard, faith = codec.decode(codec.encode(routine[other], key[other], x["doubt"][other, h - 1], surprise[other], x["utility"][other, :h].mean(1)))
    by_word = draw(n) < 0.4
    fixed = torch.cat([torch.where(by_word[:, None], heard, routine[other]), torch.zeros_like(routine)])
    begin = State.where(draw(n) < 0.7, mind.core.born(n)._replace(echo=mood.state.echo), mood.state)          # (what moves it has made is known, even to one who begins anew)
    if lessons is not None:                                                              # the two other readings are those of the teachers
        fixed, begin = torch.cat([y["routine"] for y in lessons]), mood.state
    _, late, more_states, more_routines, more_traces = mind.live_through(mood, part(h, t), act[:, h:], ahead[:, h:], over[:, h:], (State.cat([begin, begin]), fixed), hurry)
    own = torch.cat([early, late[:n]], 1)

    # -- what followed, one moment ahead, under every reading
    valid = 1 - over[:, :-1]
    members = (((batch.uid[None] * 7919 + torch.arange(cfg.ensemble, device=device)[:, None] * 104729) % 101) < 76).float()     # every model has never seen a quarter of the fragments
    own_routines = torch.stack(routines + more_routines, 1)
    held = [line_up([getattr(s, k)[:n] for s in states + more_states], [getattr(s, k)[n:] for s in more_states]) for k in ("slots", "echo")]
    line = lambda mine, theirs: torch.cat([mine[:, :-1].flatten(0, 1), theirs[:, :-1].flatten(0, 1)])                          # noqa: E731
    twice = lambda y: torch.cat([y.flatten(0, 1), y[:, h:].repeat(2, *[1] * (y.dim() - 1)).flatten(0, 1)])                      # noqa: E731
    outcomes, mix = mind.thought.consider(*held, line(own, late[n:]), twice(act[:, :-1]), twice(ahead[:, :-1]),
                                          line(own_routines, fixed[:, None].expand(-1, t - h, -1)), mind.few)
    foreseen = mind.world(line(own, late[n:]), outcomes, twice(stretch.here[:, :-1]))
    ok, who = twice(valid), twice(members.t()[:, None].expand(-1, t - 1, -1)).t()
    losses, errors = grade(foreseen, *(twice(y[:, 1:]) for y in (stretch.moved, x["utility"], x["cost"], x["ended"])), ok, who)
    cut = n * (t - 1)
    own_error = errors[:cut].view(n, t - 1)
    total = losses[:cut].sum() / valid.sum() + 0.5 * losses[cut:].sum() / ok[cut:].sum().clamp_min(1)
    if lessons is not None:
        third = lambda y: torch.cat([y[..., :cut, :].view(n, t - 1, -1)[:, h:], y[..., cut:, :].view(2 * n, h - 1, -1)])        # noqa: E731
        foreseen_later = {"change": third(foreseen.change.mean(0)), **{k: third(getattr(foreseen, k)[:, None])[..., 0] for k in ("utility", "cost", "end")}}
        total = total + cfg.distill * distil(mind, batch, code, scales, foreseen_later, late, lessons, over)

    # -- further ahead, in open loop: the mind goes on from its own foresight, with the moves that were made; from two moments anywhere, and from two early in the later half under every reading.
    #    What a move does to a body in motion shows only after a while, so this is where a routine has to prove itself
    states = states + more_states
    plan = [(s, OWN) for s in torch.randperm(t - k_max, generator=gen)[:2].tolist()]
    plan += [(h + s, r) for s in torch.randperm(t - k_max - h, generator=gen)[:2].tolist() for r in (OWN, BORROWED, BLANK)]
    c, third_of = len(plan), lambda y, r: y[r * n:(r + 1) * n]
    state = State.cat([State(*(third_of(y, r) for y in states[s])) for s, r in plan])
    belief = torch.cat([own[:, s] if r == OWN else third_of(late, r)[:, s - h] for s, r in plan])
    reading = torch.cat([own_routines[:, s] if r == OWN else third_of(fixed, r - 1) for s, r in plan])
    row, when = torch.arange(n, device=device).repeat(c), torch.tensor([s for s, _ in plan], device=device).repeat_interleave(n)
    mine = torch.tensor([float(r == OWN) for _, r in plan], device=device).repeat_interleave(n)
    at = lambda y, k: y[row, when + k]                                                   # noqa: E731
    mean, spread, stride = scales[row].split([cfg.embed, cfg.embed, 1], 1)
    pick, every_row, weight = torch.randint(cfg.ensemble, (n * c,), generator=gen).to(device), torch.arange(n * c, device=device), 0.5 + 0.5 * mine
    still, where, open_loss, count, shown, going_on, missed, open_error = torch.ones(n * c, device=device), at(code, 0), 0.0, 0.0, [], [], torch.zeros(2, n * c, device=device), 0.0
    for k in range(k_max):
        a, dt = at(act, k), at(ahead, k)
        still = still * (1 - at(over, k))
        f = mind.foresee(state, belief, a, dt, reading, where / stride)
        loss, error = grade(f, (at(code, k + 1) - where) / stride, at(x["utility"], k + 1), at(x["cost"], k + 1), at(x["ended"], k + 1), still, members[:, row])
        open_loss, count = open_loss + (loss * weight).sum() / (k + 1), count + (still * weight).sum() / (k + 1)
        missed = missed + torch.stack([error, still]) / (k + 1)
        open_error = (error * mine).sum() / ((((at(code, k + 1) - at(code, 0)) / stride) ** 2).mean(-1) * still * mine).sum().clamp_min(1e-3)
        where = where + f.change[pick, every_row] * stride
        shown.append(where), going_on.append(still)
        if k < k_max - 1:
            sense = F.layer_norm(where * spread + mean, (cfg.embed,))
            state, belief, _ = mind.imagined(state, reading, sense, a, f.utility, f.cost, dt, f.noise.detach())
    total = total + open_loss / count.clamp_min(1)
    missed = missed.view(2, c, n)
    by_reading = torch.stack([(lambda y: y[0] / y[1].clamp_min(0.5))(sum(missed[:, i] for i, (_, q) in enumerate(plan) if i >= 2 and q == r)) for r in (OWN, BORROWED, BLANK)])        # [3, n]

    # -- grounded in what can be observed, for foresight and for the sense itself; and the features must go on varying
    shown, going_on, seen_loss, vary = torch.stack(shown, 1), torch.stack(going_on, 1), 0.0, 0.0                                 # [rows, k, ...]
    some = torch.randperm(t, generator=gen)[:8].tolist()
    for (socket, rows), sight in zip(batch.groups, batch.sight):
        ad, m, these = mind.bodies[socket], rows.stop - rows.start, ((row >= rows.start) & (row < rows.stop)).nonzero()[:, 0]
        truth, r, w = ad.plain(sight.flatten(0, 1)).view(m, t, -1), row[these] - rows.start, when[these]
        want = torch.stack([truth[r, w + k + 1] for k in range(k_max)], 1)
        base = [y[r, w][:, None].expand(-1, k_max, -1).flatten(0, 1) for y in (truth, code[rows])]
        gap = ((ad.next_sight(*base, shown[these].flatten(0, 1)).view(*want.shape) - want) ** 2).mean(-1)
        if not ad.picture:                                       # readings: against how far they usually move in so many moments
            gap = gap / (ad.sight_step.clamp_min(1e-4) * torch.arange(1, k_max + 1, device=device) ** 2)
        seen_loss = seen_loss + (gap * going_on[these] * weight[these][:, None]).sum() / (going_on * weight[:, None]).sum().clamp_min(1)
        senses = stretch.sense[rows]
        seen_loss = seen_loss + m / n * ((ad.back(ad.whiten(senses[:, some]).flatten(0, 1)).view(m, len(some), -1) - truth[:, some]) ** 2).mean()
        vary = vary + m / n * F.relu(0.5 - (senses.flatten(0, 1).var(0) + 1e-4).sqrt()).mean()
    total = total + 0.5 * seen_loss + vary

    # -- what it was worth, utility and cost apart, and what to wish for next time
    worth = mind.worth(own)
    with torch.no_grad():
        slow_worth = slow.worth(own.detach())
        discount = cfg.gamma ** ahead * (1 - torch.cat([x["ended"][:, 1:], x["ended"][:, -1:]], 1))
    chosen, entropy, teach = [], [], 0.0
    for (socket, rows), plan in zip(batch.groups, batch.plan):
        logp = F.log_softmax(mind.logits(own[rows], socket), -1)
        chosen.append(logp.gather(-1, batch.move[rows][..., None])[..., 0])
        entropy.append(-(logp.exp() * logp).sum(-1))
        teach = teach + ((plan * (torch.log(plan.clamp_min(1e-6)) - logp)).sum(-1) * (1 - over[rows])).sum()
    chosen, entropy, going = torch.cat(chosen), torch.cat(entropy), 1 - over
    with torch.no_grad():
        ratio = torch.exp(chosen - torch.log(x["chance"].clamp_min(1e-4)))
        came = [returns(x[name][:, 1:], discount, ratio, slow_worth[..., i], going, cfg.lam) for i, name in enumerate(("utility", "cost"))]
        net, base = came[0] - cfg.effort * came[1], slow_worth[..., 0] - cfg.effort * slow_worth[..., 1]
        gain = ratio.clamp(max=1)[:, :-1] * (x["utility"][:, 1:] - cfg.effort * x["cost"][:, 1:] + discount[:, :-1] * net[:, 1:] - base[:, :-1]) * going[:, :-1]
        if learn_stats:
            mind.swing.lerp_(net[:, :-1].std() + 1e-3, 0.02)
        gain = gain / mind.swing.clamp_min(0.05)
    here = going[:, :-1]
    worth_loss = sum((F.smooth_l1_loss(worth[:, :-1, i], came[i][:, :-1], reduction="none", beta=0.5) * here).sum() for i in range(2)) / here.sum()
    wish_loss = (-(chosen[:, :-1] * gain) * here).sum() / here.sum() + 0.2 * teach / going.sum() - 0.01 * (entropy * going).sum() / going.sum()
    total = total + 2 * worth_loss + 0.2 * wish_loss

    # -- what the key is good for: the later part of the episode; and which routines it should lead to: those that made up for what was missing
    told = stretch.told
    guess, truth, mask = mind.response.expect(key, told[:, h:], moves[:, h:]), told[:, h + 1:, :FOLLOWS], known[:, h + 1:]
    follow_loss = (((guess - truth) ** 2) * mask).sum() / mask.sum().clamp_min(1)
    shows, seen = when_effects_show(told[:, h + 1:])
    when = lambda y: (F.smooth_l1_loss(y, shows, reduction="none").mean(-1) * seen).sum() / seen.sum().clamp_min(1)             # noqa: E731
    when_loss = when(mind.response.when(key)), when(mind.response.when_so(routine))
    with torch.no_grad():
        lack, less = by_reading[BLANK] - by_reading[OWN], by_reading[BLANK] - by_reading[BORROWED]                              # what there was to win; what the routine has won of it
        served, counts = (less / lack.clamp_min(1e-3)).clamp(-1, 1), (lack / by_reading[BLANK].clamp_min(1e-3) * 5).clamp(0, 1) * (other != me) * (lessons is None)
    likeness = mind.response.likeness(key, key)[me, other]
    lead_loss = (counts * (likeness - served) ** 2).mean()
    faith_loss = (F.binary_cross_entropy(faith.exp().clamp(1e-4, 1 - 1e-4), (served > 0.25).float(), reduction="none") * by_word).mean() * (lessons is None)
    order = torch.stack([y.order[:n] for y in more_traces], 1).mean(1).detach()
    replay_loss = -(order / order.sum(-1, keepdim=True).clamp_min(1e-3) * F.log_softmax(mind.response.replay(routine), -1)).sum(-1).mean()
    total = total + 0.5 * follow_loss + 0.5 * sum(when_loss) + 0.1 * lead_loss + 0.1 * faith_loss + 0.02 * replay_loss

    # -- thinking costs something, and no operation may take over all the work
    every = traces + more_traces
    effort = torch.cat([y.effort for y in every]).mean()
    usage = torch.cat([y.usage for y in every]).mean(0) + mix.mean(0)
    share = usage / usage.sum().clamp_min(1e-6)
    spread_out = -(share * torch.log(share.clamp_min(1e-8))).sum()
    sharp = -(mix * torch.log(mix.clamp_min(1e-8))).sum(-1).mean()                       # ... while each use of the bank is of few operations
    total = total + cfg.thought_cost * effort - 0.02 * spread_out + 0.01 * sharp

    with torch.no_grad():
        to_learn = own_error.sum(1) / valid.sum(1).clamp_min(1) + ((worth[:, :-1] - torch.stack(came, -1)[:, :-1]).abs().sum(-1) * here).sum(1) / here.sum(1).clamp_min(1)
        report = {"loss": total, "ahead1": own_error.sum() / valid.sum(), "ahead": open_error, "seen": seen_loss, "own": by_reading[OWN].mean(), "borrowed": by_reading[BORROWED].mean(),
                  "blank": by_reading[BLANK].mean(), "worth": worth_loss, "entropy": (entropy * going).sum() / going.sum(), "teach": teach / going.sum(), "served": (served * counts).sum() / counts.sum().clamp_min(1e-3),
                  "abroad": (served * counts * (body[other] != body)).sum() / (counts * (body[other] != body)).sum().clamp_min(1e-3), "when": when_loss[0] / when(shows.mean(0, keepdim=True).expand_as(shows)).clamp_min(1e-3), "follows": follow_loss,
                  "follows0": ((truth - (truth * mask).sum((0, 1)) / mask.sum((0, 1)).clamp_min(1)) ** 2 * mask).sum() / mask.sum().clamp_min(1), "lead": lead_loss, "effort": effort,
                  "ops": torch.exp(spread_out), "at once": torch.exp(sharp), "vary": vary, "noise": (torch.exp(foreseen.noise) * ok).sum() / ok.sum(), "swing": mind.swing.clone()}
    return total, report, to_learn, (key.detach(), routine.detach(), by_reading)
