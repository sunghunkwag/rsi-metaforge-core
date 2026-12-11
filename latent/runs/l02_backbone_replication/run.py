"""L02: L01's gate replicated on fresh seeds and on the replication panel fixed in L01, with the
training budget halved and doubled beside the original.

    python -m latent.runs.l02_backbone_replication.run panel          # build the panel, print its hash
    python -m latent.runs.l02_backbone_replication.run worker K N     # worker K (0-based) of N: its jobs
    python -m latent.runs.l02_backbone_replication.run replay         # B, seed 3, budget x1, again
    python -m latent.runs.l02_backbone_replication.run smoke          # the pipeline at 1/100 of the
                                                                      # budget on a throwaway panel

Writes ``raw/`` (``smoke`` writes only to a scratch directory). The plan is ``PROTOCOL.md``; the
reading's code is ``read.py``. Nothing here changes L01's code: the models, the training loops,
the stream and the encoding are imported from ``latent/`` and from L01's run unchanged.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

import torch

from latent import train as TR
from latent.data import cues as C, encode as E, generator as G, prosqa
from latent.model import core
from latent.runs.l01_trm_backbone.run import DisjointStream, build, params_sha, sha256_json

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
CKPT = HERE / "ckpt"

BASE_BUDGET = 3e12
BUDGETS = {"x0.5": 1.5e12, "x1": 3e12, "x2": 6e12}
SEEDS = (3, 4, 5)
CONFIG = {
    "model": {"width": 64, "heads": 4, "inner": 128, "layers": 2, "mixer": "graph"},
    "backbone": {"n": 3, "T": 2, "n_sup_train": 4, "n_sup_eval": 4},
    "optimizer": {"name": "AdamW", "lr": 1e-3, "betas": [0.9, 0.95], "weight_decay": 0.01,
                  "warmup_fraction": 0.05, "clip": 1.0, "batch_size": 64},
    "budgets_training_flops": BUDGETS,
    "primary_budget": "x1",
    "seeds": list(SEEDS),
    "stream_seed": "100 + seed",
    "init_seed": "1000 + seed",
    "train_depths": [3, 4, 5, 6],
    "replication_panel": {"depths": list(range(3, 13)), "per_depth": 300, "seed": 20261219,
                          "sha256": "SET_BELOW"},
    "explicit_caps": [8, 16, 24, 32],
    "prosqa_test": "prosqa_test.json",
    "threshold_raw_accuracy": 0.75,
    "deeper_than_trained": [7, 8, 9, 10, 11, 12],
}
PANEL_SHA256 = "d1330f1b3a8fc298ddbd50f313be62920a9ac3bf3820f37e0ff8aeba039eeb56"
CONFIG["replication_panel"]["sha256"] = PANEL_SHA256

# estimated CPU-seconds per job (from L01's measured training CPU per 1e12 operations and its
# evaluation CPU), used only to share the jobs between the workers
CPU_PER_TFLOP = {"B": 17.5, "F": 30.0, "E": 34.5, "Zinit": 0.0}
EVAL_CPU = {"B": 9.0, "F": 0.5, "E": 6.0, "Zinit": 9.0}


def jobs() -> list:
    """Every (arm, seed, budget label) of the run: B, F and E at every budget and seed; Zinit (no
    training) once per seed."""
    out = []
    for s in SEEDS:
        for b in BUDGETS:
            for arm in ("B", "F", "E"):
                out.append((arm, s, b))
        out.append(("Zinit", s, "x0"))
    return out


def estimate(job) -> float:
    arm, _, b = job
    return CPU_PER_TFLOP[arm] * BUDGETS.get(b, 0.0) / 1e12 + EVAL_CPU[arm]


def shares(n_workers: int) -> list:
    """Longest job first to the least loaded worker (deterministic)."""
    load = [0.0] * n_workers
    out = [[] for _ in range(n_workers)]
    for job in sorted(jobs(), key=lambda j: (-estimate(j), j)):
        k = min(range(n_workers), key=lambda i: (load[i], i))
        out[k].append(job)
        load[k] += estimate(job)
    return out


def panel_problems(seed=None, per_depth=None, check=True) -> list:
    p = CONFIG["replication_panel"]
    probs = G.generate_set(p["depths"], per_depth or p["per_depth"],
                           seed=p["seed"] if seed is None else seed)
    got = sha256_json(probs)
    if check and PANEL_SHA256 != "SET_BELOW" and got != PANEL_SHA256:
        raise RuntimeError(f"replication panel hash {got} differs from the frozen {PANEL_SHA256}")
    return probs


def run_arm(arm, seed, budget_label, sets, exclude, budget_scale=1.0, tag=""):
    TR.setup_torch(1000 + seed)
    model = build(arm)
    o, b = CONFIG["optimizer"], CONFIG["backbone"]
    stream = DisjointStream(100 + seed, exclude)
    budget = BUDGETS.get(budget_label, 0.0) * budget_scale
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
    tr["budget"] = budget
    model.eval()
    out = {"arm": arm, "seed": seed, "budget_label": budget_label, "train": tr,
           "params_sha256": params_sha(model), "parameters": core.parameter_count(model),
           "eval": {}}
    for name, encs in sets.items():
        if arm in ("B", "Zinit"):
            ev = TR.eval_backbone(model, encs, n_sup=b["n_sup_eval"])
            k_app = model.T * (model.n + 1)
            out["eval"][name] = {"pred": {str((k + 1) * k_app): ev["pred"][k]
                                          for k in range(b["n_sup_eval"])},
                                 "flops": {str((k + 1) * k_app): ev["flops"][k]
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
    return out, model


def prepare(panel):
    exclude = {p["question"] for p in panel}
    pt = prosqa.load(CONFIG["prosqa_test"])
    sets = {"heldout": [E.encode(p) for p in panel], "prosqa_test": [E.encode(p) for p in pt]}
    labels = {"heldout": [{"depth": p["depth"], "label": e["label"]}
                          for p, e in zip(panel, sets["heldout"])],
              "prosqa_test": [{"depth": len(p["steps"]), "label": e["label"]}
                              for p, e in zip(pt, sets["prosqa_test"])],
              "heldout_sha256": sha256_json(panel)}
    return sets, exclude, labels, pt


def name_of(arm, seed, b, tag=""):
    return f"arm_{arm}_s{seed}_{b}{tag}.json"


def worker(k: int, n: int) -> None:
    RAW.mkdir(exist_ok=True)
    CKPT.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    panel = panel_problems()
    sets, exclude, labels, pt = prepare(panel)
    if k == 0:
        (RAW / "labels.json").write_text(json.dumps(labels) + "\n")
        (RAW / "config.json").write_text(json.dumps(CONFIG, indent=1) + "\n")
        cue = {name: [{c: C.credit(p, c) for c in C.CUES} for p in probs]
               for name, probs in (("heldout", panel), ("prosqa_test", pt))}
        (RAW / "cues.json").write_text(json.dumps(cue) + "\n")
        (RAW / "shares.json").write_text(json.dumps(
            {"workers": n, "shares": [[list(j) for j in s] for s in shares(n)]}, indent=1) + "\n")
    print(f"worker {k}/{n}: panel {len(panel)} problems, sha256 {labels['heldout_sha256']}",
          flush=True)
    for arm, seed, b in shares(n)[k]:
        path = RAW / name_of(arm, seed, b)
        if path.exists():
            continue
        out, model = run_arm(arm, seed, b, sets, exclude)
        out["worker"] = k
        path.write_text(json.dumps(out) + "\n")
        torch.save(model.state_dict(), CKPT / f"{arm}_s{seed}_{b}.pt")
        tr = out["train"]
        print(f"{arm} s{seed} {b}: train {tr['flops']:.3e} ops, {tr['optimizer_steps']} steps, "
              f"{tr['problems']} problems, {tr['cpu_s']:.0f} cpu-s; elapsed "
              f"{time.perf_counter() - t0:.0f} s", flush=True)
    print(f"worker {k} done, {time.perf_counter() - t0:.0f} s", flush=True)


def replay() -> None:
    panel = panel_problems()
    sets, exclude, _, _ = prepare(panel)
    first = json.loads((RAW / name_of("B", 3, "x1")).read_text())
    again, _ = run_arm("B", 3, "x1", sets, exclude)
    res = {"arm": "B", "seed": 3, "budget_label": "x1",
           "params_sha256": [first["params_sha256"], again["params_sha256"]],
           "predictions_sha256": [first["predictions_sha256"], again["predictions_sha256"]],
           "identical": first["params_sha256"] == again["params_sha256"]
           and first["predictions_sha256"] == again["predictions_sha256"],
           "cpu_s_train": [first["train"]["cpu_s"], again["train"]["cpu_s"]]}
    (RAW / "replay.json").write_text(json.dumps(res, indent=1) + "\n")
    print("replay identical:", res["identical"], flush=True)


def smoke() -> None:
    """Every arm once at 1/100 of the budget, on a throwaway panel of 20 problems a depth (seed
    424242), into a scratch directory: a test of the code, not a reading."""
    panel = panel_problems(seed=424242, per_depth=20, check=False)
    sets, exclude, labels, _ = prepare(panel)
    sets["prosqa_test"] = sets["prosqa_test"][:50]
    scratch = Path(tempfile.mkdtemp(prefix="l02_smoke_"))
    for arm in ("B", "F", "E", "Zinit"):
        out, _ = run_arm(arm, 3, "x1" if arm != "Zinit" else "x0", sets, exclude,
                         budget_scale=0.01)
        (scratch / f"{arm}.json").write_text(json.dumps(out) + "\n")
        acc = {}
        for key, preds in out["eval"]["heldout"]["pred"].items():
            acc[key] = round(sum(int(p == x["label"]) for p, x in
                                 zip(preds, labels["heldout"])) / len(preds), 3)
        print(f"smoke {arm}: {out['train']['flops']:.2e} ops, {out['train']['cpu_s']:.1f} cpu-s, "
              f"held-out accuracy by inference budget {acc}", flush=True)
    print("smoke outputs in", scratch, flush=True)


def main(argv):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    if not argv or argv[0] == "panel":
        panel = panel_problems(check=False)
        print(len(panel), sha256_json(panel))
    elif argv[0] == "worker":
        worker(int(argv[1]), int(argv[2]))
    elif argv[0] == "replay":
        replay()
    elif argv[0] == "smoke":
        smoke()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
