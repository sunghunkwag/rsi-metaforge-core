# RSI-7: the registered test, its records and its reading

The test of [`rsi7/PLAN.md`](../../PLAN.md), run on 2026-12-19 from a checkout of commit e8a0e0b
(the commit that fixed the plan and the code) on one machine with two CPU cores.

* `loops_designed/`, `loops_blank/`: the 36 loop records (six loop seeds, three arms, eight
  generations), committed in 57a0921 before the panel or the improver test was run.
* `panel_0.json` to `panel_3.json`: the sealed panel in four parts (8 analytic families x 60
  problems, 17 categories x 8 instances; 47 rules and the four hand-written rules).
* `improver_designed.json`, `improver_blank.json`: the improver test (sealed objective without
  Weierstrass, two artifacts in `artifacts.json`, test seeds 1 and 2).
* `reading.json`: the reading, written by `rsi7/experiments/reading.py` of commit e8a0e0b; the
  tables below are `python -m rsi7.experiments.tables reading.json`, unedited.
* `logs/`: what the panel and the improver test printed. The commands are in
  [`../run_queue.py`](../run_queue.py).

**Outcome by the plan's rule: the hypothesis holds for neither start.** From the designed start
the first half holds (R1, and R1b against separable CMA-ES itself) and the second half does not:
as an improver the rule after generation 8 is slightly *worse* than the designed rule it came from
(R2, all six loops). From blank rules both halves are large in five of six loops, and the sixth
blank rule never left its start (0 of 8 generations adopted), so the exact test over six loops
gives 0.0625 and neither R1 nor R2 holds. The hand-written improver starts faster than the
recursive one from a blank rule (R4).

Compute (rule 3 of `rsi6/RESEARCH_PLAN.md`, section 14), measured in the same processes: a loop
took 171, 169 and 169 CPU-seconds (designed start: `rec`, `fix_init`, `hand:sepcma`) and 170, 172
and 167 (blank start); a meta-step of the improver test 25.4 and 25.7 CPU-seconds for a learned
improver against 25.2 and 25.6 for separable CMA-ES; a rule's pass over the panel 26.8 to 27.3
CPU-seconds for every rule, learned or hand-written. No comparison needed a CPU-matched control.

Advantages are in the units of the plan: for analytic families the difference of log10 gaps in
units of the family's scale, squashed by tanh; for categories the difference in the share of the
achievable improvement reached. Positive favours the first rule named.

### Start: designed

| Reading | advantage | items: p (Holm) | loops with the sign | loops: exact p | holds |
| --- | --- | --- | --- | --- | --- |
| R1, first half: the rule after generation 8 against its starting rule, on the panel | +0.1884 | < 0.0001 (< 0.0001; n 616) | 6 of 6 positive | 0.0312 | **yes** |
| R2, second half: the same two rules as improvers (identical artifacts, matched budget) | -0.0082 | 0.0177 (0.0177; n 24) | 0 of 6 positive | 0.0312 | no |
| R3: `rec` against `fix_init` after generation 3, on the monitor | -0.0296 | 0.0021 (0.0105; n 840) | 0 of 6 positive | 0.0312 | no |
| R3: `rec` against `fix_init` after generation 8, on the panel | +0.0045 | 0.0918 (0.0918; n 616) | 3 of 6 positive | 0.2812 | no |
| R4: `rec` against the hand-written improver after generation 3, on the monitor | +0.0218 | 0.0043 (0.0144; n 840) | 3 of 6 positive | 0.5625 | no |
| R4: `rec` against the hand-written improver after generation 8, on the panel | +0.0081 | 0.0036 (0.0144; n 616) | 5 of 6 positive | 0.0625 | no |
| R1b: the rule after generation 8 against separable CMA-ES itself, on the panel | +0.1176 | < 0.0001 (0.0003; n 616) | 6 of 6 positive | 0.0312 | **yes** |
| R2b: the rule after generation 8 against separable CMA-ES, as improvers | -0.0038 | 0.0162 (0.0324; n 24) | 1 of 6 positive | 0.0625 | no |

The hypothesis (R1 and R2) for this start: **does not hold**.

By kind (advantage; positive favours the first rule named):

| Reading | analytic | combinatorial | control | learning | model_fit |
| --- | --- | --- | --- | --- | --- |
| R1 | +0.687 | +0.100 | +0.088 | +0.059 | +0.009 |
| R1b | +0.395 | +0.048 | +0.085 | +0.038 | +0.021 |
| R3_panel | +0.017 | -0.004 | +0.010 | -0.001 | +0.000 |
| R4_panel | +0.014 | +0.004 | +0.020 | +0.001 | +0.002 |

Improver test, mean outcome (the successor against the artifact; lower is better):

* R2: -0.8059 for the rule after generation 8, -0.8141 for the other improver; advantage from the blank artifact -0.0014, advantage from the designed artifact -0.0150
* R2b: -0.8059 for the rule after generation 8, -0.8097 for the other improver; advantage from the blank artifact -0.0017, advantage from the designed artifact -0.0059

Course (mean over the six loops of the monitor's train-family score; lower is better):

| Arm | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | adopted (per loop) | CPU-seconds (mean) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `rec` | -2.703 | -3.047 | -3.249 | -3.283 | -3.319 | -3.327 | -3.340 | -3.340 | [6, 6, 7, 6, 6, 5] | 171 |
| `fix_init` | -2.703 | -3.079 | -3.256 | -3.267 | -3.291 | -3.305 | -3.308 | -3.308 | [5, 5, 6, 5, 7, 4] | 169 |
| `hand:sepcma` | -2.706 | -3.085 | -3.243 | -3.288 | -3.291 | -3.321 | -3.322 | -3.331 | [5, 7, 6, 5, 5, 6] | 169 |

On the same monitor separable CMA-ES itself scores -3.070, SNES -2.210, OpenAI-ES -1.026, the hill climber -0.902.

Score gained by the adopted step of each generation (mean over loops; 0 where nothing was adopted):

| Arm | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `rec` | -1.254 | -0.346 | -0.166 | -0.039 | -0.034 | -0.017 | -0.032 | -0.003 |
| `fix_init` | -1.254 | -0.384 | -0.155 | -0.015 | -0.042 | -0.025 | -0.014 | +0.000 |
| `hand:sepcma` | -1.261 | -0.376 | -0.159 | -0.051 | -0.006 | -0.021 | -0.007 | -0.022 |

### Start: blank

| Reading | advantage | items: p (Holm) | loops with the sign | loops: exact p | holds |
| --- | --- | --- | --- | --- | --- |
| R1, first half: the rule after generation 8 against its starting rule, on the panel | +0.7334 | < 0.0001 (< 0.0001; n 616) | 5 of 6 positive | 0.0625 | no |
| R2, second half: the same two rules as improvers (identical artifacts, matched budget) | +0.4085 | < 0.0001 (< 0.0001; n 24) | 5 of 6 positive | 0.0625 | no |
| R3: `rec` against `fix_init` after generation 3, on the monitor | +0.3016 | < 0.0001 (0.0003; n 840) | 4 of 6 positive | 0.1250 | no |
| R3: `rec` against `fix_init` after generation 8, on the panel | +0.3187 | < 0.0001 (0.0003; n 616) | 5 of 6 positive | 0.0625 | no |
| R4: `rec` against the hand-written improver after generation 3, on the monitor | -0.6866 | < 0.0001 (0.0003; n 840) | 0 of 6 positive | 0.0312 | no |
| R4: `rec` against the hand-written improver after generation 8, on the panel | -0.2842 | < 0.0001 (0.0003; n 616) | 1 of 6 positive | 0.0625 | no |
| R1b: the rule after generation 8 against separable CMA-ES itself, on the panel | -0.1884 | < 0.0001 (0.0003; n 616) | 3 of 6 positive | 0.9062 | no |
| R2b: the rule after generation 8 against separable CMA-ES, as improvers | -0.2202 | 0.0005 (0.0005; n 24) | 1 of 6 positive | 0.1250 | no |

The hypothesis (R1 and R2) for this start: **does not hold**.

By kind (advantage; positive favours the first rule named):

| Reading | analytic | combinatorial | control | learning | model_fit |
| --- | --- | --- | --- | --- | --- |
| R1 | +0.781 | +0.642 | +0.661 | +0.856 | +0.728 |
| R1b | -0.001 | -0.240 | -0.109 | -0.289 | -0.303 |
| R3_panel | +0.596 | +0.253 | +0.295 | +0.266 | +0.184 |
| R4_panel | -0.306 | -0.280 | -0.185 | -0.327 | -0.324 |

Improver test, mean outcome (the successor against the artifact; lower is better):

* R2: -0.5895 for the rule after generation 8, -0.1810 for the other improver; advantage from the blank artifact +0.3549, advantage from the designed artifact +0.4620
* R2b: -0.5895 for the rule after generation 8, -0.8097 for the other improver; advantage from the blank artifact -0.2810, advantage from the designed artifact -0.1595

Course (mean over the six loops of the monitor's train-family score; lower is better):

| Arm | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | adopted (per loop) | CPU-seconds (mean) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `rec` | -0.075 | -0.417 | -0.837 | -1.168 | -1.425 | -1.644 | -1.935 | -2.313 | [0, 5, 7, 7, 7, 7] | 170 |
| `fix_init` | -0.075 | -0.186 | -0.410 | -0.442 | -0.572 | -0.642 | -0.657 | -0.745 | [0, 3, 6, 3, 3, 8] | 172 |
| `hand:sepcma` | -2.564 | -3.048 | -3.223 | -3.277 | -3.291 | -3.300 | -3.319 | -3.337 | [6, 6, 6, 6, 5, 7] | 167 |

On the same monitor separable CMA-ES itself scores -3.070, SNES -2.210, OpenAI-ES -1.026, the hill climber -0.902.

Score gained by the adopted step of each generation (mean over loops; 0 where nothing was adopted):

| Arm | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `rec` | -0.275 | -0.350 | -0.424 | -0.337 | -0.267 | -0.215 | -0.288 | -0.373 |
| `fix_init` | -0.275 | -0.114 | -0.221 | -0.036 | -0.122 | -0.084 | -0.018 | -0.091 |
| `hand:sepcma` | -2.713 | -0.463 | -0.156 | -0.077 | -0.031 | -0.014 | -0.010 | -0.009 |

### The panel, rule by rule

| Rule | analytic_score | combinatorial | control | learning | model_fit |
| --- | --- | --- | --- | --- | --- |
| d_start | -1.584 | 0.807 | 0.730 | 0.886 | 0.977 |
| d1_rec | -3.405 | 0.913 | 0.858 | 0.942 | 0.985 |
| d1_fix | -3.431 | 0.911 | 0.797 | 0.946 | 0.991 |
| d1_hand | -3.448 | 0.932 | 0.777 | 0.944 | 0.978 |
| b1_start | 0.908 | -0.598 | -0.216 | -0.978 | -0.961 |
| b1_rec | 0.908 | -0.598 | -0.216 | -0.978 | -0.961 |
| b1_fix | 0.908 | -0.598 | -0.216 | -0.978 | -0.961 |
| b1_hand | -3.471 | 0.896 | 0.775 | 0.942 | 0.984 |
| d2_rec | -3.430 | 0.908 | 0.822 | 0.942 | 0.985 |
| d2_fix | -3.413 | 0.912 | 0.826 | 0.946 | 0.984 |
| d2_hand | -3.431 | 0.898 | 0.796 | 0.954 | 0.982 |
| b2_start | 0.130 | 0.036 | -0.104 | -0.187 | -0.059 |
| b2_rec | -2.667 | 0.820 | 0.737 | 0.928 | 0.988 |
| b2_fix | -0.791 | 0.453 | 0.397 | 0.622 | 0.757 |
| b2_hand | -3.365 | 0.889 | 0.816 | 0.948 | 0.985 |
| d3_rec | -3.444 | 0.900 | 0.791 | 0.948 | 0.985 |
| d3_fix | -3.365 | 0.919 | 0.758 | 0.948 | 0.984 |
| d3_hand | -3.409 | 0.917 | 0.800 | 0.937 | 0.985 |
| b3_start | 0.043 | 0.212 | -0.046 | -0.211 | 0.134 |
| b3_rec | -3.400 | 0.890 | 0.821 | 0.948 | 0.985 |
| b3_fix | -1.651 | 0.633 | 0.599 | 0.826 | 0.914 |
| b3_hand | -3.346 | 0.899 | 0.849 | 0.940 | 0.985 |
| d4_rec | -3.412 | 0.883 | 0.813 | 0.953 | 0.984 |
| d4_fix | -3.377 | 0.906 | 0.813 | 0.948 | 0.984 |
| d4_hand | -3.343 | 0.897 | 0.806 | 0.938 | 0.984 |
| b4_start | 0.104 | -0.137 | -0.053 | -0.088 | 0.073 |
| b4_rec | -2.572 | 0.822 | 0.702 | 0.935 | 0.982 |
| b4_fix | -0.114 | 0.316 | -0.037 | 0.066 | 0.381 |
| b4_hand | -3.396 | 0.891 | 0.815 | 0.945 | 0.985 |
| d5_rec | -3.382 | 0.908 | 0.814 | 0.938 | 0.987 |
| d5_fix | -3.400 | 0.906 | 0.850 | 0.946 | 0.985 |
| d5_hand | -3.418 | 0.881 | 0.808 | 0.943 | 0.985 |
| b5_start | 0.321 | -0.075 | -0.070 | -0.476 | -0.194 |
| b5_rec | -3.383 | 0.885 | 0.862 | 0.934 | 0.987 |
| b5_fix | -0.749 | 0.511 | 0.427 | 0.655 | 0.783 |
| b5_hand | -3.397 | 0.902 | 0.817 | 0.953 | 0.986 |
| d6_rec | -3.447 | 0.929 | 0.808 | 0.948 | 0.986 |
| d6_fix | -3.408 | 0.909 | 0.801 | 0.944 | 0.983 |
| d6_hand | -3.408 | 0.893 | 0.801 | 0.948 | 0.986 |
| b6_start | -0.467 | 0.423 | 0.265 | 0.514 | 0.607 |
| b6_rec | -3.375 | 0.894 | 0.832 | 0.944 | 0.985 |
| b6_fix | -3.114 | 0.880 | 0.800 | 0.921 | 0.989 |
| b6_hand | -3.396 | 0.916 | 0.776 | 0.942 | 0.986 |
| hand:sepcma | -2.943 | 0.858 | 0.732 | 0.907 | 0.964 |
| hand:snes | -2.190 | 0.825 | 0.814 | 0.916 | 0.987 |
| hand:hill | -1.270 | 0.826 | 0.815 | 0.618 | 0.977 |
| hand:openai | -1.096 | 0.712 | 0.665 | 0.851 | 0.643 |
