# RSI-7, S1: one structural proposal, fixed before its runs

Written on 2026-12-19, while the loops of the registered test ([`PLAN.md`](PLAN.md)) were running and
before any of their rules had been read on the panel. It is an addendum: nothing in `PLAN.md`
changes, and the registered test runs from a separate checkout of its own commit.

## Why

Development showed, and `PLAN.md` predicts, that the loop stops improving after about five
generations whoever searches for the successor: the frame (171 numbers that set recombination
weights and one step size per coordinate) is exhausted. S1 asks the next question once: **does a
change of the frame move the level the loop reaches, beyond what more generations in the old frame
give?**

## The proposal, and who made it

Proposed by a language model (the working session), not by the system: in Track R's terms a
designer intervention, recorded as such. The loop itself is unchanged and calls no language model.

*Extended frame* (`LEARNED2` in `rsi7/core/srs.c`; 173 numbers). Beside every coordinate's own step
size, a rule samples along one more direction: the direction its mean has been moving in (the path
at the slowest of its three time scales, normalized), with a gain `exp(u0 + u1 log s)`, where `s` is
the squared length of that path over what it would be if the moves were unrelated. `u0` and `u1` are
the two new numbers, searched like the others. The spread that the step-size network sees is
corrected for the added direction. The idea is the rank-one update of CMA-ES (Hansen and
Ostermeier 2001): a rule in the first frame cannot follow a valley that lies across the
coordinates; with one direction it can.

A rule of the first frame is carried over with `u0 = u1 = 0` (`engine.extend`): a gain of 1,
whatever the path. That is not the same rule in a larger frame; it already behaves differently.

The first frame's behaviour is unchanged by the code of the extension: on this machine the
registered commit and the commit of this plan give bit-identical scores for the designed starting
rule, a blank rule, separable CMA-ES, SNES and a meta-step (checked before this plan was committed).

## Development check (one seed, development material only)

From the rule `rec` held after generation 6 of pilot 4 (designed start, seed 9411), loop seed 9511,
four more generations ([`results/development/s1_check/`](results/development/s1_check/)). Monitor
scores, train families / development families (lower is better):

| | at the start | after 4 generations | adopted |
| --- | --- | --- | --- |
| the same frame | -3.298 / -1.169 | -3.359 / -1.193 | 2 of 4 |
| the extended frame | -3.402 / -1.290 | -3.415 / -1.243 | 1 of 4 |

Carrying the rule over already moves it by about a tenth; the search then adds little in four
generations. One seed.

## The runs (fixed)

For each loop seed s = 1 to 6 of the registered test, from the rule its designed-start `rec` arm
holds after generation 8:

* **base**: six more generations of `rec` in the first frame, loop seed 100 + s;
* **ext**: the rule carried into the extended frame, then six generations of `rec` there, the same
  loop seed (the same batches, validation sets and search seeds).

`python -m rsi7.experiments.continue_loops`, configuration `loop.Config` as in `PLAN.md`.

## The readings (fixed)

On the panel of `PLAN.md` (the same instances and seeds), by its decision rule (item-level
sign-flip test with Holm's correction within {S1a, S1b}; exact sign-flip test over the six loops):

* **S1a.** `ext` against `base` after their six generations: does the structural change lift the
  level, at equal further compute?
* **S1b.** `ext` after its six generations against separable CMA-ES itself.

Reported beside them: the carried-over rule before any search against the rule it came from (how
much of S1a is the carry-over itself), and every kind's own number.

This is the panel's second reading. No rule read here was chosen by the panel; the proposal was
made, and this plan committed, before the panel's first reading existed.

## Predictions

S1a is expected to hold with a small advantage, most of it on the analytic families with a valley
across the coordinates (bent cigar, Zakharov, attractive sector) and little on scheduling and model
fitting. S1b is expected to hold if R1b of the registered test holds.

## What will not be claimed

One structural step by an outside proposer is not self-improvement of the system, and not evidence
that such steps keep paying. It shows where the ceiling of the registered test comes from, and what
kind of change moves it.
