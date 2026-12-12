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
the weights are the same for every problem. Self-attention is kept behind `mixer="attention"`.

In development (L01's `PROTOCOL.md`, "Development record") the attention core learned nothing
within the budget (chance at every depth, with answer-only and with full-solution targets), while
the graph core learned the task. This choice hands the model which facts are joined; what it must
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
| candidates 1 to 7 | not yet tried | |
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

## Layout

```
data/       prosqa.py (ProsQA fetched from the pinned commit, checked by SHA-256), MANIFEST.json,
            generator.py (depth-controlled problems in ProsQA's format), encode.py, cues.py
model/      core.py (the core, the backbone, the two controls), flops.py (operation counts)
train.py    training under one budget of counted operations; evaluation
stats.py    the horizon; paired exact tests (from rsi6/experiments/paired.py)
tests/      python -m unittest latent.tests.test_latent
runs/lNN_*/ one folder per run: PROTOCOL.md, LITERATURE.md, UPSTREAM.json, FROZEN.sha256,
            reproduce.sh, run.py, read.py, raw/, RESULTS.md
```
