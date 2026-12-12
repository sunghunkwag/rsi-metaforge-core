# Literature scan for Track A, attempt 3: lemmas generalized to the most general statement of their steps (2026-12-12)

The scan was run on 2026-12-12 (evening, Korean time), before this plan was written, for both tracks of the day's second
scheduled run; this file keeps what bears on Track A. Window: 2026-11-28 to 2026-12-12 (the previous run's scan, the
same morning, covered the same two weeks; this one looked again for anything listed since), on library learning and
lemma or abstraction invention in theorem proving and program synthesis, expert iteration and self-improving provers,
and recursive self-improvement; plus older work on the question of this attempt, which the earlier scans did not
cover: explanation-based generalization (EBG) of proofs, generalization of lemmas and tactics in theorem provers, and
the comparison of most-specific (anti-unification) with most-general (EBG) generalization for reuse. Nothing here is
quoted; the summaries are ours.

## Queries and sources checked (all on 2026-12-12)

Web searches (standard and extended mode), among them: arXiv December 2026 lemma invention theorem proving library
learning; explanation-based generalization Mitchell Keller Kedar-Cabelli 1986; Kedar-Cabelli McCarty 1987
explanation-based generalization as resolution theorem proving; EBG anti-unification most specific comparison
induction over explanations Flann Dietterich; O'Rorke LT revisited explanation-based learning Principia Mathematica;
Mooney Bennett 1986 domain independent explanation-based generalizer EGGS; Kolbe Walther proof analysis
generalization and reuse; Shavlik generalizing number BAGGER2; Prieditis Mostow PROLEARN; van Harmelen Bundy EBG and
partial evaluation; Minton utility of explanation-based learning; Gratch DeJong COMPOSER; Kaliszyk Urban lemma mining
HOL Light; Vyskočil Stanovský Urban proof compression by invention of definitions; Hetzl Leitsch Weller quantified
cut introduction; library learning abstraction invention arXiv 2612; expert iteration self-improving theorem prover
December 2026; recursive self-improvement arXiv December 2026; Metamath set.mm proof search learned premise selection
2026; Rawson Wernhard Zombori Bibel lemmas generation selection application; Peano tactic induction; LEMMA learned
symbolic abstractions; Fikes Hart Nilsson generalized robot plans; Felty Howe generalization and reuse of tactic
proofs; anti-unification library learning 2026; "explanation-based generalization" 2026; Minton 1985 selectively
generalizing plans; automatically generalizing proofs and statements Lean; Stitch; LILO; HyperLean; Twitch
equational abstractions; DreamCoder; theorem discovery in a formal axiomatic system; Zombori Wernhard Rawson lemma
learning condensed detachment follow-ups.

Sources that worked: the web search; arXiv abstract and HTML pages (several served as stored copies); mirrors
(arxivsignals.io) for pages the fetch service rate-limited; Springer, IJCAI, AAAI and Dagstuhl proceedings pages;
mlanthology; a PDF of O'Rorke (1989). Sources that failed: the export.arxiv.org API (refused by its robots rules) and
the arXiv listing pages (only partly readable), so the window was covered by search engines, not by a sweep of the
listings by date; dblp (a bot block); the page of 2612.15368 (rate limit; read on a mirror); the AAAI page of PROLEARN
(no title or authors shown; left out); Kedar-Cabelli and McCarty (1987) has no page of its own that could be found (it
is known here only as a citation). A missed paper is therefore possible.

## Papers used

Inside the window (none is about generalizing lemmas):

* **HyperLean: Learning to Extract and Compose from Multi-Corpus Lean 4 Proof Hypergraphs.** Yao, 2026 (10 Dec).
  <https://arxiv.org/abs/2612.15368>. Builds a premise hypergraph over several Lean 4 corpora to fine-tune a language
  model and adds a tool that extracts lemmas interactively. No generalization step; not used further.
* **Making Self-Play Generalize for LLM Recursive Self-Improvement.** Duan, 2026 (6 Dec).
  <https://arxiv.org/abs/2612.09570>. Rewards a task proposer by the gain its tasks produce on probes the learner has
  not seen: the same principle as attempt 2's selection (credit only use on other problems), applied to tasks.
* **Constitutional Multi-Order Recursive Self-Improvement: Anytime-Valid Statistical Gating and Sandboxed
  Meta-Optimization.** Yu, Choi, 2026 (7 Dec). <https://arxiv.org/abs/2612.11856>. Promotes a self-modification only
  after sequential (martingale) tests with online control of false discoveries; a sequential alternative to this
  line's fixed-panel gate, not adopted here (the gate is fixed by attempt 1's plan).
* **Recursive Self-Improvement of Large Language Models: A Meta-Analysis.** Garrido-Merchan, 2026 (listed 10 Dec).
  <https://arxiv.org/abs/2612.14864>. Across published studies the gains of repeated self-training shrink by the third
  round; context for the saturation of amendment 8 (+8, +1, +10), nothing more.

On this attempt's question:

* **Explanation-based generalization: A unifying view.** T. M. Mitchell, R. M. Keller, S. T. Kedar-Cabelli, Machine
  Learning 1(1), 1986. <https://link.springer.com/article/10.1007/BF00116250>. Defines EBG: explain why one example is
  an instance of a concept, then keep the weakest conditions under which the same explanation goes through. Attempt 3
  does this for a fragment of a proof: the fragment is the explanation, and its statement is regressed through the
  rule schemas it uses.
* **A Domain Independent Explanation-Based Generalizer.** R. J. Mooney, S. W. Bennett, AAAI 1986.
  <https://cdn.aaai.org/AAAI/1986/AAAI86-093.pdf>. Its procedure (EGGS) unifies each pair of linked patterns in an
  explanation and composes the unifiers into one substitution, which gives the most general explanation of that
  structure. This is the algorithm of `build_general`: one equation per wired premise, one most general unifier.
* **Explanation-based learning: An alternative view.** G. DeJong, R. Mooney, Machine Learning 1(2), 1986.
  <https://link.springer.com/article/10.1007/BF00114116>. A companion framing of the same idea; cited for context.
* **A Study of Explanation-Based Methods for Inductive Learning.** N. S. Flann, T. G. Dietterich, Machine Learning 4,
  1989. <https://mlanthology.org/mlj/1989/flann1989mlj-study/>. Compares EBG with taking the most specific common
  generalization of several examples' explanations (the method of attempts 1 and 2 when a shape recurs) and finds that
  EBG can overgeneralize when the rules are written loosely. With sound rule schemas (every Metamath assertion is one)
  the generalized lemma cannot be false; the risk that remains is a lemma that is valid but too weak to guide search.
* **LT Revisited: Explanation-Based Learning and the Logic of Principia Mathematica.** P. O'Rorke, Machine Learning 4,
  1989. <https://mlanthology.org/mlj/1989/oaposrorke1989mlj-lt>. Re-runs the Logic Theorist on Principia's
  propositional chapter, storing either each proved theorem or its explanation-based generalization; the generalized
  store solved a few more theorems under a tight search limit, and with more search the two were level. The closest
  old precedent: a small gain at a tight budget is the most to expect, and a larger budget can erase it.
* **Overgenerality in Explanation-Based Generalization.** H. Hirsh, 1990 (Springer chapter).
  <https://link.springer.com/chapter/10.1007/978-1-4613-1641-1_6>. Conditions that the rules leave implicit make EBG's
  results too general. Here the implicit conditions are the sorts of variables and the distinct-variable conditions:
  the unifier keeps sorts apart, and every lemma carries the distinct-variable pairs its steps need (both checkers
  verify each lemma).
* **Selectively Generalizing Plans for Problem-Solving.** S. Minton, IJCAI 1985. <https://ijcai.org/proceedings/1985/114>.
  Keeps a generalized plan fragment only if it is used often or solves hard subgoals: generalization followed by
  selection by use, the shape of attempt 3 (with attempt 2's selection).
* **Generalization and Reuse of Tactic Proofs.** A. Felty, D. Howe, LPAR 1994.
  <https://www.site.uottawa.ca/~afelty/dist/lpar94.pdf>. Derives the most general rule a proof justifies by unifying each
  parent's premise with its child's conclusion, in a higher-order setting where a unifier may not exist; in Metamath's
  first-order term language one always exists for a fragment that has an instance.
* **Lemmas: Generation, Selection, Application.** M. Rawson, C. Wernhard, Z. Zombori, W. Bibel, TABLEAUX 2023.
  <https://arxiv.org/abs/2303.05854>. On condensed-detachment problems, candidate lemmas are taken from a system's own
  proofs in their most general form, and a learned model chooses among them from the measured change in proof effort,
  with the loop repeated (method as read by the scan; the main session confirmed title, authors and date from the
  abstract page). **The closest prior work found** to attempt 3 as a whole.
* **Mathematical Knowledge Bases as Grammar-Compressed Proof Terms: Exploring Metamath Proof Structures.**
  C. Wernhard, Z. Zombori, 2025. <https://arxiv.org/abs/2505.12305>. Treats `set.mm`'s proofs as terms and a knowledge
  base as a grammar that compresses them; the lemmas it finds are stated by their most general theorems and chosen by
  how much they compress (as read by the scan). The closest work on `set.mm` itself: the same generalization, with
  selection by compression (attempt 1's rule) and on human proofs.
* **Generating Theorems by Generating Proof Structures (Extended Version).** C. Wernhard, 2026 (17 Feb).
  <https://arxiv.org/abs/2602.15511>. Lemmas stated as most general theorems of generated proof structures raise the
  number of propositional `set.mm` theorems that automated provers prove (as read by the scan): evidence that lemmas in
  this form can transfer to unseen goals.
* **Twitch: Learning Abstractions for Equational Theorem Proving.** Axelrod, Johansson, Smallbone, 2026 (IJCAR).
  <https://arxiv.org/abs/2603.06849>. Keeps an abstraction only after a trial run of the prover measures a speed-up;
  measured use as in attempt 2, with generality still taken from the instances.
* **DreamProver: Evolving Transferable Lemma Libraries via a Wake-Sleep Theorem-Proving Agent.** Zhang, Sun, Bi et al.,
  2026 (29 Apr). <https://arxiv.org/abs/2604.26311>. Without its step that merges similar lemmas, the library grows and
  falls below having no library (as read by the scan): independent evidence that many specific lemmas can hurt.
* **Lemma Mining over HOL Light.** C. Kaliszyk, J. Urban, 2013. <https://arxiv.org/abs/1310.2797>. Ranks intermediate
  proof steps as lemma candidates and measures their usefulness by re-proving; measured use, without generalization.
* Library learners that generalize from observed instances (DreamCoder, arXiv 2006.08381; Stitch, arXiv 2211.16605;
  babble, arXiv 2212.04596; LILO, arXiv 2310.19791; Peano, arXiv 2211.15864): their abstractions come from fragments
  recurring in a corpus, mostly kept by compression; none derives an abstraction's generality from the rules
  themselves. They are the family of attempts 1 and 2.

## Closest prior work

**Rawson, Wernhard, Zombori and Bibel (2023)**: most-general lemmas taken from a system's own proofs, chosen by a model
of their measured effect on proof effort, iterated. It is not on `set.mm` and has no expert-iteration chain with a
learned premise ranker that is retrained on proofs using the lemmas. On `set.mm`, **Wernhard and Zombori (2025)** state
lemmas in the same most general form, but choose them by compression over human proofs. The old precedent closest in
spirit is **O'Rorke (1989)** with **Minton (1985)**: generalize from one's own proofs, keep what is used.

**What attempt 3 adds, as far as this search could check:** the generalization is applied to fragments of the
system's own kernel-accepted proofs inside an expert-iteration chain whose next model learns from proofs that use the
lemmas; candidates are kept only by their cited use on other training theorems under the test's library rule (attempt
2's selection); the generalization and the selection are written against an interface that does not mention
Metamath; and the evaluation separates the lemmas' effect from the model's (arm IL) at equal units and measured CPU,
against random fragments generalized the same way.
