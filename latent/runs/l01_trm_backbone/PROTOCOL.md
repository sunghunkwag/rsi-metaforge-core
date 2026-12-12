# L01: the TRM-style backbone, measured (pre-registration)

Track B, run 1 (2026-12-11 to 12-12, scheduled run). Written and committed, with
`FROZEN.sha256`, before the decisive run. Development pilots (below) came first; the held-out
panel of the decisive run was generated and hashed after them and no model has been evaluated on
it.

## Line and attempt

Track B's first run: the original attempt of the line, with no earlier attempt and no earlier
fix (`rsi6/OWNER_DIRECTIVE.md`, instruction 34). The gate's family is the three seed-wise
comparisons below; no earlier protocol of this line adds to it.

## Hypothesis

A TRM-style backbone (one 2-layer core applied recursively, with deep supervision) reaches a
deeper reasoning horizon without explicit reasoning tokens than a non-recurrent model of the same
parameter count trained with the same number of training operations, on held-out problems that
include depths deeper than any trained.

## Task and data

* **ProsQA** (Hao et al., arXiv 2412.06769), from github.com/facebookresearch/coconut at commit
  `27273cb8cca4bb763c041a63b036d0c3b7cbbb48` (MIT), pinned by SHA-256 in `latent/data/MANIFEST.json`
  and fetched by `latent/data/prosqa.py` (not committed). A question "Is <person> a <A> or <B>?"
  over facts "<person> is a <x>." and "Every <x> is a <y>."; exactly one candidate is reachable.
  Before any model of `latent/` read the files, one statistics script read them: the splits have
  depths 3 to 6 only (train 7,140 / 7,645 / 2,541 / 560 problems), 14 to 28 nodes and 15 to 63
  facts, and they leave shallow cues: on the test split the candidate nearer to the person when the
  facts' direction is ignored is the answer in 86.6% of problems, the one with the smaller
  in-degree in 66.2% (`latent/data/cues.py`).
* **The generator** (`latent/data/generator.py`): problems in the same format at an exact depth
  `d` (3 to 12), always 30 nodes and 36 facts. Two chains of the same length (the person to the
  answer, a decoy person to the other candidate); every distractor is added as a mirror pair or is
  itself symmetric, so swapping the chains (person with decoy, answer with the other candidate) is
  an automorphism of the graph; an equalizer pair puts the other candidate at the same undirected
  distance `d` from the person. `verify` checks every problem: depth exact, the other candidate
  unreachable, the undirected distances and the in-degrees of the candidates equal, candidates
  sinks, no cycle. On generated problems the undirected-distance, in-degree, ancestor-count and
  two-step cues are exactly at chance (0.5). One cue is not: a personalized PageRank from the
  person, run to convergence on the undirected graph, favours the wrong candidate (it credits the
  answer in 17.5% to 38.3% of problems, by depth, in a development sample). It needs diffusion
  across the whole graph, so it is not shallow, but a model that spreads activity without regard to
  direction could use it; it is reported with the other cues.
* **Training stream**: generator depths 3 to 6 (ProsQA's depths), drawn in random order from a
  stream seeded `100 + seed`, a fresh permutation of the 55 symbol ids per problem; any problem
  whose question occurs in the held-out panel is skipped (and counted).
* **Held-out panel (decisive)**: `generate_set(depths 3..12, 300 per depth, seed 20261212)`,
  3,000 problems, SHA-256 of its JSON `eac711b0b6afbd7ec2e4541054a95a3c311c1d5cf93f8df4b9eab592fd416362`
  (checked by `run.py` before use). Depths 7 to 12 are deeper than any trained.
* **ProsQA's published test split** (500 problems, depths 3 to 6): a secondary reading of
  transfer to the published distribution, which the models never trained on.
* **Replication panel (fixed now, for L02)**: seed 20261219, the same depths and size; seeds 3, 4
  and 5. Not generated in this run.

## Encoding

Each fact is one token (head symbol + tail symbol + kind); the question adds START -> person and
candidate -> QUERY (`latent/data/encode.py`). No positions. The models' token mixer reads which
tokens share a symbol (`GraphMix`, `ARCHITECTURE.md`). The target of B and F is the full solution
(every token reached or not, binary cross-entropy) plus the answer (cross-entropy over the two
candidate tokens' logits).

## Arms

All share width 64, MLP inner width 128, two blocks, the graph mixer, AdamW (lr 1e-3, betas 0.9 /
0.95, weight decay 0.01, linear warm-up over the first 5% of the budget, gradient clipping 1.0),
batch 64, one CPU thread, deterministic algorithms. For one seed, B and F start from the same
initial weights (`torch.manual_seed(1000 + seed)`).

| arm | what | parameters | training operations per problem | inference applications per problem |
| --- | --- | ---: | --- | --- |
| B | backbone: n = 3, T = 2, N_sup = 4 | 73,089 | 95.8 M per supervision step (16 applications' worth) | 8 per supervision step; 32 at N_sup = 4 (primary) |
| F | the same core applied once | 73,089 | 18.0 M (3 applications' worth) | 1 |
| E | explicit tokens: emit one reachable fact per step, or stop and answer | 73,347 | 18.0 M per sampled state | as many as it takes, capped; cap 32 (primary) |
| Zinit | B untrained, N_sup = 4 | 73,089 | 0 | 32 |
| cues | five shallow cues (`latent/data/cues.py`) | 0 | 0 | |

One application of the core on a generator problem (39 tokens) is 5.99 MFLOPs
(`latent/model/flops.py`; a backward pass counts twice its forward pass). **Training budget: 3.0e12
operations for every trained arm and seed** (the step that crosses it is the last): about 490
optimizer steps on about 7,800 problems for B, about 2,610 steps on about 167,000 problems (or
states) for F and E. Seeds 0, 1 and 2 for B, F, E and Zinit.

E is trained on single states: a random prefix of a random valid emission order (complete with
probability 0.25), with the marginal likelihood of all valid next facts (or STOP), and the answer
when complete. It decodes greedily.

## Metric

**The horizon** is the deepest depth `d` such that every held-out depth from 3 to `d` is answered
at raw accuracy at least 0.75. A question offers two candidates, so raw accuracy 0.5 is what a
coin gets; "solved at 50%" is read as half of the way from chance to perfect, chance-corrected
accuracy (acc - 0.5) / 0.5 at least 0.5, which is raw 0.75. A horizon of 2 means depth 3 is not
solved; a horizon of 12 means every tested depth is solved (12 is then a lower bound, the panel's
ceiling).

## The gate (decides the claim)

For every seed s in {0, 1, 2}, both of:

1. the horizon of B_s (32 applications) exceeds the horizon of F_s; and
2. on the 1,800 held-out problems of depths 7 to 12, B_s is right on more problems than F_s, by
   the exact McNemar test (`rsi6/experiments/paired.py`), two-sided, with Holm's correction across
   the three seeds at family-wise level 0.05.

**Pass** if both hold for all three seeds; otherwise **fail**. Items within a seed are paired (the
same problems); seeds are not independent categories, so each seed must pass on its own.

**Compute condition.** Training is matched in counted operations. CPU-seconds are measured for every
arm. If B's training CPU exceeds F's by more than 10% for a seed, F is trained again for that seed
with its budget raised in steps of 10% until its CPU lies within +-10% of B's, the first run inside
that band is scored, and the gate is read on it (section 14.3 of `rsi6/RESEARCH_PLAN.md`). If B's
CPU is at most 1.1 times F's, the reading stands as it is (F had at least about B's CPU).

**Replay.** B, seed 0, is trained and evaluated a second time; the SHA-256 of its parameters and of
its predictions must equal the first run's.

## Secondary readings (reported; they do not decide the gate)

* **B against E at matched inference applications**: B read after 1, 2, 3, 4 supervision steps (8,
  16, 24, 32 applications) against E capped at 8, 16, 24, 32 applications, on all 3,000 held-out
  problems; exact McNemar, Holm across the 12 comparisons (4 budgets x 3 seeds).
* **ProsQA's test split**: accuracy of every arm; B against F and B against E (32 applications),
  exact McNemar, Holm across the 6 comparisons.
* **Controls with nothing learned**: Zinit's accuracy by depth; the cues' credit by depth on the
  panel and on ProsQA's test split.
* **Compute**: training operations, optimizer steps, problems, CPU-seconds and wall time;
  inference operations per problem at every budget; E's mean applications used.

## What a pass would and would not show

A pass shows that, on this task and encoding, recursion of one small core reaches deeper than the
same core applied once at the same training operations, for three seeds of one development panel.
It would not show anything about language models, about tasks whose routing the model must learn
itself (the graph mixer is given which facts are joined), or about compute matched at inference
(the non-recurrent model of the same size cannot spend more inference compute). It is a
development reading until it replicates on the panel and seeds fixed above (L02).

## Novelty

* **This line's earlier approaches**: none; L01 is the first run of Track B. The only earlier
  latent-reasoning attempt in the Owner's work, the JEPA + liquid (CfC) hybrid in
  `sakana-experiments` (`02_theta/jepa_liquid_theta200m_audit`, `02_theta/theta_full_latent_384_audit`),
  is not retried and nothing of it is used.
* **Closest published work found** (`LITERATURE.md`): "Not All Thinking is Created Equal" (arXiv
  2609.35643: a depth-controlled extension of ProsQA with graph size fixed, from-scratch models
  with no chain of thought, with explicit chain of thought, with pause tokens and with Coconut-style
  latent steps; no TRM-style recursion, no horizon metric); Tiny Recursive Message Passing (arXiv
  2610.18649: TRM's training tricks on message-passing networks, trained on a CPU); depth-recurrent
  transformers on graph reachability (arXiv 2603.21676) and implicit reasoning in recurrent-depth
  transformers (arXiv 2604.07822); looped models against chain of thought on graph connectivity
  (arXiv 2509.25239).
* **What is new here, as far as the search could check**: TRM's recursion and deep supervision on
  ProsQA's format, with a generator whose structural cues that do not depend on the named person
  are tied by construction (an automorphism swapping the two chains and an equalizer of undirected
  distance), measured against a same-size non-recurrent model at equal training operations and a
  same-size explicit-token model at matched inference applications, by a horizon read at
  chance-corrected 0.5. The search (2026-12-11; `LITERATURE.md`) found no work combining these;
  it could not reach the arXiv API and covered recent weeks through OpenAlex and partial arXiv
  listings, so a missed paper is possible.

## Development record (before this protocol)

Pilots on a development set (generator seeds 900000 + d, 100 problems at each depth 3 to 10;
not the held-out panel), one seed, training stream seed 11:

| pilot | core | target | budget | B | F | E |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | attention | answer only | 5e12 | chance at every depth (loss stayed at ln 2) | | |
| 2 | attention | full solution | 3e12 | chance at every depth | | |
| 3 | graph mixer | full solution | 2e12 | 1.00 at depths 3 to 10 | 0.39 to 0.58 | 1.00 at depths 3 to 10 |

Pilot 3 is why the graph mixer and the full-solution target are used. A smoke test then ran the
whole pipeline at 1/100 of the budget on a panel generated with seed 20261211 (to test the code);
that panel was discarded and the decisive panel moved to seed 20261212, which no model has seen.
Nothing was changed after the smoke test other than the panel's seed.

## Files

`run.py` (the run), `read.py` (the reading), `reproduce.sh`, `UPSTREAM.json`, `LITERATURE.md`,
`FROZEN.sha256` (the code and this protocol, frozen before the run), `raw/` (outputs), `RESULTS.md`
(after the run).
