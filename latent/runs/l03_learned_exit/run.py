"""L03: the backbone with a learned exit (Ouro, arXiv 2510.25741) against the backbone alone, at equal training
operations and matched inference compute, on a panel deeper than L01's and L02's.

    python -m latent.runs.l03_learned_exit.run panel          # build the panel, print its hash
    python -m latent.runs.l03_learned_exit.run worker K N     # worker K (0-based) of N: its jobs
    python -m latent.runs.l03_learned_exit.run replay         # BX, seed 6, again
    python -m latent.runs.l03_learned_exit.run smoke          # the pipeline at 1/100 of the budget on a
                                                              # throwaway panel, into a scratch directory

Writes ``raw/`` (``smoke`` writes only to a scratch directory). The plan is ``PROTOCOL.md``; the reading's code is
``read.py``. Nothing of L01's or L02's code is changed: the technique, the larger vocabulary and the deeper problems are
new modules (``latent/exit.py``, ``latent/data/deep.py``).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import torch

from latent import exit as X
from latent import train as TR
from latent.data import cues as C, deep as D, prosqa
from latent.model import core

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"

BUDGET = 3e12
SEEDS = (6, 7, 8)
PANEL_MAX_DEPTH = 36
PANEL_NODES, PANEL_FACTS = D.size_for(PANEL_MAX_DEPTH)
CONFIG = {
    "model": {"width": 64, "heads": 4, "inner": 128, "layers": 2, "mixer": "graph", "n_symbols": D.N_SYMBOLS},
    "backbone": {"n": 3, "T": 2, "n_sup_train": 4},
    "exit": {"source": "Ouro, arXiv 2510.25741", "reads": "mean over tokens of y after a supervision step",
             "stage1_beta": X.BETA, "stage2_k": X.K_SHARP, "stage2_gamma": X.GAMMA, "q": 0.5, "k_max": 16},
    "optimizer": {"name": "AdamW", "lr": 1e-3, "betas": [0.9, 0.95], "weight_decay": 0.01,
                  "warmup_fraction": 0.05, "clip": 1.0, "batch_size": 64},
    "budget_training_flops": BUDGET,
    "seeds": list(SEEDS),
    "stream_seed": "100 + seed",
    "init_seed": "1000 + seed",
    "train_depths": [3, 4, 5, 6],
    "train_graph": {"nodes": 30, "facts": 36},
    "panel": {"depths": list(range(3, PANEL_MAX_DEPTH + 1)), "per_depth": 100, "seed": 20261221,
              "nodes": PANEL_NODES, "facts": PANEL_FACTS, "sha256": "SET_BELOW"},
    "deeper_than_trained": list(range(7, PANEL_MAX_DEPTH + 1)),
    "zinit_k_max": 4,
    "prosqa_test": "prosqa_test.json",
    "threshold_raw_accuracy": 0.75,
}
PANEL_SHA256 = "44314b8052dcb37209f4510b2f8d2d05b72b75929ff1002b9cecff00ce14e007"
CONFIG["panel"]["sha256"] = PANEL_SHA256

# estimated CPU-seconds per job, used only to share the jobs between the workers
EST = {"B": 130.0, "BX": 160.0, "F": 80.0, "Zinit": 20.0}


def sha256_json(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def jobs() -> list:
    return [(arm, s) for s in SEEDS for arm in ("B", "BX", "F", "Zinit")]


def shares(n_workers: int) -> list:
    """Longest job first to the least loaded worker (deterministic)."""
    load = [0.0] * n_workers
    out = [[] for _ in range(n_workers)]
    for job in sorted(jobs(), key=lambda j: (-EST[j[0]], j)):
        k = min(range(n_workers), key=lambda i: (load[i], i))
        out[k].append(job)
        load[k] += EST[job[0]]
    return out


def panel_problems(seed=None, per_depth=None, check=True) -> list:
    p = CONFIG["panel"]
    probs = D.generate_set(p["depths"], per_depth or p["per_depth"], p["seed"] if seed is None else seed,
                           p["nodes"], p["facts"])
    got = sha256_json(probs)
    if check and PANEL_SHA256 != "SET_BELOW" and got != PANEL_SHA256:
        raise RuntimeError(f"panel hash {got} differs from the frozen {PANEL_SHA256}")
    return probs


def build(arm: str):
    m, b = CONFIG["model"], CONFIG["backbone"]
    cfg = {k: m[k] for k in ("width", "heads", "inner", "layers", "mixer")}
    if arm in ("B", "BX", "Zinit"):
        model = X.DeepBackbone(n=b["n"], T=b["T"], n_symbols=m["n_symbols"], **cfg)
        gate = X.Gate(m["width"]) if arm == "BX" else None
        return model, gate
    return X.DeepOnePass(n_symbols=m["n_symbols"], **cfg), None


def run_arm(arm: str, seed: int, sets: dict, budget_scale: float = 1.0) -> dict:
    TR.setup_torch(1000 + seed)
    model, gate = build(arm)
    o, b, ex = CONFIG["optimizer"], CONFIG["backbone"], CONFIG["exit"]
    stream = D.Stream(100 + seed)
    budget = BUDGET * budget_scale
    wall0 = time.perf_counter()
    if arm in ("B", "BX"):
        tr = X.train(model, stream, budget, n_sup=b["n_sup_train"], gate=gate, batch_size=o["batch_size"],
                     lr=o["lr"])
    elif arm == "F":
        tr = X.train_onepass(model, stream, budget, batch_size=o["batch_size"], lr=o["lr"])
    else:
        tr = {"flops": 0.0, "gate_flops": 0.0, "optimizer_steps": 0, "problems": 0, "cpu_s": 0.0, "wall_s": 0.0,
              "log": [], "gate_log": []}
    tr["budget"] = budget
    model.eval()
    out = {"arm": arm, "seed": seed, "train": tr, "params_sha256": X.params_sha(model),
           "gate_sha256": X.params_sha(gate) if gate is not None else None,
           "gate_state": {k: v.tolist() for k, v in gate.state_dict().items()} if gate is not None else None,
           "parameters": core.parameter_count(model) + (core.parameter_count(gate) if gate is not None else 0),
           "eval": {}}
    for name, encs in sets.items():
        if arm == "F":
            ev = X.eval_onepass(model, encs)
            out["eval"][name] = {"pred": {"1": ev["pred"]}, "cpu_s": ev["cpu_s"]}
            continue
        k_max = ex["k_max"] if arm != "Zinit" else CONFIG["zinit_k_max"]
        ev = X.eval_steps(model, encs, k_max, gate=gate)
        out["eval"][name] = {"pred": {str(k + 1): ev["pred"][k] for k in range(k_max)}, "lam": ev["lam"],
                             "step_flops": ev["step_flops"], "cpu_s": ev["cpu_s"]}
        if arm == "BX":
            ad = X.run_adaptive(model, gate, encs, ex["q"], ex["k_max"])
            out["eval"][name]["adaptive"] = {"q": ex["q"], "pred": ad["pred"], "steps": ad["steps"],
                                             "cpu_s": ad["cpu_s"]}
        if arm in ("B", "BX") and name == "panel":
            # the cost of running every problem to a fixed number of steps, for the CPU reading of B at matched compute
            t0 = time.process_time()
            X.eval_steps(model, encs, 1)
            out["eval"][name]["cpu_s_one_step"] = time.process_time() - t0
    out["wall_s_total"] = time.perf_counter() - wall0
    out["predictions_sha256"] = sha256_json({k: v["pred"] for k, v in out["eval"].items()})
    return out


def prepare(panel):
    pt = prosqa.load(CONFIG["prosqa_test"])
    sets = {"panel": [D.encode(p) for p in panel], "prosqa_test": [D.encode(p) for p in pt]}
    labels = {"panel": [{"depth": p["depth"], "label": e["label"]} for p, e in zip(panel, sets["panel"])],
              "prosqa_test": [{"depth": len(p["steps"]), "label": e["label"]} for p, e in zip(pt, sets["prosqa_test"])],
              "panel_sha256": sha256_json(panel)}
    return sets, labels, pt


def name_of(arm, seed, tag=""):
    return f"arm_{arm}_s{seed}{tag}.json"


def worker(k: int, n: int) -> None:
    RAW.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    panel = panel_problems()
    sets, labels, pt = prepare(panel)
    if k == 0:
        (RAW / "labels.json").write_text(json.dumps(labels) + "\n")
        (RAW / "config.json").write_text(json.dumps(CONFIG, indent=1) + "\n")
        cue = {name: [{c: C.credit(p, c) for c in C.CUES} for p in probs]
               for name, probs in (("panel", panel), ("prosqa_test", pt))}
        (RAW / "cues.json").write_text(json.dumps(cue) + "\n")
        (RAW / "shares.json").write_text(json.dumps(
            {"workers": n, "shares": [[list(j) for j in s] for s in shares(n)]}, indent=1) + "\n")
    print(f"worker {k}/{n}: panel {len(panel)} problems, sha256 {labels['panel_sha256']}", flush=True)
    for arm, seed in shares(n)[k]:
        path = RAW / name_of(arm, seed)
        if path.exists():
            continue
        out = run_arm(arm, seed, sets)
        out["worker"] = k
        path.write_text(json.dumps(out) + "\n")
        tr = out["train"]
        print(f"{arm} s{seed}: train {tr['flops']:.3e} ops, {tr['optimizer_steps']} steps, {tr['problems']} problems, "
              f"{tr['cpu_s']:.0f} cpu-s; elapsed {time.perf_counter() - t0:.0f} s", flush=True)
    print(f"worker {k} done, {time.perf_counter() - t0:.0f} s", flush=True)


def replay() -> None:
    panel = panel_problems()
    sets, _, _ = prepare(panel)
    first = json.loads((RAW / name_of("BX", 6)).read_text())
    again = run_arm("BX", 6, sets)
    res = {"arm": "BX", "seed": 6,
           "params_sha256": [first["params_sha256"], again["params_sha256"]],
           "gate_sha256": [first["gate_sha256"], again["gate_sha256"]],
           "predictions_sha256": [first["predictions_sha256"], again["predictions_sha256"]],
           "identical": first["params_sha256"] == again["params_sha256"]
           and first["gate_sha256"] == again["gate_sha256"]
           and first["predictions_sha256"] == again["predictions_sha256"],
           "cpu_s_train": [first["train"]["cpu_s"], again["train"]["cpu_s"]]}
    (RAW / "replay.json").write_text(json.dumps(res, indent=1) + "\n")
    print("replay identical:", res["identical"], flush=True)


def smoke() -> None:
    """Every arm once at 1/100 of the budget, on a throwaway panel (seed 424252, 5 problems a depth), into a scratch
    directory: a test of the code, not a reading."""
    panel = panel_problems(seed=424252, per_depth=5, check=False)
    sets, labels, _ = prepare(panel)
    sets["prosqa_test"] = sets["prosqa_test"][:40]
    scratch = Path(tempfile.mkdtemp(prefix="l03_smoke_"))
    for arm in ("B", "BX", "F", "Zinit"):
        out = run_arm(arm, 6, sets, budget_scale=0.01)
        (scratch / f"{arm}.json").write_text(json.dumps(out) + "\n")
        preds = out["eval"]["panel"]["pred"]
        last = preds[max(preds, key=int)]
        acc = sum(int(p == x["label"]) for p, x in zip(last, labels["panel"])) / len(last)
        print(f"smoke {arm}: {out['train']['flops']:.2e} ops, {out['train']['cpu_s']:.1f} cpu-s, panel accuracy at the "
              f"last step {acc:.3f}", flush=True)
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
