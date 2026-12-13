"""Resume both G24 optimizers on unused annual histories without probe access."""
import argparse
import hashlib
import json
from pathlib import Path
from time import process_time

import numpy as np

from rsi6.experiments import momentum_transfer as study, optimizer_stream as source
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import momentum_session as session


ROOT = source.ROOT
PANELS = ("A", "B")
START, END = 24, 32
WINDOW = 36
SALT = "optimizer-yearly-v1|"
SOURCE = "80ef119ef2b32e9ad316bfac377fbecf44b0caf8dc8ad92e6a74926f3b2ab334"


def read(path):
    return json.loads(path.read_bytes())


class HistoryCurve(study.Curve):
    """Build the same normalized lag objective for shorter rows without padding."""
    def __init__(self, histories):
        rows = np.asarray(histories, dtype=float)
        if (rows.ndim != 2 or not len(rows) or rows.shape[1] <= source.LAGS
                or not np.isfinite(rows).all() or np.any(rows.std(axis=1) == 0)):
            raise ValueError("expected finite nonconstant histories longer than the lag window")
        scaled = (rows - rows.mean(axis=1, keepdims=True)) / rows.std(axis=1, keepdims=True)
        data = np.lib.stride_tricks.sliding_window_view(scaled, source.LAGS + 1, axis=1)
        x, y = data[:, :, :-1], data[:, :, -1]
        h = (x.transpose(0, 2, 1) @ x) / x.shape[1] + .001 * np.eye(source.LAGS)
        b = np.einsum("bnk,bn->bk", x, y) / x.shape[1]
        norm = np.linalg.eigvalsh(h)[:, -1:]
        self.h = h / norm[:, :, None]
        self.b = b / norm
        best = np.linalg.solve(self.h, self.b[..., None])[..., 0]
        self.gap = np.maximum(np.sum(self.b * best, axis=1), 1e-15)


def excluded(history):
    order = source.earlier
    seen = set(order.ranked(history, order.OLD_SALT)[:order.OLD_COUNT])
    seen.update(order.ranked(history, "m4|")[:source.PER_FREQUENCY])
    policies = read(ROOT / "results/skill_transfer/policies.json")
    for panel in policies["source"]["ids"].values():
        for side in ("train", "test"):
            seen.update(panel["forecasting"][side])
    for path in ("skill_transfer/confirmation", "update_rule/scores", "update_rule_fix3/confirmation"):
        record = read(ROOT / f"results/{path}.json")
        for panel in record["source"]["ids"].values():
            seen.update(panel["forecasting"])
    return seen.intersection(history)


def select(history, omitted, prior_histories, size=source.BLOCK, count=END-START):
    # Discard even an exact match inside a longer previously used series.
    available = {tuple(history[k][-WINDOW:]) for k in history.keys() - omitted}
    for rows in (prior_histories, (history[k] for k in omitted)):
        for values in rows:
            for i in range(len(values) - WINDOW + 1):
                available.discard(tuple(values[i:i+WINDOW]))
    need = 4 * size * count
    keys = []
    for k in source.earlier.ranked(history.keys() - omitted, SALT):
        row = tuple(history[k][-WINDOW:])
        if len(row) == WINDOW and row in available and np.isfinite(row).all() and np.std(row) > 0:
            available.remove(row)
            keys.append(k)
        if len(keys) == need:
            break
    if len(keys) != need:
        raise ValueError("insufficient disjoint annual histories")
    return {p: [part[i:i+size] for i in range(0, len(part), size)]
            for p, part in zip(PANELS, (keys[::2], keys[1::2]))}


def load():
    quarterly, info = source.load(START)
    if info["ids_sha256"] != study.TRAIN:
        raise ValueError("changed quarterly partition")
    annual = source._rows(source.fetch.path("forecasting", "Yearly-train.csv"))
    parents, guards = {}, {}
    for p in PANELS:
        record = read(study.FOLDER / f"session_{p}.json")
        session.verify(record)
        blocks = info["ids"][p]
        if (record["generation"] != START or record["retention"] != blocks[0]
                or record["consumed"] != sorted(k for b in blocks for k in b)):
            raise ValueError("changed G24 history")
        parents[p] = record
        guards[p] = session.Batch(tuple(blocks[0]), study.Curve([quarterly[k][-60:] for k in blocks[0]]).loss)
    omitted = excluded(annual)
    blocks = select(annual, omitted, quarterly.values())
    meta = dict(manifest=info["manifest"], parents={p: r["digest"] for p, r in parents.items()},
                excluded=digest(sorted(omitted)), ids=blocks, salt=SALT, window=WINDOW)
    if digest(meta) != SOURCE:
        raise ValueError("changed annual partition or starting sessions")
    return annual, parents, guards, meta


def fingerprints():
    files = [Path(__file__), Path(session.__file__), Path(session.legacy.__file__),
             Path(study.__file__), Path(source.__file__), Path(study.opt.__file__),
             Path(study.opt.base.__file__)]
    return {p.name: hashlib.sha256(p.read_text(encoding="utf8").encode()).hexdigest() for p in files}


def resume(record, meta, parents):
    if (record.get("digest") != digest({k: v for k, v in record.items() if k != "digest"})
            or record["source"] != meta or record["code"] != fingerprints()):
        raise ValueError("changed input, code or continuation")
    current, logs = record["sessions"], record["logs"]
    for p in PANELS:
        parent = parents[p]
        session.verify(current[p])
        if len(logs[p]) != record["through"] - START:
            raise ValueError("missing generation")
        for i, item in enumerate(logs[p]):
            decision = item["decision"]
            train, valid = meta["ids"][p][2*i:2*i+2]
            seen = set(parent["consumed"])
            if (decision["training"] != train or decision["validation"] != valid
                    or seen.intersection(train + valid) or len(set(train + valid)) != len(train + valid)):
                raise ValueError("changed or reused source block")
            keep = (decision["after"] < decision["before"] - 1e-12
                    and decision["retention_after"] <= decision["retention_before"] + 1e-12)
            state = decision["proposal"] if keep else parent["state"]
            parent = session._record(parent, state, seen.union(train + valid), START+i+1, decision)
            if item["digest"] != parent["digest"] or decision["accepted"] != keep:
                raise ValueError("broken decision history")
        if parent != current[p]:
            raise ValueError("checkpoint mismatch")
    return dict(current), {p: list(logs[p]) for p in PANELS}


def run(data, through, previous=None):
    annual, parents, guards, meta = data
    if previous is None:
        current, logs, start = dict(parents), {p: [] for p in PANELS}, START
    else:
        current, logs = resume(previous, meta, parents)
        start = previous["through"]
    if not START <= start < through <= END:
        raise ValueError("choose a later generation up to G32")

    def batch(keys):
        return session.Batch(tuple(keys), HistoryCurve([annual[k][-WINDOW:] for k in keys]).loss)

    for g in range(start+1, through+1):
        i = 2*(g-START-1)
        for p in PANELS if g % 2 else reversed(PANELS):
            train, valid = map(batch, meta["ids"][p][i:i+2])
            parent = json.loads(json.dumps(current[p], allow_nan=False))
            t0 = process_time()
            child = session.advance(parent, train, valid, guards[p])
            elapsed = process_time() - t0
            logs[p].append(dict(decision=child["decision"], digest=child["digest"], seconds=elapsed))
            current[p] = child
    obj = dict(source=meta, through=through, sessions=current, logs=logs, code=fingerprints())
    obj["digest"] = digest(obj)
    resume(obj, meta, parents)
    return obj


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", type=int, default=END)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output path")
    result = run(load(), args.through, read(args.resume) if args.resume else None)
    save_new(args.out, result)
    print(json.dumps({p: [START+i+1 for i, row in enumerate(log) if row["decision"]["accepted"]]
                      for p, log in result["logs"].items()}))
