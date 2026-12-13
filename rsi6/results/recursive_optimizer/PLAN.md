# Can a learned optimizer also improve its own learning?

Registered 2026-12-13 before fitting and scoring. The [previous line](../update_rule_fix3/)
ended after the initial attempt and three repairs. Its best development
streak did not repeat. Here the object that persists is an optimizer,
with an explicit self-application control. This opt-in development study
does not alter the scheduled tracks, sealed categories or incumbent.

## A shared step

Start with five zero coefficients (a,b,c,d,e). For any shape of real
parameters x and previous displacement v, take exactly one gradient at
x + .45 tanh(e) v. Let h be the negative gradient divided by a supplied
smoothness scale. Set s to the cosine between h and v, or zero if the
product of their lengths is at most 1e-30. The new point is the projection
of x + (1 + .30 tanh(a + b s)) h + .90 tanh(c + d s) v. Remember the
actual projected movement. Neither domain identity nor generation enters
this function. Task weights and their movement start at zero on every probe.

The recursive arm uses this same function to move its own five parameters,
using their current values as the controller. Its outer gradient is the
central difference (offset 1e-5) of the source learning curve in each
coordinate. The controller stays fixed while differentiating a proposal.
In each panel calibrate the common outer scale once to the length of
the initial source gradient divided by .09, floored at 1e-8. Hold fixed.

## Source training, admission and controls

Independently fit A and B. Partition 2,176 distinct 60-observation M4
quarterly histories, excluding the kernel sample, old forecast prefix and
all earlier transfer panels. No published future continuation is used.
The hash-ordered panel assignment and partitions have digest
2e46b634df1a88833d143d6bb0538807e0e61f6431c35b8776c87f03e6b2283b.
Each task is empirical ridge optimization on a series standardized within
its history, predicting the next value from 12 lags, regularization .001.
Scale by the largest Hessian eigenvalue. The meta-loss averages remaining
objective gap relative to the zero-start gap over all 12 inner steps and
series. Exact solutions normalize source feedback only. This does not
measure forecasting accuracy.

Reserve 64 histories per panel for retention. Each of eight generations
receives a new 64 for the proposal and a disjoint 64 for admission. Accept
only if mean validation loss drops by more than 1e-12 and mean retention
loss increases by at most 1e-12. Reject by restoring both coefficients
and momentum. Record a rejection as a stall. Repeated retention checks
make the retention block part of development. No probe supplies feedback.

* Ordinary uses the initial gradient step as outer optimizer throughout,
  while differentiating through the evolving inner rule.
* Linear accumulates gradients evaluated at the initial rule only.
* Reset starts both levels afresh on each wave.
* Reverse uses the opposite proposal gradient and the same admission gate.
* Skills keeps fitted mean lag weights when approved, with the rule fixed.
  These are usable in later lag fits. No downstream probe shares that
  feature space, so its cold performance should equal frozen.
* Frozen is gradient descent at the supplied inverse smoothness scale.
* Accelerated is a fixed Nesterov control with unit normalized step and
  lookahead and momentum i/(i+3) at zero-based iteration i.

Freeze the code, then all states and admission logs in Git before any
real probe outcome is computed. Use no best-checkpoint selection.

## Three held-out acquisition domains

Score G0 through G8 at 12 gradient calls on exactly the same cases. Both
panels use disjoint support and query rows and independent source training.

* Optical digits and chess endgame classification use the pinned scikit-learn
  1.9.1 data files, read directly. Hash features, alternate within each label
  for A and B and keep the last nearest third per class as queries. Digits
  has 601/300 and 598/298 support/query rows. Chess has 1066/533 and 1065/532.
  The metadata digest is
  1fbab13532ac39951af85742ea32a282ac2258ff8dd415573d5f6813093b2a33.
  Fit softmax regression with support-only standardization, an intercept,
  and .001 ridge on every coefficient. Use half the largest empirical
  Gram eigenvalue plus .001 as the smoothness bound. Score log probability
  assigned to the true class per query (higher is better). Also report
  argmax accuracy. The inputs are separate examples, not verified separate
  writers. Chess labels measure endgame classification, not playing strength.
* For allocation use all 180 released multidimensional knapsacks, hash
  stratified into 90 per panel. Metadata digest
  0eecd988549f8e1885a76ff817e5f45dbc797bfeab7dd39a494b14a9a11e5000.
  Scale profits and constraint rows by their means. Optimize the
  softplus Lagrangian dual with temperature .1 from zero nonnegative
  prices and scale ||R||_2^2 / .4 for normalized resource matrix R.
  The primary metric is published best feasible value divided by the
  **unsmoothed** dual upper bound, capped at one. Separately measure the
  actual feasible profit ratio from descending reduced-cost greedy fill,
  verify capacity and re-score with the published adapter. The probe uses
  public capacities directly, outside the kernel's assignment view. A
  tighter upper bound alone does not imply a better packing.

## Decisions

For a fixed domain pair, require at least two simultaneous positive mean
steps (>1e-12) on both panels, plus G8 above G0 in both domains on both
panels. Report all pairs and the stricter three-domain test. A stall or
reversal breaks the streak. Count all primary and secondary comparisons
in one Holm family. The 356 earlier slots plus eight cells times 15
(eight transitions, one endpoint equal to frozen, six further controls)
give 476. Use the previous two-sided paired sign flips by query example
or knapsack (20,000 resamples, seed 20261207). A statistical pass requires
corrected p <= .05 on every qualifying step and endpoint. To attribute
additional benefit to self-application, separately require G8 to beat
ordinary with correction in both panels of each claimed domain. Report
the accelerated comparator independently. Significance is conditional
on these fixed tasks and data splits. Two classification datasets alone
do not establish transfer to different objective types.

Record interleaved process CPU on one BLAS thread for each trained arm
and for each cold acquisition, averaging eight and three calls from the
same parent respectively. Count all 12 gradient calls in the probe,
excluding common construction of input arrays, scoring and I/O. Compare
the two classifiers and all allocations together as one acquisition
workload across all checkpoints. If an acquisition comparison exceeds
1.15 in CPU ratio, increase the cheaper arm one useful step at a time up
to 24, recording the first within 10%. If unmatched, report units only.
Compare training costs separately for the five derivative-based arms.
If the training ratio exceeds 1.15 without a matched run, make no
training efficiency claim. No claim of equal total cost against controls
that do not train the optimizer.

```sh
python -m rsi6.experiments.dev_recursive_optimizer fit --out rsi6/results/recursive_optimizer/rules.json
python -m rsi6.experiments.dev_recursive_optimizer score --out rsi6/results/recursive_optimizer/scores.json
python -m rsi6.experiments.audit_optimizer
```

For a replay, use unused output names and supply the new fit path with
`--frozen`. The two commands refuse to overwrite an archive.
