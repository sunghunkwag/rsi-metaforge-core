# Notes of the improver (final)

`proposal/learner.py` is a subclass of the incumbent (`rsi6.learner.learner.Learner`), built with the
same version record. Two submissions were made; the first was measured on the five train kinds
(`feedback_s1.md`), the second is final and was not measured on real instances.

## 1. What the record showed, and what I changed for it

| evidence in `record/` | reading | change |
|---|---|---|
| Fourth train kind: 7 of 8 seeds acquire nothing; second kind: 4 of 8 seeds refused, the other 4 gain 0.09 | The search is not reliable, and the check (a majority of four held-back problems, by rank) refuses good policies | Search and acceptance rewritten (below) |
| Free-order kinds use a short list of four variables: 4 times the units per construction, 5 to 10 rounds in all | Too few rounds | `Quick`: one variable per step where variables are ordered or have descriptors; only weighted descriptors are computed, in one matrix |
| Train instances are larger than the fresh ones in two kinds, and a round costs what its two problems cost | Units go to the largest problems | Problems drawn in proportion to cost^-0.5 |
| Fifth train kind: gain 0 in 8 of 8 seeds, the fit is refused every time | A linear fit on eight lags with 12 series over-fits | A second model with few, meaningful predictors; choice by leaving groups of problems out |
| The incumbent's CPU is spent in per-descriptor NumPy calls | Room to do more in the same time | `Quick` is 2 to 6 times lighter per step (`tools/equal.py`) |

Untrained answers are left alone on purpose: every call without a capability goes to the parent
class, so the untrained score cannot move and all of the change is gain.

## 2. The final learner

Assignment form, acquiring
1. `Quick` constructions (checked against `base.construct` by `tools/equal.py`: same totals).
2. Policies that are compared share a seed. `tools/trace.py` showed why this matters: under the
   starting weights the order of free variables is random, a candidate wins by the luck of an
   order, and the mean of the search became worse on every training problem.
3. A candidate changes about six weights (`ACTIVE`), each change comes with its opposite, the mean
   moves to the mean of the candidates ahead of it, the step size follows success.
4. Every move is confirmed on all fit problems with fixed seeds; a move losing more than
   `TOLERANCE` (1 %) against the best so far is taken back; the best confirmed policy is returned.
   Confirmations may take 30 % of units and steps (`CONFIRM_SHARE`).
5. Acceptance: improvement over all training problems together, and the held-back loss not above
   the fit gain. A second policy is kept when the better of two answers per problem adds > 0.2 %.
6. A trial on the three cheapest fit problems: three constructions under weights changed by
   30 % against the same units of random changes. If constructions win, a new problem gets up to
   six further constructions from half of the units left after the first ones.
7. Known answers (`start_answer`): the policy is measured against them and built on a new problem
   only if it beat them. (The incumbent never uses its capability on such problems: gain 0.)
8. A construction that runs out of options (domain with capacities) is the worst result, not an
   exception. On a new problem: next policy, starting weights, then `_fill` (fewest options first,
   making room by moving one variable). An exception inside `acquire` becomes "nothing learned".
9. A cap on construction steps stands for computing time: 1.6 times the incumbent's own number of
   steps for free variables, 1.3 for ordered ones, 1.0 where `Quick` does not apply.

Prediction form
10. `_parts`: differences of simple predictors from the uninformed answer. Ordered: means of the
    last 3 and 6 values, three slopes times the horizon (one fading), and, where the differences
    have a peak in their autocorrelation, the value one period back and a profile of the last
    cycles. Not ordered: means of 3 and 8 neighbours, two linear fits of the observed entities,
    the mean, and the first fit plus its neighbours' remainders.
11. Weights by a penalised least-squares fit over the training problems (rows scaled by the level
    of the targets), plus pairs made by hiding the last observed entities of ordered problems.
12. Four-fold leave-problems-out comparison of: the incumbent's fit (only where entities are not
    ordered or have attributes beside the position), the second model at three penalties, and the
    uninformed answer. The best is refitted on all training problems.

## 3. Measurements

Submission 1 on the real train kinds (8 seeds, `feedback_s1.md`): acquired and gain +0.0340 on
average, untrained +0.0000, total CPU 0.50 of the incumbent's, no errors.

| kind | acquired: incumbent | submission 1 | change | CPU ratio |
|---|---|---|---|---|
| first (packing) | 0.9863 | 0.9857 | -0.0006 | 1.01 |
| second (sequencing) | 0.8495 | 0.9000 | +0.0505 | 0.51 |
| third (matching) | 0.4997 | 0.5611 | +0.0614 | 0.92 |
| fourth (selection) | 0.8427 | 0.8875 | +0.0449 | 0.27 |
| fifth (series) | 0.9255 | 0.9395 | +0.0140 | 0.88 |

Submission 1 had items 1, 2, 3 (without the opposite changes and with a mean that moved only to
candidates ahead of it), a comparison of three finalists at the end instead of item 4, acceptance
"positive overall and on the held-back problems", items 7 and 10 to 12, and step caps 2.0 and 1.5.

The final learner on the local test bed (`tools/bench.py`, made-up data, not benchmark scores),
acquired score minus the incumbent's; six seeds for the first five rows, three for the others:

| made-up layout | incumbent | final | change | CPU ratio |
|---|---|---|---|---|
| quad (like the third kind) | 0.7342 | 0.7497 | +0.016 | 0.9 |
| shop (like the second) | 0.8159 | 0.8204 | +0.005 | 0.6 |
| sack (like the fourth) | 0.8766 | 0.9307 | +0.054 | 0.4 |
| route (ordered, options used once) | 0.8916 | 0.9338 | +0.042 | 0.65 |
| tasks (free, domain, capacities) | 0.9562 | 0.9687 | +0.013 | 0.5 |
| bins (like the first) | 0.9847 | 0.9844 | -0.000 | 0.55 |
| fix (known answers, domain) | 0.6448 | 0.6728 | +0.028 | 1.03 |
| series (like the fifth) | 0.8858 | 0.9412 | +0.055 | 0.9 |
| plain (prediction without order) | 0.6045 | 0.7612 | +0.157 | 0.9 |

Search variants on the same seeds (acquired, six seeds): A = submission 1's search, B = A with
opposite changes, C = moves to the single best candidate with a strict confirmation, D = final.

| layout | A | B | C | D |
|---|---|---|---|---|
| quad | 0.7409 | 0.7482 | 0.7376 | 0.7497 |
| tasks | 0.9656 | 0.9707 | 0.9662 | 0.9687 |
| route | 0.9233 | 0.9266 | 0.9307 | 0.9338 |
| shop | 0.8167 | 0.8246 | 0.8112 | 0.8204 |
| sack | 0.8971 | 0.9059 | 0.9426 | 0.9307 |

On `sack`, seeds that acquire something: A 4 of 6, B 3 of 6, C 6 of 6, D 6 of 6.

## 4. What did not work

* The incumbent's search with only more rounds: the mean drifts (no shared seeds).
* A mean that moves only to candidates ahead of it, without confirmation: harmless-here,
  harmful-elsewhere changes travel with good ones (sack seed 4: -0.08 on all problems, refused).
* Strict confirmation with the single best candidate (C): best on `sack`, but it stalls where gains
  are gradual, and with "held-back mean > 0" it refused all three seeds of `tasks`.
* Sampling problems by 1/cost: policies fitted to the small problems failed on the large ones.
* Further constructions without a trial: no use where a construction costs as much as the whole
  evaluation allowance (as many options as variables).
* Two more hidden pairs per ordered problem and the incumbent's fit as a candidate everywhere:
  better fits, but prediction CPU at 1.3 to 1.9 times the incumbent's; trimmed to about 0.9.

## 5. What I expect on unseen categories, and what I am unsure of

* Gains where the incumbent's search drifts or its check refuses (free variables with many
  descriptors; any kind with few held-back wins), where problems come with known answers (the
  incumbent's gain is exactly 0 there), where constructions can run out of options (the incumbent
  raises), and in prediction of both sub-forms. About level where the incumbent already learns
  well and the score is near its ceiling.
* Not measured on real instances: items 4, 5, 6, 8, the opposite changes and the lower step caps.
  The local layouts agree with the real kinds in direction for submission 1 (bins level, sack and
  series up), but their sizes of effect differ.
* CPU. Judged as the total over all runs. Submission 1 ran at 0.50 in total but at 1.01 on the
  first kind: there kernel time per step dominates, and a step of `Quick` is then no cheaper than
  the incumbent's. A kind with a heavy kernel step and free variables could run near 1.6. Further
  constructions add CPU when answering (about +0.3 of the incumbent's on the second kind by my
  estimate). I expect a total of 0.5 to 0.7.
* The second prediction model lost on a few real series (-0.03) while winning on most.

## 6. Left undone

* A short list inside `Quick` (the incumbent's regret descriptors need more than one variable per
  step; four instances of one family of the third kind lost 0.03 to 0.05 in submission 1).
* Learning the objective itself from the exposed arrays (pair terms of `var_var` and `opt_opt`,
  `var_opt` terms, sums of attributes against option attributes) and searching on it without
  units: evaluations cost units, array arithmetic does not. Where a fit is exact this would turn
  the n evaluations of a new problem into a full local search. Largest unused lever I know of.
* A better stand-in for computing time than construction steps (no clock is allowed).
* Using the idle units of free-order kinds (30 to 60 % are left) on evaluations, which are cheap in CPU.

## 7. For the audit by hand

No category name, no constant tied to a benchmark family. The automatic audit refused one identifier
of mine because it held a hidden category's name as a word; I renamed it and used the information
for nothing. Branches are on what a view exposes: `ordered`, `capacity`, `domain`, `start_answer`,
and the counts of descriptors. `np.random.default_rng(seed)` is used to give compared policies
the same tie-breaking; seeds come from the generator that was handed in.
