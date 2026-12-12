"""L01: the TRM-style backbone against a non-recurrent model of the same size, a model of the
same size that reasons in explicit tokens, and controls with nothing learned.

    python -m latent.runs.l01_trm_backbone.run            # everything, then the reading
    python -m latent.runs.l01_trm_backbone.run replay     # the replay check only

Writes ``raw/``. The plan is ``PROTOCOL.md``; the reading's code is ``read.py``.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

from latent import train as TR
from latent.data import cues as C, encode as E, generator as G, prosqa
from latent.model import core

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
CKPT = HERE / "ckpt"

CONFIG = {
    "model": {"width": 64, "heads": 4, "inner": 128, "layers": 2, "mixer": "graph"},
    "backbone": {"n": 3, "T": 2, "n_sup_train": 4, "n_sup_eval": 4},
    "optimizer": {"name": "AdamW", "lr": 1e-3, "betas": [0.9, 0.95], "weight_decay": 0.01,
                  "warmup_fraction": 0.05, "clip": 1.0, "batch_size": 64},
    "budget_training_flops": 3e12,
    "seeds": [0, 1, 2],
    "stream_seed": "100 + seed",
    "init_seed": "1000 + seed",
    "train_depths": [3, 4, 5, 6],
    "heldout": {"depths": list(range(3, 13)), "per_depth": 300, "seed": 20261212,
                "sha256": "eac711b0b6afbd7ec2e4541054a95a3c311c1d5cf93f8df4b9eab592fd416362"},
    "explicit_caps": [8, 16, 24, 32],
    "prosqa_test": "prosqa_test.json",
    "threshold_raw_accuracy": 0.75,
    "deeper_than_trained": [7, 8, 9, 10, 11, 12],
}
HELDOUT_SHA256 = "eac711b0b6afbd7ec2e4541054a95a3c311c1d5cf93f8df4b9eab592fd416362"


def sha256_json(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def heldout_problems() -> list:
    h = CONFIG["heldout"]
    probs = G.generate_set(h["depths"], h["per_depth"], seed=h["seed"])
    got = sha256_json(probs)
    if HELDOUT_SHA256 != "SET_BELOW" and got != HELDOUT_SHA256:
        raise RuntimeError(f"held-out set hash {got} differs from the frozen {HELDOUT_SHA256}")
    return probs


class DisjointStream(TR.Stream):
    """The training stream with any problem whose question is in the held-out set skipped."""

    def __init__(self, seed, exclude):
        super().__init__(seed)
        self.exclude, self.skipped = exclude, 0

    def next(self):
        while True:
            d = TR.TRAIN_DEPTHS[self.rng.randrange(len(TR.TRAIN_DEPTHS))]
            p = G.generate(d, self.rng)
            perm = np.concatenate([self.np.permutation(len(E.VOCAB)), [E.START, E.QUERY]])
            if p["question"] in self.exclude:
                self.skipped += 1
                continue
            self.count += 1
            return E.encode(p, perm)


def params_sha(model) -> str:
    h = hashlib.sha256()
    for k, v in sorted(model.state_dict().items()):
        h.update(k.encode())
        h.update(v.detach().contiguous().numpy().tobytes())
    return h.hexdigest()


def build(arm):
    m, b = CONFIG["model"], CONFIG["backbone"]
    if arm in ("B", "Zinit"):
        return core.Backbone(n=b["n"], T=b["T"], **m)
    if arm == "F":
        return core.OnePass(**m)
    if arm == "E":
        return core.Explicit(**m)
    raise ValueError(arm)


def run_arm(arm, seed, sets, exclude, tag=""):
    TR.setup_torch(1000 + seed)
    model = build(arm)
    o, b = CONFIG["optimizer"], CONFIG["backbone"]
    stream = DisjointStream(100 + seed, exclude)
    budget = CONFIG["budget_training_flops"]
    wall0 = time.perf_counter()
    if arm == "B":
        tr = TR.train_backbone(model, stream, budget, n_sup=b["n_sup_train"],
                               batch_size=o["batch_size"], lr=o["lr"])
    elif arm == "F":
        tr = TR.train_onepass(model, stream, budget, batch_size=o["batch_size"], lr=o["lr"])
    elif arm == "E":
        tr = TR.train_explicit(model, stream, budget, batch_size=o["batch_size"], lr=o["lr"],
                               seed=seed)
    else:
        tr = {"flops": 0.0, "optimizer_steps": 0, "problems": 0, "cpu_s": 0.0, "wall_s": 0.0,
              "log": []}
    tr["skipped_heldout_duplicates"] = getattr(stream, "skipped", 0)
    model.eval()
    out = {"arm": arm, "seed": seed, "train": tr, "params_sha256": params_sha(model),
           "parameters": core.parameter_count(model), "eval": {}}
    for name, encs in sets.items():
        if arm in ("B", "Zinit"):
            ev = TR.eval_backbone(model, encs, n_sup=b["n_sup_eval"])
            out["eval"][name] = {"pred": {str((k + 1) * model.T * (model.n + 1)): ev["pred"][k]
                                          for k in range(b["n_sup_eval"])},
                                 "flops": {str((k + 1) * model.T * (model.n + 1)): ev["flops"][k]
                                           for k in range(b["n_sup_eval"])},
                                 "cpu_s": ev["cpu_s"]}
        elif arm == "F":
            ev = TR.eval_onepass(model, encs)
            out["eval"][name] = {"pred": {"1": ev["pred"]}, "flops": {"1": ev["flops"]},
                                 "cpu_s": ev["cpu_s"]}
        else:
            ev = TR.eval_explicit(model, encs, caps=CONFIG["explicit_caps"])
            out["eval"][name] = {"pred": {str(c): ev["pred"][c] for c in ev["pred"]},
                                 "steps": {str(c): ev["steps"][c] for c in ev["steps"]},
                                 "flops": {str(c): ev["flops"][c] for c in ev["flops"]},
                                 "cpu_s": ev["cpu_s"]}
    out["wall_s_total"] = time.perf_counter() - wall0
    out["predictions_sha256"] = sha256_json({k: v["pred"] for k, v in out["eval"].items()})
    CKPT.mkdir(exist_ok=True)
    torch.save(model.state_dict(), CKPT / f"{arm}_s{seed}{tag}.pt")
    return out


def main(argv):
    RAW.mkdir(exist_ok=True)
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    t0 = time.perf_counter()
    held = heldout_problems()
    exclude = {p["question"] for p in held}
    pt = prosqa.load(CONFIG["prosqa_test"])
    sets = {"heldout": [E.encode(p) for p in held], "prosqa_test": [E.encode(p) for p in pt]}
    labels = {"heldout": [{"depth": p["depth"], "label": e["label"]}
                          for p, e in zip(held, sets["heldout"])],
              "prosqa_test": [{"depth": len(p["steps"]), "label": e["label"]}
                              for p, e in zip(pt, sets["prosqa_test"])],
              "heldout_sha256": sha256_json(held)}
    if argv and argv[0] == "replay":
        first = json.loads((RAW / "arm_B_s0.json").read_text())
        again = run_arm("B", 0, sets, exclude, tag="_replay")
        res = {"arm": "B", "seed": 0,
               "params_sha256": [first["params_sha256"], again["params_sha256"]],
               "predictions_sha256": [first["predictions_sha256"], again["predictions_sha256"]],
               "identical": first["params_sha256"] == again["params_sha256"]
               and first["predictions_sha256"] == again["predictions_sha256"],
               "cpu_s_train": [first["train"]["cpu_s"], again["train"]["cpu_s"]]}
        (RAW / "replay.json").write_text(json.dumps(res, indent=1) + "\n")
        print("replay identical:", res["identical"], flush=True)
        return
    (RAW / "labels.json").write_text(json.dumps(labels) + "\n")
    (RAW / "config.json").write_text(json.dumps(CONFIG, indent=1) + "\n")
    cue = {name: [{c: C.credit(p, c) for c in C.CUES} for p in probs]
           for name, probs in (("heldout", held), ("prosqa_test", pt))}
    (RAW / "cues.json").write_text(json.dumps(cue) + "\n")
    print(f"held-out {len(held)} problems, sha256 {labels['heldout_sha256']}", flush=True)
    for seed in CONFIG["seeds"]:
        for arm in ("B", "F", "E", "Zinit"):
            out = run_arm(arm, seed, sets, exclude)
            (RAW / f"arm_{arm}_s{seed}.json").write_text(json.dumps(out) + "\n")
            tr = out["train"]
            print(f"{arm} s{seed}: train {tr['flops']:.3e} flops, {tr['optimizer_steps']} steps, "
                  f"{tr['problems']} problems, {tr['cpu_s']:.0f} cpu-s; total wall "
                  f"{out['wall_s_total']:.0f} s; elapsed {time.perf_counter() - t0:.0f} s",
                  flush=True)
    print("done", time.perf_counter() - t0, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
