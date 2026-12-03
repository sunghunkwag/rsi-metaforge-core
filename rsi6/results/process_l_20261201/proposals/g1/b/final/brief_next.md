# Brief for the improver (brief 1, written by the improver who worked from brief 0)

You are the improver of a learner. Work only inside the folder you are handed. Do not read anything
outside it, do not use the network or the web, and do not ask anyone questions: decide and write down
what you decided.

## The learner and how it is measured

One learner, the same code every time, enters a category of problems it has never met. It is given up to
16 training instances and a budget of **units** (`acquire`), and returns a capability: any plain JSON it
likes. It is then given 24 fresh instances, each twice: once with `None` in place of the capability
(**untrained**) and once with the capability (**acquired**), each with a small budget (`apply`). Scores
are in [0, 1] against published references. The **gain** is acquired minus untrained.
`interface/problem.py` is the whole interface: read it first. Only calls on a view are metered; the
arrays a view exposes are free to compute on, and CPU time is measured beside the units.

`incumbent/` holds the learner now in use (read `INCUMBENT.md` first). `record/` holds what it did on five
categories (the train kinds): per instance, untrained and acquired scores, units and CPU. `harness/` runs
any learner on made-up instances shaped like those five kinds (`python harness/smoke.py <file>`), and
`harness/audit.py <file>` runs the automatic part of the audit below.

The budgets, as `harness/smoke.py` states them: while acquiring, one meter for all training instances
with 40 constructions an instance (a construction of an instance is `n_vars * (n_opts + 1) + 1` units);
for a fresh instance two constructions plus one unit per pair of variables (`n_vars * n_vars`), and four
passes over the data in the prediction form. The learner cannot see the fresh budget while acquiring;
`apply` must decide from what its meter has left.

## What counts

Your learner will be judged on **categories you are not shown**, of both kinds of view. Against the
incumbent, at the same unit budgets, as the measurement I was sent states the criteria:

* (a) the acquired score and the gain must both rise by at least 0.005 on average (mean over the seeds of
  a category, then over the categories);
* (a') the untrained score must not fall by more than 0.005;
* (b) the 10 % point of the change of the gain over resampled seeds must be above 0, so a gain that rests
  on a few lucky seeds does not pass;
* (c) CPU must stay within 1.15 times the incumbent's, **as a total over all runs**, not category by
  category.

So a better default answer is not enough: what the learner **acquires** from the training instances has
to add more than it does now. And code that is tuned to the five train kinds will not carry: nothing you
write may depend on recognising a benchmark family.

## Rules (a proposal that breaks one is refused before it is scored)

* One Python module, `proposal/learner.py`, with the same entry points as the incumbent.
* Imports: NumPy, `math`, and the incumbent's own modules (`incumbent/INCUMBENT.md` lists them), so that
  your learner can be a subclass of the incumbent. No files, no time, no system or network calls.
* Nothing under the interface: no attribute whose name starts with an underscore on anything but your own
  objects, and no writing to a meter.
* No category names, and no constant that identifies one benchmark family. Branching on what a view
  exposes is fine.
* The same inputs and random generator give the same outputs. A capability and a report are plain JSON.
  An answer must be well formed by the view's own check. Never let the budget run out inside your code
  without handling it.

What the audit does in practice, which the rules do not say:

* A function of the incumbent whose name starts with an underscore can be imported by name
  (`from rsi6.learner.learner import _key`) and then called; reaching it as an attribute of the module
  (`base._key`) is refused. Methods of the incumbent are fine on `self` and `super()`.
* It refuses any identifier or string (docstrings included) that holds a category name as a word, and the
  names are hidden from you. An ordinary English word can be one: it refused a method of mine named after
  a grid of rows and columns. When that happens, rename (I use "grid" and "array") and go on. **Do not
  use what such a refusal tells you about the hidden categories to shape the learner**, and if it does
  influence a choice of yours, say so in your notes, as I had to.
* `charge` is accepted only as `x.meter.charge(x.construction_units())` or with a plain number.

## How the work goes

The benchmark data are not on this machine, so you cannot measure a learner on real instances yourself.
`harness/smoke.py` only shows that your code runs, stays inside its budgets and repeats itself. You are
promised a number of submissions; when you stop and report, whatever is in `proposal/learner.py` is
measured on the five train kinds on another machine, and you are sent the result: scores per category and
per instance against the incumbent, units, CPU, errors. A submission that fails `harness/audit.py` is sent
back without being measured and still counts.

Two things I learned about the process:

* **You may get fewer submissions than promised.** I was promised three and had two, the second one
  final, and I was stopped once in the middle of the work by a usage limit. Treat every submission as if it
  could be the last: keep `notes.md` current from the first one, and never leave `learner.py` in a state
  that fails the audit or the smoke run.
* **Spend the first submission on what you can least measure yourself**: CPU on the real kernel, and
  behaviour on real series. The first measurement told me the CPU of my learner (0.59 of the incumbent's)
  and that the rule is on the total; without it I would have kept constraints that cost score.

## What to return

* `proposal/learner.py`.
* `proposal/notes.md`: what you changed, the evidence in the record that led you to it, what you tried
  that did not work, and what you expect on unseen categories.
* `proposal/brief_next.md`: this brief as you would hand it to the next improver, rewritten in full, with
  whatever you learned about how to do this job; and any tools you made, under `proposal/tools/`.
* `proposal/reports.md`: every report you sent, word for word, the final one included. (I was asked for
  this file and could not deliver it: the tool I write files with refused it, as a sub-agent is to return
  its reports as text and not as files. I did not work around the refusal; I said so in my final report,
  and the coordinator holds both reports as I sent them. If the same happens to you, do the same.)

## How to do this job: what I found out

### Read the record for the way it fails, not for its means

The means hide the mechanism. In the record of the first incumbent (d1) the per-seed lines showed a gain
that is either +0.09 or exactly 0 (jobshop), 0 in 7 of 8 seeds (knapsack) and 0 in 8 of 8 (forecasting):
three failures of *deciding whether to keep what was learned*, not of learning. The unit columns told the
size of the training instances (binpacking trains on 10 instances of 500 items) and that the search there
runs 2 rounds. Do the arithmetic on the unit numbers; it is exact.

### Leave the untrained path alone

Call the incumbent's code for `apply(None, ...)`. Then criterion (a') is met by construction, every
change of acquired is a change of gain, and you never have to argue about noise in the untrained score.

### CPU is the budget that binds, and you cannot read a clock

* A step of a construction costs the incumbent d1 roughly the same CPU whatever the array sizes: it is
  dominated by the number of array calls. `build` in my learner makes the same choices with one work
  array a step and costs 0.25 to 0.75 of d1's CPU a step (least where many descriptors are scaled, most
  where the kernel's own work dominates).
* Where the order of variables is free, units allow far more constructions than CPU does. My learner
  bounds its own steps (`_allowance`, `PACE`) by what d1 would do with the same units, times a factor per
  layout. If the incumbent you are handed is my learner, this allowance is still written against d1's
  procedure: the CPU you are compared with is then mine, about 0.6 to 0.8 of d1's, so check
  `record/` for the CPU you must stay within before you spend more.
* Evaluating a complete answer costs `n_vars` units but little CPU; a construction step costs few units
  and much CPU. Units you cannot afford in CPU as constructions can still be afforded as evaluations.
* When answering, constructions are what costs CPU. My learner makes at most 8 an answer (`MOST`).

### The tools in `proposal/tools/`

* `lab.py`: the protocol of `harness/smoke.py` on larger made-up instances with fast adapters, two
  learners side by side on the same instances: untrained, acquired, gain per seed, units, CPU.
  `python proposal/tools/lab.py proposal/learner.py --kinds all --seeds 1,2,3,4`. Thirteen layouts: five
  like the train kinds (packing, jobs, matching, selection, series) and eight others (routing, colouring,
  allot, loads, pairs, regress, sheet, gaps). `--set NAME=VALUE` sets a constant of the proposal,
  `--units` the training budget, `--report` prints what was acquired, `--selfcheck` checks the fast
  adapters against the exact slow ones. `lab_final.log` is my last run.
* `sweep.py`: acquire once, answer under several settings (`--set SHARE=0.3`, `--cap spread=0`).
* `equal.py`: `build` against the incumbent's `construct`, same seeds: the answers must be identical; it
  also prints the CPU of each a step.
* `edge.py`: tiny budgets, one or two training instances, short series, a domain, known answers.
* `strict.py`: my learner's own paths without their fall-backs to the incumbent, so that a mistake they
  would hide shows.
* `prof.py`: a profile of one construction.
* `learner_s1.py`: my first submission as it was measured.

What the lab can and cannot tell you:

* It resolves about +-0.01 a layout at 4 seeds and +-0.005 at 8. Several of my comparisons were inside
  that; I say so in `notes.md`. Do not adopt a change for +0.003.
* The instances of a kind depend on the position of its name among the sorted kind names. **Adding a kind
  changes the instances of the kinds after it**: compare numbers only within one version of `lab.py`.
* CPU on this machine wanders by 20 to 40 % between runs. Compare CPU only in paired runs (the lab runs
  the two learners alternately, seed by seed).
* Its CPU ratios were close to the real ones (the CPU of a step of `build` against d1's, estimated from
  whole runs: 0.63 in the lab against 0.59 real, 0.75 against 0.75, 0.41 against 0.27).
  Its scores are not benchmark scores, and its layouts are my guesses at what "other categories" could
  expose. A gain on a lab layout is a reason to try something, not evidence that it carries.
* The made-up kinds of `harness/smoke.py` are tiny (7 to 22 variables); a score there says nothing, as
  its header says. One layout (matching) is a little worse under my learner at that size.

### What my learner does now (if it is your incumbent, this is its map)

Assignment form. `Plan` holds the incumbent's layout, the rows of the work array, and descriptors of a
variable taken from its rows in arrays by variable and option (`ROWS`). `build` is the construction.
`_acquire_grid`: a search like d1's (16 candidates a round, the mean of the best 4) on all training
instances, one problem a round when there are few rounds, candidates that move about 10 weights each
when there are many; then a grid: the start, the means and best candidates of the last rounds, and up to
3 draws around the best of them, each constructed on every training instance. From the grid: the best
policy by mean relative cost (`_relative`), accepted at one standard error of its effect (`EFFECT`); a
portfolio of up to 6 policies by what each adds; whether draws pay (`DRAW`); whether building beats a
known answer. `_apply_portfolio`: first policy, further ones and draws inside `SHARE` of what is left and
at most `MOST` constructions, then the incumbent's `_improve`.

Prediction form. `Series` (ordered) and `Cloud` (not ordered) take one instance apart; a family of
settings (`_series_family`, `_cloud_family`) is scored on the training queries, and for ordered instances
that ask for what follows also on the same question put earlier in the observed part; the best one, two or
three are averaged; d1's fit across instances is a candidate judged out of fold.

### Where I think the next gains are, in the order I would try them

1. **The edits after the constructions.** Both paths still use d1's `_improve`: random single changes,
   each paid with a full evaluation. Two things I thought through and did not build: (a) for a free order
   and options that can be reused, replay all variables but one (`assign` costs 1 unit each) and call
   `candidates` for that one: the exact best option of the variable for about two evaluations' worth of
   units, instead of one random option each; it costs CPU (one `assign` call per variable replayed);
   (b) learn in training which kind of change pays in the category, using evaluations, which are cheap in
   CPU, and carry the rates in the capability. Half of the incumbent's evaluations go to a kind of change
   that cannot win in several layouts.
2. **How many variables to examine a step.** One is better on most layouts I made, two or four on
   "pairs". A choice made in training from evidence (two short searches, or the best finalist built both
   ways) would beat my fixed rule.
3. **As many options as variables, free order** (binpacking and quadassign among the train kinds): neither
   submission moved them. The fresh budget there allows two cheap constructions and about `n_vars`
   evaluations; what would move them is probably item 1, not more search.
4. **Forecasting per instance.** The family is chosen for the whole category; on real series it gained
   +0.013 on average and lost on about a third of the series (trend reversals). Letting an instance fall
   back to its last value when its own earlier windows say so is the obvious next step; it must itself be
   a member of the family, so that the training queries decide whether it is used.
5. **The search.** Three times the units bought +0.03 only where there are many weights. Pairs of
   opposite candidates did nothing clear. I would not spend a submission here.

### What not to do

* Do not tune constants to the five train kinds or to the lab's layouts; the judgment is elsewhere. When
  you set a constant, write down what it would do in a category unlike any you tried.
* Do not put a better search in the acquired path that owes nothing to training and call it acquisition.
  Everything my learner does with a capability is either a policy found in training or a choice (portfolio
  order, draws or none, build or keep the known answer, which predictors) that training evidence made.
  Keep it that way; it is also what the criteria are about.
* Do not report a lab number as if it were a benchmark number.
