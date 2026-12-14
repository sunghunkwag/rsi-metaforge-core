# Literature check, Track R run 2 (2026-12-14, about 16:10 UTC; at most ten minutes)

Each item was read at its source (the arXiv abstract page or the paper's first part) during this run; what follows is
in our own words, and only what bears on the design or the reading of Track R. Nothing here changed a version of B or
I, a gate or a reading.

* **What Improves, Who Drives It: A Roadmap Towards Reliable Recursive Self-Improvement** (Liu, Feng, Huang and
  others; arXiv 2611.37168, November 2026; a survey, not new since run 1 but not recorded then). It sorts the work by
  what is changed (outputs, memory, tools, the agent's own code, the improver) and by where the feedback comes from.
  Its main point is the one R2 is built on: a stronger successor does not show that the revised improver is better at
  producing the next gain; that has to be tested directly, by continuing from the same starting system with the
  original and the revised improver at matched continuation budgets, with the cost of building the improver reported
  apart. It also asks that a change to the feedback (the evaluator) be audited like a change to the task, that
  independent anchors stay fixed when internal evaluators evolve, and that a useful lineage need not improve at every
  generation. Used here: nothing new to build; it agrees with R2's controls (same builder and archive snapshot, equal
  meta-compute and numbers of candidates) and with keeping the gates, panels and checkers outside the modifiable
  surface.
* **ShinkaEvolve** (Lange, Imajuku and Cetin; arXiv 2509.19349, September 2025; named in the directive for
  orientation, not checked in run 1). Program evolution with language models as mutation operators, made
  sample-efficient by three parts: parent sampling that balances exploitation and exploration, rejection of candidates
  whose code is not novel enough before they are evaluated, and a bandit that chooses among several language models. It
  reports a new best circle packing found with about 150 evaluated samples. Bearing on Track R: the notes of the
  parallel line (`README.md` of this folder) say that some proposals reaching screening can be inert (a decay of older
  passes in a builder that reads only the latest pass) and that proposal slots repeat; a novelty or inertness check
  before screening is the kind of operator an improver may come to own. Under the discipline of instruction 35 it is not hand-added to I by the working session.

Searched without finding new work relied on: expert iteration and library learning in theorem proving since run 1
(the results were the items Track A's notes already cover, for example DreamProver, 2026-04, in
`rsi6/results/lemma_invention_20261211/LITERATURE.md`). Not read this run: "Recursive self-improvement of AI research
agents" (arXiv 2609.26457), which a search returned; it is left for the next check.
