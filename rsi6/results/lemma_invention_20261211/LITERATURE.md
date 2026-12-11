# Literature scan for Track A, attempt 1: lemma invention (2026-12-11)

The scan was run on 2026-12-11 for this run (Track A's first; no earlier run of the line to scan since). It covers
library learning and lemma or abstraction invention in theorem proving and program synthesis, expert iteration and
self-improving provers, and recursive self-improvement, with a window of at least two weeks before the run
(2026-11-27 to 2026-12-11) and the older anchors this mechanism builds on. Only papers that bear on this run's idea
are listed. Nothing here is quoted; the summaries are ours.

## Queries and sources checked (all on 2026-12-11)

Web searches (standard mode), each with what it turned up:

| Query | Relevant |
| --- | --- |
| library learning theorem proving 2026 | yes (DreamProver, Berlot-Attwell et al., LLM2Ltac) |
| lemma invention learned lemmas formal theorem proving 2025 | yes (Lemmanaid, Rawson et al.) |
| DreamCoder wake-sleep library learning | yes |
| Stitch top-down synthesis for library learning; babble; LILO; LEGO-Prover | yes |
| Holophrasm Metamath; MetaGen ("learning to prove theorems by learning to generate theorems"); GPT-f Metamath | yes |
| formal mathematics statement curriculum learning (expert iteration) | yes |
| STP self-play conjecturing and proving; DeepSeek-Prover-V2; Goedel-Prover; LeanAgent | yes |
| Metamath lemma mining set.mm, extract reusable lemmas from proofs | yes (REFACTOR, Wernhard and Zombori, Wernhard) |
| Metamath set.mm proof compression new theorems 2025 | yes (also a Metamath mailing-list thread, not opened) |
| Metamath theorem prover expert iteration set.mm 2025 2026 | partly (HyperTree Proof Search; nothing newer on Metamath) |
| abstraction learning program synthesis library compression 2025 2026 | yes (Leroy, prospective compression) |
| lemma extraction from proofs Lean Isabelle 2025 2026 | yes (MathlibLemma, Strat2Rocq) |
| "library learning" reuse evaluation | yes (the Berlot-Attwell et al. papers) |
| recursive self-improvement arXiv 2026 | partly (mostly agent harnesses) |
| HyperLean; E-Stitch; TacMiner; Peano; RLAD; Minimo; Seed-Prover lemma-style | yes, as listed below |
| ICLR 2026 workshop on AI with recursive self-improvement, accepted papers | partly (no library-learning or proving titles) |

Listings and indexes: the arXiv API (`export.arxiv.org`) and `arxiv.org/search` could not be reached from this
session (refused by the fetch service), so the recent window was covered through arXiv listing pages (cs.LO recent
and November 2026, cs.NE recent; only the first 50 entries of each page were visible) and the OpenAlex index of
arXiv by date (queries on "library learning" + theorem from 2026-11-01, "expert iteration" from 2026-09-01,
"theorem proving" from 2026-11-20, three pages up to 2026-12-13, "program synthesis" from 2026-11-01, "recursive
self-improvement" from 2026-11-15, first page, and "metamath" from 2025-06-01). Semantic Scholar's API and OpenReview
forum pages could not be reached.

## Papers used

* **REFACTOR: Learning to Extract Theorems from Proofs.** J. P. Zhou et al., ICLR 2024.
  <https://arxiv.org/abs/2402.17032>. A graph network marks which nodes of a `set.mm` proof tree form a reusable
  component; the component's leaves become hypotheses, the Metamath verifier checks the result, and the new theorems
  join the library; a prover retrained on the refactored corpus proves more test theorems and uses the new theorems
  in about a third of its proofs. *Closest prior work.* Differences here: the extractor is not learned and not
  trained on human proofs (it mines recurrence in the system's own proofs and generalizes by anti-unification), the
  corpus is the search's own accepted proofs of its train part, and the invention runs inside a generational loop
  whose next model learns from proofs that used the lemmas.
* **DreamCoder.** K. Ellis et al., 2020 (PLDI 2021). <https://arxiv.org/abs/2006.08381>. The wake / abstraction-sleep
  / dream loop: solutions found by search are refactored into library functions, and a recognition model is
  retrained. The loop design here is the same in outline, over proofs instead of programs, and with a cheap
  compression step instead of version spaces.
* **Top-Down Synthesis for Library Learning (Stitch).** M. Bowers et al., POPL 2023.
  <https://arxiv.org/abs/2211.16605>. Finds the abstraction that most compresses a corpus by top-down search, orders of
  magnitude faster than DreamCoder's compressor. Our selection is a much simpler greedy compression of the same kind
  (fresh utility = solutions saved times steps saved).
* **babble.** D. Cao et al., POPL 2023. <https://arxiv.org/abs/2212.04596>. Anti-unification over e-graphs for library
  learning modulo an equational theory. We use plain syntactic anti-unification (no equational theory).
* **Library Learning Doesn't: The Curious Case of the Single-Use "Library".** I. Berlot-Attwell et al., 2024.
  <https://arxiv.org/abs/2410.20274>. In LEGO-Prover's and TroVE's logs the learned libraries are almost never reused,
  and ablations without reuse do as well. Follow-ups by the same group: **LLM Library Learning Fails: A LEGO-Prover
  Case Study** (2025, <https://arxiv.org/abs/2504.03048>; a compute-matched baseline matches LEGO-Prover) and **Is This
  LLM Library Learning? Evaluation Must Account For Compute and Behaviour** (EACL 2026,
  <https://aclanthology.org/2026.eacl-long.163/>; gains largely vanish once compute is charged). This is why the plan
  measures reuse directly (which accepted proofs cite an invented lemma, how often each lemma is used, how much of
  the gain comes from proofs that cite one) and compares at equal units and measured CPU.
* **Mathematical Knowledge Bases as Grammar-Compressed Proof Terms: Exploring Metamath Proof Structures.**
  C. Wernhard, Z. Zombori, 2025. <https://arxiv.org/abs/2505.12305>. Compresses `set.mm` proof terms with a tree
  grammar whose new nonterminals are lemmas; no proof-search evaluation, human proofs only.
* **Generating Theorems by Generating Proof Structures.** C. Wernhard, IJCAR 2026. <https://arxiv.org/abs/2602.15511>.
  Generates proofs without a goal and compresses them into lemmas, which raise the success of first-order provers on
  theorems converted from `set.mm`. No learned ranker, no generations.
* **ATG: Benchmarking Automated Theorem Generation.** X. Lin et al., 2024. <https://arxiv.org/abs/2405.06677>. On
  propositional `set.mm`, generated theorems help Holophrasm and GPT-f a little, and a plain compression baseline beat
  the learned generators: a reason to expect modest effects from compression-made lemmas.
* **Lemma Mining over HOL Light** (C. Kaliszyk, J. Urban, LPAR 2013, <https://arxiv.org/abs/1310.2797>) and
  **Learning-assisted Theorem Proving with Millions of Lemmas** (same authors, 2014,
  <https://arxiv.org/abs/1402.3578>). Mined lemmas fed to learned premise selection raise prover success by a few
  points; one shot, from the human library. The nearest precedent for "add mined lemmas, then learn to rank them".
* **On the Generation of Quantified Lemmas.** G. Ebner et al., J. Automated Reasoning 2019
  (<https://dmg.tuwien.ac.at/hetzl/research/qlemmas.pdf>). Cut introduction: lemmas found by compressing a proof and
  generalized by least general generalization, the proof-theoretic form of "generalize a recurring subproof over its
  hypotheses".
* **Lemmas: Generation, Selection, Application.** M. Rawson et al., 2023. <https://arxiv.org/abs/2303.05854>.
  Enumerated condensed-detachment lemmas ranked by a learned model help Vampire; CPU-scale, no language model.
* **Peano.** G. Poesia, N. Goodman, 2022. <https://arxiv.org/abs/2211.15864>. An agent induces tactics from its own
  solutions and the next generation learns faster with them: a small formal loop of the same shape, without a
  language model.
* **AbstractBeam.** J. Zenkner et al., 2024. <https://arxiv.org/abs/2405.17514>. Stitch mines the model's own
  solutions, the language is extended and the search model retrained; it helps in domain and not under a shift of
  distribution. A warning for transfer from the train part to the panel.
* **Prospective Compression in Human Abstraction Learning.** L. Hernandez Cano et al., 2026.
  <https://arxiv.org/abs/2605.09985>. People choose abstractions for expected future use, not only past compression.
  Our selection is retrospective (past compression only); this is a known limitation and a candidate cause if
  the gate fails.
* **HyperTree Proof Search.** G. Lample et al., 2022. <https://arxiv.org/abs/2205.11491>. Online training on its own
  `set.mm` attempts keeps raising the proof rate; the only expert-iteration result on Metamath found; it invents no
  lemmas.
* **Goedel-Prover** (Y. Lin et al., 2025, <https://arxiv.org/abs/2502.07640>) and **STP** (K. Dong, T. Ma, ICML 2025,
  <https://arxiv.org/abs/2502.00212>). Expert iteration saturates (per-round gains shrink); STP argues that a
  conjecturer is needed to keep improving. This chain's saturation after its third generation is the same
  phenomenon; lemma invention is one way to change what the next generation can reach.
* **LEGO-Prover** (H. Wang et al., ICLR 2024, <https://arxiv.org/abs/2310.00656>), **DreamProver** (Y. Zhang et al.,
  2026, <https://arxiv.org/abs/2604.26311>) and **VeriBase** (Z. Zhang et al., 2026-11-03,
  <https://arxiv.org/abs/2611.01743>). Language-model provers that grow verified lemma libraries; their reuse and their
  compute matching are contested (above). No language model is used here.
* **Training a 4B Lean Prover with Search and RL: A Matched-Budget Comparison of Expert Iteration and GRPO.**
  B. Braun, 2026-12-05. <https://arxiv.org/abs/2612.08936>. At a matched budget the two training recipes come out
  about equal, and a cheap evaluation used during training ranked them wrongly; single runs. Supports reading at
  equal budget on a held-out panel only.
* **Waiting for Gödel: Do Self-Improving Agents Improve at Improving?** A. Surina et al., 2026-12-03.
  <https://arxiv.org/abs/2612.06167>, and **Auditing the Product, Not the Recursion** (Z. Chen et al., 2026,
  <https://arxiv.org/abs/2610.27610>). Claims of a better improver rarely compare improvers from identical starts at a
  matched budget. Here every arm starts from the same model M6 and the same generation budget.
* **Optimizing Proofs at Library Scale (OPAL).** C. Liu et al., 2026 (v2 2026-12-02).
  <https://arxiv.org/abs/2611.40707>. Metric-driven library editing invites reward hacking. Here soundness is held
  by two independent checkers, and usefulness is measured only on a panel no lemma was made from.

## Closest prior work, and what is not found

Nothing found does exactly this on Metamath: mine recurring subproofs from the system's own kernel-accepted
`set.mm` proofs, generalize them over their hypotheses by anti-unification into lemmas that both checkers accept,
add them to the library, and let the next generation's premise-ranking model learn from proofs that use them. The
closest is REFACTOR (same formal system and the same core operation, but a learned extractor trained on human
proofs and one round). The loop structure is DreamCoder's and Peano's. The search covered what the queries and
indexes above could reach on 2026-12-11; a claim of novelty goes no further than that.
