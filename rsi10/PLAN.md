# RSI-10: the learner writes its frame. The registered test

Written on 2026-12-22 (KST), after the development recorded in
[`results/development/README.md`](results/development/README.md) and before any run of this plan. The code that runs
it is the code of the commit that adds this file; the runs are made from that commit. It answers instruction 44 of
`rsi6/OWNER_DIRECTIVE.md` ("after analysing why RSI-9 failed, attempt RSI-10") and the Owner's words of 20:22 KST
("attempt a leap beyond the range of human understanding; break through the limit"). The decision rules are those of
`rsi6/RESEARCH_PLAN.md`, section 14, as RSI-9 used them.

## What is tested

RSI-9's system rewrote every line it was made of and stopped growing after four days: its learner was full (31 slots)
and its author had learnt what it learns, and what was left lay in a frame it could not change and in a world close to
its floor (`rsi9/README.md`, "Why there was no take-off"). RSI-10 is RSI-9's system with two changes.

* **The frame is the system's.** A learner may hold up to 63 slots and 8 selectors, and a third sort of line, the
  *refiner*, which corrects the final prediction under a context its own program computes. How large the learner
  grows, how many selectors and refiners it has and what they compute, is written by the system in the same way as
  every other line: proposed by its author, settled in its council or tried, and taken only through its gates.
  More lines cost more computing, which every job pays from the same fixed amount.
* **The world has more to learn.** A waking sees 32 KB of a stream instead of 8, with four times the computing; an
  exam gives 48 KB of a kind and scores the next 16 KB.

**The claim under test is RSI-9's** (A1, B1, B2: a life of rewriting itself makes the system better at acquiring kinds
it never met and better at rewriting), with C1 (the recursion pays) and one new deciding reading:

* **G1, writing its frame pays.** A life that writes its frame acquires never-met kinds better than the same life in
  RSI-9's frame (the arm `fixed`, with the same author, record and world).

And the question of the Owner's instructions 41 and 44, asked in a form a test can answer:

* **T, take-off.** A take-off is growth that speeds up. T holds when the gain a day of the system over the last half of
  its life (days 32 to 64) is larger than over days 8 to 16, by the plan's two tests. RSI-9's gain a day fell from 0.062%
  (days 4 to 8) to 0.0075% (days 64 to 128).

## The runs (fixed)

All numbers are the defaults of `life.py` and `experiments/exams.py` at this commit; [`runs/registered.json`](runs/registered.json)
names seeds, days and pool. The runs are made on GitHub-hosted runners by `.github/workflows/rsi10-runs.yml`, started by pushing
this commit as the branch `rsi10/run-registered`. A job that fails for a reason outside the code is run again with the same
arguments. If the code fails, the run is void and the repair is recorded here before the next one.

**Lives.** Sixteen seeds (33 to 48), 64 days, four arms. All arms of a seed are awake in the same streams with the same
computing (5.2 modelled seconds a 32 KB stream, eight streams a day) and meet the same batches asleep (every day for eight
days, then every fourth day). They differ in who proposes and in the frame:

| Arm | Who writes and judges | Frame |
| --- | --- | --- |
| `self` | the learner of the day | its own, up to 63 slots, 8 selectors, 4 refiners |
| `fixed` | the learner of the day | RSI-9's: 31 slots, 4 selectors, no refiner |
| `frozen` | the learner of birth, for ever | its own |
| `hand` | nobody: hand-written variation of the record | its own |

**Exams, awake.** The 22 sealed kinds, one stream a kind: its four excerpts joined (64 KB). A job gets the first 48 KB
and the same computing as a waking stream in life, rewrites a copy of its learner in its frame, and the code length of
the last 16 KB is what counts. The jobs of a seed are interleaved on every stream in rotating order: `birth` and `birth+`;
`system self d`, `system fixed d`, `system frozen d` (d = 4, 8, 16, 32, 64), `system hand 64`, `system fixed 64+`,
`system frozen 64+`; `author last`, `author birth`, `author birth+` (one learner for all, `exams.BY_HAND`, and the record
of the next seed's `hand` life); `improver self d` (d = 0, 4, ..., 64), `improver fixed 64`, `improver frozen 64`,
`improver hand 64` (on `BY_HAND`). `+` marks a control with 1.25 times the computing. Every job writes in its arm's frame;
the swaps of the author write in the open frame.

**Exams, asleep** and **Others** are RSI-9's (`rsi9/PLAN.md`), on the long streams; a successor is scored on the whole of
each of the 22 streams.

**Repairs.** *The first run (GitHub run 51061961706, from commit `ddd0ddf`) is void.* Its sixty-four lives ended; all sixteen
exam jobs were stopped three to nine minutes in by the runners' shutdown, before any record was written. An awake exam
process holds about 5 GB (measured on the development streams with the lives of seeds 33 and 34), and each job ran three of
them beside the asleep exam, more than a runner's memory; the rehearsal's had come through. The repair is in the workflow
alone: at most two awake exam processes run at once. Nothing in the code of a life or an exam changes, so the next run's
lives are the same lives again. No record of an exam was made, and nobody saw a number of the sealed kinds. The next run is
made from the commit that adds this paragraph (branch `rsi10/run-registered2`).

## The readings (fixed; `experiments/reading.py`)

An advantage is 100 times the mean logarithm of the second side's code length over the first side's, in per cent.

| Reading | First | Second |
| --- | --- | --- |
| **A1** | `system self 64` | `birth` |
| **B1** | `author last` | `author birth` |
| **B2** | successors made asleep by the learner of the last day | those made by the learner of birth |
| **C1** | `system self 64` | `system frozen 64` |
| **G1** | `system self 64` | `system fixed 64` |
| C2 | `system self 64` | `system hand 64` |
| D1, D2 | what a doubling of its age adds to `improver self d`, `system self d` (slope on log2 d, days 4 to 64) | |
| D3, G2 | the same for the lead of `system self d` over `system frozen d`, over `system fixed d` | |
| E1, E2 | `improver self 64` | `improver hand 64`, `improver frozen 64` |
| **T** | gain a day of `system self` over days 32 to 64 | over days 8 to 16 |

**Decision rule** (RSI-9's). Every reading has two tests: over kinds (a kind's advantage, averaged over the sixteen lives,
the 22 kinds the items of a two-sided sign-flip test with 200,000 resamples) and over lives (a life's advantage averaged over
the kinds, the exact sign-flip test). A reading holds when its advantage is positive, its test over kinds, corrected by Holm's
procedure within its family, is at most 0.05, its test over lives is at most 0.05, and the first side's measured CPU is at most
1.15 times the second's; if the first side of A1, B1, B2, C1 or G1 used more, the reading is made against its control with
more computing instead.

**Families.** The deciding family holds A1, B1, B2, C1 and G1, the nine item-level tests of the protocols before RSI-9 and
the four deciding tests of each of RSI-9's two protocols: Holm over 22. C2, D1, D2, D3, E1, E2, G2 and T form the second family.
The sealed kinds are read for the third time; this is the seventh protocol of the family.

**Reported without a decision:** the level of every job; the steps from age to age; the size of the learners by day; how
well the author foresees another life's useful lines; the other compressors.

## What the system did not make itself

The language, the mixing and the refiners' maps, the procedure of a waking and a sleep, the gate, the most a frame may
hold, the amounts in `Wake`, `Sleep` and `Life`, the length of the streams and the rule that makes the mixers' learning
rate smaller for more than 31 slots were designed by the working session. What the system makes is every line of every
learner after birth, and with it how large its learner is and which refiners it has.

## Predictions

From the rehearsal (`results/development/README.md`, 4): four lives of 32 days, examined on the twelve gate kinds, so
the ranges are wide.

* A1 holds, +8 to +12%. B1 holds, +4.5 to +7.5%. B2 holds, +0.3 to +1.5%. C1 holds, +3 to +5.5%.
* **G1 is open, -0.5 to +1%, and more likely not to hold.** Without rewriting for the stream, a learner that wrote its
  frame was 4 to 5% ahead of the same life in RSI-9's frame in the rehearsal; but a waking of a larger learner affords fewer
  tries (16 against 40), and with rewriting the lead fell to +0.35% (2 of 4 lives).
* C2 and E1 are open (-1 to +1.5%). E2 holds (+4 to +7%). D1 and D2 hold (+0.2 to +0.7% a doubling). D3 and G2 are open
  (-0.5 to +0.4% a doubling).
* **T does not hold.** In the rehearsal the gain a day fell from +0.083% (days 4 to 8) to +0.035% (days 16 to 32). The learner
  that writes its frame reaches the new limit, 63 slots, on its eighth day, as RSI-9's reached 31 on its fourth.

## What will not be claimed

This is a small learner on streams of 32 to 64 KB, predicting the next bit; a lower code length is better prediction and
nothing else. The frame's limits are still a designer's (63, 8, 4), and so are the language and the procedure. One level is
tested, the last day against birth, so this is not gate R3 of Track R and is not called recursive self-improvement. **If T does
not hold there is no take-off, and the README says so**; if it holds, what it shows is growth that sped up within one life of
64 days in this world, nothing beyond it.
