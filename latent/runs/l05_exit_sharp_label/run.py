"""L05: the learned exit, fix 2 (attempt 3 of the technique): L04's gate phase with Stage II's label of the next step
made sharper (k = 300 instead of 50), against the backbone alone, at matched training CPU and matched inference compute,
on L03's panel. This file is L04's ``run.py`` with the gate's phase taken from ``latent/exit_sharp.py``.

    python -m latent.runs.l05_exit_sharp_label.run worker K N     # worker K (0-based) of N: its jobs
    python -m latent.runs.l05_exit_sharp_label.run matched SEED   # the CPU-matched backbone of PROTOCOL.md, if due
    python -m latent.runs.l05_exit_sharp_label.run replay         # BX, seed 6, again
    python -m latent.runs.l05_exit_sharp_label.run smoke          # the pipeline at 1/100 of the budget on a throwaway
                                                                  # panel, into a scratch directory

Writes ``raw/`` (``smoke`` writes only to a scratch directory). The plan is ``PROTOCOL.md``; the reading's code is
``read.py``. Nothing of L01's to L04's code is changed: the fix is ``latent/exit_sharp.py``; L03's panel, its encoding
and its controls are read through L03's ``run.py``.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

from latent import exit as X
from latent import exit_deep as XD
from latent import exit_sharp as XS
from latent import train as TR
from latent.data import cues as C, deep as D
from latent.model import core
from latent.runs.l03_learned_exit import run as L03

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"

BUDGET = 3e12
SEEDS = (6, 7, 8)
CONFIG = json.loads(json.dumps(L03.CONFIG))         # L03's configuration: model, backbone, optimizer, panel, q, k_max
CONFIG["seeds"] = list(SEEDS)
CONFIG["exit"]["gate_training"] = {
    "fix": "attempt 3 of the technique (fix 2): Stage II's label of the next step at sharpness k = 300 "
           "(latent/exit_sharp.py); everything else is L04's gate phase (latent/exit_deep.py)",
    "phase": "after the backbone's training, the backbone frozen (Ouro's Stage II setting)",
    "problems": XD.GATE_PROBLEMS, "depths": list(XD.GATE_DEPTHS), "nodes": list(XD.GATE_SIZES),
    "facts": "nodes + 6", "stream_seed": "300 + seed", "supervision_steps": XD.GATE_STEPS,
    "updates": XD.GATE_UPDATES, "lr": XD.GATE_LR, "batch": XD.GATE_BATCH, "sampling_seed": "seed",
    "objective": "Ouro's Stage I (beta 0.05) + Stage II with the next step's label (k 300, gamma 0.005)",
    "stage2_k": XS.K_FIX,
}
CONFIG["cpu_band"] = 0.10
CONFIG["l03_family"] = "L03's three seed-wise p-values (seed 8 read on its CPU-matched control)"
PANEL_SHA256 = L03.PANEL_SHA256

# estimated CPU-seconds per job, used only to share the jobs between the workers
EST = {"BX": 200.0, "F": 80.0, "Zinit": 20.0}


def sha256_json(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def jobs() -> list:
    return [(arm, s) for s in SEEDS for arm in ("BX", "F", "Zinit")]


def shares(n_workers: int) -> list:
    """Longest job first to the least loaded worker (deterministic)."""
    load = [0.0] * n_workers
    out = [[] for _ in range(n_workers)]
    for job in sorted(jobs(), key=lambda j: (-EST[j[0]], j)):
        k = min(range(n_workers), key=lambda i: (load[i], i))
        out[k].append(job)
        load[k] += EST[job[0]]
    return out


def evaluate(model, gate, sets: dict, k_max: int, out: dict, adaptive: bool) -> None:
    ex = CONFIG["exit"]
    for name, encs in sets.items():
        ev = X.eval_steps(model, encs, k_max, gate=gate)
        out["eval"][name] = {"pred": {str(k + 1): ev["pred"][k] for k in range(k_max)}, "lam": ev["lam"],
                             "step_flops": ev["step_flops"], "cpu_s": ev["cpu_s"]}
        if adaptive and gate is not None:
            ad = X.run_adaptive(model, gate, encs, ex["q"], ex["k_max"])
            out["eval"][name]["adaptive"] = {"q": ex["q"], "pred": ad["pred"], "steps": ad["steps"],
                                             "cpu_s": ad["cpu_s"]}
        if name == "panel":
            t0 = time.process_time()
            X.eval_steps(model, encs, 1)
            out["eval"][name]["cpu_s_one_step"] = time.process_time() - t0


def run_arm(arm: str, seed: int, sets: dict, budget_scale: float = 1.0, k_eval: int | None = None,
            gate_scale: float = 1.0) -> dict:
    """``BX``: the backbone trained alone (``exit.train`` with no gate, which is the backbone B), then the gate's phase
    on the frozen backbone; evaluated with the gate attached (the answers after every step are B's). ``B``: the
    backbone alone (used for the CPU-matched control). ``F`` and ``Zinit``: L03's controls."""
    TR.setup_torch(1000 + seed)
    model, _ = L03.build("B" if arm in ("B", "BX", "Zinit") else "F")
    o, b, ex = CONFIG["optimizer"], CONFIG["backbone"], CONFIG["exit"]
    stream = D.Stream(100 + seed)
    budget = BUDGET * budget_scale
    wall0 = time.perf_counter()
    gate, gtr = None, None
    if arm in ("B", "BX"):
        tr = X.train(model, stream, budget, n_sup=b["n_sup_train"], gate=None, batch_size=o["batch_size"], lr=o["lr"])
    elif arm == "F":
        tr = X.train_onepass(model, stream, budget, batch_size=o["batch_size"], lr=o["lr"])
    else:
        tr = {"flops": 0.0, "optimizer_steps": 0, "problems": 0, "cpu_s": 0.0, "wall_s": 0.0, "log": []}
    tr["budget"] = budget
    backbone_sha = X.params_sha(model)
    if arm == "BX":
        gate = X.Gate(CONFIG["model"]["width"])
        gs = XD.GateStream(300 + seed)
        gtr = XS.gate_phase(model, gate, gs, updates=int(round(XD.GATE_UPDATES * gate_scale)), seed=seed,
                            label="sharp", k=XS.K_FIX)
        if X.params_sha(model) != backbone_sha:
            raise RuntimeError("the gate's phase changed the backbone")
    model.eval()
    out = {"arm": arm, "seed": seed, "budget_scale": budget_scale, "train": tr, "gate_training": gtr,
           "train_cpu_s_total": tr["cpu_s"] + (gtr["cpu_s"] if gtr else 0.0),
           "train_flops_total": tr["flops"] + (gtr["flops"] if gtr else 0.0),
           "params_sha256": backbone_sha,
           "gate_sha256": X.params_sha(gate) if gate is not None else None,
           "gate_state": {k: v.tolist() for k, v in gate.state_dict().items()} if gate is not None else None,
           "parameters": core.parameter_count(model) + (core.parameter_count(gate) if gate is not None else 0),
           "eval": {}}
    if arm == "F":
        for name, encs in sets.items():
            ev = X.eval_onepass(model, encs)
            out["eval"][name] = {"pred": {"1": ev["pred"]}, "cpu_s": ev["cpu_s"]}
    else:
        k_max = k_eval or (ex["k_max"] if arm != "Zinit" else CONFIG["zinit_k_max"])
        evaluate(model, gate, sets, k_max, out, adaptive=(arm == "BX"))
    out["wall_s_total"] = time.perf_counter() - wall0
    out["predictions_sha256"] = sha256_json({k: v["pred"] for k, v in out["eval"].items()})
    return out


def name_of(arm, seed, tag=""):
    return f"arm_{arm}_s{seed}{tag}.json"


def worker(k: int, n: int) -> None:
    RAW.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    panel = L03.panel_problems()
    sets, labels, pt = L03.prepare(panel)
    if labels["panel_sha256"] != PANEL_SHA256:
        raise RuntimeError("not L03's panel")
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
        print(f"{arm} s{seed}: train {tr['flops']:.3e} ops, {tr['optimizer_steps']} steps, {tr['cpu_s']:.0f} cpu-s; "
              f"total with the gate's phase {out['train_cpu_s_total']:.0f} cpu-s; elapsed {time.perf_counter() - t0:.0f} s",
              flush=True)
    print(f"worker {k} done, {time.perf_counter() - t0:.0f} s", flush=True)


def matched(seed: int) -> None:
    """PROTOCOL.md's compute condition: if BX's training CPU (the backbone's and the gate's phase) exceeds the
    backbone's alone by more than 10%, B is trained again with its budget raised in steps of 10% until its training CPU
    lies within +-10% of BX's; the first run inside the band is scored (``raw/matched_sSEED.json``). It is evaluated for
    the first ``K_B`` supervision steps, ``K_B`` the ceiling of BX's mean exit step on the panel."""
    bx = json.loads((RAW / name_of("BX", seed)).read_text())
    target = bx["train_cpu_s_total"]
    alone = bx["train"]["cpu_s"]
    res = {"seed": seed, "BX_train_cpu_s": target, "B_train_cpu_s": alone, "ratio": target / alone, "tried": []}
    if target <= (1.0 + CONFIG["cpu_band"]) * alone:
        res["due"] = False
        (RAW / f"matched_s{seed}.json").write_text(json.dumps(res, indent=1) + "\n")
        print(f"seed {seed}: no matched control due ({target / alone:.3f})", flush=True)
        return
    res["due"] = True
    lam = bx["eval"]["panel"]["lam"]
    q, k_max = CONFIG["exit"]["q"], CONFIG["exit"]["k_max"]
    steps = [X.q_exit(l, q, k_max) for l in lam]
    k_b = int(math.ceil(sum(steps) / len(steps) - 1e-9))
    panel = L03.panel_problems()
    sets, _, _ = L03.prepare(panel)
    chosen = None
    for k in range(1, 11):
        scale = 1.0 + 0.1 * k
        out = run_arm("B", seed, sets, budget_scale=scale, k_eval=max(k_b, 4))
        (RAW / name_of("B", seed, f"_cpu{k}")).write_text(json.dumps(out) + "\n")
        ratio = out["train"]["cpu_s"] / target
        res["tried"].append({"k": k, "budget_scale": round(scale, 2), "cpu_s": out["train"]["cpu_s"],
                             "ratio_to_BX": ratio})
        print(f"B s{seed} at x{scale:.1f}: {out['train']['cpu_s']:.1f} cpu-s ({ratio:.3f} of BX's)", flush=True)
        if abs(ratio - 1.0) <= CONFIG["cpu_band"]:
            chosen = name_of("B", seed, f"_cpu{k}")
            break
        if ratio > 1.0 + CONFIG["cpu_band"]:
            break
    res.update({"K_B": k_b, "scored": chosen, "in_band": chosen is not None})
    (RAW / f"matched_s{seed}.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1), flush=True)


def replay() -> None:
    panel = L03.panel_problems()
    sets, _, _ = L03.prepare(panel)
    first = json.loads((RAW / name_of("BX", 6)).read_text())
    again = run_arm("BX", 6, sets)
    res = {"arm": "BX", "seed": 6,
           "params_sha256": [first["params_sha256"], again["params_sha256"]],
           "gate_sha256": [first["gate_sha256"], again["gate_sha256"]],
           "predictions_sha256": [first["predictions_sha256"], again["predictions_sha256"]],
           "identical": first["params_sha256"] == again["params_sha256"]
           and first["gate_sha256"] == again["gate_sha256"]
           and first["predictions_sha256"] == again["predictions_sha256"],
           "cpu_s_train": [first["train_cpu_s_total"], again["train_cpu_s_total"]]}
    (RAW / "replay.json").write_text(json.dumps(res, indent=1) + "\n")
    print("replay identical:", res["identical"], flush=True)


def smoke() -> None:
    """Every arm once at 1/100 of the budget (the gate's phase at 1/30 of its updates), on a throwaway panel (seed
    424254, 2 problems a depth), into a scratch directory: a test of the code, not a reading."""
    panel = L03.panel_problems(seed=424254, per_depth=2, check=False)
    sets, labels, _ = L03.prepare(panel)
    sets["prosqa_test"] = sets["prosqa_test"][:40]
    scratch = Path(tempfile.mkdtemp(prefix="l05_smoke_"))
    for arm in ("BX", "B", "F", "Zinit"):
        out = run_arm(arm, 6, sets, budget_scale=0.01, gate_scale=1 / 30, k_eval=4 if arm in ("B", "BX") else None)
        (scratch / f"{arm}.json").write_text(json.dumps(out) + "\n")
        preds = out["eval"]["panel"]["pred"]
        last = preds[max(preds, key=int)]
        acc = sum(int(p == x["label"]) for p, x in zip(last, labels["panel"])) / len(last)
        print(f"smoke {arm}: {out['train']['flops']:.2e} ops, {out['train_cpu_s_total']:.1f} cpu-s, panel accuracy at "
              f"the last step {acc:.3f}", flush=True)
    print("smoke outputs in", scratch, flush=True)


def main(argv):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    if not argv:
        raise SystemExit(__doc__)
    if argv[0] == "worker":
        worker(int(argv[1]), int(argv[2]))
    elif argv[0] == "matched":
        matched(int(argv[1]))
    elif argv[0] == "replay":
        replay()
    elif argv[0] == "smoke":
        smoke()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
