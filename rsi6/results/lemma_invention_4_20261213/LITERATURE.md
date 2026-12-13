# Literature scan for Track A, attempt 4: a model that can tell an invented lemma from a given statement (2026-12-13)

The scan was run on 2026-12-12, about 22:57 to 23:25 UTC (2026-12-13 morning, Korean time), before this plan was
written, for both tracks of the day's first scheduled run; this file keeps what bears on Track A. Window: 2026-11-29 to
2026-12-13, with weight on anything listed since the previous run's scan (2026-12-12), on library learning and lemma or
abstraction invention in theorem proving and program synthesis, expert iteration and self-improving provers, and
recursive self-improvement; plus older work on this attempt's question: what a learned premise selector or recognition
model is trained on after lemmas or abstractions are added, and how retrained models vary in expert iteration. Nothing
here is quoted; the summaries are ours.

## Queries and sources checked (2026-12-12/13)

Web searches (extended mode): four "arXiv December 2026" queries, one per area (library learning, expert iteration,
recursive self-improvement, tiny recursive and looped models); premise selection after lemma extraction; "arxiv 2612"
lemma libraries; "arxiv 2612" Lean provers. Standard mode: expert iteration restarts and weight averaging; DreamCoder
replays and fantasies; weighted ensembles of successive models. Sources that worked: the web search; arXiv abstract,
PDF and HTML pages (some served as stored copies); the publications page of the Innsbruck computational logic group (a
PDF). Source that failed: the arXiv listing page of cs.LO (the fetch was not permitted in time), so the window was
covered by search engines, not by a sweep of the listings by date; the last day or two may not be indexed yet. A missed
paper is therefore possible.

## Inside the window

Nothing listed on or after 2026-12-12 was found in these areas. Within the two weeks:

* **Training a 4B Lean Prover with Search and Reinforcement Learning: A Matched-Budget Comparison of Expert Iteration
  and GRPO.** Braun, 2026 (5 Dec). <https://arxiv.org/abs/2612.08936>. At equal compute, expert iteration and a step-level
  policy-gradient method end about level, the latter ahead at half the budget; a value model accounts for about a third
  of the gain. Each comparison is one run without seed variation, the same caution this line's 9-each-way swing between
  two retrained models raises.
* **What Improves, Who Drives It: A Roadmap Towards Reliable RSI.** Liu et al., 2026 (late November).
  <https://arxiv.org/abs/2611.37168>. A survey of recursive self-improvement; nothing on the variance of retrained
  models or on library learning that bears on this attempt.
* **Can Self-Play Keep Improving Itself? One Step of Memory Raises Its Error Tolerance.** Jiang, 2026 (late November).
  <https://arxiv.org/abs/2611.40652>. A theoretical account of self-play provers in which keeping one parent per sample
  raises how much error a curriculum tolerates; it concerns curricula, not what the learner is shown about its library.

The items recorded by the scans of 2026-12-11 and 12-12 (HyperLean, 2612.15368; self-play that generalizes for
recursive self-improvement, 2612.09570; anytime-valid gating of self-modification, 2612.11856; a meta-analysis of
recursive self-improvement, 2612.14864) were not seen to change and are in attempt 3's `LITERATURE.md`.

## On this attempt's question

* **Lemmatization for Stronger Reasoning in Large Theories.** C. Kaliszyk, J. Urban, J. Vyskočil, FroCoS 2015.
  <https://cl-informatik.uibk.ac.at/images/publications_pdf/2015/15frocos2.pdf>. Mines lemmas from automated proofs of a
  large library, filters them, and retrains learned premise selectors (k-nearest neighbours, naive Bayes) on three
  versions of the dependency data: with the new lemmas left out of the proofs (as if expanded), with the lemmas linked to
  the axioms they rest on, and with each theorem also linked to the lemmas of its own proof; the best variant proves about
  6.6% more problems than the selector without lemmas. **The closest prior work** to this attempt's question (what the
  retrained selector sees of the invented lemmas). It differs in that their selectors see every premise by name and by
  its symbols, so an invented lemma is always a distinct item to them; design x's ranker sees no names, and this attempt
  gives it one provenance feature instead.
* **Learning-assisted theorem proving with millions of lemmas.** C. Kaliszyk, J. Urban, 2014/2015.
  <https://arxiv.org/abs/1402.3578>. The same programme at the scale of HOL Light's recorded inference steps: lemmas are
  selected from all intermediate steps by usefulness measures and added to the premise selector's data. Context: invented
  lemmas are useful to a learned selector when it can learn when to pick them.
* **DreamCoder: bootstrapping inductive program synthesis with wake-sleep library learning.** K. Ellis et al., PLDI 2021
  (arXiv 2020). <https://arxiv.org/abs/2006.08381>. After each compression step the recognition model is trained on the
  task solutions rewritten in the new library (replays) and on programs sampled from it (fantasies); each library routine
  is a primitive of its own to the model. The analogue of "the next model learns to use the library" that this attempt
  borrows in its weakest form: a model whose inputs can tell library routines from base primitives.
* **REFACTOR: Learning to Extract Theorems from Proofs.** J. Zhou et al., ICLR 2024. <https://arxiv.org/abs/2402.17032>.
  Extracts reusable theorems from set.mm proofs with a graph network and refactors the library; the prover is then
  trained on proofs that use the extracted theorems, which a language model sees by name. Recorded by attempt 1's scan;
  cited here for the same reason as DreamCoder.
* **Library Learning Doesn't: The Curious Case of the Single-Use "Library".** I. Berlot-Attwell, F. Rudzicz, X. Si,
  2024. <https://arxiv.org/abs/2410.20274>. Libraries learned by language-model systems are rarely reused; the gains come
  from other effects. Why this plan reports how many panel proofs cite a lemma and how much of the gain comes from them,
  and why clause (c) is part of the gate.
* **Variance of retrained models in expert iteration.** No paper was found that targets it directly. Polu et al. (2022,
  <https://arxiv.org/abs/2202.01344>) and ReST-EM (Singh et al., 2023, <https://arxiv.org/abs/2312.06585>) retrain each
  round from the base model on all data so far rather than continuing from the last round (from memory of those papers;
  not re-read in this scan). This attempt does not change how the model is retrained; it gives the retrained model a way
  to hold the lemma choices other than by moving its generic weights.

## Closest prior work, and what differs

Kaliszyk, Urban and Vyskočil (2015) is the closest: invented lemmas added to a library and learned premise selectors
retrained with them. Their selectors identify every premise by name and symbols; here the ranker is name-free, its
observers are chosen by the system from held-out likelihood of its own proofs, and the question is whether one
provenance feature (invented or given) is what such a ranker lacks to use its own lemmas. No published work was found
that adds a provenance feature to a name-free premise ranker in an expert-iteration chain whose lemmas are invented from
its own kernel-accepted proofs; the scan could not sweep the listings by date, so this is claimed only as far as it
checked.
