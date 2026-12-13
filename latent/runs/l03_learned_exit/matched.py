"""The CPU-matched control that PROTOCOL.md's compute condition calls for (``rsi6/RESEARCH_PLAN.md``, section 14.3).

Added after the decisive run, as the protocol fixes: on seed 8, BX's training CPU (54.8 s) exceeded B's (49.3 s) by more
than 10%, although the two trained bit-identical backbones (the gate adds about 1e-4 of the operations; the difference is
the machine's timing). B is trained again on seed 8 with its budget raised in steps of 10% until its training CPU lies
within +-10% of BX's; the first run inside that band is scored, and seed 8's part of the gate is read on it, with Holm's
correction across the three seeds as before (seeds 6 and 7 keep their own comparisons).

    python -m latent.runs.l03_learned_exit.matched          # raw/arm_B_s8_cpuK.json, raw/matched_s8.json
"""
from __future__ import annotations

import json
import math

from latent.exit import q_exit
from latent.runs.l03_learned_exit import run as R
from latent.runs.l03_learned_exit.read import acc_by_depth, correct
from latent.stats import holm, horizon, mcnemar_items

SEED = 8


def main() -> None:
    bx = json.loads((R.RAW / R.name_of("BX", SEED)).read_text())
    target = bx["train"]["cpu_s"]
    panel = R.panel_problems()
    sets, labels, _ = R.prepare(panel)
    chosen, tried = None, []
    for k in range(1, 11):
        scale = 1.0 + 0.1 * k
        out = R.run_arm("B", SEED, sets, budget_scale=scale)
        (R.RAW / R.name_of("B", SEED, f"_cpu{k}")).write_text(json.dumps(out) + "\n")
        ratio = out["train"]["cpu_s"] / target
        tried.append({"k": k, "budget_scale": round(scale, 2), "cpu_s": out["train"]["cpu_s"], "ratio_to_BX": ratio})
        print(f"B s{SEED} at x{scale:.1f} of the budget: {out['train']['cpu_s']:.1f} cpu-s ({ratio:.3f} of BX's)",
              flush=True)
        if abs(ratio - 1.0) <= 0.10:
            chosen = (k, out)
            break
        if ratio > 1.10:
            break
    res = {"seed": SEED, "BX_train_cpu_s": target, "tried": tried, "in_band": chosen is not None}
    if chosen is not None:
        k, b = chosen
        lab = labels["panel"]
        deep = [i for i, x in enumerate(lab) if x["depth"] in R.CONFIG["deeper_than_trained"]]
        q, k_max = R.CONFIG["exit"]["q"], R.CONFIG["exit"]["k_max"]
        steps = [q_exit(l, q, k_max) for l in bx["eval"]["panel"]["lam"]]
        bx_pred = [bx["eval"]["panel"]["pred"][str(t)][i] for i, t in enumerate(steps)]
        k_b = int(math.ceil(sum(steps) / len(steps) - 1e-9))
        b_pred = b["eval"]["panel"]["pred"][str(k_b)]
        cb, cbx = correct(b_pred, lab), correct(bx_pred, lab)
        test = mcnemar_items([cbx[i] for i in deep], [cb[i] for i in deep])
        reading = json.loads((R.RAW / "reading.json").read_text())
        pvals = {f"s{s}": reading["seeds"][str(s)]["mcnemar"]["p"] for s in R.SEEDS if s != SEED}
        pvals[f"s{SEED}"] = test["p"]
        fam = holm(pvals)
        h_bx, h_b = horizon(acc_by_depth(bx_pred, lab)), horizon(acc_by_depth(b_pred, lab))
        one = h_bx > h_b
        two = sum(cbx[i] for i in deep) > sum(cb[i] for i in deep) and fam[f"s{SEED}"]["adjusted"] < 0.05
        res.update({"scored": R.name_of("B", SEED, f"_cpu{k}"), "K_B": k_b, "horizon_BX": h_bx, "horizon_B_at_K_B": h_b,
                    "deeper_right_BX": sum(cbx[i] for i in deep), "deeper_right_B_at_K_B": sum(cb[i] for i in deep),
                    "mcnemar": test, "family": fam, "seed_passes": one and two,
                    "B_params_sha256": b["params_sha256"]})
    (R.RAW / f"matched_s{SEED}.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k not in ("family",)}, indent=1), flush=True)


if __name__ == "__main__":
    main()
