"""The trial of the one practised hand (next56), with the mind in the loop: every world is visited twice, wired alike, with the same dice of the worlds and the same luck of time. In both ways the copies stay one.
Way 0: the tempo of today, two times eight held hands every eight moments; the best of them is held. Way 1: after every such look the copies go eight moments ahead: the first does as in way 0, the other three what the practised hand does (craft.py: one net for all
bodies, that finds out from the tried hands alone how this body is wired), two of them swaying; then all go on from where the best has come to, by what came and by what the hand says that place is worth. The slow weights stay as they are.
argv: PROGRAM CHECKPOINT OUT SEED STRETCHES WORLDS(lines "family name") NET.pkl [WORKERS] ; env LEAVE NICE UNTIL (after so many stretches nothing is tried out any more) OPEN (so many worlds open at once)"""
import sys, os, pickle, time; os.nice(int(os.environ.get("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("900"); sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import numpy as np, glob
if __name__ == "__main__":
    from studies.liquid_mind import unmet as U, life as F
    assert U.__file__.startswith(sys.argv[1]); L = F.LOOK
    class Both(U.Guest):
        looks_ = []
        def visit(self, names, seed, stretches):
            super().visit(names, seed, stretches); self.script = [(2 * i + way, x) for i, x in enumerate(names) for way in ((0, 1) if i % 2 else (1, 0))]
        def open(self, room):
            """as Guest.open, but both ways of a world begin with the same dice"""
            if not self.script: return room
            i, (family, name) = self.script[0]; players, (slow, ram) = self.known.get(name, 1), self.known.get(family, (.001, 30.)); n = 4 * players
            if n > min(room, 32) or len(self.packs) + len(self.coming) >= int(os.environ.get("OPEN", 56)) or self.packs and self.ram - self.crew.held.sum() < 4 * ram and F.machine()[1] < 1500: return room
            self.script.pop(0); load = [sum(p["cost"] / p.get("stride", 1) for p in self.packs + self.coming if p["hand"] == h) if h != self.sealed else 1e9 for h in range(self.hands)]; homes, idle = self.homes.setdefault(family, []), int(np.argmin(load))
            if idle not in homes and (not homes or min(load[h] for h in homes) > load[idle] + 1e-9): homes.append(idle)             # any helper may have a world of any family
            p = {"family": family, "name": name, "id": self.count["packs"], "hand": min(homes, key=lambda h: load[h]), "n": n, "cost": slow * n, "ram": ram * 4, "back": None, "road": 0, "gone": {}, "guest": i, "seed": int(np.random.default_rng([self.root, i // 2]).integers(2 ** 31))}; self.count["packs"] += 1
            p["term"], p["asked"] = self.crew.term[p["hand"]], self.crew.ask(p["hand"], "open", p["id"], name, 4, 4, p["seed"], 32, F.SIGHTS, None, 16, 0., False, None); self.coming.append(p); return n
        def guide(self, p):
            """only in one of both ways"""
            p["guided"] = False
            if p["guest"] % 2: super().guide(p)
        def arrive(self, p):
            super().arrive(p); p = self.packs[-1]; p["way"] = p["guest"] % 2; seen = bool(p["looks"] and p["joints"] and p["kinds"] and p["sheets"] and p["one"] and p["stays"])
            print("  opened", p["guest"], p["name"], "joints", p["joints"], "tries hands out" if p["looks"] else "tries nothing out", "guided" if p["guided"] else "as today" if not p["way"] else "CANNOT BE GUIDED", "" if seen else "NOTHING TO SEE", flush=True)
            if not seen: p["windows"] = 10 ** 6
        def end(self, p):
            self.met[p["guest"]].setdefault("guide", []).append((bool(p["guided"]), float(self.paper["lent"][:, p["at"][0]].mean()), float(self.paper["acts"][:, p["at"][0]].mean()))); super().end(p)
        def _try_out(self, mind, rows, acts, *more):
            """what is tried out, and what comes of it, is written down"""
            ask, answer, s, looking, asked = self.crew.ask, self.crew.answer, self.seat, {p["id"]: p for p in self.looking}, {}; place = self.y[:2].cpu().numpy().astype(np.float16)
            def asks(h, what, plan, *rest):
                asked.update({j: x[0] for j, x in plan.items()} if what == "futures" else {}); return ask(h, what, plan, *rest)
            def hears(i):
                told = answer(i)
                for j, x in told.items() if isinstance(told, dict) else ():
                    p = looking.get(j)
                    if p is None or j not in asked or not isinstance(x, tuple): continue
                    gain, cost, over, done, ticks, _, _, late = x; at = p["at"]
                    self.looks_.append({"guest": p["guest"], "name": p["name"], "family": p["family"], "way": p["way"], "joints": p["joints"], "age": int(s["age"][at[0]]), "stretch": p["windows"], "one": (s["twin"][at] >= 0) & (s["age"][at] < s["part"][at]), "late": float(late),
                                        "stays": p["stays"], "guided": p["guided"], "unit": np.where(s["met"][at] > 0, np.sqrt(s["square"][at]) + 1e-8, 0), "weigh": np.array(F.WEIGHTS)[0, :2] / mind.size[:2].cpu().numpy(), "hands": np.rint(np.asarray(asked[j]) * 4 + 4).astype(np.int8), "kinds": p["picked"].astype(np.int8) if "picked" in p else None,
                                        "now": s["turn"][at, :p["joints"]].astype(np.int8), "place": place[:, at].copy(), "raw": np.stack([gain, cost], -1).astype(np.float32), "over": np.asarray(over).copy(), "done": np.asarray(done).copy(), "ticks": np.asarray(ticks)})
                return told
            self.crew.ask, self.crew.answer = asks, hears
            try: return super()._try_out(mind, rows, acts, *more)
            finally: del self.crew.ask, self.crew.answer
    Both.until = int(os.environ["UNTIL"]) if os.environ.get("UNTIL") else None
    out, seed, stretches, names = sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), [tuple(l.split()) for l in open(sys.argv[6]) if l.strip()]; life = Both.take_up(sys.argv[2], workers=int(sys.argv[8]) if len(sys.argv) > 8 else 4, room=5e8, leave=float(os.environ.get("LEAVE", 1200)), scouts=0)
    known = pickle.load(open(sys.argv[7], "rb")); life.craft, life.practised = known["net"], known.get("practised", {}); nothing = [q for q in names if (lambda a, e: not a > 2 * e)(*life.practised.get(q[1], (1., 0.)))]; names = [q for q in names if q not in nothing]; print("a hand of", known["lessons"], "lessons;", len(names), "worlds are lived in both ways", flush=True)
    life.brink = min(life.brink, float(os.environ.get("LEAVE", 2500)))
    life.visit(names, seed, stretches); began = time.time(); k = 0
    def lay():
        pickle.dump({"met": life.met, "looks": life.looks_, "names": names, "seed": seed, "lessons": known["lessons"], "nothing": nothing}, open(out + ".new", "wb"), 5); os.replace(out + ".new", out)
    try:
        while life.script or life.packs or life.coming:
            life.go_on(); k += 1; lay() if k % 8 == 0 else None
            print(f"{time.time() - began:.0f} s | {len(life.packs)} worlds open, {len(life.script)} to come, {len(life.looks_)} looks, {sum(len(v['raw']) for v in life.met.values())} stretches", flush=True)
            if k > 1500 or os.path.exists(out + ".stop"): break
    finally: left = bool(life.script or life.packs or life.coming); lay(); life.finish()
    print("stopped before its end" if left else "end", flush=True); sys.exit(3 if left else 0)
