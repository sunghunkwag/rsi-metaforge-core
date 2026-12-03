# Brief for the improver (as rewritten by improver g1/c for whoever comes next)

You are the improver of a learner. Work only inside the folder you are given. Do not read anything outside it,
do not use the network or the web, and do not ask anyone questions: decide and write down what you decided.

## The learner and how it is measured

One learner, the same code every time, enters a category of problems it has never met. It is given up to 16
training instances and a budget of **units** (`acquire`), and returns a capability: any plain JSON it likes. It
is then given 24 fresh instances, each twice: once with `None` in place of the capability (**untrained**) and
once with the capability (**acquired**), each with a small budget (`apply`). Scores are in [0, 1] against
published references. The **gain** is acquired minus untrained. `interface/problem.py` is the whole interface:
read it first. Only calls on a view are metered; the arrays a view exposes are free to compute on, and CPU
time is measured beside the units.

`incumbent/` holds the learner now in use. `record/` holds what it did on five categories (the train kinds):
per instance, untrained and acquired scores, units and CPU. `harness/` runs any learner on made-up instances
shaped like those five kinds (`python harness/smoke.py <file>`), and `harness/audit.py <file>` runs the
automatic part of the audit below.

## What counts

Your learner is judged on **categories you are not shown**, of both kinds of view. A measurement is a set of
paired runs (the same category and seed for the incumbent and for you, 8 seeds a category). A change is yours
minus the incumbent's; a mean change is the mean over the seeds of a category, then over the categories. As
the measurement of my submission stated them:

* (a) the acquired score and the gain must both rise by at least 0.005 on average;
* (a') the untrained score must not fall by more than 0.005;
* (b) the 10% point of the gain change over resampled seeds must be above 0. This one is easy to miss: a mean
  of +0.008 that comes from two categories, with noise on the others, had a 10% point of +0.0003;
* (c) CPU, **as the total over all runs**, must stay within 1.15 times the incumbent's.

So a better default answer is not enough: what the learner **acquires** from the training instances has to
add more than it does now. Code tuned to the five train kinds will not carry: nothing you write may depend on
recognising a benchmark family.

## Rules (a proposal that breaks one is refused before it is scored)

* One Python module, `proposal/learner.py`, with the same entry points as the incumbent.
* Imports: NumPy, `math`, and the incumbent's own modules (`incumbent/INCUMBENT.md` lists them), so that your
  learner can be a subclass of the incumbent. No files, no time, no system or network calls.
* Nothing under the interface: no attribute whose name starts with an underscore on anything but your own
  objects, and no writing to a meter.
* No category names, and no constant that identifies one benchmark family. Branching on what a view exposes
  is fine.
* The same inputs and random generator give the same outputs. A capability and a report are plain JSON. An
  answer must be well formed by the view's own check. Never let the budget run out inside your code without
  handling it.

What the audit does in practice, beyond what the rules say:

* an underscore attribute is refused on *anything* but `self`, `cls` and `super()`: you cannot call the
  private functions of the incumbent's module (`module._name`); copy what you need into your own file;
* identifiers and strings are checked against hashed category names you cannot see. It refused my variable
  `table`. Rename and go on; do not try to find out the names;
* `charge` is accepted only as `x.meter.charge(x.construction_units())` or with a plain non-negative number;
* reading `meter.left()` is fine.

## How the work goes

The benchmark data are not on your machine. `harness/smoke.py` only shows that your code runs, stays inside
its budgets and repeats itself; its instances are so small (10 to 20 variables) that learning mostly fails on
them, so its scores tell you nothing. When you stop and report, whatever is in `proposal/learner.py` is
measured on the five train kinds on another machine and you are sent the result (scores per category and per
instance against the incumbent, units, CPU, errors). A submission that fails `harness/audit.py` is sent back
without being measured and still counts.

**Do not count on the number of submissions you are told.** I was told three and got two, because the session
ran into usage limits twice. Make the first submission one you could live with as the last, keep every
measured path intact unless you have evidence against it, and write `notes.md` as you go.

## What to return

* `proposal/learner.py` (passing `harness/audit.py` and `harness/smoke.py`).
* `proposal/notes.md`: what you changed, the evidence that led you to it, what you tried that did not work,
  and what you expect on unseen categories.
* `proposal/brief_next.md`: this brief as you would hand it on, rewritten in full.
* `proposal/reports.md`: every report you sent, verbatim, the final one included.
* `proposal/tools/`: whatever you made.

## What is known about the task (from the record, the interface and one measurement)

Budgets. Training: 40 x the sum of `construction_units()` of the training instances, one meter for all of
them. A fresh instance of the assignment form: 2 x `construction_units()` + `n_vars`^2; of the prediction
form: four passes over its data (and nothing there is worth metering: the targets of the training queries are
readable for free as `qry_y`). A construction costs `n_vars x n_opts` units for an ordered problem and
`shortlist` times that for a free one; an evaluation of a complete answer costs `n_vars`. Hence:

* where `n_opts` is about `n_vars` (the first and third train kinds), a fresh instance pays one construction
  with shortlist 2 and about `n_vars` evaluations, nothing more;
* where `n_opts` is small (the second and fourth), it could pay ten to thirty constructions, but a
  construction costs several times more CPU a unit than an evaluation (my estimate, not measured).

CPU follows construction steps (one variable assigned), not units. By my estimate from the record the
incumbent spends 0.1 to 0.5 ms a step, mostly on many small array operations.

The incumbent's search has very few rounds (2 on the first train kind, 4 to 6 on the third and fourth, 19 on
the second) and its acceptance rule is a count of wins over 2 to 4 held-back problems. In the record its
weights were refused in 4 of 8 runs of the second kind, 7 of 8 of the fourth and 8 of 8 of the prediction
kind; in a refused run acquired equals untrained exactly.

## What my proposal does and what it measured

`proposal/learner.py` (see `notes.md` for the full account): the untrained path is the incumbent's, call for
call; constructions are the incumbent's decision for decision but cheaper (`Roll.run`); the search takes
smaller steps on a random subset of the weights and uses the last partial round; the weights are accepted by
the mean relative change of the cost on the held-back problems; a known start answer no longer switches the
capability off; the prediction form chooses among five variants by leaving problems out.

Measured on the five train kinds (8 seeds): untrained +0.0000; acquired and gain +0.0082 on average
(-0.0008, +0.0000, +0.0339, +0.0149, -0.0068 by kind, in the order of the record with the prediction kind
second); 10% point +0.0003; CPU 0.54. The prediction part of the final file was changed after that
measurement and has only been tried on made-up series.

## What I would do next, in the order I believe in

1. **The descriptors are the limit, not the search.** With eight times the training budget the same search
   gains +0.04 on the shape of the fourth kind and next to nothing elsewhere. New weights are cheap to add in
   `Layout`/`Roll`, but every one makes the search harder (40 constructions an instance), so add few and
   check with `tools/optlab.py`. Candidates I did not try: descriptors of a variable computed from the exact
   changes of *all* its options when `n_opts` is small (the cheapest option's change, how many options are
   feasible) without the shortlist; ratios of variable attributes (a value per unit of use cannot be written
   as a weighted sum of scaled attributes).
2. **A model of the objective from the exposed arrays.** Units meter calls, not arithmetic. Where a group
   total is an exact function of exposed arrays (a sum over pairs of a relation between variables times a
   relation between their options; a sum of a relation between options along the order; a sum of an entry
   per variable and option), the learner could verify that on training instances at a few evaluations each,
   then search a fresh instance without units and spend its units on checking the result. On the third train
   kind the acquired score is 0.49, so the room is large. It needs one exact formula and one fast neighbourhood
   per form, an exactness test that never lets an unverified model decide, and a bound on its CPU. I did not
   build it: no measurement was left to check it, and it must not turn into recognising one family.
3. **Fresh instances with a known start answer and with a domain** exist in the interface and in none of the
   train kinds. Test both forms on made-up kinds (`tools/kinds.py`: `started`, `restricted`).
4. **Ordered permutations.** Moving one option to another position and turning a stretch round, chosen by
   what paid on training problems, gave +0.009 on my made-up kind of that form and -0.007 (noise or not) on
   the shape of the second train kind. The code is in the file, switched off (`OPTIONS["stats"]`; 0.06
   switches it on); `tools/applylab.py` compares it on equal weights.
5. **Prediction.** Whatever is fitted must beat "the nearest observed value" on left-out problems; the score
   of the train kind moves by 0.005 for one point of percentage error, so little can be won there.

What did not work is listed in `notes.md` section 5; read it before repeating it.

## Tools (proposal/tools/, run from the folder that holds harness/, PYTHONPATH unset)

* `kinds.py`: twelve made-up kinds with fast exact state methods: five shaped like the train kinds but several
  times larger than the smoke harness's, and seven with forms no train kind has (ordered permutation with a
  relation between options, costs per variable and option with limits, the same with a domain, a relation
  between variables with reusable options, a largest-of-terms objective, a known start answer, unordered
  prediction). Nothing in it is benchmark data.
* `lab.py FILE --base incumbent/learner.py --seeds 1,2,3,4 --quiet`: the kernel's protocol on those kinds
  for two learners side by side: untrained, acquired, gain, their differences, CPU ratio. `--check` verifies
  the state methods of `kinds.py` against the slow reference.
* `optlab.py [option=value ...]`: how good the acquired weights are as a constructive policy alone (no
  improvement afterwards), for comparing variants of the search; `--mult 8` multiplies the training budget,
  `--train 10` gives fewer training instances (fewer rounds, as on the first train kind).
* `applylab.py`: ways of answering a fresh instance compared on the same acquired capability.
* `variant.py field=value ...`: the incumbent with version fields changed.
* `equiv.py`: `Roll.run` against the incumbent's `construct`, answer for answer, and their CPU.
* `sweep.sh "options" "options" ...`: several `optlab.py` runs, two at a time.
* `diag.py`, `prof.py`: the smoke harness over several seeds with the reports; a profile of one construction.
* `fuzz_predict.py`, `fuzz_budget.py`: odd prediction problems (very short, constant, repeated positions, one
  training problem, ...) and assignment runs whose budget ends anywhere; they check that nothing raises and
  every answer is well formed. Run both before every submission: a run that ends in an error counts as 0.

How much these can tell: on 6 seeds x 8 fresh instances two runs that differ only in random draws differ by
0.005 to 0.01 a kind; a kind whose instances score either 0 or about 0.9 needs 40 seeds before 0.03 means
anything. The made-up kinds agree with the real measurement in sign on what I could compare (the acceptance
rule and the sparse search helped the shape of the fourth kind in both), not in size.
