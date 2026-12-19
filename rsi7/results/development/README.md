# RSI-7: development record (2026-12-19)

Everything here was run before the registered test and decided its design. Development used loop
seeds 9001 and up, the nine train families, the two development families (Griewank, sharp ridge)
and the five development categories of `rsi7/kinds.py` (iris, sines, reacher, tardiness, growth).
**No learned rule was run on a sealed family or a sealed category.** The sealed categories were
built and timed with hand-written rules only; two of them were changed on that evidence before any
learned rule existed for them (the acrobot's torque limit raised from 1 to 4, because no
hand-written rule moved it at 1; the digits network fixed at 8 hidden units and batches of 128, for
its cost).

Runs that were cut short are listed as such. Numbers are from the outputs of the runs; where a
run's file is committed it is named.

## The first frame (147 numbers, one batch per meta-step)

**Pilot 1** (seed 9001; cut after 20 of its 48 steps; no file). One meta-step from the designed
starting rule, 32 candidates for 30 generations on one batch of 144 problems, the successor against
the start on 1,800 fresh problems (negative is better, at most -1):

| Improver | scale 0.05 | 0.1 | 0.2 | 0.4 |
| --- | --- | --- | --- | --- |
| the starting rule itself | -0.659 | -0.658 | -0.668 | -0.678 |
| separable CMA-ES | -0.656 | -0.651 | -0.663 | -0.677 |
| SNES | -0.655 | -0.672 | -0.674 | |
| hill climber | -0.665 | -0.688 | -0.673 | |
| OpenAI-ES, Adam step 0.3 | -0.527 | -0.646 | -0.672 | |
| OpenAI-ES, Adam step 0.1 | -0.178 | -0.349 | -0.640 | |

The first step is easy and tells improvers apart only where one is mis-tuned.

**Pilot 2** (seed 9101; [`pilot2/`](pilot2/)). Loops of eight generations from the designed start,
five arms. Mean score on the monitor's 540 train-family problems (log10 of the remaining gap; lower
is better; separable CMA-ES itself scores -3.641 there, SNES -2.662):

| Arm (who searches for the successor) | after generation 1 | 2 | 3 | 8 | adopted |
| --- | --- | --- | --- | --- | --- |
| `rec`, the current rule | -3.283 | -3.663 | -3.748 | -3.807 | 6 of 8 |
| `fix_init`, the starting rule | -3.283 | -3.648 | -3.722 | -3.749 | 4 of 8 |
| separable CMA-ES | -3.321 | -3.628 | -3.718 | -3.749 | 6 of 8 |
| SNES | -3.325 | -3.711 | -3.730 | -3.733 | 4 of 8 |
| hill climber | -2.989 | -3.422 | -3.607 | -3.749 | 5 of 8 |

Every arm passes separable CMA-ES within two or three generations and every arm stops near -3.75
to -3.81. Who searches for the successor matters at the start (the hill climber is slower) and not
after: the same finding as the repository's earlier lines, here at about ten seconds a generation.

**A long search** (seed 9201; cut after the first of four improvers; no file). One search of 240
generations with the starting rule as the fixed reference stopped gaining after about 60
generations (-0.671 at generation 30, -0.704 at 240). The cause was the objective, not the rule:
measured against a fixed reference, the squashed difference saturates once a candidate is well
ahead on most problems. A search has to be re-referenced to its incumbent, which the loop does.

**Pilot 3** (seed 9301; cut after 10 of 16 settings; no file). One more meta-step from the rule
`rec` held after generation 8 of pilot 2, successor against that rule on 3,600 fresh problems:

| Setting | the rule itself | separable CMA-ES |
| --- | --- | --- |
| one batch of 144, 30 generations, scale 0.2 | +0.006 | +0.006 |
| fresh problems every generation, same | -0.009 (p 0.25) | -0.021 (p 0.012) |
| one batch, scale 0.05 | +0.007 | +0.007 |
| fresh problems, scale 0.05 | +0.010 | +0.002 |
| one batch, 90 generations | -0.006 | -0.003 |

On one batch the search's own best looked two to three times better than its successor proved on
fresh problems (it fits the batch). Fresh problems every generation remove that; even so, a rule at
this point gains nothing measurable from a further step, by either improver. The frame is
saturated after about five generations.

**Transfer** (`heldout_dev_pilot2.json`). Rules of pilot 2 on the development panel. Share of the
achievable improvement reached, mean over the categories of a kind (analytic: mean score):

| Rule | analytic score | learning | control | scheduling | model fitting |
| --- | --- | --- | --- | --- | --- |
| designed starting rule | -0.669 | 0.935 | 0.980 | 0.989 | 0.999 |
| `rec` after 2 generations | -1.383 | 0.989 | 0.995 | 0.987 | 1.000 |
| `rec` after 8 generations | -1.528 | 0.982 | 0.996 | 0.982 | 1.000 |
| separable CMA-ES | -1.387 | 0.938 | 0.978 | 0.988 | 1.000 |
| SNES | -0.890 | 0.934 | 0.990 | 0.995 | 1.000 |
| hill climber | -0.627 | 0.856 | -0.112 | 0.923 | 0.997 |
| OpenAI-ES | -0.572 | 0.894 | 0.975 | 0.973 | 0.853 |

`rec` after 8 generations against separable CMA-ES, paired: advantage +0.033 (p 0.003): analytic
+0.109, learning +0.044, control +0.018, scheduling -0.005, model fitting 0.000.

## What was changed, and why

1. **Fresh problems every generation of a meta-step** (pilot 3), 72 a generation instead of one
   batch of 144.
2. **Three more inputs to the step-size network**: the problem's number of coordinates, the
   population size and the share of the budget spent. Every hand-written rule sets its constants
   from the first two; the learned rule could not see them. The rule is now 171 numbers.
3. **Dimensions up to 128** in the train families (they stopped at 32; the rule's own improvement
   problem has 171 and the sealed categories up to 610).
4. The family scales were calibrated again for the wider dimensions, with the same formula and
   the same two hand-written rules ([`../calibration.json`](../calibration.json)).

## The second frame (171 numbers, fresh problems; the frame of the registered test)

**Pilot 4** (seeds 9411 and 9412; [`pilot4_blank/`](pilot4_blank/), [`pilot4_designed/`](pilot4_designed/)).
Loops of six generations. Mean score on the monitor's train-family problems (separable CMA-ES itself:
-3.070; SNES -2.210):

| Start (its own score) | Arm | Seed | after generation 1 | 2 | 3 | 4 | 5 | 6 | adopted |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blank (-0.016) | `rec` | 9411 | -0.773 | -2.530 | -3.007 | -3.181 | -3.281 | -3.249 | 6 of 6 |
| | `fix_init` | 9411 | -0.773 | -1.504 | -1.986 | -2.452 | -2.701 | -2.836 | 6 of 6 |
| | separable CMA-ES | 9411 | -2.754 | -3.126 | -3.275 | -3.235 | -3.235 | -3.290 | 5 of 6 |
| blank (-0.085) | `rec` | 9412 | -0.856 | -2.120 | -2.916 | -3.172 | -3.234 | -3.303 | 6 of 6 |
| | `fix_init` | 9412 | -0.856 | -1.133 | -1.673 | -1.777 | -2.049 | -2.285 | 6 of 6 |
| | separable CMA-ES | 9412 | -2.836 | -3.125 | -3.250 | -3.293 | -3.262 | -3.262 | 5 of 6 |
| designed (-1.441) | `rec` | 9411 | -2.862 | -3.110 | -3.245 | -3.281 | -3.298 | -3.298 | 5 of 6 |
| | `fix_init` | 9411 | -2.862 | -3.171 | -3.250 | -3.250 | -3.250 | -3.315 | 4 of 6 |
| | separable CMA-ES | 9411 | -2.793 | -3.089 | -3.247 | -3.247 | -3.238 | -3.238 | 4 of 6 |
| designed (-1.441) | `rec` | 9412 | -2.707 | -3.036 | -3.262 | -3.268 | -3.336 | -3.317 | 6 of 6 |
| | `fix_init` | 9412 | -2.707 | -3.065 | -3.240 | -3.251 | -3.251 | -3.344 | 5 of 6 |
| | separable CMA-ES | 9412 | -2.650 | -3.018 | -3.250 | -3.240 | -3.297 | -3.403 | 6 of 6 |

From a blank-slate rule the recursive arm's second step is much larger than the frozen improver's
(score gained at generation 2: -1.84 and -1.20 against -0.78 and -0.29), it passes separable CMA-ES
by generation 4, and it ends where the hand-written improver ends, which gets there sooner. From
the designed start the three arms are level. This is what `rsi7/PLAN.md`, section 4, predicts of
the registered test.

The same records were used to dry-run the pipeline of the registered test (the panel reader, the
improver test and the reading) on the development panel and the train families; the dry run's
numbers decide nothing and are not kept.

## The extended frame (development check for S1)

One structural proposal by a language model (`rsi7/PLAN_S1.md`): one more direction to sample
along, two more numbers. Checked once on development material before its plan was committed
([`s1_check/`](s1_check/), loop seed 9511): carried into the extended frame, the rule of pilot 4
(designed start, seed 9411, generation 6) scores -3.402 on the monitor's train families and -1.290
on its development families where it scored -3.298 and -1.169; after four more generations
-3.415 and -1.243, against -3.359 and -1.193 for four more generations in the first frame.
