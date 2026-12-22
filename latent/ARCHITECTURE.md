# Track B: latent-space reasoning around one backbone

The Owner's instruction 34 (`rsi6/OWNER_DIRECTIVE.md`, 2026-12-11) rebuilt this line around one
backbone: a TRM-style tiny recursive network. Each run adds exactly one technique and compares
backbone plus technique with the backbone alone at equal training and inference compute and the
same seeds. A technique joins the backbone only if it passes its gate and then replicates on
fresh seeds; otherwise it stays in the code behind an off flag, with the reason recorded here.

This folder is outside the `rsi6` package because it uses PyTorch (`AGENTS.md`, section 8).

Anthropic has not disclosed Model 7's architecture; nothing here describes it.

## The backbone (in use since L01)

`model/core.py`, written for this repository from a reading of the official TRM code
(github.com/SamsungSAILMontreal/TinyRecursiveModels at commit `c011037`, MIT; the files and
functions read are listed in each run's `UPSTREAM.json`). No upstream code is copied.

* **One core network**: two post-norm blocks, each a token mixer and a SwiGLU MLP, each added to
  the stream and followed by an RMS norm without weights; width 64, MLP inner width 128. It is
  applied to `state + injection`.
* **Two states per token**: an answer state `y` and a latent state `z`, starting from fixed random
  vectors. A *cycle* updates `z <- core(z, y + x)` `n = 3` times, then `y <- core(y, z)` once. A
  *supervision step* runs `T = 2` cycles, the first without gradients. Deep supervision runs
  `N_sup = 4` supervision steps per batch, each with its own loss and optimizer step, the states
  carried over detached. Inference runs the same `N_sup` steps (32 applications of the core); the
  answer can be read after any supervision step.
* **Target**: the full solution, as TRM's target is a whole grid: for every token, whether it is
  reached from the person; the answer is read at the two candidate tokens.

### What of TRM is in and what is out

| TRM part | here | why |
| --- | --- | --- |
| one 2-layer core, post-norm, SwiGLU, RMS norm without weights | in | the backbone itself |
| latent `z` and answer `y`, `n` latent updates then one answer update per cycle | in | the backbone itself |
| `T - 1` cycles without gradients, gradients through the last cycle | in | the backbone itself |
| deep supervision (states carried, detached, a loss per step) | in | the backbone itself |
| fixed random initial states | in | as `H_init` / `L_init` |
| embeddings scaled by sqrt(width), initialized with std 1/sqrt(width) | in | |
| halting head (Q-learning ACT) | out | the first candidate technique (see Ouro below); L01 measures recursion alone |
| EMA of the weights | out | not one of the candidate techniques; a later fix may use it if a diagnosis points there |
| puzzle embeddings | out | no puzzle identities here |
| rotary / learned positions | out | the facts are a set; the model sees no order |
| stablemax cross-entropy over a vocabulary | out | two candidates; softmax and binary cross-entropy |
| bfloat16 | out | CPU, float32 |

### The token mixer

TRM uses self-attention, or on Sudoku an attention-free MLP that mixes tokens by position, which
beat attention there. Here the input is a set of facts with no fixed positions: which token must
read which is given by the symbols the facts share, so a mixer with weights fixed per position
cannot route by them. The core therefore mixes along the problem's own fact graph: every token
adds one learned linear map of the sum of its predecessors' states (facts whose object is its
subject) and another of its successors' (`GraphMix`). It is attention-free, as TRM's MLP variant;
the weights are the same for every problem.

In development (L01's `PROTOCOL.md`, "Development record") a core with self-attention learned nothing
within the budget (chance at every depth, with answer-only and with full-solution targets), while
the graph core learned the task. The attention option was removed on 2026-12-22 by the Owner's instruction
(`docs/removals/20261222_attention.md`; the last commit of `main` that holds it is `8d78e3d`). The graph mixer hands the model which facts are joined; what it must
still learn is what to pass along them, and how to keep doing so for more steps than it was
trained on.

## The arms every run carries (L01)

* **B**, the backbone.
* **F**, a non-recurrent model of the same size: the same core and readout applied once.
* **E**, a model of the same size that reasons in explicit tokens: at each step the core reads the
  facts with the ones emitted so far flagged, and either emits one more fact whose subject is
  already reached or stops and answers (an explicit breadth-first trace; one application a step).
* **Zinit / cues**, controls with nothing learned: the backbone untrained, and shallow cues
  (`data/cues.py`).

## Candidate techniques, in the order the runs take them

Cheapest and best supported at small scale first. Each run justifies its choice again; a source
that cannot be reached or does not describe what is listed is said so, and only what could be
verified is built.

1. **Learned adaptive exit** (Ouro, arXiv 2510.25741: an exit distribution over loop steps,
   trained with an entropy regularizer). TRM already has a halting head; this is the closest and
   cheapest addition, and it bears directly on inference compute, which the comparisons match.
2. **Loops conditioned on step and step size, trained with shortcut consistency** (LoopFormer,
   arXiv 2602.11451): one model that works across compute budgets; relevant because the horizon
   is read against inference compute.
3. **Prelude, recurrent core, coda with a variable number of iterations** (Huginn, arXiv
   2502.05171): a small change of the backbone's input and output stages.
4. **Continuous thoughts** (COCONUT, arXiv 2412.06769): the last hidden state fed back as the next
   input, with a curriculum from language steps; ProsQA is one of its tasks. Needs a token
   decoder (arm E's machinery).
5. **Soft Thinking** (arXiv 2505.15778): probability-weighted mixtures of token embeddings in
   place of sampled tokens; also needs a token-producing model.
6. **Two coupled recurrent modules at two timescales** (HRM, arXiv 2506.21734): tested, not
   assumed (the ARC Prize analysis found the hierarchy added little).
7. **Latent diffusion over VAE-encoded thought blocks** (LaDiR, arXiv 2510.04573): the most
   expensive; last.

## On hold

Not implemented unless the Owner asks again, because they presuppose pretrained language models:

* LatentMAS (arXiv 2511.20639);
* Cache-to-Cache (arXiv 2510.03215);
* Latent Space Communication via K-V Cache Alignment (arXiv 2601.06123);
* Latent Recurrent Thoughts (arXiv 2609.01117).

## Hybrids

The JEPA + liquid (CfC) combination is not retried unless a run's `PROTOCOL.md` states concretely
what differs from the earlier audits in `sakana-experiments` (`02_theta/jepa_liquid_theta200m_audit`
and `02_theta/theta_full_latent_384_audit`, where it lost to a plain dense update) and why that
difference should change the outcome. Any hybrid is one more candidate under the rule above,
built from an analysis of official code.

## Status

| technique | status | run |
| --- | --- | --- |
| backbone (TRM-style recursion, deep supervision) | L01 gate passed (seeds 0 to 2); **replicated by L02** (seeds 3 to 5, a fresh panel; also at half and double the training budget) | `runs/l01_trm_backbone/`, `runs/l02_backbone_replication/` |
| 1. learned adaptive exit (Ouro: exit distribution over supervision steps, Stage I and Stage II gate objectives, Q-exit at q = 0.5) | **L03: not passed (seeds 6 to 8)**: trained on the backbone's own batches the exit barely depends on the problem (`lambda` about 0.5 everywhere) and stops by the second step. **L04 (fix 1): not passed (seed 8 passes, 6 and 7 fail)**: with its gate trained after the backbone, frozen, on problems of depths 3 to 12 and graphs of 30 to 66 nodes, labelled by the next step's improvement (`exit_deep.py`), the exit depends strongly on depth (Spearman 0.79 to 0.91) and beats the CPU-matched backbone on seed 8 (horizon 34 against 26), but it spends about one step more than an oracle (it almost never leaves after the first step), so on seeds 6 and 7 it meets the backbone at four steps, at the panel's ceiling. **L05 (fix 2): not passed (seed 8 passes, 6 and 7 fail)**: with Stage II's label sharpened (k = 300 instead of 50, `exit_sharp.py`) the exit leaves after the first step on solved problems and its mean falls below 3 on every seed (2.79, 2.91, 2.53), but it also ends the deepest problems earlier (horizons 29, 30, 27), and against the CPU-matched backbone at three steps, whose own horizon varies from 25 to 32 with its training budget, it is behind on seed 6 and level on seed 7. **Kept behind its off flag** (`gate=None`). Attempt 3 of at most 4: the next run of this technique makes fix 3, the last | `runs/l03_learned_exit/`, `runs/l04_exit_gate_training/`, `runs/l05_exit_sharp_label/` |
| candidates 2 to 7 | not yet tried | |
| LatentMAS, Cache-to-Cache, K-V cache alignment, Latent Recurrent Thoughts | on hold | |

What L01 found (`runs/l01_trm_backbone/RESULTS.md`): trained on depths 3 to 6, the backbone
answers every held-out problem to depth 12 (horizon 12, the panel's ceiling) where the same core
applied once stays at chance (horizon 2), at the same training operations and less CPU. The
explicit-token model matches it from 16 applications on; at 8 the backbone is far ahead. On
ProsQA's own test split the backbone is at 0.998 after one supervision step and falls to 0.633 at
four (it keeps iterating after it has the answer), which points at the first candidate technique,
a learned exit.

What L02 found (`runs/l02_backbone_replication/RESULTS.md`): the same gate on seeds 3 to 5 and a
panel no model had seen, at 1.5e12, 3.0e12 and 6.0e12 training operations: the backbone at the
ceiling (horizon 12) and the core applied once at chance (horizon 2) at every budget and seed. The
budget changes the reach of one supervision step (mean right at depths 7 to 12 after 8 applications:
1,428, 1,563, 1,640 of 1,800), not the final answer; doubling F's training does not move it off
chance. On ProsQA's split the backbone is at 0.992 to 1.000 after one supervision step and at 0.372
to 0.996 after four, at every budget: more training does not teach it to stop. The next run adds
the first candidate technique (a learned exit) and moves the panel past depth 12.

What L03 found (`runs/l03_learned_exit/RESULTS.md`): Ouro's learned exit, trained with Ouro's two
gate objectives after each batch (the backbone's own training is unchanged, so the two arms have
bit-identical weights), stops after 1.0 to 1.7 supervision steps on average and never after more
than two, on problems of every depth; against the backbone run for two steps on every problem it is
far behind on all three seeds (horizon 10 to 11 against 16 to 19 on a 78-node panel to depth 36),
and no threshold puts it above the backbone's fixed-step curve. The cause the records show: on the
training depths the backbone is right after one step, so the per-step losses the gate learns from
barely differ between problems. The backbone itself, given more steps, answers problems to depth 36
on graphs 2.6 times larger than any trained (horizon 36 at four or five supervision steps, seven to
nine levels per step) and keeps the answers through sixteen steps on that panel; on ProsQA's split
it still falls after the first step, and the exit avoids most of that fall (0.94 to 0.96 against
0.74 to 0.77 after four steps) without matching a single fixed step (0.98 to 1.00). By instruction
34 the next run of this technique diagnoses and makes one fix (attempt 2 of at most 4): the leading
candidate is a per-problem training signal for the exit (labels of whether the current answer is
already right, as TRM's halting head has, or training problems that need more than one step).

What L04 found (`runs/l04_exit_gate_training/RESULTS.md`): the fix of L03's diagnosed cause (the gate's
training signal did not distinguish problems) trains the same gate, with the backbone frozen after its training, on
1,024 problems of depths 3 to 12 on graphs of 30 to 66 nodes (some need a second supervision step), for 3,000 updates,
with Stage II labelled by whether the next step lowers the loss. The exit became strongly problem-dependent (mean exit
step from about 2 at depths 7 to 12 to 4.0 to 5.0 at depth 36), and on seed 8 it beat the backbone trained to the same
CPU at matched inference compute (horizon 34 against 26). It failed on seeds 6 and 7: its mean (3.16 and 3.18 steps,
against 2.0 and 2.2 for an oracle) put the comparison at four steps, where the CPU-matched backbone reaches the panel's
ceiling. The records point at two causes for fix 2 (attempt 3 of at most 4): the gate almost never exits after the
first step (its `lambda` there is 0.04 to 0.11 on the panel), and its input, the answer state averaged over tokens,
reads size as depth on the largest graphs (depth-3 problems on 78-node graphs ran 5.9 steps on seed 6).

What L05 found (`runs/l05_exit_sharp_label/RESULTS.md`): L04's records put three quarters of the exit's extra steps on
problems the backbone answers after one step, and Stage II's soft label (k = 50, gamma = 0.005) trains the exit after a
step the next one does not improve towards 0.56, just above q = 0.5. Sharpening it to k = 300 (chosen on two throwaway
seeds; a hard label exited deep problems too early there) did what it was aimed at: exits after the first step rose from
22 to 165 to 112 to 416 problems, and the mean fell below 3 on every seed. It failed on seeds 6 and 7 for two reasons the
records show: the decisions after the second step, which the gate's training problems almost never label to continue,
are now trained towards exiting at 0.82, so the deepest problems stop earlier (horizons 29, 30, 27 against L04's 36, 31,
34); and the CPU-matched backbone at three steps varies by several levels with its training budget (seed 6: 32 at 1.1
times, 26 at 1.2 times), as much as the margins. Fix 3 (attempt 4 of at most 4, the last) is the next run of this
technique.

L03 also uses the larger vocabulary and deeper problems of `data/deep.py` (64 names, 80 words;
graphs of `2 D + 6` nodes); `exit.py` holds the backbone with that vocabulary (`DeepBackbone`),
the one-pass control (`DeepOnePass`), the gate, and the training and evaluation loops.

## Layout

```
data/       prosqa.py (ProsQA fetched from the pinned commit, checked by SHA-256), MANIFEST.json,
            generator.py (depth-controlled problems in ProsQA's format), encode.py, cues.py,
            deep.py (larger graphs and vocabulary, from L03)
exit.py     the learned exit (Ouro; off flag gate=None) and the larger-vocabulary backbone (L03)
exit_deep.py the exit's gate trained on problems that need a second step (L04, fix 1)
exit_sharp.py the exit's Stage II label of the next step made sharper, k = 300 (L05, fix 2)
model/      core.py (the core, the backbone, the two controls), flops.py (operation counts)
train.py    training under one budget of counted operations; evaluation
stats.py    the horizon; paired exact tests (from rsi6/experiments/paired.py)
tests/      python -m unittest latent.tests.test_latent latent.tests.test_exit latent.tests.test_exit_deep
            latent.tests.test_exit_sharp
runs/lNN_*/ one folder per run: PROTOCOL.md, LITERATURE.md, UPSTREAM.json, FROZEN.sha256,
            reproduce.sh, run.py, read.py, raw/, RESULTS.md
```
