# One cold update, attempt 1

**Failed.** None of the six transitions improved both forms on both panels.
The [plan](PLAN.md) and code were committed at 0728200 and the [rules](rules.json)
at 2ea1324 before [scoring](scores.json). All measurements are development data.

| Panel | Form | G0 | G6 | G6 minus G0 | G6 minus batch | G6 minus isolated |
|---|---|---:|---:|---:|---:|---:|
| A | M4 | .93326976 | .93327053 | +.00000078 | +.00000189 | +.00000024 |
| A | SRSD | .68746142 | .68744272 | -.00001870 | +.00000789 | -.00004778 |
| B | M4 | .93403223 | .93402869 | -.00000353 | +.00000069 | -.00000102 |
| B | SRSD | .70086383 | .70189000 | +.00102617 | +.00043396 | +.00025693 |

All four endpoint p-values were 1 after Holm over 164 comparisons. The four
positive margins over linearization were small and none survived correction.
The older shared-gradient reference beat full on both M4 panels (adjusted
p = .0082 on each). The isolated learner beat full in two cells. No evidence
establishes either sustained improvement or a transfer advantage.

For one acquisition, the maximum/minimum measured CPU ratio was below 1.002
in both panels. The same held across the five offline training costs. The two
static references needed no offline training. Reconstructing the softmax,
metrics and norms with `python -m rsi6.experiments.audit_update_rule` checked
102,263 scores, maximum absolute difference 6.67e-16 or less.

Successive matrix changes conflict. For example, the cosine between the third
and fourth M4 changes on B was -0.71. The second and first SRSD changes on B
had cosine -0.49. Each regression wave offered only five or six laws to
estimate the new rule. The next attempt will test whether using the whole
prefix to estimate the same derivative reduces this instability.
