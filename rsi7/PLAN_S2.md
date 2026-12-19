# RSI-7, S2: the blank start again, with one fix aimed at one diagnosed cause

Drafted on 2026-12-19 while the last loops of the registered test ([`PLAN.md`](PLAN.md)) were
still running: the records of every designed-start loop and of blank seeds 1 to 5 were complete,
the three loops of blank seed 6 were not. The fix and the runs below were fixed then; the summary of
the first protocol's loops was completed when seed 6 had finished, and nothing else was changed.
Committed with the 36 loop records, before the first protocol's panel or improver test was run. It
is the second protocol of a sequence for the blank start, so `rsi6/RESEARCH_PLAN.md`, section 14,
rule 2 governs it: one protocol came before it; its fix is aimed at a cause diagnosed from the
committed loop records; it changes neither the gate, the metric nor the held-out data; and its
reading counts the first protocol's comparisons in its family.

## What the first protocol's loops showed (from their records alone)

Monitor score on the train families after each generation (0 = no better than the initial guess,
lower is better; separable CMA-ES itself scores -3.070). Of the six blank rules of `PLAN.md`:

* **one never left its start.** Seed 1's blank rule makes problems worse (+0.984), and as an
  improver it never produced a successor that passed the gate: 0 of 8 generations adopted, in `rec`
  and in `fix_init` alike. Separable CMA-ES, searching from the same blank rule, reached -3.355.
* **three started slowly.** Seeds 2, 4 and 5 gained little or nothing in their first two to four
  generations (seed 4: +0.015, +0.015, -0.021, -0.122) and then climbed, each step larger than the
  one before; seeds 2 and 4 were still climbing at generation 8 (-2.579 and -2.430).
* two (seeds 3 and 6) climbed from the first generation and reached -3.309 and -3.328.

With one loop at an advantage of exactly zero, the exact sign-flip test over the six loops cannot
fall below 4/64 = 0.0625, so R1 of `PLAN.md` cannot hold for the blank start by its registered rule,
whatever the panel shows. That miss stands and is reported first.

The cause is in how a meta-step hands on its result. A blank rule whose recombination favours the
*worse* points moves its mean away from better rules. The step recommends that mean and nothing
else, so the gate refuses it, the rule and its improver stay as they were, and the next generation
repeats the same failure (seed 1: eight times). Yet every step evaluates 960 candidate rules, some
of them better than the incumbent; they are thrown away.

## The fix (one)

**A second chance** (`engine.meta_step(..., elite=4)`): the four candidates that scored best during
the search and the improver's mean are scored once more against the incumbent on fresh problems (16
of every family of the objective: 144 in the loop), and the best of the five is recommended to the
gate. The gate, its 1,800 problems and its level are unchanged. The extra cost is six evaluations of
a rule on those problems a generation, the same for every arm. A search that drifts the wrong way
then still hands on the best thing it saw; whether a rule that got on by such luck becomes a rule
that can search is what the runs ask.

Nothing else changes: the frame (171 numbers), the train families, the loop's settings. Without
`elite` a meta-step takes the registered code path (`rsi7/tests/test_core.py` checks that `elite=0`
returns the same vector; the C core's outputs were compared with those of commit e8a0e0b on this
machine and are identical).

## The runs (fixed)

Blank rules of **loop seeds 7 to 12** (seeds no run has used), eight generations, the second chance
in both arms: `rec` and `fix_init`.
`python -m rsi7.experiments.run_loops --start blank --seeds 7 8 9 10 11 12 --arms rec fix_init --generations 8 --elite 4`.
The hand-written improver's arm is not run again: the first protocol answered its question.

## The readings (fixed)

As in `PLAN.md`, on the same panel (problems, instances and seeds unchanged; a category's quality is
normalised by the best report among the rules of this protocol's panel file and the four hand-written
rules) and with the same improver test (objective, artifacts and test seeds unchanged; every improver
there gets the second chance too, its choice made on 16 problems of each of the test's seven families):

* **R1'**, the first half: the rule `rec` holds after generation 8 against its blank start, on the panel.
* **R2'**, the second half: the same two rules as improvers.
* Controls: **R3'** `rec` against `fix_init` after generation 8, on the panel; **R1b'** the `rec` rule
  against separable CMA-ES itself on the panel; **R2b'** the `rec` rule against separable CMA-ES as
  improvers.

**Decision rule**: that of `PLAN.md`, with the family that decides the hypothesis for the blank
start now four comparisons: R1 and R2 of the first protocol and R1' and R2' of this one (Holm's
correction over the four item-level tests), and the exact sign-flip test over the six new loops for
replication. The controls' family is {R3', R1b', R2b'}.
**The hypothesis holds for the blank start, by this protocol, when R1' and R2' both hold.**

## Predictions

All six blank rules leave their start. R1' and R2' hold. R3' holds: with the second chance the
frozen blank improver also advances, by what amounts to random search with selection, but slowly.
R1b' is open (two of the first protocol's loops were still climbing at generation 8). R2b' does not
hold: separable CMA-ES is a competent improver.

## What will not be claimed

A pass here is a pass of the second protocol, after the first protocol's loops were seen; both are
reported, the first one first. It is the bootstrap regime: the starting improver is a random rule.
`PLAN.md`'s designed start, where the starting improver is competent, is a different question with
its own answer.
