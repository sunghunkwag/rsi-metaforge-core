# L01 results: the TRM-style backbone (Track B, run 1)

Run on 2026-12-11 (15:04 to 15:20 UTC), one CPU thread, after the pre-registration of commit
`52b2cda` (`PROTOCOL.md`, `FROZEN.sha256`, which still verifies). Raw outputs in `raw/`; the
numbers below are `raw/reading.json`, written by `read.py`.

## Verdict

**The pre-registered gate is passed, on all three seeds.** The backbone answers every held-out
problem at every depth from 3 to 12 (horizon 12, the panel's ceiling), after training on depths 3
to 6 only; the non-recurrent model of the same size, trained with the same 3.0e12 operations and
more CPU, stays at chance at every depth (horizon 2). This is a development reading on one panel;
by the line's rules it is replicated next (L02).

Two secondary readings qualify it. Against the model that reasons in explicit tokens, the backbone
is ahead only at the smallest inference budget (8 applications of the core); from 16 applications
on both answer everything on the panel. And on ProsQA's own test split, which neither model
trained on, the backbone is almost perfect after 8 applications (0.998) but gets worse with every
further supervision step: 0.763, 0.660, then 0.633 at the pre-registered 32, while the
explicit-token model is at 0.999. The backbone does not know when to stop.

## The gate

Held-out panel: 3,000 problems (300 at each depth 3 to 12), SHA-256 `eac711b0...416362`, checked
before use. Primary budgets: B 32 applications, F 1.

| seed | horizon B | horizon F | depths 7-12: B right | F right | B only | F only | McNemar p | Holm p | passes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 12 | 2 | 1,800 | 897 | 903 | 0 | 3.0e-272 | 5.9e-272 | yes |
| 1 | 12 | 2 | 1,800 | 893 | 907 | 0 | 1.8e-273 | 5.5e-273 | yes |
| 2 | 12 | 2 | 1,800 | 903 | 897 | 0 | 1.9e-270 | 1.9e-270 | yes |

**Compute condition.** Training CPU: B 51.0, 54.0 and 51.1 s; F 90.0, 80.1 and 91.3 s. B's CPU is
below 1.1 times F's for every seed, so no CPU-matched control was due: F had more CPU than B.

**Replay.** B, seed 0, trained and evaluated again: parameters SHA-256 `83323922...7a8ddc` and
predictions SHA-256 `3ce02ed4...8e9880` both times (`raw/replay.json`): byte-identical.

## Accuracy by depth (mean of three seeds; range where the seeds differ)

Applications are applications of the two-block core per problem (B: 8 per supervision step).

| arm @ applications | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | horizon (seeds 0/1/2) | ProsQA test |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| B @ 8 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.997 | 0.948 (0.87-1.00) | 0.777 (0.57-0.91) | 0.589 (0.47-0.69) | 0.549 (0.50-0.59) | 9/10/10 | 0.998 (0.996-1.000) |
| B @ 16 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.763 (0.704-0.812) |
| B @ 24 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.660 (0.556-0.730) |
| **B @ 32** | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.633 (0.550-0.700) |
| **F @ 1** | 0.496 | 0.509 | 0.477 | 0.479 | 0.503 | 0.507 | 0.511 | 0.476 | 0.497 | 0.499 | 2/2/2 | 0.399 (0.388-0.406) |
| E @ 8 | 0.799 (0.55-0.96) | 0.730 | 0.683 | 0.598 | 0.582 | 0.527 | 0.502 | 0.497 | 0.494 | 0.461 | 2/4/4 | 0.707 (0.588-0.768) |
| E @ 16 | 1.000 | 0.999 | 0.999 | 0.999 | 0.999 | 0.997 | 0.999 | 1.000 | 0.998 | 1.000 | 12/12/12 | 0.952 (0.920-0.970) |
| E @ 24 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.997 |
| **E @ 32** | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12/12/12 | 0.999 |
| Zinit @ 32 | 0.528 | 0.507 | 0.503 | 0.487 | 0.487 | 0.529 | 0.502 | 0.483 | 0.530 | 0.540 | 2/2/2 | 0.589 (0.542-0.642) |

F's seed ranges are within 0.44 to 0.56 at every depth; Zinit's within 0.44 to 0.60.

## Secondary readings

**B against E at matched inference applications** (all 3,000 problems; Holm across 12):

| applications | B right (seeds 0/1/2) | E right | B only | E only | Holm p |
| ---: | --- | --- | --- | --- | --- |
| 8 | 2,521 / 2,722 / 2,730 | 1,584 / 1,828 / 1,874 | 1,154 / 1,025 / 996 | 217 / 131 / 140 | <= 1.5e-153 |
| 16 | 3,000 / 3,000 / 3,000 | 2,996 / 2,994 / 3,000 | 4 / 6 / 0 | 0 / 0 / 0 | 1, 0.28, 1 |
| 24 | 3,000 each | 3,000 each | 0 | 0 | 1 |
| 32 | 3,000 each | 3,000 each | 0 | 0 | 1 |

The explicit-token model emits every fact reachable from the person, one per application: 14.2 to
14.6 applications on average when its cap allows, so at 8 it is cut off before it reaches the
answer. The backbone moves its whole frontier at once: one supervision step (8 applications)
already solves every depth up to 9 on every seed, and 10 on two of them. When E is not cut off it
spends less: 87.1 MFLOPs a problem against B's 191.6 at 32 applications, because B always runs its
four supervision steps (it has no halting head).

**ProsQA's published test split** (500 problems, depths 3 to 6; Holm across 6):

| seed | B @ 32 right | F right | B only / F only | Holm p | E @ 32 right | B only / E only | Holm p |
| --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| 0 | 324 | 194 | 162 / 32 | 8.1e-22 | 499 | 0 / 175 | 2.1e-52 |
| 1 | 350 | 203 | 178 / 31 | 8.7e-26 | 500 | 0 / 150 | 5.6e-45 |
| 2 | 275 | 201 | 128 / 54 | 4.1e-08 | 500 | 0 / 225 | 2.2e-67 |

On ProsQA the backbone at its primary budget is ahead of F and clearly behind E. Its accuracy falls
with each supervision step after the first (0.998, 0.763, 0.660, 0.633; seed 0 by depth at 32: 0.65,
0.65, 0.61, 0.75): the state keeps moving after the answer is found, on graphs larger and denser
than those it trained on (ProsQA: up to 63 facts and nodes with many incoming facts; the generator:
36 facts). This is the "overthinking" that the literature reports for looped models run past their
training (arXiv 2604.07822, 2611.37814). F is below chance on ProsQA (0.399; seed 0 by depth 0.47,
0.37, 0.25, 0.08): whatever it learned on the generator, where the shallow cues are tied, points
the wrong way on ProsQA's graphs, where the other candidate tends to have more incoming facts.

**Controls with nothing learned.** The untrained backbone is at chance on the panel (0.44 to 0.60
by depth and seed) and at 0.54 to 0.64 on ProsQA. Shallow cues on the panel: the undirected
distance, the in-degree, the number of ancestors and what lies within two facts of the person all
credit exactly 0.5, by construction. The personalized PageRank cue favours the wrong candidate
(credit 0.287 overall; 0.15 at depth 3 rising to 0.39 at depth 11): read in reverse it would reach
0.85 at depth 3 but 0.61 to 0.72 at depths 7 to 12, so it cannot account for the backbone's 1.000
at those depths. On ProsQA's test split the cues are strong: undirected distance 0.866, PageRank
0.888, in-degree 0.662, ancestors 0.288 (0.712 in reverse).

## Compute (per seed; operations counted by `latent/model/flops.py`)

| arm | parameters | training operations | optimizer steps | training problems | training CPU-s | CPU-s per 1e12 operations | inference operations per problem |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| B | 73,089 | 3.004e12 | 490 | 7,872 | 51.0 / 54.0 / 51.1 | 17.0 to 18.0 | 47.9 M per 8 applications; 191.6 M at 32 |
| F | 73,089 | 3.001e12 | 2,610 | 167,040 | 90.0 / 80.1 / 91.3 | 26.7 to 30.4 | 6.0 M |
| E | 73,347 | 3.001e12 | 2,610 | 167,040 states | 103.1 / 98.2 / 105.2 | 32.7 to 35.0 | 47.9 M at cap 8; 87.1 M at caps 24 and 32 (mean 14.55 applications) |
| Zinit | 73,089 | 0 | 0 | 0 | 0 | | 191.6 M |

Evaluation of the 3,500 problems took 8.6 CPU-s for B (all four budgets), 0.3 for F, 5.4 for E
(all four caps). The decisive run took 824 s of one core, the replay 62 s; the development pilots
and the smoke test about 8 minutes before them. No training problem coincided with a held-out one
(0 skipped).

## What this shows and what it does not

* It shows that on this task and encoding, one small core applied recursively with deep
  supervision learns, from depths 3 to 6, a step it can keep applying to depth 12 without error,
  while the same core applied once, with 21 times as many training problems, learns nothing that
  beats a coin. With the shallow cues tied, depth here cannot be bypassed.
* It does not show that the backbone learned to route information by content: the graph mixer
  hands it which facts share a symbol. Self-attention, which would have to learn that, learned
  nothing in the development pilots within the budget.
* It does not measure the backbone's horizon beyond 12: 12 is the panel's ceiling.
* It does not show an advantage over reasoning in explicit tokens once the latter may spend 16
  applications or more; the backbone's advantage is speed (the whole frontier per application),
  and it ends where explicit tokens have enough applications.
* At its pre-registered budget the backbone transfers badly to ProsQA's own distribution (0.633),
  because it keeps iterating after it has the answer. Matched in inference compute it would
  have been better read after one supervision step (0.998); a halting rule, not chosen here, is
  what would choose that.
* It is matched in training operations; a non-recurrent model of the same size cannot spend more
  inference compute, so no inference-matched claim against F is made.
* Three seeds on one development panel; nothing about language models, about Model 7 (whose
  architecture Anthropic has not disclosed), or about tasks other than this one.

## Next run (L02), by the line's rules

The gate passed, so L02 confirms it before anything is added: fresh seeds 3, 4 and 5 on the panel
fixed in `PROTOCOL.md` (generator seed 20261219, depths 3 to 12, 300 each), with the training
budget halved (1.5e12) and doubled (6.0e12) beside the original, reporting how the advantage over
F changes. After it, the extension (deeper panels than 12 at a fixed graph size large enough to
hold them) and the first candidate technique, a learned adaptive exit (Ouro, arXiv 2510.25741, and
TRM's own halting head), which this run's ProsQA reading points to: the backbone has the answer
early and loses it by iterating on.
