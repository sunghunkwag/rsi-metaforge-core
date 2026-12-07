# Process L, a language model as the proposer of modifications: plan, fixed before the runs (2026-12-01)

Instructions 28 and 29 (`rsi6/OWNER_DIRECTIVE.md`). Development only. Back in the heterogeneous
environments of this package: the published benchmark families of operations research and
prediction, where one learner enters every category with the same code, is given up to 16 training
instances and a budget of units to **acquire** a capability, and is then scored on 24 fresh
instances with and without it (`rsi6/kernel/run.py`).

## Why

Every improver this package has had chose among mechanisms its designer listed. In these families
that was not enough for a second step (designs s, t, v: what the kinds share is found in one pass).
The research plan named what could supply more, a proposer that writes mechanisms that are on no
list, and excluded it for want of model credentials (`rsi6/RESEARCH_PLAN.md`, sections 4 and 9).
The Owner has now decided it: **sub-agents of the working session are the proposer.** This plan
departs from those two sections by that instruction and in nothing else.

## What is modified, by whom, and what decides

* **The mechanism** is a pair: the learner's code (one module with `acquire` and `apply`, run by the
  kernel unchanged), and the **improver's brief and tools** (what a proposer is told and handed).
  The first brief is `brief_0.md`.
* **A proposer** is a sub-agent with no memory of this repository. It is handed a folder and
  nothing else: the interface (`kernel/problem.py`), the incumbent learner's source, the
  incumbent's record on the **train kinds** (per instance: untrained and acquired scores, units,
  CPU), a harness that runs a learner on made-up instances shaped like the train kinds, and the
  brief. It returns a learner module, notes, and a replacement brief with any tools it made.
* **Kinds.** Thirteen categories are free for development (`rsi6/registry/roles.json`); the
  reserves and the sealed targets are not touched.
  * train, shown to proposers: `binpacking`, `jobshop`, `quadassign`, `knapsack`, `forecasting`;
  * gate, never shown or named to a proposer: `pmedian`, `tardiness`, `setcover`, `regression`;
  * test, never shown or named, used once for the second half: `partitioning`, `quadratic`,
    `projects`, `clique`.
* **The audit**, before any score is looked at: a proposal is refused if it reaches under the
  interface (an attribute whose name starts with an underscore on anything but itself, a write to
  a meter), imports anything but NumPy, the standard library's `math` and the incumbent's own
  modules (so that a modification can be a subclass of the learner it modifies), touches files, time,
  the system or the network, names a category, or holds a constant that identifies one benchmark
  family. Branching on what a view exposes (ordered or not, hard or not, which arrays exist) is
  the interface and is allowed. The automatic part is `rsi6/experiments/llm_audit.py`; the last
  clause is read by hand and the reading is written down.
* **The gate** is process d's (`rsi6/registry/amendment_6.json`), with one clause added. A nominee
  against the incumbent on the gate kinds, the same unit budget, both measured in alternating
  blocks on one runner:
  (a) the mean change of the acquired score and the mean change of the gain (acquired minus
  untrained) are both at least 0.005;
  (a') the mean untrained score does not fall by more than 0.005 (added: a proposer could
  otherwise raise the gain by making the untrained answer worse);
  (b) the 10% point of the mean gain change, 2000 resamples within categories, is above 0;
  (c) the nominee's CPU is at most 1.15 times the incumbent's (only calls on a view are metered,
  so CPU is what keeps compute matched);
  then a confirmation on other seeds: the mean gain change above 0.
  Seeds: train 12101-12108, gate 12201-12216, confirmation 12301-12316, test 12401-12416.

## The runs

**Generation 1 (the first half).** The incumbent is process d's adopted learner. Three proposers,
independent, the same brief. Each proposal that passes the audit is measured on the train kinds;
the nominee is the one with the largest min(acquired change, gain change) there, if that is at
least 0.005 with (a') and (c) holding on the train kinds; otherwise the generation has no nominee.
The nominee goes to the gate. If it passes, it is the incumbent of generation 2.

**Generation 2 (the second half), only if generation 1 adopted.** Two arms from the same
incumbent and the same train record, three proposers each: arm A is handed the brief and tools the
adopted proposal's author left; arm B is handed `brief_0.md`. Each arm's nominee is chosen on the
train kinds as above. **The second half holds for this step** if arm A's nominee passes the gate's
clauses against arm B's nominee on the **test** kinds, which no proposer and no earlier selection
has used. If arm B has no nominee and arm A has one that passes the gate against the incumbent on
the test kinds, that is recorded as it is, and not as the second half.

Everything a proposer was handed and everything it returned is committed as it was
(`proposals/`). All measurements run on GitHub-hosted runners (the benchmark data are fetched
there by hash); nothing is written to the ledger, and no adoption here is a registered one.

## What is expected, said beforehand

* A proposer will most likely write a stronger general search over assignments (reassign and swap
  moves priced by `candidates`, restarts, some selection among them by what the training instances
  show). That raises acquired scores on the train kinds. Whether it raises the **gain** on kinds
  it did not see, inside 1.15 times the CPU, is the open part: most of what such code adds, it
  adds to the untrained answer too. That generation 1 passes its gate is about even.
* The second half is less likely than the first. Three proposals an arm is a small sample of a
  model whose outputs vary, and a brief that helps has to help by more than that variation.
* What is most likely to be found either way is where an interface that meters only calls on a
  view lets a learner spend unmetered compute, and what a brief has to say to stop it.

## What a reading that holds would and would not say

Generation 1: that a language model, shown this learner's record on five kinds, wrote a
modification that acquires more on four kinds it was not shown, at matched units and CPU.
Generation 2: that what one proposer left for the next made the next modification better than the
first brief did, once, with three proposals an arm. Neither would be registered; every kind here
has been used in development by earlier learners; the proposer is a model that knows these
benchmark families from its training, which the audit and the hidden kinds limit and do not
remove; proposals cannot be reproduced by the workflows, only re-measured. The formal-proof form
is not in this process. Nothing here is evidence about artificial general intelligence.

## Changes to this plan before any run

* 2026-12-01, with the harness written and before any measurement or proposal: a proposal may
  import the incumbent's own modules beside NumPy and `math` (the clause above was reworded), and
  a proposer is given **two rounds of feedback**: after each of its first two submissions it is
  sent what that submission did on the train kinds on a hosted runner (the benchmark data cannot
  be fetched where proposers work, so a proposer cannot measure anything real itself), and its
  third submission is its proposal. The same for every proposer of every arm. A run in which a
  learner raises, runs out of budget unhandled or returns a malformed answer counts as zero.
* 2026-12-03, after the first submissions were measured on a hosted runner and **before that
  measurement was downloaded or looked at**: a proposer gets **one** round of feedback, and its
  second submission is its proposal. The session's usage limit stopped all three proposers once
  before their first submissions and stopped the session again for a day after them; three
  proposers at three submissions each do not fit inside it. The same for every proposer of every
  arm. Nothing else changes.
* 2026-12-03, while the final submissions were being measured on the train kinds and **before
  that measurement, a nominee, or any measurement on a gate or test kind existed**: the gate set
  and the test set change places. The publisher of three of the four gate kinds
  (`people.brunel.ac.uk`) reset every connection from a hosted runner (workflow run 47009570907,
  two attempts) and did not answer from a second network; nothing saved on a runner holds those
  files. The gate is now `partitioning`, `quadratic`, `projects`, `clique`; the test set, used
  only for the second half, is `pmedian`, `tardiness`, `setcover`, `regression`. Neither set has
  been shown or named to a proposer or measured for a proposal. Seeds and clauses are unchanged.
  (The final submissions themselves were measured on the train kinds from the files a runner had
  saved, the same files by hash: run 47011179292.)
* 2026-12-03, while the gate's two jobs were running (hosted run 47013210220) and **before any
  measurement on a gate kind was downloaded or looked at**: the gate gets a clause (d), read with
  a control.
  * Why. The proposers were told the clauses, and all three left the untrained answer to the
    incumbent's code ("the untrained score cannot move and all of the change is gain", notes of
    proposer a). The nominee answers in another way once it holds a capability: its own
    constructor at a quarter of the units of a construction, a second policy, further
    constructions under changed weights, then the incumbent's random changes. Its gain therefore
    holds two things, what it learned from the training instances and a way of answering that is
    switched on only with a capability, and clauses (a), (a') and (b) cannot tell them apart:
    (a') stops a gain bought with a worse untrained answer, not one bought by keeping a better
    way of answering out of the untrained answer. The brief said what was meant ("a better
    default answer is not enough: what the learner acquires from the training instances has to
    add more than it does now"); the clauses did not measure it.
  * The control, written by the session and by no proposer: the nominee's class with an
    `acquire` that learns nothing (the starting weights, no second policy, nothing spent) and the
    nominee's `apply` unchanged. Whether a new problem gets further constructions is something
    the nominee decides from the training instances, so the control fixes it both ways:
    `controls/g1a_s2_n0.py` (none) and `controls/g1a_s2_n6.py` (the nominee's six). Both are
    measured on the gate kinds beside the incumbent and the nominee, the same seeds and budget
    (`rsi6/runs/llm-g1-null.json`). The control that is read is the one with the larger mean
    acquired score on the deciding seeds.
  * **(d)** Run by run, the learned part of the nominee is its acquired score minus the
    control's; the learned part of the incumbent is its gain (the incumbent answers with nothing
    learned exactly as it answers untrained: the same call with the starting weights). The mean
    of the first minus the second, the **learned change**, is at least 0.005, and its 10% point
    over 2000 resamples within categories is above 0. On the confirmation seeds, with the control
    chosen on the deciding seeds, the mean learned change is above 0.
    (`rsi6/experiments/read_llm_null.py`.)
  * A nominee is adopted if (a), (a'), (b), (c), (d) and both confirmations hold. If the first
    four hold and (d) does not, the record says that the nominee answers better on the gate kinds
    and that this was not shown to come from what it acquires; it is not adopted, and the first
    half is not said to hold.
  * In generation 2 the same clause is read, each nominee against a control written for it before
    its measurement on the test kinds is looked at, and both arms are told of the clause in the
    same words.
  * What had been seen when this was written: the two controls and the nominee on the harness's
    made-up instances (seed 1, no benchmark data). There the control N0 "gains" +0.025, -0.002,
    +0.070 and +0.067 on the four made-up assignment layouts with no unit spent on acquiring; the
    nominee gains +0.071, +0.039, +0.126 and +0.148 on the same instances. Nothing on a benchmark.
  * Noted at the same time: since the sets changed places the gate holds **no prediction kind**
    (of the eight hidden kinds only `regression` is one, and it is now in the test set). What the
    nominee changed in the prediction form is not tested by this gate.
* 2026-12-03, after generation 1 was read (`README.md`) and **before anything of generation 2
  was written for a proposer, handed out or measured**: how generation 2 is run and read.
  * **The learned part replaces the gain.** Clause (d) as written passed by a defect: a control
    that answers worse than the untrained answer makes the learned part large. From generation 2
    on, the learned part of a learner on a category is its acquired score minus the best answer
    its own code gives there with nothing learned: of its untrained answer and of its controls,
    the one with the largest mean on the deciding seeds (the untrained answer wins a tie). A
    control is written by the session from a learner's code before that learner's measurement on
    a hidden kind is looked at: its way of answering with a capability that holds starting values
    only, each switch that its `acquire` sets fixed each way. The incumbent's controls are N0 and
    N6. A learner whose answers with and without a capability run the same code needs no control
    and is read against its untrained answer. The clauses, a nominee against an incumbent:
    (a) the mean acquired change and the mean **learned change** are both at least 0.005;
    (a') the mean untrained score does not fall by more than 0.005 (it may rise);
    (b) the 10% point of the mean learned change, 2000 resamples within categories, is above 0;
    (c) CPU at most 1.15 times the incumbent's;
    then, on other seeds and with the sources chosen on the deciding seeds, the mean acquired
    change and the mean learned change both above 0. (`rsi6/experiments/read_llm_learned.py`;
    generation 1 read this way: learned change -0.016, the clause fails.)
    On the train kinds a nominee is the proposal with the largest min(acquired change, learned
    change), at least 0.005, with (a') and (c); a proposal whose way of answering with a
    capability differs from its untrained answer by more than the learned values gets its
    control before that reading.
  * **One submission** for every proposer of generation 2, and no round of feedback. In generation 1
    the round moved the three proposals by -0.002, +0.004 and -0.002 on the train kinds and
    changed no rank, and three proposers at two submissions each met the session's usage limit
    twice.
  * **Both arms are handed the same note** before their brief (`note_g2.md`): one submission, the
    clauses as they now are, and that the note holds where it and the brief differ. Beside the
    incumbent's record on the train kinds they are handed the record of its controls there.
    Nothing measured on a hidden kind is in the note or in the folder.
  * **Arm A first, and arm B only if arm A's nominee is adopted.** Arm A (three proposers, the
    brief and tools proposer a left) is run and its nominee is put to **the gate of generation
    2**: against the incumbent `g1a_s2` on the gate kinds, new seeds (12501-12516 deciding,
    12601-12616 confirmation). No proposer has been shown those kinds; the incumbent was chosen
    on them once, which counts for the incumbent and against a challenger. If arm A has no
    nominee, or its nominee does not pass, generation 2 adopts nothing, the second half does not
    hold for this step, and arm B is not run. If it passes it is adopted, a second step, and arm
    B is run (three proposers, the same incumbent and records, `brief_0.md`).
  * **The second half holds for this step** if, on the test kinds (seeds 12401-12416 deciding,
    12701-12716 confirmation), arm A's nominee passes the clauses above against arm B's nominee,
    **and** every audited proposal of arm A has a higher mean acquired score there than every
    audited proposal of arm B (three against three: a chance of 1 in 20 if the briefs make no
    difference; in generation 1 three proposals from one brief ranged from +0.006 to +0.032).
    The test kinds are not replaced by the gate kinds, on which arm A's nominee will have been
    selected: if the publisher of three test kinds does not answer when the reading is due, it
    waits.
  * The message that starts each proposer is kept (`proposals/g2/launch.md`). Generation 1's was
    not: it named the proposer's folder and told it to follow `brief.md` and stay inside the
    folder.
  * Expected, said beforehand: arm A's nominee is less likely to pass this gate than not. The
    incumbent itself learns less than its predecessor on two of the four gate kinds, which leaves
    room there; but the clause now asks for more learning and not for better answers, and the
    proposers' strongest moves in generation 1 were better answers.
