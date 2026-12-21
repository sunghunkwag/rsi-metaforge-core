# RSI-8: the registered test, its records and its reading

The test is fixed in [`../../PLAN.md`](../../PLAN.md) (commit `f8ea0fe`, pushed before any run). Every
run was made from a checkout of that commit by [`../run_queue.py`](../run_queue.py), on two CPU
cores, on 2026-12-21 (UTC), in 3 hours 28 minutes. The 24 loop records were committed when the
loops had finished and before any output of a swap test existed (`27165c5`); the records of the
swap tests, the full-size test and the panel were committed before the reading (`ac22ba8`);
`reading.json` is the output of the plan's reading code on them (`311bab8`). The tables below are
written by `python -m rsi8.experiments.tables reading.json`; no number in them is typed by hand.

**By the plan's rule the claim does not hold: A1 holds, B1 does not.** What the readings say is in
[`../../README.md`](../../README.md).

![The registered reading, loop by loop](swap.png)

Advantages of improvers, loop by loop (a point or thin line is one of the six loops; a tick or the
thick line is their mean). a: the recursive arm's improver after generations 0, 2, 4 and 6 against
the improver it started from, on the same 400 improving jobs on sealed families. b: the same
measure after generation 6 for every arm. c: the level-2 swap; the improver handed on by a search
that the recursive arm's improver runs, against the one handed on by the starting improver and by
separable CMA-ES from the same 18 cells. Drawn by the function `draw` of
`rsi8/experiments/plot_swap.py` from `reading.json`; the committed picture was styled and checked
with the session's figure tools, and `python -m rsi8.experiments.plot_swap` draws the same data
plainly.

| File | What it holds |
| --- | --- |
| `loops/` | the 24 loops: for every generation the candidate's gate (its 250 paired values included), whether it was adopted, the improver held (its 171 numbers; in the ternary arm also its 190 latent numbers and the count of connections), the search's trace, the monitor and CPU |
| `swap_l1_a`, `swap_l1_b` (`.json`, `.npz`) | the level-1 swap: the scores of what each of 38 improvers handed on, on every scoring problem of the same 400 episodes |
| `swap_l2_1` to `swap_l2_6` | the level-2 swap, one file a seed: for every artifact and searcher the improver handed on (its 171 numbers) and the scores of its products on the cell's 150 episodes |
| `full_1`, `full_2`, `products/` | RSI-7's improver test at full size on RSI-8's improvers, and the solver every improver handed on |
| `panel_0`, `panel_1` | those solvers on new instances of RSI-7's sealed panel |
| `reading.json` | the registered reading |
| `cpu_interleaved*` | the supplement of [`../../PLAN_CPU.md`](../../PLAN_CPU.md) |
| `logs/` | the output of every job (`.txt`, because the repository ignores `*.log`) |

### The claim

| Reading | advantage | items: p (Holm in its family; n) | loops with the sign | loops: exact p | CPU, first / second | holds |
| --- | --- | --- | --- | --- | --- | --- |
| **A1**: `rec` after generation 6 against the starting improver, the same level-1 jobs | +0.1163 | < 0.0001 (0.0004; n 400) | 6 positive, 0 negative of 6 | 0.0312 | 1.04 | **yes** |
| **B1**: the same two as searchers for the next improver, the same artifacts and budget | +0.0161 | 0.0689 (0.1378; n 18) | 6 positive, 0 negative of 6 | 0.0312 | 0.98 | no |

The claim (A1 and B1) holds: **no**. Holm's correction for these two is made in the family of nine that counts the earlier protocols' comparisons; in a family of the two alone the corrected values are < 0.0001 (A1) and 0.0689 (B1).

| Comparison in the family of nine | items: p as registered | Holm in the family |
| --- | --- | --- |
| RSI-7 designed start R1 | < 0.0001 | 0.0004 |
| RSI-7 designed start R2 | 0.0177 | 0.0532 |
| RSI-7 blank start R1 | < 0.0001 | 0.0004 |
| RSI-7 blank start R2 | < 0.0001 | 0.0004 |
| RSI-7 S1a | 0.3255 | 0.3255 |
| RSI-7 S2 R1' | < 0.0001 | 0.0004 |
| RSI-7 S2 R2' | < 0.0001 | 0.0004 |
| RSI-8 A1 | < 0.0001 | 0.0004 |
| RSI-8 B1 | 0.0689 | 0.1378 |

### The other readings of the plan

| Reading | advantage | items: p (Holm in its family; n) | loops with the sign | loops: exact p | CPU, first / second | holds |
| --- | --- | --- | --- | --- | --- | --- |
| A1b: `rec` after generation 6 against separable CMA-ES, as improvers | +0.1237 | < 0.0001 (0.0006; n 400) | 6 positive, 0 negative of 6 | 0.0312 | 0.92 | **yes** |
| A3: `rec` against `fix_init` after generation 6 | -0.0149 | 0.0021 (0.0189; n 400) | 1 positive, 5 negative of 6 | 0.1250 | 0.94 | no |
| A4: `rec` against `hand:sepcma` after generation 6 | -0.0059 | 0.2420 (1.0000; n 400) | 3 positive, 3 negative of 6 | 0.6250 | 0.81 | no |
| A_late: `rec` after generation 6 against `rec` after generation 2 | +0.0676 | < 0.0001 (0.0006; n 400) | 6 positive, 0 negative of 6 | 0.0312 | 0.86 | no |
| A_tern: `tern` after generation 6 against the starting improver | +0.1239 | < 0.0001 (0.0006; n 400) | 6 positive, 0 negative of 6 | 0.0312 | 1.05 | **yes** |
| A_tern_rec: `tern` against `rec` after generation 6 | +0.0157 | 0.0048 (0.0339; n 400) | 4 positive, 2 negative of 6 | 0.2500 | 1.01 | no |
| B1b: `rec` after generation 6 against separable CMA-ES, as searchers for the next improver | +0.0260 | 0.0024 (0.0196; n 18) | 6 positive, 0 negative of 6 | 0.0312 | 1.03 | **yes** |
| C1: `rec` after generation 6 against the starting improver, RSI-7's full-size improver test | +0.0002 | 0.8660 (1.0000; n 24) | 3 positive, 3 negative of 6 | 0.9062 | 0.98 | no |
| C1b: `rec` after generation 6 against separable CMA-ES, the same test | +0.0046 | 0.0074 (0.0444; n 24) | 5 positive, 1 negative of 6 | 0.0625 | 0.97 | no |
| C_tern: `tern` after generation 6 against the starting improver, the same test | -0.0004 | 0.7403 (1.0000; n 24) | 2 positive, 4 negative of 6 | 0.7188 | 1.00 | no |
| D1: the solvers handed on at full size by `rec` against those by the starting improver, panel | -0.0027 | 0.6144 (1.0000; n 616) | 3 positive, 3 negative of 6 | 0.8125 | 1.00 | no |
| D1b: the same against those handed on by separable CMA-ES, panel | +0.0265 | < 0.0001 (0.0006; n 616) | 5 positive, 1 negative of 6 | 0.0625 | 0.99 | no |
| D_tern: the solvers handed on by `tern` against those by the starting improver, panel | +0.0062 | 0.2345 (1.0000; n 616) | 4 positive, 2 negative of 6 | 0.4375 | 0.98 | no |

Not tests of the plan (for orientation):

| Reading | advantage | items: p (Holm in its family; n) | loops with the sign | loops: exact p | CPU, first / second | holds |
| --- | --- | --- | --- | --- | --- | --- |
| `rec` after generation 2 against the starting improver | +0.0540 | < 0.0001 (n 400) | 4 positive, 0 negative of 6 | 0.1250 |  | not a test of the plan |
| `fix_init` after generation 6 against the starting improver | +0.1244 | < 0.0001 (n 400) | 6 positive, 0 negative of 6 | 0.0312 |  | not a test of the plan |
| `hand:sepcma` after generation 6 against the starting improver | +0.1212 | < 0.0001 (n 400) | 6 positive, 0 negative of 6 | 0.0312 |  | not a test of the plan |
| the starting improver against separable CMA-ES, as improvers | +0.0127 | 0.2481 (n 400) | 1 positive, 0 negative of 1 | 1.0000 |  | not a test of the plan |
| the starting improver against separable CMA-ES, as searchers for the next improver | +0.0089 | 0.3689 (n 18) | 1 positive, 0 negative of 1 | 1.0000 |  | not a test of the plan |

### Loop by loop

| Loop seed | A1 | B1 | A1b | A3 | A4 | A_late | A_tern | A_fix | A_hnd | B1b | C1 | D1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | +0.1129 | +0.0069 | +0.1153 | -0.0039 | +0.0164 | +0.0315 | +0.1221 | +0.1115 | +0.0905 | +0.0181 | -0.0059 | -0.0300 |
| 2 | +0.1221 | +0.0206 | +0.1324 | -0.0212 | +0.0186 | +0.1221 | +0.1351 | +0.1396 | +0.1167 | +0.0325 | +0.0038 | +0.0228 |
| 3 | +0.1164 | +0.0261 | +0.1243 | -0.0255 | -0.0211 | +0.0600 | +0.1052 | +0.1269 | +0.1355 | +0.0355 | -0.0006 | +0.0090 |
| 4 | +0.1245 | +0.0149 | +0.1288 | -0.0244 | -0.0241 | +0.0368 | +0.1143 | +0.1305 | +0.1380 | +0.0242 | +0.0021 | +0.0120 |
| 5 | +0.1207 | +0.0219 | +0.1310 | +0.0220 | +0.0242 | +0.0538 | +0.1583 | +0.1162 | +0.1092 | +0.0303 | +0.0030 | -0.0219 |
| 6 | +0.1011 | +0.0061 | +0.1101 | -0.0362 | -0.0491 | +0.1011 | +0.1085 | +0.1218 | +0.1371 | +0.0157 | -0.0010 | -0.0079 |

### The recursive arm's improver against the starting improver, by generation (level-1 swap)

| Loop seed | after generation 0 | after generation 2 | after generation 4 | after generation 6 |
| --- | --- | --- | --- | --- |
| 1 | +0.0000 | +0.0832 | +0.1129 | +0.1129 |
| 2 | +0.0000 | -0.0000 | +0.0765 | +0.1221 |
| 3 | +0.0000 | +0.0683 | +0.1164 | +0.1164 |
| 4 | +0.0000 | +0.0906 | +0.1245 | +0.1245 |
| 5 | +0.0000 | +0.0821 | +0.1030 | +0.1207 |
| 6 | +0.0000 | -0.0000 | +0.1011 | +0.1011 |
| mean | +0.0000 | +0.0540 | +0.1057 | +0.1163 |

### The loops

| Arm | candidates adopted, loop by loop (generations) | adopted in all | monitor at the start and after generation 6: train | development | CPU-seconds a loop |
| --- | --- | --- | --- | --- | --- |
| `rec` | 1,2,4; 3,5; 2,3; 1,4; 1,2,4,5; 3 | 14 of 36 | -0.009 to -0.112 | -0.038 to -0.146 | 506 |
| `tern` | 1; 1,2; 1; 2,4; 1,3,6; 1 | 10 of 36 | -0.009 to -0.127 | -0.038 to -0.182 | 516 |
| `fix_init` | 1,2; 3,5,6; 2,3,4,5; 1,2; 1,2; 3,4 | 15 of 36 | -0.009 to -0.108 | -0.038 to -0.167 | 492 |
| `hand:sepcma` | 1,2; 1,2,4,5; 1,2,4; 1,2,6; 1,6; 3,4,6 | 17 of 36 | -0.009 to -0.135 | -0.038 to -0.183 | 488 |

Loops that adopted a candidate in generations 4 to 6: `rec` 4 of 6, `tern` 2 of 6, `fix_init` 3 of 6, `hand:sepcma` 5 of 6.

The monitor is the improver's products against those of separable CMA-ES on 60 train-family and 40 development-family episodes (negative: a better improver than separable CMA-ES); no decision reads it. Mean over the six loops, generation by generation:

| Arm | tier | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `rec` | train | -0.009 | -0.038 | -0.052 | -0.087 | -0.096 | -0.112 | -0.112 |
| `rec` | dev | -0.038 | -0.076 | -0.097 | -0.143 | -0.139 | -0.146 | -0.146 |
| `tern` | train | -0.009 | -0.086 | -0.113 | -0.107 | -0.113 | -0.113 | -0.127 |
| `tern` | dev | -0.038 | -0.128 | -0.176 | -0.168 | -0.172 | -0.172 | -0.182 |
| `fix_init` | train | -0.009 | -0.038 | -0.069 | -0.101 | -0.105 | -0.115 | -0.108 |
| `fix_init` | dev | -0.038 | -0.076 | -0.108 | -0.150 | -0.147 | -0.154 | -0.167 |
| `hand:sepcma` | train | -0.009 | -0.072 | -0.089 | -0.103 | -0.122 | -0.118 | -0.135 |
| `hand:sepcma` | dev | -0.038 | -0.093 | -0.116 | -0.125 | -0.147 | -0.154 | -0.183 |

The candidate at the gate, generation by generation: the mean over the six loops of its difference from the incumbent on the gate's 250 fresh episodes (negative: better), and how many of the six loops adopted it:

| Arm | generation 1 | generation 2 | generation 3 | generation 4 | generation 5 | generation 6 |
| --- | --- | --- | --- | --- | --- | --- |
| `rec` | -0.043 (3) | -0.037 (3) | -0.052 (3) | -0.025 (3) | -0.025 (2) | -0.007 (0) |
| `tern` | -0.073 (5) | +0.016 (2) | -0.007 (1) | +0.015 (1) | +0.013 (0) | -0.011 (1) |
| `fix_init` | -0.043 (3) | -0.049 (4) | -0.035 (3) | -0.017 (2) | -0.028 (2) | -0.013 (1) |
| `hand:sepcma` | -0.064 (5) | -0.028 (4) | -0.018 (1) | -0.021 (3) | -0.006 (1) | -0.028 (3) |

Connections switched on in the ternary arm's improver after generation 6, loop by loop (of 152; the start has 2): 29, 42, 27, 44, 78, 29.

### Level 2: what a search hands on, against the artifact it started from

| Searcher | mean advantage of its product over the artifact |
| --- | --- |
| the starting improver | +0.1282 |
| `rec` after generation 6 (mean of six) | +0.1333 |
| separable CMA-ES | +0.1142 |

| Artifact | `rec` against the starting improver | `rec` against separable CMA-ES |
| --- | --- | --- |
| designed | +0.0084 | +0.0050 |
| noisy | -0.0065 | +0.0324 |
| rsi7 | +0.0464 | +0.0407 |

### Full size (RSI-7's improver test), by artifact

| Reading | blank | designed | mean utility of the first | of the second |
| --- | --- | --- | --- | --- |
| C1 | +0.0009 | -0.0004 | -0.8143 | -0.8141 |
| C1b | +0.0006 | +0.0086 | -0.8143 | -0.8097 |
| C_tern | +0.0011 | -0.0019 | -0.8136 | -0.8141 |

A utility is the handed-on rule against the artifact on the test's 2,800 validation problems (negative: better than the artifact).

### The panel of new instances, by kind

| Reading | analytic | combinatorial | control | learning | model_fit |
| --- | --- | --- | --- | --- | --- |
| D1 | +0.0004 | -0.0131 | +0.0023 | -0.0027 | -0.0002 |
| D1b | +0.1075 | -0.0059 | +0.0266 | +0.0048 | -0.0005 |
| D_tern | +0.0500 | -0.0130 | -0.0004 | -0.0041 | -0.0014 |

### Compute

| Test | CPU-seconds, one improver | range over improvers |
| --- | --- | --- |
| level-1 swap, 400 episodes | 58.3 | 50.9 to 70.7 |
| level-2 swap, one search | 34.3 | 33.3 to 35.3 |
| full size, one meta-step | 25.4 | 24.7 to 26.0 |
| panel, one rule | 27.0 | 26.1 to 27.9 |

Loop CPU of the recursive arm relative to each arm: `tern` 0.98, `fix_init` 1.03, `hand:sepcma` 1.04.

### Supplement: CPU measured with the improvers interleaved

The plan of this supplement is [`../../PLAN_CPU.md`](../../PLAN_CPU.md), committed after the reading
and before the supplement ran. The level-1 swap measured CPU one improver after another while the
machine's speed drifted (the range of 50.9 to 70.7 CPU-seconds in the table above follows the order
of running), which is not the interleaved measurement rule 3 asks for. On those figures the reading
labelled A_late (0.86) and A4 (0.81) "matched in units only", and by the plan's rule a reading so
labelled does not hold. **That stands: the registered reading is not changed.** Measured
interleaved, episode by episode, on the first 100 of the 400 episodes (`cpu_interleaved.json`):

| Comparison | CPU, first / second, as the reading took it | measured interleaved |
| --- | --- | --- |
| A1 | 1.04 | 0.996 |
| A1b | 0.92 | 1.018 |
| A3 | 0.94 | 1.003 |
| A4 | 0.81 | 1.003 |
| A_late | 0.86 | 1.009 |
| A_tern | 1.05 | 0.985 |
| A_tern_rec | 1.01 | 0.990 |

Every improver took between 13.8 and 14.1 CPU-seconds for the 100 episodes: they cost the same, as
rules of the same 171 numbers on the same episodes should. All 114,000 scores of the supplement's
run equal the registered scores number for number, so the registered scores repeat exactly on the
machine that made them. The label of A_late therefore came from the order of measurement and not
from the improvers; on its tests A_late holds (advantage +0.0676, six loops of six). It is not
one of the two readings that decide the claim.

### A check of the full-size test against RSI-7's records

The full-size test is RSI-7's `improver_test` with RSI-7's artifacts and seeds. Its eight rows for
the starting improver and for separable CMA-ES (two artifacts, two seeds each) equal the rows
RSI-7 recorded for the same improvers in `rsi7/results/registered/improver_designed.json` to the
last digit. On that test RSI-7's own rules after eight generations stood at -0.0082 against the
starting improver; RSI-8's stand at +0.0002.
