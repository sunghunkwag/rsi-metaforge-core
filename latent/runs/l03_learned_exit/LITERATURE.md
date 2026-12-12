# Literature scan for L03: a learned exit on the backbone (2026-12-12)

The scan was run on 2026-12-12 (evening, Korean time), before this protocol was written, for both tracks of the day's
second scheduled run; this file keeps what bears on Track B. Window: 2026-11-28 to 2026-12-12 (L02's scan, the same
morning, covered the same two weeks; this one looked again for anything listed since), on latent-space reasoning (tiny
recursive networks, looped or recurrent-depth models, continuous chain of thought), with weight on learned halting and
exit; plus the source of the technique itself, read in its method section, and older work on halting that bears on
this run's question. Nothing here is quoted; the summaries are ours.

## Queries and sources checked (all on 2026-12-12)

Web searches (standard and extended mode), among them: Ouro "Scaling Latent Reasoning via Looped Language Models"
2510.25741; "Less is More: Recursive Reasoning with Tiny Networks" halting; tiny recursive model adaptive halting
learned exit December 2026; "Adaptive Depth in Looped Transformers" learned halting gates; "When Does Adaptive Halting
Win" selection rules looped language models; looped transformer overthinking learned exit gate 2612; "Stabilizing
Extrapolation in Looped Transformers via Learned Stochastic Stopping"; "Do Halting Heads Really Save Compute in Looped
Language Models"; TRM halting head ACT overthinking 2612; continuous chain of thought latent reasoning December 2026;
"LiTe" linear probe stop latent reasoning; recurrent-depth adaptive computation exit criterion December 2026; ProsQA
graph reachability latent reasoning depth generalization 2026; PonderNet halting extrapolation; "Now, Not Next"
current-correctness supervision adaptive computation; looped language model exit gate entropy regularization uniform
prior December 2026; Coconut ProsQA adaptive number of latent steps 2612; "Loop, Think, & Generalize" recurrent-depth
transformers; "Tiny Recursive Message Passing"; "Thinking Deeper, Not Longer" adaptive looped latent reasoning video;
"Recurloop Transformer"; and a dozen more variants of these (40 queries in all).

Sources that worked: the web search; arXiv abstract and HTML pages (Ouro's HTML versions 2 and 5; TRM's HTML version
1; several others, some served as stored copies); alphaXiv; mirrors (arcxiv.org, arxivsignals.io) for pages the fetch
service rate-limited. Sources that failed: the arXiv abstract pages of 2510.25741 and 2510.04871 timed out (their HTML
versions were read instead); the fetch service's rate limit stopped 2612.12575, 2612.09641 and 2612.03907 (read on
mirrors, 2612.09641 from its abstract only) and, for the main session, 2612.14712 (read by the scan only); arXiv's
recent listing was only partly readable, so the window was covered by search engines, not by a sweep of the listings
by date. Seven papers seen only in search snippets were left out. A missed paper is therefore possible.

## The source of the technique, read before it was built

**Scaling Latent Reasoning via Looped Language Models (Ouro).** R.-J. Zhu, Z. Wang, K. Hua et al. (33 authors),
2025 (v1 29 Oct). <https://arxiv.org/abs/2510.25741>. What its method section describes, in our words:

* *Gate*: after each loop step `t`, a linear map of the hidden state followed by a sigmoid gives an instantaneous exit
  probability `lambda_t` (per token in their language model).
* *Exit distribution*: `p(t) = lambda_t * S_{t-1}` with the survival `S_t = prod_{j<=t} (1 - lambda_j)`, `S_0 = 1`; the
  last step `T_max` takes all remaining mass, so its own `lambda` is never used.
* *Stage I*: the expected task loss under that distribution minus `beta` times its entropy, trained with the language
  model; written equivalently as a negative ELBO with a KL term towards a uniform prior over steps. `beta` is 0.1 in
  the first stage and 0.05 after; its stated purpose is to stop the mass from collapsing onto the last step. Ouro
  compares geometric priors with the uniform one and keeps the uniform one.
* *Stage II* ("focused adaptive gate training"): the language model frozen, only the gate trained, by binary
  cross-entropy between the predicted probability of continuing at step `t` and a soft label
  `sigmoid(50 (I_t - 0.005))`, where `I_t` is the detached drop of the loss from step `t-1` to step `t` (floored at 0),
  over `t = 2 .. T_max`, divided by `T_max`. Ouro reports the Stage II gate a few points better than the Stage I gate
  at most operating points on one benchmark.
* *Inference*: exit at the first step whose cumulative exit probability reaches a threshold `q`; the paper gives no
  value of `q` and treats it as a deployment setting (accuracy is plotted against mean exit step).
* *Loop steps*: 4 in the released models (8 caused training instability).

What this run builds from it, and what differs, is in `PROTOCOL.md` and `latent/exit.py`: a loop step is one of the
backbone's supervision steps; the gate reads the answer state averaged over the problem's tokens; both gate
objectives are Ouro's, with Ouro's constants, run together after each batch; the backbone's own training is not
changed (under deep supervision the expected-loss objective cannot reach the core); `q = 0.5`, chosen before the run.
No code of Ouro was read or copied (the paper's method section cites none).

**Less is More: Recursive Reasoning with Tiny Networks (TRM).** A. Jolicoeur-Martineau, 2025.
<https://arxiv.org/abs/2510.04871>. The backbone's source. Its own halting head is trained by binary cross-entropy
against whether the current answer is correct, and it drops the "continue" target of HRM's Q-learning; in training, a
problem leaves deep supervision when the head says halt. Not the technique of this run (Ouro's is), but the obvious
alternative if this one fails for want of a per-problem signal.

## Papers used

Inside the window:

* **Direct Mixture Optimization: Your Looped Language Model is Secretly a Finite Mixture Model.** Wei, Huang, Sheng et
  al., 2026 (9 Dec). <https://arxiv.org/abs/2612.14712> (read by the scan; the main session's fetch was rate-limited).
  Replaces Ouro's expected loss plus entropy by the exact likelihood of a mixture over depths, and reports that with the
  entropy term the exit distributions barely differ between inputs. The main risk for this run's gate, said before the
  run: a gate that does not depend on the problem cannot allocate compute.
* **LiTe: A Linear Probe Is Enough to Stop Latent Reasoning.** Ju, Lee, 2026 (8 Dec). <https://arxiv.org/abs/2612.12575>
  (read on a mirror). A logistic probe on a frozen latent-reasoning model's states, trained on stopping labels from the
  reference solution's length, saves about a third of the steps at almost no cost in accuracy. A different exit (labels
  from the solution, not from the loss).
* **Now, Not Next: Current-Correctness Supervision for Adaptive Computation.** Mu, Guan, Lin, 2026 (6 Dec; abstract
  only). <https://arxiv.org/abs/2612.09641>. Labels that say whether the current answer is right tend to beat labels of
  predicted future gain at matched latency: TRM's label rather than Ouro's Stage II label.
* **Thinking Deeper, Not Longer: Adaptive Looped Latent Reasoning for Video.** An, Luo, Grauman, 2026 (late November by
  its number). <https://arxiv.org/abs/2611.40542>. A stopping head trained by reinforcement learning on confidence and
  on how much the answer changed beats fixed and random depth at the same mean depth: the same kind of comparison as
  this run's (matched mean steps).

Older work that bears on this run's question:

* **Stabilizing Extrapolation in Looped Transformers via Learned Stochastic Stopping.** H.-Y. Kuo, E. M. Chayti,
  P. Reizinger, W. Brendel, M. Jaggi, 2026 (29 Jun; v2 14 Oct). <https://arxiv.org/abs/2606.29983> (also opened by the
  main session). Randomizes the number of loops in training and learns a stochastic stopping rule by reinforcement
  learning; trained on short inputs and tested on longer ones, learned stopping generally improves the trade-off between
  accuracy and stability, with compute matched only roughly. **The closest prior work found**: a learned stop tested on
  problems harder than any trained. It is not a TRM-style network with deep supervision, the stop is learned by
  reinforcement rather than Ouro's objectives, and compute is not matched to a fixed-step baseline as here.
* **Tiny Recursive Message Passing.** Salvatori, Forasassi, Toumi et al., 2026 (13 Oct). <https://arxiv.org/abs/2610.18649>.
  A TRM-style model with a halting head tested on graph puzzles larger than trained; choosing answers by the halting
  head did no better than a fixed pass. The only TRM-family halting result on larger instances found; it suggests small
  gains at most.
* **Adaptive Depth in Looped Transformers: Diagnosing Learned Halting Gates and Trajectory Readouts.** Popescu, Sáez de
  Ocáriz Borde, Liò, 2026 (8 Jul). <https://arxiv.org/abs/2607.20519>. Learned PonderNet-style gates needed more mean
  depth than a fixed-depth model stopped by a confidence readout, and a large regularizer drives the gate to an almost
  fixed depth. This run reports a training-free stopping rule (stop when the answer stops changing) beside the gate.
* **Do Halting Heads Really Save Compute in Looped Language Models?** Wu, Heo, Tan, 2026 (26 Oct).
  <https://arxiv.org/abs/2610.32246>. Heads trained with Ouro-style losses still run almost the whole depth and do no
  better than fixed depth at the same realized steps. This run matches the fixed-step backbone to the realized mean
  steps and measures CPU.
* **When Does Adaptive Halting Win? Selection Rules Matter in Looped Language Models.** Pagadala, 2026 (about 2 Nov).
  <https://arxiv.org/abs/2611.02333>. The ranking of halting methods reverses with the rule that picks each method's
  threshold; this run fixes `q` and the matching rule before the run.
* **Loop, Think, & Generalize: Implicit Reasoning in Recurrent-Depth Transformers.** Kohli, Parthasarathy, Sun, Yao,
  2026 (9 Apr). <https://arxiv.org/abs/2604.07822>. Multi-hop composition beyond the trained depth, with overthinking and
  a stopping rule from the change between steps; the source of this run's training-free rule (a simpler variant).
* **Rethinking Fixed-Horizon Latent Reasoning.** T. Chen, J. Zhou, W. Yang, K. Yang, 2026.
  <https://arxiv.org/abs/2611.24001> (found by L02's scan). Correct answers appear at intermediate steps and are
  overwritten later; choosing the number of steps adaptively helps at matched mean steps.
* **PonderNet: Learning to Ponder.** A. Banino, J. Balaguer, C. Blundell, 2021. <https://arxiv.org/abs/2107.05407>. The
  exit distribution with a prior over steps; on parity it extrapolates to longer inputs where ACT does not. Ouro's
  Stage I is this distribution with a uniform prior.
* **End-to-end Algorithm Synthesis with Recurrent Networks: Logical Extrapolation Without Overthinking.** A. Bansal,
  A. Schwarzschild, E. Borgnia et al., NeurIPS 2022. <https://arxiv.org/abs/2202.05826>. Recurrent networks run longer
  on harder problems overthink; cured there by recall and a progressive loss, not by halting.

## Closest prior work

**Kuo et al. (2026)**: a learned stop for a looped transformer, tested on inputs harder than any trained. What this run
adds, as far as the search could check: Ouro's two gate objectives on a TRM-style recursive network with deep
supervision, on a reasoning task whose depth is set exactly and whose shallow cues are tied, read by the horizon on
problems three to six times deeper than any trained, against the same network (bit-identical weights) run for a fixed
number of steps at least equal to the exit's realized mean, with a training-free stopping rule reported beside it.
