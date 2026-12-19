# RSI-7: a search rule that searches for its own successor

Opened on 2026-12-19 by instruction 37 of [`rsi6/OWNER_DIRECTIVE.md`](../rsi6/OWNER_DIRECTIVE.md).
RSI-7 tests the repository's hypothesis in a setting built so that the question can actually be
asked: one interface for every problem, a mechanism that is its own improver, and evaluations fast
enough (about 7,000 runs a second on two CPU cores) that a change of the improver is measured on
thousands of paired problems instead of a few dozen noisy outcomes.

## The result in brief (misses first)

Three protocols ran on 2026-12-19, each fixed and committed before its runs. Every number below is
in the tables of the folder named, written by code from the records.

1. **The registered test** ([`PLAN.md`](PLAN.md), [`results/registered/`](results/registered/README.md)):
   **by the plan's rule the hypothesis holds for neither start.**
   * *From a designed rule* the first half holds and the second does not. After eight generations
     of improving itself the rule beats its starting rule on the sealed panel (advantage +0.188,
     6 of 6 loops) and separable CMA-ES itself (+0.118, 6 of 6 loops, positive in each of the five
     kinds of problem). As an improver it is slightly *worse* than the rule it came from (-0.008,
     6 of 6 loops). Who did the searching made no difference: the recursive arm, the frozen starting
     rule and separable CMA-ES took the rule to the same level (-3.340, -3.308 and -3.331 on the
     monitor, where separable CMA-ES itself scores -3.070), and after the third generation no arm
     gained more than 0.06 a generation on average over its loops (the first generation gained 1.25).
   * *From blank rules* both halves are large in five loops of six (first half +0.733, second half
     +0.409) and the sixth blank rule never produced a successor that passed the gate (0 of 8
     generations), so the exact test over six loops gives 0.0625 and neither half holds. A
     hand-written improver takes a blank rule to the level of separable CMA-ES itself in two
     generations and to the level of the other loops in about four. The recursive arm came to
     within 0.1 of that level in three loops of six within eight generations, was still climbing
     in two and never started in one; it is ahead of the frozen blank rule.
2. **S2** ([`PLAN_S2.md`](PLAN_S2.md), [`results/s2/`](results/s2/README.md)), a second protocol
   for the blank start with one fix aimed at the diagnosed cause (a meta-step may hand on one of
   the four best candidates it saw instead of its mean), on six new loop seeds: **both halves
   hold**, with the first protocol's tests counted in the family. All six blank rules left their
   start in the first generation; after eight each beats its start (+1.043), is a better improver
   than its start (+0.149) and beats separable CMA-ES itself on the sealed panel (+0.113, positive
   in each kind). The fix carries much of the start, the final rule is no better an improver than
   separable CMA-ES, and the loops level off where the others did.
3. **S1** ([`PLAN_S1.md`](PLAN_S1.md), [`results/s1/`](results/s1/README.md)), one structural
   proposal from outside the loop (one more direction to sample along): **does not hold.** In the
   extended frame the loop went on gaining on the families it is improved on (-3.522 against
   -3.347 on the monitor after six more generations); on the sealed panel the extended rule is no
   better than the same-frame rule (-0.006, p 0.33).

![The course of the loops](results/course.png)

The course of the loops: the score of the rule a loop holds after each generation on the monitor's
problems of the train families (mean log10 of the remaining gap; lower is better). Thin lines are
single loops, thick lines their means over six loops; the dotted line is separable CMA-ES itself.
(a) From a designed rule the three arms level off together. (b) From blank rules the recursive arm
(`rec`) leaves the frozen blank rule (`fix_init`) behind, the hand-written improver is far ahead of
both, and one blank rule is never replaced. (c) Blank rules of six new seeds with the second chance
of S2: every loop leaves its start and the recursive arm reaches the level of (a).

**What the three add up to.** Through one interface, a rule that searches for its own successor
gets from a random rule, or from a simple designed one, to a rule that beats a standard
hand-written method on kinds of problem it never met. The loop feeds on itself only while the
improver is the bottleneck: a blank rule's first steps make it a better improver, and in two
loops of panel b its gains grew from generation to generation. Once the rule is a competent search
rule the recursion adds nothing that a fixed competent improver would not add, and every arm stops at the
same level, set by the frame (what the 171 numbers can express), within eight generations. The
one attempt to move that level from outside raised the score on the train families and not on
unseen kinds. Nothing here improves without bound.

## What it is

**One interface.** A problem is a black box `f: R^d -> R` (lower is better), an initial guess and a
typical scale. Training a small network, tuning a controller, ordering jobs through sort keys and
fitting the parameters of a differential equation are all posed this way (`rsi7/kinds.py`).

**A search rule** proposes a population of points, is told their values and keeps a mean it would
recommend. The learned rule (`rsi7/core/srs.c`) is 171 numbers: a small network turns each
point's rank and standardized value into a recombination weight, and a second one turns, for every
coordinate, the paths of the mean and of the spread at three time scales, a clock, the success
rate, the problem's size and the share of the budget spent into two step sizes. Everything it sees
is scale-free. Its form follows the learned evolution strategy of Lange et al. (arXiv 2211.11260),
with a per-member network in place of attention and four more inputs.

**The rule is its own improver.** "Find a better rule" is a black box over 171 numbers, so
`engine.meta_step(improver, theta, ...)` runs any rule on it: the rule itself, a frozen earlier
rule, or a hand-written one. Nothing else proposes changes; no language model is called. Lange et
al. showed that such self-referential training is feasible (their section 7); here it is the object
of the hypothesis, with the controls the hypothesis needs.

**A loop** (`rsi7/loop.py`): every generation, one meta-step (32 candidates for 30 generations, each
scored against the incumbent on 72 fresh problems) and an adoption gate on 1,800 further problems.
A generation takes about ten seconds.

**Hand-written rules** in the same code, with their standard constants: separable CMA-ES
(Ros and Hansen 2008), SNES (Schaul et al. 2011), OpenAI-ES (Salimans et al. 2017) and a (1+λ) hill
climber with the one-fifth rule. Full CMA-ES is not implemented; on small problems whose valleys lie
across the coordinates it would be expected to beat every rule here.

## The three protocols

### The registered test

Six loop seeds, two starts (the designed rule; a blank rule of the loop's seed), three arms, eight
generations: 36 loops. Arms: `rec` (the current rule searches for its successor), `fix_init` (the
starting rule searches, and is never replaced as the improver), `hand:sepcma` (separable CMA-ES
searches). Every arm of a seed sees the same problems, validation sets and search seeds and makes
the same number of evaluations; a loop took 167 to 172 CPU-seconds in every arm.

The sealed panel, read once by this test: 8 analytic families (bent cigar, discus, Schaffer F7,
Weierstrass, Levy, attractive sector, Gallagher, Zakharov; 60 problems each) and 17 categories in
four kinds (8 instances each): *learning* (small networks on digits, wine, breast cancer and
diabetes data; one-step prediction of the Mackey-Glass and Lorenz series), *control* (pendulum,
cart-pole, acrobot), *combinatorial* (flow shop, quadratic assignment, max-cut, knapsack, through
sort keys) and *model fitting* (the parameters of an oscillator, Lotka-Volterra, an epidemic and a
drug's kinetics). No rule was improved on any of them.

| Reading (advantage; positive favours the first rule named) | designed start | blank start |
| --- | --- | --- |
| R1, first half: the rule after generation 8 against its start, on the panel | **+0.188, holds** (6 of 6 loops) | +0.733, does not hold (5 of 6; exact p 0.0625) |
| R2, second half: the same two rules as improvers | -0.0082, does not hold (0 of 6) | +0.409, does not hold (5 of 6; exact p 0.0625) |
| R3: `rec` against `fix_init`, generation 8, panel | +0.0045 (p 0.09; 3 of 6) | +0.319 (5 of 6) |
| R4: `rec` against the hand-written improver, generation 8, panel | +0.0081 (5 of 6; exact p 0.0625) | -0.284 (1 of 6) |
| R1b: the rule after generation 8 against separable CMA-ES itself, panel | **+0.118, holds** (6 of 6) | -0.188 (3 of 6) |
| R2b: the rule after generation 8 against separable CMA-ES, as improvers | -0.0038 (1 of 6) | -0.220 (1 of 6) |

By kind, from the designed start: against its start the rule gains +0.687 on the analytic
families, +0.100 combinatorial, +0.088 control, +0.059 learning, +0.009 model fitting; against
separable CMA-ES itself +0.395, +0.048, +0.085, +0.038 and +0.021. The gain is largest where the
problems resemble the train families and small, though of one sign, elsewhere.

Predictions written before the runs: for the designed start all were met (R1 holds; R2, R3, R4 and
R2b do not). For the blank start R1, R2 and the early R3 were expected to hold and did not by the
rule; a blank rule that cannot take its first step was not foreseen.

### S2: the blank start again

The stuck loop shows how a meta-step loses what it finds. A blank rule whose recombination favours
the worse points moves its mean away from better rules; the step recommended that mean and nothing
else, the gate refused it, and the next generation repeated the failure, while each step evaluated
960 candidates, some of them better than the incumbent. S2 changes that one thing, for every arm:
the four best candidates of a step and its mean are scored once more on fresh problems and the
best of the five goes to the unchanged gate.

| Reading, blank rules of loop seeds 7 to 12 | advantage | loops | holds |
| --- | --- | --- | --- |
| R1': the rule after generation 8 against its blank start, on the panel | +1.043 | 6 of 6 | **yes** |
| R2': the same two rules as improvers | +0.149 | 6 of 6 | **yes** |
| R3': `rec` against `fix_init`, generation 8, panel | +0.064 | 6 of 6 | **yes** |
| R1b': the rule against separable CMA-ES itself, panel | +0.113 | 6 of 6 | **yes** |
| R2b': the rule against separable CMA-ES, as improvers | -0.0041 | 1 of 6 | no |

The family that decides the blank start holds four item-level tests (R1 and R2 of the first
protocol, R1' and R2'); all four have Holm-adjusted p of 0.0002. What the pass does not say is in
[`results/s2/README.md`](results/s2/README.md): it is a second protocol; with the second chance
the frozen blank rule climbs too (-3.011 on the monitor against -3.333 for the recursive arm), and
most adopted steps were one of the four best candidates, not the improver's mean.

### S1: a change of the frame, proposed from outside

Every loop of the registered test stopped at the same level, whoever searched. S1 asks whether the
level belongs to the frame. The working session (a language model; recorded as a designer
intervention, not as a step of the system) proposed one extension: besides the diagonal Gaussian,
sample along the slow path of the mean, with a gain of two new numbers the search can set (the
rank-one idea of CMA-ES). From each designed-start rule after generation 8, six more generations in
the same frame (`base`) and in the extended frame (`ext`).

On the train families the extended loops went on gaining (monitor -3.522 against -3.347; every
extended loop below every same-frame loop) and six more generations in the same frame changed
nothing. On the sealed panel `ext` against `base` is -0.006 (p 0.33; 1 of 6 loops positive):
better on bent cigar, Schaffer F7 and Weierstrass, worse on attractive sector, Zakharov and
Lotka-Volterra fitting. The prediction (a small advantage, most of it on families with a valley
across the coordinates) was wrong. The gate validates a step on fresh problems of the train
families, so it adopted steps that were real there and did not carry further.

## What follows for the hypothesis

* The first half was measured three times on the sealed panel (designed start, and blank start
  under S2; the blank start of the first protocol in five loops of six): a rule improved by this
  loop is better on kinds of problem it never met, at matched compute, than its start and than
  separable CMA-ES.
* The second half holds only far from competence. A blank rule becomes a better improver by
  improving itself; a competent rule does not, and a hand-written improver is as good or better
  at every stage. Improving at solving problems of the train families is not the same as
  improving at the meta-problem, which no step of the loop is selected for.
* The level the loops reach is the frame's. Moving it took a proposal from outside, and that
  proposal's gain stayed on the train families. For this line the open problems are therefore
  (1) a source of structural proposals that is part of the system, and (2) a gate that validates
  on kinds the search did not see, without spending the sealed panel. With a loop of three
  CPU-minutes, both can be tested on thousands of paired problems.

## What it is and is not

* It is a registered test of both halves of the hypothesis through one interface, on kinds of
  problem that differ in substance, with the improver's compute matched by construction and
  measured. By its own rule it did not pass; the pass of S2 is a second protocol's.
* It is bounded. The loop stops improving after five to eight generations in this frame; nothing
  here is open-ended or self-accelerating beyond the first steps from a blank rule, and nothing
  here is evidence about artificial general intelligence.
* "Kinds it has never met" are problems that can be scored as a vector of numbers. The categories
  are small: networks of a few hundred to 610 weights, three classic control tasks, scheduling and
  assignment instances of 12 to 80 items, differential equations with three or four parameters.
* The rule's form, its inputs, the train families and the loop's settings are its designer's
  (`results/development/README.md` records what was tried and changed before the test). What the
  system finds is the 171 numbers.
* The budgets are short (8 to 32 points a generation, 20 to 50 generations), the regime in which
  learned rules are known to do well.

## Reproduce

Python 3.13, NumPy 2.5.3, scikit-learn 1.9.1 (for the data sets it ships) and a C compiler.

```bash
export PYTHONPATH=$PWD
python -m unittest rsi7.tests.test_core                      # 19 tests, a few seconds

# the registered test (rsi7/PLAN.md), from a checkout of its commit e8a0e0b; about 55 minutes on two cores
R=out/rsi7_registered
python -m rsi7.experiments.run_loops --out $R/loops_designed --seeds 1 2 3 4 5 6 --start designed \
    --arms rec fix_init hand:sepcma --generations 8
python -m rsi7.experiments.run_loops --out $R/loops_blank --seeds 1 2 3 4 5 6 --start blank \
    --arms rec fix_init hand:sepcma --generations 8

# its panel and improver test, then S2 and S1, each from the checkout of its commit (e8a0e0b, 09f9638,
# c0074da), two processes at a time; about 90 minutes on two cores
python rsi7/results/run_queue.py out CHECKOUTS

python -m rsi7.experiments.reading --root $R --seeds 1 2 3 4 5 6 --generations 8 --out $R/reading.json
python -m rsi7.experiments.reading_s2 --root out/rsi7_s2 --first $R/reading.json --seeds 7 8 9 10 11 12 --out out/rsi7_s2/reading_s2.json
python -m rsi7.experiments.reading_s1 --panel "out/rsi7_s1/panel_*.json" --loops out/rsi7_s1 --seeds 1 2 3 4 5 6 --out out/rsi7_s1/reading_s1.json
python -m rsi7.experiments.tables $R/reading.json            # the tables of results/registered/README.md
```

A run depends on its arguments only, not on the number of threads. Across machines a different
compiler or C library can change the last bit of a logarithm, and a search amplifies that, so the
committed records repeat exactly only where they were made; elsewhere a run is a replication.

## Layout

```
PLAN.md                 the registered test, fixed before its runs
PLAN_S1.md              one structural proposal, fixed before its runs
PLAN_S2.md              the blank start again with one fix, fixed before the first protocol's panel was read
core/srs.c              the rules (learned, extended, four hand-written), the analytic families, the runs
engine.py               the interface from Python: rules, problems, meta_step
loop.py                 the loop and its arms; the adoption gate
kinds.py                held-out categories: learning, control, scheduling and assignment, model fitting
stats.py                paired sign-flip tests and Holm's correction (rsi6/RESEARCH_PLAN.md, section 14)
experiments/            drivers (run_loops, continue_loops, heldout, improver_test), readings, tables, the figure
results/development/    what was tried before the test
results/registered/     the records and the reading of the registered test
results/s1/, results/s2/  the records and the readings of S1 and S2
results/run_queue.py    the commands as they were run; queue_log.txt: when each job ran
results/course.png      the figure above (experiments/plot_course.py)
tests/test_core.py
```
