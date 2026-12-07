# Reports sent by the improver, word for word

Two submissions were made (three were announced at first; after the first measurement the
coordinator made the second one final).

## Report 1 (submission 1)

```text
SUBMISSION 1
File: /home/claude/proposers/g1/a/proposal/learner.py (subclass of the incumbent; audit ok, smoke ok on two seeds, same outputs on rerun; stress tool: 63 budget/size settings, 0 failures).
Untrained path: every call without a capability goes to the parent class, so untrained answers are the incumbent's, bit for bit.
Assign, acquiring: (1) a fast constructor (`Quick`: same descriptors, only weighted ones, one variable per step where variables are ordered or have descriptors) - a quarter of the units per construction on free-order kinds; (2) compared policies share their tie-breaking seed - a trace showed the incumbent-style search drifting to worse policies because candidates won by the luck of a random variable order (my explanation of the 7/8 failures on the fourth train kind); (3) sparse weight changes, a mean that moves only towards candidates that beat it, success-driven step size; (4) problems drawn by cost^-0.5 under a cap on construction steps (CPU proxy).
Assign, deciding: finalists vs starting weights on all training problems by mean relative improvement, accepted if positive overall and on held-back (replaces the majority rule that refused half the seeds on the second train kind); a second policy kept when best-of-two adds; with known start answers the policy is built only if it beat them while acquiring.
Predict: a second model (smoothed levels, slopes, fading trend, detected period; or neighbours + per-problem linear fit) combined by weights fitted across training problems plus self-made pairs, chosen by 4-fold leave-problems-out against the incumbent's fit and the uninformed answer.
Local test bed (proposal/tools/bench.py, made-up data, 3 seeds), acquired minus incumbent: bins -0.000, shop +0.003, quad +0.019, sack +0.078, known-answer kind +0.029, series +0.036, unordered prediction +0.157; CPU ratio 0.4-1.06.
Expect on the train kinds: second kind up (no refused seeds), fourth kind clearly up, fifth kind a small positive gain instead of 0, first and third about level; CPU at or below the incumbent's except possibly the third kind (~1.05).
Uncertain: real CPU of the fast constructor (kernel side unknown) and whether the third kind loses from one-variable steps; I will recalibrate the step cap from your CPU numbers.
Note: the audit refused the word "table" in an identifier (a hidden category name); renamed, nothing was tuned to it. Preliminary proposal/notes.md written; brief_next.md comes with the final submission.
```

## Report 2 (submission 2, final)

```text
SUBMISSION 2 FINAL
File: /home/claude/proposers/g1/a/proposal/learner.py (audit ok; smoke ok on three seeds, same outputs on rerun; stress tool: 81 settings incl. zero budgets, 1-16 training problems, handed-on memory and a layout whose constructions run out of options: 0 failures).
Kept from submission 1 (measured: acquired +0.0340, gain +0.0340, untrained 0, CPU 0.50): untrained path = the incumbent's; fast constructor; shared tie-breaking seeds; sparse changes of weights; cost-biased sampling under a step cap; second policy; known-answer handling; the second prediction model chosen by leaving problems out (prediction code unchanged).
Changed after the measurement, all generic, none measured on real instances (local evidence only):
(1) search: every change of weights comes with its opposite, and every move of the mean is confirmed on all fit problems with fixed seeds (a move losing more than 1 % is taken back; the best confirmed policy is returned). A trace had shown changes that are harmless on the two problems of a round but harmful elsewhere travelling with good ones; on the made-up layout shaped like the fourth train kind 6 of 6 seeds now acquire something (before 3-4 of 6).
(2) acceptance: improvement over all training problems together, held-back loss not above the fit gain (four held-back problems alone refused true small gains).
(3) a trial on the cheapest fit problems decides whether up to 6 further constructions under slightly changed weights are made on a new problem from half of the units left; it pays where a construction is cheap next to the evaluation allowance.
(4) robustness: a construction that runs out of options is the worst result instead of an exception; on a new problem the next policy, the starting weights, then a careful filling; an exception inside acquire becomes "nothing learned" (the incumbent raises on such a layout).
(5) step caps lowered from 2.0/1.5 to 1.6/1.3 of the incumbent's steps: the first train kind ran at CPU 1.01, so kernel time per step can dominate.
Local test bed, 9 made-up layouts (4 that no train kind has; 6 seeds on five, 3 on four), acquired minus incumbent: bins -0.000, shop +0.005, quad +0.016, sack +0.054, known answers +0.028, ordered single-use +0.042, domain+capacities +0.013, series +0.055, unordered prediction +0.157; untrained identical; CPU ratio 0.35-1.03.
Expect on the train kinds at least the level of submission 1 and more on the fourth; total CPU about 0.5-0.7 (further constructions add CPU when answering). Risk I could not test: a kind with free variables and a heavy kernel step could run near 1.6 on its own.
Delivered under proposal/: learner.py, notes.md, brief_next.md, reports.md, tools/ (bench.py, equal.py, trace.py, stress.py).
```
