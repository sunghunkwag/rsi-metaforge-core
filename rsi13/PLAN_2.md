# RSI-13, second protocol: the gates once more, with their safeguard where they decide

Written on 2026-12-24 after the first registered test of [`PLAN.md`](PLAN.md) was read, and before any run of this plan. The runs are made from the commit that adds this file. The gates are those of instruction 35 of `rsi6/OWNER_DIRECTIVE.md`.

## Why there is a second protocol

In the first test all comparisons of three rounds in a row hold in five of eight open chains, where the plan had asked for two. **It is not claimed, because the plan's own safeguard failed.** The plan says that a gate is void if it passes one of its two nulls in more than a tenth of the cases. R1 was also run on "the mind before, after a change by lot",
and there it passed in 9 of 40 cases.

Seven of the nine are at level 1. There the mind before is the mind of birth, which knows no rule. The change by lot gives it as many rules as mind 1 has found, of the same shapes with their symbols dealt out anew, and some of these hold: `G/x` or `x*G` are among the jumbles of `G*x`. That brought it 3 to 10 points. To a mind that knows nothing a few simple rules by lot
are no change for nothing, so at this place the null is none. R1 decides nothing at level 1: the rounds need mind 2 to mind 5. RSI-12's plan had counted this null at the levels that decide; the session extended it to all five levels in RSI-13's plan without thinking of this. At levels 2 to 5 it passed in 2 of 32 cases.

The session saw this after the reading, so nothing about it can save the first test. Hypothesis 1 is put to a second one, with new chains.

## What is the same

The system, unchanged: `core/`, `engine.py`, `memory.py`, `learn.py`, `chain.py`, `improver.py`, `joins.py`, `run.py`, `world.py` are those of commit `ff559a8`, from which the first test was made. The units of the levels, the number of tries, the looks, the purses, the world of life. The gates R1, R2 and R3 with all their numbers, the panels S1 and S2, both ways of
testing, Holm's procedure. **Recursive self-improvement is claimed if R3 holds in at least two of the eight chains.**

## What is different

* Eight new open chains, seeds 201 to 208, and no others. Hypotheses 2, 3 and 4 were decided by the first test (2 holds, 3 does not, 4 came as expected) and are not tested again.
* The null "a change by lot" of R1 counts at levels 2 to 5, those at which R1 decides: 32 cases, as many for "itself under another seed". The nulls of R2 count at levels 1 to 3 as before, 24 cases each. More than a tenth, so four or more of 32 or three or more of 24, and the gate is void. The change by lot at level 1 is run and reported all the same.
* The reader applies this rule by itself (`read.py`, `nulls` and `claim`; the program that read the first test had left it out, and the session applied it by hand), and `recheck.py` counts it again with other code.
* The family has grown: 121 deciding tests before RSI-13, 144 in the first test, 128 here. The smallest p has to be below 0.05 / 393 = 0.00013.

The sealed quantities are read for the third time. What the first test said about them has changed nothing in the system.

**If a gate is void again, or if R3 holds in fewer than two chains, the claim is not made, and there will be no third test of this system.**

## The runs

[`runs/registered-2.json`](runs/registered-2.json), started by pushing this commit as the branch `rsi13/run-registered-2`. What the first plan says about jobs that fail and about failures of the code holds here too.

## Predictions

From the first test.

* R3 holds in three to seven of the eight chains.
* R2 holds in five to eight chains in round 1, in seven or eight in rounds 2 and 3, in three to seven in round 4. R1(2) holds in two to six (against `once` it failed four times), R1(3) and R1(4) in seven or eight, R1(5) in one to five.
* The means at 100,000 units: mind 1 40 to 48%, mind 2 56 to 61, mind 3 63 to 67, mind 4 67 to 70, mind 5 68.5 to 71; one long generation with everything that a chain spends 59 to 64.
* r is 0.4 to 0.8 in the first round, and below 0.2 in the three others: no take-off.
* The change by lot passes R1 in none to three of the 32 cases that count, and at level 1 in five to eight of eight. That it passes in four or more, so that the gate is void again, has a chance of about one in seven.

## Record of the runs

* **The run** (2026-12-24, 7:30 to 10:43 KST, commit `13744f0`, workflow run 51453659213): all 57 jobs came to their end. Outputs, reading and re-check: [`results/registered-2/`](results/registered-2/). By the rules of this plan:
  * **R3 holds in four of eight chains**: 206 (all four rounds), 204 and 207 (rounds 1 to 3), 203 (rounds 2 to 4).
  * **No gate is void.** R1 passes the change by lot in 2 of 32 cases and "itself under another seed" in none; R2 passes neither of its nulls in 24 cases each.
  * **So recursive self-improvement is claimed**, as the plan defines it, and there is no third test.
  * r is 0.47, 0.12, 0.09 and 0.02: no take-off.
  * All predictions above came true. At level 1 the change by lot passed in all eight chains, by 3 to 7 points.
