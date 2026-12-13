# Literature for Track A, mechanism 2, attempt 1 (scan of 2026-12-13)

The scan was run on 2026-12-13 for this run (both tracks), by reading listings and papers; every summary below is in
this project's words. It covers what was published since the previous scans (2026-12-11 to 12-13) and the two weeks
before, and, because this run starts a new mechanism, older work on model-based pruning of proof search.

## Queries and sources checked (2026-12-13)

* **arXiv, by listing day** (titles of every new submission; abstracts of the papers kept): cs.LO, every entry of the
  listing days 1 to 11 December 2026 (`arxiv.org/catchup/cs.LO/<day>` and the `recent` and `pastweek` pages); cs.LG and
  cs.AI, every new submission of 1 to 11 December (cross-lists only in part, replacements mostly not); cs.NE, the
  `recent` page (9 to 11 December complete) and the catch-up pages of 1 to 7 December, which may be incomplete.
* **Hugging Face daily papers** to 2026-12-11; alphaxiv abstract pages for the kept papers.
* **Web search** (2026-12-13), among others: "MaLARea SG1 semantic guidance countermodels premise selection"; "SCOTT
  semantically constrained Otter FINDER semantic resolution"; "detecting unsolvable queries definite logic programs
  finite model pre-interpretation"; "Gelernter geometry machine diagram reject false subgoals"; "counterexample filtering
  subgoals neural theorem prover"; "Metamath set.mm automated prover semantic filter truth table"; "Prover9 semantic
  guidance interpretations Mace4"; "Zeno counterexample finding false subgoals"; "ACL2s counterexample generation
  subgoals"; "automatically generated finite models prune backward chaining proof search"; "MaGIC matrix generator
  implication connectives"; "Learning Abstractions for Program Synthesis ATLAS"; "lemma invention library learning
  theorem proving new paper December 2026"; "Metamath set.mm prover 2026 learned premise ranker expert iteration".
* **Not reachable**: the arXiv API (refused by its robots rules and by this session's network policy) and arXiv search;
  nothing announced after the listing of 2026-12-11 could be seen (submissions of 12 and 13 December are announced
  later). Google Scholar, Semantic Scholar and OpenReview were reached only through web search.

## Recent papers that bear on this run (window 2026-11-29 to 2026-12-11)

* **Lin Yao, "HyperLean: Beyond Isolated Proofs via Multi-Corpus Proof Hypergraphs"** (2026), https://arxiv.org/abs/2612.15368.
  An AND-OR graph over many Lean builds records which premises proofs use together; a model trained on searches over it
  retrieves supporting lemmas. It composes existing lemmas and invents none; nothing semantic.
* **Bertil Braun, "Training a 4B Lean Prover with Search and Reinforcement Learning: A Matched-Budget Comparison of Expert
  Iteration and GRPO"** (2026), https://arxiv.org/abs/2612.08936. At equal search budgets expert iteration and the best
  GRPO variant tie at the full budget; a value model carries part of the gain, and cheap in-training evaluations ranked
  recipes wrongly. It supports this line's habit of comparing at matched budgets with held-out panels, not training
  curves.
* **Shu Miao et al., "Directed Multi-Relational GCNs for Premise Selection in Lean"** (2026), https://arxiv.org/abs/2612.07376.
  Learned and structural matching scores of premises complement each other; this run's chain ranks by structural
  relations only, as before.
* **Yunkun He et al., "Knowledge compression and reuse in AI and human contributions to mathematics"** (2026),
  https://arxiv.org/abs/2612.04372. Proofs that are not factored into reusable lemmas are reused less; background to the
  lemma line this run closes, not to the filter.
* On recursive self-improvement, **Surina et al., "Waiting for Gödel"** (2612.06167) and **Zhao and Ou, "Self-Modification
  Without Self-Improvement?"** (2612.04773) find that self-modifying improvers do not clearly beat fixed ones at matched
  budgets: a caution this run keeps by measuring the filter against the incumbent at equal units and measured CPU.

Nothing in the window used a semantics to prune a proof search.

## Closest prior work to this mechanism

1. **Gelernter, "Realization of a geometry-theorem proving machine"** (1959); **Reiter, "The Use of Models in Automatic
   Theorem-Proving"** (UBC TR 72-09, 1972, https://www.cs.ubc.ca/sites/default/files/tr/1972/TR-72-09.pdf) and **"A
   Semantically Guided Deductive System for Automatic Theorem-Proving"** (IJCAI 1973, https://ijcai.org/proceedings/1973/0006.pdf).
   A goal-directed prover drops subgoals that are false in a model of the hypotheses (a diagram; for Reiter, any model).
   The model is given by hand; Reiter names its automatic construction as an open problem. This is the closest idea:
   the filter here is the same sound check, with interpretations the system finds itself, for its whole library.
2. **Bruynooghe, Vandecasteele, de Waal and Denecker, "Detecting Unsolvable Queries for Definite Logic Programs"**
   (1998, 1999; https://arxiv.org/abs/cs/0003067) and **Pelov and Bruynooghe** (2000; https://arxiv.org/abs/cs/0003069).
   An abductive search finds a finite interpretation of a program's function symbols in which a query is false, which
   proves the query has no solution, with no semantics given. It refutes one query at a time; here interpretations are
   found once for a library, kept valid as it grows, and used on every goal of a learned search. **Lucas and Gutiérrez**
   (2018 to 2020; the tools AGES and infChecker) do the same for infeasibility in rewriting.
3. **SCOTT** (Slaney, IJCAI 1993; Slaney, Lusk and McCune, CADE 1994; Hodgson and Slaney, IJCAR 2001) and **Prover9's
   semantic guidance** (interpretations supplied by the user, usually found with Mace4). Finite models found by a model
   finder steer a forward saturation prover's choice of clauses. They guide rather than prune, act forward rather than on
   goals, and are not chosen or kept by what the library requires of them.
4. **MaLARea SG1** (Urban, Sutcliffe, Pudlák and Vyskočil, IJCAR 2008) and **SRASS** (Sutcliffe and Puzis, CADE 2007).
   Countermodels found during failed attempts become features of learned premise selection. Soft features, not a sound
   filter; the models need not make the library valid.
5. **MaGIC** (Slaney, 1995, https://users.cecs.anu.edu.au/~jks/magic.html). Enumerates small matrices that validate a
   propositional logic, for independence proofs. The closest to the invention step here (tables per constructor that
   make a set of schemas valid), never used inside a proof search.
6. **Counterexample checking with the intended semantics**: Zeno (Sonnex, Drossopoulou and Eisenbach, TACAS 2012)
   tries to refute every new goal before proving it; ACL2s (Chamarthi et al., 2011, https://arxiv.org/abs/1105.4394) and
   IsaCoSy (Johansson, Dixon and Bundy, 2011) refute generalizations and conjectures by testing; in 2026, neuro-symbolic
   provers discard proof states or lemma decompositions that QuickCheck, Nitpick or Plausible refute
   (https://arxiv.org/abs/2603.19715, https://arxiv.org/abs/2603.19329). The semantics there is the intended one,
   executable; here nothing is given.
7. **ATLAS** (Wang, Anderson, Dillig and McMillan, CAV 2018, https://arxiv.org/abs/1804.04152). Abstractions that prune
   program synthesis are learned from training problems. The nearest precedent for a system choosing its own pruning
   abstraction; different domain and mechanism.
8. **Metamath provers** (Holophrasm, https://arxiv.org/abs/1608.02644; GPT-f, https://arxiv.org/abs/2009.03393; MetaGen,
   https://arxiv.org/abs/2002.07019; HTPS, https://arxiv.org/abs/2205.11491): their filters are syntactic (viability,
   grammar, unification); none uses a semantics.

**Verdict of the scan.** The mechanism as specified (interpretations of every constructor, found with no semantics so
that the system's whole library is valid, kept valid as the library grows, used as a sound goal filter inside a learned
backward-chaining Metamath search whose next model learns from what the filtered search proves) was not found published.
Each part has precedent: the sound filter (Gelernter, Reiter), interpretations found with no semantics for one query
(Bruynooghe et al.), models found to guide a prover (SCOTT), matrices that validate a logic (MaGIC). Two remarks of the
scan were taken into the design: distinct-variable conditions may be ignored when checking validity (it only admits
fewer interpretations), and a goal with open variables may be dropped only if it is false for every value of them.

**Fallbacks considered and not chosen.** Tabling of minimum-cost proofs of independent subgoals in a cost-bounded
search is published in substance (Astrachan and Stickel, CADE 1992, caching and lemmaizing; the AND-OR cost-aware search
LEVER, https://arxiv.org/abs/2610.11862; lightest derivations, Felzenszwalb and McAllester, JAIR 2007). Hindsight
relabelling of subgoals proved inside failed searches is published (Aygün et al., ICML 2022; Poesia et al., NeurIPS
2024, https://arxiv.org/abs/2407.00695).
