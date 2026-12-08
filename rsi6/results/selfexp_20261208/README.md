# Self-expectation: what was built, measured and found (2026-12-08)

Development, by instruction 33 of the Owner (`rsi6/OWNER_DIRECTIVE.md`): try an emergent method so
that the transfer of the corrected model passes. The plan, with every change made to it and when,
is `PLAN.md`; it was fixed before the runs it governs. Nothing is registered, nothing was written
to a ledger, no reserve or sealed target was touched.

**Result: the claim was not supported.** On the three kinds the model had not seen (`quadratic`,
`projects`, `clique`; 288 runs per learner on each of two panels of new seeds) the learner with
the model was +0.0037 (p 0.11) and +0.0018 (p 0.41) above the same learner without it. The plan
required at least +0.005 on both panels and p below 0.05 on the first. The test was run once, as
the plan says, and nothing was changed after it.

What the test shows beside that verdict:

* **The gate carried, a little.** The model without its ends was +0.0036 (p 0.001) and +0.0050
  (p 0.0001) above the blank learner. The plan fixed this reading as a description that decides
  nothing, and its size is at the margin, not above it.
* **The ends did not carry to these kinds.** With the ends the learner was +0.0001 (p 0.95) and
  -0.0032 (p 0.024) against the same model without them. Between the eight development kinds
  the ends do carry (below), but those are the kinds the design was made on.
* **The model of 2026-12-07 does not carry either** (P3.4, section C): +0.0037 (p 0.31) and
  +0.0003 (p 0.94) with six times the runs of P3.3. Its +0.013 was noise.

## The idea

The study of 2026-12-07 gave the learner a model of its own learning that described a kind of
problem by its sizes; corrected by its own checks, it did no better on kinds it had not seen
than the uncorrected model (P3.3: +0.0127 and +0.0126, p 0.26 and 0.22). The reading taken here
was that those corrections were about the kinds, not about the learner.

Here the model is about the learner only, in terms that mean the same on every kind: the names
of its own descriptors and its own evidence. It is made from **verification runs**, runs in
which the learner is told where to start and what to deploy whatever it believes, because a
model learns whether a belief was right only from runs in which it did not act on it. No number
in the model was written by a person.

1. **Where its learning ends.** For each kind on which learning verifiably paid, the weights
   that learning moved and where it left them: an *end*. On a new kind the learner tries the
   ends on its held-back problems against the incumbent's starting weights before it learns
   (the *first check*), and starts its search at the best one if the evidence is in its favour.
2. **Whether to believe what it learned.** A gate over the learner's own evidence (learned
   against start under the same random numbers, on the held-back problems and on training
   problems its search drew least recently), fitted on what followed when it deployed what it
   had learned whatever the evidence said.

Code: `rsi6/selfexp/` (the learner, the consolidation), `rsi6/experiments/dev_selfexp_loop.py`
(the loop), `rsi6/learner/ideas/se0.py` (blank), `seg.py` (with the model), `segg.py` (the model
without its ends), `rsi6/tests/test_selfexp.py`. The blank learner's search is the incumbent's
draw for draw (tested); what it adds is paid from units the incumbent reserves and leaves unused.

## The loop (eight development kinds; hosted runs 47931591873 and 47941718986)

**Generation 1** (no model; the learner deploys what it learned whatever its evidence says;
seeds 906001 to 906096; `records/gen1_*.json`).

| kind | runs | gain of what was learned | t | verified | gain kept under the incumbent's rule | runs that rule keeps | CPU s per run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `binpacking` | 96 | +0.0596 | 149.0 | yes | +0.0596 | 96 of 96 | 21 |
| `jobshop` | 96 | +0.0800 | 42.5 | yes | +0.0557 | 66 of 96 | 14 |
| `knapsack` | 96 | -0.0030 | -1.1 | no | +0.0023 | 12 of 96 | 31 |
| `partitioning` | 96 | +0.2526 | 139.6 | yes | +0.2526 | 96 of 96 | 159 |
| `pmedian` | 96 | +0.0075 | 2.3 | yes | +0.0060 | 30 of 96 | 7 |
| `quadassign` | 96 | +0.1021 | 15.4 | yes | +0.0961 | 85 of 96 | 2 |
| `setcover` | 96 | +0.6028 | 78.5 | yes | +0.6028 | 96 of 96 | 229 |
| `tardiness` | 96 | +0.2927 | 132.0 | yes | +0.2927 | 96 of 96 | 4 |

The incumbent's rule (keep what was learned only if it wins more held-back problems than it
loses) throws away a third of what learning gains on `jobshop`.

**The ends** (the weights whose mean over a verified kind's 96 runs is at least 3 standard
errors from the incumbent's start; the incumbent starts `opt:dsoft` at -1 and every weight below
at 0):

| end of | weights that learning moved, and where it left them |
| --- | --- |
| `binpacking` | `opt:dsoft` -1.53, `opt:optsum[0]` +0.55, `var1:va[0]` +1.02 |
| `partitioning` | `opt:dsoft` -1.71, `opt:usage` +0.31, `var1:vv_done[0]` +1.52, `var1:vv_open[0]` -1.33, `var2:regret` +0.74 |
| `setcover` | `opt:dsoft` -1.78, `opt:usage` +0.45, `opt:optsum[0]` +0.45, `opt:optsum[1]` +0.33, `var1:va[0]` +2.35 |
| `quadassign` | `opt:dsoft` -2.19, `var1:vv_done[0]` +1.24, `var2:regret` +0.69 |
| `tardiness` | `opt:dsoft` +0.65, `opt:oa[0]` -1.96, `opt:oa[1]` +1.87, `opt:oa[2]` -1.62 |
| `jobshop` | `opt:dsoft` -1.89, `opt:d[0]` -1.00, `opt:d[1]` -1.73, `opt:next[0]` +1.17, `opt:left[0]` +1.04 |
| `pmedian` | `opt:dsoft` -1.75, `opt:vo[0]` -0.78, `var2:regret` -0.79 |

**Generation 2** (each kind with the ends of the *other* kinds only; mean acquired score;
`records/gen2_*.json`). `learned`: generation 1's runs on the same seeds. `p_learned`: the first
check is made and not believed. `m`: the best end of the first check deployed without any
search. `m_learned`: a search from that end, deployed.

| kind | seeds | untrained | `d1` | `learned` | `p_learned` | `m` | `m_learned` | the first check's best end, and its evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `binpacking` | 96 | 0.9265 | 0.9861 | 0.9861 | 0.9861 | 0.9875 | 0.9862 | `setcover`'s, at least 0.25: 96 |
| `jobshop` | 96 | 0.8037 | 0.8614 | 0.8838 | 0.8836 | 0.7889 | 0.8824 | `binpacking`'s, 0: 68; `partitioning`'s or `setcover`'s, at least 0.25: 11; below 0: 10; 0: 7 |
| `knapsack` | 96 | 0.8409 | 0.8429 | 0.8379 | 0.8358 | 0.8992 | 0.8508 | `binpacking`'s, at least 0.25: 85; `partitioning`'s, at least 0.25: 11 |
| `partitioning` | 24 | 0.6110 | 0.8647 | 0.8647 | 0.8641 | 0.7622 | 0.8554 | `quadassign`'s, at least 0.25: 23; `binpacking`'s, 0: 1 |
| `pmedian` | 96 | 0.6766 | 0.6843 | 0.6841 | 0.6836 | 0.6609 | 0.6878 | 0 in 95 runs; `setcover`'s, at least 0.25: 1 |
| `quadassign` | 96 | 0.3790 | 0.4781 | 0.4810 | 0.4798 | 0.4127 | 0.4912 | `partitioning`'s, at least 0.25: 71; 0: 25 |
| `setcover` | 24 | 0.1887 | 0.7835 | 0.7835 | 0.7771 | 0.8161 | 0.8207 | `binpacking`'s, at least 0.25: 24 |
| `tardiness` | 96 | 0.6449 | 0.9376 | 0.9376 | 0.9378 | 0.6449 | 0.9347 | `binpacking`'s, 0: 96 |

What this shows, on kinds the ends had not seen:

* Ends carry between kinds that share descriptors. `setcover`'s end, deployed on `binpacking`
  without any learning there, scores as high as or higher than what `binpacking`'s own learning
  reaches (0.9875 against 0.9861; above it in 30 of 96 runs and below it in none);
  `binpacking`'s end on `setcover` is +0.033 above `setcover`'s own learning (standard error
  0.018, 24 seeds); on `knapsack`, where the incumbent's own learning gains nothing, the first
  check's best end gains +0.058 (standard error 0.001).
* Where no end applies, the first check says so: its evidence is exactly 0 (the end changes no
  construction) on `tardiness` and almost always on `pmedian` and `jobshop`.
* A good first check does not always mean a good start. On `partitioning` `quadassign`'s end
  beats the incumbent's start in 23 of 24 first checks, and a search from it ends 0.009 below a
  search from the incumbent's start.
* Total CPU of `p_learned` and of `m_learned` against `d1` on the same seeds: 1.065 and 1.068.

**The model** (`rsi6/selfexp/model_g.json`, SHA-256 `25b37565…ed084fd`; `readings/loop.json`):
the seven ends, first those that paid on another kind (`binpacking`'s on `knapsack` and
`setcover`; `partitioning`'s on `knapsack` and `quadassign`; `setcover`'s on `binpacking`;
`quadassign`'s on `partitioning`), then `tardiness`'s, `jobshop`'s, `pmedian`'s; the first check's
threshold 0.25; the gate: keep what was learned if 0.073 + 1.055 pooled - 0.119 held + 0.065
log(1 + rounds) is positive (at five rounds: unless the pooled sign evidence is below about
-0.18).

**The loop's own estimate** (each kind with the gate and the threshold fitted without it, and
with ends that never saw it; from the runs the model was made from, so it is no test):

| kind left out | runs | against the blank procedure (standard error) | against `d1` | blank against `d1` | runs that started at an end |
| --- | --- | --- | --- | --- | --- |
| `binpacking` | 96 | +0.0010 (0.0003) | +0.0010 | +0.0000 | 96 |
| `jobshop` | 96 | +0.0215 (0.0038) | +0.0195 | -0.0020 | 4 |
| `knapsack` | 96 | +0.0480 (0.0022) | +0.0483 | +0.0003 | 88 |
| `partitioning` | 24 | -0.0094 (0.0043) | -0.0094 | +0.0000 | 23 |
| `pmedian` | 96 | +0.0064 (0.0018) | +0.0047 | -0.0017 | 1 |
| `quadassign` | 96 | +0.0105 (0.0068) | +0.0076 | -0.0030 | 71 |
| `setcover` | 24 | +0.0417 (0.0177) | +0.0417 | +0.0000 | 24 |
| `tardiness` | 96 | +0.0002 (0.0002) | +0.0002 | +0.0000 | 0 |
| mean of kinds | | +0.0150 | +0.0142 | -0.0008 | |

## The test (sections B and C of the plan; hosted run 47949546064, run once)

`quadratic`, `projects`, `clique`; deciding seeds 797001 to 797096, confirmation seeds 797101 to
797196; six learners in alternating blocks on each of twelve runners; 3,456 runs, none failed
(`records/hidden_*.json`). Mean acquired score:

| learner | deciding: `quadratic` | `projects` | `clique` | mean of kinds | confirmation: `quadratic` | `projects` | `clique` | mean of kinds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| untrained | 0.7058 | 0.9758 | 0.6030 | | 0.7032 | 0.9755 | 0.6057 | |
| `d1`, the incumbent | 0.8970 | 0.9770 | 0.7312 | 0.8684 | 0.9081 | 0.9768 | 0.7365 | 0.8738 |
| `se0`, blank | 0.8984 | 0.9764 | 0.7346 | 0.8698 | 0.9067 | 0.9757 | 0.7309 | 0.8711 |
| `segg`, the model without its ends | 0.8983 | 0.9772 | 0.7446 | 0.8733 | 0.9088 | 0.9769 | 0.7427 | 0.8761 |
| `seg`, the model | 0.8975 | 0.9757 | 0.7472 | 0.8735 | 0.9044 | 0.9760 | 0.7383 | 0.8729 |
| `ss0`, the self-model of 2026-12-07 | 0.8992 | 0.9761 | 0.7308 | 0.8687 | 0.9009 | 0.9766 | 0.7251 | 0.8676 |
| `ssa`, that model corrected | 0.9022 | 0.9765 | 0.7386 | 0.8724 | 0.8947 | 0.9762 | 0.7326 | 0.8678 |

The readings, by the rule of P3.3 unchanged (`readings/*.json`; mean change of the acquired
score over the kinds, two-sided sign-flip p with the kinds as groups, CPU ratio):

| comparison | deciding | confirmation | CPU ratio | by the plan |
| --- | --- | --- | --- | --- |
| **T1**, `seg` against `se0`: the corrected model transfers | +0.0037 (p 0.113) | +0.0018 (p 0.406) | 0.96, 0.98 | **not supported** |
| T2, `seg` against `d1` | +0.0051 (p 0.038) | -0.0009 (p 0.617) | 1.02, 0.98 | not supported |
| `se0` against `d1` | +0.0014 (p 0.424) | -0.0027 (p 0.125) | 1.07, 1.01 | reported |
| `segg` against `se0`: the gate alone | +0.0036 (p 0.0012) | +0.0050 (p 0.0001) | 0.92, 0.95 | reported; decides nothing |
| P3.4, `ssa` against `ss0` | +0.0037 (p 0.307) | +0.0003 (p 0.941) | 0.96, 0.94 | not supported |

Per kind, T1: `clique` +0.0126 and +0.0074, `projects` -0.0007 and +0.0003, `quadratic` -0.0009
and -0.0024.

Beside the plan's readings, from the same records (descriptions; `seg` against `segg` was not
named in the plan):

* **Where the gate's change comes from.** `segg` and `se0` make the same search and differ only
  in what they keep. They differ in 1 run of 96 on `quadratic`, in about 50 on `projects` and in
  7 and 10 on `clique`. On `clique` those few runs are worth +0.010 and +0.012 on the kind's
  mean: the incumbent's rule there drops what was learned in runs where it is worth more than
  +0.1 on average. On `projects` fifty changed decisions add +0.001.
* **What the ends did.** `seg` against `segg`: +0.0001 (p 0.95) and -0.0032 (p 0.024); per kind
  on the second panel -0.0044 (`quadratic`), -0.0008 (`projects`), -0.0044 (`clique`). The two
  differ in about half of the runs, so the first check found ends that change a construction on
  these kinds, and trying or believing them did not pay. `dev_llm_eval` does not keep a
  learner's report, so which ends were believed there is not in the records.
* **The blank learner is the incumbent** within noise (+0.0014, -0.0027), as intended; against
  the incumbent the gate alone is +0.0049 (p 0.0008) and +0.0023 (p 0.031).
* **P3.4.** `ss0` and `ssa` against `d1`: +0.0003 and +0.0040 on the first panel, -0.0063 and
  -0.0060 on the second.

## What this says, and what it does not

* The reading taken at the start holds in a sharper form. What the learner learned about *its
  own evidence* (when to believe what it learned) carried to kinds it had not seen, with a small
  effect that is hard to attribute to chance. What it learned about *where its weights end*
  carried between kinds that share the descriptors its learning moves (`binpacking`, `setcover`
  and `knapsack`; `partitioning` and `quadassign`), and not to three kinds outside those groups.
* It does not say that the gate should be adopted. Its size is at the margin against the blank
  learner and below it against the incumbent on the second panel, and the comparison was fixed
  as descriptive.
* It does not say that ends cannot carry further. The model had seven ends from eight kinds.
  Whether a kind outside the groups it has seen can be reached is the open question. The first
  check is not free: on the development kinds a check that was not believed cost 0.001 on
  average (`p_learned` against `learned`), and on the test's kinds the ends as a whole were worth
  +0.0001 and -0.0032.
* The loop's own estimate was +0.015, three times the margin; the test gave +0.004 and +0.002.
  An estimate made by leaving out, one at a time, kinds the design was made on was not a measure
  of what happens on kinds nobody had looked at.

## Where the runs were made

Hosted runners: generation 1 on branch `rsi6/run-llm-g1-s1` (run 47931591873, 16 jobs),
generation 2 and the test on `rsi6/run-llm-g1-gate` (runs 47941718986, 20 jobs, and 47949546064,
12 jobs). A first push of generation 2 without `setcover` (47941520238) was cancelled while its
jobs were being set up; `PLAN.md` says why. `pmedian`, `setcover` and `tardiness`, whose
publisher does not answer hosted runners, were read from the test workflow's data cache of the
default branch (a step added to `rsi6-runs.yml`); all eight kinds ran hosted. Probes made in the
working session on local seeds before and between the generations are described in `PLAN.md`
and are not committed.

## Files

* `PLAN.md`: the plan, its three changes (each before the runs it governs) and the model named
  before the test.
* `records/gen1_*.json`, `gen2_*.json`: the 3,264 verification runs with their reports.
  `records/hidden_*.json`: the test.
* `readings/loop.json`: how the model was made, and the loop's own estimate.
  `readings/t1_seg_se0.json`, `t2_seg_d1.json`, `se0_d1.json`, `segg_se0.json`,
  `p34_ssa_ss0.json`: the test's readings.
* `rsi6/selfexp/model_g.json`, `model_g_gate.json`: the model, and the model without its ends.

