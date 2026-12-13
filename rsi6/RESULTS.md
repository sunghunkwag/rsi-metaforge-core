# RSI-6: results of the rounds of self-modification

Every number here is printed by `python -m rsi6.experiments.report` from the ledger
(`rsi6/ledger/main.jsonl`, hash-chained). The registration is `rsi6/registry/registration.json`,
written to the ledger before the first round. The test on the sealed target categories has not
been run yet: this document covers the rounds of self-modification only. The first sections are
about the two registered rounds (first design of the learner), the section near the end about
the continued process (second design).

## What missed, and what did not go as designed

* **Nothing was adopted.** Four nominees went to a gate (the learner's own and the random
  proposer's, in two rounds). None passed. All three lineages end at generation 0, so the
  registered primary comparison (final self version against generation 0 on the targets) has
  nothing to compare.
* **Prediction R4 missed.** It said the random proposer would do at least as well as the learner
  at improving the learner on the source pool in at least one round. In both rounds the
  learner's search found the better version there (0.0224 against 0.0162, and 0.0246 against
  0.0154). On the adoption sets, which decide, neither was better than generation 0.
* **The registered run stopped once with an error**, in the gate of round 2, at the first run
  of the learner on knapsack and regression: problems of one environment had different numbers
  of attribute columns. No record of those environments existed. The two adapters now present
  every problem in one layout (zero columns for absent constraints or variables, which is
  exact), and the kernel checks the layout before the learner is called. The learner was not
  changed. Record: `registry/corrections.json`; audit: `audit/layout_correction_20261112/`.
* **The second audit of that correction did not finish.** One auditor passed it with findings
  (fixed). The other was stopped by the session's usage limit before it reported; its working
  files show that it had repeated all 1,192 recorded runs with the corrected code, every one
  identical to its record. It gave no verdict.
* **The gate and confirmation runs of round 2 were measured on a loaded machine** (the second
  auditor's processes were running). Scores do not depend on load; measured CPU-seconds may.
* **Five of the 24 fresh laws of regression are mis-scaled by the frozen learner** (its test for
  a constant target is absolute). The regression numbers of round 2 have to be read with this.

## What was measured

Scores are on fresh instances: instances from published groups the learner was not trained on.
`untrained` is the learner without acquisition, `acquired` after it, `gain` the difference.

**Generation 0 on every category** (all its recorded runs):

| category | role | untrained | acquired | gain | threshold | runs that kept what they learned | rounds of learning |
|---|---|---|---|---|---|---|---|
| bin packing | source | 0.9283 | 0.9836 | +0.0553 | 0.980 | 1.00 | 1.0 |
| job shop | source | 0.8130 | 0.8488 | +0.0357 | 0.850 | 0.50 | 8.0 |
| forecasting | source | 0.9378 | 0.9378 | 0.0000 | 0.938 | 0.00 | 1.0 |
| quadratic assignment | adoption 1 | 0.3599 | 0.4243 | +0.0644 | 0.900 | 0.71 | 1.9 |
| p-median | adoption 1 | 0.6883 | 0.6900 | +0.0018 | 0.950 | 0.50 | 1.1 |
| knapsack | adoption 2 | 0.8411 | 0.8411 | 0.0000 | 0.970 | 0.00 | 2.8 |
| regression | adoption 2 | 0.4085 | 0.4101 | +0.0016 | 0.999 | 0.08 | 1.0 |

Generation 0 gains on three of seven categories and reaches its threshold on one (bin packing;
job shop is at the threshold within noise). On the four categories it was not developed on it
gains on one.

**The rounds.** `source pool` is what the search measured for its nominee; the gate decides on
the deciding half of the fresh instances of two categories no earlier round used; the
confirmation is the other half, with other seeds. The value is the smaller of the mean change
of the acquired score and the mean change of the gain.

| round | improver | candidates | nominee, source pool | gate | confirmation | adopted |
|---|---|---|---|---|---|---|
| 1 | learner (generation 0) | 42 | +0.0224 | −0.0023 | −0.1367 | no |
| 1 | random proposer | 41 | +0.0162 | +0.0098 (lower bound −0.0030) | +0.0129 | no |
| 2 | learner (generation 0) | 37 | +0.0246 | −0.0563 | −0.0095 | no |
| 2 | random proposer | 35 | +0.0154 | 0.0000 | 0.0000 | no |

Round 1 was gated on quadratic assignment and p-median, round 2 on knapsack and regression.
The fixed-improver lineage is identical to the self lineage in both rounds, because nothing was
adopted.

**Why the nominees did not carry over** (computed per search from its runs):

* The searches did not rank noise. The improvement of a candidate measured with one seed and
  with the other correlate at 0.75 and 0.94 over the learner's candidates (0.10 and 0.09 for the
  random proposer's single-field changes, most of which change little).
* The effects are specific to a category. Over the candidates of a search, the change of the
  acquired score in one category is nearly uncorrelated with the change in another: mean
  correlation −0.002, −0.21, +0.018, +0.062 in the four searches. No candidate improved bin
  packing or forecasting. Job shop improved under 76% and 92% of the learner's candidates.
* So the nominee of round 1 was a setting for job shop (job shop +0.07, bin packing −0.005,
  forecasting 0) and lowered the untrained score on quadratic assignment. The nominee of round
  2, found on five categories, improved two of them and harmed none there, and lost on both new
  categories (regression −0.104).

**Replay.** Every search can be played again from the ledger alone
(`python -m rsi6.experiments.replay`): all eight replay identically, candidate by candidate.
`results/candidates.json` holds the version record of every candidate.

## What was predicted

| | prediction | outcome |
|---|---|---|
| R1 | round 1: the self search finds a version that improves the source pool | held (0.0224) |
| R2 | round 1: the self nominee is not adopted | held |
| R3 | the self lineage adopts at most one version in two rounds | held (none) |
| R4 | the random proposer does at least as well as the learner on the source pool in one round | **missed** |
| R5 to R8 | about the target test | not scored: the test has not been run |

## What limits the result

1. **The budget gives generation 0 almost no learning.** At the registered training budget it
   gets 1.0, 1.1, 1.9 and 2.8 rounds of its population search on bin packing, p-median,
   quadratic assignment and knapsack, and 8.0 on job shop (the prediction form fits once by
   construction). With one round, what it acquires is the best of sixteen random variations of
   its prior.
2. **Its own check discards most of what it learns** where learning is weak: on knapsack,
   forecasting and regression it kept nothing.
3. **Improvements of this learner, in the space it can search, do not generalise across
   categories.** This is the measured answer of these two rounds to the hypothesis: the
   modifications the improver found were tunings to the categories it saw.
4. **The space of modifications is a closed list.** A version is 38 fields written by the
   experimenter. The improver chooses among their values; it cannot write a mechanism that is
   not on the list. Two independent design reviews named this before the run, and nothing in
   the run speaks against them.
5. **The improver depends on its own version only weakly**: through the fields of its
   answer-editing function. A version adopted for better acquisition changes the improver only
   if it touches those fields.

## What is not claimed

* No recursive self-improvement was observed: nothing was adopted.
* The thresholds are operating points chosen before the runs, not external facts, except where
  the environment's text says otherwise.
* Nothing is claimed about categories of other kinds (proof, planning, software, judgement):
  they are not in the experiment.
* No language model is called by any code of the experiment (amendment A1 of the constitution
  is not enacted). No third-party code is executed.
* Nothing here is evidence about artificial general intelligence.

## What happened next

Amendment 1 kept the targets sealed until the improvement process is complete. Amendment 2
registered the continued process: a second design of the learner, written by the experimenter
from the findings above (one descriptor at a time, descriptors built from existing ones, a
proposal distribution and plans relative to the budget as version fields), searches that count
breadth across categories, a gate on the third adoption set, and one target test that covers
both processes, with an arm that gives the first design the measured CPU of the second. Its
round is reported below. Both processes are now frozen; the target adapters are being built
and audited by independent agents, and the target test follows.

## The continued process: round b1 (amendment 2)

Generation 0 here is the second design of the learner, written by the experimenter. What is
tested is whether versions the system finds for itself pass a gate on categories it has not
seen. Registration: `registry/registration_b.json`. Round b1 searched the pool of seven
categories and was gated on graph partitioning and set covering, whose adapters were built and
audited by independent agents (`audit/adapters_adoption3/`).

**What missed.** Nothing was adopted here either. No registered prediction about the round
missed: B1, B2 and B3 held.

| improver | candidates | nominee, source pool (breadth) | gate | confirmation | adopted |
|---|---|---|---|---|---|
| learner (generation 0, second design) | 26 | +0.0045 | −0.0818 | −0.0176 | no |
| random proposer | 29 | +0.0035 | +0.0097 (lower bound −0.00005) | +0.0137 | no |

* The learner's nominee changed seven fields. At the gate it lost on set covering (acquired
  −0.143) and changed nothing on partitioning (−0.002).
* The random proposer's nominee changed one field (`plan.checks`). It met the margin (+0.0097
  against 0.005) and used less CPU (0.89), and failed the third condition by a hair: the lower
  bound of the gain interval was −0.00005. On the confirmation half it was +0.0137. The rule
  was registered before the round and is applied as written. The same thing happened in round
  1: the random proposer's single change came closest (+0.0098, lower bound −0.0030,
  confirmation +0.0129).
* The self search ranked its candidates above noise (correlation between the two seeds 0.53;
  0.39 for the random proposer). The changes still do not generalise: over the self search's
  candidates the mean correlation between categories is +0.10; knapsack improved under 81% of
  them and quadratic assignment under 62%, bin packing and both prediction categories under
  none.
* Round b2 was not run: the registered rule runs it only after an adoption.

**Generation 0 of the second design on the two gate categories**, its first contact with them
(12 runs each, fresh instances):

| category | untrained | acquired | gain | threshold |
|---|---|---|---|---|
| graph partitioning | 0.6046 | 0.8668 | +0.2622 | 0.900 |
| set covering | 0.1840 | 0.7072 | +0.5232 | 0.950 |

It acquires a large part of both capabilities and reaches neither threshold. This says nothing
yet about the first design on these categories, nor about equal measured CPU; the registered
comparison of the designs is on the sealed targets.

**Post hoc, not registered: the first design on the same two categories.** After the round its
gate categories joined the source pool. Generation 0 of the first design was then run on them
with the budgets and seeds of the gate and of the confirmation (`experiments/posthoc.py`;
recorded in the ledger as post hoc):

| category, half | first design: acquired (CPU-s per run) | second design: acquired (CPU-s per run) |
|---|---|---|
| graph partitioning, deciding half | 0.8652 (148) | 0.8734 (188) |
| graph partitioning, confirming half | 0.8446 (27) | 0.8601 (58) |
| set covering, deciding half | 0.7641 (92) | 0.7723 (262) |
| set covering, confirming half | 0.6765 (75) | 0.6422 (286) |

At equal counted units the two designs acquire the same on these categories (differences
+0.008, +0.016, +0.008, −0.034), and the second spends 1.3 to 3.8 times the CPU. The redesign
bought nothing here that can be seen. The large gains on these two categories belong to both
designs.

**Across the three rounds** the picture is the same: six nominees, none adopted; the two that
came closest were single-field changes proposed at random; every nominee the learner found by
following its own measurements on the pool lost on the new categories.

## Process c (amendment 3): where it stopped

Registration: `registry/registration_c.json` (ledger record 2196). `python -m rsi6.experiments.report`
prints the process from the ledger. Six generations are registered. The ledger holds
generation 1 and most of generation 2 (2,280 runs, 27,506 CPU-seconds); the process was set
aside for the open experiment and has not been taken up again.

**Generation 1** searched on bin packing, job shop, quadratic assignment and set covering and
was gated on forecasting, graph partitioning and p-median.

| technique | nominee | gate | lower bound | CPU ratio | confirmation | adopted |
|---|---|---|---|---|---|---|
| single, remeasure, combine (the same nominee) | `model.pop` 16 to 8 | +0.0106 | −0.0077 | 1.00 | +0.0127 | no |
| climb (the learner's own search over versions) | seven fields | +0.0176 | +0.0066 | 1.00 | +0.0035 | yes |

The adoption is provisional by registration: the categories set aside belong to the pool, and
every generation tests up to four nominees. It is not evidence of improvement on unseen
categories.

**Generation 2** started from the adopted version, searched on bin packing, p-median,
quadratic assignment and graph partitioning, and was to be gated on job shop, knapsack and
set covering. Its climb was run by the adopted version as improver.

| technique | nominee | gate | lower bound | CPU ratio | confirmation | adopted |
|---|---|---|---|---|---|---|
| single, remeasure, combine (the same nominee) | `model.pop` 16 to 8 | +0.0376 | −0.0065 | 0.88 | +0.0178 | no |
| climb | ledger record 4504 | not run | | | | |

So far the process has one adopting generation. Predictions: C1 (at least one provisional
adoption) held; C2 to C5 are not scored, because the process has not ended.

**On a second machine, outside the ledger (2026-11-22;
`results/second_machine_20261122/`).** The 18 recorded incumbent runs of generation 2's gate
were measured again on another machine: all 18 have the recorded scores, per-instance scores,
units and capability digests, and they took 0.78 of the recorded CPU. Scores do not depend on
the machine; CPU-seconds do. A driver started again on another machine would therefore compute
the gate's CPU ratio from two machines, and the registered driver was not continued there.
The gate of the climb's nominee was then computed with the package's rule and no ledger: its
18 gate runs had used at least 2.6 times the incumbent's CPU when nothing else was running,
and at least 4.1 times when they were stopped unfinished; the rule allows 1.15. By the
registered rule the nominee is not adopted whatever its scores, and generation 2 closes with
no adoption. The nominee was found within 1.25 times the current version's CPU on the
categories searched; on the categories it had not seen its cost did not hold. The registered
record of this gate is still to be written.

## The open design and the discovery of its mechanisms (amendment 5)

Registration: `registry/registration_o.json` (written to the ledger before the first run of the
experiment, with the SHA-256 of the 32 files that run; the driver refuses to run when one
differs). Every number in this section is printed by `python -m rsi6.open.report` from the
ledger (`results/open_20261116/report.txt`). The later held-out stage on the sealed categories
has not run; it follows the target test.

**What was tested.** The learner of the open design (design o, `learner/design_o.py`) is a set of
programs of one small vector machine: a score program and a pick program (its representation and
its decisions, over generic sensors of the problem forms) and three programs that form its
learning principle (`init`, `propose`, `update`: how a population of constant vectors is filled
and how fitness turns into new state). Discovery (`open/discovery.py`) edits these programs. The
edit distribution is learned, and in the recursive arm it is learned by the current mechanism's
own learning principle, restarted at every accepted mechanism: what is discovered changes how
the next candidates are generated. The question: does such a system improve its own ability to
discover, measurably, on categories it never saw?

**Arms and controls.** recursive; frozen (generation 0's principle always); uniform (no learning);
shuffled (generation 0's principle learning from permuted values); tune (constants and numbers
only). Two lineages per arm, 6,000 CPU-seconds each, on job shop, knapsack, p-median and
quadratic assignment. Acceptance: screen, promote, confirm on four seeds used for nothing else,
t at least 2.6 (null calibration: about 1% false acceptance per step). Held-out: bin packing,
partitioning, set covering, with every control given the measured CPU of the recursive arm's
final mechanism.

**What missed.** The two predictions that the experiment needed missed. O1 (every recursive
lineage accepts at least one mechanism) and O4 (the recursive arm accepts at least one change of
the learning principle): no lineage of any arm accepted anything. 152 steps of discovery tried
912 candidates and 18 confirmations; none passed. Every final mechanism is generation 0.

| arm | lineages | steps | CPU-s | candidates | confirmations passed | accepted |
|---|---|---|---|---|---|---|
| recursive | 2 | 16, 16 | 6,102, 6,139 | 96, 96 | 0 of 2, 0 of 1 | 0 |
| frozen | 2 | 16, 16 | 6,101, 6,153 | 96, 96 | 0 of 2, 0 of 1 | 0 |
| uniform | 2 | 16, 13 | 6,292, 6,340 | 96, 78 | 0 of 1, 0 of 4 | 0 |
| shuffled | 2 | 14, 17 | 6,062, 6,196 | 84, 102 | 0 of 3, 0 of 1 | 0 |
| tune | 2 | 14, 14 | 6,172, 6,201 | 84, 84 | 0 of 2, 0 of 1 | 0 |

What follows from that, as registered:

* The recursion was never exercised. The swap test did not run.
* On the held-out categories every arm is generation 0, so every registered difference between
  arms is exactly 0 (acquired 0.9124, gain +0.3365, 211.8 CPU-s per run, 18 runs per arm). The
  success condition is not met: E1, E3(a), E3(b) and E3(c) are all false.
* O2, O3 and O5 held (E1 not met; no advantage of the learned discoverer over uniform edits; no
  advantage in the swap test), but they hold because nothing was accepted, not because a
  discovered mechanism was tested and found equal.
* Reference only: generation 0 of the open design against the first design given its CPU,
  +0.0103 (interval -0.0072 to +0.0388; bin packing -0.007, partitioning -0.004, set covering
  +0.043). Not distinguishable from zero.

**What limited discovery** (post hoc and read-only: `open/diagnose.py`, `open/transfer_bound.py`;
outputs in `results/open_20261116/`). None of this is evidence for or against an endpoint.

* The 18 candidates that reached confirmation were worth +0.0080 on the discovery seeds that
  selected them and +0.0000 on the four confirmation seeds that no selection had touched (10 of
  18 positive there). What looked like gains was selection among noise.
* The registered rule accepts a mean difference of about 0.011 over 16 paired runs at the
  measured noise (median confirmation sd 0.017). No candidate was near it.
* Screening does not predict. The correlation between a candidate's value on the screening seed
  and its value on the two other discovery seeds is 0.03 (298 promoted candidates).
* Edits mostly hurt. The 741 screening values that are not exactly zero have mean -0.018 and sd
  0.050, against a one-seed noise of 0.009: the effects of edits are large next to the noise and
  centred below zero.
* The effects of a candidate on different categories are correlated (0.09 to 0.75 after the
  noise correction), and the common part is harm (mean effect -0.001 on job shop, -0.022 on
  knapsack, -0.042 on p-median, -0.008 on quadratic assignment).

So the step that failed is not the learning of the edit distribution, which never got an accepted
mechanism to learn from. It is that almost every edit of the programs makes the learner worse,
and the few that look better on three seeds are not better on four more.

**What followed.** Two attempts on the same question, both on source categories only so far:

* Design q searches over its score and pick programs inside one acquisition, with the measured
  noise in mind (a switch must win on a second batch). At training budget 40 it gained nothing
  over generation 0 of the open design (-0.003 and -0.002; `results/dev_20261116/`).
* Design r (amendment 6, in preparation) carries the record of that inner search from one
  acquisition to the next across categories. Its first development check found why more budget
  made the inner search worse: a batch judged by mean rank takes programs that break a hard
  constraint on some problems. With batches judged hard constraints first, four times the budget
  acquires +0.0125 more instead of -0.0140 less, on the same development seeds
  (`results/dev_r_20261116/`). That is a development result, not evidence; the registered test
  of design r is on four categories no process has used.

  Its second development check, repeated on 2026-11-22 on GitHub-hosted runners
  (`results/dev_r_d2_20261122/`), is negative. Over 24 chains, on a category the chain had
  not met, the learner that carries the relay's memory acquired 0.0078 less than the learner
  that carries nothing (80% interval -0.0147 to -0.0010; negative on each of the three
  left-out categories), and no more than its shuffled placebo (-0.0021). The prior built
  from the memory does not predict what the next acquisition finds useful (prospective
  Spearman +0.04). The rule written before the check stops the registration only if the first
  check is also below its bound, which it is not; so the rule leaves the experiment to be
  registered, and the numbers say that its primary endpoint, this same comparison on the four
  held-out categories, starts below zero. It has not been registered.

## Development: a scan of generation 0, and one change that held on new seeds (2026-11-22)

Not registered, not in the ledger, on the nine categories of the pool only. The record, with the
order in which things were fixed and read, is `results/dev_landscape_20261122/`.

Every registered process of the first design chose a version on some categories and lost on
others. The scan measured what none of them had: generation 0 and each of its single-field
changes on every category of the pool (8 seeds; 4 on partitioning and set covering).

* **What a small scan shows is mostly not there.** With six categories read, leaving each out
  in turn chose `assess.holdback` 0.25 → 0.3 every time, at +0.0197 on the category left out.
  The choice, and the reasons to expect most of that to disappear, were committed before the
  other three categories were read. On 32 new seeds per category (16 on the two heavy ones) it
  kept +0.0030, 5 % point −0.0055: not confirmed.
* **One change held.** `model.batch` 4 → 2 was one of four changes measured beside the choice
  and was above zero. It was then fixed as the choice, with its reading, before a second run
  on seeds nothing had used: +0.0246 over the nine categories (5 % point +0.0154) at 1.04 times
  the CPU; +0.0066 (5 % point +0.0009) with set covering left out. It had been picked on six
  categories and is above zero on the three it was picked without (set covering +0.168 and
  +0.139 in the two runs, partitioning +0.027 and +0.011, knapsack +0.002 and +0.001).
* **Why.** A run of generation 0 gets one to three rounds of learning from the registered
  budget on six of the seven assignment categories and then keeps or drops what it learned as a
  whole (bin packing keeps in 61 of 64 runs, quadratic assignment 54, job shop 49, p-median 19,
  knapsack 2; the gain is exactly 0 when it drops). A batch of 2 at least doubles the rounds at
  the same counted budget. With a batch of 8 the budget allows no round at all on bin packing
  and p-median, and in six runs of eight on quadratic assignment.
* **What it does not show.** The change is carried mostly by one category, as the nominees of
  rounds 1 and 2 were. The statistic by which the continued process ranks candidates in its
  search (amendment 2) puts it at +0.0037, because no category counts there for more than
  +0.01; the registered gate, which decides an adoption, counts the plain mean (a first
  version of this paragraph said the process would not adopt the change: that confused the
  two, see the correction in the record). Two changes that each add rounds
  (`model.batch` 2 with `model.pop` 8) are not better together than the first alone. And one
  changed field is not recursion.

When this section was written no learner had run on a category outside the pool. The Owner's
instruction 18 then opened the test of this change: the next section.

## Process d, generation 1 (amendment 6): the change through the registered gate (2026-11-22)

Registered; in the ledger (records 9373 to 9895); the record is `results/gate_d1_20261122/`.

One nominee, generation 0 with `model.batch` 2, against generation 0, on the four categories
that had been held out since 2026-11-16 (weighted tardiness, quadratic 0-1, project scheduling,
maximum clique), by the registered gate with its rules unchanged, 32 seeds at the gate and 32
at the confirmation. The records that open the categories were committed before anything was
measured; the gate ran in one job on a hosted runner; the returned ledger was verified and a
sample of 32 runs was measured again on the session's machine with identical scores.

| | Gate (deciding half) | Confirmation (other half) | Both halves |
|---|---|---|---|
| quadratic 0-1 | +0.0722 | +0.0381 | +0.0552 (48 runs above, 16 below) |
| weighted tardiness | +0.0032 | +0.0067 | +0.0050 (44 / 20) |
| project scheduling | −0.0002 | −0.0015 | −0.0009 (20 / 26) |
| maximum clique | +0.0030 | −0.0396 | −0.0183 (28 / 35) |
| mean | **+0.0195**, 10 % point +0.0135, CPU 1.04 | **+0.0009** | +0.0102 |

**Passed** by the rule fixed beforehand (the gate's three conditions and a confirmation above
zero), and the version is adopted as generation 1 of process d. It passed narrowly: the
confirmation is above zero by 0.0009, because on that half the gain on quadratic 0-1 is met by
a loss of the same size on maximum clique.

What it is: the first modification of this package to pass a gate on categories that no
search, no development run and no learner had touched; one independently validated step. What
it is not: broad (it rests on one category of four), and recursive. The amendment fixed the
second point before the run: the learner improves versions with its fields `edit.*` only, the
adopted change is not among them, and as an improver the adopted learner is generation 0
exactly. Of the four predictions of the amendment the first was wrong (the gate would not
pass, with a probability of 0.4 given to a pass) and three were right (nothing on the two
ordered categories, at least +0.01 on one of the two unordered ones, CPU between 0.95 and
1.10).

## Development: no second step among single-field changes (2026-11-23)

Not registered; `results/dev_landscape_20261122/G1.md`. The same scan, centred on the adopted
version (generation 0 with `model.batch` 2), on the nine categories of the first scans with new
seeds; what would be done with it was fixed before it ran (`PREDICTION_3.md`).

* The way back (`model.batch` 4, which is generation 0) is 74th of 78 changes, at −0.021: a
  third measurement of the first step, from the other side, with the same sign.
* The five changes of its short list were measured again on 32 new seeds per category (16 on
  the two heavy ones). None has a 5 % point above zero; the largest mean is +0.0015. By the
  rule fixed beforehand there is no second step among single-field changes at this precision.
* One of them, `model.sigma` 0.2, is clearly above the centre on knapsack (14 runs of 32 above,
  1 below) and clearly below it on job shop (8 above, 19 below). What is left to gain is in
  settings that differ by category, which a search over one version for all categories cannot
  hold.

So process d has one generation. A second would need either a modification of another kind
than a single field, or a learner that chooses such settings per category while it acquires.

## The recursion question in development (2026-11-22 to 23)

Not registered; `results/dev_recursion_20261122/`. In the first design a changed learner can be
a better improver only through its fields `edit.*`; the adopted change is not among them. To
ask the question where it can have an answer, the learner's acquisition loop was transcribed
into an improver of versions and run from the adopted version by that version itself, by
generation 0, and by a random proposer, twelve times each at the same counted budget, with the
reading fixed beforehand. No arm produced a next step: the run gives no answer. The record
says why (on a grid of field values the loop stops exploring after a few rounds; a candidate is
measured on two or four runs) and what an answer would take. **No recursion has been
observed, and none could have been by the registered check.**

## Design s in development: one search procedure at two levels (2026-11-23 to 24)

Not registered; `results/design_s_20261124/` (design, the reading fixed before the run, the
tables, the chains). Instruction 19. Design s makes the learner's acquisition one function and
uses the same function, with the fields of the improving version, as the improver of versions;
and it adds two steps that adapt inside a search (`adapt.spread`, `adapt.race`). With the new
fields off it is the first design run by run. Every one of its 324 mechanisms was measured on
eight categories of the pool with 16 seeds (36,864 runs), and chains of self-modification were
then run on those tables from every mechanism, 30 times each, in four assignments of the
categories to discovery, gate and test.

| | Statistic (mean of the folds, after four generations, on test categories) | Mean | 5 % point | Needed |
|---|---|---|---|---|
| A | where the chains end, above their starts | +0.0011 | +0.0009 | mean 0.005 |
| B | improver is the current version, minus improver stays the start | +0.0000 | −0.0000 | 5 % point above 0 |
| C | the search, minus a uniformly drawn nominee with the same gate | +0.0002 | −0.0000 | 5 % point above 0 |

None holds. The gate adopts a nominee of the search in 2 to 9 % of generations and a uniformly
drawn version as often or more; the recursive and the frozen arm differ in 0.08 to 2.2 % of
chains, so the comparison of improvers was hardly exercised; and where every mechanism was
compared as improver from the same incumbents, those that acquire more yield less (rank
correlation −0.28).

What the tables settle, beyond the chains: choosing with every table of seven categories in
hand the best version of the list and scoring it on the eighth gives −0.0070 against the
adopted version (5 % point −0.0143, 95 % point +0.0003) and +0.0029 against generation 0
(−0.0060, +0.0119). Around generation 0 three changes gain and are one gain by three routes,
more rounds in the same budget (`adapt.race` 1 +0.0170, `model.pop` 8 +0.0115, `model.batch` 2
+0.0099); around the adopted version nothing gains (largest +0.0035, standard error 0.0042),
the two new procedures included (+0.0010, +0.0009). A diagnostic run before the design
(`DESIGN.md`) had the adopted version with 16 times the training budget gain about 0.02 on
quadratic assignment and nothing on p-median. **Where the first design stands, what it acquires
is bounded by what the weights of its policy can express; no change of how it searches for
them, by a setting or by a procedure, lifts it, and no improver has a second step to find in
that space.** The registered stage of the design was not run.

## Design t in development: a learner of programs, and three ways to make it improve itself (2026-11-24)

Development only; nothing registered. The account with every table is
`results/design_t_20261124/README.md`.

**What was built.** A different learner, in the prediction form (`learner/design_t.py`): a
capability is at most four passes of small programs over a fresh problem, and a version is
what the learner knows about its own programs: a library it tries first, a memory of programs
with their skill, and a model of its programs that it acquires itself by an ordinary
acquisition on problems made from that memory. Six kinds of prediction problem were added
(three from PMLB, three from the Monash archive). Each reading leaves one kind out, makes
versions from the other kinds of its form, and measures them on the kind left out.

**What missed.** The second half, three times.

* A proposal distribution fitted to what the runs found: nothing on a kind left out (0.6802
  against 0.6821 for generation 0, training budget 40).
* A library made from the learner's own runs: generation 1 gains on the kinds left out
  (unordered +0.018 on average, training budget 12), but a chain whose steps are made from the
  current version's runs ends below a chain whose steps are made from generation 0's runs
  (0.6521 against 0.6775 at generation 3).
* Memory and a model of its own programs: the same order (0.6585 against 0.6829), and the
  recursive chain is no better than its shuffled control (0.6548).

**What held.** The first half, in development: with knowledge made on three kinds, what is
acquired on the fourth rises by +0.044 (regression), +0.043 (friedman), +0.008 (table) and
+0.015 (binary) at a training budget of 12. And one link of the second half: a learner that
carries a library models its own programs more accurately than generation 0 does (rank
correlation with the value of unseen programs 0.68 to 0.74 against 0.57 to 0.63).

**Why nothing follows from that link.** With library and memory equal, the version whose model
the modified learner made acquires +0.0014 more on average than the version whose model
generation 0 made (+0.0060, −0.0005, −0.0003, +0.0004; 48 seeds, three models each). And when
the next programs to evaluate are chosen by a perfect model of their value on the kinds in use,
the library that results covers the kind left out no better than when they are drawn at random
(+0.0015 and −0.0024 unordered, −0.011 ordered). The space of programs is flat: the best
program of one stage is as good as the best of three, and a hundred random draws hold what
carries over. One step exhausts what can be known about it in general.

**What limits these numbers.** Compute was matched in the learner's units (passes), not in CPU;
a stage of the most expensive model costs twelve times the cheapest, and one version used 3.4
times the CPU of generation 0 on one kind. Four kinds per form. No gate.

## Design v in development: a learner that searches, and what it can carry between kinds (2026-11-24)

Development only; nothing registered. The account with every table is
`results/design_v_20261124/README.md`.

**What was built.** A learner whose capability is a search instead of one or two constructions
(`learner/design_v.py`): a greedy construction, then generic moves until the meter of the
problem ends, the moves sharing the units by what each gained per unit. A way to search is six
settings of three levels, 729 ways; every one was measured on the training problems of six
kinds (`experiments/dev_ways.py`).

**What it gives.** More, on some kinds, at the budget of the registrations: knapsack 0.918
against 0.840 for the first design; quadratic assignment 0.371 against 0.472, because the
generic way is the wrong one there (its best way reaches 0.585 on the training problems where
the generic way reaches 0.507; on weighted tardiness 0.452 against 0.267). This is the
designer's change to the learner, not the learner's to itself.

**What missed.** Everything that was to carry from kind to kind.

* A better generic way: there is none. One setting decides (which operators there are), with
  opposite signs in two groups of kinds; the way that is best on the other kinds is 0.081 worse
  than the generic way on a kind left out.
* The settings of the race that acquires, which the improver would share: a race gains what its
  trials buy; a setting good on some kinds is not good on another, and its worth as an acquirer
  says nothing about its worth as an improver (rank correlation +0.03).
* A memory of ways keyed by what a problem looks like: +0.004 on a kind left out (the first
  half, small, for the one pair of kinds that look alike), and a memory made by a learner that
  itself started from memory is no better than one made by generation 0 again (+0.0005 and
  +0.0010 at generations 2 and 3, standard error 0.0017).

**What it says with design t.** In both forms of problem, with effects of very different size,
what a kind needs is found on the kind by the learner as it is; what carries between kinds is
known after one pass; and a version that knows it has nothing further of that sort to find, so
no improver, changed or not, produces a better next step.

## The proof form in development: depth, and a gate (2026-11-28, instruction 21)

Development only; nothing registered, no category with a role touched. The accounts with every
table are `results/dev_proof_depth_20261128/README.md`, `results/dev_proof_gate_20261128/README.md`
and `results/dev_proof_leverage_20261128/README.md`; each plan was committed before its run.

**What was built.** The third form of the protocol (`RESEARCH_PLAN.md`, section 2, C1): the kernel
reads Metamath `set.mm`, pinned by commit and SHA-256, and checks proofs by the rule of the
language (`kernel/metamath.py`; every one of the 1620 human proofs of the pool accepted, every one
of 192 corrupted proofs rejected). A search that knows the language and the statements it is
handed, never a proof (`learner/prover.py`). The pool is the propositional calculus of `set.mm`;
the rest of the database is unread by any search.

**Depth.** One search, 200,000 units per theorem, three libraries. The axioms: 59 of 1619
theorems. The axioms and what the run proved itself: 103. The axioms and the database's
theorems: 953. Each of the 57 theorems the run's own library gained over the axioms rests on a
chain of 4 to 16 of its own theorems; the longest runs `mp2`, `mpd`, `mpi`, `id`, `idALT`,
`pm2.21`, `jarli`, `notnotr`, `con2d`, `con2`, `con2i`, `notnot`, `con1`, `con1i`, `simplim`,
`pm2.5g`, `pm2.5`. By the plan's rules the second step holds (57 such theorems; 30 were needed) and
the first does not (44 more than the axioms; 10% of the pool was needed). In this form a finding
makes later findings reachable, many steps deep, which no mechanism of the other two forms found.

**The gate.** The run's own library proves 98 of the 202 theorems of the first section, 4 of the
190 of the second and 1 of the 1227 after it. The second section begins with the definition of the
biconditional; the theorems that introduce and eliminate it, `impbi` and `biimp`, are not found
at 200,000 units, and nearly everything later depends on them. With the same library and more
units the same search finds both: `impbi` at 211,583, `biimp` at 3,798,041.

**Arm D**, an acquisition that allocates its own budget (B's total; half of each theorem's
allowance banked; on a stall, a retry at four times the units for the failure whose constructs
are most blocked): 122 proved. It finds `impbi` and 15 more theorems of the second section; not
`biimp`, because all 413 retries were made at four times a first attempt: the rule went through the
equally blocked failures one by one instead of going deeper on one. **Arm E** (D with, before each
investment, a probe of what a candidate would unlock if its statement were given): its
development check on the first two sections came out below D (109 against 122). Its probes found
`biimp` once; the investment stopped at half of the bank, one step short; most probes found
nothing. It was not run on the full pool.

**A learned order** (how often the run's own proofs used an assertion, updated after every proof)
proved 93 of the first two sections against B's 102: ordering by past use does not get through
the gate.

**What it says.** The obstacle named at the end of instruction 20 was that nothing carries between
kinds with depth. In the proof form depth is there, measured, and the obstacle becomes a different
one: a gate of a few theorems that the rest depends on, which an acquisition gets through only by
spending in the right place. Where to spend is what a self-modifying acquisition in this form
would have to find for itself. None of this is a modification the system made to itself, and none
of it bears on the hypothesis of the README.

## Design w in development: observers of the search's own proofs (2026-11-29, instruction 22)

Development only; nothing registered, no category with a role touched. The design is
`results/design_w_20261129/DESIGN.md`, the plan (committed and pushed before the runs it reads)
`PLAN.md` beside it, the account with every table `README.md` beside it. One run of each arm, one
machine. The first two sections of the pool were looked at while the design was written.

**What was built.** The search of the proof form with a model of its own accepted proofs
(`learner/design_w.py`). Six observers, each counting one relation between a goal and a candidate
(how far their shapes agree, the candidate's hypotheses, what it leaves open, how recent it is,
its place in the proof, whether it has the goal's rarest constructor): offered, and used. None
sees a name. Their consensus is a cost in bits for every candidate; the search tries the cheapest
first and is bounded by the cost of a proof instead of its depth. The model is the counts,
updated after every accepted proof. A first sketch with observers keyed by names made the search
worse than no model (145 of the first 215 theorems against 173).

**Part 1: through the gate, at arm D's total.** Arm D's bank and retries, with the retry going to
the earliest of the equally blocked failures the bank covers.

| | B | D | nothing learned | observers | C: the database's lemmas |
| --- | ---: | ---: | ---: | ---: | ---: |
| proved, whole pool (1619) | 103 | 122 | 156 | **1016** | 953 |
| after the first section (1417) | 5 | 19 | 3 | **821** | 786 |

Every proof accepted by the checker; the total within the allowance. The run with observers
proves `impbi`, and `biimp` on its fourth retry (6,546,817 units; its retries took 4.6% of the
allowance). After that 983 of its 1016 theorems fall to a first attempt, at a median of 391
units. The same search with nothing learned, the same way to spend and the same units proves 156
and neither theorem of the gate. The library the run builds is 67 of its own theorems deep at
the longest (arm B: 16). The changed choice of the retry alone, with the prover of the form
unchanged, proves 156 of the first two sections against D's 122 and does not prove `biimp`.

What missed in it: 248 of the 324 million units went to retries that did not prove their
theorem, 34 million each into four failures; the rule that chooses a retry is the designer's and
spends badly. The run stops at a second gate, the deductions that chain biconditionals (`bitrd`
and its neighbours, `pm5.74`), which nothing found at 25.6 million units. A unit of this search
costs 12.6 microseconds on the machine of the run, a unit of the prover of the form 4.8: the
arms are matched in units, not in CPU. Both arms were run again on GitHub-hosted runners with every proof
written out: identical to these runs, and the checker alone accepts every one of the 1016 and 156
proofs (`results/design_w_20261129/hosted_repeat.json`).

**Part 2: the two halves, in development.** A generation searches the first section (202
theorems) with the model it is handed, frozen, and makes a model from its own proofs. Each model
is then tested, frozen, on the 1417 theorems after that section, none of whose connectives the
first section contains, with the library of arm C and 20,000 units a theorem.

| model, made by | proved of 1417 |
| --- | ---: |
| none (nothing learned) | 528 |
| none; the prover of the form (reference) | 633 |
| M1: a search with nothing learned | **1077** |
| M2: a search with M1 | 1082 |
| M3: a search with M2 | 1083 |
| MQ: a search with nothing learned and the three generations' budget | 1076 |

*First half: holds in development*, +549 on sections the model never read (29 were needed), and
+444 over the prover of the form at the same units. *Second half: does not hold*: +5 for the
second generation where 15 were needed, +7 over the control with the same total budget. The
second generation proves 54 more theorems of the first section than the first, with a quarter
of the units, and its model is no better for it: six tables of ratios are as good after 265
events as after 387.

**What it says.** The first half of the hypothesis shows in the proof form in development, for
one step, and by a wide margin: a model the search makes of its own proofs, in relations and not
names, takes its own library through the gate and through most of the pool, and carries to
sections it never read. The second half is not there: the model is one step deep. What a second
step would have to change is specific now: the set of observers, and where the units go across
theorems, each made from the system's own record. Neither is built. None of this is registered,
and none of it is recursive self-improvement.

## Design x in development: observers the search chooses, generations that reach further (2026-11-29, instruction 23)

Development only; nothing registered, no category with a role touched. The design is
`results/design_x_20261129/DESIGN.md`, the plan (committed and pushed before the runs) `PLAN.md`,
the account `README.md`, the reading by a reader committed before any record `reading.json`.
One run of each, one machine.

**What was built.** Design w's search with a different model and a different source of data
(`learner/design_x.py`). The model is a conditional logit over *observers*, each one relation
between a goal and a candidate or a pair of them (95 in the grammar, none a name); which observers
it has is decided by its improver from the search's own record, one at a time, by what raises the
likelihood of held-out proofs. A generation goes through the first three sections (850 theorems)
with its own library, arm D's allowance and the model it was handed, frozen, so that how far it
gets depends on that model; its model is made from what it reached. The test is the 769 theorems
from "Logical disjunction" on, with arm C's library, at 20,000 and at 100,000 units a theorem.

| generation | searched with | proved of 850 | per section | the gate |
| --- | --- | ---: | --- | --- |
| 1 | nothing learned | 155 | 153, 2, 0 | neither |
| 2 | M1 | 235 | 199, 36, 0 | `impbi` |
| 3 | M2 | **672** | 201, 112, 359 | both |
| Q | nothing learned, three times the allowance | 155 | 153, 2, 0 | neither |

| test | T0 | the prover of the form | T1 | T2 | T3 | TQ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 20,000 units | 166 | 356 | 574 | 586 | **596** | 574 |
| 100,000 units | 396 | 422 | 628 | **648** | 645 | 628 |

*First half: holds* at both budgets (+408 and +232, none lost; 16 were needed). *Second half: not
shown.* The second model beats the first (+12 and +20, more gained than lost) and the third beats
the control (+22 and +17); at 20,000 units every part of the plan's second half holds. At 100,000
units the third model proves 3 fewer than the second, and the plan asked for both budgets. The
control's record makes exactly M1: three times the allowance with nothing learned buys no
theorem.

**What it says.** For the first time in this package a mechanism's reach compounds over
generations: each model takes the next generation further into the same train part (155, 235,
672), and the second model it makes is better than the first on sections none of them read. The
third does not turn its larger record into a better model at the deeper budget. A check made
after the reading, on the train record only, points at the improver: it judges observers on folds
of theorems that share their sections, so it admits observers that help inside a section and not
across sections, and it cannot drop one it inherited (M3's 30 observers predict a held-out section
worse than M2's 21). Design y changes that.

## Designs y, z and k in development: three improvers for the third step (2026-11-29, instruction 23)

Development only, each with a plan committed and pushed before its runs
(`results/design_{y,z,k}_20261129/`). Each changes only design x's improver; everything else —
the train part, the bank, the frozen model of a generation, the tests and their rules — is
design x's. The searches of design x's three generations were run again to keep their events: the
first identical row for row, the second and third proving the same theorems with the same units
(one retry one unit shorter, from handing on the model as its record stores it).

| design | what its improver does differently | M2 at 20,000 / 100,000 units | M3 at 20,000 / 100,000 units |
| --- | --- | --- | --- |
| x | (two folds of theorems; additions only) | 586 / 648 | 596 / **645** |
| y | judges observers by whether a model fitted on earlier kinds of the record predicts a later kind; removes what does not carry | **567 / 611** | 573 / 656 |
| z | y's rule only for kinds the record has proved at least half of | x's | 591 / **646** |
| k | z, with every kind of the record weighed alike | x's | **584 / 642** |

T1 is 574 / 628 and TQ the same (the control's record makes M1). The plan's second half needs T2
at least 8 above T1, T3 not below T2, T3 at least 8 above TQ, at both budgets. **None of the four
shows it.** Design y fails at its second model: judged on 110 events from the 36 equivalence
theorems that do not need the gate, its improver removed the observers that carried best, and
its third generation did not pass the gate. Designs x, z and k share design x's first two models,
which hold the first two parts at both budgets (+12 and +20 over M1); their third models, made
from one record by three improvers, prove 2 to 6 fewer test theorems than the second at 100,000
units.

**What the records say about why.** The third generation's record is three times the second's,
and 900 of its 1642 events come from one kind, most of them easy (643 of its 672 theorems fall to
a first attempt). Every third model makes the proofs both models find cheaper (median 97 to 104
units against 150) and loses a few of the hardest theorems, near the end of the budget, in the
sections furthest from the train part. Between two models of similar quality the test's count at
one budget moves by tens of theorems with small changes of the model (design y's two small models:
611 and 656 at 100,000 units); the plan's threshold of 8 is below that. And sharpness is a
property of the budget: design y's third model, with eight observers, is the best of all at
100,000 units and below the first model at 20,000; no improver here chooses how sharp to be for
the budget it will be searched with.

**What it says.** In development: the reach compounds (155, 235, 672), the first half holds at
both budgets, and one step of the second half holds at both budgets; a further step does not,
under any of three improvers. Five designs have now read the same test part, and the first two
models of designs z and k were chosen knowing their tests: a further development reading on it
cannot tell a mechanism from a fork. What would decide is a registered test on sections no search
has read, which is the Owner's decision.

## Design x in predicate calculus, in development: both halves (2026-11-30, instruction 24)

Development only; nothing registered. The Owner chose to extend the proof form to predicate
calculus and test there (instruction 24); the sections for development and those kept for a
registered test were fixed before any search read them. The search was extended to the typed
language of `set.mm` (`learner/typed.py`: setvar and class variables, distinct-variable
conditions; the kernel's parser now respects variable types, which changes nothing in the pool),
and design x was moved there unchanged in what it learns and how. Plan committed and pushed before
the runs: `results/design_p_20261129/PLAN.md`; account `README.md` beside it.

Train part: Tarski's system S2 (354 theorems), each generation with its own library, the pool's
statements and design x's bank at half its allowance. Test part: the auxiliary axiom schemes and
uniqueness (504 theorems), every earlier statement as library.

| | generation 1 | generation 2 | generation 3 | Q (3 × the allowance, nothing learned) |
| --- | ---: | ---: | ---: | ---: |
| proved of the train part's 354 | 36 | 75 | **124** | 37 |

| test | T0 | T1 | T2 | T3 | TQ |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20,000 units | 71 | 235 | 277 | **306** | 250 |
| 100,000 units | 122 | 271 | 316 | **333** | 281 |

*First half: holds* (+164 and +149; 11 were needed). *Second half: holds* at both budgets: T2 −
T1 +42 and +45, T3 − T2 +29 and +17, T3 − TQ +56 and +52 (6 were needed; more gained than lost
each time). Every proof accepted by the checker; none uses a kept assertion.

**What it says.** For the first time in this package both halves of the hypothesis show in
development, for three generations, on sections no design had read: each model takes the next
generation further into its train part (36, 75, 124), and each is better than the last on sections
none of them read, by more than one generation with the chain's whole compute makes it. In the
propositional pool the same mechanism made one step and stopped; here the train part has room the
first generation does not cover (124 of 354 after three), and each generation's new proofs are of
new axiom schemes. Matched in units, not in CPU (a unit with a model costs about ten times one
without); the bank's retries prove nothing here; the kernel refuses many proofs the typed search
finds before it accepts one. A registered test on the kept sections is what would decide; it is
the Owner's decision.

## Amendment 7: the registered test in the proof form (2026-11-30, instructions 24 and 25)

**Registered; recorded in the ledger.** Amendment 7 (`registry/amendment_7.json`) was recorded in
the ledger (record 9896) before any of its sections was opened: design x's four models from
predicate calculus, fixed by the digests of their states, and the same search with nothing
learned, on the 1178 theorems of `set.mm` kept for it — "Other axiomatizations related to classical
propositional calculus" (158), "Other axiomatizations related to classical predicate calculus"
(45), and set theory from "Elementary properties of class abstractions" through "Proper
substitution of classes for sets into classes" (975) — one attempt each, every earlier statement as
library, at 20,000 and 100,000 units, with the rules of the development plans. Twenty jobs on
GitHub-hosted runners; `experiments/test_proof_registered.py record` checked every output and every
proof again with the kernel alone, then wrote the counts (records 9897 to 9906) and the reading
(record 9907). Account: `results/registered_proof_7_20261130/README.md`.

| test | T0, nothing learned | T1 | T2 | T3 | TQ |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20,000 units | 186 | 596 | 679 | **716** | 610 |
| 100,000 units | 309 | 679 | 757 | **779** | 696 |

*First half: holds* (+410 and +370; 24 were needed). *Second half: holds* at both budgets: T2 − T1
+83 and +78 (12 were needed), T3 − T2 +37 and +22, T3 − TQ +106 and +83, more gained than lost
each time. The registration had predicted the first half and called the second as likely to fail
as to hold. Most of the gain is on set theory (at 20,000 units 439, 519, 548 of its 975); the
alternative propositional axiomatizations rise a little with each model; the 45 predicate theorems
are level.

**What it says.** One registered test shows both halves of the hypothesis of the README for three
generations of one mechanism, in one form: a search whose model's form is chosen from its own
record, in generations that each reach further into a train part with their own library, makes
models each better than the last at acquiring theorems of kinds none of them read, by more than one
generation given the chain's whole budget. **What it does not say**: nothing about the reserves and
sealed targets of the original registration (benchmark families of operations research and
prediction), which remain closed; nothing about recursion beyond three generations; nothing about a
mechanism whose primitives and way to spend are its own (they are its designer's); and nothing about
artificial general intelligence. Matched in units, not in CPU (with a model a test costs about 2 to
4 times the CPU); the kernel refuses thousands of the typed search's proofs before it accepts the
ones that count.

## How to reproduce

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m rsi6.tests.test_kernel
    python -m rsi6.experiments.report        # every number of the rounds
    python -m rsi6.experiments.replay        # every search again, from the ledger alone
    python -m rsi6.open.report               # every number of the open experiment
    python -m rsi6.open.diagnose --ledger rsi6/ledger/main.jsonl      # what limited its discovery

## Design m: a train part that moves on (development, 2026-12-01)

Instruction 27. Plan `results/design_m_20261201/PLAN.md` (committed before the runs); account
`results/design_m_20261201/README.md`; reading `reading.json`; records `runs/dev-proof-m-*.json`.

Design x's search, model and improver, unchanged, in a chain that goes through the four development
sections once (354, 379, 125 and 157 theorems) and makes its model again after every block of 50
from every proof it holds. Measured at first sight: one attempt of 20,000 units with the model made
from everything before the block, every earlier statement as library.

| section | nothing learned | control | chain | chain's model frozen after S2 | design p's M3 |
|---|---|---|---|---|---|
| Tarski's system S2 (354) | | 230 | 250 | | |
| auxiliary axiom schemes (379) | 59 | 231 | 274 | | 248 |
| uniqueness (125) | 12 | 62 | 66 | 67 | 58 |
| start of set theory (157) | 36 | 119 | 124 | 120 | 122 |

By the plan: the first half holds (+215, +54, +88); the second half holds (+43, +4, +5 over a chain
whose search uses nothing it learned, more gained than lost on each); **going on does not help**
(−1 on uniqueness; +4 at the start of set theory with a sign test of 0.0625 where 0.05 was asked).
Beside the rules: the walk spent 17.4 million units in all against design p's 106 million on one
section, and is above M3 at first sight on all three sections. All 2925 proofs accepted by the
checker. Development only; two of the sections are small; nothing registered.

## Design u: a chain that remembers what its proofs used (development, 2026-12-01)

Instruction 27. Plan `results/design_u_20261201/PLAN.md` (committed before the runs); account
`results/design_u_20261201/README.md`; reading `reading.json`; records `runs/dev-proof-u-*.json`.

Design m's walk with one more candidate primitive, `used`: in how many of the chain's own proofs so
far a statement was a step. The grammar has 110 observers; the improver chooses.

| section | nothing learned | control | design m | design u | design u's model frozen after S2 | design p's M3 |
|---|---|---|---|---|---|---|
| Tarski's system S2 (354) | | 231 | 250 | 257 | | |
| auxiliary axiom schemes (379) | 59 | 231 | 274 | 275 | | 248 |
| uniqueness (125) | 12 | 59 | 66 | 68 | 67 | 58 |
| start of set theory (157) | 36 | 121 | 124 | 128 | 124 | 122 |

By the plan: the first half holds (+216, +56, +92); the second half holds (+44, +9, +7 over the
control, each passing a sign test at 5%); **going on does not help** (+1 on uniqueness; +4 at the
start of set theory with a sign test of 0.11); **the memory does not help** (+1, +2, +4 over design
m, where +4, +2, +2 were needed: it fails on the largest section). `used` entered the model at once
and stayed (nine of 37 observers at the end); the search proves about the same theorems. All 2983
proofs accepted by the checker. Development only, the third design read on these sections; nothing
registered; the registered walk the plan would have called for is not called for.


## Amendment 8: the further generations of design x's chain (registered, 2026-12-01)

Instructions 26 and 27. Plan `results/generations_20261201/PLAN.md`; registration
`registry/amendment_8.json` (ledger record 9908, before any test); account
`results/registered_proof_8_20261201/README.md` and `results/generations_20261201/README.md`.

Generations 4, 5 and 6 of amendment 7's chain, unchanged, reach 152, 184 and 195 of the 354 train
theorems. Tested as amendment 7 tested the first three, on its 1178 theorems:

| proved of 1178 | T3 | T4 | T5 | T6 | TR | TQ6 (= T1) |
|---|---|---|---|---|---|---|
| 20,000 units | 716 | 724 | 725 | 735 | 722 | 596 |
| 100,000 units | 779 | 789 | 801 | 807 | 785 | 679 |

By the registered rules the second half extends to six generations at both budgets: no generation
below the one before; the sixth above the third by 19 / 28 (needed 12), above R by 13 / 22, above
Q6 by 139 / 128. The margins are thin (one theorem to spare against R at 20,000 units; one step of
+1), and in development on 504 theorems the same rules fail at 100,000 units (T4 329 against T3
333). One mechanism in one form; it runs in no other environment of this package.

## Process L, generation 1: a language model as the proposer of modifications (development, 2026-12-03)

Instructions 28 and 29. Plan `results/process_l_20261201/PLAN.md`, committed before any run; record
and full reading `results/process_l_20261201/README.md`. Back in the heterogeneous environments:
three sub-agents of the working session, each handed the interface, the incumbent's source, its
record on five train kinds, a harness of made-up instances and a brief, each returned a learner
(a subclass of the incumbent). All passed the audit. On the train kinds (8 seeds, hosted) they
changed the acquired score by +0.032, +0.025 and +0.006; the rule nominated the first.

The gate, on four kinds no proposer was shown (partitioning, quadratic 0-1, project scheduling,
maximum clique), 16 deciding and 16 confirmation seeds, hosted run 47013210220:

| | deciding seeds | confirmation seeds |
|---|---|---|
| acquired change = gain change (untrained unchanged) | +0.0296 | +0.0276 |
| 10% point of the gain change | +0.0228 | +0.0203 |
| CPU against the incumbent | 0.89 | 0.87 |
| learned change, clause (d) as written (its 10% point) | +0.0247 (+0.0180) | +0.0214 (+0.0133) |
| learned change with the better of the control and the untrained answer subtracted (after the look) | -0.0158 (-0.0227) | -0.0198 (-0.0279) |

* By the plan's clauses the nominee is adopted. Every kind is up on both sets of seeds (+0.070,
  +0.032, +0.003, +0.014 on the deciding ones), 50 of 64 paired runs above the incumbent, no
  error, and the scores repeat exactly on a second runner.
* All three proposals left the untrained answer to the incumbent's code, so the gain held a way
  of answering beside what was learned. Clause (d) and a control (the nominee's way of answering
  with nothing learned; hosted run 47015300106) were written into the plan before any gate
  measurement was looked at. The clause passes as written, and only because on partitioning the
  control answers far worse than the untrained answer (0.446 against 0.608), which the clause did
  not foresee. With the better of the two subtracted the learned change is negative.
* By kind: more is learned on partitioning (+0.032) and project scheduling (+0.003); on maximum
  clique and quadratic 0-1 the nominee's way of answering with nothing learned is already +0.091
  above the untrained answer and its learned weights add less than the incumbent's (-0.021,
  -0.076). On the train kinds, of the gain change of +0.032, +0.023 is the way of answering.
* So: a modification written by a language model answers better on unseen kinds at matched units
  and less CPU; that it acquires more is shown on two kinds of four. The second half is not
  tested. Nothing is registered; the gate holds no prediction kind; one hidden name leaked to the
  proposers; the proposer knows these benchmark families.

## The review of 2026-12-07: a paired second reading, a second checker, and the records

An independent review of the repository (instruction 30) checked the proof-form results again
and found three gaps in the record. What was done about each:

* **Every registered proof is valid under a second checker.** A Metamath checker written from the
  specification, sharing no code with the kernel (`experiments/independent_check.py`), accepts all
  48,458 proofs of the pinned `set.mm`, refuses 300 of 300 altered proofs and the proofs that miss a
  disjoint-variable condition, and accepts all 13,056 committed proofs of amendments 7 and 8 and of
  the chains that made their models, with the registered counts. The ledger's hash chain verifies
  (9,920 records), and the 40 output digests it holds match the committed files. None of the
  1,178 test theorems appears in any earlier development record.
* **The readings decided by thresholds on totals.** Read again theorem by theorem with exact
  McNemar tests and Holm's correction (`results/paired_reread_20261207/`): amendment 7 holds at
  both budgets; amendment 8 holds at 100,000 units, and at 20,000 units the sixth model is not
  distinguishable from the third (Holm-adjusted p = 0.064) or from one generation given three
  times the allowance (p = 0.11). No step after the third generation is distinguishable from no
  change on its own (p from 0.07 to 1.0). The registered readings are unchanged; registrations
  from 2026-12-07 on use these rules (`RESEARCH_PLAN.md`, section 14).
* **What the chain is.** The found proofs are short (median three inference steps, eight at
  most; with nothing learned, two at most): the models learn which earlier statements to try.
  The procedure that builds each model is fixed; what grows is the record of proofs it is built
  from. With a model a test costs about 4 to 8 times the CPU per unit of the search with nothing
  learned; the first half survives a CPU comparison (the first model at 20,000 units proves 596
  with less CPU than the search with nothing learned spends proving 309 at 100,000), the second
  half has not been compared in CPU.
* **Records.** At review time only plans were available for the two-domain studies of December 4–6.
  The recovered code and outputs document five exploratory attempts. The fifth met its descriptive
  endpoint on two panels with fixed learning procedures. [Archive and limitations](results/two_domain/README.md).
  Eight test modules were missing from CI (six lacked a `__main__`
  block), among them that of the contextual replay pilot of 2026-12-01, which was in no other
  branch and is merged now; all are registered, with a PyTorch job for the controller.
* **The sealed targets stay sealed** by the Owner's decision (instruction 31); why, and what has
  to hold before they are opened, is in `results/sealed_readiness_20261207/README.md`.

## Process L, generation 2, arm A (development, 2026-12-07)

Run by a working session on instruction 30, by the plan and its changes of 2026-12-03
(`results/process_l_20261201/`). Three sub-agents, handed the brief and tools proposer a of
generation 1 left, each returned one submission; all three pass the audit and wrote, independently,
the same mechanism: an exact model of the objective fitted on the training instances from a library
of generic terms, searched on a new instance with no unit spent.

| | train kinds (shown), 8 seeds | gate kinds (hidden), deciding / confirmation, 16 + 16 seeds |
| --- | --- | --- |
| nominee g2a2, acquired change against the incumbent | +0.071 (all three: +0.060 to +0.071) | **+0.0039 / +0.0032** (clause (a): at least 0.005) |
| learned change (each against its best answer with nothing learned) | +0.071 | +0.0039 / +0.0032 (10% points +0.0013 / +0.0012): with nothing learned the nominee answers exactly as the incumbent |
| CPU against the incumbent | 0.84 | 0.94 / 0.93 |
| where the change is | quadratic assignment, 0.552 to 0.851 | quadratic 0-1 +0.023 / +0.025; partitioning -0.013 / -0.013; clique +0.005 / +0.001; project scheduling 0 |

* **By the plan's rules generation 2 adopts nothing**: clause (a) fails on the deciding seeds. The
  second half does not hold for this step, and arm B is not run.
* The gain on the train kinds was one kind whose objective is one term of the proposers' library;
  on hidden kinds whose objectives differ it did not carry. The second half of the hypothesis remains
  untested in process L: no generation has adopted a second step.


## Four ideas, tried (development, 2026-12-07)

Run by a working session on instruction 32, by `results/ideas_20261207/PLAN.md` (each section fixed
before its runs); the account and the records are in `results/ideas_20261207/`. Unseen kinds:
`quadratic`, `projects`, `clique`, two panels of 16 seeds each; changes of the acquired score
against `d1` unless named otherwise.

| idea | what was built | reading on the unseen kinds | verdict of the plan |
| --- | --- | --- | --- |
| 3, the learner that simulates itself | a replay of its own budget (rounds predicted with r 0.997) and a self-model of what a change of its version would gain and cost in CPU; it picks its own version before learning | `ss0`: +0.005 (p 0.57), +0.020 (p 0.044); on two more panels -0.013, -0.017 | not supported |
| 3, the loop | a self-model refitted on its own checks (A) against the same model frozen (B) and no model (C), three generations | final picks: A +0.020 above B (Holm-adjusted p 0.020), A -0.007 against C; A's error did not fall; A's model on the unseen kinds: +0.013, +0.013 against S0 (p 0.26, 0.22) | the self-correction does not help in the sense fixed |
| 1, ways of looking | `d1`'s solver with evolved views (expressions over its descriptors) in place of its weights | -0.081, -0.083 | not supported |
| 2, goal-free | acquiring by predicting the cost to go, pursuing the hypotheses whose predictions improve, dropping the stalled | -0.101, -0.114 | not supported |
| 4, narrow channel | chains of the view-growing learner handing its library through no, a narrow or a wide channel | along the chain +0.006, +0.010 against none (not significant); on the unseen kinds -0.0005, -0.0000 | not supported |

* The one positive comparison is the loop's A against B: an improver whose model of itself is
  corrected by its own measurements chose better changes than the same improver left alone. It
  came without better self-prediction, a picker with no model matched it, and it did not carry to
  kinds the model had not measured.
* Process L's learner written by a language model (`g1a_s2`) is +0.037 and +0.039 above `d1` on
  the same unseen kinds; none of the four mechanisms comes near it.

## Self-expectation (development, 2026-12-08)

Run by a working session on instruction 33 (try an emergent method so that the transfer of the
corrected model passes), by `results/selfexp_20261208/PLAN.md` (fixed before the runs it governs,
with three dated changes, all before the test); the account and the records are in
`results/selfexp_20261208/`. The rule is the one P3.3 failed by, unchanged: at least +0.005 on two
panels of seeds, p below 0.05 on the first, CPU ratio at most 1.15.

The learner's model of itself is made from verification runs only (runs in which it is told
where to start and what to deploy): a list of *ends* (for each kind where learning verifiably
paid, the weights learning moved and where it left them), tried on a new kind's held-back
problems before learning; and a *gate* over its own evidence for keeping what it learned. The
loop ran on eight development kinds (3,264 runs); the test on `quadratic`, `projects`, `clique`
(288 runs per learner and panel), once.

| reading | first panel | second panel | by the plan |
| --- | --- | --- | --- |
| **T1**: the learner with the model against the same learner without it | +0.0037 (p 0.113) | +0.0018 (p 0.406) | **not supported** |
| T2: the learner with the model against `d1` | +0.0051 (p 0.038) | -0.0009 (p 0.617) | not supported |
| the model without its ends (the gate alone) against the blank learner | +0.0036 (p 0.0012) | +0.0050 (p 0.0001) | description; decides nothing |
| the ends: the model against the model without them (not named in the plan) | +0.0001 (p 0.95) | -0.0032 (p 0.024) | description |
| P3.4: the corrected self-model of 2026-12-07 against the uncorrected, six times the runs | +0.0037 (p 0.307) | +0.0003 (p 0.941) | not supported |

* The transfer did not pass. What the learner learned about its own evidence carried to kinds
  it had not seen, with a small effect (+0.004 to +0.005, mostly on `clique`, where the
  incumbent's rule drops learned weights worth more than +0.1 in a few runs); what it learned
  about where its weights end did not.
* Between the eight development kinds the ends do carry where kinds share the descriptors that
  learning moves: `setcover`'s end, deployed on `binpacking` without any learning there, scores
  0.9875 against 0.9861 for `binpacking`'s own learning; `binpacking`'s end is +0.033 above
  `setcover`'s own learning and +0.058 on `knapsack`, where the incumbent's own learning gains
  nothing; a search from `partitioning`'s end is +0.011 on `quadassign`. The loop's own estimate,
  each kind left out in turn, was +0.015; it was made on the kinds the design was made on, and
  the test gave a quarter of it or less.
* The +0.013 that P3.3 found for the corrected self-model of 2026-12-07 was noise.

## Track A, attempt 1: lemma invention (development, 2026-12-11, instruction 34)

Plan, lemmas and panels committed before the runs (`results/lemma_invention_20261211/`, commit `ec83426`). After
design x's sixth generation the system invented 28 lemmas from its own 195 accepted proofs of the train part
(Tarski's system S2): fragments of two to four steps that recur in at least two proofs, generalized by
anti-unification, chosen by greedy compression, each accepted by both Metamath checkers and placed after what its
proof uses. Generation 7 then went once through the train part from M6, at 20,000 units a theorem, with the lemmas
(L), without them (I), with 28 random fragments of the same proofs of the same sizes (R), and with every human
statement of the train part (H); each made its model from its own proofs, and each was tested on the 504 theorems
of the auxiliary axiom schemes and uniqueness at 20,000 units.

* **Not passed.** L proves 320, I 318 (13 gained, 11 lost, exact McNemar p 0.84); R 312; H 326; nothing learned 71.
  Only 4 of L's 13 gains cite a lemma (the plan required half). CPU per unit: L 0.86 of I. All 2,223 accepted
  proofs and all 56 lemmas are accepted by both checkers; the replay of L's test is byte-identical.
* **Reuse.** 23 of the 28 lemmas were used in generation 7 (47 proofs), but 44 of those theorems were proved without
  lemmas too and 35 of the 53 citations are on a lemma's own source theorems: the reach moved by one theorem (193
  against 192). On the panel 21 of 320 proofs cite a lemma (10 lemmas; one in 7 proofs), 17 of them for theorems the
  incumbent also proves.
* **Diagnosis** (for attempt 2, which keeps the gate, the metric and the panels): lemmas chosen by compressing
  proofs already found did not extend what the generation could reach, so its next model learned almost nothing new;
  the model-making step itself moves about 20 theorems of the panel either way (L and I differ on 24, 20 of them
  without a lemma), which hides an effect of a few. Arm H, whose generation reached 290 of 354 with the human
  lemmas, shows the route: more reach, a better model (+8 on I, not corrected, not part of the gate).

## Track A, attempt 2: lemmas kept by their measured use (development, 2026-12-12, instruction 34)

Plan and code committed before the invention stages (`results/lemma_invention_20261212/`, commit `ab13da9`), the
stages' outputs before any arm ran on the panel (commit `34f8780`). The one change from attempt 1 is how lemmas are
chosen: one candidate per fragment shape of the sixth generation's 195 proofs (694, all accepted by both checkers),
kept only if, in a trial on the train part with every candidate in arm H's library (the test's own rule), the search
cites it in a proof of a theorem it was not made from that the pass without candidates did not prove or proved with
more units. 16 were kept (utility 3, 2, 2 and thirteen 1). Gate, metric, panel and arms are attempt 1's, plus IL (the
incumbent's model with the kept lemmas); the Holm family holds both attempts' comparisons.

* **Not passed** (attempt 2 of at most 4). L proves 320, I 318 (8 gained, 6 lost, exact McNemar p 0.79, Holm 1.0);
  R 306; H 326; IL 319; nothing learned 71. Only 2 of L's 8 gains cite a lemma. L beats R (18 / 4, Holm p 0.017)
  because R falls 12 below I, not because L rises. CPU per unit: L 0.985 of I. All 2,546 accepted proofs and all 726
  lemmas and candidates are accepted by both checkers; L's replay and arms I, H and T0 against attempt 1's records
  are byte-identical.
* **Use.** In generation 7 the reach rose from 192 to 211 with the model fixed, but 13 of the 20 gains cite no lemma
  and 5 of the other 7 are the theorems that selected their lemma. On the panel 5 of 320 proofs cite a kept lemma
  (4 lemmas); with the model fixed (IL) they add one theorem.
* **Diagnosis** (for attempt 3, which keeps the gate, the metric and the panel): the selection selects, but from
  candidates that help almost nowhere beyond their own theorems (23 of 694 cited on another train theorem even with
  all in the library; 13 of the 16 kept are a single instance renamed), and from S2's proofs, which the panel's
  sections rarely need. Library changes move the budget's frontier more than the lemmas do (13 uncited gains in
  generation 7; random fragments cost 12 panel theorems). The leading candidate for the fix: generalize each candidate
  to the most general statement its steps allow, so that it applies wherever its steps would.

## Track A, attempt 3: lemmas generalized to the most general statement of their steps (development, 2026-12-12, instruction 34)

Plan and code committed before the invention stages (`results/lemma_invention_3_20261212/`, commit `581faec`), the
stages' outputs before any arm ran on the panel (commit `13b9549`). The one change from attempt 2 is how a fragment
becomes a lemma: the most general statement its own steps allow (explanation-based generalization: every step's
assertion instantiated with fresh sorted variables, the fragment's wiring solved by unification), not the
anti-unification of the instances it was seen in. Attempt 2's trial, utility and selection are kept; arm R's random
fragments are generalized the same way. 683 candidates (525 strictly more general than attempt 2's), all accepted by
both checkers; 31 kept (attempt 2: 16). The Holm family holds the three attempts' six comparisons.

* **Not passed** (attempt 3 of at most 4). L proves 323, I 318 (16 gained, 11 lost, exact McNemar p 0.44, Holm 1.0);
  R 317; H 326; IL 323; nothing learned 71. 7 of L's 16 gains cite a lemma (the plan required half). CPU per unit: L
  0.955 of I. All 2,572 accepted proofs and all 745 lemmas and candidates are accepted by both checkers; L's replay
  and arms I, H and T0 against attempt 1's records are byte-identical.
* **Use.** The trial cited 45 candidates on theorems they were not made from (attempt 2: 23). In generation 7 the
  reach rose from 192 to 217 with the model fixed (12 of 30 gains cite a lemma). On the panel 15 of 323 proofs cite a
  kept lemma (attempt 2: 5). **With the model held fixed (IL) the lemmas gain 7 theorems and lose 2, and every one of
  the 7 cites a lemma** (p 0.18; four families of the auxiliary axiom schemes); L's other 9 gains and its 11 losses
  come from the model the generation hands on (L and IL differ on 18 theorems, 9 / 9).
* **Diagnosis** (for attempt 4, the last the line allows, which keeps the gate, the metric and the panel): the
  generalized lemmas work where they apply, but they apply to few panel theorems (8 of 31 used there, 7 helped), so
  their effect (+5 to +7) is the size of the variation the retrained model adds and far below what a family of six
  comparisons needs. The two candidate causes for the last fix are the reach of the lemma set on the panel's sections
  and the variation of the model made from the generation with lemmas.

## Track A, attempt 4: the next model can tell an invented lemma from a given statement (development, 2026-12-13, instruction 34)

Plan and code committed before any arm ran (`results/lemma_invention_4_20261213/`, commit `c23593c`). The one change from
attempt 3 is in the model the generation hands on: design xi (`learner/design_xi.py`) is design x with one more candidate
primitive, whether a candidate is one of the system's invented steps, which design x's improver may observe. Attempt 3's
kept lemmas and random fragments are reused (pinned by its `FROZEN_INVENTION.sha256`); generation 7's search is
attempt 3's, byte for byte. The Holm family holds the four attempts' eight comparisons.

* **Not passed** (attempt 4 of at most 4, the last fix). L proves 328, I 318 (18 gained, 8 lost, exact McNemar p 0.076,
  Holm 0.45); R 316 (L against R p 0.023, Holm 0.16); H 326; IL 323; nothing learned 71. 7 of L's 18 gains cite a lemma
  (the plan required half). CPU per unit: L 1.011 of I. All 2,576 accepted proofs and all 62 lemmas are accepted by both
  checkers; L's replay, arms I, H and T0 against attempt 1's records, and L's and R's generation and IL's test against
  attempt 3's are byte-identical.
* **Use.** The improver chose an observer of the primitive first (`hsize|inv`, 2.9 nats held out), but on the panel the
  model uses the lemmas as before: 15 of 328 proofs cite one (IL: 16), and the 7 gains through a lemma are attempt 3's 7.
  L's other 11 gains and all 8 losses cite none: the model's variation.
* **The line is abandoned** (instruction 34, change C: the original attempt and three fixes have failed their gates).
  With the model fixed the invented lemmas gain 7 panel theorems and lose 2, every gain through a lemma, and no change
  of how they are chosen, stated or weighed moved that past 7; the model the generation hands on moves 15 to 18 panel
  theorems whenever the library changes, as much as the lemmas do; set.mm's own lemmas of the train part do about as
  well (+8). The next Track A run starts a new mechanism (`results/lemma_invention_4_20261213/README.md`).

## Track A, mechanism 2, attempt 1: countermodels the system invents for its own library (development, 2026-12-13, instruction 34)

Plan, code and the invention stage's outputs committed before any arm ran (`results/countermodels_20261213/`, commit
`7c566ce`). The new mechanism change C asks for after the lemma line was abandoned: with nothing given about what its
constructors mean, the system searches for a table of every constructor (two values for `wff` and `class`, one for
`setvar`) such that every statement of the pool and the train part is valid (`learner/countermodels.py`, which names no
domain), keeps the tables valid as the library grows, and design x's typed search drops any goal one of them refutes
(`learner/countermodels_mm.py`): false at an assignment where the theorem's hypotheses hold, whatever its open variables
become, so it has no derivation. The Holm family holds this protocol's two comparisons.

* **Not passed** (attempt 1 of at most 4). S (the chain with the filter) proves 320 of 504, I 318: 2 gained, none lost
  (exact McNemar p 0.5, Holm 1.0); IS (the filter with the incumbent's model) is S, row for row, because generation 7
  with the filter proved the same 192 train theorems with the same proofs, so the model it handed on is the incumbent's.
  Random interpretations, never checked against the library, leave 5; nothing learned 71. CPU per unit: S 0.98 of I.
  All 1,418 accepted proofs are accepted by both checkers; arms I and T0 and generation 7 of I reproduce attempt 4's
  records; S's replay is byte-identical.
* **What was invented.** Eight interpretations of 22 constructors (1,081 tables tried, 0.04 CPU-seconds): the classical
  truth tables, and quantifiers that leave a value unchanged (the semantics of a world with one individual, which is all
  the library allows with one value for individuals). None was dropped during the test; each was extended by the
  definitions of `E*` and `E!`.
* **Use.** The filter dropped goals in the search of 389 of the 504 panel theorems (111,770 goals) and saved 1.9% of the
  units; on the 318 theorems both arms prove it finds the same proofs with fewer units on 192 and more on none. The two
  gains (`qexmid`, `nfeud2`) are theorems the incumbent gives up on at 20,000 units.
* **Diagnosis** (for attempt 2): the interpretations cannot see quantifiers, which the panel's sections are about, and
  what they refute (propositionally false subgoals deep in a proof) the cost-bounded search already abandons cheaply. A
  fix would let a formula's value depend on the individuals (more than one value for them, with the distinct-variable
  conditions used) (`results/countermodels_20261213/README.md`).
