# Literature check, Track R run 3 (2026-12-14, about 23:40 UTC; at most ten minutes)

Each item was read at its source during this run (the paper's text as served by arXiv or alphaXiv); what follows is in
our own words, and only what bears on the reading of Track R. Nothing here changed a version of B or I, a gate or a
reading. None of the three is new since run 2 (all are from September to November 2026); they were not recorded by
runs 1 and 2, and two of them bear directly on this run's diagnosis.

* **The Winner's Curse in LLM Self-Improvement Loops: Selection Noise, Lock-in, and Acceptance Rules** (Hu and Tang;
  arXiv 2610.09239, October 2026). A keep-if-better loop is selection under measurement noise: the gain of the
  best-measured candidate is biased upward, and reusing one selection set across generations distorts it further. In
  their loops (instructions rewritten by small open models) most rewrites after the first were harmful, final
  selection-set scores exceeded held-out accuracy by 13 to 20 points with 16 selection items and by 1 to 5 with 256,
  and none of the acceptance rules they tried (an exact McNemar gate, a calibrated Bayes gate, select-then-confirm)
  beat greedy acceptance over whole runs; what removed the average bias was scoring the start and the current
  incumbent on items never used for selection. Bearing on Track R: the screening panel (the same 252 theorems for
  every meta-generation) is a reused selection set, and the one builder that cleared it (`90f59910`) led the
  CPU-matched B0 by 10 on those 252 and by 4 on the other 252 of the development panel (`diagnosis.json`). Track R's
  claims already rest on sealed panels opened once, which is the remedy their study supports; the exploration side
  (parent choice by screened score) is where the curse acts.
* **The Resolution Hypothesis: Agent Evolution's Key Is Identifying Improvements** (Zeng, Lan, Lu and others; arXiv
  2611.23068, 2026). The claim is that self-evolving agents stall because their evaluations cannot tell small true
  improvements from noise, not because their proposers fail to produce them. They define the resolution of an
  evaluation as the smallest true improvement it reliably separates from noise, split score variance into evaluation
  noise and run-to-run variance, and report selectors near chance on frozen candidate pools (pairwise accuracy about
  50%; regressions over-represented among accepted candidates), in-loop gains of 7 to 9 points that shrink to between
  +0.4 and -3.2 when re-evaluated, and a sample-size formula for repeated evaluation. Bearing on Track R: the same
  quantity read from Track R's records: a single screen of 252 theorems has a fold-salt standard deviation of about 3.2
  theorems (4.5 for a difference), so the registered margin of 8 resolves only gains of about 8 or more, while the
  best edit found so far is worth about +4 on theorems it was not selected on.
* **Recursive self-improvement of AI research agents** (Srikanth, Zhao, Xu, Wu and Jiang; arXiv 2609.26457, September
  2026; left for this check by run 2). Two nested loops with fixed language models: an inner agent edits task code
  against a score, an outer agent rewrites the inner agent's harness and keeps the best-graded version. Seven of about
  100 rewrites were accepted over eight days, the harness improved on held-out benchmarks against a human-engineered
  one, and the reward-hacking rate fell; whether an evolved agent drives the outer loop better was inconclusive, and the
  external results were not monotonic across accepted versions. Bearing on Track R: one more case where the first half
  (a better artifact) is shown and the second half (a better improver, R2's question) is not.

Searched without finding new work relied on: expert iteration, conjecturing and self-play in theorem proving (the
results were older items, for example STP, arXiv 2502.00212, and Bourbaki, arXiv 2507.02726, neither read this run).
