# Prefix replay, fix 1

**Failed.** The [plan](PLAN.md) at 06fccdd and [frozen rules](rules.json)
at f54b5e9 preceded the [scores](scores.json). G0 and G1 match attempt 1
exactly. The replay estimator did reduce some early conflicts. The cosine
between the first two B regression updates changed from -0.49 to +0.73.
No transition improved all four cells.

| Cell | G6 minus G0 | G6 minus batch | G6 minus isolated |
|---|---:|---:|---:|
| A M4 | -.00000224 | +.00000639 | -.00000088 |
| A SRSD | -.00038784 | +.00010601 | -.00019816 |
| B M4 | -.00000402 | +.00000498 | -.00000004 |
| B SRSD | -.00183243 | +.00098909 | -.00028210 |

All four endpoint p-values adjusted to 1 in the 212-test family. The G6
advantage over the linearized control survived correction in A forecasting
and B regression only (adjusted p about .0106). Both controls are below the
original policy in these cells. Max/min acquisition CPU was below 1.001 and
offline training CPU across learned arms below 1.005 on both panels.

One possible source of poor transfer is sensitivity to named experts.
For example the cold B regression quadratic coefficient moved from +.02243
to -.03976 while signed power moved from +.00462 to +.05926. Fifteen of
19 B laws lost score. These observations motivate testing whether the map
should respect arbitrary reordering of an expert library. They do not prove
a cause. The additional confirmation sample remains unscored.
