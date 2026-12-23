"""The runs of rsi13/PLAN.md. Every command is one job on a hosted runner (.github/workflows/rsi13-runs.yml) and writes what it measured into --out.

  chain  --kind K --seed C              the chain of one seed: at every level the tries of its improver, the mind that is kept, and the next improver. Kinds: ``open`` remembers what it finds out;
                                        ``closed`` is the same system without that; others live in a smaller world (the plan says how large)
  arms   --kind K --seed C --level G    from the snapshot of level G, tries of several improvers, all with the units of that level: the new improver (new), the one before it, which made it (old), the
                                        old one with all that went into making the new one on top (more), the new one under other seeds (again), the old one after as large a change by lot (by lot)
  once   --kind K --seed C              for every level, one generation from birth with everything that the chain had spent by then, on tries and on looks
  exams  --kind K --seed C              every mind on every panel at every purse, and what the gates need beside that
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import pickle
import tempfile
import time
from pathlib import Path

import numpy as np

from rsi11 import engine as E
from rsi13 import chain as C, engine as N, improver as I, memory as Y, world as W
from rsi13.learn import Archive, learned, signature

ARMS = {"old": 2000, "more": 4000, "again": 6000, "by lot": 8000, "new": 10000}
NULLS = ("again", "by lot")                                      # changes that are no improvement: the gate has to be able to fail


def write(path: Path, what) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(path, "wb", mtime=0) as f:
        f.write(json.dumps(what, separators=(",", ":")).encode())


def bits(exam: np.ndarray) -> dict:
    """An exam in little room: 1 right, 0 not found out, 2 wrong, one character a quantity; and what it took."""
    return {"right": "".join("1" if r == 1 else "2" if r == -1 else "0" for r in exam[:, 0]), "units": exam[:, 1].tolist(), "asked": int(exam[:, 2].sum()), "questions": int(exam[:, 3].sum()),
            "cpu": round(float(exam[:, 4].sum() / 1e9), 3), "world": round(float(exam[:, 5].sum() / 1e9), 3)}


def row(r: dict) -> dict:
    out = {k: r[k] for k in ("who", "seed", "units", "own", "spent", "looked", "worth", "quantities", "answered", "forms", "rules", "joins", "concepts", "cpu", "wall")}
    out["settings"] = {k: float("%.6g" % v) for k, v in r["settings"].items()}
    out["look"] = bits(r["look"])
    if "worth2" in r:
        out["worth2"] = r["worth2"]
    if "judged" in r:
        out["judged"] = bits(r["judged"])
    return out


def open_exam(plan: dict) -> tuple:
    """The curated quantities outside of life: some for reporting (and for rehearsals), the others for choosing and judging."""
    pool = W.curated()["screen"]
    exam = np.random.default_rng(12).choice(pool, plan["open_exam"], replace=False)
    return np.sort(exam), np.setdiff1d(pool, exam)


def panels(plan: dict, seed: int, level: int) -> tuple:
    """New panels: for the improver to look at what it made, for its second look at the best, and for the examiner. None of it belongs to the world of life."""
    q = np.random.default_rng([seed, 5, level]).permutation(open_exam(plan)[1])
    a = plan["judge"]
    b = a + plan["look"][level]
    c = b + plan["second"][level]
    if len(q) < c:
        raise ValueError("not enough quantities to look at")
    return q[a:b], q[b:c], q[:a]


def choose(plan: dict, A: Archive, tries: list, look, second, remember: bool) -> tuple:
    """The improver looks at all tries on one panel, and at the best of them on another one: the try that is best on both together, and what the second look took."""
    few = sorted(tries, key=lambda r: (-r["worth"], r["seed"]))[:plan["finalists"]]
    cost = 0
    for r, e in zip(few, C.second_look(A, few, second, plan["purse"], remember)):
        r["worth2"] = C.worth(C.took(e), plan["purse"])
        cost += int(e[:, 1].sum())
    n, m = len(look), len(second)
    return min(few, key=lambda r: (-(n * r["worth"] + m * r["worth2"]), r["seed"])), cost


def parts(plan: dict) -> range:
    return range(W.PARTS if plan["pool"] == "sealed" else 3)


def panel(plan: dict, which) -> tuple:
    """A panel of the gates, made of one or several parts: sealed quantities in a registered run; in a rehearsal thirds of always the same curated ones."""
    which = [which] if isinstance(which, int) else which
    if plan["pool"] == "sealed":
        return "uncurated", np.concatenate([W.sealed(p) for p in which])
    exam = np.random.default_rng(13).permutation(open_exam(plan)[0])
    return "curated", np.concatenate([np.sort(exam[p::3]) for p in which])


def jumbled(t, rng):
    """A rule of the same shape, by lot: every operation another one of as many operands, what stands at the ends dealt out anew, other places."""
    t, n = t.copy(), int(t["n"])
    ends = [i for i in range(n) if t["op"][i] < 0 and t["op"][i] != -4 or t["op"][i] >= 0 and E.ARITY[int(t["op"][i])] == 0]
    deal = rng.permutation(ends)
    op, a, num = t["op"].copy(), t["a"].copy(), t["num"].copy()
    for i, j in zip(ends, deal):
        t["op"][i], t["a"][i], t["num"][2 * i:2 * i + 2] = op[j], a[j], num[2 * j:2 * j + 2]
    for i in range(n):
        o = int(t["op"][i])
        if o >= 0 and E.ARITY[o]:
            t["op"][i] = rng.choice(N.UNARY if E.ARITY[o] == 1 else N.BINARY)
        t["on"][i] = t["op"][i] == -2 or (t["op"][i] >= 0 and any(t["on"][t[k][i]] for k in "ab"[:E.ARITY[int(t["op"][i])]])) or (t["op"][i] == -4 and t["on"][t["a"][i]])
    k = int(t["np"]) if t["own"] != 2 else 1
    t["place"][:k] = rng.permutation(N.NPLACE)[:k]
    return t


def by_lot(old: I.Improver, new: I.Improver, had: Y.Memory, has: Y.Memory, seed: int) -> I.Improver:
    """The old improver after a change of the same kind and size as the one that made the new one, but by lot: as many rules more, of the same shapes, from which as much is expected; as many forms more,
    of the same shapes; the settings as far away in another direction. ``had``, ``has``: what the old and the new mind remember."""
    rng, have = np.random.default_rng([41, seed]), {signature(t) for t in old.mind.rules}
    at = [k for k, t in enumerate(new.mind.rules) if signature(t) not in have]
    n, more = len(old.mind.rules), {k: (jumbled(new.mind.rules[k], rng), 1) for k in at}
    m = C.copy.copy(C.widened(old.mind, more))                   # none of them is in the library yet: now each takes the place of the rule that it is a jumble of
    m.rate, m.dear = m.rate.copy(), m.dear.copy()
    m.rate[:, :, n:n + len(at)], m.dear[:, n:n + len(at)] = new.mind.rate[0][:, at], new.mind.dear[:, at]
    if hasattr(m, "by_kind"):
        m.by_kind = m.by_kind.copy()
        m.by_kind[:, :, n:n + len(at)] = new.mind.rate[0][:, at]
    lot = had.copy()
    for g, f in has.forms.items():
        if g not in had.forms:
            b = Y.jumbled(f[0], rng)
            if b is not None:
                lot._put(Y.alike(b), [b, *f[1:]])
    m.wholes = (lot.packed(), None)
    a, b = I.to_scale(old.settings), I.to_scale(new.settings)
    z = rng.standard_normal(len(a))
    return I.Improver(m, I.from_scale(a + np.linalg.norm(b - a) * z / np.linalg.norm(z)))


def keep_mind(out: Path, name: str, mind, A: Archive | None) -> None:
    """``A``: the archive whose memory goes with the mind, with how often every form was known again."""
    (out / "minds").mkdir(parents=True, exist_ok=True)
    m = A.memory.copy() if A is not None else None
    for g, n in A.recalled.items() if A is not None else ():
        if g in m.forms:
            m.forms[g][3] = n
    np.savez_compressed(out / "minds" / f"{name}.npz", **mind.pack(), **(m.pack() if m is not None else {}))


def load_mind(given: Path, name: str) -> tuple:
    """A mind, and what it remembers."""
    with np.load(given / "minds" / f"{name}.npz", allow_pickle=False) as f:
        z = {k: f[k] for k in f.files}
    m = Y.Memory.unpack(z) if "m_head" in z else Y.Memory()
    return N.Mind.unpack(z, (m.packed(), None)), m


def remade(A: Archive, r: dict, remember: bool):
    return learned(A, remember=remember, **I.use(r["settings"])[1])


def kind_of(plan: dict, kind: str) -> tuple:
    k = plan["kinds"][kind]
    return bool(k["remember"]), W.life(k["life"])


def run_chain(plan: dict, kind: str, seed: int, out: Path) -> None:
    remember, life = kind_of(plan, kind)
    A, line, levels, t0, cost = Archive(), [I.Improver()], [], time.time(), []
    state, full = out / "state", bool(plan["kinds"][kind].get("gates"))
    state.mkdir(parents=True, exist_ok=True)
    keep_mind(out, f"{kind}_{seed}_0", line[0].mind, None)
    for g, units in enumerate(plan["units"]):
        me, (look, second, judge) = line[-1], panels(plan, seed, g)
        parent_look, parent = C.exam(me.mind, "curated", look, plan["purse"]), C.exam(me.mind, "curated", judge, plan["purse"])
        if full:
            with open(state / f"{kind}_{seed}_{g}.pkl", "wb") as f:
                pickle.dump({"new": me, "old": line[-2] if g else None, "had": before if g else None, "archive": A, "parent": parent, "cost": list(cost)}, f, protocol=4)
        before = A.memory
        at = seed * 10 ** 7 + g * 10 ** 5
        with tempfile.TemporaryDirectory() as away:
            do = lambda jobs, judge: C.attempts({"new": me}, A, jobs, look, plan["purse"], judge, life, remember, away)
            tries = do([("new", at + i, units, True) for i in range(plan["work"])], ("curated", judge, plan["purse"]))
            tries += do([("new", at + 1000 + i, units, False) for i in range(plan["itself"])], None)
            b, looked = choose(plan, A, tries, look, second, remember)
            A = A.plus(C.brought(b))
        line.append(I.next_improver(me, tries, remade(A, b, remember)))
        cost.append(int(sum(r["spent"] + r["looked"] for r in tries) + parent_look[:, 1].sum() + looked))
        m = line[-1].mind
        levels.append({"level": g, "units": units, "archive": int(A.units), "parent look": bits(parent_look), "parent": bits(parent), "judge": judge.tolist(), "tries": [row(r) for r in tries], "kept": b["seed"],
                       "cost": cost[-1], "settings": line[-1].settings, "rules": [N.show(t) for t in m.rules], "concepts": [E.write(c) for c in m.tongue.bodies], "known": len(A.rules), "sentences": len(A.forms),
                       "forms": len(A.memory), "recalled": sum(A.recalled.values()), "forms used again": len(A.recalled), "asked": len(A.asked), "wall": round(time.time() - t0)})
        keep_mind(out, f"{kind}_{seed}_{g + 1}", m, A if remember else None)
        print(json.dumps({"level": g, "units": units, "cost": f"{cost[-1]:.2e}", "parent": round(float((parent[:, 0] == 1).mean()), 3), "judged": [round(float((r["judged"][:, 0] == 1).mean()), 3) for r in tries if r["own"]],
                          "looked": [round(r["worth"], 3) for r in tries], "rules": len(m.rules), "forms": len(A.memory), "concepts": len(m.tongue.bodies), "settings": {k: float("%.3g" % v) for k, v in line[-1].settings.items()},
                          "cpu": np.mean([r["cpu"] for r in tries], 0).round(1).tolist(), "wall": levels[-1]["wall"]}), flush=True)
        write(out / f"chain_{kind}_{seed}.json.gz", {"kind": kind, "seed": seed, "plan": plan, "levels": levels})


def run_arms(plan: dict, kind: str, seed: int, level: int, given: Path, out: Path) -> None:
    remember, life = kind_of(plan, kind)
    with open(given / "state" / f"{kind}_{seed}_{level}.pkl", "rb") as f:
        s = pickle.load(f)
    look, _, judge = panels(plan, seed, level)
    units, n, parent = plan["units"][level], plan["tries"], int((s["parent"][:, 0] == 1).sum())
    who = {"new": (s["new"], units), "old": (s["old"], units), "more": (s["old"], units + s["cost"][level - 1] / n), "again": (s["new"], units),
           "by lot": (by_lot(s["old"], s["new"], s["had"], s["archive"].memory, seed * 100 + level), units)}
    for arm in plan["arms"]:
        if arm in NULLS and level not in plan.get("null_levels", plan["arm_levels"]):
            continue
        jobs = [(arm, seed * 10 ** 7 + level * 10 ** 5 + ARMS[arm] + i, who[arm][1], True) for i in range(n)]
        tries = C.attempts({arm: who[arm][0]}, s["archive"], jobs, look, plan["purse"], ("curated", judge, plan["purse"]), life, remember)
        write(out / f"arm_{kind}_{seed}_{level}_{arm.replace(' ', '-')}.json.gz", {"kind": kind, "seed": seed, "level": level, "arm": arm, "tries": [row(r) for r in tries]})
        print("ARM", json.dumps({"arm": arm, "level": level, "units": who[arm][1], "more than the parent": [int((r["judged"][:, 0] == 1).sum()) - parent for r in tries]}), flush=True)


def run_once(plan: dict, kind: str, seed: int, given: Path, out: Path) -> None:
    """For every level from the second on: the improver of birth has everything that the chain had spent by then, in one level: as many tries, looked at on the chain's last panels. Looks are paid out
    of the same budget; what they will take is taken from what the chain's looks took on these panels."""
    remember, life = kind_of(plan, kind)
    with gzip.open(given / f"chain_{kind}_{seed}.json.gz", "rt") as f:
        levels, res = json.load(f)["levels"], []
    n = plan["work"] + plan["itself"]
    for g in range(2, len(levels) + 1):
        spent, at, last = sum(l["cost"] for l in levels[:g]), seed * 10 ** 7 + 9 * 10 ** 6 + g * 10 ** 4, levels[g - 1]
        looks = last["cost"] - sum(t["spent"] for t in last["tries"])
        look, second, judge = panels(plan, seed, g - 1)
        with tempfile.TemporaryDirectory() as away:
            tries = C.attempts({"once": I.Improver()}, Archive(), [("once", at + i, (spent - looks) / n, i < plan["work"]) for i in range(n)], look, plan["purse"], ("curated", judge, plan["purse"]), life, remember, away)
            b, looked = choose(plan, Archive(), tries, look, second, remember)
            A = Archive().plus(C.brought(b))
        keep_mind(out, f"{kind}_{seed}_once{g}", remade(A, b, remember), A if remember else None)
        res.append({"level": g, "budget": spent, "spent": int(sum(r["spent"] + r["looked"] for r in tries) + looked), "tries": [row(r) for r in tries], "kept": b["seed"]})
        write(out / f"once_{kind}_{seed}.json.gz", {"kind": kind, "seed": seed, "levels": res})
        print("once", g, f"{(spent - looks) / n:.2e}", f"budget {spent:.2e} spent {res[-1]['spent']:.2e}", [round(float((r["judged"][:, 0] == 1).mean()), 3) for r in tries], flush=True)


def run_exams(plan: dict, kind: str, seed: int, given: Path, out: Path) -> None:
    G, purse, res, full = len(plan["units"]), plan["purse"], [], bool(plan["kinds"][kind].get("gates"))
    names = [str(g) for g in range(G + 1)] + ([f"once{g}" for g in range(2, G + 1)] if full else [])
    def sit(who, mind, where, purse, seed_=99, note=""):
        pool, items = panel(plan, where) if where != "physics" else ("physics", range(len(W.rows("physics"))))
        e = C.exam(mind, pool, items, purse, seed_)
        res.append({"mind": who, "part": where, "purse": purse, "seed": seed_, "note": note, **bits(e)})
        return e
    done = lambda: write(out / f"exams_{kind}_{seed}.json.gz", {"kind": kind, "seed": seed, "exams": res})
    cpu = {}
    for n in names:                                              # every mind on every part and in another field, at every purse
        mind = load_mind(given, f"{kind}_{seed}_{n}")[0]
        for p in plan["purses"]:
            e = [sit(n, mind, which, p) for which in parts(plan)]
            sit(n, mind, "physics", p)
            if p == purse:
                cpu[n] = np.array([x[:, 4].sum() for x in e], float)
            print("exam", n, f"{p:.0e}", round(100 * float((np.concatenate(e)[:, 0] == 1).mean()), 1), flush=True)
        done()
    if full:                                                     # what the gates need beside that
        for g in range(1, G + 1):
            mind, has = load_mind(given, f"{kind}_{seed}_{g}")
            old, had = load_mind(given, f"{kind}_{seed}_{g - 1}")
            lot = by_lot(I.Improver(old), I.Improver(mind), had, has, seed * 100 + g).mind
            for which in parts(plan):
                sit(str(g), mind, which, purse, 98, "itself under another seed")
                sit(f"by lot {g}", lot, which, purse, 99, "the mind before after as large a change by lot")
            for n in [str(g - 1)] + ([f"once{g}"] if g > 1 else []):
                ratio = float(cpu[str(g)].sum() / cpu[n].sum())
                if ratio > 1.1:                                  # the first side took more time: the second gets as much more to spend
                    other = load_mind(given, f"{kind}_{seed}_{n}")[0]
                    for which in parts(plan):
                        sit(n, other, which, purse * ratio, 99, f"matched to the time of {g}")
                    print("matched", n, "to", g, round(ratio, 2), flush=True)
            done()
    print("done")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["chain", "arms", "once", "exams"])
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--kind", required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--level", type=int)
    p.add_argument("--given", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    plan = json.loads(a.plan.read_text())
    if (plan["pool"] == "sealed") != (os.environ.get("RSI13_REGISTERED") == "1"):
        raise SystemExit("the sealed parts go with a registered run, and only with one")
    a.out.mkdir(parents=True, exist_ok=True)
    if a.command == "chain":
        run_chain(plan, a.kind, a.seed, a.out)
    elif a.command == "arms":
        run_arms(plan, a.kind, a.seed, a.level, a.given, a.out)
    elif a.command == "once":
        run_once(plan, a.kind, a.seed, a.given, a.out)
    else:
        run_exams(plan, a.kind, a.seed, a.given, a.out)


if __name__ == "__main__":
    main()
