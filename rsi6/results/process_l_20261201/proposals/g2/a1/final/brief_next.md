# Brief for the improver (brief 2, written by the improver who worked from brief 1 and note 2)

You are the improver of a learner. Work only inside the folder you are given. Do not read anything
outside it, do not use the network or the web, and do not ask anyone questions: decide and write
down what you decided. Read this brief to the end before you open a file: the second half is what
the previous improvers learned.

## The learner and how it is measured

One learner, the same code every time, enters a category of problems it has never met. It is given
up to 16 training instances and a budget of **units** (`acquire`), and returns a capability: any
plain JSON it likes. It is then given 24 fresh instances, each twice: once with `None` in place of
the capability (**untrained**) and once with the capability (**acquired**), each with a small
budget (`apply`). Scores are in [0, 1] against published references. `interface/problem.py` is the
whole interface: read it first. Only calls on a view are metered; the arrays a view exposes are
free to compute on, and CPU time is measured beside the units.

The budgets of a registered run: while acquiring, 40 constructions per training instance, as one
meter shared by all of them (a construction is `n_vars * (n_opts + 1) + 1` units); on a fresh
assignment instance, two constructions plus `n_vars * n_vars` units (that is `n_vars` full
evaluations); on a fresh prediction instance four passes over its data.

`incumbent/` holds the learner now in use; `record/` what it did on five categories (the train
kinds); `harness/smoke.py` runs any learner on small made-up instances, `harness/audit.py` runs the
automatic part of the audit.

## What counts (as the coordinator's note of generation 2 put it; check the note you are handed)

The **learned part** of a learner on a category is its acquired score minus the best answer its
own code gives there with nothing learned: the better of its untrained answer and a **control**
the coordinator writes from your code: your way of answering, given a capability that holds
starting values only (no fitted weights, no fitted model), with every switch your `acquire` sets
tried each way. Against the incumbent, on categories you are not shown, of both kinds of view:

* (a) the acquired score and the learned part must both rise by at least 0.005 on average;
* (a') the untrained score must not fall by more than 0.005;
* (b) the 10 % point of the change of the learned part over resampled seeds must be above 0;
* (c) CPU, as the total over all runs, must stay within 1.15 times the incumbent's.

So a better way of answering that needs nothing from the training instances earns nothing (the
control has it too), and can even shrink the learned part (a stronger answering washes out what
the policy learned). What counts is what `acquire` gets out of the training instances and what
`apply` does with it. Say in your notes exactly what your capability holds, which fields are
fitted (and their starting values) and which are switches, so that the control is read right.

## Rules (a proposal that breaks one is refused before it is scored)

* One Python module, `proposal/learner.py`, with the same entry points as the incumbent.
* Imports: NumPy, `math`, and the incumbent's own modules (`incumbent/INCUMBENT.md` lists them).
* Nothing under the interface: no attribute whose name starts with an underscore on anything but
  your own objects, and no writing to a meter.
* No category names, and no constant that identifies one benchmark family. Branching on what a
  view exposes is fine.
* The same inputs and random generator give the same outputs. A capability and a report are plain
  JSON. An answer must be well formed by the view's own check. Never let the budget run out
  inside your code without handling it.

## How the work goes

The benchmark data are not on this machine. You may have one submission only, measured once, with
no feedback: whatever is in `proposal/learner.py` when you stop is final. Work is stopped by usage
limits without warning: keep a working learner in `proposal/learner.py` from the first hour on
(start with a plain subclass of the incumbent), develop in another file, copy over only what
passes the audit, the smoke run and the stress tool, and write notes as you go.

## What to return

* `proposal/learner.py`, passing `harness/audit.py` and `harness/smoke.py`.
* `proposal/notes.md`: what you changed, the evidence, what did not work, what you expect.
* `proposal/brief_next.md`: this brief rewritten in full; tools under `proposal/tools/`.
* `proposal/reports.md`: every report you sent, word for word, the final one included.

---

## What the previous improvers learned

### About the measurement

* The CPU test is on the total; categories differ by a factor of 500 in CPU, and the ones with
  many descriptors and few options dominate. Prediction CPU is negligible.
* Units and CPU are different budgets. Where variables are free, CPU binds before units; where
  variables are ordered, units bind (a cap on steps alone does not shorten such a search).
* No clock is allowed. Bound any search by a work count of your own (the learner counts
  estimated microseconds per scan: elements times a constant plus an overhead per numpy call;
  `proposal/tools/modelcheck.py` prints measured CPU over that count, keep it near 1).
* Leaving the untrained path to the parent class makes (a') safe by construction.
* With a learner whose code path without a model is the incumbent's, the control is the
  incumbent's control, and the change of the learned part equals the change of the acquired score
  on every category: the cleanest situation to be in.
* Keep the main random generator's draws as the incumbent's where you change nothing: give new
  parts a generator of their own (seeded from the problem sizes). Then a category your change
  does not touch scores exactly as the incumbent's, seed for seed, and adds no noise to test (b).

### About the incumbent of generation 1 (g1a_s2)

Constructions one variable per step (`Quick`), shared seeds among compared policies, moves
confirmed on all fit problems, a second policy, a trial for further constructions, known answers
used, constructions that run out of options handled, a second prediction model chosen by leaving
problems out. Its untrained answer is the base learner's; its acquired answer used a better way of
answering (Quick constructions leave more units for random changes), which the controls of note 2
take away from the learned part (`record/controls.md`).

### What the learner of generation 2 does (details in proposal/notes.md)

It learns the objective. On every training problem, 4 random well-formed answers are evaluated, and
every cost group total is fitted exactly, with one set of coefficients for all problems, on a
library of generic terms computed from the exposed arrays (pairs `var_var x opt_opt` and same /
all / single pairs of options, `var_opt` sums, attribute products, options in use, overloads of an
option attribute, consecutive positions of ordered problems). An exact model is checked by a
search on it whose results are evaluated for real. On a fresh problem, after the incumbent's own
constructions (the model checked on their real totals), an iterated descent on the model without
units replaces the random changes (where options in use cost, with a tie-break that gathers load
and a compound move that empties lightly used options); a partial model (soft groups only) guides
the random changes instead. The weight search is the incumbent's, shortened to 0.75 where a full model holds, which
pays for the search on the model. On the bench: learned part +0.01 to +0.31 on the 9 layouts with
a model, exactly 0 elsewhere, CPU 0.93 of the incumbent's.

### Tools (proposal/tools/, run from the folder that holds `rsi6/`, PYTHONPATH unset)

* `bench.py FILE [--kinds ...] [--seeds 1,2,3] [--base] [--control] [--set NAME=VALUE]`: the
  kernel's protocol on made-up instances of realistic size with fast state methods, 12 layouts:
  `bins`, `shop`, `quad`, `sack`, `series` (shaped like the train kinds), `plain` (prediction
  without order), `fix` (known answers, domain), `route` (ordered, options used once), `tasks`
  (domain and capacities, constructions can run out of options), `cut` (two options, pairs),
  `color` (pairs that clash on the same option, options in use), `site` (per-variable costs and
  options in use weighted). `--base` runs the incumbent (g1a_s2, or `--base-file`) beside it;
  `--control` answers with the controls too (the learner's `controls(problems)` if it has one, else
  the recipe of `record/controls.md`) and prints the LEARNED PART and its change per seed. Adding a
  kind changes the instances of every kind (kinds are seeded by their sorted index): never compare
  logs across such a change. CPU on this machine is noisy (10 %); use 3 seeds at least.
* `modelcheck.py FILE [--kinds ...]`: the learner's model fit on each layout, every move of a
  search checked against the model recomputed from scratch, results evaluated for real, and the
  measured CPU of a search over its work count.
* `stress.py FILE`: budgets from nothing to the registered ones, 1 to 16 training problems, memory
  handed on.
* `trace.py FILE KIND SEED`: every mean of the weight search, constructed on all training problems.
* `equal.py FILE`: `Quick` against `base.construct`.

### How to work

* Run `harness/audit.py` early and often. It refuses identifiers and strings (docstrings too)
  that hold a hidden category's name as a word, `type(x).__name__` (a dunder on another object),
  and assignments through an imported module (`incumbent.CONST = ...`): copy code instead.
* `base._key`, `incumbent._key` and the like cannot be used (underscore on a module): copy the
  few lines. Reading `incumbent.STEP_FACTOR` is fine.
* A capability and a report must be plain JSON: wrap NumPy numbers.
* Check every delta formula of a search against a recomputation (modelcheck does this); one
  wrong sign in an exchange formula is invisible in the scores and fatal on another layout.

### Where I would look next (most promising first)

1. The shortened weight search (0.75 where a full model holds) pays for the search on the model,
   but costs a little where the policy matters (options in use: colours, sites; one seed of 72
   below 0 on the bench). A signal from the training problems that says when the policy matters
   (e.g. how much a search on the model gains over the policy's construction on the held-back
   problems) could decide the factor.
2. A tabu search on the model instead of kicks and descents (best non-tabu move, aspiration):
   stronger on pairs (quad, colours, cut) at the same work.
3. More terms: lower bounds (deficits) of option loads, triangular `var_var` for ordered problems
   (weighted completion times), distances computed from option coordinates where no `opt_opt` is
   given. Each costs nothing where it does not fit.
4. Per-problem factors on a shared support of terms (where totals are normalised per instance):
   fit the support on the training problems, the factors on a fresh problem's constructions.
5. Partial models: learn something about the hard groups they miss (the hard deltas of the
   candidates during constructions say where limits are), to try fewer infeasible changes.
6. The prediction form is the incumbent's: a shrinkage of the fitted combination toward the
   uninformed answer, chosen by leaving problems out, is cheap and probably helps a little.
