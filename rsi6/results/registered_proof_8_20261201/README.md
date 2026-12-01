# Amendment 8, the further generations of design x's chain: what the registered test shows (2026-12-01)

Registered in `rsi6/registry/amendment_8.json` and recorded in the ledger (record 9908) before any
of its tests was run; the tests and the reading are records 9909 to 9919. Driver
`rsi6/experiments/test_proof_registered_8.py`; outputs `outputs/` (their digests are in the
ledger); reading `reading.json`. The plan is `../generations_20261201/PLAN.md`. Sixteen jobs on
GitHub-hosted runners (workflow run 46633287608); every proof was given to the kernel's checker
again before anything was recorded.

The test is amendment 7's: the same 1178 theorems (alternative axiom systems of propositional and
predicate logic; set theory from class abstractions to proper substitution), every earlier
statement as library, one attempt a theorem, the same code of the search. No section of `set.mm`
was opened. No model has learned from these theorems.

## By the registered rules

**The second half extends to six generations: all four rules hold at both budgets.**

| proved of 1178 | T3 | T4 | T5 | T6 | TR | TQ6 (= T1) |
|---|---|---|---|---|---|---|
| 20,000 units | 716 | 724 | 725 | 735 | 722 | 596 |
| 100,000 units | 779 | 789 | 801 | 807 | 785 | 679 |

* **(a) No generation below the one before**: +8, +1, +10 and +10, +12, +6. Holds.
* **(b) The sixth at least 12 above the third, more gained than lost**: +19 (45 gained, 26 lost)
  and +28 (48, 20). Holds.
* **(c) The sixth at least 12 above TQ6**: +139 and +128. Holds. Nothing learned with six times
  the allowance proved the first generation's 36 train theorems and made the first generation's
  very model, so TQ6 is amendment 7's T1 and was not run again.
* **(d) The sixth at least 12 above TR**: +13 (35 gained, 22 lost) and +22 (40, 18). Holds, with
  one theorem to spare at 20,000 units.

## What it is, and how thin

* The chain of amendment 7, unchanged, is still improving at its sixth generation on theorems
  none of its models learned from, and what three more generations add is more than M3's search
  makes of the same compute in one generation.
* The steps are small. Amendment 7's were +83 and +37 at 20,000 units; these are +8, +1 and +10.
  Six generations stand 139 above the first and 19 above the third. One rule holds by one theorem
  and one step is a single theorem; between two models of this kind about twenty theorems change
  hands each way.
* In development, on design p's 504 theorems, the same rules hold at 20,000 units (310, 314, 318
  after 306; R 305) and **fail at 100,000**: the fourth generation proves 329 where the third
  proves 333. The plan said the development reading is not a gate and that both are reported.
* The amendment's prediction was "about as likely to fail as to hold".

## What is not claimed

One mechanism, design x, in formal proof, with its designer's primitives, grammar and way to spend.
It runs in no other environment of this package: it is not the directive's domain-independent
mechanism, and the Owner said so (instruction 28). The theorems are amendment 7's and their counts
for five earlier tests were known when this was registered. Not a result on the reserves or the
sealed targets. Matched in units, not CPU. Nothing here is evidence about artificial general
intelligence or about a process without limit.
