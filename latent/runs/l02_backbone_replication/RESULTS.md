# L02 results: the backbone's gate replicated, at half, the same and double the budget (Track B, run 2)

Run on 2026-12-11 from 23:33:43 to 23:53:41 UTC (two worker processes, one CPU thread each; 1,196 and 1,164 s),
replay to 23:54:38 UTC, after the pre-registration of commit `ae73e2e` (`PROTOCOL.md`, `FROZEN.sha256`, which still
verifies). Raw outputs in `raw/`; the numbers below are `raw/reading.json`, written by `read.py`.

## Verdict

**Confirmed.** At L01's training budget (3.0e12 operations), on fresh seeds 3, 4 and 5 and on the replication panel
fixed in L01 (3,000 problems no model had seen, SHA-256 `d1330f1b...eeb56`), the backbone answers every problem at
every depth from 3 to 12 (horizon 12, the panel's ceiling) and the same core applied once stays at chance (horizon 2),
on every seed. With L01's three seeds on its own panel this is a replication by section 14.4 of
`rsi6/RESEARCH_PLAN.md`, limited to this task, this encoding and these panels. The same holds at half the budget and
at double it. What the budget changes is how far the backbone gets in one supervision step, not whether it gets there
in four.

## The gate (budget x1, 3.0e12 operations)

| seed | horizon B (32 applications) | horizon F | depths 7-12: B right | F right | B only | F only | McNemar p | Holm p | passes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 3 | 12 | 2 | 1,800 | 934 | 866 | 0 | 4.1e-261 | 4.1e-261 | yes |
| 4 | 12 | 2 | 1,800 | 874 | 926 | 0 | 3.5e-279 | 7.1e-279 | yes |
| 5 | 12 | 2 | 1,800 | 851 | 949 | 0 | 4.2e-286 | 1.3e-285 | yes |

**Compute condition.** Training CPU: B 44.0, 45.7 and 43.4 s; F 71.3, 73.5 and 77.3 s (B at 0.56 to 0.62 of F). B's
CPU is below 1.1 times F's on every seed, so no CPU-matched control was due: F had more CPU than B.

**Replay.** B, seed 3, x1, trained and evaluated again: parameters SHA-256 `3a8d0c0d...b39be9` and predictions
SHA-256 `5b8db0eb...4a9d3a` both times (`raw/replay.json`): byte-identical. Before the protocol, L01's B, seed 0, was
trained again on this machine with L01's code (PyTorch 2.15.0 from PyPI, on the CPU) and gave L01's committed hashes
(`83323922...7a8ddc`, `3ce02ed4...8e9880`) byte for byte (`raw/l01_crossbuild.json`).

## How the advantage changes with the budget

The gate's reading at every budget, Holm across the three seeds within a budget:

| budget | training operations | horizon B@32 (seeds 3/4/5) | horizon F | depths 7-12 right, B@32 / F (mean) | McNemar Holm p (largest) | passes |
| --- | ---: | --- | --- | --- | ---: | --- |
| x0.5 | 1.5e12 | 12/12/12 | 2/2/2 | 1,800 / 902 | 1.3e-262 | yes |
| **x1** | **3.0e12** | **12/12/12** | **2/2/2** | **1,800 / 886** | **4.1e-261** | **yes** |
| x2 | 6.0e12 | 12/12/12 | 2/2/2 | 1,800 / 899 | 1.6e-266 | yes |

At four supervision steps the backbone is at the panel's ceiling at every budget, and the non-recurrent model is at
chance at every budget: doubling its training (334,016 problems) does not move it off 0.5 at any depth. So at 32
applications the advantage is the whole panel at every budget, and the ceiling hides any further change. After one
supervision step (8 applications of the core), where L01's backbone was not at the ceiling, the budget shows:

| budget | horizon B@8 (seeds 3/4/5) | depths 7-12 right at B@8 (seeds 3/4/5; of 1,800) | accuracy at depth 12, B@8 (mean) |
| --- | --- | --- | ---: |
| x0.5 | 9/10/10 | 1,371 / 1,459 / 1,455 | 0.516 |
| x1 | 11/10/11 | 1,616 / 1,492 / 1,581 | 0.598 |
| x2 | 12/11/10 | 1,712 / 1,668 / 1,540 | 0.718 |

More training lets one supervision step carry the answer further (mean right at depths 7 to 12: 1,428, 1,563, 1,640),
with seed 5 at x2 below seed 5 at x1: the trend is in the mean, not in every seed. L01's seeds at x1 had horizons
9, 10, 10 at B@8.

## Accuracy by depth (mean of seeds 3 to 5; range where the seeds differ by 0.02 or more)

| arm @ applications (budget) | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | horizon | ProsQA test |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| B @ 8 (x0.5) | 1.000 | 1.000 | 1.000 | 1.000 | 0.994 | 0.986 | 0.928 | 0.736 | 0.602 | 0.516 | 9/10/10 | 1.000 |
| B @ 32 (x0.5) | 0.998 | 0.999 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.835 (0.604-0.996) |
| B @ 8 (x1) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.998 | 0.978 | 0.884 (0.81-0.93) | 0.752 (0.66-0.84) | 0.598 (0.53-0.65) | 11/10/11 | 0.997 |
| **B @ 32 (x1)** | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.769 (0.464-0.946) |
| B @ 8 (x2) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.984 | 0.920 (0.85-0.96) | 0.844 (0.70-0.95) | 0.718 (0.60-0.84) | 12/11/10 | 0.999 |
| B @ 32 (x2) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.708 (0.372-0.940) |
| **F @ 1 (x1)** | 0.510 | 0.500 | 0.491 | 0.506 | 0.497 | 0.496 | 0.496 | 0.506 | 0.474 | 0.487 | 2/2/2 | 0.397 |
| F @ 1 (x0.5, x2) | 0.48 to 0.52 at every depth | | | | | | | | | | 2/2/2 | 0.398, 0.387 |
| E @ 8 (x1) | 0.920 | 0.826 | 0.746 | 0.690 | 0.592 | 0.536 | 0.501 | 0.493 | 0.520 | 0.497 | 6/4/3 | 0.768 |
| E @ 16 (x1) | 1.000 | 1.000 | 0.999 | 0.999 | 0.998 | 1.000 | 1.000 | 0.998 | 0.998 | 1.000 | 12/12/12 | 0.957 |
| E @ 32 (x1) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.999 |
| Zinit @ 32 | 0.45 to 0.55 at every depth and seed | | | | | | | | | | 2/2/2 | 0.52 to 0.57 |

E at x0.5 and x2 is like E at x1: at 8 applications it is cut off before it reaches the answer (horizons 2 to 6), and
from 16 on it answers everything.

## Secondary readings

**B against E at matched inference applications** (all 3,000 problems; Holm across the 12 comparisons of a budget).
At 8 applications the backbone is far ahead at every budget and seed (B right on 2,571 to 2,912 of 3,000, E on 1,511
to 2,040; Holm p below 1e-200). From 16 applications on the two agree on almost every problem: the only significant
difference is seed 5 at x0.5, where B is ahead by 21 problems at 16 (Holm p 9e-6); everything else is p 0.14 or more.
E emits 14.6 facts on average when its cap allows it, and spends 87.2 MFLOPs a problem against B's 191.6 at 32
applications (B has no halting head).

**ProsQA's published test split** (500 problems, depths 3 to 6, never trained on). After one supervision step the
backbone is almost perfect at every budget and seed (0.992 to 1.000). After four it varies from 0.372 to 0.996
across seeds and budgets (mean 0.835 at x0.5, 0.769 at x1, 0.708 at x2): it keeps iterating after it has the answer,
as in L01 (0.633 there), and more training does not stop it. Against F at 32 applications it is ahead on 8 of the 9
seed-budget pairs (Holm p below 0.004); seed 5 at x2 (0.372) is level with F (186 against 189, p 0.87). Against E (0.998
to 1.000) it is behind on 8 of 9 (Holm p below 3e-8) and level on one (seed 3 at x0.5, 498 against 500). F is below
chance on ProsQA at every budget (0.378 to 0.410), as in L01.

**Controls with nothing learned.** The untrained backbone is at chance on the panel (0.45 to 0.55). The undirected
distance, in-degree, ancestor and two-step cues credit exactly 0.5 on the panel, by construction; the personalized
PageRank cue favours the wrong candidate (credit 0.289). On ProsQA's split the cues are strong (undirected distance
0.866, PageRank 0.888).

## Compute (per run; operations counted by `latent/model/flops.py`)

| arm | parameters | budget | optimizer steps | training problems (or states) | training CPU-s, seeds 3/4/5 | CPU-s per 1e12 operations |
| --- | ---: | --- | ---: | ---: | --- | --- |
| B | 73,089 | x0.5 / x1 / x2 | 245 / 490 / 979 | 3,968 / 7,872 / 15,680 | 23.5 23.6 23.5 / 44.0 45.7 43.4 / 86.6 89.8 91.0 | 14.4 to 15.7 |
| F | 73,089 | x0.5 / x1 / x2 | 1,305 / 2,610 / 5,219 | 83,520 / 167,040 / 334,016 | 36.9 37.4 38.7 / 71.3 73.5 77.3 / 145.5 145.7 146.1 | 23.8 to 25.8 |
| E | 73,347 | x0.5 / x1 / x2 | 1,305 / 2,610 / 5,219 | 83,520 / 167,040 / 334,016 states | 44.6 45.6 44.7 / 88.9 85.4 88.2 / 175.5 176.3 172.1 | 28.5 to 30.4 |
| Zinit | 73,089 | none | 0 | 0 | 0 | |

Inference per problem: B 47.9 MFLOPs per supervision step (191.6 at 32 applications); F 6.0; E 47.9 at cap 8 and
87.2 at caps 24 and 32. Evaluating the 3,500 problems took 6.2 to 7.8 CPU-s for B (all four budgets), 0.3 for F, 4.7
to 5.5 for E. No training problem coincided with a panel problem (0 skipped). The decisive run took 2,360 CPU-s on two
cores; the replay 45 s.

## What this shows and what it does not

* It shows that L01's result is not an accident of three seeds or one panel: on six seeds and two panels, at the same
  training operations, one small core applied recursively with deep supervision answers every problem to depth 12 after
  training on depths 3 to 6, and the same core applied once answers none above chance.
* It shows that half of L01's budget is enough for that, and that what more training buys, within a factor of four, is
  reach per supervision step (one step carries the answer further), not the final answer, which is already complete.
* It does not show anything beyond depth 12 (every budget is at the ceiling), anything about routing by content (the
  graph mixer is given which facts are joined), anything about compute matched at inference against F, or anything
  about language models. Nothing here describes Model 7, whose architecture Anthropic has not disclosed.
* It does not show an advantage over reasoning in explicit tokens once those have 16 applications or more; the
  backbone's advantage remains speed (the whole frontier per application).
* The fall on ProsQA's split after the first supervision step is not cured by more training (mean 0.835, 0.769, 0.708
  from x0.5 to x2, with seeds from 0.37 to 0.996): the backbone has no way to stop.

## Next run (L03), by the line's rules

The backbone is confirmed, so the line goes on: each later run adds exactly one technique and compares it with the
backbone at equal training and inference compute (instruction 34, item B.5). Both L01 and L02 point at the same first
candidate: a **learned adaptive exit** (Ouro, arXiv 2510.25741; TRM's own halting head), because the backbone has the
answer after one or two supervision steps and then loses it on ProsQA's graphs. The panels must also move past depth
12, where every arm that can loop is at the ceiling; at 30 nodes the generator stops at 12, so a deeper panel needs a
larger graph, fixed and hash-pinned before any model sees it.
