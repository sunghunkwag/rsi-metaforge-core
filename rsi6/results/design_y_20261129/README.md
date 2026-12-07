# Design y in development: the account (2026-11-29)

Development only. The plan (committed and pushed before the runs, commit `e6b44cc`) is `PLAN.md`;
the reader committed with it wrote `reading.json`. Records: `rsi6/runs/dev-proof-y-chain.json`,
`rsi6/runs/dev-proof-y-test-M{2,3}-*.json`; T0, the prover of the form, T1 and TQ are design x's
(design y's M1 is design x's M1: the states are equal).

**By the plan's reading the second half fails at its first part, at both budgets: design y's
second model proves fewer test theorems than the first (567 against 574, 611 against 628).**
Every proof was accepted by the checker; every generation spent within its allowance.

## The chain

| generation | searched with | proved of 850 | per section | the gate | events per kind | observers |
| --- | --- | ---: | --- | --- | --- | ---: |
| 1 | nothing learned (design x's search, run again: identical) | 155 | 153, 2, 0 | neither | 299, 5, 0 | 13 (design x's M1) |
| 2 | M1 (design x's search, run again: the same theorems) | 235 | 199, 36, 0 | `impbi` | 421, 110, 0 | **9** |
| 3 | design y's M2 | 237 | 200, 37, 0 | `impbi` | 428, 111, 0 | 8 |

On generation 2's record the second kind counted (110 events), so the improver judged observers by
how well a model fitted on the first section predicted those 110 events: it added three and
removed seven of M1's thirteen, among them `fit3|new` and `age|rare`, the two observers design x's
improver had found strongest. With that model the third generation did not pass `biimp` and
reached 237 theorems, where design x's third generation, searched with design x's M2, reached 672.

## The tests

| | T0 | prover of the form | T1 | T2 (design y) | T3 (design y) | TQ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 20,000 units | 166 | 356 | 574 | 567 | 573 | 574 |
| 100,000 units | 396 | 422 | 628 | 611 | **656** | 628 |

T2 − T1: −7 (17 / 24) and −17 (18 / 35). T3 − T2: +6 and +45. T3 − TQ: −1 and +28.

## What it says

The criterion design y gave its improver — does what is learned on earlier kinds predict a later
kind of the record — is the record's own version of the test, and on a kind the record barely
reaches it misleads: 36 of the equivalence section's 190 theorems, the ones that do not need the
gate, are not a sample of that section. The model it chose predicted them better and searched
worse, on the train part (the third generation stopped at the gate) and on the test part. That is
recorded as design y's failure, and design z changes exactly that.

One reading beside the plan, not part of it: design y's third model, with eight observers and the
weakest penalty, proves 656 test theorems at 100,000 units, more than any model of design x, and
573 at 20,000, fewer than design x's first. A model with few observers spreads its costs, which
pays when the search is allowed to go deep and costs when it is not; the readings of designs x and
z at the two budgets point the same way. How sharp a model should be is a property of the budget
it is searched with, and no improver here chooses it.
