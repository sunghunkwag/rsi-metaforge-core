# Literature for L05 (scan of 2026-12-13)

The scan was run on 2026-12-13 for this run (both tracks); every summary is in this project's words. Sources and
queries are listed in `rsi6/results/countermodels_20261213/LITERATURE.md` (the same scan): arXiv listings of cs.LG,
cs.AI, cs.LO and cs.NE for the listing days 1 to 11 December 2026 (new submissions read by title, abstracts of the
papers kept), Hugging Face daily papers to 2026-12-11, and web searches on learned halting, among them "looped language
model adaptive exit learned halting 2026 arXiv", "TRM halting binary cross-entropy Q-learning HRM", "CALM confident
adaptive language modeling early exit classifier frozen model", "Learning to Stop While Learning to Predict", "PALBERT
Q-exit PonderNet", "exit gate trained with frozen backbone binary cross-entropy label whether next iteration reduces
loss", "Do Halting Heads Really Save Compute in Looped Language Models", "LiTe A Linear Probe Is Enough to Stop Latent
Reasoning". The arXiv API could not be used; nothing announced after the listing of 2026-12-11 could be seen.

## What the technique's source specifies

**Zhu, Wang, Hua et al., "Scaling Latent Reasoning via Looped Language Models" (Ouro)**, arXiv 2510.25741, read again in
its method section. The gate is a linear map and a sigmoid of the hidden state after each loop step; Stage I trains the
expected loss under the exit distribution minus an entropy bonus (beta 0.1, then 0.05); Stage II freezes the language
model and trains the gate by binary cross-entropy between its probability of continuing and the label
`sigmoid(k (I_t - gamma))`, `I_t` the detached improvement of the loss made by step t, with **k = 50 and gamma = 0.005**,
summed from the second step. The paper gives no reason for a soft label rather than a hard one, and no default q for
Q-exit (it sweeps q). With its numbers, a step that improves nothing is labelled 0.438 to continue, so the gate's best
exit probability for it is 0.562: the cap this fix moves. L04's label looks one step ahead (the next step's improvement)
and so also trains the first decision; this run keeps that and changes only k.

## Recent papers that bear on this run (window 2026-11-29 to 2026-12-11)

* **Yan Mu, Weixin Guan, Fuchun Lin, "Now, Not Next: Current-Correctness Supervision for Adaptive Computation"** (2026),
  https://arxiv.org/abs/2612.09641. Compares stopping heads trained on whether the current answer is already right with
  heads trained on whether more computation will still help; at matched latency the first kind generally wins, which
  they attribute to noise in the future-gain signal. Only the abstract could be read. It suggests a different label
  family from the one this fix keeps (a future-gain label), and is noted for a later fix if this one fails.
* **Jinho Ju, Minhyeok Lee, "LiTe: A Linear Probe Is Enough to Stop Latent Reasoning"** (2026),
  https://arxiv.org/abs/2612.12575. A logistic probe on the latent thoughts of a frozen model decides when to stop, with
  a threshold tuned on validation data; it shortens latent reasoning by about 30% at little cost in accuracy. Close in form
  to this gate (linear, on the state, the network frozen).
* **Haowen Chen et al., "EvoReasoner"** (2026), https://arxiv.org/abs/2612.04990. On TRM, a split of recurrent states into
  a mostly-solved and a mostly-failing region decides which instances stop. A state-based stop decision on the same kind
  of backbone.
* **Ru Wang et al., "When Do Two Hops Suffice? Learning Reusable Composition in Looped Transformers"** (2026),
  https://arxiv.org/abs/2612.15632. Looped models trained on short compositions drift on deeper ones because states that
  are already decoded keep changing; a consistency loss fixes it. Relevant to why this backbone's answer degrades when it
  keeps iterating on ProsQA's split; halting is left open there.
* **Ke Wang et al., "Learning to Redirect and Stop" (SeDER)** (2026), https://arxiv.org/abs/2612.00480. Small heads on a
  frozen reasoning model, one of which stops reasoning once a sufficient answer has appeared.

## Closest prior work to this fix

* **Ouro's Stage II itself** (above): the same setting (frozen network, gate on the state, cross-entropy against a label
  of loss improvement with a margin); the fix changes only its sharpness.
* **Chen, Dai, Li, Gao, Song, "Learning to Stop While Learning to Predict"**, ICML 2020, https://arxiv.org/abs/2006.05082.
  With the predictor frozen, per-step stop probabilities are trained towards an oracle distribution over steps; a
  variant trains on a single hard target (the step of lowest loss).
* **Schuster et al., "Confident Adaptive Language Modeling" (CALM)**, NeurIPS 2022, https://arxiv.org/abs/2207.07061. A
  linear exit classifier on the hidden state, trained in a second stage with the model frozen, against hard labels of
  whether the current prediction already equals the final one; its threshold is calibrated.
* **Wu, Heo, Tan, "Do Halting Heads Really Save Compute in Looped Language Models?"** (2026, arXiv 2610.32246, found by
  search): heads trained on all iterations can predict stops yet, under a cumulative stopping rule, tokens still run
  almost every iteration. The same symptom as L04's (few exits at the first step under Q-exit).
* **Popescu, Sáez de Ocáriz Borde, Liò** (2026, arXiv 2607.20519): post-hoc confidence readouts often match learned gates.
* Learned halting without labels: ACT (Graves 2016, https://arxiv.org/abs/1603.08983), PonderNet (Banino et al. 2021,
  https://arxiv.org/abs/2107.05407), PALBERT (2022, https://arxiv.org/abs/2204.03276; Q-exit with q = 0.5 worked best
  there); TRM's halting head (https://arxiv.org/abs/2510.04871) is trained jointly on whether the current answer is right.

**Verdict.** The fix is a change of one constant of a published objective. No paper found reports this value or this
setting (a TRM-style network with deep supervision, its gate trained afterwards on problems of varied depth and size,
read by a no-CoT horizon past the trained depths); the gap to Ouro, CALM and Chen et al. is small.
