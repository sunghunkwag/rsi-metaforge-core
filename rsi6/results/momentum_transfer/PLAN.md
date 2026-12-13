# Repair 1 of the self-applied optimizer after G16

Registered before fitting G17 or evaluating any new proposal. The original
[study](../recursive_optimizer/) improved on two classification tasks, but
the allocation bound stalled and the feasible value lagged fixed Nesterov.
The [reconstruction](diagnosis.json) of the original run reproduces all 720
old measurements. On the 60 tightest instances the mean G16 deficits were
.002234 on the bound and .001313 on feasible value. Momentum opposed descent
at steps four and five in all 60. This could be related to early overshoot.
It is a hypothesis, not a conclusion about causality.

## Intervention and controls

Keep the optimizer family, five parameters, lookup-free step, self-application,
inner and outer losses, calibration, admission gate and 12 gradient calls.
Change only the momentum term. Let h be the observed scaled descent, v the
previous movement. If their dot product is negative, use
v - h (v dot h)/(h dot h) in the inertial term. Keep the original v for the
lookahead and controller inputs. Zero descent leaves v unchanged. Apply this
rule at both levels. The entire change, including the mode switch, must pass
both validation and retention against the actual parent. Rejection restores
both the prior mode and the coefficients and counts as a stall.

Restore A and B separately from the committed G16 self-applied states.
Use the next eight training and admission blocks per panel, 64 distinct
M4 histories per block and the original retention block. Keep every earlier
ID as an exact prefix. The digest for the partition through G24 is
1a6edaeacb7e5af7923fe31d99eab34fcabc4a31e85aebefe1e9cbe05be38e13.
No probe data enter the fit.

* Full applies the projection throughout.
* Plain continues the unmodified learner on the same new histories.
* Ordinary uses the same repair with the initial optimizer as the outer rule.
* Restart drops all momentum at a conflict.
* Frozen keeps G16 with no further training.
* Accelerated is the same fixed Nesterov reference, with extrapolation i/(i+3).

## Gates

Use the original two disjoint development panels and all their cases.
Keep log probability per classified example, the unsmoothed dual bound
ratio and actual feasible value ratio from the original greedy readout.
Check every capacity, retain every solution and report accuracy separately.
Use matched independent batch operations at each shape. Freeze the code and
then all states before scoring. No best checkpoint selection.

Require the G24 mean of full to beat fixed Nesterov on both the upper bound
ratio and the achieved feasible ratio in both panels, while retaining or
improving both G16 log scores in each panel. Record separately whether full
beats plain on those allocation measures. Count a mechanism advantage only
when the corresponding paired tests pass, and report whether an advantage
over ordinary supports attributing gains to self-application. Also report
the longest simultaneous run of positive changes across the three primary
metrics. Use the first passing repair for a single reserved size test.
If none of three repairs passes, report failure. Do not use the reserved
outcomes to choose a repair.

The [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/mknapinfo.html)
500-item files mknapcb3, 6, 9 were omitted from the original allocation
benchmark. Reserve all 90 of their problems, alternating hash ranks within
the published ten-instance blocks into 45 per panel. Use the same solver
and scoring functions without fitting on those inputs. The metadata digest
is 5f12e35c844d5e9e7bec8005f5c4d6fc902c5fe93cb6048cbfc716a7ce2cd18e.
Confirmation requires the same G24 advantages over Nesterov in both
metrics and both panels. These are larger cases from the same problem family.

For development, use the existing two-sided paired sign flips, seed 20261207,
20,000 resamples, and Holm at .05 across 588 previous slots and 104 new
ones (eight adjacent changes and five G24 controls per panel and metric).
Each subsequent repair adds another 104 slots. A single confirmation
adds 20. Report corrected tests separately from directional gates.

Interleave arms by generation. Report CPU for the four learning arms and
for acquisition separately. Repeat unchanged inputs for timing only (four
calls per outer update, six per development acquisition and 64 per reserved
acquisition). The acquisition unit includes both classifiers and every
allocation in a panel, or only the allocations in confirmation. Time
gradient work and predictions. Exclude shared input preparation, scoring,
greedy decoding and I/O. If an arm differs from full by more than a factor
of 1.15, increase the cheaper arm by one useful step at a time up to 48,
saving the first comparison within 10%. Treat these additional scores as
descriptive. Without a match report units only. No training-efficiency
claim for unmatched training costs. Scores at 12 calls always stay visible.

Run from the checkout with single-threaded BLAS and the pinned data.
Use new output paths for a replay.

```sh
python -m rsi6.fetch knapsack extensions/knapsack500
python -m rsi6.experiments.momentum_diagnosis --out rsi6/results/momentum_transfer/diagnosis.json
python -m rsi6.experiments.momentum_transfer fit --out rsi6/results/momentum_transfer/rules.json
python -m rsi6.experiments.momentum_transfer score --out rsi6/results/momentum_transfer/scores.json
```
