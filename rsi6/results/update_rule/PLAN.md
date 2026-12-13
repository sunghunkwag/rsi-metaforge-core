# Can a better update survive a complete policy reset?

Registered on 2026-12-12 before fitting or evaluating these rules. This is a
development study on released prediction data. It leaves both scheduled tracks
and all reserved categories alone.

## What carries over

The last [skill study](../skill_transfer/) improved the learned policy over time.
Its shared policy trailed separate learners on regression. Here the next learner
inherits only a rule for making a single update. No policy coefficients, optimizer
momentum, exemplars, item IDs or generation numbers enter a new probe.

Use the two six-action libraries, three observation backtests, four evidence
features and cold policy of that study. For each receiving form, g is its own
ten-dimensional gradient of expected relative expert advantage at the cold
policy, h is the other form's four evidence coordinates. A 10 by 14 matrix M
acts on x = (g, ||g|| h / ||h||), with zero context if h vanishes. Use
||g|| Mx / ||Mx|| as the cold step, falling back to g for zero output.
Initialize both matrices as [I, 0]. Zero local feedback therefore leaves the
policy unchanged. A different direction at the same norm is the only change
the rule can make to the probe.

For each of A and B independently, partition each earlier training stream
(1,024 M4 series and 40 or 39 easy/hard laws) in its original stratified order
into seven consecutive NumPy array_split blocks. Never train the rule on the
last block. For each of the first six waves, split each form at floor(n/2),
take one cold step on the first half and differentiate its mixture utility
on the second. Reverse the halves and average the two derivatives. The
utilities are 1 - sMAPE/200 and -log(1 + SSE/SST) respectively, with zero
derivative for constant regression targets. The latter retains feedback
even for poor mixtures. Differentiate through the softmax and the direction
normalization. Move each matrix along its gradient by 0.125 in Frobenius norm
(divisor floored at 1e-12). Do this once per wave without selection, replay
or rollback. The evaluation metrics stay 1 - sMAPE/200 and clipped R-squared.

After fitting every rule, apply each G0 through G6 checkpoint to exactly
the same reserved seventh block, once from scratch. Freeze the resulting
policies and all rule matrices in Git before scoring. Compare these arms.

* full uses both gradients and differentiates at the inherited rule.
* isolated learns both maps privately with all foreign coordinates zeroed.
* reset learns from the current wave alone starting from identity.
* reversed negates each meta-update, leaving probe feedback intact.
* batch adds the same number of normalized derivatives, always evaluated at
  the original identity. G1 must equal full. Later gains against this control
  test the benefit of computing the next change through the updated rule.
* fixed always applies the original identity and equals full G0.
* shared applies the earlier policy's simple average of evidence gradients.
  This reference alone need not have the same step length.

## Evaluation and decisions

The next 1,024 eligible series per frequency after the two prior readings
are alternated between A and B, 512 yearly and 512 quarterly series each.
The same medium laws as before (20 and 19) receive fresh observations at
validation indices [768,1000) and 128 distinct queries from test index 768
onward. Exclude all validation inputs, earlier evaluation queries and kernel
queries. The law identities are familiar. Earlier query scores never enter
the fit. Hold the new items and their order fixed for every arm and generation.

* ID digest bdd4ef1d5b1e789a3de44d070036cd40c917ac8832f0a656e79a4ef4362ff8fd
* Query index digest 904cdf2c1d68c7f9f0645d7de3098751448205afc90bd007f627e1151349e15e

Require at least two consecutive positive mean steps (>1e-12) on exactly
the same transitions in all four panel/form cells, plus four positive G6
minus G0 endpoints. Report all six changes. A separate practical screen
requires gains of at least 1e-5 in forecasting and 1e-4 in regression on
each qualifying comparison. Also report the effect of omitting any one
series or law. Neither screen is proof of superiority.

Use the previous two-sided paired sign flips by whole series or law
(20,000 resamples, seed 20261207). Carry the 116 raw p-values from the
earlier stream, primary skill study and confirmation into the Holm family.
Add 4 times 12 comparisons (six adjacent, one endpoint and five additional
G6 controls). Require corrected p <= 0.05 for every relevant step and
endpoint for statistical support. Recurrence and cross-form transfer each
require separate positive, corrected wins over batch and isolated respectively
in all four cells. These tests cannot establish open-ended improvement.

Measure process CPU with one BLAS thread and rotate arm order. Price common
feature work once per standalone arm. Average timings of the same deterministic
operation on the unchanged parent (16 calls for rule changes and M4 predictions,
128 for cold updates and regression predictions) to reduce clock quantization.
There is only one logical update per wave and probe. Report one acquisition
including common probe and observation work separately from all offline training.
The two fixed references cost no meta-training, so no end-to-end efficiency
claim against them. Check max/min acquisition cost and the five trained arms'
offline costs separately against 1.15. Beyond that, without a cheaper arm
increased in at most 10% steps and timed inside the 10% band, report units
only and draw no compute conclusion.

Run from the repository root after fetching the pinned forecasting and
regression data. Use unused output names on replay.

```sh
python -m rsi6.experiments.dev_update_rule fit --out rsi6/results/update_rule/rules.json
python -m rsi6.experiments.dev_update_rule score --out rsi6/results/update_rule/scores.json
```
