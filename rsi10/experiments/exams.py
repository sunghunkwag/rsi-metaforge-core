"""The exams of RSI-10's registered test (or, with ``--pool dev``, of its rehearsal); RSI-9's, with the arm ``fixed``.

    python -m rsi10.experiments.exams awake  --lives DIR --seed 1 --neutral 2 --pool sealed --part 0 --parts 3 --out FILE
    python -m rsi10.experiments.exams asleep --lives DIR --seed 1 --neutral 2 --pool sealed --out FILE
    python -m rsi10.experiments.exams others --pool sealed --out FILE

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

from rsi10 import engine as E
from rsi10 import exam, world
from rsi10.life import ARMS, Improver, Record, Sleep, Wake, frame_of, improver_of, sleep, state

# A learner of fifteen slots written by hand (contexts of the last 0 to 6 bytes, a word, single earlier
# bytes, what followed last time, places in records of two and four bytes). No life met it. The
# improvers of the swap tests all start from it.
BY_HAND = ("", "0b", "0b1b", "0b1b2b", "0b1b2b3b", "0b1b2b3b4b5b", "0b1b2b3b4b5bl", "s7*0b+00b88*<?", "1b", "2b", "3b",
           "0b1bl", "0b1b2bl0b", "p2%1b", "p4%3b", "!")
AGES = (0, 4, 8, 16, 32, 64, 128, 256)
MORE = 1.25                  # the computing of the controls "birth+", "frozen+" and "author birth+"


def panel(pool: str):
    """(kind, instance, stream): RSI-10 examines one long stream a kind, its four excerpts joined (64 KB): the sealed kinds,
    or for a rehearsal the gate kinds (which no life is awake in). The first three quarters are given, the last is scored."""
    kinds = world.kinds("sealed") if pool == "sealed" else world.kinds("gate")
    return [(k, 0, world.joined(k, range(4))) for k in kinds]


GIVEN = 0.75                 # the share of an exam's stream that is given


def load(lives, arm, seed):
    return json.loads((Path(lives) / f"life_{arm}_{seed}.json").read_text())


def save(path, d) -> None:
    tmp = str(path) + ".tmp"
    Path(tmp).write_text(json.dumps(d))
    os.replace(tmp, path)


def awake_jobs(L: dict, neutral: Record) -> dict:
    """name -> (improver, record, learner to rewrite, share of the computing, frame). Every job may let the learner
    write its frame (``engine.OPEN``) except those of the arm ``fixed``, which keeps RSI-9's (``engine.CLOSED``)."""
    end, blank = len(L["self"]["days"]) - 1, Improver("self", E.BLANK)
    known = {}

    def of(arm, day):
        """The improver, the record and the learner of an arm at the end of a day."""
        if (arm, day) not in known:
            learner, rec = state(L[arm], day)
            known[arm, day] = (improver_of(arm, learner), rec, learner)
        return known[arm, day]
    jobs = {"birth": (blank, Record(), E.BLANK, 1.0, E.OPEN), "birth+": (blank, Record(), E.BLANK, MORE, E.OPEN)}
    # systems: their own learner, rewritten by their own improver with their own record and in their own frame, on the
    # last day and, for the first three arms, at every earlier age
    for arm in ARMS:
        for day in [d for d in AGES if 0 < d < end and arm in ("self", "fixed", "frozen")] + [end]:
            jobs[f"system {arm} {day}"] = (*of(arm, day), 1.0, frame_of(arm))
        if arm in ("fixed", "frozen"):
            jobs[f"system {arm} {end}+"] = (*of(arm, end), MORE, frame_of(arm))
    # swap of the author: one learner to rewrite, one record (of another life, in which no learner wrote)
    jobs["author last"] = (Improver("self", state(L["self"], end)[0]), neutral, BY_HAND, 1.0, E.OPEN)
    birth = Improver("self", E.BLANK)
    jobs["author birth"] = (birth, neutral, BY_HAND, 1.0, E.OPEN)
    jobs["author birth+"] = (birth, neutral, BY_HAND, MORE, E.OPEN)
    # swap of the improver as it was at an age: author and record of that day; one learner to rewrite
    for day in sorted({d for d in AGES if d < end} | {end}):
        jobs[f"improver self {day}"] = (*of("self", day)[:2], BY_HAND, 1.0, E.OPEN)
    for arm in ("fixed", "frozen", "hand"):
        jobs[f"improver {arm} {end}"] = (*of(arm, end)[:2], BY_HAND, 1.0, E.OPEN)
    return jobs


def awake(a) -> None:
    L = {arm: load(a.lives, arm, a.seed) for arm in ARMS}
    other = load(a.lives, "hand", a.neutral)
    jobs = awake_jobs(L, state(other, len(other["days"]) - 1)[1])
    out = {"seed": a.seed, "neutral": a.neutral, "core": "rsi10", "days": len(L["self"]["days"]) - 1, "pool": a.pool, "part": a.part, "study": {}, "rows": []}
    for name, (imp, rec, _, _, _) in jobs.items():                 # an author reads its record once, before the exam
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
            imp, rec, learner, share, frame = jobs[name]
            done[name] = exam.acquire(imp, rec, learner, x, 1000 * a.seed + n, dataclasses.replace(cfg, work=cfg.work * share, frame=frame), int(GIVEN * len(x)))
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

    def bits_a_byte(learner):                                  # learner by learner: a batch of long streams would need too much memory
        return np.array([E.bits(learner, x) / len(x) for _, _, x in P])
    out = {"seed": a.seed, "neutral": a.neutral, "core": "rsi10", "pool": a.pool, "kinds": [k for k, _, _ in P], "start": {}, "rows": []}
    for start_name, start in (("half-grown", state(other, 2)[0]), ("grown", state(other, 8)[0])):      # the other life's learner after two and after eight days
        b0 = bits_a_byte(start)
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
                b = bits_a_byte(learner)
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
        h = int(GIVEN * len(d))
        rows.append({"kind": k, "instance": i, "whole": {n: 8 * f(d) / len(d) for n, f in size.items()},
                     "second half": {n: 8 * (f(d) - f(d[:h])) / (len(d) - h) for n, f in size.items()},
                     "by hand": {"whole": E.Learner(BY_HAND, capacity=len(d) + 8).read(d) / len(d), "second half": exam.second_half(BY_HAND, x, h)}})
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
