# Literature scan for Track A, attempt 2: lemmas kept by their measured use (2026-12-12)

The scan was run on 2026-12-12, before this plan was written, for both tracks of the day's scheduled run; this file
keeps what bears on Track A. Window: 2026-11-28 to 2026-12-12 (attempt 1's scan of 2026-12-11 covered 2026-11-27 to
2026-12-11; this one repeats the last two weeks), on library learning and lemma or abstraction invention or selection
in theorem proving and program synthesis, expert iteration and self-improving provers, and recursive
self-improvement; plus older work on the question of this attempt, which attempt 1's scan did not cover: the utility
problem of learned macro-operators, and selection of learned macros or lemmas by their measured effect on search.
Nothing here is quoted; the summaries are ours.

## Queries and sources checked (all on 2026-12-12)

Web searches (standard and extended mode), among them: arXiv December 2026 library learning lemma invention theorem
proving; utility problem explanation-based learning Minton macro-operators; "Library Learning Doesn't" follow-up
lemma reuse 2026; Metamath set.mm proof search lemma arXiv 2026; library learning abstraction selection by
downstream search utility instead of compression; expert iteration self-improving theorem prover learned premise
selection no language model 2026; macro-operators learned utility filtering planning; lemma discovery
anti-unification proof fragments reusable lemmas 2026; "utility problem" learned lemmas or abstractions pruning by
usage 2026; self-improving theorem prover reusable lemma library transfer unseen theorems; Kaliszyk Urban lemma
mining usefulness; recursive self-improvement arXiv December 2026; "Lemmas: Generation, Selection, Application";
COMPOSER utility problem; Korf 1985 macro-operators; Iba 1989 macro-operators; Newton Levine Fox Long macro-actions;
DreamCoder abstraction selection by search speedup; premise selection lemma usefulness prediction late November
December 2026; Metamath or "set.mm" December 2026.

Sources that worked: the web search; arXiv abstract, HTML and PDF pages reached through search results (several
served as stored copies); ar5iv; ACL Anthology; Springer; the Strathclyde repository; real.mtak.hu (a full text);
mlanthology; Crossref and scilit (metadata only). Sources that failed: the arXiv listing pages and the OpenAlex index
could not be read from this session, so the window was covered by search engines only, not by a sweep of the listings
by date; 2612.15368 (HyperLean) could not be read (rate limit); Etzioni (1993) was not read. A missed paper is
therefore possible.

## Papers used

Inside the window, or at its edge:

* **Waiting for Gödel: Do Self-Improving Agents Improve at Improving?** A. Surina, T. Foster, L. Kirsch, E. Hughes,
  2026 (3 Dec). <https://arxiv.org/abs/2612.06167>. Separates the editor that makes a change from the agent it changes,
  and finds that self-modification raises task scores while evolved editors do not reliably make better edits. It is
  the test this program's recursion half will need (does the improved mechanism make better improvements); attempt 2
  does not reach it.
* **Training a 4B Lean Prover with Search and Reinforcement Learning: A Matched-Budget Comparison of Expert Iteration
  and GRPO.** B. Braun, 2026 (5 Dec). <https://arxiv.org/abs/2612.08936>. At matched search budgets the two recipes
  end level (1,049 against 1,059 of 2,000), and a cheap proxy ranked them wrongly, so selection has to be made by
  full search. The same lesson as this attempt's: a cheap static score (here, compression) is not the search's
  verdict.
* **Direct cognition problem: a semantic skeleton of mathematics and its growth.** V. A. Gromov, N. N. Evdokimov,
  2026. <https://arxiv.org/abs/2611.34210> (date not visible; it may predate the window). Grows proofs forward from
  the propositional axioms of a pinned `set.mm` and picks "anchor" lemmas by how many retained proofs they cover; ten
  anchors shorten 30 unseen proofs. Selection by coverage of the system's own proofs, as in attempt 1, not by measured
  use on other problems.

Older work on this attempt's question:

* **Learning macro-actions for arbitrary planners and domains.** M. A. H. Newton, J. Levine, M. Fox, D. Long, ICAPS
  2007. <https://strathprints.strath.ac.uk/5390/>. Builds macros from the plans of some example problems and keeps
  each one only if it performs well when the planner solves the remaining example problems with it. **The closest
  prior work found** to this attempt's rule (keep a candidate only by its measured effect on training problems it was
  not built from); it is in planning, with a genetic search over macros, not in theorem proving, and without a
  learned ranker that is retrained on the results.
* **Learning Search Control Knowledge: An Explanation-Based Approach.** S. Minton, Kluwer 1988 (seen through
  Zito-Wolf's review, <https://link.springer.com/content/pdf/10.1007/BF00114164.pdf>). PRODIGY scores each learned
  control rule by the search it saves minus the cost of matching it, and discards those that cost more than they
  save. The source of the term "utility problem": learning more rules can make search slower.
* **Macro-FF.** A. Botea, M. Enzenberger, M. Müller, J. Schaeffer, JAIR 2005. <https://arxiv.org/abs/1109.2154>.
  Macros taken from training solutions are weighted by how much they reduce expanded nodes on training problems;
  gains depend on the domain.
* **A heuristic approach to the discovery of macro-operators.** G. A. Iba, Machine Learning 3, 1989.
  <https://link.springer.com/article/10.1007/BF00116836>. Macros proposed during search pass static and dynamic
  filters; macros learned on easy problems solved harder ones.
* **COMPOSER.** J. Gratch, G. DeJong, AAAI 1992. <https://mlanthology.org/aaai/1992/gratch1992aaai-composer>. A
  statistical answer to the utility problem (adopt a learned rule only when its benefit is significant on sampled
  problems). Only the abstract was read.
* **Lemmas: Generation, Selection, Application.** M. Rawson, C. Wernhard, Z. Zombori, W. Bibel, 2023.
  <https://arxiv.org/abs/2303.05854> (full text read at <https://real.mtak.hu/172956/1/2303.05854.pdf>). Lemmas are
  generated by enumerating proof structures; a lemma's utility is the reduction in inference steps when its own target
  problem is proved again with it added; a learned model trained on these values selects lemmas for several provers
  (leanCoP 77 to 113 of 312 problems, Vampire 263 to 284). **The closest prior work in theorem proving**; it measures
  utility on the lemma's own target and learns to predict it, where this attempt measures cited use on other training
  problems and keeps the lemma itself.
* **Lemma Mining over HOL Light.** C. Kaliszyk, J. Urban, 2013. <https://arxiv.org/abs/1310.2797>. Ranks mined lemmas
  by how often later proofs use them and how costly they are to re-derive; success rose by about three points. A
  retrospective measure, close to attempt 1's.
* **REFACTOR: Learning to Extract Theorems from Proofs.** J. P. Zhou, Y. Wu, Q. Li, R. Grosse, ICLR 2024.
  <https://arxiv.org/abs/2402.17032>. Extracted `set.mm` theorems are filtered for validity only; 31% of the
  retrained prover's successful proofs used one.
* **Library Learning Doesn't** (2024, <https://arxiv.org/abs/2410.20274>), **LLM Library Learning Fails** (2025,
  <https://arxiv.org/abs/2504.03048>) and **Is This LLM Library Learning?** (EACL 2026,
  <https://aclanthology.org/2026.eacl-long.163/>), I. Berlot-Attwell, F. Rudzicz, X. Si (and T. Sesterhenn). Learned
  lemmas are rarely reused and the gains vanish against compute-matched baselines; why reuse is measured per proof
  and the arms are compared at equal units and measured CPU.
* **Bayesian Program Learning by Decompiling Amortized Knowledge.** A. B. Palmarini, C. G. Lucas, N. Siddharth, ICML
  2024. <https://arxiv.org/abs/2306.07856>. Chooses library functions by what the search policy already prefers rather
  than by compression, and learns faster than DreamCoder early on. Another move away from compression as the
  criterion.
* **Prospective Compression in Human Abstraction Learning.** L. Hernandez Cano et al., 2026.
  <https://arxiv.org/abs/2605.09985>. People choose abstractions for the tasks to come, which compression of past
  solutions does not explain. The same distinction as this attempt's (prospective use against retrospective
  compression), in people.
* **DreamProver.** Y. Zhang et al., 2026. <https://arxiv.org/abs/2604.26311>. A language-model wake-sleep agent whose
  lemma library is aimed at transfer to unseen theorems and consolidated by compression.

Not used: a PDF on GitHub ("On the Value of Abstractions: Abstraction Selection in Bounded Program Synthesis",
<https://github.com/cucupac/program-synthesis>) reports that choosing abstractions by search cost on a separate set
beat choosing by compression, but it shows no authors or date and could not be checked, so nothing rests on it.

Three of these pages (2303.05854 with its full text, the Strathclyde record of Newton et al., 2612.06167) were also
opened directly by the main session on 2026-12-12 to check the scan's summaries; the others rest on the scan's reading.

## Closest prior work

In planning, Newton, Levine, Fox and Long (2007): macros kept only by their measured performance on the example
problems they were not built from. In theorem proving, Rawson, Wernhard, Zombori and Bibel (2023): lemma utility
measured as the speed-up on the lemma's own target and learned. No work found keeps lemmas invented from a system's
own verified proofs by their cited use on other training theorems inside an expert-iteration chain; the window
itself had nothing on lemma selection by measured use.
