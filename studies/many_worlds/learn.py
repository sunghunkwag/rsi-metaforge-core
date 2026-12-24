"""The one fixed gradient rule. It trains all slow weights, the cell of the law of learning among them, on how well things go later in the visit, and on what there is to foresee at every moment."""
from __future__ import annotations

import math

import torch
import torch.nn.functional as F

from .link import Alone
from .mind import bump, held, rms, seg_logp
from .moment import ACT, BUTTON, DIAL, MID

WEIGH = dict(fore=0.5, far=0.25, rest=0.5, show=1.5, undo=0.15, arrive=0.3, follow=0.3, act=1.0, value=0.5, worth=0.3, jump=0.3, swallow=0.15, border=0.02, near=0.2, reach=0.3, draw=0.03, dream=0.3, apart=0.1, late=0.05)


def room(x):
    """How much room these vectors take up between them, whatever their size: the bits they could carry, per direction. Low when hundreds of bodies have become one."""
    x = x - x.mean(0)
    x = x / (x.square().sum(-1, keepdim=True) + 1e-8).sqrt()
    n, d = x.shape
    a = x.t() @ x if d <= n else x @ x.t()
    return torch.logdet(torch.eye(len(a), device=x.device) + a * (2 * d / n)) / 2 / len(a)


class Rule:
    def __init__(self, m, c, link=None):
        self.c, self.link, self.weights = c, link or Alone(), list(m.parameters())
        self.opt = torch.optim.Adam(self.shares(m, c.lr), betas=(0.9, 0.99), eps=1e-6)
        self.usual_gain, self.tells = 0.0, (0.0, 0.0)
        self.steps, self.skipped, self.last = 0, 0, None

    @staticmethod
    def shares(m, lr):
        """No weight moves by more than a small share of what weights of its kind measure at birth."""
        size = {id(x.weight): x.in_features ** -0.5 for x in m.lins}
        group = {}
        for p in m.parameters():
            group.setdefault(size.get(id(p), 0.1), []).append(p)
        return [dict(params=p, lr=lr * s) for s, p in sorted(group.items())]

    def later(self, r, v):
        """What came of every moment compared with what was expected of it, at several horizons at once. Visits go on across the ends of episodes."""
        c, t = self.c, len(v)
        out = torch.zeros(t - 1, v.shape[1], len(c.gammas), device=v.device)
        g = torch.tensor(c.gammas, device=v.device)
        a = 0.0
        for k in reversed(range(t - 1)):
            a = r[k + 1][:, None] + g * v[k + 1] - v[k] + g * c.lam * a
            out[k] = a
        return out

    def mix(self, m, a):
        return ((a / m.spread) * torch.tensor(self.c.weights, device=a.device)).sum(-1).clamp(-4, 4)

    def __call__(self, m, st, lay, tape, dreamt, gen):
        """One step of the rule on one window, the same step for all workers. Returns the courses that were swallowed, for the library."""
        c, w = self.c, WEIGH
        v, r = torch.stack(tape.v), torch.stack(tape.r)
        with torch.no_grad():
            a = self.later(r, v)
            here = lay.eff_count > 0
            usual = a[:, here].square().mean((0, 1)).sqrt().clamp(min=0.02)
            self.link.mean([usual])
            m.spread.lerp_(usual, 0.02 if self.steps > 50 else 0.2)
            score, true = self.mix(m, a), a + v[:-1]
            self.last = a[..., MID]
        awake = torch.stack(tape.awake)[:-1].float()
        few = awake.sum().clamp(min=1)
        tape.add("act", -(score * torch.stack(tape.logp)[:-1] * awake).sum()[None] / few)
        tape.add("act", -c.entropy * (torch.stack(tape.ent)[:-1] * awake).sum()[None] / few)
        tape.count["act"] = 1.0
        tape.add("value", F.smooth_l1_loss(v[:-1], true, reduction="none").sum(-1)[:, here])
        self.known(m, tape)
        self.thought(m, tape, score, true, v)
        self.far(m, tape, gen)
        self.jumps(m, tape)
        self.goals(m, tape, gen)
        born = self.swallow(m, st, lay, tape, gen)
        self.apart(m, st, lay, tape, gen)
        self.late(m, tape, here)
        if dreamt is not None:
            tape.loss["dream"], tape.count["dream"] = dreamt, 1.0
        loss = sum(w[k] * x / max(1.0, float(tape.count[k])) for k, x in tape.loss.items())
        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        m.settle()
        with torch.no_grad():
            for p in self.weights:
                if p.grad is None:
                    p.grad = torch.zeros_like(p)
            came, worths = [x.clone() for x in m.came()], torch.cat(tape.worths)
            price = torch.sort(worths).values[int((1 - c.think) * (len(worths) - 1))] if len(worths) else m.price
            asked = torch.stack([price, (worths - price).abs().mean() if len(worths) else m.soft])
            self.link.mean([p.grad for p in self.weights] + came + [asked])
            m.follow(came, max(0.01, 1 / (self.steps + 1)))
            m.price.lerp_(asked[0], 0.3), m.soft.lerp_(asked[1].clamp(min=1e-3), 0.3)                # thought has its price: dearer when all want to think, cheaper when nobody does
        self.pull = float(torch.nn.utils.clip_grad_norm_(self.weights, c.clip))
        if math.isfinite(self.pull):
            self.opt.step()
        else:
            self.skipped += 1
        self.steps += 1
        return born

    def known(self, m, tape):
        """What was foreseen for the next moment; what the pieces look like, told from the whole sight as it is and as it was foreseen; and which button it was, told from the change alone. The last is what makes codes say something, and goals speak
        of what a body can bring about."""
        s, shat, rest, true, known, mid, gain, loud = (torch.cat([x[k] for x in tape.at]) for k in ("s", "shat", "rest", "true", "known", "mid", "gain", "loud"))
        tape.add("fore", ((shat - s.detach()) * loud).square().mean(-1).clamp(max=20), known)
        tape.add("rest", F.smooth_l1_loss(rest[:, :2], true[:, :2], reduction="none").sum(-1) + 0.2 * F.binary_cross_entropy_with_logits(rest[:, 2], true[:, 2], reduction="none"), known)
        b, pos, kind, x, sure = (torch.cat(z) for z in zip(*tape.seen))
        fit = mid[b], gain[b]
        tape.add("show", (m.show(s[b], fit, pos, kind) - x).square().mean(-1))
        tape.add("show", (m.show(shat[b], fit, pos, kind) - x).square().mean(-1), sure)
        ctx = m.undo_goal(torch.cat([x[3] for x in tape.turned]))
        codes, b, hit = (torch.cat(z) for z in zip(*tape.asked))
        if len(b):
            lp = seg_logp(m.undo_out(bump(m.undo_code(codes) * (1 + ctx[b]) + ctx[b]))[:, 0], b, len(ctx))
            tape.add("undo", -lp[hit])
            if hit.any():
                many = torch.zeros(len(ctx), device=b.device).index_add(0, b, torch.ones(len(b), device=b.device))[b[hit]].log()
                self.tells = float((lp[hit].detach() + many).mean()), float(many.mean())             # how much a change says about the button that made it, and how much there is to say
        codes, b, turned = (torch.cat([x[k] for x in tape.turned]) for k in range(3))
        if len(b):
            which = (m.dial_values(torch.arange(self.c.dial, device=b.device))[None] - turned[:, None]).abs().argmin(-1)
            tape.add("undo", 0.5 * F.cross_entropy(m.undo_dial(bump(m.undo_code(codes) * (1 + ctx[b]) + ctx[b])), which, reduction="none"))

    def thought(self, m, tape, score, true, v):
        """Was going on worth it? It was as far as it made the choice better or the outlook truer. This is what the mind learns to expect of its next inner step."""
        if not tape.thought:
            return
        after = m.value(torch.cat([x["at"] for x in tape.thought])).split([len(x["who"]) for x in tape.thought])
        for x, new in zip(tape.thought, after):
            t, who = x["t"], x["who"]
            if t >= len(true):
                continue
            tape.add("value", F.smooth_l1_loss(new, true[t, who], reduction="none").sum(-1))
            with torch.no_grad():
                goal = true[t, who, MID]
                gain = (score[t, who] * x["changed"]).clamp(-1, 1) + ((v[t, who, MID] - goal).abs() - (new[:, MID] - goal).abs()) / m.spread[MID]
                each = (gain / (x["steps"] - 1).clamp(min=1)).clamp(-1, 1)
            for rows, said in x["worth"]:
                tape.add("worth", F.smooth_l1_loss(said, each[rows], reduction="none", beta=0.1))

    def apart(self, m, st, lay, tape, gen):
        """Many bodies are of use to each other only as long as they are not all the same. What they are, what their buttons do, where they could go and what stands in the field is kept from running into one corner."""
        x = tape.at[int(torch.randint(0, len(tape.at), (1,), generator=gen, device=gen.device))]
        here = x["known"] > 0
        things = [x["i"][here], x["phi"][here], tape.field if tape.field.requires_grad else None]
        if st.codes.live is not None:
            for kind in (BUTTON, DIAL):
                rows = ((st.codes.at >= 0) & (st.presses > 0) & (lay.eff_kind == kind)).nonzero()[:, 0][:512]
                things.append(st.codes.live[st.codes.at[rows]])
        for z in things:
            if z is not None and len(z) > 16:
                tape.add("apart", -room(z)[None])
        tape.count["apart"] = 1.0

    def late(self, m, tape, here):
        """The law of learning works for what comes long after this window. How well things will go from its end on is told by the outlook, and the outlook is asked what it owes to the plastic connections alone."""
        x = tape.at[-1]
        with held():
            y = m.plastic(tape.z, x["passed"])
            v = m.value(x["i"].detach(), x["w"].detach(), y, x["top"].detach(), x["goal"])
        tape.add("late", -((v / m.spread) * torch.tensor(self.c.weights, device=v.device)).sum(-1)[here])

    def far(self, m, tape, gen):
        """Several moments ahead without looking, with the moves that were really made."""
        t = len(tape.at)
        long = min(5, t - 2)
        if long < 2:
            return
        t0 = int(torch.randint(0, t - long, (1,), generator=gen, device=gen.device))
        both = lambda k, h=0: tape.at[t0 + h][k]                                                     # noqa: E731
        i, w, y, s, mid, gain, loud, heard, top, goal = (both(k) for k in ("i", "w", "y", "s", "mid", "gain", "loud", "heard", "top", "goal"))
        fit = mid, gain, loud
        for h in range(long):
            code = both("code", h)
            s, rest = m.foresee(i, w, y, s, fit, code, torch.zeros(len(i), device=i.device))
            if h:
                tape.add("far", ((s - both("s", h + 1).detach()) * gain).square().mean(-1).clamp(max=20) + 0.5 * F.smooth_l1_loss(rest[:, :2], both("true", h + 1)[:, :2], reduction="none").sum(-1), both("known", h + 1))
            feel = torch.cat([rest[:, :2], torch.zeros(len(i), m.c.feel - 2, device=i.device)], -1)
            i, w = m.core(i, w, s, fit, torch.zeros_like(s), code, top, feel, heard, y, goal)
            i = m.first_step(i, y)

    def jumps(self, m, tape):
        """Where a whole move led, foreseen in one step, so that thought reaches as far as its moves do."""
        if not tape.ends:
            return
        c, x = self.c, {k: torch.cat([e[k] for e in tape.ends])[:256] for k in ("state", "code", "s", "mid", "gain", "loud", "u", "c", "long", "end")}
        i, w, y, s = x["state"].split([c.fast, c.slow, c.post, c.sight], -1)
        s2, rest = m.foresee(i, w, y, s, (x["mid"], x["gain"], x["loud"]), x["code"], torch.ones(len(i), device=i.device))
        tape.add("jump", ((s2 - x["s"]) * x["gain"]).square().mean(-1).clamp(max=20) * 0.5 + F.smooth_l1_loss(rest[:, :2], torch.stack([x["u"], x["c"]], -1), reduction="none").sum(-1)
                 + F.smooth_l1_loss(rest[:, 3], x["long"].clamp(min=1).log(), reduction="none") + 0.2 * F.binary_cross_entropy_with_logits(rest[:, 2], x["end"], reduction="none"))

    def goals(self, m, tape, gen):
        """The space of goals learns that near means soon: what comes within a few moments is near, what comes much later and what others see is far. Goals point where bodies went, whether that was wanted or not, and reach just beyond what was
        reached."""
        t, n = len(tape.at), len(tape.at[0]["phi"])
        some = lambda a, b: torch.randint(a, max(a + 1, b), (n,), generator=gen, device=gen.device)  # noqa: E731
        near, late = max(1, t // 4), t // 2
        begin = some(0, t - late)
        end, later = begin + 1 + some(0, near), (begin + some(late, t)).clamp(max=t - 1)
        every = torch.arange(n, device=gen.device)
        phis, sure = torch.stack([x["phi"] for x in tape.at]), torch.stack([x["known"] for x in tape.at]) > 0
        ok = (sure[begin, every] & sure[end, every] & sure[later, every]).nonzero()[:, 0]
        if len(ok) > 1:
            a, b, far = (phis[x[ok], ok] for x in (begin, end, later))
            i, range_ = (torch.stack([x[k] for x in tape.at])[begin[ok], ok].detach() for k in ("i", "range_"))
            tape.add("near", F.softplus(-m.soon(a, b, range_)) + 0.5 * F.softplus(m.soon(a, far, range_)) + 0.5 * F.softplus(m.soon(a, b.roll(1, 0), range_)))
            k, went = 4, (far - a).detach()
            goal, _ = m.draw_goal(a.detach().repeat(k, 1), i.repeat(k, 1), torch.randn(k * len(ok), 8, generator=gen, device=gen.device), range_.repeat(k, 1))
            tape.add("draw", 10 * (1 - (goal.view(k, len(ok), -1) * (went / rms(went)[:, None])).mean(-1)).min(0).values)
        if tape.tried:
            seed, goal, far, there, range_ = (torch.cat(x) for x in zip(*tape.tried))
            phi, i = seed.split([self.c.goal, self.c.fast], -1)
            tape.add("reach", F.binary_cross_entropy_with_logits(m.can_reach(phi, goal, far, i, range_), there, reduction="none"))
        if tape.drawn:
            phi, i, chance, range_ = (torch.cat(x) for x in zip(*tape.drawn))
            goal, far = m.draw_goal(phi, i, chance, range_)
            with held():
                sure = m.can_reach(phi, goal, far, i, range_)
            tape.add("draw", (sure - math.log(0.35 / 0.65)).clamp(-4, 4).square() + (m.trace_back(goal) - chance).square().mean(-1))        # just beyond what it can reach, and never always the same

    def swallow(self, m, st, lay, tape, gen):
        """Courses that worked become single codes. The code has to bring back the whole course through the same hand that made it, better than the code of any other course, and the border gate learns where a code says most."""
        c = self.c
        if not tape.closed:
            return None
        x = {k: torch.cat([e[k] for e in tape.closed]) for k in tape.closed[0] if k != "t"}
        small = (lay.eff_count[x["who"]] <= c.quiver + 80)
        order = torch.argsort(x["worth"] - 1e6 * ~small, descending=True)[:40]
        order = order[small[order] & (x["worth"][order] > 0)]
        if len(order) == 0:
            return None
        x = {k: v[order] for k, v in x.items()}
        many, body = x["many"], x["who"]
        code = m.swallow(x["states"][..., : c.fast + c.slow], x["codes"], many)
        noisy = code + 0.1 * torch.randn(code.shape, generator=gen, device=code.device)
        k, at = (torch.arange(c.course, device=code.device)[None] < many[:, None]).nonzero().unbind(1)              # decision j: the at-th one of course k
        i, w, y = x["states"][k, at].split([c.fast, c.slow, c.post], -1)
        stop = m.stop(torch.cat([i, w, noisy[k]], -1))[:, 0]
        ends = F.binary_cross_entropy_with_logits(stop, (at == many[k] - 1).float(), reduction="none")
        chose = lay.eff_off[body[k]] + x["effs"][k, at]
        count = lay.eff_count[body[k]]
        j = torch.repeat_interleave(torch.arange(len(k), device=k.device), count)
        rows = lay.eff_off[body[k]][j] + torch.arange(len(j), device=k.device) - torch.repeat_interleave(torch.cumsum(count, 0) - count, count)
        keep = ~lay.is_move[rows] | (st.level[rows] > 0)
        j, rows = j[keep], rows[keep]
        felt = m.touch(st, lay, rows)
        c_rows, d_rows = (~lay.is_dial[rows]).nonzero()[:, 0], lay.is_dial[rows].nonzero()[:, 0]
        jc, jd, rd = j[c_rows], j[d_rows], rows[d_rows]
        hit = (rows[c_rows] == chose[jc]).nonzero()[:, 0]
        if len(rd):
            set_to = x["bins"][k[jd], at[jd], lay.dial_at[rd]].long()
            joints = torch.zeros(len(k), device=k.device).index_add(0, jd, torch.ones(len(jd), device=k.device)).clamp(min=1)

        def surely(codes):
            """How surely the hand makes every decision of the courses when these codes run."""
            h = m.weigh(felt, m.context(i, w, y, codes[k], x["goal"][k]), j)
            lp = seg_logp(m.hand_out(h[c_rows])[:, 0] - 2.0 * lay.is_move[rows[c_rows]], jc, len(k))
            out = torch.zeros(len(k), device=k.device).index_add(0, jc[hit], lp[hit])
            if len(rd):
                ld = -F.cross_entropy(m.hand_dial(h[d_rows]), set_to, reduction="none") * (lay.eff_kind[chose] == ACT)[jd]
                out = out + torch.zeros(len(k), device=k.device).index_add(0, jd, ld) / joints.sqrt()
            return out
        whole = lambda a: torch.zeros(len(body), device=k.device).index_add(0, k, a)                 # noqa: E731
        own, other = surely(noisy), surely(noisy.roll(1, 0))
        tape.add("swallow", ends - own)
        tape.add("swallow", many * F.softplus(whole(other - own)))                                   # its own code brings a course back, and the code of another course does not
        with torch.no_grad():
            says, gain = whole(own - other) / many, (whole(own) - x["said"]) / many
        self.usual_gain = 0.98 * self.usual_gain + 0.02 * float(gain.mean())                         # each worker's own
        tape.add("border", -(gain - self.usual_gain).clamp(-1, 1) * x["border"])
        return dict(code=code.detach(), worth=x["worth"], level=x["level"] + 1, says=says, who=body)
