# L02: the backbone's gate replicated, at half, the same and double the training budget (pre-registration)

Track B, run 2 (2026-12-12, scheduled run). Written and committed, with `FROZEN.sha256`, before
the decisive run. The replication panel was fixed by its generator seed in L01's `PROTOCOL.md`
(2026-12-11); it was generated for the first time in this run, to pin its SHA-256 below, and no
model has been evaluated on it.

## Line and step

L01 (`runs/l01_trm_backbone/`) passed its pre-registered gate on seeds 0, 1 and 2. By instruction 34
(`rsi6/OWNER_DIRECTIVE.md`) a line whose run passed is confirmed first, on fresh seeds or a
disjoint panel fixed before the run, and the confirming run shows how the advantage changes when
the compute budget is halved and doubled. L02 is that run: nothing is added to the backbone and
nothing is changed in it. Only a run that confirms is followed by an extension or a technique.

## Hypothesis

At the training budget of L01 (3.0e12 counted operations), the TRM-style backbone reaches a deeper
horizon without explicit reasoning tokens than the same core applied once, on fresh seeds and a
held-out panel that no model has seen, including depths deeper than any trained.

## Task, data and code

Everything is L01's, unchanged and imported (`latent/data/`, `latent/model/`, `latent/train.py`,
and `build`, `DisjointStream`, `params_sha`, `sha256_json` from `runs/l01_trm_backbone/run.py`;
all of them are in `FROZEN.sha256` with the same hashes as in L01's). The generator draws
depth-controlled problems in ProsQA's format with the shallow cues tied by construction (30 nodes,
36 facts at every depth); training draws generator depths 3 to 6 from a stream seeded `100 + seed`,
skipping any problem whose question is in the panel; the model sees one token per fact and a graph
mixer that tells it which facts share a symbol.

* **Replication panel (decisive)**: `generate_set(depths 3..12, 300 per depth, seed 20261219)`, 3,000
  problems, SHA-256 of its JSON `d1330f1b3a8fc298ddbd50f313be62920a9ac3bf3820f37e0ff8aeba039eeb56`
  (checked by `run.py` before use). Depths 7 to 12 are deeper than any trained. It is disjoint
  from L01's panel in seed; any problem shared by chance would be counted by the stream.
* **ProsQA's published test split** (500 problems, depths 3 to 6, commit `27273cb` of
  facebookresearch/coconut, pinned in `latent/data/MANIFEST.json`): a secondary reading of transfer.
* **Seeds 3, 4 and 5** (fixed in L01's protocol): initial weights `torch.manual_seed(1000 + seed)`,
  stream `100 + seed`. No model of these seeds has been trained before.

## Arms and compute

Every arm has L01's configuration: width 64, MLP inner width 128, two blocks, the graph mixer,
AdamW (lr 1e-3, betas 0.9 / 0.95, weight decay 0.01, warm-up over the first 5% of the budget,
gradient clipping 1.0), batch 64, one CPU thread, deterministic algorithms.

| arm | what | parameters | inference applications per problem |
| --- | --- | ---: | --- |
| B | backbone: n = 3, T = 2, N_sup = 4 | 73,089 | 8 per supervision step; 32 at N_sup = 4 (primary) |
| F | the same core applied once | 73,089 | 1 |
| E | explicit tokens: emit one reachable fact per step, or stop and answer | 73,347 | as many as it takes, capped at 8, 16, 24, 32 (32 primary) |
| Zinit | B untrained | 73,089 | 32 |
| cues | five shallow cues (`latent/data/cues.py`) | 0 | |

**Training budgets** (counted operations, `latent/model/flops.py`; the step that crosses the budget
is the last), for B, F and E and every seed:

| label | operations | B: optimizer steps / problems (about) | F and E: steps / problems or states (about) |
| --- | ---: | --- | --- |
| x0.5 | 1.5e12 | 245 / 3,900 | 1,305 / 83,500 |
| **x1 (L01's, primary)** | **3.0e12** | **490 / 7,800** | **2,610 / 167,000** |
| x2 | 6.0e12 | 980 / 15,700 | 5,220 / 334,000 |

Twenty-seven training runs and three untrained controls. From L01's measured CPU (B 17 to 18, F
27 to 30, E 33 to 35 CPU-seconds per 1e12 operations) the run needs about 2,750 CPU-seconds,
shared between two worker processes on the machine's two cores (`run.py`'s `shares`, longest job
first; `raw/shares.json` records the split), about 25 minutes. CPU-seconds and wall time are
measured for every training run and every evaluation.

## Metric

As in L01. **The horizon** is the deepest depth `d` such that every panel depth from 3 to `d` is
answered at raw accuracy at least 0.75 (chance-corrected accuracy 0.5; a coin gets 0.5). A horizon
of 2 means depth 3 is not solved; 12 is the panel's ceiling.

## The gate (decides the confirmation)

L01's gate, read at the original budget (x1) on the replication panel. For every seed s in {3, 4, 5},
both of:

1. the horizon of B_s (32 applications) exceeds the horizon of F_s; and
2. on the 1,800 panel problems of depths 7 to 12, B_s is right on more problems than F_s, by the
   exact McNemar test (`rsi6/experiments/paired.py`), two-sided, with Holm's correction across the
   three seeds at family-wise level 0.05.

**Confirmed** if both hold for all three seeds; otherwise **not confirmed**. Seeds are not
independent categories, so each seed must pass on its own. A confirmation is a replication by
section 14.4 of `rsi6/RESEARCH_PLAN.md`, limited to this task, this encoding and these panels.
The family is the three seed-wise comparisons; this run is a confirmation of a pass, not a fix
after a failure, so no earlier protocol adds to it (section 14.2).

**Compute condition** (as in L01). Training is matched in counted operations. If B's training CPU
exceeds F's by more than 10% for a seed, F is trained again for that seed with its budget raised
in steps of 10% until its CPU lies within +-10% of B's (files `arm_F_s{s}_{b}_cpu{k}.json`), the
first run inside that band is scored, and the gate is read on it; a seed with no run in the band is
void and does not pass. If B's CPU is at most 1.1 times F's, the reading stands (F had at least
about B's CPU).

**Replay.** B, seed 3, budget x1, is trained and evaluated a second time; the SHA-256 of its
parameters and of its predictions must equal the first run's.

## How the advantage changes with the budget (reported; decides nothing)

* The same two statistics at x0.5 and at x2, Holm across the three seeds within each budget.
* For every budget and seed: the horizons of B at 32 and at 8 applications and of F; problems right
  at depths 7 to 12 for B at 32 and at 8 and for F, and B's advantage over F (B at 32 minus F).
  The horizon after one supervision step (8 applications) is reported because at 32 applications
  the backbone was at the panel's ceiling in L01 (horizon 12 on every seed), where a change of the
  budget cannot show; at 8 it was not (horizons 9, 10, 10).
* B against E at matched inference applications (8, 16, 24, 32) at every budget (exact McNemar,
  Holm across the 12 comparisons of a budget).
* ProsQA's test split: the accuracy of every arm at every budget and inference budget; B (32)
  against F and against E (32) at every budget (Holm across the 6 of a budget). In L01 the backbone
  fell from 0.998 after one supervision step to 0.633 at four on this split.
* Zinit's accuracy by depth; the cues' credit by depth (panel and ProsQA's split).
* Compute: training operations, optimizer steps, problems, CPU-seconds and wall time of every run;
  inference operations per problem; E's mean applications.
* L01's committed reading (seeds 0 to 2, its own panel, x1) beside these.

## What is expected, said beforehand

At x1 the backbone should be at or near the ceiling again and F near chance, so the gate is
expected to pass; what this run can show that L01 did not is whether that holds on new seeds and a
new panel, and how much of it survives half the budget. F is expected at chance at every budget
(one application of the mixer reaches one fact away; depth 3 needs three). Whether B's horizon
after one supervision step grows with the budget, and whether the fall on ProsQA's split after
the first supervision step changes with the budget, are open.

## What a confirmation would and would not show

It would show that L01's result is not an accident of three seeds or one panel. It would not show
anything beyond depth 12 (the ceiling), anything about routing by content (the graph mixer is
given which facts are joined), anything about compute matched at inference against F (F cannot
spend more inference compute), anything about language models, or anything about Model 7, whose
architecture Anthropic has not disclosed.

## Novelty

A continuation, not a new mechanism: it continues **L01** (`runs/l01_trm_backbone/`, a TRM-style
backbone against the same core applied once at equal training operations; gate passed on seeds
0 to 2) and extends it to **fresh seeds (3, 4, 5), the replication panel fixed in L01's protocol,
and training budgets halved and doubled**. No technique is added. The literature scan of this run
(`LITERATURE.md`) found no work that measures how the advantage of a weight-tied recursive model
over the same network applied once changes when the training budget is halved and doubled on a
depth-controlled reasoning task; the nearest are scaling fits of looping on language-model loss
(arXiv 2604.21106) and comparisons at matched parameters against matched inference compute
(arXiv 2611.06206). The scan could not sweep the arXiv listings by date (see `LITERATURE.md`), so
a missed paper is possible.

## Files

`run.py` (the run: `worker K N`, `replay`, `smoke`), `read.py` (the reading), `reproduce.sh`,
`LITERATURE.md`, `FROZEN.sha256` (the code and this protocol, frozen before the run), `raw/`
(outputs), `RESULTS.md` (after the run). No upstream code was read for this run; L01's
`UPSTREAM.json` records what the shared code was written from.

## Development before this protocol

A smoke test ran every arm at 1/100 of the budget on a throwaway panel (generator seed 424242, 20
problems a depth), and a check of `read.py` ran every job at 1/500 of the budget on another
throwaway panel (seed 424243, 10 a depth); both only tested the code. A cross-build check trained
L01's B, seed 0, with L01's code on this machine (PyTorch 2.15.0 from PyPI, run on the CPU) and
compared its hashes with L01's committed run; it reads L01's own panel and nothing of this run's.
