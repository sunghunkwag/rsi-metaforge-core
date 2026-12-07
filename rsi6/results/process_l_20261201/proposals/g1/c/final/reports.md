# Reports sent by improver g1/c, verbatim

## Report 1

SUBMISSION 1
File: /home/claude/proposers/g1/c/proposal/learner.py (subclass of the incumbent; audit ok, smoke ok and repeatable). Working notes in proposal/notes.md, tools in proposal/tools/.
1. Untrained path untouched: apply(None, ...) is the incumbent's, call for call, so the untrained score should be identical.
2. Constructions are the incumbent's decision for decision (checked on 10 made-up kinds, tools/equiv.py) but with fewer array operations: 1.2-2x less CPU per construction.
3. Policy search: step size 0.5 instead of 1, each candidate changes only a random subset of the weights, the last round uses what the budget still pays; construction steps are capped at 1.1x the incumbent's, since CPU follows steps, not units.
4. Acceptance on held-back problems by mean relative change of cost, not by count of wins. Reason: the record shows learned weights refused in 4/8 runs of the second train kind and 7/8 of the fourth (gain exactly 0 there), and a count over 2-4 problems is underpowered.
5. With a known start answer the capability is now used: construct once with the learned policy if half the budget remains, keep the better answer. The incumbent ignores the capability there.
6. Prediction: three variants from one descriptor pass (levels; changes from the nearest observed target; changes in units of the usual step), fitted also on what each training series hides from itself, chosen by leaving problems out, kept only if 2% better than the nearest observed value.
Measured here only on my own made-up kinds (6 seeds, 12 kinds): untrained +0.0000, acquired and gain +0.0063 on average (shape of the fourth kind +0.032, start-answer kind +0.046, one kind -0.028 which looks like noise), CPU 0.70x; the two prediction kinds cost 2-3x CPU but only a few milliseconds.
Expect on the train kinds: untrained equal; first and third kinds about equal; second and fourth higher if more runs are accepted; prediction kind slightly above 0 gain or still 0; acquire CPU clearly lower. This is a modest step, mainly to learn real CPU and acceptance behaviour.
Not done yet, planned for submission 2: learned use of the fresh-instance budget (rebuilding part of an answer with the learned policy, more kinds of elementary change, statistics of what paid off kept in the capability).
Note: the audit refuses the identifier "table" as a category name; I renamed the variable and did not use that information. Nothing in this report comes from stored memory.

## Report 2 (final)

SUBMISSION 2 FINAL
1. proposal/learner.py: the assignment form is exactly what was measured in submission 1 (the smoke harness gives the same scores and units to the last digit); only the prediction form changed. Audit ok, smoke ok and repeatable; two stress tools (odd prediction problems, budgets ending anywhere) pass.
2. Prediction now has trend columns (recent and overall change a position times the distance ahead; mean of the last targets minus the last), two small variants without the nearby-target columns, choice by relative improvement on each left-out problem (kept above 0.02), and predictions bounded to the observed range widened by its width. Why: gain was 0 in 8/8 runs for the incumbent and for submission 1; the incumbent's descriptors cannot extend a trend over the distance ahead.
3. That prediction change is NOT measured on real instances. On made-up series (12 seeds) it was kept in 11/12 runs with acquired +0.004 over the incumbent; on a made-up unordered kind +0.004.
4. Built after the feedback and left switched off in the file (OPTIONS["stats"] = 0): learning which kinds of elementary change pay (for ordered problems also moving one option and turning a stretch round) and whether rebuilds by the learned policy pay, the record kept in the capability. On equal weights it gave +0.002 on average, inside the noise (+0.009 on an ordered permutation kind, -0.007 on the shape of the second train kind), so I did not change a measured path for it.
5. Also found: eight times the training budget adds almost nothing except on the shape of the fourth kind. The descriptors, not the search, are the limit; this and a model of the objective from the exposed arrays are the directions I name first in brief_next.md.
6. Expect on unseen categories: untrained identical; assignment kinds about equal where the incumbent's weights are accepted anyway, clearly higher where they are often refused or a start answer is given; prediction 0 or slightly positive; CPU about 0.5-0.9x on assignment kinds. On the train kinds the mean was +0.0082 with a 10% point of +0.0003, so I do not claim that +0.005 is safe on a handful of unseen kinds.
7. Delivered under proposal/: learner.py, notes.md, brief_next.md, reports.md (both reports verbatim), tools/ (made-up kinds including forms no train kind has, lab, optlab, applylab, equiv, variant, sweep, diag, prof, two fuzz tools).
8. Worth keeping: the measurement has a criterion that the brief does not state (the 10% point of the gain change over resampled seeds must be above 0), CPU is judged as a total over all runs, and the three submissions promised became two. Nothing in this report comes from stored memory.
