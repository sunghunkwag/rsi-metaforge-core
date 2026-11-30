# Amendment 7: the registered test in the proof form (2026-11-30)

The registration is `rsi6/registry/amendment_7.json`, recorded in the hash-chained ledger
(`rsi6/ledger/main.jsonl`, record 9896, 12:10 UTC) before any of its sections was opened. The
driver is `rsi6/experiments/test_proof_registered.py`; the runs were twenty jobs on GitHub-hosted
runners (workflow run 46416157685, plan `rsi6/runs/proof-registered-7.json`). Their outputs are in
`outputs/`, the same files whose SHA-256 the ledger records. `record` checked every output against
the registration, checked every proof again with the kernel alone, joined the two halves of each
test, and wrote the counts (records 9897 to 9906) and the reading (record 9907, `reading.json`).

**By the registered rules, both halves of the hypothesis hold, at both budgets.**

## What was tested

* **The models**: design x's chain made in predicate calculus (`../design_p_20261129/`): M1, M2, M3
  from its three generations and MQ from the control with the chain's whole train budget in one
  generation, each fixed by the digest of its state; T0 is the same search with nothing learned.
  None of the models was made from anything in the tested sections.
* **The sections**, none read by any search before: "Other axiomatizations related to classical
  propositional calculus" (158 theorems), "Other axiomatizations related to classical predicate
  calculus" (45), and set theory from "Elementary properties of class abstractions" through "Proper
  substitution of classes for sets into classes" (975). n = 1178 theorems the typed search can read.
* **The test**: one attempt per theorem, every earlier statement of `set.mm` as the library, at
  20,000 and at 100,000 units. Thresholds 2% and 1% of n: 24 and 12.

## The counts

| test | 20,000 units | other propositional (158) | other predicate (45) | set theory (975) | 100,000 units | other propositional | other predicate | set theory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T0, nothing learned | 186 | 71 | 29 | 86 | 309 | 97 | 30 | 182 |
| T1 (M1) | 596 | 118 | 39 | 439 | 679 | 128 | 40 | 511 |
| T2 (M2) | 679 | 122 | 38 | 519 | 757 | 132 | 40 | 585 |
| T3 (M3) | **716** | 129 | 39 | 548 | **779** | 135 | 41 | 603 |
| TQ (MQ) | 610 | 118 | 39 | 453 | 696 | 130 | 41 | 525 |

## The reading

| | 20,000 units | 100,000 units | needed |
| --- | --- | --- | --- |
| First half: T1 − T0 (gained / lost) | +410 (411 / 1) | +370 (374 / 4) | 24, more gained |
| Second half: T2 − T1 | +83 (98 / 15) | +78 (87 / 9) | 12, more gained |
| T3 − T2 | +37 (56 / 19) | +22 (42 / 20) | not below 0 |
| T3 − TQ | +106 (125 / 19) | +83 (101 / 18) | 12, more gained |

* **First half: holds.** What the first model learned from 36 proofs of Tarski's system S2 raises
  what the same search proves on sections it never read — alternative axiom systems of
  propositional and predicate logic, and set theory with class variables — by 410 and 370 theorems.
* **Second half: holds.** The model made by a search that used the first model is better than the
  first by 83 and 78; the model made by a search that used the second is better again by 37 and
  22; and it is better than the model made by one generation given the whole chain's budget by 106
  and 83. Every part holds at both budgets.
* The registration predicted the first half and said the second was as likely to fail as to hold
  (on the start of set theory, in development, the later models had been level). It held, mostly
  on set theory (439, 519, 548 at 20,000 units); the alternative propositional axiomatizations rise
  a little with each model, and the 45 predicate theorems are level.

## What it does not say

* It is one registered test of one mechanism in one form, formal proof in `set.mm`. It is not a
  result on the reserves or the sealed targets of `rsi6/registry/registration.json`, which this
  package's original protocol names for the hypothesis across kinds of environment.
* The mechanism's primitives, its grammar of observers and its way to spend are its designer's;
  what the system changes is which observers its model has and their weights, from its own record.
  Three generations are measured; whether the steps go on is not.
* Matched in units, not in CPU: with a model a test costs about 2 to 4 times the CPU of the search with
  nothing learned (at 100,000 units 4850 to 6346 CPU seconds against 1596, summed over the two
  machines of a test; CPU is not comparable across machines). The comparisons of the second half
  are between models of the same form.
* The typed search's own check of distinct-variable conditions is incomplete: the kernel refused
  thousands of proofs per test (up to 41,276) before it accepted the ones that count.
* Nothing in it is evidence about artificial general intelligence.
