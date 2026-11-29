# Design x in development: the account (2026-11-29)

Development only. The design is in `DESIGN.md`, the plan (committed and pushed before the runs,
commit `148014c`) in `PLAN.md`, the reader (`rsi6/experiments/read_proof_x.py`, committed before
any record) wrote `reading.json`. The records are `rsi6/runs/dev-proof-x-*.json`. One run of each,
one machine with two cores.

**By the plan's reading: the first half holds at both test budgets; the second half holds at
20,000 units and not at 100,000, where the third model proves 3 theorems fewer than the second.
The plan asked for both budgets, so the second half is not shown.** Every proof was accepted by
the checker and every generation spent within its allowance.

## The generations

Each goes through the 850 theorems of the first three sections with its own library and the model
it was handed, frozen, at arm D's allowance; its model is made from its own accepted proofs.

| generation | searched with | proved | implication and negation (202) | equivalence (190) | conjunction (458) | `impbi` | `biimp` | units | CPU s | events | observers |
| --- | --- | ---: | ---: | ---: | ---: | :---: | :---: | ---: | ---: | ---: | ---: |
| 1 | nothing learned | 155 | 153 | 2 | 0 | no | no | 169.8 M | 1987 | 304 | 13 |
| 2 | M1 | 235 | 199 | 36 | 0 | yes | no | 169.7 M | 2865 | 531 | 21 |
| 3 | M2 | **672** | 201 | 112 | 359 | yes | yes | 80.8 M | 1515 | 1642 | 30 |
| Q | nothing learned, 3 × the allowance | 155 | 153 | 2 | 0 | no | no | 509.2 M | 5253 | 304 | 13 |

How far a generation gets depends on the model it was handed, and the steps compound: with M1 the
search proves `impbi` on a retry of 6.4 million units and 34 more theorems of the equivalence
section; with M2 it proves `biimp` on its fourth retry (7.7 million of 25.6 million used), then 359
of the conjunction section, 643 of its 672 theorems at a first attempt, and leaves 89 million units
of its allowance unspent. The control with three times the allowance and nothing learned proves the
same 155 theorems as generation 1 (a retry of `impbi` at 25.6 million units fails); its 437
million units of retries prove one theorem. Its record makes exactly M1 (the same observers and
weights), so TQ is T1.

## The tests

Each model frozen, one attempt per theorem of the 769 from "Logical disjunction" on, the library
of arm C.

| model | 20,000 units | disjunction (106) | mixed (110) | later (553) | 100,000 units | disjunction | mixed | later |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T0, nothing learned | 166 | 41 | 18 | 107 | 396 | 60 | 34 | 302 |
| Tdepth, the prover of the form (reference) | 356 | 62 | 41 | 253 | 422 | 74 | 49 | 299 |
| T1 (M1) | 574 | 89 | 67 | 418 | 628 | 97 | 77 | 454 |
| T2 (M2) | 586 | 91 | 71 | 424 | **648** | 97 | 81 | 470 |
| T3 (M3) | **596** | 93 | 77 | 426 | 645 | 96 | 85 | 464 |
| TQ (MQ, which is M1) | 574 | 89 | 67 | 418 | 628 | 97 | 77 | 454 |

## The reading

| | 20,000 units | 100,000 units | needed |
| --- | --- | --- | --- |
| First half: T1 − T0 (gained / lost) | +408 (408 / 0) | +232 (232 / 0) | 16, more gained |
| Second half: T2 − T1 | +12 (27 / 15) | +20 (35 / 15) | 8, more gained |
| T3 − T2 | +10 (25 / 15) | **−3** (21 / 24) | not below 0 |
| T3 − TQ | +22 (41 / 19) | +17 (38 / 21) | 8, more gained |

* **First half: holds** at both budgets. What design x's first model learned from 155 proofs of
  the first section raises what the same search proves on sections with connectives it never saw
  by 408 and 232 theorems, losing none. Design w's first model, on the same 769 theorems at 20,000
  units, had proved 523.
* **Second half: not shown.** The second model is better than the first at both budgets, and the
  third better than the control at both; at 20,000 units every part holds. At 100,000 units the
  third model proves 645 against the second's 648, so "T3 is not below T2" fails, by 3 theorems with
  45 changing hands.

## What missed, and what the record says about it

* **The third model does not use what its generation reached.** Generation 3 proved nearly three
  times as many theorems as generation 2, and its model, made from three times the events, is
  better at 20,000 units (+10) and slightly worse at 100,000 (−3). A check made after the reading,
  on the train part's record only (`scripts/diag_temp.py`, output `diag_temp.out`; not part of the
  plan; the events replayed from generation 3's proofs): with its weights fitted on two of the
  three sections and read on the third, M3's 30 observers predict the held-out
  section's choices worse than M2's 21 for two of the three sections (first section −1.992
  against −1.947 nats per event, third −2.304 against −2.251) and the same for the second. The
  improver judges an observer on two folds of theorems, which share their sections; it admits
  observers that help inside a section and not across sections, and it cannot remove an observer
  it inherited. That is what design y changes.
* **The control is weaker than its compute.** With nothing learned, three times the allowance
  buys no theorem: the bank sinks it into retries of the gate (437 million units, one theorem).
  The second half's comparison with Q is therefore a comparison with M1.
* **Matched in units, not in CPU.** In the tests a unit with design x's models costs 33 to 51
  microseconds of CPU, with nothing learned 10, with the prover of the form 5.4; in the
  generations 11.7 to 18.7. The comparisons of the second half are between models of the same form.
* **The test part is development.** Design w's runs had read it; design x's probes did not.
* Every proof of every generation is in `proofs_chain.json` and `proofs_control.json`; the kernel's
  checker alone accepts all of them (155, 235, 672 and 155), and none uses a theorem its own
  generation had not proved earlier in the database.
* One run of each; the search and the improver are deterministic.

## What the reading says and does not say

In development, on one pool and one split: a search whose models are chosen by its own record
reaches further into its train part with each generation (155, 235, 672 theorems), and the second
model it makes is better than the first on sections none of them read, by more than three times
the first generation's compute makes it. Whether that carries one more step depends on the test
budget, so the plan's second half is not shown. Nothing is registered; nothing is evidence about
artificial general intelligence.
