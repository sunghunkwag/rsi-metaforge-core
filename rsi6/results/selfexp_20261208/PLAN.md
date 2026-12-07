# Self-expectation: plan (2026-12-08)

Development, by instruction of the Owner on 2026-12-08 (06:00 KST; `rsi6/OWNER_DIRECTIVE.md`,
instruction 33): try an emergent method so that the transfer of the corrected model passes.
Nothing here is registered, nothing is written to a ledger, and no reserve or sealed target is
touched. The decision rules of `rsi6/RESEARCH_PLAN.md`, section 14, apply to every reading: paired
tests on the same seeds, CPU measured for every arm, and a second panel of seeds.

A pass is not promised. The rule a pass is read by is the rule of the reading that failed
(section B), fixed here before any run of this study on the kinds it is read on.

## What did not pass, and what is tried now

In the study of 2026-12-07 (idea 3, `results/ideas_20261207/`) the learner kept a model of its
own learning that described a kind of problem by the sizes of its problems. The model was
corrected by its own checks on four kinds and then put on three kinds it had not seen, against
the same learner with the uncorrected model (P3.3): +0.0127 (p 0.26) on the deciding seeds and
+0.0126 (p 0.22) on the confirmation seeds. Not supported.

The reading taken here: what that model learned from its checks was mostly about the kinds it
had checked, and little of it was about the learner. A correction that is about a kind stays
with the kind.

**Self-expectation.** The model is now about the learner alone, in terms that mean the same on
every kind: the names of its own descriptors, and its own evidence. No number in it is written
by a person; all of it is made from runs. It holds two things.

1. **Where its learning ends.** For each descriptor name, where the weights it learned ended on
   the kinds where learning verifiably paid, and how far apart those ends were between kinds.
   On a new kind the learner first compares this expectation with the incumbent's starting
   weights on its held-back problems (the same random numbers for both). If the model's rule for
   that evidence says so, it starts its search at the expectation, and (if the loop found that
   this pays) spreads the search in each descriptor as far as the ends were apart.
2. **Whether to believe what it learned.** The incumbent keeps what it learned if it beats the
   start on the held-back problems. This learner compares the two under the same random
   numbers, adds training problems its search drew least recently (paid from units the incumbent
   reserves and does not use), and asks the model's gate, which is fitted on what followed when
   the learner deployed what it had learned whatever its evidence said.

A model learns whether a belief was right only from runs in which it did not act on that
belief. So the loop is made of **verification runs**: the learner is told where to start and
what to deploy, and the outcome says what the belief would have been worth.

## What is built

* `rsi6/selfexp/learner_se.py`: the learner. Without a model file (`rsi6/learner/ideas/se0.py`,
  the **blank** learner) there is no expectation and the gate is the incumbent's rule; its search
  is then the incumbent's search draw for draw (tested), because what this learner adds takes
  its random numbers from a stream of its own and its units from what the incumbent reserves
  and leaves unused. `START`, `MODE` and `SEARCH` are the verification settings.
* `rsi6/selfexp/consolidate.py`: from verification runs to the parts of the model. No kind is
  named in it.
* `rsi6/experiments/dev_selfexp_loop.py`: the loop (`blank`, `expect`, `make`). It refuses the
  kinds of section B.
* `rsi6/tests/test_selfexp.py` (no data), registered in CI.

## A. The loop (kinds free for development)

**Kinds.** The eight kinds in the assignment form that are free for development and are not
read in section B: `binpacking`, `jobshop`, `quadassign`, `knapsack`, `pmedian`, `setcover`,
`partitioning`, `tardiness`. **Seeds.** 906001 to 906096, used by nothing before.

**Generation 1, `blank`.** No model. On every kind and seed the learner searches from the
incumbent's start and deploys what it learned whatever its evidence says. (Its untrained answers
are the incumbent's, so each run also says what keeping the start would have been worth.)

**Generation 2, `expect`.** For every kind `k`, an expectation is made from generation 1's runs
of the seven other kinds, so that `k` is a kind that expectation has not seen. On `k`, with
generation 1's seeds, the learner then (`m`) starts at the expectation and deploys it without
any search; (`m_learned`) searches from it and deploys what it learned; (`m_spread`) the same
with the search spread as the expectation says.

**The model** (`make`), from these runs and nothing else:

* *Expectation.* A kind is verified if the mean gain of generation 1's runs over their untrained
  answers is positive with t at least 2. For a descriptor name that at least two verified kinds
  have, the kinds' mean learned weights are combined as a random-effects mean (DerSimonian and
  Laird; the standard error of a kind's mean is floored at 0.1). The model expects that mean if
  it is at least 2 standard errors from the incumbent's starting weight, else the starting
  weight; the spread is the standard deviation of the true ends between kinds.
* *Spreading the search* is on only if the mean, over kinds, of the kind's mean change from
  `m_learned` to `m_spread` is positive. The spread of a descriptor is kept between 0.3 and the
  incumbent's 1.0; a descriptor the expectation does not name keeps the incumbent's.
* *The gate.* Rows: every run that deployed what it learned (generation 1, and the generation 2
  probe that the spreading decision selects), with its evidence and its gain over the answers of
  its start. Ridge regression (penalty of one run's weight, intercept not shrunk) of the gain on
  three numbers: the mean sign of learned against start over all compared problems, the same
  over the held-back problems alone, and the log of the rounds. Every kind weighs the same: its
  rows share one unit of weight and its gains are divided by their root mean square. The learner
  keeps what it learned if the predicted gain is positive.
* *The first check's rule.* For each kind and seed, what starting at the expectation led to and
  what starting at the incumbent's weights led to, each as this gate would have deployed. The
  threshold on the first check's evidence (among -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1) with the
  best mean over kinds; none (never start at the expectation) if no threshold is better than
  never.

`make` also writes, per kind, what the whole procedure would have deployed with the gate, the
threshold and the spreading decision fitted without that kind's runs (the kind's expectation
never saw it), against the blank procedure. This is an estimate from runs the model was made
from. It decides nothing about the claim. It is used for one thing: the loop may be repeated
with a changed design if it is poor. Every such change is written into this file, with its date,
before its runs. No change is made after any run of section B.

**Where it runs.** Hosted runners, branch `rsi6/run-llm-g1-s1` (plan files
`rsi6/runs/selfexp-gen1.json`, `selfexp-gen2.json` under the plan name of that branch), one job
per kind and half of the seeds. `people.brunel.ac.uk` does not answer hosted runners
(`results/process_l_20261201/PLAN.md`, 2026-12-03); the branch's cache holds `binpacking` and
`knapsack`. For `pmedian`, `setcover` and `tardiness` the run workflow now also restores the test
workflow's data cache of the default branch (every file is still checked against its manifest).
If that cache is not there, those kinds are run in the working session with the same command
and seeds, and the README says which runs were made where.

**What the working session had seen before this plan** (all on development kinds; local seeds
900001 to 905104, in the session's work folder, not committed):

* Of the 8,256 scan runs of 2026-11-22 with a report, 35 % end with what was learned not beating
  the start on the held-back problems. Deploying it anyway changed the score by +0.02 to +0.07
  on `jobshop` and by less than 0.01 either way on the other six kinds.
* The mean learned weights of the incumbent, by descriptor name, agree between kinds for several
  names (the weight of the soft cost falls on all seven kinds; two descriptors of the order of
  variables rise on two or three kinds each).
* A first form of the expectation (a consensus of the other kinds' mean learned weights, used as
  the start when it did at least as well as the incumbent's start on the held-back problems), on
  each of five kinds left out in turn, 24 seeds: `knapsack` +0.057 (standard error 0.001; the
  incumbent's own learning gains +0.001 there), `quadassign` +0.003 (0.016), `binpacking` -0.000
  (0.001), `jobshop` -0.001 (0.008), `pmedian` -0.009 (0.003).
* The blank learner on `quadassign` and `pmedian`, 48 seeds, deploying what it learned: the
  pooled sign evidence correlates with the gain that followed at 0.62 and 0.63; keeping what was
  learned when that evidence is positive is +0.004 and +0.006 above the incumbent's rule.
* Sampling training problems by their cost was run and had no effect (dropped). Keeping a second
  policy for the test time was considered and left out without a run (the test-time budget allows
  a second construction on few kinds). Common random numbers inside the search were written and
  not run.

Of the kinds of section B the session knows what `results/ideas_20261207/README.md` and the
readings of process L say about them. No run of this study had been made on them when this file
was written, and no record of them was opened for the design.

## B. The test: kinds the model has not seen

**Kinds.** `quadratic`, `projects`, `clique`, the kinds of P3.3. No verification run and no
development run of this study is made on them; the loop refuses them.

**Learners.** `d1` (the incumbent); `se0` (the blank learner); `seg` (the learner with the
model the loop made last, `rsi6/selfexp/model_g.json`, pinned by hash in
`rsi6/learner/ideas/seg.py`). The model's file and its hash are committed before any run on
these kinds.

**Seeds.** Deciding 797001 to 797096, confirmation 797101 to 797196 (used by nothing before).
Six jobs of 16 seeds per panel on branch `rsi6/run-llm-g1-gate` (`dev_llm_eval`, the learners in
alternating blocks of four seeds on the job's runner, so CPU is compared inside a job and summed
over the jobs of a panel).

**Readings** (`read_ideas.pair`, the rule of P3.3 unchanged): a comparison is *supported* if the
mean change of the acquired score (mean over the seeds of a kind, then over the kinds) is at
least +0.005 on both panels, the two-sided sign-flip test on the deciding panel (kinds as
groups, 20,000 resamples) gives p below 0.05, and the CPU ratio is at most 1.15 on both panels.

* **T1, the claim: the corrected model transfers.** `seg` against `se0`. One comparison decides
  it; no other reading can stand in for it.
* **T2, reported beside it:** `seg` against `d1`, the same rule. It says whether the learner with
  the model is better than the incumbent, which is another claim.
* `se0` against `d1` is reported (the blank learner is expected to be the incumbent but for its
  paired check), and every comparison per kind.

**Once.** Section B is run once. If T1 is not supported, that is the result of this study.

## C. P3.4: the model of 2026-12-07 once more, with seeds enough to tell

P3.3 had 48 runs per learner and panel; the standard error of its mean change was about 0.011,
so it could not tell a change of +0.013 from none. The same two learners (`ss0`, `ssa`,
unchanged files) are measured in the jobs of section B on the same seeds, and `ssa` against
`ss0` is read by the same rule. This is a separate claim about the model of 2026-12-07; it is
not a second chance for T1, and T1 is not a second chance for it.

## What is fixed in code

`consolidate.py`: `T_MIN` 2, `Z_MIN` 2, `MIN_KINDS` 2, `SE_FLOOR` 0.1, `FEATURES` (pooled, held,
rounds), `RIDGE` 1, `THRESHOLDS`. `learner_se.py`: `EXTRA` 8 (training problems beside the
held-back ones in the last comparison). `dev_selfexp_loop.py`: `SPREAD_FLOOR` 0.3, `HELD`.
`read_ideas.py`: margin 0.005, alpha 0.05, CPU ratio 1.15.
