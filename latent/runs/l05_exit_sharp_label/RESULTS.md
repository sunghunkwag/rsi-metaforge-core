# L05 results: the learned exit, fix 2: Stage II's label of the next step made sharper (Track B, run 5)

Run on 2026-12-13 from 12:24:39 to 12:39:32 UTC (nine jobs on one worker process, one CPU thread; Track A's run used the
other core), the compute condition and the replay to 12:48:11 UTC (`raw/timeline.txt`), after the pre-registration of
commit `7c566ce` (`PROTOCOL.md`, `FROZEN.sha256`, which verified before the run). Raw outputs in `raw/`; the numbers
below are `raw/reading.json`, written by `read.py`.

## Verdict

**Not passed**: the gate holds on seed 8 and fails on seeds 6 and 7 (attempt 3 of at most 4 of the learned exit). The
fix did what it was aimed at: **the exit's mean is below 3 on every seed** (2.786, 2.907 and 2.527 steps, against L04's
3.159, 3.181 and 2.928), so `K_B = 3` everywhere; it now leaves after the first step on 112, 321 and 416 problems (L04:
22, 165, 146), and the problems the backbone answers after one step leave after 2.52, 2.34 and 2.11 steps (L04: 2.88,
2.60, 2.43). But the sharper label also ends the deepest problems earlier, and the horizon fell from 36, 31 and 34 to 29,
30 and 27. Against the backbone trained to the same CPU and run for three steps, the exit is behind on seed 6 (horizon
29 against 32) and level on seed 7 (30 against 29 in horizon, 2,596 against 2,625 right on the deeper problems); on
seed 8 it is ahead (27 against 26; 310 against 184 discordant problems, Holm p 7.8e-8). By instruction 34 the exit stays
behind its off flag, and the next run of the technique diagnoses these records and makes fix 3, **the last** (attempt 4
of at most 4).

## The gate (seeds 6, 7, 8; L03's panel of 3,400 problems, SHA-256 `44314b80...e007`)

| seed | BX mean steps | oracle | K_B | B compared (CPU-matched) | horizon BX | horizon B@3 | depths 7-36: BX right | B@3 right | BX only | B only | McNemar p | Holm p | passes |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 2.786 | 2.012 | 3 | trained x1.1 (54.8 CPU-s, 0.998 of BX's) | 29 | **32** | 2,744 | 2,772 | 161 | 189 | 0.15 | 0.45 | no |
| 7 | 2.907 | 2.240 | 3 | trained x1.2 (58.1 CPU-s, 0.947 of BX's) | **30** | 29 | 2,596 | 2,625 | 231 | 260 | 0.21 | 0.45 | no |
| 8 | 2.527 | 2.005 | 3 | trained x1.1 (51.7 CPU-s, 0.936 of BX's) | **27** | 26 | **2,621** | 2,495 | 310 | 184 | 1.6e-8 | 7.8e-8 | **yes** |

The family (section 14.2) holds the technique's nine comparisons: L03's three, L04's three and these three. Holm's
procedure rejects L03's three and L04's seed 7 (all in the backbone's favour), L04's seed 8 and L05's seed 8 (in the
exit's favour); not L04's seed 6 or L05's seeds 6 and 7.

**Compute.** Training: the backbone 3.0045e12 counted operations and 46.4 to 53.1 CPU-seconds; the gate's phase 8.3 to
8.8 CPU-seconds (L04's phase, the same passes and updates), so BX's training CPU was 1.15 to 1.19 times the backbone's and
the compute condition was due on every seed. The first runs inside the band were the backbone trained at 1.1 times the
budget (seeds 6 and 8) and at 1.2 times (seed 7; 1.1 times gave 0.798 of BX's CPU). These matched backbones are the same
runs as L04's at the same scales (identical answers: the code and seeds are L04's). Inference, mean counted operations
per panel problem: BX 345, 360 and 313 million against 372 million for B@3 on every seed; CPU of the deployed exit 15.9,
15.5 and 13.9 s against an estimated 17.1, 17.9 and 19.1 s for B@3.

**Checks.** BX's backbone equals L03's B on every seed (SHA-256 of the weights; the gate's phase left it unchanged); the
deployed exit gives the same answers and steps as the exit read from the full record on every seed. **Replay**: BX, seed
6, trained and evaluated again: backbone `15fe0ddb...72dce0`, gate `fad23ff1...ae909` and predictions `b8b3d3ce...02f61e`
both times (`raw/replay.json`): byte-identical.

## What the exit did

| seed | exits at step 1 / 2 / 3 / 4 / 5 / later (of 3,400) | Spearman | mean exit step at depth 3 / 6 / 9 / 12 / 18 / 24 / 30 / 36 | `lambda` mean at steps 1 / 2 / 3 / 4 |
| --- | --- | ---: | --- | --- |
| 6 | 112 / 1,494 / 1,151 / 596 / 14 / 5 | 0.81 | 5.27 / 1.87 / 1.90 / 1.99 / 2.27 / 2.97 / 3.40 / 3.95 | 0.05 / 0.44 / 0.66 / 0.75 |
| 7 | 321 / 1,036 / 914 / 964 / 158 / 7 | 0.91 | 2.63 / 1.34 / 1.96 / 2.00 / 2.84 / 3.36 / 3.93 / 4.47 | 0.10 / 0.38 / 0.61 / 0.78 |
| 8 | 416 / 1,307 / 1,200 / 435 / 37 / 3 | 0.76 | 2.19 / 1.46 / 1.66 / 1.96 / 2.47 / 3.06 / 3.24 / 3.30 | 0.14 / 0.48 / 0.63 / 0.71 |

On its own problems the gate now separates the first decision clearly (mean `lambda_1` 0.08 to 0.13 for the 308 to 523
problems labelled to continue, 0.60 to 0.62 for the rest; L04: about 0.25 to 0.34 for all) and puts the later steps at
0.79 to 0.81 (L04: 0.52). On the panel the deepest problems get 3.3 to 4.5 steps where L04's exit gave them 4.0 to 5.0,
and on seed 6 depth-3 problems on the panel's large graphs still run 5.3 steps (L04's cause 2, the token-mean input).

**The backbone's own variance at three steps.** The CPU-matched control is the backbone trained a little longer, and its
three-step horizon moves by several levels with the training budget: on seed 6 it is 32 at 1.1 times the budget and 26 at
1.2 times; on seed 7, 25 and 29; the backbone at L04's budget reaches 28, 23 and 26. The exit's horizons (29, 30, 27) lie
inside that spread. Which scale landed in the CPU band decided seeds 6 and 7: against the other scale the exit would have
been ahead on both, in horizon and in right answers on the deeper problems (seed 6: 29 against 26, 2,744 against 2,566;
seed 7: 30 against 25, 2,596 against 2,509; no test was computed for these, which the protocol does not score).

**The exit against the backbone's curve** (reported; q is fixed at 0.5 for the gate). At q = 0.6 the exit uses 2.90, 3.03
and 2.74 steps and reaches 36, 30 and 32; at q = 0.4, 2.68, 2.78 and 2.33 steps and 29, 23 and 25. The training-free
rule (stop when the answer repeats) uses 2.41 to 2.42 steps and reaches 20, 17 and 21.

## Controls and ProsQA's split (reported; decide nothing)

F stays at chance on the panel (accuracy 0.49 to 0.51, horizon 2), as does the untrained backbone; the shallow cues credit
0.5 by construction (the personalized PageRank cue 0.28). On ProsQA's published test split (500 problems, depths 3 to 6)
the backbone is right on 0.986, 1.000 and 0.984 after one step and 0.736 to 0.770 after four; the exit keeps 0.926 on
seed 7 (3.4 steps) but 0.776 and 0.758 on seeds 6 and 8 (9.9 and 3.3 steps): on ProsQA's own graphs it still does not
stop early.

## What the records say about why it failed

1. **The sharper label moved the first decision as intended**, and the mean fell below 3 on every seed.
2. **It also shortened the deepest problems.** The gate's training problems (depths 3 to 12) almost never improve after
   their second step (5, 1 and 10 of 1,024 labelled to continue at step 2), so the decisions after step 2 are trained
   only towards exiting, now with targets near 0.82; on the panel's deepest problems the exit stops 0.5 to 0.7 steps
   earlier than L04's, and accuracy first falls below 0.75 at depths 30, 31 and 28.
3. **The comparison sits inside the backbone's own variance at three steps.** The CPU-matched control's horizon at three
   steps spans 25 to 32 across the budgets tried in L04 and L05, wider than the exit's margins.

The next run of this technique (fix 3, attempt 4 of at most 4, the last) diagnoses these records and fixes one cause,
with this gate, this metric and this panel. The records point at the gate's lack of training states that still improve
after their second step (2), and, as before, at its token-mean input on large graphs.

## What this shows and what it does not

* It shows that sharpening Stage II's label from k = 50 to k = 300 makes the exit leave after the first step on solved
  problems and brings its mean below three steps on every seed, at matched inference compute (about 0.85 to 0.97 of the
  three-step backbone's operations), and that on seed 8 it beats the CPU-matched backbone at three steps.
* It does not pass the gate: on seeds 6 and 7 the exit is behind or level with the CPU-matched backbone, whose own
  three-step horizon varies by as much as the difference. Nothing here is replicated, and k was chosen on two throwaway
  seeds.
* It shows nothing about routing by content (the graph mixer is given which facts are joined), language models, or Model
  7, whose architecture Anthropic has not disclosed.
