# Design z in development: the account (2026-11-29)

Development only. The plan (committed and pushed before the runs, commit `a887e74`) is `PLAN.md`;
the reader, committed with it, wrote `reading.json`. Records: `rsi6/runs/dev-proof-z-chain.json`,
`rsi6/runs/dev-proof-z-test-M3-*.json`; T0, the prover of the form, T1, T2 and TQ are design x's
records, which the reader accepted because design z's M1 and M2 are design x's (their states are
equal).

**By the plan's reading the second half is not shown: at 100,000 units the third model proves 2
theorems fewer than the second.** At 20,000 units every part holds. Every proof was accepted by
the checker.

## The chain

* Generations 1 and 2: design x's searches, run again to keep their events. The first is identical
  to design x's row for row; the second proves the same 235 theorems, with one retry one unit
  shorter (design y's driver hands on the model its record stores, rounded to six decimals). Their
  records cover one kind each (the second proves 36 of the 190 theorems of the equivalence
  section), so M1 and M2 are made by design x's improver and are design x's M1 and M2.
* Generation 3: design x's third search, run again: the same 672 theorems (201, 112, 359), the
  same 80,793,099 units. Its record covers the three kinds (201 of 202, 112 of 190, 359 of 458;
  433, 309 and 900 events), so M3 is made by design y's rule over them. From M2's 21 observers it
  added 8 and removed 8, ending with 21: five new (`age|slot`, `fit3|hsize`, `hsize|new`,
  `rare|same`, `fit3|depth`) and five of M2's gone (`fit3|new`, `dsize|hsize`, `rare|slot`,
  `fit2|fit3`, `fit2`). Design x's M3 had kept all of M2's and added nine. 92 seconds.

## The tests

| | T0 | prover of the form | T1 | T2 | **T3 (design z)** | TQ | design x's T3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20,000 units | 166 | 356 | 574 | 586 | **591** | 574 | 596 |
| 100,000 units | 396 | 422 | 628 | 648 | **646** | 628 | 645 |

| | 20,000 units | 100,000 units | needed |
| --- | --- | --- | --- |
| T2 − T1 (gained / lost) | +12 (27 / 15) | +20 (35 / 15) | 8, more gained |
| T3 − T2 | +5 (24 / 19) | **−2** (18 / 20) | not below 0 |
| T3 − TQ | +17 (38 / 21) | +18 (36 / 18) | 8, more gained |

By section at 100,000 units the third model against the second: disjunction 96 against 97, mixed
connectives 87 against 81, the later sections 463 against 470. Design x's third model had the same
shape (96, 85, 464).

## What it says

Two third models made differently from the same record — one keeping every observer it inherited
and adding nine, one keeping what predicts a later kind from earlier ones — both prove about as
many test theorems as the second model at 100,000 units (645 and 646 against 648) and a few more
at 20,000 (596 and 591 against 586). Both gain on the mixed connectives and lose on the later
sections, the furthest from the train part. The record of the third generation is three times the
second's, and 900 of its 1642 events come from one kind, conjunction; what the third step adds is
what helps on kinds like those it has, and it costs a little on kinds furthest from them. The chain
improves once on sections none of its models read, robustly at both budgets, and then holds level
at the deeper budget: the plan's second half asks for one more step than that.

Development, with forking paths: design z's first two models are design x's, chosen knowing their
tests; the test part has now been read by four designs. Nothing is registered.
