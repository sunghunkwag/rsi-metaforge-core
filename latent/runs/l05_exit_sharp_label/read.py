"""L05's reading, fixed with the protocol before the decisive run (L04's reading with the family extended by L04's three
comparisons and with L05's names).

    python -m latent.runs.l05_exit_sharp_label.read          # raw/reading.json

The gate (``PROTOCOL.md``, L03's unchanged): for every seed, the backbone with the learned exit (BX, Q-exit at q = 0.5,
at most ``k_max`` supervision steps) against the backbone alone run for ``K_B = ceil(mean steps of BX)`` supervision
steps on every problem (at least BX's mean inference operations), the backbone alone being BX's own backbone or, where
BX's training CPU exceeds it by more than 10%, the CPU-matched backbone (``run.py matched``): (1) BX's horizon exceeds
B@K_B's; (2) on the panel's problems deeper than any trained, BX is right on more problems than B@K_B, by the exact
McNemar test with Holm's correction across the six seed-wise comparisons of the technique's two protocols (L03's three
and these three; ``rsi6/RESEARCH_PLAN.md``, section 14.2) at family-wise level 0.05. Everything else is reported and
decides nothing.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from latent.exit import q_exit
from latent.runs.l03_learned_exit.read import acc_by_depth, correct, spearman, stable_exit
from latent.stats import holm, horizon, mcnemar_items

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
L03 = HERE.parent / "l03_learned_exit" / "raw"
L04 = HERE.parent / "l04_exit_gate_training" / "raw"


def _load(name, folder=RAW):
    p = folder / name
    return json.loads(p.read_text()) if p.exists() else None


def l03_family() -> dict:
    """L03's three seed-wise p-values as its reading scored them (seed 8 on its CPU-matched control)."""
    r = _load("reading.json", L03)
    m8 = _load("matched_s8.json", L03)
    out = {f"L03_s{s}": r["seeds"][str(s)]["mcnemar"]["p"] for s in (6, 7)}
    out["L03_s8"] = m8["mcnemar"]["p"]
    r4 = _load("reading.json", L04)
    for s in (6, 7, 8):
        out[f"L04_s{s}"] = r4["seeds"][str(s)]["mcnemar"]["p"]
    return out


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
    pvals = l03_family()
    void = {}
    for s in seeds:
        BX, Fm, Z = (_load(f"arm_{a}_s{s}.json") for a in ("BX", "F", "Zinit"))
        if None in (BX, Fm, Z):
            raise SystemExit(f"seed {s}: an arm is missing")
        mt = _load(f"matched_s{s}.json")
        if mt is None:
            raise SystemExit(f"seed {s}: the compute condition was not read (run.py matched {s})")
        pbx = BX["eval"]["panel"]["pred"]
        lam = BX["eval"]["panel"]["lam"]
        step_flops = BX["eval"]["panel"]["step_flops"]
        steps = [q_exit(l, q, k_max) for l in lam]
        bx_pred = [pbx[str(t)][i] for i, t in enumerate(steps)]
        ad = BX["eval"]["panel"]["adaptive"]
        mean_steps = sum(steps) / len(steps)
        k_b = int(math.ceil(mean_steps - 1e-9))
        if mt["due"]:
            if not mt["in_band"]:
                void[s] = True
                b_src, pb = None, None
            else:
                Bm = _load(mt["scored"])
                b_src, pb = mt["scored"], Bm["eval"]["panel"]["pred"]
        else:
            b_src, pb = f"arm_BX_s{s}.json (its own backbone)", pbx
        l03b = _load(f"arm_B_s{s}.json", L03)
        rec = {"B_source": b_src, "compute_condition": mt,
               "backbone_equals_L03_B": l03b is not None and l03b["params_sha256"] == BX["params_sha256"],
               "adaptive_agrees": ad["steps"] == steps and ad["pred"] == bx_pred,
               "mean_exit_steps": mean_steps, "K_B": k_b}
        if pb is not None:
            b_pred = pb[str(k_b)]
            cb, cbx = correct(b_pred, lab), correct(bx_pred, lab)
            test = mcnemar_items([cbx[i] for i in deep_idx], [cb[i] for i in deep_idx])
            pvals[f"L05_s{s}"] = test["p"]
            rec.update({"horizon_BX": horizon(acc_by_depth(bx_pred, lab)),
                        "horizon_B_at_K_B": horizon(acc_by_depth(b_pred, lab)),
                        "deeper_right_BX": sum(cbx[i] for i in deep_idx),
                        "deeper_right_B_at_K_B": sum(cb[i] for i in deep_idx), "mcnemar": test})
        flops_bx = sum(t * f for t, f in zip(steps, step_flops))
        rec["inference_flops_mean"] = {"BX": flops_bx / len(lab), "B_at_K_B": k_b * sum(step_flops) / len(lab)}
        rec["inference_cpu_s"] = {"BX_adaptive": ad["cpu_s"], "B_one_step": BX["eval"]["panel"].get("cpu_s_one_step"),
                                  "B_at_K_B_estimate": k_b * (BX["eval"]["panel"].get("cpu_s_one_step") or 0.0)}
        rec["train"] = {"backbone_flops": BX["train"]["flops"], "gate_flops": BX["gate_training"]["flops"],
                        "backbone_cpu_s": BX["train"]["cpu_s"], "gate_phase_cpu_s": BX["gate_training"]["cpu_s"],
                        "BX_cpu_s": BX["train_cpu_s_total"], "optimizer_steps": BX["train"]["optimizer_steps"],
                        "problems": BX["train"]["problems"], "F_cpu_s": Fm["train"]["cpu_s"],
                        "F_flops": Fm["train"]["flops"]}
        g = BX["gate_training"]
        rec["gate_training"] = {k: g[k] for k in ("problems", "drawn", "updates", "lr", "loss_by_step",
                                                  "fraction_improving_next", "data_cpu_s", "cpu_s")}
        rec["gate_training"]["log_last"] = g["log"][-1]
        rec["parameters"] = {"BX": BX["parameters"], "F": Fm["parameters"]}
        # reported: the backbone at every number of steps (BX's own backbone); BX at other thresholds; adaptivity
        rec["B_by_steps"] = {}
        for k in range(1, k_max + 1):
            a = acc_by_depth(pbx[str(k)], lab)
            rec["B_by_steps"][k] = {"horizon": horizon(a),
                                    "deeper_right": sum(correct(pbx[str(k)], lab)[i] for i in deep_idx),
                                    "accuracy": round(sum(correct(pbx[str(k)], lab)) / len(lab), 4)}
        if pb is not None and pb is not pbx:
            rec["B_matched_by_steps"] = {k: {"horizon": horizon(acc_by_depth(v, lab)),
                                             "deeper_right": sum(correct(v, lab)[i] for i in deep_idx)}
                                         for k, v in pb.items()}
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
        # the oracle: the first step after which the answer stays right to step k_max (what a perfect exit would spend)
        orc = []
        for i in range(len(lab)):
            t_star = k_max
            for t in range(k_max, 0, -1):
                if pbx[str(t)][i] == lab[i]["label"]:
                    t_star = t
                else:
                    break
            orc.append(t_star)
        rec["oracle_exit_mean_steps"] = round(sum(orc) / len(orc), 4)
        one = [t for t, o in zip(steps, orc) if o == 1]
        rec["oracle_step_1"] = {"problems": len(one), "mean_exit_step": round(sum(one) / max(1, len(one)), 4),
                                "L04_mean_exit_step": {6: 2.88, 7: 2.60, 8: 2.43}.get(s)}
        st_rule = [stable_exit(pbx, k_max, i) for i in range(len(lab))]
        sr_pred = [pbx[str(t)][i] for i, t in enumerate(st_rule)]
        sr_k = int(math.ceil(sum(st_rule) / len(st_rule) - 1e-9))
        rec["stable_answer_rule"] = {"mean_steps": round(sum(st_rule) / len(st_rule), 4),
                                     "horizon": horizon(acc_by_depth(sr_pred, lab)),
                                     "deeper_right": sum(correct(sr_pred, lab)[i] for i in deep_idx), "K_B": sr_k,
                                     "B_at_K_B_horizon": horizon(acc_by_depth(pbx[str(sr_k)], lab))}
        # L03's exit on the same seed and backbone
        l03bx = _load(f"arm_BX_s{s}.json", L03)
        if l03bx is not None:
            st3 = [q_exit(l, q, k_max) for l in l03bx["eval"]["panel"]["lam"]]
            pr3 = [l03bx["eval"]["panel"]["pred"][str(t)][i] for i, t in enumerate(st3)]
            rec["L03_BX"] = {"mean_steps": round(sum(st3) / len(st3), 4), "horizon": horizon(acc_by_depth(pr3, lab))}
        # the controls
        fp = Fm["eval"]["panel"]["pred"]["1"]
        zp = Z["eval"]["panel"]["pred"]
        rec["F"] = {"horizon": horizon(acc_by_depth(fp, lab)), "accuracy": round(sum(correct(fp, lab)) / len(lab), 4),
                    "deeper_right": sum(correct(fp, lab)[i] for i in deep_idx)}
        rec["Zinit"] = {"accuracy_by_steps": {k: round(sum(correct(v, lab)) / len(lab), 4) for k, v in zp.items()},
                        "horizon_last": horizon(acc_by_depth(zp[max(zp, key=int)], lab))}
        # ProsQA's test split (secondary)
        pq_b = BX["eval"]["prosqa_test"]["pred"]
        pq_steps = [q_exit(l, q, k_max) for l in BX["eval"]["prosqa_test"]["lam"]]
        pq_bx_pred = [pq_b[str(t)][i] for i, t in enumerate(pq_steps)]
        pq = {f"B@{k}": round(sum(correct(pq_b[str(k)], plab)) / len(plab), 4) for k in (1, 2, 4, 8, 16)}
        pq["BX"] = round(sum(correct(pq_bx_pred, plab)) / len(plab), 4)
        pq["BX_mean_steps"] = round(sum(pq_steps) / len(pq_steps), 4)
        pq["F"] = round(sum(correct(Fm["eval"]["prosqa_test"]["pred"]["1"], plab)) / len(plab), 4)
        pq["BX_vs_B@4"] = mcnemar_items(correct(pq_bx_pred, plab), correct(pq_b["4"], plab))
        pq["BX_vs_B@1"] = mcnemar_items(correct(pq_bx_pred, plab), correct(pq_b["1"], plab))
        rec["prosqa_test"] = pq
        out["seeds"][s] = rec
    fam = holm(pvals)
    gate = {}
    for s in seeds:
        rec = out["seeds"][s]
        if void.get(s):
            gate[s] = {"horizon": False, "mcnemar": False, "passes": False, "void": True}
            continue
        rec["mcnemar"]["holm_adjusted"] = fam[f"L05_s{s}"]["adjusted"]
        one = rec["horizon_BX"] > rec["horizon_B_at_K_B"]
        two = rec["deeper_right_BX"] > rec["deeper_right_B_at_K_B"] and fam[f"L05_s{s}"]["adjusted"] < 0.05
        gate[s] = {"horizon": one, "mcnemar": two, "passes": one and two}
    out["gate"] = {"per_seed": gate, "passed": all(g["passes"] for g in gate.values())}
    out["family"] = fam
    out["replay"] = _load("replay.json")
    cues = _load("cues.json")
    if cues is not None:
        out["cues_mean_credit"] = {name: {c: round(sum(x[c] for x in cues[name]) / len(cues[name]), 4)
                                          for c in cues[name][0]} for name in ("panel", "prosqa_test")}
    (RAW / "reading.json").write_text(json.dumps(out, indent=1) + "\n")
    for s in seeds:
        r = out["seeds"][s]
        print(f"seed {s}: BX mean steps {r['mean_exit_steps']:.3f} (oracle {r['oracle_exit_mean_steps']}) K_B {r['K_B']} "
              f"horizon BX {r.get('horizon_BX')} B@K_B {r.get('horizon_B_at_K_B')} ({r['B_source']}); deeper right "
              f"{r.get('deeper_right_BX')} vs {r.get('deeper_right_B_at_K_B')}; spearman "
              f"{r['adaptivity']['spearman_depth_exit_step']}; backbone = L03's B: {r['backbone_equals_L03_B']}", flush=True)
    print("gate:", out["gate"], flush=True)
    print("family:", fam, flush=True)
    return out


if __name__ == "__main__":
    read()
