# Exchangeable update, fix 2

**Failed the streak test.** The [plan](PLAN.md) at 28d5641 and
[rules](rules.json) at bd31148 preceded the [scores](scores.json).
All endpoints were positive. The sole common positive step was G3 to G4.
No step met the joint effect floors. The A regression endpoint changes
sign if one particular law is removed.

| Cell | G6 minus G0 | Holm p | G6 minus batch | G6 minus isolated |
|---|---:|---:|---:|---:|
| A M4 | +.000000023 | 1 | +.000000139 | +.000000034 |
| A SRSD | +.000003717 | 1 | +.00004538 | -.00000499 |
| B M4 | +.000000253 | .0392 | -.000000157 | +.000000103 |
| B SRSD | +.000109682 | 1 | -.00003359 | +.00000945 |

The B M4 endpoint alone survived the 260-test correction. Its magnitude
is below the development floor. Neither the recurrence nor the transfer
comparison passed. Acquisition CPU ratios were below 1.001 and training
ratios across learned arms below 1.006. No confirmation was triggered.

Symmetry removes most of the proposed change. On A forecasting the
Frobenius distances per wave were .0219, .0085, .0108, .0056, .0121 and
.0057, each far below the .125 radius. Under permutation symmetry a
single constant expert-bias update can only scale the support bias vector
apart from an irrelevant offset. This suggests testing a correction that
can distinguish experts by their individual performance on the current
task's observation backtests.
