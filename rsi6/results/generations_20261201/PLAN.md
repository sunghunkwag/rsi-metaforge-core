# Further generations of design x's chain: plan, fixed before the runs (2026-12-01)

Instructions 26 and 27 (`rsi6/OWNER_DIRECTIVE.md`). Amendment 7 read three generations of one chain
on 1178 theorems no search had read, and by its registered rules both halves of the hypothesis hold
there. The chain stopped at three generations because its plan said three. What is asked here is
what a fourth, a fifth and a sixth generation do: whether each is still at least as good as the one
before, whether the sixth is better than the third, and whether what they add is more than the
compute they spend explains. Nothing of the mechanism is changed: the chain is taken up where it
stopped. Driver `rsi6/experiments/dev_proof_g.py`; records `rsi6/runs/dev-proof-g-*.json`.

## What was looked at before this plan was fixed

* The records of design p and of amendment 7 (`../design_p_20261129/`,
  `../registered_proof_7_20261130/`): the generations reach 36, 75 and 124 of the 354 train
  theorems; their models have 12, 18 and 24 observers and were made from 52, 156 and 312 events.
  Tests at 20,000 / 100,000 units: on the 504 development theorems 235 / 271, 277 / 316, 306 / 333;
  on the 1178 registered theorems 596 / 679, 679 / 757, 716 / 779. The step from the second to the
  third is about half the step before it.
* In all three generations every proof came from a first attempt. The bank's retries (77, 60 and 48
  of them; 52% to 65% of a generation's units) proved nothing.
* Design x's improver stops adding at 40 observers (`select`, `max_specs`). No generation has
  reached that.
* The driver's test (`rsi6/tests/test_generations.py`) runs the bank on the first 70 statements of
  the train part with 6,000 units a theorem: one generation with nothing learned and the one after
  it. No fourth generation, and no control of this plan, was run before this plan was committed.

## The runs

Train part, bank, improver, library and handing on are design p's (`../design_p_20261129/PLAN.md`),
unchanged; the code that runs them is `dev_proof_p.bank` and `design_x.make`.

* **Generations 4, 5 and 6.** Generation 4 goes through the train part with M3 as design p's record
  stores it, frozen, and makes M4 from its own proofs; generation 5 is handed M4; generation 6 is
  handed M5. 100,000 units a theorem, 50,000 for a first attempt.
* **Control Q6**: one generation with nothing learned and six times the allowance, which is what
  six generations spend; MQ6 from its record. (Amendment 7's control was this with three times.)
* **Control R**: one generation handed M3 with three times the allowance, which is what generations
  4 to 6 spend; MR from its record. It asks whether M3's search, given that compute at once, makes
  a model as good as the sixth.
* **Development tests**: M4, M5, M6, MQ6 and MR, frozen, on the 504 test theorems of design p, one
  attempt each, at 20,000 and 100,000 units (`dev_proof_p test`): T4, T5, T6, TQ6, TR. T3 is design
  p's record.
* **The registered test**: an amendment (8), written when the five models exist and recorded in the
  ledger before any of its tests is run. It is amendment 7's test (the same 1178 theorems, library,
  budgets and code of the search) for M4, M5, M6, MQ6 and MR, read by the rules below. **No section
  of `set.mm` is opened for it.** Its theorems are amendment 7's: no model has learned from them;
  the first three models, MQ and the search with nothing learned were tested on them once, and
  those counts are known. What is new to those theorems is every model tested.
* One run of each; the search and the improver are deterministic. The runs are on GitHub-hosted
  runners (`rsi6/runs/dev-proof-g.json`). A runner stops a job after six hours and a generation
  cannot be split, so every attempt's outcome is logged as it is made, and a run that was cut is
  resumed from its log; the driver's test checks that a logged run and a resumed run give the
  record, the events and the model of a plain run.
* If two models have the same state, their tests are one test and it is run once.

### How it is read

With n the number of test theorems (504 in development: 1% is 6; 1178 registered: 1% is 12), at
each budget:

* **Validity.** Every proof accepted by the checker alone; every generation within its allowance;
  every test on the same n theorems.
* **(a) No generation below the one before**: T4 not below T3, T5 not below T4, T6 not below T5.
* **(b) A further gain**: T6 at least 1% of n above T3, with more gained than lost.
* **(c) More than the whole compute from nothing**: T6 at least 1% of n above TQ6, with more gained
  than lost.
* **(d) More than their compute at the third generation**: T6 at least 1% of n above TR, with more
  gained than lost.
* **The second half extends to six generations** if (a) to (d) hold **at both budgets**. Anything
  else is recorded as what it is: which of the four failed, at which budget, by how much.
* Reported beside: reach per generation and per subsection of the train part; events and observers
  per model; the steps T2−T1, T3−T2, T4−T3, T5−T4, T6−T5; counts per section of the test; kernel
  refusals; units and CPU.

The development reading is not a gate: the registered test is run whatever the development tests
show, and both are reported.

### What is expected, said beforehand

* The reach still rises, by less each time: each generation proved about 40 to 50 more than the
  one before, and the theorems left are the further ones.
* R makes the model of generation 4 or one close to it: its first attempts are generation 4's, and
  retries have proved nothing so far. If so, (d) asks that the sixth be 1% above the fourth.
* The improver reaches its 40 observers at about the sixth generation.
* T4 a little above T3. T5 and T6 level with T4 to within what two models of this kind differ by
  (in the propositional pool that was more than 1% of the test). So (a) or (b) is more likely to
  fail than to hold at one of the two budgets, and the extension as a whole more likely to fail
  than to hold.
* A chain that levels here would not unsay amendment 7. It would say where this mechanism's three
  fixed things are spent: a train part of 354 theorems, a grammar of 95 observers with at most 40
  chosen, and a bank whose retries prove nothing.

## What a reading that holds would and would not say

That the chain of amendment 7, unchanged, is still improving at its sixth generation on theorems
none of its models learned from, by more than the compute explains, under rules fixed before. It
would still be one mechanism in one form, with its designer's primitives and way to spend, matched
in units and not in CPU; it would not be a result on the reserves or the sealed targets; and
nothing in it is evidence about artificial general intelligence or about a process without limit.

## After these runs

* If generation 6 reaches further into the train part than generation 5, three more generations
  (7 to 9) are run the same way, in development only, to see where the reach stops.
* What changes when the chain levels (a train part that moves on, a grammar the improver can
  extend, a bank that stops retrying what does not yield) is a different mechanism and needs its
  own plan. Any section of `set.mm` not yet read stays closed until the Owner opens it.
