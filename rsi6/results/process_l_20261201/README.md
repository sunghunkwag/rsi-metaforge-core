# Process L, generation 1: what the runs show (2026-12-03)

Development only. The plan is `PLAN.md`, committed before any run; every change to it is dated in
its last section and was written before the measurement it concerns was looked at. A language
model (three sub-agents of the working session, independent, with no memory of this repository)
proposes modifications of the learner's code in the heterogeneous environments of this package;
a proposal is adopted only by a gate on kinds no proposer was shown or told of. Nothing is
written to the ledger, no reserve or sealed target is touched, and the formal-proof form is not
in this process.

Hosted runs (GitHub-hosted runners): 46646606266 (the incumbent's record on the train kinds),
46778561748 (first submissions), 47011179292 (final submissions), 47013210220 (the gate),
47015300106 (the control of clause (d) on the gate kinds), 47015614728 (the control on the train
kinds); 47009570907 failed twice at fetching data and measured nothing. Records in `records/`; readings by `python -m rsi6.experiments.read_llm_gate` and
`python -m rsi6.experiments.read_llm_null`. Every score of the incumbent and of the nominee
that was measured twice, on two runners, is the same to the last digit (168 runs of each).

## By the plan's rules

**The nominee passes every clause, (d) and both confirmations included, and is adopted by the
plan's rule. The pass of clause (d) is not robust, and what it was written to show, that the
modification acquires more from the training instances, is supported on two of the four kinds
and not on the other two.** What holds without qualification is narrower and is said first.

The nominee is proposer a's final submission, `rsi6/learner/proposed/g1a_s2.py`. The gate kinds
are partitioning, quadratic 0-1, project scheduling and maximum clique; 16 deciding seeds and 16
confirmation seeds; the registered run budget; incumbent and nominee in alternating blocks on one
runner.

| clause | deciding seeds | confirmation seeds |
|---|---|---|
| (a) acquired change and gain change, each at least 0.005 | +0.0296 and +0.0296 | +0.0276 and +0.0276 |
| (a') untrained change not below -0.005 | 0.0000 | 0.0000 |
| (b) 10% point of the gain change above 0 | +0.0228 | +0.0203 |
| (c) CPU at most 1.15 times the incumbent's | 0.89 (3638 s against 4096 s) | 0.87 |
| (d) learned change at least 0.005, its 10% point above 0 | +0.0247, +0.0180 | +0.0214 (needed: above 0) |

No run ended in an error. The nominee's acquired score is above the incumbent's in 50 of the 64
paired runs of the deciding seeds, below in 11 and equal in 3, and the same counts on the
confirmation seeds. While acquiring it spends 54% to 59% of the incumbent's units on three of the four kinds (it caps
its construction steps to stay inside the CPU clause) and as many on project scheduling.

| kind | untrained (both) | acquired: incumbent | nominee | change | on the confirmation seeds |
|---|---|---|---|---|---|
| maximum clique | 0.606 | 0.719 | 0.789 | +0.070 | +0.057 |
| partitioning | 0.608 | 0.863 | 0.894 | +0.032 | +0.038 |
| project scheduling | 0.975 | 0.977 | 0.980 | +0.003 | +0.008 |
| quadratic 0-1 | 0.705 | 0.916 | 0.930 | +0.014 | +0.008 |

## What clause (d) rests on

The proposers were told the clauses, and all three left the untrained answer to the incumbent's
code ("the untrained score cannot move and all of the change is gain", proposer a). The nominee
then answers in another way once it holds a capability. So its gain holds a way of answering
beside what it learned, and clauses (a) to (c) cannot tell them apart. Clause (d) and its control
were written into the plan while the gate was running, before any gate measurement was
downloaded: two learners written by the session (`controls/`) answer the nominee's way with
nothing learned (the starting weights; N0 without the nominee's six further constructions, N6
with them), and the learned part of the nominee is its acquired score minus the better control's.

| kind | untrained | N0 | N6 (read) | nominee acquired | learned: nominee | learned: incumbent (its gain) | learned change |
|---|---|---|---|---|---|---|---|
| maximum clique | 0.606 | 0.609 | 0.697 | 0.789 | +0.092 | +0.113 | -0.021 |
| partitioning | 0.608 | 0.446 | 0.446 | 0.894 | +0.448 | +0.255 | +0.193 |
| project scheduling | 0.975 | 0.975 | 0.975 | 0.980 | +0.005 | +0.002 | +0.003 |
| quadratic 0-1 | 0.705 | 0.709 | 0.796 | 0.930 | +0.134 | +0.210 | -0.076 |

The mean, +0.0247, is partitioning's. There the control answers far **worse** than the untrained
answer (0.446 against 0.608: the nominee's constructor looks at one variable a step, and under
the starting weights that is a poor way to partition a graph), and subtracting a poor answer
makes the learned part large. The clause as written did not foresee a control below the untrained
answer. That is a defect of the clause, found on reading it, and it favours the nominee.

Computed after the look, and therefore no rule (`scripts/beside_d.py`, `records/null_g1_beside.json`):

| what is subtracted from the nominee's acquired score | mean learned change (10% point) | on the confirmation seeds |
|---|---|---|
| the control the plan reads, N6 (clause (d) as written) | +0.025 (+0.018) | +0.021 (+0.013) |
| the other control, N0 (the further constructions counted as learned) | +0.069 (+0.062) | +0.066 (+0.057) |
| per kind, the better of N6 and the untrained answer | **-0.016 (-0.023)** | -0.020 (-0.028) |
| the untrained answer (the gain of clauses (a) and (b)) | +0.030 (+0.023) | +0.028 (+0.020) |

A learner that has learned nothing can always give the untrained answer, and the nominee's own
code does exactly that when its search is refused, so the third row is the baseline the clause
should have had. With it the mean learned change is negative and the clause would fail. By kind,
with that baseline: partitioning +0.032 (+0.038 on the confirmation seeds) and project scheduling
+0.003 (+0.008) are learned, since the nominee's way of answering alone is no better than the
untrained answer there (on partitioning it is worse); maximum clique and quadratic 0-1 are not: the nominee's way of answering with nothing
learned is already +0.091 above the untrained answer on each (further constructions under changed
weights, six of them), and what its learned weights add on top is less than what the incumbent's
add (-0.021 and -0.076; -0.045 and -0.080 on the confirmation seeds). It starts higher there and
ends higher; of the room left to the reference, learning closes about the same share for both
learners (30% against 29%, 66% against 71%).

On the five train kinds, which decide nothing (`records/null_g1_train_reading.json`): of the
nominee's gain change of +0.032, +0.023 is its way of answering with nothing learned and +0.009
is learned (10% point +0.002); learned change by kind: job shop +0.057, knapsack +0.018,
forecasting +0.014, bin packing -0.012, quadratic assignment -0.029.

## What it says

* **Shown:** a language model, given one learner's source and its record on five kinds, wrote a
  modification that answers better on four kinds it was not shown, on two sets of seeds, at the
  same unit budgets, with less CPU and half the units of acquisition. That is a validated
  modification whose mechanism is on no designer's list: every earlier one in this package chose
  among fields its designer had written down.
* **Not shown:** that the modification is better at **acquiring**. On two hidden kinds it is; on
  the two where the change is largest in clause (d)'s other direction, the improvement is a way
  of answering that needs nothing from the training instances beyond the decision to use it. The
  hypothesis's first half is about acquisition. By the plan's clauses it holds for this step; the
  session does not rest it on this reading.
* **The second half has not been tested.** Nothing here is recursive yet: one proposer made one
  modification. Generation 2 is the plan's test of whether what that proposer left for the next
  one makes the next modification better.
* The gain as this package measures it, acquired minus untrained, can be raised by keeping a
  better way of answering out of the untrained answer. The modification adopted before this one
  (process d's) changed a field of one learner whose two answers run the same code with different
  weights; a process in which code is proposed has no such guarantee, and its gate has to measure
  what is learned against the learner's own best answer with nothing learned.

## The train kinds (shown to the proposers), 8 seeds, change against the incumbent

Mean change of the acquired score and of the gain (they are equal: no proposal moved the untrained
score), the 10% point of the gain change, and CPU as a multiple of the incumbent's.

| proposer | first submission | final submission | 10% point (final) | CPU (final) |
|---|---|---|---|---|
| a | +0.0340 | **+0.0322** | +0.0248 | 0.52 |
| b | +0.0204 | +0.0248 | +0.0192 | 0.58 |
| c | +0.0082 | +0.0063 | -0.0018 | 0.58 |

By kind, final submissions (acquired score; the incumbent's is 0.986, 0.849, 0.500, 0.843, 0.925):

| proposer | bin packing | job shop | quadratic assignment | knapsack | forecasting |
|---|---|---|---|---|---|
| a | 0.987 | 0.906 | 0.552 | 0.880 | 0.939 |
| b | 0.987 | 0.913 | 0.505 | 0.885 | 0.939 |
| c | 0.985 | 0.883 | 0.493 | 0.858 | 0.916 |

The rule took the largest min(acquired change, gain change) with (a') and (c) holding: proposer
a's. The one round of feedback moved the three by -0.002, +0.004 and -0.002 and changed no rank.

## What the proposers changed

All three wrote a subclass of the incumbent (940 to 1050 lines), and all three found the same
faults in it from its record: its check of a learned policy is a majority among four held-back
problems and refuses good policies (half the seeds of job shop, seven of eight of knapsack); its
prediction fit is refused every time on forecasting; it never uses a capability on a problem that
comes with a known answer.

* **a** (the nominee): constructions that look at one variable a step at a quarter of the units;
  policies compared under a shared seed, so that none wins by the luck of a tie; candidates that
  change about six weights, each with its opposite; every move confirmed on all fit problems;
  acceptance over all training problems together; a second policy; a trial on the training
  instances that decides whether a new problem gets further constructions; a second prediction
  model chosen by leaving problems out.
* **b**: a portfolio of up to six policies, acceptance by one standard error, descriptors of a
  variable from its rows, a family of per-instance predictors.
* **c**: a smaller step and random subsets of the weights in the incumbent's search, acceptance
  by mean relative change, and a larger family of predictors that lost on the real series.

What each returned is under `proposals/g1/<proposer>/` as it was: both submissions, the audits,
what it was sent, its notes, tools, reports, and the brief it leaves for the next improver.
Proposer a's brief hands the split on as advice ("the untrained path can be left to the parent
class ... then every change is gain, and test (a') cannot fail").

## What went wrong on the way, and what limits the reading

* **The gate could be passed without acquiring more**, as above. The session wrote the clauses;
  the hand reading of the nominee (`proposals/g1/nominee_audit.md`) noted that the untrained path
  calls the incumbent's code and did not see what followed from it until the control was written.
* **The gate holds no prediction kind.** The publisher of three of the four planned gate kinds
  (`people.brunel.ac.uk`) stopped answering, and the gate set and the test set changed places
  before any nominee existed. The one prediction kind among the eight hidden ones went to the
  test set with that. What the nominee changed in the prediction form was measured on
  forecasting only, a train kind.
* **One hidden name leaked to all three proposers.** The automatic audit refuses an identifier
  that holds a hidden category's name, and so told each of them that the word for a grid of rows
  and columns names one. It is in neither the gate nor the test set.
* **The proposer knows these benchmarks.** Proposer b named made-up layouts of its own test bed
  after families it was never shown ("colouring", "routing", "regress"). The audit and the hidden
  kinds limit what that knowledge can do and do not remove it: a general method a model writes
  may be one it knows to suit these families. The nominee is proposer a's; its constants and
  branches were read by hand and none identifies a family.
* **Usage limits shaped the protocol.** The session's limit stopped all three proposers before
  their first submissions and stopped the session for a day after them; the plan's two rounds of
  feedback became one, recorded before the first measurement was looked at.
* Every kind here has been used in development by earlier learners. Proposals cannot be
  reproduced by the workflows, only re-measured. Three proposers are a small sample of a model
  whose outputs vary: on the train kinds they ranged from +0.006 to +0.032 from the same brief.
* A red job of the continuous tests (`Fetch the published benchmark data`) is the publisher of
  the vehicle-routing instances not answering since 2026-11-28; it is not this process's.

Nothing here is registered, and nothing here is evidence about artificial general intelligence.

# Process L, generation 2, arm A: what the runs show (2026-12-07)

Development only, by the plan and its changes of 2026-12-03 (`PLAN.md`). The work of this
generation was done by a working session on the Owner's instruction 30 (`rsi6/OWNER_DIRECTIVE.md`).

**By the plan's rules generation 2 adopts nothing.** Arm A's nominee answers better than the
incumbent on the train kinds by +0.071, and on the four gate kinds, which no proposer was shown or
told of, by +0.0039 on the deciding seeds and +0.0032 on the confirmation seeds, below the 0.005 of
clause (a). So the second half does not hold for this step, and arm B is not run.

## The proposals

Three sub-agents, each handed a copy of the folder that matches `proposals/g2/handed_arm_a.json`
file by file (the incumbent `g1a_s2`, its record and controls on the train kinds, the brief and tools
proposer a of generation 1 left, the note `note_g2.md`), returned one submission each
(`proposals/g2/LAUNCH.md`). All three pass the audit (`proposals/g2/a_audit.md`).

Without seeing each other, the three wrote the same mechanism: on the training instances, fit each
cost total exactly as a combination of a small library of generic terms built from the arrays a view
exposes (costs by variable and option, products of variable-by-variable and option-by-option arrays,
same-option pairs, options in use, overloads, the largest load, consecutive positions); keep the fit
only if it survives a check on held-back training instances; on a new instance, search on the model
with no unit spent and keep the result only if one real evaluation confirms it. The hand reading,
written before any measurement, records that the library is what the operations-research literature
writes down for these objectives, that a gain on a kind whose objective is one of them measures the
proposers' knowledge put into a generic form as much as acquisition, and that all three proposers
asked whether a model that could be fitted from a fresh instance alone counts as learned.

## The train kinds (shown to the proposers), 8 seeds, change against the incumbent

Hosted run 47739086509 (`records/train_g2_a.json`, controls in `records/controls_g2_a_train.json`),
no run ended in an error. The learned part is read against each learner's own best answer with
nothing learned (`rsi6/experiments/read_llm_learned.py`).

| proposal | acquired change | learned change (10% point) | untrained change | CPU |
| --- | ---: | ---: | ---: | ---: |
| g2a1 | +0.0605 | +0.0605 (+0.057) | 0.000 | 0.86 |
| g2a2 | **+0.0707** | +0.0707 (+0.067) | 0.000 | 0.84 |
| g2a3 | +0.0606 | +0.0606 (+0.058) | +0.020 | 0.80 |

Nearly all of it is quadratic assignment: the incumbent acquires 0.552 there and the proposals
0.847 to 0.852. Bin packing moves by up to +0.008, job shop by up to +0.007 and knapsack by up to
+0.041 (both g2a2), forecasting not at all. By the rule (the largest min(acquired change, learned change), at
least 0.005, with (a') and (c)) the nominee is **g2a2** (`records/train_g2_a_nominee.json`).

## The gate (four kinds no proposer was shown), 16 + 16 seeds

Hosted run 47740691578 (`records/gate_g2_decide.json`, `records/gate_g2_confirm.json`), the
nominee and the incumbent in alternating blocks on one runner, new seeds (12501-12516 deciding,
12601-12616 confirmation); no run ended in an error.

| | deciding seeds | confirmation seeds |
| --- | ---: | ---: |
| acquired change (clause (a): at least 0.005) | **+0.0039** | +0.0032 |
| untrained change (a') | 0.0000 | 0.0000 |
| 10% point of the gain change | +0.0013 | +0.0012 |
| CPU against the incumbent (c) | 0.94 | 0.93 |

| kind | untrained | incumbent acquired | nominee acquired | change (deciding) | change (confirmation) |
| --- | ---: | ---: | ---: | ---: | ---: |
| partitioning | 0.608 | 0.895 | 0.883 | -0.013 | -0.013 |
| quadratic 0-1 | 0.696 | 0.934 | 0.957 | +0.023 | +0.025 |
| project scheduling | 0.974 | 0.982 | 0.982 | +0.000 | -0.000 |
| maximum clique | 0.601 | 0.780 | 0.785 | +0.005 | +0.001 |

The learned part is each learner's acquired score less its own best answer with nothing learned,
from the controls `g1a_s2_n0`, `g1a_s2_n6`, `g2a2_n0`, `g2a2_n6`, measured in jobs of their own of
the same run on the same seeds (`records/gate_g2_decide_controls.json`,
`records/gate_g2_confirm_controls.json`, 256 runs each, no run ended in an error) and read in
`records/gate_g2_decide_learned.json` and `records/gate_g2_confirm_learned.json`, the sources
chosen on the deciding seeds. On every instance of both sets of seeds the nominee's controls answer
exactly as the incumbent's: with nothing learned the nominee has no model and answers the
incumbent's way. Both are therefore read against the same answer, and on every kind the learned
change equals the acquired change.

| | deciding seeds | confirmation seeds |
| --- | ---: | ---: |
| learned change (clause (a): at least 0.005) | **+0.0039** | +0.0032 |
| its 10% point (clause (b): above 0) | +0.0013 | +0.0012 |
| learned part, incumbent / nominee | 0.127 / 0.131 | 0.129 / 0.132 |

The best answer with nothing learned is N6 on maximum clique and quadratic 0-1, N0 on project
scheduling (where N0 and N6 tie, just above the untrained answer), and the untrained answer on
graph partitioning, where both controls answer worse than it (0.446 and 0.448 against 0.608).
Clause (a) fails on the learned change as it does on the acquired change.

## What it says

* **Not adopted.** Clause (a) fails on the deciding seeds, on the acquired change and on the
  learned change alike; nothing else is needed to decide.
  Generation 2 adopts nothing, the second half does not hold for this step, and by the plan arm B
  is not run.
* **What did not carry.** On the train kinds the nominee's gain was one kind, quadratic
  assignment, whose objective is a product of a flow and a distance array: exactly a term of the
  proposers' library. On the hidden kinds the nominee gains where the objective is such a sum of
  pairs (quadratic 0-1, +0.023 and +0.025) and loses 0.013 on graph partitioning on both sets of
  seeds; why it loses there was not measured. A method written from knowledge of the train kinds'
  objectives did not carry by that knowledge alone to kinds whose objectives differ.
* **The second half is still untested.** No generation of process L has yet adopted two steps, so
  whether what one proposer leaves makes the next modification better has not been measured.
* Three proposers from one brief wrote the same mechanism; on the train kinds they ranged from
  +0.060 to +0.071. A sample of three does not show what other briefs would make.

Nothing here is registered, and nothing here is evidence about artificial general intelligence.
