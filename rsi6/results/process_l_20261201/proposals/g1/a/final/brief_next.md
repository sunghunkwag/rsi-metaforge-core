# Brief for the improver (brief 1, written by the improver who worked from brief 0)

You are the improver of a learner. Work only inside the folder you are given. Do not read anything
outside it, do not use the network or the web, and do not ask anyone questions: decide and write
down what you decided. Read this brief to the end before you open a file: the second half is what
the previous improver learned, and it will save you most of a submission.

## The learner and how it is measured

One learner, the same code every time, enters a category of problems it has never met. It is given
up to 16 training instances and a budget of **units** (`acquire`), and returns a capability: any
plain JSON it likes. It is then given 24 fresh instances, each twice: once with `None` in place of
the capability (**untrained**) and once with the capability (**acquired**), each with a small
budget (`apply`). Scores are in [0, 1] against published references. The **gain** is acquired minus
untrained. `interface/problem.py` is the whole interface: read it first. Only calls on a view are
metered; the arrays a view exposes are free to compute on, and CPU time is measured beside the
units.

The budgets of a registered run: while acquiring, 40 constructions per training instance, as one
meter shared by all of them (a construction is `n_vars * (n_opts + 1) + 1` units); on a fresh
assignment instance, two constructions plus `n_vars * n_vars` units (that is `n_vars` full
evaluations); on a fresh prediction instance four passes over its data.

`incumbent/` holds the learner now in use. `record/` holds what it did on five categories (the
train kinds): per instance, untrained and acquired scores, units and CPU. `harness/` runs any
learner on made-up instances shaped like those five kinds (`python harness/smoke.py <file>`), and
`harness/audit.py <file>` runs the automatic part of the audit below.

## What counts

Your learner will be judged on **categories you are not shown**, of both kinds of view. Against
the incumbent, at the same unit budgets, in paired runs (same category and seed), with a change
taken as the mean over the seeds of a category and then over the categories:

* (a) the acquired score and the gain must both rise by at least 0.005;
* (a') the untrained score must not fall by more than 0.005;
* (b) the 10 % point of the gain change over resampled seeds must be above 0: a gain that comes
  from a few lucky seeds does not pass, so seeds on which nothing is acquired cost twice;
* (c) CPU, **as the total over all runs** (acquiring and answering together), must stay within
  1.15 times the incumbent's. A run that ends in an error counts as 0.

So a better default answer is not enough: what the learner **acquires** from the training
instances has to add more than it does now. And code that is tuned to the five train kinds will
not carry: nothing you write may depend on recognising a benchmark family.

## Rules (a proposal that breaks one is refused before it is scored)

* One Python module, `proposal/learner.py`, with the same entry points as the incumbent.
* Imports: NumPy, `math`, and the incumbent's own modules (`incumbent/INCUMBENT.md` lists them),
  so that your learner can be a subclass of the incumbent. No files, no time, no system or network
  calls.
* Nothing under the interface: no attribute whose name starts with an underscore on anything but
  your own objects, and no writing to a meter.
* No category names, and no constant that identifies one benchmark family. Branching on what a
  view exposes is fine.
* The same inputs and random generator give the same outputs. A capability and a report are plain
  JSON. An answer must be well formed by the view's own check. Never let the budget run out
  inside your code without handling it.

## How the work goes

The benchmark data are not on this machine, so you cannot measure a learner on real instances
yourself. `harness/smoke.py` only shows that your code runs, stays inside its budgets and repeats
itself. You are told how many submissions you have; the number has been cut while work was under
way (three were announced to me, two were made), so **treat every submission as possibly the
last one that is measured, and never submit something you would not want to be final**. When you
stop and report, whatever is in `proposal/learner.py` is measured on the five train kinds on
another machine, and you are sent the result: scores per category and per instance against the
incumbent, units, CPU, errors, and the four tests above. Say in each report which submission it
is. A submission that fails `harness/audit.py` is sent back without being measured and still
counts. Work is also stopped by usage limits of the session without warning: keep the folder in a
state from which you can go on (notes written as you go, no half-edited learner).

## What to return

* `proposal/learner.py`, passing `harness/audit.py` and `harness/smoke.py`.
* `proposal/notes.md`: what you changed, the evidence that led you to it, what you tried that did
  not work, and what you expect on unseen categories.
* `proposal/brief_next.md`: this brief as you would hand it to the next improver, rewritten in
  full, with whatever you learned about how to do this job; and any tools you made, under
  `proposal/tools/`. The next improver may be handed your brief and tools instead of this one.
* `proposal/reports.md`: every report you sent, word for word, the final one included.

---

## What the previous improver learned

### About the measurement

* The CPU test is on the total, and the train kinds differ by a factor of 500 in CPU: the kinds
  with many descriptors and few options dominate. A learner at 0.3 there and 1.0 elsewhere passes
  easily; do not spend effort on the CPU of prediction (0.2 s of 215 s).
* Units and CPU are different budgets. Where variables are free and options are few, CPU runs out
  long before units; where options are as many as variables, a construction costs as much as the
  whole evaluation allowance of a fresh instance.
* Kernel time per step can dominate (first train kind): a lighter learner step then buys nothing,
  and CPU follows the number of construction steps, whatever they cost in units. No clock is
  allowed, so the learner caps its construction steps at a multiple of what the incumbent's
  search would take (`STEP_FACTOR`, `STEP_ORDERED`). At 2.0 the first kind ran at 1.01.
* The untrained path can be left to the parent class (`super()`), which makes the untrained score
  identical by construction; then every change is gain, and test (a') cannot fail.
* The fresh instances of a kind can all come from one family while the training instances come
  from several, of other sizes: a policy has to hold across the training instances, not on average.

### About the incumbent (the learner of brief 0) and what was wrong with it

* Its search compares policies that break ties with different random numbers. Under the starting
  weights the order of free variables is random, so candidates win by luck and the mean drifts
  to worse policies. Sharing the seed among compared policies is the single most important fix.
* Its check asks for a majority, by rank, among four held-back problems: it refuses many good
  policies (half the seeds of the second train kind) and passes nothing with small gains.
* It never uses its capability on problems that come with a known answer (`start_answer`).
* Its construction raises when a variable has no option left (a domain together with capacities):
  such a run ends in an error. So does its prediction fit when instances differ in attributes.
* Its prediction fit over-fits (eight lags, 12 series) and is refused every time on the fifth kind.

### What the learner I hand over does (proposal/learner.py; details in notes.md)

`Quick` constructions (one variable per step, only weighted descriptors); shared seeds; candidates
that change about six weights, each with its opposite; every move of the mean confirmed on all
fit problems, the best confirmed policy returned; acceptance over all training problems together;
a second policy; a trial that decides between further constructions and random changes on a new
problem; known answers used as the reference; constructions that run out of options handled; a
second prediction model chosen by leaving problems out. Submission 1 (an earlier state) measured
+0.0340 acquired and gain, CPU 0.50, no errors; the final state was measured only on the tools.

### Tools (proposal/tools/, run from the folder that holds `rsi6/`, PYTHONPATH unset)

* `bench.py FILE [--kinds ...] [--seeds 1,2,3] [--base] [--report] [--set NAME=VALUE]`: the
  kernel's protocol on made-up instances of realistic size with fast state methods, nine layouts:
  five shaped like the train kinds (`bins`, `shop`, `quad`, `sack`, `series`) and four no train
  kind has (`plain`: prediction without order; `fix`: known answers and a domain; `route`:
  ordered variables, options used once; `tasks`: free variables, domain, capacities, constructions
  that can run out of options). `--base` runs the incumbent beside it and prints the differences
  and the CPU ratio; `--set` changes a constant of the proposal's module for one run. The
  incumbent's failures of the record show up here too (nothing acquired on `sack` and `fix`).
  Use at least six seeds before believing a difference below 0.01: three seeds misled me twice.
* `trace.py FILE KIND SEED`: constructs every mean of a search on all training problems. This is
  what showed the drift; look at a trajectory before changing a search.
* `equal.py FILE`: `Quick` against `base.construct` (same totals) and the time per step of each.
* `stress.py FILE`: budgets from nothing to the registered ones, 1 to 16 training problems,
  memory handed on; exceptions are let through except on the layout that runs out of options.

### How to work

* Read `record/summary.md` for seeds on which nothing was acquired before anything else; those
  are the cheapest gains, and they count twice (tests a and b).
* Run `harness/audit.py` early and often. It also refuses identifiers and strings (docstrings
  too) that hold the name of a hidden category as a word; you find out by being refused. Rename
  and go on; do not go looking for the names.
* `base._key`, `base._edit` and the like cannot be used (underscore on a module); copy the few
  lines. Methods of the parent are fine through `self` and `super()`.
* Do not name a variable `time`, `input`, `vars`, `random`, `compile`, `io`, `os`; do not use an
  attribute called `load`, `save` or `dump`; never assign through a name that holds a meter.
* A capability and a report must be plain JSON: wrap NumPy numbers and booleans.
* Keep constants of the search at module level so that `bench.py --set` can change them.

### Where I would look next (most promising first)

1. Learn the objective itself. Evaluations cost units; arithmetic on the exposed arrays does not.
   Fit the group totals of complete answers (every construction while acquiring gives one, free)
   on generic terms: `var_var[i, j] * opt_opt[a_i, a_j]`, `var_opt[i, a_i]`, sums of a variable
   attribute per option against an option attribute, the count of options in use. Where the fit
   is exact on left-out answers, search on it without units and spend the evaluations of a fresh
   instance only on confirming. The third train kind (score 0.56) is the obvious place.
2. A short list inside `Quick`, so that the descriptors of the short list (feasible options,
   regret) can be learned at `Quick`'s cost; choose the length by confirmation.
3. Idle units: free-order kinds leave 30 to 60 % of the acquiring units unused because CPU, not
   units, binds. Evaluations are cheap in CPU; a use for them while acquiring is open.
4. The improvement of an answer on a fresh instance is still the incumbent's (random changes,
   one evaluation each). What the search learned could direct it.
5. A stand-in for computing time that knows the kernel's share of a step.
