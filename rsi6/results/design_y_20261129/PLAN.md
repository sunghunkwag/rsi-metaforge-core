# Design y in the proof form: plan, fixed before the runs (2026-11-29)

Development only, like `../design_x_20261129/`. Design y is design x with one change, in the
improver (`rsi6/learner/design_y.py`); the driver is `rsi6/experiments/dev_proof_y.py`, the tests
`rsi6/tests/test_design_y.py`. Instruction 23: the next mechanism after a recorded failure.

## Why this change

Design x's reading (`../design_x_20261129/README.md`): its generations reach 155, 235 and 672 of
the train part's 850 theorems; its second model is better than its first on the test part at both
budgets; its third proves 3 theorems fewer than the second at 100,000 units, so the plan's second
half is not shown. Read afterwards on the train record only (`../design_x_20261129/scripts/
diag_temp.py`), the third model's 30 observers predict a section they were not fitted on worse
than the second's 21 for two of the three sections and the same for the third. Design x's
improver judges an observer on two folds of theorems that share their sections, and it never
removes an observer it inherited. So it can turn a larger record into observers that help inside
a section and not across sections, which is what the test asks about.

Design y's improver judges an observer by the record's own version of the test:

* **Kinds.** The kinds of a record are the sections of the train part its proofs come from (the
  first section, equivalence, conjunction), in the database's order. A kind *counts* when the
  record has at least 50 events from it.
* **Across kinds.** With two kinds or more that count, an observer set is judged prequentially:
  for every kind that counts after the first, a model is fitted on the events of all earlier kinds
  and scored on that kind's events; the criterion is the sum of those held-out log-likelihoods.
  The improver adds, one at a time, the observer of the grammar that most raises it while the rise
  is above 2 nats (design x's rule), then removes, one at a time, any observer of its model,
  inherited or added, whose removal raises it. The penalty is chosen by the same criterion; the
  weights are fitted on the whole record.
* **One kind.** With one kind that counts there is nothing to say about carrying, and the improver
  is design x's, unchanged.

Nothing else changes: primitives, grammar, model, search, units, train part, bank, tests.

## What was looked at before this plan was fixed

* **All of design x**, its tests included: the change was chosen after reading that design x's
  third model fell 3 theorems short at 100,000 units, and after the check on the train record
  above. The test part had been read by design w and design x; this reading is development.
* `scripts/diag_kinds.py` (output `diag_kinds.out`): the same check for both records of design x
  that have two sections, events replayed from their proofs. Its numbers were seen before this
  plan was committed.
* The module's tests on planted data.
* **The searches of generations 1 and 2 were started again** before this plan was committed, to
  keep their events (design x's records keep proofs, not events): generation 1 with nothing
  learned, generation 2 with design x's M1 as its record stores it. They had not finished when
  this plan was committed, and no model of design y is made from them before it is. Whether they
  are design x's searches (the same theorems, the same units) is reported.

## The runs

`python -m rsi6.experiments.dev_proof_y train --out ... --reuse 1=... --reuse 2=...`

* **Generation 1** searches with nothing learned (design x's generation 1). Its record has one kind
  that counts (153 of its 155 theorems are in the first section), so its model is made by design
  x's improver: M1 is design x's M1. The driver compares the two states.
* **Generation 2** searches with M1. If M1 is design x's, the search is the one run again before
  this plan (taken from its file only if the model it was searched with is the same; otherwise it
  is searched again). Its record has two kinds; M2 is design y's.
* **Generation 3** searches with design y's M2; M3 is design y's.
* **Control Q** is not run again. Its search is design x's Q, which proved the same 155 theorems as
  generation 1 and whose record design x's improver made into exactly M1; that record has one kind
  that counts, where design y's improver is design x's. So MQ is M1, and TQ is design x's T1.
* **Tests**: T2 and T3 of design y, at 20,000 and 100,000 units, as design x's tests
  (`python -m rsi6.experiments.dev_proof_x test --chain <design y's chain> --key M2 ...`). T0, the
  prover of the form, T1 and TQ are design x's records: the same models, and the search is
  deterministic.

### How it is read

As design x's plan, at each test budget, with the same thresholds (769 test theorems):

* **Validity.** Every proof accepted by the checker; every generation within its allowance.
* **First half.** T1 at least 16 above T0, more gained than lost (it is design x's T1: it holds).
* **Second half.** T2 at least 8 above T1, more gained than lost; T3 not below T2; T3 at least 8
  above TQ, more gained than lost. **At both budgets.**
* Reported beside: per generation, proved per section, the gate, units, CPU, events per kind, the
  observers added and removed; per test, per section; how far design y's models are from design
  x's (observers in common).

### What is expected, said beforehand

* M1 is design x's, and generation 2's search is design x's.
* M2: the criterion has one step, predicting the equivalence section (about 110 events) from the
  first (about 420). `diag_kinds.out` says that design x's M2 observers carry to the second
  section better than M1's; design y's M2 should keep most of what design x added and may drop
  some of M1's observers. Whether T2 stays at least 8 above T1 at both budgets is not known: the
  criterion rests on fewer events than design x's folds.
* Generation 3 passes the gate again if design y's M2 guides the search as well as design x's did;
  if it does not, generation 3 proves fewer than 672, and that is reported as what the change cost.
* M3: two prequential steps (equivalence from the first section, conjunction from both). The
  expectation is that observers that do not carry are not kept, and that T3 is not below T2 at
  either budget. That is the reading that decides; it may fail by as little as design x's did.

## What a reading that holds would and would not say

That an improver which judges the form of its model by whether it carries to a later kind of its
own record, inside a search whose generations reach further each time, makes a chain of three
models each at least as good as the last on sections none of them read, at two budgets, and
better than one generation with the chain's compute. In development, on one pool, one split, one
run of each, with a change chosen after design x's test was read. It would justify a registered
test on sections no search has read, which the Owner decides; it would not be one, and nothing in
it is evidence about artificial general intelligence.
