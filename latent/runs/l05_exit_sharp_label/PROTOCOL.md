# L05: the learned exit, fix 2: Stage II's label of the next step made sharper (pre-registration)

Track B, run 5 (2026-12-13, second scheduled run of the day). Written and committed, with `FROZEN.sha256`, before the
decisive run. The panel is L03's (SHA-256 `44314b80...e007`), unchanged; the development pilots below used two throwaway
seeds and a throwaway panel.

## Line and step

L01 and L02 passed and replicated the backbone. L03 added the first technique, Ouro's learned exit (arXiv 2510.25741),
and failed its gate on all three seeds; L04 (`runs/l04_exit_gate_training/`), fix 1, trained the gate after the backbone
on problems of varied depth and size and **failed on seeds 6 and 7** (seed 8 passed). By instruction 34
(`rsi6/OWNER_DIRECTIVE.md`, change C) the technique is not switched: L04's failure is diagnosed from its committed raw
results and one fix aimed at the diagnosed cause is pre-registered. **This is attempt 3 of at most 4 of the learned
exit** (L03, L04 and this second fix). The gate, the metric, the panel, the seeds and the inference rule (Q-exit at q =
0.5, at most 16 supervision steps) are L03's; L04's gate phase is kept; one number of its objective changes.

## The diagnosis, from L04's raw records (`raw/arm_BX_s*.json`, `raw/labels.json`)

L04's exit failed on seeds 6 and 7 because its mean number of supervision steps (3.159 and 3.181) was just above 3, so
`K_B = 4`, where the CPU-matched backbone reaches the panel's ceiling. An oracle exit (the first step after which the
answer stays right) needs 2.012, 2.240 and 2.005 steps. Read per problem:

| seed | problems whose oracle is step 1 | their mean exit step | their mean `lambda_1` | excess steps over the oracle: all / from these problems / from depth 3 |
| --- | ---: | ---: | ---: | --- |
| 6 | 1,647 | 2.88 | 0.068 | 3,899 / 3,095 (79%) / 468 |
| 7 | 1,519 | 2.60 | 0.168 | 3,200 / 2,423 (76%) / 158 |
| 8 | 1,628 | 2.43 | 0.197 | 3,138 / 2,333 (74%) / 130 |

1. **Three quarters of the waste is on problems the backbone has already answered after one step.** About half of the
   panel (1,519 to 1,647 of 3,400 problems) is answered at step 1 and stays answered, yet these problems leave after 2.4
   to 2.9 steps: their exit probability after step 1 averages 0.07 to 0.20, where Q-exit needs 0.5.
2. **The label caps the exit probability just above q.** Stage II's label of the decision to continue after step t is
   `w = sigmoid(k (max(0, L_t - L_{t+1}) - gamma))`, Ouro's form with Ouro's `k = 50` and `gamma = 0.005`. At zero
   improvement it is `sigmoid(-0.25) = 0.438`: a step that the next one does not improve is trained towards an exit
   probability of 0.562, barely above q = 0.5, and Stage I's entropy pulls an undecided step towards the uniform 0.25.
   On its own problems the gate's `lambda` after steps 2 to 4 sat at 0.52 to 0.53 (L04's `gate_log`), and after step 1,
   where about half of its problems do improve, at 0.25 to 0.34. A problem can leave after step 1 only if `lambda_1`
   alone reaches q, so almost none did (22 to 165 of 3,400).
3. The gate does order the problems (the area under the curve of `lambda_1` between problems answered at step 1 and the
   rest is 0.72 to 0.79), and its input reads graph size as depth on depth-3 problems (L04's cause 2), which accounts for
   a smaller part of the waste (130 to 468 steps).

**The cause this fix aims at** is 2: the label of a step whose successor does not improve is soft enough that the exit
probability it trains sits at q.

## Development before this protocol (throwaway seeds 92 and 93; throwaway 78-node panel, seed 424253, 5 problems a depth)

Run after the diagnosis and before this protocol. Nothing here touched the decisive panel or seeds 6 to 8. The scripts
are not part of the run; their outputs are reported as they were printed. Each backbone was trained once at L04's budget
(seed 92: 51.5 CPU-seconds) and the gate's phase repeated with each variant. On these panels the oracle needs 1.98
(seed 92) and 1.89 (seed 93) steps; the backbone alone reaches horizon 27 (seed 92) and 25 (seed 93) with three steps and
the ceiling, 36, with four.

| variant of the gate's training | seed 92: mean steps, horizon | seed 93: mean steps, horizon | would the gate pass on it |
| --- | --- | --- | --- |
| L04's label (k = 50) | 3.041, 36 | 3.206, 36 | no, no (K_B = 4) |
| hard label (k infinite) | 2.188, **20** | | no (exits deep problems early) |
| the gate reading the two candidate tokens, k = 50 | 2.853, 24 | | no |
| the gate reading the two candidate tokens, hard label | 2.041, 21 | | no |
| hard label for the first decision only | 3.035, 36 | | no (K_B = 4) |
| k = 100 | | 3.112, 36 | no (K_B = 4) |
| k = 200 | 2.729, 33 | 3.018, 36 | yes, no (K_B = 4) |
| k = 250 | 2.694, 33 | | yes |
| **k = 300** | **2.624, 29** | **2.953, 36** | **yes, yes** |
| k = 500 | 2.429, 24 | | no (horizon below B@3's 27) |

What the pilots add: a hard label (or k = 500) makes the gate confident at every step, and it then leaves deep problems
too early: its training problems (depths 3 to 12) almost never improve after their second step, so it has seen no state
that still needs a third. Reading the candidate tokens instead of the token mean loses the depth information the mean
carries. A sharper but still soft label moves the exit after a solved step from 0.56 towards 0.82 and keeps deep problems
running; **k = 300 is the only value tried on both throwaway seeds that brings the mean below 3 and keeps the horizon
above the backbone's at three steps on both.** It was chosen on these throwaway runs, which is a choice among values
after seeing results; the decisive seeds and panel are untouched, and the risk that the choice does not carry to them is
part of what this run measures.

## The fix (one change: the sharpness of Stage II's label; `latent/exit_sharp.py`)

L04's gate phase (`exit_deep.gate_phase`: the problems, the frozen backbone's passes, Stage I with beta 0.05, the summed
objective, 3,000 AdamW updates at 1e-2, batches of 64 from a fixed generator) with Stage II's label of the next step at
**k = 300** instead of 50, gamma unchanged at 0.005: a step the next one does not improve is labelled `sigmoid(-1.5) =
0.18` to continue (exit target 0.82), and a step the next one improves by 0.02 or more is labelled at least 0.99 to
continue. At k = 50 the code is L04's phase exactly (`latent/tests/test_exit_sharp.py` checks the gates are identical).

Unchanged: the backbone and its training (**the backbone of BX is the backbone alone**, checked against L03's B weights by
SHA-256), the gate's form (`sigmoid(w . mean_tokens(y) + b)`, 65 parameters) and input, Q-exit with q = 0.5 and k_max =
16, the panel, the seeds, the metric and the gate. In the code the technique stays behind its off flag (`gate=None`).

## Arms and compute

L04's arms, configuration and seeds: **B** (the backbone, BX's own), **BX** (B + the exit, its gate trained as above), B
CPU-matched (trained again at 1.1, 1.2, ... times the budget until its training CPU lies within +-10% of BX's, read at the
first K_B steps), **F** (the core applied once), **Zinit** (B untrained), L03's cues. Seeds **6, 7 and 8**: initial weights
`torch.manual_seed(1000 + seed)`, training stream `100 + seed`, gate stream `300 + seed`. Nine jobs on one worker process
(Track A's run uses the other core), then the compute condition per seed, then the replay of BX, seed 6. Expected: about
900 CPU-seconds for the nine jobs (L04: 9.7 to 10.7 CPU-seconds for each gate phase), two to three CPU-minutes per seed
for the matched control (due on every seed in L04), about 25 to 30 minutes of wall time.

## Metric

As in L01 to L04: **the horizon** is the deepest depth `d` such that every panel depth from 3 to `d` is answered at raw
accuracy at least 0.75 (chance-corrected 0.5). The panel's ceiling is 36.

## The gate (L03's, unchanged)

For every seed `s`, let `m_s` be BX_s's mean number of supervision steps on the panel and `K_B(s) = ceil(m_s)`;
B_s@K_B(s) is the backbone alone run for `K_B(s)` supervision steps on every problem (the CPU-matched backbone where the
compute condition is due), which spends at least BX's realized mean inference operations. Both of:

1. the horizon of BX_s exceeds the horizon of B_s@K_B(s); and
2. on the panel's 3,000 problems of depths 7 to 36, BX_s is right on more problems than B_s@K_B(s), by the exact McNemar
   test (`rsi6/experiments/paired.py`), two-sided.

**Family** (section 14.2): this is the technique's third protocol; two came before it. The family is the nine seed-wise
comparisons of both conditions' test: L03's three (p 4.9e-43 and 2.0e-31 on seeds 6 and 7, 4.1e-6 on seed 8's
CPU-matched control, all in the backbone's favour), L04's three (p 0.63, 9.5e-13 in the backbone's favour, 3.5e-69 in
BX's favour) and these three, corrected together by Holm's procedure at family-wise level 0.05; condition 2 needs this
protocol's comparison to be Holm-rejected with BX ahead.

**Passed** if both conditions hold for all three seeds; otherwise **not passed**. A pass makes the exit a candidate to
join the backbone, which it does only after a replication on fresh seeds (instruction 34, item B.5). A failure keeps it
behind its off flag with the reason recorded in `ARCHITECTURE.md`, and the next run of the technique diagnoses it and
makes fix 3 (attempt 4 of at most 4, the last).

**Compute condition** (section 14.3), as L04's: inference by construction (`K_B` steps spend at least BX's realized mean
counted operations); training: if BX's training CPU (the backbone's and the gate's phase) exceeds the backbone's alone by
more than 10% on a seed, B is trained again with its budget raised in steps of 10% until its training CPU lies within
+-10% of BX's, and that seed's gate is read against the first run inside the band; a seed with no run in the band is void
and does not pass.

**Checks.** BX's backbone equals L03's B on the same seed (SHA-256 of the weights); the gate's phase leaves the backbone
unchanged (checked in the run); BX's deployed run (each problem leaving the batch at its exit step) gives the same answers
and steps as the exit read from the full record. **Replay**: BX, seed 6, trained and evaluated again; its weights, gate and
predictions must be byte-identical.

## Reported beside the gate (decides nothing)

L04's reports: the exit by depth, the Spearman correlation between depth and exit step, `lambda`'s mean and spread at
every step, the exit at q = 0.1 to 0.95 against the backbone's fixed-step curve, the oracle and the training-free rule
(stop when the answer repeats); the backbone at 1 to 16 steps; the CPU-matched backbone's curve; L03's exit on the same
backbone; F, Zinit, the cues and ProsQA's published test split; the gate's phase (loss by step, the share improving at the
next step, the gate's `lambda` on its own problems for those labelled to continue and those labelled to exit); compute.
Added: the exit's mean step on the problems whose oracle is step 1, against L04's (2.88, 2.60, 2.43).

## What is expected, said beforehand

On the throwaway seeds k = 300 lowered the mean by 0.42 and 0.25 steps; L04's means on seeds 6 and 7 (3.16 and 3.18) are
close to throwaway seed 93's (3.21), which fell to 2.95. If the means on seeds 6 and 7 fall below 3, `K_B` is 3 and the
comparison is with the CPU-matched backbone at three steps (L04's own backbones reach 28, 23 and 26 with three steps), so
the exit passes if it keeps its horizon near the ceiling. The risks: the mean may stay just above 3 on a seed (seed 93's
k = 200 ended at 3.018), and the sharper label may end deep problems early (seed 92's horizon fell from 36 to 29 at k =
300, against 27 for the backbone at three steps). A pass is about as likely as not.

## What a pass would and would not show

It would show that Ouro's exit, with its gate trained after the backbone on problems of varied depth and size and its
Stage II label sharpened so that a step the next one does not improve is labelled to exit, lets this backbone spend its
supervision steps by problem on problems up to six times deeper and on graphs larger than any it or its gate was trained
on, beating the backbone run for a fixed number of steps at matched inference compute and matched training CPU, on three
seeds. It would rest on a value of k chosen on two throwaway seeds, on a gate trained on deeper problems (to depth 12)
than the backbone (to depth 6), and on one panel; it would not be replicated. It would show nothing about routing by
content (the graph mixer is given which facts are joined), language models, or Model 7, whose architecture Anthropic has
not disclosed.

## Novelty

* **A fix, attempt 3 of at most 4 of the learned exit.** It fixes L04 (`runs/l04_exit_gate_training/`), whose gate failed
  on seeds 6 and 7. Diagnosed cause: Stage II's soft label sets the exit target of a step the next one does not improve
  at 0.56, so problems answered after one step (about half the panel) leave one or two steps late, which puts the mean
  above 3 and the comparison at four steps, where the backbone alone reaches the ceiling.
* **Earlier approaches of the technique**: L03 (Ouro's two objectives on the backbone's own batches, concurrently); L04
  (the gate trained after the backbone on problems of varied depth and size, with the next step's label at k = 50). Of
  the line: L01 and L02 (the backbone, replicated).
* **Closest published work** (`LITERATURE.md`): Ouro (2025), the technique's source, whose Stage II uses exactly this
  label form with k = 50 and gamma = 0.005 and gives no reason for a soft rather than a hard label; Chen et al. (2020),
  whose stop policy is trained with the predictor frozen, including a variant with a hard target; CALM (Schuster et al.,
  2022), an exit classifier trained on hard consistency labels with the model frozen; Mu et al. (2026), who report that
  labels of current correctness beat labels of future gain for stopping heads at matched latency; Wu et al. (2026), who
  show that per-step training can still fail to produce exits under a cumulative stopping rule.
* **What is new here**, as far as the scan of 2026-12-13 could check: the sharpness of Ouro's Stage II label set so that a
  non-improving step's exit target lies well above the Q-exit threshold while the label stays soft enough not to end
  deeper problems early, on a TRM-style recursive network with deep supervision, read by a no-CoT horizon on problems up
  to six times deeper and larger than any trained, against the same network run for a fixed number of steps at matched
  inference compute and training CPU. This is a small change to a published objective; its claim to be new is only that
  no paper found reports it.

## Files

`run.py` (`worker K N`, `matched SEED`, `replay`, `smoke`; L04's with the gate's phase from `latent/exit_sharp.py`),
`read.py` (L04's, the family extended by L04's three comparisons), `reproduce.sh`, `LITERATURE.md`, `FROZEN.sha256` (the
code and this protocol, frozen before the run), `raw/` (outputs), `RESULTS.md` (after the run).
`latent/tests/test_exit_sharp.py` tests the fix (registered in `.github/workflows/rsi6-tests.yml`); `run.py smoke` runs
every arm at 1/100 of the budget on a throwaway panel.
