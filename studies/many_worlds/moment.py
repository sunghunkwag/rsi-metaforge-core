"""One moment of hundreds of bodies: sense, feel, change every plastic connection, hear the field, run on, think, end or begin moves, press, foresee, speak to the field."""
from __future__ import annotations

import math

import torch
import torch.nn.functional as F

from .mind import Layout, Mind, gumbel, held, louder, rms, seg_logp, seg_pick

BUTTON, DIAL, MOVE, ACT = 0, 1, 2, 3
MID = 1                                                          # the horizon by which courses, moves and thoughts are weighed


class Codes:
    """What every button, joint and move has done so far. Some worlds have thousands of buttons, and a body presses one at a time: only codes that changed in this window live in a graph, all others lie still."""

    def __init__(self, kept):
        self.kept, self.live, self.at = kept, None, None         # at[row]: its place among the living, or -1

    def __getitem__(self, rows):
        if self.live is None:
            return self.kept[rows]
        at = self.at[rows]
        return torch.where((at >= 0)[..., None], self.live[at.clamp(min=0)], self.kept[rows])

    def put(self, rows, codes):
        if self.live is None:
            self.live, self.at = self.kept[:0], torch.full((len(self.kept),), -1, device=rows.device)
        new = rows[self.at[rows] < 0]
        if len(new):
            self.at[new] = torch.arange(len(self.live), len(self.live) + len(new), device=rows.device)
            self.live = torch.cat([self.live, self.kept[new]])
        self.live = self.live.index_copy(0, self.at[rows], codes)

    def settle(self):
        if self.live is not None:
            rows = (self.at >= 0).nonzero()[:, 0]
            self.kept = self.kept.index_copy(0, rows, self.live.detach()[self.at[rows]])
            self.live = self.at = None


class Bodies:
    """Everything that belongs to a body and not to the mind. `SEAT` and `STACK` are what every seat has; what belongs to pieces, buttons and joints is laid out in flat lists (`life.hand_over`)."""
    SEAT = {}                                                    # name: (shape after the seat, how it begins)
    for _k, _s in dict(f="F", w="W", s="S", shat="S", rest="4", code="C", px="J", py="I", phi="G", val="H", flow="E", goal="G", seed="G+F", wish_code="C", mid="S", span="", pace="", stray="").items():
        SEAT[_k] = (_s, 0.0)
    for _k in ("dval", "goal_d0", "goal_d", "goal_age", "age", "err_fast", "err_slow", "rho", "steer", "learn"):
        SEAT[_k] = ("", 0.0)
    for _k in ("wants", "has_goal", "wish", "was_awake"):
        SEAT[_k] = ("", False)
    SEAT.update(last=("", -1), depth=("", 0), quiver=("Q", -1), rc_len=("", 0), rc_ret=("", 0.0), rc_disc=("", 1.0), rc_v0=("", 0.0), rc_level=("", 0), rc_said=("", 0.0),
                rc_state=("R,F+W+I", 0.0), rc_code=("R,C", 0.0), rc_eff=("R", -1), rc_bins=("R,X", 0))
    STACK = dict(sk_code=("C", 0.0), sk_level=("", 0), sk_lib=("", -1), sk_eff=("", -1), sk_ret=("", 0.0), sk_disc=("", 1.0), sk_u=("", 0.0), sk_c=("", 0.0), sk_age=("", 0.0), sk_v0=("", 0.0), sk_from=("F+W+I+S", 0.0))

    def __init__(self, m: Mind, n: int, device):
        c = m.c
        self.dims = dict(F=c.fast, W=c.slow, S=c.sight, C=c.code, J=c.pre, I=c.post, G=c.goal, H=len(c.gammas), E=c.read, Q=c.quiver, R=c.course, X=c.dials_most)
        self.n, self.room, self.device = n, c.stack, device
        for k, (shape, start) in self.SEAT.items():
            setattr(self, k, self.blank(shape, start, n))
        for k, (shape, start) in self.STACK.items():
            setattr(self, k, self.blank("D" + ("," + shape if shape else ""), start, n))
        self.z = torch.zeros(c.trace, n, c.post, c.pre, device=device)
        self.total = None

    def blank(self, shape: str, start, n: int):
        size = [sum(self.room if x == "D" else self.dims[x] if x in self.dims else int(x) for x in part.split("+")) for part in shape.split(",") if part]
        kind = torch.bool if isinstance(start, bool) else torch.long if isinstance(start, int) else torch.float32
        return torch.full([n, *size], start, dtype=torch.int8 if shape == "R,X" else kind, device=self.device)

    def deepen(self):
        """There is no limit to moves within moves: when the room on the stack is used up it grows."""
        old, self.room = self.room, self.room * 2
        for k, (shape, start) in self.STACK.items():
            x = self.blank("D" + ("," + shape if shape else ""), start, self.n)
            setattr(self, k, torch.cat([getattr(self, k), x[:, old:]], 1))

    def tensors(self) -> dict:
        """Everything there is to keep between two windows."""
        return {k: v for k, v in self.__dict__.items() if torch.is_tensor(v)} | dict(codes=self.codes.kept)

    def load(self, x: dict):
        for k, v in x.items():
            setattr(self, k, Codes(v.to(self.device)) if k == "codes" else v.to(self.device))

    def let_go(self):
        """The graph ends here; what the bodies know goes on."""
        for k, v in self.__dict__.items():
            if torch.is_tensor(v) and (v.requires_grad or v.grad_fn is not None):
                setattr(self, k, v.detach())
        self.codes.settle()

    # -- moves in progress
    def top(self, m: Mind):
        d = (self.depth - 1).clamp(min=0)
        on = self.depth > 0
        i = torch.arange(self.n, device=self.device)
        return self.sk_code[i, d] * on[:, None], torch.where(on, self.sk_level[i, d], 1 << 20), on

    def push(self, who, code, level, lib, eff, state, v):
        if int(self.depth[who].max()) >= self.room:
            self.deepen()
        at = (who, self.depth[who])
        self.sk_code = self.sk_code.index_put(at, code)
        for k, x in dict(sk_level=level, sk_lib=lib, sk_eff=eff, sk_from=state, sk_v0=v).items():
            getattr(self, k)[at] = x
        for k, x in dict(sk_ret=0.0, sk_disc=1.0, sk_u=0.0, sk_c=0.0, sk_age=0.0).items():
            getattr(self, k)[at] = x
        self.depth = self.depth.index_add(0, who, torch.ones_like(who))


class Tape:
    """What a window leaves behind for the gradient rule. What does not matter for acting is only collected here and worked out at the end, for all moments in one sweep."""

    def __init__(self):
        self.r, self.v, self.logp, self.ent, self.awake, self.at = [], [], [], [], [], []
        self.asked, self.turned, self.seen = [], [], []
        self.thought, self.ends, self.closed, self.drawn, self.tried = [], [], [], [], []
        self.loss, self.count, self.field, self.worths = {}, {}, None, []

    def add(self, name: str, x, weight=None):
        """Collects a loss as a sum and a number of cases."""
        if x.numel():
            much = x.numel() if weight is None else weight.sum()
            self.loss[name] = self.loss.get(name, 0.0) + (x.sum() if weight is None else (x * weight).sum())
            self.count[name] = self.count.get(name, 0.0) + much


def usual_range(stray):
    """How far a body usually comes in any one direction of the space of goals in a few moments."""
    return 2 * (stray + 1e-4).sqrt()[:, None]


def steer(c, st: Bodies, u, cost, reached_for, dev):
    """The fixed steering function: utility against cost, or the way to a goal of one's own, and what can still be learned. Nothing in it is trained."""
    first = st.age == 1
    st.err_fast = torch.where(first, dev, torch.lerp(st.err_fast, dev, 1 / 24))
    st.err_slow = torch.where(first, dev, torch.lerp(st.err_slow, dev, 1 / 192))
    coming = ((st.err_slow - st.err_fast) / (st.err_slow + 1e-6)).clamp(0, 1)          # surprises count for as long as this place still teaches something
    st.learn = (dev / (st.err_slow + 1e-6)).clamp(0, 3) * coming * (st.age > 1)
    return torch.where(st.wants, reached_for, u - cost) + c.wonder * st.learn


def moment(m: Mind, st: Bodies, lay: Layout, field, see, world, tape: Tape | None, gen: torch.Generator):
    """`see`: places, contents and sizes of change of the pieces that changed. `world`: utility, cost, ended, started, awake per body; legal per effector. Returns what is said to the field and what every body does."""
    c, n, dev = m.c, lay.n, st.device
    here = lay.eff_count > 0
    every = torch.arange(n, device=dev)
    rand = lambda k: torch.rand(k, generator=gen, device=dev)                                       # noqa: E731
    u, cost, ended, started, awake, legal = (world[k] for k in ("u", "cost", "ended", "started", "awake", "legal"))
    before = torch.cat([st.f, st.w], -1)

    # -- sense, and what of it was foreseen wrongly
    st.col, st.total, s = m.sense(st.col, st.total, before, lay, see)
    known = ((st.age > 0) & here).float()
    with torch.no_grad():
        rate = (1 / st.age.clamp(min=1)).clamp(min=1 / 128)                                          # what is usual in this visit: the sight itself, how far sights are from it, how much they change in a moment
        st.span = torch.where(st.age > 0, torch.lerp(st.span, (s - st.mid).square().mean(-1), rate), 0.0)
        st.pace = torch.where(st.age > 0, torch.lerp(st.pace, (s - st.s).square().mean(-1), rate), 0.0)
        st.mid = torch.where(st.age[:, None] > 0, torch.lerp(st.mid, s, (rate / 2)[:, None]), s)
        fit = st.mid, (st.span + 1e-4).rsqrt()[:, None], (st.pace + 1e-5).rsqrt()[:, None]
    err = (s - st.shat).detach() * known[:, None] * fit[2]
    wrong = err.square().mean(-1)
    phi = m.gist(s, fit)
    with torch.no_grad():
        st.stray = torch.where(st.age > 0, torch.lerp(st.stray, (phi - st.phi).square().mean(-1), rate), 0.0)
        range_ = usual_range(st.stray)

    # -- goals of its own: how far, reached, given up
    with torch.no_grad():
        left = torch.where(st.has_goal, 1 - m.along(phi - st.seed[:, : c.goal], st.goal) / st.goal_d0.clamp(min=0.01), 0.0)          # 1 where it set out, 0 where it wants to be
        there = st.has_goal & (left <= 0)
        over = st.has_goal & (there | (st.goal_age >= 64))
        way = torch.where(st.has_goal, st.goal_d - left + there.float(), 0.0)
        r = steer(c, st, u, cost, way, wrong)
        st.goal_age, st.goal_d = st.goal_age + 1, left
        running = torch.arange(st.room, device=dev)[None] < st.depth[:, None]
        for k, x in dict(sk_ret=r, sk_u=u, sk_c=cost).items():
            setattr(st, k, getattr(st, k) + st.sk_disc * x[:, None] * running)
        st.sk_disc, st.sk_age = torch.where(running, st.sk_disc * c.gammas[MID], st.sk_disc), st.sk_age + running
        st.rc_ret, st.rc_disc = st.rc_ret + st.rc_disc * r, torch.where(st.rc_len > 0, st.rc_disc * c.gammas[MID], st.rc_disc)
        feel = torch.stack([u, cost, st.learn, r, ended.float(), started.float(), (~st.was_awake).float(), torch.log1p(st.age) / 8, st.wants.float(), left,
                            (st.depth > 0).float(), over.float()], -1)
        mood = torch.stack([u, cost, u - st.rest[:, 0], cost - st.rest[:, 1], st.dval, r], -1).clamp(-3, 3)

    # -- buttons, joints and moves are known by what they do
    felt_change = torch.tanh(m.effect(torch.cat([louder(s - st.s, known[:, None] * fit[2]), err, feel], -1)))
    if tape is not None:
        collect(st, lay, phi, felt_change, known, see, tape, gen)
        foreseen = dict(range_=range_, mid=fit[0], gain=fit[1], loud=fit[2], phi=phi, shat=st.shat, rest=st.rest[:, :3], true=torch.stack([u, cost, ended.float()], -1), known=known)
    with torch.no_grad():
        where_it_acts(st, lay, see)
    used = (st.trace != 0).any(-1).nonzero()[:, 0]
    if len(used):
        b, t = lay.eff_body[used], st.trace[used]
        old = st.codes[used]
        st.codes.put(used, m.mark(old, (felt_change - st.flow)[b], t, torch.log1p(st.presses[used])[:, None] / 4))
    st.flow = torch.lerp(st.flow, felt_change.detach(), rate[:, None])                                # what changes anyway, whatever one does

    # -- the law of learning, then the field, then the core
    z = m.law(st.z, st.px, st.py.detach(), torch.tanh(m.law_err(torch.cat([err, st.code], -1))), mood)
    heard, ears = m.listen(field, before)
    top, level, on = st.top(m)
    goal = st.goal * st.wants[:, None]
    f, w = m.core(st.f, st.w, s, fit, err, st.code, top, feel, heard, st.py, goal)
    x, y = m.passed(f.detach(), w.detach()), m.plastic(z, m.passed(f, w))                             # what the connections learn from trains them and not the core
    with torch.no_grad():
        begin = st.wants & (over | ~st.has_goal) & (st.age > 0)
        if tape is not None and over.any():
            tape.tried.append((st.seed[over], st.goal[over], st.goal_d0[over, None], there[over].float(), range_[over]))
        if begin.any():
            who = begin.nonzero()[:, 0]
            chance = torch.randn(len(who), 8, generator=gen, device=dev)
            new, far = m.draw_goal(phi[who], f[who], chance, range_[who])
            st.goal, st.seed = st.goal.index_copy(0, who, new), st.seed.index_copy(0, who, torch.cat([phi[who], f[who]], -1))
            st.goal_d0, st.goal_d, st.goal_age = st.goal_d0.index_copy(0, who, far[:, 0]), st.goal_d.index_fill(0, who, 1.0), st.goal_age.index_fill(0, who, 0.0)
            st.has_goal = st.has_goal | begin
            if tape is not None:
                tape.drawn.append((phi[who], f[who].detach(), chance, range_[who]))
        goal = st.goal * st.wants[:, None]

    # -- the first inner step; what all this is worth; do running moves end here?
    i1, top0 = m.first_step(f, y), top
    v = m.value(i1, w, y, top0, goal)
    logp = torch.zeros(n, device=dev)
    ent = torch.zeros(n, device=dev)
    with torch.no_grad():
        low = 0.02 * 0.5 ** (level.clamp(1, 30) - 1).float()                                        # no move holds a body for good
    p = low + (1 - low) * torch.sigmoid(m.stop(torch.cat([i1, w, top], -1))[:, 0])
    free = on & awake & ~ended
    stop = (free & (rand(n) < p)) | (on & ended)
    logp = logp + torch.where(free, torch.where(stop, p.clamp(min=1e-6).log(), (1 - p).clamp(min=1e-6).log()), logp)
    if stop.any():
        who = stop.nonzero()[:, 0]
        k = st.depth[who] - 1
        worth = st.sk_ret[who, k] + st.sk_disc[who, k] * v[who, MID].detach() - st.sk_v0[who, k]
        if tape is not None:
            tape.ends.append(dict(state=st.sk_from[who, k], code=st.sk_code[who, k].detach(), s=s[who].detach(), mid=fit[0][who], gain=fit[1][who], loud=fit[2][who], u=st.sk_u[who, k], c=st.sk_c[who, k], long=st.sk_age[who, k], end=ended[who].float(), worth=worth,
                                  lib=st.sk_lib[who, k], level=st.sk_level[who, k], who=who))
        st.depth = st.depth.index_add(0, who, -torch.ones_like(who))
        top, level, on = st.top(m)

    # -- what every button, joint and move seems good for now
    ok = legal & awake[lay.eff_body] & ~lay.is_dial & (~lay.is_move | ((st.level > 0) & (st.level < level[lay.eff_body])))
    ok, alike = one_for_all(lay, ok, ok & (st.presses == 0) & (lay.eff_kind == BUTTON), gen)
    rows_c, rows_d = ok.nonzero()[:, 0], (lay.is_dial & awake[lay.eff_body]).nonzero()[:, 0]
    b_c, b_d, nc = lay.eff_body[rows_c], lay.eff_body[rows_d], len(rows_c)
    rows, b = torch.cat([rows_c, rows_d]), torch.cat([b_c, b_d])
    felt = m.touch(st, lay, rows)
    h = m.weigh(felt, m.context(i1, w, y, top, goal), b)
    plus = alike[rows_c] - 2.0 * lay.is_move[rows_c]
    lc, ld = m.hand_out(h[:nc])[:, 0] + plus, m.hand_dial(h[nc:])

    # -- thought, for as long as it seems worth it
    i, steps, turned = i1, torch.ones(n, device=dev), torch.zeros((), device=dev)
    lc1, ld1 = lc, ld
    th = think(m, st, lay, dict(i=i1, w=w, y=y, s=s, mid=fit[0], gain=fit[1], loud=fit[2], heard=heard, top=top, goal=goal, v=v), (rows_c, b_c, lc), (rows_d, b_d, ld), awake, gen, tape)
    if th is not None:
        i, steps, trust = th["i"], th["steps"], F.softplus(m.trust)
        thinking = torch.zeros(n, dtype=torch.bool, device=dev)
        thinking[th["who"]] = True
        again = thinking[b].nonzero()[:, 0]
        h2 = m.weigh(felt[again] + m.hint(th["hint"][rows[again]]), m.context(i, w, y, top, goal), b[again])
        first_d = int((again < nc).sum())
        lc = lc.index_copy(0, again[:first_d], m.hand_out(h2[:first_d])[:, 0] + plus[again[:first_d]] + trust * th["hint"][rows[again[:first_d]], 0])         # what thought found out turns the hand at once
        ld = ld.index_copy(0, again[first_d:] - nc, m.hand_dial(h2[first_d:]) + trust * th["turn"][again[first_d:] - nc])
        turned = (seg_pick(lc.detach(), b_c, n) != seg_pick(lc1.detach(), b_c, n))[th["who"]].float().mean() if nc else turned

    # -- choose; if a move is chosen it is begun, and it chooses in its turn
    keep, stir = st.rho, (1 - st.rho.square()).sqrt()
    st.noise = keep[lay.eff_body] * st.noise + stir[lay.eff_body] * torch.randn(st.noise.shape, generator=gen, device=dev)
    st.shake = keep[lay.dial_body][:, None] * st.shake + stir[lay.dial_body][:, None] * torch.randn(st.shake.shape, generator=gen, device=dev)
    lpc = seg_logp(lc, b_c, n) if nc else lc
    pick = seg_pick(lc.detach() + gumbel(st.noise[rows_c]), b_c, n)
    acting = pick >= 0
    root = acting & (st.depth == 0)
    state = torch.cat([i, w, y, s], -1).detach()
    v_mid = v[:, MID].detach()
    wish = root & st.wish
    chosen = torch.where(acting, rows_c[pick.clamp(min=0)] if nc else pick, -1)
    logp = logp + torch.where(acting & ~wish, lpc[pick.clamp(min=0)] if nc else logp, torch.zeros_like(logp))
    if nc:
        many = torch.zeros(n, device=dev).index_add(0, b_c, torch.ones(nc, device=dev))
        ent = ent + torch.zeros(n, device=dev).index_add(0, b_c, -lpc.exp() * lpc) / many.clamp(min=2).log()
    first_choice, first_logp = chosen.clone(), torch.where(acting, lpc[pick.clamp(min=0)].detach() if nc else logp, torch.zeros_like(logp))
    ld_now, ctx_i = ld, i
    begun = (wish | (acting & lay.is_move[chosen.clamp(min=0)])).nonzero()[:, 0]
    rounds = 0
    while len(begun):
        rounds += 1
        dreamt = wish[begun] & (rounds == 1)
        eff = torch.where(dreamt, -1, chosen[begun])
        slot = (eff - lay.eff_off[begun]).clamp(min=0)
        lib = torch.where(dreamt, -1, st.quiver[begun, slot.clamp(max=c.quiver - 1)])
        code = torch.where(dreamt[:, None], st.wish_code[begun], m.library[lib.clamp(min=0)])
        st.push(begun, code, torch.where(dreamt, 1, st.level[eff.clamp(min=0)].long()), lib, torch.where(dreamt, -1, slot), state[begun], v_mid[begun])
        top, level, on = st.top(m)
        inside = torch.zeros(n, dtype=torch.bool, device=dev)
        inside[begun] = True
        sub_c = inside[b_c] & (~lay.is_move[rows_c] | ((st.level[rows_c] < level[b_c]) & (rounds < 3)))
        rc, rd = sub_c.nonzero()[:, 0], inside[b_d].nonzero()[:, 0]
        place = torch.cat([rc, rd + nc])
        hh = m.weigh(felt[place], m.context(ctx_i, w, y, top, goal), b[place])
        l2 = m.hand_out(hh[: len(rc)])[:, 0] + plus[rc]
        lp2 = seg_logp(l2, b_c[rc], n)
        pk = seg_pick(l2.detach() + gumbel(torch.randn(len(rc), generator=gen, device=dev)), b_c[rc], n)[begun]
        logp = logp.index_add(0, begun, lp2[pk])
        chosen = chosen.index_copy(0, begun, rows_c[rc[pk]])
        ld_now = ld_now.index_copy(0, rd, m.hand_dial(hh[len(rc):]))
        begun = begun[lay.is_move[chosen[begun]]]
    st.wish = st.wish & ~wish

    # -- press
    lpd = torch.log_softmax(ld_now, -1)
    bins = (ld_now.detach() + gumbel(st.shake[lay.dial_no[rows_d]])).argmax(-1)
    values = m.dial_values(bins)
    codes_d = st.codes[rows_d]
    dials = torch.zeros(n, device=dev).index_add(0, b_d, torch.ones_like(values)).clamp(min=1)
    set_so = torch.zeros(n, device=dev).index_add(0, b_d, lpd.gather(-1, bins[:, None])[:, 0]) / dials.sqrt()            # a body with eighty muscles pulls no harder than one with a single button
    logp = logp + set_so
    ent = ent + torch.zeros(n, device=dev).index_add(0, b_d, -(lpd.exp() * lpd).sum(-1) / math.log(c.dial)) / dials
    pressing = acting & ~lay.has_dials
    code = torch.where(lay.has_dials[:, None], m.joined(codes_d, values, b_d, n), torch.where(pressing[:, None], st.codes[chosen.clamp(min=0)], torch.zeros_like(st.code)))
    now = torch.zeros(lay.n_eff, device=dev)
    now[chosen[pressing]] = 1.0
    now[rows_d] = values
    top, level, on = st.top(m)
    slot = st.sk_eff[every, (st.depth - 1).clamp(min=0)]
    held_by = (on & (slot >= 0)).nonzero()[:, 0]
    now[lay.eff_off[held_by] + slot[held_by]] = 1.0
    st.trace = torch.cat([now[:, None], st.trace[:, :2]], -1)
    st.presses = st.presses + now.abs()

    # -- courses: what was decided at the root, one after the other, until the mind draws a border
    record(m, st, lay, tape, root & ~wish, ended, first_choice, first_logp + set_so.detach() * ~lay.is_move[first_choice.clamp(min=0)], code.detach(), rows_d, b_d, bins, torch.cat([i, w, y], -1).detach(), i1, w, v_mid, r, rand)

    # -- foresee what comes, speak to the field, go on
    shat, rest = m.foresee(i, w, y, s, fit, code, torch.zeros(n, device=dev))
    said, mouths = m.speak(torch.cat([i, w], -1), here)
    if tape is not None:
        tape.r.append(r), tape.v.append(v), tape.logp.append(logp), tape.ent.append(ent), tape.awake.append(acting)
        tape.field, tape.z = field, z
        tape.at.append(dict(i=i, w=w, y=y, s=s, heard=heard, top=top, goal=goal, code=code, passed=x.detach(), **foreseen))
        if th is not None:
            lp1, who = seg_logp(lc1, b_c, n) if nc else lc1, th["who"]
            tape.add("arrive", (i1[who] - i[who].detach()).square().mean(-1))
            apart = torch.zeros(n, device=dev).index_add(0, b_c, lpc.detach().exp() * (lpc.detach() - lp1))                                                       # the first step has to choose as long thought chose
            if len(rows_d):
                p2 = torch.log_softmax(ld.detach(), -1)
                apart = apart + torch.zeros(n, device=dev).index_add(0, b_d, (p2.exp() * (p2 - torch.log_softmax(ld1, -1))).sum(-1)) / dials.sqrt()
            tape.add("follow", apart[who])
            changed = torch.where(first_choice >= 0, (lpc.detach() - lp1.detach())[pick.clamp(min=0)] if nc else logp, torch.zeros(n, device=dev))[who]
            tape.thought.append(dict(t=len(tape.v) - 1, who=who, at=torch.cat([i, w, y, top0, goal], -1)[who], changed=changed, worth=th["worth"], steps=steps[who]))
    with torch.no_grad():
        st.dval = (v[:, MID] - st.val[:, MID]) * known
        st.pulse = dict(wrong=wrong[here].mean(), ears=ears[here].mean(), ears_wide=(ears[here] > 0.5).float().mean(), mouths=mouths.sum(0).mean(), steps=steps[awake].mean() if awake.any() else steps.mean(), on=on[here].float().mean(), depth=st.depth[here].float().mean(), deepest=st.depth.max(),
                        news=rms(heard)[here].mean(), law=(z - st.z)[:, here].abs().mean(), turned=turned)
    st.f, st.w, st.s, st.shat, st.rest, st.code, st.px, st.py, st.z, st.phi, st.val = i, w, s, shat, rest, code, x, y, z, phi.detach(), v.detach()
    st.steer, st.last, st.was_awake, st.age, st.asked = r, torch.where(pressing, chosen, -1), acting, st.age + 1, ok & ~lay.is_move
    local = torch.where(pressing, chosen - lay.eff_off - lay.n_moves, -1)
    return said, local, rows_d, bins


def one_for_all(lay, ok, new, gen):
    """Buttons that were never pressed in this visit are all alike to the mind. One of them, whichever it is this time, stands for all, with the weight of all: nothing changes but the work, and there are bodies with thousands of buttons."""
    rows = new.nonzero()[:, 0]
    alike = torch.zeros(lay.n_eff, device=ok.device)
    if len(rows):
        b = lay.eff_body[rows]
        many = torch.zeros(lay.n, device=ok.device).index_add(0, b, torch.ones(len(rows), device=ok.device))
        one = seg_pick(torch.rand(len(rows), generator=gen, device=ok.device), b, lay.n)
        one = rows[one[one >= 0]]
        ok = (ok & ~new).index_fill(0, one, True)
        alike[one] = many[lay.eff_body[one]].log()
    return ok, alike


def collect(st, lay, phi, change, known, see, tape, gen):
    """Notes for the end of the window: which button was it, told from the change alone, and what do the pieces look like, told from the whole sight."""
    n, at = lay.n, len(tape.v) * lay.n
    ask = (st.last >= 0) & (known > 0)
    rows = (st.asked & ask[lay.eff_body]).nonzero()[:, 0]
    b = lay.eff_body[rows]
    dials = (lay.is_dial & (st.trace[:, 0] != 0) & (known > 0)[lay.eff_body]).nonzero()[:, 0]
    tape.asked.append((st.codes[rows], at + b, rows == st.last[b]))
    tape.turned.append((st.codes[dials], at + lay.eff_body[dials], st.trace[dials, 0], torch.cat([phi, phi - st.phi, change], -1)))
    idx, x = see[0], see[1]
    few = torch.randint(0, max(1, len(idx)), (min(len(idx), 2 * n),), generator=gen, device=st.device)
    p = idx[few]
    b = lay.piece_body[p]
    tape.seen.append((at + b, lay.piece_pos[p], lay.piece_kind[p], x[few], known[b]))


def where_it_acts(st, lay, see):
    """A running account, for every button, of where the sight changes when it is pressed and not otherwise. Its place of action is where that is most so."""
    much = torch.zeros(len(lay.piece_body), device=st.device)
    much[see[0]] = see[2]
    who = ((st.last >= 0) & lay.has_table).nonzero()[:, 0]
    if len(who):
        eff = st.last[who]
        mask = torch.zeros(lay.n, dtype=torch.bool, device=st.device)
        mask[who] = True
        p = mask[lay.piece_body].nonzero()[:, 0]                 # all pieces of these bodies
        b = lay.piece_body[p]
        near = p - lay.piece_off[b]
        row = lay.table_off[b] + (st.last[b] - lay.eff_off[b] - lay.n_moves) * lay.piece_count[b] + near
        st.table[row] = torch.lerp(st.table[row], much[p], 0.3)
        best = seg_pick(st.table[row] - st.usual[p] + 1e-7 * near.float(), b, lay.n)[who]
        clear = (st.table[row] - st.usual[p])[best] > 1e-4
        st.place[eff] = torch.where(clear, p[best], st.place[eff])
    st.usual = torch.lerp(st.usual, much, 0.05)


def record(m, st, lay, tape, root, ended, choice, said, code, rows_d, b_d, bins, state, i1, w, v, r, rand):
    c, n = m.c, lay.n
    p = torch.sigmoid(m.border(torch.cat([i1, w], -1))[:, 0])
    draw = root & (rand(n) < p)
    full = root & (st.rc_len >= c.course)
    close = (draw | full | ended) & (st.rc_len >= 2)
    if tape is not None and close.any():
        who = close.nonzero()[:, 0]
        tape.closed.append(dict(who=who, t=len(tape.v), many=st.rc_len[who], states=st.rc_state[who].clone(), codes=st.rc_code[who].clone(), effs=st.rc_eff[who].clone(), bins=st.rc_bins[who].clone(), goal=(st.goal * st.wants[:, None])[who],
                                worth=st.rc_ret[who] + st.rc_disc[who] * v[who] - st.rc_v0[who], level=st.rc_level[who], said=st.rc_said[who], border=torch.where(draw, p.clamp(min=1e-6).log(), torch.zeros_like(p))[who]))
    with torch.no_grad():
        begin = close | draw | full | ended | (st.rc_len == 0)
        st.rc_len = torch.where(begin, 0, st.rc_len)
        fresh = root & (st.rc_len == 0)
        st.rc_ret, st.rc_disc, st.rc_said = (torch.where(begin, x, y) for x, y in ((0.0, st.rc_ret), (1.0, st.rc_disc), (0.0, st.rc_said)))
        st.rc_level = torch.where(begin, 0, st.rc_level)
        st.rc_v0 = torch.where(fresh, v, st.rc_v0)
        who = root.nonzero()[:, 0]
        if len(who):
            at, e = (who, st.rc_len[who]), choice[who]
            move = lay.is_move[e]
            lib = st.quiver[who, (e - lay.eff_off[who]).clamp(0, c.quiver - 1)]
            st.rc_state[at] = state[who]
            st.rc_code[at] = torch.where(move[:, None], m.library[lib.clamp(min=0)].detach(), code[who])
            st.rc_eff[at] = e - lay.eff_off[who]
            if len(rows_d):
                full_bins = torch.zeros(n, c.dials_most, dtype=torch.int8, device=st.device)
                full_bins[b_d, lay.dial_at[rows_d]] = bins.to(torch.int8)
                st.rc_bins[at] = full_bins[who]
            st.rc_level[who] = torch.maximum(st.rc_level[who], st.level[e].long())
            st.rc_said[who] += said[who]
            st.rc_len = st.rc_len.index_add(0, who, torch.ones_like(who))


def options(m, st, lay, who, choice, joints, gen):
    """First moves that thought can try out: the ones that seem best with some chance mixed in; for bodies with joints a few ways to set them all, and one move."""
    c, dev, k, n = m.c, st.device, len(who), lay.n
    (rows_c, b_c, lc), (rows_d, b_d, ld) = choice, joints
    at = torch.full((n,), -1, dtype=torch.long, device=dev)
    at[who] = torch.arange(k, device=dev)
    r = (at[b_c] >= 0).nonzero()[:, 0]
    r = r[torch.argsort(lc[r] + gumbel(torch.randn(len(r), generator=gen, device=dev)), descending=True, stable=True)]
    r = r[torch.argsort(at[b_c[r]], stable=True)]
    b = at[b_c[r]]
    first = torch.searchsorted(b, torch.arange(k, device=dev))
    rank = torch.arange(len(r), device=dev) - first[b]
    many = torch.zeros(k, dtype=torch.long, device=dev).index_add(0, b, torch.ones_like(b)).clamp(max=c.options)
    eff = torch.full((k, c.options), -1, dtype=torch.long, device=dev)
    keep = rank < c.options
    eff[b[keep], rank[keep]] = rows_c[r[keep]]
    eff = eff.gather(1, torch.arange(c.options, device=dev)[None] % many.clamp(min=1)[:, None])
    joint = lay.has_dials[who]
    act = lay.eff_off[who] + lay.n_moves
    a_move = torch.where(lay.is_move[eff], eff, -1).max(1).values
    eff = torch.where(joint[:, None], act[:, None], eff)
    eff[:, -1] = torch.where(joint & (a_move >= 0), a_move, eff[:, -1])
    move = lay.is_move[eff]
    lib = st.quiver[who[:, None], (eff - lay.eff_off[who][:, None]).clamp(0, c.quiver - 1)]
    codes = torch.where(move[..., None], m.library[lib.clamp(min=0)], st.codes[eff])
    rd, ways = (at[b_d] >= 0).nonzero()[:, 0], None
    if len(rd):
        rows, b = rows_d[rd], at[b_d[rd]]
        bins = (ld[rd][:, None] + gumbel(torch.randn(len(rd), c.options, c.dial, generator=gen, device=dev))).argmax(-1)
        flat = (b[:, None] * c.options + torch.arange(c.options, device=dev)[None]).reshape(-1)
        joined = m.joined(st.codes[rows][:, None].expand(-1, c.options, -1).reshape(-1, c.code), m.dial_values(bins).reshape(-1), flat, k * c.options).view(k, c.options, -1)
        codes, ways = torch.where((joint[:, None] & ~move)[..., None], joined, codes), (rd, b, bins)
    return codes, move.float(), eff, ways


def think(m, st, lay, now, choice, joints, awake, gen, tape=None):
    """Inner steps. Each of them may consult the world model: begin an imagined course, go on with it, or drop it for another one. What the steps mean is nobody's business but the mind's; what an imagined course would be worth turns the hand."""
    c, dev = m.c, st.device
    rand = lambda k: torch.rand(k, generator=gen, device=dev)                                       # noqa: E731
    i1 = now["i"]
    worth = m.worth(i1.detach())[:, 0]
    more = lambda x: rand(len(x)) < 0.02 + 0.96 * torch.sigmoid((x.detach() - m.price) / m.soft)     # noqa: E731
    go = awake & more(worth)
    if tape is not None:
        tape.worths.append(worth.detach()[awake])
    who = go.nonzero()[:, 0]
    if len(who) == 0 or c.thoughts < 2:
        return None
    k = len(who)
    with torch.no_grad():
        codes, jump, eff, ways = options(m, st, lay, who, choice, joints, gen)
    w, y, s, mid, gain_, loud, heard, top, goal, v0 = (now[x][who].detach() for x in ("w", "y", "s", "mid", "gain", "loud", "heard", "top", "goal", "v"))
    wants, d0 = st.wants[who], st.goal_d0[who].clamp(min=0.01)
    out, im = i1[who], [i1[who].detach(), w.clone(), s.clone()]
    ret, disc, tries, lead, steps = torch.zeros(k, device=dev), torch.ones(k, device=dev), torch.zeros(k, dtype=torch.long, device=dev), torch.zeros(k, dtype=torch.long, device=dev), torch.ones(k, device=dev)
    hint, found, said = torch.zeros(lay.n_eff, 2, device=dev), torch.zeros(k, c.options, device=dev), [(torch.arange(k, device=dev), worth[who])]
    a = torch.arange(k, device=dev)
    for j in range(c.thoughts - 1):
        inner = out[a]
        p = torch.sigmoid(m.restart(inner)[:, 0])
        new = (rand(len(a)) < p) | (j == 0)
        gate = (new.float() + p - p.detach())[:, None] if j else torch.ones(len(a), 1, device=dev)
        tries = tries.index_add(0, a, new.long())
        pick = torch.where(new, (tries[a] - 1) % c.options, torch.randint(0, c.options, (len(a),), generator=gen, device=dev))
        lead[a] = torch.where(new, pick, lead[a])
        code, jumps = codes[a, pick] + 0.5 * torch.tanh(m.bend(inner)), jump[a, pick]               # thought may bend what it tries into something that no button does
        xi, xw, xs = (torch.lerp(old[a], real, gate) for old, real in zip(im, (inner, w[a], s[a])))
        with held():
            fit = mid[a], gain_[a], loud[a]
            s2, rest = m.foresee(xi, xw, y[a], xs, fit, code, jumps)
            u, cost, _, long = rest.unbind(-1)
            feel = torch.cat([u[:, None], cost[:, None], torch.zeros(len(a), c.feel - 2, device=dev)], -1)
            f2, w2 = m.core(xi, xw, s2, fit, torch.zeros_like(s2), code, top[a], feel, heard[a], y[a], goal[a])
            f2 = m.first_step(f2, y[a])
            v2 = m.value(f2, w2, y[a], top[a], goal[a])
            nearer = (m.along(m.gist(s2, fit) - m.gist(xs, fit), goal[a]) / d0[a]).clamp(-3, 3)
        with torch.no_grad():
            fade = c.gammas[MID] ** torch.where(jumps > 0, long.clamp(0, 7).exp(), torch.ones_like(long))
            before, left = torch.where(new, 0.0, ret[a]), torch.where(new, 1.0, disc[a])
            got = before + left * torch.where(wants[a], nearer, u - cost)
            gain = ((got + left * fade * v2[:, MID] - v0[a, MID]) / m.spread[MID]).clamp(-3, 3)
            ret[a], disc[a] = got, left * fade
            hint[eff[a, lead[a]]], found[a, lead[a]] = torch.stack([gain, torch.ones_like(gain)], -1), gain
            for x, y2 in zip(im, (f2, w2, s2)):
                x[a] = y2
        note = torch.cat([f2, code, y[a], u[:, None], cost[:, None], v2, gain[:, None], gate, long[:, None] * 0.2, jumps[:, None], torch.zeros(len(a), 1, device=dev)], -1)
        inner = m.inner(inner, note)
        out = out.index_copy(0, a, inner)
        steps[a] += 1
        worth = m.worth(inner.detach())[:, 0]
        said.append((a, worth))
        if tape is not None and j < c.thoughts - 2:
            tape.worths.append(worth.detach())
        a = a[more(worth)]
        if len(a) == 0:
            break
    hint[lay.eff_kind == ACT] = 0
    turn = torch.zeros(len(joints[0]), c.dial, device=dev)
    if ways is not None:                                                                             # every way to set all joints at once was tried as a whole, and every joint takes its share of what that was worth
        rd, b, bins = ways
        size = torch.zeros(k, device=dev).index_add(0, b, torch.ones(len(b), device=dev)).sqrt()[b, None]
        turn[rd] = torch.zeros(len(rd), c.dial, device=dev).scatter_add(1, bins, (found * (1 - jump))[b] / size)
    every = torch.ones(len(i1), device=dev)
    return dict(who=who, i=i1.index_copy(0, who, out), hint=hint, turn=turn, steps=every.index_copy(0, who, steps), worth=said)
