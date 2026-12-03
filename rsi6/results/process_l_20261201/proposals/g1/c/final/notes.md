# Notes of the improver (g1/c), final

`proposal/learner.py` is a subclass of the incumbent (d1). Two submissions were measured or sent: submission 1
(measured on the five train kinds, `feedback_s1.md`) and the final one, which is submission 1 with a changed
prediction form. Everything about the assignment form in the final file is what was measured in submission 1:
the smoke harness gives the same scores and the same units to the last digit.

## 1. What the record said about the incumbent

* The training budget is small: 40 constructions an instance. Where the variables are free in order the
  incumbent pays four times a construction (shortlist 4), so its search has 2 rounds on the first train kind
  (10 training instances of 500 variables; 68% of the units used, the rest could not pay a third round), 4 to
  6 rounds on the third and fourth, about 19 on the second (ordered).
* The learned weights were refused on the held-back problems in 4 of 8 runs of the second kind and 7 of 8 of
  the fourth; acquired = untrained exactly in those runs. Where accepted, the gain was +0.09 and +0.03. The
  prediction kind: refused in 8 of 8 runs, gain 0.
* The rule of acceptance is a count: the learned weights must win on more held-back problems than they lose,
  with 4 (or 2) held-back problems. A policy that wins 70% of the time fails that 35% of the time.
* On made-up instances shaped like the fourth kind (29 weights) the incumbent's search returns weights worse
  than the prior about half of the time: steps of size 1 on every weight at once, 5 rounds.
* A fresh instance has 2 constructions + n_vars evaluations. With a known start answer the incumbent never
  uses the capability (gain 0 by construction).

## 2. What the proposal changes

1. **Untrained path untouched.** `apply(None, ...)` goes to the incumbent's code, call for call and draw for
   draw. Measured: untrained change +0.0000 on all five kinds.
2. **`Roll.run`**: the incumbent's construction, decision for decision and random draw for random draw
   (`tools/equiv.py` compares answers on ten made-up kinds: identical), with fewer array operations. Measured
   CPU of whole runs: 0.33 to 0.91 of the incumbent's on the four assignment kinds, 0.54 in total.
3. **The search**: step size 0.5 instead of 1; each candidate changes a random subset of the weights (30%,
   never fewer than about six); the last round takes what the budget still pays instead of being dropped;
   construction steps are capped at 1.1 times what the incumbent would do, because CPU follows steps, not
   units.
4. **Acceptance** on the held-back problems by the mean relative change of the cost (a hard violation removed
   counts as the whole soft cost), not by the count of wins.
5. **Known start answer**: with learned weights, construct once if that leaves half of the budget and keep the
   better of the two answers before improving. (No train kind has a start answer; the interface has the field.)
6. **Prediction** (changed again after submission 1, see 4): one pass of the incumbent's descriptors gives five
   variants: levels (the incumbent's, kept as one candidate with its own ridge); changes from the nearest
   observed target with three trend columns (recent change a position x distance ahead, overall change a
   position x distance ahead, mean of the last four targets minus the last); the same in units of the usual
   change between neighbours; and the last two without the columns of nearby targets (a predictor of a
   handful of weights). Each is fitted on the queries alone or also on what every training problem hides from
   itself (up to 4 cuts of its own history; 2 random splits when unordered), with three ridge strengths. The
   variant is chosen by leaving problems out (4 folds over all training problems) on the mean relative
   improvement over the nearest observed value, each problem counting the same, and kept only above 0.02.
   Predictions are bounded to the observed range widened by its own width on each side.

## 3. Submission 1 on the real instances (feedback_s1.md, 8 seeds, paired with the incumbent)

| kind | acquired: incumbent | proposal | change | CPU ratio |
|---|---|---|---|---|
| binpacking | 0.9863 | 0.9855 | -0.0008 | 0.91 |
| forecasting | 0.9255 | 0.9255 | +0.0000 | 1.54 (0.2 s against 0.3 s) |
| jobshop | 0.8495 | 0.8833 | +0.0339 | 0.62 |
| knapsack | 0.8427 | 0.8576 | +0.0149 | 0.33 |
| quadassign | 0.4997 | 0.4929 | -0.0068 | 0.86 |

Mean acquired and gain +0.0082 (needed +0.005), untrained +0.0000, the 10% point of the gain change over
resampled seeds +0.0003 (needed above 0), CPU 0.54 in total (allowed 1.15). The gain comes from the two kinds
where the incumbent's weights were often refused. The two small negatives are within the spread of single
instances between runs (the third kind: single instances move by +0.15 and -0.12). Prediction: my rule of
submission 1 (2% better in mean error and better on half of the problems) accepted nothing in 8 of 8 runs.

## 4. What changed between submission 1 and the final one, and why

Only the prediction form (item 6 above): trend columns, the two small variants, the choice by relative
improvement a problem instead of mean error with a count of wins, the bound on predictions. Reason: gain 0 in
8 of 8 runs both for the incumbent and for submission 1; the incumbent's descriptors cannot say "the recent
change continues for as many positions as the query is ahead", which is what a series with a trend needs.
Measured only on made-up series (`tools/kinds.py`, 12 seeds): accepted in 11 of 12 runs, acquired +0.0041
over the incumbent (which was accepted in 3 of 12 and gained +0.0002); on the made-up unordered kind +0.0039.
This part has **not** been measured on real instances. If it is accepted on a real kind and is worse there, the
loss is bounded by what a kept predictor can lose against the nearest observed value on fresh series; I
judged the expected change positive and small (a few thousandths on a prediction kind).

## 5. Tried and not adopted (all on made-up kinds; see tools)

* **Shortlist 1 or 2** in the incumbent (4 or 2 times more rounds): no better on average, twice the CPU.
* **Step size 1.0**, or annealed 1.0 -> 0.25 over the rounds the budget pays, rank weights on the elite, a
  second finalist (mean of the later rounds), batch 3, elite 3, step sizes that follow the best candidates,
  accepting ties: none better than 0.5 x 0.9 a round with sparse changes. Differences below 0.01 between such
  variants are not resolved by 6 seeds.
* **Eight times the training budget** (`optlab.py --mult 8`): +0.04 on the shape of the fourth kind, +0.005 on
  the second, nothing on the third. The search is close to what this family of policies can give: the limit is
  the descriptors, not the rounds.
* **Learned ways of improving a fresh answer** (in the file, switched off: option `stats` = 0): on a few
  training problems, try every kind of elementary change (for ordered problems also moving one option and
  turning a stretch round, near or far) and rebuilds by the learned policy (ordered: keep a prefix, take the
  policy's second choice where its first choice led by least, reconstruct the rest; free order: take out the
  variables of one option and put them back by the policy); keep the record in the capability; on a fresh
  instance sample the kind of change by that record (Thompson) and rebuild if rebuilds gained more a unit.
  With the same acquired weights (`applylab.py`, 4 seeds x 16 fresh instances a kind): mean +0.002, ordered
  permutation kind +0.009, second kind's shape -0.007, others within +-0.01, i.e. inside the noise of that
  comparison (two runs that differ only in their random draws differ by 0.005). Rebuilds alone: -0.005.
  Not worth an unmeasured change of the measured path.
* A suspicion that step size 0.5 loses on a kind with a domain whose prior is never feasible (-0.03 in three
  samples) did not survive 40 further seeds (+0.017). Kinds whose score is 0 or about 0.9 an instance need
  about 40 seeds before a difference of 0.03 means anything.

## 6. What I expect on unseen categories

* Untrained: identical to the incumbent's.
* Assignment form: at least the incumbent's acquired score where its weights are accepted anyway (same
  descriptors, comparable search), clearly more where the incumbent's weights are often refused (many weights,
  or ordered with few held-back problems) and where a start answer is given. On the five train kinds this was
  +0.0082 on average with a 10% point barely above 0, so on a handful of unseen kinds the mean change of
  acquired and gain may land anywhere between about 0 and +0.02; I do not claim the +0.005 is safe.
* Prediction form: 0 or slightly positive.
* CPU: about 0.5 to 0.9 of the incumbent's on assignment kinds; more than the incumbent's on prediction kinds
  but in tenths of a second.

## 7. Checks before the final submission

`harness/audit.py`: ok. `harness/smoke.py` (seeds 1 and 5): ok, the same outputs on a second run; the four
assignment kinds give exactly the scores and units of submission 1. `tools/equiv.py`: identical answers to the
incumbent's construction on ten made-up kinds. `tools/fuzz_predict.py` (400 rounds of odd prediction problems)
and `tools/fuzz_budget.py` (60 rounds with budgets ending anywhere, also with the switched-off part switched
on): no error, no malformed answer. `tools/lab.py` against the incumbent on twelve made-up kinds: untrained
+0.0000 everywhere.

## 8. The audit, read by hand

`harness/audit.py proposal/learner.py`: ok. No category name, no constant tied to a benchmark family: the only
branches are on fields of the view (ordered, capacity, domain, start answer, which relations and attributes
exist). Imports: numpy, math, `rsi6.kernel.problem` (BudgetExhausted), `rsi6.learner.learner`. The meter is
only read (`left()`) and charged in the incumbent's form. While writing, the audit refused the identifier
`table` as a category name; I renamed the variable and did not use that information otherwise.
