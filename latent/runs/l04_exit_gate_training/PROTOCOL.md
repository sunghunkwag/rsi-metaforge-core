# L04: the learned exit, fix 1: its gate trained on problems some of which need a second supervision step (pre-registration)

Track B, run 4 (2026-12-13, first scheduled run of the day). Written and committed, with `FROZEN.sha256`, before the
decisive run. The panel is L03's (SHA-256 `44314b80...e007`), unchanged; the development pilots below used a throwaway
seed and a throwaway panel.

## Line and step

L01 and L02 passed and replicated the backbone. L03 (`runs/l03_learned_exit/`) added the first technique, Ouro's learned
exit (arXiv 2510.25741), and **failed its gate on all three seeds**. By instruction 34 (`rsi6/OWNER_DIRECTIVE.md`, change
C) the technique is not switched: the failure is diagnosed from L03's committed raw results and one fix aimed at the
diagnosed cause is pre-registered. **This is attempt 2 of at most 4 of the learned exit** (its original attempt, L03, and
this first fix). The gate, the metric, the panel, the seeds and the inference rule (Q-exit at q = 0.5, at most 16
supervision steps) are L03's; only how the gate is trained changes.

## The diagnosis, from L03's raw records

1. **The gate's training signal did not distinguish problems.** L03's gate learned, after every training batch, from
   the per-problem losses of that batch's four supervision steps (depths 3 to 6). The backbone answers every such
   problem in its first step once trained, so the losses barely change between steps: Stage I's expected loss is the
   same wherever the mass goes and Stage II's labels sit near 0.44 for almost every problem (`gate_log` in
   `raw/arm_BX_s*.json`: mean exit distribution about 0.53 / 0.25 / 0.11 / 0.10, spread of `lambda` about 0.01). On the
   panel `lambda` sat near 0.5 on every problem (spread 0.008 to 0.023 at step 1), and the exit never ran past step 2,
   where the depth-36 problems need four or five steps (`raw/reading.json`, `adaptivity`).
2. **No training problem needed a second step,** so the gate never saw a state that still needed one; the slight
   ordering it showed on seeds 7 and 8 (Spearman 0.58 and 0.55 between depth and exit step) moved the exit only between
   steps 1 and 2.

## Development before this protocol (throwaway seed 92; throwaway 78-node panel, seed 424253, 5 problems a depth)

Run after the diagnosis and before this protocol, to find what a gate needs to learn a problem-dependent exit at all.
Nothing here touched the decisive panel or seeds 6 to 8. The scripts are not part of the run; their outputs are reported
here as they were printed.

* **Pilot 1**: L03's concurrent training (one gate step per training batch, the backbone's learning rate 1e-3, 123
  steps), but with each gate step taken on 16 problems of depths 3 to 12 on 30-node graphs, run through the current
  backbone. These problems do separate: their mean loss is 0.48 after one supervision step and 0.0006 after two. The
  gate still ended flat: at q = 0.5 the mean exit step was 1.8 at every depth from 3 to 36, `lambda`'s spread across
  problems 0.02 to 0.07.
* **Pilot 2**: the backbone trained alone, then frozen; 2,048 problems of depths 3 to 12 on 30-node graphs run through
  it for four steps (26.5% improve at their second step); a zero-initialized gate trained on their pooled states and
  losses. 300 AdamW steps at 1e-3: flat (2.0 to 2.2 steps at every depth). 3,000 steps at 1e-2: **the exit became
  depth-dependent** (1.8 steps at depth 9, 3.2 at 24, 4.8 at 36), but depth-3 problems on the panel's 78-node graphs ran
  6.0 steps (the gate had only seen 30-node graphs, and its input is the answer state averaged over tokens), and with
  Ouro's Stage II label the mean was 3.24.
* **Pilot 3**: as pilot 2 with 1,024 problems on graphs of 30, 42, 54 or 66 nodes. Depth-3 problems fell to 3.2 steps
  and depths 7 to 14 exit after 2.0; the exit rises with depth to 4.8 at depth 36. Horizon 36 (the panel's ceiling) with
  Stage II's label of the next step at a mean of 3.02 steps; 36 with Ouro's label of the step taken at a mean of 3.31.
  On this backbone the backbone alone reaches 27 with three steps and 36 with four.

What the pilots add to the diagnosis: (i) informative problems are necessary but not sufficient: the gate also needs to
be trained to convergence on them (pilot 1 against pilot 2); (ii) its problems must vary in size, or it reads the size
of the graph as the depth of the problem (pilot 2 against 3); (iii) Ouro's Stage II label, whether the step just taken
lowered the loss, keeps the exit going for one step after the answer is found, which costs a step on every problem
(pilot 3: 3.31 against 3.02 mean steps). Under this gate's matched compute, `K_B = ceil(mean steps)`, one step more per
problem moves the comparison from B@3 to B@4, and L03's records show B@4 already at the panel's ceiling on seed 6
(horizon 36), where no exit can exceed it.

## The fix (one change: how the gate is trained; `latent/exit_deep.py`)

The cause is the gate's training. The fix trains the same gate, with the same objectives' form, on a signal that
separates problems, as Ouro's own Stage II does it (the network frozen, the gate trained on its own):

* **Problems** (`GateStream`, seed `300 + seed`): 1,024 problems, depth drawn uniformly from 3 to 12 and size from 30,
  42, 54 or 66 nodes (facts = nodes + 6), built by `deep.generate` (L03's construction, every shallow cue tied) and
  encoded with L03's vocabulary under a fresh permutation per problem. Every depth is at most 12 and every graph smaller
  than the panel's 78 nodes, so depths 13 to 36 stay deeper than anything the backbone or the gate was trained on, and
  the panel's graphs larger.
* **Phase**: after the backbone's training, the backbone frozen (Ouro's Stage II setting; in L03 the gate learned
  concurrently, which the implementation chose because deep supervision consumes each step's graph). The problems are
  run through the backbone for four supervision steps without gradients; the gate (zero-initialized, as in L03) is
  trained on their pooled answer states and per-problem losses for 3,000 AdamW steps (learning rate 1e-2, betas 0.9 /
  0.95, weight decay 0.01, batches of 64 drawn with `torch.Generator().manual_seed(seed)`).
* **Objective**: L03's sum of Ouro's Stage I (`exit.stage1_objective`, beta 0.05) and Stage II, with Stage II's label
  made the label of the decision: continuing after step `t` is labelled by whether the **next** step lowers the
  problem's loss, `sigmoid(50 (max(0, L_t - L_{t+1}) - 0.005))`, over `t = 1..T-1` (`exit_deep.stage2_next`); Ouro's
  label is the drop at step `t` itself. Ouro's `k`, `gamma` and the division by `T` are kept.

Unchanged: the backbone and its training (`exit.train` with `gate=None`, line for line: **the backbone of BX is the
backbone alone**, checked against L03's B weights by SHA-256), the gate's form (`sigmoid(w . mean_tokens(y) + b)`, 65
parameters) and input, Q-exit with q = 0.5 and k_max = 16, the panel, the seeds, the metric and the gate. In the code the
technique stays behind its off flag (`gate=None`).

## Arms and compute

| arm | what | training | inference per problem |
| --- | --- | --- | --- |
| **B** | the backbone (n = 3, T = 2, N_sup = 4), BX's own backbone | 3.0e12 counted operations | K supervision steps, K = 1..16 recorded |
| **BX** | B + the learned exit, its gate trained as above | B's, then the gate's phase (its passes and updates counted and timed) | Q-exit at q = 0.5, at most 16 steps |
| B (CPU-matched) | B trained again at 1.1, 1.2, ... times the budget until its training CPU lies within +-10% of BX's | as stated | the first K_B steps |
| F | the same core applied once | 3.0e12 | 1 application |
| Zinit | B untrained | none | 1 to 4 steps |
| cues | L03's five shallow cues | none | |

Every arm has L03's configuration (`raw/config.json` repeats it). Seeds **6, 7 and 8** (L03's): initial weights
`torch.manual_seed(1000 + seed)`, training stream `100 + seed`, gate stream `300 + seed`. Nine jobs (BX, F, Zinit on three
seeds) on two worker processes, one per core (`run.py`'s `shares`), then the compute condition per seed (`run.py
matched`), then the replay of BX, seed 6. Expected: about 900 CPU-seconds for the nine jobs, two to three CPU-minutes per
seed for the matched control, about 15 minutes of wall time. The gate's phase is expected to cost about 10 CPU-seconds
(in pilot 3: 4.2e11 counted operations in its passes, 14% of the backbone's training operations), about 18% of the
backbone's training CPU, so the CPU-matched control is expected to be due on every seed.

## Metric

As in L01 to L03: **the horizon** is the deepest depth `d` such that every panel depth from 3 to `d` is answered at raw
accuracy at least 0.75 (chance-corrected 0.5). The panel's ceiling is 36.

## The gate (L03's, unchanged)

For every seed `s`, let `m_s` be BX_s's mean number of supervision steps on the panel and `K_B(s) = ceil(m_s)`;
B_s@K_B(s) is the backbone alone run for `K_B(s)` supervision steps on every problem, which spends at least BX's realized
mean inference operations. Both of:

1. the horizon of BX_s exceeds the horizon of B_s@K_B(s); and
2. on the panel's 3,000 problems of depths 7 to 36, BX_s is right on more problems than B_s@K_B(s), by the exact McNemar
   test (`rsi6/experiments/paired.py`), two-sided.

**Family** (section 14.2): this is the technique's second protocol; one came before it. The family is the six
seed-wise comparisons of both: L03's three (p 4.9e-43 and 2.0e-31 on seeds 6 and 7, 4.1e-6 on seed 8's CPU-matched
control, all in the backbone's favour) and these three, corrected together by Holm's procedure at family-wise level
0.05; condition 2 needs this protocol's comparison to be Holm-rejected with BX ahead.

**Passed** if both conditions hold for all three seeds; otherwise **not passed**. A pass makes the exit a candidate to
join the backbone, which it does only after a replication on fresh seeds (instruction 34, item B.5). A failure keeps it
behind its off flag with the reason recorded in `ARCHITECTURE.md`, and the next run of the technique diagnoses it and
makes fix 2 (attempt 3 of at most 4).

**Compute condition** (section 14.3). Inference: B@K_B spends at least BX's realized mean counted operations by
construction. Training: BX's training CPU is the backbone's plus the gate's phase. If it exceeds the backbone's alone by
more than 10% on a seed, B is trained again with its budget raised in steps of 10% until its training CPU lies within
+-10% of BX's, and that seed's gate is read against the first run inside the band; a seed with no run in the band is void
and does not pass.

**Checks.** BX's backbone equals L03's B on the same seed (SHA-256 of the weights); the gate's phase leaves the backbone
unchanged (checked in the run); BX's deployed run (each problem leaving the batch at its exit step) gives the same answers
and steps as the exit read from the full record. **Replay**: BX, seed 6, trained and evaluated again; its weights, gate
and predictions must be byte-identical.

## Reported beside the gate (decides nothing)

* The exit by depth: mean exit step at every depth, the Spearman correlation between depth and exit step, `lambda`'s mean
  and spread at every step; the exit at q = 0.1 to 0.95 against the backbone's fixed-step curve; an oracle (the first
  step after which the answer stays right) and the training-free rule of L03 (stop when the answer repeats).
* The backbone at every number of supervision steps from 1 to 16 (L03's curve, the same weights); the CPU-matched
  backbone's curve where one was run; L03's exit on the same backbone.
* F, Zinit and the cues; ProsQA's published test split: B after 1, 2, 4, 8 and 16 steps, BX at its exit, F.
* The gate's phase: its problems by depth and size, their mean loss after each step, the share that improve at the next
  step, its objective and `lambda` over the updates, its operations and CPU.
* Compute: training operations and CPU of every run; inference operations and CPU.

## What is expected, said beforehand

The exit should now depend on the problem: in the pilot it rose from 2 steps at depths 7 to 14 to 4.8 at depth 36 and
reached the panel's ceiling. Whether the gate passes turns on the mean number of steps. An oracle exit on this panel
needs about 2.5 to 2.9 steps on average on these seeds (from L03's per-step records), and the exit does not leave after
the first step on shallow problems in the pilot (2 to 3 steps at depths 3 to 6), which puts its mean near 3. If the mean
exceeds 3 on seed 6, `K_B` is 4, the backbone alone reaches the ceiling there (36), and the gate fails on that seed
whatever the exit does; on seeds 7 and 8 B@4 reaches 30 and 33. With the CPU-matched control the backbone alone is also
trained a little longer than BX's. The pass is therefore possible but not likely; about as likely as not on seeds 7 and
8, less on seed 6.

## What a pass would and would not show

It would show that Ouro's exit, with its gate trained on problems that need different numbers of steps, lets this
backbone spend its supervision steps by problem on problems up to six times deeper and on graphs larger than any it or
its gate was trained on, beating the backbone run for a fixed number of steps at matched inference compute and matched
training CPU, on three seeds. It would not show anything about routing by content (the graph mixer is given which facts
are joined), language models, or Model 7, whose architecture Anthropic has not disclosed; and it would rest on a gate
trained on deeper problems (to depth 12) than the backbone (to depth 6).

## Novelty

* **A fix, attempt 2 of at most 4 of the learned exit.** It fixes L03 (`runs/l03_learned_exit/`), whose gate failed on
  all three seeds. Diagnosed cause: the gate's training signal did not distinguish problems (every training problem was
  solved in the first supervision step, and the gate's spread across problems stayed near 0.01); the development pilots
  above show what that training needs.
* **Earlier approaches of the technique**: L03 (Ouro's two objectives on the backbone's own batches, concurrently).
  Of the line: L01 and L02 (the backbone, replicated).
* **Closest published work** (`LITERATURE.md`): Veerabadran et al. (2023), recurrent networks with a learned halt on
  maze and path-tracing tasks harder than trained; Ouro (2025), the technique's source, whose Stage II trains the gate
  with the network frozen; Popescu et al. (2026), who separate what a learned halting gate decides from what it weights
  and find confidence and convergence readouts competitive; the halting heads of TRM and HRM, trained on whether the
  current answer is right.
* **What is new here**, as far as the scan of 2026-12-13 could check: an Ouro-style exit on a TRM-style recursive
  network with deep supervision whose gate is trained, with the network frozen, on problems of varied depth and size
  that need different numbers of supervision steps, with Stage II labelled by the next step's improvement, and read by
  a no-CoT horizon on problems up to six times deeper and larger than any trained, against the same network run for a
  fixed number of steps at matched inference compute and training CPU. The scan could not sweep the arXiv listings by
  date, so a missed paper is possible.

## Files

`run.py` (`worker K N`, `matched SEED`, `replay`, `smoke`), `read.py`, `reproduce.sh`, `LITERATURE.md`, `FROZEN.sha256`
(the code and this protocol, frozen before the run), `raw/` (outputs), `RESULTS.md` (after the run).
`latent/tests/test_exit_deep.py` tests the fix (registered in `.github/workflows/rsi6-tests.yml`); `run.py smoke` runs
every arm at 1/100 of the budget on a throwaway panel.
