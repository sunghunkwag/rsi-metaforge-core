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

1. **Where its learning ends.** A short list of *ends*: for each kind on which learning
   verifiably paid, the weights that learning moved, by descriptor name, and where they ended.
   On a new kind the learner first tries these ends on its held-back problems against the
   incumbent's starting weights (the same random numbers for all): the **first check**. If the
   model's rule for that evidence says so, it starts its search at the best end it found.
   (As first written, this was one consensus over the kinds; see "Changes to this plan".)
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

**Generation 2, `expect`.** For every kind `k`, the ends of the other verified kinds are made
from generation 1's runs, so that `k` is a kind those ends have not seen. On `k`, with
generation 1's seeds, the learner makes its first check and then (`m`) starts at the best end it
found and deploys it without any search; (`m_learned`) searches from that end and deploys what
it learned; (`p_learned`) starts at the incumbent's weights all the same, searches and deploys
what it learned, which says what the first check costs when it is not believed. The incumbent
itself is measured on the same seeds (`d1`).

**The model** (`make`), from these runs and nothing else:

* *Ends.* A kind is verified if the mean gain of generation 1's runs over their untrained
  answers is positive with t at least 2. Its end is the mean learned weight of every descriptor
  whose mean is at least 3 standard errors (floored at 0.1) from the incumbent's starting
  weight. The model lists the ends of all verified kinds: first those that paid on another kind
  in generation 2 (the best of the first check in at least 8 of that kind's runs, and deployed
  without search they gained over the untrained answers with t at least 2), then by the t of
  their verification. No kind is named in the model's file.
* *The first check* (in the learner). Every end that changes a weight of the new kind, in the
  model's order, is constructed on half of the held-back problems for as long as the check stays
  within 10 % of the training units; the best of them (mean rank; the earlier wins a tie) is
  constructed on the other half; the evidence is its mean sign against the incumbent's start
  over all held-back problems. What the check uses comes out of the units the incumbent reserves
  and, beyond them, out of the search.
* *The gate.* Rows: every run that deployed what it learned (`learned`, `p_learned`,
  `m_learned`), with its evidence and its gain over the answers of its start. Ridge regression
  (penalty of one run's weight, intercept not shrunk) of the gain on three numbers: the mean
  sign of learned against start over all compared problems, the same over the held-back problems
  alone, and the log of the rounds. Every kind weighs the same: its rows share one unit of
  weight and its gains are divided by their root mean square. The learner keeps what it learned
  if the predicted gain is positive.
* *The first check's rule.* For each kind and seed, what starting at the end led to
  (`m_learned`, or `m` where the gate would not trust it) and what starting at the incumbent's
  weights after the same check led to (`p_learned` or the untrained answers). The threshold on
  the first check's evidence (among 0.25, 0.5, 0.75, 1; the stricter of equals) with the best
  mean over kinds; none (never start at an end) if no threshold is better than
  never.

`make` also writes, per kind, what the whole procedure would have deployed with the gate and the
threshold fitted without that kind's runs (the kind's ends never saw it), against the blank
procedure and against the incumbent. This is an estimate from runs the model was made
from. It decides nothing about the claim. It is used for one thing: the loop may be repeated
with a changed design if it is poor. Every such change is written into this file, with its date,
before its runs. No change is made after any run of section B.

**Where it runs.** Hosted runners, branch `rsi6/run-llm-g1-s1` (plan files
`rsi6/runs/selfexp-gen1.json`, `selfexp-gen2.json` under the plan name of that branch), one job
per kind and half of the seeds. In generation 2, `setcover` and `partitioning` (three to four
CPU-minutes a run) are measured on the first 24 seeds only, in four jobs each. `people.brunel.ac.uk` does not answer hosted runners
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
`rsi6/learner/ideas/seg.py`); `segg` (that model without its ends, for the reading below). The
models' files and their hashes are committed before any run on these kinds.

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
* `segg` against `se0` is reported: `segg` is the learner with the same model without its ends
  (`rsi6/selfexp/model_g_gate.json`), so it says what the gate does alone. It decides nothing.

**Once.** Section B is run once. If T1 is not supported, that is the result of this study.

## C. P3.4: the model of 2026-12-07 once more, with seeds enough to tell

P3.3 had 48 runs per learner and panel; the standard error of its mean change was about 0.011,
so it could not tell a change of +0.013 from none. The same two learners (`ss0`, `ssa`,
unchanged files) are measured in the jobs of section B on the same seeds, and `ssa` against
`ss0` is read by the same rule. This is a separate claim about the model of 2026-12-07; it is
not a second chance for T1, and T1 is not a second chance for it.

## The model the test is run with (written before any run of section B)

Made on 2026-12-07 at 23:58 UTC by `dev_selfexp_loop make` from the 3,264 verification runs in
`records/` (generation 1: 8 kinds, 96 seeds; generation 2: hosted run 47941718986, 96 seeds of
six kinds and 24 of `setcover` and `partitioning`; no run failed). `rsi6/selfexp/model_g.json`,
SHA-256 `25b375659ef9606d14392e32d8358ff87e76b8cd48cb3c836b61ea136ed084fd`; without its ends,
`model_g_gate.json`, `580fb4ff630abfe574b65bf454f6381fad981a2875347e37e057624e3d7eacf0`.

* Seven ends (every kind but `knapsack` is verified), in this order: `binpacking`'s (paid on
  `knapsack` and `setcover`), `partitioning`'s (on `knapsack` and `quadassign`), `setcover`'s (on
  `binpacking`), `quadassign`'s (on `partitioning`), then `tardiness`'s, `jobshop`'s, `pmedian`'s.
* The first check's threshold: 0.25. The gate: keep what was learned if
  0.073 + 1.055 pooled - 0.119 held + 0.065 log(1 + rounds) is positive.
* The estimate from the loop's own runs (`readings/loop.json`; each kind with the gate and the
  threshold fitted without it, and with ends that never saw it), against the blank procedure:
  `binpacking` +0.0010, `jobshop` +0.0215, `knapsack` +0.0480, `partitioning` -0.0094, `pmedian`
  +0.0064, `quadassign` +0.0105, `setcover` +0.0417, `tardiness` +0.0002; mean of kinds +0.0150,
  against the incumbent +0.0142 (the blank procedure against the incumbent: -0.0008). The design
  was made while looking at these kinds; this is no test. The loop is not repeated: section B is
  run with this model.

## What is fixed in code

`consolidate.py`: `T_MIN` 2, `Z_MIN` 3, `SE_FLOOR` 0.1, `FEATURES` (pooled, held, rounds),
`RIDGE` 1, `THRESHOLDS`. `learner_se.py`: `EXTRA` 8 (training problems beside the held-back ones
in the last comparison), `FIRST_SHARE` 0.10. `dev_selfexp_loop.py`: `PAID_RUNS` 8, `PAID_T` 2,
`HELD`. `read_ideas.py`: margin 0.005, alpha 0.05, CPU ratio 1.15.

## Changes to this plan

* **2026-12-07, 22:40 UTC, after generation 1 had been read on six of the eight kinds and before
  any run of generation 2.** As first written (commit `aed2a26`), the expectation was one
  consensus: for each descriptor name, the random-effects mean of the verified kinds' mean
  learned weights, expected only if at least 2 standard errors from the starting weight, with
  the spread of the ends between kinds used to spread the search (a third probe, `m_spread`).
  What generation 1 showed: no descriptor reached that consensus, because the kinds end in
  different places (the weight of the soft cost ends between -1.5 and -2.2 on four kinds and at
  +0.65 on `tardiness`); the earlier consensus had come from fewer kinds. A probe in the working
  session (12 local seeds, development kinds, not committed) then deployed each verified kind's
  own significant learned weights, without any search, on the other kinds: `binpacking`'s and
  `quadassign`'s gained +0.059 and +0.047 on `knapsack`, every other pairing changed nothing or
  lost (down to -0.51), and the sign evidence on the held-back problems told the three cases
  apart (at least +0.9; 0; at most -0.5). On its own kind each such end did as well as or better
  than the runs it was made from (+0.028 against +0.008 on `pmedian`). So the expectation
  became a list of ends, tried one by one in the first check; spreading the search was dropped
  with the consensus; the probe `p_learned` was added so that the cost of a first check that is
  not believed is measured; the incumbent is measured beside the probes; `Z_MIN` went from 2 to
  3, and `FIRST_SHARE`, `PAID_RUNS` and `PAID_T` are new. Generation 1's runs are used as they
  are (they are runs of the blank learner). Sections B and C are unchanged.
* **2026-12-07, 23:00 UTC, before any hosted run of generation 2.** The thresholds of the first
  check's rule are 0.25 to 1 only (they were -0.5 to 1). A trial of generation 2's command in the
  working session (8 to 16 seeds of four kinds, not committed) showed that on most kinds the
  best end changes nothing on the held-back problems (evidence exactly 0), so that a threshold
  at or below 0 would have been chosen or not by noise; an end is now believed only on evidence
  in its favour. The same trial showed the command working: on `knapsack` the first check found
  `binpacking`'s end with evidence 1.0 in 7 of 8 runs and deploying it gained +0.054.
* **2026-12-07, 23:09 to 23:11 UTC.** `setcover`'s two jobs of generation 1 were still running
  after 56 minutes (the other seven kinds were in after 47), so generation 2 was pushed for the
  other seven kinds without `setcover`'s end, on branch `rsi6/run-llm-g1-gate` (a push to the
  first branch would have cancelled `setcover`'s jobs). `setcover`'s jobs ended 23 seconds after
  that push. Generation 2 was pushed again with all eight kinds and `setcover`'s end among the
  ends; the first push's run (47941520238) was cancelled by the second while its jobs were being
  set up, and nothing of it was downloaded or read. Generation 2 therefore runs as section A
  says, on that branch.
