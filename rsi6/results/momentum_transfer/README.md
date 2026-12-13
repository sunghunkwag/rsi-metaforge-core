# Projected momentum from G16 to G24

**2026-12-14.** On 90 previously unused 500-item knapsacks, the learned
optimizer packed **98.58%** of the best known value on average. Fixed
Nesterov packed **98.11%**. The learned rule won 71, tied 2 and lost 17.
The direction held on both panels. The adjusted p-value on feasible value
was .0356 on A and **.0830 on B**, so the full statistical claim failed.
These larger instances come from the same [OR-Library problem family](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/mknapinfo.html).

![Twelve-step packing results on development and new cases](transfer.png)

## What changed

The [previous optimizer](../recursive_optimizer/) fell behind Nesterov
on packing. On all 60 tightest development instances its momentum opposed
descent at steps four and five in the [replay](diagnosis.json). The
[repair](../../learner/projected_momentum.py) removes only the component of
the previous displacement that opposes the observed descent. It keeps the
perpendicular part. It changes neither the lookahead nor the gradient
budget. The same step updates the five coefficients that control the step
itself. This geometric repair was designed by the experimenter. The
learner chooses coefficients and must earn admission of the changed rule.

Both streams resumed their own G16 coefficients and velocity. Each
generation used 64 new quarterly M4 histories to propose an update and
64 others to decide whether to keep it. Each retained the original 64
histories as a check against forgetting. This brought the total to 6,272
distinct histories across the two streams, including 2,048 new ones.
Each proposal needed to improve validation loss while preserving retention
loss. Neither classification nor packing scores entered these decisions.

| Stream | Accepted generations | Rejected generations |
|---|---|---|
| A | 17, 18, 19, 20, 21, 22 | 23, 24 |
| B | 17, 18, 19, 20, 22 | 21, 23, 24 |

G23 and G24 both worsened retention in both streams. A's G24 proposal
would have improved fresh validation by .000041, but worsened retention
by .000056. The gate kept the G22 rules unchanged through G24. A
rejected proposal uses up its cases and counts as a stall.

## Did improvements accumulate?

The common positive streak was **four transitions from G16 to G20**.
Both panels improved at each step on the two classification log scores,
the tightness of the allocation upper bound and even the realized feasible
value. The registered streak uses the first three measures. No single
transition passed every corrected test. The mean on A for feasible value
fell from G21 to G22. Pooling can hide such reversals and individual stalls.

| Development measure | Cases | G16 | G20 | G24 |
|---|---:|---:|---:|---:|
| Digit log loss, lower is better | 598 | .22919 | .21572 | .21335 |
| Digit accuracy | 598 | 94.15% | 94.31% | 94.31% |
| Chess log loss, lower is better | 1,065 | .16298 | .15832 | .15745 |
| Chess accuracy | 1,065 | 95.02% | 95.12% | 95.12% |
| Best known value / dual upper bound | 180 | .982663 | .985609 | .985909 |
| Feasible value / best known value | 180 | .969039 | .976807 | .977515 |

These are pooled case means. Each problem started from zero with 12
gradient calls. Accuracy and feasible value need not follow log probability
and bound quality. The [plot](../../../studies/recursive_optimizer/plot_momentum.py)
uses all cases and shows the plateau.

## Which comparison holds?

| Cases | G24 full | Frozen G16 | Plain continuation | Fixed outer rule with projection | Nesterov |
|---|---:|---:|---:|---:|---:|
| Feasible value, 180 development | 97.751% | 96.904% | 97.022% | 97.549% | 96.953% |
| Feasible value, 90 new | 98.583% | 98.084% | 98.082% | 98.454% | 98.108% |
| Bound ratio, 180 development | 98.591% | 98.266% | 98.302% | 98.514% | 98.324% |
| Bound ratio, 90 new | 99.529% | 99.415% | 99.414% | 99.501% | 99.449% |

The table below gives full minus Nesterov in percentage points. Tests
used two-sided paired sign flips with 20,000 resamples, seed 20261207.
The p-values use the final Holm family of 712 comparisons, including
588 earlier ones, 104 development comparisons and 20 on the new cases.

| Panel | Bound gain | Adjusted p | Feasible gain | Adjusted p | Feasible wins / ties / losses |
|---|---:|---:|---:|---:|---:|
| Development A | +.306 | .0356 | +.724 | .0356 | 64 / 6 / 20 |
| Development B | +.228 | .0356 | +.873 | .0356 | 63 / 11 / 16 |
| New A | +.080 | .0356 | +.531 | .0356 | 38 / 1 / 6 |
| New B | +.081 | .0356 | +.419 | .0830 | 33 / 1 / 11 |

Full beat the plain G16 continuation on both allocation measures on every
panel at equal steps (adjusted p at most .0422). Against the same projection
with a fixed outer rule, the bound improved on all four panels (adjusted
p .0356), but **feasible value had adjusted p = 1 in all four**. These
measurements cannot attribute the packing gains to self-application alone.
Dropping all momentum at a conflict led to zero admissions in 16 attempts.
The two classification endpoints were higher in log score in both panels
but their improvements over G16 were not jointly significant.

### Compute

Acquisition CPU excludes common preparation, scoring and decoding.
Times in seconds below sum the measured generation averages on each panel.
Development includes both classifiers. The larger panel contains only
allocation. A gap above a factor of 1.15 triggered extra Nesterov steps
until the first match within 10%. These additional comparisons are descriptive.

| Panel | Full CPU | Nesterov CPU at 12 | Nesterov calls used | CPU at those calls | Remaining feasible advantage |
|---|---:|---:|---:|---:|---:|
| Development A | .38021 | .28906 | 13 | .34375 | +.569 pp |
| Development B | .34115 | .28125 | 13 | .33854 | +.691 pp |
| New A | .02368 | .02246 | 12 | .02246 | +.531 pp |
| New B | .03052 | .02271 | 16 | .02881 | +.119 pp |

Training took .27344 and .29688 CPU seconds for full on A and B.
For plain this was .25000 and .25391, for the fixed outer rule .28516
and .31641, and for restart .25391 and .28516. Training on B was matched
in units only. No training efficiency advantage is claimed.

## Evidence and replay

* The [plan](PLAN.md) and code were registered at a945c5a, and the
  [states and admission logs](rules.json) were frozen at 902eefe.
* The [development outcomes](scores.json) and the
  [one-use confirmation protocol](CONFIRMATION.md) were committed
  at 526a890. The [new outcomes](confirmation.json) use those same G24
  states. The final corrected development tests are under
  `reading.holm` in this last file, with the prefix `prior/`.
* Independent scalar replay matched 110,322 score entries, 216 accuracy
  summaries and all 10,260 ordered selections at the registered 12 steps.
  Maximum absolute score error was below 7e-15. These counts include
  controls and repeated checkpoints. The audit checks all 64 logged gates.

Run from the repository root with NumPy and single-threaded BLAS and
OpenMP. Use unused output paths when following the [fit instructions](PLAN.md).
The commands below check the archived results and replay both source streams.

```sh
python -m rsi6.experiments.audit_momentum
python -m rsi6.experiments.audit_momentum --confirmation
python -m rsi6.experiments.replay_momentum_session --panel A --out replay_A.json
python -m rsi6.experiments.replay_momentum_session --panel B --out replay_B.json
```

## Continue on another task

The [A](session_A.json) and [B](session_B.json) sessions each retain 3,136
consumed IDs. Replay through JSON after every generation reproduced
both final states exactly. The [session API](../../learner/momentum_session.py)
preserves the rule type as well as the coefficients and outer velocity.
Use the format-2 reader so the projection cannot silently disappear.

```python
import json
from pathlib import Path
import numpy as np
from rsi6.learner import momentum_session as session

record = json.loads(Path("rsi6/results/momentum_transfer/session_A.json").read_bytes())
x = session.solve(record, np.zeros(2),
                  lambda w: np.array([2*w[0] - 1, 5*w[1] + 3]), scale=5., steps=12)
```

For a new meta-update, `replay_momentum_session.restore("A")` in
`rsi6.experiments` returns the reconstructed session and original guard.
Supply two disjoint `session.Batch(tuple_of_ids, loss)` blocks to
`session.advance(record, train, validation, guard)`. Their losses take
`(theta, mode)` and return a finite learning-curve loss on a comparable
scale. Store the returned session even after a rejection. The caller
must supply stable IDs and the original guard objective. A digest detects
accidental edits. Relabelling repeated data can defeat ID checks.
No background training is started.
