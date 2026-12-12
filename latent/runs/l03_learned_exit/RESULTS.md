# L03 results: a learned exit on the backbone (Ouro), on problems to depth 36 (Track B, run 3)

Run on 2026-12-12 from 12:12:39 to 12:23:51 UTC (two worker processes, one CPU thread each; 670 and 639 s), replay to
12:26:41 UTC, reading at 12:27:11 UTC, after the pre-registration of commit `be7b388` (`PROTOCOL.md`, `FROZEN.sha256`,
which still verifies). The compute condition then called for a CPU-matched control on seed 8, run with `matched.py`
(added after the run, as the protocol fixes; see below). Raw outputs in `raw/`; the numbers below are
`raw/reading.json`, written by `read.py`, and `raw/matched_s8.json`.

## Verdict

**Not passed** on any seed. With Ouro's learned exit (Q-exit at q = 0.5, at most 16 supervision steps) the backbone
stops after 1.02, 1.74 and 1.70 supervision steps on average (seeds 6, 7, 8) and reaches horizons 10, 11 and 11; the
same backbone (bit-identical weights) run for two supervision steps on every problem, which spends at most twice the
exit's realized mean inference operations, reaches 19, 16 and 19, and is right on 442, 149 and 191 more of the 3,000
problems deeper than any trained (Holm-adjusted p below 1e-30 on every seed, in the backbone's favour). The exit hardly
depends on the problem: it never runs more than two supervision steps at q = 0.5, where problems of depth 36 need four
or five. By instruction 34 the technique stays in the code behind its off flag (`gate=None`), and the next run of this
technique diagnoses the failure from these records and makes one fix (attempt 2 of at most 4).

## The gate (seeds 6, 7, 8; budget 3.0e12 operations; panel of 3,400 problems, SHA-256 `44314b80...e007`)

| seed | BX mean steps | K_B | horizon BX | horizon B@K_B | depths 7-36: BX right | B@K_B right | BX only | B only | McNemar p | Holm p | passes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 1.019 | 2 | 10 | 19 | 1,683 | 2,125 | 309 | 751 | 4.9e-43 | 9.8e-43 | no |
| 7 | 1.736 | 2 | 11 | 16 | 1,855 | 2,004 | 18 | 167 | 2.0e-31 | 2.0e-31 | no |
| 8 | 1.698 | 2 | 11 | 19 | 1,970 | 2,161 | 12 | 203 | 6.0e-46 | 1.8e-45 | no |

**Checks.** On every seed BX's backbone weights equal B's (SHA-256), BX's answers after every step equal B's, and BX's
deployed run (each problem leaving the batch at its exit step) gives the same answers and steps as the exit read from the
full record. **Replay**: BX, seed 6, trained and evaluated again: weights `15fe0ddb...72dce0`, gate `638d63b1...f2be75`
and predictions `b8b3d3ce...02f61e` both times (`raw/replay.json`): byte-identical.

**Compute.** Training: B and BX spent 3.0045e12 counted operations each on the backbone (490 optimizer steps, 7,872
problems); BX's gate added 2.5e8 (8e-5 of them). Training CPU, B / BX: 52.4 / 50.1 s (seed 6), 50.9 / 45.5 s (seed 7),
49.3 / 54.8 s (seed 8). On seed 8 BX's CPU exceeded B's by 11.2%, so the protocol's CPU-matched control was run
(`matched.py`, `raw/matched_s8.json`): B trained on seed 8 with 1.1 times the budget took 50.4 CPU-s (0.92 of BX's, inside the band) and was scored; against it BX's horizon is 11 against 18 and BX is right on 1,970 against 2,108 of the deeper problems (375 / 513, p 4.1e-6), so seed 8 does not pass on the matched control either. Inference, mean counted operations per panel problem: BX
126, 215 and 211 million (seeds 6, 7, 8) against 248 million for B@2; CPU of the deployed exit 5.8, 10.9 and 9.3 s
against 13.8, 11.1 and 11.1 s for B@2 (twice B's measured one-step pass).

## What the exit did

| seed | exits at step 1 / 2 (of 3,400) | Spearman, depth against exit step | mean exit step at depth 6 / 12 / 24 / 36 | `lambda` mean at steps 1 / 2 / 4 | its spread across problems at step 1 |
| --- | --- | ---: | --- | --- | ---: |
| 6 | 3,336 / 64 | -0.14 | 1.01 / 1.00 / 1.01 / 1.00 | 0.520 / 0.526 / 0.528 | 0.008 |
| 7 | 898 / 2,502 | 0.58 | 1.15 / 1.50 / 1.95 / 2.00 | 0.492 / 0.514 / 0.530 | 0.015 |
| 8 | 1,026 / 2,374 | 0.55 | 1.18 / 1.32 / 1.96 / 2.00 | 0.489 / 0.516 / 0.530 | 0.023 |

The gate's `lambda` sits near 0.5 at every step and on every problem, so the cumulative exit probability passes 0.5
after one or two steps whatever the problem. On seeds 7 and 8 it is ordered the right way (deeper problems exit later),
but the order lives in a spread of 0.01 to 0.02 around 0.5 and can move the exit only between steps 1 and 2.

**The exit against the backbone's own curve.** Every threshold puts BX on the backbone's fixed-step curve, never above
it: at q = 0.1 to 0.4 BX is B@1, at 0.6 and 0.7 B@2, at 0.8 B@3, at 0.9 B@4 (horizons 36, 30, 33 at 3.97 to 3.99 mean
steps), and at 0.95 it uses 4.5 to 4.9 steps for the horizon B reaches with 4 or 5. A training-free rule (stop at the
first step whose answer equals the previous step's) uses 2.41 to 2.42 steps and reaches horizons 20, 17 and 21, below
B@3 (28, 23, 26).

## The backbone on harder problems (reported; decides nothing)

Trained on depths 3 to 6 of 30-node graphs, the backbone answers problems up to six times deeper on graphs 2.6 times
larger when it is given more supervision steps, and does not lose them when it is given many more:

| supervision steps (applications) | 1 (8) | 2 (16) | 3 (24) | 4 (32) | 5 (40) | 6 to 16 (48 to 128) |
| --- | --- | --- | --- | --- | --- | --- |
| horizon, seeds 6 / 7 / 8 | 10 / 9 / 10 | 19 / 16 / 19 | 28 / 23 / 26 | 36 / 30 / 33 | 36 / 36 / 36 | 36 / 36 / 36 |
| right at depths 7-36 (of 3,000), seed 6 / 7 / 8 | 1,676 / 1,612 / 1,657 | 2,125 / 2,004 / 2,161 | 2,547 / 2,342 / 2,545 | 2,891 / 2,661 / 2,858 | 2,982 / 2,986 / 3,000 | 3,000 / 3,000 / 3,000 |

Each supervision step carries the answer seven to nine levels further; from six steps on the backbone is right on 3,397
to 3,400 of the 3,400 problems at every step up to 16 (no fall on this panel). The non-recurrent model F stays at chance
(accuracy 0.49 to 0.51, horizon 2), as does the untrained backbone (0.49 to 0.52); the shallow cues credit exactly 0.5
on the panel, by construction (the personalized PageRank cue 0.28).

## ProsQA's published test split (500 problems, depths 3 to 6; secondary)

| seed | B@1 | B@2 | B@4 | B@8 | B@16 | BX (mean steps) | F | BX against B@4 | BX against B@1 |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- | --- |
| 6 | 0.986 | 0.886 | 0.770 | 0.756 | 0.744 | 0.960 (1.24) | 0.394 | +95 (101 / 6), p 2e-23 | -13 (0 / 13), p 2e-4 |
| 7 | 1.000 | 0.788 | 0.740 | 0.738 | 0.736 | 0.940 (1.36) | 0.378 | +100 (102 / 2), p 5e-28 | -30 (0 / 30), p 2e-9 |
| 8 | 0.984 | 0.766 | 0.736 | 0.708 | 0.696 | 0.960 (1.20) | 0.406 | +112 (117 / 5), p 8e-29 | -12 (1 / 13), p 0.002 |

On ProsQA's own graphs the backbone falls after its first supervision step, as in L01 and L02. The exit, which stops
after one step on most of these problems, keeps most of the first step's accuracy (0.94 to 0.96 against 0.74 to 0.77
after four steps), but a single fixed step is better still.

## What the records say about why it failed

1. **The exit's training signal does not distinguish problems.** The gate learns from the per-problem losses of the
   four supervision steps of each training batch. On depths 3 to 6 the backbone is right after its first step once it
   is trained, so the losses barely change between steps: Stage I's expected loss is almost the same wherever the mass
   goes (its entropy term then pulls `lambda` to the middle), and Stage II's labels sit near `sigmoid(-0.25) = 0.44` for
   almost every problem (its logged loss at the end of training, 0.516, is what labels of 0.44 against a predicted
   continuation near 0.47 give over three steps divided by four). The gate ends near 0.5 everywhere (`gate_log` in the
   raw records: mean exit distribution about 0.53 / 0.25 / 0.11 / 0.10, spread of `lambda` about 0.01).
2. **What would separate problems is not in the training data.** No training problem needs more than one supervision
   step, so the gate never sees a state that still needs more; the ordering it shows on seeds 7 and 8 is a small
   extrapolation, not something it was taught.
3. **The rule cannot reach the steps deep problems need.** With `lambda` near 0.5, Q-exit at q = 0.5 stops by step 2 at
   the latest; the depth-36 problems need four or five.

The leading candidate for the fix (the next run of this technique, attempt 2 of at most 4, with this gate, this metric
and this panel family): give the exit a per-problem signal it can learn from, for example labels of whether the current
answer is already right (TRM's own halting target; `LITERATURE.md`, arXiv 2612.09641) or training problems some of which
need more than one supervision step. The next run's protocol fixes one such change before its run.

## What this shows and what it does not

* It shows that Ouro's learned exit, put on this backbone with Ouro's objectives and constants, does not allocate
  supervision steps by problem on this task: at matched inference compute it is far below the backbone run for a fixed
  number of steps, on all three seeds, and no threshold puts it above the backbone's fixed-step curve.
* It shows (reported, not gated) that the backbone itself, trained on depths 3 to 6 of 30-node graphs, answers problems
  to depth 36 on 78-node graphs with four or five supervision steps, carries the answer seven to nine levels per step,
  and keeps it through sixteen steps on this panel. This is the backbone's result, not the technique's; it is read on one
  panel and three seeds, and it is not yet replicated.
* On ProsQA's split the exit avoids most of the fall after the first supervision step, but a fixed single step does
  better; this decides nothing.
* It does not show anything about routing by content (the graph mixer is given which facts are joined), language
  models, or Model 7, whose architecture Anthropic has not disclosed.

## Development before the protocol, and pilot 2

Pilot 1 is described in `PROTOCOL.md`. Pilot 2 (throwaway seed 91, a throwaway 78-node panel with seed 424251, depths
3 to 36, 10 a depth; the technique as fixed in the protocol) ran after the protocol was committed and before the
decisive run, to check the code and the panel's size. The backbone's horizon was 11, 20, 27 and 34 after one to four
supervision steps and 36 from five on; the exit at q = 0.5 used 1.69 steps on average (horizon 12) with `lambda` 0.49
to 0.54 and a spread of 0.01 to 0.02. Nothing in the protocol was changed after it.
