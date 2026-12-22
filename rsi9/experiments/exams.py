"""The exams of the registered test (or, with ``--pool dev``, of its rehearsal).

    python -m rsi9.experiments.exams awake  --lives DIR --seed 1 --neutral 2 --pool sealed --part 0 --parts 3 --out FILE
    python -m rsi9.experiments.exams asleep --lives DIR --seed 1 --neutral 2 --pool sealed --out FILE
    python -m rsi9.experiments.exams others --pool sealed --out FILE

``awake``: every stream is given to every job; each job has the same computing to rewrite a learner
for the first half of the stream, and the second half is scored. ``asleep``: the same learner is
handed to two improvers that rewrite it for all kinds; the successors are scored on whole streams
without any rewriting. ``others``: standard compressors on the same streams.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import time
from pathlib import Path

import numpy as np

from rsi9 import engine as E
from rsi9 import exam, world
from rsi9.life import ARMS, Improver, Record, Sleep, Wake, improver_of, sleep, state

# A learner of fifteen slots written by hand (contexts of the last 0 to 6 bytes, a word, single earlier
# bytes, what followed last time, places in records of two and four bytes). No life met it. The
# improvers of the swap tests all start from it.
BY_HAND = ("", "0b", "0b1b", "0b1b2b", "0b1b2b3b", "0b1b2b3b4b5b", "0b1b2b3b4b5bl", "s7*0b+00b88*<?", "1b", "2b", "3b",
           "0b1bl", "0b1b2bl0b", "p2%1b", "p4%3b", "!")
AGES = (0, 4, 8, 16, 32, 64, 128, 256)
MORE = 1.25                  # the computing of the controls "birth+", "frozen+" and "author birth+"


def panel(pool: str):
    """(kind, instance, stream): every instance of every sealed kind, or the development instance of the others."""
    if pool == "sealed":
        return [(k, i, world.stream(k, i)) for i in range(4) for k in world.kinds("sealed")]
    return [(k, world.DEV_INSTANCE, world.stream(k, world.DEV_INSTANCE)) for p in ("gate", "train") for k in world.kinds(p)]


def load(lives, arm, seed):
    return json.loads((Path(lives) / f"life_{arm}_{seed}.json").read_text())


def save(path, d) -> None:
    tmp = str(path) + ".tmp"
    Path(tmp).write_text(json.dumps(d))
    os.replace(tmp, path)


def awake_jobs(L: dict, neutral: Record) -> dict:
    """name -> (improver, record, learner to rewrite, share of the computing). In a job whose name begins
    with ``one by one`` there is no council: lines are tried in full, one after another."""
    end, blank = len(L["self"]["days"]) - 1, Improver("self", E.BLANK)
    known = {}

    def of(arm, day):
        """The improver, the record and the learner of an arm at the end of a day."""
        if (arm, day) not in known:
            learner, rec = state(L[arm], day)
            known[arm, day] = (improver_of(arm, learner), rec, learner)
        return known[arm, day]
    jobs = {"birth": (blank, Record(), E.BLANK, 1.0), "birth+": (blank, Record(), E.BLANK, MORE)}
    # systems: their own learner, rewritten by their own improver with their own record, on the last day
    # and, for the first two arms, at every earlier age
    for arm in ARMS:
        for day in [d for d in AGES if 0 < d < end and arm in ("self", "frozen")] + [end]:
            jobs[f"system {arm} {day}"] = (*of(arm, day), 1.0)
        if arm == "frozen":
            jobs[f"system frozen {end}+"] = (*of(arm, end), MORE)
    # swap of the author: one learner to rewrite, one record (of another life, in which no learner wrote)
    jobs["author last"] = (Improver("self", state(L["self"], end)[0]), neutral, BY_HAND, 1.0)
    birth = Improver("self", E.BLANK)
    jobs["author birth"] = (birth, neutral, BY_HAND, 1.0)
    jobs["author birth+"] = (birth, neutral, BY_HAND, MORE)
    # swap of the improver as it was at an age: author and record of that day; one learner to rewrite
    for day in sorted({d for d in AGES if d < end} | {end}):
        jobs[f"improver self {day}"] = (*of("self", day)[:2], BY_HAND, 1.0)
    jobs[f"one by one, improver self {end}"] = (*of("self", end)[:2], BY_HAND, 1.0)
    for arm in ("frozen", "hand", "soup"):
        jobs[f"improver {arm} {end}"] = (*of(arm, end)[:2], BY_HAND, 1.0)
    return jobs


def awake(a) -> None:
    L = {arm: load(a.lives, arm, a.seed) for arm in ARMS}
    other = load(a.lives, "hand", a.neutral)
    jobs = awake_jobs(L, state(other, len(other["days"]) - 1)[1])
    out = {"seed": a.seed, "neutral": a.neutral, "core": E.CORE or "repaired", "days": len(L["self"]["days"]) - 1, "pool": a.pool, "part": a.part, "study": {}, "rows": []}
    for name, (imp, rec, _, _) in jobs.items():                    # an author reads its record once, before the exam
        c, w = time.process_time(), E.METER.ns
        if imp.mode == "self":
            imp.study(rec)                                         # (an author that has two jobs has read it at the first)
        out["study"][name] = {"cpu": time.process_time() - c, "work": E.METER.ns - w}
    names, cfg = list(jobs), Wake(work=a.work)
    for n, (k, i, x) in enumerate(panel(a.pool)):
        if n % a.parts != a.part or n // a.parts >= a.most:
            continue
        done = {}
        for j in range(len(names)):                                                     # interleaved, the order rotating
            name = names[(j + n // a.parts) % len(names)]
            imp, rec, learner, share = jobs[name]
            done[name] = exam.acquire(imp, rec, learner, x, 1000 * a.seed + n, dataclasses.replace(cfg, work=cfg.work * share, council=not name.startswith("one by one")))
        for name in names:
            r = done[name]
            out["rows"].append({"kind": k, "instance": i, "job": name, "kept": len(r["kept"]), **{q: r[q] for q in ("tries", "learner")},
                                **{q: round(r[q], 6) for q in ("before", "after", "cpu")}, "work": round(r["work"])})
        save(a.out, out)
        print(f"{k} {i}  " + "  ".join(f"{q}: {r['before']:.3f} > {r['after']:.3f}" for q, r in done.items() if q == "birth" or q.startswith("system") and q.endswith(f" {out['days']}")), flush=True)


def asleep(a) -> None:
    """The same learner to rewrite, the same record, the same fresh streams and numbers of lines; the author
    differs. Longer lines cost more to try, so the author of birth is run a second time, ``birth+``, with
    three times the newly written lines: more computing than the author of the last day uses."""
    L = load(a.lives, "self", a.seed)
    last = state(L, len(L["days"]) - 1)[0]
    other = load(a.lives, "hand", a.neutral)
    neutral = state(other, len(other["days"]) - 1)[1]
    P = panel(a.pool)
    whole = E.Streams([x for _, _, x in P])
    out = {"seed": a.seed, "neutral": a.neutral, "core": E.CORE or "repaired", "pool": a.pool, "kinds": [k for k, _, _ in P], "start": {}, "rows": []}
    for start_name, start in (("half-grown", state(other, 2)[0]), ("grown", state(other, 8)[0])):      # the other life's learner after two and after eight days
        b0 = whole.set(start) / whole.len
        out["start"][start_name] = {"learner": list(start), "bits": [round(float(v), 6) for v in b0]}
        for rep in range(a.repeats):
            authors = [("last", last, Sleep()), ("birth", E.BLANK, Sleep()), ("birth+", E.BLANK, Sleep(heard=3 * Sleep().heard))]
            for name, author, cfg in authors[rep % 3:] + authors[:rep % 3]:
                imp = Improver("self", author)
                imp.study(neutral)
                learner, c, w = start, time.process_time(), E.METER.ns
                for g in range(a.steps):
                    outer, inner = (np.random.default_rng([20261222, q, a.seed, rep, g]) for q in (12, 13))
                    learner, _, _, _ = sleep(imp, neutral, learner, [], world.batches, outer, inner, cfg)
                c, w = time.process_time() - c, E.METER.ns - w
                b = whole.set(learner) / whole.len
                whole.forget()
                out["rows"].append({"start": start_name, "repeat": rep, "author": name, "learner": list(learner), "cpu": round(c, 3), "work": round(w),
                                    "bits": [round(float(v), 6) for v in b]})
                print(f"{start_name} {rep} {name:6s} {np.exp(np.log(b0).mean()):.4f} > {np.exp(np.log(b).mean()):.4f}  cpu {c:.0f} s", flush=True)
                save(a.out, out)


def others(a) -> None:
    import bz2
    import lzma

    import brotli
    import pyppmd
    raw = [{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME}]
    size = {
        "xz": lambda d: len(lzma.compress(d, format=lzma.FORMAT_RAW, filters=raw)),
        "bzip2": lambda d: len(bz2.compress(d, 9)),
        "brotli": lambda d: len(brotli.compress(d, quality=11)),
        **{f"ppmd{o}": (lambda d, o=o: len(pyppmd.compress(d, max_order=o, mem_size=16 << 20))) for o in (3, 4, 6, 8)},
    }
    rows = []
    for k, i, x in panel(a.pool):
        d = x.tobytes()
        h = len(d) // 2
        rows.append({"kind": k, "instance": i, "whole": {n: 8 * f(d) / len(d) for n, f in size.items()},
                     "second half": {n: 8 * (f(d) - f(d[:h])) / (len(d) - h) for n, f in size.items()},
                     "by hand": {"whole": E.Learner(BY_HAND).read(d) / len(d), "second half": exam.second_half(BY_HAND, x, h)}})
    save(a.out, {"pool": a.pool, "rows": rows})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("awake", "asleep", "others"))
    ap.add_argument("--lives")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--neutral", type=int, help="the seed of the life whose record both authors of a swap read")
    ap.add_argument("--pool", choices=("sealed", "dev"), required=True)
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--most", type=int, default=1 << 30, help="streams a part (rehearsals)")
    ap.add_argument("--work", type=float, default=Wake().work)
    ap.add_argument("--steps", type=int, default=3)
    ap.add_argument("--repeats", type=int, default=3)
    a = ap.parse_args()
    {"awake": awake, "asleep": asleep, "others": others}[a.what](a)


if __name__ == "__main__":
    main()
