"""One tongue, second form: to say less wins nothing. argv: DIRECTORY THAT HOLDS studies, written by write_one.py before"""
import sys, pathlib
base = pathlib.Path(sys.argv[1]) / "studies/liquid_mind"
def change(name, *pairs):
    p = base / name; t = p.read_text()
    for a, b in pairs: assert t.count(a) == 1, (name, t.count(a), a[:90]); t = t.replace(a, b)
    p.write_text(t)
t = (base / "learn.py").read_text(); a = t.index("    def tongue(self, b: dict, o: dict) -> tuple:"); z = t.index("    def lessons(self, b: dict, o: dict) -> list:")
change("learn.py", (t[a:z], '''    def tongue(self, b: dict, o: dict) -> tuple:
        """However a world is wired, the same happens in it: the upper levels are to say the same of a moment whatever the wires it is seen through, in all slots but those that show what the hand does. Two sights agree
        better already when less is said of them, and then the eye would keep silent wherever it fails: so every direction in which a level moves counts the same, however loud it is, and nothing is won by moving less. Gives
        back how much is not the same, and the shares that are: of what changes in a stretch, by level, and of where it lies on the whole."""
        who, new = b["anew"]
        at = torch.tensor(SEEN, device=self.device)
        sure = b["sure"][at - 1][:, who].float().unsqueeze(-1)                                 # (moments, of them, 1)
        y, z = (v[1:, ..., MINE:] for v in (o["own"][:, at][:, :, who], new))
        y_mid, z_mid = ((v * sure).sum(1) / sure.sum(0).clamp_min(1) for v in (y, z))          # (L - 1, of them, N - MINE)
        mid, there = (y_mid + z_mid).mean(1, keepdim=True) / 2, (sure.sum(0) > 0).float()
        goes = [((v - v_mid.unsqueeze(1)) * sure).flatten(1, 2) for v, v_mid in ((y, y_mid), (z, z_mid))]
        lies = [(v_mid - mid) * there for v_mid in (y_mid, z_mid)]
        cov = lambda *vs: sum(v.transpose(1, 2) @ v for v in vs)                               # noqa: E731
        now = torch.stack([m / (2 * n.clamp_min(1)) for (u, v), n in ((goes, sure.sum()), (lies, there.sum())) for m in (cov(u, v), cov(u - v))])    # what both do, and what they do not have in common; (4, L - 1, W, W)
        with torch.no_grad():                                                                  # one update knows only a few stretches: how far they go along every direction, and how far apart, is known from all that came lately
            if self.words is None:
                self.words = self.mind.common[1:, MINE:, MINE:].clone().expand(4, -1, -1, -1).contiguous()
            usual = self.words.lerp_(now, .05)
            size, axes = torch.linalg.eigh(usual[0].double().cpu())
            axes = (axes * (size.clamp_min(0) + .03 * size.mean(-1, keepdim=True)).rsqrt().unsqueeze(1)).float().to(y.device)    # along these every level goes equally far
        goes, goes_off, lies, lies_off = axes.transpose(1, 2) @ now @ axes
        u_goes, u_goes_off, u_lies, u_lies_off = axes.transpose(1, 2) @ usual @ axes
        along = lambda m: m.diagonal(dim1=1, dim2=2)                                           # noqa: E731
        far = along(u_lies).clamp_min(1e-3)
        loss = along(goes_off).mean(1) - (u_goes_off * goes).sum((1, 2)) / goes.shape[-1] + (along(lies_off) / far - along(u_lies_off) * along(lies) / far.square()).mean(1)    # the slope of the share that is not the same
        return TONGUE * loss.sum(), (1 - along(u_goes_off).mean(1)).tolist() + (1 - (along(u_lies_off) / far).mean(1)).tolist()

'''),
('        self.dice, self.wires = np.random.default_rng([seed, 5]), np.random.default_rng([seed, 9])\n', '        self.dice, self.wires, self.words = np.random.default_rng([seed, 5]), np.random.default_rng([seed, 9]), None    # words: how the upper levels speak through two kinds of wires, see tongue\n'),
('        loss["tongue"], sign["tongue"] = self.tongue(b, o)\n', '        loss["tongue"], sign["tongues"] = self.tongue(b, o)\n'))
change("aside.py", ('"slots", "foresight") if', '"slots", "foresight", "tongues") if'))
print("written")
