# Literature for L01 (scan of 2026-12-11)

## How the scan was made

All checks on 2026-12-11, by web search (standard mode) and by reading arXiv abstract pages and
project pages. The arXiv API (export.arxiv.org) and arxiv.org/search could not be fetched from
this environment, and Semantic Scholar's API returned an error; the recent weeks (from
2026-11-01, with attention to 2026-11-27 on) were covered instead through the OpenAlex API (which
indexes arXiv by date) and arxiv.org listing pages, of which only the first 50 entries of a day
were visible. OpenReview pages were not reachable; their arXiv versions were read instead.

Queries and sources (Track B; each 2026-12-11):

| query or source | relevant |
| --- | --- |
| ARC Prize blog, HRM analysis (outer refinement loop against hierarchy) | yes |
| tiny recursive model TRM analysis / follow-up, 2026 | yes |
| "Tiny Recursive" with ProsQA, graph reasoning or multi-hop | no TRM-on-ProsQA work found |
| Reasoning with Latent Thoughts (looped transformers), Saunshi 2025 | yes |
| ProsQA latent reasoning, small models, graph depth, 2026 | yes |
| looped transformer, graph reachability, depth generalization, implicit multi-hop | yes |
| Reasoning by Superposition (continuous thought) | yes |
| looped transformer on ProsQA / ProntoQA against chain of thought at the same size | yes |
| Transformers Struggle to Learn to Search | yes |
| recursive reasoning tiny network, December 2026 | yes |
| implicit reasoning depth without chain of thought, graph search horizon | yes |
| Coconut ProsQA reproduction trained from scratch | yes |
| looped transformers / continuous chain of thought / tiny recursive, arXiv 2612 listings | partly |
| OpenAlex: "latent reasoning" from 2026-11-15 (31 hits), "looped transformer" from 2026-11-01 (83), "tiny recursive" from 2026-10-01 (14), "ProsQA" from 2026-06-01 (8) | yes |
| arxiv.org/list/cs.LG/recent (copy of 2026-12-09, first 50 entries) | one item |
| the anchors: TRM, HRM, COCONUT, Ouro, LoopFormer, Huginn, Soft Thinking, LaDiR (each arXiv id checked against its paper) | all match |

## Papers used, and how they bear on this run

* **Less is More: Recursive Reasoning with Tiny Networks (TRM).** A. Jolicoeur-Martineau, 2025.
  https://arxiv.org/abs/2510.04871 — The backbone: one 2-layer network updates a latent state
  several times and then the answer, repeated, with gradients only through the last repetition and
  deep supervision across steps. Its only non-recurrent baseline is a larger direct-prediction
  model copied from HRM, not a same-size one; L01 adds the same-size control.
* **Hierarchical Reasoning Model (HRM).** G. Wang et al., 2025. https://arxiv.org/abs/2506.21734 —
  Two coupled recurrent modules at two timescales; candidate 6, to be tested rather than assumed.
* **The Hidden Drivers of HRM's Performance on ARC-AGI.** ARC Prize team, 2025-08-15.
  https://arcprize.org/blog/hrm-analysis — A same-size plain transformer came close to HRM, and the
  outer refinement loop, not the hierarchy, carried most of the gain; this is why the backbone is
  TRM's single network and why deep supervision is kept.
* **Training Large Language Models to Reason in a Continuous Latent Space (COCONUT).** S. Hao et
  al., 2024. https://arxiv.org/abs/2412.06769 — The source of ProsQA (graphs of "is a" facts, two
  candidates, depths up to 6) and of candidate 4. Its pretrained GPT-2 already reaches about 77%
  without any reasoning tokens, which with the shortcut measurements of this run (86.6% for one
  shallow cue) is why the generator ties the cues.
* **Not All Thinking is Created Equal: Latent Reasoning Discovers a Recurrent Search Algorithm for
  Depth Generalization.** H. Cheng, Z. Zhang, 2026. https://arxiv.org/abs/2609.35643 — The closest
  prior work: a depth-controlled ProsQA with graph size held fixed, small models trained from
  scratch with and without explicit and latent reasoning steps, latent variants extrapolating
  best. It has no TRM-style recursion and no horizon metric; L01 takes its fixed-size idea.
* **Tiny Recursive Message Passing.** T. Salvatori et al., 2026. https://arxiv.org/abs/2610.18649 —
  TRM's training recipe on message-passing networks, small enough to train on a CPU, transferring
  to larger mazes. Close to L01's graph-mixing core; it does not use ProsQA or compare against a
  same-size non-recurrent model and an explicit-token model.
* **Thinking Deeper, Not Longer: depth-recurrent transformers for compositional generalization.**
  H.-H. Chen, 2026. https://arxiv.org/abs/2603.21676 — A shared block applied repeatedly solves
  graph reachability beyond its training depth once the number of steps matches the depth; a
  pattern L01's per-budget reading of B can show or not.
* **Loop, Think, & Generalize: Implicit Reasoning in Recurrent-Depth Transformers.** H. Kohli et
  al., 2026. https://arxiv.org/abs/2604.07822 — Trained to 5 hops, generalizes to 10 with more
  iterations, and degrades with too many ("overthinking"); a failure mode to look for at fixed
  inference applications.
* **A Formal Comparison Between Chain-of-Thought and Latent Thought.** K. Xu, I. Sato, 2025.
  https://arxiv.org/abs/2509.25239 — On graph connectivity a looped model with few loops beat
  chain of thought with many steps; L01's comparison of B and E at matched applications measures
  the same contrast on ProsQA's format.
* **Reasoning by Superposition.** H. Zhu et al., 2025. https://arxiv.org/abs/2505.12514 — Continuous
  thoughts can hold a whole search frontier at once (a parallel breadth-first search); the reason
  to expect B to need fewer applications than E, which emits one fact per step.
* **Reasoning with Latent Thoughts: On the Power of Looped Transformers.** N. Saunshi et al., 2025.
  https://arxiv.org/abs/2502.17416 — A small block looped many times comes close to a deep model;
  comparisons matched in parameters and matched in compute answer different questions, so L01
  reports both training operations and inference applications.
* **Transformers Struggle to Learn to Search.** A. Saparov et al., 2024.
  https://arxiv.org/abs/2412.04703 — Learning graph search is hard for transformers; consistent with
  the attention pilots of L01 learning nothing within the budget.
* **The Depth Ceiling.** Y. Xu et al., 2026. https://arxiv.org/abs/2604.06427 and **Language models
  can learn implicit multi-hop reasoning, but only if they have lots of training data.** Y. Yao et
  al., 2025. https://arxiv.org/abs/2505.17923 — Without reasoning tokens, the depth a fixed-depth
  model reaches is small and the data it needs grows quickly with depth: the expectation for arm F.
* **When Continuous Latent Reasoning Fails.** K. Alavi et al., 2026.
  https://arxiv.org/abs/2612.06444 (in the recent window) — Without a loss on each latent, latent
  steps can collapse; L01 supervises the full solution at every supervision step.
* **Simpler Tiny Recursive Models.** T. Glass et al., 2026. https://arxiv.org/abs/2611.23677 (in
  the recent window) — Replaces TRM's two latents with one state and improves on Sudoku and ARC; a
  possible later fix if the backbone's two states are diagnosed as a cause of failure.
* **Tiny Recursive Models on ARC-AGI-1.** A. Roye-Azar et al., 2025.
  https://arxiv.org/abs/2512.11847 — Most of TRM's accuracy appears at the first recursion step
  there; L01 reads B after every supervision step to see where its accuracy comes from.
* **On the estimation and validity of AI time horizons.** D. T. Nguyen, W. Fithian, 2026.
  https://arxiv.org/abs/2610.12466 — Horizon-style metrics overstate precision when runs are not
  independent; L01 reads its horizon per seed and tests items within a seed.

The candidate techniques' sources (Ouro 2510.25741, LoopFormer 2602.11451, Huginn 2502.05171, Soft
Thinking 2505.15778, LaDiR 2510.04573) were each checked to exist and to describe what
`ARCHITECTURE.md` lists; they are read in full when a run implements them.

## Closest prior work

arXiv 2609.35643 (depth-controlled ProsQA, latent against explicit reasoning, from scratch) and
arXiv 2610.18649 (TRM-style recursion on message passing). No paper found measures a TRM-style
backbone against a same-size non-recurrent model and a same-size explicit-token model on ProsQA's
format with a cue-tied, size-fixed depth generator.
