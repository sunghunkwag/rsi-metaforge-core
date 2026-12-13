# Cold acquisition, fix 1 of at most 3

[Attempt 1](../update_rule/) had no common gain. Its matrix gradients
frequently pointed against earlier steps, in particular on the small law
batches. Keep the same learner and change one thing. Use the entire
training prefix seen through each wave to estimate the same cross-fitted
derivative. Repartition each prefix in two at its midpoint. Every learned
arm uses the prefix once per generation. The reset control learns from
identity on that prefix, the batch control accumulates prefix changes
evaluated at identity. G1 must be identical to attempt 1. No probe tasks
enter a prefix. This tests an extra memory and offline compute cost.

Inherit [all other decisions](../update_rule/PLAN.md), including the same
third-block development inputs and the same one-step norm and objectives.
Time offline operations with eight repeats per unchanged input. Compare CPU
within this attempt. Carry all 164 earlier raw p-values forward, for 212 in
the family. The previously scored items are development data. If both
panels pass the descriptive screen, freeze the longest common positive
window (earliest in a tie) and test it without refitting on reserved inputs.
Those data include 177 more series per frequency per panel and the next
128 previously unused test rows per law in ascending order, reusing the
same observations. Never use that confirmation to select a repair.

Run `python -m rsi6.experiments.replay_update fit --out rsi6/results/update_rule_fix1/rules.json`
then freeze the record before running `python -m rsi6.experiments.replay_update score --out rsi6/results/update_rule_fix1/scores.json`.
