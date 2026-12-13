# One optimizer across three held-out domains

**Development finding, 2026-12-13.** A five-parameter optimizer learned on
quarterly time series. It then learned to fit two unrelated classifiers and
to optimize resource prices with the same step function. Each new task
started from zero and received 12 gradient calls. Two independent source
streams trained two optimizers, evaluated on separate panels A and B.
None of the three probe domains supplied feedback to the optimizer.

On both panels, mean log probability of the correct class rose at every
transition from G0 through G16 on handwritten digits and chess endgame
outcomes. The allocation bound improved at every transition through G10.
The actual feasible packing value had a common positive run through G7.
The optimizer did not consistently beat a fixed accelerated method on
allocation. This is evidence about **short-budget gradient optimization**
on particular datasets. It does not establish unlimited self-improvement.

![Transfer through generation 16](transfer.png)

The [plot script](../../../studies/recursive_optimizer/plot.py) and the
following table pool individual observations across panels for description.
The registered tests use each panel separately. For the two loss rows
lower is better. Log loss is the negative of the registered log score.

| Measurement | Cases | G0 | G8 | G16 |
|---|---:|---:|---:|---:|
| Digit log loss | 598 | .57485 | .30090 | .22919 |
| Digit accuracy | 598 | 92.31% | 93.81% | 94.15% |
| Chess log loss | 1,065 | .26398 | .18728 | .16298 |
| Chess accuracy | 1,065 | 93.33% | 94.46% | 95.02% |
| Best known value / dual upper bound | 180 | .981152 | .982632 | .982663 |
| Feasible profit / best known value | 180 | .964122 | .968039 | .969039 |

Accuracy sometimes stayed flat or fell as log scores improved. Digit
accuracy on B was unchanged after G7. At G16, 16 digit and 49 chess query
scores were lower than at G0. On the 180 allocations, 89 feasible values
increased, 25 decreased and 66 tied. Every reported packing was checked
against the original capacities. The public instance capacities are
available to this experiment, outside the restricted assignment interface.

## What was recursive

The [optimizer](../../learner/recursive_optimizer.py) learns step length,
momentum and lookahead from a gradient and how well its direction agrees
with the last movement. Its own current step function updates those same
five parameters. A central difference of the mean inner learning curve
supplies the outer gradient. The rule has no domain or generation ID.
Its function family, finite-difference method, source loss and acceptance
test were designed in advance. Only the coefficients and outer momentum
carry across acquisitions.

In each panel each generation used 64 new M4 histories to propose an
update and another 64 to decide whether to accept it. A separate 64
served as a repeated retention check. Across both panels, 4,224 distinct
histories were used. All 32 recursive proposals passed the fresh validation
and retention tests. The reverse-gradient control was rejected on all
16 initial attempts. The retained average fraction of the initial
optimization gap dropped from .14015 to .08785 in A and from .12891 to
.08176 in B. This measures the speed of fitting a lag model on source
histories, without testing forecasts against future labels.

## What explains the gains

At G16, positive differences favor self-application. Values below are
mean score differences on each panel. For classifiers they are in nats
per query. The last control uses its own ordinary gradient and receives
the recursive proposal length, including for rejected proposals.

| Panel and metric | vs ordinary outer step | vs fixed Nesterov | vs same outer length |
|---|---:|---:|---:|
| A digits | +.050020 | +.081218 | +.003999 |
| B digits | +.060779 | +.096292 | +.008431 |
| A chess | +.021463 | +.034648 | +.002090 |
| B chess | +.016898 | +.028243 | +.002217 |
| A bound | -.000122 | -.000571 | +.000018 |
| B bound | -.000187 | -.000582 | +.000070 |
| A feasible | +.000878 | -.000207 | +.000096 |
| B feasible | -.000350 | -.000768 | +.000210 |

The ordinary control learns the same inner rule with the same source
problems and gate, using frozen gradient descent for the outer updates.
Self-application beat it and fixed Nesterov on both classification scores
at G16 (Holm p about .0294 on each). At G8 the length control **beat**
self-application in both classification domains on both panels. By G16
the direction advantage over matched length held after correction only
on digits across both panels. On chess, B had adjusted p = 1. A larger
outer step can explain much of the early advantage.

The first eight steps on all three primary measures survived correction
in both panels. In the extension the first four additional steps on both
classifiers did too. The B chess steps from G12 onward did not. Across all
three primary measures G8 to G9 passed and G9 to G10 did not pass the
corrected test. The two-sided sign flips used 20,000 resamples. The final
Holm family contains all 588 slots, including earlier studies. With this
many tests the smallest raw p-value is about .00005. The repeated values
of .0294 are limited by this simulation resolution.

The statistical units are individual queries or allocation instances
conditional on each fitted model. Queries share support sets and the
digit files lack writer IDs. The two classification datasets use the
same softmax objective. The allocation objective differs, and the
transfer gain there is small. Only two independent training streams
were tested. The continuation reused the original probe cases.

## Cost and records

Initial max/min CPU ratios were 1.126 or lower across the five
derivative-based training arms and 1.125 or lower for acquisition
across all arms. In the continuation, mean acquisition CPU per generation
differed by less than 5% among the three arms in each panel. For the
last eight **outer updates alone**, B used .277 CPU seconds for recursive
and .324 for ordinary. This comparison exceeds 1.15 and is matched in
update count only. No speed advantage is claimed. All static controls
avoid training the optimizer. The length control depends on the recursive
trace and is a diagnostic.

* The [plan](PLAN.md) and code were committed at 890373f and the
  [G0 to G8 states](rules.json) at 26dd219 before [scoring](scores.json).
* The [continuation](CONTINUATION.md) was fixed at 59f6c5a after launching
  primary scoring and before reading its outcomes. The implementation at
  d10198d and [G16 states](continuation.json) at a7f9652 preceded the
  [late outcomes and full corrected tests](late_scores.json).
* Independent replays checked 182,070 score entries including controls and
  repeated checkpoints, 360 accuracy summaries, 96 admission decisions
  across three arms and 32 matched proposal lengths. The largest score
  discrepancy was below 5e-15. These counts include repeated measurements.

## Use a checkpoint or resume the optimizer

The portable [A](session_A.json) and [B](session_B.json) checkpoints
were reconstructed through JSON round trips at each of the 16 boundaries.
Both reproduce the archived optimizer parameters and momentum exactly.
To solve an external differentiable objective with a known gradient
Lipschitz bound, supply a start, gradient and positive scale. A projection
function is optional.

```python
import json
from pathlib import Path
import numpy as np
from rsi6.learner import optimizer_session, recursive_optimizer

path = Path("rsi6/results/recursive_optimizer/session_A.json")
record = json.loads(path.read_bytes())
optimizer_session.verify(record)
x = recursive_optimizer.solve(record["state"], np.zeros(2),
    lambda w: np.array([2*w[0] - 1, 5*w[1] + 3]), scale=5., steps=12)
```

For further meta-updates, `optimizer_session_replay.restore("A")` in
`rsi6.experiments` returns the checkpoint and retention batch from the
pinned source histories. Pass these and two fresh
`optimizer_session.Batch(tuple_of_ids, loss)` objects to
`optimizer_session.advance(record, train, validation, guard)`. Each
loss takes a five-component parameter vector and returns a finite scalar
learning-curve loss, lower being better. Keep task budgets and loss scale
comparable. Persist the returned JSON even on rejection. A rejected
proposal consumes its case IDs and leaves both weights and momentum
unchanged. The caller supplies trustworthy case IDs and the original
guard objective. Digests detect accidental edits, not deliberate relabelling.
No background training is started.

From the repository root with the pinned data installed, run the
[primary commands](PLAN.md) using unused output paths for a replay.
The following commands check the committed artifacts and can regenerate
a portable session in a new file.

```sh
python -m rsi6.experiments.audit_optimizer
python -m rsi6.experiments.audit_optimizer_continuation
python -m rsi6.experiments.optimizer_session_replay --panel A --out new_session_A.json
```

The continuation runner reads the archived primary study by design.
Use `python -m rsi6.experiments.continue_optimizer fit --out new_fit.json`
and `python -m rsi6.experiments.continue_optimizer score --frozen new_fit.json --out new_scores.json`
to reproduce that stage. Keep BLAS and OpenMP at one thread.
