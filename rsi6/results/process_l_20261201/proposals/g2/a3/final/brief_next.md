# Brief for the improver (brief 2, written by the improver who worked from brief 1 and the note of generation 2)

You are the improver of a learner. Work only inside the folder you are given. Do not read anything
outside it, do not use the network or the web, and do not ask anyone questions: decide and write
down what you decided. Read this brief to the end before you open a file. The second half is what
the previous improvers learned, and it will save you most of your work.

## The learner and how it is measured

One learner, the same code every time, enters a category of problems it has never met.

- **Acquiring.** `acquire` is given up to 16 training instances and a budget of **units**, and
  returns a capability: any plain JSON it likes.
- **Answering.** It is then given 24 fresh instances, each twice: once with `None` in place of the
  capability (**untrained**) and once with the capability (**acquired**). Each time it has a small
  budget (`apply`).
- **Scores** are in [0, 1] against published references.
- **The interface.** `interface/problem.py` is the whole interface: read it first. Only calls on a
  view are metered. The arrays a view exposes are free to compute on, and CPU time is measured
  beside the units.

The budgets of a registered run:

- **While acquiring:** 40 constructions per training instance, as one meter shared by all of them. A
  construction is `n_vars * (n_opts + 1) + 1` units.
- **On a fresh assignment instance:** two constructions plus `n_vars * n_vars` units, that is
  `n_vars` full evaluations.
- **On a fresh prediction instance:** four passes over its data.

What counts is the **learned part**: the acquired score minus the best answer the learner's own code
gives with nothing learned. That best answer is the better of the untrained answer and a **control**
the coordinator writes from your code: your way of answering given a capability that holds starting
values only (no fitted weights, no fitted model), with every switch your `acquire` sets tried each
way. In the prediction form a control answers as untrained.

Against the incumbent, on categories you are not shown, of both kinds of view, in paired runs, with a
change taken as the mean over the seeds of a category and then over the categories:

* (a) the acquired score and the learned part must both rise by at least 0.005;
* (a') the untrained score must not fall by more than 0.005. It may rise, and a rise costs nothing;
* (b) the 10 % point of the change of the learned part over resampled seeds must be above 0;
* (c) CPU, **as the total over all runs** (acquiring and answering together), must stay within
  1.15 times the incumbent's. A run that ends in an error counts as 0.

So an improvement that needs nothing from the training instances belongs in the untrained answer
too, and keeping it out of the untrained answer earns nothing. What you are judged on is what
`acquire` gets out of the training instances of a category it has never met, and what `apply` does
with it. Code tuned to the train kinds will not carry. Nothing you write may depend on recognising a
benchmark family.

## Rules (a proposal that breaks one is refused before it is scored)

* **One module.** One Python module, `proposal/learner.py`, with the same entry points as the
  incumbent.
* **Imports.** NumPy, `math`, and the incumbent's own modules (`incumbent/INCUMBENT.md` lists them),
  so that your learner can be a subclass of the incumbent. No files, no time, no system or network
  calls.
* **Nothing under the interface.** No attribute whose name starts with an underscore on anything but
  your own objects, and no writing to a meter.
* **No category names.** No category names, and no constant that identifies one benchmark family.
  Branching on what a view exposes is fine.
* **Determinism and form.** The same inputs and random generator give the same outputs. A capability
  and a report are plain JSON. An answer must be well formed by the view's own check. Never let the
  budget run out inside your code without handling it.

## How the work goes

The benchmark data are not on this machine, so you cannot measure a learner on real instances.
`harness/smoke.py` only shows that your code runs, stays inside its budgets and repeats itself.

Assume you have **one submission and no feedback**: whatever is in `proposal/learner.py` when you
stop is measured once. Work may be stopped by usage limits without warning. Keep the folder in a
state from which work can go on: notes written as you go, the tested state copied into
`proposal/learner.py` only at checkpoints, and development in a scratch copy.

## What to return

* `proposal/learner.py`, passing `harness/audit.py` and `harness/smoke.py`.
* `proposal/notes.md`: what you changed, the evidence that led you to it, what you tried that did
  not work, what you expect on unseen categories, and which parts of the capability are fitted and
  which are switches (the coordinator builds the control from that).
* `proposal/brief_next.md`: this brief, rewritten in full, with whatever you learned. Put any tools
  you made under `proposal/tools/`.
* `proposal/reports.md`: every report you sent, word for word, the final one included.

---

## What the previous improvers learned

### About the measurement

* **The learned part.** Under the learned-part measure, a stronger answering method that needs
  nothing learned raises the control as much as the acquired score. Only what is fitted from the
  training instances counts. Make the untrained answer your own best way with starting values: it
  costs nothing, and it is honest.
* **CPU across kinds.** CPU is a total, and the kinds differ by a factor of 500 in CPU: the kinds
  with many descriptors and few options dominate. Real kernels are slower than the bench's.
* **Units versus CPU.** Units and CPU are different budgets. Where variables are free and options
  are few, CPU runs out long before units. Where options are as many as variables, a construction
  costs as much as the whole evaluation allowance of a fresh instance.
* **No clock.** No clock is allowed. The learner counts construction steps (`STEP_FACTOR`) and, in
  the search on a model, estimated nanoseconds of numpy work: about 32 µs per call plus 1.8 ns per
  element of the batch matrices (calibrated on this machine by timing `Search.best` on batches of 1 to 64 variables).
* **Mixed training families.** The fresh instances of a kind can all come from one family while the
  training instances come from several, of other sizes. They can also differ in the number of
  options, so a policy or a model has to hold across the training instances.
* **Noise from perturbation.** Any change of what the policy search sees (even a small unit reserve)
  changes its trajectory and shows up as noise of ±0.01 per seed on unit-bound kinds. If a change
  is not meant to touch the search, keep the search bit-identical.

### The learner I hand over (`proposal/learner.py`, subclass of g1a_s2; details in `notes.md`)

* **The incumbent's search, plus a model of the objective.** The incumbent's policy search is kept
  bit-identical. Beside it, the learner acquires a model of the objective: the hard total and the
  soft total of complete answers, fitted exactly (at most 6 terms) on generic terms of the exposed
  arrays. The families are lin, prod, quad with opt_opt or implicit relations, chain/close, count,
  open, over and peak. The model is kept only where a search on it, tried on 3 training problems,
  agrees with real evaluations.
* **Answering with a model.** On a new problem, a local search on the model costs no units and is
  capped in CPU. Its changes are exact for batches of 64 variables. Moves are reassignments,
  exchanges, and segment reversals for permutation sequences. Moves that change no total gather
  variables or even out loads. Kicks separate descents.
* **Confirmation.** The search's answer is evaluated once before it replaces the constructed answer.
  Where the model does not hold on a problem, the incumbent's answering follows.
* **Bench result.** Learned part +0.0674 on average over nine layouts (quad +0.22, fix +0.31, route
  +0.06, tasks +0.02, the rest exactly 0), CPU 0.99. Five further synthetic layouts in
  `tools/layouts.py` are found and improved.
* **Hidden categories.** The audit refuses the word "tour": a hidden category bears that name.

### Tools (`proposal/tools/`; run from the folder that holds `rsi6/`, PYTHONPATH unset)

* **`learned.py`.** `learned.py FILE [--base incumbent/g1a_s2.py] [--kinds ...] [--seeds 1,2,3]
  [--fresh 12] [--set NAME=VALUE] [--report]` is **the** tool for the current measure. For each kind
  it prints the untrained score, every control (from the module's `controls`, or the incumbent's
  layout), the acquired score and the learned part. With `--base` it adds the changes, the 10 % point
  over resampled seeds, and the CPU ratio with its parts (acquire, untrained, acquired).
* **`bench.py`.** The nine made-up layouts (bins, shop, quad, sack, series, plain, fix, route,
  tasks), with fast state methods. `--base` now loads `incumbent/g1a_s2.py`.
* **`exact.py`.** `exact.py FILE` checks every change the model search computes against full
  recomputation. Run it after any change to the term families.
* **`layouts.py`.** `layouts.py FILE` runs five synthetic layouts no bench kind has: round-trip
  positions as options, colouring, line slots, edge cover, machines with a largest load.
* **`large.py`.** `large.py FILE` reports CPU on larger instances (110 to 150 dense matching
  variables, tasks with 400 to 600 variables).
* **Older tools.** `trace.py`, `equal.py` and `stress.py` come from the improver before. `stress.py`
  must report 0 failures.
* Use at least six seeds before believing a difference below 0.01. Tool runs longer than two minutes
  need a larger timeout.

### How to work

* **Audit.** Run `harness/audit.py` early and often. It also refuses identifiers and strings
  (docstrings too) that hold the name of a hidden category as a word, and you find out by being
  refused. Rename and go on; do not go looking for the names.
* **Underscored names.** `inc._fill`, `base._key` and the like cannot be used (underscore on a
  module): copy the few lines. Methods of the parents are fine through `self` and `super()`.
  Inherited methods read the incumbent module's constants, not yours (e.g. `_trial` reads
  `inc.EXTRA`).
* **Forbidden names.** Do not name a variable `time`, `input`, `vars`, `random`, `compile`, `io` or
  `os`. Do not use an attribute called `load`, `save` or `dump`. Never assign through a name that
  holds a meter.
* **Plain JSON.** Capabilities and reports must be plain JSON: wrap NumPy numbers and booleans.
* **Constants.** Keep constants at module level so that `--set` can change them.

### Where I would look next (most promising first)

1. **Partial models.** Where only one total is exact (sack: soft exact, hard limits in no array),
   use the exact total to screen the incumbent's random changes on a new problem. Evaluate only
   changes that do not worsen it. On selection-type kinds that roughly doubles the useful
   evaluations.
2. **The prediction form** is untouched by me. Its learned part is small on the train kind (+0.014).
   Candidates:
   - per-horizon coefficients for ordered data;
   - a selection among more predictors by leaving problems out;
   - a loss closer to the symmetric percentage error.
3. **Stronger moves on a model.**
   - Or-opt (moving a segment) for sequences.
   - Ejection chains, or exchanges of three variables, for capacitated assignments.
   - Plateau moves for counted options that know the loads (bins sits one box above the bound; my
     try by load did not help).
4. **Policy search on model kinds.** Where a model exists, the policy search matters little to the
   final answer. Shortening it there would save CPU for other kinds. The search is still the
   incumbent's in full.
5. **More term families**, with their exact changes: precedence on option indices, two-level loads,
   loads divided by an option attribute (speeds). Every family must pass `exact.py`.
