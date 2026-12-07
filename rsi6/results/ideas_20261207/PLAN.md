# Four ideas, tried: plan (2026-12-07)

Development, by instruction of the Owner on 2026-12-07 (20:51 KST): try four ideas of the
working session, the third with most weight. Nothing here is registered, nothing is written to a
ledger, no reserve or sealed target is touched, and the categories measured are the thirteen that
are free for development (`rsi6/experiments/dev_llm_eval.py`, `FREE`). The decision rules of
`rsi6/RESEARCH_PLAN.md`, section 14, apply to every reading: paired tests on the same seeds, Holm
across the comparisons that decide one claim, CPU measured for every arm, and a second panel of
seeds before a development reading is called anything more.

The four ideas:

1. **A learner that grows its ways of looking, not its solver** (views).
2. **A goal-free engine**: what to learn next is chosen by how much the learner's predictions
   improve, not by its score; learning targets are hypotheses it drops when they stop paying.
3. **A system that simulates itself** (the main one): a model the learner keeps of its own
   learning, used to choose a change of itself before trying it, and corrected by its own checks.
4. **Inheritance through a narrow channel**: what one generation hands to the next is cut to a
   few short items, so that only what can be rebuilt from little survives.

This file fixes idea 3 first (section A); ideas 1, 2 and 4 are fixed in sections B to D, each
committed before any of its measurements is made.

Where the data are: the hosted runners cannot fetch three of the published sets (see
`results/process_l_20261201/PLAN.md`, 2026-12-03). The train kinds of process L (`binpacking`,
`jobshop`, `quadassign`, `knapsack`, `forecasting`) are in the Actions cache of the branch
`rsi6/run-llm-g1-s1`, the kinds `partitioning`, `quadratic`, `projects`, `clique` in that of
`rsi6/run-llm-g1-gate`. Runs on the first are made on that branch, runs on the second on that one,
with the plan file of the same name replaced (the cache is keyed by the plan's name).

## A. Idea 3: the learner that simulates itself

**What is built.**

* `rsi6/selfsim/simulate.py` replays, from the sizes of the training problems alone, how the
  first design's acquisition spends its counted budget under a given version: the split, the
  reserve, the learner's own estimate of a round's cost for its stopping rule, the units actually
  charged. Checked before this plan against the 11,360 runs of the two single-field scans of
  2026-11-22: the simulated mean number of rounds against the rounds the runs took, per category
  and change, Pearson r 0.997 (per category 0.94 to 1.00).
* `rsi6/selfsim/model.py`, `fit.py`: the **self-model**, two ridge regressions without intercept.
  The *gain* part predicts the mean paired change of the acquired score that a change of the
  version makes on a category, from the change of the simulated rounds (log, the same below two
  rounds, the same counted up to eight), of the share of replays with no round, of the log of the
  candidate policies tried, and from one indicator per setting (heavier penalty). The *CPU* part
  predicts the log of the ratio of CPU-seconds from the change of the simulated construction steps
  and the settings. **S0** (`rsi6/selfsim/s0.json`) is both parts fitted on the 1,106 cells of the
  two scans (7 categories in the assignment form, every single-field change of `d0` and of `d1`).
* Development reading of S0 on the scans, leaving each category out in turn (14 held-out cells of
  category and scan): its best-predicted change realized +0.042 on the held-out category against
  +0.033 for the scan's own estimator (the mean change elsewhere), its three best +0.030 against
  +0.022; rank correlation 0.29 against 0.28. The CPU part flagged 78 % of the changes that cost
  more than 1.15 times the CPU, with 1.7 % false alarms. This is a reading of data the session had
  seen; it chose the model's form and penalties (`fit.PENALTY_*`) and decides nothing.
* `rsi6/selfsim/learner_ss.py`, `rsi6/learner/ideas/ss0.py`: **the learner that simulates itself**.
  It is `d1` with one step before acquiring: it reads the sizes of its training problems, simulates
  every version one field away from its own and every pair of the eight best of those, keeps those
  its self-model expects within 1.10 times its CPU, and acquires (and answers) with the one of
  largest predicted gain if that is at least 0.005, else as `d1`. Without a capability, and on a
  category in the prediction form, it is `d1`. Its CPU-seconds include the simulation.
* `rsi6/experiments/dev_selfsim_loop.py`: **the loop**, three arms side by side on the same
  seeds. **A**: the self-model refitted after every generation on the scans and on its own
  measurements (weighted four times), with a correction per category fitted to what is left of
  its own measurements. **B**: S0 frozen. **C**: no model; a change is scored by what it has been
  measured to do (the scan of `d1`, then C's own runs), a combination by the sum of its parts.
  Every arm considers only changes it expects within 1.10 times the CPU of `d1`. In each of three
  generations an arm takes its best-scored change on each category (its **pick**; pairs allowed
  from generation 2, triples from generation 3) and the best-scored one it has not measured (its
  **probe**), and both are measured on that generation's seeds beside `d1`. Then each arm's final
  pick on each category is measured once more on seeds used by nothing else.

**What is measured** (hosted runners; every run `rsi6.kernel.run.measure` with the
registrations' run budget, purpose `development`).

* **P3.1, transfer to kinds the self-model never saw.** `dev_llm_eval`, learners `d1`, `ss0`, and
  process L's incumbent `g1a_s2` as a reference, kinds `quadratic`, `projects`, `clique` (none of
  them in the scans), deciding seeds 790001 to 790016 (job `decide`) and confirmation seeds 790101
  to 790116 (job `confirm`), alternating blocks of four seeds on one runner per job.
* **P3.2, the loop.** Kinds `binpacking`, `jobshop`, `knapsack`, `quadassign`, three generations of
  12 seeds each (781000-781011, 782000-782011, 783000-783011), final stage 16 seeds
  (789000-789015), one job on one runner, four workers.
* **P3.3, after P3.2 and only then.** The learner `ssa`: `ss0` with A's final self-model (its
  global part only; the per-category corrections cannot apply to a kind A never measured), against
  `ss0` and `d1` on the same three kinds, deciding seeds 791001 to 791016, confirmation seeds
  791101 to 791116.

**How it is read** (written before any of these runs).

* P3.1: the mean change of the acquired score of `ss0` against `d1` over the three kinds and 16
  seeds (48 pairs), its 10 % point and a two-sided sign-flip test with the kinds as groups
  (`rsi6/experiments/paired.py`, 20,000 resamples), the CPU ratio (sum of CPU-seconds of `ss0` over
  that of `d1`), and the same on the confirmation seeds. **Supported** if the mean change is at
  least +0.005 on both panels, the sign-flip p below 0.05 on the deciding panel, and the CPU ratio
  at most 1.15 on both; **not supported** otherwise. `ss0` against `g1a_s2` is reported and decides
  nothing.
* P3.2: (R1) on the final stage, the mean over the four kinds and 16 seeds of the per-seed
  difference between A's pick and B's pick (both measured on the same seeds), and the same for A
  against C, each with a two-sided sign-flip test with the kinds as groups, Holm across the two
  (alpha 0.05). (R2) the absolute error between each arm's expected gain of its pick and the
  realized change, by generation, for A and B: described, not tested. (R3) the CPU ratio of every
  pick. **The self-correction helps** if A beats B on the final stage by Holm and A's error falls
  from generation 1 to generation 3 while B's does not; **it does not** if A is not above B.
* P3.3: as P3.1, `ssa` against `ss0`. **What A learned about itself carries to unseen kinds** if
  the mean change is at least +0.005 on both panels with p below 0.05 on the deciding one and CPU
  at most 1.15; else it does not.

What a positive reading would be: a learner whose model of itself, corrected by its own checks,
chooses better changes of itself than the same model left alone, on kinds the model was never
fitted on. It would be the shape of the second half of the recursion in one small form (the
improver improving from its own verifications), on development seeds and four kinds, with a model
of one hand-written design. It would not be a registered result, it would not say that the
improvement compounds beyond the generations measured, and the space searched is the version of
one learner, not its code.

## B. Idea 1: the learner that grows its ways of looking

Fixed 2026-12-07, while the runs of section A were running and before any of the runs below.

**What is built.** `rsi6/learner/ideas/views.py`. The solver is `d1`'s and is not changed (one
greedy construction from a short list of variables, then the incumbent's random changes of the
answer). What is acquired is a **view**: two small expressions over the descriptors `d1` computes at
a step (by generic name), one valuing the options of the variable being assigned, one choosing the
variable from the short list. `d1`'s own way of looking with nothing learned is the view `PRIOR`.
Acquiring is an evolutionary search over views under the incumbent's accounting of units (a
population of 16, two training problems per round, the better half kept, the rest changed copies);
the view with the best mean rank over at least two rounds is kept if it beats `PRIOR` on the
held-back problems. Views that won are kept, newest first, in the memory a run hands on (the
**library**); a run's population starts from `PRIOR` and the library.

**What is measured.**

* **P1.1, kinds no part of this study was fitted on.** `dev_llm_eval`, learners `d1`, `views`,
  `goalfree` (section C), kinds `quadratic`, `projects`, `clique`, deciding seeds 792001 to 792016,
  confirmation seeds 792101 to 792116, every run with an empty memory.
* **P1.2, the train kinds.** The same three learners on `binpacking`, `jobshop`, `knapsack`,
  `quadassign`, seeds 794001 to 794008: described only.

**How it is read.** As P3.1: `views` against `d1`, the mean change of the acquired score over the
48 pairs, its 10 % point, a sign-flip test with the kinds as groups, CPU ratios; **supported** if at
least +0.005 on both panels, p below 0.05 on the deciding one and CPU at most 1.15 on both.

## C. Idea 2: the goal-free engine

Fixed at the same time as section B.

**What is built.** `rsi6/learner/ideas/goalfree.py`. While acquiring it never ranks policies by
their cost: it predicts, for the option taken at each step of its exploratory constructions, how
much the soft totals will still grow (the cost to go). Its learning targets are **hypotheses** (sets
of descriptors a linear predictor reads); each round pursues one of them (its predictor steers the
round's sampled constructions), every predictor is refitted, and its **progress** is the drop of its
error on the new experience; the next round pursues the one with the largest recent progress, and
one that stops progressing and does not predict best is dropped for a new random one. The task's
score enters once, as the test of its judgement: the best predictor's answers on the held-back
problems against the starting way of answering. Without a capability it is `d1`.

**What is measured.** In the runs of P1.1 and P1.2 (`goalfree` is the third learner there).

**How it is read.** As B, `goalfree` against `d1`. Described beside it: how many hypotheses were
dropped, and which descriptors the kept predictor reads.

## D. Idea 4: inheritance through a narrow channel

Fixed at the same time as section B.

**What is built.** `rsi6/experiments/dev_views_chain.py`. A **chain** is a sequence of runs of the
view-growing learner on `quadassign`, `knapsack`, `binpacking`, `jobshop`, twice over (eight
generations), each run handed what the run before it left, through the chain's channel: `none`
(nothing), `wide` (the whole library, at most 32 views), `narrow` (at most 2 views of at most 17
operations each, newest first). Four replicates per channel; replicate `r` of every channel uses
the same seeds (795000 + 100 r + i), and `d1` is measured on them too.

**What is measured.**

* **P4.1, the chains**, on the train kinds' runner (one job).
* **P4.2, after P4.1 and only then**: every chain's final library (twelve), the empty library and
  `d1`, on `quadratic`, `projects`, `clique`, seeds 796001 to 796008; a library is handed to a run of
  the view-growing learner as its memory.

**How it is read.**

* P4.1: for each of `narrow` and `wide` against `none`, the mean change of the acquired score over
  the second pass (generations 4 to 7, 16 pairs of the same seeds), with a sign-flip test with the
  replicates as groups; Holm across the two. Described: the library sizes and what the views read.
* P4.2: for each channel, the mean over its four libraries of the acquired score, minus the empty
  library's on the same kind and seed (24 pairs per channel); `narrow` against `empty`, `wide`
  against `empty` and `narrow` against `wide`, each with a sign-flip test with the kinds as groups,
  Holm across the three. **The narrow channel hands on what carries** if `narrow` is above `empty`
  and above `wide` by Holm; **inheritance helps at all** if either channel is above `empty` by Holm.

As in section A: development seeds, few kinds, no registration; a positive reading would be a
reason for a registered test, not a result.
