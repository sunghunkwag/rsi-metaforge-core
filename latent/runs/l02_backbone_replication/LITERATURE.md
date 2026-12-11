# Literature scan for L02 (2026-12-12)

The scan was run on 2026-12-12, before this run's protocol was written, for both tracks of the
day's scheduled run; this file keeps what bears on L02. Window: 2026-11-28 to 2026-12-12 (the
previous run of the line was on 2026-12-11; L01's scan covered the weeks before it), plus older
work that bears directly on the question of this run (how the advantage of recursion over the same
network applied once changes with the training budget). Nothing here is quoted; the summaries are
ours.

## Queries and sources checked (all on 2026-12-12)

Web searches (standard and extended mode), among them: tiny recursive model TRM arXiv December
2026; "Simpler Tiny Recursive Models"; looped transformer depth generalization graph reachability
arXiv 2026; continuous chain of thought ProsQA latent reasoning graph reachability December 2026;
HRM TRM replication critique ablation 2026; looped transformer adaptive halting overthinking
December 2026; recurrent depth versus feedforward same parameters training compute budget scaling
advantage of recurrence 2026; "What Makes Recurrence Generalize Across Lengths"; "When Continuous
Latent Reasoning Fails"; "Rethinking Fixed-Horizon Latent Reasoning"; "Looped Transformers:
Architecture, Training, and Inference"; tiny recursive network replication fails or critique 2026;
ProsQA from scratch small transformer latent reasoning hops generalization 2026; recursive
reasoning model Sudoku-Extreme Maze-Hard December 2026; "arXiv:2612" looped or recurrent-depth or
"latent reasoning".

Sources that worked: the web search; arXiv abstract and HTML pages reached through search results
(several served as stored copies dated 2026-09-17 to 2026-12-11); alphaxiv, ar5iv; NeurIPS
proceedings; mlanthology. Sources that failed: the arXiv listing pages and the OpenAlex index
could not be read from this session, so the window was covered by search engines only, not by a
sweep of the listings by date; the arXiv page of 2612.06444 was blocked and that paper was read
on a mirror (readsearch.ai); 2612.04990 and 2611.28971 could not be read (rate limit). A missed
paper is therefore possible.

## Papers used

Inside the window:

* **Depth is not enough: Compositional generalization in Looped Transformers.** Q. Guilhot,
  H. Blayney, X. Dong, 2026 (8 Dec). <https://arxiv.org/abs/2612.12889>. On scans and arithmetic
  trees, looped transformers fit the training range but extrapolate only when each operand sits at a
  fixed offset; restricting attention to the true operands repairs most of it, and more iterations
  stop helping after a few. It bears on L01's caveat: here the graph mixer hands the model which
  facts are joined, which is exactly the locating that this paper finds to be the bottleneck.
* **Rectifying Latent Dynamics inside Looped Transformers.** J. Liu, M. Guo, J. Wang, L. Wang,
  Y. Wang, 2026 (30 Nov). <https://arxiv.org/abs/2611.37814>. Explains "overthinking" (accuracy that
  peaks and then falls as loops are added) by an oversized first update and later drift, and adds a
  small module that bounds the updates. L01's ProsQA reading (0.998 after one supervision step, 0.633
  after four) is this kind of fall; this run measures whether it changes with the training budget,
  and does not add a fix (one technique per run, after confirmation).
* **StepJEPA.** A. Elshabrawy, M. Utiyama, A. F. Aji, 2026 (30 Nov).
  <https://arxiv.org/abs/2611.40377>. Predicts the next reasoning step in latent space with a halting
  head; reports 94.4% on ProsQA and extrapolation to longer maze paths that vanishes without its
  latent prediction loss. A JEPA-style latent objective, which this line does not retry without the
  plan stating what differs from the earlier audits (instruction 34); not used here.
* **Looped Transformers: Architecture, Training, and Inference.** M. Le et al. (14 authors), 2026
  (v2 30 Nov). <https://arxiv.org/abs/2611.35712>. A review; among its points, that the benefit of
  reusing layers depends on which resource is held fixed, and that gains at greater test depth do not
  by themselves show extrapolation. This run holds training operations fixed and reports CPU, and it
  reads depths beyond the trained ones against a model that cannot loop.
* **When Continuous Latent Reasoning Fails.** K. Alavi, M. Lange, R. Sifa, 2026 (3 Dec), arXiv
  2612.06444 (read on a mirror). Latent steps learn only when each step has its own training signal.
  The backbone's deep supervision gives every supervision step its own loss, which is consistent with
  this finding; not tested here.

Older work that bears on this run's question:

* **How Much Is One Recurrence Worth?** K. Schwethelm, D. Rückert, G. Kaissis, 2026 (22 Apr).
  <https://arxiv.org/abs/2604.21106>. Over 116 language-model runs spanning about 50 times in
  training compute, looping a block r times is worth about r^0.46 times its parameters, with one
  exponent at every budget. The nearest work on recursion against training budget; it measures
  language-model loss, not a reasoning horizon.
* **Loop Before You Leap.** D. Hotta, Y. Kobashi, T. Kojima, Y. Iwasawa, Y. Matsuo, 2026.
  <https://arxiv.org/abs/2611.06206>. The looped model's edge is not significant at matched
  parameters but is clear at matched inference compute. Here parameters and training operations are
  matched; inference compute is not (F cannot spend more), which L01 and this run say.
* **Learning to Extrapolate in Depth with Looped Transformers.** H. Yang, J. Huang, Z. Wang,
  B. Mirzasoleiman, 2026 (10 Oct). <https://arxiv.org/abs/2610.14456>. On graph connectivity a
  looped model trained at one depth works in a window of test depths (too many loops create false
  connections); the compute budget and the initialization shift the best training depth. The closest
  work on how training compute interacts with depth extrapolation; it varies loops, not the budget's
  effect against a non-looped model.
* **What Makes Recurrence Generalize Across Lengths?** Y. Jung, S. Jung, L. N. Koh, Y. Choi, 2026
  (NeurIPS 2026 workshop). <https://arxiv.org/abs/2611.29171>. A recurrent model against a fixed-depth
  one at matched FLOPs: 90.6% against 28.1% on 11 to 19 steps, both failing at 40 to 80. The same
  shape of comparison as L01's, on other tasks.
* **Not All Thinking Is Created Equal.** H. Cheng, Z. Zhang, 2026. <https://arxiv.org/abs/2609.35643>.
  Small models trained from scratch on a depth-controlled ProsQA (3 to 6 hops, tested at 7 to 12);
  latent-recurrent variants generalize deeper than direct, pause-token and chain-of-thought models.
  The closest setup (already the closest in L01); no weight-tied recursion, no budget variation.
* **Less is More: Recursive Reasoning with Tiny Networks (TRM).** A. Jolicoeur-Martineau, 2025.
  <https://arxiv.org/abs/2510.04871>. The backbone's source.
* **Tiny Recursive Models on ARC-AGI-1.** A. Roye-Azar et al., 2025.
  <https://arxiv.org/abs/2512.11847>. Finds most of TRM's accuracy at the first recursion step on
  ARC, with voting, augmentation and puzzle identities doing much of the work; one reason to keep
  reading the backbone after one supervision step as well as after four.
* **Simpler Tiny Recursive Models.** T. Glass, Z. Zhang, P. Swoboda, 2026.
  <https://arxiv.org/abs/2611.23677>. A one-state variant beats TRM on Sudoku-Extreme at equal
  compute; a candidate simplification, not tested here.
* **Rethinking Fixed-Horizon Latent Reasoning.** T. Chen, J. Zhou, W. Yang, K. Yang, 2026.
  <https://arxiv.org/abs/2611.24001>. Correct answers appear at intermediate latent steps and are
  overwritten later; choosing the number of steps adaptively adds up to 7.2 points. Bears on the
  first candidate technique (a learned exit), after this confirmation.

Six of these pages (2612.12889, 2611.37814, 2610.14456 and the three of Track A's file) were also
opened directly by the main session on 2026-12-12 to check the scan's summaries; the others rest on
the scan's reading.

## Closest prior work

For the run's question (does the advantage of recursion over the same network applied once hold on
fresh seeds, and how does it change with the training budget, on a depth-controlled reasoning task
with held-out deeper problems), no work was found. The nearest are Schwethelm et al. (recursion's
worth against training compute, on language-model loss) and Yang et al. (how compute shifts the
best training depth of a looped model on graph connectivity).
