# Locked G24 allocation confirmation

The [first repair](PLAN.md) met both directional gates on the original
180 instances. In [development](scores.json), G24 exceeded Nesterov on
both allocation metrics in A and B, including when the reference received
13 steps to match CPU. Both classification log scores finished above G16
in each panel. Only G16 through G20 formed an uninterrupted common run.
Five of sixteen proposed changes were rejected and counted as stalls.

The plan was committed at a945c5a, the rules at 902eefe. Use only the last
G24 checkpoints from the original [rules](rules.json), digest
55bb327354b5c65ac78fa01cca808a89273d076b10efae027dca6b676b64b4b1.
No selection by an intermediate score, no further source training and
no retry using these outcomes. Apply the comparison and paired tests of
the plan to the 45 + 45 unused 500-item problems. The complete family
has 692 + 20 comparisons. Both batch and scalar implementations must
agree on every selected item and on every score within 1e-10.

```sh
python -m rsi6.experiments.momentum_transfer confirm --out rsi6/results/momentum_transfer/confirmation.json
python -m rsi6.experiments.audit_momentum --confirmation
```
