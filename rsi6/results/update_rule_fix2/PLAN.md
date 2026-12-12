# Cold acquisition, fix 2 of at most 3

[Replay](../update_rule_fix1/) shifted preferences between named predictors
and hurt the mean in every cell. Keep replay and the entire [original
protocol](../update_rule/PLAN.md), changing only the symmetry of the learned
map. Project each proposed matrix onto the subspace that commutes with
every simultaneous permutation of the receiving expert inputs and outputs.
The evidence coordinates keep their meanings. A predictor may still receive
more weight if its local gradient or its backtests distinguish it. The map
cannot favor it by its name. Apply this projection after the original
normalization in all five learning arms, without restoring the removed norm.

Keep the original acquisition step length, the replay CPU protocol, the
same development items and all earlier comparisons. The family now has
212 + 48 = 260 members. Use the single confirmation rule in the [replay
plan](../update_rule_fix1/PLAN.md) if the descriptive gate passes. Nothing
from confirmation may select a fix.

Run `python -m rsi6.experiments.exchangeable_update fit --out rsi6/results/update_rule_fix2/rules.json`
and commit the output before running
`python -m rsi6.experiments.exchangeable_update score --out rsi6/results/update_rule_fix2/scores.json`.
