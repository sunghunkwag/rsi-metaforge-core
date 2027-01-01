"""One tongue in four slots of the upper levels, and there what counts is how much is said the same, not how little is said otherwise. argv: DIRECTORY THAT HOLDS studies, written by write_one.py before"""
import sys, pathlib
base = pathlib.Path(sys.argv[1]) / "studies/liquid_mind"
def change(name, *pairs):
    p = base / name; t = p.read_text()
    for a, b in pairs: assert t.count(a) == 1, (name, t.count(a), a[:90]); t = t.replace(a, b)
    p.write_text(t)
t = (base / "learn.py").read_text(); a = t.index("    def tongue(self, b: dict, o: dict) -> tuple:"); z = t.index("    def lessons(self, b: dict, o: dict) -> list:")
change("learn.py", (t[a:z], '''    def tongue(self, b: dict, o: dict) -> tuple:
        """However a world is wired, the same happens in it: in the four slots behind those that show what the hand does the upper levels are to say of a moment what they would say of it through any other wires. Were they
        asked to differ as little as they can, they would fall silent wherever they fail. So what counts is how much they say in common, direction by direction: the volume of what both say against the volume of what they say
        otherwise. What only one kind of wires can tell stays in the other slots. Gives back a number with the slope of that, and how many directions are common, by level: in what changes in a stretch, and
        in where it lies on the whole."""
        who, new = b["anew"]
        at = torch.tensor(SEEN, device=self.device)
        sure = b["sure"][at - 1][:, who].float().unsqueeze(-1)                                 # (moments, of them, 1)
        y, z = (v[1:, ..., MINE:2 * MINE] for v in (o["own"][:, at][:, :, who], new))
        y_mid, z_mid = ((v * sure).sum(1) / sure.sum(0).clamp_min(1) for v in (y, z))          # (L - 1, of them, MINE)
        mid, there = (y_mid + z_mid).mean(1, keepdim=True) / 2, (sure.sum(0) > 0).float()
        goes = [((v - v_mid.unsqueeze(1)) * sure).flatten(1, 2) for v, v_mid in ((y, y_mid), (z, z_mid))]
        lies = [(v_mid - mid) * there for v_mid in (y_mid, z_mid)]
        cov = lambda *vs: sum(v.transpose(1, 2) @ v for v in vs)                               # noqa: E731
        now = torch.stack([m / (2 * n.clamp_min(1)) for (u, v), n in ((goes, sure.sum()), (lies, there.sum())) for m in (cov(u, v), cov(u - v))])    # what both say, and what they do not have in common; (4, L - 1, W, W)
        with torch.no_grad():                                                                  # one update knows only a few stretches: how far they go along every direction, and how far apart, is known from all that came lately
            if self.words is None:
                self.words = self.mind.common[1:, MINE:2 * MINE, MINE:2 * MINE].clone().expand(4, -1, -1, -1).contiguous()
            usual = self.words.lerp_(now, .05).double().cpu()
            wide = usual.shape[-1]
            floor = .1 * torch.eye(wide, dtype=usual.dtype)                                    # what is fainter than this says nothing: a healthy level moves by 1 along every direction
            size, axes = torch.linalg.eigh(usual[0] + floor)
            axes = axes * size.rsqrt().unsqueeze(1)
            size, turn = torch.linalg.eigh(axes.transpose(1, 2) @ (usual[1] + floor) @ axes)
            axes = axes @ turn                                                                 # along these every level goes equally far, and what is common stands apart from what is not, however loud either is
            along = lambda m: (axes.transpose(1, 2) @ m @ axes).diagonal(dim1=1, dim2=2)       # noqa: E731
            both, off = along(usual[2] + floor), along(usual[3] + floor)                 # where stretches lie is known of too few for a volume: along these axes, one by one
            pull = torch.stack([axes @ torch.diag_embed(1 / v) @ axes.transpose(1, 2) for v in (torch.ones_like(size), size, both, off)]).to(now)
            same = [(1 - size).sum(1), ((both - off) / both).sum(1)]
        loss = ((pull[1] * now[1]).sum() - (pull[0] * now[0]).sum() + (pull[3] * now[3]).sum() - (pull[2] * now[2]).sum()) / wide
        return TONGUE * loss, torch.cat(same).tolist()

'''),
('        self.dice, self.wires = np.random.default_rng([seed, 5]), np.random.default_rng([seed, 9])\n', '        self.dice, self.wires, self.words = np.random.default_rng([seed, 5]), np.random.default_rng([seed, 9]), None    # words: how the upper levels speak through two kinds of wires, see tongue\n'),
('        loss["tongue"], sign["tongue"] = self.tongue(b, o)\n', '        loss["tongue"], sign["tongues"] = self.tongue(b, o)\n'))
change("aside.py", ('"slots", "foresight") if', '"slots", "foresight", "tongues") if'))
print("written")
