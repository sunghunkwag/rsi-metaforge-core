# L03: a learned exit on the backbone (Ouro), on problems three to six times deeper than trained (pre-registration)

Track B, run 3 (2026-12-12, second scheduled run of the day). Written and committed, with `FROZEN.sha256`, before the
decisive run. The panel below was generated once, to pin its SHA-256; no model has been evaluated on it.

## Line and step

L01 (`runs/l01_trm_backbone/`) passed its gate and L02 (`runs/l02_backbone_replication/`) replicated it on fresh seeds,
a fresh panel and at half and double the budget. By instruction 34 (`rsi6/OWNER_DIRECTIVE.md`, item B.5) each later run
adds exactly one technique to the backbone and compares backbone plus technique with the backbone alone at equal
training and inference compute and the same seeds. L03 adds the first candidate of `ARCHITECTURE.md`, a **learned
adaptive exit** (Ouro, arXiv 2510.25741), which L01 and L02 both pointed at (the backbone has the answer after one
supervision step on ProsQA's split and loses it by the fourth). By the rule for a passing line ("extend it: harder
problems"), the panel also moves past depth 12, where every looping arm of L01 and L02 sat at the ceiling.

## Hypothesis

With a learned exit, the backbone spends its supervision steps where a problem needs them, so that at matched
inference compute (the backbone alone given, on every problem, a fixed number of supervision steps at least equal to
the exit's realized mean) it reaches a deeper no-CoT horizon on held-out problems up to six times deeper than any
trained.

## Task, data and code

* **Training** (both arms identical): L01's and L02's training problems, generator depths 3 to 6 on graphs of 30 nodes
  and 36 facts drawn from the stream seeded `100 + seed` (`latent/data/deep.py`, `Stream`: the same problems in the same
  order as `latent.train.Stream`), encoded with a larger vocabulary (ProsQA's 17 names and 38 words followed by invented
  ones, 64 names and 80 words in all) under a fresh permutation of all the ids per problem, so that every symbol's
  embedding is trained and none carries meaning. The larger vocabulary is needed to write deeper graphs; the backbone
  is otherwise L01's.
* **The panel (decisive)**: `deep.generate_set(depths 3..36, 100 per depth, seed 20261221, 78 nodes, 84 facts)`, 3,400
  problems, SHA-256 of its JSON `44314b8052dcb37209f4510b2f8d2d05b72b75929ff1002b9cecff00ce14e007` (checked by `run.py`
  before use). The construction is `generator.py`'s (two mirrored chains, the equalizer pair, distractors as mirror pairs
  or symmetric nodes; every cue that does not use the person's identity is tied; `deep.verify` checks each problem) with
  `2 D + 6` nodes and `2 D + 12` facts for the deepest depth `D = 36` (the slack the 30 / 36 generator has at depth 12).
  Depths 7 to 36 are deeper than any trained, and every panel graph is 2.6 times the size of a training graph. No
  training problem can equal a panel problem (the sizes differ).
* **ProsQA's published test split** (500 problems, depths 3 to 6, commit `27273cb` of facebookresearch/coconut, pinned
  in `latent/data/MANIFEST.json`), encoded with the larger vocabulary: a secondary reading of transfer and of the fall
  after the first supervision step.
* **Seeds 6, 7 and 8** (fresh; L01 used 0 to 2 and L02 3 to 5): initial weights `torch.manual_seed(1000 + seed)`,
  stream `100 + seed`.
* Code: `latent/exit.py` (the technique, the larger-vocabulary backbone and controls, training and evaluation),
  `latent/data/deep.py` (deeper problems, the larger vocabulary, the stream), `run.py`, `read.py`; L01's and L02's code is
  not changed. No upstream code was read for this run; L01's `UPSTREAM.json` records what the backbone was written from.

## The technique (fixed here; `latent/exit.py`)

Ouro's exit, read in its method section (`LITERATURE.md`), put on the backbone as follows:

* A loop step is one supervision step (`T = 2` cycles, 8 applications of the core). After step `t` a gate gives
  `lambda_t = sigmoid(w . mean_tokens(y_t) + b)` from the answer state averaged over the problem's tokens (65
  parameters, zero-initialized, so building it draws nothing from the random stream).
* Exit distribution `p_t = lambda_t S_{t-1}`, last step takes the rest (Ouro's).
* Gate training, after each batch's supervision steps, from the per-problem losses of those steps and the states the
  gate read (both detached), with its own AdamW (the backbone's settings and schedule): Ouro's **Stage I** objective
  `sum_t p_t L_t - beta H(p)` with `beta = 0.05`, plus Ouro's **Stage II** cross-entropy between `1 - lambda_t` and
  `sigmoid(50 (max(0, L_{t-1} - L_t) - 0.005))` over `t = 2..T_max`, divided by `T_max` (`T_max` = 4, the supervision
  steps of a batch).
* What differs from Ouro, and why: Ouro trains the network on the expected loss through one graph; under deep
  supervision each step's graph is consumed by its own optimizer step before the later losses exist, so here the
  backbone keeps its own training unchanged and only the gate is trained by Ouro's objectives (the backbone of BX should
  therefore have exactly the weights of B; checked). Ouro runs Stage II after Stage I with the network frozen; here both
  run on every batch, and the backbone is never trained by the gate, which is what freezing achieves.
* Inference (Q-exit): supervision steps up to `k_max = 16` (128 applications), exit at the first step with
  `1 - S_t >= q`, `q = 0.5` (fixed here; Ouro gives no value). The answer is read after the exit step.

The technique and its constants were fixed before the second development pilot ran (see the end); that pilot was used
only to check the code and the panel's size.

## Arms and compute

Every arm has L01's configuration (width 64, MLP inner width 128, two blocks, the graph mixer, AdamW lr 1e-3, betas
0.9 / 0.95, weight decay 0.01, warm-up over the first 5% of the budget, clipping 1.0, batch 64, one CPU thread,
deterministic algorithms) with the larger vocabulary.

| arm | what | parameters | training | inference per problem |
| --- | --- | ---: | --- | --- |
| **B** | backbone (n = 3, T = 2, N_sup = 4) | 84,481 | 3.0e12 counted operations | K supervision steps, K = 1..16 recorded |
| **BX** | backbone + learned exit | 84,481 + 65 | the same 3.0e12, plus the gate's operations (about 1e-4 of them; reported) | Q-exit at q = 0.5, at most 16 steps |
| F | the same core applied once | 84,481 | 3.0e12 | 1 application |
| Zinit | B untrained | 84,481 | none | 1 to 4 steps |
| cues | five shallow cues (`latent/data/cues.py`) | 0 | none | |

E (explicit tokens) is not run: its training and decoding loops would have to be rewritten for the larger vocabulary,
L01 and L02 measured it twice, and it is not the comparison this run decides. One supervision step on a panel problem
costs 124 million counted operations (87 tokens); on a training problem 48 million.

Twelve jobs (four arms, three seeds) on two worker processes, one per core (`run.py`'s `shares`, longest first), and a
replay of BX, seed 6. Expected about 1,200 CPU-seconds, about 12 minutes of wall time. CPU-seconds and wall time are
measured for every training run and every evaluation; BX's inference is also run as it would be deployed (each problem
leaves the batch at its exit step) to measure its CPU.

## Metric

As in L01 and L02: **the horizon** is the deepest depth `d` such that every panel depth from 3 to `d` is answered at
raw accuracy at least 0.75 (chance-corrected 0.5). Here the panel's ceiling is 36.

## The gate (decides the technique)

For every seed `s` in {6, 7, 8}, let `m_s` be BX_s's mean number of supervision steps on the panel and
`K_B(s) = ceil(m_s)`; B_s@K_B(s) is the backbone alone run for `K_B(s)` supervision steps on every problem, which spends
at least BX's realized mean inference operations. Both of:

1. the horizon of BX_s exceeds the horizon of B_s@K_B(s); and
2. on the panel's 3,000 problems of depths 7 to 36, BX_s is right on more problems than B_s@K_B(s), by the exact McNemar
   test (`rsi6/experiments/paired.py`), two-sided, with Holm's correction across the three seeds at family-wise level
   0.05.

**Passed** if both hold for all three seeds; otherwise **not passed**. A pass makes the exit a candidate to join the
backbone, which it does only after a replication on fresh seeds (instruction 34, item B.5). A failure keeps it in the
code behind its off flag (`gate=None`), with the reason recorded in `ARCHITECTURE.md`; by change C the next run of the
technique diagnoses the failure from the raw results and makes one fix (attempt 2 of at most 4). This is the first
protocol of this technique, so its family is the three seed-wise comparisons (section 14.2).

**Compute condition.** Inference: B_s@K_B(s) spends at least BX_s's realized mean counted operations by construction
(the gate's own operations, about 4,000 a step, are counted for BX). Training: both arms spend the same 3.0e12 counted
operations on the backbone and BX adds the gate's; if BX's training CPU exceeds B's by more than 10% on a seed, B is
trained again with its budget raised in steps of 10% until its CPU lies within +-10% of BX's, and the gate is read on
that run for that seed (section 14.3); a seed with no run in the band is void and does not pass.

**Checks.** BX_s's backbone weights equal B_s's (SHA-256); BX's per-step answers equal B's; BX's deployed run (each
problem leaving at its exit step) gives the same answers and steps as the exit read from the full record. **Replay**: BX,
seed 6, trained and evaluated a second time; its weights, gate and predictions must be byte-identical.

## Reported beside the gate (decides nothing)

* B's horizon and answers at depths 7 to 36 after every number of supervision steps from 1 to 16: how far the backbone
  reaches on graphs 2.6 times larger and up to six times deeper than any trained.
* BX at q = 0.1 to 0.95: mean steps, horizon and answers at depths 7 to 36, against B's curve (accuracy against
  inference compute).
* Whether the exit depends on the problem: the Spearman correlation between depth and exit step; the mean exit step at
  every depth; the mean and spread of `lambda` at every step.
* A training-free exit (stop at the first step whose answer equals the previous step's) against B at the ceiling of
  its mean steps.
* F, Zinit and the cues on the panel; ProsQA's split: B after 1, 2, 4, 8 and 16 steps, BX at its exit, F; BX against B
  after 4 steps and after 1 (exact McNemar).
* Compute: training operations (with the gate's), optimizer steps, problems, CPU and wall time of every run; inference
  operations and CPU.

## What is expected, said beforehand

The gate is more likely to fail than to pass. The exit is trained only on problems of depths 3 to 6, which the backbone
solves within one supervision step once trained, so it rarely sees a state that still needs more steps; two recent
papers (`LITERATURE.md`: arXiv 2612.14712 and 2610.32246) report Ouro-style exits that barely depend on the input. In a
development pilot with Stage I alone (below) the exit was almost the same at every depth. If the exit does not depend on
the problem, BX equals B at a fixed number of steps and the gate fails. The backbone itself is expected to reach far
past depth 12 with enough steps: in the first pilot it answered every problem of a 54-node panel up to depth 24 after
three supervision steps.

## What a pass would and would not show

It would show that an exit learned with Ouro's objectives lets this backbone allocate its steps by problem on harder
problems than any it was trained on, at matched inference compute, on this task. It would not show anything about
routing by content (the graph mixer is given which facts are joined), language models, or Model 7, whose architecture
Anthropic has not disclosed.

## Novelty

* **A new technique for this line** (the first added to the backbone), with a continuation of L01 and L02 to harder
  problems. Earlier approaches of the line: L01 (the backbone against the same core applied once and an explicit-token
  model) and L02 (its replication at three budgets); neither had an exit.
* **Closest published work** (`LITERATURE.md`): Kuo et al. (2026), a learned stochastic stop for a looped transformer
  tested on inputs harder than trained; Ouro (2025), the technique's source, on language models; Salvatori et al. (2026),
  a TRM-style model's halting head on larger graph puzzles.
* **What is new here**, as far as the search of 2026-12-12 could check: Ouro's two gate objectives on a TRM-style
  recursive network with deep supervision, read by a no-CoT horizon on depth-controlled problems with tied cues up to six
  times deeper and 2.6 times larger than any trained, against the same network with bit-identical weights run for a
  fixed number of steps at least equal to the exit's realized mean, with a training-free stopping rule beside it. The
  scan could not sweep the arXiv listings by date, so a missed paper is possible.

## Files

`run.py` (`worker K N`, `replay`, `smoke`), `read.py`, `reproduce.sh`, `LITERATURE.md`, `FROZEN.sha256` (the code and
this protocol, frozen before the run), `raw/` (outputs), `RESULTS.md` (after the run).

## Development before this protocol

* **Pilot 1** (throwaway seed 90; throwaway 54-node panel, seed 424250, depths 3 to 24, 20 a depth; the gate trained on
  Stage I alone): the backbone's horizon was 11 after one supervision step, 18 after two and 24 (the panel's ceiling)
  from three on; with the Stage I gate the mean exit step at q = 0.5 was 1.97 with every depth between 1.8 and 2.0, and
  at q = 0.7 and 0.9 deeper problems exited slightly earlier. This is why Ouro's Stage II, part of its published method,
  is part of the technique here; the constants are Ouro's.
* **Pilot 2** (throwaway seed 91; throwaway 78-node panel, seed 424251, depths 3 to 36, 10 a depth; the technique as
  fixed above): run after this section was written, to check the code and the panel's size; its outcome is reported in
  `RESULTS.md`, and nothing above was changed after it.
* `run.py smoke` (every arm at 1/100 of the budget on a throwaway panel) and `latent/tests/test_exit.py` test the code.
