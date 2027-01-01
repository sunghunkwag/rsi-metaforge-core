"""One tongue, fifth form: only what goes on has to be the same, not where it lies; every stretch and every direction counts the same; what is hardly said counts as not the same; one broken update leaves no trace; and of a
picture nothing is told through other wires that no adapter would have told. argv: DIRECTORY THAT HOLDS studies, written by write_one.py and write_two.py before [plain: a stretch counts as much as goes on in it]"""
import sys, pathlib
base = pathlib.Path(sys.argv[1]) / "studies/liquid_mind"
def change(name, *pairs):
    p = base / name; t = p.read_text()
    for a, b in pairs: assert t.count(a) == 1, (name, t.count(a), a[:90]); t = t.replace(a, b)
    p.write_text(t)
t = (base / "learn.py").read_text(); a = t.index("    def tongue(self, b: dict, o: dict) -> tuple:"); z = t.index("    def lessons(self, b: dict, o: dict) -> list:")
change("learn.py", (t[a:z], '''    def tongue(self, b: dict, o: dict) -> tuple:
        """However a world is wired, the same goes on in it: the upper levels are to say the same of what goes on, whatever the wires it is seen through, in all slots but those that show what the hand does. Two sights
        agree better already when less is said of them, and then the eye would keep silent wherever it fails: so every direction in which a level moves counts the same, however loud it is, and so does every stretch. Where a
        stretch lies on the whole is not asked: one loud number that never changes in it would answer that alone, and drown the others. Gives back how much is not the same, and by level the share that is."""
        who, new = b["anew"]
        at = torch.tensor(SEEN, device=self.device)
        sure = b["sure"][at - 1][:, who].float().unsqueeze(-1)                                 # (moments, of them, 1)
        many = sure.sum(0, keepdim=True).clamp_min(1)
        goes = [(v - (v * sure).sum(1, keepdim=True) / many) * sure for v in (o["own"][1:, at][:, :, who, MINE:], new[1:, ..., MINE:])]    # (L - 1, moments, of them, N - MINE)
        loud = (sum(v.square().sum((1, 3), keepdim=True) for v in goes) / (2 * goes[0].shape[-1] * many) + .01).rsqrt()
        one, other = ((v * loud).flatten(1, 2) for v in goes)
        cov = lambda *vs: sum(v.transpose(1, 2) @ v for v in vs) / (2 * sure.sum().clamp_min(1))    # noqa: E731
        now = torch.stack([cov(one, other), cov(one - other)])                                 # what both do, and what they do not have in common: (2, L - 1, W, W)
        with torch.no_grad():                                                                  # one update knows only a few stretches: how far they go along every direction, and how far apart, is known from all that came lately
            size = lambda m: m.diagonal(dim1=-2, dim2=-1).mean(-1).nan_to_num(1., 1., 1.).view(*m.shape[:-2], 1, 1)    # noqa: E731
            if self.words is None:                                                             # before anything is known: as every level moves on the whole, and nothing the same
                usual = self.mind.common[1:, MINE:, MINE:]
                self.words = (usual / size(usual) * size(now[0])).expand_as(now).clone()
            if bool(now.isfinite().all()):
                self.words.lerp_(now, .05)
            strong, axes = torch.linalg.eigh(self.words[0].double().cpu())
            axes = (axes * (strong.clamp_min(0) + .03 * strong.mean(-1, keepdim=True)).rsqrt().unsqueeze(1)).float().to(one.device)    # along these every level goes equally far
        (all_, off), (u_all, u_off) = axes.transpose(1, 2) @ now @ axes, axes.transpose(1, 2) @ self.words @ axes
        along, whole = (lambda m: m.diagonal(dim1=1, dim2=2).mean(1)), torch.eye(all_.shape[-1], device=one.device)
        loss = along(off) - ((u_off + whole - u_all) * all_).sum((1, 2)) / len(whole)          # the slope of the share that is not the same; a direction in which hardly anything is said counts as not the same
        return TONGUE * loss.sum(), along(u_all - u_off).tolist()

'''))
change("wires.py", (
"def picture(x, dice):\n", "def picture(x, told, dice):\n"), (
'''    """(moments, FIELD * FIELD, PIECE) -> the same picture drawn in another size, turned, mirrored and in other colours."""''',
'''    """(moments, FIELD * FIELD, PIECE), and (moments, FIELD * FIELD): of which pieces anything has been told -> the same picture drawn in another size, turned, mirrored and in other colours, and of which pieces of this one."""'''), (
"    while k < FIELD:", "    w = told.reshape(m, FIELD, FIELD).repeat(EDGE, 1).repeat(EDGE, 2)                          # of which points anything has been told\n    while k < FIELD:"), (
"    q = p[:, i[:, None], i]\n", "    q, w = p[:, i[:, None], i], w[:, i[:, None], i]\n"), (
"        q = q.transpose(0, 2, 1, 3)\n", "        q, w = q.transpose(0, 2, 1, 3), w.transpose(0, 2, 1)\n"), (
"        q = q[:, ::-1]\n    if dice.random() < .5:\n        q = q[:, :, ::-1]\n", "        q, w = q[:, ::-1], w[:, ::-1]\n    if dice.random() < .5:\n        q, w = q[:, :, ::-1], w[:, :, ::-1]\n"), (
"    return np.clip(out, 0, 255).astype(np.uint8).reshape(m, FIELD, EDGE, FIELD, EDGE, 3).transpose(0, 1, 3, 2, 4, 5).reshape(m, FIELD * FIELD, PIECE)\n",
'''    told = np.zeros((m, side, side), bool)
    told[:, n:side - n, n:side - n] = w
    told = told.reshape(m, FIELD, EDGE, FIELD, EDGE).any((2, 4)).reshape(m, FIELD * FIELD)
    pieces = np.clip(out, 0, 255).astype(np.uint8).reshape(m, FIELD, EDGE, FIELD, EDGE, 3).transpose(0, 1, 3, 2, 4, 5).reshape(m, FIELD * FIELD, PIECE)
    return pieces * told[..., None], told
'''))
t = (base / "wires.py").read_text(); a = t.index("    x, told = laid_out(r, moments)\n")
change("wires.py", (t[a:], '''    x, told = laid_out(r, moments)
    drawn = np.zeros(told.shape[1], bool)
    for kind, at in sheets(r):
        if kind == "picture":                                                                  # what was told of one place is told of another now, and nothing of a place of which no body would have been told
            (x[:, at], told[:, at]), drawn[at] = picture(x[:, at], told[:, at], dice), True
        else:
            x[:, at] = planes(x[:, at], dice, r["where"][at]) if kind == "planes" else {"readings": readings, "symbols": symbols}[kind](x[:, at], dice)
    return x, np.logical_or.accumulate(told | (x.any(2) & ~drawn))
'''))
print("written")
if "plain" in sys.argv:
    change("learn.py", ("so every direction in which a level moves counts the same, however loud it is, and so does every stretch. Where a\n        stretch lies on the whole is not asked:", "so every direction in which a level moves counts the same, however loud it is. Where a stretch lies on the\n        whole is not asked:"),
        ("        loud = (sum(v.square().sum((1, 3), keepdim=True) for v in goes) / (2 * goes[0].shape[-1] * many) + .01).rsqrt()\n        one, other = ((v * loud).flatten(1, 2) for v in goes)\n", "        one, other = (v.flatten(1, 2) for v in goes)\n"))
    print("every stretch as loud as it is")
