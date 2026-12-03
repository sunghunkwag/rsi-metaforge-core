"""Further generations of design x's chain in predicate calculus (2026-12-01, instructions 26 and 27).

Design p's chain (``dev_proof_p.py``: Tarski's system S2 as the train part, the bank, the improver, each model handed
on as its record stores it) stopped at its third generation because its plan said three. Nothing of the mechanism is
changed here: the chain is taken up where it stopped. The plan is ``rsi6/results/generations_20261201/PLAN.md``,
committed before the runs.

* ``train``: a generation goes through the train part with the model ``--key`` of ``--record``, frozen, and makes the
  next model from its own proofs; the generation after it is handed that model; and so on, ``--generations`` times.
  From M3 of design p's record these are the generations ``dev_proof_p train --generations 6`` would have made after
  its third: the loop is the same one, and a model is handed on by ``XModel.from_state`` there too.
* ``control``: one generation with ``--times`` times the allowance, handed the same model (``--key none``: nothing
  learned, as ``dev_proof_p control``), and the model made from its record.

The tests are ``dev_proof_p test`` with the records written here.

A hosted runner stops a job after six hours, and a generation cannot be split. So every attempt's outcome is written
to a log as it is made (``--log``), and a run handed the log of a run that was cut (``--resume``) takes the outcomes
the log holds instead of searching again, then goes on. The bank is ``dev_proof_p.bank`` itself in both cases: only
what an attempt returns comes from the log. ``rsi6/tests/test_generations.py`` checks that a logged run and a resumed
run give the record, the events and the model of a plain run.

    python -m rsi6.experiments.dev_proof_g train --generations 3 --out run_out/chain.json --proofs run_out/chain-proofs.json --log run_out/log
    python -m rsi6.experiments.dev_proof_g control --key M3 --times 3 --name R --out run_out/r.json --log run_out/log
    python -m rsi6.experiments.dev_proof_g control --key none --times 6 --name Q6 --out run_out/q6.json --log run_out/log
"""
from __future__ import annotations

import argparse
import contextlib
import gzip
import hashlib
import json
import os
import sys
import time
import zlib

from rsi6.experiments import dev_proof_p as P
from rsi6.experiments.dev_proof_depth import SETMM
from rsi6.experiments.pred_sections import dev_text, ranges
from rsi6.kernel import ledger as ledgers
from rsi6.kernel.metamath import Database
from rsi6.learner.design_x import XModel, make

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(os.path.dirname(HERE), "runs")
CHAIN = os.path.join(RUNS, "dev-proof-p-chain.json")


def _plain(codes: dict) -> dict:
    """The primitives of an event as JSON holds them (arrays become lists of integers)."""
    return {p: (v.tolist() if hasattr(v, "tolist") else int(v)) for p, v in codes.items()}


def read_log(path: str) -> list:
    """The attempts a log holds, in order. A log whose run was cut ends anywhere: what is whole is returned."""
    with open(path, "rb") as f:
        raw, text = f.read(), b""
    while raw:
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        try:
            text += d.decompress(raw)
        except zlib.error:
            break
        if not d.eof:
            break
        raw = d.unused_data
    rows = []
    for line in text.split(b"\n")[:-1]:              # what follows the last newline is not a whole row
        rows.append(json.loads(line))
    return rows


class LoggedAttempts(P.Attempts):
    """``dev_proof_p.Attempts`` that writes what every attempt returned and left behind (the proof, the events of
    the proof, the kernel's refusals) to ``log`` as it goes, and that takes the first ``len(resume)`` attempts from
    ``resume`` instead of making them. A resumed attempt must be the attempt the log holds (the same theorem, the same
    units, a library of the same size), or the run stops."""

    log, resume, last = None, (), None

    def __init__(self, db, model, record: bool):
        super().__init__(db, model, record)
        cls = type(self)
        self._rows, self._out = list(cls.resume), (gzip.open(cls.log, "ab") if cls.log else None)
        self.made, self.replayed, self.replayed_cpu = 0, 0, 0.0
        cls.last = self

    def __call__(self, label, units, library):
        i = self.made
        self.made += 1
        if i < len(self._rows):
            row = self._rows[i]
            if (row["label"], row["units"], row["library"]) != (label, units, len(library.entries)):
                raise SystemExit(f"the log is not of this run: its attempt {i} is {row['label']} with {row['units']} units "
                                 f"and a library of {row['library']}, not {label} with {units} and {len(library.entries)}")
            self.refused += row["refused"]
            self.rejected.extend(row["rejected"])
            if row["ok"]:
                self.proofs[label] = list(row["proof"])
                if self.record:
                    self.events.extend((c, k, label) for c, k in row["events"])
            self.replayed += 1
            self.replayed_cpu += row["cpu"]
        else:
            n_ev, n_rej, refused, c0 = len(self.events), len(self.rejected), self.refused, time.process_time()
            ok, used, bits = super().__call__(label, units, library)
            row = {"i": i, "label": label, "units": units, "library": len(library.entries), "ok": ok, "used": used,
                   "bits": bits, "refused": self.refused - refused, "rejected": self.rejected[n_rej:],
                   "proof": self.proofs[label] if ok else None,
                   "events": [[_plain(c), int(k)] for c, k, _ in self.events[n_ev:]],
                   "cpu": round(time.process_time() - c0, 3)}
        if self._out is not None:
            self._out.write((json.dumps(row, separators=(",", ":")) + "\n").encode())
            self._out.flush()
        return row["ok"], row["used"], row["bits"]


@contextlib.contextmanager
def logged(log: str | None, resume=()):
    """``dev_proof_p.bank`` with its attempts logged to ``log`` and its first attempts taken from ``resume``."""
    plain = P.Attempts
    LoggedAttempts.log, LoggedAttempts.resume, LoggedAttempts.last = log, tuple(resume), None
    P.Attempts = LoggedAttempts
    try:
        yield LoggedAttempts
    finally:
        P.Attempts = plain
        if LoggedAttempts.last is not None and LoggedAttempts.last._out is not None:
            LoggedAttempts.last._out.close()
        LoggedAttempts.log, LoggedAttempts.resume = None, ()


def generation(db, r, guide: XModel, allowance: float, log: str | None = None, resume=(), say=None):
    """One generation as ``dev_proof_p``'s loop makes it: the bank with ``guide`` frozen, then the improver."""
    with logged(log, resume) as attempts:
        rec, events, proofs = P.bank(db, r, guide, allowance, P.FIRST)
        rec["attempts"] = attempts.last.made
        rec["attempts_from_log"] = attempts.last.replayed
        rec["cpu_seconds_of_logged_attempts"] = round(attempts.last.replayed_cpu, 1)
    t = time.time()
    made = make(events, start=guide.specs, log=say)
    rec["improver_seconds"] = round(time.time() - t, 1)
    rec["model_state"] = made.state()
    return rec, proofs, made


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("train", "control"))
    ap.add_argument("--record", default=CHAIN, help="the record that holds the model the first generation is handed")
    ap.add_argument("--key", default="M3", help="that model's key in the record (M<number>), or none for nothing learned")
    ap.add_argument("--generations", type=int, default=3)
    ap.add_argument("--times", type=float, default=3.0)
    ap.add_argument("--name", default=None, help="control: the key its generation is written under")
    ap.add_argument("--out", required=True)
    ap.add_argument("--proofs", default=None)
    ap.add_argument("--log", default=None, help="a folder: the attempts of each generation, written as they are made")
    ap.add_argument("--resume", default=None, help="a folder of such logs from a run that was cut")
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    if args.log and args.resume and os.path.abspath(args.log) == os.path.abspath(args.resume):
        raise SystemExit("--log and --resume are different folders")
    raw = open(SETMM, "rb").read()
    text = raw.decode()
    r = ranges(text)
    db = Database.read(dev_text(text))
    for path in (args.out, args.proofs):
        if path and os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
    if args.log:
        os.makedirs(args.log, exist_ok=True)
    if args.key == "none":
        state, guide, number = None, XModel(), 0
    else:
        state = json.load(open(args.record))["generations"][args.key]["model_state"]
        guide, number = XModel.from_state(state), int(args.key[1:])
    if args.stage == "train":
        plan = [(f"M{number + i}", P.ALLOWANCE) for i in range(1, args.generations + 1)]
    else:
        plan = [(args.name or ("Q" if state is None else "R"), P.ALLOWANCE * args.times)]
    out = {"stage": args.stage, "design": "x in predicate calculus, further generations",
           "set.mm sha256": hashlib.sha256(raw).hexdigest(), "ranges": r,
           "handed": None if state is None else {"record": "rsi6/runs/" + os.path.basename(args.record), "key": args.key,
                                                 "state_digest": ledgers.digest(state)},
           "generations": {}}
    proofs = {}
    log = lambda s: print(s, flush=True)
    for key, allowance in plan:
        held = os.path.join(args.resume, key + ".jsonl.gz") if args.resume else None
        resume = read_log(held) if held and os.path.exists(held) else ()
        rec, pr, made = generation(db, r, guide, allowance, os.path.join(args.log, key + ".jsonl.gz") if args.log else None,
                                   resume, log)
        out["generations"][key] = rec
        proofs[key] = pr
        log(f"{key}: {rec['proved']} of {rec['theorems']}; {rec['spent_total']:.0f} units, {rec['cpu_seconds']} CPU s "
            f"({rec['attempts_from_log']} of {rec['attempts']} attempts from a log); {rec['events']} events; "
            f"model with {len(made.specs)} observers, l2 {made.l2}")
        json.dump(out, open(args.out, "w"), indent=0)
        if args.proofs:
            json.dump({"set.mm sha256": out["set.mm sha256"], "proofs": proofs}, open(args.proofs, "w"), indent=0)
        guide = XModel.from_state(made.state())


if __name__ == "__main__":
    main()
