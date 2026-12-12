# Shared prediction policy, 2026-12-12

## Question and prior attempts

Can the same learned rule for weighting predictors improve both time-series forecasting
and physical regression on consecutive generations? The preceding [stream](../latent_stream/)
carried weights, then tested fixed tasks outside the panels and on wider panels, then
accumulated residual moments. None established the joint streak. Transferring raw residuals
hurt regression. This attempt moves transfer to the weights on **evidence of predictor
reliability**. A raw slope or coefficient has no common interpretation across these tasks.

Freeze this protocol locally before scoring. The old eight paired comparisons and four
conservative p=1 allowances for the previous exploratory readings enter the same Holm
family as this attempt. No new proof searches or sealed categories.

## Frozen examples

Use the published, hash-checked M4 Yearly and Quarterly files and SRSD-Feynman laws.
The panel salt is `metaforge-skill-v1|`. The digest of the ordered A/B train and evaluation
identifiers is `d7c4a3be1b649dfdb8edd8f71ceb52878bfa7b90f2210bf47bc312e80994d5ea`.
The SRSD test-row index digest is
`accf200b64e0cac7d4e8e481adc7590df8bc8e921e217751bd5d55b25064dce0`.
The loader and tests define and check both. Select cases by IDs and input overlap only.

* Each panel has 1,024 training and 2,048 evaluation series in equal proportions from
  both frequencies. Respect the earlier split by M4 category. Exclude the kernel sample
  and the first 8,608 series per frequency under the previous two-domain study salt.
* A has 40 training laws and 20 evaluation laws. B has 39 and 19. Train on easy and
  hard, evaluate all eligible medium laws. The two panels have disjoint laws. The law
  identities occurred in the earlier benchmark. Use validation rows 256 through 511
  and 128 distinct test inputs from index 256 onward, excluding both observation blocks
  and earlier query inputs. Retain the adapter's pre-existing exclusion.
* Use competition-horizon skill, one minus sMAPE divided by 200, and R² clipped to
  [0, 1]. Average over whole series or whole laws. Within each panel every checkpoint
  and arm faces the same contexts, rows, horizons and feature permutations.

## Policy and schedule

Six predictors per form produce forecasts from the context alone. For each action compute
four features using three backtests on observations only. They are the mean and minimum
pairwise relative advantage, signed squared mean, and average advantage when blended
equally with the uniform ensemble. Use percentage loss for ordered tasks and RMSE for
unordered ones. G0 uses a softmax of mean backtest advantage and zero action biases.
It is already adapted to each context. Query outcomes never enter these features.

Divide each interleaved training list into six consecutive near-equal parts with
`numpy.array_split`. In each generation, compute relative rewards on that generation's
labelled training queries. Sum the exact categorical policy gradient over all actions,
using the expected reward as a baseline. Take a unit step from the parent. Average the
shared gradient equally over the two domains. Update predictor-specific intercepts with
the corresponding domain's mean gradient. There is no generation input, validation-based
selection, scheduled interpolation, restart on failure or retention of a historical maximum.
Freeze G0 through G6 before scoring any evaluation queries.

Compare with reset (only the latest batch), isolated (each form learns its own weights),
reversed rewards, the nearest observation or last value, uniform averaging and batch
refitting (g full gradient steps over the entire training prefix at Gg). Retain every
trajectory and final comparison, even if a simpler method scores higher. The uniform
ensemble and nearest-value reference are descriptive baselines.

## Reading

* The user's descriptive criterion requires two or more consecutive transitions at
  **the same generations in all four panel/domain cells**, each exceeding 1e-12.
  All four G6 means must also exceed their own G0. A tie breaks a streak.
* Report a separate minimum-effect reading requiring each step in the common streak
  to gain at least 0.00001 forecasting skill and 0.0001 regression R².
* Test the six adjacent transitions, G6 versus G0 and six G6 versus control comparisons
  per cell. Use 20,000 two-sided paired sign flips of whole items with the repository
  seed 20261207, plus-one correction and Holm over 64 comparisons including history.
  Statistical support requires every step in a common streak and all four endpoint
  gains to survive correction at 0.05. Report item wins and losses. No inference to
  unseen categories or to repeated improvement beyond the measured generations.
* Cache identical observation-only fits once per task, time that work and charge it
  to each arm that uses it. Record training and scoring CPU separately and rotate
  arm order. Compare policy checkpoints under identical evaluation work. Label unequal
  training budgets and any unmatched costs explicitly. Follow section 14 of the research
  plan for claims about compute-matched superiority. This experiment tests a learning
  curve on a fixed library, with a separate comparison for cross-domain transfer.
