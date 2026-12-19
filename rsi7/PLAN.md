# RSI-7: the registered test, fixed before its runs

Written on 2026-12-19, after the development recorded in [`results/development/`](results/development/README.md)
and before any run named here. Under instruction 37 of [`rsi6/OWNER_DIRECTIVE.md`](../rsi6/OWNER_DIRECTIVE.md).
The decision rules follow [`rsi6/RESEARCH_PLAN.md`](../rsi6/RESEARCH_PLAN.md), section 14.

## 1. What is tested

The repository's hypothesis, unchanged:

> A system that modifies its own capability-acquisition mechanism, and adopts only independently
> validated modifications, becomes better at acquiring capabilities in kinds of environment it has
> never met, at matched compute; and the modified mechanism is also better at producing the next
> modification.

In RSI-7 the capability-acquisition mechanism is a **search rule**: a procedure that, for any
problem given as a black box over a vector of numbers with an initial guess and a typical scale,
proposes points, is told their values, and recommends a point. A learned rule is 171 numbers
(`rsi7/core/srs.c`). The problem "find a better rule" is itself such a black box, so a rule can be
run on its own numbers: the acquisition mechanism and the improver are one object.

## 2. The loops (fixed)

`python -m rsi7.experiments.run_loops`, configuration `rsi7/loop.py:Config` as committed with this
plan: a meta-step is 32 candidates for 30 generations from the incumbent at scale 0.2; every
generation scores the candidates and the incumbent on 72 fresh problems (8 of each of the nine train
families: sphere, ellipsoid, rotated ellipsoid, Rosenbrock, Rastrigin, Ackley, step ellipsoid, noisy
ellipsoid, different powers; dimensions 2 to 128, populations 8 to 32, 20 or 50 generations); the
improver's recommended mean is adopted only if it beats the incumbent on 1,800 further fresh
problems (two-sided sign-flip test at 0.05, in the family-scaled units of `engine.utility`).

* **Loop seeds 1 to 6**, eight generations each. A seed fixes every batch, every validation set
  and every search seed, the same for all arms.
* **Two starts.** *Designed*: the hand-designed starting rule (`engine.theta_init`), the same for
  every seed. *Blank*: a rule whose 171 numbers are drawn at random from the loop seed
  (`engine.theta_blank`); nothing in it is designed.
* **Three arms**, which differ only in who searches for the successor: `rec` (the current rule),
  `fix_init` (the starting rule, never replaced), `hand:sepcma` (separable CMA-ES with its standard
  constants).

All arms spend the same number of evaluations by construction; CPU-seconds are recorded for each.
36 loops in all.

## 3. The readings (fixed)

**Panel.** Kinds of problem no rule was improved on and no learned rule has been run on:
eight analytic families (bent cigar, discus, Schaffer F7, Weierstrass, Levy, attractive sector,
Gallagher, Zakharov; 60 problems each) and seventeen categories of `rsi7/kinds.py` in four kinds,
eight instances each: *learning* (digits, wine, breast cancer, diabetes, Mackey-Glass, Lorenz),
*control* (pendulum, cart-pole, acrobot), *scheduling and assignment* (flow shop, quadratic
assignment, max-cut, multidimensional knapsack), *fitting scientific models* (driven oscillator,
Lotka-Volterra, epidemic, pharmacokinetics). `python -m rsi7.experiments.heldout --panel sealed`,
read by `rsi7/experiments/read.py`: paired advantages per instance, the statistic the mean over the
five kinds of the mean over a kind's categories. A sealed analytic family's scale is the calibration
formula applied to the two hand-written rules on the reading's own problems; no learned rule enters
it.

For each start separately:

* **R1, the first half.** The rule the `rec` arm holds after generation 8 against its starting
  rule, on the panel, same instances, seeds and budgets.
* **R2, the second half** (a process test in the sense of arXiv 2610.27610: earlier and later
  procedures, identical starting artifacts, matched budget). The rule the `rec` arm holds after
  generation 8 against its starting rule, *as improvers*: each runs one meta-step from the same
  artifact, with the same fresh batches and search seed, and the outcome is the successor against the
  artifact on 2,800 fresh problems. Artifacts: the designed starting rule and a blank rule (seed
  1001, no loop's start). Objective: seven of the eight sealed analytic families (Weierstrass is
  left out of this test for its cost: twelve cosines a coordinate), so that an improver is scored
  on improving a rule for kinds none of them was improved on. Two test seeds per artifact
  (`python -m rsi7.experiments.improver_test --objective sealed --seeds 1 2`).
* **Controls.** R3: `rec` against `fix_init` after generation 8, on the panel (does replacing the
  improver matter for where the loop ends?), and on the monitor's problems after generation 3
  (does it matter for how fast it gets there?). R4: the same against `hand:sepcma` (does the
  recursion beat a hand-written improver at equal compute?). R1b: the `rec` rule after generation
  8 against separable CMA-ES itself on the panel (is the rule the system made better than the best
  hand-written rule here?). R2b: the `rec` rule after generation 8 against separable CMA-ES, as
  improvers, in R2's test.

**Decision rule.** A reading *holds* when both of these hold:

1. the paired sign-flip test over items is significant at 0.05 two-sided after Holm's correction
   within its family, with the sign claimed. Items: for the panel and for the monitor, a problem
   instance's advantage averaged over the six loops; for R2 and R2b, one (loop, artifact, test seed)
   triple. Families: {R1, R2}
   decide the hypothesis for a start; {R3 panel, R3 generation 3, R4 panel, R4 generation 3, R1b,
   R2b} are the controls of a start;
2. replication over loops: the exact sign-flip test of the six per-loop means is significant at
   0.05 two-sided (with six loops: all six of one sign, or five with a small exception).

**The hypothesis holds for a start when R1 and R2 both hold.** The controls say what kind of
result that is: if R3 does not hold, replacing the improver was not what carried the loop; if R4
and R2b do not hold, the system's own improver is not better than a hand-written one, and the
result is self-sufficiency, not superiority.

## 4. Predictions, written before the runs

From the development runs (other seeds, the train and development families only):

* Designed start: R1 holds. **R2 is not expected to hold**: once a rule is a competent search rule,
  who searches for the successor made no visible difference in development, and every arm stopped
  improving after about five generations. R3, R4 and R2b are expected not to hold.
* Blank start: R1 and R2 are expected to hold (a random rule is a poor improver; one development
  seed showed the recursive arm's second step several times larger than the frozen improver's).
  R3 is expected to hold after generation 3 and to be small after generation 8. R4 and R2b are
  expected not to hold: separable CMA-ES is a competent improver from the first step.
* R1b is open: in development the rules beat separable CMA-ES on the analytic development families
  and slightly on the development categories; the sealed categories are harder and larger (up to
  610 dimensions against at most 128 in the train families).

## 5. What will not be claimed, whatever comes out

* A pass is a pass for this rule class, these train families and eight generations. The development
  runs showed the loop stops improving after about five generations: nothing here is unbounded
  self-improvement, and nothing here is evidence about artificial general intelligence.
* "Kinds it has never met" means the panel above: problems that can be posed as scoring a vector
  of numbers. Language, perception and open-ended tasks are outside it.
* If a blank rule cannot improve itself at all (it selects the wrong way), its loop stays at the
  start in both `rec` and `fix_init`; such loops count as they come out.

## 6. Order of work

1. This plan, the code and the tests are committed.
2. The 36 loops run; their records are committed before the panel or the improver test is run.
3. The panel and the improver test run once; the reading is written by `rsi7/experiments/reading.py`
   from the committed records; `rsi7/README.md` reports it, misses first.
