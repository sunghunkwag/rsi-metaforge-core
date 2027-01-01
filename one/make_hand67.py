S = "/tmp/claude-0/s/727497978870/scratchpad/one/"; t = open(S + "hand66.py").read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
put("this body, and a hand of a few layers moves by it. Order, sign and unit make no difference, by the way it is built.\"\"\"", "this body, and a hand of a few layers moves by it. Order, sign and unit make no difference, by the way it is built.\nIt hears too what the last look has shown: which hand was the best, and which way every joint has to go for more to come; and it says what the place is worth to it where it stands.\"\"\"")
put("MORE, TIES, RELS, ODD, EVEN, ODDJ, WHOLE = 7, 7, 6, 6, 18, 2, 12", "MORE, TIES, RELS, ODD, EVEN, ODDJ, WHOLE = 9, 7, 6, 6, 18, 2, 12")
# the hand: two more that turn with the joints, and its word on what the place is worth
put("s.role, s.part = no(RO, 3 * S), no(RO, 4 * K + 1); s.a, s.b, s.c = nn.Linear(3 * S + 3 * K + MORE + RE, W)", "s.role, s.part = no(RO, 3 * S), no(RO, 6 * K + 1); s.worth = nn.Linear(W, 1); nn.init.zeros_(s.worth.weight); nn.init.zeros_(s.worth.bias); s.a, s.b, s.c = nn.Linear(3 * S + 5 * K + MORE + RE, W)")
put('''    def forward(s, codes, z, w, u, did, more):
        """z, w, u (visits, moments, readings), did (visits, moments, 3 or more, joints), more (visits, moments, MORE): what it does, (visits, moments, joints)"""''', '''    def forward(s, codes, z, w, u, did, more):
        """z, w, u (visits, moments, readings), did (visits, moments, 5, joints): its last three moves, the best of the hands that were tried last, and which way every joint should go; more (visits, moments, MORE): what it does, (visits, moments, joints), and what the place is worth to it, (visits, moments)"""''')
put("v, v0, v1, v2, bias = s.part(q).split([K, K, K, K, 1], -1); v0, v1, v2 = (torch.tanh(k) * J ** -.5 for k in (v0, v1, v2))", "v, *by, bias = s.part(q).split([K] * 6 + [1], -1); by = [torch.tanh(k) * J ** -.5 for k in by]")
put("x = m(s.a(torch.cat([z @ A, w @ B, u @ C, did[:, :, 0] @ v0, did[:, :, 1] @ v1, did[:, :, 2] @ v2, more, a[:, None].expand(-1, z.shape[1], -1)], -1)), s.ga); return torch.tanh(s.c(m(s.b(x), s.gb)) @ v.transpose(1, 2) + bias.transpose(1, 2))", "x = m(s.a(torch.cat([z @ A, w @ B, u @ C, *(did[:, :, i] @ k for i, k in enumerate(by)), more, a[:, None].expand(-1, z.shape[1], -1)], -1)), s.ga); x = m(s.b(x), s.gb); return torch.tanh(s.c(x) @ v.transpose(1, 2) + bias.transpose(1, 2)), s.worth(x)[..., 0]")
put("def shown(units, x, was, dt, clock, came, fresh, age, still):", '''def last_look(hands, y):
    """What the hand hears of a look: the best of the hands (tries, joints), which way every joint should go for more to come (joints,), and two numbers: how far the best lies above the others, and whether the look has told anything."""
    y = np.asarray(y, float); ok = np.isfinite(y); J = hands.shape[1]
    if ok.sum() < 4 or np.ptp(y[ok]) < 1e-9: return np.zeros(J), np.zeros(J), np.zeros(2)
    Y, H = y[ok] - y[ok].mean(), hands[ok] - hands[ok].mean(0); return hands[int(np.where(ok, y, -np.inf).argmax())], 2 * (H.T @ Y) / (np.sqrt((H ** 2).sum(0) * (Y ** 2).sum()) + 1e-12), np.array([Y.max() / (Y.std() + 1e-12) / 2, 1.])


def shown(units, x, was, dt, clock, came, fresh, age, still, told):''')
put("fresh, torch.log1p(age.clamp(max=VISIT)) / 6], -1)", "fresh, torch.log1p(age.clamp(max=VISIT)) / 6, told[..., 0], told[..., 1]], -1)")
# what was lived, with the teacher's word on the move and on the place, and with the last look where there was one
put('how = "r+" if os.path.exists(path + ".x") else "w+"; s.x, s.m, s.q, s.w, s.r = np.memmap(path + ".x", np.float32, how, shape=(much, VISIT, 2 * D)), np.memmap(path + ".m", np.float32, how, shape=(much, VISIT, 5)), np.memmap(path + ".q", np.int8, how, shape=(much, VISIT, 4, J))', 'how = "r+" if os.path.exists(path + ".x") else "w+"; s.x, s.m, s.q, s.w, s.r = np.memmap(path + ".x", np.float32, how, shape=(much, VISIT, 2 * D)), np.memmap(path + ".m", np.float32, how, shape=(much, VISIT, 8)), np.memmap(path + ".q", np.int8, how, shape=(much, VISIT, 5, J))')
put('"""x, was (visits, VISIT, D); m: dt, clock, came, came lately, fresh"""', '"""x, was (visits, VISIT, D); m: dt, clock, came, came lately, fresh, the two numbers of the last look, and what the place is worth by the teacher, in what comes a tick; did (visits, VISIT, 5, joints)"""')
put("s.m[i], s.q[i], s.w[i], s.r[i] = m, np.rint(4 * did), wait, np.rint(125 * label)", "s.m[i], s.q[i], s.w[i], s.r[i] = m, np.clip(np.rint(50 * did), -125, 125), wait, np.rint(125 * label)")
put("did = f(lived.q[who[:, None], when]).float() / 4;", "did = f(lived.q[who[:, None], when]).float() / 50;")
put("i = shown(units, x, was, m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f(when).float(), still); off = ((net(codes, *i[:3], did, i[3]) - label) ** 2).mean(); said = 0.", "i = shown(units, x, was, m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f(when).float(), still, m[..., 5:7]); does, worth = net(codes, *i[:3], did, i[3]); off = ((does - label) ** 2).mean(); goal = (m[..., 7] / units['g']).clamp(-5, 5); miss = F.smooth_l1_loss(worth, goal) / (goal.std() + .1); said = 0.")
put("    return off, said\n", "    return off, said, miss\n")
# in a visit
put("def moves(s, x, was, dt, clock, came, fresh, did):", "def moves(s, x, was, dt, clock, came, fresh, did, told, keeps=True):")
put('"""All (visits, ..); dt: one number"""', '"""All (visits, ..); dt: one number; did (visits, 5, joints), told (visits, 2): see last_look. What it does, and what the place is worth, in what has come a tick in the looks so far"""')
put("            if s.age < 8: s.sq += x[:, 0] ** 2\n            s.age += 1; i = shown(", "            if s.age < 8 and keeps: s.sq += x[:, 0] ** 2\n            s.age += keeps; i = shown(")
put("torch.full((n, 1), float(s.age - 1)), (s.sq / min(s.age, 8)).sqrt()[:, None]); return s.net(s.codes, *i[:3], f(did), i[3])[:, 0].numpy().astype(float)", "torch.full((n, 1), float(s.age - 1)), (s.sq / min(s.age, 8)).sqrt()[:, None], f(told)); a, v = s.net(s.codes, *i[:3], f(did), i[3]); return a[:, 0].numpy().astype(float), v[:, 0].numpy().astype(float)")
open(S + "hand67.py", "w").write(t)
