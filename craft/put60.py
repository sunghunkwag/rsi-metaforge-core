"""next59 -> next60: what has been practised is a part of the mind: it is kept with it, and what was practised beside the life comes in from a file that lies beside the checkpoint. Run once, in a fresh copy: cd ways && cp -a next59 next60 && python put60.py"""
P = "/tmp/claude-0/s/727497978870/scratchpad/ways/next60/studies/liquid_mind/"
def change(f, *pairs):
    s = open(P + f).read()
    for a, b in pairs: assert s.count(a) == 1, (f, s.count(a), a[:90]); s = s.replace(a, b)
    open(P + f, "w").write(s)
change("life.py",
    ('"usual": self.usual, "scouted": self.scouted, "beside": self.beside, "places"', '"usual": self.usual, "scouted": self.scouted, "beside": self.beside, "craft": self.craft, "practised": self.practised, "places"'),
    ('"been", "usual", "scouted", "beside"):\n            setattr(self, k, kept[k])', '"been", "usual", "scouted", "beside", "craft", "practised"):\n            setattr(self, k, kept[k])'),
    ('        kept.setdefault("bold", {})                                                            # from before a goal could lie farther away than ghosts run\n',
     '        kept.setdefault("bold", {})                                                            # from before a goal could lie farther away than ghosts run\n'
     '        kept.setdefault("craft", None), kept.setdefault("practised", {})                       # from before hands were practised beside the life\n'),
    ('    @staticmethod\n    def _carry(kept: dict) -> list:\n', '    def take_hand(self, path: str) -> bool:\n'
     '        """What was practised beside the life since the last time, if it lies there: the one hand for all bodies as it is now, and where it has brought more than today\'s way. Bodies that are lived in already go on with the one they have."""\n'
     '        if not os.path.exists(path) or os.path.getmtime(path) <= self.count.get("hand", 0.):\n            return False\n'
     '        with open(path, "rb") as f:\n            new = pickle.load(f)                                                               # noqa: S301 - our own\n'
     '        self.craft, self.practised, self.count["hand"] = new["net"], new.get("practised", {}), os.path.getmtime(path)\n        return True\n\n'
     '    @staticmethod\n    def _carry(kept: dict) -> list:\n'))
change("unmet.py",
    ('ITSELF = ("slow", "library", "skills")    ', 'ITSELF = ("slow", "library", "skills", "craft", "practised")    '),
    ('kept.update({k: older[k] for k in ITSELF}, elders={})', 'kept.update({k: older.get(k) for k in ITSELF}, elders={}, practised=older.get("practised") or {})'),
    ('small = {**{k: kept[k] for k in ITSELF}, ', 'small = {**{k: kept.get(k) for k in ITSELF}, '))
change("__main__.py",
    ('            began_ = time.time()\n            signs, spent', '            began_ = time.time()\n            if life.take_hand(os.path.join(os.path.dirname(a.path) or ".", "hand.pkl")):\n                print("a hand has come in that was practised beside the life; it leads in", sum(x > 2 * e for x, e in life.practised.values()), "worlds it knows, and where it was never tried", flush=True)\n            signs, spent'))
print("through")
