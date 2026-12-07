# A paired second reading of amendments 7 and 8 (post hoc, 2026-12-07)

The registered readings of amendments 7 and 8 stand as registered. This folder reads the same
outputs a second time, theorem by theorem, with the rules that registrations from 2026-12-07 on
must use (`rsi6/RESEARCH_PLAN.md`, section 14): the exact McNemar test on the theorems where two
arms differ, and Holm's correction across the comparisons that decide one claim together, at a
family-wise level of 0.05. It was written after the registered readings were known, so it is a
second reading and not a registered one.

`reading.json` is written by `python -m rsi6.experiments.reread_proof_paired --out reading.json`.
Before reading, the module checks that the counts it recovers from the outputs equal the counts in
each amendment's `reading.json`; they do. Every proof in those outputs was also checked again by a
second, independently written Metamath checker (`rsi6/experiments/independent_check.py`): 12,095
proofs, none rejected.

## Amendment 7 (generations 1 to 3): holds under the paired rules

| comparison | 20,000 units | 100,000 units |
| --- | --- | --- |
| T1 against T0 (first half) | +410 (411 gained, 1 lost), p < 1e-100 | +370 (374 / 4), p < 1e-100 |
| T2 against T1 | +83 (98 / 15), p = 4e-16 | +78 (87 / 9), p = 4e-17 |
| T3 against TQ | +106 (125 / 19), p = 3e-20 | +83 (101 / 18), p = 3e-15 |
| T3 against T2 (not a family member) | +37 (56 / 19), p = 2e-5 | +22 (42 / 20), p = 0.007 |

Every comparison of the family survives Holm's correction at both budgets.

## Amendment 8 (generations 4 to 6): holds at 100,000 units and not at 20,000

| comparison | 20,000 units | 100,000 units |
| --- | --- | --- |
| T6 against T3 (rule b) | +19 (45 / 26), p = 0.032, Holm 0.064: **does not hold** | +28 (48 / 20), p = 0.0009, Holm 0.004: holds |
| T6 against TQ6 = T1 (rule c) | +139 (152 / 13), p < 1e-30 | +128 (139 / 11), p < 1e-28 |
| T6 against TR (rule d) | +13 (35 / 22), p = 0.111, Holm 0.111: **does not hold** | +22 (40 / 18), p = 0.005, Holm 0.016: holds |

The single steps, which rule a only asks not to go down, are not distinguishable from no change on
their own:

| step | 20,000 units | 100,000 units |
| --- | --- | --- |
| T4 against T3 | +8 (26 / 18), p = 0.29 | +10 (23 / 13), p = 0.13 |
| T5 against T4 | +1 (16 / 15), p = 1.0 | +12 (25 / 13), p = 0.07 |
| T6 against T5 | +10 (24 / 14), p = 0.14 | +6 (21 / 15), p = 0.41 |

## What this says

* The registered statement that the second half extends to six generations at both budgets rests,
  at 20,000 units, on threshold rules that a paired test does not support: the sixth model is
  not distinguishable from the third (Holm 0.064) or from one generation given three times the
  allowance (p = 0.11). At 100,000 units the extension holds under the paired rules.
* The gains shrink by generation: +410, +83, +37, then +8, +1, +10 at 20,000 units. Three
  generations carry the chain; after them its steps are within the variation of single runs.
* Unchanged by this reading: every comparison of amendment 7 holds, and every registered proof
  is valid under two independent checkers.
* Units, not CPU, were matched. With a model, a test costs about 4 to 8 times the CPU per unit of
  the search with nothing learned (summed per arm from the outputs; machines differ between jobs,
  so this is approximate). The first half survives that: at 20,000 units the first model proves
  596 theorems with less CPU than the search with nothing learned spends proving 309 at 100,000.
