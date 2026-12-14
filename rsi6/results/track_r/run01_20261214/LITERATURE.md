# Literature check, Track R run 1 (2026-12-13, about 23:10 UTC; at most ten minutes)

Each item was read at its source (the arXiv abstract page or the paper) during this run; what follows is in our own
words, and only what bears on the design of Track R.

* **Darwin Gödel Machine** (Zhang, Hu, Lu, Lange and Clune; arXiv 2505.22954, ICLR 2026). A coding agent edits its own
  code; every variant is kept in an archive and parents are sampled from it, so that variants which do not beat the
  best one alone can still lead somewhere (a branching tree explored in parallel). Reported: SWE-bench 20.0% to 50.0%,
  Polyglot 14.2% to 30.7%. Used here: the archive and parent choice by score and novelty, not only the best
  (`choose_parents` in the improver I0).
* **Self-Taught Optimizer, STOP** (Zelikman et al.; arXiv 2310.02304). A scaffolding program that improves programs is
  applied to itself; the improved improver does better on downstream tasks, with a fixed language model underneath.
  Used here: the recursion is tested by giving the improved improver the same task as the original (R2), not by its
  own score.
* **Waiting for Gödel: Do Self-Improving Agents Improve at Improving?** (Surina, Foster, Kirsch and Hughes; arXiv
  2612.06167, submitted 2026-12-03; new since the previous runs). The question R2 asks, in agents that edit their own
  harness: they hold the edited agent fixed and compare the initial editor with an evolved editor on the same targets
  under a matched editing budget. Across five models and three benchmarks, self-modification raised validation reward,
  but **the evolved editors did not consistently beat their initial versions**. Used here: R2 already holds the target
  fixed (same builder, same archive snapshot, equal meta-compute and numbers of candidates); their result is a warning
  that the second half is the hard part and that a positive first half says nothing about it.
* **Recursa** (Zhu, Lin, Shi, Lin and Zhou; arXiv 2611.04035, 2026-11-04; new since the previous runs). A system that
  builds and refines its own knowledge repository (instructions, skills, memory) with parallel learner agents, keeping
  an edit only if it fixes failing tasks without regressions; held-out all-pass 30.0% to 55.0% with one model. The
  improver itself is never modified, and the per-round test scores do not rise steadily (48, 55, 43, 52, 48). Used
  here: nothing new; it is the expert-iteration half again.

Not checked this run (no time inside the ten minutes): AlphaEvolve and ShinkaEvolve (named in the directive for
orientation), and new work on library learning in theorem proving; a search for the latter returned only older
items (2024 to mid-2026) and nothing was relied on.
