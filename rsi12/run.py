"""The runs of rsi12/PLAN.md. Every command is one job on a hosted runner (.github/workflows/rsi12-runs.yml) and writes what it measured into --out.

  chain  --seed C                     the chain of one seed: at every level the tries of its improver, the mind that is kept, and the next improver
  arms   --seed C --level G --arm A   the tries of another improver from the snapshot of level G: the improver before it (old), the same with the units that went into making the
                                      new one on top (more), the new one with other seeds (again), the new one with its knowledge shuffled (shuffled)
  once   --seed C                     one generation from birth with all units of the chain
  exams  --seed C                     the panels of the gates, and every mind at every purse
  beside                              other systems on the same quantities (beside.py)
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import pickle
import time
from pathlib import Path

import numpy as np

from rsi12 import chain as C, engine as N, improver as I, world as W
from rsi12.learn import Archive, learned

SEEDS = {"new": 0, "old": 2000, "more": 4000, "again": 6000, "shuffled": 8000, "once": 9000}


def write(path: Path, what) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(path, "wb", mtime=0) as f:
        f.write(json.dumps(what, separators=(",", ":")).encode())


def bits(exam: np.ndarray) -> dict:
    """An exam in little room: 1 right, 0 not found out, 2 wrong, one character a quantity; and what it took."""
    return {"right": "".join("1" if r == 1 else "2" if r == -1 else "0" for r in exam[:, 0]), "units": exam[:, 1].tolist(), "asked": int(exam[:, 2].sum()), "questions": int(exam[:, 3].sum()),
            "cpu": round(float(exam[:, 4].sum() / 1e9), 3), "world": round(float(exam[:, 5].sum() / 1e9), 3)}


def row(r: dict) -> dict:
    return {**{k: r[k] for k in ("who", "seed", "units", "spent", "area", "quantities", "answered", "rules", "concepts", "cpu", "wall")}, "settings": {k: float("%.6g" % v) for k, v in r["settings"].items()},
            "exam": bits(r["exam"])}


def screening(plan: dict, seed: int, level: int) -> np.ndarray:
    """A new panel of curated quantities, none of which belongs to the world of life."""
    return np.random.default_rng([seed, 5, level]).choice(open_exam(plan)[1], plan["screen"], replace=False)


def open_exam(plan: dict) -> tuple:
    """The curated quantities outside of life: some for reporting (and for rehearsals), the others for screening."""
    pool = W.curated()["screen"]
    exam = np.random.default_rng(12).choice(pool, plan["open_exam"], replace=False)
    return np.sort(exam), np.setdiff1d(pool, exam)


def panel(plan: dict, part: int) -> tuple:
    """The part'th panel of the gates: sealed quantities in a registered run; in a rehearsal always the same curated ones."""
    return ("uncurated", W.sealed(part)) if plan["pool"] == "sealed" else ("curated", open_exam(plan)[0])


def shuffled(new: I.Improver, seed: int) -> I.Improver:
    """As much changed, but at random: what the mind expects of every act is dealt out among the acts by lot."""
    m, rng = N.Mind.unpack(new.mind.pack()), np.random.default_rng([41, seed])
    p = rng.permutation(m.acts)
    m.rate, m.doing = np.ascontiguousarray(m.rate[:, :, p]), np.ascontiguousarray(m.doing[:, :, p])
    n = len(m.rules)
    m.rate[:, :, n:] = np.where(m.rate[:, :, n:] < -1e8, -8.0, m.rate[:, :, n:])      # every search stays possible
    s = dict(new.settings)
    birth = {k: I._to(k, v) for k, v in I.BIRTH.items()}
    move = np.array([I._to(k, v) - birth[k] for k, v in s.items()])
    return I.Improver(m, {k: I._from(k, birth[k] + d) for k, d in zip(s, rng.permutation(move))})


def keep_mind(out: Path, name: str, mind) -> None:
    (out / "minds").mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "minds" / f"{name}.npz", **mind.pack())


def run_chain(plan: dict, seed: int, out: Path) -> None:
    A, line, levels, t0 = Archive(), [I.Improver()], [], time.time()
    state = out / "state"
    state.mkdir(parents=True, exist_ok=True)
    keep_mind(out, f"{seed}_0", line[0].mind)
    for g, units in enumerate(plan["units"]):
        me, screen = line[-1], screening(plan, seed, g)
        parent = C.exam(me.mind, "curated", screen, plan["purse"])
        with open(state / f"{seed}_{g}.pkl", "wb") as f:
            pickle.dump({"new": me, "old": line[-2] if g else None, "archive": A, "parent": parent}, f, protocol=4)
        tries = C.attempts({"new": me}, A, [("new", seed * 10 ** 7 + g * 10 ** 5 + i, units) for i in range(plan["tries"])], screen, plan["purse"], plan["step"])
        best, settings = I.keep(tries)
        A = A.plus(best["found"])
        line.append(I.Improver(learned(A, **I.use(best["settings"])[1]), settings))
        levels.append({"level": g, "units": units, "archive": int(A.units), "screen": screen.tolist(), "parent": bits(parent), "tries": [row(r) for r in tries], "kept": best["seed"], "settings": settings,
                       "rules": [N.show(t) for t in line[-1].mind.rules], "concepts": [N.E.write(b) for b in line[-1].mind.tongue.bodies], "known": len(A.rules), "forms": len(A.forms),
                       "wall": round(time.time() - t0)})
        keep_mind(out, f"{seed}_{g + 1}", line[-1].mind)
        print(json.dumps({"level": g, "units": units, "parent": round(C.area(C.took(parent), plan["purse"]), 4), "tries": [round(r["area"], 3) for r in tries], "rules": len(line[-1].mind.rules),
                          "concepts": len(line[-1].mind.tongue.bodies), "wall": levels[-1]["wall"]}), flush=True)
        write(out / f"chain_{seed}.json.gz", {"seed": seed, "plan": plan, "levels": levels})


def run_arms(plan: dict, seed: int, level: int, arm: str, given: Path, out: Path) -> None:
    with open(given / "state" / f"{seed}_{level}.pkl", "rb") as f:
        s = pickle.load(f)
    units, U = plan["units"][level], plan["units"]
    who = {"old": s["old"], "more": s["old"], "again": s["new"], "shuffled": shuffled(s["new"], seed * 100 + level)}[arm]
    if arm == "more":
        units = units + U[level - 1]
    tries = C.attempts({arm: who}, s["archive"], [(arm, seed * 10 ** 7 + level * 10 ** 5 + SEEDS[arm] + i, units) for i in range(plan["tries"])], screening(plan, seed, level), plan["purse"], plan["step"])
    write(out / f"arm_{seed}_{level}_{arm}.json.gz", {"seed": seed, "level": level, "arm": arm, "tries": [row(r) for r in tries]})
    print(arm, level, [round(r["area"], 3) for r in tries])


def run_once(plan: dict, seed: int, out: Path) -> None:
    """The mind of birth explores with all units that the chain had, and one mind is made of it; as many tries, chosen on the last panel of the chain."""
    level = len(plan["units"]) - 1
    tries = C.attempts({"once": I.Improver()}, Archive(), [("once", seed * 10 ** 7 + SEEDS["once"] + i, float(sum(plan["units"]))) for i in range(plan["tries"])], screening(plan, seed, level), plan["purse"], plan["step"])
    best, _ = I.keep(tries)
    keep_mind(out, f"{seed}_once", learned(Archive().plus(best["found"]), **I.use(best["settings"])[1]))
    write(out / f"once_{seed}.json.gz", {"seed": seed, "tries": [row(r) for r in tries], "kept": best["seed"]})
    print("once", [round(r["area"], 3) for r in tries])


def load_mind(given: Path, name: str):
    with np.load(given / "minds" / f"{name}.npz", allow_pickle=False) as z:
        return N.Mind.unpack({k: z[k] for k in z.files})


def run_exams(plan: dict, seed: int, given: Path, out: Path) -> None:
    G, purse, res = len(plan["units"]), plan["purse"], []
    minds = {str(g): load_mind(given, f"{seed}_{g}") for g in range(G + 1)}
    minds["once"] = load_mind(given, f"{seed}_once")
    def sit(name, mind, part, purse, seed_=99, note=""):
        pool, which = panel(plan, part)
        e = C.exam(mind, pool, which, purse, seed_)
        res.append({"mind": name, "part": part, "purse": purse, "seed": seed_, "note": note, **bits(e)})
        write(out / f"exams_{seed}.json.gz", {"seed": seed, "exams": res})
        return e
    for g in range(1, G + 1):                                    # the gate of level g: mind g against mind g - 1 and against ``once``, on two parts of its own
        for part in plan["parts"][g - 1]:
            e = {n: sit(n, minds[n], part, purse) for n in (str(g), str(g - 1), "once")}
            sit(str(g), minds[str(g)], part, purse, 98, "itself under another seed")
            sit(f"shuffled {g}", shuffled(I.Improver(minds[str(g)]), seed * 100 + g).mind, part, purse, 99, "a change of the same size at random")
            for n in (str(g - 1), "once"):
                ratio = float(e[str(g)][:, 4].sum() / e[n][:, 4].sum())
                if ratio > 1.1:                                  # the first side took more time: the second gets as much more to spend
                    sit(n, minds[n], part, purse * ratio, 99, f"matched to the time of {g}")
        print("gate", g, flush=True)
    for part in (range(W.PARTS) if plan["pool"] == "sealed" else [0]):
        for p in plan["purses"]:
            for n in minds:
                if not any(r["mind"] == n and r["part"] == part and r["purse"] == p and r["seed"] == 99 for r in res):
                    sit(n, minds[n], part, p)
    print("done")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["chain", "arms", "once", "exams", "beside"])
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--seed", type=int)
    p.add_argument("--level", type=int)
    p.add_argument("--arm")
    p.add_argument("--given", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    plan = json.loads(a.plan.read_text())
    if (plan["pool"] == "sealed") != (os.environ.get("RSI12_REGISTERED") == "1"):
        raise SystemExit("the sealed parts go with a registered run, and only with one")
    a.out.mkdir(parents=True, exist_ok=True)
    if a.command == "chain":
        run_chain(plan, a.seed, a.out)
    elif a.command == "arms":
        run_arms(plan, a.seed, a.level, a.arm, a.given, a.out)
    elif a.command == "once":
        run_once(plan, a.seed, a.out)
    elif a.command == "exams":
        run_exams(plan, a.seed, a.given, a.out)
    else:
        from rsi12 import beside
        beside.main(plan, a.out)


if __name__ == "__main__":
    main()
