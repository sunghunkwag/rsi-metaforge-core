"""L03's reading, fixed with the protocol before the decisive run.

    python -m latent.runs.l03_learned_exit.read          # raw/reading.json

The gate (``PROTOCOL.md``): for every seed, the backbone with the learned exit (BX, Q-exit at q = 0.5, at most
``k_max`` supervision steps) against the backbone alone run for ``K_B = ceil(mean steps of BX)`` supervision steps on
every problem (at least BX's mean inference operations): (1) BX's horizon exceeds B@K_B's; (2) on the panel's problems
deeper than any trained, BX is right on more problems than B@K_B, by the exact McNemar test with Holm's correction across
the three seeds at family-wise level 0.05. Everything else is reported and decides nothing.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from latent.exit import q_exit
from latent.stats import holm, horizon, mcnemar_items

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"


def _load(name):
    p = RAW / name
    return json.loads(p.read_text()) if p.exists() else None


def acc_by_depth(pred, labels) -> dict:
    out = {}
    for d in sorted({x["depth"] for x in labels}):
        idx = [i for i, x in enumerate(labels) if x["depth"] == d]
        out[d] = sum(int(pred[i] == labels[i]["label"]) for i in idx) / len(idx)
    return out


def correct(pred, labels) -> list:
    return [int(p == x["label"]) for p, x in zip(pred, labels)]


def spearman(a, b) -> float:
    def ranks(v):
        v = np.asarray(v, dtype=float)
        order = v.argsort(kind="mergesort")
        r = np.empty(len(v))
        r[order] = np.arange(len(v))
        for val in np.unique(v):                         # average ranks of ties
            m = v == val
            r[m] = r[m].mean()
        return r
    ra, rb = ranks(a), ranks(b)
    if ra.std() == 0 or rb.std() == 0:
        return 0.0
    return float(np.corrcoef(ra, rb)[0, 1])


def stable_exit(preds: dict, k_max: int, i: int) -> int:
    """The no-learning exit rule: the first step t >= 2 whose answer equals step t - 1's; else ``k_max``."""
    for t in range(2, k_max + 1):
        if preds[str(t)][i] == preds[str(t - 1)][i]:
            return t
    return k_max


def read() -> dict:
    cfg = _load("config.json")
    labels = _load("labels.json")
    if cfg is None or labels is None:
        raise SystemExit("raw/ is not complete")
    ex = cfg["exit"]
    q, k_max = ex["q"], ex["k_max"]
    seeds = cfg["seeds"]
    lab, plab = labels["panel"], labels["prosqa_test"]
    deep_idx = [i for i, x in enumerate(lab) if x["depth"] in cfg["deeper_than_trained"]]
    out = {"panel_sha256": labels["panel_sha256"], "problems": len(lab), "deeper_problems": len(deep_idx),
           "seeds": {}, "config": cfg}
    pvals = {}
    for s in seeds:
        B, BX, Fm, Z = (_load(f"arm_{a}_s{s}.json") for a in ("B", "BX", "F", "Zinit"))
        if None in (B, BX, Fm, Z):
            raise SystemExit(f"seed {s}: an arm is missing")
        pb, pbx = B["eval"]["panel"]["pred"], BX["eval"]["panel"]["pred"]
        lam = BX["eval"]["panel"]["lam"]
        step_flops = B["eval"]["panel"]["step_flops"]
        steps = [q_exit(l, q, k_max) for l in lam]
        bx_pred = [pbx[str(t)][i] for i, t in enumerate(steps)]
        ad = BX["eval"]["panel"]["adaptive"]
        mean_steps = sum(steps) / len(steps)
        k_b = int(math.ceil(mean_steps - 1e-9))
        b_pred = pb[str(k_b)]
        cb, cbx = correct(b_pred, lab), correct(bx_pred, lab)
        h_bx, h_b = horizon(acc_by_depth(bx_pred, lab)), horizon(acc_by_depth(b_pred, lab))
        test = mcnemar_items([cbx[i] for i in deep_idx], [cb[i] for i in deep_idx])
        pvals[f"s{s}"] = test["p"]
        flops_bx = sum(t * f for t, f in zip(steps, step_flops))
        flops_b = k_b * sum(step_flops)
        rec = {
            "trunk_identical": B["params_sha256"] == BX["params_sha256"],
            "predictions_identical_per_step": pb == pbx,
            "adaptive_agrees": ad["steps"] == steps and ad["pred"] == bx_pred,
            "mean_exit_steps": mean_steps, "K_B": k_b,
            "horizon_BX": h_bx, "horizon_B_at_K_B": h_b,
            "deeper_right_BX": sum(cbx[i] for i in deep_idx), "deeper_right_B_at_K_B": sum(cb[i] for i in deep_idx),
            "mcnemar": test,
            "inference_flops_mean": {"BX": flops_bx / len(lab), "B_at_K_B": flops_b / len(lab)},
            "inference_cpu_s": {"BX_adaptive": ad["cpu_s"], "B_one_step": B["eval"]["panel"].get("cpu_s_one_step"),
                                "B_at_K_B_estimate": k_b * (B["eval"]["panel"].get("cpu_s_one_step") or 0.0)},
            "train": {a: {"flops": r["train"]["flops"], "gate_flops": r["train"].get("gate_flops", 0.0),
                          "optimizer_steps": r["train"]["optimizer_steps"], "problems": r["train"]["problems"],
                          "cpu_s": r["train"]["cpu_s"]} for a, r in (("B", B), ("BX", BX), ("F", Fm))},
            "parameters": {"B": B["parameters"], "BX": BX["parameters"], "F": Fm["parameters"]},
        }
        # reported: B at every number of steps; BX at other thresholds; adaptivity; the no-learning exit rule
        rec["B_by_steps"] = {}
        for k in range(1, k_max + 1):
            a = acc_by_depth(pb[str(k)], lab)
            rec["B_by_steps"][k] = {"horizon": horizon(a), "deeper_right": sum(correct(pb[str(k)], lab)[i] for i in deep_idx),
                                    "accuracy": round(sum(correct(pb[str(k)], lab)) / len(lab), 4),
                                    "by_depth": {d: round(v, 3) for d, v in a.items()}}
        rec["BX_by_q"] = {}
        for qq in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
            st = [q_exit(l, qq, k_max) for l in lam]
            pr = [pbx[str(t)][i] for i, t in enumerate(st)]
            a = acc_by_depth(pr, lab)
            rec["BX_by_q"][qq] = {"mean_steps": round(sum(st) / len(st), 4), "horizon": horizon(a),
                                  "deeper_right": sum(correct(pr, lab)[i] for i in deep_idx)}
        depths = [x["depth"] for x in lab]
        rec["adaptivity"] = {
            "spearman_depth_exit_step": round(spearman(depths, steps), 4),
            "mean_exit_step_by_depth": {d: round(float(np.mean([t for t, dd in zip(steps, depths) if dd == d])), 3)
                                        for d in sorted(set(depths))},
            "lambda_mean_by_step": [round(float(v), 4) for v in np.mean(np.asarray(lam), 0)],
            "lambda_sd_by_step": [round(float(v), 4) for v in np.std(np.asarray(lam), 0)],
            "exit_step_counts": {t: steps.count(t) for t in sorted(set(steps))},
        }
        st_rule = [stable_exit(pb, k_max, i) for i in range(len(lab))]
        sr_pred = [pb[str(t)][i] for i, t in enumerate(st_rule)]
        sr_mean = sum(st_rule) / len(st_rule)
        sr_k = int(math.ceil(sr_mean - 1e-9))
        rec["stable_answer_rule"] = {"mean_steps": round(sr_mean, 4), "horizon": horizon(acc_by_depth(sr_pred, lab)),
                                     "deeper_right": sum(correct(sr_pred, lab)[i] for i in deep_idx),
                                     "K_B": sr_k, "B_at_K_B_horizon": horizon(acc_by_depth(pb[str(sr_k)], lab)),
                                     "B_at_K_B_deeper_right": sum(correct(pb[str(sr_k)], lab)[i] for i in deep_idx)}
        # the controls
        fp = Fm["eval"]["panel"]["pred"]["1"]
        zp = Z["eval"]["panel"]["pred"]
        rec["F"] = {"horizon": horizon(acc_by_depth(fp, lab)), "accuracy": round(sum(correct(fp, lab)) / len(lab), 4),
                    "deeper_right": sum(correct(fp, lab)[i] for i in deep_idx)}
        rec["Zinit"] = {"accuracy_by_steps": {k: round(sum(correct(v, lab)) / len(lab), 4) for k, v in zp.items()},
                        "horizon_last": horizon(acc_by_depth(zp[max(zp, key=int)], lab))}
        # ProsQA's test split (secondary): the fall after the first supervision step, and whether the exit avoids it
        pq_b, pq_bx = B["eval"]["prosqa_test"]["pred"], BX["eval"]["prosqa_test"]["pred"]
        pq_steps = [q_exit(l, q, k_max) for l in BX["eval"]["prosqa_test"]["lam"]]
        pq_bx_pred = [pq_bx[str(t)][i] for i, t in enumerate(pq_steps)]
        pq = {f"B@{k}": round(sum(correct(pq_b[str(k)], plab)) / len(plab), 4) for k in (1, 2, 4, 8, 16)}
        pq["BX"] = round(sum(correct(pq_bx_pred, plab)) / len(plab), 4)
        pq["BX_mean_steps"] = round(sum(pq_steps) / len(pq_steps), 4)
        pq["F"] = round(sum(correct(Fm["eval"]["prosqa_test"]["pred"]["1"], plab)) / len(plab), 4)
        pq["BX_vs_B@4"] = mcnemar_items(correct(pq_bx_pred, plab), correct(pq_b["4"], plab))
        pq["BX_vs_B@1"] = mcnemar_items(correct(pq_bx_pred, plab), correct(pq_b["1"], plab))
        rec["prosqa_test"] = pq
        rec["gate_log_last"] = BX["train"].get("gate_log", [])[-3:]
        out["seeds"][s] = rec
    fam = holm(pvals)
    gate = {}
    for s in seeds:
        rec = out["seeds"][s]
        rec["mcnemar"]["holm_adjusted"] = fam[f"s{s}"]["adjusted"]
        one = rec["horizon_BX"] > rec["horizon_B_at_K_B"]
        two = (rec["deeper_right_BX"] > rec["deeper_right_B_at_K_B"] and fam[f"s{s}"]["adjusted"] < 0.05)
        gate[s] = {"horizon": one, "mcnemar": two, "passes": one and two}
    out["gate"] = {"per_seed": gate, "passed": all(g["passes"] for g in gate.values())}
    out["family"] = fam
    rep = _load("replay.json")
    out["replay"] = rep
    cues = _load("cues.json")
    if cues is not None:
        cr = {}
        for name, lb in (("panel", lab), ("prosqa_test", plab)):
            cr[name] = {c: round(sum(x[c] for x in cues[name]) / len(cues[name]), 4) for c in cues[name][0]}
        out["cues_mean_credit"] = cr
    (RAW / "reading.json").write_text(json.dumps(out, indent=1) + "\n")
    for s in seeds:
        r = out["seeds"][s]
        print(f"seed {s}: BX mean steps {r['mean_exit_steps']:.3f} K_B {r['K_B']} horizon BX {r['horizon_BX']} "
              f"B@K_B {r['horizon_B_at_K_B']}; deeper right {r['deeper_right_BX']} vs {r['deeper_right_B_at_K_B']}, "
              f"p {r['mcnemar']['p']:.3g}, Holm {r['mcnemar']['holm_adjusted']:.3g}; trunk identical "
              f"{r['trunk_identical']}; spearman {r['adaptivity']['spearman_depth_exit_step']}", flush=True)
    print("gate:", out["gate"], flush=True)
    return out


if __name__ == "__main__":
    read()
