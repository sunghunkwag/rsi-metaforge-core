# Design x in predicate calculus: plan, fixed before the runs (2026-11-29)

Development only, on sections no search had read before instruction 24. Design x's mechanism
(`rsi6/learner/design_x.py`: its primitives, its model, its improver, frozen generations through a
train part with their own library and a bank) moved, unchanged in what it learns and how, to the
typed language of `set.mm` (`rsi6/learner/typed.py`) and to the development sections that
instruction 24 fixed (`rsi6/experiments/pred_sections.py`). Driver: `rsi6/experiments/dev_proof_p.py`;
reader `rsi6/experiments/read_proof_p.py`. Called design p in the records.

## Why

In the propositional pool design x showed the first half and one step of the second at both
budgets, and no further step under four improvers (`../design_k_20261129/README.md`); five designs
had read that pool's test part, so a further reading there could not tell a mechanism from a
fork. Predicate calculus gives sections none of them read. What is asked here is whether design
x's chain, as it is, shows both halves on them — the plan is design x's, read the same way.

## What was looked at before this plan was fixed

* The titles of the sections of `set.mm` after the pool and their numbers of statements (to fix
  instruction 24's allocation); no statement or proof of the kept sections was printed or used.
* Every human proof of the three development sections was given to the kernel's checker (all 860
  accepted); only the verdicts were looked at. The types of their variables (753 theorems with
  setvar and wff variables, 106 with setvar only, 1 with wff only) and how many have distinct-
  variable conditions (346).
* The typed search with nothing learned on the first 80 development theorems, one attempt at
  20,000 units with every earlier statement as library: 30 proved, none refused by the kernel.
* A smoke test of the driver on the first 54 theorems of the train part, with a small bank (20,000
  units a theorem): nothing learned 14, a model made from those proofs 34. Nothing from the test
  part was run before this plan was committed.

## The runs

* **Train part**: Tarski's system S2, 354 theorems. **Test part**: the auxiliary axiom schemes
  (379) and uniqueness and unique existence (125): 504 theorems. No model is made from the test part.
* **A generation** goes through the train part with the model it is handed, frozen, by design x's
  bank: every theorem brings 100,000 units, a first attempt has 50,000 (half of design x's, for
  the CPU a unit costs here), the retry and catch-up rules unchanged. Its library: every statement of
  the propositional pool, the axioms and definitions of the train part as they come, and what it
  proved itself. M1 from generation 1 (nothing learned), M2 from generation 2 (with M1), M3 from
  generation 3 (with M2); each model handed on as its record stores it.
* **Control Q**: generation 1 with three times the allowance; MQ from its record.
* **Tests**: each model frozen, one attempt per test theorem, every earlier statement (except the
  kept section's) as library, at 20,000 and 100,000 units: T0 (nothing learned), T1, T2, T3, TQ.
  The prover of the form has no typed version and is not run.
* One run of each; the search and the improver are deterministic.

### How it is read

Design x's rules with this test part's size (504 theorems: 2% is 11, 1% is 6), at each budget:

* **Validity.** Every proof accepted by the checker; every generation within its allowance.
* **First half.** T1 at least 11 above T0, more gained than lost.
* **Second half.** T2 at least 6 above T1, more gained than lost; T3 not below T2; T3 at least 6
  above TQ, more gained than lost. **At both budgets.**
* Reported beside: per generation, proved per subsection of the train part, units, CPU, events,
  observers; per test, proved per section; kernel refusals before acceptance.

### What is expected, said beforehand

* The first half: likely, as in the pool; the smoke test shows the model helping on the train part.
* The reach: each subsection of S2 introduces an axiom scheme; whether a generation's model takes
  the next generation further, as in the pool, is the first thing the records will show.
* The second half: not known. In the pool the same mechanism made one step and then held level at
  the deeper budget. What would be new here is that the sections are fresh to every design.

## What a reading that holds would and would not say

That design x's chain, unchanged, shows both halves in development on sections no design had read,
at two budgets. It would be the case for registering a test on the kept sections (the Owner's
decision; a draft would follow). It would not be a registered result, and nothing in it is
evidence about artificial general intelligence.
