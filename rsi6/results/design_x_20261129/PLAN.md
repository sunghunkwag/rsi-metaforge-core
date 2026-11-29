# Design x in the proof form: plan, fixed before the runs (2026-11-29)

Development only, like `../design_w_20261129/`: the same pool (the propositional calculus of
`set.mm` at the pinned commit), the same checker. The design is in `DESIGN.md`. This plan answers
instruction 23 (`../../OWNER_DIRECTIVE.md`): a different mechanism for the half of the hypothesis
that design w did not show.

## What was looked at before this plan was fixed

* **Every run of design w**, over the whole pool. Its tests read the sections this plan tests on:
  with design w's models, of the 769 theorems from "Logical disjunction" on, nothing learned
  proved 166, the prover of the form 356, M1 523, M2 529, M3 530, MQ 525; design w's bank with
  learning (WD) proved 368 of them with its own library. This plan's test part is therefore
  development, not unread; what it can say that is new is about design x's models.
* **Probe 1** (`scripts/probe_x.py`; outputs `probe_x.json`, `probe_w.json`). Generations on the
  first two sections with the library of arm C (every earlier statement of the database), one
  attempt at 50,000 units, each model read on the third section (conjunction, 458 theorems) at
  20,000 units. Generation 1 proved 323 of the 392; later generations 365 to 377. On the third
  section design w's models proved 398, 393, 392, 392 and design x's 418, 416, 420, 419. A richer
  model is better at one step; with library C the train part is covered by the first generation
  and nothing compounds.
* **Probe 2** (`scripts/diag_human.py`, output `diag_human.out`). For the 40 theorems of the third
  section that design x's first model of probe 1 did not prove: the database's own proofs, with
  library C, have a median of 3 steps; each step's assertion is ranked between about 10th and
  100th of 300 to 700 candidates and costs 5 to 10 bits. Nothing was tuned on it.
* **Probe 3** (`scripts/replay.py`, output `replay.json`). The proofs design w's bank with learning
  found in the first two sections with its own library
  (`../design_w_20261129/proofs_first_two_sections.json`), replayed as events; models made from the
  first section's proofs alone and from both sections' (the second lies past the gate of `impbi`
  and `biimp`); each read on the third section with library C at 20,000 units: design w's tables
  386 and 394, design x's improver 398 and 408. Proofs that only a better search reaches make a
  better model for a section neither model saw. This is the reason for the shape below.
* Smoke tests of the driver on the first 40 theorems, and the module's tests.

The three probes read nothing after the third section. They ran the module as it is committed
with this plan; the driver and the tests were written after probe 3.

## The runs

`python -m rsi6.experiments.dev_proof_x {train,control,test}`

* **Train part**: the first three sections (850 readable theorems, before "Logical disjunction").
  **Test part**: the rest of the pool (769 readable theorems: disjunction, mixed connectives, and
  the later sections). No model is made from the test part.
* **A generation** goes through the train part with the model it is handed, frozen, by arm D's
  way to spend with design w's choice of the retry: every theorem brings 200,000 units, a first
  attempt has 100,000, the rest goes to a bank; after ten first attempts in a row fail, the most
  blocked failure whose retry (four times its last units) the bank covers, the earliest among
  equals, is tried again with what is earlier in the database; a retry that proves a theorem is
  followed by one attempt at 100,000 of each failure after it while the bank holds it. Its library
  is the axioms and what it proved itself. The model it hands on is made by design x's improver
  from its own accepted proofs, starting from the observers of the model it was handed.
  Generation 1 searches with nothing learned and makes M1; generation 2 searches with M1 and
  makes M2; generation 3 searches with M2 and makes M3.
* **Control Q**: generation 1 with three times the allowance (600,000 units per theorem, the
  train budget of the three generations together), the same first attempt and rule; it makes MQ
  from its proofs, starting from no observers. Nothing is handed between generations (directive,
  section 5, items 4 and 5).
* **A test** runs a frozen model over the test part, one attempt per theorem, with the library of
  arm C. At two budgets, 20,000 and 100,000 units: T0 (nothing learned), T1, T2, T3 (M1, M2, M3),
  TQ (MQ). Beside them, as a reference and not a competitor, the prover of the form with the same
  library and budgets (Tdepth).
* The search and the improver are deterministic: one run of each. The budgets are arm D's for the
  train part and design w's (20,000) for the test, with one five times larger so that a reading
  does not rest on one budget; none was tuned on these arms.

### How it is read

* **Validity.** Every proof accepted by the checker; every generation spends within its allowance.
* **First half (development).** At each test budget, T1 proves at least 16 test theorems (2% of
  769) more than T0, and of the theorems where the two differ T1 proves more than it loses.
* **Second half (development).** At each test budget: T2 proves at least 8 test theorems (1%)
  more than T1, with more gained than lost; T3 is not below T2; and T3 proves at least 8 more than
  TQ, with more gained than lost.
* Reported beside it: per generation, proved per section, whether it passed `impbi` and `biimp`,
  units, CPU seconds, events, and the observers its improver chose; per test, proved per test
  section, units and CPU seconds; Tdepth.

### What is expected, said beforehand

* Generation 1 and Q are design w's W0D in all but the model's form: about 150 theorems, nearly all
  in the first section, `impbi` at most. MQ is then close to M1, and TQ to T1.
* Whether generation 2 passes the gate is not known. Design w's bank with a model that learned as
  it went proved `biimp` on a fourth retry at 25.6 million units; M1 is frozen, of design x's form,
  and made from the first section only. If generation 2 does not pass it, generation 2 proves
  about what generation 1 did, M2 is close to M1, and the second half fails; the record will say
  that the gate was the cause.
* If generation 2 passes it, probe 3 puts the gain of the next model on a section none saw at
  about 2%; the test part's sections are further from the train part than the third section was
  from the first two, so the gain may be smaller there. T2 against T1 is the uncertain reading;
  T3 against T2 more so, since it needs generation 3 to reach proofs generation 2 did not.
* The first half holds at both budgets.
* Risks: three quarters of design w's units went to retries that proved nothing, and that rule is
  kept; the CPU per unit of design x's search is higher than design w's and grows with the number
  of observers (the arms are matched in units; CPU is reported beside).

## What a reading that holds would and would not say

That a search whose model's form is chosen from its own record, and whose generations each reach
as far into the train part as the model they were handed allows, makes models that are better on
sections none of them read, and that the second of them is better than the first by more than the
first generation's compute repeated three times makes it: in development, on one pool, one split,
one run of each. The way to spend across theorems, the primitives and the grammar are still its
designer's. It would justify a registered test on sections of `set.mm` no search has read, which
the Owner decides; it would not be one, and nothing in it is evidence about artificial general
intelligence.
