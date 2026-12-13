# L04 results: the learned exit, fix 1: its gate trained on problems that need a second step (Track B, run 4)

Run on 2026-12-13 from 00:08:42 to 00:17:53 UTC (nine jobs on two worker processes, one CPU thread each), the compute
condition and the replay to 00:24:46 UTC, reading at 00:25:38 UTC (`raw/timeline.txt`), after the pre-registration of
commit `2ec09c8` (`PROTOCOL.md`, `FROZEN.sha256`, which verified before the run: `raw/frozen_check.txt`). Raw outputs in
`raw/`; the numbers below are `raw/reading.json`, written by `read.py`. This machine was slower than L03's (the
backbone's training took 56 to 60 CPU-seconds where L03's took 49 to 52).

## Verdict

**Not passed**: the gate holds on seed 8 and fails on seeds 6 and 7 (attempt 2 of at most 4 of the learned exit). The
fix did what it was aimed at: **the exit now depends on the problem** (Spearman correlation between depth and exit step
0.79, 0.91 and 0.85, where L03's was -0.14, 0.58 and 0.55; the mean exit step rises from about 2 at depths 7 to 12 to 4.0
to 5.0 at depth 36), and on seed 8 it beats the CPU-matched backbone at matched inference compute by a wide margin. But
it spends about one supervision step more than it needs (mean 3.16, 3.18 and 2.93 steps where an oracle exit needs 2.01,
2.24 and 2.00), and a mean just above 3 sets `K_B = 4` on seeds 6 and 7, where the backbone alone, trained on 1.2 times
the budget to match BX's training CPU, reaches the panel's ceiling (horizon 36). By instruction 34 the exit stays behind
its off flag, and the next run of the technique diagnoses these records and makes fix 2 (attempt 3 of at most 4).

## The gate (seeds 6, 7, 8; L03's panel of 3,400 problems, SHA-256 `44314b80...e007`)

| seed | BX mean steps | oracle | K_B | B compared (CPU-matched) | horizon BX | horizon B@K_B | depths 7-36: BX right | B@K_B right | BX only | B only | McNemar p | Holm p | passes |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 3.159 | 2.012 | 4 | trained x1.2 (66.3 CPU-s, 0.956 of BX's) | 36 | 36 | 2,885 | 2,878 | 83 | 76 | 0.63 | 0.63 | no |
| 7 | 3.181 | 2.240 | 4 | trained x1.2 (67.8 CPU-s, 0.956 of BX's) | 31 | 36 | 2,869 | 2,959 | 37 | 127 | 9.5e-13 | 2.8e-12 | no |
| 8 | 2.928 | 2.005 | 3 | trained x1.1 (60.5 CPU-s, 0.910 of BX's) | **34** | 26 | **2,866** | 2,495 | 434 | 63 | 3.5e-69 | 2.1e-68 | **yes** |

The family (section 14.2) holds L03's three comparisons and these three; Holm's procedure rejects all but seed 6's
(adjusted 0.63); seed 7's comparison is rejected in the backbone's favour.

**Compute.** Training: the backbone 3.0045e12 counted operations (490 optimizer steps, 7,872 problems) and 56 to 60
CPU-seconds; the gate's phase 4.23e11 operations (its passes over 1,024 problems; its 3,000 updates add 3.0e8) and 9.7 to 10.7
CPU-seconds, so BX's training CPU was 1.15 to 1.19 times the backbone's on every seed and the compute condition was due
on all three: the backbone was trained again at 1.1 times the budget (seeds 6 and 7: 0.87 and 0.86 of BX's CPU, outside
the band; seed 8: 0.91, inside) and at 1.2 times (seeds 6 and 7: 0.956, inside). Inference, mean counted operations per
panel problem: BX 392, 394 and 363 million against 496, 496 and 372 million for B@K_B; CPU of the deployed exit 21.6, 22.0
and 17.5 s against an estimated 28.0, 28.5 and 17.6 s for B@K_B.

**Checks.** BX's backbone equals L03's B on every seed (SHA-256 of the weights), and the gate's phase left it unchanged
(checked in the run); the deployed exit gives the same answers and steps as the exit read from the full record on every
seed. **Replay**: BX, seed 6, trained and evaluated again: backbone `15fe0ddb...72dce0`, gate `1d74cd19...71b7` and
predictions `b8b3d3ce...02f61e` both times (`raw/replay.json`): byte-identical. The per-step predictions are L03's on
the same seed (the same backbone).

## What the exit did

| seed | exits at step 1 / 2 / 3 / 4 / 5 / later (of 3,400) | Spearman | mean exit step at depth 3 / 6 / 9 / 12 / 18 / 24 / 30 / 36 | `lambda` mean at steps 1 / 2 / 3 / 4 |
| --- | --- | ---: | --- | --- |
| 6 | 22 / 997 / 1,273 / 951 / 122 / 35 | 0.79 | 5.87 / 2.26 / 2.11 / 2.30 / 2.89 / 3.24 / 3.92 / 4.45 | 0.04 / 0.29 / 0.43 / 0.49 |
| 7 | 165 / 984 / 887 / 876 / 478 / 10 | 0.91 | 3.11 / 1.66 / 2.05 / 2.08 / 2.97 / 3.75 / 4.16 / 4.96 | 0.08 / 0.27 / 0.43 / 0.56 |
| 8 | 146 / 1,201 / 1,006 / 853 / 189 / 5 | 0.85 | 2.38 / 1.76 / 1.93 / 2.03 / 2.69 / 3.50 / 3.91 / 4.03 | 0.11 / 0.34 / 0.44 / 0.50 |

L03's exit on the same backbones used 1.02, 1.74 and 1.70 steps and reached horizons 10, 11 and 11. Now deeper problems
run longer: from depth 12 to depth 36 the mean exit step grows by 2.2, 2.9 and 2.0 steps (one step for every 8 to 12
levels; the backbone carries the answer 7 to 9 levels a step). Two things put the mean about one step above the oracle's: **the exit almost never leaves after the first
step** (22 to 165 of 3,400 problems; the gate's `lambda` after step 1 is 0.04 to 0.11 on the panel and ended its phase at
0.25 to 0.34 on its own problems), although the backbone answers most problems of depths up to 9 in one step; and
**the shallowest problems on the panel's large graphs run longest** on seeds 6 and 7 (depth 3: 5.9 and 3.1 steps): the
gate reads the answer state averaged over all tokens, and a depth-3 problem on a 78-node graph has almost every token
unreached.

**The exit against the backbone's own curve** (reported; q is fixed at 0.5 for the gate). Unlike L03's, the exit now
lies above the fixed-step curve at several thresholds: at q = 0.4 it uses 2.92, 3.01 and 2.67 steps and reaches horizons
36, 30 and 32, where the backbone with three steps reaches 28, 23 and 26; at q = 0.6, 3.58, 3.41 and 3.28 steps reach 36
on every seed. The training-free rule (stop when the answer repeats) uses 2.41 to 2.42 steps and reaches 20, 17 and 21.

## The gate's phase

On its 1,024 problems (depths 3 to 12, graphs of 30 to 66 nodes) the mean loss after one, two, three and four supervision
steps was 0.42 / 0.0009 / 0.0002 / 0.0002 (seed 6), 0.56 / 0.005 / 0.005 / 0.006 (seed 7) and 0.46 / 0.007 / 0.003 /
0.005 (seed 8); 43%, 51% and 30% of the problems improve at their second step (the label to continue after step 1), and
almost none after. After 3,000 updates `lambda`'s spread across those problems was 0.19 to 0.22 at step 1 (L03: about
0.01).

## Controls and ProsQA's split (reported; decide nothing)

The non-recurrent model F stays at chance on the panel (accuracy 0.49 to 0.51, horizon 2), as does the untrained backbone
(0.49 to 0.52); the shallow cues credit 0.5 by construction (the personalized PageRank cue 0.28). On ProsQA's published
test split (500 problems, depths 3 to 6) the backbone is right on 0.986, 1.000 and 0.984 after one step and falls to
0.74 to 0.77 after four, as in L01 to L03. The exit there keeps 0.936 on seed 7 (3.7 steps) but only 0.774 and 0.742 on
seeds 6 and 8 (10.1 and 3.9 steps): on ProsQA's own graphs the gate trained on this line's generator does not stop early.

## What the records say about why it failed

1. **The exit does not leave after the first step.** Of the decisions the gate learned, continuing after step 1 is the
   only one its problems label for about half of them (30 to 51% improve at step 2), and its `lambda` after step 1
   stayed low (0.25 to 0.34 on its own problems at the end of the phase; Stage I's entropy term pulls an undecided step's
   mass towards the uniform 0.25, and Q-exit at q = 0.5 lets a problem leave after step 1 only if `lambda_1` reaches 0.5).
   On the panel nearly every problem therefore takes at least two steps, which alone puts about 0.9 steps above the
   oracle's mean.
2. **Its input reads size as depth on the largest graphs.** The gate reads the answer state averaged over tokens; on
   seed 6 depth-3 problems on 78-node graphs run 5.9 steps.
3. **The matched comparison sits on a cliff at three steps.** With a mean just above 3, `K_B` is 4, where the CPU-matched
   backbone reaches the ceiling on seeds 6 and 7; on seed 8 (mean 2.93) the comparison is with three steps and the exit
   is far ahead.

The next run of this technique (fix 2, attempt 3 of at most 4) diagnoses these records and fixes one cause, with this
gate, this metric and this panel; the two candidates the records point at are the first step's decision (1) and the
gate's input (2).

## What this shows and what it does not

* It shows that Ouro's exit on this backbone becomes strongly problem-dependent when its gate is trained, with the
  backbone frozen, on problems of varied depth and size some of which need a second supervision step, and labelled by
  the next step's improvement: it allocates more steps to deeper problems up to six times deeper and on graphs larger
  than any it or the backbone was trained on, and on one of three seeds it beats the backbone run for a fixed number of
  steps at matched inference compute and matched training CPU (horizon 34 against 26; 434 against 63 discordant
  problems).
* It does not pass the gate: on two seeds the exit's extra step costs the comparison, and against the CPU-matched
  backbone it is level (seed 6) or behind (seed 7). Nothing here is replicated, and a pass would have rested on a gate
  trained on deeper problems (to depth 12) than the backbone (to depth 6).
* It does not show anything about routing by content (the graph mixer is given which facts are joined), language models,
  or Model 7, whose architecture Anthropic has not disclosed.
