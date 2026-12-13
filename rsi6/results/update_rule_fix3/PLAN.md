# Cold acquisition, fix 3 of 3

The [exchangeable map](../update_rule_fix2/) removed identity-specific
preferences but could only rescale the same expert bias direction for
all tasks in a form. It had four small positive endpoints and one common
gain. The final repair keeps that symmetry and adds task context to the
map. There is no change to the test inputs, underlying predictors,
feedback, length of the step or decision thresholds.

Learn four more coefficients c per form, initialized to zero. On each
task let C be the existing observation-only backtest feature matrix,
centered over experts with each column divided by its Euclidean norm
when above 1e-12. Before the existing length normalization, add
||g|| C c to the six expert components of Mx. Thus two tasks can apply
the same rule differently, but neither receives a larger acquisition
budget. A zero local gradient still makes no change. Differentiate the
held-fold utility through that task-specific normalization, jointly
normalize the matrix and coefficient gradients to the original radius,
then apply the same permutation projection to the matrix. The learned
controls receive exactly this extension. The batch arm computes its
derivatives at zero c and the identity map, accumulating both updates.

Use the same [prefix timing and replay](../update_rule_fix1/PLAN.md) and
[original paired tests](../update_rule/PLAN.md) with the prior 260 plus
48 new comparisons. Count the conditional direction calculation in
prediction CPU. Freeze every rule and probe parameter before evaluation.
If the descriptive screen passes, commit the exact longest qualifying
window (earliest in a tie) before one confirmation. That evaluation adds
48 more comparisons to Holm and must reproduce all selected positive
steps and endpoints without refitting. Use only the reserved inputs
specified in the replay plan, with digests fixed in rule_confirmation.py.
The 39 laws and their observed contexts are reused and their query rows
are unseen. No new repair may be chosen from confirmation outcomes.

Run `python -m rsi6.experiments.conditional_update fit --out rsi6/results/update_rule_fix3/rules.json`
and commit the output before running
`python -m rsi6.experiments.conditional_update score --out rsi6/results/update_rule_fix3/scores.json`.
Reconstruct all item scores via `python -m rsi6.experiments.audit_conditional`.
