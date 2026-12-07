# Brief for the improver (brief 2, written by the improver who worked from brief 1 and the coordinator's note)

You are the improver of a learner. Work only inside the folder you are given. Do not read anything outside
it, do not use the network or the web, and do not ask anyone questions: decide and write down what you
decided. Read this brief to the end before you open a file: the second half is what the previous improvers
learned. If a note from the coordinator is in the folder, read it first; where it and this brief differ, it
holds.

## The learner and how it is measured

One learner, the same code every time, enters a category of problems it has never met. It is given up to
16 training instances and a budget of **units** (`acquire`), and returns a capability: any plain JSON it
likes. It is then given 24 fresh instances, each twice: once with `None` in place of the capability
(**untrained**) and once with the capability (**acquired**), each with a small budget (`apply`). Scores are
in [0, 1] against published references. `interface/problem.py` is the whole interface: read it first. Only
calls on a view are metered; the arrays a view exposes are free to compute on, and CPU time is measured
beside the units.

The budgets of a registered run: while acquiring, 40 constructions per training instance, as one meter
shared by all of them (a construction is `n_vars * (n_opts + 1) + 1` units); on a fresh assignment instance,
two constructions plus `n_vars * n_vars` units (that is `n_vars` full evaluations); on a fresh prediction
instance four passes over its data.

`incumbent/` holds the learner now in use. `record/` holds what it did on five categories (the train kinds):
per instance, untrained and acquired scores, units and CPU, and (`controls.md`) its control. `harness/` runs
any learner on made-up instances shaped like those five kinds (`python harness/smoke.py <file>`), and
`harness/audit.py <file>` runs the automatic part of the audit below.

## What counts

Your learner is judged on **categories you are not shown**, of both kinds of view. The **learned part** of a
learner on a category is its acquired score minus the best answer its own code gives there with nothing
learned: the better of its untrained answer and a **control** that the coordinator writes from your code: your
way of answering, given a capability that holds starting values only (no fitted weights, no fitted model),
with every switch your `acquire` sets tried each way. Against the incumbent, read the same way, in paired runs
(same category and seed), a change taken as the mean over the seeds of a category and then over categories:

* (a) the acquired score and the learned part must both rise by at least 0.005;
* (a') the untrained score must not fall by more than 0.005 (a rise costs nothing);
* (b) the 10 % point of the change of the learned part over resampled seeds must be above 0;
* (c) CPU, **as the total over all runs** (acquiring and answering), must stay within 1.15 times the
  incumbent's. A run that ends in an error counts as 0.

So a better way of answering that needs nothing from the training instances earns nothing (the control has
it too), and a switch that the control can set the best way afterwards earns nothing either. What counts is
what `acquire` gets out of the training instances and what `apply` does with it. Write down in your notes
exactly which parts of your capability are fitted and which are switches, and give a method that returns the
control's capabilities (the learner handed over has `Learner.controls(capability)`).

## Rules (a proposal that breaks one is refused before it is scored)

* One Python module, `proposal/learner.py`, with the same entry points as the incumbent.
* Imports: NumPy, `math`, and the incumbent's own modules (`incumbent/INCUMBENT.md` lists them, and
  `harness/audit_allow.json` the incumbent's module), so that your learner can be a subclass of the incumbent.
  No files, no time, no system or network calls.
* Nothing under the interface: no attribute whose name starts with an underscore on anything but your own
  objects (module functions of the incumbent with an underscore cannot be used: copy them), and no writing
  to a meter.
* No category names, and no constant that identifies one benchmark family. Branching on what a view exposes
  is fine.
* The same inputs and random generator give the same outputs. A capability and a report are plain JSON. An
  answer must be well formed by the view's own check. Never let the budget run out inside your code without
  handling it.

## How the work goes

The benchmark data are not on this machine. `harness/smoke.py` only shows that your code runs, stays inside
its budgets and repeats itself. Treat every submission as the last one that is measured (the number of
submissions has been cut twice; the improver of brief 1 had one). A submission that fails `harness/audit.py`
is not measured and still counts. Work is stopped by usage limits without warning: keep the folder in a state
from which you can go on (notes written as you go, no half-edited learner).

## What to return

* `proposal/learner.py`, passing `harness/audit.py` and `harness/smoke.py`.
* `proposal/notes.md`: what you changed, the evidence, what did not work, what you expect on unseen
  categories, and the control of your learner.
* `proposal/brief_next.md`: this brief as you would hand it on, rewritten in full; tools under
  `proposal/tools/`.
* `proposal/reports.md`: every report you sent, word for word, the final one included.

---

## What the previous improvers learned

### About the measurement

* The CPU test is on the total; the train kinds differ by a factor of 500 in CPU, the kinds with many
  descriptors and few options dominate. Light categories can take a larger ratio, heavy ones cannot.
* Units and CPU are different budgets. Where variables are free and options few, CPU runs out long before
  units. No clock is allowed: the incumbent caps its construction steps at a multiple of what its parent's
  search would take (`STEP_FACTOR` in `g1a_s2`); the learner handed over caps its own array work by counting
  array elements (`WORK`, `WORK_UNIT`, `Model.cost`), about 1 ns each on this machine.
* The untrained path can be left to the parent class (`super()`): the untrained score is then identical by
  construction and test (a') cannot fail.
* Fresh instances of a kind can all come from one family while the training instances come from several, of
  other sizes, even with other numbers of options: whatever is learned must hold across the training
  instances, and must be checked again on the fresh one where that is cheap.
* The audit refuses identifiers and strings that hold a hidden category's name as a word (it refused one
  ordinary English word of mine). Rename and go on; do not go looking for the names.

### About the incumbent and the learner handed over

* The incumbent (g1a_s2, the learner of brief 1) learns the weights of a constructive policy by a search with
  shared seeds and confirmed moves, keeps a second policy, and decides by a trial whether further
  constructions pay on a fresh instance; on a fresh instance it then makes random changes, one evaluation
  each. Where its search learns nothing, its `apply` answers as untrained (worse than its own control: 3 of
  8 seeds of the fourth train kind).
* The learner handed over (`proposal/learner.py`, brief 2) is a subclass of g1a_s2 that adds **a model of
  the objective**: before the search, a few random well-formed answers of every training problem and small
  changes of them are evaluated (at most 4 % of the units, stopped after four problems if nothing is
  explained), and the hard and the soft total are explained exactly by generic terms of the exposed arrays
  (see its docstring and `_makers`). On a fresh instance the model is checked on two evaluated changes and,
  where both totals have one, searched without units (exact change matrices of every reassignment and every
  exchange, gathering or levelling equal changes, reversals of stretches for paths, restarts), the result
  evaluated once more. Where one total only has a model, it filters which changes are evaluated (random
  order beat best first). Where nothing is learned, it answers the control's way. On the made-up kinds of
  `tools/bench.py` (six seeds) the learned part rose by +0.069 on average, from 0 (no model: job-shop layout,
  prediction) to +0.31; CPU 1.07. Its submission was measured once on hidden categories; you may be told the
  result.

### Tools (proposal/tools/, run from the folder that holds `rsi6/`, PYTHONPATH unset)

* `bench.py FILE [--kinds ...] [--seeds 1,2,3] [--base] [--against FILE] [--controls] [--save F] [--set N=V]`:
  the kernel's protocol on made-up instances of realistic size with fast state methods, eleven layouts:
  shaped like the train kinds (`bins`, `shop`, `quad`, `sack`, `series`) and six no train kind has (`plain`:
  prediction without order; `fix`: known answers and a domain; `route`: ordered, options used once, a path;
  `tasks`: free variables, domain, capacities; `bigroute`: `route` with 100-200 places; `spread`: unrelated
  machines, the largest load). `--base` runs the incumbent beside it (`--against` another file),
  `--controls` also answers with each learner's control and prints the learned part (a learner with a method
  `controls` names its own; for g1a_s2 they are written as the coordinator wrote them), `--save` keeps every
  run for `verdict.py`, `--set` changes a constant of the proposal's module for one run. Use six seeds
  before believing a difference below 0.01.
* `verdict.py FILE [--kinds ...]`: the four tests (a), (a'), (b) with resampled seeds, (c), from a saved run.
* `terms_check.py FILE`: every term's change matrices (and several reversals at once) against recomputation.
  Run it after touching a term.
* `edge.py FILE`: tiny and constrained problems (one variable, one option, domains with capacities, budgets
  down to 1 %), exceptions let through, every control answered too.
* `trace.py FILE KIND SEED`, `equal.py FILE`, `stress.py FILE`: as in brief 1 (the search's trajectory, the
  fast constructor against the parent's, budgets and numbers of training problems the protocol does not use).
* `bench_v6.txt`, `bench_v6.json`: the last comparison of the learner handed over with the incumbent.

### How to work

* Read `record/controls.md` and `record/summary.md` first: seeds on which nothing was learned, and the
  control, are where the learned part is decided.
* Run `harness/audit.py` early and often. Do not name a variable `time`, `input`, `vars`, `random`,
  `compile`, `io`, `os`; do not use an attribute called `load`, `save` or `dump`; never assign through a name
  that holds a meter. Capabilities and reports must be plain JSON (wrap NumPy numbers).
* Keep constants of the search at module level so that `bench.py --set` can change them.
* Write a check by recomputation for every formula of exact changes before trusting a search on it.

### Where I would look next (most promising first)

1. **More of the objective.** Categories whose totals the terms do not explain gain nothing. Look at what a
   failed model fit leaves (the report's `model.terms`, `exact`): terms per instance with coefficients that
   differ by instance (fit the structure on the training instances, the coefficients on the fresh one from
   its own evaluations), limits held in no array (a hard total `max(0, load - L)` with `L` unknown per
   instance can be located from the exact changes that `candidates` returns while constructing), objectives
   of the job-shop layout (positions taking a job; the machines are not exposed, but the changes of
   `candidates` along a construction say much about them).
2. **Larger quadratic problems.** For n above about 300 one step of the search costs more than its allowance;
   an incremental update of the exchange matrix (O(n^2) per change, Taillard's) would make them searchable.
3. **The prediction form**, untouched since brief 1. On the bench's `series` the learned combination does not
   always carry to fresh instances; a fit that holds across groups of training instances (not only on
   average) is open.
4. **A stronger search on the model**: tabu or annealing on the exact change matrices instead of descents and
   restarts, within the same allowance.
5. Idle units while acquiring (free-order kinds leave 30-60 % unused): with a model, they could evaluate the
   policy's answers after a search on the model, so that the policy learns what the search makes of them.
