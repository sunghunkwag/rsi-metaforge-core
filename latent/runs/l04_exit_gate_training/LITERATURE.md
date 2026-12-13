# Literature scan for L04: the learned exit's gate trained on problems that need different numbers of steps (2026-12-13)

The scan was run on 2026-12-12, about 22:57 to 23:25 UTC (2026-12-13 morning, Korean time), before this protocol was
written, for both tracks of the day's first scheduled run; this file keeps what bears on Track B. Window: 2026-11-29 to
2026-12-13, with weight on anything listed since the previous run's scan (2026-12-12), on latent-space reasoning (tiny
recursive networks, looped or recurrent-depth models, continuous chain of thought); plus older work on this run's
question: how a halting or exit head is trained when the training problems never need extra steps, and whether learned
halting extrapolates to inputs harder than trained. Nothing here is quoted; the summaries are ours.

## Queries and sources checked (2026-12-12/13)

Web searches (extended mode): "arXiv December 2026" with tiny recursive and looped models; halting that extrapolates to
harder inputs; "arxiv 2612" continuous chain of thought. Standard mode: the titles of 2612.16395 and of "Simpler Tiny
Recursive Models"; adaptive recurrent networks on harder-than-trained mazes; termination in neural algorithmic
reasoning; fixed-point reasoners. Sources that worked: the web search; arXiv abstract, PDF and HTML pages (some served
as stored copies). Source that failed: the arXiv listing page of cs.LO (the fetch was not permitted in time), so the
window was covered by search engines, not by a sweep of the listings by date. A missed paper is therefore possible.

## Inside the window

Nothing on learned halting was found listed on or after 2026-12-12. Within the two weeks:

* **Thinking is Talking: Looped Transformers Natively Support Latent Communication.** J. Chen, 2026 (10 Dec).
  <https://arxiv.org/abs/2612.16395>. Frozen looped models exchange their recurrent states and match exchanging text;
  no halting. Context only (multi-agent latent communication is on hold in this line).
* **When Continuous Latent Reasoning Fails: A Controlled Study of Representation Collapse.** Alavi, Lange, Sifa, 2026
  (3 Dec). <https://arxiv.org/abs/2612.06444>. Identifies ways continuous latents collapse and finds that they work when
  each latent gets a training signal of its own; consistent with keeping per-step (deep) supervision in the backbone.
* **Characterizing Latent Reasoning Dynamics in LLMs.** Humane et al., 2026 (1 Dec). <https://arxiv.org/abs/2612.02425>.
  Describes reasoning trajectories as descent on an error landscape; no stopping rule. Context only.
* **Looped Transformers: Architecture, Training, and Inference.** Le et al., 2026 (v2, 30 Nov).
  <https://arxiv.org/abs/2611.35712>. A survey with an appendix on stopping rules (learned exits, stopping when outputs
  stop changing as in Huginn, Ouro's Q-exit); its section on how adaptive depth generalizes was not read.

## On this run's question

* **Adaptive recurrent vision performs zero-shot computation scaling to unseen difficulty levels.** V. Veerabadran et
  al., NeurIPS 2023. <https://arxiv.org/abs/2311.06964>. Convolutional recurrent networks with a learned, ACT-style halt
  take more iterations on mazes and path-tracing problems harder than any trained, and solve them. **The closest prior
  work** found: a learned halt that extrapolates in difficulty on a reachability-like task. Read at the level of its
  abstract; whether its training set varied in difficulty, and its exact halting objective, were not checked, so this
  run does not lean on its details.
* **Scaling Latent Reasoning via Looped Language Models (Ouro).** R.-J. Zhu et al., 2025.
  <https://arxiv.org/abs/2510.25741>. The technique's source (read for L03; its method is summarized in L03's
  `LITERATURE.md`). What bears on this fix: its Stage II trains the gate alone with the network frozen, on soft labels of
  the loss's improvement at each step; this fix trains the gate in that setting, and labels the decision to continue by
  the next step's improvement rather than the step just taken.
* **Adaptive Depth in Looped Transformers: Diagnosing Learned Halting Gates and Trajectory Readouts.** Popescu, Sáez de
  Ocáriz Borde, Liò, 2026 (8 Jul). <https://arxiv.org/abs/2607.20519>. Separates the two roles a learned exit plays in
  training (when to stop, and how the losses of the depths are weighted) with fixed-prior training, and finds that
  readouts of confidence or convergence after the fact compete with learned gates; inputs harder than trained stay
  uncertain for more loops. Why this run reports the training-free rule and an oracle beside the gate.
* **Simpler Tiny Recursive Models.** Glass, Zhang, Swoboda, 2026 (Nov). <https://arxiv.org/abs/2611.23677>. Keeps TRM's
  halting head, trained by binary cross-entropy on whether the current answer is exactly right, and stops training a
  sample once it halts. With every training problem answered in one step, such a target is constant; and on a two-way
  question an unsolved problem is answered right half the time by chance, so this run does not use the correctness
  target and keeps a loss-based label.
* **Speed is Confidence.** Dillon, 2026 (Jan). <https://arxiv.org/abs/2601.19085>. In ensembles of TRMs the first member
  to halt signals confidence; halting time tracks how much a solver backtracks on hard Sudoku, where difficulty varies
  within training. No input harder than trained.
* **Fixed-Point Reasoners.** Movahedi et al., 2026 (17 Jun). <https://arxiv.org/abs/2606.18206>. Exits when the output
  reaches a fixed point; the abstract reports more compute on harder tasks, with no test deeper than trained. Read at
  the level of its abstract.
* Older work recalled, not re-read in this scan: PonderNet (Banino et al., 2021, <https://arxiv.org/abs/2107.05407>), a
  halting distribution with a geometric prior that extrapolates on parity; ACT (Graves, 2016,
  <https://arxiv.org/abs/1603.08983>); neural execution of graph algorithms (Veličković et al., 2020,
  <https://arxiv.org/abs/1910.10593>), which supervises a termination bit with the algorithm's true number of steps,
  breadth-first reachability among them; the deep-thinking networks (Schwarzschild et al., 2021,
  <https://arxiv.org/abs/2106.04537>; Bansal et al., 2022, <https://arxiv.org/abs/2202.05826>), which have no learned
  halt and make extra iterations harmless instead.

## Closest prior work, and what differs

Veerabadran et al. (2023) is the closest: a learned halt that takes more steps on harder reachability-like inputs than
any trained. This run differs in the model (a TRM-style recursive network with deep supervision, not a convolutional
recurrent network), in the exit (Ouro's exit distribution and Q-exit, with the gate trained after the network on
problems that need one or two supervision steps), in the label (the next step's improvement of the loss), and in the
reading (a no-CoT horizon to six times the trained depth, against the same network run for a fixed number of steps at
matched inference compute and training CPU). Ouro (2025) is the source; the training of the gate on problems chosen so
that its labels vary, and the label of the next step, are this run's.
