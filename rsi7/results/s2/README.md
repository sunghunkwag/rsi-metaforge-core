# RSI-7, S2: the records and the reading

The protocol of [`rsi7/PLAN_S2.md`](../../PLAN_S2.md), run on 2026-12-19 from a checkout of commit
09f9638 (its plan and code, committed before the first protocol's panel and improver test were run).
It is the second protocol for the blank start; the first one's miss stands
([`../registered/README.md`](../registered/README.md)).

* `loops_blank/`: blank rules of loop seeds 7 to 12, arms `rec` and `fix_init`, eight generations,
  the second chance in both (a meta-step may recommend one of its four best candidates instead of
  its mean; the gate is unchanged).
* `panel_0.json`, `panel_1.json`: the sealed panel (the same problems, instances and seeds as in the
  first protocol; its third reading) with the rules `b<seed>_start`, `b<seed>_rec`, `b<seed>_fix`.
* `improver_blank.json`: the improver test (the same objective, artifacts and test seeds; the
  second chance for every improver).
* `reading_s2.json`: the reading (`rsi7/experiments/reading_s2.py` of commit 09f9638); the tables
  below are `python -m rsi7.experiments.tables reading_s2.json`, unedited.

**Outcome: both halves hold for the blank start by the second protocol**, with the first
protocol's two item-level tests counted in the family (Holm over four). All six blank rules left
their start in the first generation; after eight generations every one of them beats its start
(R1'), is a better improver than its start (R2') and beats separable CMA-ES itself on the sealed
panel (R1b', positive in each of the five kinds). The recursive arm is ahead of the frozen blank
rule (R3'), most clearly on the analytic families.

What the pass does not say:

* It is a second protocol, written after the first protocol's loops were seen (not its panel).
* The second chance carries much of the start. With it the frozen blank rule also climbs (to
  -3.011 on the monitor against -3.333 for the recursive arm; without it, -0.745 in the first
  protocol), and most adopted steps were one of the four best candidates, not the improver's mean
  (33 of 46 in the recursive arm, 45 of 47 in the frozen arm).
* As an improver the rule after generation 8 is no better than separable CMA-ES (R2b').
* The loop levels off where the designed start's loops did (-3.27 to -3.38 on the monitor).

Compute, measured in the same processes: a loop took 172 (`rec`) and 174 (`fix_init`)
CPU-seconds; a meta-step of the improver test 26.1 CPU-seconds for a learned improver against 25.9
for separable CMA-ES; a rule's pass over the panel 26.4 to 27.1 CPU-seconds.

### S2: blank rules of new seeds, with the second chance

| Reading | advantage | items: p (Holm) | loops with the sign | loops: exact p | holds |
| --- | --- | --- | --- | --- | --- |
| R1', first half: the rule after generation 8 against its blank start, on the panel | +1.0434 | < 0.0001 (0.0002; n 616) | 6 of 6 positive | 0.0312 | **yes** |
| R2', second half: the same two rules as improvers (identical artifacts, matched budget) | +0.1487 | < 0.0001 (0.0002; n 24) | 6 of 6 positive | 0.0312 | **yes** |
| R3': `rec` against `fix_init` after generation 8, on the panel | +0.0635 | < 0.0001 (0.0001; n 616) | 6 of 6 positive | 0.0312 | **yes** |
| R1b': the rule after generation 8 against separable CMA-ES itself, on the panel | +0.1132 | < 0.0001 (0.0001; n 616) | 6 of 6 positive | 0.0312 | **yes** |
| R2b': the rule after generation 8 against separable CMA-ES, as improvers | -0.0041 | 0.0793 (0.0793; n 24) | 1 of 6 positive | 0.0625 | no |

In the family of four that decides the blank start (rule 2 of section 14), the first protocol's item-level tests read: R1 Holm p 0.0002, R2 Holm p 0.0002.

The hypothesis (R1' and R2') for the blank start, by the second protocol: **holds**.

By kind (advantage; positive favours the first rule named):

| Reading | analytic | combinatorial | control | learning | model_fit |
| --- | --- | --- | --- | --- | --- |
| R1' | +0.929 | +1.021 | +0.882 | +1.233 | +1.152 |
| R3' | +0.257 | +0.026 | +0.017 | +0.016 | +0.001 |
| R1b' | +0.382 | +0.052 | +0.078 | +0.037 | +0.017 |

Improver test, mean outcome (the successor against the artifact; lower is better):

* R2': -0.8029 for the rule after generation 8, -0.6542 for the other improver; advantage from the blank artifact +0.1368, advantage from the designed artifact +0.1607
* R2b': -0.8029 for the rule after generation 8, -0.8070 for the other improver; advantage from the blank artifact -0.0025, advantage from the designed artifact -0.0057

Course (mean over the six loops of the monitor's train-family score; lower is better):

| Arm | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | left its start | adopted (per loop) | of them from the elite | CPU-seconds (mean) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `rec` | -0.800 | -1.951 | -2.611 | -3.010 | -3.201 | -3.258 | -3.293 | -3.333 | 6 of 6 | [8, 8, 8, 8, 7, 7] | [6, 6, 6, 5, 6, 4] | 172 |
| `fix_init` | -0.800 | -1.626 | -2.028 | -2.409 | -2.670 | -2.835 | -2.943 | -3.011 | 6 of 6 | [8, 8, 8, 8, 8, 7] | [8, 7, 8, 8, 8, 6] | 174 |

The same, loop by loop, after generation 8: `rec` -3.326, -3.329, -3.329, -3.265, -3.380, -3.371; `fix_init` -2.807, -3.053, -2.996, -3.015, -3.098, -3.100.

### S2: the panel, rule by rule

| Rule | analytic_score | combinatorial | control | learning | model_fit |
| --- | --- | --- | --- | --- | --- |
| b7_start | 1.087 | -0.686 | -0.303 | -0.901 | -0.990 |
| b7_rec | -3.409 | 0.915 | 0.829 | 0.952 | 0.983 |
| b7_fix | -2.972 | 0.868 | 0.806 | 0.943 | 0.974 |
| b8_start | -0.548 | 0.365 | 0.109 | 0.181 | 0.714 |
| b8_rec | -3.411 | 0.915 | 0.846 | 0.956 | 0.984 |
| b8_fix | -3.185 | 0.869 | 0.811 | 0.948 | 0.984 |
| b9_start | 1.101 | -0.662 | -0.294 | -1.000 | -0.989 |
| b9_rec | -3.423 | 0.911 | 0.811 | 0.967 | 0.966 |
| b9_fix | -3.109 | 0.896 | 0.800 | 0.945 | 0.983 |
| b10_start | 0.217 | -0.218 | -0.065 | -0.219 | -0.499 |
| b10_rec | -3.476 | 0.928 | 0.850 | 0.957 | 0.989 |
| b10_fix | -3.108 | 0.908 | 0.798 | 0.946 | 0.987 |
| b11_start | 0.097 | 0.128 | -0.089 | -0.152 | -0.073 |
| b11_rec | -3.438 | 0.923 | 0.825 | 0.955 | 0.986 |
| b11_fix | -3.188 | 0.911 | 0.836 | 0.937 | 0.977 |
| b12_start | -0.778 | 0.465 | 0.369 | 0.434 | 0.814 |
| b12_rec | -3.408 | 0.925 | 0.861 | 0.950 | 0.983 |
| b12_fix | -3.238 | 0.908 | 0.866 | 0.923 | 0.983 |
| hand:sepcma | -2.943 | 0.868 | 0.759 | 0.919 | 0.964 |
| hand:snes | -2.190 | 0.832 | 0.847 | 0.928 | 0.987 |
| hand:hill | -1.270 | 0.836 | 0.831 | 0.624 | 0.977 |
| hand:openai | -1.096 | 0.715 | 0.680 | 0.862 | 0.643 |
