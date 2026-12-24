"""Worlds that do not exist. What was learned in two unrelated ones is crossed, and the mind practises in the result: it thinks, chooses and is surprised by its own world model. Dreams train thought, hand and value, never the world model.

What turns out best is turned into the code of one move and handed to a real body, which begins it at its next free moment."""
from __future__ import annotations

from types import SimpleNamespace

import torch
import torch.nn.functional as F

from .mind import gumbel, seg_logp, seg_pick
from .moment import ACT, BUTTON, DIAL, MID, MOVE, think, usual_range


def cross(m, st, lay, field, kin, gen):
    """Pairs of bodies from different families. A dream has the fast state and the sight of the first, half of the slow state and half of the plastic connections of the second, the buttons and moves of the first and some buttons of the second."""
    c, dev = m.c, st.device
    can = ((lay.eff_count - c.quiver <= 96) & (lay.eff_count > c.quiver) & (st.age > 8)).nonzero()[:, 0]
    if len(can) < 8:
        return None
    pick = lambda k: can[torch.randint(0, len(can), (k,), generator=gen, device=dev)]                # noqa: E731
    a, b = pick(c.dreams), pick(c.dreams)
    far = kin[a] != kin[b]
    a, b = a[far], b[far]
    k = len(a)
    if k == 0:
        return None
    half = lambda *s: torch.rand(*s, generator=gen, device=dev) < 0.5                                # noqa: E731
    d = SimpleNamespace(k=k, a=a, b=b)
    d.f, d.s, d.code, d.px, d.py = st.f[a], st.s[a], st.code[a], st.px[a], st.py[a]
    d.fit = st.mid[a], (st.span[a] + 1e-4).rsqrt()[:, None], (st.pace[a] + 1e-5).rsqrt()[:, None]
    d.w = torch.where(half(k, c.slow), st.w[a], st.w[b])
    d.z = torch.where(half(1, k, c.post, 1), st.z[:, a], st.z[:, b])
    # hands: everything of the first; of the second some buttons it has tried
    count = lay.eff_count[a]
    ja = torch.repeat_interleave(torch.arange(k, device=dev), count)
    ra = lay.eff_off[a][ja] + torch.arange(len(ja), device=dev) - torch.repeat_interleave(torch.cumsum(count, 0) - count, count)
    count_b = lay.eff_count[b]
    jb = torch.repeat_interleave(torch.arange(k, device=dev), count_b)
    rb = lay.eff_off[b][jb] + torch.arange(len(jb), device=dev) - torch.repeat_interleave(torch.cumsum(count_b, 0) - count_b, count_b)
    buttons = ~lay.has_dials[a]
    keep = (lay.eff_kind[rb] == BUTTON) & (st.presses[rb] > 0) & buttons[jb] & (torch.rand(len(rb), generator=gen, device=dev) < 8 / count_b[jb].float())
    ja, ra, jb, rb = ja, ra, jb[keep], rb[keep]
    j, r = torch.cat([ja, jb]), torch.cat([ra, rb])
    order = torch.argsort(j, stable=True)
    d.j, d.r = j[order], r[order]
    n_of = torch.zeros(k, dtype=torch.long, device=dev).index_add(0, d.j, torch.ones_like(d.j))
    kind = lay.eff_kind[d.r]
    d.lay = SimpleNamespace(n=k, n_eff=len(d.r), n_moves=c.quiver, eff_kind=kind, eff_body=d.j, eff_off=torch.cumsum(n_of, 0) - n_of, is_move=kind == MOVE, is_dial=kind == DIAL, has_dials=lay.has_dials[a])
    d.st = SimpleNamespace(device=dev, codes=st.codes[d.r].detach(), quiver=st.quiver[a], wants=half(k), goal_d0=torch.ones(k, device=dev))
    d.level = st.level[d.r]
    d.felt = m.touch(st, lay, d.r)
    with torch.no_grad():
        phi = m.gist(d.s, d.fit)
        d.goal, far = m.draw_goal(phi, d.f, torch.randn(k, 8, generator=gen, device=dev), usual_range(st.stray[a]))
        d.st.goal_d0, d.goal = far[:, 0], d.goal * d.st.wants[:, None]
        d.heard = m.listen(field, torch.cat([d.f, d.w], -1))[0]
        d.top = torch.zeros(k, c.code, device=dev)
    return d


def dream(m, st, lay, field, kin, rule, gen):
    """Returns the loss of a night, and for some real bodies a code to try at once."""
    c, dev = m.c, st.device
    d = cross(m, st, lay, field, kin, gen)
    if d is None:
        return None, None, {}
    k, q, dl = d.k, c.quiver, d.lay
    ok = ~dl.is_dial & (~dl.is_move | (d.level > 0))
    rows_c, rows_d = ok.nonzero()[:, 0], dl.is_dial.nonzero()[:, 0]
    b_c, b_d, nc = dl.eff_body[rows_c], dl.eff_body[rows_d], len(rows_c)
    rows, b = torch.cat([rows_c, rows_d]), torch.cat([b_c, b_d])
    many_d = torch.zeros(k, device=dev).index_add(0, b_d, torch.ones(len(b_d), device=dev)).clamp(min=1)
    u = cost = r = torch.zeros(k, device=dev)
    awake = torch.ones(k, dtype=torch.bool, device=dev)
    v, logp, ent, rs, thoughts, states, codes = [], [], [], [], [], [], []
    loss = torch.zeros((), device=dev)
    for t in range(c.dream_long + 1):
        with torch.no_grad():                                                                        # the world of the dream
            zero = torch.zeros(k, device=dev)
            mood = torch.stack([u, cost, zero, zero, zero, r], -1).clamp(-3, 3)
            nothing = torch.zeros(k, c.sight, device=dev)
            d.z = m.law(d.z, d.px, d.py, torch.tanh(m.law_err(torch.cat([nothing, d.code], -1))), mood)
            feel = torch.cat([u[:, None], cost[:, None], zero[:, None], r[:, None], torch.zeros(k, c.feel - 4, device=dev)], -1)
            d.f, d.w = m.core(d.f, d.w, d.s, d.fit, nothing, d.code, d.top, feel, d.heard, d.py, d.goal)
            d.px = m.passed(d.f, d.w)
            d.py = m.plastic(d.z, d.px)
        i1 = m.first_step(d.f, d.py)                                                                 # the mind in it
        val = m.value(i1, d.w, d.py, d.top, d.goal)
        v.append(val)
        if t == c.dream_long:
            break
        h = m.weigh(d.felt, m.context(i1, d.w, d.py, d.top, d.goal), dl.eff_body)
        lc, ld = m.hand_out(h[rows_c])[:, 0] - 2.0 * dl.is_move[rows_c], m.hand_dial(h[rows_d])
        th = think(m, d.st, dl, dict(i=i1, w=d.w, y=d.py, s=d.s, mid=d.fit[0], gain=d.fit[1], loud=d.fit[2], heard=d.heard, top=d.top, goal=d.goal, v=val), (rows_c, b_c, lc), (rows_d, b_d, ld), awake, gen)
        i = i1
        if th is not None:
            i, lc1 = th["i"], lc
            h = m.weigh(d.felt[rows] + m.hint(th["hint"][rows]), m.context(i, d.w, d.py, d.top, d.goal), b)
            trust = F.softplus(m.trust)
            lc, ld = m.hand_out(h[:nc])[:, 0] - 2.0 * dl.is_move[rows_c] + trust * th["hint"][rows_c, 0], m.hand_dial(h[nc:]) + trust * th["turn"]
            who = th["who"]
            loss = loss + 0.3 * (i1[who] - i[who].detach()).square().mean()
            thoughts.append((t, who, m.value(i[who], d.w[who], d.py[who], d.top[who], d.goal[who]), th))
        lp, ldp = seg_logp(lc, b_c, k), torch.log_softmax(ld, -1)
        pick = seg_pick(lc.detach() + gumbel(torch.randn(nc, generator=gen, device=dev)), b_c, k)
        bins = (ld.detach() + gumbel(torch.randn(ld.shape, generator=gen, device=dev))).argmax(-1)
        chose = rows_c[pick]
        move, act = dl.is_move[chose], dl.eff_kind[chose] == ACT
        lpd = torch.zeros(k, device=dev).index_add(0, b_d, ldp.gather(-1, bins[:, None])[:, 0]) / many_d.sqrt()
        logp.append(lp[pick] + lpd * act)
        ent.append(torch.zeros(k, device=dev).index_add(0, b_c, -lp.exp() * lp))
        if th is not None:
            with torch.no_grad():
                thoughts[-1] = (*thoughts[-1], (lp - seg_logp(lc1, b_c, k))[pick][who])
        with torch.no_grad():
            lib = d.st.quiver[torch.arange(k, device=dev), (chose - dl.eff_off).clamp(0, q - 1)]
            code = torch.where(move[:, None], m.library[lib.clamp(min=0)], torch.where(act[:, None], m.joined(d.st.codes[rows_d], m.dial_values(bins), b_d, k), d.st.codes[chose]))
            states.append(torch.cat([i, d.w, d.py], -1).detach()), codes.append(code)
            s2, rest = m.foresee(i, d.w, d.py, d.s, d.fit, code, move.float())
            u, cost = rest[:, 0].clamp(-1, 1), rest[:, 1].clamp(-1, 1)
            nearer = (m.along(m.gist(s2, d.fit) - m.gist(d.s, d.fit), d.goal) / d.st.goal_d0.clamp(min=0.01)).clamp(-1, 1)
            r = torch.where(d.st.wants, nearer, u - cost)
            rs.append(r)
            d.f, d.s, d.code = i.detach(), s2, code
    with torch.no_grad():
        vv, g, a = torch.stack(v), torch.tensor(c.gammas, device=dev), 0.0
        adv = torch.zeros(c.dream_long, k, len(c.gammas), device=dev)
        for t in reversed(range(c.dream_long)):
            a = rs[t][:, None] + g * vv[t + 1] - vv[t] + g * c.lam * a
            adv[t] = a
        true = adv + vv[:-1]
        score = rule.mix(m, adv)
    loss = loss - (score * torch.stack(logp)).mean() - c.entropy * torch.stack(ent).mean() + 0.5 * F.smooth_l1_loss(torch.stack(v[:-1]), true, reduction="none").sum(-1).mean()
    for t, who, vt, th, changed in thoughts:                                                          # was thinking worth it here?
        with torch.no_grad():
            goal = true[t, who, MID]
            each = (((score[t, who] * changed).clamp(-1, 1) + ((vv[t, who, MID] - goal).abs() - (vt[:, MID] - goal).abs()) / m.spread[MID]) / (th["steps"][who] - 1).clamp(min=1)).clamp(-1, 1)
        loss = loss + 0.3 * sum(F.smooth_l1_loss(said, each[at], beta=0.1) for at, said in th["worth"]) / c.dream_long + 0.5 * F.smooth_l1_loss(vt, true[t, who]) / c.dream_long
    # what was better than anything the mind expected goes to a real body
    with torch.no_grad():
        win = adv[0, :, MID]
        long = min(c.dream_long, c.course)
        best = win.topk(max(1, k // 8)).indices
        best = best[win[best] > 0]
        state = torch.stack(states[:long], 1)[best]
        gift = m.swallow(state[..., : c.fast + c.slow], torch.stack(codes[:long], 1)[best], torch.full((len(best),), long, device=dev))
    return loss, (d.a[best], gift), dict(dreams=k, dream_steps=sum(float(x[3]["steps"][x[1]].mean()) for x in thoughts) / max(1, len(thoughts)))
